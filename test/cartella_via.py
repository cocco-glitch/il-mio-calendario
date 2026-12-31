"""N59 (27/12/2026, domanda di B): eliminare una cartella quando la scrittura fallisce, o quando l'app si chiude subito dopo il tocco. Nei due layout: l'avviso c'è,
la modifica non si perde, i libri restano, si esce dalla cartella. A spento vale uguale sulla versione online (IMC_TEST_DIST, f75f18ae, 27/12). Dati inventati."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa, disco
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
SEMINA = """async () => { await Stato.salva({ id: 'l1', type: 'libro', updatedAt: 0, nome: 'Cell biology', materia: 'biologia', pdf: [{ id: 'drv-1', nome: 'Cell.pdf', pagine: 90 }], fonte: 'auto', mappa: null });
  await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined'); const id = await Cartelle.crea('Da togliere'); await Cartelle.sposta(['l1'], id); await Stato.scritto(); return id; }"""
STATO = "async id => { await caricaChunk('cartelle.js', () => typeof Cartelle !== 'undefined'); return [!!Cartelle.cartella(id), !!Stato.prendi('l1'), Cartelle.di('l1')]; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    for acceso in (False, True):
        for come in ('pieno', 'muto'):   # pieno: il disco rifiuta; muto: non risponde, e l'app si chiude in quell'attimo
            n = '%s, %s: ' % ('acceso' if acceso else 'spento', 'scrittura rifiutata' if come == 'pieno' else 'app chiusa a metà'); c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True)
            g = c.new_page(); g.set_default_timeout(15000); g.on('pageerror', lambda e: ok(False, n + 'nessun errore di pagina', e)); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); id = g.evaluate(SEMINA)
            if acceso: g.evaluate("() => localStorage.setItem('imc-rami', '1')")
            g.reload(); g.wait_for_selector('.rm-ing' if acceso else '.tabbar'); g.evaluate("() => vai('biblioteca')")
            cart = g.locator('[data-v^="c|"]' if acceso else '.bc-cart', has_text='Da togliere'); cart.first.click(); via = g.get_by_role('button', name='Cartella Da togliere: altro'); via.first.click(); disco(g, come)
            g.get_by_role('menuitem', name='Elimina la cartella…').click(); g.get_by_role('button', name='Elimina la cartella', exact=True).click()
            if come == 'pieno':
                ok(attesa(g.wait_for_function, "() => /non salvat|Memoria del dispositivo piena/.test(document.querySelector('#avvisi').innerText)"), n + 'l’avviso si vede', g.locator('#avvisi').inner_text()); ok(attesa(via.first.wait_for, state='detached'), n + 'si esce dalla cartella')
                disco(g); ok(attesa(g.wait_for_function, "() => !Stato.nonSalvati"), n + 'tornato lo spazio si salva da sola')
            else:
                ok(attesa(via.first.wait_for, state='detached'), n + 'si esce anche se il disco non ha ancora risposto')
            g.reload(); g.wait_for_selector('.tabbar'); r = g.evaluate(STATO, id); ok(r == [False, True, ''], n + 'riaperta: la cartella non c’è più, il libro sì, un posto più su', r); c.close()
    b.close()
srv.shutdown(); print('TUTTO OK cartella_via' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
