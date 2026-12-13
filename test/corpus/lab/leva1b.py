"""Leva 1b del laboratorio a 0 token (13/12/2026): distrattori presi dalla struttura del libro, con il filtro dei «fratelli veri».
Scheda: docs/scouting/2026-12-13-laboratorio-0token.md (leva 1b). Vale per le domande la cui risposta è un termine (≤ 4 parole, senza cifre):
le frasi sono vere nel libro e non fanno da distrattore, i numeri sono la leva 1c.

Regole universali (struttura di un libro qualsiasi e morfologia di italiano e inglese; nessuna parola di una materia o di una fonte):
  candidati = voci di un elenco nella stessa frase («A, B e C», «A, B, and C», «such as», «come»), grassetti, titoli brevi, soggetti di definizioni («X è un D», «X is a D»);
  stessa classe = il candidato sta nello stesso elenco della risposta, oppure la sua definizione ha la stessa parola-genere («lassativo», «solvent»);
  stessa forma = numero di parole ±1, lunghezza 0,5–2×, niente cifre se la risposta non ne ha;
  fratello vero = una frase del libro che nomina il candidato ripete le parole piene della domanda (sovrapposizione ≥ soglia, scelta lasciando fuori un libro):
                  il libro afferma anche del candidato ciò che la domanda chiede, quindi è vero anch'esso.
Libri inglesi, domande in italiano: il confronto passa dagli affini (trigrammi di caratteri dopo le regole di grafia IT/EN: y→i, ph→f, th→t, vocale finale).

Misure (0 token, etichette = note dei giudici Opus ciechi, come la leva 1a):
  M1 per distrattore: il criterio «resta solo se è nel libro, della stessa classe e non fratello vero» separa i distrattori bocciati da quelli buoni?
  M2 per domanda: quante domande a termine hanno ≥ 2 e ≥ 4 candidati validi, per libro e lingua;
  M3 fratelli veri: tra i candidati, quanti il filtro toglie, e i distrattori che i giudici chiamano «veri anch'essi» sono presi?
Uscita: tabelle in Markdown + test/artifacts/lab/leva1b-varianti.jsonl (domande con i distrattori sostituiti, per i giudici; locale, contiene testo dei libri).
Uso: python3 test/corpus/lab/leva1b.py (~3 min). LEVA1B_STRUTTURA=1 aggiunge grassetti e titoli come candidati (classe 0).
Esito 13/12 (soglie fissate prima: +≥ 2 punti di precisione o −≥ 2 di scarto): NON entra, nessun giudice speso.
  M1: LR+ 1,0 (IT) e 1,1 (EN): anche i distrattori buoni dell'AI sono quasi tutti assenti dal libro, «nel libro» non separa.
  M2: candidati di classe ≥ 2 per 1/42 domande (chimica-it), 7/35 (farmacologia), 0/43 (fisica); con grassetti e titoli la copertura sale
      ma i candidati sono etichette di figure e intestazioni («B. Temperatura», «Diaframma contratto»).
  M3: il filtro dei fratelli veri non si può tarare: 0 candidati tolti, 6 distrattori «veri anch'essi» etichettati e tutti assenti dai pool.
  M4: come filtro peggiora (L 46% → 45%, AI 65% → 64%) e scarta 35 + 78 domande, di cui 17 + 53 buone; recuperate 0."""
import json, re, os, collections, unicodedata, math, functools
QUI = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(QUI, '..', '..', 'artifacts', 'lab'); D = os.path.join(A, 'giudicate.jsonl')
FUNZ = set(('il lo la i gli le un uno una di a da in con su per tra fra e ed o od ma che non si è sono del dello della dei degli delle al allo alla ai agli alle '
            'nel nello nella nei negli nelle dal dalla dai dalle sul sulla sui sulle come anche più meno quale quali cosa qual quando dove perché tutti tutte '
            'the a an of to in on at by for with from and or nor but not is are was were be been as that this these those which what who it its if so than then such '
            'can may also more most less each every other another same into onto their there they them how why when where whose').split())
def n(s): return re.sub(r'\s+', ' ', ''.join(c for c in unicodedata.normalize('NFD', str(s).lower()) if unicodedata.category(c) != 'Mn')).strip()
@functools.lru_cache(maxsize=None)
def grafia(w):   # regole di grafia IT/EN per gli affini: «bisacodyl» ~ «bisacodile», «phosphate» ~ «fosfato»
    w = w.replace('ph', 'f').replace('th', 't').replace('y', 'i').replace('k', 'c').replace('ch', 'c').replace('zz', 'z').replace('ss', 's').replace('tt', 't')
    return re.sub(r'(?<=[a-z]{4})(e|o|a|i|es|s)$', '', w)
def piene(s, k=4): return [grafia(w) for w in re.findall(r'[a-z]+', n(s)) if len(w) >= k and w not in FUNZ]
@functools.lru_cache(maxsize=None)
def tri(w): w = '_' + w + '_'; return frozenset(w[i:i + 3] for i in range(len(w) - 2))
@functools.lru_cache(maxsize=None)
def affine(a, b): A, B = tri(a), tri(b); return len(A & B) / len(A | B) if A | B else 0
@functools.lru_cache(maxsize=None)
def stesso(x, y, s=.5):   # stesso termine fra lingue: ogni parola piena dell'uno ha un affine nell'altro
    X, Y = piene(x, 3), piene(y, 3)
    if not X or not Y or abs(len(X) - len(Y)) > 1: return False
    return all(max(affine(a, b) for b in Y) >= s for a in X) and all(max(affine(b, a) for a in X) >= s for b in Y)
def frasi(t): return [f.strip() for f in re.split(r'(?<=[.!?;:])\s+(?=[A-ZÀ-Ý0-9(«"])|\s{2,}', t) if len(f.strip()) >= 3]
ART = r'(?:(?:il|lo|la|i|gli|le|un|uno|una|l\'|un\'|the|a|an)\s+)?'
SEP = r'\s*(?:,\s*(?:(?:and|or|e|ed|o|oppure|nonché)\s+)?|\s+(?:and|or|e|ed|o|oppure)\s+)'
def voce_ok(v):
    w = v.split(); return 1 <= len(w) <= 4 and not re.search(r'\d', v) and len(v) >= 3 and w[0].lower() not in FUNZ and w[-1].lower() not in FUNZ
ESEMPIO = re.compile(r'\b(?:come|quali|tra cui|per esempio|ad esempio|such as|like|including|for example|e\.g\.)\s+(.{3,120}?)(?=[.;:]|\s+(?:sono|is|are|che|which|that)\b|$)', re.I)
def elenchi(f):
    """Voci di un elenco nella frase: sequenze di ≥ 3 sintagmi brevi separati da virgole e congiunzioni, oppure ≥ 2 dopo un introduttore
    d'esempio («come», «per esempio», «such as», «including»): parole funzione di italiano e inglese, nessun termine di una materia."""
    f = re.sub(r'\s*\([^()]{0,40}\)', '', f); out = []
    for m in ESEMPIO.finditer(f):
        pezzi = [re.sub('^' + ART, '', p.strip(), flags=re.I).strip(' .') for p in re.split(SEP, m.group(1))]
        pezzi = [p for p in pezzi if voce_ok(p)]
        if len(pezzi) >= 2: out.append(pezzi)
    for m in re.finditer(r'((?:[^,;:()]{2,40}' + SEP + r'){2,}[^,;:().]{2,40})', f):
        pezzi = [re.sub('^' + ART, '', p.strip(), flags=re.I).strip(' .') for p in re.split(SEP, m.group(1))]
        # il primo pezzo porta spesso la testa della frase («Common laxatives include A»): si tiene solo la coda breve
        pezzi[0] = ' '.join(pezzi[0].split()[-3:]); pezzi[-1] = ' '.join(pezzi[-1].split()[:4])
        pezzi = [p for p in pezzi if voce_ok(p)]
        if len(pezzi) >= 3: out.append(pezzi)
    return out
DEF = re.compile(r'^' + ART + r'([A-ZÀ-Ýa-zà-ÿ][\w\'’-]*(?:\s+[\w\'’-]+){0,3}?)\s*(?:,[^,]{0,60},\s*)?\s+(?:è|sono|is|are)\s+' + ART + r'([a-zà-ÿ-]{4,})', re.I)
def genere(f):   # «X è un D…», «X is a D…»: (X, parola-genere D)
    m = DEF.match(f)
    if not m or not voce_ok(m.group(1)) or m.group(2).lower() in FUNZ: return None
    return m.group(1).strip(), grafia(n(m.group(2)))
def titoli(t): return [s.strip() for s in re.split(r'\s{2,}', t) if voce_ok(s.strip()) and not re.search(r'[.!?:;,]$', s.strip()) and s.strip()[0].isupper()]
def grassetti(t): return [g.strip() for g in re.findall(r'\*\*([^*]{3,40})\*\*', t) if voce_ok(g.strip())]

class Unita:
    def __init__(s, testo):
        s.F = frasi(testo); s.EL = [(i, e) for i, f in enumerate(s.F) for e in elenchi(f)]
        s.GEN = [g for g in map(genere, s.F) if g]; s.TIT = titoli(testo); s.GR = grassetti(testo)
        s.PF = [set(piene(f, 3)) for f in s.F]
        s.FR = collections.defaultdict(set); s.IX = collections.defaultdict(set); s.mc = {}
        for i, P in enumerate(s.PF):
            for w in P: s.FR[w].add(i)
        for w in s.FR:
            for t in tri(w): s.IX[t].add(w)
    def simili(s, a):   # parole dell'unità affini ad a (indice per trigrammi)
        if a not in s.mc: s.mc[a] = {b for b in {x for t in tri(a) for x in s.IX.get(t, ())} if affine(a, b) >= .5}
        return s.mc[a]
    def dove(s, x):
        X = piene(x, 3)
        if not X: return []
        ins = None
        for a in X:
            f = set().union(*[s.FR[b] for b in s.simili(a)]) if s.simili(a) else set()
            ins = f if ins is None else ins & f
        return sorted(ins)
def stesso_in(x, f):   # il termine x (o un suo affine) compare nella frase f
    X = piene(x, 3); W = piene(f, 3)
    return bool(X) and all(any(affine(a, b) >= .5 for b in W) for a in X)
def sovrapp(U, stelo, i, via):   # quota delle parole piene della domanda (tolte quelle del termine) che la frase i ripete, anche fra lingue
    Q = [w for w in set(piene(stelo)) if not any(affine(w, v) >= .5 for v in via)]
    if not Q: return 0.0
    return sum(bool(U.simili(q) & U.PF[i]) for q in Q) / len(Q)
def forma_ok(c, x):
    a, b = len(c.split()), len(x.split()); return abs(a - b) <= 1 and .5 <= (len(x) + 1) / (len(c) + 1) <= 2 and bool(re.search(r'\d', x)) == bool(re.search(r'\d', c))

CC = {}
STRUTTURA = os.environ.get('LEVA1B_STRUTTURA') == '1'   # grassetti e titoli come candidati di classe 0 (spenti: vedi M2)
def candidati(U, chiave, stelo, soglia):
    k = (id(U), chiave, stelo, soglia)
    if k not in CC: CC[k] = _candidati(U, chiave, stelo, soglia)
    return CC[k]
def _candidati(U, chiave, stelo, soglia):
    """Candidati dalla struttura dell'unità, con il livello di classe (2 = stesso elenco, 1 = stesso genere, 0 = grassetto/titolo) e il filtro dei fratelli veri."""
    via = piene(chiave, 3); out = {}
    def metti(x, liv, perche):
        if stesso(x, chiave) or stesso_in(x, stelo) or not forma_ok(chiave, x): return
        k = ' '.join(sorted(piene(x, 3)))
        if not k: return
        if k not in out or out[k][1] < liv: out[k] = (x, liv, perche)
    for i, e in U.EL:
        if any(stesso(v, chiave) for v in e):
            for v in e: metti(v, 2, 'elenco')
    gk = {g for x, g in U.GEN if stesso(x, chiave)}
    for x, g in U.GEN:
        if g in gk: metti(x, 1, 'genere')
    if STRUTTURA:
        for x in U.GR + U.TIT: metti(x, 0, 'struttura')
    res = []
    for x, liv, perche in out.values():
        fr = max([sovrapp(U, stelo, i, via + piene(x, 3)) for i in U.dove(x)] or [0])
        res.append({'testo': x, 'classe': liv, 'da': perche, 'fratello': fr >= soglia, 'sovrapp': round(fr, 2)})
    return sorted(res, key=lambda c: (c['fratello'], -c['classe'], -c['sovrapp'] if c['classe'] else 0))

R = [json.loads(l) for l in open(D, encoding='utf-8')]
def a_termine(r): return r['opzioni'] and r['indicata'] is not None and len(r['opzioni']) >= 4 and not re.search(r'\d', r['opzioni'][r['indicata']]) and len(r['opzioni'][r['indicata']].split()) <= 4
M = [r for r in R if a_termine(r)]
UN = {}
def unita(r): return UN.setdefault(r['libro'] + '|' + r['argomento'], Unita(r['testo']))
VERI = re.compile(r'\b(ver[ie]|vera|anch\'?ess|difendibil|corrett[ie] anch|entramb|tre opzioni sono)', re.I)
def citate(r):   # distrattori nominati nella nota del giudice (come la leva 1a)
    nota = n(r['giudizio']['nota'] or ''); q = [n(x) for x in re.findall(r'«([^»]+)»', r['giudizio']['nota'] or '')]; out = set()
    for i, o in enumerate(r['opzioni']):
        if i == r['indicata']: continue
        on = n(o).strip(' .')
        if any(len(x) >= 3 and (x in on or on in x) for x in q) or (len(on) >= 6 and on in nota): out.add(i)
    return out

# ---- M1: il criterio «tieni il distrattore solo se è nel libro, della stessa classe e non fratello vero» sui distrattori giudicati
def stato(r, i, soglia):
    U = unita(r); d = r['opzioni'][i]; chiave = r['opzioni'][r['indicata']]
    nel = bool(U.dove(d)) or any(stesso(d, x) for x in U.GR + U.TIT)
    if not nel: return 'assente'
    c = [x for x in candidati(U, chiave, r['domanda'], soglia) if stesso(x['testo'], d)]
    if not c: return 'altra classe'
    return 'fratello' if c[0]['fratello'] else ('stessa classe' if c[0]['classe'] else 'stessa forma')
def etichette():
    for r in M:
        g = r['giudizio']
        if g['distrattori'] == 0:
            cat = citate(r)
            if not cat: continue
            for i in cat: yield r, i, ('vero' if VERI.search(g['nota'] or '') else 'cattivo')
        elif g['verdetto'] == 1:
            for i in range(len(r['opzioni'])):
                if i != r['indicata']: yield r, i, 'buono'
ET = list(etichette())
LIBRI = sorted({r['libro'] for r in M})
def scegli_soglia(libri):   # soglia dei fratelli scelta sugli altri libri: massimo (veri presi) − (buoni presi), a parità la più alta
    best = None
    for s in (.5, .6, .67, .75, .8, .9, 1.01):
        v = sum(stato(r, i, s) == 'fratello' for r, i, y in ET if r['libro'] in libri and y == 'vero')
        b = sum(stato(r, i, s) == 'fratello' for r, i, y in ET if r['libro'] in libri and y == 'buono')
        if best is None or v - b > best[0] or (v - b == best[0]): best = (v - b, s)
    return best[1]
SOGLIA = {L: scegli_soglia([x for x in LIBRI if x != L]) for L in LIBRI}
print('Domande a termine:', len(M), dict(collections.Counter((r['libro'], 'L' if r['braccio'] == 'L' else 'AI') for r in M)))
print('Soglia dei fratelli veri scelta sugli altri due libri:', SOGLIA)
tab = collections.defaultdict(collections.Counter)
for r, i, y in ET: tab[(r['lingua'], stato(r, i, SOGLIA[r['libro']]))][y] += 1
print('\n## M1 — distrattori giudicati, per esito del criterio (lascia fuori un libro)\n')
print('| Lingua del libro | Esito del criterio | Buoni | Cattivi | Veri anch\'essi | Quota non buoni |'); print('|---|---|---|---|---|---|')
for (l, s), c in sorted(tab.items()):
    t = sum(c.values()); print(f"| {l} | {s} | {c['buono']} | {c['cattivo']} | {c['vero']} | {100 * (c['cattivo'] + c['vero']) / t:.0f}% |")
def lr(lingua):
    tiene = lambda s: s in ('stessa classe', 'stessa forma')
    via_cat = sum(c['cattivo'] + c['vero'] for (l, s), c in tab.items() if l == lingua and not tiene(s)); tot_cat = sum(c['cattivo'] + c['vero'] for (l, s), c in tab.items() if l == lingua)
    via_b = sum(c['buono'] for (l, s), c in tab.items() if l == lingua and not tiene(s)); tot_b = sum(c['buono'] for (l, s), c in tab.items() if l == lingua)
    return via_cat, tot_cat, via_b, tot_b
for l in ('it', 'en'):
    a, b, c, d = lr(l)
    if b and d: print(f'\n{l}: il criterio toglie {a}/{b} distrattori bocciati ({100 * a / b:.0f}%) e {c}/{d} buoni ({100 * c / d:.0f}%): LR+ {(a / b) / max(c / d, 1e-9):.1f}')

# ---- M2 + M3: candidati per domanda
print('\n## M2 — copertura: domande a termine con candidati validi (stessa forma, nel libro, non fratelli veri)\n')
print('| Libro | Lingua | Domande | ≥ 2 candidati | ≥ 4 candidati | di cui con classe (elenco o genere) ≥ 2 | Candidati tolti come fratelli veri |'); print('|---|---|---|---|---|---|---|')
cop = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0]); VAR = []
for r in M:
    U = unita(r); ch = r['opzioni'][r['indicata']]; C = candidati(U, ch, r['domanda'], SOGLIA[r['libro']])
    ok = [c for c in C if not c['fratello']]; cl = [c for c in ok if c['classe']]
    t = cop[r['libro']]; t[0] += 1; t[1] += len(ok) >= 2; t[2] += len(ok) >= 4; t[3] += len(cl) >= 2; t[4] += sum(c['fratello'] for c in C); t[5] += len(C)
    r['_cand'] = ok
for L in LIBRI:
    t = cop[L]; lg = next(r['lingua'] for r in M if r['libro'] == L)
    print(f'| {L} | {lg} | {t[0]} | {t[1]} | {t[2]} | {t[3]} | {t[4]} su {t[5]} |')

# ---- varianti per i giudici: si sostituiscono i distrattori che il criterio non tiene, con i candidati migliori (classe prima); libri italiani:
# i candidati sono già nella lingua della domanda. Libri inglesi: il candidato è in inglese, serve la traduzione (leva 4): niente varianti.
for r in M:
    if r['lingua'] != 'it': continue
    ch = r['opzioni'][r['indicata']]; nuovi = list(r['opzioni']); usati = set(); cambi = []
    tieni = {i for i in range(len(nuovi)) if i != r['indicata'] and stato(r, i, SOGLIA[r['libro']]) in ('stessa classe', 'stessa forma')}
    pool = [c for c in r['_cand'] if not any(stesso(c['testo'], o) for o in r['opzioni'])]
    for i in range(len(nuovi)):
        if i == r['indicata'] or i in tieni or not pool: continue
        c = pool.pop(0); x = c['testo']
        x = x[0].upper() + x[1:] if ch[:1].isupper() else x[0].lower() + x[1:] if not x[:2].isupper() else x
        cambi.append({'da': nuovi[i], 'a': x, 'perche': c['da']}); nuovi[i] = x
    if cambi: VAR.append({'id': r['id'], 'serie': r['serie'], 'libro': r['libro'], 'braccio': r['braccio'], 'domanda': r['domanda'], 'opzioni': nuovi,
                          'indicata': r['indicata'], 'citazioni': r['citazioni'], 'argomento': r['argomento'], 'cambi': cambi,
                          'prima': {k: r['giudizio'][k] for k in ('verdetto', 'distrattori', 'nota')}})
with open(os.path.join(A, 'leva1b-varianti.jsonl'), 'w', encoding='utf-8') as w:
    for v in VAR: w.write(json.dumps(v, ensure_ascii=False) + '\n')
vc = collections.Counter((v['braccio'] == 'L', v['prima']['verdetto'], v['prima']['distrattori']) for v in VAR)
print(f'\nVarianti (libri italiani): {len(VAR)} domande con almeno un distrattore sostituito; (cantiere?, verdetto prima, distrattori prima): {dict(vc)}')

# ---- M4: il criterio usato come filtro (tieni solo i distrattori della stessa classe; sotto 3 opzioni la domanda è scartata), per braccio.
# Una bocciata il cui solo difetto è «distrattori» diventa buona se il filtro toglie tutti i distrattori citati dal giudice (ipotesi ottimista).
def wilson(k, m, z=1.96):
    p = k / m; d = 1 + z * z / m; c = (p + z * z / (2 * m)) / d; e = z * math.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / d; return 100 * p, 100 * (c - e), 100 * (c + e)
print('\n## M4 — il criterio come filtro (≥ 3 opzioni, altrimenti scartata)\n')
print('| Braccio | Precisione prima | Precisione dopo | Recuperate | Scartate (di cui buone) |'); print('|---|---|---|---|---|')
MS = {id(r) for r in M}
for arm in ('L', 'AI'):
    S = collections.Counter()
    for r in R:
        if (r['braccio'] == 'L') != (arm == 'L'): continue
        gg = r['giudizio']; ok = gg['verdetto'] == 1; S['tot'] += 1; S['prima'] += ok
        if id(r) not in MS: S['dopo'] += ok; continue
        tieni = [i for i in range(len(r['opzioni'])) if i != r['indicata'] and stato(r, i, SOGLIA[r['libro']]) in ('stessa classe', 'stessa forma')]
        via = {i for i in range(len(r['opzioni'])) if i != r['indicata']} - set(tieni)
        if len(tieni) < 2: S['scartate'] += 1; S['buone_scartate'] += ok; continue
        fall = [c for c in ('corretta', 'univoca', 'citazione', 'autonoma', 'distrattori', 'italiano') if gg.get(c) == 0]; cat = citate(r)
        if ok: S['dopo'] += 1
        elif fall == ['distrattori'] and cat and cat <= via: S['dopo'] += 1; S['recuperate'] += 1
    td = S['tot'] - S['scartate']
    print(f"| {arm} | {S['prima']}/{S['tot']} = %.0f%% [%.0f–%.0f] | {S['dopo']}/{td} = %.0f%% [%.0f–%.0f] | {S['recuperate']} | {S['scartate']} ({S['buone_scartate']}) |"
          % (wilson(S['prima'], S['tot']) + wilson(S['dopo'], td)))
