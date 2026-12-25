"""U-200 (regola ⭐ menu): il foglio «Studia ora» non mostra più 8 impostazioni insieme.
Prima: durata (chip + campo), obiettivo, materia, step, micro-step, concetto e metodi tutti visibili con materia e passo scelti.
Ora: materia, step, micro-step, concetto e metodi stanno piegati in «Restringi» (details), il titolo dice la materia scelta,
e al primo uso un tutorial (voce «restringi» in ELENCO) spiega dove sono. Le scelte fatte lì dentro valgono come prima.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# impostazioni visibili: campi e gruppi di chip che si vedono nel foglio (il riepilogo «La tua sessione» non è un'impostazione)
VISIBILI = """() => { const f = document.querySelector('.foglio'); const vis = e => e.getClientRects().length > 0;
  return [...f.querySelectorAll('select, input, .chips')].filter(e => vis(e) && !e.closest('details:not([open]) > :not(summary)')).length; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 1280):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        ctx.add_init_script("window.__aiutiAuto = true")
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        # gli aiuti di Oggi si segnano come visti: Aiuti.uno non apre un fumetto se ce n'è già un altro aperto
        pg.evaluate("() => { imp().aiutiVisti = ELENCO_OGGI; document.querySelectorAll('.aiuto').forEach(a => a.remove()); apriStudiaOra(); }"
                    .replace('ELENCO_OGGI', "['adesso', 'oggipiega', 'pianoazioni', 'barra', 'modoesame', 'ripianifica', 'claude-legge']"))
        foglio = pg.get_by_role('dialog', name='Studia ora', exact=True); foglio.wait_for()
        det = foglio.locator('.studia-restringi')
        ok(det.count() == 1 and not det.evaluate('d => d.open'), '%d: «Restringi» c\'è ed è chiuso all\'apertura' % larg)
        ok(foglio.locator('.studia-restringi > summary').inner_text().startswith('Restringi: materia, passo, metodi'), '%d: il titolo dice cosa c\'è dentro' % larg)
        n0 = pg.evaluate(VISIBILI)
        ok(n0 <= 7, '%d: impostazioni visibili all\'apertura: %d (massimo 7)' % (larg, n0))
        ok(not foglio.get_by_label('Materia della sessione').is_visible() and not foglio.get_by_role('button', name='Scegli metodi', exact=True).is_visible(),
           '%d: materia e metodi sono dentro «Restringi»' % larg)
        # tutorial al primo uso, ancorato al titolo di «Restringi»
        ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.aiuto')].some(a => /Restringi/.test(a.textContent))", timeout=10000)), '%d: al primo uso il tutorial spiega «Restringi»' % larg)
        pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(a => a.remove())")
        # scelte dentro «Restringi»: materia e step
        pg.wait_for_function("() => !!document.querySelector('[aria-label=\"Materia della sessione\"] option[value=C]')")
        foglio.locator('.studia-restringi > summary').click()
        foglio.get_by_label('Materia della sessione').select_option('C')
        pg.wait_for_function("() => document.querySelector('[aria-label=\"Step della sessione\"]').options.length > 1")
        ok(foglio.get_by_label('Step della sessione', exact=True).is_visible(), '%d: scelta la materia, dentro «Restringi» compare lo step' % larg)
        ok('Chimica' in foglio.locator('.studia-restringi > summary').inner_text(), '%d: il titolo riporta la materia scelta (%s)' % (larg, foglio.locator('.studia-restringi > summary').inner_text()))
        n1 = pg.evaluate(VISIBILI)
        foglio.locator('.studia-restringi > summary').click()
        n2 = pg.evaluate(VISIBILI)
        ok(n2 <= 7, '%d: con materia scelta e «Restringi» chiuso: %d impostazioni visibili (prima 8)' % (larg, n2))
        ok(n1 > n2, '%d: aprendo «Restringi» compaiono le altre (%d → %d)' % (larg, n2, n1))
        foglio.get_by_role('button', name='Inizia', exact=True).click()
        pg.wait_for_function("() => !!StudiaOra.leggi()")
        amb = pg.evaluate("() => StudiaOra.leggi().ambito")
        ok(amb and amb.get('materia') == 'C', '%d: la sessione parte con l\'ambito scelto in «Restringi» (%s)' % (larg, amb))
        ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), '%d: niente scorrimento orizzontale' % larg)
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        pg.evaluate("() => StudiaOra.chiudi()")
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
