"""U-032: con una sola chiave AI diversa da Groq (era Cohere; Requesty e Cohere ritirati il 13/12, ora Gemini) «Crea» del quiz rifiutava («configura
un provider AI») e il foglio Quiz del piano apriva in silenzio «Le scrivo io», anche se la catena «genera» li usa tutti.
Ora conta qualunque chiave (IA.unaChiave): la generazione parte e chiama il fornitore. Senza chiavi il rifiuto resta.
Rete: Gemini finto (page.route; 12/12: prima xkiro, poi Cohere, ritirati), 0 rete esterna. Rosso prima: nessuna richiesta e l'avviso «configura»."""
import os, json
from playwright.sync_api import sync_playwright
from comune import servi, scegli_materia

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def prova(pg, chiavi):
    pg.evaluate("""(c) => { ['imc-ai-keys', 'imc-groq-chiave', 'imc-gemini-chiave'].forEach(k => localStorage.removeItem(k));
      if (c) localStorage.setItem('imc-ai-keys', JSON.stringify({ v: 2, chiavi: c }));
      if (c && c.gemini) localStorage.setItem('imc-gemini-chiave', c.gemini);   // per Groq e Gemini fa fede la chiave storica (IA.allinea), come la scrive l'app
      document.querySelectorAll('.foglio-sfondo, .avviso, .toast').forEach(x => x.remove()); CreaQuiz.nuovo({ argomento: 'Stechiometria' }); }""", chiavi)
    pg.wait_for_selector('.foglio textarea')
    pg.locator('.foglio textarea').first.fill('La stechiometria studia i rapporti quantitativi tra reagenti e prodotti. ' * 8)
    scegli_materia(pg, '.foglio', 'Chimica')   # U-035 M: la materia si sceglie (prima «Chimica» in silenzio)
    pg.locator('.foglio button', has_text='Crea').last.click()

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []; chiamate = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    def finto(route):
        chiamate.append(route.request.url)
        route.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'},
                      body=json.dumps({'data': [{'id': 'gemini-3.1-flash-lite'}]} if route.request.url.endswith('/models') else {'choices': [{'message': {'content': '[]'}}]}))
    pg.route('https://generativelanguage.googleapis.com/**', finto)
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof CreaQuiz !== 'undefined' && typeof IA !== 'undefined'")

    prova(pg, {'gemini': 'AIza' + 'x' * 35})
    pg.wait_for_function("() => /configura un provider|Generazione|lotto|domand/i.test(document.body.innerText)", timeout=10000)
    testo = pg.inner_text('body')
    ok('configura un provider' not in testo, 'solo Gemini: nessun rifiuto «configura un provider AI»')
    if not chiamate:   # la prima richiesta può partire dopo la scritta: si aspetta l'evento, non un tempo fisso
        try: pg.wait_for_event('request', lambda r: 'generativelanguage' in r.url, timeout=8000)
        except Exception: pass
    ok(len(chiamate) > 0, 'solo Gemini: la generazione chiama il fornitore (%d richieste)' % len(chiamate))

    n0 = len(chiamate); prova(pg, None)
    pg.wait_for_function("() => /configura un provider/i.test(document.body.innerText)", timeout=5000)
    ok(len(chiamate) == n0, 'senza chiavi: il rifiuto resta e nessuna richiesta')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-032: %d controlli falliti' % len(err) if err else 'TUTTO OK U-032')
raise SystemExit(1 if err else 0)
