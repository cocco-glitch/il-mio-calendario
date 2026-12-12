"""Giro unico di misura (voce 57): i criteri 1–6 e 8 del cancello di rilascio (docs/architettura/piano-spedizione.md) dai giudizi Opus e dai registri dei giri.
Uso: python3 test/corpus/giudici_g57/calcola.py libro=coda-….json [libro=coda-….json]"""
import json, glob, math, os, sys, collections
QUI = os.path.dirname(os.path.abspath(__file__)) + '/'; A = QUI + '../../artifacts/'
chiave = json.load(open(QUI + 'chiave.json')); op = {}
for f in sorted(glob.glob(QUI + 'esito-opus-*.jsonl')):
    for r in open(f, encoding='utf-8'):
        r = r.strip()
        if r: x = json.loads(r); op[x['id']] = x
def wilson(k, n, z=1.96):
    if not n: return (0, 0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * p, 100 * (c - m), 100 * (c + m))
f = lambda t: '%.0f%% [%.0f–%.0f]' % t
print('giudicate %d/%d' % (len([k for k in chiave if k in op]), len(chiave)))
buona = lambda k: bool(op[k].get('verdetto')); bloc = lambda k: not buona(k) and op[k].get('gravita') == 'bloccante'
libri = [g.split('=', 1) for g in sys.argv[1:]]
tutte = [k for k in chiave if k in op and chiave[k]['tipo'] == 'pronta']; sosp = [k for k in chiave if k in op and chiave[k]['tipo'] == 'sospesa']
print('\n| Libro | Pronte giudicate | 1 Precisione | 2 Bloccanti | 4 Sospese buone | 5 Applicazione | 3 Scarto | 6 Pronte nel giro | 8 Minuti | Prima sessione (s) |')
print('|---|---|---|---|---|---|---|---|---|---|')
for libro, fa in libri + [('TOTALE', None)]:
    pr = [k for k in tutte if libro == 'TOTALE' or chiave[k]['libro'] == libro]; so = [k for k in sosp if libro == 'TOTALE' or chiave[k]['libro'] == libro]
    n = len(pr); kb = sum(map(buona, pr)); bl = sum(map(bloc, pr)); ap = sum(1 for k in pr if op[k].get('livello') == 'applicazione'); sb = sum(map(buona, so))
    giro = ''
    if fa:
        d = json.load(open(A + fa)); giro = '| %s | %s | %s | %s ' % ('%.0f%%' % (100 * d['scarto']) if isinstance(d.get('scarto'), (int, float)) and d['scarto'] <= 1 else d.get('scarto'),
            d.get('pronte'), '%.1f%s' % (d.get('s', 0) / 60, ' (censurato)' if d.get('oltreTetto') else ''), d.get('tPrimaSessione', '—'))
    else: giro = '| — | — | — | — '
    print(f'| {libro} | {n} | {f(wilson(kb, n))} | {bl} = {100 * bl / max(n, 1):.1f}% | {sb} su {len(so)} | {100 * ap / max(n, 1):.0f}% {giro}|')
print('\nCriteri falliti sulle pronte (Opus):', ', '.join(f'{c} {100 * sum(1 for k in tutte if op[k].get(c) == 0) / max(len(tutte), 1):.0f}%' for c in ('corretta', 'univoca', 'citazione', 'autonoma', 'distrattori', 'italiano')))
mot = collections.Counter()
for k in sosp: mot[(str((chiave[k]['motivi'] or [''])[0])[:40], 'buona' if buona(k) else 'no')] += 1
print('\nSospese per motivo (prime 40 lettere) e verdetto:'); [print(' ', m, v, c) for (m, v), c in mot.most_common(25)]
