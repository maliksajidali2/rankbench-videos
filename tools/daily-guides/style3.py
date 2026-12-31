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
#   write    one key line written on word by word, the end marked with a pen      page slide, tick
# Chapter changes also take turns: tiles, film roll, page fold. The whoosh is used once in the whole video.
# Sounds: sfx/*.wav, made with Earshot (github.com/Leonxlnx/earshot; what it renders is free for any use).
import html, re, wave
from pathlib import Path
try: import numpy as np
except ImportError: np = None   # the script writer only needs the names of the pictures, before the tools are installed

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


STOP = set('a an the it its is are be to of in on or and for you your with that this if at by from as not no do does can will we our they their app tool ai'.split())
norm = lambda w: re.sub(r'\W', '', w).lower()
stem = lambda w: re.sub(r'(ing|ed|es|s|e)$', '', norm(w)) or norm(w)
NUM = 'zero one two three four five six seven eight nine ten eleven twelve'.split()


def find(line, text, k):
    """Index of the first word of the line, from k on, that belongs to the on-screen text."""
    ws = line.split()
    for same in (lambda a, b: norm(a) == norm(b), lambda a, b: stem(a) == stem(b), lambda a, b: min(len(stem(a)), len(stem(b))) >= 4 and (stem(a).startswith(stem(b)) or stem(b).startswith(stem(a)))):
        hits = [j for j in range(k, len(ws)) if norm(ws[j]) not in STOP and any(same(ws[j], w) for w in re.split(r'[\s/\-]+', str(text)) if norm(w) and norm(w) not in STOP)]
        if hits: return hits[0]


def parts(s):
    """The on-screen items of a scene in the order in which they appear."""
    k = s['kind']; both = lambda v: [f'{a} {b}' for a, b in v]
    return {'film': lambda: [b for _, b in s['frames']], 'slam': lambda: [s['word'], *s['chips']], 'specs': lambda: both(s['rows']), 'flow': lambda: [b for _, b in s['nodes']], 'cards': lambda: both(s['cards']),
            'dialog': lambda: s['asks'], 'toggle': lambda: [s['label'], *s['rows']], 'receipt': lambda: both(s['rows']), 'alerts': lambda: both(s['items']), 'doors': lambda: [' '.join(s['left']), ' '.join(s['right'])]}.get(k, lambda: [])()


def spoken(s):
    """Word positions of the items in the line (None where the line does not mention one)."""
    out, k = [], 0
    ps = parts(s); bag = [{stem(w) for w in re.split(r'[\s/\-]+', p)} for p in ps]
    for i, p in enumerate(ps):
        own = ' '.join(w for w in re.split(r'[\s/\-]+', p) if not any(stem(w) in b for h, b in enumerate(bag) if h != i))   # words that only this item has
        j = find(s['line'], own, k); j = find(s['line'], p, k) if j is None else j; out.append(j); k = k if j is None else j + 1
    return out


def auto_cues(s):
    """Word positions at which the picture reacts, worked out from the line and what is on screen."""
    ws = s['line'].split(); n = len(ws); k = s['kind']
    ends = [i + 1 for i, w in enumerate(ws[:-1]) if w[-1] in '.!?:;']; after = lambda j: next((e for e in ends if e > j), min(n - 1, j + 5))
    if k == 'burst': return [next((e for e in ends if e >= 4), int(n * .6))]
    if k == 'write': return [0]
    if k == 'count':
        v = re.sub(r'\D', '', s['value']); j = next((i for i, w in enumerate(ws) if v and re.sub(r'\D', '', w) == v or v.isdigit() and int(v) < 13 and norm(w) == NUM[int(v)]), None); j = int(n * .4) if j is None else j
        return [j]
    if k == 'stamp':
        j = find(s['line'], s['word'], 0); j = min(2, n - 1) if j is None else j; return [j, after(j)]
    out = spoken(s)
    if k == 'dialog': out.append(next((i for i in range(n - 1, 2, -1) if re.match(r'allow|approv|confirm|permi|agree|say|ask', norm(ws[i]))), n - 1))
    # items the line does not name go evenly between their neighbours
    if out[0] is None: out[0] = min(2, n - 1) if all(j is None or j > 2 for j in out) else 0
    for i in range(1, len(out)):
        if out[i] is None:
            m = next((m for m in range(i, len(out)) if out[m] is not None), None); end = out[m] if m is not None else n - 1; m = len(out) if m is None else m
            out[i] = out[i - 1] + (end - out[i - 1]) / (m - i + 1)
    return out


def settle(q, kind, st, dur):
    """Keep cue times apart and inside the scene, so that every item is seen landing."""
    lo = st + {'burst': 1.9, 'slam': 1.2, 'count': .9, 'stamp': .8}.get(kind, .5); hi = st + dur - {'count': 2.0, 'specs': 2.1, 'duel': 2.1}.get(kind, 1.0); gap = .3; out = []
    late = st + {'burst': 6.0, 'write': 9, 'slam': 3.0, 'count': 3.0, 'stamp': 4.0}.get(kind, 1.7)   # never leave the screen empty while the line works up to the first item
    for i, t in enumerate(q):
        t = min(t, late) if not i else min(t, out[-1] + 3.0) if len(q) < 3 and kind != 'stamp' else t
        out.append(max(t, lo if not out else out[-1] + gap))
    for i in range(len(out) - 1, -1, -1): out[i] = min(out[i], hi - gap * (len(out) - 1 - i))
    return [round(t, 3) for t in out]


def cue_times(words, cues):
    """The time each cue word is spoken, searched in order; a missing cue is spread evenly."""
    out, k = [], 0
    for c in cues or []:
        if not isinstance(c, str):   # a word position, possibly between two words
            a = words[min(int(c), len(words) - 1)]; out.append(a[1] + a[2] * (c - int(c))); k = int(c) + 1; continue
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
    'file': S('<path d="M24 8 h36 l18 18 v66 h-54 Z M58 10 v20 h20 M36 50 h28 M36 68 h28"/>'),
    'code': S('<path d="M32 26 L10 50 L32 74 M68 26 L90 50 L68 74 M58 16 L42 84"/>'),
    'search': S('<circle cx="43" cy="43" r="29"/><path d="M64 64 L90 90"/>'),
    'chat': S('<path d="M10 16 h80 v52 h-44 l-20 18 v-18 h-16 Z M30 42 h1 M50 42 h1 M70 42 h1"/>'),
    'phone': S('<rect x="27" y="6" width="46" height="88" rx="9"/><path d="M44 80 h12"/>'),
    'cloud': S('<path d="M28 78 a19 19 0 0 1 0 -38 a25 25 0 0 1 48 -4 a21 21 0 0 1 0 42 Z"/>'),
    'lock': S('<rect x="18" y="44" width="64" height="46" rx="9"/><path d="M31 44 v-12 a19 19 0 0 1 38 0 v12 M50 62 v10"/>'),
    'plug': S('<path d="M34 8 v22 M66 8 v22 M22 30 h56 v14 a28 28 0 0 1 -56 0 Z M50 72 v20"/>'),
    'image': S('<rect x="8" y="16" width="84" height="68" rx="8"/><circle cx="34" cy="40" r="8"/><path d="M12 78 L42 54 L58 68 L72 54 L90 72"/>'),
    'time': S('<circle cx="50" cy="50" r="40"/><path d="M50 24 v28 l18 12"/>'),
    'person': S('<circle cx="50" cy="30" r="20"/><path d="M12 90 a38 36 0 0 1 76 0"/>'),
    'save': S('<path d="M50 10 v48 M28 40 l22 22 l22 -22 M12 68 v22 h76 v-22"/>'),
    'warn': S('<path d="M50 12 L92 84 L8 84 Z"/><path d="M50 40 v20 M50 72 v1"/>'),
}
chars = lambda t, c='q': ''.join(f'<i class="{c}">{esc(x) if x != " " else "&nbsp;"}</i>' for x in t)


typed_words = lambda t: chars(' ').join(f'<span class="nw">{chars(w)}</span>' for w in str(t).split())
icon = lambda n: ICON.get(n, ICON['ai'])


def wide(t, mono=False):
    """Estimated text width in em."""
    if mono: return .6 * len(str(t))
    return sum(.28 if c in "iljtfI.,:;'!| " else .86 if c in 'mwMW' else .69 if c.isupper() else .56 for c in str(t))


def size(t, width, most, lines=1, mono=False):
    """Font size (inline style) at which the text fits the width in the given number of lines."""
    w = max(wide(t, mono), .1); long = max((wide(x, mono) for x in str(t).split()), default=.1)
    px = most if lines == 1 and w * most <= width else min(most, width / w if lines == 1 else min(width * lines * .84 / w, width / long))
    return f'font-size:{max(22, int(px))}px'


def picture(s, tall=False):
    k = s['kind']; z = lambda t, a, b, most, lines=1, mono=False: size(t, b if tall else a, most, lines, mono)
    if k == 'burst':
        words = ' '.join(f'<span class="nw">{chars(w, "g")}</span>' for w in s['big'].split())
        return f'<div class="x-box" style="{size(s["typed"], 760, 62, 3) if tall else size(s["typed"], 1230, 58)}"><b>›</b><span class="x-typed">{typed_words(s["typed"])}</span><u></u></div><div class="x-big" style="{z(s["big"], 1640, 940, 170, 3 if tall else 2)}">{words}</div>'
    if k == 'film':
        n = len(s['frames']); fr = ''
        for j in range(-3, n + 3):
            ic, lb = s['frames'][j % n]; real = 0 <= j < n
            fr += f'<div class="x-fr{"" if real else " dim"}" data-j="{j}"><div class="x-in">{icon(ic)}<span style="{size(lb, 630, 54)}">{esc(lb)}</span></div></div>'
        return f'<div class="x-film">{fr}</div>'
    if k == 'slam':
        W, H = (1080, 1920) if tall else (1920, 1080); chips = ''.join(f'<div><em>✓</em>{esc(c)}</div>' for c in s['chips'])
        return (f'<div class="x-kick">{esc(s["kicker"])}</div><canvas class="x-cv" width="{W}" height="{H}"></canvas><div class="x-word" style="{z(s["word"], 1650, 980, 330)}">{esc(s["word"])}</div>'
                f'<div class="x-chips" style="{size(" ".join(s["chips"]), 1640 - 140 * len(s["chips"]), 44) if not tall else size(max(s["chips"], key=wide), 700, 50)}">{chips}</div>')
    if k == 'specs':
        key = max((a for a, _ in s['rows']), key=len); val = max((b for _, b in s['rows']), key=len); px = size(key + val + '   ', 1330, 46, 1, True); kw = max(8, len(key) + 2) * .6
        rows = ''.join(f'<div class="x-row"><span class="x-k" style="width:{kw:.1f}em">{chars(a)}</span><span class="x-v"{" style=" + chr(34) + size(val, 860, 48, 1, True) + chr(34) if tall else ""}>{chars(b)}</span><span class="x-ok">✓</span></div>' for a, b in s['rows'])
        return f'<div class="x-term"><div class="x-bar"><i></i><i></i><i></i><span>specs</span></div><div class="x-rows"{"" if tall else " style=" + chr(34) + px + chr(34)}>{rows}</div></div>'
    if k == 'flow':
        n = len(s['nodes']); at = lambda i: f'top:{480 + 900 * i / (n - 1):.0f}px' if tall else f'left:{90 + 1340 * i / (n - 1):.0f}px'
        return '<div class="x-flow"><div class="x-line"><i></i></div><div class="x-pulse"></div>' + ''.join(f'<div class="x-node" style="{at(i)}"><div class="x-ic">{icon(a)}</div><span style="{z(b, 370, 620, 58 if tall else 46, 2)}">{esc(b)}</span></div>' for i, (a, b) in enumerate(s['nodes'])) + '</div>'
    if k == 'cards':
        n = len(s['cards']); at = lambda j: f'left:{70 + 490 * (j % 2)}px;top:{520 + 490 * (j // 2)}px' if tall else f'left:{(1920 - n * 440 + 40) // 2 + 440 * j}px'
        return '<div class="x-cards">' + ''.join(f'<div class="x-hole" style="{at(j)}"></div>' for j in range(n)) + ''.join(f'<div class="x-card d{j}" style="{at(j)}"><small>{j + 1}</small><h3 style="{size(a, 318, 58, 2 if " " in a and wide(a) > 7 else 1)}">{esc(a)}</h3><p style="{size(b, 368 if tall else 318, 40, 3)}">{esc(b)}</p></div>' for j, (a, b) in enumerate(s['cards'])) + '</div>'
    if k == 'count':
        reels = ''.join('<span class="x-reel" data-n="%s"><i>%s</i></span>' % (c, '<br>'.join(str(v % 10) for v in range(0, 30 + int(c) + 1))) if c.isdigit() else f'<span>{esc(c)}</span>' for c in s['value'])
        em = sum(.7 if c.isdigit() else .32 for c in s['value']) + wide(s['unit']) * .4 + .1; px = min(330, int((980 if tall else 1640) / em))
        return f'<div class="x-count"><div class="x-num" style="font-size:{px}px">{reels}<em>{esc(s["unit"])}</em></div><div class="x-lab" style="{z(s["label"], 1600, 940, 58, 2 if tall else 1)}">{esc(s["label"])}</div><div class="x-note">{esc(s["note"])}</div></div>'
    if k == 'dialog':
        return ('<div class="x-dlg"><div class="x-dt">Before the next step</div><div class="x-asks">' + ''.join(f'<div style="{size(a, 870, 84)}">{esc(a)}</div>' for a in s['asks'])
                + f'</div><div class="x-btns"><span>Not now</span><span class="yes">Allow</span></div></div><div class="x-cur">{S(CURSOR)}</div><div class="x-eg">Illustration, not a screenshot</div>')
    if k == 'toggle':
        ic = s.get('icons') or ('mic', 'screen'); rows = ''.join(f'<div class="x-sh"><div class="x-ic">{icon(i)}</div><span style="{size(r, 540, 48)}">{esc(r)}</span><b>{esc(s.get("badge") or "shared")}</b></div>' for i, r in zip(ic, s['rows']))
        return f'<div class="x-tog"><span style="{z(s["label"], 930, 620, 64)}">{esc(s["label"])}</span><div class="x-sw"><i></i></div></div><div class="x-shs">{rows}</div>'
    if k == 'receipt':
        long = max((a for a, _ in s['rows']), key=len); cost = max((b for _, b in s['rows']), key=len)
        return f'<div class="x-slot"></div><div class="x-clip"><div class="x-rec"><h4>{esc(s.get("head") or "WHAT IT COSTS")}</h4>' + ''.join(f'<div class="x-rr"><span style="{size(long, 780 - 30 * len(cost), 34, 1, True)}">{chars(a)}</span><b>{chars(b)}</b></div>' for a, b in s['rows']) + f'<p>{esc(s["note"])}</p></div></div>'
    if k == 'alerts':
        return '<div class="x-als">' + ''.join(f'<div class="x-al"><div class="x-ic">{icon("warn")}</div><div><h3 style="{z(a, 800, 660, 58)}">{esc(a)}</h3><p style="{z(b, 800, 660, 39, 2)}">{esc(b)}</p></div></div>' for a, b in s['items']) + '</div>'
    if k == 'doors':
        return '<div class="x-doors">' + ''.join(f'<div class="x-door {c}"><small>{esc(v[0])}</small><p style="{z(v[1], 660, 800, 66, 4)}">{esc(v[1])}</p></div>' for c, v in (('yes', s['left']), ('no', s['right']))) + '</div>'
    if k == 'stamp':
        return f'<div class="x-paper"><div class="x-stamp{" skip" if "SKIP" in s["word"].upper() else " wait" if "WAIT" in s["word"].upper() else ""}" style="{z(s["word"], 1010, 780, 128)}">{esc(s["word"])}</div><div class="x-note">{esc(s["note"])}</div></div>'
    if k == 'write':
        ws = s['phrase'].split(); m = max(1, len(ws) - (3 if len(ws) > 8 else max(1, round(len(ws) * .4))))
        w = lambda v: ' '.join(f'<span class="wd">{esc(x)}</span>' for x in v)
        return f'<div class="x-write" style="{z(s["phrase"], 1560, 920, 150 if not tall else 130, (2 if len(ws) < 9 else 3) if not tall else 6)}">{w(ws[:m])} <span class="x-mk"><u></u>{w(ws[m:])}</span></div>'
    raise ValueError(k)


KINDS = 'burst film slam specs flow cards count dialog toggle receipt alerts doors stamp write'.split()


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
    elif k == 'write': fx += [(t, 'slidep', -17 , p) for t, p in ((q[0], -.2),)] + [(write_end(s, st, dur), 'tick_2', -14, .2)]
    elif k == 'alerts': fx += [(t + .1, 'knock', -8, p) for t, p in zip(q, (-.2, .2))]
    elif k == 'doors': fx += [(t + .15, 'panel', -8, p) for t, p in zip(q, (-.5, .5))] + [(q[0] + .7, 'ding', -16, -.3)]
    elif k == 'stamp': fx += [(q[0] + .12, 'stamp', -1, 0), (q[0] + .12, 'sub', -9, 0)]
    return fx


write_end = lambda s, st, dur: st + .3 + min(.3, dur * .45 / max(1, len(s['phrase'].split()))) * len(s['phrase'].split()) + .25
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
