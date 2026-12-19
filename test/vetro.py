# Test v0.20: vetro leggero — attivo di base (dal 19/12 sempre: un «no» salvato è ignorato), barra galleggiante, forme delle materie, movimento ridotto.
import os, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!Studio.pkPiano())")
    ok(pg.evaluate("document.documentElement.dataset.vetro") == 'si', 'vetro attivo di base')
    st = pg.evaluate("(() => { const s = getComputedStyle(document.querySelector('.tabbar')); return [s.position, s.backdropFilter, s.borderRadius]; })()")
    ok(st[0] == 'fixed' and 'blur' in st[1] and st[2] == '26px', 'barra galleggiante di vetro: %s' % st)
    pg.evaluate("vai('cal', 'agenda', oggi())"); pg.wait_for_selector('.agenda-giorno.oggi')   # 19/12: le voci di studio di oggi stanno nel Calendario, non in Oggi
    ok(pg.locator('.agenda-giorno.oggi .voce-lista .forma-mat').count() >= 2, 'forme delle materie nelle voci di studio')
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('.og-riepilogo')
    ok(pg.evaluate("formaMateria('C') + formaMateria('B') + formaMateria('F')") == '◆●▲', 'forme base Chi/Bio/Fis')
    # l'avvio salva i pacchetti e ridisegna la stessa scheda (senza .entra): si cambia scheda a app ferma da 300 ms (gara vista il 27/11, max 3 s)
    pg.evaluate("new Promise(ok => { let t = setTimeout(ok, 300); const m = new MutationObserver(() => { clearTimeout(t); t = setTimeout(ok, 300); }); m.observe(document.getElementById('app'), { childList: true }); setTimeout(ok, 3000); })")
    pg.evaluate("vai('studio')"); pg.wait_for_timeout(50)
    ok(pg.evaluate("document.querySelector('main').classList.contains('entra')"), 'animazione di ingresso al cambio scheda')
    pg.evaluate("Stato.salva(Object.assign({}, imp()), true); disegna()"); pg.wait_for_timeout(100)
    ok(not pg.evaluate("document.querySelector('main').classList.contains('entra')"), 'nessuna animazione ai ridisegni della stessa scheda')
    # l'ultimo elemento della pagina non resta sotto la barra
    pg.evaluate("const m = document.querySelector('main'); m.scrollTop = m.scrollHeight"); pg.wait_for_timeout(100)
    ok(pg.evaluate("(() => { const c = Array.from(document.querySelectorAll('main .pagina > *')).pop().getBoundingClientRect();   /* 19/12: Studio si apre sul Piano, che non ha .card */ return c.bottom <= document.querySelector('.tabbar').getBoundingClientRect().top + 1; })()"), 'ultima scheda visibile sopra la barra')
    # 19/12 (Fase 1 punto 6, scelta dell'utente): «Effetto vetro» tolto da Aspetto; un «no» salvato prima è ignorato
    pg.evaluate("() => { imp().vetro = 'no'; applicaTema(); }"); pg.wait_for_timeout(100)
    ok(pg.evaluate("document.documentElement.dataset.vetro") == 'si' and pg.evaluate("getComputedStyle(document.querySelector('.tabbar')).position") == 'fixed', 'un vetro spento salvato è ignorato: barra di vetro')
    pg.evaluate("UI.altroSez='aspetto'; vai('altro')"); pg.wait_for_timeout(200)
    ok(pg.locator('.riga', has_text='Effetto vetro').count() == 0, 'nessuna riga «Effetto vetro» in Aspetto')
    ctx2 = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
    pg2 = ctx2.new_page(); pg2.goto(URL); pg2.wait_for_selector('.tabbar'); pg2.wait_for_timeout(500); pg2.evaluate("vai('task')")
    ok(pg2.evaluate("getComputedStyle(document.querySelector('main.entra > .pagina')).animationName") == 'none', 'movimento ridotto rispettato')
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
