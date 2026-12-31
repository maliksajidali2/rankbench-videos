"""Mixed styles for the script writer (RB_STYLE=v3): tells it which pictures exist (style3.py), and brings whatever it answers
into a shape that can be drawn. A scene that cannot be drawn as asked becomes a 'write' scene, so one odd answer never stops the video."""
import json, re
from style3 import ICON, KINDS, NUM, norm, spoken

ICONS = ' '.join(k for k in ICON if k != 'mic')
HELP = f"""Each scene has a picture in "kind" plus that picture's fields. Pick the picture that SHOWS what the line says. Every on-screen item must be named in the line, with the same words and in the same order, because it appears when the word is spoken (for the line "It can open apps, click buttons and type for you" the frames are [["open", "Open apps"], ["click", "Click buttons"], ["type", "Type for you"]]). Keep on-screen texts short, and never put a command, file name or code in a line.
- burst: {{"typed": the question of 6 to 12 words, "big": the answer in 3 to 6 words}} (scene 1 of part 1 only)
- film: {{"frames": 3 to 5 pairs [icon, action of 1 to 3 words]}} for a list of things it can do
- slam: {{"kicker": 2 to 5 words leading up to the word, "word": ONE strong word such as "FREE", at most 12 letters, "chips": 2 or 3 facts of 1 to 3 words}} for its biggest advantage
- specs: {{"rows": 3 or 4 pairs [name of 1 word, value of 1 to 5 words]}} for requirements, licence, systems, sizes
- flow: {{"nodes": 3 or 4 pairs [icon, step of 2 to 4 words]}} for how it works, step by step
- cards: {{"cards": 3 or 4 pairs [name of 1 or 2 words, explanation of 2 to 6 words]}} for options, parts or examples
- count: {{"value": one number from the fact sheet, "unit": "" or 1 word, "label": what it counts in 3 to 7 words, "note": who says so}}
- receipt: {{"head": 2 or 3 words, "rows": 2 or 3 pairs [thing, price], "note": where the prices come from}} ONLY when the fact sheet gives at least 2 prices
- toggle: {{"label": the setting or permission in 2 to 4 words, "rows": 2 things it then reaches, 1 to 3 words each, "badge": 1 word such as "shared"}} ONLY for access or data it gets
- dialog: {{"asks": 2 to 4 questions of 2 to 4 words}} ONLY when the fact sheet says it asks for approval before doing something
- alerts: {{"items": exactly 2 pairs [limit or risk of 2 to 5 words, detail of 3 to 7 words]}} ONLY for two limits, problems or risks, never for good news
- doors: {{"left": ["Try it if", 4 to 9 words], "right": ["Skip it if", 4 to 9 words]}} for who it suits (part 2 only; the line says both "Try it if" and "Skip it if")
- write: {{"phrase": one memorable takeaway of 5 to 9 words}} for a single idea that needs no list
- stamp: {{"word": "WORTH TRYING", "WAIT A BIT" or "SKIP IT"}} (the verdict, last scene of part 2 only)
Icons: {ICONS}."""
ONCE = {'specs', 'flow', 'burst', 'slam', 'film', 'count', 'receipt', 'toggle', 'dialog', 'doors', 'stamp'}
NOTE = 'Based on the project’s public page. We have not tested it.'

clean = lambda t: re.sub(r'\s+([,.;:!?])(?=\s|$)', r'\1', ' '.join(re.sub(r'[|*_`]', ' ', str(t)).replace('\u2011', '-').replace('\u202f', ' ').split()))


def one(v):
    """The text of an item that may be wrapped in a list or an object."""
    while isinstance(v, (list, dict)) and v: v = list(v.values())[-1] if isinstance(v, dict) else v[-1]
    return v


def pairs(v):
    """[[a, b], ...] from lists, dicts or 'a: b' strings."""
    if isinstance(v, dict): v = list(v.items())
    out = []
    for x in v or []:
        if isinstance(x, dict): x = list(x.values())
        elif isinstance(x, str): x = re.split(r'\s*[:–|]\s+', x, maxsplit=1)
        x = [clean(t) for t in x][:2]
        assert len(x) == 2 and all(x), 'pair'
        out.append(x)
    return out


def few(v, lo, hi, longest):
    v = v[:hi]
    assert len(v) >= lo, 'too few items'
    assert all(len(x[-1] if isinstance(x, list) else x) <= longest for x in v), 'long item'
    return v


PIC = [('phone|mobile|handheld|portab|anywhere', 'phone'), ('tv|screen|display|desktop|laptop|dock|visual|graphic|video|watch|game|title', 'screen'), ('famil|friend|people|team|multiplayer|user|kid', 'person'), ('fast|speed|time|hour|minute|schedul|daily|wait|performance', 'time'), ('search|find|research|look', 'search'),
       ('chat|messag|mail|ask|answer|reply', 'chat'), ('code|develop|program|bug', 'code'), ('file|document|note|report|page|pdf', 'file'), ('photo|image|picture|design|camera', 'image'), ('voice|speak|talk|listen|audio|music', 'voice'), ('type|write|draft|text|word', 'type'), ('click|tap|choose|pick|select', 'click'),
       ('connect|link|plug|install|charg|power', 'plug'), ('cloud|sync|online|server', 'cloud'), ('lock|private|secur|password|protect', 'lock'), ('save|download|store|storage|keep', 'save'), ('open|folder|start|launch', 'open'), ('warn|risk|limit', 'warn')]


def with_icon(v):
    """[[icon, label], ...]; a missing icon, or the same one everywhere, is chosen from the words of the label."""
    v = [[a if a in ICON else b if b in ICON else '', b if a in ICON or b not in ICON else a] for a, b in v]
    same = len({a for a, _ in v}) < len(v)
    return [[(a if a not in ('', 'ai') and not same else next((i for w, i in PIC if re.search(rf'\b({w})', b, re.I)), a or 'ai')), b] for a, b in v]


def phrase_of(line, title):
    """A short key sentence out of the line, for scenes without a picture of their own."""
    for cut in (r'(?<=[.!?;:])\s+', r'(?<=[.!?;:,])\s+'):
        bits = [b.strip(' ,;:.') for b in re.split(cut, line)]; bits = bits if ',' not in cut else bits[:1] + bits[-1:]   # a piece from the middle of a list reads as cut off
        fit = [b for b in bits if 4 <= len(b.split()) <= 17 and len(b) <= 100]
        fit = [re.sub(r'^(and|so|but|or|because|which means|while)\s+', '', b, flags=re.I) for b in fit]
        if fit: return (lambda b: b[0].upper() + b[1:])(max(fit, key=len))
    first = re.split(r',?\s+(?=(?:that|which|because|designed|so|with|while|when|where|and|but)\b)', line)[0].strip(' ,;:.')
    return first if 4 <= len(first.split()) <= 17 and len(first) <= 100 else title


def fields(k, x):
    """The checked fields of one picture; raises when they cannot be drawn."""
    if k == 'burst':
        first = re.split(r'(?<=\?)\s', x['line'])[0]
        typed, big = clean(x.get('typed') or first), clean(x.get('big') or x['title'])
        if not 12 <= len(typed) <= 90: typed = first if 12 <= len(first) <= 90 else x['title']
        return {'typed': typed, 'big': big if len(big) <= 40 else x['title']}
    if k == 'film': return {'frames': few(with_icon(pairs(x['frames'])), 3, 5, 24)}
    if k == 'slam':
        w = clean(x['word']).upper().rstrip('.!'); assert 2 <= len(w) <= 13, 'big word'
        return {'kicker': clean(x['kicker'])[:40], 'word': w, 'chips': few([clean(one(c)) for c in x['chips']], 2, 3, 26)}
    if k == 'specs':
        v = few(pairs(x['rows']), 3, 4, 40); assert all(len(a) <= 14 for a, _ in v), 'long name'; return {'rows': v}
    if k == 'flow': return {'nodes': few(with_icon(pairs(x['nodes'])), 3, 4, 34)}
    if k == 'cards':
        v = few(pairs(x['cards']), 2, 4, 52); assert all(len(a) <= 20 for a, _ in v), 'long name'; return {'cards': v}
    if k == 'count':
        v = clean(x['value']); u = clean(x.get('unit') or '')
        m = re.fullmatch(r'(\D?[\d.,]+[KMB%+]?)\s*(\w{0,10})', v); assert m and len(m[1]) <= 7, 'number'
        return {'value': m[1], 'unit': '' if m[1].endswith('%') and u in ('%', 'percent') else (u or m[2])[:10], 'label': clean(x['label'])[:60], 'note': clean(x.get('note') or '')[:70]}
    if k == 'receipt':
        v = few(pairs(x['rows']), 2, 3, 9); assert all(len(a) <= 34 and re.search(r'\d|free', b, re.I) for a, b in v), 'price rows'
        return {'head': clean(x.get('head') or 'What it costs').upper()[:24], 'rows': v, 'note': clean(x['note'] if len(str(x.get('note') or '').split()) > 2 else 'Prices from the project page')[:60]}
    if k == 'toggle':
        rows = x['rows']; rows = few([clean(r if isinstance(r, str) else list(r.values())[0] if isinstance(r, dict) else r[-1]) for r in rows], 2, 2, 28)
        pic = lambda r: next((i for w, i in (('mic', 'mic'), ('voice', 'mic'), ('screen', 'screen'), ('file', 'file'), ('folder', 'open'), ('code', 'code'), ('chat', 'chat'), ('message', 'chat'), ('mail', 'chat'), ('phone', 'phone'), ('photo', 'image'), ('image', 'image'), ('key', 'lock'), ('password', 'lock'), ('account', 'person')) if w in r.lower()), 'plug')
        return {'label': clean(x['label'])[:34], 'rows': rows, 'badge': clean(x.get('badge') or 'shared')[:9].lower(), 'icons': [pic(r) for r in rows]}
    if k == 'dialog': return {'asks': [a.rstrip('?.') + '?' for a in few([clean(one(a)) for a in x['asks']], 2, 4, 30)]}
    if k == 'alerts':
        v = few(pairs(x['items']), 2, 2, 60); assert all(len(a) <= 40 for a, _ in v), 'long name'; return {'items': v}
    if k == 'doors':
        side = lambda v, h: [h, clean(v[-1] if isinstance(v, (list, tuple)) else v)]
        l, r = side(x['left'], 'Try it if'), side(x['right'], 'Skip it if'); l[1], r[1] = (re.sub(r'^(try|skip) it if\s+', '', t, flags=re.I) for t in (l[1], r[1]))
        few([l, r], 2, 2, 80); return {'left': l, 'right': r}
    if k == 'stamp':
        t = (clean(x.get('word') or '') + ' ' + x['line']).lower()
        return {'title': 'Our verdict', 'word': 'SKIP IT' if re.search(r'\bskip it\b', clean(x.get('word') or '').lower()) else 'WAIT A BIT' if re.search(r'\bwait\b', t) else 'WORTH TRYING', 'note': NOTE}
    if k == 'write':
        p = clean(x.get('phrase') or phrase_of(x['line'], x['title'])).rstrip('.'); p = '' if norm(p) == norm(x['title']) else p   # the title is on screen already
        return {'phrase': p if 2 <= len(p.split()) <= 12 and len(p) <= 70 else phrase_of(x['line'], x['title'])}
    raise ValueError(f'unknown kind {k}')


def tidy(x):
    x = dict(x)
    for key in ('fields', 'data', 'props', 'content', 'visual', 'layout', 'params', 'picture'):   # some models nest the fields
        if isinstance(x.get(key), dict): x = {**x.pop(key), **x}
    if isinstance(x.get('kind'), dict): x = {**x.pop('kind'), **x}
    k = str(x.get('kind') or x.get('type') or '').strip().lower(); k = {'alert': 'alerts', 'door': 'doors', 'card': 'cards', 'spec': 'specs'}.get(k, k)
    if isinstance(x.get(k), dict): x = {**x, **{a: b for a, b in x[k].items() if a not in ('title', 'line', 'kind')}}   # {"cards": {"cards": [...]}}
    sc = {'kind': k, 'title': clean(x['title'])[:60], 'line': clean(x['line'])}
    try:
        f = fields(k, {**x, **sc}); probe = {**sc, **f}; got = spoken(probe)
        assert not got or sum(j is not None for j in got) * (1 if k == 'doors' else 2 if k == 'film' else 3) >= len(got), f'the line does not name the items {got}'
        return probe
    except Exception as e:
        if k not in ('write', 'point'): print(f'picture {k!r} becomes write ({e}): {sc["title"]} | {json.dumps({a: b for a, b in x.items() if a not in ("title", "line")}, ensure_ascii=False)[:260]}')
        return {**sc, 'kind': 'write', **fields('write', {**sc, 'phrase': x.get('phrase') or ''})}


def plain(x): return tidy({'kind': 'write', 'title': x['title'], 'line': x['line']})


def told(line, before):
    """Does an earlier line already say most of this?"""
    bag = lambda t: {norm(w)[:6] for w in t.split() if len(norm(w)) > 3}
    a = bag(line)
    return any(len(a & bag(b)) >= .6 * max(1, min(len(a), len(bag(b)))) for b in before)


def vary(rows, new, first=False):
    """Keep pictures varied: the special ones once per video, the others at most twice, never two alike in a row. Returns the faults."""
    faults, before = [], [r['kind'] for r in rows]
    for i, s in enumerate(new):
        k = s['kind']
        if k == 'write': before.append(k); continue
        if first and k in ('doors', 'stamp'): faults.append(f'{k} belongs in part 2'); new[i] = plain(s); before.append('write'); continue
        if k in before[-1:] or before.count(k) >= (1 if k in ONCE else 2): faults.append(f'{k} used too often'); new[i] = plain(s)
        before.append(new[i]['kind'])
    return faults


def closing(question, facts_ok):
    q = clean(question or '')
    if not (q.endswith('?') and 4 <= len(q.split()) <= 16 and facts_ok(q)): print('closing question not used:', repr(question)); q = 'Would you use it?'
    return f'{q} Tell us in the comments, and subscribe for more honest AI tool reviews.'
