"""보관 기한이 지난 설문의 학생 명단(개인정보)을 자동 파기한다. 통계(응답)는 남긴다."""
import threading
import time
import traceback
from pathlib import Path

from .db import connect

_started = False


def purge_expired(data_dir: Path) -> int:
    conn = connect(data_dir / "survey.db")
    try:
        rows = conn.execute("""SELECT id FROM surveys WHERE status = 'closed' AND closes_at IS NOT NULL
                               AND date(closes_at, '+' || retention_days || ' days') < date('now','localtime')""").fetchall()
        n = 0
        for r in rows:
            # 응답과 학생의 연결을 끊고, 명단의 개인정보를 지운다.
            conn.execute("UPDATE responses SET recipient_id = NULL WHERE survey_id = ?", (r["id"],))
            cur = conn.execute("""UPDATE recipients SET student_no='', name='', email='', token='purged-' || id
                                  WHERE survey_id = ? AND token NOT LIKE 'purged-%'""", (r["id"],))
            n += cur.rowcount
            if cur.rowcount:
                conn.execute("INSERT INTO audit_log (admin, action, detail) VALUES ('system', '명단 자동 파기', ?)",
                             (f"설문 {r['id']}: {cur.rowcount}명",))
        conn.commit()
        return n
    finally:
        conn.close()


def start_retention_worker(app):
    global _started
    if _started:
        return
    _started = True
    data_dir = Path(app.config["DATA_DIR"])

    def loop():
        while True:
            try:
                purge_expired(data_dir)
            except Exception:
                (data_dir / "logs" / "retention.log").open("a", encoding="utf-8").write(traceback.format_exc())
            time.sleep(6 * 3600)

    threading.Thread(target=loop, name="retention", daemon=True).start()
