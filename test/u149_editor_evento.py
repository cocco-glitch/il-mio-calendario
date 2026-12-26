"""U-149 (regola ⭐ menu): l'editor dell'evento non mostra più 14 impostazioni in colonna a 360 px.
In vista: titolo, «Tutto il giorno», inizio e fine (data e ora), categoria. Ripetizione, luogo, avvisi, checklist, note
e allegati stanno in «Altri dettagli» (details.ev-altri): chiuso per un evento nuovo, aperto se l'evento ne usa già
qualcuno; il titolo conta gli avvisi, così si vedono anche da chiuso. Tutorial «evaltri» al primo uso.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

VISIBILI = """() => [...document.querySelector('.foglio .modulo').querySelectorAll('input:not([type=file]), select, textarea, button')]
  .filter(e => e.getClientRects().length && !e.closest('details:not([open]) > :not(summary)')).map(e => e.getAttribute('aria-label') || e.placeholder || e.type)"""
SOMMARIO = "() => document.querySelector('.ev-altri > summary').textContent"
APERTO = "() => document.querySelector('.ev-altri').open"

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 1280):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        ctx.add_init_script("window.__aiutiAuto = true")
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => { imp().aiutiVisti = ['adesso', 'oggipiega', 'pianoazioni', 'barra', 'modoesame', 'ripianifica', 'claude-legge']; document.querySelectorAll('.aiuto').forEach(a => a.remove()); apriEvento(); }")
        pg.wait_for_selector('.foglio .titolo-grande')
        v = pg.evaluate(VISIBILI)
        ok(len(v) <= 7, '%d · nuovo evento: %d impostazioni visibili (prima 14): %s' % (larg, len(v), v))
        ok(not pg.evaluate(APERTO) and pg.evaluate(SOMMARIO).startswith('Altri dettagli'), '%d · nuovo evento: «Altri dettagli» chiuso (%s)' % (larg, pg.evaluate(SOMMARIO)))
        ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.aiuto')].some(a => /Ripetizione, luogo, avvisi/.test(a.textContent))", timeout=10000)), '%d · al primo uso il tutorial indica «Altri dettagli»' % larg)
        pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(a => a.remove())")
        pg.locator('.ev-altri > summary').click()
        for nome in ('Aggiungi luogo', 'Aggiungi voce…'):
            ok(pg.get_by_placeholder(nome).is_visible(), '%d · aperto: c\'è «%s»' % (larg, nome))
        ok(pg.get_by_label('Aggiungi avviso').is_visible() and pg.get_by_role('button', name='Carica file').is_visible(), '%d · aperto: avvisi e allegati' % larg)
        pg.fill('.titolo-grande', 'Visita U149 %d' % larg)
        pg.get_by_placeholder('Aggiungi luogo').fill('Ambulatorio')
        pg.get_by_label('Aggiungi avviso').select_option('30')
        ok('1 avviso' in pg.evaluate(SOMMARIO), '%d · il titolo conta gli avvisi (%s)' % (larg, pg.evaluate(SOMMARIO)))
        pg.click('.foglio-testa >> text=Salva'); pg.wait_for_selector('.foglio', state='detached')
        e = pg.evaluate("t => { const e = Stato.tutti('evento').find(e => e.titolo === t); return e && { luogo: e.luogo, promemoria: e.promemoria }; }", 'Visita U149 %d' % larg)
        ok(e == {'luogo': 'Ambulatorio', 'promemoria': [30]}, '%d · luogo e avviso si salvano come prima (%s)' % (larg, e))
        # evento che usa già luogo: «Altri dettagli» parte aperto
        pg.evaluate("t => apriEvento(Stato.tutti('evento').find(e => e.titolo === t))", 'Visita U149 %d' % larg)
        pg.wait_for_selector('.foglio .titolo-grande')
        ok(pg.evaluate(APERTO), '%d · evento con luogo: «Altri dettagli» aperto' % larg)
        pg.click('.foglio-testa >> text=Annulla'); pg.wait_for_selector('.foglio', state='detached')
        # evento senza dettagli: resta chiuso
        pg.evaluate("() => { const i = new Date(); i.setHours(9, 0, 0, 0); const f = new Date(i.getTime() + 36e5); Stato.salva({ id: 'u149-nudo', type: 'evento', updatedAt: 0, titolo: 'Nudo', inizio: dtStr(i), fine: dtStr(f), tuttoIlGiorno: false, promemoria: [], checklist: [] }); apriEvento(Stato.prendi('u149-nudo')); }")
        pg.wait_for_selector('.foglio .titolo-grande')
        ok(not pg.evaluate(APERTO), '%d · evento senza dettagli: «Altri dettagli» chiuso' % larg)
        ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), '%d · niente scorrimento orizzontale' % larg)
        ok(not pagina_err, '%d · nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
