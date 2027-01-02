# Test v0.26: seconda persona — il programma del sito resta del proprietario.
import subprocess, sys, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete   # U-121 (R15): porta scelta dal sistema (prima 8770 fissa), rete esterna chiudibile con IMC_RETE_CHIUSA=1
srv, BASE = servi(host='127.0.0.2')   # resta un host «non locale» per l'app
errori = []
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); chiudi_rete(pg.context)
        pg.on('pageerror', lambda e: errori.append(str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_timeout(1500)
        assert pg.evaluate("Stato.tutti('pacchetto', true).filter(r => !r.deleted).length") == 0, 'senza account l\'app deve essere vuota'
        assert not pg.evaluate("Drive.eProprietario()")
        pg.evaluate("Drive.stato.email = 'proprietario@example.com'")
        assert pg.evaluate("Drive.eProprietario()")
        pg.evaluate("Studio.caricaDalSito()"); pg.wait_for_timeout(800)
        n = pg.evaluate("Stato.tutti('pacchetto', true).filter(r => r.daSito).length")
        assert n >= 3, n
        pg.evaluate("Drive.stato.email = 'altra.persona@example.com'")
        assert not pg.evaluate("Drive.eProprietario()")
        tolti = pg.evaluate("Studio.togliSito()")
        assert tolti >= n and pg.evaluate("Stato.tutti('pacchetto', true).filter(r => !r.deleted).length") == 0
        assert pg.evaluate("Stato.tutti('esame').filter(r => !r.deleted && r.daSito).length") == 0
        pg.evaluate("Studio.caricaDalSito()"); pg.wait_for_timeout(800)
        assert pg.evaluate("Stato.tutti('pacchetto', true).filter(r => !r.deleted).length") == 0, 'il secondo account non deve ricevere il programma del sito'
        pg.evaluate("Drive.stato.email = 'proprietario@example.com'")
        pg.evaluate("Studio.caricaDalSito()"); pg.wait_for_timeout(800)
        assert pg.evaluate("Stato.tutti('pacchetto', true).filter(r => !r.deleted).length") >= 3
        assert not errori, errori
        print('TUTTO OK seconda persona: programma del sito solo al proprietario')
        b.close()
finally:
    srv.shutdown()
