"""엑셀 입출력: 명단 업로드, 문항표 업로드, 결과 내려받기."""
import io
import json

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .db import get_db, jload
from .i18n import LANGUAGES

HEADER_FILL = PatternFill("solid", fgColor="0B2545")
HEADER_FONT = Font(color="FFFFFF", bold=True)

ROSTER_COLS = [("student_no", "학번"), ("name", "이름"), ("dept", "학과"), ("grade", "학년"),
               ("nationality", "국적"), ("email", "이메일")]
QTYPE_KO = {"객관식": "single", "단일": "single", "복수": "multi", "다중": "multi", "척도": "scale",
            "단답": "short", "단답형": "short", "서술": "long", "서술형": "long",
            "single": "single", "multi": "multi", "scale": "scale", "short": "short", "long": "long"}


def _style_header(ws, ncol):
    for c in range(1, ncol + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = 18
    ws.freeze_panes = "A2"


def _to_bytes(wb) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ── 명단 ─────────────────────────────────────────
def roster_template() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "명단"
    ws.append([label for _, label in ROSTER_COLS])
    ws.append(["20270001", "홍길동", "경영학과", "1", "대한민국", "student1@example.ac.kr"])
    ws.append(["20270002", "NGUYEN VAN A", "컴퓨터공학과", "2", "베트남", "student2@example.ac.kr"])
    _style_header(ws, len(ROSTER_COLS))
    return _to_bytes(wb)


def read_roster(file_storage) -> list:
    wb = load_workbook(file_storage, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    header = [str(h or "").strip() for h in rows[0]]
    idx = {}
    for key, label in ROSTER_COLS:
        for i, h in enumerate(header):
            if h in (label, key):
                idx[key] = i
    if "student_no" not in idx and "email" not in idx:
        raise ValueError("첫 줄에 '학번' 또는 '이메일' 제목이 있어야 합니다. 명단 양식을 내려받아 사용해 주세요.")
    out = []
    for r in rows[1:]:
        if not r or all(v in (None, "") for v in r):
            continue
        item = {}
        for key, _ in ROSTER_COLS:
            v = r[idx[key]] if key in idx and idx[key] < len(r) else ""
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            item[key] = "" if v is None else str(v).strip()
        out.append(item)
    return out


# ── 문항표 ───────────────────────────────────────
def questions_template(languages=("ko", "en")) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "문항표"
    head = ["유형", "필수", "척도점수"]
    for l in languages:
        head += [f"문항({l})", f"선택지({l})"]
    ws.append(head)
    ex = [
        ["척도", "Y", 5, "전반적으로 오리엔테이션에 만족한다", "", "Overall, I am satisfied with the orientation.", ""],
        ["객관식", "Y", "", "가장 도움이 된 프로그램은?", "캠퍼스 투어|학사 안내|생활 안내",
         "Which program was most helpful?", "Campus tour|Academic guide|Living guide"],
        ["서술형", "N", "", "개선할 점을 자유롭게 적어 주세요", "", "Please share any suggestions.", ""],
    ]
    for row in ex:
        ws.append(row[:3 + 2 * len(languages)])
    _style_header(ws, len(head))
    ws2 = wb.create_sheet("작성 방법")
    for line in ["유형: 객관식(하나 선택) / 복수(여러 개 선택) / 척도 / 단답형 / 서술형",
                 "필수: Y 또는 N", "척도점수: 척도 문항만 5 또는 7",
                 "선택지: 객관식·복수 문항에서 | 기호로 구분 (예: 매우 좋음|좋음|보통)",
                 "언어 열: 문항(ko), 선택지(ko)처럼 언어 코드를 붙인 열을 추가하면 해당 언어 번역으로 들어갑니다.",
                 "언어 코드: " + ", ".join(f"{k}={v}" for k, v in LANGUAGES.items())]:
        ws2.append([line])
    ws2.column_dimensions["A"].width = 100
    return _to_bytes(wb)


def read_questions(file_storage) -> list:
    wb = load_workbook(file_storage, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    header = [str(h or "").strip() for h in rows[0]]
    col = {h: i for i, h in enumerate(header)}
    if "유형" not in col:
        raise ValueError("첫 줄에 '유형' 제목이 없습니다. 문항표 양식을 내려받아 사용해 주세요.")
    langs = [h[3:-1] for h in header if h.startswith("문항(") and h.endswith(")")]
    out = []
    for n, r in enumerate(rows[1:], start=2):
        if not r or all(v in (None, "") for v in r):
            continue
        get = lambda name: r[col[name]] if name in col and col[name] < len(r) else None
        qtype = QTYPE_KO.get(str(get("유형") or "").strip())
        if not qtype:
            raise ValueError(f"{n}번째 줄: 유형 '{get('유형')}'을(를) 알 수 없습니다.")
        text = {l: str(get(f"문항({l})") or "").strip() for l in langs}
        text = {k: v for k, v in text.items() if v}
        if not text:
            raise ValueError(f"{n}번째 줄: 문항 내용이 비어 있습니다.")
        options = []
        if qtype in ("single", "multi"):
            per_lang = {l: [o.strip() for o in str(get(f"선택지({l})") or "").split("|") if o.strip()] for l in langs}
            count = max((len(v) for v in per_lang.values()), default=0)
            if count == 0:
                raise ValueError(f"{n}번째 줄: 객관식 문항에 선택지가 없습니다.")
            for i in range(count):
                options.append({l: per_lang[l][i] for l in langs if i < len(per_lang[l])})
        req = str(get("필수") or "Y").strip().upper() not in ("N", "NO", "아니오", "0")
        pts = get("척도점수")
        pts = int(pts) if str(pts or "").strip().isdigit() and int(pts) in (5, 7) else 5
        out.append({"qtype": qtype, "text": text, "options": options, "required": req, "scale_points": pts})
    return out


# ── 결과 내려받기 ────────────────────────────────
def export_results(survey, questions, hide_identity: bool) -> bytes:
    from .surveys import question_stats
    db = get_db()
    wb = Workbook()
    ws = wb.active
    ws.title = "응답 원자료"
    head = ["응답번호", "제출 시각", "응답 언어", "학과", "학년", "국적"]
    if not hide_identity:
        head += ["학번", "이름"]
    head += [f"Q{i}. {q['text'].get('ko') or next(iter(q['text'].values()), '')}" for i, q in enumerate(questions, 1)]
    ws.append(head)
    rows = db.execute("""SELECT r.*, c.student_no, c.name FROM responses r
                         LEFT JOIN recipients c ON c.id = r.recipient_id
                         WHERE r.survey_id = ? ORDER BY r.id""", (survey["id"],)).fetchall()
    ans = {}
    for a in db.execute("""SELECT a.response_id, a.question_id, a.value FROM answers a
                           JOIN responses r ON r.id = a.response_id WHERE r.survey_id = ?""", (survey["id"],)):
        ans[(a["response_id"], a["question_id"])] = a["value"]
    for n, r in enumerate(rows, 1):
        line = [n, r["submitted_at"], LANGUAGES.get(r["lang"], r["lang"]), r["dept"], r["grade"], r["nationality"]]
        if not hide_identity:
            line += [r["student_no"] or "", r["name"] or ""]
        for q in questions:
            v = ans.get((r["id"], q["id"]), "")
            if v and q["qtype"] == "single":
                i = int(v)
                if i < len(q["options"]):
                    v = q["options"][i].get("ko") or next(iter(q["options"][i].values()), "")
            elif v and q["qtype"] == "multi":
                picks = jload(v, [])
                v = ", ".join(q["options"][i].get("ko") or next(iter(q["options"][i].values()), "")
                              for i in picks if i < len(q["options"]))
            elif v and q["qtype"] == "scale":
                v = int(v)
            line.append(v)
        ws.append(line)
    _style_header(ws, len(head))

    st = question_stats(survey, questions)
    ws2 = wb.create_sheet("문항별 통계")
    ws2.append(["문항", "구분", "응답 수", "비율(%)", "평균", "표준편차"])
    for i, item in enumerate(st["questions"], 1):
        q = item["q"]
        title = f"Q{i}. {q['text'].get('ko') or next(iter(q['text'].values()), '')}"
        if "rows" in item:
            for j, row in enumerate(item["rows"]):
                ws2.append([title if j == 0 else "", row["label"], row["count"], row["pct"],
                            item.get("mean", "") if j == 0 else "", item.get("sd", "") if j == 0 else ""])
        else:
            ws2.append([title, "서술 응답", item["n"], "", "", ""])
    _style_header(ws2, 6)
    ws2.column_dimensions["A"].width = 50
    return _to_bytes(wb)


def export_recipients(sid) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "응답 현황"
    ws.append(["학번", "이름", "학과", "학년", "국적", "이메일", "안내 발송", "재발송 횟수", "응답 시각"])
    for r in get_db().execute("SELECT * FROM recipients WHERE survey_id = ? ORDER BY id", (sid,)):
        ws.append([r["student_no"], r["name"], r["dept"], r["grade"], r["nationality"], r["email"],
                   r["invited_at"] or "", r["reminded_count"], r["responded_at"] or "미응답"])
    _style_header(ws, 9)
    return _to_bytes(wb)
