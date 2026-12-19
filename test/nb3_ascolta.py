"""NB-3 (10/12/2026, scelta dell'utente: «🔊 Ascolta» al posto del copione AI a due voci). 0 token, voce del sistema (speechSynthesis).
La voce legge la domanda e le opzioni nell'ordine mostrato, aspetta il tocco dello studente, poi dice l'esito, la risposta giusta e la
prima frase della spiegazione. Le risposte passano dal quiz e dalle carte di sempre (StatQ, FSRS): nessun lettore o archivio nuovo.
- A: nel quiz c'è «Ascolta», spento; da spento non si dice nulla.
- B: acceso → domanda e opzioni «A: …» nell'ordine a schermo, voce italiana per la domanda in italiano (fisiologia).
- C: dopo il tocco → «Giusto.», la risposta, la prima frase della spiegazione; la risposta conta come sempre (StatQ n=1, ok=1).
- D: domanda in inglese (economia) → voce inglese per tutto, anche l'esito dell'app («Wrong.», 154 del 17/12: una voce per lettura).
- E: la scelta resta (localStorage, per dispositivo); spegnere o chiudere il quiz ferma la voce.
- F: flashcard: con «Ascolta» acceso la voce legge il fronte e, dopo «Mostra risposta», il retro.
- G: senza speechSynthesis il pulsante non c'è. H: voce tutorial in ELENCO. I: nessun errore JS.
Servizi simulati: speechSynthesis (registra le frasi e la lingua, finisce subito)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

VOCE = """(() => { window.__detto = [];
  class U { constructor(t) { this.text = t; this.lang = ''; } }
  const s = { speak(u) { __detto.push({ t: u.text, l: u.lang }); setTimeout(() => u.onend && u.onend(), 0); }, cancel() { __detto.push({ stop: 1 }); },
    getVoices() { return [{ lang: 'it-IT', localService: true, name: 'it' }, { lang: 'en-US', localService: true, name: 'en' }]; } };
  Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = U; })()"""
SENZA = "(() => { Object.defineProperty(window, 'speechSynthesis', { value: undefined, configurable: true }); window.SpeechSynthesisUtterance = undefined; })()"
QUIZ = """() => { const dom = [
    { id: 'nb3-q1', sk: 'qc-nb3', t: 'mcq', lv: 'Sbarramento', q: 'Quale ione esce dalla cellula durante la ripolarizzazione?', o: ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro', 'Il magnesio'],
      e: 'Durante la ripolarizzazione si aprono i canali del potassio e il potassio esce dalla cellula. Il sodio entra invece nella depolarizzazione.', cit: [{ t: 'x', f: 'fisio.pdf, p. 11' }] },
    { id: 'nb3-q2', sk: 'qc-nb3', t: 'mcq', lv: 'Sbarramento', q: 'Which policy is used when the government increases spending to boost demand?', o: ['Expansionary fiscal policy', 'Contractionary monetary policy', 'A trade embargo', 'A price ceiling', 'A currency peg'],
      e: 'Expansionary fiscal policy raises government spending or cuts taxes in order to increase aggregate demand. It is used in recessions.', cit: [{ t: 'x', f: 'econ.pdf, p. 9' }] }];
  return Stato.salva({ id: 'qc-nb3', type: 'qcreato', updatedAt: 0, titolo: 'Quiz NB3', materia: 'Fisiologia', argomento: 'x', cosa: 'mcq', fonti: [], domande: dom, creato: '2026-12-10', modelli: [], scartate: 0 }, true); }"""
APRI = "async () => { await caricaStrumentiQuiz(); CreaQuiz.apri(Stato.prendi('qc-nb3')); }"
detto = lambda pg: pg.evaluate("() => __detto.filter(x => x.t)")
def certezza(pg):   # «Allenamento neuro»: prima quanto sei sicuro, come fa lo studente
    if pg.locator('[data-cert="3"]').count(): pg.locator('[data-cert="3"]').click()

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}); ctx.add_init_script(VOCE)
    pg = ctx.new_page(); pagina_err = []; pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(QUIZ); pg.evaluate(APRI); pg.wait_for_selector('.qz-opz-b', timeout=10000)
    # sotto carico «Quiz creati in app» resta sopra il quiz e intercetta i tocchi: tengo solo il visore del quiz
    stray = "() => document.querySelectorAll('.visore').forEach(v => { if (!v.querySelector('.qz-opz-b')) v.remove(); })"
    pg.evaluate(stray)
    tasto = pg.locator('[data-az="ascolta"]')
    ok(tasto.count() == 1 and tasto.get_attribute('aria-pressed') == 'false' and not detto(pg), 'A: «Ascolta» nel quiz, spento, nessuna frase detta')
    tasto.click(); pg.wait_for_function("() => __detto.filter(x => x.t).length >= 6", timeout=5000)
    d = detto(pg); opz = [re.sub(r'\s+', ' ', t).strip() for t in pg.locator('.qz-opz-b').all_inner_texts()]
    attese = ['%s: %s.' % ('ABCDE'[k], re.sub(r'^[A-E]\s*', '', o)) for k, o in enumerate(opz)]
    ok(d[0]['t'].startswith('Quale ione esce') and [x['t'] for x in d[1:6]] == attese and d[0]['l'] == 'it-IT',
       'B: domanda e opzioni nell’ordine a schermo, voce italiana (%s)' % [(x['t'][:30], x['l']) for x in d[:3]])
    pg.evaluate("() => { __detto.length = 0; }")
    certezza(pg); pg.locator('.qz-opz-b', has_text='Il potassio').click(); pg.wait_for_function("() => __detto.some(x => x.t === 'Giusto.')", timeout=5000)
    d = [x['t'] for x in detto(pg)]
    sq = pg.evaluate("() => { const s = Stato.prendi('sq-nb3-q1'); return s ? [s.n, s.ok] : null; }")
    ok(d[:3] == ['Giusto.', 'La risposta è:', 'Il potassio.'] and d[3].startswith('Durante la ripolarizzazione') and d[3].endswith('cellula.') and len(d) == 4,
       'C: dopo il tocco esito, risposta e prima frase della spiegazione (%s)' % d)
    ok(sq == [1, 1], 'C: la risposta conta come sempre (StatQ %s)' % sq)
    pg.evaluate("() => { __detto.length = 0; }")
    pg.locator('[data-az="avanti"]').click(); pg.wait_for_function("() => __detto.some(x => x.t && /^Which policy/.test(x.t))", timeout=5000)
    d = detto(pg); q = [x for x in d if x['t'].startswith('Which policy')][0]
    pg.evaluate("() => { __detto.length = 0; }")
    certezza(pg); pg.locator('.qz-opz-b', has_text='A trade embargo').click(); pg.wait_for_function("() => __detto.some(x => x.t === 'Wrong.')", timeout=5000)
    d2 = detto(pg); lingue = {x['t']: x['l'] for x in d2}
    ok(q['l'] == 'en-US' and lingue.get('Wrong.') == 'en-US' and lingue.get('The answer is:') == 'en-US' and lingue.get('Expansionary fiscal policy.') == 'en-US' and set(lingue.values()) == {'en-US'},
       'D: lettura inglese tutta con la voce inglese, esito dell’app compreso (%s)' % lingue)
    pref = pg.evaluate("() => localStorage.getItem('imc-ascolta')")
    pg.evaluate("() => { __detto.length = 0; }")
    pg.locator('[data-az="ascolta"]').click()
    spento = pg.evaluate("() => __detto.some(x => x.stop)") and pg.locator('[data-az="ascolta"]').get_attribute('aria-pressed') == 'false'
    ok(pref == '1' and spento and pg.evaluate("() => localStorage.getItem('imc-ascolta')") != '1', 'E: la scelta resta sul dispositivo; spegnere ferma la voce (pref=%s, spento=%s)' % (pref, spento))
    pg.locator('[data-az="ascolta"]').click(); pg.evaluate("() => { __detto.length = 0; }")
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.qz-opz-b')", timeout=5000)
    ok(pg.evaluate("() => __detto.some(x => x.stop)"), 'E: chiudere il quiz ferma la voce')
    # F: flashcard, con «Ascolta» già acceso (stessa preferenza)
    # la chiusura del quiz riapre «Quiz creati in app» dopo il caricamento di crea.js (src/07-creaquiz.ts, chiudi: elenco()): si aspetta
    # che compaia prima di toglierla. 19/12 (CI 50525527184): tolta prima che arrivasse, compariva dopo sopra le carte e prendeva il clic.
    pg.wait_for_selector('.visore[data-titolo*="Quiz creati"]', state='attached', timeout=10000)
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
    pg.evaluate("""() => { Stato.salva({ id: 'mz-nb3', type: 'mazzo', updatedAt: 0, nome: 'Mazzo NB3' }, true);
      Carte.riempi('mz-nb3', [{ f: 'Che cosa fa la pompa sodio-potassio?', r: 'Porta fuori 3 ioni sodio e dentro 2 ioni potassio.', tag: 't' }]); __detto.length = 0; avviaCarte(['mz-nb3'], 'NB3'); }""")
    pg.wait_for_function("() => __detto.some(x => x.t && /pompa sodio-potassio/.test(x.t))", timeout=5000)
    ok(pg.locator('.visore [data-az="ascolta"][aria-pressed="true"]').count() == 1, 'F: nelle flashcard «Ascolta» è già acceso (stessa preferenza)')
    # 12/12: Stato.salva del mazzo ridisegna la lista «Quiz creati in app» tolta sopra, che a volte ricompariva sopra le carte e prendeva il clic (intermittente)
    pg.evaluate("() => { document.querySelectorAll('.visore[data-titolo*=\"Quiz creati\"]').forEach(v => v.remove()); __detto.length = 0; }")
    pg.locator('.carte-mostra').click()
    ok(attesa(lambda: pg.wait_for_function("() => __detto.some(x => x.t && /3 ioni sodio/.test(x.t))", timeout=5000)), 'F: dopo «Mostra risposta» la voce legge il retro')
    # G: senza voce di sistema
    pg2 = b.new_context(viewport={'width': 360, 'height': 800}); pg2.add_init_script(SENZA); q2 = pg2.new_page()
    q2.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); q2.wait_for_selector('.tabbar')
    q2.evaluate(QUIZ); q2.evaluate(APRI); q2.wait_for_selector('.qz-opz-b', timeout=10000)
    q2.evaluate(stray)
    ok(q2.locator('[data-az="ascolta"]').count() == 0, 'G: senza speechSynthesis il pulsante non c’è')
    src = open(os.path.join(QUI, '..', 'src', 'su-richiesta', '07-aiuti.ts'), encoding='utf-8').read()
    ok(re.search(r"id: 'ascolta'", src) is not None, 'H: voce tutorial «ascolta» in ELENCO')
    ok(not pagina_err, 'I: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
