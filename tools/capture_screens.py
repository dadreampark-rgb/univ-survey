"""사용 매뉴얼·README용 화면 캡처 (예시 데이터로 화면을 그려 headless Chrome으로 찍는다).

  python tools/capture_screens.py            → docs/manual/img/*.png, docs/screenshots/*.png

실제 서버를 띄우지 않고 Flask 시험 클라이언트로 HTML을 만든 뒤, 글꼴·그림 주소를 파일·data URI로 바꿔 찍는다.
예시 데이터는 임시 폴더에만 만들어지고 지워진다.
"""
import base64
import io
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from openpyxl import Workbook  # noqa: E402

from app import create_app, licensing  # noqa: E402
from build_manual import find_browser  # noqa: E402

IMG = ROOT / "docs" / "manual" / "img"
SHOTS = ROOT / "docs" / "screenshots"
CSRF = "t" * 32
STATIC = (ROOT / "app" / "static").as_uri()
LICENSED = {"mode": "licensed", "school": "한국대학교", "expires": "", "days_left": None}


class Shooter:
    def __init__(self, work: Path):
        self.work = work
        self.browser = find_browser()

    def html(self, client, url, method="GET", data=None, js=""):
        r = client.post(url, data=data) if method == "POST" else client.get(url)
        page = r.get_data(as_text=True)

        def inline(m):
            res = client.get(m.group(1))
            mime = res.mimetype or "image/png"
            return f'src="data:{mime};base64,{base64.b64encode(res.data).decode()}"'
        page = re.sub(r'src="(/admin/[^"]+)"', inline, page)
        page = page.replace('"/static/', f'"{STATIC}/').replace("url(fonts/", f"url({STATIC}/fonts/")
        page = page.replace("window.print()", "void 0")
        if js:
            page = page.replace("</body>", f"<script>{js}</script></body>")
        return page

    def shot(self, client, url, out: Path, w, h, **kw):
        f = self.work / (out.stem + ".html")
        f.write_text(self.html(client, url, **kw), encoding="utf-8")
        if out.exists():
            out.unlink()
        # 창 폭이 너무 좁으면 Chrome이 넓게 그리므로 휴대전화 화면은 500px로 찍어 줄인다
        sw, shh = (500, round(h * 500 / w)) if w < 500 else (w, h)
        subprocess.run([self.browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--virtual-time-budget=2000", f"--window-size={sw},{shh}", f"--screenshot={out}", f.as_uri()],
                       capture_output=True, timeout=90)
        if out.exists() and sw != w:
            from PIL import Image
            Image.open(out).resize((w, h), Image.LANCZOS).save(out)
        print(("  ok " if out.exists() else "  실패 ") + out.name)


def only(target_js):
    """대상 카드만 남기고 나머지를 지우는 스크립트 (긴 화면의 일부만 찍을 때)."""
    return (f"var t={target_js};if(t){{document.querySelectorAll('.wrap > *').forEach(function(e){{"
            "if(!e.contains(t))e.remove();}});var top=document.querySelector('.top');if(top)top.remove();"
            "document.querySelectorAll('.licbar,.updbar').forEach(function(e){e.remove()});}")


def login_client(app):
    c = app.test_client()
    with c.session_transaction() as s:
        s["csrf"] = CSRF
    return c


def post(c, url, data=None, **kw):
    d = dict(data or {})
    d["csrf"] = CSRF
    return c.post(url, data=d, **kw)


def sid_of(r):
    return int(re.search(r"/admin/surveys/(\d+)", r.headers["Location"]).group(1))


def seed(c, app):
    post(c, "/admin/setup", {"school_name": "한국대학교", "base_url": "https://survey.hankuk.ac.kr", "name": "국제처 담당자",
                             "username": "admin", "password": "password1", "password2": "password1"})
    ids = {}
    ids["closed"] = sid_of(post(c, "/admin/surveys/new", {"preset": "orientation", "title": "2027학년도 신입생 오리엔테이션 만족도 조사",
                                                          "mode": "public", "owner_dept": "학생처"}))
    ids["draft"] = sid_of(post(c, "/admin/surveys/new", {"preset": "event", "title": "비교과 프로그램 「캠퍼스 문화 체험」 만족도",
                                                         "mode": "public", "owner_dept": "학생처", "languages": ["en"]}))
    post(c, f"/admin/surveys/{ids['draft']}", {"title_ko": "비교과 프로그램 「캠퍼스 문화 체험」 만족도", "mode": "public",
                                                "languages": ["en"], "closes_at": "2027-05-15T18:00", "retention_days": "365",
                                                "owner_dept": "학생처", "title_en": "Campus Culture Program Survey",
                                                "desc_ko": "응답에는 약 2분이 걸립니다. 결과는 프로그램 개선에만 씁니다."})
    sid = ids["main"] = sid_of(post(c, "/admin/surveys/new", {
        "preset": "intl", "title": "2027학년도 1학기 외국인 유학생 생활·학업 만족도 조사", "mode": "roster",
        "owner_dept": "국제처", "languages": ["en", "zh", "vi"]}))
    post(c, f"/admin/surveys/{sid}", {
        "title_ko": "2027학년도 1학기 외국인 유학생 생활·학업 만족도 조사", "mode": "roster", "languages": ["en", "zh", "vi"],
        "closes_at": "2027-04-30T18:00", "retention_days": "365", "owner_dept": "국제처",
        "desc_ko": "응답에는 약 3분이 걸립니다. 응답 내용은 유학생 지원 개선에만 씁니다.",
        "title_en": "Spring 2027 International Student Life & Study Survey",
        "desc_en": "This survey takes about 3 minutes. Your answers are used only to improve student support.",
        "title_zh": "2027学年第一学期留学生生活与学习满意度调查",
        "title_vi": "Khảo sát mức độ hài lòng về đời sống và học tập của du học sinh, học kỳ 1 năm 2027"})
    random.seed(7)
    wb = Workbook()
    ws = wb.active
    ws.append(["학번", "이름", "학과", "학년", "국적", "이메일"])
    depts = ["경영학과", "국제통상학과", "컴퓨터공학과", "한국어문화학과"]
    nats = ["중국", "베트남", "몽골", "우즈베키스탄"]
    for i in range(60):
        ws.append([f"2027{i:04d}", f"학생{i:02d}", depts[i % 4], 1 + i % 4, random.choice(nats), f"s{i:02d}@hankuk.ac.kr"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    c.post(f"/admin/surveys/{sid}/recipients/upload", data={"file": (buf, "명단.xlsx"), "csrf": CSRF},
           content_type="multipart/form-data")
    for k in ("main", "closed"):
        post(c, f"/admin/surveys/{ids[k]}/status", {"status": "open"})
    from app.db import get_db
    with app.app_context():
        db = get_db()
        db.execute("UPDATE recipients SET invited_at = '2027-04-01 09:00', reminded_count = (id % 3 = 0) WHERE survey_id = ?", (sid,))
        db.commit()
        toks = [r[0] for r in db.execute("SELECT token FROM recipients WHERE survey_id = ? ORDER BY id", (sid,))]
        qs = [dict(r) for r in db.execute("SELECT id, qtype, options FROM questions WHERE survey_id = ? ORDER BY position", (sid,))]
        code = db.execute("SELECT public_code FROM surveys WHERE id = ?", (ids["closed"],)).fetchone()[0]
        oq = [dict(r) for r in db.execute("SELECT id, qtype, options FROM questions WHERE survey_id = ? ORDER BY position", (ids["closed"],))]
    texts = ["기숙사 시설 개선이 필요합니다", "한국어 수업을 더 늘려 주세요", "기숙사 비용 부담이 큽니다",
             "취업 정보를 영어로도 알려 주세요", "Please provide more housing information",
             "수업 자료를 영어로도 받고 싶어요", "기숙사 와이파이가 자주 끊깁니다", "한국 학생과 교류할 기회가 많았으면",
             "비자 연장 안내를 미리 받고 싶어요", "학업 상담 시간을 늘려 주세요", "", ""]
    for i, tok in enumerate(toks[:42]):
        d = {"lang": ["ko", "en", "zh", "vi"][i % 4], "consent": "1"}
        bias = 1 if i % 4 == 2 else 0
        for q in qs:
            n = len(json.loads(q["options"]))
            if q["qtype"] == "scale":
                d[f"q{q['id']}"] = str(min(5, random.choice([2, 3, 3, 4, 4, 4, 5, 5, 1]) + bias))
            elif q["qtype"] == "single":
                d[f"q{q['id']}"] = str(random.choice([0, 1, 1, 2]))
            elif q["qtype"] == "multi":
                d[f"q{q['id']}"] = [str(x) for x in random.sample(range(n), random.choice([1, 2, 3]))]
            else:
                d[f"q{q['id']}"] = random.choice(texts)
        c.post(f"/r/{tok}", data=d)
    for i in range(35):  # 공개 설문 응답 (세션마다 한 번만 응답되므로 새 클라이언트)
        pc = app.test_client()
        d = {"lang": "ko"}
        for q in oq:
            n = len(json.loads(q["options"]))
            if q["qtype"] == "scale":
                d[f"q{q['id']}"] = str(random.choice([3, 4, 4, 5, 5, 5, 2]))
            elif q["qtype"] == "single":
                d[f"q{q['id']}"] = str(random.randrange(n))
            else:
                d[f"q{q['id']}"] = random.choice(["학사 안내가 더 자세했으면", "캠퍼스 투어가 좋았어요", "", "수강 신청 방법", ""])
        pc.post(f"/s/{code}", data=d)
    post(c, f"/admin/surveys/{ids['closed']}/status", {"status": "closed"})
    with app.app_context():
        db = get_db()
        rows = [r[0] for r in db.execute("SELECT id FROM responses WHERE survey_id = ? ORDER BY id", (sid,))]
        days = [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6, 7, 7, 8, 9, 9, 10, 10]
        for i, rid in enumerate(rows):
            d = days[i % len(days)]
            db.execute("UPDATE responses SET started_at = ?, submitted_at = ? WHERE id = ?",
                       (f"2027-04-{d:02d} 1{i % 8}:{i % 50:02d}:00", f"2027-04-{d:02d} 1{i % 8}:{i % 50 + 4 + i % 5:02d}:00", rid))
        db.commit()
        tok_new = toks[50]
    return ids, tok_new


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="univsurvey-shots-"))
    try:
        sh = Shooter(work)
        # 처음 설정·로그인 (관리자 없는 새 프로그램)
        app0 = create_app(work / "data0", testing=True)
        c0 = login_client(app0)
        sh.shot(c0, "/admin/setup", IMG / "01_setup.png", 600, 770)
        post(c0, "/admin/setup", {"school_name": "한국대학교", "base_url": "https://survey.hankuk.ac.kr", "name": "",
                                  "username": "admin", "password": "password1", "password2": "password1"})
        post(c0, "/admin/logout")
        sh.shot(c0, "/admin/login", IMG / "02_login.png", 600, 720)
        sh.shot(c0, "/admin/login", SHOTS / "6_로그인.png", 1200, 700)

        app = create_app(work / "data", testing=True)
        c = login_client(app)
        ids, tok = seed(c, app)
        m, d, o = ids["main"], ids["draft"], ids["closed"]
        c.get("/admin/")  # 쌓인 안내 문구 비우기
        sh.shot(c, "/admin/license", IMG / "13_license.png", 1280, 760)  # 체험판 그대로
        real_status = licensing.status
        licensing.status = lambda data_dir, today=None: dict(LICENSED)
        try:
            sh.shot(c, "/admin/", IMG / "03_dashboard.png", 1280, 640)
            sh.shot(c, "/admin/surveys/new", IMG / "04_new.png", 1280, 1180)
            open_first = "var d=document.querySelector('.qitem details');if(d)d.open=true;"
            sh.shot(c, f"/admin/surveys/{d}", IMG / "05b_edit2.png", 1280, 1500)
            sh.shot(c, f"/admin/surveys/{d}", IMG / "05_edit.png", 1280, 860, js=open_first)
            sh.shot(c, f"/admin/surveys/{m}/recipients", IMG / "06_recipients.png", 1280, 1500)
            post(c, f"/admin/surveys/{d}/status", {"status": "open"})
            c.get("/admin/")
            sh.shot(c, f"/admin/surveys/{d}/recipients", IMG / "06b_public.png", 1280, 900)
            sh.shot(c, f"/admin/surveys/{d}/poster", IMG / "14_poster.png", 900, 1050)
            post(c, f"/admin/surveys/{d}/status", {"status": "draft"})
            sh.shot(c, f"/admin/surveys/{m}/results", IMG / "07_results.png", 1280, 1600)
            sh.shot(c, f"/admin/surveys/{m}/results", IMG / "07b_seg.png", 1280, 520, js=only("document.querySelector('.cmp')"))
            sh.shot(c, f"/admin/surveys/{m}/results", IMG / "07c_text.png", 1280, 560,
                    js=only("document.querySelector('.kw').closest('.card')"))
            sh.shot(c, "/admin/settings", IMG / "08_settings.png", 1280, 1120)
            sh.shot(c, "/admin/update", IMG / "09_update.png", 1280, 700)
            # README용 화면
            sh.shot(c, "/admin/", SHOTS / "1_설문목록.png", 1400, 1100)
            sh.shot(c, f"/admin/surveys/{m}", SHOTS / "2_설문작성.png", 1400, 1100)
            sh.shot(c, f"/admin/surveys/{m}/recipients", SHOTS / "3_대상발송.png", 1400, 1100)
            sh.shot(c, f"/admin/surveys/{m}/results", SHOTS / "4_결과.png", 1400, 1100)
        finally:
            licensing.status = real_status
        # 학생 화면 (휴대전화 폭)
        pick = ("document.querySelectorAll('.pq').forEach(function(q,i){var x=q.querySelectorAll('input');"
                "if(x.length>2&&i<4){x[(i*2+1)%x.length].checked=true;}});"
                "document.getElementById('sf').dispatchEvent(new Event('change'));")
        sh.shot(c, f"/r/{tok}", IMG / "10_m_lang.png", 390, 620)
        sh.shot(c, f"/r/{tok}?lang=vi", IMG / "11_m_survey.png", 390, 860, js=pick)
        sh.shot(c, f"/r/{tok}?lang=vi", IMG / "12_m_submit.png", 390, 630,
                js=pick + "var p=document.querySelectorAll('.pq');for(var i=0;i<p.length-1;i++)p[i].remove();"
                   "document.querySelector('.hero').remove();var g=document.querySelector('.progress');if(g)g.remove();")
        sh.shot(c, f"/r/{tok}?lang=vi", SHOTS / "5_학생응답_휴대폰.png", 415, 770, js=pick)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
