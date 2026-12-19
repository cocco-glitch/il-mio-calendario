# Test v0.11: modalità simulazione d'esame. 18/12 (Fase 1, 145.3): solo in app; le simulazioni da file HTML su Drive sono tolte.
import os, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

QUIZ = r'''<!doctype html><html><head><meta charset="utf-8"></head><body><main id="app"><div class="stat"><span>Domanda <b>1</b> di 31</span></div></main><button id="fine">fine</button>
<script>document.getElementById('fine').onclick=function(){document.getElementById('app').innerHTML='<section class="card"><div class="score"><div class="big">24<small> / 31</small></div><div class="pct">77% di risposte corrette</div></div><div class="levels"><div class="lvrow"><span>Sbarramento</span><span class="bar"></span><span class="n">10/11</span></div><div class="lvrow"><span>Completamento</span><span class="bar"></span><span class="n">9/16</span></div><p class="weak"><b>Punto debole:</b> Completamento (7 errori su 16, 44%)</p></div></section>'};</script></body></html>'''

with sync_playwright() as p:
    ctx = classico(p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome'))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-22T09:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("!!Studio.pkPiano()")
    # Il giorno della Simulazione 3: la voce del piano apre la simulazione nell'app (19/12: dal Calendario › Agenda, non più da Oggi)
    pg.evaluate("vai('cal', 'agenda', oggi())"); pg.wait_for_selector('.agenda-giorno.oggi')
    try: pg.wait_for_function("[...document.querySelectorAll('.voce-lista')].some(v => v.textContent.includes('Simulazione 3') && v.textContent.includes('tocca per iniziare'))", timeout=8000)   # l'agenda si ridisegna all'arrivo del piano
    except Exception: pass
    voce = pg.locator('.agenda-giorno.oggi .voce-lista', has_text='Simulazione 3').filter(has_text='tocca per iniziare')
    vt = voce.first.text_content() if voce.count() else '(nessuna voce; pagina: ' + pg.text_content('.pagina')[:300] + ')'
    ok('tocca per iniziare' in vt, 'Calendario, oggi: «Simulazione 3 · tocca per iniziare»' + ('' if 'tocca per iniziare' in vt else ' → ' + vt))
    voce.first.click(); pg.wait_for_selector('.foglio >> text=Inizia la simulazione', timeout=8000)
    ok(pg.locator('.foglio input[aria-label="Minuti a disposizione"]').count() == 1, 'foglio della simulazione in app: minuti a scelta')
    ok(pg.locator('.misto-drive').count() == 0 and 'Drive' not in pg.inner_text('.foglio'), '18/12: nel foglio niente file Drive')
    ok(pg.evaluate("typeof apriSimulazioni === 'undefined' && typeof avviaSimulazione === 'undefined' && typeof Simulazioni.file === 'undefined'"), '18/12: codice delle simulazioni da Drive tolto')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    # storico: un record salvato (anche quelli vecchi da Drive) resta in Studio › Esami
    pg.evaluate("Stato.salva({ id: 'sim-1', type: 'simulazione', updatedAt: 0, data: '2026-11-22', ora: '09:00', fileId: 'f1', nome: 'Simulazione mista 1', pct: 77, giuste: 24, totale: 31, minuti: 40, limite: 50, debole: 'Completamento' })")
    pg.evaluate("UI.studioVista = 'esami'; UI.studioSub = null; vai('studio')"); pg.wait_for_selector('[data-sez=esami] .simulazioni')   # 19/12: card «Esami e simulazioni» in Progressi
    ok('77%' in pg.inner_text('.pagina') and '40/50 min' in pg.inner_text('.pagina'), 'storico in Studio → Esami')

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
