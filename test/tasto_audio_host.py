"""L1 (20/12/2026, segnalazione dell'utente su iPad, artefatto in Claude): aperta una figura della lezione, il tasto audio di Claude
(controllo dell'host per la voce `tts`, fuori dall'iframe) stava in basso a destra, sopra «Chiudi la figura». L'app non chiamava mai
`tts.soundButton(slot)`, quindi il tasto dell'host fluttuava nell'angolo.
- A con l'ascolto acceso, l'app dà all'host uno spazio per il suo tasto dentro la barra dell'ascolto (.lz-voce):
    largo 32–48 px, entro 120 px dall'alto (limiti del contratto tts 0.2.111); spento l'ascolto lo restituisce (soundButton(null)).
- B figura aperta: «Chiudi» in alto a sinistra; nessun tasto della figura sotto il tasto dell'host né nell'angolo in basso
    a destra (64×64, --angolo-libero, dove il tasto dell'host fluttua quando non ha uno spazio).
- C la barra della voce resta su una riga.
A 360×780 e su tablet (820×1180). Servizi simulati: window.claude (sample della lezione, tts con soundButton). Nessuna attesa fissa."""
import os, re, sys, subprocess
from playwright.sync_api import sync_playwright
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.join(QUI, '..'); sys.path.insert(0, QUI)
from comune import servi, attesa, MASCOTTE_SPENTA
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
ns = {}
exec(re.search(r"^def pdf\(.*?(?=^with sync_playwright)", open(os.path.join(QUI, 'lezione_figure.py')).read(), re.S | re.M).group(0), ns)

TTS = """(() => { const s = window.claude.use; window.__slot = []; window.__tl = [];
  const tts = { speak(x) { const r = Array.isArray(x) ? x : [{ text: x }]; r.forEach(l => __tl.push(l.text)); return new Promise(ok => setTimeout(() => ok({ playedMs: 1 }), 30)); },
    add(x) { return tts.speak(x); }, stop: async () => {}, pause: async () => {}, resume: async () => {}, setRate: async () => {},
    onState: () => () => {}, onLine: () => () => {}, onPosition: () => () => {}, active: () => false,
    // (2b) come il contratto 0.2.111: null nasconde il tasto solo a suono spento; mute() lo spegne; onSound avvisa dei cambi
    onSound: f => { __host.f.push(f); return () => { __host.f = __host.f.filter(x => x !== f); }; },
    mute: async () => { __host.suono = false; __host.f.forEach(f => f({ drawn: true, on: false })); },
    soundButton: async el => { __slot.push(el ? (() => { const r = el.getBoundingClientRect(); return { dentro: !!el.closest('.lz-voce'), r: [r.left, r.top, r.right, r.bottom] }; })() : null);
      if (el) __host.vis = true; else if (!__host.suono) __host.vis = false; return true; } };
  window.__host = { vis: false, suono: false, f: [] };
  window.claude = { use: c => c === 'tts' ? Promise.resolve(tts) : s(c) }; })();"""
TASTI = """() => [...document.querySelectorAll('.fig-zoom button')].map(b => { const r = b.getBoundingClientRect();
  return { b: b.getAttribute('aria-label'), r: [r.left, r.top, r.right, r.bottom] }; })"""
def sopra(a, b): return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for W, H in ((360, 780), (820, 1180)):
        ctx = br.new_context(viewport={'width': W, 'height': H}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.add_init_script(ns['SAMPLE']); ctx.add_init_script(TTS); ctx.add_init_script(MASCOTTE_SPENTA)
        pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate("""async ([a, pa]) => { await caricaFontiStudio(); await PdfCache.conserva('locale-lzfa', new Uint8Array(pa), 'v1');
          await Promise.all([Stato.salva({ id: 'lzf-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia con figure', materia: 'Anatomia', fonte: 'auto',
            mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 3, stampDa: 41 }] }, pdf: [{ nome: 'anat.pdf', id: 'locale-lzfa', versione: 'v1', pagine: 3 }] }),
            TestoPdf.inCache('bib:locale-lzfa', 'eol', a)]); }""", [ns['testi'](ns['ANAT']), ns['pdf'](ns['ANAT'])])
        pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lzf-anat', [1, 2, 3], { titolo: 'Plesso', concetti: ['fasci e figura', 'nervo mediano'] }))")
        pg.wait_for_selector('.lz-fig img', timeout=15000)
        # A: ascolto acceso → spazio per il tasto dell'host nella barra della voce
        pg.locator('[data-az="ascolta"]').click(); pg.wait_for_selector('.lz-voce')
        pg.wait_for_function("() => __slot.some(Boolean)", timeout=8000)
        s = [x for x in pg.evaluate("() => __slot") if x][-1]; r = s['r']
        ok(s['dentro'], '%d px A lo spazio del tasto dell\'host è nella barra della voce' % W)
        ok(32 <= r[2] - r[0] <= 48 and r[1] <= 120, '%d px A spazio largo 32–48 px entro 120 px dall\'alto (%s)' % (W, [round(x) for x in r]))
        # C: barra su una riga
        riga = pg.evaluate("() => { const b = document.querySelector('.lz-voce'); const q = [...b.querySelectorAll(':scope > button, :scope > .lz-voce-host')].map(c => c.getBoundingClientRect()), y = q[0].top + q[0].height / 2; return { righe: q.every(r => r.top <= y && r.bottom >= y) ? 1 : 2, fuori: b.scrollWidth > b.clientWidth + 1, alte: q.map(r => [Math.round(r.top), Math.round(r.bottom)]) }; }")
        ok(riga['righe'] == 1 and not riga['fuori'], '%d px C barra della voce su una riga (%s)' % (W, riga))
        # B: figura aperta
        pg.locator('.lz-fig').first.click(); pg.wait_for_selector('.fig-zoom img', timeout=8000)
        pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')", timeout=10000)
        tasti = pg.evaluate(TASTI); ch = next(t for t in tasti if t['b'] == 'Chiudi la figura')['r']
        ok(ch[1] < 120 and ch[0] < W / 2, '%d px B «Chiudi» in alto a sinistra (%s)' % (W, [round(x) for x in ch]))
        ang = [W - 64, H - 64, W, H]
        ok(not [t['b'] for t in tasti if sopra(t['r'], r) or sopra(t['r'], ang)],
           '%d px B nessun tasto della figura sotto il tasto dell\'host %s né nell\'angolo %s (%s)' % (W, [round(x) for x in r], ang, [(t['b'], [round(x) for x in t['r']]) for t in tasti if sopra(t['r'], r) or sopra(t['r'], ang)]))
        if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'tasto_audio_%d.png' % W))
        pg.get_by_role('button', name='Chiudi la figura').click(); pg.wait_for_selector('.fig-zoom', state='detached')
        # A: ascolto spento → spazio restituito
        pg.locator('[data-az="ascolta"]').click()
        pg.wait_for_function("() => __slot.length > 1 && __slot[__slot.length - 1] === null", timeout=8000)
        ok(pg.evaluate("() => __slot[__slot.length - 1] === null && !document.querySelector('.lz-voce')"), '%d px A spento l\'ascolto lo spazio torna all\'host (soundButton(null))' % W)
        # D (2b, iPad 20/12): col suono acceso, chiusa la lezione (✕, Esc, Indietro) il tasto dell'host sparisce, non resta in un angolo
        pg.locator('dialog.visore[open] .visore-testa > button', has_text='Chiudi').last.click(); pg.wait_for_selector('dialog.visore[open]', state='detached', timeout=8000)
        for uscita in (('Chiudi', 'Esc', 'Indietro') if W == 360 else ()):
            # l'ascolto è una preferenza salvata (Ascolta.on, imc-ascolta): acceso, la lezione parte già con la barra della voce
            pg.evaluate("() => { localStorage.setItem('imc-ascolta', '1'); return caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lzf-anat', [1, 2, 3], { titolo: 'Plesso', concetti: ['fasci e figura', 'nervo mediano'] })); }")
            pg.wait_for_selector('.lz-fig img', timeout=15000); pg.wait_for_selector('.lz-voce', timeout=8000)
            pg.wait_for_function("() => __host.vis", timeout=8000)
            pg.evaluate("() => { __host.suono = true; __host.f.forEach(f => f({ drawn: true, on: true })); }")
            if uscita == 'Chiudi': pg.locator('dialog.visore[open] .visore-testa > button', has_text='Chiudi').last.click()
            elif uscita == 'Esc': pg.locator('dialog.visore[open]').last.focus(); pg.keyboard.press('Escape')
            else: pg.go_back()
            pg.wait_for_selector('dialog.visore[open]', state='detached', timeout=8000)
            fine = attesa(pg.wait_for_function, "() => !__host.vis", timeout=5000)
            ok(fine, '%d px D chiusa la lezione con %s a suono acceso, il tasto audio dell\'host sparisce (%s)' % (W, uscita, pg.evaluate("() => ({ vis: __host.vis, suono: __host.suono, ultimo: __slot[__slot.length - 1] })")))
        ok(not perr, '%d px nessun errore JS (%s)' % (W, perr[:2]))
        ctx.close()
    br.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
