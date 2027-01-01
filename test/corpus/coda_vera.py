"""Collaudo a corpus · CODA DEL PIANO con AI VERA (09/12/2026). STRUMENTO, non test della suite: chiama i fornitori veri e consuma quota
(le chiavi le inietta il proxy della sessione; l'app riceve chiavi finte). Percorso reale della coda dei piani:
CodaQuizRunner.creaPianoDaPaginePdf → CodaQuizRunner.avanza (lease, priorità, giri automatici) → CervelloQuiz (scrittura + revisore cieco).

Fonte: K argomenti consecutivi dell'indice di un libro del corpus (seme «<seme>:coda»), ognuno un'unità del piano con le sue pagine.
Misure per unità: richieste, pronte, stato finale, lotti, giri automatici, motivi delle sospese, fornitori; per giro: token, tempo, errori.
Controlli a 0 token sulle pronte (come ai_vera.py): C1 citazioni alla lettera nelle pagine dell'unità · C2 ≥ 4 opzioni distinte · C3 nessun doppione.
Uscita (locale, test/artifacts/ è ignorata da git: contiene testo del libro e domande): test/artifacts/coda-<seme>-<etichetta>.json
Fonte locale in testo (09/12, libri dell'utente in italiano, mai nel repo): --testo file.json con {id, titolo, materia, lingua, fonte, unita: [{argomento, pagine: [{n, testo}]}]};
le unità sono prese in ordine (le prime --unita), il PDF non serve.
Uso: IMC_CHIAVI=groq,gemini python3 test/corpus/coda_vera.py --seme 1 --unita 4 --q 12 --etichetta base
11/12 (variante L): --finestra no|0-9 sceglie quante frasi vicine alle citate leggono i revisori (no = braccio A, testo intero del lotto).
11/12 notte (variante L, F): --perche richiesta = niente «perché» dei distrattori in scrittura e revisione (braccio BCF).
12/12: F è accesa per difetto nell'app; per rifare il braccio A serve --perche sempre (insieme a --finestra no).
"""
import argparse, json, os, random, re, sys, time, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..')); sys.path.insert(0, QUI)
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
from scarica import libri, percorso, CARTELLA
from divieto import controlla

a = argparse.ArgumentParser()
a.add_argument('--seme', type=int, required=True)
a.add_argument('--unita', type=int, default=4)
a.add_argument('--q', type=int, default=12)
a.add_argument('--etichetta', default='prova')
a.add_argument('--libro', default='')
a.add_argument('--testo', default='')
a.add_argument('--variante', default='', help="'fatti' = variante B «fatti ancorati» (A/B, 10/12); 'L' = variante L (12/12: domande del cantiere a 0 token, l'AI solo revisore e ripiego); vuoto = percorso di sempre")
a.add_argument('--finestra', default='', choices=['', 'no'] + [str(k) for k in range(10)], help="frasi citate ± k ai revisori (variante L, B): 0-9; 'no' = testo intero del lotto (braccio A del collaudo); vuoto = predefinito dell'app (2)")
a.add_argument('--perche', default='', choices=['', 'richiesta', 'sempre'], help="12/12: F è accesa per difetto (vuoto o 'richiesta' = braccio BCF); 'sempre' = «perché» dei distrattori scritti e revisionati in anticipo (braccio A)")
a.add_argument('--livello', type=int, default=0, choices=[0, 3, 4], help="13/12 (misura U-082, intervento 2): livello L3/L4 che il piano dà a ogni unità → CodaQuizRunner.indicazioni chiede domande di applicazione; 0 = come prima")
a.add_argument('--sim', default='', help="13/12 sera, simulatore (test/corpus/sim/): cartella del ponte; IA.chiedi risponde dalla cache della cartella o mette la richiesta in attesa del modello simulato (sottoagente). Rete chiusa, 0 quota dei fornitori")
a.add_argument('--sel', type=int, default=-1, help="13/12 sera: tiene solo l'unità i della scelta (stesse unità del giro con --unita N, una per processo: più processi in parallelo = più richieste per lotto del simulatore)")
a.add_argument('--solo-indice', action='store_true', help='estrae indice e unità, le stampa ed esce (0 token)')
a.add_argument('--tetto-min', type=int, default=int(os.environ.get('IMC_TETTO_MIN', '45')))
# 13/12 notte (giro g57-fisica: quote esaurite dopo 20 min, poi 1 h 40 min a 0 pronte in più e dati persi alla chiusura forzata):
# senza pronte nuove per --stallo-min minuti il giro si chiude e salva quel che ha (fermo = 'stallo')
a.add_argument('--stallo-min', type=int, default=int(os.environ.get('IMC_STALLO_MIN', '30')))
arg = a.parse_args()
CHIAVI = [x.strip() for x in os.environ.get('IMC_CHIAVI', 'groq,gemini').split(',') if x.strip()]
r = random.Random('%d:coda' % arg.seme)
import hashlib
TESTO = json.load(open(arg.testo, encoding='utf-8')) if arg.testo else None
if TESTO and len({p['n'] for u in TESTO['unita'] for p in u['pagine']}) < sum(len(u['pagine']) for u in TESTO['unita']):   # numeri di pagina doppi: si rinumera
    k = 0
    for u in TESTO['unita']:
        for p in u['pagine']: k += 1; p['n'] = k
if TESTO: LIBRO = dict(TESTO, sha256=hashlib.sha256(json.dumps(TESTO['unita']).encode()).hexdigest(), pagine=0); r.random(); SCELTA = 0
else: LS = libri(); LIBRO = next((x for x in LS if x['id'] == arg.libro), None) or r.choice(LS); SCELTA = r.random()
print('SEME', arg.seme, 'libro', LIBRO['id'], 'chiavi', CHIAVI, 'unità', arg.unita, 'q', arg.q, flush=True)
if not arg.solo_indice: controlla(LIBRO)   # anche con --sim: lì risponde un sottoagente

RADICE = os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', '..', 'dist')))
LINK = os.path.join(RADICE, '__corpus')
if not os.path.islink(LINK): os.symlink(CARTELLA, LINK)
srv, BASE = servi(RADICE)
if not TESTO:
    PDF = percorso(LIBRO)
    if not arg.solo_indice: controlla({**LIBRO, 'pdf': PDF})

UNITA = """async ([sha, titolo, materia, pagine, scelta, k]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  const b = new Uint8Array(await (await fetch('/__corpus/' + sha + '.pdf')).arrayBuffer());
  await PdfCache.conserva('locale-' + sha, b, 'v1');
  const lib = { id: 'cx-' + sha.slice(0, 8), type: 'libro', updatedAt: 0, nome: titolo, materia, fonte: 'auto', mappa: null, pdf: [{ nome: titolo + '.pdf', id: 'locale-' + sha, versione: 'v1', pagine }] };
  await Stato.salva(lib, true);
  const voci = await Biblioteca.estraiIndice(Stato.prendi(lib.id)), l = Stato.prendi(lib.id), tr = l.mappa && l.mappa.tratti[0], sc = tr ? tr.pdfDa - (+tr.stampDa || 1) : 0;
  const buone = voci.map((v, i) => [i, v.pagina, i + 1 < voci.length ? voci[i + 1].pagina - 1 : v.pagina]).filter(x => x[2] - x[1] >= 1 && x[2] - x[1] <= 14);
  const da0 = Math.floor(scelta * Math.max(1, buone.length - k)), scelte = buone.slice(da0, da0 + k), out = [];
  await TestoPdf.con(new Blob([await PdfCache.prendi('locale-' + sha, undefined, 'v1', true)]), async pdf => {
    for (const [i, da, a] of scelte) { const ps = []; for (let p = da + sc; p <= a + sc; p++) ps.push({ n: p, testo: await TestoPdf.pagina(pdf, p, 'spazi') });
      out.push({ voce: i, argomento: voci[i].capitolo, pagine0: [da + sc, a + sc], pagine: ps }); } });
  return out;
}"""

FALSE = {'gemini': "'AIza' + 'x'.repeat(35)", 'groq': "'gsk_' + 'x'.repeat(48)"}
REGISTRA = """() => { const base = IA.chiedi; window._chiamate = [];
  IA.chiedi = async (m, fase, o) => { const t0 = Date.now(), x = { fase: /revisore delle correzioni/.test(m[0].content) ? 'correzioni' : (o && o.fase) || fase, t0, car: m.reduce((s, y) => s + String(y.content).length, 0) };
    window._chiamate.push(x);
    try { const r = await base(m, fase, o); Object.assign(x, { ms: Date.now() - t0, prov: r.prov, modello: r.modello, tokIn: r.uso?.in || 0, tokOut: r.uso?.out || 0 });
      // forma grezza delle domande scritte (tipi e lunghezze dei campi), per capire gli scarti di forma
      if (x.fase === 'genera') { const ds = Array.isArray(r.j) ? r.j : (r.j && (r.j.domande || r.j.items)) || [], tipo = v => Array.isArray(v) ? 'array' + v.length + ':' + [...new Set(v.map(y => typeof y))].join('/') : typeof v;
        x.forma = ds.map(d => d && typeof d === 'object' ? { chiavi: Object.keys(d).join(','), o: tipo(d.o), e: tipo(d.e), ew: tipo(d.ew), cit: tipo(d.cit), q: typeof d.q, es: { o: Array.isArray(d.o) ? d.o.slice(0, 5) : d.o, e: Array.isArray(d.e) ? d.e.slice(0, 2) : d.e, ew: Array.isArray(d.ew) ? d.ew.slice(0, 1) : d.ew } } : typeof d); }
      // risposte del revisore cieco (domande come le ha viste, lettere scelte), per misurare quanto sbaglia lui e non la domanda
      if (x.fase === 'genera') { x.grezzo = r.j; x.arg = (String(m[1] && m[1].content || '').match(/ARGOMENTO: (.*)/) || [])[1]; }   // risposta grezza completa: banco offline del filtro (0 token)
      if (x.fase === 'correzioni') x.rev = { domande: String(m[1].content).split('\\nFONTI:\\n')[0].slice(0, 12000), esiti: r.j };   // 09/12: anche il secondo revisore (09/12 notte: «sulle FONTI:» nel prompt tagliava le domande)
      if (x.fase === 'revisiona') x.rev = { domande: String(m[1].content).split('DOMANDE:')[1]?.split('FONTI:')[0]?.slice(0, 6000) || '', esiti: (r.j && r.j.esiti) || r.j };
      return r; }
    catch (e) { Object.assign(x, { ms: Date.now() - t0, errore: String(e && e.message || e).slice(0, 200) }); throw e; } }; }"""

# un passo della coda; se il router dice di aspettare, aspetta in pagina fino all'ora indicata (tetto 3 min a passo)
PASSO = """async acc => { const r = await CodaQuizRunner.avanza(acc);
  if (r.esito === 'vuoto') await new Promise(ok => setTimeout(ok, 1000));   // 09/12: un lotto in volo o un tentativo più avanti, niente giri a vuoto nel log
  if (r.esito === 'rimandato' || r.esito === 'occupato') { const ms = Math.min(180000, Math.max(2000, (r.prossimoTentativoIl || Date.now() + 15000) - Date.now())); await new Promise(ok => setTimeout(ok, ms)); }
  const ls = await CodaQuiz.lista(acc);
  return { attesa: (r.esito === 'rimandato' || r.esito === 'occupato') && r.prossimoTentativoIl ? r.prossimoTentativoIl - Date.now() : 0, esito: r.esito, errore: r.errore || (r.lavoro && r.lavoro.ultimoErrore) || '', unita: r.lavoro ? r.lavoro.specifica.argomento : '', inCoda: ls.filter(x => x.stato === 'in_coda' || x.stato === 'in_esecuzione').length,
    stati: ls.map(x => [x.specifica.argomento, x.stato, CodaQuiz.valideDi(x.risultati || [], x.revisioni || []), x.specifica.quantita, x.autoGiri || 0]) }; }"""

norm = lambda s: re.sub(r'\s+', ' ', re.sub(r'[‐-―­-]', '-', unicodedata.normalize('NFKC', s or ''))).strip().lower()

proxy = None if arg.sim else (os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy'))
# 13/12 sera, simulatore: IA.chiedi passa da /__sim/ (route di Playwright, nessun file servito); Math.random con seme (seme, unità) per richieste uguali tra varianti
SIM_JS = """() => { IA.chiedi = async (m, fase, o) => {
  const corpo = JSON.stringify({ m, fase, o: o ? { maxOut: o.maxOut || 0, schema: o.schema || null, temp: o.temp } : {} });
  let r = await fetch('/__sim/chiedi', { method: 'POST', body: corpo }), t = await r.text();
  if (r.status === 202) { const k = t; for (;;) { await new Promise(ok => setTimeout(ok, 1500)); r = await fetch('/__sim/r/' + k, { cache: 'no-store' });
    if (r.status === 200) { t = await r.text(); break; } if (r.status === 410) throw new Error('simulatore fermato'); } }
  return { j: IA.parseJsonSicuro(t), modello: 'sim-modello', prov: 'groq', uso: { in: Math.round(corpo.length / 4), out: Math.round(t.length / 4) } }; }; }"""
def ponte_sim(route):
    req = route.request; u = req.url; D = arg.sim
    if u.endswith('/__sim/chiedi'):
        corpo = req.post_data or ''; k = hashlib.sha256(corpo.encode()).hexdigest()[:24]; f = os.path.join(D, 'cache', k + '.txt')
        if os.path.exists(f): route.fulfill(status=200, body=open(f, encoding='utf-8').read()); return
        a_ = os.path.join(D, 'attesa', k + '.json')
        if not os.path.exists(a_):
            x = json.loads(corpo); json.dump({'k': k, 'fonte': LIBRO.get('fonte') or LIBRO.get('url') or '', 'etichetta': arg.etichetta, 'fase': x['fase'], 'o': x['o'], 'm': x['m']}, open(a_ + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(a_ + '.tmp', a_)
        route.fulfill(status=202, body=k); return
    k = u.rsplit('/', 1)[-1]; f = os.path.join(D, 'cache', k + '.txt')
    if os.path.exists(f): route.fulfill(status=200, body=open(f, encoding='utf-8').read())
    elif os.path.exists(os.path.join(D, 'STOP')): route.fulfill(status=410, body='')
    else: route.fulfill(status=404, body='')
if arg.sim:
    for c in ('cache', 'attesa'): os.makedirs(os.path.join(arg.sim, c), exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(proxy={'server': proxy, 'bypass': '127.0.0.1,localhost'} if proxy else None)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    if arg.sim:
        from comune import chiudi_rete
        ctx.route('**/__sim/**', ponte_sim); chiudi_rete(ctx, forza=True)
        sm = int(hashlib.sha256(('%d:%d' % (arg.seme, arg.sel)).encode()).hexdigest()[:8], 16)
        ctx.add_init_script("(() => { let a = %d; Math.random = () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; })()" % sm)
    pg = ctx.new_page(); pg.set_default_timeout(600000); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)[:200]))
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    unita = [dict(u, voce=i, pagine0=[u['pagine'][0]['n'], u['pagine'][-1]['n']]) for i, u in enumerate(TESTO['unita'][:arg.unita])] if TESTO else \
        pg.evaluate(UNITA, [LIBRO['sha256'], LIBRO['titolo'], LIBRO['materia'], LIBRO['pagine'], SCELTA, arg.unita])
    if arg.sel >= 0: unita = [unita[arg.sel]]
    for u in unita: print('  unità', u['voce'], u['argomento'][:60], 'pp.', u['pagine0'], sum(len(x['testo']) for x in u['pagine']), 'car', flush=True)
    if arg.solo_indice: b.close(); sys.exit(0)
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); }")
    for prov in CHIAVI:
        pg.evaluate("p => IA.impostaChiave(p, (%s)[p] || 'x'.repeat(40))" % ('{ ' + ', '.join('%s: %s' % kv for kv in FALSE.items()) + ' }'), prov)
    if arg.sim: pg.evaluate(SIM_JS)
    pg.evaluate(REGISTRA)
    pg.evaluate("v => v ? localStorage.setItem('imc-quiz-variante', v) : localStorage.removeItem('imc-quiz-variante')", arg.variante)
    pg.evaluate("v => v ? localStorage.setItem('imc-quiz-finestra', v) : localStorage.removeItem('imc-quiz-finestra')", arg.finestra)
    pg.evaluate("v => v ? localStorage.setItem('imc-quiz-perche', v) : localStorage.removeItem('imc-quiz-perche')", arg.perche)
    ACC = pg.evaluate("CodaQuiz.accountAttuale()")
    pagine = sorted({x['n']: x for u in unita for x in u['pagine']}.values(), key=lambda x: x['n'])
    piano = {'totale': arg.q * len(unita), 'avvisi': [], 'perMicrostep': [{'id': 'u%d' % i, 'quantita': arg.q, 'motivi': [], 'argomento': u['argomento'], 'pagine0': u['pagine0'], **({'livello': arg.livello} if arg.livello else {})} for i, u in enumerate(unita)]}
    pg.evaluate("""async ([acc, id, pagine, materia, piano]) => { await CodaQuizRunner.creaPianoDaPaginePdf(acc, id, 'v1', pagine, { materia, pianoId: 'pk-collaudo', quantita: 1 }, piano); }""",
                [ACC, 'cx-' + LIBRO['sha256'][:8], pagine, LIBRO['materia'], piano])
    # 13/12 (U-082): il livello deve arrivare ai lavori e alle indicazioni del prompt, prima di spendere quota
    lv = pg.evaluate("async acc => (await CodaQuiz.lista(acc)).map(x => [x.specifica.livello || 0, /livello L[34]/.test(CodaQuizRunner.indicazioni(x.specifica))])", ACC)
    print('  livello dei lavori', lv, flush=True)
    if arg.livello and not all(v and ok for v, ok in lv): print('ERRORE: livello non arrivato ai lavori'); b.close(); sys.exit(3)
    t0 = time.time(); tetto = t0 + 60 * arg.tetto_min; passi = []; fermo = False; quota = 0; ultime = (-1, t0)
    while True:
        s = pg.evaluate(PASSO, ACC); s['t'] = round(time.time() - t0); passi.append(s)
        print('  %4ds %-11s %-40s %s %s' % (s['t'], s['esito'], s['unita'][:40], ' '.join('%d/%d%s' % (v, q, ('a%d' % g) if g else '') + ('P' if st == 'in_pausa' else '✓' if st == 'completato' else '') for _, st, v, q, g in s['stati']), s['errore'][:90]), flush=True)
        if s['esito'] == 'vuoto' and not s['inCoda']: break
        if time.time() > tetto: fermo = True; break
        np = sum(min(v, q) for _, _, v, q, _ in s['stati'])
        if np > ultime[0]: ultime = (np, time.time())
        elif time.time() - ultime[1] > 60 * arg.stallo_min: fermo = 'stallo'; print('  fermo: nessuna pronta nuova da %d min (%d pronte)' % (arg.stallo_min, np), flush=True); break
        # 09/12: tutti i fornitori in pausa per più di 10 minuti → il giro si chiude (le quote gratuite ripartono a ore)
        if s['esito'] == 'rimandato' and s.get('attesa', 0) > 600000:
            quota += 1
            if quota >= 2: fermo = 'quota'; print('  fermo: tutti i fornitori in pausa per %d min' % (s['attesa'] // 60000), flush=True); break
        else: quota = 0
    out = pg.evaluate("""async acc => { const ls = await CodaQuiz.lista(acc), c = window._chiamate || [];
      const perProv = {}; for (const x of c) { const k = (x.prov || 'errore') + (x.modello ? ':' + x.modello : ''); const s = perProv[k] = perProv[k] || { chiamate: 0, errori: 0, tokIn: 0, tokOut: 0, ms: 0 };
        s.chiamate++; s.errori += x.errore ? 1 : 0; s.tokIn += x.tokIn || 0; s.tokOut += x.tokOut || 0; s.ms += x.ms || 0; }
      return { lavori: ls.map(l => ({ argomento: l.specifica.argomento, quantita: l.specifica.quantita, stato: l.stato, ultimoErrore: l.ultimoErrore, autoGiri: l.autoGiri || 0,
        lotti: (l.checkpoint || []).map(x => ({ richieste: x.richieste, ottenute: x.ottenute, provider: x.provider, modello: x.modello, esiti: (x.misure || []).filter(m => m.fase === 'esito'), riparate: (x.misure || []).reduce((t, m) => t + (m.riparate || 0), 0) })), risultati: l.risultati || [],
        sospese: [...(l.revisioni || []), ...(l.revisioniStoriche || [])].map(r => ({ motivi: r.motivi, q: String(r.domanda.domanda || '').slice(0, 200), o: r.domanda.opzioni, cit: r.domanda.citazioni, daVerificare: !!r.domanda.daVerificare })),
        pagine0: [l.specifica.pagineDa, l.specifica.pagineA] })),
        chiamate: c, perProv, tokIn: c.reduce((t, x) => t + (x.tokIn || 0), 0), tokOut: c.reduce((t, x) => t + (x.tokOut || 0), 0) }; }""", ACC)
    b.close()

testo_u = {u['argomento']: norm(' '.join(x['testo'] for x in u['pagine'])) for u in unita}
tot_r = tot_p = 0; righe = []; motivi = {}; altri = []; ctrl = {'C1': 0, 'C2': 0, 'C3': 0, 'n': 0}
for l in out['lavori']:
    F = testo_u.get(l['argomento'], ''); radici = set()
    for d in l['risultati']:
        cits = d.get('citazioni') or []
        cits = [re.sub(r'^\[\[[^\]]*\]\]\s*', '', str(c if isinstance(c, str) else (c.get('t') or c.get('testo') or c.get('text') or ''))) for c in (cits if isinstance(cits, list) else [cits])]
        ctrl['C1'] += bool(cits) and all(norm(c)[:160] in F for c in cits if c)
        o = d.get('opzioni') or []; ctrl['C2'] += (d.get('tipo') != 'mcq') or (len(o) >= 4 and len(set(map(str, o))) == len(o) and bool(str(o[0]).strip()))
        rad = norm(d.get('domanda', ''))[:60]; ctrl['C3'] += rad not in radici; radici.add(rad); ctrl['n'] += 1
    for x in l['lotti']:   # classi dei motivi (controlli locali + revisore) dalle misure del cervello, anche per le scartate che non diventano sospese
        for e in x.get('esiti') or []:
            ctrl['candidate'] = ctrl.get('candidate', 0) + (e.get('candidate') or 0); ctrl['revisionate'] = ctrl.get('revisionate', 0) + (e.get('revisionate') or 0)
            for k, n in (e.get('motivi') or {}).items(): motivi[k] = motivi.get(k, 0) + n
            altri.extend(m for m in (e.get('altri') or []) if m not in altri)   # 10/12: testi dei motivi «altro»
    lotti_vuoti = sum(1 for x in l['lotti'] if not (x.get('esiti') or []))   # lotto senza esito: nessuna candidata (errore del fornitore o risposta vuota)
    ctrl['lottiSenzaEsito'] = ctrl.get('lottiSenzaEsito', 0) + lotti_vuoti
    pronte = len(l['risultati']); tot_r += l['quantita']; tot_p += min(pronte, l['quantita'])
    righe.append({'argomento': l['argomento'][:60], 'q': l['quantita'], 'pronte': pronte, 'stato': l['stato'], 'lotti': len(l['lotti']), 'auto': l['autoGiri'],
                  'richieste': sum(x['richieste'] for x in l['lotti']), 'ottenute': sum(x['ottenute'] for x in l['lotti']), 'sospese': len(l['sospese']), 'motivo': l['ultimoErrore']})
s = time.time() - t0
# 12/12 criterio 8 di «motore quiz pronto» (utente): tempo di creazione. tPrimaSessione = secondi alla 12ª pronta (si può già studiare);
# minPer200 = proiezione lineare a 200 pronte (ottimistica: a 200 le quote gratuite pesano di più); con oltreTetto il tempo è censurato (vero > misurato)
t12 = next((x['t'] for x in passi if sum(min(v, q) for _, _, v, q, _ in x['stati']) >= 12), None)
riassunto = {'seme': arg.seme, 'libro': LIBRO['id'], 'fonte': LIBRO.get('fonte') or LIBRO.get('url') or '', 'etichetta': arg.etichetta, 'variante': arg.variante, 'finestra': arg.finestra, 'perche': arg.perche, 'livello': arg.livello, 'chiavi': CHIAVI, 'unita': len(unita), 'q': arg.q,
             'richieste': tot_r, 'pronte': tot_p, 'tasso': round(tot_p / tot_r, 3) if tot_r else 0, 'complete': sum(1 for x in righe if x['stato'] == 'completato'),
             'resaLotti': round(sum(x['ottenute'] for x in righe) / max(1, sum(x['richieste'] for x in righe)), 3),
             's': round(s), 'oltreTetto': fermo, 'tPrimaSessione': t12, 'sPerPronta': round(s / tot_p, 1) if tot_p else None, 'minPer200': round(s / tot_p * 200 / 60, 1) if tot_p else None, 'chiamate': len(out['chiamate']), 'errori': len([x for x in out['chiamate'] if x.get('errore')]),
             'tokIn': out['tokIn'], 'tokOut': out['tokOut'], 'tokPerPronta': round((out['tokIn'] + out['tokOut']) / tot_p) if tot_p else None,
             'C1': ctrl['C1'], 'C2': ctrl['C2'], 'C3': ctrl['C3'], 'controllate': ctrl['n'], 'candidate': ctrl.get('candidate', 0), 'revisionate': ctrl.get('revisionate', 0), 'lottiSenzaEsito': ctrl.get('lottiSenzaEsito', 0),
             # 09/12 ⭐ scarto minimo: (candidate − pronte) / candidate 
             'riparate': sum(x.get('riparate', 0) for l in out['lavori'] for x in l['lotti']),
             'ridotte': sum(e.get('ridotte', 0) for l in out['lavori'] for x in l['lotti'] for e in x['esiti']), 'scarto': round(1 - sum(x['pronte'] for x in righe) / ctrl['candidate'], 3) if ctrl.get('candidate') else None, 'motivi': dict(sorted(motivi.items(), key=lambda x: -x[1])[:12]), 'altri': altri[:20],
             'perProv': out['perProv'], 'unitaDett': righe, 'erroriPagina': errori}
os.makedirs(os.path.join(QUI, '..', 'artifacts'), exist_ok=True)
json.dump({**riassunto, 'lavori': out['lavori'], 'chiamateTutte': out['chiamate'], 'passi': passi, 'fonti': unita},
          open(os.path.join(QUI, '..', 'artifacts', 'coda-%d-%s.json' % (arg.seme, arg.etichetta)), 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in riassunto.items() if k not in ('perProv',)}, ensure_ascii=False, indent=1))
