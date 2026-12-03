"""이메일 발송 대기열과 백그라운드 발송기.

학교 메일 서버(SMTP)를 사용한다. 분당·하루 발송 한도를 지키며 나누어 보낸다.
SMTP가 설정되지 않았으면 data/outbox 폴더에 .eml 파일로 저장한다(시험용).
"""
import smtplib
import ssl
import threading
import time
import traceback
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

from .db import connect, jload
from .i18n import pick

_worker_started = False


def enqueue(db, survey_id: int, kind: str) -> int:
    """invite: 아직 안내하지 않은 학생 / remind: 미응답 학생. 대기열에 넣은 수를 돌려준다."""
    if kind == "invite":
        rows = db.execute("""SELECT id FROM recipients WHERE survey_id = ? AND invited_at IS NULL
                             AND email != '' AND responded_at IS NULL""", (survey_id,)).fetchall()
    else:
        rows = db.execute("""SELECT id FROM recipients WHERE survey_id = ? AND invited_at IS NOT NULL
                             AND email != '' AND responded_at IS NULL""", (survey_id,)).fetchall()
    pending = {r[0] for r in db.execute(
        "SELECT recipient_id FROM mail_queue WHERE status = 'pending' AND kind = ?", (kind,))}
    n = 0
    for r in rows:
        if r["id"] in pending:
            continue
        db.execute("INSERT INTO mail_queue (recipient_id, kind) VALUES (?, ?)", (r["id"], kind))
        n += 1
    db.commit()
    return n


def _settings(conn) -> dict:
    from .db import DEFAULT_SETTINGS
    s = dict(DEFAULT_SETTINGS)
    for r in conn.execute("SELECT key, value FROM settings"):
        s[r["key"]] = r["value"]
    return s


def build_message(settings, survey_row, recipient, kind) -> EmailMessage:
    title = jload(survey_row["title"], {})
    langs = jload(survey_row["languages"], ["ko"])
    ko_title = pick(title, "ko")
    en_title = pick(title, "en") if "en" in langs else ""
    link = settings["base_url"].rstrip("/") + "/r/" + recipient["token"]
    school = settings.get("school_name") or ""
    prefix = "[다시 안내] " if kind == "remind" else ""
    msg = EmailMessage()
    msg["Subject"] = f"{prefix}{ko_title} 참여 안내" + (f" / {en_title}" if en_title else "")
    msg["From"] = formataddr((school or "설문 안내", settings["mail_from"] or settings["smtp_user"] or "survey@localhost"))
    msg["To"] = recipient["email"]
    msg["Message-ID"] = make_msgid()
    name = recipient["name"] or "학생"
    body = [f"{name} 님, 안녕하세요.", "",
            f"{school} 「{ko_title}」에 참여해 주세요." if school else f"「{ko_title}」에 참여해 주세요.",
            "아래 링크를 누르면 바로 응답할 수 있습니다 (본인 전용 링크이므로 다른 사람과 공유하지 마세요).", "",
            link, ""]
    if survey_row["closes_at"]:
        body.append(f"마감: {survey_row['closes_at']}")
    if len(langs) > 1:
        body += ["", "─" * 30, "This survey is available in multiple languages. You can choose your language on the first page.",
                 f"Survey: {en_title or ko_title}", link]
    msg.set_content("\n".join(body))
    return msg


def _send(settings, msg, data_dir: Path):
    if not settings.get("smtp_host"):
        out = data_dir / "outbox" / f"{datetime.now():%Y%m%d-%H%M%S}-{msg['To'].replace('@', '_at_')}.eml"
        out.write_bytes(bytes(msg))
        return
    port = int(settings.get("smtp_port") or 587)
    mode = settings.get("smtp_tls") or "starttls"
    if mode == "ssl":
        server = smtplib.SMTP_SSL(settings["smtp_host"], port, context=ssl.create_default_context(), timeout=30)
    else:
        server = smtplib.SMTP(settings["smtp_host"], port, timeout=30)
        if mode == "starttls":
            server.starttls(context=ssl.create_default_context())
    try:
        if settings.get("smtp_user"):
            server.login(settings["smtp_user"], settings["smtp_password"])
        server.send_message(msg)
    finally:
        server.quit()


def process_queue(data_dir: Path, max_batch=None) -> int:
    """대기열에서 한도 안의 메일을 보낸다. 보낸(또는 처리한) 수를 돌려준다."""
    conn = connect(data_dir / "survey.db")
    try:
        s = _settings(conn)
        per_min = int(s.get("mail_per_minute") or 30)
        per_day = int(s.get("mail_per_day") or 1500)
        sent_today = conn.execute("SELECT COUNT(*) FROM mail_queue WHERE status = 'sent' "
                                  "AND date(sent_at) = date('now','localtime')").fetchone()[0]
        sent_last_min = conn.execute("SELECT COUNT(*) FROM mail_queue WHERE status = 'sent' "
                                     "AND sent_at >= datetime('now','localtime','-1 minute')").fetchone()[0]
        room = min(per_min - sent_last_min, per_day - sent_today)
        if max_batch is not None:
            room = min(room, max_batch)
        if room <= 0:
            return 0
        jobs = conn.execute("""SELECT q.id AS qid, q.kind, c.*, s.title, s.languages, s.closes_at, s.status AS sstatus
                               FROM mail_queue q JOIN recipients c ON c.id = q.recipient_id
                               JOIN surveys s ON s.id = c.survey_id
                               WHERE q.status = 'pending' ORDER BY q.id LIMIT ?""", (room,)).fetchall()
        done = 0
        for j in jobs:
            if j["responded_at"] or j["sstatus"] != "open":
                conn.execute("UPDATE mail_queue SET status='skipped' WHERE id=?", (j["qid"],))
                conn.commit()
                continue
            try:
                _send(s, build_message(s, j, j, j["kind"]), data_dir)
                conn.execute("UPDATE mail_queue SET status='sent', sent_at=datetime('now','localtime') WHERE id=?", (j["qid"],))
                if j["kind"] == "invite":
                    conn.execute("UPDATE recipients SET invited_at=datetime('now','localtime') WHERE id=?", (j["id"],))
                else:
                    conn.execute("UPDATE recipients SET reminded_count=reminded_count+1 WHERE id=?", (j["id"],))
                done += 1
            except Exception as e:  # 한 건 실패가 전체를 멈추지 않게
                conn.execute("UPDATE mail_queue SET status='failed', error=? WHERE id=?", (str(e)[:500], j["qid"]))
            conn.commit()
        return done
    finally:
        conn.close()


def start_worker(app):
    global _worker_started
    if _worker_started:
        return
    _worker_started = True
    data_dir = Path(app.config["DATA_DIR"])

    def loop():
        while True:
            try:
                from .licensing import status
                if status(data_dir)["mode"] != "expired":  # 체험이 끝나면 메일도 멈춘다(대기열은 남김)
                    process_queue(data_dir)
            except Exception:
                (data_dir / "logs" / "mailer.log").open("a", encoding="utf-8").write(traceback.format_exc())
            time.sleep(15)

    threading.Thread(target=loop, name="mailer", daemon=True).start()
