"""N95 (31/12/2026): eliminato un appunto da ⋯, l'app chiedeva «Salvare su Drive?» per l'appunto appena eliminato. «Salva» lasciava un file orfano su Drive; intanto i 10 secondi di
«Annulla» passavano sotto la finestra. Ora la domanda non esce; esce ancora chiudendo un appunto vivo. Simulati: Google e Drive (test/drive_finto.py), 360 px."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
SALVA = "async t => { Appunti.salva({ ...(Stato.prendi('ap-n') || Appunti.nuovo({ id: 'ap-n', titolo: 'Reni' })), testo: t }); await Stato.scritto(); }"
# due fotogrammi dopo la chiusura del visore: chi doveva aprirsi si è aperto
DOPO = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(document.querySelectorAll('dialog.dialogo-sfondo').length))))"
with sync_playwright() as p:
    b = p.chromium.launch()
    for gia in (False, True):
        n = 'già su Drive, poi cambiato' if gia else 'mai su Drive'
        d = Drive(); x = dispositivo(b, base, d); a_mano(x); x.set_viewport_size({'width': 360, 'height': 780}); x.set_default_timeout(8000); sync(x); x.evaluate(SALVA, 'Dove filtra? :: glomerulo')
        if gia: x.evaluate("async () => { await Appunti.suDrive(Stato.prendi('ap-n')); }"); x.evaluate(SALVA, 'Dove filtra? :: glomerulo\ncambiato')
        file = lambda: [(f['name'], f['body']) for f in d.f.values() if f['name'].endswith('.md')]
        def apri(): x.evaluate("() => vai('appunti')"); x.locator('.nota-tessera, .voce-lista').filter(has_text='Reni').first.click(); x.wait_for_selector('.appunto-testo')
        prima = file(); apri(); x.locator('button[aria-label="Azioni dell\\\'appunto"]').click(); x.get_by_text('Elimina appunto').click(); x.wait_for_selector('.appunto-testo', state='detached')
        q = x.evaluate(DOPO); ok(q == 0 and file() == prima, n + ': eliminato, nessuna domanda e Drive com’era', [q, file()])
        x.locator('.avviso button', has_text='Annulla').click(); x.wait_for_function("() => Stato.prendi('ap-n') && Stato.tutti('carta').length === 1"); ok(x.evaluate("() => Stato.prendi('ap-n').testo.startsWith('Dove filtra?')"), n + ': «Annulla» si tocca subito e lo rimette, con la flashcard')
        apri(); x.locator('.visore-testa button', has_text='Chiudi').click(); x.locator('dialog.dialogo-sfondo', has_text='Salvare «Reni» su Drive?').wait_for(); ok(x.locator('dialog.dialogo-sfondo').count() == 1, n + ': chiudendo un appunto vivo la domanda esce ancora')
        ok(not x.errori, 'nessun errore di pagina', x.errori); x.context.close()
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
