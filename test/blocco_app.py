"""04/12 — blocco dell'app (iPad): PDF chiusi da Lettore e «Ripara errori», «Annulla»/«Interrompi» fermano il lavoro,
Esc sul Lettore, overlay in schermo intero, e una scimmia breve (clic casuali) senza blocchi né errori JS.
Uso: python test/blocco_app.py [LARGHEZZA]"""
import os, sys, subprocess
sys.path.insert(0, os.getcwd())
src = open('test/bib_indice.py', encoding='utf-8').read()
exec(src.split('def apri_indice')[0])
from playwright.sync_api import sync_playwright
from comune import attesa

W = int(sys.argv[1]) if len(sys.argv) > 1 else 360
LUNGO = pdf([['Libro lungo']] + [['Pagina %d' % i, 'Testo della pagina %d senza indice' % i] for i in range(1, 160)])
SPIA = """async () => { window.__task = []; const g = TestoPdf.apri;
  TestoPdf.apri = async d => { const doc = await g(d); window.__task.push(doc.loadingTask); return doc; };
  window.__pag = 0; const p = TestoPdf.pagina; TestoPdf.pagina = (...a) => { window.__pag++; return p(...a); }; }"""
APERTI = "() => window.__task.length + ' creati, ' + window.__task.filter(t => !t.destroyed).length + ' non chiusi, versione ' + pdfjsLib.version"
GRANDE = pdf([['Libro grande'], ['Indice', '1.1 Alfa ..... 1', '1.2 Beta ..... 40', '1.3 Gamma ..... 20', '2.1 Delta ..... 90', '2.1 Delta ..... 90', '3.1 Eps ..... 900']]
             + [['Pagina %d' % i, 'Testo di prova della pagina %d' % i] for i in range(1, 200)])
esiti = []
def ok(c, t): esiti.append(c); print(('  ok  ' if c else '  KO  ') + t)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': W, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); err = []
    pg.on('pageerror', lambda e: err.append(str(e)[:200]))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(PREPARA, [LUNGO, SENZA]); pg.wait_for_selector('.bib-riga'); pg.evaluate("new Promise(r => requestAnimationFrame(() => setTimeout(r)))")
    pg.evaluate("() => { const l = Stato.prendi('bi1'); return Stato.salva({ ...l, indice: undefined }); }")
    pg.locator('.bib-apri').first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('.bib-estrai')
    pg.locator('.bib-estrai').click()
    ok(attesa(lambda: pg.wait_for_selector('.bib-msg button:has-text("Interrompi")', timeout=5000)), 'durante l’estrazione c’è «Interrompi»')
    pg.locator('.bib-msg button', has_text='Interrompi').click()
    pg.wait_for_function("() => /interrotta/.test((document.querySelector('.bib-msg') || {}).textContent || '')", timeout=20000)
    ok(not pg.evaluate("() => (Stato.prendi('bi1').indice || []).length"), '«Interrompi» ferma l’estrazione, nessun indice salvato a metà')
    ok(pg.locator('.bib-estrai').is_enabled(), 'il pulsante «Estrai indice» torna usabile')
    # Lettore: Esc chiude; con un menu sopra, Esc chiude prima il menu
    pg.evaluate("() => caricaFontiStudio().then(() => caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')).then(() => { const l = Stato.prendi('bi1'); return Lettore.apri(l, l.pdf[0], 3); })")
    pg.wait_for_selector('.visore canvas.pdf-tela')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ok(pg.locator('.visore').count() == 0, 'Esc chiude il Lettore')
    pg.evaluate("() => { const l = Stato.prendi('bi1'); return Lettore.apri(l, l.pdf[0], 3); }"); pg.wait_for_selector('.visore canvas.pdf-tela')
    pg.evaluate("() => Lettore.apri(Stato.prendi('bi1'), Stato.prendi('bi1').pdf[0], 5)"); pg.wait_for_timeout(500)
    ok(pg.locator('.visore').count() == 1, 'riaprire il Lettore non ne impila due')
    pg.evaluate("() => foglio({ titolo: 'Prova', corpo: h('p', null, 'x') })"); pg.wait_for_selector('.foglio-sfondo')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    ok(pg.locator('.visore').count() == 1, 'Esc con un foglio sopra non chiude il Lettore (fogli %d)' % pg.locator('.foglio-sfondo').count())
    for _ in range(2): pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    ok(pg.locator('.visore, .foglio-sfondo').count() == 0, 'altri Esc chiudono tutto')
    tb = pg.locator('.tabbar button').first
    ok(attesa(lambda: tb.click(timeout=3000)), 'la barra in basso è toccabile')
    # schermo intero: un avviso e un foglio finiscono dentro l'elemento a schermo intero
    pg.evaluate("() => { const l = Stato.prendi('bi1'); return Lettore.apri(l, l.pdf[0], 3); }"); pg.wait_for_selector('.visore canvas.pdf-tela')
    # R2: a schermo intero va .visore-dentro (un <dialog> non può); il foglio è un modale nel top layer, sopra lo schermo intero
    fs = pg.evaluate("""async () => { const v = document.querySelector('.visore-dentro'); try { await v.requestFullscreen(); } catch (e) { return 'no fs: ' + e.message; }
      avviso('prova'); const dentro = !!v.querySelector('#avvisi .avviso'), f = foglio({ titolo: 'Dentro', corpo: h('p', null, 'x') });
      const attesa = () => new Promise(r => setTimeout(r, 700));   // le entrate animate (su, appare) finiscono prima di guardare
      await attesa();
      const sopra = s => { const e = document.querySelector(s); if (!e) return false; const b = e.getBoundingClientRect(); const x = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); return !!x && e.contains(x); };
      const r = [dentro, sopra('.foglio-sfondo .foglio-titolo'), sopra('.avviso')]; f.chiudi(); await attesa(); const r2 = sopra('.avviso'); await document.exitFullscreen(); return r.concat(r2).join(','); }""")
    ok(fs == 'true,true,true,true', 'in schermo intero avvisi e fogli sono visibili e in cima, l’avviso anche sopra il foglio aperto dopo (23/12) (%s)' % fs)
    # perdite: PDF mai chiusi e lavoro dopo «Annulla»
    pg.evaluate(PREPARA, [GRANDE, SENZA]); pg.wait_for_timeout(300)
    pg.evaluate("() => { const l = Stato.prendi('bi1'); return Stato.salva({ ...l, pdf: [{ ...l.pdf[0], pagine: 201 }], indice: [{capitolo:'1.1 Alfa',pagina:1},{capitolo:'1.2 Beta',pagina:40},{capitolo:'1.3 Gamma',pagina:20},{capitolo:'2.1 Delta',pagina:90},{capitolo:'2.1 Delta',pagina:90},{capitolo:'3.1 Eps',pagina:900}] }); }")
    pg.evaluate(SPIA)
    for i in range(4):
        pg.evaluate("() => { const l = Stato.prendi('bi1'); return Lettore.apri(l, l.pdf[0], 1); }")
        pg.wait_for_selector('.visore canvas.pdf-tela'); pg.wait_for_timeout(200)
        pg.locator('.visore .visore-testa button', has_text='Chiudi').last.click(); pg.wait_for_timeout(200)
    ok(pg.evaluate("() => window.__task.filter(t => !t.destroyed).length") == 0 and pg.locator('.visore').count() == 0, 'Lettore aperto e chiuso 4 volte: nessun PDF resta aperto')
    for i in range(3):
        pg.evaluate("() => caricaChunk('diagnosi-indice.js', () => typeof DiagnosiIndice !== 'undefined').then(() => { DiagnosiIndice.apri(Stato.prendi('bi1'), () => {}); })")
        pg.wait_for_timeout(150); pg.locator('.foglio-testa button', has_text='Annulla').last.click()
    n0 = pg.evaluate('() => window.__pag'); pg.wait_for_timeout(2500); n1 = pg.evaluate('() => window.__pag')
    ok(n1 == n0, '«Ripara errori» annullato 3 volte: nessuna pagina letta dopo «Annulla» (%d)' % (n1 - n0))
    ok(pg.evaluate("() => window.__task.filter(t => !t.destroyed).length") == 0, '«Ripara errori» annullato: nessun PDF resta aperto')
    # «Problemi tecnici» (Altro › I miei dati, accorgimento 6): condivide errori e ultime azioni; le azioni non portano testo (decisione 1a)
    pg.evaluate("() => { navigator.share = async d => { window.__condiviso = d.text; }; UI.altroSez = 'dati'; vai('altro'); }"); pg.wait_for_timeout(300)
    pg.locator('button', has_text='Problemi tecnici').first.click()
    pg.locator('.foglio button', has_text='Condividi').click()
    pg.wait_for_function('() => !!window.__condiviso', timeout=10000)
    t = pg.evaluate('() => window.__condiviso'); az = t.split('== Ultime azioni')[-1]
    ok(t.startswith('Il mio calendario · v') and len(az.strip().splitlines()) > 3 and 'button' in az and 'Chiudi' not in az,
       '«Problemi tecnici» condivide versione e ultime azioni, senza il testo dei pulsanti (%d righe)' % len(t.splitlines()))
    pg.locator('.foglio-testa button', has_text='Chiudi').click()   # U-150 (R2): niente da annullare → «Chiudi»
    ok(not err, 'nessun errore JS %s' % err[:3])
    b.close()
r = subprocess.run([sys.executable, os.path.join('test', 'scimmia.py'), '3', '80', str(W)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
riga = [x for x in r.stdout.splitlines() if x.startswith('seme ')]
ok(bool(riga) and ' 0 blocchi, 0 errori JS' in riga[-1], 'scimmia (80 clic casuali): %s%s' % (riga[-1] if riga else r.stdout[-300:] + r.stderr[-300:], ''.join(' | ' + x.strip() for x in r.stdout.splitlines() if x.startswith('  JS:') or x.startswith('BLOCCO'))[:600]))   # 06/12: il testo dell'errore nel messaggio (WebKit in CI)
if ' 0 blocchi, 0 errori JS' not in (riga[-1] if riga else ''):   # 08/12: storia dei passi e contenuto in cima, nel log (WebKit non si prova in locale)
    print('\n'.join('  | ' + x for x in r.stdout.splitlines()[-60:]))
print('TUTTO OK' if all(esiti) else 'FALLITI %d' % esiti.count(False))
