"""Allineamento 2 di R3 (18/12/2026): la velocità della voce visibile e regolabile anche in quiz e flashcard, non solo nella lezione.
Una sola velocità (`imc-voce-ritmo`, Ascolta.metti) per quiz, flashcard e lezione; nessun tasto nuovo nella barra del quiz.
- A: quiz con «Ascolta» acceso a 1×: il 🔊 (icona del set) non mostra la velocità.
- B: 🔊 tenuto premuto (tasto destro): «Scegli la voce» + 4 velocità, al massimo 6 voci, quella in uso segnata.
- C: scelta 1,25× → salvata, il 🔊 mostra «1,25×», la frase dopo esce a 1,25.
- D: flashcard: il 🔊 acceso mostra la stessa velocità; spento, solo 🔊.
- E: Altro › Aspetto › Suoni e voce › «Velocità della voce» mostra 1,25× e la cambia per tutti (0,8×).
- F: barra del quiz su una riga a 360 px (nessuno scorrimento laterale). G: Wind (ELENCO `ascolta` e NOVITA) ne parla. H: nessun errore JS.
Servizi simulati: speechSynthesis (registra frase, lingua e velocità, finisce subito)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, aiuti_con_archivio

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

VOCE = """(() => { window.__detto = [];
  class U { constructor(t) { this.text = t; this.lang = ''; this.rate = 1; } }
  const s = { speak(u) { __detto.push({ t: u.text, l: u.lang, r: u.rate }); setTimeout(() => u.onend && u.onend(), 0); }, cancel() { __detto.push({ stop: 1 }); },
    getVoices() { return [{ lang: 'it-IT', localService: true, name: 'it' }, { lang: 'en-US', localService: true, name: 'en' }]; } };
  Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = U;
  localStorage.setItem('imc-ascolta', '1'); })()"""
# due materie e due lingue, come vuole la regola dell'universalità: fisiologia IT, economia EN
QUIZ = """() => { const dom = [
    { id: 'av-q1', sk: 'qc-av', t: 'mcq', lv: 'Sbarramento', q: 'Quale ione esce dalla cellula durante la ripolarizzazione?', o: ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro', 'Il magnesio'],
      e: 'Durante la ripolarizzazione il potassio esce dalla cellula.', cit: [{ t: 'x', f: 'fisio.pdf, p. 11' }] },
    { id: 'av-q2', sk: 'qc-av', t: 'mcq', lv: 'Sbarramento', q: 'Which policy is used when the government increases spending to boost demand?', o: ['Expansionary fiscal policy', 'Contractionary monetary policy', 'A trade embargo', 'A price ceiling', 'A currency peg'],
      e: 'Expansionary fiscal policy raises government spending to increase aggregate demand.', cit: [{ t: 'x', f: 'econ.pdf, p. 9' }] }];
  return Stato.salva({ id: 'qc-av', type: 'qcreato', updatedAt: 0, titolo: 'Quiz velocità', materia: 'Fisiologia', argomento: 'x', cosa: 'mcq', fonti: [], domande: dom, creato: '2026-12-18', modelli: [], scartate: 0 }, true); }"""
APRI = "async () => { await caricaStrumentiQuiz(); CreaQuiz.apri(Stato.prendi('qc-av')); }"
stray = "() => document.querySelectorAll('.visore').forEach(v => { if (!v.querySelector('.qz-opz-b, .carte-area')) v.remove(); })"
testo = lambda pg: pg.locator('.visore [data-az="ascolta"]').first.inner_text().strip()
def certezza(pg):
    if pg.locator('[data-cert="3"]').count(): pg.locator('[data-cert="3"]').click()

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}); ctx.add_init_script(VOCE)
    pg = ctx.new_page(); pagina_err = []; pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate(QUIZ); pg.evaluate(APRI); pg.wait_for_selector('.qz-opz-b', timeout=10000); pg.evaluate(stray)
    ok(testo(pg) == '', 'A: acceso a 1×, il 🔊 non mostra la velocità (%r)' % testo(pg))
    # B: tocco prolungato (qui tasto destro, stessa strada di lungo())
    pg.locator('.visore [data-az="ascolta"]').first.click(button='right'); pg.wait_for_selector('.lungo-menu')
    voci = [re.sub(r'\s+', ' ', t).strip() for t in pg.locator('.lungo-menu .lungo-voce').all_inner_texts()]
    vel = [v for v in voci if v.startswith('Velocità')]
    ok(len(voci) <= 6 and voci[0].startswith('Scegli la voce') and len(vel) == 4 and [v for v in vel if 'in uso' in v] == [v for v in vel if v.startswith('Velocità 1×')],
       'B: «Scegli la voce» + 4 velocità, quella in uso segnata (%s)' % voci)
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")   # lungo(): il clic entro 500 ms dal tocco prolungato è ignorato
    pg.locator('.lungo-voce', has_text='Velocità 1,25×').click(); pg.wait_for_function("() => localStorage.getItem('imc-voce-ritmo') === '1.25'", timeout=3000)
    pg.wait_for_function("() => /1,25×/.test(document.querySelector('.visore [data-az=\"ascolta\"]').textContent)", timeout=3000)
    pg.evaluate("() => { __detto.length = 0; }")
    certezza(pg); pg.locator('.qz-opz-b', has_text='Il potassio').click(); pg.wait_for_function("() => __detto.some(x => x.t === 'Giusto.')", timeout=5000)
    r = pg.evaluate("() => __detto.filter(x => x.t).map(x => x.r)")
    ok(testo(pg) == '1,25×' and r and all(abs(x - 1.25) < 1e-6 for x in r), 'C: 1,25× salvata, mostrata sul 🔊 (%r) e usata (%s)' % (testo(pg), r[:3]))
    # F: barra del quiz su una riga a 360 px
    larga = pg.evaluate("() => { const s = document.querySelector('.qz-stat'); return [s.scrollWidth <= s.clientWidth + 1, document.documentElement.scrollWidth <= innerWidth]; }")
    ok(larga == [True, True], 'F: barra del quiz senza scorrimento laterale a 360 px (%s)' % larga)
    # inglese, stessa velocità
    pg.evaluate("() => { __detto.length = 0; }")
    pg.locator('[data-az="avanti"]').click(); pg.wait_for_function("() => __detto.some(x => x.t && /^Which policy/.test(x.t))", timeout=5000)
    en = pg.evaluate("() => __detto.filter(x => x.t && /^Which policy/.test(x.t)).map(x => [x.l, x.r])")
    ok(en and en[0][0] == 'en-US' and abs(en[0][1] - 1.25) < 1e-6, 'C: anche la domanda inglese esce a 1,25 (%s)' % en)
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.qz-opz-b')", timeout=5000)
    # 19/12: chiudere il quiz apre «Quiz creati in app» dopo il caricamento del chunk crea.js (CreaQuiz elenco()): si aspetta che arrivi,
    # altrimenti su CI lenta compare sopra la flashcard dopo la pulizia e copre il chip Ascolta (CI 50539900525).
    pg.wait_for_selector('.visore[data-titolo="✨ Quiz creati in app"]', timeout=10000)
    # D: flashcard
    # 19/12 (CI 50531372694): chiudere il quiz riapre «Quiz creati in app» dopo il caricamento di crea.js (07-creaquiz.ts,
    # chiudi: elenco()). Tolto prima che arrivasse, compariva sopra le carte e prendeva il clic su 🔊 (stessa gara di nb3_ascolta).
    pg.wait_for_selector('.visore[data-titolo*="Quiz creati"]', state='attached', timeout=10000)
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
    pg.evaluate("""() => { Stato.salva({ id: 'mz-av', type: 'mazzo', updatedAt: 0, nome: 'Mazzo velocità' }, true);
      Carte.riempi('mz-av', [{ f: 'What does the sodium-potassium pump move?', r: 'Three sodium ions out and two potassium ions in.', tag: 't' }]); avviaCarte(['mz-av'], 'Velocità'); }""")
    pg.wait_for_selector('.carte-area', timeout=5000); pg.evaluate(stray)
    acceso = testo(pg)
    pg.locator('.visore [data-az="ascolta"]').first.click(); spento = testo(pg)
    ok(acceso == '1,25×' and spento == '', 'D: flashcard, acceso %r, spento %r' % (acceso, spento))
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
    # E: Altro › Aspetto
    pg.click('.tabbar >> text=Altro'); pg.click('.riga-gruppo >> text=Aspetto')
    pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click()   # 19/12: velocità nel foglio «Suoni e voce»
    sel = pg.locator('.riga', has_text='Velocità della voce').locator('select')
    prima = sel.input_value(); sel.select_option('0.8')
    ok(prima == '1.25' and pg.evaluate("() => localStorage.getItem('imc-voce-ritmo')") == '0.8', 'E: Aspetto mostra 1,25× (%s) e la cambia in 0,8×' % prima)
    src = aiuti_con_archivio()   # 19/12: NOVITA vecchie in test/novita_archivio.json
    voce = re.search(r"id: 'ascolta'[^}]*", src).group(0)
    ok('velocità' in voce and re.search(r"\['2026-12-18', '[^']*velocità[^']*', \['ascolta'\]\]", src) is not None, 'G: Wind sa della velocità (ELENCO e NOVITA)')
    ok(not pagina_err, 'H: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
