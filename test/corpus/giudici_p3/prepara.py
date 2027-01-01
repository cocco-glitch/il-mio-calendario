"""Passo 3: lotti anonimi per i giudici ciechi. Per libro e unità, domande di tutti i bracci mescolate (seme fisso),
senza braccio, senza pronta/sospesa, senza passi né «perché» (le sospese non li hanno; con F esistono solo in A).
Chiave in chiave.json (resta fuori dai lotti). Campione Sonnet 30% stratificato per lotto.
Uso: python3 test/corpus/giudici_p3/prepara.py [cartella dei lotti]; i giudici scrivono esito-<modello>-<lotto>.jsonl qui."""
import json, random, hashlib, os, re, sys
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..'))
from divieto import controlla
A = os.path.join(QUI, '..', '..', 'artifacts') + '/'   # registri dei giri (locali, fuori da git)
OUT = (sys.argv[1] if len(sys.argv) > 1 else '/tmp/giudici_p3') + '/'   # lotti con il testo dei libri: fuori dal repository
os.makedirs(OUT, exist_ok=True)
BRACCI = {
  'chimica-it':   {'A': 'coda-23-p2-A-chimica-it.json', 'BCF': 'coda-23-p2-BCF-chimica-it.json', 'L': 'coda-23-p2c-L-chimica-it.json'},
  'fisica':       {'A': 'coda-26-p2-A-fisica.json', 'BCF': 'coda-26-p2-BCF-fisica.json', 'L': 'coda-26-p2d-L-fisica.json'},
  'farmacologia': {'BCF': 'coda-22-p2d-BCF-farmacologia.json', 'L': 'coda-22-p2c-L-farmacologia.json'},
}
controlla([{'libro': l} for l in BRACCI])   # i lotti, con le pagine, li leggono i giudici
rnd = random.Random(20261212)
pagina = lambda f: (re.search(r'p\.\s*([\divxlc]+)', str(f or ''), re.I) or [None, ''])[1]
def risposta_da_citazione(q, cit):
    """Sospese di completamento: la risposta non è salvata; è la parola della frase citata al posto di «……»."""
    m = re.search(r'«(.*)»', q); f = (m.group(1) if m else q)
    if '……' not in f: return None
    pre, post = f.split('……', 1)
    pat = re.escape(pre.strip()[-40:]) + r'\s*(.+?)\s*' + re.escape(post.strip()[:40])
    for c in cit:
        t = re.sub(r'\s+', ' ', c.get('t', ''))
        mm = re.search(pat.replace('\\ ', '\\s*'), t)
        if mm: return [mm.group(1)]
    return None
chiave, lotti, sonnet = {}, {}, {}
for libro, bb in BRACCI.items():
    unita = {}
    for braccio, f in bb.items():
        d = json.load(open(A + f)); controlla({k: d.get(k) for k in ('libro', 'fonte', 'fonti')})
        for u in d['fonti']:
            prima = unita.setdefault(u['argomento'], u)
            assert [p['n'] for p in prima['pagine']] == [p['n'] for p in u['pagine']], (libro, braccio, u['argomento'])
        for l in d['lavori']:
            for tipo, xs in (('pronta', l.get('risultati') or []), ('sospesa', l.get('sospese') or [])):
                for i, x in enumerate(xs):
                    if tipo == 'pronta':
                        fill = x.get('tipo') == 'completamento'
                        q, ops, ind, ris, cit = x['domanda'], x.get('opzioni'), x.get('esatta'), x.get('risposte'), x.get('citazioni') or []
                        prov = x.get('prov') or 'ai'
                    else:
                        fill = not x.get('o') or len(x.get('o') or []) < 2
                        q, ops, ind, ris, cit = x['q'], (x.get('o') if not fill else None), (0 if not fill else None), (x.get('a') if fill else None), x.get('cit') or []
                        if fill and not ris: ris = risposta_da_citazione(q, cit)
                        prov = x.get('prov') or ('cantiere' if x.get('cantiere') else 'ai')
                    if not fill and ops:   # ordine delle opzioni mescolato per tutti (la corretta non è sempre la prima)
                        ordine = list(range(len(ops))); rnd.shuffle(ordine); ops2 = [ops[k] for k in ordine]; ind = ordine.index(ind if ind is not None else 0); ops = ops2
                    h = 'd' + hashlib.sha1(f'{libro}|{braccio}|{tipo}|{l["argomento"]}|{i}|{q}'.encode()).hexdigest()[:8]
                    chiave[h] = {'libro': libro, 'braccio': braccio, 'tipo': tipo, 'argomento': l['argomento'], 'i': i, 'prov': prov, 'fill': fill,
                                 'motivi': x.get('motivi') if tipo == 'sospesa' else None}
                    item = {'id': h, 'argomento': l['argomento'], 'tipo': 'completamento' if fill else 'scelta multipla', 'domanda': q,
                            'citazioni': [{'testo': c.get('t', ''), 'pagina': pagina(c.get('f'))} for c in cit]}
                    if fill: item['risposte'] = ris
                    else: item['opzioni'] = ops; item['indicata'] = ind
                    lotti.setdefault((libro, l['argomento']), []).append(item)
    for (lb, arg), xs in list(lotti.items()):
        if lb != libro: continue
        rnd.shuffle(xs)
        nome = f'lotto-{libro}-{list(unita).index(arg) + 1}'
        json.dump({'unita': [{'argomento': arg, 'pagine': unita[arg]['pagine']}], 'domande': xs}, open(OUT + nome + '.json', 'w'), ensure_ascii=False, indent=1)
        print(nome, len(xs), 'domande', sum(len(p['testo']) for p in unita[arg]['pagine']), 'car di pagine', len(json.dumps(xs, ensure_ascii=False)), 'car di domande')
        sonnet.setdefault(libro, []).extend(rnd.sample(xs, round(len(xs) * 0.3)))
    xs = sonnet[libro]; rnd.shuffle(xs)
    args = sorted({x['argomento'] for x in xs}, key=list(unita).index)
    json.dump({'unita': [{'argomento': a, 'pagine': unita[a]['pagine']} for a in args], 'domande': xs}, open(OUT + f'sonnet-{libro}.json', 'w'), ensure_ascii=False, indent=1)
    print(f'sonnet-{libro}', len(xs), 'domande')
json.dump(chiave, open(os.path.join(QUI, 'chiave.json'), 'w'), ensure_ascii=False, indent=1)
import collections
print(collections.Counter((v['libro'], v['braccio'], v['tipo']) for v in chiave.values()))
