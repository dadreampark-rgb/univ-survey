"""대학 학생 설문조사 자동화 프로그램."""
import json
import mimetypes
import os
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, request, session

from . import db
from .version import VERSION


def _load_config(data_dir: Path) -> dict:
    cfg_file = data_dir / "config.json"
    if cfg_file.exists():
        cfg = json.loads(cfg_file.read_text(encoding="utf-8-sig"))
    else:
        cfg = {}
    if not cfg.get("secret_key"):
        cfg["secret_key"] = secrets.token_hex(32)
        cfg_file.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    return cfg


mimetypes.add_type("font/woff2", ".woff2")


def create_app(data_dir=None, testing=False, start_workers=True) -> Flask:
    data_dir = Path(data_dir or os.environ.get("SURVEY_DATA") or Path.cwd() / "data").resolve()
    for sub in ("", "backups", "updates", "outbox", "logs"):
        (data_dir / sub).mkdir(parents=True, exist_ok=True)

    cfg = _load_config(data_dir)
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=cfg["secret_key"],
        DATA_DIR=str(data_dir),
        INSTALL_DIR=os.environ.get("SURVEY_INSTALL_DIR", ""),
        TESTING=testing,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        MAX_CONTENT_LENGTH=50 * 1024 * 1024,
        VERSION=VERSION,
    )

    db.migrate(data_dir / "survey.db")
    app.teardown_appcontext(db.close_db)

    # ── CSRF 보호: 관리자 화면의 모든 POST 요청에 토큰 확인 ──
    @app.before_request
    def csrf_protect():
        if request.method == "POST" and request.path.startswith("/admin"):
            token = session.get("csrf")
            sent = request.form.get("csrf") or request.headers.get("X-CSRF")
            if not token or not sent or not secrets.compare_digest(token, sent):
                abort(400, "보안 토큰이 맞지 않습니다. 화면을 새로 고친 뒤 다시 시도해 주세요.")

    @app.context_processor
    def inject():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        from .i18n import LANGUAGES, RTL
        notice = None
        if request.path.startswith("/admin") and session.get("admin"):
            from .updater import update_notice
            notice = update_notice(data_dir)
        return {"csrf_token": session["csrf"], "VERSION": VERSION, "LANGUAGES": LANGUAGES, "RTL": RTL, "update_notice": notice}

    @app.template_filter("pick")
    def _pick(value, lang="ko"):
        from .i18n import pick
        return pick(value if isinstance(value, dict) else db.jload(value, {}), lang)

    @app.get("/healthz")
    def healthz():
        return {"ok": True, "version": VERSION}

    from .admin import bp as admin_bp
    from .public import bp as public_bp
    from .updater import bp as update_bp
    app.register_blueprint(admin_bp)
    app.register_blueprint(public_bp)
    app.register_blueprint(update_bp)

    if start_workers and not testing:
        from .mailer import start_worker
        from .retention import start_retention_worker
        start_worker(app)
        start_retention_worker(app)
        from .updater import start_checker
        start_checker(app)

    return app
