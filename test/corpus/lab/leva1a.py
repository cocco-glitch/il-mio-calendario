"""Leva 1a del laboratorio a 0 token (13/12/2026): togliere i distrattori peggiori (fino a 3 opzioni) invece di scartare la domanda.
Rodriguez 2005 [A]: con 3 opzioni buone difficoltà, discriminazione e affidabilità non peggiorano; togliere a caso sì.
Etichette: distrattori citati nella nota del giudice cieco quando il criterio «distrattori» è 0 (cattivi); distrattori delle domande con verdetto 1 (buoni).
Caratteristiche universali (lingua, forma della domanda; nessuna parola di una materia):
  assente  = parole di contenuto del distrattore lontane da ogni parola della fonte (trigrammi di caratteri: regge gli affini IT/EN);
  lung     = lunghezza rispetto alla mediana delle opzioni; tipo = cifre/unità diverse dalla corretta;
  sim_c / sim_d = sovrapposizione con la corretta e con gli altri distrattori (doppioni, sinonimi); assoluti = avverbi assoluti (parole funzione IT/EN).
Validazione: lascia fuori un libro (addestra su due, misura sul terzo). Soglie fissate prima (scheda): la leva entra con +≥ 2 punti di precisione stimata.
Uso: python3 test/corpus/lab/leva1a.py"""
import json, re, os, math, unicodedata, collections
import numpy as np
from sklearn.linear_model import LogisticRegression
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, '..', '..', 'artifacts', 'lab', 'giudicate.jsonl')
def n(s): return re.sub(r'\s+', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(s).lower()) if unicodedata.category(c) != 'Mn')).strip()
ASSOLUTI = set('sempre mai tutti tutte tutto nessun nessuna nessuno solo soltanto unicamente esclusivamente completamente totalmente always never all none only entirely completely exclusively'.split())
def parole(s, k=4): return [w for w in re.findall(r'[a-z]+', n(s)) if len(w) >= k]
def tri(w): w = '_' + w + '_'; return {w[i:i + 3] for i in range(len(w) - 2)}
def citate(r):
    nota = n(r['giudizio']['nota'] or ''); q = [n(x) for x in re.findall(r'«([^»]+)»', r['giudizio']['nota'] or '')]; out = set()
    for i, o in enumerate(r['opzioni']):
        if i == r['indicata']: continue
        on = n(o)
        if any(len(x) >= 4 and (x in on or on in x) for x in q) or (len(on) >= 8 and on in nota): out.add(i)
        if i < 5 and re.search(r'\b(opzion[ei]|distrattor[ei])\s+(\w\s*(,|e)\s*)*' + 'abcde'[i] + r'\b', nota): out.add(i)
    return out
def jacc(a, b): a, b = set(parole(a, 3)), set(parole(b, 3)); return len(a & b) / len(a | b) if a | b else 0
class Fonte:
    def __init__(s, testo): s.v = set(parole(testo)); s.idx = collections.defaultdict(set); [s.idx[t].add(w) for w in s.v for t in tri(w)]
    def dist(s, w):
        if w in s.v: return 0.0
        T = tri(w); cand = collections.Counter(x for t in T for x in s.idx.get(t, ()))
        if not cand: return 1.0
        return 1 - max(len(T & tri(x)) / len(T | tri(x)) for x, _ in cand.most_common(30))
FONTI = {}
def caratteristiche(r):
    F = FONTI.setdefault(r['testo'][:200] + str(len(r['testo'])), Fonte(r['testo']))
    o = r['opzioni']; c = o[r['indicata']]; med = float(np.median([len(x) for x in o])) or 1
    ass = lambda x: (lambda ws: sum(F.dist(w) for w in ws) / len(ws) if ws else 0.0)(parole(x, 5))
    ac = ass(c); cifra = lambda x: bool(re.search(r'\d', x))
    out = {}
    for i, x in enumerate(o):
        if i == r['indicata']: continue
        altri = [y for j, y in enumerate(o) if j not in (i, r['indicata'])]
        out[i] = [ass(x), ass(x) - ac, len(x) / med, abs(math.log((len(x) + 1) / (len(c) + 1))), float(cifra(x) != cifra(c)),
                  jacc(x, c), max([jacc(x, y) for y in altri] or [0]), float(any(w in ASSOLUTI for w in re.findall(r'[a-z]+', n(x))))]
    return out
R = [json.loads(l) for l in open(D, encoding='utf-8')]
M = [r for r in R if r['opzioni'] and r['indicata'] is not None and len(r['opzioni']) >= 4]
X, Y, G, Q = [], [], [], []
for r in M:
    cat = citate(r) if r['giudizio']['distrattori'] == 0 else set()
    if r['giudizio']['distrattori'] == 0 and not cat: continue   # cattive senza opzione individuata: fuori dall'addestramento
    if r['giudizio']['distrattori'] != 0 and not r['giudizio']['verdetto']: continue   # bocciate per altro: etichette dubbie
    for i, f in caratteristiche(r).items(): X.append(f); Y.append(int(i in cat)); G.append(r['libro']); Q.append(r['id'])
X, Y, G = np.array(X), np.array(Y), np.array(G)
print('distrattori', len(Y), 'cattivi', int(Y.sum()), 'per libro', dict(collections.Counter(G[Y == 1])))
def wilson(k, m, z=1.96):
    p = k / m; d = 1 + z * z / m; c = (p + z * z / (2 * m)) / d; e = z * math.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / d; return 100 * p, 100 * (c - e), 100 * (c + e)
LIBRI = sorted(set(G)); modelli = {}
from sklearn.metrics import roc_auc_score
print('\n| Libro lasciato fuori | AUC per distrattore |'); print('|---|---|')
for L in LIBRI:
    m = LogisticRegression(max_iter=2000, class_weight='balanced').fit(X[G != L], Y[G != L]); modelli[L] = m
    print(f'| {L} | {roc_auc_score(Y[G == L], m.predict_proba(X[G == L])[:, 1]):.2f} |')
# Simulazione sulle pronte BCF (il motore di oggi): per ogni domanda si tolgono fino a 2 distrattori con punteggio sopra la soglia (≥ 3 opzioni restano).
# Una bocciata il cui SOLO difetto è «distrattori» diventa buona se tutti i distrattori citati dal giudice sono tolti (ipotesi da confermare coi giudici).
def simula(soglia, braccio='BCF'):
    tot = buone = recuperate = tocche_buone = tolti = 0; per_libro = collections.Counter()
    for r in R:
        if r['stato'] != 'pronta' or r['braccio'] != braccio: continue
        tot += 1; g = r['giudizio']; ok = bool(g['verdetto'])
        if not (r['opzioni'] and r['indicata'] is not None and len(r['opzioni']) >= 4): buone += ok; continue
        p = {i: modelli[r['libro']].predict_proba(np.array([f]))[0, 1] for i, f in caratteristiche(r).items()}
        via = [i for i, s in sorted(p.items(), key=lambda t: -t[1]) if s >= soglia][:len(r['opzioni']) - 3]; tolti += len(via)
        if ok: buone += 1; tocche_buone += bool(via); continue
        fall = [c for c in ('corretta', 'univoca', 'citazione', 'autonoma', 'distrattori', 'italiano') if g.get(c) == 0]
        cat = citate(r)
        if fall == ['distrattori'] and cat and cat <= set(via): buone += 1; recuperate += 1; per_libro[r['libro']] += 1
    return tot, buone, recuperate, tocche_buone, tolti, per_libro
base = simula(2.0)
print(f'\nPronte BCF: {base[0]}, buone oggi {base[1]} = %.0f%% [%.0f–%.0f]' % wilson(base[1], base[0]))
print('\n| Soglia | Precisione stimata | Recuperate | Buone toccate (opzioni tolte, non scartate) | Distrattori tolti | Recuperate per libro |'); print('|---|---|---|---|---|---|')
for s in (0.5, 0.6, 0.7, 0.8, 0.9):
    t, b, rec, tb, tl, pl = simula(s)
    print(f'| {s} | %.0f%% [%.0f–%.0f] | {rec} | {tb} su {base[1]} | {tl} | {dict(pl)} |' % wilson(b, t))
coef = LogisticRegression(max_iter=2000, class_weight='balanced').fit(X, Y).coef_[0]
print('\npesi (tutti i libri):', dict(zip(['assente', 'assente−corretta', 'lung', '|log lung/corretta|', 'tipo', 'sim_c', 'sim_d', 'assoluti'], [round(float(c), 2) for c in coef])))
