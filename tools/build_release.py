"""새 버전 배포 파일 만들기 (협의회 배포 담당).

  python tools/build_release.py --key keys/update_private.pem --notes "보고서 기능 추가" --notes "오류 수정" [--security]

만들어지는 파일 (dist/<버전>/)
  update-<버전>.zip   : 프로그램 본체 (GitHub Releases에 올림)
  manifest.json       : 버전·바뀐 점·SHA-256·전자서명 (GitHub Releases에 올림)
  offline-<버전>.zip  : 인터넷이 막힌 대학용 묶음 (관리자 화면에서 파일로 올림)
"""
import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

from cryptography.hazmat.primitives import serialization

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def build_payload() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for base in ("app", "lib"):
            d = ROOT / base
            if not d.exists():
                continue
            for p in sorted(d.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts and p.suffix not in (".pyc",):
                    z.write(p, p.relative_to(ROOT).as_posix())
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--notes", action="append", default=[])
    ap.add_argument("--security", action="store_true", help="보안 업데이트로 표시")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args()

    version = re.search(r'VERSION\s*=\s*"([^"]+)"', (ROOT / "app" / "version.py").read_text(encoding="utf-8")).group(1)
    from app.db import MIGRATIONS
    payload = build_payload()
    manifest = {
        "version": version,
        "released_at": date.today().isoformat(),
        "notes": a.notes,
        "security": a.security,
        "schema": len(MIGRATIONS),
        "url": f"update-{version}.zip",
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    key = serialization.load_pem_private_key(Path(a.key).read_bytes(), password=None)
    msg = f"{manifest['version']}\n{manifest['sha256']}\n{manifest['schema']}\n".encode()
    manifest["signature"] = key.sign(msg).hex()

    out = Path(a.out) / version
    out.mkdir(parents=True, exist_ok=True)
    (out / f"update-{version}.zip").write_bytes(payload)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    with zipfile.ZipFile(out / f"offline-{version}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        z.writestr("payload.zip", payload)
    print(f"버전 {version} 배포 파일을 만들었습니다: {out}")


if __name__ == "__main__":
    main()
