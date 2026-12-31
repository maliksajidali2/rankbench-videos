# On-screen cartoon presenter (RB_AVATAR=cartoon with RB_STYLE=v3; Tech4U: T4U_AVATAR and T4U_STYLE). AVATAR_LOOK picks the character. The mouth follows the finished voice track.
# Large beside the picture in the opening, the verdict and the outro; a small round window in the scenes between.
# A scene may set "avatar": "big" | "pip" | "off" and "gesture": "palm" | "point" | "thumb" | "wave".
import json, os, subprocess
from pathlib import Path
HERE = Path(__file__).parent
LOOKS = dict(zip(('red-hoodie', 'blazer', 'waistcoat', 'cap', 'curly', 'robot'), json.loads((HERE / 'avatar/looks.json').read_text())))
SHOWS, GEST = [], []
TALL = [False]
FULL = ('film', 'flow')      # pictures that use the whole width: the presenter steps aside


def mode(i, s, n): return s.get('avatar') or ('big' if i == 0 and s['kind'] in ('burst', 'write') or s['kind'] == 'stamp' else 'off' if s['kind'] in FULL and not TALL[0] else 'pip')


def plan(d, sc, timing, t, total, tall=False):
    TALL[0] = tall
    SHOWS.clear(); GEST.clear()
    for i, (s, (st, dur, L)) in enumerate(zip(sc, timing)):
        m = mode(i, s, len(sc))
        if m == 'off': continue
        if m == 'pip' and SHOWS and SHOWS[-1]['m'] == 'pip' and st - SHOWS[-1]['t'] - SHOWS[-1]['d'] < .01: SHOWS[-1]['d'] += dur; continue
        SHOWS.append(dict(t=round(st, 3), d=round(dur, 3), m=m, i=i))
        if m == 'big': GEST.append(dict(t=round(st + (.9 if i else .5 + L * .55), 3), d=2.4, h=s.get('gesture') or ('thumb' if s['kind'] == 'stamp' else 'point'), s=1 if s['kind'] == 'stamp' and not s.get('gesture') else -1))
    SHOWS.append(dict(t=round(t + 1.1, 3), d=round(total - t - 1.1, 3), m='big', i='outro', c=1.1)); GEST.append(dict(t=round(t + 2.2, 3), d=2.6, h='wave', s=1))


def cap(cs):
    m = [s['m'] for s in SHOWS if s['t'] - s.get('c', 0) <= cs < s['t'] + s['d']]
    return ' avcap' if 'big' in m else ' pcap' if m else ''


CSS = """
#avatar{position:absolute;z-index:15;visibility:hidden}#avbody{position:absolute;inset:0;transform-origin:50% 50%}#avatar svg,#avatar canvas{display:block;position:absolute}
#avatar.big{left:1130px;top:130px;width:760px;height:950px}#avatar svg{overflow:visible}#avatar.big svg,#avatar.big canvas{width:760px;height:950px}
#avatar.pip{left:1590px;top:724px;width:270px;height:270px}#avatar.pip #avbody{border-radius:50%;overflow:hidden;background:radial-gradient(circle at 50% 35%,#3a63c8,#14244d);border:6px solid var(--volt,#ffb547);box-shadow:0 18px 50px #000a}
#avatar.pip svg{width:392px;height:490px;left:-67px;top:-28px}#avatar.pip canvas{width:258px;height:322px;left:0;top:-32px}
.cap.avcap{left:80px;right:810px}
.landscape .cap.pcap{left:350px;right:350px}   /* clear of the round window */
#avatar.pip[data-kind=robot] svg{width:322px;height:402px;left:-32px;top:10px}
/* vertical: large in the lower part, round window at the top right */
.portrait #avatar.big{left:196px;top:1060px;width:688px;height:860px}.portrait #avatar.big svg{width:688px;height:860px}
.portrait #avatar.pip{left:770px;top:50px;width:250px;height:250px}.portrait #avatar.pip #avbody{transform-origin:50% 50%}.portrait #avatar.pip svg{width:363px;height:454px;left:-62px;top:-26px}
.portrait #avatar.pip[data-kind=robot] svg{width:298px;height:372px;left:-30px;top:9px}
.portrait .cap.avcap{left:70px;right:70px;bottom:auto;top:930px}
"""


def add(page, who, d, sc, timing, t, total, voice, film):
    out = voice.with_suffix('.mouth.json')
    subprocess.run(['node', str(HERE / 'avatar/visemes.mjs'), str(voice), str(HERE / 'avatar/viseme-model.bin'), str(out)], check=True)
    css = CSS
    tall = TALL[0]
    css += '#outro{padding-bottom:760px}#outro canvas{translate:0 -380px}' if tall else '#outro{padding-right:720px}#outro canvas{translate:-360px 0}'
    for i, s in enumerate(sc):
        m = mode(i, s, len(sc))
        if tall: css += f'#s{i} .xv{{translate:0 -270px}}' if m == 'big' else f'#s{i} .title{{width:680px;font-size:64px}}' if m == 'pip' else ''
        elif m == 'big':
            css += f'#s{i} .xv{{scale:.66;transform-origin:40px 520px}}'
            if s['kind'] == 'burst':   # a long question goes on two lines instead of shrinking
                import style3
                css += f'#s{i} .x-box{{{style3.size(s["typed"], 1230, 74, 2).rstrip(";")} !important;height:auto;white-space:normal;padding:44px 46px;align-items:flex-start;line-height:1.25}}#s{i} .x-box u{{top:48px}}'
        elif m == 'pip': css += f'#s{i} .xv{{scale:.87;transform-origin:60px 240px}}#s{i} .vis{{scale:.87;transform-origin:0 0}}'
    data = json.dumps(dict(segs=json.loads(out.read_text()), shows=SHOWS, gest=GEST, theme=d.get('avatar_theme'), look=d.get('avatar_look') or LOOKS[os.getenv('AVATAR_LOOK', 'robot')]))
    page = page.replace('</style>', css + '</style>', 1)
    k = page.rindex('<script>'); r = page.rindex('</div>', 0, k)   # the last thing inside #root
    page = page[:r] + '<div id="avatar"><div id="avbody"></div></div>' + page[r:]; k = page.rindex('<script>')
    return page[:k] + f'<script>window.__AV={data}</script>\n' + page[k:].replace('</body>', f'<script src="assets/presenter-{who}.js"></script></body>')
