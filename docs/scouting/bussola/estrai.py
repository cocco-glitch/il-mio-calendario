"""N94: estrae da pagine/*.html i pezzi del libro con il loro tipo (paragrafo, didascalia, elenco, tabella, titolo) in pezzi.json.
Solo struttura del libro, niente che riguardi la materia. Uso: python3 -I estrai.py
"""
import html, json, os, re

QUI = os.path.dirname(os.path.abspath(__file__)); PAG = os.path.join(QUI, 'pagine')

def testo(x): return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', x))).strip()

TIPI = {'p': 'paragrafo', 'figcaption': 'didascalia', 'caption': 'didascalia', 'li': 'elenco', 'td': 'tabella', 'th': 'tabella',
        'dd': 'definizione', 'dt': 'termine'}   # 31/12: dt e dd vanno distinti, se no i termini del glossario escono a pezzi
fuori = []
for f in sorted(os.listdir(PAG)):
    if not f.endswith('.html'): continue
    slug = f[:-5]; s = open(os.path.join(PAG, f), encoding='utf8', errors='replace').read()
    i = s.find('id="main-content"')
    if i > 0: s = s[i:]
    j = s.find('<footer')
    if j > 0: s = s[:j]
    for m in re.finditer(r'<(p|figcaption|caption|h[1-6]|li|td|th|dd|dt)\b([^>]*)>(.*?)</\1>', s, re.S):
        tag, attr, dentro = m.group(1), m.group(2), m.group(3)
        if re.search(r'<(p|li|dd)\b', dentro): continue          # solo le foglie
        t = testo(dentro)
        if len(t) < (3 if tag == 'dt' else 25): continue
        tipo = TIPI.get(tag, 'titolo')
        if 'os-caption' in attr or 'os-title' in attr: tipo = 'didascalia'
        fuori.append({'s': slug, 't': tipo, 'x': t})
json.dump(fuori, open(os.path.join(QUI, 'pezzi.json'), 'w', encoding='utf8'), ensure_ascii=False)
d = {}
for p in fuori: d[p['t']] = d.get(p['t'], 0) + 1
print('pezzi: %d da %d pagine' % (len(fuori), len({p['s'] for p in fuori})))
print(' '.join('%s %d' % (k, v) for k, v in sorted(d.items(), key=lambda x: -x[1])))
