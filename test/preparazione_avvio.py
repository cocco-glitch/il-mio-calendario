"""Preparazione aperta prima che i dati siano pronti (trovato il 09/12 dalla CI: u140_preparazione_quieta rosso 1 volta su 2).
Aperta appena avviata l'app, la Preparazione poteva leggere zero schede («Nessuna scheda in questo ambito»); 20 ms dopo
arrivavano i dati e il foglio passava a «Dati cambiati: aggiorna il riepilogo.», vuoto, finché non si toccava il pulsante.
Ora un riepilogo vuoto si rilegge da solo quando cambiano i dati; un riepilogo pieno invece resta invalidato con il pulsante
(comportamento di test/preparazione.py, invariato). Qui la finestra si riproduce in modo deterministico: le schede mancano
all'apertura e compaiono con un salvataggio.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

RIEPILOGO = "() => /Programma: \\d+ di [1-9]\\d* schede/.test(document.querySelector('.preparazione')?.innerText || '')"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    # come all'avvio: all'apertura non c'è ancora nessuna scheda
    pg.evaluate("() => { window.__schede = tutteLeSchede; window.tutteLeSchede = () => []; apriPreparazione(); }")
    ok(attesa(lambda: pg.wait_for_selector('.preparazione [role=status]:has-text("Nessuna scheda in questo ambito")')), 'aperta senza dati: «Nessuna scheda in questo ambito»')
    # arrivano i dati (un salvataggio, come il caricamento del pacchetto di studio)
    pg.evaluate("() => { window.tutteLeSchede = window.__schede; Stato.salva({ id: 'prep-avvio', type: 'nota', updatedAt: Date.now(), testo: 'x' }); Stato.notifica(); }")
    try:
        ok(attesa(lambda: pg.wait_for_function(RIEPILOGO, timeout=60000)), 'arrivati i dati, il riepilogo si rilegge da solo, senza toccare «Aggiorna riepilogo»')
    except Exception:
        ok(False, 'arrivati i dati, il riepilogo si rilegge da solo (stato: %r)' % pg.inner_text('.preparazione [role=status]'))
    ok('Dati cambiati' not in pg.inner_text('.preparazione'), 'nessun «Dati cambiati» rimasto nel foglio')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
