"""Misura U-082 intervento 2 (13/12/2026): prima (senza livello) contro dopo (--livello 4), dai giudizi Opus ciechi e dai registri dei giri.
Regola di decisione fissata PRIMA dei dati (messaggio all'utente del 13/12): la riga di CodaQuizRunner.indicazioni resta solo se
  (1) applicazione (Bloom del giudice) fra le pronte: dopo − prima ≥ +10 punti e limite inferiore dell'IC95% della differenza > 0;
  (2) scarto: dopo − prima ≤ +5 punti;  (3) precisione fra le pronte: dopo − prima ≥ −10 punti (stima puntuale).
IC95%: Wilson per le proporzioni, Newcombe (metodo 10, ibrido Wilson) per le differenze.
Uso: python3 test/corpus/giudici_u082/calcola.py libro=prima.json,dopo.json [libro=…]"""
import json, glob, math, os, sys, collections
QUI = os.path.dirname(os.path.abspath(__file__)) + '/'; A = QUI + '../../artifacts/'
chiave = json.load(open(QUI + 'chiave.json')); op = {}
for f in sorted(glob.glob(QUI + 'esito-opus-*.jsonl')):
    for r in open(f, encoding='utf-8'):
        if r.strip(): x = json.loads(r); op[x['id']] = x
def wilson(k, n, z=1.96):
    if not n: return (0.0, 0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, c - m, c + m)
def newcombe(k1, n1, k2, n2):   # differenza p2 − p1
    p1, l1, u1 = wilson(k1, n1); p2, l2, u2 = wilson(k2, n2); d = p2 - p1
    return (d, d - math.sqrt((p2 - l2) ** 2 + (u1 - p1) ** 2), d + math.sqrt((u2 - p2) ** 2 + (p1 - l1) ** 2))
pc = lambda t: '%.0f%% [%.0f–%.0f]' % tuple(100 * x for x in t)
dp = lambda t: '%+.0f [%+.0f; %+.0f]' % tuple(100 * x for x in t)
print('giudicate %d/%d' % (len([k for k in chiave if k in op]), len(chiave)))
buona = lambda k: bool(op[k].get('verdetto')); bloc = lambda k: not buona(k) and op[k].get('gravita') == 'bloccante'
appl = lambda k: op[k].get('livello') == 'applicazione'
giri = {}
for g in sys.argv[1:]:
    libro, fs = g.split('=', 1)
    for br, f in zip(('prima', 'dopo'), fs.split(',')): giri[(libro, br)] = json.load(open(A + f))
libri = sorted({l for l, _ in giri}) + ['TOTALE']
def sel(libro, br, tipo): return [k for k in chiave if k in op and chiave[k]['tipo'] == tipo and chiave[k]['braccio'] == br and (libro == 'TOTALE' or chiave[k]['libro'] == libro)]
def scarto(libro, br):
    ds = [d for (l, b), d in giri.items() if b == br and (libro == 'TOTALE' or l == libro)]
    c = sum(d.get('candidate') or 0 for d in ds); p = sum(d.get('pronte') or 0 for d in ds); return c - p, c
print('\n| Libro | Braccio | Pronte giudicate | Precisione | Bloccanti | Applicazione (giudice) | Comprensione | Scarto | Sospese buone | Token/pronta | Minuti |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
R = {}
for libro in libri:
    for br in ('prima', 'dopo'):
        pr, so = sel(libro, br, 'pronta'), sel(libro, br, 'sospesa'); n = len(pr)
        kb, bl, ap = sum(map(buona, pr)), sum(map(bloc, pr)), sum(map(appl, pr)); co = sum(1 for k in pr if op[k].get('livello') == 'comprensione')
        sc, ca = scarto(libro, br); R[(libro, br)] = dict(n=n, kb=kb, ap=ap, sc=sc, ca=ca)
        ds = [d for (l, b), d in giri.items() if b == br and (libro == 'TOTALE' or l == libro)]
        tok = sum((d.get('tokIn') or 0) + (d.get('tokOut') or 0) for d in ds) / max(1, sum(d.get('pronte') or 0 for d in ds)); mi = sum(d.get('s') or 0 for d in ds) / 60
        print(f'| {libro} | {br} | {n} | {pc(wilson(kb, n))} | {bl} | {pc(wilson(ap, n))} | {100 * co / max(n, 1):.0f}% | {pc(wilson(sc, ca))} ({sc}/{ca}) | {sum(map(buona, so))} su {len(so)} | {tok:.0f} | {mi:.1f} |')
print('\n| Libro | Δ precisione | Δ applicazione | Δ scarto |'); print('|---|---|---|---|')
for libro in libri:
    a, b = R[(libro, 'prima')], R[(libro, 'dopo')]
    print(f"| {libro} | {dp(newcombe(a['kb'], a['n'], b['kb'], b['n']))} | {dp(newcombe(a['ap'], a['n'], b['ap'], b['n']))} | {dp(newcombe(a['sc'], a['ca'], b['sc'], b['ca']))} |")
a, b = R[('TOTALE', 'prima')], R[('TOTALE', 'dopo')]
dA, dS, dP = newcombe(a['ap'], a['n'], b['ap'], b['n']), newcombe(a['sc'], a['ca'], b['sc'], b['ca']), newcombe(a['kb'], a['n'], b['kb'], b['n'])
c1, c2, c3 = dA[0] >= 0.10 and dA[1] > 0, dS[0] <= 0.05, dP[0] >= -0.10
print(f"\nRegola: (1) applicazione {'✅' if c1 else '❌'} · (2) scarto {'✅' if c2 else '❌'} · (3) precisione {'✅' if c3 else '❌'} → {'TENERE la riga' if c1 and c2 and c3 else 'TOGLIERE la riga'}")
print('\nPer tipo del generatore (pronte): precisione e applicazione secondo il giudice')
print('| Tipo | prima n | prima buone | prima applicazione | dopo n | dopo buone | dopo applicazione |'); print('|---|---|---|---|---|---|---|')
tipi = collections.Counter(str(chiave[k]['lv']) for k in chiave if k in op and chiave[k]['tipo'] == 'pronta')
for t, _ in tipi.most_common():
    riga = [t]
    for br in ('prima', 'dopo'):
        ks = [k for k in sel('TOTALE', br, 'pronta') if str(chiave[k]['lv']) == t]; n = len(ks)
        riga += [str(n), '%.0f%%' % (100 * sum(map(buona, ks)) / n) if n else '—', '%.0f%%' % (100 * sum(map(appl, ks)) / n) if n else '—']
    print('| ' + ' | '.join(riga) + ' |')
print('\nCriteri falliti sulle pronte:', ' · '.join(br + ': ' + ', '.join(f'{c} {100 * sum(1 for k in sel("TOTALE", br, "pronta") if op[k].get(c) == 0) / max(len(sel("TOTALE", br, "pronta")), 1):.0f}%'
      for c in ('corretta', 'univoca', 'citazione', 'autonoma', 'distrattori', 'italiano')) for br in ('prima', 'dopo')))
