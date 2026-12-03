"""Windows 설치 파일(.exe) 만들기 — 파이썬 실행 환경까지 들어 있어 학교 서버에 따로 설치할 것이 없다.

  python tools/build_setup.py          → dist/UnivSurvey-Setup-<버전>.exe

필요: Inno Setup 6 (무료, `winget install JRSoftware.InnoSetup`), 인터넷(처음 한 번 파이썬 내려받기)
"""
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY_VER = "3.12.10"  # 배포용 내장 파이썬 (python.org 공식 embeddable 패키지)
PY_URL = f"https://www.python.org/ftp/python/{PY_VER}/python-{PY_VER}-embed-amd64.zip"


def find_iscc() -> str:
    cands = [os.environ.get("ISCC", ""),
             str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe"),
             r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe", r"C:\Program Files\Inno Setup 6\ISCC.exe"]
    for c in cands:
        if c and Path(c).exists():
            return c
    sys.exit("Inno Setup 6 이 없습니다: winget install JRSoftware.InnoSetup")


def main():
    ver = re.search(r'VERSION\s*=\s*"([^"]+)"', (ROOT / "app" / "version.py").read_text(encoding="utf-8")).group(1)
    iscc = find_iscc()
    cache = ROOT / "build" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    emb = cache / Path(PY_URL).name
    if not emb.exists():
        print("파이썬 내려받는 중:", PY_URL)
        urllib.request.urlretrieve(PY_URL, emb)

    stage = ROOT / "build" / "setup_stage"
    if stage.exists():
        shutil.rmtree(stage)
    rt = stage / "runtime"
    rt.mkdir(parents=True)
    with zipfile.ZipFile(emb) as z:
        z.extractall(rt)
    # ._pth 파일이 있으면 PYTHONPATH 를 무시하므로 지운다 (실행기가 버전 폴더를 PYTHONPATH 로 넘김)
    for p in rt.glob("python*._pth"):
        p.unlink()

    print("구성요소 넣는 중 (flask, waitress, openpyxl, cryptography, qrcode)")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check",
                    "--target", str(rt / "Lib" / "site-packages"), "-r", str(ROOT / "requirements.txt"),
                    "--only-binary=:all:", "--platform", "win_amd64", "--python-version", PY_VER[:4],
                    "--implementation", "cp"], check=True)
    shutil.rmtree(rt / "Lib" / "site-packages" / "bin", ignore_errors=True)

    ign = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(ROOT / "app", stage / "versions" / ver / "app", ignore=ign)
    shutil.copy2(ROOT / "launcher.py", stage)
    shutil.copy2(ROOT / "install" / "postinstall.py", stage)
    shutil.copy2(ROOT / "install" / "service.ps1", stage)
    shutil.copytree(ROOT / "docs", stage / "docs", ignore=shutil.ignore_patterns("manual", "screenshots"))  # 매뉴얼 원본·화면 예시는 저장소에만

    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    subprocess.run([iscc, "/Q", f"/DAppVersion={ver}", f"/DStage={stage}", f"/O{out}",
                    str(ROOT / "install" / "setup.iss")], check=True)
    exe = out / f"UnivSurvey-Setup-{ver}.exe"
    print(f"설치 파일: {exe} ({exe.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
