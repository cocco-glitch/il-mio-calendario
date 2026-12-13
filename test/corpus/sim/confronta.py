"""Confronta le varianti simulate tra loro e con il giro vero g57 sulle stesse unità (prime N di chimica-it seme 57 e fisica seme 26).
Metriche a 0 token: candidate, pronte, scarto = (candidate − pronte)/candidate, sospese, motivi, chiamate per fase, controlli C1–C3.
Uso: python3 test/corpus/sim/confronta.py base [variante2 ...]"""
import collections, glob, json, os, sys
QUI = os.path.dirname(os.path.abspath(__file__)); A = os.path.abspath(os.path.join(QUI, '..', '..', 'artifacts'))
VERI = {'chimica-it': ('coda-57-g57-chimica-it.json', 57), 'fisica': ('coda-26-g57-fisica.json', 26)}
def da_unita(nome_libro, l, chiamate, fonte):
    return {'cand': sum((e.get('candidate') or 0) for x in l['lotti'] for e in x.get('esiti') or []), 'pronte': len(l['risultati']) if 'risultati' in l else None,
            'sosp': len(l['sospese']), 'motivi': collections.Counter(k for x in l['lotti'] for e in x.get('esiti') or [] for k, n in (e.get('motivi') or {}).items() for _ in range(n)),
            'fasi': collections.Counter(c['fase'] for c in chiamate), 'fonte': fonte}
def vero(n):
    out = []
    for libro, (f, _) in VERI.items():
        d = json.load(open(os.path.join(A, f), encoding='utf-8'))
        for l in d['lavori'][:n]:
            pr = next(u['pronte'] for u in d['unitaDett'] if u['argomento'] == l['argomento'][:60])
            out.append(dict(da_unita(libro, l, [], 'vero'), pronte=pr, libro=libro, arg=l['argomento']))
    return out
def sim(var):
    out = []
    for f in sorted(glob.glob(os.path.join(A, 'coda-*-sim-%s-*.json' % var))):
        d = json.load(open(f, encoding='utf-8'))
        for l in d['lavori']:
            out.append(dict(da_unita(d['libro'], l, d['chiamateTutte'], var), pronte=d['pronte'], libro=d['libro'], arg=l['argomento'], C=(d['C1'], d['C2'], d['C3'], d['controllate'])))
    return out
def riga(nome, us):
    c = sum(u['cand'] for u in us); p = sum(u['pronte'] for u in us); s = sum(u['sosp'] for u in us)
    m = sum((u['motivi'] for u in us), collections.Counter()); fa = sum((u['fasi'] for u in us), collections.Counter())
    print('%-10s unità %2d · candidate %3d · pronte %3d · scarto %s · sospese %2d · chiamate %s' % (nome, len(us), c, p, '%.0f%%' % (100 * (c - p) / c) if c else '—', s, dict(fa) or '—'))
    print('           motivi:', ', '.join('%s %d' % kv for kv in m.most_common(8)) or '—')
if __name__ == '__main__':
    vs = sys.argv[1:] or ['base']; S = {v: sim(v) for v in vs}; n = max(len([u for u in S[vs[0]] if u['libro'] == 'fisica']), 1)
    V = [u for u in vero(4) if any(u['arg'] == x['arg'] for v in vs for x in S[v])] or vero(4)
    for libro in ('chimica-it', 'fisica', None):
        print('==', libro or 'TOTALE')
        riga('vero g57', [u for u in V if libro in (None, u['libro'])])
        for v in vs: riga(v, [u for u in S[v] if libro in (None, u['libro'])])
