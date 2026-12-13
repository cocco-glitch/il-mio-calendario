"""Leva 2 del laboratorio a 0 token (13/12/2026): citazione riancorata con BM25 sulla frase della fonte più vicina a domanda + risposta corretta.
Prova di affidabilità a 0 token: sulle domande la cui citazione il giudice cieco ha detto buona (citazione = 1), BM25 ritrova da solo quella frase?
Due rappresentazioni universali: parole (stessa lingua) e trigrammi di caratteri (affini IT/EN, numeri, sigle). Uso: python3 test/corpus/lab/leva2.py"""
import json, re, os, math, unicodedata, collections
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, '..', '..', 'artifacts', 'lab', 'giudicate.jsonl')
def n(s): return re.sub(r'\s+', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(s).lower()) if unicodedata.category(c) != 'Mn')).strip()
def frasi(t): return [f.strip() for f in re.split(r'(?<=[.!?;:])\s+(?=[A-ZÀ-Ý0-9(«"])|\n{2,}', t) if len(f.strip()) >= 25]
def parole(s): return [w for w in re.findall(r'[a-z0-9]+', n(s)) if len(w) >= 3]
def trig(s): return [w[i:i + 3] for w in parole(s) for i in range(max(1, len(w) - 2))]
class BM25:
    def __init__(s, docs, k1=1.4, b=0.75):
        s.d = docs; s.N = len(docs); s.avg = sum(map(len, docs)) / max(1, s.N); s.k1, s.b = k1, b
        s.df = collections.Counter(t for d in docs for t in set(d)); s.tf = [collections.Counter(d) for d in docs]
    def punti(s, q):
        out = []
        for i, d in enumerate(s.d):
            v = 0.0
            for t in set(q):
                if t not in s.tf[i]: continue
                idf = math.log(1 + (s.N - s.df[t] + .5) / (s.df[t] + .5)); f = s.tf[i][t]
                v += idf * f * (s.k1 + 1) / (f + s.k1 * (1 - s.b + s.b * len(d) / s.avg))
            out.append(v)
        return out
def coincide(f, cit):   # la frase scelta contiene la citazione (o viceversa) per almeno metà delle parole
    a, b = set(parole(f)), set(parole(cit)); return bool(b) and len(a & b) / len(b) >= 0.5
R = [json.loads(l) for l in open(D, encoding='utf-8')]
tab = collections.defaultdict(lambda: [0, 0, 0, 0])
for r in R:
    cit = [c['testo'] for c in (r['citazioni'] or []) if c.get('testo')]
    if not cit or not r['testo'] or r['giudizio']['citazione'] != 1: continue
    risp = r['opzioni'][r['indicata']] if r['opzioni'] and r['indicata'] is not None else ' '.join(r['risposte'] or [])
    F = frasi(r['testo'])
    if len(F) < 3: continue
    for modo, fn in (('parole', parole), ('trigrammi', trig)):
        p = BM25([fn(f) for f in F]).punti(fn(r['domanda'] + ' ' + risp)); ordine = sorted(range(len(F)), key=lambda i: -p[i])
        t = tab[(r['lingua'], modo)]; t[0] += 1; t[1] += any(coincide(F[ordine[0]], c) for c in cit); t[2] += any(coincide(F[i], c) for i in ordine[:3] for c in cit)
print('| Lingua della fonte | Rappresentazione | Citazioni buone | BM25 la ritrova al 1° posto | tra i primi 3 |'); print('|---|---|---|---|---|')
for (l, m), t in sorted(tab.items()): print(f'| {l} | {m} | {t[0]} | {t[1]} = {100 * t[1] / t[0]:.0f}% | {t[2]} = {100 * t[2] / t[0]:.0f}% |')

# Soglia di sicurezza: si riancora solo se il punteggio della 1ª frase supera la 2ª di un fattore ≥ m (margine). Precisione e copertura per margine,
# misurate lasciando fuori un libro: il margine si sceglie sui due libri, si misura sul terzo.
casi = []
for r in R:
    cit = [c['testo'] for c in (r['citazioni'] or []) if c.get('testo')]
    if not cit or not r['testo'] or r['giudizio']['citazione'] != 1: continue
    risp = r['opzioni'][r['indicata']] if r['opzioni'] and r['indicata'] is not None else ' '.join(r['risposte'] or [])
    F = frasi(r['testo'])
    if len(F) < 3: continue
    p = BM25([trig(f) for f in F]).punti(trig(r['domanda'] + ' ' + risp)); o = sorted(range(len(F)), key=lambda i: -p[i])
    casi.append((r['libro'], r['lingua'], p[o[0]] / max(p[o[1]], 1e-9), any(coincide(F[o[0]], c) for c in cit)))
M = (1.0, 1.1, 1.2, 1.3, 1.5, 1.75, 2.0)
def prec(cs, m): s = [ok for _, _, mg, ok in cs if mg >= m]; return (sum(s) / len(s) if s else 0, len(s) / max(1, len(cs)))
print('\n| Libro lasciato fuori | Margine scelto sugli altri due (precisione ≥ 90%) | Precisione sul libro | Copertura sul libro |'); print('|---|---|---|---|')
for L in sorted({c[0] for c in casi}):
    tr = [c for c in casi if c[0] != L]; te = [c for c in casi if c[0] == L]
    m = next((m for m in M if prec(tr, m)[0] >= 0.9), M[-1]); p, cop = prec(te, m)
    print(f'| {L} | {m} | {100 * p:.0f}% | {100 * cop:.0f}% |')
print('\n| Libro | Precisione con margine 1,5 | Copertura |'); print('|---|---|---|')
for L in sorted({c[0] for c in casi}): p, cop = prec([c for c in casi if c[0] == L], 1.5); print(f'| {L} | {100 * p:.0f}% | {100 * cop:.0f}% |')
