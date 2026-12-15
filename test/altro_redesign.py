# Redesign 7 (15/12): le 4 sezioni di Altro a 360 px.
# A) ogni <details> mostra che si apre: triangolo nativo, freccia ::after o icona (prima «Personalizza» in Aspetto non aveva nulla,
#    dopo che il redesign 1 aveva tolto il triangolo a .personalizza)
# B) il testo scelto di ogni <select> sta nel campo, anche nei gruppi aperti (prima «Automatica (≤ 21 g…», «Scienze Sperimentali & Med…»,
#    «come nella sche…» erano tagliati)
# C) Dati e backup: «Chiedi protezione» subito dopo la riga «Non protetto» (prima dopo l'interruttore audio); niente «IndexedDB»
#    né virgolette dritte nel testo visibile
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
MISURA = """() => { const m = document.querySelector('main'), c = document.createElement('canvas').getContext('2d');
  const muti = [...m.querySelectorAll('details > summary')].filter(s => s.getClientRects().length).filter(s => {
    const cs = getComputedStyle(s), dopo = getComputedStyle(s, '::after');
    return cs.display !== 'list-item' && !s.querySelector('svg') && !(dopo.content && dopo.content !== 'none' && parseFloat(dopo.width) > 0); }).map(s => s.textContent.trim().slice(0, 30));
  const tagliati = [...m.querySelectorAll('select')].filter(x => x.checkVisibility()).map(x => { const s = getComputedStyle(x);
    c.font = s.fontStyle + ' ' + s.fontWeight + ' ' + s.fontSize + ' ' + s.fontFamily;
    return { t: x.selectedOptions[0] ? x.selectedOptions[0].text : '', w: c.measureText(x.selectedOptions[0] ? x.selectedOptions[0].text : '').width,
             spazio: x.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight) }; }).filter(x => x.w > x.spazio + 1).map(x => x.t);
  return { muti, tagliati, testo: m.innerText, n: m.querySelectorAll('details > summary').length } }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    for sez in ('aspetto', 'studio', 'calendario', 'dati'):
        pg.evaluate("UI.altroSez = %r; vai('altro'); 0" % sez)
        pg.wait_for_function("() => document.querySelector('main') && document.querySelector('main').innerText.length > 100")
        pg.evaluate("() => document.querySelectorAll('main details').forEach(d => d.open = true)")   # i menu dentro i gruppi chiusi si misurano aperti
        if sez == 'dati': pg.wait_for_selector('main .spazio')
        r = pg.evaluate(MISURA)
        ok(not r['muti'], '%s: ogni gruppo pieghevole mostra che si apre (%d gruppi; senza segno: %s)' % (sez, r['n'], r['muti']))
        ok(not r['tagliati'], '%s: il testo scelto di ogni menu sta nel campo (tagliati: %s)' % (sez, r['tagliati']))
        if sez == 'dati':
            t = r['testo']
            ok('IndexedDB' not in t and '"' not in t, 'dati: niente «IndexedDB» né virgolette dritte nel testo')
            ordine = pg.evaluate("""() => { const sp = document.querySelector('main .spazio'), el = [...sp.querySelectorAll('*')];
              const np = el.findIndex(e => e.childElementCount === 0 && /^Non protetto/.test(e.textContent)), bt = el.findIndex(e => e.tagName === 'BUTTON' && e.textContent === 'Chiedi protezione'),
                    au = el.findIndex(e => e.tagName === 'INPUT' && /audio/i.test(e.getAttribute('aria-label') || ''));
              return [np, bt, au]; }""")
            ok(ordine[0] >= 0 and ordine[1] >= 0 and ordine[0] < ordine[1] and (ordine[2] < 0 or ordine[1] < ordine[2]),
               'dati: «Chiedi protezione» subito dopo «Non protetto», prima dell\'interruttore audio (%s)' % ordine)
    ctx.close(); b.close()
print('TUTTO OK altro_redesign' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
