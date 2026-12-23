"""U-068 (⭐ regola dei menu, 09/12/2026) → Fase 1 punto 6 (19/12/2026, scelte dell'utente): Aspetto da 38 a 7 controlli.
Prima: «Personalizza» con 5 gruppi apribili, 3 preset, carattere, densità, angoli, vetro, sfondo, «Nuovo aspetto» (38 controlli).
- A: a 360 px Aspetto ha 7 righe e 7 controlli, nessun gruppo da aprire, al più 7 impostazioni in vista (⭐ regola dei menu).
- B: la scheda sta in uno schermo da 360×780 sopra la barra e la pagina non scorre in orizzontale.
- C: «Colore accento» apre un foglio con 8 campioni con il nome; «Ambra» cambia l'accento e la riga lo dice.
- D: «Suoni e voce» apre un foglio con Suoni, Voce di Ascolta, Velocità e 4 volumi; «Spenti» si legge poi nella riga.
- E: «Barra e vista iniziale» apre un foglio con 4 interruttori e «Barra su PC»; tolta Biblioteca, la barra la perde e la riga dice 3 su 4.
- F: i valori salvati delle impostazioni tolte (sfondo, carattere, angoli, densità, vetro) sono ignorati.
- G: Modalità esame è in Altro › Studio e AI, non più in Aspetto.
- H: nessun errore JS. Servizi simulati: nessuno (solo dati locali)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CONTROLLI = """() => [...document.querySelectorAll('main button, main input, main select, main textarea, main summary')].filter(e => e.getBoundingClientRect().height > 0)
  .map(e => e.getAttribute('aria-label') || (e.closest('.riga') && e.closest('.riga').querySelector('.riga-eti').textContent) || e.textContent.trim())"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT'); chiudi_rete(ctx)
    pg = ctx.new_page(); js = []; pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove()); UI.altroSez = 'aspetto'; vai('altro')"); pg.wait_for_selector('main .apre')
    righe = pg.evaluate("[...document.querySelectorAll('main .riga .riga-eti')].map(e => e.textContent)")
    ctr = pg.evaluate(CONTROLLI)
    ok(righe == ['Tema', 'Colore accento', 'Dimensione testo', 'Suoni e voce', 'Animazioni', 'Il tuo Wind', 'Barra e vista iniziale'] and len(ctr) == 7,
       'A: 7 righe e 7 controlli (%s | %d: %s)' % (righe, len(ctr), ctr))
    ok(pg.locator('main details').count() == 0 and pg.locator('main .preset-scheda, main .chip').count() == 0, 'A: nessun gruppo da aprire e nessun preset')
    card = pg.evaluate("(() => { const c = document.querySelector('main .card').getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(); return [Math.round(c.bottom), Math.round(t.top), document.documentElement.scrollWidth]; })()")
    ok(card[0] <= card[1] and card[2] <= 360, 'B: la scheda finisce a %d px, sopra la barra (%d px), larghezza %d px' % tuple(card))

    pg.get_by_role('button', name='Colore accento: Petrolio').click()
    nomi = pg.locator('.foglio [role=radio]').all_inner_texts()
    ok(nomi == ['Petrolio', 'Menta', 'Ambra', 'Rosa', 'Lavanda', 'Cielo', 'Arancio', 'Ardesia'], 'C: 8 campioni con il nome (%s)' % nomi)
    pg.get_by_role('radio', name='Ambra').click(); pg.wait_for_selector('.foglio', state='detached')
    acc = pg.evaluate("[getComputedStyle(document.documentElement).getPropertyValue('--accento').trim(), imp().accento]")
    ok(acc == ['#e9a23b', '#e9a23b'] and pg.get_by_role('button', name='Colore accento: Ambra').count() == 1, 'C: Ambra applicato e scritto nella riga (%s)' % acc)

    pg.get_by_role('button', name='Suoni e voce: Attivi').click()
    pg.wait_for_selector('.foglio .riga >> text=Velocità della voce')
    eti = pg.evaluate("[...document.querySelectorAll('.foglio .riga .riga-eti')].map(e => e.textContent)")
    ok(eti == ['Suoni', 'Voce di Ascolta', 'Velocità della voce', 'Tocco', 'Pannelli', 'Quiz', 'Fine quiz'], 'D: foglio Suoni e voce completo (%s)' % eti)
    pg.locator('.foglio .riga', has_text='Suoni').first.locator('select').select_option('no'); pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio-sfondo', state='detached')
    ok(pg.get_by_role('button', name='Suoni e voce: Spenti').count() == 1 and pg.evaluate("imp().suono") == 'no', 'D: «Spenti» salvato e letto nella riga')

    pg.get_by_role('button', name='Barra e vista iniziale: 4 su 4').click()
    ok(pg.locator('.foglio .widget-riga').count() == 4 and pg.locator('.foglio .riga', has_text='Barra su PC').count() == 1, 'E: 4 interruttori e «Barra su PC» nel foglio')
    pg.get_by_label('Mostra «Biblioteca» nella barra').uncheck(force=True); pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio-sfondo', state='detached')
    ok(pg.locator('.tabbar button', has_text='Biblioteca').count() == 0 and pg.get_by_role('button', name='Barra e vista iniziale: 3 su 4').count() == 1, 'E: Biblioteca tolta dalla barra, riga «3 su 4»')

    ign = pg.evaluate("""() => { const i = imp(); Object.assign(i, { sfondo: '#ffffff', font: 'serif', raggio: 4, densita: 'compatta', vetro: 'no' }); applicaTema();
      const r = document.documentElement, st = getComputedStyle(r); return [r.style.getPropertyValue('--bg'), r.style.getPropertyValue('--font'), st.getPropertyValue('--raggio').trim(), r.dataset.densita || '', r.dataset.vetro]; }""")
    ok(ign == ['', '', '12px', '', 'si'], 'F: sfondo, carattere, angoli, densità e vetro salvati sono ignorati (%s)' % ign)

    ok(pg.locator('main .riga', has_text='Modalità esame').count() == 0, 'G: Modalità esame non è più in Aspetto')
    pg.evaluate("UI.altroSez = 'studio'; vai('altro')"); pg.wait_for_selector('main .riga >> text=Profilo di studio')
    sel = pg.locator('main .riga', has_text='Modalità esame').locator('select')
    ok(sel.count() == 1 and sel.input_value() == 'auto', 'G: Modalità esame in Studio e AI (Ultimi 21 giorni)')
    sel.select_option('no'); ok(pg.evaluate("imp().modoEsame") == 'no', 'G: «Spenta» salvata da Studio e AI')
    ok(not js, 'H: nessun errore JS (%s)' % js[:2])
    b.close()
srv.shutdown()
print('FALLITI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
