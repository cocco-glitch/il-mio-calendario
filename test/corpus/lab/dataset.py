"""Laboratorio a 0 token (13/12/2026, docs/scouting/2026-12-13-laboratorio-0token.md): dataset unico delle domande giudicate alla cieca.
Unisce i lotti esattamente come li hanno visti i giudici (opzioni rimescolate, pagine dell'unità) ai verdetti Opus e alle chiavi (braccio, pronta/sospesa).
Uscita locale (contiene testo dei libri, mai nel repo): test/artifacts/lab/giudicate.jsonl.
Uso: python3 test/corpus/lab/dataset.py LOTTI_P3 LOTTI_G57"""
import json, glob, os, sys
QUI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(QUI, '..', '..', '..'); OUT = os.path.join(R, 'test', 'artifacts', 'lab')
LINGUA = {'chimica-it': 'it', 'fisica': 'en', 'farmacologia': 'en'}
def esiti(cart):
    op = {}
    for f in glob.glob(os.path.join(R, 'test', 'corpus', cart, 'esito-opus-*.jsonl')):
        for r in open(f, encoding='utf-8'):
            if r.strip(): x = json.loads(r); op[x['id']] = x
    return op, json.load(open(os.path.join(R, 'test', 'corpus', cart, 'chiave.json')))
righe, visti = [], set()
for serie, cart, lotti in (('p3', 'giudici_p3', sys.argv[1]), ('g57', 'giudici_g57', sys.argv[2])):
    op, ch = esiti(cart)
    for f in sorted(glob.glob(os.path.join(lotti, 'lotto-*.json'))):
        L = json.load(open(f, encoding='utf-8')); testi = {u['argomento']: ' '.join(p['testo'] for p in u['pagine']) for u in L['unita']}
        for d in L['domande']:
            k = d['id']
            if k not in op or k not in ch or (serie, k) in visti: continue
            visti.add((serie, k)); c, o = ch[k], op[k]
            righe.append({'serie': serie, 'id': k, 'libro': c['libro'], 'lingua': LINGUA.get(c['libro'], '?'), 'braccio': c.get('braccio'), 'stato': c['tipo'],
                'tipo': d['tipo'], 'domanda': d['domanda'], 'opzioni': d.get('opzioni'), 'indicata': d.get('indicata'), 'risposte': d.get('risposte'),
                'citazioni': d.get('citazioni'), 'argomento': d['argomento'], 'testo': testi.get(d['argomento'], ''),
                'giudizio': {x: o.get(x) for x in ('corretta', 'univoca', 'citazione', 'autonoma', 'distrattori', 'italiano', 'verdetto', 'gravita', 'livello', 'nota')}})
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'giudicate.jsonl'), 'w', encoding='utf-8') as w:
    for r in righe: w.write(json.dumps(r, ensure_ascii=False) + '\n')
import collections
print(len(righe), 'domande giudicate'); print(collections.Counter((r['serie'], r['libro'], r['braccio'], r['stato']) for r in righe))
