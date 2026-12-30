#!/usr/bin/env python3
"""Bold YouTube thumbnails for RankBench and Tech4U: big words, one clear drawing, one red tag.

  python3 thumb.py old-videos.json OUTDIR          (needs Playwright + Chromium)
Each entry: {"id", "site": "rankbench"|"tech4u", "top", "big", "tag", "art", "bg"}. All drawings are our own.
"""
import base64, html, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'film/assets'
E = html.escape
b64 = lambda p: base64.b64encode(Path(p).read_bytes()).decode()
BG = {'blue': ('#1238c9', '#050b2e'), 'red': ('#c2182b', '#24030a'), 'teal': ('#008c86', '#02201f'), 'purple': ('#6a24d6', '#16052f'),
      'orange': ('#d65a00', '#2a0f00'), 'green': ('#0d8a43', '#02200f')}
W, R, G, Y, K = '#ffffff', '#ff3b30', '#22c55e', '#ffd60a', '#10131c'


def T(x, y, s, t, fill=K, a='middle', extra=''): return f'<text x="{x}" y="{y}" font-size="{s}" fill="{fill}" text-anchor="{a}" {extra}>{E(t)}</text>'
def box(x, y, w, h, r=18, f=W, s='none', sw=0, extra=''): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}" {extra}/>'
def cross(x, y, r=46): d = r * .42; return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{R}" stroke="#fff" stroke-width="7"/><path d="M{x-d} {y-d}L{x+d} {y+d}M{x+d} {y-d}L{x-d} {y+d}" stroke="#fff" stroke-width="{r*.26}" stroke-linecap="round"/>'
def tick(x, y, r=46): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{G}" stroke="#fff" stroke-width="7"/><path d="M{x-r*.45} {y}l{r*.33} {r*.36}l{r*.6} {-r*.68}" fill="none" stroke="#fff" stroke-width="{r*.26}" stroke-linecap="round" stroke-linejoin="round"/>'
def pin(x, y, k=1, f=R): return f'<g transform="translate({x} {y}) scale({k})"><path d="M0 0C-20-45-62-75-62-122a62 62 0 1 1 124 0C62-75 20-45 0 0Z" fill="{f}" stroke="#fff" stroke-width="7"/><circle cy="-122" r="24" fill="#fff"/></g>'
def lines(x, y, ws, gap=30, f='#c9d0de', h=13): return ''.join(box(x, y + i * gap, w, h, 6, f) for i, w in enumerate(ws))
def browser(inner, url=''): return box(20, 50, 460, 400, 24) + f'<path d="M20 74a24 24 0 0 1 24-24h412a24 24 0 0 1 24 24v36H20Z" fill="#dfe4ee"/>' + ''.join(f'<circle cx="{50+i*26}" cy="81" r="8" fill="{c}"/>' for i, c in enumerate((R, Y, G))) + box(135, 66, 320, 30, 15) + T(152, 88, 19, url, '#5b6475', 'start') + inner


def phone(inner): return box(120, 10, 260, 480, 42, '#0b0e15', '#8c97ad', 8) + box(136, 28, 228, 444, 28) + inner
def laptop(f, inner=''): return box(60, 90, 380, 250, 18, '#0b0e15', '#c5ccd8', 8) + box(78, 108, 344, 214, 6, f) + inner + '<path d="M10 350h480l-26 34a18 18 0 0 1-14 6H50a18 18 0 0 1-14-6Z" fill="#c5ccd8"/><rect x="205" y="350" width="90" height="12" rx="6" fill="#8c97ad"/>'
def watch(x, f, sq=True, t='10:09', k=1): 
    face = box(-78, -95, 156, 190, 46, '#0b0e15', '#c5ccd8', 9) + box(-60, -77, 120, 154, 32, f) if sq else f'<circle r="96" fill="#0b0e15" stroke="#c5ccd8" stroke-width="14"/><circle r="76" fill="{f}"/>'
    return f'<g transform="translate({x} 250) scale({k})"><path d="M-52-205h104l12 125H-64ZM-64 80H64L52 205H-52Z" fill="#30384a"/>{face}{T(0, 14, 42, t, W)}</g>'


ART = {
 'suspended': lambda: browser(box(50, 135, 400, 150, 14, '#e8ecf4') + pin(250, 280, .85, '#98a2b5') + box(50, 305, 400, 62, 12, R) + T(250, 348, 36, 'SUSPENDED', W) + lines(50, 390, [300, 220], 24), 'my-business') + cross(455, 130, 52),
 'aianswer': lambda: browser(box(45, 128, 410, 150, 16, '#e6dcff') + T(66, 165, 26, '✦ AI answer', '#6a24d6', 'start') + lines(66, 185, [360, 330, 250], 28, '#b79cf0') + box(45, 300, 410, 120, 16, '#f1f3f8', R, 5, 'stroke-dasharray="14 10"') + T(250, 372, 32, 'your website?', '#7a8394'), 'search'),
 'aimaps': lambda: browser(box(45, 128, 410, 290, 14, '#d9efe0') + '<path d="M45 230h410M190 128v290M340 128v290M45 340h410" stroke="#fff" stroke-width="18"/>' + pin(125, 250, .62, '#98a2b5') + pin(265, 330, .95) + pin(400, 230, .62, '#98a2b5'), 'maps') + f'<g transform="translate(420 405)"><circle r="62" fill="#6a24d6" stroke="#fff" stroke-width="7"/>{T(0, 20, 54, "AI", W)}</g>',
 'nav': lambda: browser(box(45, 128, 190, 290, 12, '#10131c') + ''.join(T(62, 172 + i * 52, 27, t, W, 'start') for i, t in enumerate(('Stuff', 'Things', 'Misc', 'More', 'Other'))) + T(345, 320, 190, '?', R), 'your-shop') ,
 'code': lambda: box(20, 60, 460, 380, 24, '#0b0e15', '#8c97ad', 5) + ''.join(T(48, 125 + i * 54, 32, t, c, 'start') for i, (t, c) in enumerate((('{', W), ('"@type": "Cafe",', '#7ee0a1'), ('"name": "...",', '#7ee0a1'), ('"phone": ???,', '#ff7b72'), ('"hours": ???', '#ff7b72'), ('}', W)))) + cross(435, 385, 50),
 'orphan': lambda: ''.join(f'<path d="{d}" stroke="#fff" stroke-width="9"/>' for d in ('M190 130L90 250', 'M190 130L240 250', 'M90 300L90 370')) + box(130, 60, 120, 80, 14) + box(35, 235, 110, 80, 14) + box(185, 235, 110, 80, 14) + box(35, 365, 110, 80, 14) + box(345, 310, 125, 120, 16, '#ffe4e1', R, 8, 'stroke-dasharray="16 10"') + T(407, 398, 80, '?', R),
 'dupes': lambda: ''.join(f'<g transform="translate({x} {y})">{box(0, 0, 310, 170, 20, W, c, 7)}{pin(55, 125, .6)}{T(105, 65, 30, "My Shop", K, "start")}{lines(105, 85, [160, 120], 28)}</g>' for x, y, c in ((20, 40, '#c5ccd8'), (95, 155, '#c5ccd8'), (170, 270, R))) + cross(455, 280, 46),
 'mobile': lambda: phone(box(150, 60, 200, 60, 8, '#dfe4ee') + ''.join(box(150 + 52 * (i % 4), 140 + 34 * (i // 4), 44, 24, 5, '#8fa4ff') for i in range(16)) + lines(150, 290, [200, 190, 200, 160], 22) + T(250, 440, 22, 'tiny text', '#7a8394')) + cross(375, 215, 56),
 'title': lambda: box(15, 110, 470, 270, 24) + T(45, 165, 25, 'yourshop.com', '#5b6475', 'start') + T(45, 225, 46, 'Home', '#1a49e0', 'start') + box(38, 180, 150, 62, 10, 'none', R, 7) + lines(45, 270, [400, 370, 240], 32) + cross(230, 210, 36),
 'product': lambda: browser(box(45, 130, 185, 185, 14, '#dfe4ee') + T(137, 250, 90, '?', '#98a2b5') + T(255, 165, 30, 'Product 123', K, 'start') + lines(255, 190, [190, 150], 28) + T(255, 300, 44, '$ --', K, 'start') + box(255, 330, 190, 60, 30, '#c9d0de') + T(350, 370, 26, 'Buy now', W), 'shop') + T(135, 385, 34, '0 sales', R),
 'contact': lambda: browser(T(60, 170, 34, 'Contact us', K, 'start') + ''.join(box(60, 195 + i * 62, 380, 46, 10, '#eef1f6', R if i == 1 else '#c9d0de', 5) for i in range(3)) + T(80, 288, 25, 'wrong phone number', R, 'start'), 'contact') + cross(440, 280, 40),
 'broken': lambda: '<g fill="none" stroke-width="46" stroke-linecap="round"><path d="M225 290l-60 60a70 70 0 0 1-99-99l70-70a70 70 0 0 1 95-4" stroke="#fff"/><path d="M285 215l55-55a70 70 0 0 1 99 99l-70 70a70 70 0 0 1-99 0" stroke="#c5ccd8" transform="translate(12 -14)"/></g>' + f'<path d="M225 170l-20-60M275 150l8-62M195 385l-14 58M320 400l28 50" stroke="{Y}" stroke-width="16" stroke-linecap="round"/>' + T(250, 65, 78, '404', W),
 'photo': lambda: box(40, 110, 420, 300, 28, '#0b0e15', '#c5ccd8', 9) + box(150, 65, 200, 70, 18, '#c5ccd8') + '<circle cx="250" cy="260" r="112" fill="#30384a" stroke="#fff" stroke-width="12"/><circle cx="250" cy="260" r="66" fill="#3d5cff"/><circle cx="222" cy="232" r="20" fill="#fff" opacity=".8"/>' + pin(410, 465, .95),
 'speed': lambda: f'<path d="M60 350a190 190 0 0 1 380 0" fill="none" stroke="#30384a" stroke-width="60"/><path d="M60 350a190 190 0 0 1 95-164" fill="none" stroke="{R}" stroke-width="60"/><path d="M345 186a190 190 0 0 1 95 164" fill="none" stroke="{G}" stroke-width="60"/><path d="M250 350L135 262" stroke="#fff" stroke-width="20" stroke-linecap="round"/><circle cx="250" cy="350" r="30" fill="#fff"/>' + T(250, 460, 72, 'SLOW', W),
 'citations': lambda: ''.join(f'<g transform="translate({x} {y}) rotate({r})">{box(0, 0, 330, 105, 16)}{T(20, 45, 28, "Mike Plumbing", K, "start")}{T(20, 84, 28, p, c, "start")}</g>' for x, y, r, p, c in ((30, 50, -3, '555 0101', '#0d8a43'), (120, 185, 3, '555 0110', R), (40, 325, -2, '555 1010', R))) + cross(455, 180, 38) + cross(385, 405, 38),
 'redirect': lambda: ''.join(box(x, y, 130, 82, 16) + T(x + 65, y + 56, 40, t, c) for x, y, t, c in ((20, 60, '301', R), (340, 130, '301', R), (30, 235, '301', R), (340, 330, 'page', '#0d8a43'))) + f'<g fill="none" stroke="{Y}" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"><path d="M165 105Q260 100 325 150M325 150l-10-28M325 150l-29-1M330 195Q240 205 175 255M175 255l8-28M175 255l30-3M175 295Q250 300 325 355M325 355l-9-28M325 355l-29-2"/></g>',
 'hours': lambda: '<circle cx="250" cy="225" r="175" fill="#fff" stroke="#10131c" stroke-width="16"/>' + ''.join(f'<path d="M250 70v28" stroke="#10131c" stroke-width="12" transform="rotate({i*30} 250 225)"/>' for i in range(12)) + '<path d="M250 225V120M250 225l75 45" stroke="#10131c" stroke-width="18" stroke-linecap="round"/>' + f'<g transform="rotate(-6 250 420)">{box(85, 370, 330, 95, 18, R, W, 8)}{T(250, 438, 58, "CLOSED?", W)}</g>',
 'mappin': lambda: box(20, 60, 460, 380, 26, '#d9efe0') + '<path d="M20 190h460M170 60v380M350 60v380M20 340h460" stroke="#fff" stroke-width="24"/>' + pin(130, 330, 1.1) + cross(200, 190, 38) + pin(400, 400, 1.1, G) + tick(445, 262, 34) + f'<path d="M190 345Q270 410 335 385" fill="none" stroke="{K}" stroke-width="10" stroke-dasharray="18 14"/>',
 'laptophp': lambda: laptop('#3d5cff', T(250, 250, 110, '?', W)) + f'<g transform="translate(395 400) rotate(-10)">{box(-85, -48, 170, 86, 14, Y)}{T(0, 16, 52, "$$$", K)}</g>',
 'macbook': lambda: laptop('#10131c', box(110, 140, 125, 150, 24, '#6a24d6') + box(265, 140, 125, 150, 24, '#008c86') + T(172, 235, 60, 'M5', W) + T(327, 235, 60, 'M6', W)),
 'keys': lambda: '<path d="M150 235v-70a100 100 0 0 1 200 0v70" fill="none" stroke="#c5ccd8" stroke-width="40"/>' + box(85, 225, 330, 230, 34, Y) + ''.join(T(150 + i * 67, 375, 100, '*', K) for i in range(4)),
 'tv': lambda: box(10, 70, 480, 290, 18, '#0b0e15', '#c5ccd8', 9) + box(28, 88, 444, 254, 6, '#3d5cff') + T(250, 262, 140, '4K', W) + '<path d="M150 365l-40 60M350 365l40 60" stroke="#c5ccd8" stroke-width="16" stroke-linecap="round"/>' + f'<g transform="translate(395 390) scale(.95)"><path d="M-70-35h140c35 0 50 95 20 95-22 0-28-30-45-30h-90c-17 0-23 30-45 30-30 0-15-95 20-95Z" fill="#fff" stroke="{K}" stroke-width="7"/><path d="M-52-10v28M-66 4h28" stroke="{K}" stroke-width="9"/><circle cx="42" cy="-4" r="9" fill="{R}"/><circle cx="62" cy="14" r="9" fill="{G}"/></g>',
 'pi': lambda: box(10, 150, 230, 200, 18, '#0d8a43', W, 6) + box(85, 205, 75, 75, 6, '#c5ccd8') + ''.join(box(28 + i * 20, 163, 11, 22, 2, Y) for i in range(10)) + box(190, 215, 58, 46, 4, '#c5ccd8') + box(190, 280, 58, 46, 4, '#c5ccd8') + box(290, 130, 200, 240, 24, '#0b0e15', '#c5ccd8', 8) + f'<circle cx="390" cy="235" r="62" fill="none" stroke="{R}" stroke-width="16"/><path d="M365 235h50M390 210v50" stroke="{R}" stroke-width="12"/>' + box(330, 325, 120, 14, 7, '#3d5cff') + T(265, 100, 62, 'VS', Y),
 'watches': lambda: watch(125, '#ff375f') + watch(375, '#3d5cff', False),
 'watchultra': lambda: watch(125, '#3d5cff', False) + watch(375, '#d65a00'),
 'shieldvpn': lambda: '<path d="M250 25l190 65v140c0 125-85 205-190 245C145 435 60 355 60 230V90Z" fill="#fff"/><path d="M250 65l152 52v115c0 98-66 162-152 197Z" fill="#c9d6ff"/>' + T(250, 275, 110, 'VPN', '#1238c9'),
 'shieldav': lambda: '<path d="M250 25l190 65v140c0 125-85 205-190 245C145 435 60 355 60 230V90Z" fill="#fff"/>' + f'<g stroke="{R}" stroke-width="16" stroke-linecap="round"><path d="M155 180l55 30M345 180l-55 30M140 255h65M360 255h-65M160 335l50-32M340 335l-50-32"/></g><ellipse cx="250" cy="260" rx="62" ry="82" fill="{R}"/><path d="M250 180v160" stroke="#fff" stroke-width="8"/><circle cx="250" cy="165" r="32" fill="{R}"/>',
 'boards': lambda: ''.join(box(x, 90, 200, 320, 22) + box(x + 20, 112, 160, 46, 10, c) + ''.join(box(x + 20, 178 + i * 72, 160, 54, 10, '#e8ecf4') + f'<circle cx="{x+46}" cy="{205+i*72}" r="12" fill="{c}"/>' for i in range(3)) for x, c in ((20, '#6a24d6'), (280, '#ff5a5f'))) + f'<circle cx="250" cy="250" r="54" fill="{Y}" stroke="{K}" stroke-width="7"/>' + T(250, 268, 48, 'VS', K),
 'sdcard': lambda: '<path d="M130 40h180l70 75v325a24 24 0 0 1-24 24H130a24 24 0 0 1-24-24V64a24 24 0 0 1 24-24Z" fill="#10131c" stroke="#fff" stroke-width="8"/>' + ''.join(box(138 + i * 34, 62, 20, 62, 4, Y) for i in range(5)) + box(106, 200, 274, 130, 0, R) + T(243, 290, 74, '8K?', W) + T(243, 405, 46, 'microSD', W),
 'cloud': lambda: '<path d="M130 370a95 95 0 0 1-8-190 135 135 0 0 1 256-30 112 112 0 0 1 2 220Z" fill="#fff"/>' + box(150, 215, 90, 90, 12, '#8fa4ff') + '<path d="M155 298l30-42 22 26 14-16 14 32Z" fill="#1238c9"/>' + box(262, 215, 90, 90, 12, '#dfe4ee') + lines(276, 232, [62, 62, 40], 22, '#7a8394', 10) + f'<g transform="rotate(-6 250 430)">{box(120, 385, 260, 80, 16, R)}{T(250, 442, 48, "FULL!", W)}</g>',
 'chat': lambda: '<path d="M70 60h300a40 40 0 0 1 40 40v130a40 40 0 0 1-40 40H190l-70 65v-65H70a40 40 0 0 1-40-40V100a40 40 0 0 1 40-40Z" fill="#fff"/>' + T(220, 195, 84, 'GPT?', '#0d8a43') + ''.join(f'<circle cx="{160+i*120}" cy="405" r="54" fill="{c}" stroke="#fff" stroke-width="7"/>' + T(160 + i * 120, 423, 50, t, W) for i, (c, t) in enumerate((('#d65a00', 'A'), ('#1238c9', 'B'), ('#6a24d6', 'C')))),
 'stream': lambda: box(20, 50, 460, 260, 18, '#0b0e15', '#c5ccd8', 9) + box(38, 68, 424, 224, 6, '#6a24d6') + '<path d="M215 130l90 50-90 50Z" fill="#fff"/>' + ''.join(f'<g transform="translate({x} 335)">{box(0, 0, 115, 130, 22, "#0b0e15", c, 7)}<circle cx="57" cy="42" r="20" fill="{c}"/>{lines(30, 82, [54, 54], 22, "#8c97ad", 9)}</g>' for x, c in ((35, '#6a24d6'), (192, '#a78bfa'), (350, '#d65a00'))),
 'consoles': lambda: f'<g transform="rotate(-6 130 230)">{box(10, 130, 250, 160, 26, "#0b0e15", W, 6)}{box(56, 146, 158, 128, 8, "#3d5cff")}{box(4, 130, 46, 160, 22, R)}{box(220, 130, 46, 160, 22, "#22b8cf")}</g>' + '<path d="M345 60q28 190 0 380h32V60ZM470 60q-28 190 0 380h-32V60Z" fill="#fff"/>' + box(372, 75, 70, 355, 8, '#0b0e15') + T(280, 410, 74, 'VS', Y),
 'stars': lambda: box(20, 60, 460, 380, 26, '#0b0e15', '#8c97ad', 5) + ''.join(T(50, 130 + i * 72, 38, f'#{i+1}', Y, 'start') + box(120, 105 + i * 72, w, 30, 8, '#3d5cff') + T(440, 132 + i * 72, 40, '★', Y) for i, w in enumerate((270, 230, 190, 150, 110))),
 'repo': lambda e: repo_card(**e['repo']),
}


def repo_card(name, owner, stars, lang):
    s = min(76, int(700 / max(len(name), 6)))
    return (box(10, 70, 480, 350, 30, '#0d1117', '#8c97ad', 6) + T(45, 135, 32, owner[:24], '#9aa7bd', 'start') + T(45, 150 + s, s, name[:26], W, 'start')
            + lines(45, 265, [390, 300], 32, '#30384a') + (f'<circle cx="58" cy="372" r="13" fill="#3d9bff"/>' + T(82, 382, 30, lang[:14], '#c9d0de', 'start') if lang else '')
            + f'<g transform="translate(350 415) rotate(-5)">{box(-125, -48, 265, 100, 22, Y, W, 7)}{T(8, 20, 60, "★ " + stars, K)}</g>')


def page(e):
    a, b = BG[e['bg']]
    acc = '#d5f55b' if e['site'] == 'tech4u' else Y
    words = max(len(x) for x in e['big'].split('\n')); n = e['big'].count('\n') + 1
    size = min(176 if n < 3 else 142, int(1090 / max(words, 4)))
    logo = f'<img src="data:image/png;base64,{b64(ROOT / "logo.png")}">' if e['site'] == 'tech4u' else ''
    return f'''<!doctype html><meta charset=utf-8><style>@font-face{{font-family:SG;src:url(data:font/woff2;base64,{b64(ROOT / "instrument-sans-latin.woff2")});font-weight:300 700}}
*{{margin:0;box-sizing:border-box}}body{{width:1280px;height:720px;overflow:hidden;position:relative;font-family:SG;font-weight:700;color:#fff;background:radial-gradient(circle at 76% 48%,{a},{b} 72%)}}
.r{{position:absolute;right:-200px;top:-140px;width:1000px;height:1000px;border-radius:50%;background:repeating-conic-gradient(#ffffff12 0 9deg,transparent 9deg 18deg)}}
.t{{position:absolute;left:52px;top:44px;width:700px}}.top{{font-size:62px;letter-spacing:-.02em;margin-bottom:10px}}.big{{font-size:{size}px;line-height:.93;letter-spacing:-.045em;color:{acc};white-space:pre;-webkit-text-stroke:0;text-shadow:0 8px 0 #0008}}
.tag{{position:absolute;left:52px;bottom:52px;font-size:58px;background:#ff3b30;padding:12px 28px;border-radius:16px;transform:rotate(-2deg);white-space:nowrap;box-shadow:0 10px 0 #0006}}
svg{{position:absolute;right:24px;top:92px;width:530px;height:530px;overflow:visible;filter:drop-shadow(0 18px 22px #0009);font-family:SG;font-weight:700}}</style>
<div class=r></div><svg viewBox="0 0 500 500">{ART[e['art']](e) if e['art'] == 'repo' else ART[e['art']]()}</svg><div class=t><div class=top>{E(e['top'])}</div><div class=big>{E(e['big'])}</div></div><div class=tag>{E(e['tag'])}</div>'''


def main(src, out):
    from playwright.sync_api import sync_playwright
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=next((x for x in ('/opt/pw-browsers/chromium', '/usr/bin/google-chrome') if Path(x).exists()), None)); g = b.new_page(viewport={'width': 1280, 'height': 720})
        for e in json.loads(Path(src).read_text()):
            g.set_content(page(e)); g.evaluate('document.fonts.ready')
            g.evaluate('''()=>{const b=document.querySelector('.big'),r=document.createRange();r.selectNodeContents(b);let s=parseFloat(getComputedStyle(b).fontSize);while(s>60&&r.getBoundingClientRect().right>715){s-=3;b.style.fontSize=s+'px'}}''')
            over = g.evaluate('''()=>{const r=q=>document.querySelector(q).getBoundingClientRect();return [r('.big').bottom>r('.tag').top-6, Math.max(...[...document.querySelectorAll('.top,.big')].map(x=>{const s=document.createRange();s.selectNodeContents(x);return s.getBoundingClientRect().right}))]}''')
            if over[0] or over[1] > 770: print('CHECK', e['id'], over)
            g.screenshot(path=str(out / f"{e['id']}.jpg"), type='jpeg', quality=90)
        b.close()


if __name__ == '__main__': main(*sys.argv[1:3])
