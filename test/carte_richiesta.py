"""v0.82.1 (decisione utente 07/12): negli ultimi 3 giorni prima di un esame la coda automatica non dà carte nuove, ma i ripassi
chiesti a mano di carte nate dai propri errori o appunti si aprono lo stesso: «Ripassa gli errori come flashcard» (Errori) e
«Ripassa le sue carte» (menu ⋯ dell'appunto). «Ripassale ora» a fine quiz è in finequiz.py. Data fissa: esame di esempio il 10/12."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, _ = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    errori = []; pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time='2026-12-08T10:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkStep().length >= 3 && esamiNoti().length >= 1")
    me = pg.evaluate("[modalitaEsame(), ymd(new Date()), esamiNoti().map(e => e.data)]")
    ok(me[0] == 2, 'esame di esempio fra 2 giorni: modalità esame attiva (%s)' % me)

    # 1. Errori dei quiz → «Ripassa gli errori come flashcard»
    pg.evaluate("""() => { const s = Studio.schedeDi(Studio.trovaSotto('C2.1').sub)[3];
      Domande.registra(s.id, 'Prova', { sbagliate: [['Quanto vale R?', '0,0821 L·atm/(mol·K)', 'Costante dei gas']] }); UI.studioVista = 'errori'; vai('studio'); }""")
    pg.locator('button', has_text='Ripassa gli errori come flashcard').click()
    pg.wait_for_selector('.carte-area .carta')
    ok(pg.evaluate("Carte.carteDi('mz-errori').length") >= 1 and pg.evaluate("Carte.coda(['mz-errori']).length") == 0,
       'Errori: la coda automatica resta vuota, il pulsante apre le carte appena nate')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.carte-area', state='detached')

    # 2. Appunto con due righe-carta → menu ⋯ «Ripassa le sue carte»
    pg.evaluate("apriAppunto()"); pg.wait_for_selector('.appunto-testo')
    pg.fill('.appunto-testo', '# Gas\n- Costante R :: 0,0821 L·atm/(mol·K)\n- Volume molare a STP :: 22,4 L\n')
    pg.locator('.visore-testa .tendina-btn').click(); pg.locator('.tendina-menu button', has_text='Ripassa le sue carte').click()
    pg.wait_for_selector('.carte-area .carta')
    mz = pg.evaluate("Carte.mazzi().find(m => m.id.startsWith('mz-ap-')).id")
    ok(len(pg.evaluate("Carte.carteDi('%s')" % mz)) == 2 and pg.evaluate("Carte.coda(['%s']).length" % mz) == 0 and pg.inner_text('.carte-contatore') == '1/2',
       'appunto: coda automatica vuota, «Ripassa le sue carte» apre le 2 carte (%s)' % pg.inner_text('.carte-contatore'))
    pg.keyboard.press('Escape'); pg.wait_for_selector('.carte-area', state='detached')

    # 3. La coda automatica non cambia: «Tutti i mazzi» resta senza carte nuove
    ok(pg.evaluate("Carte.conta().nuove") == 0, 'Flashcard › tutti i mazzi: ancora 0 carte nuove a 2 giorni dall\'esame')
    ok(not errori, 'nessun errore di pagina: %s' % (errori or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
