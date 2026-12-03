"""설문·문항·응답 처리 로직 (화면과 분리)."""
import json
import secrets
from collections import Counter, defaultdict

from .db import get_db, jload

QTYPES = {
    "single": "객관식(하나 선택)",
    "multi": "객관식(여러 개 선택)",
    "scale": "척도(5·7점)",
    "short": "단답형",
    "long": "서술형",
}
MODES = {
    "roster": "학생별 개인 링크 (응답 여부 확인)",
    "roster_anon": "개인 링크 + 익명 분리 (응답 여부만 확인)",
    "public": "공개 링크·QR (완전 익명)",
}
STATUS = {"draft": "준비 중", "open": "진행 중", "closed": "마감"}


def new_code(nbytes=6) -> str:
    return secrets.token_urlsafe(nbytes).replace("-", "x").replace("_", "y")


# ── 조회 ─────────────────────────────────────────
def load_survey(sid: int):
    row = get_db().execute("SELECT * FROM surveys WHERE id = ?", (sid,)).fetchone()
    return _survey(row) if row else None


def load_survey_by_code(code: str):
    row = get_db().execute("SELECT * FROM surveys WHERE public_code = ?", (code,)).fetchone()
    return _survey(row) if row else None


def _survey(row) -> dict:
    s = dict(row)
    s["title"] = jload(s["title"], {})
    s["description"] = jload(s["description"], {})
    s["languages"] = jload(s["languages"], ["ko"]) or ["ko"]
    return s


def load_questions(sid: int) -> list:
    rows = get_db().execute("SELECT * FROM questions WHERE survey_id = ? ORDER BY position, id", (sid,)).fetchall()
    out = []
    for r in rows:
        q = dict(r)
        q["text"] = jload(q["text"], {})
        q["options"] = jload(q["options"], [])
        out.append(q)
    return out


def list_surveys():
    db = get_db()
    rows = db.execute("""
        SELECT s.*,
          (SELECT COUNT(*) FROM responses r WHERE r.survey_id = s.id) AS n_responses,
          (SELECT COUNT(*) FROM recipients c WHERE c.survey_id = s.id) AS n_recipients,
          (SELECT COUNT(*) FROM recipients c WHERE c.survey_id = s.id AND c.responded_at IS NOT NULL) AS n_responded,
          (SELECT COUNT(*) FROM questions q WHERE q.survey_id = s.id) AS n_questions
        FROM surveys s ORDER BY s.id DESC""").fetchall()
    out = []
    for r in rows:
        s = _survey(r)
        s["rate"] = round(100 * s["n_responded"] / s["n_recipients"], 1) if s["n_recipients"] else None
        out.append(s)
    return out


# ── 생성·수정 ────────────────────────────────────
def create_survey(title_ko: str, mode: str, languages: list, owner_dept="") -> int:
    db = get_db()
    langs = ["ko"] + [l for l in languages if l != "ko"]
    cur = db.execute(
        "INSERT INTO surveys (title, description, mode, languages, public_code, owner_dept) VALUES (?,?,?,?,?,?)",
        (json.dumps({"ko": title_ko}, ensure_ascii=False), "{}", mode,
         json.dumps(langs), new_code(), owner_dept))
    db.commit()
    return cur.lastrowid


def update_survey_meta(sid, title: dict, description: dict, mode, languages, closes_at, retention_days, owner_dept):
    db = get_db()
    langs = ["ko"] + [l for l in languages if l != "ko"]
    db.execute("""UPDATE surveys SET title=?, description=?, mode=?, languages=?, closes_at=?,
                  retention_days=?, owner_dept=? WHERE id=?""",
               (json.dumps(title, ensure_ascii=False), json.dumps(description, ensure_ascii=False),
                mode, json.dumps(langs), closes_at or None, int(retention_days or 365), owner_dept, sid))
    db.commit()


def add_question(sid, qtype, text: dict, options: list, required=True, scale_points=5) -> int:
    db = get_db()
    pos = db.execute("SELECT COALESCE(MAX(position), 0) + 1 FROM questions WHERE survey_id = ?", (sid,)).fetchone()[0]
    cur = db.execute(
        "INSERT INTO questions (survey_id, position, qtype, required, text, options, scale_points) VALUES (?,?,?,?,?,?,?)",
        (sid, pos, qtype, 1 if required else 0, json.dumps(text, ensure_ascii=False),
         json.dumps(options, ensure_ascii=False), int(scale_points)))
    db.commit()
    return cur.lastrowid


def update_question(qid, qtype, text, options, required, scale_points):
    db = get_db()
    db.execute("UPDATE questions SET qtype=?, text=?, options=?, required=?, scale_points=? WHERE id=?",
               (qtype, json.dumps(text, ensure_ascii=False), json.dumps(options, ensure_ascii=False),
                1 if required else 0, int(scale_points), qid))
    db.commit()


def move_question(sid, qid, direction: int):
    qs = load_questions(sid)
    ids = [q["id"] for q in qs]
    if qid not in ids:
        return
    i = ids.index(qid)
    j = i + direction
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]
    db = get_db()
    for pos, q in enumerate(ids, start=1):
        db.execute("UPDATE questions SET position = ? WHERE id = ?", (pos, q))
    db.commit()


def duplicate_survey(sid) -> int:
    s = load_survey(sid)
    db = get_db()
    title = dict(s["title"])
    title["ko"] = (title.get("ko") or "") + " (복사본)"
    cur = db.execute(
        "INSERT INTO surveys (title, description, mode, languages, public_code, retention_days, owner_dept) VALUES (?,?,?,?,?,?,?)",
        (json.dumps(title, ensure_ascii=False), json.dumps(s["description"], ensure_ascii=False), s["mode"],
         json.dumps(s["languages"]), new_code(), s["retention_days"], s["owner_dept"]))
    new_id = cur.lastrowid
    for q in load_questions(sid):
        db.execute(
            "INSERT INTO questions (survey_id, position, qtype, required, text, options, scale_points) VALUES (?,?,?,?,?,?,?)",
            (new_id, q["position"], q["qtype"], q["required"], json.dumps(q["text"], ensure_ascii=False),
             json.dumps(q["options"], ensure_ascii=False), q["scale_points"]))
    db.commit()
    return new_id


# ── 명단 ─────────────────────────────────────────
def add_recipients(sid, rows: list) -> tuple:
    """rows: dict(student_no, name, dept, grade, nationality, email). 같은 학번은 건너뛴다."""
    db = get_db()
    existing = {r[0] for r in db.execute("SELECT student_no FROM recipients WHERE survey_id = ?", (sid,))}
    added = skipped = 0
    for r in rows:
        key = (r.get("student_no") or "").strip()
        if key and key in existing:
            skipped += 1
            continue
        db.execute("""INSERT INTO recipients (survey_id, student_no, name, dept, grade, nationality, email, token)
                      VALUES (?,?,?,?,?,?,?,?)""",
                   (sid, key, r.get("name", "").strip(), r.get("dept", "").strip(), str(r.get("grade", "")).strip(),
                    r.get("nationality", "").strip(), r.get("email", "").strip(), secrets.token_urlsafe(18)))
        existing.add(key)
        added += 1
    db.commit()
    return added, skipped


# ── 응답 ─────────────────────────────────────────
def parse_answers(questions, form) -> tuple:
    """폼 값을 문항별 값으로 바꾸고 필수 누락 문항 id 목록을 돌려준다."""
    values, missing = {}, []
    for q in questions:
        key = f"q{q['id']}"
        if q["qtype"] == "multi":
            picked = [v for v in form.getlist(key) if v.isdigit() and int(v) < len(q["options"])]
            val = json.dumps([int(v) for v in picked]) if picked else ""
        elif q["qtype"] == "single":
            v = form.get(key, "")
            val = v if v.isdigit() and int(v) < len(q["options"]) else ""
        elif q["qtype"] == "scale":
            v = form.get(key, "")
            val = v if v.isdigit() and 1 <= int(v) <= int(q["scale_points"]) else ""
        else:
            val = (form.get(key) or "").strip()[:5000]
        if val:
            values[q["id"]] = val
        elif q["required"]:
            missing.append(q["id"])
    return values, missing


def save_response(survey, values: dict, lang: str, recipient=None, started_at=None) -> int:
    db = get_db()
    anon = survey["mode"] in ("public", "roster_anon")
    rid = None if anon or recipient is None else recipient["id"]
    seg = recipient or {}
    # 익명 분리 모드라도 학과·학년·국적 같은 집단 정보는 통계용으로 남긴다(개인 식별 불가 수준).
    cur = db.execute("""INSERT INTO responses (survey_id, recipient_id, lang, dept, grade, nationality, started_at)
                        VALUES (?,?,?,?,?,?,?)""",
                     (survey["id"], rid, lang, seg.get("dept", "") if seg else "", seg.get("grade", "") if seg else "",
                      seg.get("nationality", "") if seg else "", started_at))
    resp_id = cur.lastrowid
    for qid, val in values.items():
        db.execute("INSERT INTO answers (response_id, question_id, value) VALUES (?,?,?)", (resp_id, qid, val))
    if recipient is not None:
        db.execute("UPDATE recipients SET responded_at = datetime('now','localtime') WHERE id = ?", (recipient["id"],))
    db.commit()
    return resp_id


# ── 통계 ─────────────────────────────────────────
def response_rates(sid) -> dict:
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM recipients WHERE survey_id = ?", (sid,)).fetchone()[0]
    done = db.execute("SELECT COUNT(*) FROM recipients WHERE survey_id = ? AND responded_at IS NOT NULL", (sid,)).fetchone()[0]
    groups = {}
    for col, label in (("dept", "학과"), ("grade", "학년"), ("nationality", "국적")):
        rows = db.execute(f"""SELECT {col} AS k, COUNT(*) AS n, SUM(responded_at IS NOT NULL) AS d
                              FROM recipients WHERE survey_id = ? GROUP BY {col}
                              ORDER BY {"k" if col == "grade" else "n DESC"}""", (sid,)).fetchall()
        items = [{"key": r["k"] or "(미입력)", "n": r["n"], "d": r["d"] or 0,
                  "rate": round(100 * (r["d"] or 0) / r["n"], 1) if r["n"] else 0} for r in rows]
        if len(items) > 1 or (items and items[0]["key"] != "(미입력)"):
            groups[label] = items
    return {"total": total, "done": done, "rate": round(100 * done / total, 1) if total else None, "groups": groups}


def question_stats(survey, questions, segment_col=None, segment_val=None) -> dict:
    db = get_db()
    sql = "SELECT id, lang, dept, grade, nationality FROM responses WHERE survey_id = ?"
    params = [survey["id"]]
    if segment_col in ("dept", "grade", "nationality", "lang") and segment_val is not None:
        sql += f" AND {segment_col} = ?"
        params.append(segment_val)
    resp = db.execute(sql, params).fetchall()
    resp_ids = [r["id"] for r in resp]
    by_q = defaultdict(list)
    if resp_ids:
        qmarks = ",".join("?" * len(resp_ids))
        for a in db.execute(f"SELECT question_id, value FROM answers WHERE response_id IN ({qmarks})", resp_ids):
            by_q[a["question_id"]].append(a["value"])

    out = {"n": len(resp_ids), "by_lang": Counter(r["lang"] for r in resp), "questions": []}
    for q in questions:
        vals = by_q.get(q["id"], [])
        item = {"q": q, "n": len(vals)}
        if q["qtype"] in ("single", "multi"):
            cnt = Counter()
            for v in vals:
                picks = jload(v, []) if q["qtype"] == "multi" else [int(v)]
                for p in picks:
                    cnt[int(p)] += 1
            base = len(vals) or 1
            item["rows"] = [{"label": q["options"][i].get("ko") or next(iter(q["options"][i].values()), ""),
                             "count": cnt.get(i, 0), "pct": round(100 * cnt.get(i, 0) / base, 1)}
                            for i in range(len(q["options"]))]
        elif q["qtype"] == "scale":
            nums = [int(v) for v in vals if v.isdigit()]
            cnt = Counter(nums)
            base = len(nums) or 1
            item["rows"] = [{"label": str(i), "count": cnt.get(i, 0), "pct": round(100 * cnt.get(i, 0) / base, 1)}
                            for i in range(1, int(q["scale_points"]) + 1)]
            if nums:
                mean = sum(nums) / len(nums)
                var = sum((x - mean) ** 2 for x in nums) / len(nums)
                item["mean"] = round(mean, 2)
                item["sd"] = round(var ** 0.5, 2)
        else:
            item["texts"] = vals
        out["questions"].append(item)
    return out


def segment_values(sid, col) -> list:
    if col not in ("dept", "grade", "nationality", "lang"):
        return []
    rows = get_db().execute(f"SELECT DISTINCT {col} FROM responses WHERE survey_id = ? AND {col} != '' ORDER BY 1",
                            (sid,)).fetchall()
    return [r[0] for r in rows]
