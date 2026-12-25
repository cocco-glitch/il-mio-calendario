"""Redesign del Piano (14/12/2026, unslop, direzione confermata dall'utente) a 360 px, oggi = 14/12/2026.
A sopra la lista solo il nome del piano e il ⋯ unico «Altre azioni del piano» (crea, preparazione, nascondi…), poi il righello
B il righello dice il giorno del piano e il ritardo a parole, con la barra di Oggi (barraRighello, un solo disegno)
C i giorni passati stanno in una riga chiusa che dice quanti step non sono fatti; aperta, le righe iniziano con «In ritardo»
D le righe hanno la linguetta delle pagine, il ⋯ quieto da 44 px e nessun sottotitolo tagliato nel giorno di oggi
E angoli dal token --raggio, niente scorrimento orizzontale, 0 errori di pagina. Nessun servizio esterno."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    for tema in ('light', 'dark'):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', color_scheme=tema, bypass_csp=True)
        ctx.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='//'))
        pg = ctx.new_page(); pagerr = []; pg.on('pageerror', lambda e: pagerr.append(str(e)))
        pg.clock.install(time='2026-12-14T09:00:00+01:00')
        pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (Studio.pkPiani().length > 0)", timeout=15000)
        pg.evaluate("UI.studioPiano = 'piano-raffinamento'; UI.studioVista = 'piano'; vai('studio')")
        pg.wait_for_selector('.piano-righello')
        t = ' [%s]' % tema
        # A
        testa = pg.evaluate("[...document.querySelectorAll('.piano-testa > *')].map(e => e.getAttribute('aria-label') || e.textContent.trim())")
        ok(len(testa) == 2 and testa[1] == 'Altre azioni del piano', 'A: testa = nome del piano + ⋯ unico (%s)' % testa + t)
        prima = pg.evaluate("(() => { const l = document.querySelector('.piano-lista'); return [...document.querySelectorAll('.pagina button')].filter(b => b.offsetParent && (b.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING) && !b.closest('.segmenti, .seg-azioni, .sotto-viste')).length; })()")
        ok(prima <= 4, 'A: sopra la lista al massimo 4 comandi (nome, ⋯, Quali, Ripianifica): %d' % prima + t)
        pg.get_by_role('button', name='Altre azioni del piano').click(); pg.wait_for_selector('.tendina-menu')
        voci = pg.locator('.tendina-menu button').all_inner_texts()
        ok(any('Crea piano' in v for v in voci) and any('Preparazione del piano' in v for v in voci), 'A: nel ⋯ Crea piano e Preparazione del piano (%s)' % voci + t)
        pg.keyboard.press('Escape'); pg.wait_for_selector('.tendina-menu', state='detached')
        # B
        r = pg.inner_text('.piano-righello')
        ok('Giorno 4 di 31' in r and 'In ritardo di' in r, 'B: righello con il giorno e il ritardo a parole (%s)' % r.replace('\n', ' | ') + t)
        ok(pg.locator('.piano-righello .righello .righello-passi i').count() >= 1 and pg.locator('.piano-righello .righello-oggi').count() == 1, 'B: la barra è quella di Oggi (celle e segno di oggi)' + t)
        # C
        det = pg.locator('details.piano-passati')
        ok(det.count() == 1 and not det.evaluate('d => d.open') and 'da recuperare' in det.locator('summary').inner_text(), 'C: giorni passati in una riga chiusa che dice se ci sono step da recuperare (156: il numero solo nel righello)' + t)
        primo = pg.evaluate("document.querySelector('.pagina > .piano-lista > .agenda-giorno')?.id")
        ok(primo == 'piano-oggi', 'C: la lista parte da oggi (%s)' % primo + t)
        det.locator('summary').click(); pg.wait_for_function("() => (document.querySelector('details.piano-passati').open)")
        s0 = pg.locator('details.piano-passati .voce-sotto').first.inner_text()
        ok(s0.startswith('In ritardo'), 'C: aperta, la riga passata inizia con «In ritardo» (%s)' % s0[:30] + t)
        # D
        g = pg.locator('#piano-oggi')
        ok(g.locator('.linguetta').count() >= 1 and g.locator('.linguetta').first.inner_text().startswith('p'), 'D: linguetta delle pagine nelle righe di oggi' + t)
        tagli = pg.evaluate("[...document.querySelectorAll('#piano-oggi .voce-sotto')].filter(e => e.scrollHeight > e.clientHeight + 1).length")
        ok(tagli == 0, 'D: nessun sottotitolo tagliato nel giorno di oggi (%d)' % tagli + t)
        az = pg.evaluate("(() => { const b = document.querySelector('#piano-oggi .st-azioni'), r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), getComputedStyle(b).backgroundColor]; })()")
        ok(az[0] >= 44 and az[1] >= 44 and az[2] in ('rgba(0, 0, 0, 0)', 'transparent'), 'D: ⋯ di riga quieto e da 44 px (%s)' % az + t)
        # E
        rg = pg.evaluate("[getComputedStyle(document.documentElement).getPropertyValue('--raggio').trim(), getComputedStyle(document.querySelector('#piano-oggi')).borderTopLeftRadius]")
        ok(rg[1] == rg[0] and rg[0] != '0px', 'E: angoli del giorno dal token --raggio (%s)' % rg + t)
        ok(pg.evaluate('document.documentElement.scrollWidth') <= 360, 'E: niente scorrimento orizzontale a 360 px' + t)
        # F. Due render nello stesso turno non devono duplicare Crea sulla nuova testata.
        pg.set_viewport_size({'width': 1280, 'height': 894})
        pg.evaluate("() => { disegna(); disegna(); }")
        pg.wait_for_selector('.st-riga')
        ok(pg.locator('.crea-btn').count() == 1, 'F: un solo Crea su tablet' + t)
        ok(pg.locator('.piano-testa').inner_text().find('Gestisci') >= 0, 'F: menu del piano riconoscibile' + t)
        pg.evaluate("Studio.nascondiPiano('piano-raffinamento',true); disegna()")
        for annulla in (True, False):
            pg.get_by_role('button', name='Altre azioni del piano').click()
            pg.get_by_role('menuitem', name='Elimina il piano').click()
            pg.locator('.dialogo').get_by_text('Annulla' if annulla else 'Elimina il piano', exact=True).click()
            pg.wait_for_selector('.dialogo', state='detached')
            ok(pg.evaluate("Studio.pkPiani().some(p => p.id==='piano-raffinamento')") == annulla, 'F: conferma rispettata' + t)
        pg.wait_for_function("() => Studio.pkPiani().length === 1")
        pg.evaluate("Stato.scritto()")
        pg.reload()
        pg.wait_for_selector('.tabbar')
        pg.evaluate("Studio.caricaDalSito()")
        ok(pg.evaluate("Studio.pkPiani().map(p=>p.id)") == ['piano'] and pg.evaluate("Studio.pkStep().length") >= 3, 'F: al riavvio restano il primo piano e le schede' + t)
        pg.evaluate("UI.studioVista='piano'; vai('studio')")
        pg.get_by_role('button', name='Altre azioni del piano').click()
        pg.get_by_role('menuitem', name='Elimina il piano').click()
        pg.locator('.dialogo').get_by_text('Elimina il piano', exact=True).click()
        pg.wait_for_selector('.piano-vuoto')
        ok(pg.locator('.piano-vuoto .btn', has_text='Crea piano').count() == 1, 'F: dopo l’ultimo piano si può ricominciare' + t)
        ok(not pagerr, 'E: 0 errori di pagina %s' % pagerr + t)
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK piano_redesign' if not err else '%d FAIL' % len(err))
exit(1 if err else 0)
