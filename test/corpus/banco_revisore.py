"""09/12 (motore quiz · precisione 80-90%): banco del SECONDO revisore (correzioni) con AI vera, sulle domande pronte già giudicate
alla cieca da Opus e Sonnet. Confronta varianti del prompt: quante difettose (per i giudici) il revisore ferma e quante buone boccia.
STRUMENTO, non test: consuma quota gratuita (chiavi iniettate dal proxy come in coda_vera.py).

Uso: python3 test/corpus/banco_revisore.py --giudici a.jsonl,b.jsonl --varianti attuale,coppie [--giri 1] [--json out.json] [--finestra no|0-9]
11/12 (variante L, allineamento di B): le FONTI del lotto sono quelle che darebbe l'app, CervelloQuiz.finestra: le frasi citate ± k
(predefinito dell'app, 2); --finestra no = tutte le pagine dell'unità, come prima.
11/12 notte (variante L, allineamento di F): variante «coppieF» = «coppie» senza i «perche» (né nei dati né nel prompt), come le correzioni
dell'app con imc-quiz-perche = 'richiesta': misura se il revisore ferma ancora le difettose quando non controlla più i «perche».
"""
import argparse, collections, json, os, re, sys, time
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
from divieto import controlla

ap = argparse.ArgumentParser()
ap.add_argument('--giudici', required=True)
ap.add_argument('--varianti', default='attuale,coppie')
ap.add_argument('--giri', type=int, default=1)
ap.add_argument('--lotto', type=int, default=5)
ap.add_argument('--json', default='')
ap.add_argument('--finestra', default='', choices=['', 'no'] + [str(k) for k in range(10)])
a = ap.parse_args()
CHIAVI = [x.strip() for x in os.environ.get('IMC_CHIAVI', 'gemini,groq').split(',') if x.strip()]
FALSE = {'gemini': "'AIza' + 'x'.repeat(35)", 'groq': "'gsk_' + 'x'.repeat(48)"}
ART = os.path.join(QUI, '..', 'artifacts')

per = collections.defaultdict(dict)
for g in a.giudici.split(','):
    nome = os.path.basename(g).split('-')[0]
    for l in open(g):
        if l.strip():
            x = json.loads(l)
            if x.get('tipo') == 'pronta': per[(x['file'], x['unita'], int(x['i']))][nome] = x
voci, arts = [], {}
for (f, u, i), gz in sorted(per.items()):
    art = arts.setdefault(f, json.load(open(os.path.join(ART, f))))
    lav = next((l for l in art['lavori'] if l['argomento'] == u), None)
    if not lav or i >= len(lav.get('risultati') or []): continue
    r = lav['risultati'][i]
    if r.get('tipo') == 'completamento': continue
    fonti = next(('\n\n'.join('[[p. %s]]\n%s' % (p['n'], p['testo']) for p in x['pagine']) for x in art['fonti'] if x['argomento'] == u), '')
    voci.append({'id': '%s|%s|%d' % (f, u, i), 'unita': (f, u), 'r': r, 'fonti': fonti, 'giudizi': gz})
print('voci', len(voci), flush=True)
controlla(*[{k: x.get(k) for k in ('libro', 'fonte', 'fonti')} for x in arts.values()])

def payload(v, var, i):
    r = v['r']; o, ew = r['opzioni'], r.get('spiegazioneDistrattori') or []
    cit = [c.get('t') if isinstance(c, dict) else c for c in (r.get('citazioni') or [])]
    if var == 'attuale':
        x = {'i': i, 'domanda': r['domanda'], 'opzioni': o, 'risposta': o[0], 'mostrata': r.get('show'), 'spiegazione': r.get('passi'), 'motivi': ew, 'citazioni': r.get('citazioni')}
        return {k: v for k, v in x.items() if v is not None}   # come JSON.stringify nell'app: le chiavi undefined non partono
    return {'i': i, 'domanda': r['domanda'], 'corretta': o[0], 'distrattori': [{'n': k + 1, 'opzione': o[k + 1], **({} if var == 'coppieF' else {'perche': ew[k] if k < len(ew) else ''})} for k in range(4)],
            'passaggi': r.get('passi'), 'citazioni': cit}

PROMPT = {
  'attuale': ('Sei un revisore delle correzioni didattiche. Rispondi in JSON.',
              'Verifica sui brani delle fonti la pertinenza delle citazioni, la risposta mostrata, ogni passaggio, formule e unità se pertinenti, e il motivo di ciascun distrattore nel suo ordine. Per i completamenti controlla varianti accettate ed errori tipici. Restituisci {"correzioni":[{"i":numero,"problema":stringa}]}, con problema vuoto solo se tutti i controlli passano.\n'),
  'coppie': ('Sei un revisore delle correzioni didattiche. Le FONTI sono l\'unica verità. Rispondi in JSON.',
             'Per ogni domanda controlla sulle FONTI: (1) la corretta è sostenuta dalle fonti; (2) ognuno dei 4 distrattori è davvero sbagliato secondo le fonti; '
             '(3) il «perche» di ogni distrattore è vero secondo le fonti e spiega PROPRIO quell\'opzione (non un\'altra, non inventato); (4) i passaggi sono corretti (calcoli, formule, unità). '
             'Restituisci {"correzioni":[{"i":numero,"corretta_ok":bool,"distrattori_errati":[4 bool: true se il distrattore n.1..4 è davvero sbagliato],'
             '"perche_ok":[4 bool: true se il «perche» del distrattore n.1..4 è vero e riguarda proprio lui],"passaggi_ok":bool,"nota":"breve, solo se qualcosa non va"}]}, un elemento per OGNI domanda.\n'),
  'coppie2': ('Sei un revisore delle correzioni didattiche. Le FONTI sono l\'unica verità. Rispondi in JSON.',
             'Per ogni domanda controlla sulle FONTI: (1) la corretta è sostenuta dalle fonti e completa; (2) nessun distrattore è anch\'esso corretto secondo le fonti; '
             '(3) il «perche» di ogni distrattore riguarda PROPRIO quell\'opzione e non contraddice le fonti. Un «perche» ragionevole che le fonti non smentiscono va bene anche se non è scritto nelle fonti: '
             'segnala solo quelli che contraddicono le fonti, inventano fatti o spiegano un\'altra opzione; (4) i passaggi sono corretti (calcoli, formule, unità). '
             'Restituisci {"correzioni":[{"i":numero,"corretta_ok":bool,"distrattori_errati":[4 bool: true se il distrattore n.1..4 è davvero sbagliato],'
             '"perche_ok":[4 bool: false solo se il «perche» del distrattore n.1..4 contraddice le fonti, inventa o spiega un\'altra opzione],"passaggi_ok":bool,"nota":"breve, solo se qualcosa non va"}]}, un elemento per OGNI domanda.\n'),
}

# F: «coppie» senza il punto (3) e senza «perche_ok» (stessi tagli del prompt delle correzioni nell'app)
PROMPT['coppieF'] = (PROMPT['coppie'][0], re.sub(r'\(3\)[^;]*; |"perche_ok":[^\]]*\],', '', PROMPT['coppie'][1]))
assert 'perche' not in PROMPT['coppieF'][1], PROMPT['coppieF'][1]

def esito(var, x):
    if not isinstance(x, dict): return None
    if var == 'attuale':
        p = x.get('problema', x.get('issue'))
        return None if not isinstance(p, str) else (p.strip() or '')
    m = []
    if x.get('corretta_ok') is False: m.append('corretta non sostenuta')
    de, pk = x.get('distrattori_errati'), x.get('perche_ok')
    if isinstance(de, list) and False in de: m.append('difendibili %s' % [n + 1 for n, v in enumerate(de) if v is False])
    if isinstance(pk, list) and False in pk: m.append('perché falsi %s' % [n + 1 for n, v in enumerate(pk) if v is False])
    if x.get('passaggi_ok') is False: m.append('passaggi')
    return '; '.join(m) + ((' — ' + x.get('nota', '')) if m and x.get('nota') else '')

srv, BASE = servi(os.path.abspath(os.path.join(QUI, '..', '..', 'dist')))
proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
ris = collections.defaultdict(dict)   # id -> var#giro -> esito
with sync_playwright() as p:
    b = p.chromium.launch(proxy={'server': proxy, 'bypass': '127.0.0.1,localhost'} if proxy else None)
    pg = b.new_context(service_workers='block', locale='it-IT').new_page(); pg.set_default_timeout(600000)
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    for prov in CHIAVI:
        pg.evaluate("p => IA.impostaChiave(p, (%s)[p] || 'x'.repeat(40))" % ('{ ' + ', '.join('%s: %s' % kv for kv in FALSE.items()) + ' }'), prov)
    pg.evaluate("async v => { await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); v ? localStorage.setItem('imc-quiz-finestra', v) : localStorage.removeItem('imc-quiz-finestra'); }", a.finestra)
    FINESTRA = "([t, c]) => CervelloQuiz.finestra([{ nome: '', id: '', pagine: '', testo: t }], c, t)"
    gruppi = collections.defaultdict(list)
    for v in voci: gruppi[v['unita']].append(v)
    for giro in range(a.giri):
        for var in a.varianti.split(','):
            sis, ist = PROMPT[var]; t0 = time.time(); tok = [0, 0]; mod = collections.Counter()
            for u, vs in gruppi.items():
                for s in range(0, len(vs), a.lotto):
                    lot = vs[s:s + a.lotto]
                    msgs = [{'role': 'system', 'content': sis}, {'role': 'user', 'content': ist + json.dumps([payload(v, var, i) for i, v in enumerate(lot)], ensure_ascii=False) + '\nFONTI:\n' + pg.evaluate(FINESTRA, [lot[0]['fonti'], [c.get('t') if isinstance(c, dict) else c for v in lot for c in (v['r'].get('citazioni') or [])]])}]
                    try:
                        r = pg.evaluate("async m => { const r = await IA.chiedi(m, 'revisiona', { temp: 0 }); return { j: r.j, modello: r.prov + ':' + r.modello, uso: r.uso || null }; }", msgs)
                    except Exception as e:
                        print('  errore', str(e)[:160], flush=True); continue
                    mod[r['modello']] += 1
                    if r.get('uso'): tok[0] += r['uso'].get('in', 0) or 0; tok[1] += r['uso'].get('out', 0) or 0
                    j = r['j'] or {}; arr = j.get('correzioni') or j.get('corrections') or []
                    for i, v in enumerate(lot):
                        x = next((y for y in arr if isinstance(y, dict) and y.get('i') == i), None)
                        ris[v['id']]['%s#%d' % (var, giro)] = esito(var, x)
            print('variante %s giro %d: %ds, modelli %s, token %s' % (var, giro, time.time() - t0, dict(mod), tok), flush=True)
    b.close()
srv.shutdown()

for k in sorted({k for d in ris.values() for k in d}):
    for g in ('opus', 'sonnet'):
        cat = [v for v in voci if str(v['giudizi'].get(g, {}).get('verdetto')) in ('0', 'False')]
        buo = [v for v in voci if str(v['giudizi'].get(g, {}).get('verdetto')) in ('1', 'True')]
        es = lambda v: ris[v['id']].get(k)
        print('%-10s %-6s cattive %2d → fermate %2d (senza esito %d) | buone %2d → bocciate %2d (senza esito %d)' % (k, g, len(cat), sum(1 for v in cat if es(v)), sum(1 for v in cat if es(v) is None),
              len(buo), sum(1 for v in buo if es(v)), sum(1 for v in buo if es(v) is None)))
for v in voci:
    e = ris[v['id']]
    if any(e.values()): print(' ', v['id'][:60], '| opus', v['giudizi'].get('opus', {}).get('verdetto'), '|', ' || '.join('%s: %s' % (k, str(x)[:110]) for k, x in e.items() if x))
if a.json: json.dump({v['id']: ris[v['id']] for v in voci}, open(a.json, 'w'), ensure_ascii=False, indent=1)
