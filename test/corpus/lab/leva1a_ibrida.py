"""Leva 1a, variante ibrida (13/12/2026): il controllo AI delle correzioni segnala già per ogni domanda i distrattori «errati» (anch'essi veri)
e «deboli» (assurdi, fuori tema). Domanda: quelle segnalazioni coincidono con i distrattori che il giudice cieco boccia?
Se sì, togliere in locale il distrattore segnalato (fino a 3 opzioni) basta, senza riscrivere. 0 token: registri g57 + giudizi g57.
Uso: python3 test/corpus/lab/leva1a_ibrida.py"""
import json, re, os, unicodedata, collections
QUI = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(QUI, '..', '..', 'artifacts') + '/'
def n(s): return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(s).lower()) if unicodedata.category(c) != 'Mn')).strip()
segn = {}   # testo domanda normalizzato → (errati, deboli) dall'ultima chiamata di correzione che l'ha vista
for f in ('coda-26-g57-fisica.json', 'coda-57-g57-chimica-it.json'):
    d = json.load(open(A + f, encoding='utf-8'))
    for c in d['chiamateTutte']:
        if not isinstance(c, dict) or c.get('fase') != 'correzioni' or not isinstance(c.get('rev'), dict): continue
        testo = c['rev'].get('domande') or ''; es = ((c['rev'].get('esiti') or {}).get('correzioni')) or []
        m = re.search(r'\[\{"i":\d', testo)
        if not m: continue
        k = m.start()
        try: arr = json.JSONDecoder().raw_decode(testo[k:])[0]
        except ValueError: continue
        per_i = {x.get('i'): x for x in arr if isinstance(x, dict)}
        for e in es:
            q = per_i.get(e.get('i'))
            if not q: continue
            dis = {x.get('n'): x.get('opzione', '') for x in q.get('distrattori') or []}
            er = e.get('distrattori_errati') or []; de = e.get('distrattori_deboli') or []
            flag = {n(dis.get(j + 1, '')) for j, v in enumerate(er) if v is False} | {n(dis.get(j + 1, '')) for j, v in enumerate(de) if v is True}
            segn[n(q.get('domanda', ''))[:80]] = (flag - {''}, set(), bool(e.get('campi_nuovi') or e.get('distrattori_nuovi')))
R = [json.loads(l) for l in open(A + 'lab/giudicate.jsonl', encoding='utf-8')]
G = [r for r in R if r['serie'] == 'g57' and r['stato'] == 'pronta' and r['opzioni']]
tab = collections.Counter(); trovate = 0
for r in G:
    s = segn.get(n(r['domanda'])[:80])
    if s is None: continue
    trovate += 1; ai = bool(s[0] or s[1]); giud = r['giudizio']['distrattori'] == 0
    tab[(giud, ai, s[2])] += 1
print('pronte g57 giudicate', len(G), 'ritrovate nelle chiamate di correzione', trovate)
print('\n| Giudice: distrattori | AI: segnalati | AI: riscritti (campi/distrattori nuovi) | Domande |'); print('|---|---|---|---|')
for (g, a, w), k in sorted(tab.items()): print(f"| {'cattivi' if g else 'buoni'} | {'sì' if a else 'no'} | {'sì' if w else 'no'} | {k} |")
cat = sum(k for (g, a, w), k in tab.items() if g); pres = sum(k for (g, a, w), k in tab.items() if g and a)
fp = sum(k for (g, a, w), k in tab.items() if not g and a); neg = sum(k for (g, a, w), k in tab.items() if not g)
print(f'\nSensibilità dell\'AI sui distrattori cattivi per il giudice: {pres}/{cat}; segnalazioni su distrattori buoni: {fp}/{neg}')
