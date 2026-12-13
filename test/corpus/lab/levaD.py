"""Leva D del laboratorio a 0 token (13/12/2026): difetti di scrittura «pragmatici» che FiltroQuiz non controlla (scheda
docs/scouting/2026-12-13-semantica-formale-pragmatica.md, opzione D; decisione dell'utente, voce 67: la convergenza entra come regola di forma senza giudice;
voce 68, scelta A: 1c + D si valutano insieme contro la soglia della 1c).

  D1 convergenza: la corretta è l'opzione «centrale», quella che condivide più parole piene con le altre (gli studenti la scelgono per forma).
     Misura: quota di domande con un'opzione centrale unica in cui è la corretta, contro l'attesa a caso (1/numero di opzioni).
     Riparazione (⭐ scarto minimo, 3–4 opzioni ammesse, voce 66): si toglie il distrattore che rende la corretta centrale, se ne restano ≥ 3 e la
     corretta non diventa la più lunga; fra più scelte, quella che lascia la corretta più lontana dal centro.
  D2 accordo domanda–opzione e D3 ripetizione della parola della domanda nella sola corretta: misurate (sotto), senza riparazione a 0 token.
Pacchetto (scelta A): FiltroQuiz di oggi (B1) → 1c → D1, poi precisione stimata come in leva1c.py (recupero ottimista, etichette dei giudici ciechi).
Parole piene = parole di ≥ 3 lettere tolte le parole funzione IT/EN, ridotte alle prime 6 lettere (morfologia leggera, ⭐ universalità).
Uso: python3 test/corpus/lab/levaD.py (< 5 s); LEVAD_SEMPRE=1 ripara ogni domanda convergente invece che a quota.
Esito 13/12:
  D1 convergenza: la corretta è il centro unico in 43 domande su 117 (37%) contro 23,4 attese a caso (z ≈ 4,5). Riparando sempre si scende a 10 contro
     21,6: il segnale si capovolge («evita il centro»). A quota per lotto: 28 contro 22,5 (z ≈ 1,3), 17 domande toccate (11 buone), 1 bocciata recuperata.
  D2 accordo: margine 0 (i 2 casi sono del cantiere p3, già coperti dal filtro di numero del 12/12). D3 ripetizione: LR+ 2,3, 6 buone su 15: non si ripara a 0 token.
  Pacchetto B1 → 1c → D1: cantiere +1,0 punti, AI +1,3 sopra FiltroQuiz di oggi: sotto la soglia di +2 (scelta A dell'utente). Scarto invariato."""
import re, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leva1c import n2, da_togliere, leva1c, lunga, citate, wilson, MC, ordina, CRIT
FUNZ = set(('il lo la i gli le un uno una di a da in con su per tra fra e ed o od ma che non si sono del dello della dei degli delle al allo alla ai agli alle '
            'nel nello nella nei negli nelle dal dalla dai dalle sul sulla sui sulle come anche piu meno suo sua suoi sue loro questo questa quello quella '
            'the a an of to in on at by for with from and or is are be been as that this these those it its their into than').split())
def piene(s): return frozenset(w[:6] for w in re.findall(r'[a-z0-9]+', n2(s)) if len(w) > 2 and w not in FUNZ)
def centralita(v):
    S = [piene(x) for x in v]
    return [sum(len(S[i] & S[j]) / max(1, len(S[i] | S[j])) for j in range(len(v)) if j != i) for i in range(len(v))]
def centro(v):   # indice dell'opzione centrale unica, o None
    c = centralita(v); m = max(c)   # pari entro 1e-9, come in 07-filtroquiz.ts (JavaScript non compensa le somme)
    return c.index(m) if m > 1e-9 and sum(m - x < 1e-9 for x in c) == 1 else None
def convergenza(v):
    """v[0] = corretta. Indice del distrattore da togliere perché la corretta non sia più il centro unico, o 0."""
    if len(v) < 4 or centro(v) != 0: return 0
    best = None
    for i in range(1, len(v)):
        w = [x for j, x in enumerate(v) if j != i]
        if centro(w) == 0 or (lunga(w) and not lunga(v)): continue
        c = centralita(w); dist = c[0] - max(c[1:])
        if best is None or dist < best[0]: best = (dist, i)
    return best[1] if best else 0

def passi(r, d1=True):
    """Opzioni tolte (indici nell'ordine «corretta prima») da B1, 1c e D1, in quest'ordine."""
    v, idx = ordina(r); via = []
    t = da_togliere(r['domanda'], v); via += [('B1', t)] if t else []
    resta = [j for j in range(len(v)) if j not in {i for _, i in via}]
    t2 = leva1c(r['domanda'], [v[j] for j in resta]); via += [('1c', resta[i]) for i in t2]
    pari = {resta[j] for _, j in t2.values() if j is not None}
    resta = [j for j in range(len(v)) if j not in {i for _, i in via}]
    t3 = convergenza([v[j] for j in resta]) if d1 else 0; via += [('D1', resta[t3])] if t3 else []
    return v, idx, via, pari

def margine(r):   # quanto la corretta è più centrale della seconda opzione, dopo B1 e 1c (None se non è il centro unico)
    v, idx, via, pari = passi(r, False); w = [x for j, x in enumerate(v) if j not in {i for _, i in via}]
    if centro(w) != 0: return None
    c = centralita(w); return c[0] - max(c[1:])
def quota(gruppo):
    """Come la quota di correttaLunga (LUNGA.quota): in un lotto si riparano le domande con la corretta al centro, dalla più marcata, solo finché
    ne restano più di quante ne darebbe il caso (Σ 1/numero di opzioni sulle domande con un centro unico). Così la forma non dice né «scegli il centro»
    né «evita il centro». Restituisce gli id ammessi alla riparazione."""
    att = 0; cand = []
    for pos, r in enumerate(gruppo):
        v, idx, via, pari = passi(r, False); w = [x for j, x in enumerate(v) if j not in {i for _, i in via}]
        att += (centro(w) is not None) / len(w); m = margine(r)
        if m is not None: cand.append((-round(m, 9), pos, r['id'] + r['serie']))   # a pari margine conta l'ordine nel lotto, come convergenti()
    cand.sort(); return {k for _, _, k in cand[:max(0, len(cand) - round(att))]}
AMMESSE = set()
def main():
    arm = lambda r: 'L' if r['braccio'] == 'L' else 'AI'
    lotti = collections.defaultdict(list)
    for r in MC: lotti[(r['libro'], arm(r))].append(r)
    sempre = os.environ.get('LEVAD_SEMPRE') == '1'
    AMMESSE.update(r['id'] + r['serie'] for r in MC) if sempre else [AMMESSE.update(quota(g)) for g in lotti.values()]
    print('Riparazione D1:', 'sempre' if sempre else 'a quota per lotto (libro × braccio)', '\n')
    # ---- D1: convergenza prima e dopo
    print('## D1 — convergenza: la corretta è l\'opzione centrale unica\n')
    print('| Libro | Braccio | Domande | Con centro unico | Centro = corretta (prima) | Attesa a caso | Dopo B1 + 1c + D1 | Attesa a caso dopo | Toccate da D1 (di cui buone) |')
    print('|---|---|---|---|---|---|---|---|---|')
    G = collections.defaultdict(collections.Counter)
    for r in MC:
        v, idx, via, pari = passi(r, r['id'] + r['serie'] in AMMESSE); w = [x for j, x in enumerate(v) if j not in {i for _, i in via}]
        g = G[(r['libro'], arm(r))]; c0, c1 = centro(v), centro(w)
        g['n'] += 1; g['unico'] += c0 is not None; g['chiave'] += c0 == 0; g['atteso'] += (c0 is not None) / len(v)
        g['chiave_dopo'] += c1 == 0; g['atteso_dopo'] += (c1 is not None) / len(w)
        d = any(p == 'D1' for p, _ in via); g['toccate'] += d; g['buone_toccate'] += d and r['giudizio']['verdetto'] == 1
    T = collections.Counter()
    for (L, a), g in sorted(G.items()):
        T.update(g)
        print(f"| {L} | {a} | {g['n']} | {g['unico']} | {g['chiave']} | {g['atteso']:.1f} | {g['chiave_dopo']} | {g['atteso_dopo']:.1f} | {g['toccate']} ({g['buone_toccate']}) |")
    print(f"| **tutti** | | {T['n']} | {T['unico']} | {T['chiave']} ({100 * T['chiave'] / T['unico']:.0f}% dei centri unici) | {T['atteso']:.1f} | {T['chiave_dopo']} | {T['atteso_dopo']:.1f} | {T['toccate']} ({T['buone_toccate']}) |")

    # ---- D2 accordo e D3 ripetizione: solo misura
    rip = collections.Counter(); cit = 0
    for r in MC:
        q = piene(r['domanda']); h = [bool(q & piene(x)) for x in r['opzioni']]; k = r['indicata']
        if h[k] and sum(h) == 1:
            ok = r['giudizio']['verdetto'] == 1; rip['buone' if ok else 'bocciate'] += 1
            cit += not ok and bool(re.search(r'(?:gia|suggerit|copiat|scritt)\w* (?:nella|nello|dalla|nell|dallo)? ?(?:domanda|stem|enunciato)|domanda stessa', n2(r['giudizio']['nota'] or '')))
    tb = sum(r['giudizio']['verdetto'] == 1 for r in MC); tc = len(MC) - tb
    print(f"\n## D3 — parola della domanda ripetuta nella sola corretta\n\n{rip['bocciate']} bocciate (la nota del giudice lo dice in {cit}) e {rip['buone']} buone; "
          f"LR+ {(rip['bocciate'] / tc) / max(rip['buone'] / tb, 1e-9):.1f}. Non si ripara a 0 token (va riscritta la domanda): resta al revisore AI e al prompt.")
    print('D2 — accordo domanda–opzione: 4 domande finiscono con un articolo; i casi della scheda («un alcol zuccherino» → «Sali») sono 2 del cantiere di '
          'farmacologia del giro p3, e il cantiere toglie già i distrattori di numero diverso (12/12). Margine: 0.')

    # ---- pacchetto 1c + D1: precisione stimata sulle pronte
    print('\n## Pacchetto (scelta A): precisione stimata sulle pronte, recupero ottimista\n')
    print('| Braccio | Dati | B1 (FiltroQuiz di oggi) | B1 + 1c | B1 + 1c + D1 | Pacchetto sopra B1 | Buone toccate dal pacchetto |'); print('|---|---|---|---|---|---|---|')
    for a in ('L', 'AI'):
        c = collections.Counter()
        for r in MC:
            if arm(r) != a or r['stato'] != 'pronta': continue
            v, idx, via, pari = passi(r, r['id'] + r['serie'] in AMMESSE); g = r['giudizio']; ok = g['verdetto'] == 1
            cat = {idx.index(i) for i in citate(r)}; fall = [x for x in CRIT if g.get(x) == 0]; c['n'] += 1; c['dati'] += ok
            for liv, quali in (('B1', ('B1',)), ('1c', ('B1', '1c')), ('D', ('B1', '1c', 'D1'))):
                B = {i for p, i in via if p in quali} | (pari if '1c' in quali else set())
                c[liv] += ok or bool(fall == ['distrattori'] and cat and cat <= B)
            c['tocc'] += ok and any(p in ('1c', 'D1') for p, _ in via)
        p = {k: wilson(c[k], c['n']) for k in ('dati', 'B1', '1c', 'D')}
        print(f"| {a} | {p['dati'][0]:.1f}% | {p['B1'][0]:.1f}% | {p['1c'][0]:.1f}% | {p['D'][0]:.1f}% [{p['D'][1]:.0f}–{p['D'][2]:.0f}] | +{p['D'][0] - p['B1'][0]:.1f} punti | {c['tocc']} su {c['dati']} |")

if __name__ == '__main__': main()
