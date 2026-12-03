"""관리자(교직원) 화면."""
import functools
import io
import time
from collections import defaultdict

import qrcode
from flask import (Blueprint, Response, current_app, flash, redirect, render_template, request, send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from . import excel_io, surveys as S
from .db import audit, get_db, get_setting, set_setting, DEFAULT_SETTINGS
from .i18n import LANGUAGES
from .mailer import enqueue

bp = Blueprint("admin", __name__, url_prefix="/admin")
_failed = defaultdict(list)  # 로그인 실패 기록 (IP별)
MIN_GROUP = 5  # 익명 설문에서 집단별 결과를 보여 주는 최소 응답 수


@bp.context_processor
def _survey_ctx():
    def survey_progress(sid):
        db = get_db()
        nrec, invited = db.execute("SELECT COUNT(*), SUM(invited_at IS NOT NULL) FROM recipients WHERE survey_id = ?",
                                   (sid,)).fetchone()
        s = db.execute("SELECT status, mode FROM surveys WHERE id = ?", (sid,)).fetchone()
        return {"nq": db.execute("SELECT COUNT(*) FROM questions WHERE survey_id = ?", (sid,)).fetchone()[0],
                "nrec": nrec, "nresp": _n_responses(sid),
                "sent": bool(s and s["status"] != "draft" and (s["mode"] == "public" or invited))}
    return {"survey_progress": survey_progress, "MODES_SHORT": {k: v.split(" (")[0] for k, v in S.MODES.items()}}


def login_required(view):
    @functools.wraps(view)
    def wrapped(*a, **kw):
        if not session.get("admin"):
            return redirect(url_for("admin.login", next=request.path))
        return view(*a, **kw)
    return wrapped


def _user():
    return session.get("admin", "")


def _survey_or_404(sid):
    s = S.load_survey(sid)
    if not s:
        from flask import abort
        abort(404)
    return s


# ── 로그인 / 최초 설정 ───────────────────────────
@bp.route("/setup", methods=["GET", "POST"])
def setup():
    db = get_db()
    if db.execute("SELECT COUNT(*) FROM admins").fetchone()[0]:
        return redirect(url_for("admin.login"))
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        if len(u) < 3 or len(p) < 8:
            flash("아이디는 3자 이상, 비밀번호는 8자 이상이어야 합니다.", "error")
        elif p != request.form.get("password2"):
            flash("비밀번호 확인이 맞지 않습니다.", "error")
        else:
            db.execute("INSERT INTO admins (username, pw_hash, name) VALUES (?,?,?)",
                       (u, generate_password_hash(p), request.form.get("name", "").strip()))
            db.commit()
            set_setting("school_name", request.form.get("school_name", "").strip())
            set_setting("base_url", request.form.get("base_url", "").strip() or request.host_url.rstrip("/"))
            audit(u, "최초 설정", "관리자 계정 생성")
            session["admin"] = u
            flash("설정이 끝났습니다. 첫 설문을 만들어 보세요.", "ok")
            return redirect(url_for("admin.dashboard"))
    return render_template("admin/setup.html", base_url=request.host_url.rstrip("/"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    db = get_db()
    if not db.execute("SELECT COUNT(*) FROM admins").fetchone()[0]:
        return redirect(url_for("admin.setup"))
    if request.method == "POST":
        ip = request.remote_addr or "?"
        now = time.time()
        _failed[ip] = [t for t in _failed[ip] if now - t < 600]
        if len(_failed[ip]) >= 5:
            flash("로그인 실패가 많아 10분 동안 잠겼습니다.", "error")
            return render_template("admin/login.html")
        u = request.form.get("username", "").strip()
        row = db.execute("SELECT * FROM admins WHERE username = ?", (u,)).fetchone()
        if row and check_password_hash(row["pw_hash"], request.form.get("password", "")):
            session.clear()
            session["admin"] = u
            # [로그인 유지]: 브라우저를 닫아도 30일 동안 로그인 상태 유지 (쓸 때마다 기간이 다시 30일로 늘어남)
            session.permanent = request.form.get("remember") == "1"
            audit(u, "로그인", "로그인 유지" if session.permanent else "")
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/admin") else url_for("admin.dashboard"))
        _failed[ip].append(now)
        flash("아이디 또는 비밀번호가 맞지 않습니다.", "error")
    return render_template("admin/login.html")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


# ── 대시보드 ─────────────────────────────────────
@bp.get("/")
@login_required
def dashboard():
    return render_template("admin/dashboard.html", surveys=S.list_surveys(), MODES=S.MODES, STATUS=S.STATUS)


@bp.route("/surveys/new", methods=["GET", "POST"])
@login_required
def survey_new():
    from .presets import PRESETS
    if request.method == "POST":
        preset = PRESETS.get(request.form.get("preset", "blank"), PRESETS["blank"])
        title = request.form.get("title", "").strip() or preset["title"]
        mode = request.form.get("mode", preset["mode"])
        if mode not in S.MODES:
            mode = "roster"
        if not title:
            flash("설문 제목을 입력해 주세요.", "error")
        else:
            langs = request.form.getlist("languages")
            sid = S.create_survey(title, mode, langs, request.form.get("owner_dept", "").strip())
            for q in preset["questions"]:
                S.add_question(sid, q["qtype"], dict(q["text"]), [dict(o) for o in q["options"]],
                               q["required"], q["scale_points"])
            S.fill_translations(sid)  # 서식 제목도 9개 언어로
            audit(_user(), "설문 생성", f"{title} ({preset['name']})")
            flash(f"'{preset['name']}' 서식으로 설문을 만들었습니다. 문항을 확인하고 고쳐 쓰세요."
                  if preset["questions"] else "설문을 만들었습니다. 문항을 추가하세요.", "ok")
            return redirect(url_for("admin.survey_edit", sid=sid))
    return render_template("admin/survey_new.html", MODES=S.MODES, PRESETS=PRESETS)


@bp.route("/surveys/<int:sid>", methods=["GET", "POST"])
@login_required
def survey_edit(sid):
    s = _survey_or_404(sid)
    if request.method == "POST":
        langs = request.form.getlist("languages")
        title = {l: request.form.get(f"title_{l}", "").strip() for l in ["ko"] + langs}
        desc = {l: request.form.get(f"desc_{l}", "").strip() for l in ["ko"] + langs}
        if not title.get("ko"):
            flash("한국어 제목은 비울 수 없습니다.", "error")
        else:
            S.update_survey_meta(sid, title, desc, request.form.get("mode", s["mode"]), langs,
                                 request.form.get("closes_at", "").replace("T", " "),
                                 request.form.get("retention_days", 365), request.form.get("owner_dept", ""))
            S.fill_translations(sid)  # 언어를 새로 고르면 서식 문항 번역이 바로 들어간다
            flash("저장했습니다.", "ok")
        return redirect(url_for("admin.survey_edit", sid=sid))
    from .presets import BANK
    qs = S.load_questions(sid)
    n_rec = _n_recipients(sid)
    return render_template("admin/survey_edit.html", s=s, questions=qs, QTYPES=S.QTYPES, MODES=S.MODES,
                           STATUS=S.STATUS, has_responses=_n_responses(sid) > 0, BANK=BANK,
                           checks=S.checklist(s, qs, n_rec, bool(get_setting("smtp_host"))),
                           add_type=request.args.get("add", ""), missing_langs=S.missing_langs,
                           untranslated=[q["id"] for q in qs if S.missing_langs(q, s["languages"])])


def _n_recipients(sid):
    return get_db().execute("SELECT COUNT(*) FROM recipients WHERE survey_id = ?", (sid,)).fetchone()[0]


def _n_responses(sid):
    return get_db().execute("SELECT COUNT(*) FROM responses WHERE survey_id = ?", (sid,)).fetchone()[0]


def _question_from_form(s):
    qtype = request.form.get("qtype", "single")
    text = {l: request.form.get(f"text_{l}", "").strip() for l in s["languages"]}
    text = {k: v for k, v in text.items() if v}
    options = []
    if qtype in ("single", "multi"):
        per_lang = {l: [o.strip() for o in request.form.get(f"options_{l}", "").splitlines() if o.strip()]
                    for l in s["languages"]}
        count = len(per_lang.get("ko") or [])
        for i in range(count):
            options.append({l: per_lang[l][i] for l in s["languages"] if i < len(per_lang[l])})
    return qtype, text, options, bool(request.form.get("required")), int(request.form.get("scale_points") or 5)


@bp.post("/surveys/<int:sid>/questions")
@login_required
def question_add(sid):
    s = _survey_or_404(sid)
    qtype, text, options, req, pts = _question_from_form(s)
    if not text.get("ko"):
        flash("한국어 문항 내용을 입력해 주세요.", "error")
    elif qtype in ("single", "multi") and len(options) < 2:
        flash("객관식 문항은 선택지를 2개 이상 입력해 주세요 (한 줄에 하나).", "error")
    else:
        S.add_question(sid, qtype, text, options, req, pts)
        flash("문항을 추가했습니다.", "ok")
    return redirect(url_for("admin.survey_edit", sid=sid) + "#questions")


@bp.post("/surveys/<int:sid>/questions/bank")
@login_required
def question_bank(sid):
    from .presets import BANK
    s = _survey_or_404(sid)
    item = BANK.get(request.form.get("key", ""))
    if _n_responses(sid):
        flash("이미 응답이 있는 설문에는 문항을 더할 수 없습니다.", "error")
    elif item:
        q = item[1]
        text, options = dict(q["text"]), [dict(o) for o in q["options"]]
        S.add_question(sid, q["qtype"], text, options, q["required"], q["scale_points"])
        flash(f"'{item[0]}' 문항을 넣었습니다.", "ok")
    return redirect(url_for("admin.survey_edit", sid=sid) + "#questions")


@bp.post("/surveys/<int:sid>/translate")
@login_required
def survey_translate(sid):
    _survey_or_404(sid)
    n = S.fill_translations(sid)
    left = sum(1 for q in S.load_questions(sid) if S.missing_langs(q, S.load_survey(sid)["languages"]))
    msg = f"문항 {n}개에 번역을 채웠습니다." if n else "자동으로 채울 수 있는 번역이 없습니다."
    if left:
        msg += f" 직접 쓴 문항 {left}개는 [고치기] → 번역 넣기에서 직접 넣거나, 엑셀로 번역을 받아 올리세요."
    flash(msg, "ok" if n or not left else "error")
    return redirect(url_for("admin.survey_edit", sid=sid) + "#questions")


@bp.get("/surveys/<int:sid>/preview")
@login_required
def survey_preview(sid):
    """담당자용 미리보기: 학생 화면 그대로 보여 주되 제출은 되지 않는다."""
    from .i18n import LANGUAGES as LANGS, t
    s = _survey_or_404(sid)
    lang = request.args.get("lang") if request.args.get("lang") in s["languages"] else s["languages"][0]
    return render_template("public/survey.html", s=s, questions=S.load_questions(sid), lang=lang, t=t,
                           action=url_for("admin.survey_preview", sid=sid), errors=[], values={},
                           need_consent=s["mode"] in ("roster", "roster_anon"), LANGUAGES=LANGS, preview=True)


@bp.get("/surveys/<int:sid>/poster")
@login_required
def poster(sid):
    """공개 설문 안내문 (A4 한 장, QR 포함) — 게시판·강의실 화면용."""
    s = _survey_or_404(sid)
    return render_template("admin/poster.html", s=s, url=get_setting("base_url").rstrip("/") + "/s/" + s["public_code"],
                           school=get_setting("school_name"), n_questions=len(S.load_questions(sid)))


@bp.route("/surveys/<int:sid>/questions/<int:qid>", methods=["GET", "POST"])
@login_required
def question_edit(sid, qid):
    s = _survey_or_404(sid)
    q = next((q for q in S.load_questions(sid) if q["id"] == qid), None)
    if not q:
        return redirect(url_for("admin.survey_edit", sid=sid))
    if request.method == "POST":
        qtype, text, options, req, pts = _question_from_form(s)
        if _n_responses(sid) and (qtype != q["qtype"] or len(options) != len(q["options"])):
            flash("이미 응답이 있는 설문은 문항 유형과 선택지 개수를 바꿀 수 없습니다. 문구만 고칠 수 있습니다.", "error")
        elif not text.get("ko"):
            flash("한국어 문항 내용을 입력해 주세요.", "error")
        else:
            S.update_question(qid, qtype, text, options, req, pts)
            flash("문항을 고쳤습니다.", "ok")
            return redirect(url_for("admin.survey_edit", sid=sid) + "#questions")
    return render_template("admin/question_edit.html", s=s, q=q, QTYPES=S.QTYPES)


@bp.post("/surveys/<int:sid>/questions/<int:qid>/move")
@login_required
def question_move(sid, qid):
    S.move_question(sid, qid, -1 if request.form.get("dir") == "up" else 1)
    return redirect(url_for("admin.survey_edit", sid=sid) + "#questions")


@bp.post("/surveys/<int:sid>/questions/<int:qid>/delete")
@login_required
def question_delete(sid, qid):
    if _n_responses(sid):
        flash("이미 응답이 있는 설문의 문항은 지울 수 없습니다.", "error")
    else:
        db = get_db()
        db.execute("DELETE FROM questions WHERE id = ? AND survey_id = ?", (qid, sid))
        db.commit()
        flash("문항을 지웠습니다.", "ok")
    return redirect(url_for("admin.survey_edit", sid=sid) + "#questions")


@bp.get("/questions-template.xlsx")
@login_required
def questions_template():
    langs = request.args.get("langs", "ko,en").split(",")
    return send_file(io.BytesIO(excel_io.questions_template(langs)), download_name="문항표_양식.xlsx", as_attachment=True)


@bp.post("/surveys/<int:sid>/import")
@login_required
def questions_import(sid):
    s = _survey_or_404(sid)
    f = request.files.get("file")
    if not f:
        flash("파일을 골라 주세요.", "error")
        return redirect(url_for("admin.survey_edit", sid=sid))
    try:
        items = excel_io.read_questions(f)
    except Exception as e:
        flash(f"문항표를 읽지 못했습니다: {e}", "error")
        return redirect(url_for("admin.survey_edit", sid=sid))
    for it in items:
        S.add_question(sid, it["qtype"], it["text"], it["options"], it["required"], it["scale_points"])
    new_langs = {l for it in items for l in it["text"]} - set(s["languages"])
    if new_langs:
        S.update_survey_meta(sid, s["title"], s["description"], s["mode"], s["languages"] + sorted(new_langs),
                             s["closes_at"], s["retention_days"], s["owner_dept"])
    flash(f"문항 {len(items)}개를 불러왔습니다.", "ok")
    return redirect(url_for("admin.survey_edit", sid=sid) + "#questions")


@bp.post("/surveys/<int:sid>/status")
@login_required
def survey_status(sid):
    s = _survey_or_404(sid)
    new = request.form.get("status")
    if new == "open" and not S.load_questions(sid):
        flash("문항이 없는 설문은 시작할 수 없습니다.", "error")
    elif new in S.STATUS:
        db = get_db()
        db.execute("UPDATE surveys SET status = ? WHERE id = ?", (new, sid))
        if new == "closed" and not s["closes_at"]:
            db.execute("UPDATE surveys SET closes_at = datetime('now','localtime') WHERE id = ?", (sid,))
        db.commit()
        audit(_user(), f"설문 상태 변경: {S.STATUS[new]}", s["title"].get("ko", ""))
        flash(f"설문 상태를 '{S.STATUS[new]}'(으)로 바꿨습니다.", "ok")
    return redirect(request.referrer or url_for("admin.survey_edit", sid=sid))


@bp.post("/surveys/<int:sid>/duplicate")
@login_required
def survey_duplicate(sid):
    _survey_or_404(sid)
    new_id = S.duplicate_survey(sid)
    flash("설문을 복사했습니다. 제목과 기간을 고쳐서 사용하세요.", "ok")
    return redirect(url_for("admin.survey_edit", sid=new_id))


@bp.post("/surveys/<int:sid>/delete")
@login_required
def survey_delete(sid):
    s = _survey_or_404(sid)
    if request.form.get("confirm") != "삭제":
        flash("삭제하려면 확인란에 '삭제'라고 입력해 주세요.", "error")
        return redirect(url_for("admin.survey_edit", sid=sid))
    db = get_db()
    db.execute("DELETE FROM surveys WHERE id = ?", (sid,))
    db.commit()
    audit(_user(), "설문 삭제", s["title"].get("ko", ""))
    flash("설문을 삭제했습니다.", "ok")
    return redirect(url_for("admin.dashboard"))


# ── 명단·발송 ────────────────────────────────────
@bp.get("/surveys/<int:sid>/recipients")
@login_required
def recipients(sid):
    s = _survey_or_404(sid)
    db = get_db()
    rows = db.execute("SELECT * FROM recipients WHERE survey_id = ? ORDER BY id", (sid,)).fetchall()
    q = db.execute("""SELECT q.status, COUNT(*) AS n FROM mail_queue q JOIN recipients c ON c.id = q.recipient_id
                      WHERE c.survey_id = ? GROUP BY q.status""", (sid,)).fetchall()
    failed = db.execute("""SELECT c.email, q.error FROM mail_queue q JOIN recipients c ON c.id = q.recipient_id
                           WHERE c.survey_id = ? AND q.status = 'failed' ORDER BY q.id DESC LIMIT 10""", (sid,)).fetchall()
    from .mailer import _settings, build_message
    raw = db.execute("SELECT * FROM surveys WHERE id = ?", (sid,)).fetchone()
    sample = build_message(_settings(db), raw, {"name": "홍길동", "email": "student@example.ac.kr",
                                                "token": "(학생마다-다른-링크)"}, "invite")
    queue = {r["status"]: r["n"] for r in q}
    uninvited = sum(1 for r in rows if not r["invited_at"] and not r["responded_at"] and r["email"])
    pending_remind = sum(1 for r in rows if r["invited_at"] and not r["responded_at"] and r["email"])
    return render_template("admin/recipients.html", s=s, rows=rows, queue=queue,
                           failed=failed, rates=S.response_rates(sid), smtp=bool(get_setting("smtp_host")),
                           base_url=get_setting("base_url"), sample=sample, uninvited=uninvited,
                           pending_remind=pending_remind, no_email=sum(1 for r in rows if not r["email"]),
                           n_questions=len(S.load_questions(sid)))


@bp.get("/roster-template.xlsx")
@login_required
def roster_template():
    return send_file(io.BytesIO(excel_io.roster_template()), download_name="명단_양식.xlsx", as_attachment=True)


@bp.post("/surveys/<int:sid>/recipients/upload")
@login_required
def recipients_upload(sid):
    s = _survey_or_404(sid)
    f = request.files.get("file")
    try:
        rows = excel_io.read_roster(f) if f else []
    except Exception as e:
        flash(f"명단을 읽지 못했습니다: {e}", "error")
        return redirect(url_for("admin.recipients", sid=sid))
    added, skipped = S.add_recipients(sid, rows)
    audit(_user(), "명단 업로드", f"{s['title'].get('ko', '')}: {added}명 추가")
    flash(f"{added}명을 추가했습니다." + (f" (이미 있는 학번 {skipped}명은 건너뜀)" if skipped else ""), "ok")
    return redirect(url_for("admin.recipients", sid=sid))


@bp.post("/surveys/<int:sid>/recipients/clear")
@login_required
def recipients_clear(sid):
    db = get_db()
    db.execute("DELETE FROM recipients WHERE survey_id = ? AND responded_at IS NULL", (sid,))
    db.commit()
    flash("응답하지 않은 학생을 명단에서 지웠습니다.", "ok")
    return redirect(url_for("admin.recipients", sid=sid))


@bp.post("/surveys/<int:sid>/send")
@login_required
def send(sid):
    s = _survey_or_404(sid)
    if s["status"] != "open":
        flash("설문을 '진행 중'으로 바꾼 뒤 발송할 수 있습니다.", "error")
        return redirect(url_for("admin.recipients", sid=sid))
    kind = "remind" if request.form.get("kind") == "remind" else "invite"
    n = enqueue(get_db(), sid, kind)
    audit(_user(), "메일 발송 예약", f"{s['title'].get('ko', '')}: {kind} {n}건")
    flash(f"{n}명에게 {'재발송' if kind == 'remind' else '안내 메일'}을 예약했습니다. 발송 한도에 맞춰 차례로 보냅니다.", "ok")
    return redirect(url_for("admin.recipients", sid=sid))


@bp.get("/surveys/<int:sid>/recipients.xlsx")
@login_required
def recipients_export(sid):
    s = _survey_or_404(sid)
    if s["mode"] == "public":
        return redirect(url_for("admin.recipients", sid=sid))
    return send_file(io.BytesIO(excel_io.export_recipients(sid)), download_name=f"응답현황_{sid}.xlsx", as_attachment=True)


@bp.get("/surveys/<int:sid>/links.xlsx")
@login_required
def links_export(sid):
    """학생별 개인 링크 목록 (LMS 쪽지·문자 등 다른 경로로 보낼 때)."""
    from openpyxl import Workbook
    s = _survey_or_404(sid)
    base = get_setting("base_url").rstrip("/")
    wb = Workbook()
    ws = wb.active
    ws.append(["학번", "이름", "이메일", "개인 링크"])
    for r in get_db().execute("SELECT * FROM recipients WHERE survey_id = ? ORDER BY id", (sid,)):
        ws.append([r["student_no"], r["name"], r["email"], f"{base}/r/{r['token']}"])
    buf = io.BytesIO()
    wb.save(buf)
    audit(_user(), "개인 링크 목록 내려받기", s["title"].get("ko", ""))
    return send_file(io.BytesIO(buf.getvalue()), download_name=f"개인링크_{sid}.xlsx", as_attachment=True)


@bp.get("/surveys/<int:sid>/qr.png")
@login_required
def qr(sid):
    s = _survey_or_404(sid)
    url = get_setting("base_url").rstrip("/") + "/s/" + s["public_code"]
    img = qrcode.make(url, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(buf.getvalue(), mimetype="image/png",
                    headers={"Content-Disposition": f"inline; filename=survey_{sid}_qr.png"})


# ── 결과 ─────────────────────────────────────────
@bp.get("/surveys/<int:sid>/results")
@login_required
def results(sid):
    s = _survey_or_404(sid)
    qs = S.load_questions(sid)
    seg_col = request.args.get("seg") or None
    seg_val = request.args.get("val")
    anon = s["mode"] in ("public", "roster_anon")
    st = S.question_stats(s, qs, seg_col, seg_val if seg_col else None)
    hidden = anon and seg_col and st["n"] < MIN_GROUP
    seg_opts = {c: S.segment_values(sid, c) for c in S.SEGMENTS}
    cmp_col = request.args.get("cmp") or next((c for c in ("dept", "nationality", "grade", "lang")
                                               if len(seg_opts.get(c, [])) > 1), None)
    compare = S.compare_groups(s, qs, cmp_col, MIN_GROUP if anon else 0) if cmp_col and not seg_col else {}
    return render_template("admin/results.html", s=s, st=st, rates=S.response_rates(sid), seg_col=seg_col,
                           compare=compare, cmp_col=cmp_col, SEGMENTS=S.SEGMENTS,
                           seg_val=seg_val, seg_opts=seg_opts, hidden=hidden, MIN_GROUP=MIN_GROUP,
                           print_mode=request.args.get("print") == "1", school=get_setting("school_name"),
                           now=time.strftime("%Y-%m-%d %H:%M"))


@bp.get("/surveys/<int:sid>/results.xlsx")
@login_required
def results_export(sid):
    s = _survey_or_404(sid)
    data = excel_io.export_results(s, S.load_questions(sid), hide_identity=s["mode"] != "roster")
    audit(_user(), "결과 내려받기", s["title"].get("ko", ""))
    return send_file(io.BytesIO(data), download_name=f"설문결과_{sid}.xlsx", as_attachment=True)


# ── 설정 ─────────────────────────────────────────
@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        for key in DEFAULT_SETTINGS:
            if key == "smtp_password" and not request.form.get(key):
                continue  # 비워 두면 기존 비밀번호 유지
            if key in request.form:
                set_setting(key, request.form.get(key, "").strip())
        audit(_user(), "설정 변경")
        flash("설정을 저장했습니다.", "ok")
        return redirect(url_for("admin.settings"))
    vals = {k: get_setting(k) for k in DEFAULT_SETTINGS}
    admins = get_db().execute("SELECT username, name, created_at FROM admins ORDER BY id").fetchall()
    logs = get_db().execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 30").fetchall()
    return render_template("admin/settings.html", v=vals, admins=admins, logs=logs)


@bp.route("/license", methods=["GET", "POST"])
@login_required
def license():
    from . import licensing as L
    data_dir = current_app.config["DATA_DIR"]
    if request.method == "POST":
        try:
            info = L.install_key(data_dir, request.form.get("key", ""))
        except L.KeyError_ as e:
            flash(str(e), "error")
        else:
            audit(_user(), "제품 키 등록", info["school"])
            flash(f"제품 키를 등록했습니다: {info['school']}"
                  + (f" ({info['expires']}까지)" if info["expires"] else " (기한 없음)"), "ok")
            return redirect(url_for("admin.license"))
    return render_template("admin/license.html", st=L.status(data_dir), lic=L.status(data_dir),
                           TRIAL_DAYS=L.TRIAL_DAYS)


@bp.post("/settings/test-mail")
@login_required
def test_mail():
    from email.message import EmailMessage
    from pathlib import Path
    from flask import current_app
    from .mailer import _send, _settings
    to = request.form.get("to", "").strip()
    s = _settings(get_db())
    msg = EmailMessage()
    msg["Subject"] = "[설문 프로그램] 메일 발송 시험"
    msg["From"] = s["mail_from"] or s["smtp_user"] or "survey@localhost"
    msg["To"] = to
    msg.set_content("메일 설정이 정상입니다.")
    try:
        _send(s, msg, Path(current_app.config["DATA_DIR"]))
        flash(f"{to}(으)로 시험 메일을 보냈습니다." if s.get("smtp_host") else
              "메일 서버가 설정되지 않아 data/outbox 폴더에 저장했습니다.", "ok")
    except Exception as e:
        flash(f"발송 실패: {e}", "error")
    return redirect(url_for("admin.settings"))


@bp.post("/settings/admins")
@login_required
def add_admin():
    u = request.form.get("username", "").strip()
    p = request.form.get("password", "")
    if len(u) < 3 or len(p) < 8:
        flash("아이디는 3자 이상, 비밀번호는 8자 이상이어야 합니다.", "error")
    else:
        db = get_db()
        try:
            db.execute("INSERT INTO admins (username, pw_hash, name) VALUES (?,?,?)",
                       (u, generate_password_hash(p), request.form.get("name", "").strip()))
            db.commit()
            audit(_user(), "담당자 계정 추가", u)
            flash(f"담당자 '{u}' 계정을 만들었습니다.", "ok")
        except Exception:
            flash("이미 있는 아이디입니다.", "error")
    return redirect(url_for("admin.settings"))


@bp.post("/settings/password")
@login_required
def change_password():
    db = get_db()
    row = db.execute("SELECT * FROM admins WHERE username = ?", (_user(),)).fetchone()
    if not row or not check_password_hash(row["pw_hash"], request.form.get("current", "")):
        flash("현재 비밀번호가 맞지 않습니다.", "error")
    elif len(request.form.get("new", "")) < 8:
        flash("새 비밀번호는 8자 이상이어야 합니다.", "error")
    else:
        db.execute("UPDATE admins SET pw_hash = ? WHERE id = ?", (generate_password_hash(request.form["new"]), row["id"]))
        db.commit()
        audit(_user(), "비밀번호 변경")
        flash("비밀번호를 바꿨습니다.", "ok")
    return redirect(url_for("admin.settings"))
