"""언어 선택에 쓰는 작은 국기 그림 (SVG, 인터넷 없이 그려짐).

언어와 나라가 꼭 하나로 맞지는 않으므로 학생이 가장 쉽게 알아보는 나라를 골랐다
(영어 = 영국, 아랍어 = 사우디아라비아). 국기 옆에는 늘 언어 이름을 글자로 함께 적는다.
Windows는 국기 이모지를 글자(KR, CN…)로 보여 주므로 이모지 대신 SVG를 쓴다.
"""
import math

from markupsafe import Markup


def _star(cx, cy, r, rot=-90, fill="#FFDE00"):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.382
        a = math.radians(rot + i * 36)
        pts.append(f"{cx + rr * math.cos(a):.2f},{cy + rr * math.sin(a):.2f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def _bars(cx, cy, angle, pattern):
    """태극기 괘: pattern은 위에서부터 세 줄, 1=이어진 막대, 0=끊긴 막대."""
    out = [f'<g transform="rotate({angle} {cx} {cy})" fill="#000">']
    for i, solid in enumerate(pattern):
        y = cy - 1.55 + i * 1.15
        if solid:
            out.append(f'<rect x="{cx - 1.9}" y="{y:.2f}" width="3.8" height="0.75"/>')
        else:
            out.append(f'<rect x="{cx - 1.9}" y="{y:.2f}" width="1.65" height="0.75"/>'
                       f'<rect x="{cx + 0.25}" y="{y:.2f}" width="1.65" height="0.75"/>')
    out.append("</g>")
    return "".join(out)


_KR = ('<rect width="30" height="20" fill="#fff"/>'
       '<g transform="rotate(33.7 15 10)">'
       '<path d="M10 10a5 5 0 0 1 10 0z" fill="#CD2E3A"/><path d="M10 10a5 5 0 0 0 10 0z" fill="#0047A0"/>'
       '<circle cx="12.5" cy="10" r="2.5" fill="#CD2E3A"/><circle cx="17.5" cy="10" r="2.5" fill="#0047A0"/></g>'
       + _bars(7.2, 4.6, -56.3, (1, 1, 1)) + _bars(22.8, 15.4, -56.3, (0, 0, 0))
       + _bars(22.8, 4.6, 56.3, (1, 0, 1)) + _bars(7.2, 15.4, 56.3, (0, 1, 0)))

_GB = ('<svg viewBox="0 0 60 30" width="30" height="20" preserveAspectRatio="none">'
       '<clipPath id="ukc"><path d="M30 15h30v15zv15H0zH0V0zV0h30z"/></clipPath>'
       '<rect width="60" height="30" fill="#012169"/>'
       '<path d="M0 0l60 30M60 0L0 30" stroke="#fff" stroke-width="6"/>'
       '<path d="M0 0l60 30M60 0L0 30" clip-path="url(#ukc)" stroke="#C8102E" stroke-width="4"/>'
       '<path d="M30 0v30M0 15h60" stroke="#fff" stroke-width="10"/>'
       '<path d="M30 0v30M0 15h60" stroke="#C8102E" stroke-width="6"/></svg>')

_CN = ('<rect width="30" height="20" fill="#DE2910"/>' + _star(5, 5, 3)
       + _star(10, 2, 1, -55) + _star(12, 4, 1, -30) + _star(12, 7, 1, 0) + _star(10, 9, 1, 20))

_VN = '<rect width="30" height="20" fill="#DA251D"/>' + _star(15, 10.4, 6)

_UZ = ('<rect width="30" height="20" fill="#fff"/><rect width="30" height="6.4" fill="#0099B5"/>'
       '<rect y="13.6" width="30" height="6.4" fill="#1EB53A"/>'
       '<rect y="6.4" width="30" height=".55" fill="#CE1126"/><rect y="13.05" width="30" height=".55" fill="#CE1126"/>'
       '<circle cx="4.6" cy="3.2" r="2.2" fill="#fff"/><circle cx="5.4" cy="3.2" r="1.85" fill="#0099B5"/>'
       + "".join(f'<circle cx="{8.2 + 1.3 * c}" cy="{1.4 + 1.3 * r}" r=".42" fill="#fff"/>'
                 for r in range(3) for c in range(4) if not (r == 0 and c < 2) and not (r == 1 and c == 0)))

_MN = ('<rect width="30" height="20" fill="#C4272F"/><rect x="10" width="10" height="20" fill="#015197"/>'
       '<g fill="#F9CF02"><circle cx="5" cy="4.2" r="1.1"/><circle cx="5" cy="7.3" r="1.5"/>'
       '<rect x="2.2" y="9.4" width="5.6" height=".8"/><rect x="2.2" y="15.3" width="5.6" height=".8"/>'
       '<rect x="2.2" y="10.8" width=".9" height="4"/><rect x="6.9" y="10.8" width=".9" height="4"/>'
       '<circle cx="5" cy="12.8" r="1.4"/></g>')

_JP = '<rect width="30" height="20" fill="#fff"/><circle cx="15" cy="10" r="6" fill="#BC002D"/>'

_SA = ('<rect width="30" height="20" fill="#006C35"/>'
       '<path d="M7 8.2c1.2-1.4 2 .8 3.2-.6s1.8.8 3-.4 2 .9 3.3-.5 1.8.8 3 .2 1.6.6 3.2-.4" '
       'stroke="#fff" stroke-width=".9" fill="none" stroke-linecap="round"/>'
       '<path d="M8.5 13.2h13" stroke="#fff" stroke-width=".9" stroke-linecap="round"/>'
       '<path d="M21.5 12.6l1.6.6-1.6.6z" fill="#fff"/>')

_RU = ('<rect width="30" height="20" fill="#fff"/><rect y="6.67" width="30" height="6.67" fill="#0039A6"/>'
       '<rect y="13.33" width="30" height="6.67" fill="#D52B1E"/>')

FLAGS = {"ko": _KR, "en": _GB, "zh": _CN, "vi": _VN, "uz": _UZ, "mn": _MN, "ja": _JP, "ar": _SA, "ru": _RU}


def flag(lang: str, height: int = 16) -> Markup:
    body = FLAGS.get(lang)
    if not body:
        return Markup("")
    w = round(height * 1.5)
    if body.startswith("<svg"):  # 영국 국기는 따로 그린 svg를 감싼다
        inner = body.replace('width="30" height="20"', 'width="30" height="20" x="0" y="0"')
        return Markup(f'<svg class="flag" viewBox="0 0 30 20" width="{w}" height="{height}" aria-hidden="true">{inner}</svg>')
    return Markup(f'<svg class="flag" viewBox="0 0 30 20" width="{w}" height="{height}" aria-hidden="true">{body}</svg>')
