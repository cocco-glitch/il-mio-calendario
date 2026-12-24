"""20/12/2026 (voce di B, ruolo C): nell'artefatto su tablet e telefono il suono dell'app Claude parte spento (tts.soundButton → true):
la domanda letta da Ascolta.dici viene rifiutata («stopped»). Quando lo studente accende il suono (onSound on), quiz e flashcard
rileggono il contenuto corrente, una volta, e non quelli di prima (come la lezione, 07-lezionevoce.ts).
- A quiz con l'ascolto acceso, suono spento: nessuna frase detta; acceso → si sente la domanda, una volta.
- B flashcard: fronte 1, retro 1 e fronte 2 rifiutati; acceso → solo il fronte 2; girata la carta → il retro 2 (niente doppioni).
- D (23/12, 3.3) a suono spento quiz e flashcard lo dicono («Accendi l'audio…»), una volta per apertura; non a suono acceso, non a visore chiuso.
- C suono rispento e riacceso a carta chiusa (visore chiuso): nessuna rilettura.
Servizi simulati: window.claude (tts a eventi: onSound, soundButton, speak che rifiuta a suono spento), speechSynthesis. Chromium 360×780.
Nessuna attesa fissa: ogni passo aspetta un evento (frase detta o rifiutata)."""
import os, sys, subprocess
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..'); sys.path.insert(0, QUI)
from comune import servi, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TTS = """(() => { window.__detto = []; window.__rifiuti = 0; let on = false; const l = [];
  const emetti = () => l.slice().forEach(f => f({ drawn: true, on }));
  const tts = { speak: x => { if (!on) { __rifiuti++; return Promise.reject(Object.assign(new Error('stopped'), { code: 'stopped' })); }
      __detto.push(x.map(r => r.text).join(' ')); return Promise.resolve({ playedMs: 1 }); },
    stop: async () => {}, pause: async () => {}, resume: async () => {}, setRate: async () => {}, onState: () => () => {}, onLine: () => () => {},
    onPosition: () => () => {}, active: () => false,
    onSound: f => { l.push(f); return () => { const k = l.indexOf(f); if (k >= 0) l.splice(k, 1); }; },
    soundButton: async el => { if (el) emetti(); return !!el; } };
  window.__suono = v => { on = v; emetti(); };
  window.claude = { use: c => c === 'tts' ? Promise.resolve(tts) : Promise.resolve(null) };
  class U { constructor(t) { this.text = t; } }
  Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { speak(u) { setTimeout(() => u.onend && u.onend(), 0); }, cancel() {}, getVoices: () => [] } });
  window.SpeechSynthesisUtterance = U; })()"""
QUIZ = """() => Stato.salva({ id: 'qc-rs', type: 'qcreato', updatedAt: 0, titolo: 'Quiz suono', materia: 'Fisiologia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0,
  domande: [{ id: 'rs-q1', sk: 'qc-rs', t: 'mcq', lv: 'Sbarramento', q: 'Quale ione esce durante la ripolarizzazione?', o: ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro'],
    e: 'Esce il potassio.', cit: [{ t: 'x', f: 'fisio.pdf, p. 11' }] }] }, true)"""
APRI = "async () => { await caricaStrumentiQuiz(); CreaQuiz.apri(Stato.prendi('qc-rs')); }"
STRAY = "() => document.querySelectorAll('.visore').forEach(v => { if (!v.querySelector('.qz-opz-b') && !v.querySelector('.carta')) v.remove(); })"
COPERTI = """() => { const z = document.querySelector('#avvisi .avviso')?.getBoundingClientRect(); if (!z) return null; const d = [...document.querySelectorAll('dialog.visore')].at(-1);
  return [...d.querySelectorAll('button, a, input, select, summary, .asc-host')].filter(e => e.checkVisibility() && !e.closest('#avvisi')).filter(e => { const r = e.getBoundingClientRect(); return r.bottom > z.top + 1 && r.top < z.bottom - 1 && r.right > z.left + 1 && r.left < z.right - 1; }).map(e => (e.getAttribute('aria-label') || e.textContent).trim().slice(0, 24)); }"""
LIBERO = "w => { if (innerWidth !== w || document.querySelector('#avvisi').getAnimations().length) return false; const c = (" + COPERTI + ")(); const z = document.querySelector('#avvisi .avviso').getBoundingClientRect(); return !!c && !c.length && z.top >= 0 && z.bottom <= innerHeight; }"
AVVISI = "() => { window.__avv = []; const visti = new WeakSet(); new MutationObserver(() => document.querySelectorAll('#avvisi > *').forEach(n => { if (!visti.has(n) && /Accendi l.audio/.test(n.textContent || '')) { visti.add(n); __avv.push(n.textContent); } })).observe(document.body, { childList: true, subtree: true }); }"
def avvisi(pg, n, m):
    try: pg.wait_for_function("n => __avv.length >= n", arg=n, timeout=4000)
    except Exception as e: print('      ', str(e)[:60])
    v = pg.evaluate("() => __avv"); ok(len(v) == n, m + ' (%s)' % [x[:70] for x in v])
detto = lambda pg: pg.evaluate("() => __detto.slice()")

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(TTS); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); localStorage.setItem('imc-ascolta', '1'); }")
    # A quiz
    pg.evaluate(AVVISI); pg.evaluate(QUIZ); pg.evaluate(APRI); pg.wait_for_selector('.qz-opz-b', timeout=10000); pg.evaluate(STRAY)
    pg.wait_for_function("() => __rifiuti >= 1", timeout=8000)
    ok(detto(pg) == [], 'A quiz: suono dell\'host spento → domanda rifiutata, niente detto')
    avvisi(pg, 1, 'D quiz: a suono spento dice di accendere l’audio')
    ok(pg.evaluate("() => { const z = [...document.querySelectorAll('#avvisi > *')].at(-1)?.getBoundingClientRect(), h = document.querySelector('.asc-host').getBoundingClientRect(); return !!z && (z.top >= h.bottom || z.bottom <= h.top) && z.right <= 360; }"), 'D quiz: l’avviso non copre l’icona e sta nei 360 px')
    for w, hh in ((360, 780), (820, 1180), (1180, 820)):
        pg.set_viewport_size({'width': w, 'height': hh})
        try: pg.wait_for_function(LIBERO, arg=w, timeout=3000); libero = []
        except Exception: libero = pg.evaluate(COPERTI) or ['avviso non a schermo']
        ok(not libero, 'D quiz a %d px: l’avviso non copre nessun tasto %s' % (w, libero))
    pg.set_viewport_size({'width': 360, 'height': 780})
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'accendi_audio_quiz.png'))
    pg.evaluate("() => __suono(true)")
    pg.wait_for_function("() => __detto.length >= 1", timeout=8000)
    ok(pg.evaluate("() => !/Accendi l.audio/.test(document.querySelector('#avvisi')?.textContent || '')"), 'D quiz: acceso l’audio, l’avviso sparisce')
    d = detto(pg)
    ok(len(d) == 1 and 'ripolarizzazione' in d[0], 'A quiz: acceso il suono → la domanda si rilegge (%s)' % [x[:50] for x in d])
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.qz-opz-b')", timeout=5000)
    pg.wait_for_selector('.visore[data-titolo*="Quiz creati"]', state='attached', timeout=10000)   # il quiz chiuso torna all'elenco
    pg.evaluate("() => document.querySelectorAll('.visore').forEach(v => v.remove())")
    # B flashcard
    pg.evaluate("() => { __suono(false); __detto.length = 0; __rifiuti = 0; __avv = []; }")
    pg.evaluate("""() => { Stato.salva({ id: 'mz-rs', type: 'mazzo', updatedAt: 0, nome: 'Mazzo suono', modoCarte: 'gira' }, true);
      const i = imp(); i.modoCarte = 'gira'; Stato.salva(i, true);
      Carte.riempi('mz-rs', [{ f: 'Che cosa fa la pompa sodio-potassio?', r: 'Porta fuori 3 sodio e dentro 2 potassio.', tag: 't' },
        { f: 'Dove nasce il plesso brachiale?', r: 'Dalle radici da C5 a T1.', tag: 't' }]); avviaCarte(['mz-rs'], 'Suono'); }""")
    pg.wait_for_selector('.carta', timeout=10000)
    pg.wait_for_function("() => __rifiuti >= 1", timeout=8000)
    pg.locator('.carte-mostra').click(); pg.wait_for_function("() => __rifiuti >= 2", timeout=8000)
    pg.locator('.voto-3').click(); pg.wait_for_function("() => __rifiuti >= 3", timeout=8000)
    avvisi(pg, 1, 'D flashcard: tre letture mute, un avviso solo')
    secondo = pg.evaluate("() => document.querySelector('.carta .fronte').textContent")
    ok(detto(pg) == [], 'B flashcard: 3 letture rifiutate a suono spento, niente detto')
    pg.evaluate("() => __suono(true)")
    pg.wait_for_function("() => __detto.length >= 1", timeout=8000)
    pg.locator('.carte-mostra').click(); pg.wait_for_function("() => __detto.length >= 2", timeout=8000)
    d = detto(pg)
    ok(len(d) == 2 and secondo.strip()[:20] in d[0] and 'C5' in d[1], 'B flashcard: acceso → solo la carta corrente, poi il suo retro (%s)' % [x[:40] for x in d])
    # C visore chiuso: riaccendere non rilegge niente
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.carta')", timeout=5000)
    pg.evaluate("() => { __suono(false); __detto.length = 0; __suono(true); }")
    pg.evaluate("() => VoceStudio.dici(['marcatore'])"); pg.wait_for_function("() => __detto.includes('marcatore')", timeout=8000)
    ok(detto(pg) == ['marcatore'], 'C visore chiuso: suono riacceso, nessuna rilettura (%s)' % detto(pg))
    ok(len(pg.evaluate("() => __avv")) == 1, 'D a suono acceso e a visore chiuso nessun altro avviso')
    ok(not perr, 'nessun errore JS (%s)' % perr[:2])
    br.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
