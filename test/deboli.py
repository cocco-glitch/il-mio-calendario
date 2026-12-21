# Test v0.12: punti deboli per tipo di domanda (Studio → Progressi). 19/12 (Fase 1 punto 7): «Sotto-step più deboli» tolta,
# il ricordo sta in «ricordo oggi» di ogni materia e nei chip degli argomenti (test/ricordo_materia.py).
import os, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, apri_pieghe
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
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T20:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (Studio.pkStep().length >= 3)")
    pg.evaluate("UI.studioVista = 'statistiche'; vai('studio')"); pg.wait_for_selector('text=Punti deboli per tipo di domanda')
    apri_pieghe(pg)   # 19/12: Progressi piega gli approfondimenti
    ok('Si riempie da sola' in pg.inner_text('.pagina'), 'senza dati: spiegazione')
    pg.evaluate("""(() => {
      const P = k => Studio.schedeDi(Studio.trovaSotto(k).sub).filter(x => x.tipo === 'P').map(x => x.id);
      const c = P('C2.1'), b = P('B2.1');
      Studio.segna(c[0], { fatta: true, data: '2026-11-12', punteggio: 75, deboli: [['Sbarramento', 3, 3], ['Trabocchetto', 1, 3], ['Completamento', 4, 6]] });
      Studio.segna(c[1], { fatta: true, data: '2026-11-12', punteggio: 60, deboli: [['Trabocchetto', 1, 2], ['Completamento', 5, 6]] });
      Studio.segna(b[0], { fatta: true, data: '2026-11-12', punteggio: 90, deboli: [['Applicativo', 9, 10]] });
      Studio.segna('F-2.1.1-1', { fatta: true, data: '2026-11-12', punteggio: 95 });
      Stato.salva({ id: 'sim-1', type: 'simulazione', updatedAt: 0, data: '2026-11-12', ora: '09:00', fileId: 'f', nome: 'Sim', pct: 70, minuti: 45, limite: 50, deboli: [['Completamento', 9, 16], ['Sbarramento', 12, 15]] });
    })()"""); pg.wait_for_timeout(300)
    d = pg.evaluate("async () => { await caricaChunk('progressi.js', () => typeof puntiDeboli !== 'undefined'); return puntiDeboli(); }")   # 09/12: chunk progressi.js
    ok(d['quiz'] == 4, 'quiz contati: %d' % d['quiz'])
    chi = next(g for g in d['gruppi'] if g['chiave'] == 'C')
    ok([r['tipo'] for r in chi['righe']] == ['Trabocchetto', 'Completamento', 'Sbarramento'] and chi['righe'][0]['ok'] == 2 and chi['righe'][0]['tot'] == 5, 'Chimica: trabocchetto 2/5 per primo')
    ok(d['gruppi'][-1]['nome'] == 'Simulazioni', 'simulazioni in fondo')
    apri_pieghe(pg)   # 19/12: Progressi piega gli approfondimenti
    t = pg.inner_text('body'); pg.screenshot(path='test/deboli.png', full_page=True)
    ok('più debole' in t and '40%' in t, 'interfaccia: tipo più debole (Trabocchetto 40%)')
    ok('sotto-step più deboli' not in t.lower(), '19/12: niente card «Sotto-step più deboli» (doppione di «ricordo oggi» e dei chip)')
    chi_card = pg.locator('main section.card', has=pg.locator('h2.card-titolo', has_text='Chimica')).first
    ok('ricordo oggi' in chi_card.inner_text(), '19/12: la card di Chimica dice «ricordo oggi» (21/12: era «ricordi»)')

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
