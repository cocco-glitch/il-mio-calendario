"""Punto 16, passo 2: dalle uscite dei generatori (gen-*.jsonl) fa i lotti ciechi. Opzioni rimescolate (seme fisso), id anonimi,
fonti mescolate. Scrive chiave.json (id → figura, fonte, lingua, esatta) e i lotti A (figura+pagina), B (sola domanda),
C (domanda + testo della pagina senza immagine) nella cartella di lavoro. Uso: python3 lotti.py CARTELLA"""
import json, os, random, sys, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from divieto import controlla
D = sys.argv[1]; rnd = random.Random(1612)
fig = {f['id']: f for f in json.load(open(os.path.join(D, 'figure.json')))}
controlla([{k: f[k] for k in ('id', 'sha256')} for f in fig.values()])   # qui «fonte» è la sigla del libro: vale l'impronta
dom, scartate = [], []
for f in sorted(glob.glob(os.path.join(D, 'gen-*.jsonl'))):
    for r in open(f, encoding='utf-8'):
        if not r.strip(): continue
        x = json.loads(r)
        (scartate if x.get('scartata') else dom).append(x)
rnd.shuffle(dom); chiave = {}; A, B, C = [], [], []
for i, x in enumerate(dom):
    k = 'q%02d' % (i + 1); o = list(range(4)); rnd.shuffle(o); f = fig[x['fig']]
    opz = [x['opzioni'][j] for j in o]; es = o.index(x['esatta'])
    chiave[k] = {'fig': x['fig'], 'fonte': f['fonte'], 'lingua': f['lingua'], 'materia': f['materia'], 'esatta': es}
    png, txt = os.path.join(D, x['fig'] + '.png'), os.path.join(D, x['fig'] + '.txt')
    A.append({'id': k, 'png': png, 'txt': txt, 'figura': f['figura'], 'domanda': x['domanda'], 'opzioni': opz, 'indicata': es,
              'spiegazione': x.get('spiegazione', ''), 'cit': x.get('cit', '')})
    B.append({'id': k, 'domanda': x['domanda'], 'opzioni': opz})
    C.append({'id': k, 'domanda': x['domanda'], 'opzioni': opz, 'testo_pagina': open(txt).read()})
json.dump(chiave, open(os.path.join(D, 'chiave.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(scartate, open(os.path.join(D, 'scartate.json'), 'w'), ensure_ascii=False, indent=1)
h = len(A) // 2
for nome, lot in (('A1', A[:h]), ('A2', A[h:]), ('B', B), ('C', C)):
    json.dump({'domande': lot}, open(os.path.join(D, 'lotto-%s.json' % nome), 'w'), ensure_ascii=False, indent=1)
print('domande', len(dom), 'scartate', len(scartate), 'lotti A1/A2', h, len(A) - h)
