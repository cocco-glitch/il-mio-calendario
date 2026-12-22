"""22/12/2026, caccia ai difetti, C-4: un appunto lasciato aperto non cancella ciò che è stato scritto su un altro dispositivo.
- A aperto e fermo: ciò che arriva si vede subito nella casella, e scrivendo poi resta tutto; niente avvisi;
- B cambiati campi diversi (di là il testo, qui il riassunto): si tengono tutti e due;
- C cambiato lo stesso testo di qua e di là: resta quello di qui, l'altra versione è un appunto a parte, si dice; altri salvataggi non ne creano altre;
- D foglio a mano cambiato di là: si ricarica qui e scrivendo a tastiera non torna quello vecchio;
- E salvataggi normali e «Annulla» del browser come prima; appunto eliminato di là mentre qui si scrive: il testo resta.
Simulati: Google e Drive (test/drive_finto.py). Dati inventati."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano, crea, cambia, vede
srv, base = servi('dist'); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SALVATO = "() => /salvato/.test(document.querySelector('.appunto-stato').textContent) && !/non salvate/.test(document.querySelector('.appunto-stato').textContent)"
def scrivi(pg, sel, t): pg.locator(sel).focus(); pg.keyboard.press('Control+End'); pg.keyboard.type(t); pg.wait_for_function(SALVATO, timeout=6000)
testo = lambda pg: pg.locator('.appunto-testo').input_value()
alt = lambda pg: pg.evaluate("() => Stato.tutti('appunto').filter(x => /altra versione/.test(x.titolo)).map(x => x.testo)")
avvisi = lambda pg: pg.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join('|')")
MANO = "(x) => ({ v: 1, sf: 'bianco', t: ['p;2;#000;' + x + ',10,20,20,30,30'], im: [] })"
with sync_playwright() as p:
    b = p.chromium.launch()
    def coppia(**x):
        d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c); a.evaluate("() => { imp().modoAppunti = 'testo'; }")
        crea(a, 'ap', 'Lezione', 'appunto', **{'testo': 'riga comune', **x}); sync(a); sync(c); a.evaluate("() => apriAppunto(Stato.prendi('ap'))"); a.wait_for_selector('.appunto-testo'); return a, c
    def fine(l, t): ok(not sum((x.errori for x in l), []), t + ' nessun errore di pagina %s' % sum((x.errori for x in l), [])[:2]); [x.context.close() for x in l]
    a, c = coppia(); a.locator('.appunto-testo').focus(); a.keyboard.press('Control+End'); cambia(c, 'ap', testo='riga comune\nscritto su C'); sync(c); sync(a)
    a.wait_for_function("() => /scritto su C/.test(document.querySelector('.appunto-testo').value)", timeout=5000); ok(testo(a) == 'riga comune\nscritto su C', 'A ciò che arriva si vede nell\'appunto aperto')
    scrivi(a, '.appunto-testo', ' e poi A'); sync(a); sync(c); ok(vede(c, 'ap', 'testo') == 'riga comune\nscritto su C e poi A' and not alt(a), 'A scrivendo poi resta tutto, su tutti e due (%r)' % vede(c, 'ap', 'testo'))
    ok('altro dispositivo' not in avvisi(a), 'A nessun avviso'); fine([a, c], 'A')

    a, c = coppia(); cambia(c, 'ap', testo='riga comune\nda C'); sync(c); a.locator('.appunto-riassunto').focus(); a.keyboard.type('in breve'); sync(a); a.wait_for_function(SALVATO, timeout=6000); sync(a); sync(c)
    ok([vede(c, 'ap', 'testo'), vede(c, 'ap', 'riassunto')] == ['riga comune\nda C', 'in breve'] and not alt(a), 'B campi diversi: testo di C e riassunto di A'); fine([a, c], 'B')

    a, c = coppia(); cambia(c, 'ap', testo='riga comune\nda C'); sync(c); a.locator('.appunto-testo').focus(); a.keyboard.press('Control+End'); a.keyboard.type(' mio'); sync(a); a.wait_for_function(SALVATO, timeout=6000)
    ok(vede(a, 'ap', 'testo') == 'riga comune mio' and alt(a) == ['riga comune\nda C'], 'C stesso testo cambiato di qua e di là: tutte e due le versioni (%r, %r)' % (vede(a, 'ap', 'testo'), alt(a)))
    ok('cambiato anche su un altro dispositivo' in avvisi(a), 'C si dice'); cambia(c, 'ap', testo='riga comune\nda C e ancora'); sync(c); a.keyboard.type(' x'); sync(a); a.wait_for_function(SALVATO, timeout=6000); sync(a); sync(c)
    ok(len(alt(a)) == 1 and len(alt(c)) == 1 and vede(c, 'ap', 'testo') == 'riga comune mio x', 'C un secondo scontro nello stesso giorno aggiorna la stessa copia (%s)' % alt(c)); fine([a, c], 'C')

    a, c = coppia(mano=None); a.evaluate("async () => { const r = Stato.prendi('ap'); delete r.mano; await Stato.salva(r); }"); sync(a); sync(c); c.evaluate("async () => { const r = Stato.prendi('ap'); r.mano = (%s)(1); await Stato.salva(r); }" % MANO); sync(c); sync(a)
    scrivi(a, '.appunto-testo', ' tastiera'); sync(a); sync(c); ok(c.evaluate("() => (Stato.prendi('ap').mano || { t: [] }).t.length") == 1 and 'tastiera' in vede(c, 'ap', 'testo') and not alt(a), 'D foglio a mano di C e testo di A insieme'); fine([a, c], 'D')

    # D bis: il foglio è aperto (penna): un tratto vero col mouse, poi C ne aggiunge uno, poi qui si cambia solo il titolo; infine un altro tratto qui
    a, c = coppia(); a.evaluate("() => { document.querySelectorAll('dialog, .visore').forEach(x => x.remove()); imp().modoAppunti = 'mano'; apriAppunto(Stato.prendi('ap')); }"); a.wait_for_selector('.mano-zona canvas', timeout=8000)
    def tratto(y):
        q = a.locator('.mano-zona canvas').last.bounding_box(); a.mouse.move(q['x'] + 60, q['y'] + y); a.mouse.down(); [a.mouse.move(q['x'] + 60 + 12 * k, q['y'] + y + k) for k in range(8)]; a.mouse.up(); a.wait_for_function(SALVATO, timeout=6000)
    N = "() => ((Stato.prendi('ap').mano || {}).t || []).length"; tratto(80); n0 = a.evaluate(N); sync(a); sync(c)
    c.evaluate("async () => { const r = JSON.parse(JSON.stringify(Stato.prendi('ap'))); r.mano.t.push(r.mano.t[0]); await Stato.salva(r); }"); sync(c); sync(a); scrivi(a, '.appunto-titolo', ' nuova'); sync(a); sync(c)
    ok(n0 == 1 and c.evaluate(N) == 2 and vede(c, 'ap').endswith('nuova') and not alt(a), 'D bis foglio aperto: il tratto di C resta (tratti %s, %s)' % (n0, c.evaluate(N)))
    tratto(140); sync(a); sync(c); ok(c.evaluate(N) == 3 and not alt(a), 'D bis e un altro tratto qui si aggiunge (%s)' % c.evaluate(N)); fine([a, c], 'D bis')

    a, c = coppia(); scrivi(a, '.appunto-testo', ' uno'); scrivi(a, '.appunto-testo', ' due'); a.keyboard.press('Control+z'); a.wait_for_function(SALVATO, timeout=6000); ok(testo(a).startswith('riga comune') and testo(a) == vede(a, 'ap', 'testo') and not alt(a), 'E salvataggi e Annulla come prima (%r)' % testo(a))
    sync(a); sync(c); c.evaluate("() => Stato.elimina('ap')"); sync(c); sync(a); scrivi(a, '.appunto-testo', ' vivo'); ok('vivo' in (vede(a, 'ap', 'testo') or ''), 'E eliminato di là mentre qui si scrive: il testo resta'); fine([a, c], 'E'); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
