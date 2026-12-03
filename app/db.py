"""SQLite 데이터베이스 연결과 스키마 이전(migration)."""
import json
import sqlite3
from pathlib import Path

from flask import current_app, g

# 순서대로 적용되는 스키마 이전 목록. 새 버전에서 구조를 바꾸면 끝에 추가만 한다(기존 항목 수정 금지).
MIGRATIONS = [
    # 1: 최초 구조
    """
    CREATE TABLE admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        pw_hash TEXT NOT NULL,
        name TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    CREATE TABLE surveys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,              -- JSON {언어코드: 문자열}
        description TEXT NOT NULL DEFAULT '{}',
        mode TEXT NOT NULL DEFAULT 'roster',   -- public | roster | roster_anon
        languages TEXT NOT NULL DEFAULT '["ko"]',
        status TEXT NOT NULL DEFAULT 'draft',  -- draft | open | closed
        public_code TEXT UNIQUE NOT NULL,
        closes_at TEXT,
        retention_days INTEGER NOT NULL DEFAULT 365,
        owner_dept TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
        position INTEGER NOT NULL,
        qtype TEXT NOT NULL,              -- single | multi | scale | short | long
        required INTEGER NOT NULL DEFAULT 1,
        text TEXT NOT NULL,               -- JSON {언어코드: 문자열}
        options TEXT NOT NULL DEFAULT '[]', -- JSON [{언어코드: 문자열}, ...]
        scale_points INTEGER NOT NULL DEFAULT 5
    );
    CREATE TABLE recipients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
        student_no TEXT NOT NULL DEFAULT '',
        name TEXT NOT NULL DEFAULT '',
        dept TEXT NOT NULL DEFAULT '',
        grade TEXT NOT NULL DEFAULT '',
        nationality TEXT NOT NULL DEFAULT '',
        email TEXT NOT NULL DEFAULT '',
        token TEXT UNIQUE NOT NULL,
        invited_at TEXT,
        reminded_count INTEGER NOT NULL DEFAULT 0,
        responded_at TEXT
    );
    CREATE INDEX idx_recipients_survey ON recipients(survey_id);
    CREATE TABLE responses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        survey_id INTEGER NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
        recipient_id INTEGER REFERENCES recipients(id) ON DELETE SET NULL,
        lang TEXT NOT NULL DEFAULT 'ko',
        dept TEXT NOT NULL DEFAULT '',
        grade TEXT NOT NULL DEFAULT '',
        nationality TEXT NOT NULL DEFAULT '',
        started_at TEXT,
        submitted_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    );
    CREATE INDEX idx_responses_survey ON responses(survey_id);
    CREATE TABLE answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        response_id INTEGER NOT NULL REFERENCES responses(id) ON DELETE CASCADE,
        question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
        value TEXT NOT NULL
    );
    CREATE INDEX idx_answers_response ON answers(response_id);
    CREATE TABLE mail_queue (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipient_id INTEGER NOT NULL REFERENCES recipients(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,               -- invite | remind
        status TEXT NOT NULL DEFAULT 'pending', -- pending | sent | failed | skipped
        error TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
        sent_at TEXT
    );
    CREATE TABLE audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        admin TEXT NOT NULL DEFAULT '',
        action TEXT NOT NULL,
        detail TEXT NOT NULL DEFAULT '',
        at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
    );
    """,
]


def db_path() -> Path:
    return Path(current_app.config["DATA_DIR"]) / "survey.db"


def connect(path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=30, detect_types=0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(db_path())
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def migrate(path) -> int:
    """아직 적용되지 않은 스키마 이전을 적용하고 현재 스키마 버전을 돌려준다."""
    conn = connect(path)
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS schema_version (v INTEGER NOT NULL)")
        row = conn.execute("SELECT v FROM schema_version").fetchone()
        current = row["v"] if row else 0
        if row is None:
            conn.execute("INSERT INTO schema_version (v) VALUES (0)")
        for i, sql in enumerate(MIGRATIONS[current:], start=current + 1):
            conn.executescript("BEGIN;" + sql + f"; UPDATE schema_version SET v = {i}; COMMIT;")
        conn.commit()
        return len(MIGRATIONS)
    finally:
        conn.close()


def backup_to(dest) -> None:
    """운영 중에도 안전한 SQLite 온라인 백업."""
    src = connect(db_path())
    dst = sqlite3.connect(str(dest))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


# ── 설정 ──────────────────────────────────────────
DEFAULT_SETTINGS = {
    "school_name": "",
    "base_url": "http://localhost:8080",
    "smtp_host": "",
    "smtp_port": "587",
    "smtp_user": "",
    "smtp_password": "",
    "smtp_tls": "starttls",      # starttls | ssl | none
    "mail_from": "",
    "mail_per_minute": "30",
    "mail_per_day": "1500",
    "update_url": "",            # 비워 두면 기본 배포 주소 사용
}


def get_setting(key: str) -> str:
    row = get_db().execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else DEFAULT_SETTINGS.get(key, "")


def set_setting(key: str, value: str) -> None:
    db = get_db()
    db.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
               "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
    db.commit()


def audit(admin: str, action: str, detail: str = "") -> None:
    db = get_db()
    db.execute("INSERT INTO audit_log (admin, action, detail) VALUES (?, ?, ?)", (admin, action, detail))
    db.commit()


def jload(s, default=None):
    try:
        return json.loads(s) if s else default
    except (TypeError, ValueError):
        return default
