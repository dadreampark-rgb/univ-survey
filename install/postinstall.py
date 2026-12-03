"""설치 파일(.exe)이 파일 복사 뒤 실행하는 마무리 단계.

  runtime\\python.exe postinstall.py --version 1.0.0 --port 8080

- 처음 설치: state.json, data/config.json 을 만든다.
- 이미 설치된 곳에 더 새 설치 파일을 덮어 설치: DB를 백업하고 새 버전을 현재 버전으로 바꾼다
  (관리자 화면의 [되돌리기]로 이전 버전에 돌아갈 수 있다).
- 데이터(data 폴더)는 절대 지우지 않는다.
"""
import argparse
import json
import os
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

INSTALL = Path(__file__).resolve().parent
DATA = INSTALL / "data"


def vtuple(v):
    return tuple(int(x) for x in str(v).split(".") if x.isdigit())


def write_json(p: Path, obj):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def schema_version():
    db = DATA / "survey.db"
    if not db.exists():
        return 0
    try:
        conn = sqlite3.connect(str(db))
        v = conn.execute("SELECT v FROM schema_version").fetchone()[0]
        conn.close()
        return int(v)
    except Exception:
        return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--key", default="")
    a = ap.parse_args()
    for sub in ("", "logs", "backups", "updates"):
        (DATA / sub).mkdir(parents=True, exist_ok=True)
    key_ok = install_key(a.version, a.key)
    _rest(a)
    if not key_ok:
        sys.exit(4)


def install_key(version: str, key: str) -> bool:
    """제품 키 확인·저장. 비어 있으면 아무것도 하지 않는다(기존 키 유지 또는 체험)."""
    if not key.strip():
        return True
    sys.path.insert(0, str(INSTALL / "versions" / version / "app"))
    import licensing  # 같은 버전의 app/licensing.py (Flask 없이 단독으로 불러옴)
    try:
        info = licensing.install_key(DATA, key)
    except licensing.KeyError_ as e:
        print("제품 키 오류:", e)
        return False
    print(f"제품 키 등록: {info['school']}")
    return True


def _rest(a):

    cfg_p = DATA / "config.json"
    cfg = json.loads(cfg_p.read_text(encoding="utf-8-sig")) if cfg_p.exists() else {"host": "0.0.0.0"}
    cfg["port"] = a.port
    write_json(cfg_p, cfg)

    st_p = INSTALL / "state.json"
    if not st_p.exists():
        write_json(st_p, {"current": a.version, "previous": None, "pending": None})
        print(f"새로 설치: {a.version}")
        return
    st = json.loads(st_p.read_text(encoding="utf-8-sig"))
    cur = st.get("current")
    if cur and vtuple(a.version) > vtuple(cur):
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = None
        if (DATA / "survey.db").exists():
            backup = DATA / "backups" / f"{stamp}_before_{a.version}_setup.db"
            src = sqlite3.connect(str(DATA / "survey.db"))
            dst = sqlite3.connect(str(backup))
            src.backup(dst)
            dst.close()
            src.close()
        st.update(previous=cur, current=a.version, pending=None, rollback=False,
                  last_update={"version": a.version, "from": cur, "backup": str(backup) if backup else None,
                               "backup_schema": schema_version(), "at": stamp})
        write_json(st_p, st)
        print(f"덮어 설치로 업데이트: {cur} → {a.version}")
    else:
        print(f"이미 {cur} 설치됨 (설치 파일 {a.version}) — 버전 유지, 파일만 복구")


if __name__ == "__main__":
    main()
