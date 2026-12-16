"""Punto 16, passo 3: numeri del banco (regola in DECISIONE.md). IC95% Wilson. Solo numeri, mai testo dei libri.
Uso: python3 calcola.py CARTELLA  (legge chiave.json, scartate.json, esito-A*.jsonl, esito-B.jsonl, esito-C.jsonl)"""
import json, glob, math, os, sys, collections
D = sys.argv[1]; CAND_PER_FIG = 2
chiave = json.load(open(os.path.join(D, 'chiave.json'))); scart = json.load(open(os.path.join(D, 'scartate.json')))
fig = {f['id']: f for f in json.load(open(os.path.join(D, 'figure.json')))}
def leggi(pat):
    o = {}
    for f in sorted(glob.glob(os.path.join(D, pat))):
        for r in open(f, encoding='utf-8'):
            if r.strip(): x = json.loads(r); o[x['id']] = x
    return o
A, B, C = leggi('esito-A*.jsonl'), leggi('esito-B.jsonl'), leggi('esito-C.jsonl')
def wilson(k, n, z=1.96):
    if not n: return (float('nan'),) * 3
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, c - m, c + m)
pc = lambda k, n: '%d/%d = %.0f%% [%.0f–%.0f]' % ((k, n) + tuple(100 * x for x in wilson(k, n))) if n else '—'
gruppi = collections.OrderedDict([('TOTALE', lambda f: True), ('EN', lambda f: f['lingua'] == 'en'), ('IT', lambda f: f['lingua'] == 'it')])
for fid in sorted({f['fonte'] for f in fig.values()}): gruppi[fid] = (lambda z: lambda f: f['fonte'] == z)(fid)
print('giudicate A %d, B %d, C %d su %d scritte; scartate dal generatore %d' % (len(A), len(B), len(C), len(chiave), len(scart)))
print('\n| Gruppo | Candidate | Scritte | Precisione (A, verdetto 1) | Bloccanti | Serve la figura (A) | Leggibile (A) | Senza figura giuste (B) | Con solo testo pagina giuste (C) | Pronte (buone + lievi) | Scarto |')
print('|---|---|---|---|---|---|---|---|---|---|---|')
for g, sel in gruppi.items():
    figs = [k for k, f in fig.items() if sel(f)]; cand = CAND_PER_FIG * len(figs)
    ks = [k for k, c in chiave.items() if sel(fig[c['fig']]) and k in A]
    v = sum(1 for k in ks if A[k].get('verdetto')); bl = sum(1 for k in ks if not A[k].get('verdetto') and A[k].get('gravita') == 'bloccante')
    sf = sum(1 for k in ks if A[k].get('serve_figura')); le = sum(1 for k in ks if A[k].get('leggibile'))
    kb = [k for k in ks if k in B]; b = sum(1 for k in kb if B[k].get('scelta') == chiave[k]['esatta'])
    kc = [k for k in ks if k in C]; c = sum(1 for k in kc if C[k].get('scelta') == chiave[k]['esatta'])
    pronte = sum(1 for k in ks if A[k].get('verdetto') or A[k].get('gravita') == 'lieve')
    print('| %s | %d | %d | %s | %s | %s | %s | %s | %s | %d | %s |' % (g, cand, len(ks), pc(v, len(ks)), pc(bl, len(ks)), pc(sf, len(ks)), pc(le, len(ks)),
          pc(b, len(kb)), pc(c, len(kc)), pronte, pc(cand - pronte, cand)))
# utili: buone E che servono la figura E non risolvibili senza figura (B sbagliata)
ks = [k for k in chiave if k in A and k in B]
u = sum(1 for k in ks if A[k].get('verdetto') and A[k].get('serve_figura') and B[k].get('scelta') != chiave[k]['esatta'])
print('\nUtili davvero (buone, serve la figura, sbagliate senza figura): %s delle candidate %d' % (pc(u, CAND_PER_FIG * len(fig)), CAND_PER_FIG * len(fig)))
cause = collections.Counter(); [cause.update([n]) for k in A if not A[k].get('verdetto') for n in [A[k].get('gravita') or '?']]
crit = collections.Counter(c for k in A for c in ('corretta', 'univoca', 'serve_figura', 'leggibile', 'distrattori', 'italiano') if A[k].get(c) == 0)
ind = sum(1 for k in A if A[k].get('indizi'))
print('Bocciate per gravità:', dict(cause), '| criteri a 0:', dict(crit), '| con indizi:', ind)
print('Livello (A):', dict(collections.Counter(A[k].get('livello') for k in A)))
print('B «come»:', dict(collections.Counter(B[k].get('come') for k in B)), '| scartate dal generatore per figura:', dict(collections.Counter(s['fig'] for s in scart)))
