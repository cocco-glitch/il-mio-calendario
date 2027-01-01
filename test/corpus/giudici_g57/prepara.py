"""Giro unico di misura del cancello (voce 57, 12/12): lotti anonimi per i giudici ciechi Opus, come al passo 3 (BRIEF.md uguale).
Per libro: tutte le sospese + un campione casuale di pronte (seme fisso), mescolate, senza pronta/sospesa, senza passi né «perché».
Lotti di unità consecutive (al massimo --per-lotto unità), con le pagine delle sole unità del lotto. Chiave in chiave.json (resta fuori dai lotti).
Uso: python3 test/corpus/giudici_g57/prepara.py CARTELLA libro=coda-….json [libro=coda-….json] [--pronte 75] [--per-lotto 5]"""
import json, random, hashlib, os, re, sys, argparse
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..'))
from divieto import controlla
A = os.path.join(QUI, '..', '..', 'artifacts') + '/'
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('giri', nargs='+'); ap.add_argument('--pronte', type=int, default=75); ap.add_argument('--per-lotto', type=int, default=5)
a = ap.parse_args(); OUT = a.out.rstrip('/') + '/'; os.makedirs(OUT, exist_ok=True)
rnd = random.Random(20261257)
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
    libro, f = g.split('=', 1); d = json.load(open(A + f)); controlla({'libro': libro, **{k: d[k] for k in ('fonte', 'fonti') if k in d}}); unita = {u['argomento']: u for u in d['fonti']}
    pronte, sospese = [], []
    for l in d['lavori']:
        for tipo, xs in (('pronta', l.get('risultati') or []), ('sospesa', l.get('sospese') or [])):
            for i, x in enumerate(xs): (pronte if tipo == 'pronta' else sospese).append((tipo, l['argomento'], i, x))
    scelte = sospese + rnd.sample(pronte, min(a.pronte, len(pronte)))
    per_unita = {}
    for tipo, arg, i, x in scelte:
        if tipo == 'pronta':
            fill = x.get('tipo') == 'completamento'
            q, ops, ind, ris, cit = x['domanda'], x.get('opzioni'), x.get('esatta'), x.get('risposte'), x.get('citazioni') or []
            prov = x.get('prov') or 'ai'
        else:
            fill = not x.get('o') or len(x.get('o') or []) < 2
            q, ops, ind, ris, cit = x['q'], (x.get('o') if not fill else None), (0 if not fill else None), (x.get('a') if fill else None), x.get('cit') or []
            if fill and not ris: ris = risposta_da_citazione(q, cit)
            prov = x.get('prov') or ('cantiere' if x.get('cantiere') else 'ai')
        if not fill and ops:
            ordine = list(range(len(ops))); rnd.shuffle(ordine); ind = ordine.index(ind if ind is not None else 0); ops = [ops[k] for k in ordine]
        h = 'g' + hashlib.sha1(f'{libro}|{tipo}|{arg}|{i}|{q}'.encode()).hexdigest()[:8]
        chiave[h] = {'libro': libro, 'braccio': 'BCF', 'tipo': tipo, 'argomento': arg, 'i': i, 'prov': prov, 'fill': fill, 'motivi': x.get('motivi') if tipo == 'sospesa' else None}
        item = {'id': h, 'argomento': arg, 'tipo': 'completamento' if fill else 'scelta multipla', 'domanda': q,
                'citazioni': [{'testo': c.get('t', ''), 'pagina': pagina(c.get('f'))} for c in cit]}
        if fill: item['risposte'] = ris
        else: item['opzioni'] = ops; item['indicata'] = ind
        per_unita.setdefault(arg, []).append(item)
    ordine_u = [u for u in unita if u in per_unita]
    for k in range(0, len(ordine_u), a.per_lotto):
        us = ordine_u[k:k + a.per_lotto]; xs = [x for u in us for x in per_unita[u]]; rnd.shuffle(xs)
        nome = f'lotto-{libro}-{k // a.per_lotto + 1}'
        json.dump({'unita': [{'argomento': u, 'pagine': unita[u]['pagine']} for u in us], 'domande': xs}, open(OUT + nome + '.json', 'w'), ensure_ascii=False, indent=1)
        print(nome, len(xs), 'domande', sum(len(p['testo']) for u in us for p in unita[u]['pagine']), 'car di pagine')
    print(libro, 'pronte', len(pronte), 'sospese', len(sospese), 'scelte', len(scelte))
json.dump(chiave, open(os.path.join(QUI, 'chiave.json'), 'w'), ensure_ascii=False, indent=1)
