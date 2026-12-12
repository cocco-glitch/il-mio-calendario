"""Passo 3: esito dei giudici ciechi per braccio. Precisione = verdetto 1 sulle pronte (Opus), IC95% Wilson; buone bocciate =
sospese con verdetto 1; accordo Opus-Sonnet (percentuale e kappa di Cohen) sul campione; precisione per provenienza (cantiere/AI)."""
import json, glob, math, collections, sys, os
P = os.path.dirname(os.path.abspath(__file__)) + '/'
chiave = json.load(open(P + 'chiave.json'))
def leggi(pat):
    g = {}
    for f in sorted(glob.glob(P + pat)):
        for r in open(f, encoding='utf-8'):
            r = r.strip()
            if r: x = json.loads(r); g[x['id']] = x
    return g
opus, sonnet = leggi('esito-opus-*.jsonl'), leggi('esito-sonnet-*.jsonl')
def wilson(k, n, z=1.96):
    if not n: return (0, 0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * p, 100 * (c - m), 100 * (c + m))
mancano = [k for k in chiave if k not in opus]
print('giudicate da Opus %d/%d; da Sonnet %d; mancanti %d' % (len(opus), len(chiave), len(sonnet), len(mancanti := mancano)))
v = lambda g, k: int(bool(g[k].get('verdetto')))
righe = collections.defaultdict(list)
for k, c in chiave.items():
    if k in opus: righe[(c['libro'], c['braccio'], c['tipo'])].append(k)
print('\n| Libro | Braccio | Pronte giudicate | Precisione Opus | IC95% | Bloccanti | Lievi | Sospese | Buone bocciate |')
print('|---|---|---|---|---|---|---|---|---|')
tot = collections.defaultdict(lambda: [0, 0])
for libro in ('chimica-it', 'fisica', 'farmacologia'):
    for braccio in ('A', 'BCF', 'L'):
        pr, so = righe.get((libro, braccio, 'pronta'), []), righe.get((libro, braccio, 'sospesa'), [])
        if not pr: continue
        k = sum(v(opus, x) for x in pr); p, lo, hi = wilson(k, len(pr))
        bl = sum(1 for x in pr if not v(opus, x) and opus[x].get('gravita') == 'bloccante'); li = len(pr) - k - bl
        bb = sum(v(opus, x) for x in so)
        tot[braccio][0] += k; tot[braccio][1] += len(pr)
        print(f'| {libro} | {braccio} | {len(pr)} | {p:.0f}% ({k}/{len(pr)}) | {lo:.0f}–{hi:.0f} | {bl} | {li} | {len(so)} | {bb} |')
print('\nTotale per braccio (libri diversi: A non ha farmacologia):')
for b, (k, n) in tot.items():
    p, lo, hi = wilson(k, n); print(f'  {b}: {p:.0f}% [{lo:.0f}–{hi:.0f}] su {n}')
# stessi libri per tutti: chimica + fisica
print('Solo chimica-it + fisica (tutti e tre i bracci):')
for b in ('A', 'BCF', 'L'):
    xs = [x for l in ('chimica-it', 'fisica') for x in righe.get((l, b, 'pronta'), [])]; k = sum(v(opus, x) for x in xs); p, lo, hi = wilson(k, len(xs))
    print(f'  {b}: {p:.0f}% [{lo:.0f}–{hi:.0f}] su {len(xs)}')
print('\nL per provenienza (pronte):')
for libro in ('chimica-it', 'fisica', 'farmacologia'):
    for prov in ('cantiere', 'ai'):
        xs = [x for x in righe.get((libro, 'L', 'pronta'), []) if (chiave[x]['prov'] == 'cantiere') == (prov == 'cantiere')]
        if xs: k = sum(v(opus, x) for x in xs); p, lo, hi = wilson(k, len(xs)); print(f'  {libro} {prov}: {p:.0f}% [{lo:.0f}–{hi:.0f}] su {len(xs)}')
# livello (Bloom) per braccio
print('\nLivello delle pronte (Opus):')
for b in ('A', 'BCF', 'L'):
    c = collections.Counter(opus[x].get('livello') for (l, bb, t), xs in righe.items() if bb == b and t == 'pronta' for x in xs); n = sum(c.values())
    print(f'  {b}: ' + ', '.join(f'{k} {100 * c[k] / n:.0f}%' for k in ('richiamo', 'comprensione', 'applicazione')))
# criteri
print('\nCriteri falliti sulle pronte (Opus, % delle pronte del braccio):')
for b in ('A', 'BCF', 'L'):
    xs = [x for (l, bb, t), ys in righe.items() if bb == b and t == 'pronta' for x in ys]
    print(f'  {b}: ' + ', '.join(f'{c} {100 * sum(1 for x in xs if opus[x].get(c) == 0) / len(xs):.0f}%' for c in ('corretta', 'univoca', 'citazione', 'autonoma', 'distrattori', 'italiano')))
# senza difetti bloccanti (i «lievi» si riparano a 0 token: regola dello scarto minimo)
nb = lambda k: v(opus, k) or opus[k].get('gravita') != 'bloccante'
print('\nPronte senza difetti bloccanti (Opus):')
for b in ('A', 'BCF', 'L'):
    xs = [x for (l, bb, t), ys in righe.items() if bb == b and t == 'pronta' for x in ys]; k = sum(nb(x) for x in xs); p, lo, hi = wilson(k, len(xs))
    print(f'  {b}: {p:.0f}% [{lo:.0f}–{hi:.0f}] su {len(xs)}')
    if b == 'L':
        for prov in ('cantiere', 'ai'):
            ys = [x for x in xs if (chiave[x]['prov'] == 'cantiere') == (prov == 'cantiere')]
            k1 = sum(v(opus, x) for x in ys); k2 = sum(nb(x) for x in ys); a1, b1, c1 = wilson(k1, len(ys)); a2, b2, c2 = wilson(k2, len(ys))
            print(f'    L {prov}: verdetto 1 {a1:.0f}% [{b1:.0f}–{c1:.0f}], senza bloccanti {a2:.0f}% [{b2:.0f}–{c2:.0f}] su {len(ys)}')
# accordo
com = [k for k in sonnet if k in opus]
if com:
    a = sum(v(opus, k) == v(sonnet, k) for k in com) / len(com)
    po1 = sum(v(opus, k) for k in com) / len(com); ps1 = sum(v(sonnet, k) for k in com) / len(com); pe = po1 * ps1 + (1 - po1) * (1 - ps1)
    kappa = (a - pe) / (1 - pe) if pe < 1 else 1
    print(f'\nAccordo Opus-Sonnet su {len(com)}: {100 * a:.0f}%, kappa {kappa:.2f}; verdetto 1 Opus {100 * po1:.0f}%, Sonnet {100 * ps1:.0f}%')
    for b in ('A', 'BCF', 'L'):
        xs = [k for k in com if chiave[k]['braccio'] == b and chiave[k]['tipo'] == 'pronta']
        if xs: print(f'  {b} pronte: Opus {100 * sum(v(opus, k) for k in xs) / len(xs):.0f}%, Sonnet {100 * sum(v(sonnet, k) for k in xs) / len(xs):.0f}%, entrambi {100 * sum(v(opus, k) and v(sonnet, k) for k in xs) / len(xs):.0f}% su {len(xs)}')
if '--note' in sys.argv:
    for k, c in chiave.items():
        if k in opus and not v(opus, k) and c['tipo'] == 'pronta': print(c['libro'], c['braccio'], c['prov'], opus[k].get('gravita'), '·', opus[k].get('nota'))
