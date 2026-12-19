"""U-101 (FINALE.md, R13): lo stato vuoto aveva 4 implementazioni (testo tenue, `.vuoto.centro`, paragrafi propri) e il componente
`.stato-vuoto` del CSS non era mai usato; in Ripassa senza carte il pulsante principale era pieno ma disattivato («✓ Nessuna carta per oggi»).
Ora vuoto(testo, titolo?, azione?) è l'unico stato vuoto: con un titolo diventa `.stato-vuoto` (titolo, spiegazione, azione piena se c'è).
- A: Ripassa senza mazzi: nessun pulsante disattivato; l'azione piena è «Nuovo mazzo» (19/12: il «＋» è l'icona dell'app) (una sola volta) e il riquadro «Nessun mazzo».
- B: Ripassa con un mazzo ma nessuna carta per oggi: una riga «✓ Nessuna carta per oggi», nessun pulsante disattivato.
- C: Appunti vuoti e Biblioteca vuota: `.stato-vuoto` con il titolo.
- D: nessun errore JS. Chromium a 360 px; servizi simulati: nessuno (dati locali)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
CARTE = """() => { UI.studioSub = null; UI.studioVista = 'carte'; vai('studio'); const m = document.querySelector('main');
  return { dis: m.querySelectorAll('button[disabled]').length, piena: [...m.querySelectorAll('button.studia-ora')].map(b => b.textContent.trim()),
    nuovo: [...m.querySelectorAll('button')].filter(b => b.textContent.includes('Nuovo mazzo')).length, vuoto: [...m.querySelectorAll('.stato-vuoto strong')].map(x => x.textContent),
    riga: [...m.querySelectorAll('p')].some(p => p.textContent.includes('Nessuna carta per oggi')) }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pe = []
    pg.on('pageerror', lambda e: pe.append(str(e)))
    pg.goto(url); pg.wait_for_function("() => typeof Stato !== 'undefined' && typeof Carte !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); for (const m of Carte.mazzi()) Stato.elimina(m.id); }")
    n = pg.evaluate("() => Carte.mazzi().length")
    a = pg.evaluate(CARTE)
    ok(n > 0 or (a['dis'] == 0 and a['piena'] == ['Nuovo mazzo'] and a['nuovo'] == 1 and a['vuoto'] == ['Nessun mazzo']), 'A: senza mazzi l\'azione piena è «＋ Nuovo mazzo», nessun pulsante disattivato (%d mazzi, %s)' % (n, a))
    pg.evaluate("() => { const m = Carte.nuovoMazzo('Mazzo vuoto di prova'); }")
    bb = pg.evaluate(CARTE)
    ok(bb['dis'] == 0 and bb['riga'] and not bb['piena'], 'B: un mazzo senza carte per oggi: riga «Nessuna carta per oggi», nessun pulsante disattivato (%s)' % bb)
    pg.evaluate("() => vai('appunti')"); pg.wait_for_selector('main .stato-vuoto strong')
    ap = pg.evaluate("() => [...document.querySelectorAll('main .stato-vuoto strong')].map(x => x.textContent)")
    ok(ap == ['Ancora nessun appunto'], 'C1: Appunti vuoti con lo stato vuoto unico (%s)' % ap)
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-centro'); pg.wait_for_function("() => ([...document.querySelectorAll('main .stato-vuoto strong')].some(x => x.textContent === 'Biblioteca vuota'))")
    bi = pg.evaluate("() => [...document.querySelectorAll('main .stato-vuoto strong')].map(x => x.textContent)")
    ok(bi == ['Biblioteca vuota'], 'C2: Biblioteca vuota con lo stato vuoto unico (%s)' % bi)
    ok(not pe, 'D: nessun errore JS (%s)' % pe[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
