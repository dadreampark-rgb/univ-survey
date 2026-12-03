"""실행기: 설치 폴더에서 현재 버전을 실행하고, 업데이트·자동 복구를 맡는다.

설치 폴더 구조
  launcher.py
  state.json            {"current": "1.0.0", "previous": null, "pending": null}
  versions/<버전>/app/  프로그램 (버전별)
  data/                 config.json, survey.db, backups/, logs/ ...

동작
  - 종료 코드 3: 업데이트·되돌리기 요청 → 바로 다시 시작
  - state.pending 이 있으면 새 버전을 시험 실행해 /healthz 가 새 버전 번호로 응답하는지 확인
      성공 → current 로 확정, 실패 → 백업 DB 복원 후 이전 버전으로 실행 (자동 복구)
  - 그 밖의 비정상 종료 → 잠시 뒤 다시 시작
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

INSTALL = Path(__file__).resolve().parent
DATA = INSTALL / "data"
STATE = INSTALL / "state.json"
LOG = DATA / "logs" / "launcher.log"
RESTART = 3
HEALTH_TIMEOUT = 90


def log(msg):
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8-sig"))


def save_state(s):
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, STATE)


def config():
    p = DATA / "config.json"
    cfg = json.loads(p.read_text(encoding="utf-8-sig")) if p.exists() else {}
    return cfg.get("host", "0.0.0.0"), int(cfg.get("port", 8080))


def write_result(ok, version, msg):
    (DATA / "update_result.json").write_text(json.dumps(
        {"ok": ok, "version": version, "message": msg, "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
        ensure_ascii=False, indent=2), encoding="utf-8")


def start(version):
    vdir = INSTALL / "versions" / version
    host, port = config()
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(vdir), str(vdir / "lib")])
    env["SURVEY_DATA"] = str(DATA)
    env["SURVEY_INSTALL_DIR"] = str(INSTALL)
    env["PYTHONIOENCODING"] = "utf-8"
    out = (DATA / "logs" / "server.log").open("a", encoding="utf-8")
    log(f"버전 {version} 시작 (포트 {port})")
    return subprocess.Popen([sys.executable, "-m", "app.server", "--host", host, "--port", str(port)],
                            cwd=str(vdir), env=env, stdout=out, stderr=subprocess.STDOUT)


def healthy(version, proc):
    _, port = config()
    deadline = time.time() + HEALTH_TIMEOUT
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=3) as r:
                if json.loads(r.read()).get("version") == version:
                    return True
        except Exception:
            pass
        time.sleep(1)
    return False


def stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def schema_version():
    import sqlite3
    try:
        conn = sqlite3.connect(str(DATA / "survey.db"))
        v = conn.execute("SELECT v FROM schema_version").fetchone()[0]
        conn.close()
        return int(v)
    except Exception:
        return 0


def restore_db(backup):
    db = DATA / "survey.db"
    for suffix in ("-wal", "-shm"):
        p = Path(str(db) + suffix)
        if p.exists():
            p.unlink()
    shutil.copy2(backup, db)


def main():
    for sub in ("logs", "backups", "updates"):
        (DATA / sub).mkdir(parents=True, exist_ok=True)
    if not STATE.exists():
        log("state.json 이 없습니다. 설치가 끝나지 않았습니다.")
        sys.exit(1)
    crashes = 0
    while True:
        st = load_state()

        # 관리자가 요청한 되돌리기
        if st.get("rollback") and st.get("previous"):
            cur, prev = st["current"], st["previous"]
            log(f"되돌리기: {cur} → {prev}")
            note = ""
            last = st.get("last_update") or {}
            # 새 버전이 데이터베이스 구조를 바꿨다면 업데이트 직전 백업으로 되돌린다.
            if last.get("backup") and schema_version() > int(last.get("backup_schema", 0)):
                restore_db(last["backup"])
                note = f" 데이터베이스 구조가 달라 업데이트 직전 백업({last.get('at')})으로 복원했습니다."
            st.update(current=prev, previous=None, rollback=False, last_update=None)
            save_state(st)
            write_result(True, prev, f"이전 버전 {prev}(으)로 되돌렸습니다." + note)

        st = load_state()
        pending = st.get("pending")
        if pending:
            v = pending["version"]
            proc = start(v)
            if healthy(v, proc):
                st.update(previous=st["current"], current=v, pending=None, last_update=pending)
                save_state(st)
                write_result(True, v, f"{pending['from']} → {v} 업데이트 완료")
                log(f"업데이트 확정: {v}")
            else:
                stop(proc)
                log(f"새 버전 {v} 시작 실패 → 자동 복구")
                try:
                    restore_db(pending["backup"])
                except Exception as e:
                    log(f"백업 복원 실패: {e}")
                st["pending"] = None
                save_state(st)
                write_result(False, v, f"새 버전 {v}이(가) 정상 시작되지 않아 {st['current']}(으)로 자동 복구했습니다. "
                                       f"로그: data/logs/server.log")
                continue
        else:
            proc = start(st["current"])

        try:
            code = proc.wait()
        except KeyboardInterrupt:
            stop(proc)
            log("실행기 종료")
            return
        if code == RESTART:
            crashes = 0
            log("재시작 요청(업데이트) 수신")
            continue
        crashes += 1
        wait = min(60, 5 * crashes)
        log(f"프로그램이 종료 코드 {code}(으)로 끝났습니다. {wait}초 뒤 다시 시작합니다.")
        time.sleep(wait)


if __name__ == "__main__":
    main()
