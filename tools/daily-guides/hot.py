"""Pick a hot topic for a daily guide from what people are searching and reading right now.

Signals (no keys needed):
  - Google News RSS: SEO and search headlines from the last 7 days.
  - Google and YouTube autocomplete: the most searched phrases for a few seed terms.
The AI writer picks one topic that fits the slot (0 = local SEO, 1 = websites and search),
skipping topics posted in the last two weeks. Any failure returns None, so plan.py falls
back to its fixed topic list.
"""
import json, os, re, sys, urllib.parse as up, urllib.request as req, xml.etree.ElementTree as ET

UA = {'User-Agent': 'Mozilla/5.0 (RankBench daily guides)'}
NEWS = [
    ['Google Business Profile', 'Google Maps local search', 'local SEO update', '"Google reviews" small business'],
    ['Google core update', 'Google Search update', 'AI Overviews SEO', 'Search Console new', 'SEO news'],
]
SEEDS = [
    ['google business profile', 'local seo', 'google maps ranking', 'google reviews'],
    ['seo', 'google search console', 'website not ranking', 'ai overviews'],
]
AREA = ['local SEO for small businesses (Google Business Profile, Maps, reviews, local pages)',
        'website SEO and Google Search (rankings, Search Console, updates, AI answers, technical fixes)']


def get(url, timeout=20):
    return req.urlopen(req.Request(url, headers=UA), timeout=timeout).read()


def headlines(q):
    url = 'https://news.google.com/rss/search?' + up.urlencode({'q': f'{q} when:7d', 'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en'})
    items = ET.fromstring(get(url)).iter('item')
    return [re.sub(r'\s+-\s+[^-]+$', '', i.findtext('title') or '').strip() for i in list(items)[:8]]


def suggest(q, yt=False):
    p = {'client': 'firefox', 'q': q + ' '}
    if yt: p['ds'] = 'yt'
    return json.loads(get('https://suggestqueries.google.com/complete/search?' + up.urlencode(p)).decode('utf-8', 'replace'))[1][:8]


def signals(slot):
    news, searches = [], []
    for q in NEWS[slot]:
        try: news += headlines(q)
        except Exception as e: print('news', q, type(e).__name__, e, file=sys.stderr)
    for q in SEEDS[slot]:
        for yt in (False, True):
            try: searches += suggest(q, yt)
            except Exception as e: print('suggest', q, type(e).__name__, e, file=sys.stderr)
    dedupe = lambda xs: list(dict.fromkeys(x for x in xs if x))
    return dedupe(news)[:30], dedupe(searches)[:40]


def recent_topics():
    """Topics of the guides posted in the last two weeks, read from the release captions."""
    tok, repo = os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN'), os.getenv('GITHUB_REPOSITORY')
    if not (tok and repo): return []
    h = {'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json', **UA}
    out = []
    try:
        rels = json.load(req.urlopen(req.Request(f'https://api.github.com/repos/{repo}/releases?per_page=16', headers=h), timeout=20))
        for r in rels:
            if not r['tag_name'].startswith('clips-') or '-test' in r['tag_name']: continue
            for a in r['assets']:
                if a['name'].endswith('.txt'):
                    txt = req.urlopen(req.Request(a['url'], headers={**h, 'Accept': 'application/octet-stream'}), timeout=20).read().decode('utf-8', 'replace')
                    out.append(txt.split('|')[0].strip())
    except Exception as e:
        print('recent topics', type(e).__name__, e, file=sys.stderr)
    return out[:28]


def pick(slot, ask):
    """Return (topic, angle_hint) or None. ask(prompt, accept) is plan.ask."""
    try:
        news, searches = signals(slot)
        print(f'hot topics: {len(news)} headlines, {len(searches)} searches', file=sys.stderr)
        if len(news) + len(searches) < 5: return None
        used = recent_topics()
        prompt = f"""You choose today's topic for a five-minute RankBench tutorial video about {AREA[slot]}.
Pick the single hottest topic right now from these signals. Prefer something in this week's news if it matters to small business websites; otherwise pick a heavily searched problem.
Headlines from the last 7 days: {json.dumps(news)}
Popular Google and YouTube searches: {json.dumps(searches)}
Do not repeat or closely match these recent videos: {json.dumps(used)}
Only state news that the headlines above actually report; never invent updates, dates or guidelines.
The topic must be practical, teachable with a worked example, and not about a specific company's earnings, lawsuits or people.
Reply as JSON: {{"topic": "2 to 5 word title in Title Case, no colon", "angle": "one sentence on what the viewer will learn and why it matters this week", "why": "which signal it came from"}}"""

        def accept(raw):
            d = json.loads(raw)
            t = re.sub(r'[:|"]', '', str(d['topic'])).strip()
            assert 2 <= len(t.split()) <= 6 and t.lower() not in {u.lower() for u in used}
            return t, str(d.get('angle', '')).strip()[:240], str(d.get('why', ''))[:200]

        topic, angle, why = ask(prompt, accept)
        print(f'hot topic: {topic} ({why})', file=sys.stderr)
        return topic, angle
    except Exception as e:
        print('hot topic failed, using the fixed list:', type(e).__name__, e, file=sys.stderr)
        return None


if __name__ == '__main__':
    s = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    n, q = signals(s)
    print(json.dumps({'headlines': n, 'searches': q, 'recent': recent_topics()}, indent=1))
