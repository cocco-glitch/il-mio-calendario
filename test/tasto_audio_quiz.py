"""L2 (20/12/2026, allineamento di L1 approvato dall'utente): nell'artefatto il tasto audio dell'app Claude (tts.soundButton) va in uno
spazio accanto al 🔊 acceso anche nel quiz e nelle flashcard, non in un angolo sopra i tasti; la velocità cambia mentre la voce legge.
- A quiz con l'ascolto acceso: spazio largo 32–48 px nella riga degli strumenti del visore (il 🔊 del quiz sta a ~220 px, oltre i 120 px del
    contratto tts), entro 120 px dall'alto; testata su una riga, niente scorrimento a 360 px.
- B quiz: la velocità scelta dal 🔊 tenuto premuto va subito alla voce di Claude (setRate), senza attendere la frase dopo.
- A bis: ascolto spento → nessuno spazio vuoto di 40 px in testata; riacceso torna.
- C quiz chiuso: spazio restituito (soundButton(null)).
- D flashcard: spazio accanto al 🔊 nella barra del visore, entro 120 px dall'alto; spento il 🔊, restituito.
- E PWA (dist/, senza window.claude): nessuno spazio in più accanto al 🔊.
Servizi simulati: window.claude (tts con soundButton e setRate), speechSynthesis. Chromium 360×780. Nessuna attesa fissa."""
import os, sys, subprocess
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..'); sys.path.insert(0, QUI)
from comune import servi, attesa, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
srv1, base1 = servi(os.path.join(RAD, 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TTS = """(() => { window.__slot = []; window.__rate = [];
  const tts = { speak: x => new Promise(ok => setTimeout(() => ok({ playedMs: 1 }), 5)), add(x) { return tts.speak(x); }, stop: async () => {},
    pause: async () => {}, resume: async () => {}, setRate: async r => { __rate.push(r); }, onState: () => () => {}, onLine: () => () => {},
    onPosition: () => () => {}, active: () => false,
    // (2b) come il contratto 0.2.111: null nasconde il tasto solo a suono spento; mute() lo spegne
    onSound: f => { __host.f.push(f); return () => { __host.f = __host.f.filter(x => x !== f); }; },
    mute: async () => { __host.suono = false; __host.f.forEach(f => f({ drawn: true, on: false })); },
    soundButton: async el => { if (el) __host.vis = true; else if (!__host.suono) __host.vis = false; __slot.push(el ? (() => { const r = el.getBoundingClientRect(), a = document.querySelector('[data-az="ascolta"]').getBoundingClientRect();
      return { r: [r.left, r.top, r.right, r.bottom], vicino: Math.abs(r.left - a.right) < 16 && Math.abs((r.top + r.bottom) / 2 - (a.top + a.bottom) / 2) < 12 }; })() : null); return true; } };
  window.__host = { vis: false, suono: false, f: [] };
  window.claude = { use: c => c === 'tts' ? Promise.resolve(tts) : Promise.resolve(null) };
  class U { constructor(t) { this.text = t; } }
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak(u) { setTimeout(() => u.onend && u.onend(), 0); }, cancel() {}, getVoices: () => [] } });
  window.SpeechSynthesisUtterance = U; })()"""
QUIZ = """() => Stato.salva({ id: 'qc-ta', type: 'qcreato', updatedAt: 0, titolo: 'Quiz audio', materia: 'Fisiologia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0,
  domande: [{ id: 'ta-q1', sk: 'qc-ta', t: 'mcq', lv: 'Sbarramento', q: 'Quale ione esce durante la ripolarizzazione?', o: ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro'],
    e: 'Esce il potassio.', cit: [{ t: 'x', f: 'fisio.pdf, p. 11' }] }] }, true)"""
APRI = "async () => { await caricaStrumentiQuiz(); CreaQuiz.apri(Stato.prendi('qc-ta')); }"
STRAY = "() => document.querySelectorAll('.visore').forEach(v => { if (!v.querySelector('.qz-opz-b') && !v.querySelector('.carta')) v.remove(); })"
ultimo = lambda pg: [x for x in pg.evaluate("() => __slot") if x][-1]

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(TTS); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); localStorage.setItem('imc-ascolta', '1'); }")
    pg.evaluate(QUIZ); pg.evaluate(APRI); pg.wait_for_selector('.qz-opz-b', timeout=10000); pg.evaluate(STRAY)
    # A
    pg.wait_for_function("() => __slot.some(Boolean)", timeout=8000)
    s = ultimo(pg); r = s['r']
    ok(32 <= r[2] - r[0] <= 48 and r[1] <= 120, 'A quiz: spazio di %d px nella testata del visore, entro 120 px dall\'alto (%s)' % (r[2] - r[0], [round(x) for x in r]))
    sopra = pg.evaluate("""() => { const s = document.querySelector('.asc-host').getBoundingClientRect();
      return [...document.querySelectorAll('.visore button')].filter(b => { const r = b.getBoundingClientRect(); return r.width && Math.min(r.right, s.right) - Math.max(r.left, s.left) > 1 && Math.min(r.bottom, s.bottom) - Math.max(r.top, s.top) > 1; }).map(b => b.getAttribute('aria-label') || b.textContent.trim()); }""")
    ok(not sopra, 'A quiz: lo spazio non sta sotto nessun tasto del quiz (%s)' % sopra)
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), 'A quiz: 360 px senza scorrimento laterale')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'tasto_audio_quiz_360.png'))
    # B
    pg.evaluate("() => Ascolta.metti(1.5)")
    pg.wait_for_function("() => __rate.length > 0", timeout=8000)
    ok(pg.evaluate("() => __rate") == [1.5], 'B quiz: velocità 1,5× passata subito alla voce di Claude (setRate %s)' % pg.evaluate("() => __rate"))
    # A bis: spento l'ascolto, nessuno spazio vuoto nella testata del quiz
    pg.evaluate("() => document.querySelectorAll('.visore[data-titolo*=\"Quiz creati\"]').forEach(v => v.remove())")
    pg.locator('.qz-stat [data-az="ascolta"]').click()
    pg.wait_for_function("() => document.querySelector('.qz-stat [data-az=ascolta]')?.getAttribute('aria-pressed') === 'false'", timeout=5000)
    ok(pg.locator('.asc-host').count() == 0 and pg.evaluate("() => __slot[__slot.length - 1] === null"), 'A quiz: ascolto spento → niente spazio vuoto in testata, spazio restituito')
    pg.locator('.qz-stat [data-az="ascolta"]').click()
    pg.wait_for_function("() => !!document.querySelector('.asc-host') && __slot[__slot.length - 1] !== null", timeout=8000)
    ok(pg.locator('.asc-host').count() == 1, 'A quiz: riacceso, lo spazio torna')
    # C
    pg.evaluate("() => { __host.suono = true; __host.f.forEach(f => f({ drawn: true, on: true })); }")   # (2b) suono acceso dal tasto dell'host
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.qz-opz-b')", timeout=5000)
    pg.wait_for_function("() => __slot[__slot.length - 1] === null", timeout=8000)
    ok(pg.evaluate("() => __slot[__slot.length - 1] === null"), 'C quiz chiuso: spazio restituito (soundButton(null))')
    ok(attesa(pg.wait_for_function, "() => !__host.vis", timeout=5000), 'C (2b) quiz chiuso a suono acceso: il tasto audio dell\'host sparisce (%s)' % pg.evaluate("() => ({ vis: __host.vis, suono: __host.suono })"))
    # D flashcard
    pg.wait_for_selector('.visore[data-titolo*="Quiz creati"]', state='attached', timeout=10000)
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
    pg.evaluate("""() => { Stato.salva({ id: 'mz-ta', type: 'mazzo', updatedAt: 0, nome: 'Mazzo audio' }, true);
      Carte.riempi('mz-ta', [{ f: 'Che cosa fa la pompa sodio-potassio?', r: 'Porta fuori 3 sodio e dentro 2 potassio.', tag: 't' }]); __slot.length = 0; avviaCarte(['mz-ta'], 'Audio'); }""")
    pg.wait_for_function("() => __slot.some(Boolean)", timeout=8000)
    s = ultimo(pg); r = s['r']
    ok(32 <= r[2] - r[0] <= 48 and r[1] <= 120 and s['vicino'], 'D flashcard: spazio di %d px accanto al 🔊, entro 120 px dall\'alto (%s)' % (r[2] - r[0], [round(x) for x in r]))
    pg.evaluate("() => document.querySelectorAll('.visore[data-titolo*=\"Quiz creati\"]').forEach(v => v.remove())")
    pg.locator('.visore [data-az="ascolta"]').click()
    pg.wait_for_function("() => __slot[__slot.length - 1] === null", timeout=8000)
    ok(pg.evaluate("() => localStorage.getItem('imc-ascolta')") != '1', 'D flashcard: spento il 🔊, spazio restituito')
    ok(pg.evaluate("document.documentElement.scrollWidth <= 360"), 'D flashcard: 360 px senza scorrimento laterale')
    ok(not perr, 'artefatto: nessun errore JS (%s)' % perr[:2])
    ctx.close()
    # E PWA
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, service_workers='block'); ctx.add_init_script(MASCOTTE_SPENTA)
    ctx.add_init_script("(() => { class U { constructor(t) { this.text = t; } } Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak(u) { setTimeout(() => u.onend && u.onend(), 0); }, cancel() {}, getVoices: () => [] } }); window.SpeechSynthesisUtterance = U; })()")
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base1 + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); localStorage.setItem('imc-ascolta', '1'); }")
    pg.evaluate(QUIZ); pg.evaluate(APRI); pg.wait_for_selector('.qz-opz-b', timeout=10000)
    ok(pg.locator('[data-az="ascolta"]').count() == 1 and pg.locator('.asc-host').count() == 0, 'E PWA: 🔊 c\'è, nessuno spazio per un tasto dell\'host')
    ok(not perr, 'PWA: nessun errore JS (%s)' % perr[:2])
    br.close()
srv.shutdown(); srv1.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
