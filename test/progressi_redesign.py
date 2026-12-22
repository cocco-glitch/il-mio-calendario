"""Redesign di Progressi ed Esami (unslop, 15/12), 360 px, senza studio registrato: le tessere dicono il dato a parole
(«0 giorni di fila»; dal 19/12 senza dati dei 7 giorni prima quella tessera non c'è) invece di «— studia oggi»; in Esami un solo pulsante primario
(la simulazione) e nessuna riga sopra il primo appello. Nessuna AI."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); ai = []
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.on('request', lambda r: ai.append(r.url) if any(h in r.url for h in ('groq.com', 'generativelanguage', 'requesty', 'cohere', 'anthropic')) else None)
    pg.goto(BASE + 'index.html?ruolo=owner'); pg.wait_for_selector('.tabbar')
    pg.evaluate("UI.studioVista = 'statistiche'; vai('studio')"); pg.wait_for_selector('.pr-riepilogo')
    # 16/12 notte: in CI il testo si leggeva prima del foglio di stile («0giorni di fila», numero ed etichetta senza a capo): si aspetta l'impaginazione
    pg.wait_for_function("() => [...document.querySelectorAll('.pr-riepilogo .og-tessera')].slice(0, 2).every(x => x.innerText.includes('\\n'))", timeout=10000)
    # 16/12: ancora intermittente in CI dopo l'attesa: si legge il testo dalla struttura (figli della tessera), non dall'impaginazione
    t = pg.evaluate("() => [...document.querySelectorAll('.pr-riepilogo .og-tessera')].map(x => (x.children.length ? [...x.children].map(c => c.textContent.trim()).filter(Boolean).join(' ') : x.textContent.trim()))")
    ok(t[0] == '0 giorni di fila', 'serie detta col numero (%r)' % t[0])
    # 19/12 (Studio a 3 viste): senza i 7 giorni prima la tessera del confronto non c'è più (prima «— nessun dato…»): niente numeri vuoti
    ok(len(t) == 2 and not any(x.startswith('—') for x in t), 'senza dati dei 7 giorni prima nessuna tessera col trattino (%r)' % t)
    ok(not any('studia oggi' in x for x in t), 'niente «studia oggi» come etichetta di un numero')
    # 19/12: Esami è la prima card di Progressi (Esami e simulazioni); i controlli si leggono dentro quella card
    # 22/12: un esame di prova a +20 giorni; dal 12/01/2027 nei dati veri non resta nessun appello futuro e la lista sarebbe vuota
    pg.evaluate("() => { const d = new Date(); d.setDate(d.getDate() + 20); Stato.salva({ id: 'esame-prova-progressi', type: 'esame', updatedAt: 1, nome: 'Esame di prova', data: ymd(d) }); }")
    pg.evaluate("vaiStudio('esami')"); pg.wait_for_selector('[data-sez=esami] .esame-nuovo')
    prim = pg.evaluate("[...document.querySelectorAll('main [data-sez=esami] .btn')].filter(b => b.checkVisibility() && !b.classList.contains('neutro') && !b.classList.contains('btn-testo')).map(b => b.textContent.trim())")
    ok(len(prim) == 1 and 'simulazione' in prim[0], 'un solo pulsante primario in Esami (%s)' % prim)
    pg.wait_for_selector('main section.esami-sim > .voce-lista')   # la lista degli appelli arriva dopo il pulsante: senza attesa, rosso intermittente nella suite completa
    bt = pg.evaluate("getComputedStyle(document.querySelector('main section.esami-sim > .voce-lista')).borderTopWidth")
    ok(bt == '0px', 'nessuna riga sopra il primo appello (%s)' % bt)
    ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'nessun overflow a 360 px')
    pg.click('.crea-btn'); pg.wait_for_selector('.foglio .gruppo > .voce-lista')
    bt = pg.evaluate("getComputedStyle(document.querySelector('.foglio .gruppo > .voce-lista')).borderTopWidth")
    ok(bt == '0px', 'foglio Crea: nessuna riga sopra «Quiz», la prima voce di un gruppo (%s)' % bt)
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK progressi_redesign' if not err else 'FALLITO: ' + '; '.join(err))
