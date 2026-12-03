"""대학에 배포할 설치 묶음 만들기.

  python tools/build_installer.py              # dist/univ-survey-setup-<버전>.zip
  python tools/build_installer.py --wheels     # 인터넷이 막힌 서버용: 필요한 구성요소(Windows·Linux)를 함께 넣음
"""
import argparse
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wheels", action="store_true")
    a = ap.parse_args()
    ver = re.search(r'VERSION\s*=\s*"([^"]+)"', (ROOT / "app" / "version.py").read_text(encoding="utf-8")).group(1)
    out = ROOT / "dist" / f"univ-survey-setup-{ver}.zip"
    out.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ["launcher.py", "requirements.txt", "install/install.ps1", "install/install.sh", "docs/설치_운영_안내서.md", "docs/사용_매뉴얼.pdf"]:
            p = ROOT / f
            if p.exists():
                z.write(p, Path(f).name)
        for p in sorted((ROOT / "app").rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                z.write(p, p.relative_to(ROOT).as_posix())
        if a.wheels:
            wd = Path(tmp) / "wheels"
            for plat in ("win_amd64", "manylinux2014_x86_64"):
                subprocess.run([sys.executable, "-m", "pip", "download", "-q", "-r", str(ROOT / "requirements.txt"),
                                "-d", str(wd), "--only-binary=:all:", "--platform", plat, "--python-version", "3.12"],
                               check=True)
            for w in wd.iterdir():
                z.write(w, f"wheels/{w.name}")
    print("설치 묶음:", out)


if __name__ == "__main__":
    main()
