# Test v0.62 «Dossier studente»: ospite con statistiche finte di Biologia.
# 03/12: tolto il foglio «Prompt quiz per Gemini»; il dossier resta nel Centro di creazione (StrumentiQuiz.regoleDossier).
# Regole con sotto-step debole e idea sbagliata; l'email in un distrattore è segnalata dal controllo privacy.
import os, json, http.server, threading, functools
from playwright.sync_api import sync_playwright
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.ThreadingHTTPServer.request_queue_size = 128
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=RADICE))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

OGGI = '2026-11-20'
STAT = [{'id': 'sq-tdos-%d' % i, 'type': 'statq', 'updatedAt': 0, 'sk': 'B-2.2.1-1', 'n': 1, 'ok': 1 if i < 3 else 0, 'ultima': OGGI, 'esito': i < 3}
        for i in range(10)]
STAT[5]['scelte'] = {'La glicolisi avviene nel mitocondrio': 3}
STAT[6]['scelte'] = {'Scrivi a mario.rossi@example.com': 2}

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time=OGGI + 'T09:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("(() => { localStorage.removeItem('imc-dossier-escluse'); if (!Stato.tutti('materia').some(m => m.codice === 'B')) Stato.salva({ id: 'mat-B', type: 'materia', updatedAt: 0, codice: 'B', nome: 'Biologia' }); })()")
    pg.evaluate('(xs => xs.forEach(r => Stato.salva(r)))(%s)' % json.dumps(STAT, ensure_ascii=False))

    R = lambda: pg.evaluate("() => new Promise(ok => conStrumentiQuiz(() => ok(StrumentiQuiz.regoleDossier('Biologia', 'B', '2.2', []))))")
    r = R(); t = ' | '.join(r['regole'])
    ok('Sotto-step 2.2.1: aggiungi' in t, 'regola sul sotto-step debole')
    ok('La glicolisi avviene nel mitocondrio' in t, 'idea sbagliata ricorrente citata')
    ok(any('email' in x for x in r['problemi']), 'controllo privacy segnala la email nel distrattore: %s' % r['problemi'])
    ok(pg.evaluate('typeof StrumentiQuiz.prompt') == 'undefined', 'il vecchio foglio del prompt non esiste piu')

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
