"""Leva 1c del laboratorio a 0 token (13/12/2026): distrattori numerici con il modello d'errore + scale semantiche (decisione dell'utente, voce 67).
Schede: docs/scouting/2026-12-13-laboratorio-0token.md (1c) e 2026-12-13-semantica-formale-pragmatica.md (opzione C, scale fuse nella 1c).

Base onesta: i dati giudicati sono di prima del 13/12; FiltroQuiz.daTogliere (07-filtroquiz.ts:140-148: estremo nullo e doppione in altro ordine) è già
nell'app. Qui lo si replica (B1) e la 1c conta solo ciò che aggiunge sopra (B2). Etichette = note dei giudici Opus ciechi, come le leve 1a e 1b.

Regole universali (⭐ universalità: lingua IT/EN e forma della risposta; nessuna parola di una materia o di una fonte):
  scala  = ogni opzione si riduce alla sua posizione su una scala: direzione (aumenta/diminuisce/invariato, increase/decrease/unchanged),
           multipli (doppio/metà/terzo/quarto, double/half/third/quarter), proporzionalità (diretta/inversa), con gli avverbi di grado tolti
           («lievemente», «linearmente», «slightly»); due opzioni con la stessa forma ridotta sono un doppione → si toglie il distrattore;
  formula = «X = k·Y» e «Y = X/k» sono la stessa relazione (rapporto X/Y uguale) → doppione;
  relazione fuori scala = la corretta confronta due simboli («n1 > n2») e ≥ 2 distrattori pure: un distrattore che confronta altro («n2 = 0») esce;
  modello d'errore numerico (M5): classi ×10, ÷10, ×2, ÷2, inverso, unità diversa, misurate sui distrattori giudicati (solo misura: vedi esito).
Tetto: al massimo 2 distrattori tolti, mai sotto 3 opzioni (decisione 1 dell'utente, voce 66), mai se la corretta diventa la più lunga (come daTogliere).
Recupero (ottimista, come la leva 1b): bocciata il cui solo difetto è «distrattori» e i cui distrattori citati dal giudice escono tutti.
Nessun parametro tarato sui dati: lasciare fuori un libro equivale a leggere le righe per libro, riportate sotto.
Uso: python3 test/corpus/lab/leva1c.py (< 5 s).
Esito 13/12 (soglie fissate prima: +≥ 2 punti di precisione o −≥ 2 di scarto, ≤ 1 buona bocciata in più): NON entra da sola, nessun giudice speso.
  Sopra FiltroQuiz di oggi: AI 69,8% → 71,1% (+1,3 punti, +4 domande: 1 chimica-it, 3 fisica), cantiere +0,0; buone toccate 0 su 445; scarto invariato
  (le regole tolgono distrattori, non scartano). Tetto delle sole domande a chiave numerica: 5 su 103 bocciate per i soli distrattori.
  M5: ×10/÷10 nel cantiere 9 cattivi e 7 buoni (già tolti il 12/12, 3b6a725), ×2/÷2 2 e 14; nell'AI nessuna classe del modello d'errore è citata
  come cattiva. Il modello d'errore come generatore non ha dove migliorare sul banco: i difetti dei numerici sono doppioni, valori fuori scala, unità
  equivalenti (N/m² = Pa) e opzioni non numeriche."""
import json, re, os, math, collections, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, '..', '..', 'artifacts', 'lab', 'giudicate.jsonl')
R = [json.loads(l) for l in open(D, encoding='utf-8')]
def n2(s):   # come CreaQuiz.interni.n2 (07-creaquiz.ts:42)
    s = ''.join(c for c in unicodedata.normalize('NFD', str(s or '').lower()) if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[«»"“”‘’\']', '', s)).strip()

# ---- B1: FiltroQuiz.daTogliere di oggi, replicato (o[0] = corretta)
NULLO = re.compile(r'\b(?:azzer\w*|(?:pari|ugual[ei]|scend\w*) a(?:llo)? zero|esattamente zero|annull\w* (?:complet|total|del tutto|istantan|qualsiasi|ogni)\w*|(?:complet|total)\w* annullamento|istantaneamente|(?<!tende )allinfinito|(?:becomes?|(?:drop|fall)s? to|exactly) zero|instant(?:ly|aneously)|infinitely|vanish\w* completely|completely cancel\w*)\b')
NEG = re.compile(r'\b(?:non|tranne|eccetto|falsa|errata|sbagliata|not|except|false|incorrect)\b')
def lunga(o):
    c, alt = len(o[0]), sorted(len(x) for x in o[1:]); med = alt[1] if len(alt) > 1 else 1
    if c <= max(alt): return 0
    return 2 if c / max(1, med) >= 1.65 and c - med >= 22 else 1
def ok_via(v, k): return k > 0 and (not lunga([x for j, x in enumerate(v) if j != k]) or lunga(v) > 0)
def da_togliere(q, v):
    if len(v) != 5: return 0
    o = [n2(x) for x in v]; q = n2(q); z = [k for k, x in enumerate(o) if k and NULLO.search(x)]
    if z and len(z) < 3 and not NEG.search(q) and not NULLO.search(q + ' ' + o[0]): return z[0] if ok_via(v, z[0]) else 0
    c = []
    for x in o:
        y = [p for p in re.split(r'\s*(?:[,;:]|\b(?:e|ed|ma|mentre|pero|and|but|while|whereas)\b)\s*', re.sub(r'[.!?]+$', '', x)) if p]
        c.append('|'.join(sorted(y)) if len(y) > 1 else '')
    k = next((i for i, x in enumerate(c) if x and c.index(x) < i), -1)
    return k if k > 0 and ok_via(v, k) else 0

# ---- B2: scale semantiche (lingua IT/EN)
SCALA = [   # (forma ridotta, espressione): l'ordine conta, i multipli prima della direzione
    ('«/2»', r'(?:si )?dimezz\w*|(?:diventa|si riduce a|scende a|cala a|ridott\w* a|pari a|e) (?:la |alla )?meta|(?:diminuisce|cala|si riduce) di (?:meta|due volte)|(?:is |gets )?halved|halves|(?:becomes |drops to |falls to )?(?:one )?half'),
    ('«x2»', r'raddopp\w*|(?:diventa |e )?(?:il )?doppio|(?:aumenta|cresce) di due volte|doubles?d?|twice'),
    ('«/3»', r'(?:diventa |si riduce a |e )?un terzo|(?:becomes |drops to )?(?:one|a) third'),
    ('«x3»', r'triplic\w*|tripl\w*'),
    ('«/4»', r'(?:diventa |si riduce a |e )?un quarto|(?:becomes |drops to )?(?:one|a) (?:quarter|fourth)'),
    ('«x4»', r'quadrupl\w*'),
    ('«dir»', r'direttamente proporzional\w*|directly proportional'),
    ('«inv»', r'inversamente proporzional\w*|inversely proportional'),
    ('«=»', r'(?:rimane|resta|si mantiene) (?:invariat\w*|costante|uguale|lo stesso|la stessa)|invariat\w*|non (?:cambia|varia)|(?:remains?|stays?) (?:the same|constant|unchanged)|unchanged|does not change|is constant'),
    ('«+»', r'aument\w*|cresc\w*|(?:si )?innalz\w*|sal(?:e|gono)|increas\w*|rises?|grows?|goes up'),
    ('«-»', r'diminu\w*|(?:si )?riduc\w*|cal(?:a|ano)|scend\w*|decreas\w*|declines?|drops?|falls?|goes down|reduc\w*'),
]
GRADO = r'\b(?:lievemente|leggermente|di poco|notevolmente|sensibilmente|nettamente|fortemente|molto|poco|linearmente|proporzionalmente|in modo (?:lineare|proporzionale)|costantemente|slightly|significantly|greatly|sharply|considerably|linearly|proportionally|steadily|a little|much|(?:si|it|the|il|lo|la|l)\b)'
def ridotta(x):
    x = n2(x).strip(' .;:'); t = 0
    for tok, p in SCALA:
        x, k = re.subn(r'\b(?:' + p + r')\b', ' ' + tok + ' ', x); t += k
    if not t: return None
    x = re.sub(GRADO, ' ', x)
    return ' '.join(x.split())
FORM = re.compile(r'^\s*([a-z][a-z0-9]?)\s*=\s*(?:(\d+(?:[.,]\d+)?)\s*[*·]?\s*([a-z][a-z0-9]?)|([a-z][a-z0-9]?)\s*/\s*(\d+(?:[.,]\d+)?))\s*$', re.I)
def formula(x):   # «R = 2f» → ('f','r', 0.5): rapporto fra i due simboli in ordine alfabetico
    m = FORM.match(x)
    if not m: return None
    a = m.group(1).lower()
    b, k = (m.group(3).lower(), float(m.group(2).replace(',', '.'))) if m.group(3) else (m.group(4).lower(), 1 / float(m.group(5).replace(',', '.')))
    if a == b or not k: return None
    return (a, b, round(k, 6)) if a < b else (b, a, round(1 / k, 6))   # a = k·b
REL = re.compile(r'^\s*([a-z]\w{0,3})\s*(>=|<=|>|<|=|≥|≤|≠)\s*([a-z0-9]\w{0,3})\s*$', re.I)
def relazione(x): m = REL.match(x); return (frozenset((m.group(1).lower(), m.group(3).lower())), m.group(1).isalpha() or True) if m else None
def leva1c(q, v):
    """Distrattori (indici in v, v[0] = corretta) da togliere secondo la 1c: {i: (motivo, indice del doppione o None)}; al massimo 2, mai sotto 3 opzioni."""
    via = {}
    rid = [ridotta(x) for x in v]; fo = [formula(x) for x in v]
    for i in range(1, len(v)):
        for j in range(0, i):
            if j in via: continue
            if rid[i] and rid[i] == rid[j]: via[i] = ('scala: doppione di ' + ('corretta' if j == 0 else str(j)), j); break
            if fo[i] and fo[i] == fo[j]: via[i] = ('formula equivalente a ' + ('corretta' if j == 0 else str(j)), j); break
    rk = REL.match(v[0])
    if rk and not re.match(r'^\d', rk.group(1)) and not re.match(r'^\d', rk.group(3)):
        coppia = {rk.group(1).lower(), rk.group(3).lower()}
        rel = {i: REL.match(x) for i, x in enumerate(v) if i}
        stessi = [i for i, m in rel.items() if m and {m.group(1).lower(), m.group(3).lower()} == coppia]
        if len(stessi) >= 2:
            for i, m in rel.items():
                if m and i not in stessi: via.setdefault(i, ('relazione fuori scala', None))
    out = {}
    for i, perche in sorted(via.items()):
        resto = [x for j, x in enumerate(v) if j not in out and j != i]
        if len(out) >= 2 or len(resto) < 3: break
        if lunga(resto) and not lunga(v): continue
        out[i] = perche
    return out

# ---- prova d'universalità (esempi di più materie, IT ed EN; nessuno preso dal banco)
for x, y in (('Il prezzo si dimezza', 'Il prezzo diventa la metà'), ('The price is halved', 'The price drops to half'),          # economia
             ('La popolazione aumenta', 'La popolazione cresce lievemente'), ('Blood pressure increases', 'Blood pressure rises slightly'),  # biologia, medicina
             ('Il ritmo rimane invariato', 'Il ritmo non cambia'), ('Demand remains constant', 'Demand is constant')):           # musica, economia
    assert ridotta(x) == ridotta(y), (x, y, ridotta(x), ridotta(y))
for x, y in (('Il prezzo si dimezza', 'Il prezzo raddoppia'), ('Blood pressure increases', 'Blood pressure decreases'),
             ('È direttamente proporzionale', 'È inversamente proporzionale'), ('La domanda aumenta', 'L\'offerta aumenta')):
    assert ridotta(x) != ridotta(y), (x, y)
assert formula('v = 2t') == formula('t = v / 2') and formula('R = 2f') != formula('f = 2R')
assert leva1c('', ['p > q', 'p < q', 'p = q', 'q = 0', 'p = 0']) == {3: ('relazione fuori scala', None), 4: ('relazione fuori scala', None)}

# ---- etichette e misura
def citate(r):   # come leva1a.py
    nota = n2(r['giudizio']['nota'] or ''); q = [n2(x) for x in re.findall(r'«([^»]+)»', r['giudizio']['nota'] or '')]; out = set()
    for i, o in enumerate(r['opzioni']):
        if i == r['indicata']: continue
        on = n2(o)
        if any(len(x) >= 4 and (x in on or on in x) for x in q) or (len(on) >= 8 and on in nota): out.add(i)
        if i < 5 and re.search(r'\b(opzion[ei]|distrattor[ei])\s+(\w\s*(,|e)\s*)*' + 'abcde'[i] + r'\b', nota): out.add(i)
        if re.search(r'[=<>]', on) and len(on) >= 4 and on in nota: out.add(i)   # 1c: relazioni brevi citate senza «» («n2 = 0»)
        if re.search(r'\d', on) and len(on) >= 3 and re.search(r'(?<![\w,.])' + re.escape(on) + r'(?![\w])', nota): out.add(i)   # 1c: valori citati senza «» («1200 °C»)
    return out
CRIT = ('corretta', 'univoca', 'citazione', 'autonoma', 'distrattori', 'italiano')
def wilson(k, m, z=1.96):
    if not m: return 0, 0, 0
    p = k / m; d = 1 + z * z / m; c = (p + z * z / (2 * m)) / d; e = z * math.sqrt(p * (1 - p) / m + z * z / (4 * m * m)) / d; return 100 * p, 100 * (c - e), 100 * (c + e)
MC = [r for r in R if r['opzioni'] and r['indicata'] is not None and len(r['opzioni']) >= 4]
def ordina(r): v = list(r['opzioni']); k = r['indicata']; idx = [k] + [i for i in range(len(v)) if i != k]; return [v[i] for i in idx], idx
def main():
    global S
    S = {}; TOCCHI = []
    for r in MC:
        v, idx = ordina(r); g = r['giudizio']; ok = g['verdetto'] == 1
        t1 = da_togliere(r['domanda'], v); b1 = {t1} if t1 else set()
        v1 = [x for j, x in enumerate(v) if j not in b1]; m1 = [j for j in range(len(v)) if j not in b1]
        t2 = leva1c(r['domanda'], v1); b2 = b1 | {m1[i] for i in t2}
        # di una coppia di doppioni il giudice cita spesso entrambi: togliere l'uno risolve anche l'altro
        pari = {m1[j] for _, j in t2.values() if j is not None}
        cat = {idx.index(i) for i in citate(r)}; fall = [c for c in CRIT if g.get(c) == 0]
        S[r['id'] + r['serie']] = (r, ok, fall, cat, b1, b2, pari)
        if t2: TOCCHI.append((r, ok, fall, cat, {m1[i]: p for i, (p, _) in t2.items()}, v))
    print('Domande a scelta multipla con ≥ 4 opzioni:', len(MC))
    print('\n## Domande toccate dalla 1c (oltre a FiltroQuiz di oggi)\n')
    print('| Libro | Braccio | Verdetto | Difetti | Tolto (motivo) | Citato dal giudice? |'); print('|---|---|---|---|---|---|')
    for r, ok, fall, cat, t, v in TOCCHI:
        print(f"| {r['libro']} | {'L' if r['braccio'] == 'L' else 'AI'} | {'buona' if ok else 'bocciata'} | {', '.join(fall) or '—'} | "
              + '; '.join(f'«{v[i][:50]}» ({p})' for i, p in t.items()) + f" | {'sì' if set(t) <= cat and cat else ('in parte' if set(t) & cat else 'no')} |")

    def misura(filtro, chiave):
        out = collections.defaultdict(collections.Counter)
        for r, ok, fall, cat, b1, b2, pari in S.values():
            if not filtro(r): continue
            B = b1 if chiave == 'B1' else b2 | pari; c = out[('L' if r['braccio'] == 'L' else 'AI')]
            c['tot'] += 1; c['prima'] += ok
            rec = bool(not ok and fall == ['distrattori'] and cat and cat <= B)
            c['dopo'] += ok or rec; c['rec'] += rec; c['buone_toccate'] += ok and bool(B)
        return out
    print('\n## Precisione stimata sulle pronte (recupero ottimista), per braccio\n')
    print('| Braccio | Dati giudicati | + FiltroQuiz di oggi (B1) | + 1c (B2) | 1c sopra B1 | Buone toccate dalla 1c |'); print('|---|---|---|---|---|---|')
    pr = lambda r: r['stato'] == 'pronta'
    a, b = misura(pr, 'B1'), misura(pr, 'B2')
    for arm in ('L', 'AI'):
        x, y = a[arm], b[arm]; p0, p1, p2 = (wilson(z, x['tot']) for z in (x['prima'], x['dopo'], y['dopo']))
        print(f"| {arm} | {x['prima']}/{x['tot']} = {p0[0]:.1f}% | {x['dopo']} = {p1[0]:.1f}% (+{x['rec']}) | {y['dopo']} = {p2[0]:.1f}% [{p2[1]:.0f}–{p2[2]:.0f}] (+{y['rec']}) | "
              f"+{p2[0] - p1[0]:.1f} punti | {y['buone_toccate'] - x['buone_toccate']} |")
    print('\n## Per libro e lingua (pronte + sospese; la 1c non ha parametri: è già «lascia fuori un libro»)\n')
    print('| Libro | Lingua | Domande | Recuperate da B1 | in più dalla 1c | Buone toccate dalla 1c |'); print('|---|---|---|---|---|---|')
    for L in sorted({r['libro'] for r in MC}):
        x, y = misura(lambda r: r['libro'] == L, 'B1'), misura(lambda r: r['libro'] == L, 'B2')
        tot = sum(c['tot'] for c in x.values()); r1 = sum(c['rec'] for c in x.values()); r2 = sum(c['rec'] for c in y.values())
        bt = sum(c['buone_toccate'] for c in y.values()) - sum(c['buone_toccate'] for c in x.values())
        print(f"| {L} | {next(r['lingua'] for r in MC if r['libro'] == L)} | {tot} | {r1} | {r2 - r1} | {bt} |")

    # ---- M5: il modello d'errore numerico sui distrattori giudicati (chiave = numero + unità)
    NUM = re.compile(r'^\s*([-−]?\d+(?:[.,]\d+)?)\s*(.*?)\s*$')
    def val(s):
        m = NUM.match(s.replace(' ', ' '))
        if not m: return None
        try: return float(m.group(1).replace(',', '.').replace('−', '-')), m.group(2).strip().lower()
        except ValueError: return None
    def classe(k, d):
        if not d: return 'non numerico'
        (a, u), (b, w) = k, d
        if u != w: return 'unità diversa'
        if not a or not b: return 'zero'
        for nome, x in (('×10 o ÷10', 10), ('×10 o ÷10', .1), ('×100 o più', 100), ('×100 o più', .01), ('×100 o più', 1000), ('×100 o più', .001),
                        ('×2 o ÷2', 2), ('×2 o ÷2', .5), ('×3–×5 o ÷3–÷5', 3), ('×3–×5 o ÷3–÷5', 1 / 3), ('×3–×5 o ÷3–÷5', 4), ('×3–×5 o ÷3–÷5', .25), ('×3–×5 o ÷3–÷5', 5), ('×3–×5 o ÷3–÷5', .2)):
            if abs(b / a / x - 1) < .02: return nome
        if abs(a * b - 1) < .02: return 'inverso'
        return 'altro valore'
    T = collections.defaultdict(collections.Counter); nk = 0
    for r in MC:
        k = val(r['opzioni'][r['indicata']])
        if not k: continue
        nk += 1; g = r['giudizio']; cat = citate(r)
        for i, o in enumerate(r['opzioni']):
            if i == r['indicata']: continue
            y = 'buono' if g['verdetto'] == 1 else ('cattivo' if g['distrattori'] == 0 and i in cat else None)
            if y: T[('L' if r['braccio'] == 'L' else 'AI', classe(k, val(o)))][y] += 1
    print(f'\n## M5 — modello d\'errore numerico: classi dei distrattori giudicati ({nk} domande con chiave «numero + unità»)\n')
    print('| Braccio | Classe rispetto alla chiave | Buoni | Cattivi (citati dal giudice) |'); print('|---|---|---|---|')
    for (arm, cl), c in sorted(T.items()): print(f"| {arm} | {cl} | {c['buono']} | {c['cattivo']} |")
    num_dist = [s for s in S.values() if re.search(r'\d', s[0]['opzioni'][s[0]['indicata']]) and s[2] == ['distrattori']]
    print(f'\nDomande a chiave numerica bocciate per i soli distrattori: {len(num_dist)} su {sum(1 for r in MC if re.search(r"[0-9]", r["opzioni"][r["indicata"]]))}:',
          '; '.join(f"{s[0]['libro']}/{'L' if s[0]['braccio'] == 'L' else 'AI'} «{s[0]['opzioni'][min(s[3]) if s[3] else 0][:30]}»" for s in num_dist))

if __name__ == '__main__': main()
