"""프로그램 아이콘(.ico) 만들기 — 답안지 마크: 먹색 둥근 사각형 위의 답안 동그라미(하나는 빨강으로 칠함).

  python tools/make_icon.py   → install/univsurvey.ico, app/static/mark-512.png
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
INK_TOP, INK_BOT = (40, 47, 63), (18, 22, 31)
RED, WHITE = (199, 53, 74), (255, 255, 255)
SS = 8  # 초과 표본(가장자리를 매끈하게)


def render(size: int) -> Image.Image:
    S = size * SS
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    # 바탕: 위→아래 은은한 먹색 그라데이션의 둥근 사각형
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / (S - 1)
        gd.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(INK_TOP, INK_BOT)) + (255,))
    mask = Image.new("L", (S, S), 0)
    pad = round(S * (0.02 if size <= 24 else 0.04))
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, S - pad, S - pad], radius=round(S * 0.22), fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # 위쪽 가장자리 빛 한 줄 (입체감)
    d.rounded_rectangle([pad, pad, S - pad, S - pad], radius=round(S * 0.22), outline=(255, 255, 255, 28), width=max(SS, round(S * 0.008)))

    def bubble(cx, cy, w, h, fill=None, outline=None, stroke=0):
        box = [cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2]
        d.rounded_rectangle(box, radius=h / 2, fill=fill, outline=outline, width=round(stroke))

    if size <= 24:
        # 작은 크기: 두 개만, 굵게
        w, h = S * 0.58, S * 0.22
        bubble(S / 2, S * 0.34, w, h, fill=RED)
        bubble(S / 2, S * 0.66, w, h, outline=WHITE, stroke=S * 0.075)
    else:
        w, h, st = S * 0.25, S * 0.125, S * 0.03
        cols, rows = (S * 0.335, S * 0.665), (S * 0.32, S * 0.50, S * 0.68)
        marked = {(1, 0): RED, (0, 1): WHITE}  # 칠한 답
        for r, cy in enumerate(rows):
            for c, cx in enumerate(cols):
                if (c, r) in marked:
                    bubble(cx, cy, w, h, fill=marked[(c, r)])
                else:
                    bubble(cx, cy, w - st, h - st, outline=(126, 134, 150, 255), stroke=st)
    return img.resize((size, size), Image.LANCZOS)


def main():
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    imgs = [render(s) for s in sizes]
    out = ROOT / "install" / "univsurvey.ico"
    imgs[-1].save(out, format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs[:-1])
    render(512).save(ROOT / "app" / "static" / "mark-512.png")
    # 미리보기
    prev = Image.new("RGBA", (sum(sizes) + 20 * len(sizes) + 20, 296), (241, 243, 242, 255))
    x = 20
    for s, im in zip(sizes, imgs):
        prev.paste(im, (x, 20 + 256 - s), im)
        x += s + 20
    prev.save(ROOT / "build" / "icon_preview.png")
    print("아이콘:", out)


if __name__ == "__main__":
    (ROOT / "build").mkdir(exist_ok=True)
    main()
