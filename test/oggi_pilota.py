"""D4 pilota di Oggi (D3 parte 2, 09/12: acceso di predefinito, senza lampo dell'Oggi classico all'avvio): interruttore in Aspetto (stessa preferenza del quiz), riepilogo in 3 tessere, riquadri piegati sotto «Adesso», un solo «Inizia». Solo UI."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    # D3 parte 2: a ogni fotogramma, un Oggi classico visibile prima che il pilota lo sistemi è un «lampo»
    ctx.add_init_script("""() => { window.__lampo = 0; const giro = () => { const m = document.querySelector('main[data-scheda="oggi"] > .pagina');
      if (m && !m.classList.contains('og-pilota') && m.querySelector('.studia-ora') && getComputedStyle(m).visibility === 'visible') window.__lampo++;
      if (performance.now() < 8000) requestAnimationFrame(giro); }; requestAnimationFrame(giro); }""".replace('() => {', '(() => {', 1) + ')()')
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner'))
    pg.wait_for_function("() => !!trovaScheda('C-3.1.1-1')")
    pg.evaluate("vai('oggi')")
    pg.wait_for_selector('.og-pilota .og-riepilogo')
    ok(pg.evaluate("localStorage.getItem('imc-quiz-preferenze')") is None, 'nessuna preferenza scritta: è il predefinito')
    ok(pg.evaluate("window.__lampo") == 0, 'all\'avvio nessun lampo dell\'Oggi classico (%d fotogrammi)' % pg.evaluate("window.__lampo"))
    # Interruttore in Altro › Aspetto › Suoni e animazioni
    pg.evaluate("UI.altroSez='aspetto'; vai('altro')")
    sel = pg.locator('.riga', has_text='Nuovo aspetto').locator('select')
    ok(sel.count() == 1 and sel.input_value() == 'si', 'interruttore in Aspetto, acceso di base')
    sel.select_option('no')
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('.studia-ora')
    ok(pg.locator('.og-riepilogo, .og-piega').count() == 0, 'spento: Oggi resta com\'era')
    pg.evaluate("UI.altroSez='aspetto'; vai('altro')")
    sel.select_option('si')
    ok(pg.evaluate("JSON.parse(localStorage.getItem('imc-quiz-preferenze')).pilota") is True, 'stessa preferenza del quiz')
    pg.evaluate("vai('oggi')")
    pg.wait_for_selector('.og-pilota .og-riepilogo')
    ok(pg.locator('.og-tessera').count() == 3, 'riepilogo in 3 tessere')
    pieghe = pg.locator('.og-piega')
    ok(pieghe.count() >= 1, 'riquadri sotto «Adesso» piegati (%d)' % pieghe.count())
    ok(pg.evaluate("[...document.querySelectorAll('.og-piega')].every(d => !d.open)"), 'piegati chiusi di base')
    # 15/12: «Inizia la giornata» (rituale del mattino, F5a, solo 5–12) non è l'avvio dello studio: il test lo contava e falliva
    # solo di mattina. Si contano gli avvii dello studio; il rituale resta un pulsante di testo (btn-testo) in «Adesso».
    inizia = pg.evaluate("[...document.querySelectorAll('main button')].filter(b => /Inizia/.test(b.textContent) && b.offsetParent && !b.closest('.rituale')).length")
    ok(pg.evaluate("[...document.querySelectorAll('.rituale button')].every(b => b.classList.contains('btn-testo'))"), 'il rituale del mattino, se c\'è, è un pulsante di testo (non compete con «Inizia»)')
    ok(inizia == 1, 'un solo «Inizia» in vista (%d)' % inizia)
    ok(pg.locator('.og-pilota > section.card:not(.adesso)').count() == 0, 'nessun muro di riquadri aperti')
    # Aprire un riquadro: resta aperto al ridisegno
    t = pieghe.first.locator('summary').inner_text()
    pieghe.first.locator('summary').click()
    pg.evaluate('disegna()')
    pg.wait_for_selector('.og-piega')
    ok(pg.evaluate("[...document.querySelectorAll('.og-piega')].some(d => d.open && d.querySelector('summary').textContent === %r)" % t), 'riquadro aperto resta aperto al ridisegno')
    # Tessera dei ripassi apre «Ripassa», se c'è
    if pg.locator('.og-piega .ripassa').count():
        pg.evaluate('disegna()'); pg.wait_for_selector('.og-tessera')
        pg.locator('.og-tessera').nth(1).click()
        ok(pg.evaluate("document.querySelector('.ripassa').closest('details').open"), 'tessera ripassi apre «Ripassa»')
    # Posizione e ritorno: Altro › sezione e Studio › sotto-step, tasto Indietro del telefono
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); UI.altroSez = GRUPPI_ALTRO[0][0]; vai('altro')")
    pg.wait_for_function("history.state && document.querySelector('.testata .indietro')")
    pg.go_back(); pg.wait_for_function("UI.altroSez === null")
    ok(pg.evaluate("UI.scheda") == 'altro', 'Indietro del telefono: dalla sezione torna ad Altro')
    pg.evaluate("vai('studio')"); pg.wait_for_timeout(500)
    if pg.evaluate("!!document.querySelector('.voce-lista.sotto, .voce-corpo')"):
        pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove()); document.querySelector('.voce-lista.sotto, .voce-corpo').click()")
        pg.wait_for_function("UI.studioSub && document.querySelector('.testata .indietro')")
        ok(pg.locator('main .btn-testo.indietro').count() == 0, 'sotto-step: il ritorno sale nella testata')
        pg.go_back(); pg.wait_for_function("UI.studioSub === null")
        ok(pg.evaluate("UI.scheda") == 'studio', 'Indietro del telefono: dal sotto-step torna a Studio')
    # R13 A, allineamento 2 (14/12): righello del piano sotto le tessere (celle step ≤ 7, tacche dei giorni, segno di oggi)
    pg.evaluate("""() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
      const d = g => ymd(piuGiorni(oggi(), g));
      const giorni = [-4, -2, 0, 2, 4, 6].map((g, i) => ({ data: d(g), n: i + 1, voci: [{ k: 'R13.' + i + 'a', t: 'Argomento ' + i }, { k: 'R13.' + i + 'b', t: 'Argomento ' + i + 'b' }] }));
      Stato.salva({ id: 'pk-r13-righello', type: 'pacchetto', contenuto: { tipo: 'piano', id: 'r13-righello', titolo: 'Piano righello', aggiornato: '', giorniTeoria: 2, giorni }, updatedAt: 0 }, true);
      Studio.segna('step-R13.0a', { fatta: true }); Studio.segna('step-R13.0b', { fatta: true }); Studio.segna('step-R13.1a', { fatta: true });
      vai('oggi'); }""")
    pg.wait_for_selector('.og-riepilogo .righello', timeout=8000)
    rg = pg.evaluate("""() => { const r = document.querySelector('.og-riepilogo .righello'), b = r.getBoundingClientRect();
      return { celle: r.querySelectorAll('.righello-passi i').length, piene: [...r.querySelectorAll('.righello-passi i')].map(i => +i.style.getPropertyValue('--p')),
        tacche: r.querySelectorAll('.righello-tacche s').length, lunghe: r.querySelectorAll('.righello-tacche s.lunga').length,
        oggi: parseFloat(r.querySelector('.righello-oggi').style.getPropertyValue('--oggi')), label: r.getAttribute('aria-label'),
        largo: b.width, dentro: b.right <= innerWidth + 1, sotto: b.top > document.querySelector('.og-tessera').getBoundingClientRect().bottom - 1 }; }""")
    ok(rg['celle'] == 7 and rg['piene'][0] > 0 and rg['piene'][-1] == 0, 'righello: 12 step in 7 celle, la prima piena, l\'ultima vuota (%s)' % rg['piene'])
    ok(rg['tacche'] == 11 and rg['lunghe'] == 2, 'righello: una tacca per giorno del piano, lunga ogni 7 (%d, %d)' % (rg['tacche'], rg['lunghe']))
    ok(35 <= rg['oggi'] <= 45, 'righello: oggi al 40%% del tempo del piano (%.1f)' % rg['oggi'])
    ok('3 step fatti su 12' in (rg['label'] or ''), 'righello: etichetta per i lettori di schermo (%s)' % rg['label'])
    ok(rg['dentro'] and rg['sotto'] and pg.evaluate("innerWidth >= document.documentElement.scrollWidth"), 'righello: sotto le tessere, dentro i 360 px')
    pg.locator('.og-riepilogo').screenshot(path='test/artifacts/r13-righello-oggi.png')
    # Spento: Oggi torna com'era
    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', '{\"pilota\":false}'); disegna()")
    ok(pg.locator('.og-riepilogo, .og-piega').count() == 0, 'spento: Oggi torna com\'era')
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
