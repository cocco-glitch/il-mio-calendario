"""R3 U-020 (v0.83.0): il ridisegno dopo un salvataggio non perde testo, fuoco né il secondo Invio.
1. Campi che salvano con Invio (Promemoria, promemoria veloce di Oggi, nuova categoria): «primo» Invio «secondo» Invio
   → due record giusti, campo vuoto e ancora col fuoco (prima: «primo» e «primosecondo», campo mai svuotato).
2. Scrittura nella nota del giorno con un salvataggio in sottofondo: nessun ridisegno mentre si scrive (lo stesso campo
   resta nella pagina), ridisegno dopo la pausa con testo e fuoco al loro posto."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, classico

srv, _ = servi(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def due_invii(pg, sel, leggi, nome):
    pg.locator(sel).click()
    pg.keyboard.type('primo ' + nome); pg.keyboard.press('Enter'); pg.keyboard.type('secondo ' + nome); pg.keyboard.press('Enter')
    pg.wait_for_function("n => %s.filter(x => x.endsWith(n)).length >= 2" % leggi, arg=nome, timeout=5000)
    titoli = pg.evaluate("n => %s.filter(x => x.endsWith(n))" % leggi, nome)
    stato = pg.evaluate("s => { const c = document.querySelector(s); return [c.value, document.activeElement === c]; }", sel)
    ok(sorted(titoli) == sorted(['primo ' + nome, 'secondo ' + nome]) and stato == ['', True],
       '%s: due Invio = due record giusti, campo vuoto e col fuoco (%s, %s)' % (nome, titoli, stato))

with sync_playwright() as p:
    b = p.chromium.launch(); pg = classico(b.new_context(viewport={'width': 360, 'height': 800})).new_page()
    errori = []; pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.clock.install(time='2026-11-12T10:00:00+01:00')   # lontano dall'esame di esempio: in modalità esame Oggi nasconde la nota del giorno
    pg.goto(URL); pg.wait_for_selector('.tabbar')

    pg.evaluate("vai('task')"); pg.wait_for_selector('input.rapido')
    due_invii(pg, 'input.rapido', "Stato.tutti('task').map(t => t.titolo)", 'promemoria')
    pg.evaluate("vai('oggi')"); pg.wait_for_selector('input[placeholder="+ Promemoria veloce"]')
    due_invii(pg, 'input[placeholder="+ Promemoria veloce"]', "Stato.tutti('task').map(t => t.titolo)", 'di oggi')
    pg.evaluate("UI.altroSez = 'calendario'; vai('altro')")
    if pg.locator('input[placeholder="+ Nuova categoria"]').count() == 0:
        pg.evaluate("UI.altroSez = null; vai('altro')")
    pg.wait_for_selector('input[placeholder="+ Nuova categoria"]')
    due_invii(pg, 'input[placeholder="+ Nuova categoria"]', "Stato.tutti('categoria').map(c => c.nome)", 'categoria')

    # 2. nota del giorno: salvataggio in sottofondo mentre si scrive
    pg.evaluate("Stato.salva({ ...imp(), widgetNascosti: [] }); vai('oggi')"); pg.wait_for_selector('textarea.nota-giorno')   # «Appunto di oggi» è nascosto di base
    pg.locator('textarea.nota-giorno').click()
    pg.evaluate("window.__nota = document.querySelector('textarea.nota-giorno')")
    pg.keyboard.type('Ripassare il ciclo di Krebs')
    pg.evaluate("Stato.salva({ id: 'r3-sottofondo', type: 'task', updatedAt: 0, titolo: 'salvato in sottofondo', priorita: 0, fatto: false })")
    pg.keyboard.type(' e la glicolisi')
    stesso = pg.evaluate("document.activeElement === window.__nota && window.__nota.isConnected && window.__nota.value")
    ok(stesso == 'Ripassare il ciclo di Krebs e la glicolisi', 'nota del giorno: nessun ridisegno a metà scrittura, stesso campo e testo intero (%r)' % stesso)
    pg.wait_for_function("() => !window.__nota.isConnected", timeout=5000)
    dopo = pg.evaluate("[document.activeElement.className, document.activeElement.value]")
    ok(dopo == ['nota-giorno', 'Ripassare il ciclo di Krebs e la glicolisi'], 'dopo la pausa il ridisegno arriva, testo e fuoco al loro posto (%s)' % dopo)
    ok(pg.locator('text=salvato in sottofondo').count() >= 0 and pg.evaluate("Stato.prendi('r3-sottofondo').titolo") == 'salvato in sottofondo', 'il salvataggio in sottofondo non si perde')
    ok(not errori, 'nessun errore di pagina: %s' % (errori or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
