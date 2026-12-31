# Mixed styles (switched on with RB_STYLE=v3): every scene gets its own picture, movement and sound, chosen for what
# is being said, instead of one big effect at the start. Each kind reacts on spoken words ("cues" in the scenes file).
#   burst    question typed in a prompt box, letters burst into the headline      typing, burst
#   film     3D filmstrip that rolls one frame per action named                   one whoosh, projector, shutter
#   slam     dust gathers into one big word, facts pop in under it                riser, slam, ticks
#   specs    specs typed into a terminal line by line                             typewriter
#   flow     a pulse travels through the steps                                    soft pops, rising
#   cards    options dealt like playing cards                                     cards
#   count    a counter rolls to the number and locks                              clock ticks, stop
#   dialog   a permission box changes with each word, a cursor presses Allow      pops, mouse click
#   toggle   a switch flips and shows what is shared                              switch, knocks
#   receipt  prices printed on a receipt                                          printer keys, tear
#   alerts   warning windows drop in                                              knocks
#   doors    two panels open left and right                                       panels, ding
#   stamp    the verdict is stamped on                                            stamp
# Chapter changes also take turns: tiles, film roll, page fold. The whoosh is used once in the whole video.
# Sounds: sfx/*.wav, made with Earshot (github.com/Leonxlnx/earshot; what it renders is free for any use).
import html, re, wave
from pathlib import Path
import numpy as np

SR = 48000
GAP = 1.1        # quiet moment for a chapter change; the picture overlaps both neighbours by OVER
OVER = 0.35
OUTRO_MIN = 7.0
SFX = Path(__file__).parent / 'sfx'


def esc(t): return html.escape(str(t), quote=True)


# ---------------------------------------------------------------- word times
def words_timed(line, start, wav):
    """Word times from word length, pinned to the real pauses in the recording at punctuation marks."""
    with wave.open(str(wav)) as f:
        sr = f.getframerate(); a = np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(np.float32) / 32767
    h = sr // 100; n = len(a) // h; e = np.sqrt((a[:n * h].reshape(n, h) ** 2).mean(1)); quiet = e < max(.006, e.max() * .035)
    end = (np.where(~quiet)[0][-1] + 1) / 100
    gaps, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]: j += 1
            if j - i >= 9 and i > 5 and j < n - 5: gaps.append((j - i, i / 100, j / 100))
            i = j
        else: i += 1
    ws = line.split()
    weight = lambda w: len(re.sub(r'\W', '', w)) + 1.6 + (3 if w.isupper() and len(w) > 1 else 0) + sum(4 if len(n) < 2 else 5 * len(n) for n in re.findall(r'\d+', w)) + (3 if re.search(r'\d\.\d', w) else 0)
    cum = np.cumsum([0] + [weight(w) for w in ws]); talk = end - sum(g[0] / 100 for g in gaps); rate = talk / cum[-1]
    marks = [(i + 1, 2 if w[-1] in '.!?:' else 1) for i, w in enumerate(ws[:-1]) if w[-1] in ',.;:!?']
    # dynamic programme: match punctuation marks to pauses so that the speech between them runs at an even pace
    nodes = [(0, 0.0, 0.0, 0, 0)] + [(m, g[1], g[2], mi + 1, gi + 1) for mi, (m, _) in enumerate(marks) for gi, g in enumerate(gaps)] + [(len(ws), end, end, len(marks) + 1, len(gaps) + 1)]
    best = {0: (0.0, None)}
    for y in range(1, len(nodes)):
        wy, sy, ny, my, gy = nodes[y]; opts = []
        for x in range(y):
            wx, sx, nx, mx, gx = nodes[x]
            if x not in best or mx >= my or gx >= gy: continue
            lost = gaps[gx:gy - 1]; skipped = marks[mx:my - 1]
            want = (cum[wy] - cum[wx]) * rate; have = sy - nx - sum(g[0] / 100 for g in lost)
            opts.append((best[x][0] + (have - want) ** 2 / max(want, .15) * 6 + sum(g[0] / 100 * 2.5 for g in lost) + sum((0, .3, 1.5)[s] for _, s in skipped), x))
        if opts: best[y] = min(opts)
    pins, y = [], len(nodes) - 1
    while y: pins.append(nodes[y]); y = best[y][1]
    out, first, t = [], 0, 0.0
    for m, stop, nxt, _, _ in reversed(pins):
        u = t; tot = cum[m] - cum[first]
        for w in ws[first:m]:
            d = (stop - t) * weight(w) / tot; out.append((w, start + u, d)); u += d
        first, t = m, nxt
    return out


def cue_times(words, cues):
    """The time each cue word is spoken, searched in order; a missing cue is spread evenly."""
    norm = lambda w: re.sub(r'\W', '', w).lower()
    out, k = [], 0
    for c in cues or []:
        j = next((j for f in (str.__eq__, str.startswith) for j in range(k, len(words)) if f(norm(words[j][0]), norm(c))), None)
        if j is None:
            print('cue not found:', c); out.append(out[-1] + .8 if out else words[0][1] + .5)
        else: out.append(words[j][1]); k = j + 1
    return [round(t, 3) for t in out]


# ---------------------------------------------------------------- pictures
S = lambda d: f'<svg viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
CURSOR = '<path d="M30 14 L30 78 L46 63 L57 86 L68 81 L57 58 L78 56 Z" fill="currentColor" stroke="none"/>'
ICON = {
    'open': S('<path d="M12 26 h26 l9 11 h41 v43 h-76 Z"/><path d="M50 50 v18 M41 59 h18"/>'),
    'point': S('<circle cx="50" cy="50" r="32"/><circle cx="50" cy="50" r="7" fill="currentColor"/><path d="M50 6 v14 M50 80 v14 M6 50 h14 M80 50 h14"/>'),
    'click': S(CURSOR + '<path d="M14 12 l7 7 M8 34 h10 M38 6 l-3 9"/>'),
    'scroll': S('<rect x="30" y="10" width="40" height="80" rx="20"/><path d="M50 26 v14 M40 62 l10 11 l10 -11"/>'),
    'type': S('<rect x="6" y="26" width="88" height="50" rx="9"/><path d="M20 42 h1 M35 42 h1 M50 42 h1 M65 42 h1 M80 42 h1 M32 60 h36"/>'),
    'voice': S('<rect x="37" y="8" width="26" height="50" rx="13"/><path d="M22 46 a28 28 0 0 0 56 0 M50 74 v16 M34 90 h32"/>'),
    'text': S('<path d="M16 22 h68 M16 42 h68 M16 62 h44 M16 82 h28"/>'),
    'ai': S('<path d="M50 10 L59 41 L90 50 L59 59 L50 90 L41 59 L10 50 L41 41 Z"/>'),
    'act': S('<rect x="8" y="14" width="84" height="60" rx="8"/><path d="M32 44 l13 13 l24 -26 M36 90 h28"/>'),
    'mic': S('<rect x="37" y="8" width="26" height="50" rx="13"/><path d="M22 46 a28 28 0 0 0 56 0 M50 74 v16 M34 90 h32"/>'),
    'screen': S('<rect x="8" y="14" width="84" height="58" rx="8"/><path d="M50 72 v16 M32 88 h36"/>'),
    'warn': S('<path d="M50 12 L92 84 L8 84 Z"/><path d="M50 40 v20 M50 72 v1"/>'),
}
chars = lambda t, c='q': ''.join(f'<i class="{c}">{esc(x) if x != " " else "&nbsp;"}</i>' for x in t)


def picture(s):
    k = s['kind']
    if k == 'burst':
        words = ' '.join(f'<span class="nw">{chars(w, "g")}</span>' for w in s['big'].split())
        return f'<div class="x-box"><b>›</b><span class="x-typed">{chars(s["typed"])}</span><u></u></div><div class="x-big">{words}</div>'
    if k == 'film':
        n = len(s['frames']); fr = ''
        for j in range(-3, n + 3):
            ic, lb = s['frames'][j % n]; real = 0 <= j < n
            fr += f'<div class="x-fr{"" if real else " dim"}" data-j="{j}"><div class="x-in">{ICON.get(ic, "")}<span>{esc(lb)}</span></div></div>'
        return f'<div class="x-film">{fr}</div>'
    if k == 'slam':
        return (f'<div class="x-kick">{esc(s["kicker"])}</div><canvas class="x-cv" width="1920" height="1080"></canvas><div class="x-word">{esc(s["word"])}</div>'
                f'<div class="x-chips">{"".join(f"<div><em>✓</em>{esc(c)}</div>" for c in s["chips"])}</div>')
    if k == 'specs':
        rows = ''.join(f'<div class="x-row"><span class="x-k">{chars(a)}</span><span class="x-v">{chars(b)}</span><span class="x-ok">✓</span></div>' for a, b in s['rows'])
        return f'<div class="x-term"><div class="x-bar"><i></i><i></i><i></i><span>specs</span></div><div class="x-rows">{rows}</div></div>'
    if k == 'flow':
        return '<div class="x-flow"><div class="x-line"><i></i></div><div class="x-pulse"></div>' + ''.join(f'<div class="x-node"><div class="x-ic">{ICON.get(a, "")}</div><span>{esc(b)}</span></div>' for a, b in s['nodes']) + '</div>'
    if k == 'cards':
        return '<div class="x-cards">' + '<div class="x-hole"></div>' * len(s['cards']) + ''.join(f'<div class="x-card"><small>{j + 1}</small><h3>{esc(a)}</h3><p>{esc(b)}</p></div>' for j, (a, b) in enumerate(s['cards'])) + '</div>'
    if k == 'count':
        reels = ''.join('<span class="x-reel" data-n="%s"><i>%s</i></span>' % (c, '<br>'.join(str(v % 10) for v in range(0, 30 + int(c) + 1))) if c.isdigit() else f'<span>{esc(c)}</span>' for c in s['value'])
        return f'<div class="x-count"><div class="x-num">{reels}<em>{esc(s["unit"])}</em></div><div class="x-lab">{esc(s["label"])}</div><div class="x-note">{esc(s["note"])}</div></div>'
    if k == 'dialog':
        return ('<div class="x-dlg"><div class="x-dt"><img src="assets/logo.png" style="display:none">Before the next step</div><div class="x-asks">' + ''.join(f'<div>{esc(a)}</div>' for a in s['asks'])
                + f'</div><div class="x-btns"><span>Not now</span><span class="yes">Allow</span></div></div><div class="x-cur">{S(CURSOR)}</div><div class="x-eg">Illustration, not a screenshot</div>')
    if k == 'toggle':
        rows = ''.join(f'<div class="x-sh"><div class="x-ic">{ICON[i]}</div><span>{esc(r)}</span><b>shared</b></div>' for i, r in zip(('mic', 'screen'), s['rows']))
        return f'<div class="x-tog"><span>{esc(s["label"])}</span><div class="x-sw"><i></i></div></div><div class="x-shs">{rows}</div>'
    if k == 'receipt':
        return '<div class="x-slot"></div><div class="x-clip"><div class="x-rec"><h4>AI COST PER HOUR</h4>' + ''.join(f'<div class="x-rr"><span>{chars(a)}</span><b>{chars(b)}</b></div>' for a, b in s['rows']) + f'<p>{esc(s["note"])}</p></div></div>'
    if k == 'alerts':
        return '<div class="x-als">' + ''.join(f'<div class="x-al"><div class="x-ic">{ICON["warn"]}</div><div><h3>{esc(a)}</h3><p>{esc(b)}</p></div></div>' for a, b in s['items']) + '</div>'
    if k == 'doors':
        return '<div class="x-doors">' + ''.join(f'<div class="x-door {c}"><small>{esc(v[0])}</small><p>{esc(v[1])}</p></div>' for c, v in (('yes', s['left']), ('no', s['right']))) + '</div>'
    if k == 'stamp':
        return f'<div class="x-paper"><div class="x-stamp">{esc(s["word"])}</div><div class="x-note">{esc(s["note"])}</div></div>'
    raise ValueError(k)


KINDS = 'burst film slam specs flow cards count dialog toggle receipt alerts doors stamp'.split()


# ---------------------------------------------------------------- sounds (time, name, dB, pan)
def typing(fx, n, t, dur, names, db, rng, pan=0, every=1):
    for i in range(0, n, every): fx.append((t + dur * i / max(1, n), names[(i // every) % len(names)], db + rng.uniform(-2.5, 1.5), pan))


def sounds(s, st, dur, q):
    k, fx, r = s['kind'], [], np.random.default_rng(int(st * 10) + 3)
    if k == 'burst':
        typing(fx, len(s['typed'].replace(' ', '')), .3, burst_type(q) - .3, ['key_1', 'key_2', 'key_3'], -15, r, -.1)
        fx += [(q[0], 'enter', -9, 0), (q[0], 'burst', -11, 0), (q[0] + .25, 'crumple', -17, .2)]
    elif k == 'film':
        fx += [(st + .35, 'whoosh', -9, 0), (st + .5, 'film', -20, 0)] + [(t + .05, 'shutter', -11, 0) for t in q]
    elif k == 'slam':
        fx += [(q[0] - .06, 'breath', -13, 0), (q[0], 'slam', -5, 0), (q[0], 'sub', -7, 0)] + [(t, f'tick_{j % 3 + 1}', -11, -.35 + .35 * j) for j, t in enumerate(q[1:])]
    elif k == 'specs':
        for (a, b), t in zip(s['rows'], q): typing(fx, len((a + b).replace(' ', '')), t - .1, type_len(a, b), ['tw_1', 'tw_2', 'tw_3'], -14, r, -.2, 2); fx.append((t + type_len(a, b) + .1, 'tick_1', -15, .3))
    elif k == 'flow': fx += [(t, f'bub_{j % 3 + 1}', -11 + j, -.5 + j / 3) for j, t in enumerate(q)]
    elif k == 'cards': fx += [(t + .12, f'deal_{j % 4 + 1}', -8, -.5 + j / 3) for j, t in enumerate(q)]
    elif k == 'count':
        fx += [(t, 'clock', -15, 0) for t in count_ticks(q[0])] + [(q[0] + COUNT, 'stop', -5, 0), (q[0] + COUNT, 'sub', -15, 0)]
    elif k == 'dialog': fx += [(t, f'bub_{j % 3 + 1}', -13, 0) for j, t in enumerate(q[:-1])] + [(q[-1] + .1, 'click', -3, .15)]
    elif k == 'toggle': fx += [(q[0] + .1, 'switch', -5, 0)] + [(t, 'knock', -12, p) for t, p in zip(q[1:], (-.3, .3))]
    elif k == 'receipt':
        for (a, b), t in zip(s['rows'], q): typing(fx, len((a + b).replace(' ', '')), t - .15, .55, ['lk_1', 'lk_2', 'lk_3'], -14, r, .1, 2)
        fx.append((st + dur - 1.0, 'rip', -14, 0))
    elif k == 'alerts': fx += [(t + .1, 'knock', -8, p) for t, p in zip(q, (-.2, .2))]
    elif k == 'doors': fx += [(t + .15, 'panel', -8, p) for t, p in zip(q, (-.5, .5))] + [(q[0] + .7, 'ding', -16, -.3)]
    elif k == 'stamp': fx += [(q[0] + .12, 'stamp', -1, 0), (q[0] + .12, 'sub', -9, 0)]
    return fx


type_len = lambda a, b: min(1.5, .045 * len(a + b))
burst_type = lambda q: max(1.4, q[0] - .35)
COUNT = 1.3
def count_ticks(t): return [t + COUNT * (1 - (1 - i / 16) ** .5) for i in range(16)]


# ---------------------------------------------------------------- chapter changes
def chapter(i, st, number, name):
    kind = ('tiles', 'roll', 'fold')[i % 3]; a, L = st - OVER, GAP + 2 * OVER
    inner = {'tiles': '<div class="y-t">' + '<i></i>' * 144 + '</div>', 'roll': '<div class="y-r"></div>', 'fold': '<div class="y-l"></div><div class="y-g"></div>'}[kind]
    body = f'<section id="ct{i}" class="clip y y-{kind}" data-start="{a:.3f}" data-duration="{L:.3f}" data-track-index="5">{inner}<div class="y-h"><small>PART {number}</small>{esc(name)}</div></section>'
    fx = {'tiles': [(a + .05 + .06 * j, 'wood', -17 + j % 3, -.6 + j * .12) for j in range(10)], 'roll': [(a + .1, 'film', -14, 0), (a + .5, 'stop', -10, 0)], 'fold': [(a + .3, 'page', -4, 0), (a + L - .35, 'slidep', -14, 0)]}[kind]
    return body, [f'chapter3("#ct{i}","{kind}",{a:.3f},{L:.3f});'], fx


# ---------------------------------------------------------------- sound track
# trims so that small sounds stay clear next to the voice (about 8 dB under it) and big ones do not cover it; mix with SFX_VOLUME=1
TRIM = dict(key=-4, tw=-4, lk=-5, clock=3, tick=6, shutter=4, deal=3, rip=6, crumple=8, page=5, slidep=8, enter=3, burst=3, click=3, wood=3, whoosh=-2, breath=-9, slam=-5, stamp=-5, sub=-7, logohit=-3)


def write_sfx(path, events, total):
    out = np.zeros((int((total + 3) * SR), 2), np.float32); cache = {}
    for t, name, db, pan in sorted(events):
        db += TRIM.get(name.split('_')[0], 0)
        if name not in cache:
            with wave.open(str(SFX / f'{name}.wav')) as f:
                assert f.getframerate() == SR; x = np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(np.float32).reshape(-1, f.getnchannels()).mean(1) / 32767
            m = np.abs(x); cache[name] = (x, int(m.argmax() if name in ('breath', 'whoosh', 'slam', 'rip', 'sub', 'page') else np.argmax(m > m.max() * .1)))
        x, ref = cache[name]; s = int(t * SR) - ref; a = max(0, s); b = min(len(out), s + len(x))
        if b > a: out[a:b] += x[a - s:b - s, None] * 10 ** (db / 20) * np.array([min(1, 1 - pan), min(1, 1 + pan)], np.float32)
    out = out[:int(total * SR)]; out /= max(1.0, float(np.abs(out).max()) / .95)
    with wave.open(str(path), 'wb') as f:
        f.setparams((2, 2, SR, 0, 'NONE', 'NONE')); f.writeframes((out * 32767).astype('<i2').tobytes())
    return len(events)
