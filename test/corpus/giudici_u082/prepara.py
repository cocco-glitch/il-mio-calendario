"""Misura U-082 intervento 2 (13/12/2026): lotti anonimi per i giudici ciechi Opus (BRIEF.md uguale al g57).
A/B appaiato: per ogni libro le domande dei due bracci (prima = senza livello, dopo = --livello 4) sulle STESSE unità finiscono mescolate
negli stessi lotti, così il giudice non può sapere il braccio. Tutte le pronte e tutte le sospese; senza passi, «perché» né tipo del generatore.
Chiave (braccio, pronta/sospesa, tipo del generatore) in chiave.json, fuori dai lotti.
Uso: python3 test/corpus/giudici_u082/prepara.py CARTELLA libro=prima.json,dopo.json [libro=…] [--per-lotto 30]"""
import json, random, hashlib, os, re, sys, argparse
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..'))
from divieto import controlla
A = os.path.join(QUI, '..', '..', 'artifacts') + '/'
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('giri', nargs='+'); ap.add_argument('--per-lotto', type=int, default=30)
a = ap.parse_args(); OUT = a.out.rstrip('/') + '/'; os.makedirs(OUT, exist_ok=True)
rnd = random.Random(20261382)
pagina = lambda f: (re.search(r'p\.\s*([\divxlc]+)', str(f or ''), re.I) or [None, ''])[1]
def risposta_da_citazione(q, cit):
    m = re.search(r'«(.*)»', q); f = (m.group(1) if m else q)
    if '……' not in f: return None
    pre, post = f.split('……', 1)
    pat = re.escape(pre.strip()[-40:]) + r'\s*(.+?)\s*' + re.escape(post.strip()[:40])
    for c in cit:
        mm = re.search(pat.replace('\\ ', '\\s*'), re.sub(r'\s+', ' ', c.get('t', '')))
        if mm: return [mm.group(1)]
    return None
chiave = {}
for g in a.giri:
    libro, fs = g.split('=', 1); fp, fd = fs.split(',')
    xs, unita = [], None
    for braccio, f in (('prima', fp), ('dopo', fd)):
        d = json.load(open(A + f)); controlla({'libro': libro, **{k: d[k] for k in ('fonte', 'fonti') if k in d}}); u = {x['argomento']: x for x in d['fonti']}
        assert unita is None or set(unita) == set(u), 'unità diverse fra i bracci: il confronto non è appaiato'
        unita = unita or u
        for l in d['lavori']:
            for tipo, ys in (('pronta', l.get('risultati') or []), ('sospesa', l.get('sospese') or [])):
                for i, x in enumerate(ys):
                    if tipo == 'pronta':
                        fill = x.get('tipo') == 'completamento'
                        q, ops, ind, ris, cit = x['domanda'], x.get('opzioni'), x.get('esatta'), x.get('risposte'), x.get('citazioni') or []
                        lv = x.get('livello')
                    else:
                        fill = not x.get('o') or len(x.get('o') or []) < 2
                        q, ops, ind, ris, cit = x['q'], (x.get('o') if not fill else None), (0 if not fill else None), (x.get('a') if fill else None), x.get('cit') or []
                        if fill and not ris: ris = risposta_da_citazione(q, cit)
                        lv = x.get('lv')
                    if not fill and ops:
                        ordine = list(range(len(ops))); rnd.shuffle(ordine); ind = ordine.index(int(ind) if ind is not None else 0); ops = [ops[k] for k in ordine]
                    h = 'u' + hashlib.sha1(f'{libro}|{braccio}|{tipo}|{l["argomento"]}|{i}|{q}'.encode()).hexdigest()[:8]
                    chiave[h] = {'libro': libro, 'braccio': braccio, 'tipo': tipo, 'argomento': l['argomento'], 'i': i, 'lv': lv, 'fill': fill,
                                 'motivi': x.get('motivi') if tipo == 'sospesa' else None}
                    item = {'id': h, 'argomento': l['argomento'], 'tipo': 'completamento' if fill else 'scelta multipla', 'domanda': q,
                            'citazioni': [{'testo': c.get('t', ''), 'pagina': pagina(c.get('f'))} for c in cit]}
                    if fill: item['risposte'] = ris
                    else: item['opzioni'] = ops; item['indicata'] = ind
                    xs.append(item)
    rnd.shuffle(xs)
    for k in range(0, len(xs), a.per_lotto):
        dom = xs[k:k + a.per_lotto]; us = [u for u in unita if any(x['argomento'] == u for x in dom)]
        nome = f'lotto-{libro}-{k // a.per_lotto + 1}'
        json.dump({'unita': [{'argomento': u, 'pagine': unita[u]['pagine']} for u in us], 'domande': dom}, open(OUT + nome + '.json', 'w'), ensure_ascii=False, indent=1)
        print(nome, len(dom), 'domande', sum(len(p['testo']) for u in us for p in unita[u]['pagine']), 'car di pagine')
json.dump(chiave, open(os.path.join(QUI, 'chiave.json'), 'w'), ensure_ascii=False, indent=1)
print('chiave', len(chiave))
