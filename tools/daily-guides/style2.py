# "New style" extras, the same as the Tech4U videos (switched on with RB_STYLE=v2):
#   cold open   - a prompt box types the hook, the letters burst and rush into the logo, a big number slams in with three fact chips
#   write-on    - key lines rise in word by word from a soft blur, key words white and bold, the rest soft grey
#   chapters    - full-screen chapter transition: step bar, a marker that travels to the next step, "DONE / NEXT UP / <step>" headline
#   spotlight   - the rest of the card dims, a ring draws itself around the winning spec, bar or side, then the dim lifts
#   tip badge   - a dark glass pill with the logo slides in bottom left, holds about four seconds, slides out
#   sound       - a synthesised effects track (riser, key clicks, impacts, ticks, ding, pling); whooshes only at the opening, chapter changes and the outro (user: too many whooshes)
import html, re, wave
import numpy as np

COLD = 6.0      # cold open length (no voice)
CHAPTER = 2.4   # chapter transition length (no voice)
SR = 48000


def esc(t): return html.escape(str(t), quote=True)


# ---------------------------------------------------------------- words
def write_on(text, cls=''):
    """Spans for a word-by-word write-on: numbers and the two longest words are the key words."""
    ws = str(text).split()
    plain = [re.sub(r'\W', '', w) for w in ws]
    key = {i for i, w in enumerate(plain) if re.search(r'\d', w)}
    for i in sorted(range(len(ws)), key=lambda i: -len(plain[i]))[:2]:
        key.add(i)
    return f'<span class="wo {cls}">' + ' '.join(f'<span class="wd{" k" if i in key else ""}">{esc(w)}</span>' for i, w in enumerate(ws)) + '</span>'


# ---------------------------------------------------------------- cold open
NUM = re.compile(r'(\$?\d[\d,.]*\s?(?:%|mAh|GB|TB|MP|Hz|W|h|hours?|inch(?:es)?|"|fps|nits|K)?)', re.I)


def cold_facts(d):
    """The big number or word, its label, and three short fact chips, all from the script."""
    sc = d['scenes']
    big = label = ''
    m = NUM.search(sc[0].get('line', '')) if sc else None   # the hook's own number first, so the slam matches what the viewer just read
    if m and len(m.group(1).strip()) > 1: big, label = m.group(1).strip(), sc[0].get('big', '')
    if not big:
        for s in sc:
            if s.get('kind') == 'stat' and s.get('value'):
                big, label = s['value'], s.get('label', ''); break
    if not big:
        big, label = (d.get('short') or d['title']), d.get('label', '')
    chips = []
    for s in sc:
        if s.get('kind') == 'specs':
            for r in s.get('rows', [])[:3]:
                win = str(r[3]).upper() if len(r) > 3 else ''
                val = r[1] if win == 'A' else r[2] if win == 'B' else f'{r[1]} / {r[2]}'
                chips.append(f'{r[0]}: {val}')
            break
    if len(chips) < 3:
        for s in sc:
            if s.get('kind') == 'list':
                chips += [str(x) for x in s.get('items', [])][:3 - len(chips)]
            if len(chips) >= 3: break
    if len(chips) < 3:
        v = next((s for s in sc if s.get('kind') == 'versus'), None)
        if v: chips += [x for x in (v.get('left_tag'), v.get('right_tag')) if x][:3 - len(chips)]
    return big[:18], label[:60], [c[:34] for c in chips[:3]]


def cold_open(d, hook):
    """HTML + GSAP + sound events for the cold open (starts at 0)."""
    hook = (hook or d.get('short') or d['title']).strip()[:46]
    big, label, chips = cold_facts(d)
    chars = ''.join(f'<span class="ch">{esc(c) if c != " " else "&nbsp;"}</span>' for c in hook)
    chip_html = ''.join(f'<div class="cchip">{esc(c)}</div>' for c in chips)
    body = (f'<section id="cold" class="clip" data-start="0" data-duration="{COLD:.3f}" data-track-index="5">'
            f'<div class="cstage"><div class="cbox"><span class="cprompt">›</span><span class="ctext">{chars}</span><span class="caret"></span></div>'
            f'<img class="clogo" src="assets/logo.png"><div class="cbig">{esc(big)}</div><div class="clabel">{esc(label)}</div>'
            f'<div class="cchips">{chip_html}</div></div></section>')
    n = max(1, len(hook)); t0, t1 = 0.35, 2.0
    js = [f'coldOpen({t0},{t1},{COLD});']
    fx = [(0.0, 'riser')]
    fx += [(t0 + (t1 - t0) * i / n, 'key') for i in range(0, n, 2)]
    fx += [(2.1, 'whoosh'), (2.85, 'impact'), (3.5, 'impact')]
    fx += [(3.95 + 0.25 * i, 'tick') for i in range(len(chips))]
    return body, js, fx


# ---------------------------------------------------------------- chapter transition
def chapter(i, st, chapters, prev, nxt):
    steps = ''.join(f'<div class="cstep{" on" if c == nxt else ""}{" done" if chapters.index(c) < chapters.index(nxt) else ""}"><span class="cdot"></span><span class="cname">{esc(c)}</span></div>' for c in chapters)
    a, b = chapters.index(prev), chapters.index(nxt)
    body = (f'<section id="ct{i}" class="clip chapt" data-start="{st:.3f}" data-duration="{CHAPTER:.3f}" data-track-index="5">'
            f'<div class="cwater"><i></i><i></i><i></i></div><div class="cbar">{steps}<span class="cmarker"></span></div>'
            f'<div class="chead h1">{esc(prev)} <b>✓ DONE</b></div><div class="chead h2">NEXT UP</div><div class="chead h3">{esc(nxt)}</div></section>')
    js = [f'chapterMove("#ct{i}",{st:.3f},{CHAPTER},{a},{b},{len(chapters)});']
    fx = [(st, 'whoosh'), (st + 0.9, 'tick'), (st + 1.05, 'tick'), (st + 1.2, 'impact')]
    return body, js, fx


# ---------------------------------------------------------------- spotlight
def spot_class(kind, s):
    """Which element gets the spotlight + ring in this scene (None = no spotlight)."""
    if kind == 'specs' and any(len(r) > 3 and str(r[3]).upper() in ('A', 'B') for r in s.get('rows', [])): return 'specs'
    if kind == 'bars': return 'bars'
    if kind == 'compare' and (s.get('better') in ('left', 'right') or s.get('bad', 'right') in ('left', 'right')): return 'compare'
    return None


def spotlight(i, st, dur):
    at = st + min(dur * 0.5, 3.4)
    if at + 2.6 > st + dur - 0.4: return [], []
    return [f'spotlight("#s{i}",{at:.3f});'], [(at + 1.05, 'ding')]


# ---------------------------------------------------------------- tip badge
def tip_badge(tip, st):
    body = (f'<div id="tip" class="clip tipwrap" data-start="{st:.3f}" data-duration="5" data-track-index="6"><div class="tippill">'
            f'<img src="assets/logo.png"><div><div class="tiplab">TIP</div><div class="tiptxt">{esc(tip)}</div></div></div></div>')
    return body, [f'tipBadge({st:.3f});'], [(st + 0.45 + 6 / 30, 'pling')]


# ---------------------------------------------------------------- sound effects (synthesised, no files to license)
rng = np.random.default_rng(7)


def _env(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / r)


def _lowpass(x, cut):
    """One-pole low-pass with a per-sample cutoff (Hz)."""
    a = np.exp(-2 * np.pi * np.asarray(cut) / SR) * np.ones_like(x)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc; y[i] = acc
    return y


def _sound(kind):
    if kind in ('whoosh', 'whoosh_soft', 'whoosh_heavy'):
        L = {'whoosh': .55, 'whoosh_soft': .45, 'whoosh_heavy': .9}[kind]; n = int(L * SR); t = np.linspace(0, 1, n)
        env = np.sin(np.pi * t) ** 2
        cut = 300 + 4200 * np.sin(np.pi * t) ** 1.5 if kind != 'whoosh_heavy' else 120 + 1800 * np.sin(np.pi * t) ** 1.5
        y = _lowpass(rng.standard_normal(n), cut) * env
        return y * {'whoosh': .6, 'whoosh_soft': .35, 'whoosh_heavy': .8}[kind]
    if kind == 'impact':
        n = int(.7 * SR); t = np.arange(n) / SR
        body = np.sin(2 * np.pi * (60 * t - 18 * t * t)) * np.exp(-t / .22)
        hit = _lowpass(rng.standard_normal(n), 900) * np.exp(-t / .03)
        return 1.4 * body + 1.6 * hit
    if kind == 'tick':
        n = int(.05 * SR); t = np.arange(n) / SR
        return .45 * np.sin(2 * np.pi * 2400 * t) * np.exp(-t / .008)
    if kind == 'key':
        n = int(.03 * SR); t = np.arange(n) / SR
        return .3 * np.diff(rng.standard_normal(n + 1)) * np.exp(-t / .006)
    if kind == 'ding':
        n = int(1.4 * SR); t = np.arange(n) / SR
        return .35 * (np.sin(2 * np.pi * 1318.5 * t) + .4 * np.sin(2 * np.pi * 2637 * t) + .2 * np.sin(2 * np.pi * 3955 * t)) * _env(n, .004, .35)
    if kind == 'pling':
        n = int(.6 * SR); t = np.arange(n) / SR
        f = 1760 + 330 * np.minimum(1, t / .05)
        return .3 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, .003, .14)
    if kind == 'riser':
        n = int(1.8 * SR); t = np.linspace(0, 1, n)
        y = _lowpass(rng.standard_normal(n), 200 + 5000 * t ** 2) * t ** 2
        return .7 * y + .15 * np.sin(2 * np.pi * np.cumsum(180 + 700 * t ** 2) / SR) * t
    raise ValueError(kind)


def write_sfx(path, events, total):
    out = np.zeros(int((total + 2) * SR), np.float32); cache = {}
    for t, k in events:
        s = cache.setdefault(k, _sound(k).astype(np.float32)); o = int(t * SR)
        if 0 <= o < len(out): out[o:o + len(s)] += s[:len(out) - o]
    out = out[:int(total * SR)]
    peak = np.abs(out).max() or 1
    out = out / max(peak, 1.0) * .9
    with wave.open(str(path), 'wb') as f:
        f.setparams((1, 2, SR, 0, 'NONE', 'NONE')); f.writeframes((out * 32767).astype('<i2').tobytes())
    return len(events)
