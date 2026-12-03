"""사용 매뉴얼 PDF 만들기: docs/manual/manual.html → docs/사용_매뉴얼.pdf (Chrome 필요).

  python tools/build_manual.py

PyMuPDF(fitz)가 있으면 표지를 뺀 쪽에 쪽 번호를 넣는다.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "manual" / "manual.html"
OUT = ROOT / "docs" / "사용_매뉴얼.pdf"
CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "chromium", "chromium-browser",
]


def find_browser():
    for c in CANDIDATES:
        if Path(c).exists() or shutil.which(c):
            return c
    sys.exit("Chrome 또는 Edge를 찾을 수 없습니다.")


def main():
    tmp = OUT.with_suffix(".tmp.pdf")
    subprocess.run([find_browser(), "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                    "--no-pdf-header-footer", "--virtual-time-budget=6000",
                    f"--print-to-pdf={tmp}", SRC.as_uri()], check=True, capture_output=True, timeout=180)
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(tmp)
        for i, page in enumerate(doc):
            if i == 0:
                continue
            r = page.rect
            page.insert_text((r.width / 2 - 4, r.height - 28), str(i + 1), fontsize=8, fontname="helv",
                             color=(0.36, 0.40, 0.46))
        doc.save(OUT, garbage=3, deflate=True)
        doc.close()
        tmp.unlink()
    except ImportError:
        tmp.replace(OUT)
    print("매뉴얼:", OUT)


if __name__ == "__main__":
    main()
