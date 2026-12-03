"""설문·문항·응답 처리 로직 (화면과 분리)."""
import json
import re
import secrets
from collections import Counter, defaultdict
from datetime import date, datetime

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
          (SELECT COUNT(*) FROM recipients c WHERE c.survey_id = s.id AND c.invited_at IS NULL
             AND c.responded_at IS NULL AND c.email != '') AS n_uninvited,
          (SELECT COUNT(*) FROM questions q WHERE q.survey_id = s.id) AS n_questions
        FROM surveys s ORDER BY s.id DESC""").fetchall()
    out = []
    for r in rows:
        s = _survey(r)
        s["rate"] = round(100 * s["n_responded"] / s["n_recipients"], 1) if s["n_recipients"] else None
        s["next"] = next_action(s)
        s["dday"] = dday(s["closes_at"])
        out.append(s)
    return out


def dday(closes_at):
    """마감까지 남은 날 수 (오늘 마감 0, 지났으면 음수). 마감일이 없으면 None."""
    if not closes_at:
        return None
    try:
        end = datetime.fromisoformat(closes_at[:16]).date()
    except ValueError:
        return None
    return (end - date.today()).days


def next_action(s) -> dict:
    """설문 목록에서 보여 줄 '다음에 할 일' 한 가지. endpoint는 admin 블루프린트 이름."""
    roster = s["mode"] != "public"
    if s["status"] == "draft":
        if not s["n_questions"]:
            return {"label": "문항 만들기", "endpoint": "admin.survey_edit", "hint": "아직 문항이 없습니다"}
        if roster and not s["n_recipients"]:
            return {"label": "명단 올리기", "endpoint": "admin.recipients", "hint": "보낼 학생 명단이 필요합니다"}
        return {"label": "점검하고 시작하기", "endpoint": "admin.survey_edit", "hint": "준비가 끝났습니다"}
    if s["status"] == "open":
        if roster and not s["n_recipients"]:
            return {"label": "명단 올리기", "endpoint": "admin.recipients", "hint": "명단이 비어 있습니다"}
        if roster and s["n_uninvited"] and not s["n_responses"]:
            return {"label": "안내 보내기", "endpoint": "admin.recipients", "hint": "안내하지 않은 학생이 있습니다"}
        if not roster:
            return {"label": "링크·QR 보기", "endpoint": "admin.recipients", "hint": "링크를 게시하세요"}
        return {"label": "응답 현황", "endpoint": "admin.results", "hint": ""}
    return {"label": "결과 보기", "endpoint": "admin.results", "hint": ""}


def missing_langs(q, languages) -> list:
    """문항(문구·선택지)에 번역이 빠진 언어."""
    parts = [q["text"]] + list(q["options"])
    return [l for l in languages if any(not (p.get(l) or "").strip() for p in parts)]


def fill_translations(sid) -> int:
    """서식·자주 쓰는 문항과 같은 문구면 빈 번역을 채운다. 담당자가 쓴 번역은 그대로 둔다. 채운 문항 수를 돌려준다."""
    from . import presets  # noqa: F401  (번역표 KO_TO_EN 채우기)
    from .translations import complete
    db, n = get_db(), 0
    for q in load_questions(sid):
        text = complete(q["text"])
        options = [complete(o) for o in q["options"]]
        if text != q["text"] or options != q["options"]:
            db.execute("UPDATE questions SET text=?, options=? WHERE id=?",
                       (json.dumps(text, ensure_ascii=False), json.dumps(options, ensure_ascii=False), q["id"]))
            n += 1
    s = load_survey(sid)
    title = complete(s["title"])
    if title != s["title"]:
        db.execute("UPDATE surveys SET title=? WHERE id=?", (json.dumps(title, ensure_ascii=False), sid))
    db.commit()
    return n


def checklist(s, questions, n_recipients: int, smtp: bool) -> list:
    """설문 시작 전 점검표. 각 항목: ok(True/False/None=선택), label, hint."""
    items = [{"ok": bool(questions), "label": f"문항 {len(questions)}개" if questions else "문항이 없습니다",
              "hint": "" if questions else "문항을 하나 이상 넣어야 시작할 수 있습니다.", "must": True}]
    if len(s["languages"]) > 1:
        missing = sum(1 for q in questions if missing_langs(q, s["languages"]))
        items.append({"ok": missing == 0 if questions else None,
                      "label": "번역 완료" if not missing else f"번역이 빠진 문항 {missing}개",
                      "hint": "" if not missing else "[번역 자동 채우기]를 누르세요. 직접 쓴 문항은 번역을 넣어야 하며, 빠진 언어에는 영어(없으면 한국어)가 보입니다.",
                      "must": False})
    items.append({"ok": bool(s["closes_at"]), "label": f"마감 {s['closes_at'][:16]}" if s["closes_at"] else "마감 일시 없음",
                  "hint": "" if s["closes_at"] else "정하지 않으면 직접 [설문 마감]을 누를 때까지 열려 있습니다.",
                  "must": False})
    if s["mode"] != "public":
        items.append({"ok": n_recipients > 0, "label": f"명단 {n_recipients}명" if n_recipients else "명단이 없습니다",
                      "hint": "" if n_recipients else "[보내기]에서 학생 명단 엑셀을 올리세요.", "must": False})
        items.append({"ok": smtp, "label": "학교 메일 서버 연결됨" if smtp else "메일 서버 미설정",
                      "hint": "" if smtp else "메일 대신 개인 링크 엑셀로 LMS·문자 발송을 할 수 있습니다.",
                      "must": False})
    return items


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


SEGMENTS = {"dept": "학과", "grade": "학년", "nationality": "국적", "lang": "응답 언어"}


def _filtered_responses(survey, segment_col=None, segment_val=None):
    sql = "SELECT id, lang, dept, grade, nationality, started_at, submitted_at FROM responses WHERE survey_id = ?"
    params = [survey["id"]]
    if segment_col in SEGMENTS and segment_val is not None:
        sql += f" AND {segment_col} = ?"
        params.append(segment_val)
    return get_db().execute(sql, params).fetchall()


def _answers_by_question(resp_ids) -> dict:
    by_q = defaultdict(list)
    if resp_ids:
        db = get_db()
        for k in range(0, len(resp_ids), 900):  # SQLite 변수 개수 제한
            chunk = resp_ids[k:k + 900]
            qmarks = ",".join("?" * len(chunk))
            for a in db.execute(f"SELECT question_id, value FROM answers WHERE response_id IN ({qmarks})", chunk):
                by_q[a["question_id"]].append(a["value"])
    return by_q


def _scale_summary(nums, points) -> dict:
    """평균, 표준편차, 긍정 비율(상위 2점), 부정 비율(하위 2점), 100점 환산."""
    n = len(nums)
    mean = sum(nums) / n
    var = sum((x - mean) ** 2 for x in nums) / n
    return {"mean": round(mean, 2), "sd": round(var ** 0.5, 2),
            "top2": round(100 * sum(1 for x in nums if x >= points - 1) / n, 1),
            "bottom2": round(100 * sum(1 for x in nums if x <= 2) / n, 1),
            "score100": round((mean - 1) / (points - 1) * 100, 1)}


def question_stats(survey, questions, segment_col=None, segment_val=None) -> dict:
    resp = _filtered_responses(survey, segment_col, segment_val)
    resp_ids = [r["id"] for r in resp]
    by_q = _answers_by_question(resp_ids)

    out = {"n": len(resp_ids), "by_lang": Counter(r["lang"] for r in resp), "questions": [],
           "trend": response_trend(resp), "minutes": median_minutes(resp)}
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
                item.update(_scale_summary(nums, int(q["scale_points"])))
        else:
            item["texts"] = vals
            item["keywords"] = keywords(vals)
        out["questions"].append(item)

    # 척도 문항 한눈에 보기: 100점 환산 점수 높은 순
    scored = [(i, it) for i, it in enumerate(out["questions"], 1) if "score100" in it]
    out["scale_overview"] = sorted(({"no": i, "text": it["q"]["text"].get("ko", ""), "score100": it["score100"],
                                     "mean": it["mean"], "points": it["q"]["scale_points"], "top2": it["top2"]}
                                    for i, it in scored), key=lambda x: -x["score100"])
    out["overall100"] = (round(sum(x["score100"] for x in out["scale_overview"]) / len(out["scale_overview"]), 1)
                         if out["scale_overview"] else None)
    return out


def response_trend(resp) -> list:
    """날짜별 응답 수 (첫 응답일부터 마지막 응답일까지, 빈 날 포함, 최대 60일)."""
    days = Counter((r["submitted_at"] or "")[:10] for r in resp if r["submitted_at"])
    if not days:
        return []
    try:
        start = date.fromisoformat(min(days))
        end = date.fromisoformat(max(days))
    except ValueError:
        return []
    out = []
    d = start
    while d <= end and len(out) < 60:
        out.append({"day": d.isoformat(), "n": days.get(d.isoformat(), 0)})
        d = date.fromordinal(d.toordinal() + 1)
    peak = max(x["n"] for x in out) or 1
    for x in out:
        x["pct"] = round(100 * x["n"] / peak)
    return out


def median_minutes(resp):
    """응답에 걸린 시간의 중앙값(분). 1분 미만은 1분으로 본다. 2시간 넘는 값은 창을 열어 둔 것으로 보고 뺀다."""
    mins = []
    for r in resp:
        try:
            a = datetime.fromisoformat(r["started_at"])
            b = datetime.fromisoformat(r["submitted_at"])
        except (TypeError, ValueError):
            continue
        m = (b - a).total_seconds() / 60
        if 0 <= m <= 120:
            mins.append(max(1, round(m)))
    if not mins:
        return None
    mins.sort()
    return mins[len(mins) // 2]


# 간이 낱말 분석: 형태소 분석기 없이 조사·어미를 떼어 내고 응답 몇 건에 나왔는지 센다.
_JOSA = sorted(["으로는", "에서는", "에게는", "이라는", "이라고", "에서", "에게", "으로", "까지", "부터", "보다", "처럼",
                "하고", "이랑", "한테", "께서", "입니다", "습니다", "합니다", "해요", "했다", "하다", "해서", "하게",
                "하는", "했던", "되는", "되어", "됐으면", "었으면", "으면", "는데", "지만", "은", "는", "이", "가",
                "을", "를", "에", "의", "도", "로", "와", "과", "만", "요", "고", "다"], key=len, reverse=True)
_STOP = {"있다", "없다", "있었", "없었", "같다", "같아", "너무", "정말", "진짜", "그리고", "그냥", "조금", "많이", "매우",
         "좋겠", "좋았", "생각", "때문", "그래", "그런", "이런", "저는", "제가", "우리", "것이", "하면", "있으",
         "the", "and", "for", "was", "are", "with", "that", "this", "very", "more", "have", "not", "you", "would",
         "could", "should", "주세", "주면", "해주", "좋겠어", "했으면", "있었으면", "싶어", "싶습니", "느려", "많았으면", "there", "they", "like", "really", "some", "about", "it's", "i'm"}


def _stem(tok: str) -> str:
    if re.fullmatch(r"[가-힣]+", tok):
        for j in _JOSA:
            if tok.endswith(j) and len(tok) - len(j) >= 2:
                return tok[:-len(j)]
    return tok.lower()


def keywords(texts, top=12) -> list:
    df = Counter()
    for t in texts:
        toks = {_stem(w) for w in re.findall(r"[가-힣]{2,}|[A-Za-z][A-Za-z']{2,}", t or "")}
        df.update(w for w in toks if len(w) >= 2 and w not in _STOP)
    min_n = 2 if len(texts) >= 5 else 1
    return [{"word": w, "n": n} for w, n in df.most_common(top) if n >= min_n]


def compare_groups(survey, questions, col, min_n=0) -> dict:
    """집단별(학과·학년·국적·응답 언어) 척도 문항 평균 비교표. 응답이 min_n 미만인 집단은 값을 가린다."""
    if col not in SEGMENTS:
        return {}
    scale_qs = [q for q in questions if q["qtype"] == "scale"]
    if not scale_qs:
        return {}
    db = get_db()
    groups = db.execute(f"SELECT {col} AS k, COUNT(*) AS n FROM responses WHERE survey_id = ? AND {col} != '' "
                        f"GROUP BY {col} ORDER BY {'k' if col == 'grade' else 'n DESC'}", (survey["id"],)).fetchall()
    rows = []
    for g in groups[:20]:
        hidden = g["n"] < min_n
        cells = []
        if not hidden:
            ids = [r[0] for r in db.execute(f"SELECT id FROM responses WHERE survey_id = ? AND {col} = ?",
                                            (survey["id"], g["k"]))]
            by_q = _answers_by_question(ids)
            for q in scale_qs:
                nums = [int(v) for v in by_q.get(q["id"], []) if v.isdigit()]
                cells.append(round(sum(nums) / len(nums), 2) if nums else None)
        rows.append({"key": g["k"], "n": g["n"], "hidden": hidden, "cells": cells})
    # 전체 평균 대비 높고 낮음 표시용
    overall = []
    all_by_q = _answers_by_question([r[0] for r in db.execute("SELECT id FROM responses WHERE survey_id = ?",
                                                               (survey["id"],))])
    for q in scale_qs:
        nums = [int(v) for v in all_by_q.get(q["id"], []) if v.isdigit()]
        overall.append(round(sum(nums) / len(nums), 2) if nums else None)
    return {"label": SEGMENTS[col], "questions": scale_qs, "rows": rows, "overall": overall}


def segment_values(sid, col) -> list:
    if col not in SEGMENTS:
        return []
    rows = get_db().execute(f"SELECT DISTINCT {col} FROM responses WHERE survey_id = ? AND {col} != '' ORDER BY 1",
                            (sid,)).fetchall()
    return [r[0] for r in rows]
