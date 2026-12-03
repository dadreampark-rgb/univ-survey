"""학생 응답 화면."""
import re
import time
from collections import defaultdict
from datetime import datetime

from flask import Blueprint, current_app, redirect, render_template, request, session, url_for

from . import surveys as S
from .db import get_db
from .i18n import LANGUAGES, t

bp = Blueprint("public", __name__)


@bp.get("/")
def index():
    return redirect(url_for("admin.dashboard"))


def _is_open(s) -> bool:
    if s["status"] != "open":
        return False
    if s["closes_at"]:
        try:
            if datetime.now() > datetime.fromisoformat(s["closes_at"]):
                return False
        except ValueError:
            pass
    return True


def _lang(s) -> str:
    lang = request.args.get("lang") or request.form.get("lang")
    if lang in s["languages"]:
        return lang
    # 브라우저 언어를 참고해 기본값을 고른다
    best = request.accept_languages.best_match(s["languages"])
    return best or s["languages"][0]


def _message(lang, key, status=200):
    return render_template("public/message.html", lang=lang, title=t(lang, key), t=t), status


def _render(s, recipient, action, lang, errors=None, values=None):
    if len(s["languages"]) > 1 and not request.args.get("lang") and request.method == "GET":
        return render_template("public/choose_lang.html", s=s, lang=lang, t=t, LANGUAGES=LANGUAGES, action=action)
    session[f"start_{s['id']}"] = datetime.now().isoformat(timespec="seconds")
    return render_template("public/survey.html", s=s, questions=S.load_questions(s["id"]), lang=lang, t=t,
                           action=action, errors=errors or [], values=values or {},
                           need_consent=s["mode"] in ("roster", "roster_anon"), LANGUAGES=LANGUAGES)


def _handle(s, recipient, action):
    lang = _lang(s)
    from .licensing import status
    if not _is_open(s) or status(current_app.config["DATA_DIR"])["mode"] == "expired":
        return _message(lang, "closed")
    if recipient is not None and recipient["responded_at"]:
        return _message(lang, "already")
    if request.method == "GET":
        return _render(s, recipient, action, lang)

    questions = S.load_questions(s["id"])
    values, missing = S.parse_answers(questions, request.form)
    errors = []
    if s["mode"] in ("roster", "roster_anon") and not request.form.get("consent"):
        errors.append(t(lang, "consent_required"))
    if missing:
        errors.append(t(lang, "required_missing"))
    if errors:
        raw = {f"q{q['id']}": request.form.getlist(f"q{q['id']}") for q in questions}
        return render_template("public/survey.html", s=s, questions=questions, lang=lang, t=t, action=action,
                               errors=errors, values=raw, missing=missing,
                               need_consent=s["mode"] in ("roster", "roster_anon"), LANGUAGES=LANGUAGES), 400
    if s["mode"] == "public":
        done_key = f"done_{s['id']}"
        if session.get(done_key):
            return _message(lang, "already")
    # 동시에 두 번 제출되는 것을 막기 위해 응답 여부를 한 번 더 확인
    if recipient is not None:
        row = get_db().execute("SELECT responded_at FROM recipients WHERE id = ?", (recipient["id"],)).fetchone()
        if row["responded_at"]:
            return _message(lang, "already")
    S.save_response(s, values, lang, recipient, session.pop(f"start_{s['id']}", None))
    if s["mode"] == "public":
        session[f"done_{s['id']}"] = True
    return render_template("public/message.html", lang=lang, title=t(lang, "thanks_title"),
                           body=t(lang, "thanks_body"), t=t, ok=True)


@bp.route("/s/<code>", methods=["GET", "POST"])
def by_code(code):
    s = S.load_survey_by_code(code)
    if not s:
        return _message("ko", "notfound", 404)
    if s["mode"] != "public":
        # 명단 설문의 공통 링크·QR: 학번과 이름으로 명단에서 찾아 그 학생의 개인 링크로 보낸다
        return _verify(s, code)
    return _handle(s, None, url_for("public.by_code", code=code))


_verify_failed = defaultdict(list)  # 본인 확인 실패 기록 (IP별)
VERIFY_LIMIT = 10  # 10분에 이 횟수까지


def _norm(x: str) -> str:
    return re.sub(r"[\s.\-·]", "", str(x or "")).casefold()


def _verify(s, code):
    lang = _lang(s)
    from .licensing import status
    if not _is_open(s) or status(current_app.config["DATA_DIR"])["mode"] == "expired":
        return _message(lang, "closed")
    error = ""
    if request.method == "POST":
        ip = request.remote_addr or "?"
        now = time.time()
        _verify_failed[ip] = [x for x in _verify_failed[ip] if now - x < 600]
        if len(_verify_failed[ip]) >= VERIFY_LIMIT:
            error = t(lang, "verify_locked")
        else:
            no = (request.form.get("student_no") or "").strip()
            name = _norm(request.form.get("name"))
            row = get_db().execute("SELECT * FROM recipients WHERE survey_id = ? AND student_no = ? AND token NOT LIKE 'purged-%'",
                                   (s["id"], no)).fetchone() if no else None
            if row and (not row["name"] or _norm(row["name"]) == name):
                return redirect(url_for("public.by_token", token=row["token"], lang=lang))
            _verify_failed[ip].append(now)
            error = t(lang, "verify_fail")
    return render_template("public/verify.html", s=s, lang=lang, t=t, LANGUAGES=LANGUAGES, error=error,
                           action=url_for("public.by_code", code=code)), (400 if error else 200)


@bp.route("/r/<token>", methods=["GET", "POST"])
def by_token(token):
    row = get_db().execute("SELECT * FROM recipients WHERE token = ?", (token,)).fetchone()
    if not row or token.startswith("purged-"):
        return _message("ko", "notfound", 404)
    s = S.load_survey(row["survey_id"])
    if not s or s["mode"] == "public":
        return _message("ko", "notfound", 404)
    return _handle(s, dict(row), url_for("public.by_token", token=token))
