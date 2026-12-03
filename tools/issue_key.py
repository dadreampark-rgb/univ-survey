"""협의회용: 학교에 줄 제품 키 만들기.

  python tools/issue_key.py "한국대학교"                 # 기한 없는 키
  python tools/issue_key.py "한국대학교" --until 2027-12-31  # 기한 있는 키

- 업데이트 서명에 쓰는 비밀키(keys/update_private.pem)로 서명한다. 이 키가 있는 PC에서만 실행할 수 있다.
- 발급 기록은 keys/issued_keys.csv 에 쌓인다(업로드 금지 폴더).
- 키에는 학교 이름, 발급일, 기한만 들어 있다. 개인정보는 넣지 않는다.
"""
import argparse
import csv
import sys
from datetime import date, datetime
from pathlib import Path

from cryptography.hazmat.primitives import serialization

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.licensing import make_key, parse_key  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="학교용 제품 키 발급")
    ap.add_argument("school", help="학교 이름 (키 안에 들어가고 관리자 화면에 표시됨)")
    ap.add_argument("--until", help="사용 기한 YYYY-MM-DD (비우면 기한 없음)")
    ap.add_argument("--key", default=str(ROOT / "keys" / "update_private.pem"), help="협의회 비밀키 파일")
    ap.add_argument("--memo", default="", help="발급 기록에 남길 메모 (담당 부서 등)")
    a = ap.parse_args()

    priv = serialization.load_pem_private_key(Path(a.key).read_bytes(), password=None)
    until = date.fromisoformat(a.until) if a.until else None
    key = make_key(priv, a.school, expires=until)
    info = parse_key(key)  # 공개키로 바로 확인 (프로그램에 든 공개키와 짝이 맞는지)

    log = ROOT / "keys" / "issued_keys.csv"
    new = not log.exists()
    with log.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["발급 시각", "학교", "기한", "메모", "제품 키"])
        w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M"), info["school"], info["expires"] or "없음", a.memo, key])

    print(f"학교: {info['school']}  /  기한: {info['expires'] or '없음'}")
    print(key)


if __name__ == "__main__":
    main()
