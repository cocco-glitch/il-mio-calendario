"""U-124 (passo S): con Drive collegato un cambio di stato della sincronizzazione aggiorna solo l'indicatore in testata.
Prima ogni salvataggio ridisegnava tutta la schermata due volte (Stato.notifica + Drive «in attesa»), e altre due volte
a ogni sincronizzazione («in corso», «ok» o «offline»): campi sostituiti mentre si scrive, lavoro inutile.
Ora: stesso stato → nessun avviso (Drive.cambia); stato diverso → si aggiorna solo `.sync-ind` (testo, title, colore).
Si ridisegna tutto solo se cambia l'account, se l'indicatore compare o sparisce, o in Altro (che mostra lo stato di Drive)."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa

srv, BASE = servi()
err, fallimenti = [], 0
def ok(c, m):
    global fallimenti
    print(('  ok  ' if c else '  FAIL ') + m)
    if not c: fallimenti += 1

CONTA = """() => { window.__main = 0; new MutationObserver(l => { for (const m of l) for (const n of m.addedNodes) if (n.nodeName === 'MAIN') window.__main++; })
  .observe(document.body, { childList: true, subtree: true }); }"""
IND = "() => { const b = document.querySelector('.sync-ind'); return b ? [b.getAttribute('aria-label'), b.querySelector('.sync-pallino').className] : null; }"

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => vai('cal')"); pg.wait_for_selector('main[data-scheda^=cal]')
    # account collegato senza rete: la sincronizzazione si ferma su «offline», senza finestre di accesso
    ctx.set_offline(True)
    pg.evaluate("() => { Drive.stato.email = 'prova@esempio.it'; Drive.programma(); }")
    pg.wait_for_selector('.sync-ind')
    ok(pg.evaluate(IND)[1].endswith('sync-attesa'), 'collegato: l\'indicatore compare in testata (%s)' % pg.evaluate(IND))
    pg.evaluate(CONTA)
    # un salvataggio: Stato.notifica ridisegna una volta; il passaggio di Drive a «in attesa» no
    # Stato.salva si risolve dopo la scrittura, la notifica e Drive.programma; poi due frame per i ridisegni rimandati
    pg.evaluate("async () => { await Stato.salva({ id: 'u124-a', type: 'task', updatedAt: 0, titolo: 'Prova', fatto: false }); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }")
    n1 = pg.evaluate("() => window.__main")
    ok(n1 == 1, 'un salvataggio con Drive collegato: 1 ridisegno della schermata (%d, prima 2)' % n1)
    # la sincronizzazione (offline) cambia lo stato: solo l'indicatore
    pg.evaluate("() => { window.__main = 0; return Drive.sincronizza(); }")
    ind = pg.evaluate(IND)
    ok(ind and ind[0].startswith('Offline') and ind[1].endswith('sync-attesa'), 'offline: testo e colore dell\'indicatore aggiornati (%s)' % ind)
    n2 = pg.evaluate("() => window.__main")
    ok(n2 == 0, 'cambio di stato della sincronizzazione: 0 ridisegni della schermata (%d)' % n2)
    pg.evaluate("() => Drive.sincronizza()")
    ok(pg.evaluate("() => window.__main") == 0, 'stesso stato una seconda volta: nessun ridisegno')
    # in Altro lo stato di Drive è nella pagina: lì si ridisegna
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); pg.wait_for_selector('main[data-scheda=altro]')
    pg.evaluate("() => { window.__main = 0; Drive.programma(); }")
    ok(attesa(lambda: pg.wait_for_function("() => window.__main >= 1", timeout=5000)), 'in Altro un cambio di stato ridisegna la pagina (mostra lo stato di Drive)')
    ok(not err, 'nessun errore JS: %s' % err[:3])
srv.shutdown()
print('TUTTO OK' if not fallimenti else 'FALLITI: %d' % fallimenti)
sys.exit(1 if fallimenti else 0)
