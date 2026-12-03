"""협의회 업데이트 서명 키 만들기 (최초 1회, 키 보관 책임자가 실행).

  python tools/keygen.py keys/

- keys/update_private.pem : 비밀키. 절대 공유·업로드 금지. 2인 이상이 안전한 곳(암호화 USB 등)에 나누어 보관.
- app/update_key.py       : 공개키. 프로그램에 들어가며 공개되어도 안전함.
"""
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parent.parent


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "keys")
    out.mkdir(parents=True, exist_ok=True)
    priv_path = out / "update_private.pem"
    if priv_path.exists():
        sys.exit(f"이미 비밀키가 있습니다: {priv_path} (덮어쓰면 기존 설치본이 업데이트를 받을 수 없습니다)")
    key = Ed25519PrivateKey.generate()
    priv_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                            serialization.NoEncryption()))
    pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    (ROOT / "app" / "update_key.py").write_text(
        '"""협의회 업데이트 서명 공개키 (tools/keygen.py가 만든다). 공개되어도 안전하다."""\n'
        f'PUBLIC_KEY_HEX = "{pub}"\n', encoding="utf-8")
    print("비밀키:", priv_path)
    print("공개키:", pub, "→ app/update_key.py 에 기록했습니다.")


if __name__ == "__main__":
    main()
