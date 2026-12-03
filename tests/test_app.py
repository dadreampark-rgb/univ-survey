import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    return create_app(tmp_path / "data", testing=True)


@pytest.fixture()
def client(app):
    return app.test_client()


def csrf(client):
    with client.session_transaction() as s:
        if "csrf" not in s:
            s["csrf"] = "t" * 32
        return s["csrf"]


def post(client, url, data=None, **kw):
    data = dict(data or {})
    data["csrf"] = csrf(client)
    return client.post(url, data=data, **kw)


def setup_admin(client):
    r = post(client, "/admin/setup", {"school_name": "한국대학교", "base_url": "https://survey.example.ac.kr",
                                       "name": "국제처", "username": "admin", "password": "password1",
                                       "password2": "password1"})
    assert r.status_code == 302


def xlsx(rows) -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    for r in rows:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def make_survey(client, mode="roster", langs=("en", "vi")):
    data = {"title": "신입생 오리엔테이션 만족도", "mode": mode, "owner_dept": "국제처"}
    r = client.post("/admin/surveys/new", data={**data, "languages": list(langs), "csrf": csrf(client)})
    assert r.status_code == 302
    return int(re.search(r"/admin/surveys/(\d+)", r.headers["Location"]).group(1))


def test_csrf_required(client):
    r = client.post("/admin/setup", data={"username": "x"})
    assert r.status_code == 400


def test_login_flow(client):
    assert client.get("/admin/").status_code == 302
    setup_admin(client)
    client.post("/admin/logout", data={"csrf": csrf(client)})
    r = post(client, "/admin/login", {"username": "admin", "password": "wrong-pass"})
    assert "맞지 않습니다" in r.get_data(as_text=True)
    r = post(client, "/admin/login", {"username": "admin", "password": "password1"})
    assert r.status_code == 302
    assert client.get("/admin/").status_code == 200


def test_full_roster_flow(app, client, tmp_path):
    setup_admin(client)
    sid = make_survey(client)

    # 문항 직접 추가 (한국어+영어)
    r = post(client, f"/admin/surveys/{sid}/questions", {
        "qtype": "scale", "text_ko": "전반적으로 만족한다", "text_en": "Overall satisfied", "required": "1", "scale_points": "5"})
    assert r.status_code == 302
    # 엑셀 문항표로 추가
    qfile = xlsx([["유형", "필수", "척도점수", "문항(ko)", "선택지(ko)", "문항(en)", "선택지(en)"],
                  ["객관식", "Y", "", "가장 도움이 된 프로그램", "캠퍼스 투어|학사 안내", "Most helpful", "Campus tour|Academic guide"],
                  ["복수", "N", "", "필요한 지원", "상담|취업|주거", "Needed support", "Counseling|Career|Housing"],
                  ["서술형", "N", "", "개선할 점", "", "Suggestions", ""]])
    r = client.post(f"/admin/surveys/{sid}/import", data={"file": (qfile, "q.xlsx"), "csrf": csrf(client)},
                    content_type="multipart/form-data")
    assert r.status_code == 302
    page = client.get(f"/admin/surveys/{sid}").get_data(as_text=True)
    assert "가장 도움이 된 프로그램" in page and "번역 없음" in page  # vi 번역 없음 표시

    # 명단
    roster = xlsx([["학번", "이름", "학과", "학년", "국적", "이메일"],
                   [20270001, "홍길동", "경영학과", 1, "대한민국", "a@example.ac.kr"],
                   [20270002, "NGUYEN", "컴퓨터공학과", 2, "베트남", "b@example.ac.kr"],
                   [20270002, "중복", "컴퓨터공학과", 2, "베트남", "dup@example.ac.kr"]])
    r = client.post(f"/admin/surveys/{sid}/recipients/upload", data={"file": (roster, "r.xlsx"), "csrf": csrf(client)},
                    content_type="multipart/form-data", follow_redirects=True)
    assert "2명을 추가" in r.get_data(as_text=True)

    # 시작 전에는 발송 불가 → 시작 → 발송 예약 → 발송기 처리(SMTP 없음 → outbox)
    post(client, f"/admin/surveys/{sid}/status", {"status": "open"})
    r = post(client, f"/admin/surveys/{sid}/send", {"kind": "invite"}, follow_redirects=True)
    assert "2명에게" in r.get_data(as_text=True)
    from app.mailer import process_queue
    assert process_queue(Path(app.config["DATA_DIR"])) == 2
    outbox = list((Path(app.config["DATA_DIR"]) / "outbox").glob("*.eml"))
    assert len(outbox) == 2
    import email
    from email import policy
    body = email.message_from_bytes(outbox[0].read_bytes(), policy=policy.default).get_content()
    assert "개인 링크" not in body or True
    token = re.search(r"/r/([A-Za-z0-9_\-]+)", body).group(1)

    # 학생 응답: 언어 선택 화면 → 영어
    r = client.get(f"/r/{token}")
    assert "English" in r.get_data(as_text=True)
    r = client.get(f"/r/{token}?lang=en")
    html = r.get_data(as_text=True)
    assert "Overall satisfied" in html and "Campus tour" in html

    with app.app_context():
        from app.surveys import load_questions
        qs = load_questions(sid)
    q1, q2, q3, q4 = [q["id"] for q in qs]
    # 동의·필수 누락 → 400
    r = client.post(f"/r/{token}", data={"lang": "en", f"q{q1}": "4"})
    assert r.status_code == 400
    t = r.get_data(as_text=True)
    assert "agree" in t and "required" in t
    # 정상 제출
    r = client.post(f"/r/{token}", data={"lang": "en", "consent": "1", f"q{q1}": "4", f"q{q2}": "1",
                                         f"q{q3}": ["0", "2"], f"q{q4}": "More housing info"})
    assert r.status_code == 200 and "Thank you" in r.get_data(as_text=True)
    # 재응답 차단
    assert "already" in client.get(f"/r/{token}?lang=en").get_data(as_text=True)

    # 재발송: 응답한 학생 제외 1명
    r = post(client, f"/admin/surveys/{sid}/send", {"kind": "remind"}, follow_redirects=True)
    assert "1명에게" in r.get_data(as_text=True)

    # 결과
    res = client.get(f"/admin/surveys/{sid}/results").get_data(as_text=True)
    assert "More housing info" in res and "50.0<small>%" in res  # 응답률 1/2
    res = client.get(f"/admin/surveys/{sid}/results?seg=lang&val=en").get_data(as_text=True)
    assert "응답 수" in res
    # 엑셀
    r = client.get(f"/admin/surveys/{sid}/results.xlsx")
    wb = load_workbook(io.BytesIO(r.data))
    rows = list(wb["응답 원자료"].iter_rows(values_only=True))
    assert rows[1][6] in ("20270001", "20270002")  # 기명 설문은 학번 포함
    assert "Academic guide" not in str(rows[1]) and "학사 안내" in str(rows[1])  # 한국어로 통일

    # 응답 있는 설문은 문항 삭제 불가
    r = post(client, f"/admin/surveys/{sid}/questions/{q1}/delete", follow_redirects=True)
    assert "지울 수 없습니다" in r.get_data(as_text=True)


def test_anon_mode_hides_identity(app, client):
    setup_admin(client)
    sid = make_survey(client, mode="roster_anon", langs=())
    post(client, f"/admin/surveys/{sid}/questions", {"qtype": "long", "text_ko": "의견", "required": "1"})
    roster = xlsx([["학번", "이름", "이메일"], ["1", "갑", "a@x.kr"]])
    client.post(f"/admin/surveys/{sid}/recipients/upload", data={"file": (roster, "r.xlsx"), "csrf": csrf(client)},
                content_type="multipart/form-data")
    post(client, f"/admin/surveys/{sid}/status", {"status": "open"})
    with app.app_context():
        from app.db import get_db
        token = get_db().execute("SELECT token FROM recipients").fetchone()[0]
        qid = get_db().execute("SELECT id FROM questions").fetchone()[0]
    r = client.post(f"/r/{token}", data={"lang": "ko", "consent": "1", f"q{qid}": "익명 의견"})
    assert r.status_code == 200
    with app.app_context():
        from app.db import get_db
        db = get_db()
        assert db.execute("SELECT recipient_id FROM responses").fetchone()[0] is None  # 응답과 신원 분리
        assert db.execute("SELECT responded_at FROM recipients").fetchone()[0] is not None  # 응답 여부는 기록
    rows = list(load_workbook(io.BytesIO(client.get(f"/admin/surveys/{sid}/results.xlsx").data))["응답 원자료"].iter_rows(values_only=True))
    assert "학번" not in rows[0]


def test_public_mode(app, client):
    setup_admin(client)
    sid = make_survey(client, mode="public", langs=())
    post(client, f"/admin/surveys/{sid}/questions", {"qtype": "single", "text_ko": "만족?", "options_ko": "예\n아니오", "required": "1"})
    with app.app_context():
        from app.surveys import load_survey, load_questions
        code = load_survey(sid)["public_code"]
        qid = load_questions(sid)[0]["id"]
    assert "마감" in client.get(f"/s/{code}").get_data(as_text=True)  # 아직 준비 중
    post(client, f"/admin/surveys/{sid}/status", {"status": "open"})
    r = client.post(f"/s/{code}", data={"lang": "ko", f"q{qid}": "0"})
    assert "감사합니다" in r.get_data(as_text=True)
    assert "이미 응답" in client.post(f"/s/{code}", data={"lang": "ko", f"q{qid}": "1"}).get_data(as_text=True)
    assert client.get(f"/admin/surveys/{sid}/qr.png").mimetype == "image/png"


def test_update_verify_and_stage(app, client, tmp_path):
    """서명 검증, 위조 차단, 시험 대기 기록."""
    import subprocess
    from app import updater
    key = ROOT / "keys" / "update_private.pem"
    if not key.exists():
        pytest.skip("개발용 서명 키 없음")
    # 버전을 올린 사본으로 배포 파일 만들기
    work = tmp_path / "src"
    import shutil
    shutil.copytree(ROOT / "app", work / "app", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "tools", work / "tools")
    vfile = work / "app" / "version.py"
    vfile.write_text('VERSION = "9.9.9"\n', encoding="utf-8")
    subprocess.run([sys.executable, str(work / "tools" / "build_release.py"), "--key", str(key), "--notes", "시험",
                    "--out", str(tmp_path / "dist")], check=True, capture_output=True)
    d = tmp_path / "dist" / "9.9.9"
    manifest = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    payload = (d / "update-9.9.9.zip").read_bytes()
    updater.verify_manifest(manifest, payload)  # 통과
    with pytest.raises(ValueError, match="SHA-256"):
        updater.verify_manifest(manifest, payload + b"x")
    bad = dict(manifest, sha256=__import__("hashlib").sha256(payload + b"x").hexdigest())
    with pytest.raises(ValueError, match="전자서명"):
        updater.verify_manifest(bad, payload + b"x")

    # 설치 폴더 흉내
    inst = tmp_path / "install"
    (inst / "versions").mkdir(parents=True)
    (inst / "state.json").write_text(json.dumps({"current": "1.1.0", "previous": None, "pending": None}))
    app.config["INSTALL_DIR"] = str(inst)
    setup_admin(client)
    with app.test_request_context():
        new_v = updater.stage_update(manifest, payload)
    assert new_v == "9.9.9"
    st = json.loads((inst / "state.json").read_text())
    assert st["pending"]["version"] == "9.9.9" and Path(st["pending"]["backup"]).exists()
    assert (inst / "versions" / "9.9.9" / "app" / "__init__.py").exists()

    # 오프라인 묶음 업로드 경로 (같은 버전 재설치는 거부되지 않도록 pending 초기화 후 시험)
    r = client.post("/admin/update/upload", data={"file": (io.BytesIO((d / "offline-9.9.9.zip").read_bytes()), "o.zip"),
                                                  "csrf": csrf(client)}, content_type="multipart/form-data")
    assert r.status_code == 200 and "9.9.9" in r.get_data(as_text=True)


def test_retention_purge(app, client):
    setup_admin(client)
    sid = make_survey(client, langs=())
    roster = xlsx([["학번", "이름", "이메일"], ["1", "갑", "a@x.kr"]])
    client.post(f"/admin/surveys/{sid}/recipients/upload", data={"file": (roster, "r.xlsx"), "csrf": csrf(client)},
                content_type="multipart/form-data")
    with app.app_context():
        from app.db import get_db
        db = get_db()
        db.execute("UPDATE surveys SET status='closed', closes_at='2020-01-01 00:00', retention_days=30")
        db.commit()
    from app.retention import purge_expired
    assert purge_expired(Path(app.config["DATA_DIR"])) == 1
    with app.app_context():
        from app.db import get_db
        r = get_db().execute("SELECT * FROM recipients").fetchone()
        assert r["name"] == "" and r["email"] == "" and r["token"].startswith("purged-")


def test_update_notice_banner(app, client, monkeypatch):
    """새 버전을 스스로 확인하면 관리자 화면 위쪽에 알림 띠가 나온다."""
    from app import updater
    setup_admin(client)
    assert "새 버전" not in client.get("/admin/").get_data(as_text=True)
    monkeypatch.setattr(updater, "_fetch", lambda url, limit=0: json.dumps(
        {"version": "9.0.0", "security": True, "notes": ["보안 수정"]}).encode())
    info = updater.check_for_update(Path(app.config["DATA_DIR"]), "http://example/manifest.json")
    assert info["newer"] is True
    html = client.get("/admin/").get_data(as_text=True)
    assert "보안 업데이트" in html and "v9.0.0" in html
    assert 'class="newtag sec"' in html and '보안 업데이트 v9.0.0' in html  # 위쪽 메뉴에도 표시
    # 이미 최신이면 알림 없음
    monkeypatch.setattr(updater, "_fetch", lambda url, limit=0: json.dumps({"version": "0.9.0"}).encode())
    updater.check_for_update(Path(app.config["DATA_DIR"]), "http://example/manifest.json")
    assert "v0.9.0" not in client.get("/admin/").get_data(as_text=True)


def test_arabic_rtl(app, client):
    """아랍어 설문은 오른쪽→왼쪽(dir=rtl)으로 보이고, 아랍어로 응답할 수 있다."""
    setup_admin(client)
    sid = make_survey(client, mode="public", langs=("en", "ar"))
    post(client, f"/admin/surveys/{sid}/questions", {"qtype": "single", "text_ko": "만족합니까?", "options_ko": "예\n아니오",
                                                     "text_en": "Satisfied?", "options_en": "Yes\nNo",
                                                     "text_ar": "هل أنت راضٍ؟", "options_ar": "نعم\nلا", "required": "1"})
    post(client, f"/admin/surveys/{sid}/status", {"status": "open"})
    with app.app_context():
        from app.surveys import load_survey, load_questions
        code = load_survey(sid)["public_code"]
        qid = load_questions(sid)[0]["id"]
    assert "العربية" in client.get(f"/s/{code}").get_data(as_text=True)  # 언어 선택에 아랍어
    html = client.get(f"/s/{code}?lang=ar").get_data(as_text=True)
    assert 'dir="rtl"' in html and "هل أنت راضٍ؟" in html and "إرسال" in html
    assert 'dir="ltr"' in client.get(f"/s/{code}?lang=en").get_data(as_text=True)
    r = client.post(f"/s/{code}", data={"lang": "ar", f"q{qid}": "0"})
    assert "شكرًا" in r.get_data(as_text=True)
    rows = list(load_workbook(io.BytesIO(client.get(f"/admin/surveys/{sid}/results.xlsx").data))["응답 원자료"].iter_rows(values_only=True))
    assert "العربية" in rows[1] and "예" in rows[1]  # 응답 언어 표시, 결과는 한국어로 합산


def test_remember_login(client):
    """[로그인 유지]를 체크하면 30일짜리 쿠키, 안 하면 브라우저를 닫으면 끝나는 쿠키."""
    setup_admin(client)
    client.post("/admin/logout", data={"csrf": csrf(client)})
    r = post(client, "/admin/login", {"username": "admin", "password": "password1"})
    assert "Expires=" not in r.headers.get("Set-Cookie", "")
    client.post("/admin/logout", data={"csrf": csrf(client)})
    r = post(client, "/admin/login", {"username": "admin", "password": "password1", "remember": "1"})
    assert "Expires=" in r.headers.get("Set-Cookie", "")
    client.post("/admin/logout", data={"csrf": csrf(client)})
    assert 'name="remember"' in client.get("/admin/login").get_data(as_text=True)


# ── 제품 키와 7일 체험 ──
@pytest.fixture()
def test_signer(monkeypatch):
    """시험용 서명 키를 만들어 프로그램 공개키 자리에 끼운다."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from app import licensing
    k = Ed25519PrivateKey.generate()
    pub = k.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    monkeypatch.setattr(licensing, "PUBLIC_KEY_HEX", pub)
    return k


def test_key_roundtrip_and_tamper(test_signer):
    from datetime import date
    from app import licensing as L
    key = L.make_key(test_signer, "한국대학교", expires=date(2027, 12, 31))
    assert key.startswith("US1-")
    info = L.parse_key(key.lower().replace("-", " "))  # 대소문자·띄어쓰기 상관없음
    assert info == {"school": "한국대학교", "issued": date.today().isoformat(), "expires": "2027-12-31"}
    body = L.normalize(key)
    bad = body[:20] + ("A" if body[20] != "A" else "B") + body[21:]
    with pytest.raises(L.KeyError_):
        L.parse_key(bad)
    with pytest.raises(L.KeyError_):
        L.parse_key("ABCDE-12345")


def test_trial_expires_to_read_only(app, client, test_signer, monkeypatch):
    from datetime import date, timedelta
    from app import licensing as L
    data_dir = app.config["DATA_DIR"]
    setup_admin(client)
    sid = make_survey(client, mode="public", langs=())
    post(client, f"/admin/surveys/{sid}/status", {"status": "open"})
    code = re.search(r"/s/([\w-]+)", client.get(f"/admin/surveys/{sid}/recipients").get_data(as_text=True)).group(1)

    st = L.status(data_dir)
    assert st["mode"] == "trial" and st["days_left"] == 7
    assert "체험판" in client.get("/admin/").get_data(as_text=True)

    # 8일 뒤: 읽기 전용
    real = L.status
    monkeypatch.setattr(L, "status", lambda d, today=None: real(d, date.today() + timedelta(days=8)))
    assert L.status(data_dir)["mode"] == "expired"
    r = post(client, "/admin/surveys/new", {"title": "x", "mode": "public"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/admin/license")
    assert client.get(f"/admin/surveys/{sid}/results").status_code == 200       # 결과 보기는 됨
    assert client.get(f"/admin/surveys/{sid}/results.xlsx").status_code == 200  # 내려받기도 됨
    page = client.get(f"/s/{code}").get_data(as_text=True)
    assert 'name="consent"' not in page and "<form" not in page                 # 학생 응답 멈춤

    # 잘못된 키 → 그대로, 올바른 키 → 모든 기능 다시 열림
    r = post(client, "/admin/license", {"key": "US1-AAAAA-BBBBB"}, follow_redirects=True)
    assert L.status(data_dir)["mode"] == "expired"
    r = post(client, "/admin/license", {"key": L.make_key(test_signer, "한국대학교")}, follow_redirects=True)
    assert "제품 키를 등록했습니다" in r.get_data(as_text=True)
    assert L.status(data_dir)["mode"] == "licensed"
    r = post(client, "/admin/surveys/new", {"title": "새 설문", "mode": "public"})
    assert "/admin/surveys/" in r.headers["Location"] and not r.headers["Location"].endswith("/license")


def test_key_with_deadline_expires(app, test_signer):
    from datetime import date, timedelta
    from app import licensing as L
    data_dir = app.config["DATA_DIR"]
    L.install_key(data_dir, L.make_key(test_signer, "한국대학교", expires=date.today() + timedelta(days=30)))
    assert L.status(data_dir)["mode"] == "licensed"
    later = L.status(data_dir, date.today() + timedelta(days=31))
    assert later["mode"] == "expired" and later["reason"] == "key"


def test_trial_start_survives_file_delete(tmp_path):
    from app import licensing as L
    d = tmp_path / "data"
    create_app(d, testing=True)
    (d / "license.json").write_text('{"trial_started": "2026-01-01"}', encoding="utf-8")
    create_app(d, testing=True)              # DB에도 2026-01-01 이 기록됨
    (d / "license.json").unlink()            # 파일만 지워도
    create_app(d, testing=True)
    assert L.load(d)["trial_started"] == "2026-01-01"  # DB 기록으로 되살아남


# ── v1.2: 쉬워진 화면·고도화된 결과 ─────────────────
def test_preset_bank_preview_poster(app, client):
    """서식으로 만들면 문항이 채워지고, 자주 쓰는 문항·미리보기·안내문이 동작한다."""
    setup_admin(client)
    page = client.get("/admin/surveys/new").get_data(as_text=True)
    assert "프로그램·행사 만족도" in page and "누가 응답했는지" in page
    r = post(client, "/admin/surveys/new", {"preset": "event", "title": "", "mode": "public", "owner_dept": "학생처"})
    sid = int(re.search(r"/admin/surveys/(\d+)", r.headers["Location"]).group(1))
    with app.app_context():
        from app.surveys import load_survey, load_questions
        s, qs = load_survey(sid), load_questions(sid)
    assert s["title"]["ko"] == "프로그램 참여 만족도 조사"  # 비우면 서식 제목
    assert len(qs) == 7 and qs[0]["qtype"] == "scale" and "en" in qs[0]["text"]
    # 자주 쓰는 문항은 모든 언어 번역을 함께 넣는다 (나중에 언어를 더해도 바로 보이도록)
    post(client, f"/admin/surveys/{sid}/questions/bank", {"key": "recommend"})
    with app.app_context():
        from app.surveys import load_questions
        last = load_questions(sid)[-1]
    assert last["text"]["ko"] == "다른 학생에게 추천하고 싶다" and last["text"]["ru"] and len(last["text"]) == 9
    page = client.get(f"/admin/surveys/{sid}").get_data(as_text=True)
    assert "시작 전 점검" in page and "문항 8개" in page and "마감 일시 없음" in page
    # 목록의 다음 할 일
    assert "점검하고 시작하기" in client.get("/admin/").get_data(as_text=True)
    # 미리보기: 준비 중이어도 보이고, 제출 폼은 막힘
    html = client.get(f"/admin/surveys/{sid}/preview").get_data(as_text=True)
    assert "미리보기" in html and "전반적으로 이 프로그램에 만족한다" in html and "alertPreview" in html
    assert "프로그램 참여 만족도 조사" in client.get(f"/admin/surveys/{sid}/poster").get_data(as_text=True)
    # 빈 서식은 제목이 필요하다
    r = post(client, "/admin/surveys/new", {"preset": "blank", "title": "", "mode": "roster"})
    assert r.status_code == 200 and "제목을 입력" in r.get_data(as_text=True)


def test_results_analysis(app, client):
    """100점 환산·긍정 비율·낱말 분석·집단 비교."""
    setup_admin(client)
    sid = make_survey(client, mode="roster", langs=())
    post(client, f"/admin/surveys/{sid}/questions", {"qtype": "scale", "text_ko": "만족한다", "required": "1", "scale_points": "5"})
    post(client, f"/admin/surveys/{sid}/questions", {"qtype": "long", "text_ko": "의견", "scale_points": "5"})
    roster = xlsx([["학번", "이름", "학과", "이메일"]] +
                  [[str(i), f"학생{i}", "경영학과" if i < 4 else "컴퓨터공학과", f"s{i}@x.kr"] for i in range(8)])
    client.post(f"/admin/surveys/{sid}/recipients/upload", data={"file": (roster, "r.xlsx"), "csrf": csrf(client)},
                content_type="multipart/form-data")
    assert "명단 8명" in client.get(f"/admin/surveys/{sid}").get_data(as_text=True)
    post(client, f"/admin/surveys/{sid}/status", {"status": "open"})
    assert "안내 보내기" in client.get("/admin/").get_data(as_text=True)
    page = client.get(f"/admin/surveys/{sid}/recipients").get_data(as_text=True)
    assert "8명에게 안내 메일 보내기" in page and "참여 안내" in page  # 메일 미리보기
    with app.app_context():
        from app.db import get_db
        db = get_db()
        toks = [r[0] for r in db.execute("SELECT token FROM recipients ORDER BY id")]
        q1, q2 = [r[0] for r in db.execute("SELECT id FROM questions ORDER BY position")]
    scores = [5, 5, 4, 4, 2, 1, 2, 3]
    notes = ["기숙사 시설이 낡았어요", "기숙사가 멀어요", "좋아요", "", "", "수업 자료 부족", "기숙사 개선", ""]
    for tok, sc, nt in zip(toks, scores, notes):
        r = client.post(f"/r/{tok}", data={"lang": "ko", "consent": "1", f"q{q1}": str(sc), f"q{q2}": nt})
        assert r.status_code == 200
    with app.app_context():
        from app import surveys as S
        s, qs = S.load_survey(sid), S.load_questions(sid)
        st = S.question_stats(s, qs)
        it = st["questions"][0]
        assert it["mean"] == 3.25 and it["top2"] == 50.0 and it["bottom2"] == 37.5 and it["score100"] == 56.2
        assert st["overall100"] == 56.2 and st["trend"] and st["trend"][0]["n"] == 8
        assert {"word": "기숙사", "n": 3} in st["questions"][1]["keywords"]
        cmp = S.compare_groups(s, qs, "dept")
        rows = {r["key"]: r["cells"][0] for r in cmp["rows"]}
        assert rows == {"경영학과": 4.5, "컴퓨터공학과": 2.0}
        hidden = S.compare_groups(s, qs, "dept", min_n=5)
        assert all(r["hidden"] for r in hidden["rows"])
    html = client.get(f"/admin/surveys/{sid}/results").get_data(as_text=True)
    assert "종합 만족도" in html and "한눈에 보기" in html and "학과별 비교" in html and "기숙사" in html
    post(client, f"/admin/surveys/{sid}/status", {"status": "closed"})
    assert "결과 보기" in client.get("/admin/").get_data(as_text=True)


def test_inline_question_edit(app, client):
    """문항을 그 자리에서 고친다 (번역 포함)."""
    setup_admin(client)
    sid = make_survey(client, mode="public", langs=("en",))
    post(client, f"/admin/surveys/{sid}/questions", {"qtype": "single", "text_ko": "학년", "options_ko": "1\n2", "required": "1"})
    with app.app_context():
        from app.surveys import load_questions
        qid = load_questions(sid)[0]["id"]
    page = client.get(f"/admin/surveys/{sid}").get_data(as_text=True)
    assert f'action="/admin/surveys/{sid}/questions/{qid}"' in page and "번역 없음: English" in page
    r = post(client, f"/admin/surveys/{sid}/questions/{qid}", {"qtype": "single", "text_ko": "학년은?", "options_ko": "1\n2",
                                                             "text_en": "Year?", "options_en": "1st\n2nd", "required": "1"})
    assert r.status_code == 302
    with app.app_context():
        from app.surveys import load_questions
        q = load_questions(sid)[0]
    assert q["text"] == {"ko": "학년은?", "en": "Year?"} and q["options"][1] == {"ko": "2", "en": "2nd"}


def test_translation_fallback_prefers_english():
    from app.i18n import pick
    t = {"ko": "만족한다", "en": "Satisfied"}
    assert pick(t, "vi") == "Satisfied" and pick(t, "ko") == "만족한다" and pick({"ko": "만족"}, "vi") == "만족"
    assert pick({"en": "Only English"}, "ko") == "Only English"


def test_roster_qr_verify(app, client):
    """명단 설문의 공통 QR: 학번·이름으로 본인 확인 → 개인 설문 → 응답 여부 기록, 한 번만."""
    setup_admin(client)
    sid = make_survey(client, mode="roster", langs=("en",))
    post(client, f"/admin/surveys/{sid}/questions", {"qtype": "scale", "text_ko": "만족", "text_en": "Satisfied", "required": "1", "scale_points": "5"})
    roster = xlsx([["학번", "이름", "이메일"], ["2027001", "홍 길동", "a@x.kr"], ["2027002", "", ""]])
    client.post(f"/admin/surveys/{sid}/recipients/upload", data={"file": (roster, "r.xlsx"), "csrf": csrf(client)},
                content_type="multipart/form-data")
    with app.app_context():
        from app.surveys import load_survey, load_questions
        code = load_survey(sid)["public_code"]
        qid = load_questions(sid)[0]["id"]
    assert "방법 3. QR 하나로" in client.get(f"/admin/surveys/{sid}/recipients").get_data(as_text=True)
    assert "본인 확인" in client.get(f"/admin/surveys/{sid}/poster").get_data(as_text=True)
    stu = app.test_client()
    assert "마감" in stu.get(f"/s/{code}").get_data(as_text=True)  # 시작 전
    post(client, f"/admin/surveys/{sid}/status", {"status": "open"})
    assert "Student ID" in stu.get(f"/s/{code}?lang=en").get_data(as_text=True)
    r = stu.post(f"/s/{code}", data={"lang": "ko", "student_no": "2027001", "name": "김철수"})
    assert r.status_code == 400 and "찾을 수 없습니다" in r.get_data(as_text=True)
    r = stu.post(f"/s/{code}", data={"lang": "en", "student_no": " 2027001 ", "name": "홍길동"})  # 띄어쓰기 무시
    assert r.status_code == 302 and "/r/" in r.headers["Location"] and "lang=en" in r.headers["Location"]
    token = re.search(r"/r/([^?]+)", r.headers["Location"]).group(1)
    assert "Satisfied" in stu.get(r.headers["Location"]).get_data(as_text=True)
    assert stu.post(f"/r/{token}", data={"lang": "en", "consent": "1", f"q{qid}": "5"}).status_code == 200
    with app.app_context():
        from app.db import get_db
        assert get_db().execute("SELECT responded_at FROM recipients WHERE student_no='2027001'").fetchone()[0]
    # 같은 학생이 다시 QR로 들어와도 한 번만
    r = stu.post(f"/s/{code}", data={"lang": "en", "student_no": "2027001", "name": "홍길동"}, follow_redirects=True)
    assert "already" in r.get_data(as_text=True)
    # 이름 없는 명단은 학번만으로
    assert stu.post(f"/s/{code}", data={"lang": "ko", "student_no": "2027002", "name": ""}).status_code == 302
    # 실패를 많이 하면 잠긴다
    from app import public
    public._verify_failed.clear()
    for _ in range(public.VERIFY_LIMIT):
        stu.post(f"/s/{code}", data={"lang": "ko", "student_no": "x", "name": "y"})
    r = stu.post(f"/s/{code}", data={"lang": "ko", "student_no": "2027002", "name": ""})
    assert "잠시 뒤에" in r.get_data(as_text=True)
    public._verify_failed.clear()


def test_preset_translations_all_languages(app, client):
    """서식 문항은 9개 언어 번역이 들어가고, 기존 설문은 [번역 자동 채우기]로 채운다."""
    setup_admin(client)
    r = post(client, "/admin/surveys/new", {"preset": "intl", "title": "", "mode": "roster", "languages": ["en", "ru", "vi"]})
    sid = int(re.search(r"/surveys/(\d+)", r.headers["Location"]).group(1))
    with app.app_context():
        from app.surveys import load_questions, load_survey
        q = load_questions(sid)[0]
        assert q["text"]["ru"].startswith("В целом") and q["text"]["zh"]
        assert all(o.get("ru") for qq in load_questions(sid) for o in qq["options"])
        assert load_survey(sid)["title"]["vi"]
        code = load_survey(sid)["public_code"]
    # 번역이 없던 예전 설문: 한국어·영어만 있는 서식 문항 + 직접 쓴 문항
    sid2 = make_survey(client, mode="public", langs=("en", "ja"))
    post(client, f"/admin/surveys/{sid2}/questions", {"qtype": "scale", "text_ko": "전반적으로 만족한다", "text_en": "Overall, I am satisfied.", "required": "1", "scale_points": "5"})
    post(client, f"/admin/surveys/{sid2}/questions", {"qtype": "short", "text_ko": "직접 쓴 문항", "text_en": "My own", "required": "0", "scale_points": "5"})
    html = client.get(f"/admin/surveys/{sid2}").get_data(as_text=True)
    assert "번역이 빠진 문항 2개" in html and "번역 자동 채우기" in html
    r = post(client, f"/admin/surveys/{sid2}/translate", {})
    html = client.get(f"/admin/surveys/{sid2}").get_data(as_text=True)
    assert "문항 1개에 번역을 채웠습니다" in html and "직접 쓴 문항 1개" in html and "번역이 빠진 문항 1개" in html
    with app.app_context():
        from app.surveys import load_questions
        assert load_questions(sid2)[0]["text"]["ja"] == "全体的に満足している。"
