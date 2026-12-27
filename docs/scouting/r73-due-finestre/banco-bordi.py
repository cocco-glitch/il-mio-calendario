"""bordi: lancia|nullo (una lettura di imc-email fallisce una volta, in una finestra sana), scritto (UNO esce e rientra mentre qui si scrive), nessuno (finestra senza account, di là entra DUE, qui si tocca «Collega» e Google dice UNO)"""
import sys
caso, N = sys.argv[1], int(sys.argv[2])
from comune_account import *
ST = "() => ({ mem: Drive.stato.email, sync: Drive.stato.sync, disco: (() => { try { return localStorage.getItem('imc-email'); } catch (_) { return 'NON SI LEGGE'; } })(), acc: Privacy.accLocale(), avvisi: [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent.slice(0, 70)), titoli: Stato.esportaTutto().filter(r => !r.deleted && /di (UNO|DUE)/.test(r.titolo || '')).map(r => r.titolo + '=' + (r.testo || '')).sort().join(', ') })"
TOCCO = "() => document.body.dispatchEvent(new MouseEvent('click', { bubbles: true }))"
ROMPI = "m => { const g = Storage.prototype.getItem; let n = 0; window.__rotte = 0; Storage.prototype.getItem = function (k) { if (k === 'imc-email' && n++ < (window.__volte || 1)) { window.__rotte++; if (m === 'lancia') throw new DOMException('Safari', 'SecurityError'); return null; } return g.call(this, k); }; }"
with sync_playwright() as p:
    b = p.chromium.launch()
    for i in range(N):
        s = Caso(b)
        if caso == 'nessuno':
            d = s.apri(); s.entra('due'); crea(s.a, 'suo', 'VOTI di DUE')
            for _ in range(3): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO)
            d.wait_for_timeout(300); print('   prima   ', d.evaluate(ST)); d.evaluate("() => { __chi = sessionStorage.chi = 'uno'; Drive.login(); }"); d.wait_for_timeout(4000)
            print('   DOPO  d ', d.evaluate(ST)); print('   DOPO  a ', s.a.evaluate(ST), '| VOTI sul Drive di DUE', 'VOTI di DUE' in s.su('due'), '| in quello di UNO', 'VOTI' in s.su('uno'))
        else:
            s.uno_dentro(); d = s.apri(); d.wait_for_function(FERMO)
            if caso in ('lancia', 'nullo'):
                d.evaluate("v => { window.__qui = 1; window.__volte = v; }", int(sys.argv[3]) if len(sys.argv) > 3 else 1); d.evaluate(ROMPI, caso)
                d.evaluate("() => { void Drive.sincronizza(false).catch(() => 0); }"); d.wait_for_timeout(700); print('   subito', d.evaluate('() => [window.__rotte, window.__qui]'), d.evaluate(ST))
                try: d.evaluate("() => { void Stato.salva({ id: 'poi', type: 'appunto', updatedAt: 0, titolo: 'POI di UNO', testo: 'x' }); }")
                except Exception as e: print('   salva:', str(e)[:80])
                d.wait_for_timeout(500); d.evaluate("() => { void Drive.sincronizza(false); }"); d.wait_for_timeout(3000); print('   DOPO  ', d.evaluate('() => window.__qui'), d.evaluate(ST), '| POI sul Drive', 'POI di UNO' in s.su('uno'), s.errori[:2])
            else:
                d.evaluate("() => apriAppunto(Stato.prendi('vecchio'))"); d.wait_for_timeout(500); t = d.locator('.appunto-testo'); t.fill('prima riga'); 
                s.a.evaluate("() => { Privacy.pulisciLocalStorage(false); Drive.logout(); }"); d.wait_for_timeout(300); d.evaluate(TOCCO); t.type(' seconda'); d.wait_for_timeout(200); s.entra('uno'); t.type(' terza'); d.wait_for_timeout(4500); print('   scrive ', d.evaluate(ST))
                d.evaluate("() => { salvaAperti(); chiudiAperti(); document.activeElement?.blur(); vai('oggi'); }"); d.wait_for_timeout(600); d.evaluate(TOCCO); d.wait_for_timeout(6000); print('   DOPO   ', d.evaluate(ST), '| terza sul Drive', 'seconda terza' in s.su('uno'), s.errori[:2])
        s.c.close()
srv.shutdown()
