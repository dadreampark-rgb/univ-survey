# 대학 설문조사 자동화 프로그램 v1.2

한국대학유학생실무자협의회가 회원 대학에 무료로 보급하는 설치형 학생 설문 프로그램입니다.

- 제작: 한국대학유학생실무자협의회
- 문의·제품 키 신청: dadreampark@gmail.com
설치와 운영 방법은 [docs/설치_운영_안내서.md](docs/설치_운영_안내서.md)를, 화면 예시는 [docs/screenshots](docs/screenshots)를 보세요.

## 기능
- 쉬운 시작 (v1.2): 서식 7종(행사 만족도, 학교생활, 오리엔테이션, 유학생, 수업, 수요 조사 등)으로 문항이 미리 채워진 설문 만들기, 설문 목록의 '다음 할 일' 버튼, 시작 전 점검표, 학생 화면 미리보기, 문항 그 자리 편집·자주 쓰는 문항, QR 안내문(A4)
- 결과 분석 (v1.2): 종합 만족도(100점 환산), 긍정·부정 비율, 강점·개선 문항, 날짜별 응답 추이, 응답 시간, 의견 낱말 분석, 학과·학년·국적·언어별 비교표
- 설문 만들기: 객관식(하나/여러 개), 척도(5·7점), 단답·서술형. 문항표 엑셀로 한꺼번에 올리기. 설문 복제
- 다국어: 한국어, English, 中文, Tiếng Việt, O'zbekcha, Монгол, 日本語, العربية(오른쪽→왼쪽 표시) (학생이 언어 선택, 결과는 한국어로 합산)
- 응답 방식: 학생별 개인 링크(기명/익명), 공개 링크·QR
- 명단 엑셀 업로드 → 학교 메일로 안내 발송(발송 한도 지킴) → 미응답자에게만 재발송. 개인 링크 목록 엑셀(LMS·문자용)
- 응답률: 학과·학년·국적별. 결과: 문항별 통계(평균·표준편차), 집단별 비교, 서술형 모아 보기, 엑셀 내려받기, 인쇄·PDF용 화면
- 개인정보: 수집·이용 동의, 익명 설문의 신원 분리, 5명 미만 집단 가림, 보관 기간 지나면 명단 자동 삭제, 감사 기록
- 제품 키: 설치할 때 또는 관리자 화면에서 협의회 발급 키(서명 확인, 인터넷 불필요) 입력. 키가 없으면 7일 체험, 그 뒤 읽기 전용
- 업데이트: 새 버전 자동 확인 → 알림 띠 → [지금 업데이트] 버튼. 전자서명 확인, 자동 백업, 실패 시 자동 되돌리기, 오프라인 파일 업데이트

## 폴더
```
app/            프로그램 본체 (Flask)
launcher.py     실행기 (버전 전환·자동 복구)
install/        setup.iss·service.ps1·postinstall.py (Windows 설치 파일), install.ps1·install.sh (스크립트 설치)
tools/          keygen.py (서명 키), issue_key.py (학교용 제품 키 발급), build_manual.py (사용 매뉴얼 PDF), build_release.py (업데이트 배포 파일), build_setup.py (Windows 설치 파일 .exe), build_installer.py (스크립트 설치 묶음)
tests/          자동 시험 (pytest)
docs/           사용_매뉴얼.pdf (담당 교직원용, 원본 manual/), 설치·운영 안내서, 화면 예시
keys/           서명 비밀 키 — 절대 외부 공유·커밋 금지 (.gitignore 처리됨)
```

## 개발자용
```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt pytest requests
.venv/Scripts/python -m app.server --port 8080 --data ./data   # 개발 실행 (버튼 업데이트는 설치본에서만 동작)
.venv/Scripts/python -m pytest tests                            # 시험
```

## 라이선스
[MIT 라이선스](LICENSE) — 누구나 무료로 쓰고, 고치고, 다시 배포할 수 있습니다. 배포할 때 저작권 표시와 라이선스 문구만 함께 넣으면 됩니다.
함께 들어 있는 Pretendard 글꼴은 SIL Open Font License 1.1을 따릅니다 (`app/static/fonts/OFL-Pretendard.txt`).
