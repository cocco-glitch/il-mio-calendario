"""23/12/2026, caccia ai difetti (C4-3, M-1), con l'app vera e due dispositivi che passano da Drive:
- A lo stesso appunto cambiato e salvato su tutti e due prima della sync: restano i due testi, uno come appunto a parte, e si dice; niente giri infiniti;
- B titolo di qua e testo di là: uniti, nessuna copia;
- C mappa aperta nell'editor mentre arriva un ramo dall'altro: si vede subito, e il ramo scritto qui si aggiunge;
- D un appunto rimesso da un backup («Ripristina») vince anche sull'altro dispositivo.
Simulati: Google e Drive (test/drive_finto.py). Dati inventati."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano, crea, cambia, vede
srv, base = servi('dist'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
appunti = lambda pg: sorted(pg.evaluate("() => Stato.tutti('appunto').filter(x => !x.deleted).map(x => x.testo)"))
avvisi = lambda pg: pg.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join('|')")
rami = lambda pg: sorted(pg.evaluate("() => Stato.prendi('mp').nodi.map(n => n.t)"))
MAPPA = "async () => { await Stato.salva({ id: 'mp', type: 'mappa', updatedAt: 0, titolo: 'Neuroni', nodi: [{ id: 'n1', t: 'Neuroni', padre: null }, { id: 'n2', t: 'assone', padre: 'n1' }], legami: [] }); }"
RAMO = "async t => { const m = JSON.parse(JSON.stringify(Stato.prendi('mp'))); MappaModello.aggiungi(m, 'n1').t = t; await Stato.salva(m); }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def coppia():
        d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c); return a, c
    def fine(l, t): e = sum((x.errori for x in l), []); ok(not e, t + ' nessun errore di pagina %s' % e[:2]); [x.context.close() for x in l]
    a, c = coppia(); crea(a, 'ap', 'Lezione', 'appunto', testo='comune'); sync(a); sync(c)
    cambia(a, 'ap', testo='comune\ninsulina'); cambia(c, 'ap', testo='comune\nglucagone'); sync(a); sync(c); sync(a); sync(c)
    ok(appunti(a) == ['comune\nglucagone', 'comune\ninsulina'] == appunti(c), 'A due testi già salvati: restano tutti e due (%s)' % appunti(a))
    ok('su due dispositivi' in avvisi(c), 'A si dice')
    v = [vede(x, 'ap', 'updatedAt') for x in (a, c)]; sync(a); sync(c); ok(v[0] == v[1] == vede(a, 'ap', 'updatedAt') == vede(c, 'ap', 'updatedAt'), 'A le sync dopo non cambiano più nulla'); fine([a, c], 'A')
    a, c = coppia(); crea(a, 'ap', 'Lezione', 'appunto', testo='comune'); sync(a); sync(c); cambia(a, 'ap', titolo='Lezione 2'); cambia(c, 'ap', testo='comune\ndi C'); sync(a); sync(c); sync(a)
    ok([vede(a, 'ap'), appunti(a)] == ['Lezione 2', ['comune\ndi C']] and vede(c, 'ap') == 'Lezione 2', 'B titolo e testo uniti, nessuna copia'); fine([a, c], 'B')

    a, c = coppia(); a.evaluate(MAPPA); sync(a); sync(c); a.evaluate("() => { apriMappa('mp'); }"); a.wait_for_selector('.mp-tela .mp-nodo, .mp-tela .mp-t', timeout=8000)
    c.evaluate("async () => { await caricaChunk('mappe.js', () => typeof MappaModello !== 'undefined'); }"); c.evaluate(RAMO, 'dendriti'); sync(c); sync(a)
    a.wait_for_function("() => /dendriti/.test(document.querySelector('.mp-tela').textContent)", timeout=5000); ok('dendriti' in a.locator('.mp-tela').inner_text(), 'C il ramo arrivato si vede nella mappa aperta')
    a.locator('.mp-tela .mp-t', has_text='assone').first.click(); a.keyboard.press('Tab'); a.wait_for_function("() => document.activeElement && document.activeElement.isContentEditable", timeout=5000)
    a.keyboard.type('mielina'); a.keyboard.press('Escape'); a.wait_for_function("() => Stato.prendi('mp').nodi.some(n => n.t === 'mielina')", timeout=5000); sync(a); sync(c)
    ok(rami(c) == ['Neuroni', 'assone', 'dendriti', 'mielina'] == rami(a), 'C e quello scritto qui si aggiunge (%s)' % rami(c)); fine([a, c], 'C')

    a, c = coppia(); crea(a, 'ap', 'Lezione', 'appunto', testo='buono'); sync(a); sync(c); bk = a.evaluate("() => JSON.stringify(Stato.prendi('ap'))"); cambia(a, 'ap', testo='rovinato'); sync(a); sync(c)
    a.evaluate("t => Stato.unisci([JSON.parse(t)], 'ripristina')", bk); sync(a); sync(c); ok(appunti(c) == ['buono'] == appunti(a), 'D il ripristino vale anche sull\'altro (%s)' % appunti(c)); fine([a, c], 'D'); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
