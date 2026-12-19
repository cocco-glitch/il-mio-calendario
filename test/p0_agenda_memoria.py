"""P0-2 dell'audit di solidità (17/12/2026): l'Agenda non accumula ascolti di scorrimento né nodi a ogni ridisegno.
Prima (08-viste.ts, vistaAgenda): ogni ridisegno con l'Agenda aperta (salvataggio, sync) aggiungeva un listener `scroll`
su window che tratteneva la lista vecchia finché non si scorreva: misurato +490 nodi a ridisegno, 40.860 dopo 80.
Ora: un solo ascolto per volta (AbortController a livello di modulo). Misura con CDP: listener `scroll` su window e
nodi vivi dopo GC, prima e dopo 30 ridisegni, senza mai scorrere. Lo scorrimento carica ancora i giorni successivi."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def ascolti(cdp):
    w = cdp.send('Runtime.evaluate', {'expression': 'window'})['result']['objectId']
    return sum(1 for l in cdp.send('DOMDebugger.getEventListeners', {'objectId': w})['listeners'] if l['type'] == 'scroll')

def nodi(cdp):
    # 19/12: dopo un solo GC «Nodes» può valere 795 e poi 1207 con lo stesso DOM (nodi staccati liberati in ritardo):
    # si ripete il GC finché tre letture di fila sono uguali (al più 12 giri) e si prende quel valore.
    seq = []
    for _ in range(12):
        cdp.send('HeapProfiler.collectGarbage')
        seq.append(next(m['value'] for m in cdp.send('Performance.getMetrics')['metrics'] if m['name'] == 'Nodes'))
        if len(seq) >= 3 and seq[-1] == seq[-2] == seq[-3]:
            break
    return seq[-1]

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    # un evento al giorno per 120 giorni: la lista ha centinaia di nodi e la sentinella dei giorni successivi
    pg.evaluate("""() => { const g0 = oggi(); for (let i = 0; i < 120; i++) { const g = ymd(piuGiorni(g0, i));
      Stato.salva({ id: 'ev-p02-' + i, type: 'evento', updatedAt: 0, titolo: 'Lezione ' + i, inizio: g + 'T09:00', fine: g + 'T10:00' }, true); } }""")
    pg.evaluate("() => vai('cal', 'agenda')"); pg.wait_for_selector('.agenda-altro')
    cdp = ctx.new_cdp_session(pg); cdp.send('Performance.enable')
    # un ridisegno di assestamento: il primo con l'Agenda aperta carica una volta i giorni vicini (+~670 nodi, poi piatto)
    # 19/12 (instabile, +413 nodi al primo giro in CI): i giorni vicini arrivano a catena, un blocco per fotogramma
    # (IntersectionObserver → carica → controlla → requestAnimationFrame) finché la sentinella non è oltre 600 px sotto lo
    # schermo (vistaAgenda, 08-viste.ts). Due fotogrammi non bastavano: la misura di base cadeva a metà catena e i blocchi
    # arrivati dopo sembravano una perdita. Si aspetta la stessa condizione con cui l'Agenda smette di caricare.
    FERMA = "() => { const s = document.querySelector('.agenda-altro'); return !s || s.getBoundingClientRect().top >= innerHeight + 600; }"
    # e la pagina è ferma: stessa altezza e stesso numero di elementi per 10 fotogrammi di fila (misurato: con 14 giorni
    # già nel DOM l'altezza passava da 1547 a 3853 px mentre i giorni si riempivano, e la base cadeva a metà)
    QUIETA = """() => new Promise(r => { let k = 0, prec = ''; const f = () => {
      const s = document.documentElement.scrollHeight + ':' + document.getElementsByTagName('*').length;
      k = s === prec ? k + 1 : 0; prec = s; k >= 10 ? r(true) : requestAnimationFrame(f); }; f(); })"""
    pg.evaluate("() => disegna()"); pg.wait_for_function(FERMA, timeout=10000); pg.evaluate(QUIETA)
    a0, n0 = ascolti(cdp), nodi(cdp)
    for _ in range(30):
        pg.evaluate("() => disegna()")
    pg.wait_for_selector('.agenda-altro'); pg.wait_for_function(FERMA, timeout=10000); pg.evaluate(QUIETA)
    a1, n1 = ascolti(cdp), nodi(cdp)
    ok(a1 <= a0, 'ascolti di scorrimento su window dopo 30 ridisegni: %d (prima %d)' % (a1, a0))
    ok(n1 - n0 < 100, 'nodi vivi dopo GC: +%d in 30 ridisegni (prima del fix +20.131)' % (n1 - n0))
    # lo scorrimento carica ancora i giorni successivi
    prima = pg.locator('.agenda-giorno').count()
    pg.evaluate("() => document.querySelector('.agenda-altro').scrollIntoView()")
    pg.wait_for_function("n => document.querySelectorAll('.agenda-giorno').length > n", arg=prima, timeout=5000)
    ok(pg.locator('.agenda-giorno').count() > prima, 'scorrendo arrivano i giorni successivi (%d → %d)' % (prima, pg.locator('.agenda-giorno').count()))
    # uscendo dall'Agenda resta al massimo un ascolto, che si toglie al primo scorrimento
    pg.evaluate("() => vai('cal', 'mese')"); pg.wait_for_selector('.mese-griglia, .mese')
    ok(ascolti(cdp) <= a0 + 1, 'fuori dall\'Agenda al massimo un ascolto residuo (%d)' % ascolti(cdp))
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
