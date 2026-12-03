"""버튼 한 번 업데이트.

1) 협의회 배포처의 manifest.json에서 새 버전을 확인한다 (보내는 정보는 현재 버전 번호뿐).
2) 업데이트 파일을 내려받아 SHA-256과 협의회 전자서명(Ed25519)을 검사한다.
3) 데이터베이스를 백업하고 새 버전을 versions/<버전> 폴더에 풀어 둔 뒤 state.json에 '시험 대기'로 적는다.
4) 프로그램을 종료 코드 3으로 끝내면 실행기(launcher.py)가 새 버전으로 다시 시작한다.
   새 버전이 정상 응답하면 확정하고, 실패하면 백업으로 되돌린 뒤 이전 버전으로 다시 시작한다.
"""
import hashlib
import io
import json
import os
import shutil
import threading
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from .admin import login_required, _user
from .db import MIGRATIONS, audit, backup_to, get_db, get_setting
from .update_key import PUBLIC_KEY_HEX
from .version import VERSION

bp = Blueprint("update", __name__, url_prefix="/admin/update")

DEFAULT_UPDATE_URL = "https://github.com/dadreampark-rgb/univ-survey/releases/latest/download/manifest.json"
RESTART_EXIT_CODE = 3


def vtuple(v: str) -> tuple:
    return tuple(int(x) for x in str(v).split(".") if x.isdigit())


def signed_message(manifest: dict) -> bytes:
    return f"{manifest['version']}\n{manifest['sha256']}\n{manifest.get('schema', 0)}\n".encode()


def verify_manifest(manifest: dict, payload: bytes) -> None:
    """맞지 않으면 ValueError."""
    for key in ("version", "sha256", "signature"):
        if key not in manifest:
            raise ValueError(f"업데이트 정보에 '{key}' 항목이 없습니다.")
    if hashlib.sha256(payload).hexdigest() != manifest["sha256"]:
        raise ValueError("파일이 손상되었거나 바뀌었습니다 (SHA-256 불일치). 설치하지 않았습니다.")
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC_KEY_HEX)).verify(
            bytes.fromhex(manifest["signature"]), signed_message(manifest))
    except (InvalidSignature, ValueError):
        raise ValueError("협의회 전자서명이 맞지 않습니다. 위조되었을 수 있어 설치하지 않았습니다.")


def install_dir():
    d = current_app.config.get("INSTALL_DIR")
    return Path(d) if d else None


def read_state():
    d = install_dir()
    if not d or not (d / "state.json").exists():
        return None
    return json.loads((d / "state.json").read_text(encoding="utf-8-sig"))


def write_state(state: dict):
    p = install_dir() / "state.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def _fetch(url: str, limit=200 * 1024 * 1024) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": f"univ-survey/{VERSION}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("업데이트 파일이 너무 큽니다.")
    return data


def _safe_extract(payload: bytes, dest: Path):
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        for m in z.infolist():
            target = (dest / m.filename).resolve()
            if not str(target).startswith(str(dest.resolve())):
                raise ValueError("업데이트 파일에 허용되지 않는 경로가 있습니다.")
        if "app/__init__.py" not in z.namelist():
            raise ValueError("업데이트 파일 구성이 올바르지 않습니다 (app 폴더 없음).")
        z.extractall(dest)


def stage_update(manifest: dict, payload: bytes) -> str:
    """검증 → 백업 → 새 버전 풀기 → 시험 대기 기록. 새 버전 번호를 돌려준다."""
    verify_manifest(manifest, payload)
    new_v = manifest["version"]
    if vtuple(new_v) <= vtuple(VERSION):
        raise ValueError(f"현재 버전({VERSION})보다 새 버전이 아닙니다 ({new_v}).")
    inst = install_dir()
    if not inst or read_state() is None:
        raise ValueError("개발 모드로 실행 중입니다. 설치된 프로그램(실행기 사용)에서만 업데이트할 수 있습니다.")

    data_dir = Path(current_app.config["DATA_DIR"])
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = data_dir / "backups" / f"{stamp}_before_{new_v}.db"
    backup_to(backup)
    shutil.copy2(data_dir / "config.json", backup.with_suffix(".config.json"))

    vdir = inst / "versions" / new_v
    if vdir.exists():
        shutil.rmtree(vdir)
    vdir.mkdir(parents=True)
    _safe_extract(payload, vdir)
    (data_dir / "updates" / f"{new_v}.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    state = read_state()
    state["pending"] = {"version": new_v, "from": VERSION, "backup": str(backup),
                        "backup_schema": len(MIGRATIONS), "at": stamp}
    write_state(state)
    return new_v


def schedule_restart(delay=1.5):
    """응답을 돌려준 뒤 종료 코드 3으로 끝내 실행기가 다시 시작하게 한다."""
    if current_app.config.get("TESTING"):
        return
    threading.Timer(delay, lambda: os._exit(RESTART_EXIT_CODE)).start()


def _update_url():
    return get_setting("update_url") or DEFAULT_UPDATE_URL


def _last_result():
    p = Path(current_app.config["DATA_DIR"]) / "update_result.json"
    return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else None


def check_for_update(data_dir: Path, url: str) -> dict:
    """배포처의 manifest.json을 읽어 last_check.json에 적는다."""
    manifest = json.loads(_fetch(url, limit=1024 * 1024).decode("utf-8-sig"))
    info = {"checked_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "manifest": manifest,
            "newer": vtuple(manifest.get("version", "0")) > vtuple(VERSION)}
    (data_dir / "updates" / "last_check.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return info


def update_notice(data_dir: Path):
    """관리자 화면 위쪽 알림용: 새 버전 정보가 있으면 manifest를, 없으면 None."""
    p = data_dir / "updates" / "last_check.json"
    try:
        info = json.loads(p.read_text(encoding="utf-8-sig"))
        m = info["manifest"]
        return m if vtuple(m.get("version", "0")) > vtuple(VERSION) else None
    except Exception:
        return None


def start_checker(app, first_delay=60, interval=12 * 3600):
    """시작 1분 뒤, 그 뒤로 12시간마다 새 버전을 확인한다 (보내는 정보는 현재 버전 번호뿐)."""
    def loop():
        import time
        time.sleep(first_delay)
        while True:
            try:
                with app.app_context():
                    url = _update_url()
                if "OWNER/REPO" not in url:
                    check_for_update(Path(app.config["DATA_DIR"]), url)
            except Exception:
                pass  # 인터넷이 막힌 학교는 조용히 넘어간다
            time.sleep(interval)
    threading.Thread(target=loop, name="update-checker", daemon=True).start()


# ── 화면 ─────────────────────────────────────────
@bp.get("/")
@login_required
def page():
    data_dir = Path(current_app.config["DATA_DIR"])
    check = None
    p = data_dir / "updates" / "last_check.json"
    if p.exists():
        check = json.loads(p.read_text(encoding="utf-8-sig"))
    backups = sorted((data_dir / "backups").glob("*.db"), reverse=True)[:10]
    busy = get_db().execute("""SELECT COUNT(*) FROM surveys WHERE status = 'open' AND closes_at IS NOT NULL
                               AND closes_at <= datetime('now','localtime','+1 day')""").fetchone()[0]
    return render_template("admin/update.html", check=check, state=read_state(), result=_last_result(),
                           backups=backups, url=_update_url(), closing_soon=busy, vtuple=vtuple)


@bp.post("/check")
@login_required
def check():
    data_dir = Path(current_app.config["DATA_DIR"])
    try:
        info = check_for_update(data_dir, _update_url())
        flash("새 버전이 있습니다." if info["newer"] else "최신 버전을 사용하고 있습니다.", "ok")
    except Exception as e:
        flash(f"업데이트 확인에 실패했습니다: {e}", "error")
    return redirect(url_for("update.page"))


@bp.post("/apply")
@login_required
def apply():
    data_dir = Path(current_app.config["DATA_DIR"])
    p = data_dir / "updates" / "last_check.json"
    if not p.exists():
        flash("먼저 [업데이트 확인]을 눌러 주세요.", "error")
        return redirect(url_for("update.page"))
    manifest = json.loads(p.read_text(encoding="utf-8-sig"))["manifest"]
    try:
        url = manifest.get("url") or ""
        if not url.startswith("http"):
            url = _update_url().rsplit("/", 1)[0] + "/" + (url or f"update-{manifest['version']}.zip")
        new_v = stage_update(manifest, _fetch(url))
    except Exception as e:
        flash(f"업데이트하지 않았습니다: {e}", "error")
        return redirect(url_for("update.page"))
    audit(_user(), "업데이트 시작", f"{VERSION} → {new_v}")
    schedule_restart()
    return render_template("admin/restarting.html", new_v=new_v)


@bp.post("/upload")
@login_required
def upload():
    """인터넷이 막힌 대학: 협의회 배포 페이지에서 받은 업데이트 묶음(.zip)을 직접 올린다."""
    f = request.files.get("file")
    try:
        if not f:
            raise ValueError("파일을 골라 주세요.")
        with zipfile.ZipFile(f) as z:
            manifest = json.loads(z.read("manifest.json").decode("utf-8"))
            payload = z.read("payload.zip")
        new_v = stage_update(manifest, payload)
    except KeyError:
        flash("업데이트 묶음 파일이 아닙니다 (manifest.json, payload.zip 필요).", "error")
        return redirect(url_for("update.page"))
    except Exception as e:
        flash(f"업데이트하지 않았습니다: {e}", "error")
        return redirect(url_for("update.page"))
    audit(_user(), "업데이트 시작(파일)", f"{VERSION} → {new_v}")
    schedule_restart()
    return render_template("admin/restarting.html", new_v=new_v)


@bp.post("/rollback")
@login_required
def rollback():
    state = read_state()
    if not state or not state.get("previous"):
        flash("되돌릴 이전 버전이 없습니다.", "error")
        return redirect(url_for("update.page"))
    state["rollback"] = True
    write_state(state)
    audit(_user(), "이전 버전으로 되돌리기 요청", f"{VERSION} → {state['previous']}")
    schedule_restart()
    return render_template("admin/restarting.html", new_v=state["previous"])
