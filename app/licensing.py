"""제품 키와 7일 체험.

제품 키 = 협의회가 학교마다 발급하는 문자열(tools/issue_key.py). 협의회 서명 키(Ed25519)로 서명되어 있어
프로그램이 인터넷 없이 스스로 진짜인지 확인한다. 키 안에는 학교 이름, 발급일, 만료일(없으면 영구)이 들어 있다.

- 제품 키가 없으면 처음 실행한 날부터 7일 동안 모든 기능을 쓸 수 있다(체험).
- 체험이 끝나거나 키의 기한이 지나면 '읽기 전용'이 된다: 결과 보기·내려받기·설정·업데이트는 되고,
  설문 만들기·고치기·발송과 학생 응답은 멈춘다. 데이터는 지우지 않는다.

이 파일은 설치 파일의 마무리 단계(postinstall.py)에서도 단독으로 불러 쓴다(Flask 없이).
"""
import base64
import json
import os
import struct
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    from .update_key import PUBLIC_KEY_HEX
except ImportError:  # postinstall.py 에서 단독으로 불러올 때
    from update_key import PUBLIC_KEY_HEX

TRIAL_DAYS = 7
EPOCH = date(2026, 1, 1)
DOMAIN = b"UNIVSURVEY-LICENSE-1"
PREFIX = "US1"


class KeyError_(ValueError):
    """제품 키가 올바르지 않음."""


# ── 키 만들기(협의회) / 읽기(학교) ──
def _pack(school: str, issued: date, expires: date | None) -> bytes:
    name = school.strip().encode("utf-8")[:90]
    exp = (expires - EPOCH).days if expires else 0
    return struct.pack(">BHH", 1, (issued - EPOCH).days, exp) + name


def make_key(private_key, school: str, issued: date | None = None, expires: date | None = None) -> str:
    """협의회용: 서명된 제품 키 문자열을 만든다. private_key 는 Ed25519PrivateKey."""
    payload = _pack(school, issued or date.today(), expires)
    sig = private_key.sign(DOMAIN + payload)
    body = base64.b32encode(payload + sig).decode().rstrip("=")
    return PREFIX + "-" + "-".join(body[i:i + 5] for i in range(0, len(body), 5))


def normalize(key: str) -> str:
    return "".join(ch for ch in (key or "").upper() if ch.isalnum())


def parse_key(key: str) -> dict:
    """제품 키를 확인하고 내용을 돌려준다. 잘못된 키면 KeyError_."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    s = normalize(key)
    if not s.startswith(PREFIX) or len(s) < 100:
        raise KeyError_("제품 키 형식이 아닙니다.")
    s = s[len(PREFIX):]
    try:
        raw = base64.b32decode(s + "=" * (-len(s) % 8))
    except Exception:
        raise KeyError_("제품 키에 잘못된 글자가 있습니다.")
    if len(raw) < 5 + 64:
        raise KeyError_("제품 키가 너무 짧습니다.")
    payload, sig = raw[:-64], raw[-64:]
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC_KEY_HEX)).verify(sig, DOMAIN + payload)
    except InvalidSignature:
        raise KeyError_("협의회가 발급한 제품 키가 아닙니다. 글자를 빠짐없이 붙여 넣었는지 확인하세요.")
    ver, issued, exp = struct.unpack(">BHH", payload[:5])
    if ver != 1:
        raise KeyError_("이 버전에서 쓸 수 없는 제품 키입니다.")
    return {
        "school": payload[5:].decode("utf-8", "replace"),
        "issued": (EPOCH + timedelta(days=issued)).isoformat(),
        "expires": (EPOCH + timedelta(days=exp)).isoformat() if exp else None,
    }


# ── 학교 서버의 라이선스 상태 (data/license.json) ──
def _file(data_dir) -> Path:
    return Path(data_dir) / "license.json"


def load(data_dir) -> dict:
    p = _file(data_dir)
    try:
        return json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    except Exception:
        return {}


def save(data_dir, obj: dict) -> None:
    p = _file(data_dir)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def ensure_trial_start(data_dir, db_value: str = "") -> str:
    """체험 시작일을 정한다(처음 실행한 날). 파일과 DB 중 더 이른 날을 쓴다."""
    lic = load(data_dir)
    days = [d for d in (lic.get("trial_started"), db_value) if d]
    start = min(days) if days else datetime.now().strftime("%Y-%m-%d")
    if lic.get("trial_started") != start:
        lic["trial_started"] = start
        save(data_dir, lic)
    return start


def install_key(data_dir, key: str) -> dict:
    info = parse_key(key)
    lic = load(data_dir)
    lic.update(key=normalize(key), school=info["school"], expires=info["expires"],
               registered=datetime.now().strftime("%Y-%m-%d %H:%M"))
    save(data_dir, lic)
    return info


def status(data_dir, today: date | None = None) -> dict:
    """mode: licensed(정품) | trial(체험 중) | expired(체험 끝 또는 키 기한 지남)"""
    today = today or date.today()
    lic = load(data_dir)
    if lic.get("key"):
        try:
            info = parse_key(lic["key"])
        except KeyError_:
            info = None
        if info:
            exp = date.fromisoformat(info["expires"]) if info["expires"] else None
            if exp is None or today <= exp:
                return {"mode": "licensed", "school": info["school"], "expires": info["expires"],
                        "days_left": (exp - today).days if exp else None}
            return {"mode": "expired", "reason": "key", "school": info["school"], "expires": info["expires"]}
    start = date.fromisoformat(lic.get("trial_started") or today.isoformat())
    end = start + timedelta(days=TRIAL_DAYS)
    left = (end - today).days
    if left > 0:
        return {"mode": "trial", "days_left": left, "trial_end": end.isoformat()}
    return {"mode": "expired", "reason": "trial", "trial_end": end.isoformat()}
