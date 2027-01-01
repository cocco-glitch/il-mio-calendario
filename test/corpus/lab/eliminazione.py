"""Banco del controllo «a libro chiuso» sui distrattori (13/12/2026, voce 77; scheda docs/scouting/2026-12-13-test-eliminazione-distrattori.md,
decisioni dell'utente: braccio C, il distrattore eliminabile si toglie, banco dopo U-082).

Domande: le pronte del giro g57 giudicate alla cieca da Opus (test/artifacts/lab/giudicate.jsonl, dataset.py), chimica-it (IT) e fisica (EN):
  bocciate per i distrattori = giudizio.distrattori 0 (23), buone = verdetto 1 (100). Le altre bocciate (22, per altri motivi) restano fuori.
Bracci, stesse domande negli stessi lotti (5 per unità), stesso ruolo del router dell'app (IA.chiedi 'revisiona', temp 0, chiavi IMC_CHIAVI):
  A  il prompt del revisore delle correzioni COM'È NEL SORGENTE (letto da src/su-richiesta/07-cervelloquiz.ts a ogni giro, senza i «perche» come
     l'app di serie), con passaggi, citazioni e FONTI (CervelloQuiz.finestra). Segnala la domanda se un elemento di «distrattori_deboli» è true.
  C  risolutore a libro chiuso: domanda e opzioni nell'ordine rimescolato dei giudici, NESSUNA fonte; per ogni domanda le opzioni che esclude
     senza conoscere la materia. Segnala la domanda se esclude almeno un distrattore (soglia ≥ 1; la tabella dà anche ≥ 2).
Misura per braccio: sensibilità (bocciate segnate / 23) e falsi allarmi (buone segnate / 100) con IC95% di Wilson; per lingua; quante volte il
distrattore segnato è proprio quello citato dal giudice («centrati»); sovrapposizione con FiltroQuiz.daTogliere (D1, già a 0 token).
Soglia della scheda: sensibilità ≥ 12/23 e falsi allarmi ≤ 10/100. Criterio secondario (utente, 13/12 sera, fissato PRIMA dei dati): il braccio
trova ≥ 6 delle 12 bocciate che FiltroQuiz.daTogliere (D1, già nell'app) non prende, perché D1 da solo fa 11/23 e 5/100. ⭐ Universalità: i prompt non nominano materie, termini o fonti.

STRUMENTO, non test: consuma quota gratuita (chiavi iniettate dal proxy come in coda_vera.py). Con --finto nessuna rete: IA.chiedi risponde
con un modello finto deterministico, per collaudare la catena in Chromium a 0 quota.
Uso: IMC_CHIAVI=groq,gemini python3 test/corpus/lab/eliminazione.py [--bracci A,C] [--lotto 5] [--lotto-c 10] [--ruolo-c veloce] [--etichetta e1] [--finto] [--max N]
Uscita: test/artifacts/lab/eliminazione-<etichetta>.json (locale, fuori dal repo) e tabella a schermo."""
import argparse, collections, hashlib, json, math, os, re, sys, time
QUI = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(QUI, '..', '..', '..'))
sys.path.insert(0, os.path.join(R, 'test')); sys.path.insert(0, os.path.join(QUI, '..'))
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
from divieto import controlla

ap = argparse.ArgumentParser()
ap.add_argument('--bracci', default='A,C')
ap.add_argument('--lotto', type=int, default=5)
ap.add_argument('--etichetta', default='e1')
ap.add_argument('--finto', action='store_true', help='IA.chiedi finto: 0 quota, solo collaudo della catena')
ap.add_argument('--max', type=int, default=0, help='al massimo N lotti per braccio (0 = tutti)')
# 13/12 notte (utente: «trovare qualche altro modo per risparmiare token»): C non ha fonti, quindi lotti più grandi e misti fra unità (meno istruzioni
# ripetute) e ruolo «veloce» (gpt-oss-20b su Groq, poi flash-lite): tetti giornalieri per modello separati da quelli del revisore (gpt-oss-120b, flash)
ap.add_argument('--lotto-c', type=int, default=10)
ap.add_argument('--ruolo-a', default='revisiona')
ap.add_argument('--ruolo-c', default='veloce')
a = ap.parse_args()
CHIAVI = [x.strip() for x in os.environ.get('IMC_CHIAVI', 'groq,gemini').split(',') if x.strip()]
FALSE = {'gemini': "'AIza' + 'x'.repeat(35)", 'groq': "'gsk_' + 'x'.repeat(48)"}
LAB, ART = os.path.join(R, 'test', 'artifacts', 'lab'), os.path.join(R, 'test', 'artifacts')
LETTERE = 'ABCDE'

# ---------- dati ----------
ARTEF = {'chimica-it': 'coda-57-g57-chimica-it.json', 'fisica': 'coda-26-g57-fisica.json'}
chiave = json.load(open(os.path.join(R, 'test', 'corpus', 'giudici_g57', 'chiave.json'), encoding='utf-8'))
arts = {k: json.load(open(os.path.join(ART, f), encoding='utf-8')) for k, f in ARTEF.items()}
if not a.finto: controlla(*[{'libro': k, 'fonte': x.get('fonte'), 'fonti': x.get('fonti')} for k, x in arts.items()])
voci = []
for l in open(os.path.join(LAB, 'giudicate.jsonl'), encoding='utf-8'):
    r = json.loads(l)
    if r['serie'] != 'g57' or r['stato'] != 'pronta' or r['tipo'] != 'scelta multipla': continue
    g = r['giudizio']; classe = 'bocciata' if g['distrattori'] == 0 else 'buona' if g['verdetto'] == 1 else None
    if not classe: continue
    k = chiave[r['id']]; art = arts[r['libro']]
    lav = next(x for x in art['lavori'] if x['argomento'] == k['argomento']); d = lav['risultati'][k['i']]
    assert d['domanda'] == r['domanda'] and d['opzioni'][d['esatta']] == r['opzioni'][r['indicata']], r['id']
    o = d['opzioni']; app = [o[d['esatta']]] + [x for j, x in enumerate(o) if j != d['esatta']]   # ordine dell'app: la corretta per prima
    fonti = next('\n\n'.join('[[p. %s]]\n%s' % (p['n'], p['testo']) for p in x['pagine']) for x in art['fonti'] if x['argomento'] == k['argomento'])
    voci.append({'id': r['id'], 'libro': r['libro'], 'lingua': r['lingua'], 'classe': classe, 'unita': (r['libro'], k['argomento']), 'domanda': r['domanda'],
                 'rimescolate': r['opzioni'], 'indicata': r['indicata'], 'app': app, 'passi': d.get('passi'), 'citazioni': [c.get('t') if isinstance(c, dict) else c for c in d.get('citazioni') or []],
                 'fonti': fonti, 'nota': g.get('nota') or ''})
N = collections.Counter(v['classe'] for v in voci)
print('voci', len(voci), dict(N), dict(collections.Counter((v['libro'], v['classe']) for v in voci)), flush=True)
assert N['bocciata'] == 23 and N['buona'] == 100, N
gruppi = collections.defaultdict(list)
for v in voci: gruppi[v['unita']].append(v)
lotti = [vs[s:s + a.lotto] for vs in gruppi.values() for s in range(0, len(vs), a.lotto)]
tutte = [v for vs in gruppi.values() for v in vs]; lotti_c = [tutte[s:s + a.lotto_c] for s in range(0, len(tutte), a.lotto_c)]
CACHE = os.path.join(LAB, 'cache-eliminazione'); os.makedirs(CACHE, exist_ok=True)   # risposte già pagate: un giro interrotto riparte a 0 token

# ---------- braccio A: il prompt del revisore dal sorgente ----------
SRC = open(os.path.join(R, 'src', 'su-richiesta', '07-cervelloquiz.ts'), encoding='utf-8').read()
m = re.search(r"content: 'Sei un revisore delle correzioni didattiche\. Le FONTI sono l\\'unica verità\. Rispondi in JSON\.' \},\s*\{ role: 'user', content: '(Per ogni domanda controlla sulle FONTI.*?)'\.replace\(sp \? (/.*?/g) : /\^\$/, ''\)", SRC, re.S)
assert m, 'prompt del revisore non trovato in 07-cervelloquiz.ts: aggiornare la regex del banco'
A_SIS = "Sei un revisore delle correzioni didattiche. Le FONTI sono l'unica verità. Rispondi in JSON."
A_IST_TS, A_RE = m.group(1).replace("\\'", "'").replace('\\n', '\n'), m.group(2)
assert 'distrattori_deboli' in A_IST_TS
NEGATIVA = re.search(r"const NEGATIVA = (/.*?/i);", SRC).group(1)

# ---------- braccio C: risolutore a libro chiuso ----------
C_SIS = "Fai la parte di uno studente sveglio che NON ha studiato questo capitolo e NON ha il libro. Rispondi in JSON."
C_IST = ("Per ogni domanda a scelta multipla: (1) «escluse»: le lettere delle opzioni che escluderesti con sicurezza SENZA conoscere la materia, "
         "solo col buon senso e con la logica della domanda: un'opzione assurda o impossibile (per esempio un valore nullo o infinito dove non ha senso), "
         "fuori tema rispetto alla domanda, di forma o di tipo diverso dalle altre (un'altra categoria, un'altra unità di misura, una frase sgrammaticata), "
         "oppure contraddetta dalla domanda stessa. NON escludere un'opzione se per scartarla serve sapere qualcosa della materia: in quel caso lasciala, "
         "anche se sai che è sbagliata. Se non ne escludi nessuna, lascia l'elenco vuoto. (2) «motivi»: per ogni lettera esclusa, il motivo in al massimo 6 parole. "
         "(3) «scelta»: la lettera che sceglieresti tra quelle rimaste. Restituisci {\"risposte\":[{\"i\":numero,\"escluse\":[\"lettera\"],"
         "\"motivi\":{\"lettera\":\"…\"},\"scelta\":\"lettera\"}]}, una per OGNI domanda, nella lingua della domanda.\n")

# ---------- modello finto (--finto): forma delle risposte vere, 0 quota ----------
FINTO_JS = r"""() => { IA.chiedi = async (m, fase, o) => {
  const u = m[1].content, f = u.indexOf('\nFONTI:'), s = f > 0 ? u.slice(0, f) : u, j = JSON.parse(s.slice(s.lastIndexOf('\n') + 1));   // il lotto: JSON su una riga dopo le istruzioni
  const assurda = s => /\b(si azzera|zero|infinit\w*|nessun\w*|becomes zero|infinite|none)\b/i.test(String(s));
  if (u.startsWith('Per ogni domanda controlla')) return { j: { correzioni: j.map(x => ({ i: x.i, corretta_ok: true, distrattori_errati: [true, true, true, true],
      distrattori_deboli: x.distrattori.map(d => assurda(d.opzione)), passaggi_ok: true, problema: '' })) }, prov: 'finto', modello: 'finto', uso: { in: u.length / 4 | 0, out: 50 } };
  return { j: { risposte: j.map(x => { const e = Object.entries(x.opzioni).filter(([, t]) => assurda(t)).map(([k]) => k);
      return { i: x.i, escluse: e, motivi: Object.fromEntries(e.map(k => [k, 'assurda'])), scelta: Object.keys(x.opzioni).find(k => !e.includes(k)) }; }) },
    prov: 'finto', modello: 'finto', uso: { in: u.length / 4 | 0, out: 50 } }; }; }"""

def lettere(x):   # «B», «B)», «opzione B», 1-5 → indice 0-4 (i modelli non sono sempre fedeli alla forma)
    if isinstance(x, int) and 1 <= x <= 5: return x - 1
    t = re.sub(r'^(?:opzione|option)\s+', '', str(x).strip(), flags=re.I)
    return LETTERE.index(t[0].upper()) if t and t[0].upper() in LETTERE and (len(t) == 1 or not t[1].isalpha()) else None

def wilson(k, n, z=1.96):
    if not n: return (0, 0, 0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; e = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * p, 100 * max(0, c - e), 100 * min(1, c + e))

ris = {v['id']: {} for v in voci}; chiamate = []
srv, BASE = servi(os.path.join(R, 'dist'))
proxy = None if a.finto else (os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy'))
with sync_playwright() as p:
    b = p.chromium.launch(proxy={'server': proxy, 'bypass': '127.0.0.1,localhost'} if proxy else None)
    ctx = b.new_context(service_workers='block', locale='it-IT')
    if a.finto: chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.set_default_timeout(900000); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)[:200]))
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    for prov in CHIAVI:
        pg.evaluate("p => IA.impostaChiave(p, (%s)[p] || 'x'.repeat(40))" % ('{ ' + ', '.join('%s: %s' % kv for kv in FALSE.items()) + ' }'), prov)
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); "
                "for (const k of ['imc-quiz-perche', 'imc-quiz-finestra', 'imc-quiz-variante']) localStorage.removeItem(k); }")   # come l'app di serie
    if a.finto: pg.evaluate(FINTO_JS)
    sp = pg.evaluate("FiltroQuiz.senzaPerche()"); A_IST = pg.evaluate("([s, re]) => s.replace(eval(re), '')", [A_IST_TS, A_RE]) if sp else A_IST_TS
    neg = lambda q: pg.evaluate("([re, q]) => eval(re).test(q)", [NEGATIVA, q])
    # D1 di oggi (0 token): quale distrattore toglierebbe già il filtro locale
    for v in voci:
        k = pg.evaluate("d => FiltroQuiz.daTogliere(d)", {'t': 'mcq', 'q': v['domanda'], 'o': v['app']})
        v['d1'] = v['app'][k] if k else None

    def chiedi(msgs, ruolo):
        t0 = time.time(); k = hashlib.sha256(json.dumps([msgs, ruolo, a.finto], ensure_ascii=False).encode()).hexdigest()[:24]; f = os.path.join(CACHE, k + '.json')
        if os.path.exists(f):
            r = json.load(open(f, encoding='utf-8')); chiamate.append({'braccio': braccio_ora[0], 'modello': r['modello'], 'cache': True, 'in': 0, 'out': 0, 's': 0}); return r
        try:
            r = pg.evaluate("async ([m, ruolo]) => { const r = await IA.chiedi(m, ruolo, { temp: 0, attendi: 70e3 }); return { j: r.j, modello: r.prov + ':' + r.modello, uso: r.uso || null }; }", [msgs, ruolo])
        except Exception as e:
            print('  errore', str(e)[:200], flush=True); chiamate.append({'errore': str(e)[:200], 's': round(time.time() - t0, 1)}); return None
        chiamate.append({'braccio': braccio_ora[0], 'modello': r['modello'], 'in': (r.get('uso') or {}).get('in'), 'out': (r.get('uso') or {}).get('out'), 's': round(time.time() - t0, 1)})
        if r.get('j'): json.dump(r, open(f, 'w', encoding='utf-8'), ensure_ascii=False)
        return r

    braccio_ora = ['']
    for braccio in a.bracci.split(','):
        t0 = time.time(); braccio_ora[0] = braccio
        lb = lotti if braccio == 'A' else lotti_c
        for n, lot in enumerate(lb[:a.max or None]):
            if braccio == 'A':
                corr = [{'i': i, 'domanda': v['domanda'], **({'forma': 'negativa'} if neg(v['domanda']) else {}), 'corretta': v['app'][0],
                         'distrattori': [{'n': k + 1, 'opzione': o} for k, o in enumerate(v['app'][1:])], 'passaggi': v['passi'], 'citazioni': v['citazioni']} for i, v in enumerate(lot)]
                cc = [c for v in lot for c in v['citazioni']]
                fonti = pg.evaluate("([t, c]) => CervelloQuiz.finestra([{ nome: '', id: '', pagine: '', testo: t }], c, t)", [lot[0]['fonti'], cc])
                r = chiedi([{'role': 'system', 'content': A_SIS}, {'role': 'user', 'content': A_IST + json.dumps(corr, ensure_ascii=False) + '\nFONTI:\n' + fonti}], a.ruolo_a)
                j = (r or {}).get('j') or {}; arr = j.get('correzioni') or j.get('corrections') or (j if isinstance(j, list) else [])
                for i, v in enumerate(lot):
                    x = next((y for y in arr if isinstance(y, dict) and str(y.get('i')) == str(i)), None)
                    deb = x.get('distrattori_deboli') if x else None
                    ris[v['id']]['A'] = None if not isinstance(deb, list) else {
                        'segnati': [v['app'][k + 1] for k, y in enumerate(deb[:4]) if y is True],
                        'errati_no': [v['app'][k + 1] for k, y in enumerate((x.get('distrattori_errati') or [])[:4]) if y is False],
                        'sostituti': x.get('distrattori_nuovi') or None, 'modello': r['modello']}
            else:
                dom = [{'i': i, 'domanda': v['domanda'], 'opzioni': dict(zip(LETTERE, v['rimescolate']))} for i, v in enumerate(lot)]
                r = chiedi([{'role': 'system', 'content': C_SIS}, {'role': 'user', 'content': C_IST + json.dumps(dom, ensure_ascii=False)}], a.ruolo_c)
                j = (r or {}).get('j') or {}; arr = j.get('risposte') or j.get('answers') or (j if isinstance(j, list) else [])
                for i, v in enumerate(lot):
                    x = next((y for y in arr if isinstance(y, dict) and str(y.get('i')) == str(i)), None)
                    es = x.get('escluse', x.get('excluded')) if x else None
                    if not isinstance(es, list): ris[v['id']]['C'] = None; continue
                    idx = sorted({k for k in map(lettere, es) if k is not None and k < len(v['rimescolate'])}); mot = x.get('motivi') or {}
                    sc = lettere(x.get('scelta')) if x.get('scelta') is not None else None
                    ris[v['id']]['C'] = {'segnati': [v['rimescolate'][k] for k in idx if k != v['indicata']], 'corretta_esclusa': v['indicata'] in idx,
                                         'scelta_giusta': sc == v['indicata'], 'motivi': {LETTERE[k]: mot.get(LETTERE[k]) for k in idx}, 'modello': r['modello']}
            print('  %s lotto %d/%d %s' % (braccio, n + 1, len(lb), (chiamate[-1].get('modello') or 'ERRORE')), flush=True)
        print('braccio %s: %ds' % (braccio, time.time() - t0), flush=True)
    b.close()
srv.shutdown()

# ---------- misura ----------
nn = lambda s: re.sub(r'\W+', ' ', str(s).lower()).strip()
def centrato(v, segnati): return any(len(nn(s)) >= 2 and nn(s) in nn(v['nota']) for s in segnati)
righe = []
for br in a.bracci.split(','):
    for soglia in ((1, 2) if br == 'C' else (1,)):
        for lingua in ('tutte', 'it', 'en'):
            vs = [v for v in voci if lingua == 'tutte' or v['lingua'] == lingua]
            seg = lambda v: (ris[v['id']].get(br) or {}).get('segnati') or []
            bo, bu = [v for v in vs if v['classe'] == 'bocciata'], [v for v in vs if v['classe'] == 'buona']
            kb, ku = sum(len(seg(v)) >= soglia for v in bo), sum(len(seg(v)) >= soglia for v in bu)
            righe.append({'braccio': br, 'soglia': soglia, 'lingua': lingua, 'bocciate': len(bo), 'segnate': kb, 'sens': wilson(kb, len(bo)),
                          'buone': len(bu), 'falsi': ku, 'fa': wilson(ku, len(bu)), 'centrati': sum(len(seg(v)) >= soglia and centrato(v, seg(v)) for v in bo),
                          'senza_esito': sum(ris[v['id']].get(br) is None for v in vs),
                          'corretta_esclusa': sum(bool((ris[v['id']].get(br) or {}).get('corretta_esclusa')) for v in vs),
                          'oltre_d1': sum(len(seg(v)) >= soglia and not v['d1'] for v in bo), 'senza_d1': sum(not v['d1'] for v in bo),
                          'unione_d1': sum(len(seg(v)) >= soglia or bool(v['d1']) for v in bo), 'unione_d1_falsi': sum(len(seg(v)) >= soglia or bool(v['d1']) for v in bu)})
d1b, d1u = sum(bool(v['d1']) for v in voci if v['classe'] == 'bocciata'), sum(bool(v['d1']) for v in voci if v['classe'] == 'buona')
tok = collections.defaultdict(lambda: [0, 0, 0])
for c in chiamate:
    t = tok[c.get('braccio', '?') + ' ' + c.get('modello', 'errore')]; t[0] += 1; t[1] += c.get('in') or 0; t[2] += c.get('out') or 0
print('\nFiltroQuiz.daTogliere (D1, 0 token): bocciate %d/23, buone %d/100' % (d1b, d1u))
print('%-3s %-2s %-5s | %-26s | %-26s | centr | no esito | corr.escl | oltre D1 | ∪D1 sens/falsi' % ('br', '≥', 'ling', 'sensibilità (IC95%)', 'falsi allarmi (IC95%)'))
for x in righe:
    print('%-3s %-2d %-5s | %2d/%-3d %5.1f%% [%4.1f–%5.1f] | %3d/%-3d %5.1f%% [%4.1f–%5.1f] | %5d | %8d | %9d | %4d/%-3d | %d/%d , %d/%d' % (
        x['braccio'], x['soglia'], x['lingua'], x['segnate'], x['bocciate'], *x['sens'], x['falsi'], x['buone'], *x['fa'], x['centrati'], x['senza_esito'], x['corretta_esclusa'], x['oltre_d1'], x['senza_d1'],
        x['unione_d1'], x['bocciate'], x['unione_d1_falsi'], x['buone']))
print('soglia della scheda: sensibilità ≥ 12/23 e falsi allarmi ≤ 10/100; secondario: ≥ 6 delle 12 bocciate che D1 non prende')
for x in righe:
    if x['lingua'] != 'tutte': continue
    p1, p2 = x['segnate'] >= 12 and x['falsi'] <= 10, x['oltre_d1'] >= 6
    x['verdetto'] = {'principale': p1, 'secondario': p2}
    print('VERDETTO braccio %s ≥%d: principale %s (%d/23, %d/100) · secondario %s (%d/%d oltre D1)%s' % (x['braccio'], x['soglia'], 'PASSA' if p1 else 'NON PASSA',
          x['segnate'], x['falsi'], 'PASSA' if p2 else 'NON PASSA', x['oltre_d1'], x['senza_d1'], '' if x['senza_esito'] == 0 else ' — ATTENZIONE: %d senza esito' % x['senza_esito']))
print('chiamate per modello [n, token in, token out]:', dict(tok), '| errori pagina:', errori[:3])
os.makedirs(LAB, exist_ok=True)
out = os.path.join(LAB, 'eliminazione-%s.json' % a.etichetta)
json.dump({'etichetta': a.etichetta, 'finto': a.finto, 'chiavi': CHIAVI, 'lotto': a.lotto, 'lotto_c': a.lotto_c, 'ruoli': {'A': a.ruolo_a, 'C': a.ruolo_c}, 'senzaPerche': sp, 'prompt': {'A': A_IST, 'C': C_IST},
           'righe': righe, 'd1': [d1b, d1u], 'chiamate': chiamate,
           'voci': [{k: v[k] for k in ('id', 'libro', 'classe', 'domanda', 'rimescolate', 'indicata', 'nota', 'd1')} | {'esiti': ris[v['id']]} for v in voci]},
          open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('scritto', os.path.relpath(out, R))
