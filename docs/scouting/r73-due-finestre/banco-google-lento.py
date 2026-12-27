"""Finestra d ferma dal disegno di E con un testo aperto. casi: token (Google lento, «Esci soltanto» di là, tocco qui), rientra (UNO esce e rientra di là)"""
import sys, json
caso, N = sys.argv[1], int(sys.argv[2])
from comune_account import *
LENTA = "if (sessionStorage.lenta) { const f = window.fetch; window.fetch = async (u, o) => { if (String(u).includes('/userinfo')) await new Promise(ok => setTimeout(ok, 3500)); return f(u, o); }; }"
APRI = "() => { apriAppunto({ id: 'mio', type: 'appunto', updatedAt: 0, titolo: 'APERTO di UNO', testo: 'inizio' }); }"
ST = "() => ({ mem: Drive.stato.email, sync: Drive.stato.sync, disco: localStorage.getItem('imc-email'), libero: Aggiornamento.libero(), altrove: String(Drive.altrove && Drive.altrove()), avvisi: [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent.slice(0, 60)) })"
with sync_playwright() as p:
    b = p.chromium.launch()
    for i in range(N):
        s = Caso(b); s.uno_dentro(); d = s.apri(); d.wait_for_function(FERMO)
        if caso == 'token': d.add_init_script(LENTA); d.evaluate("() => { sessionStorage.chi = 'uno'; sessionStorage.lenta = 1; location.reload(); }"); d.wait_for_timeout(700); d.wait_for_selector('.tabbar'); s.pronta(d)
        d.evaluate(APRI); d.wait_for_timeout(300)
        if caso == 'token' and i == 0: print('   prima', d.evaluate(ST))
        s.a.evaluate("() => { Privacy.pulisciLocalStorage(false); Drive.logout(); }"); d.wait_for_timeout(200)
        d.evaluate("() => document.querySelector('.foglio, dialog, body').dispatchEvent(new MouseEvent('click', { bubbles: true }))"); d.wait_for_timeout(200); print('   dopo il tocco', d.evaluate(ST))
        if caso == 'token': d.wait_for_timeout(5000); print('   DOPO GOOGLE', d.evaluate(ST))
        else:
            s.entra('uno'); d.wait_for_timeout(300); print('   rientrato di là', d.evaluate(ST))
            d.evaluate("() => { chiudiAperti(); document.activeElement?.blur(); vai('oggi'); void Stato.salva({ id: 'poi', type: 'appunto', updatedAt: 0, titolo: 'POI di UNO', testo: '' }); }"); d.wait_for_timeout(9000)
            d.evaluate("() => document.body.dispatchEvent(new MouseEvent('click', { bubbles: true }))"); d.wait_for_timeout(1500); print('   DOPO', d.evaluate(ST), '| POI sul Drive:', 'POI di UNO' in s.su('uno'), '| POI qui:', d.evaluate("() => !!Stato.prendi('poi')"), '| APERTO:', d.evaluate("() => Stato.prendi('mio')?.testo"))
        s.c.close()
srv.shutdown()
