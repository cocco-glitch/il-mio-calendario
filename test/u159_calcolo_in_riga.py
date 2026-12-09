"""U-159: il calcolo in linea degli appunti trova l'espressione finale della riga, e «Calcolo» del menu calcola davvero.
Prima: «La forza è 12*3,5=» non dava nulla (il valutatore riceveva la riga intera, parole comprese); «Area: 2*pi*3=» idem;
la voce «🧮 Calcolo» del menu ▾ mostrava solo un avviso con le istruzioni.
Ora: si prova la riga intera, poi le sue code dopo ogni spazio o «:», dalla più lunga; la voce del menu mette
« = risultato» in fondo alla riga del cursore (e l'avviso resta quando nella riga non c'è un calcolo).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CASI = [('La forza è 12*3,5=', '42'), ('Area: 2*pi*3=', '18,8496'), ('Ho 3 mele e 2 pere, quindi 3+2=', '5'), ('totale 10/4 =', '2,5'),
        ('m = 2\nIl peso è m*9,81 =', '19,62'), ('12*3,5=', '42'), ('ciao =', None), ('5 =', None), ('Il valore di x =', None), ('Capitolo 3 =', None)]

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    r = pg.evaluate("casi => casi.map(([t]) => Calcolo.suggerisci(t, t.length))", CASI)
    for (t, atteso), got in zip(CASI, r):
        ok(got == atteso, 'suggerisci(%r) → %r (atteso %r)' % (t, got, atteso))
    # nell'editor: la bolla compare anche con parole prima del calcolo
    pg.evaluate("""() => { Stato.salva({ id: 'ap-u159', type: 'appunto', updatedAt: 1, titolo: 'Forze', testo: '', creato: '2026-12-01' }, true);
      const i = imp(); i.modoAppunti = 'testo'; Stato.salva(i, true); vai('appunti'); apriAppunto(Stato.prendi('ap-u159')); }""")
    pg.wait_for_selector('.appunto-testo')
    pg.click('.appunto-testo'); pg.keyboard.type('La forza è 12*3,5 =')
    pg.locator('.calcolo-bolla:not([hidden])').wait_for()
    ok('42' in pg.locator('.calcolo-bolla').inner_text(), 'editor: la bolla propone 42 dopo «La forza è 12*3,5 =»')
    pg.keyboard.press('Enter')
    ok(pg.input_value('.appunto-testo').endswith('La forza è 12*3,5 = 42'), 'editor: Invio inserisce il risultato (%r)' % pg.input_value('.appunto-testo')[-30:])
    # voce del menu: calcola la riga del cursore, senza «=» scritto
    pg.keyboard.press('Enter'); pg.keyboard.type('Spesa: 3*4,5')
    pg.click('.appunto-barra .tendina-btn'); pg.locator('.tendina-menu button', has_text='Calcolo').click()
    ok(pg.input_value('.appunto-testo').endswith('Spesa: 3*4,5 = 13,5'), 'menu «Calcolo»: aggiunge « = 13,5» alla riga (%r)' % pg.input_value('.appunto-testo')[-30:])
    # riga senza calcolo: resta l'avviso con le istruzioni, il testo non cambia
    pg.keyboard.press('End'); pg.keyboard.press('Enter'); pg.keyboard.type('Solo parole')
    prima = pg.input_value('.appunto-testo')
    pg.click('.appunto-barra .tendina-btn'); pg.locator('.tendina-menu button', has_text='Calcolo').click()
    pg.wait_for_function("() => /Scrivi un calcolo e «=»/.test(document.body.innerText)")
    ok(pg.input_value('.appunto-testo') == prima, 'menu «Calcolo» su una riga senza calcolo: avviso, testo invariato')
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
