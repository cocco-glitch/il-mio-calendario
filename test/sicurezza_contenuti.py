"""Ondata 0, U-001/U-002 (spedizione 05/12).
U-001: in `htmlCarta` l'alt di un'immagine Markdown passava da md() (che ne faceva HTML, es. un link) e usciva dall'attributo:
`![foo [bar](x)](https://q/src/onerror=...)` eseguiva codice già nell'anteprima dell'import.
U-002: un quiz in sandbox poteva mandare a `Cattura` campi non previsti e di qualsiasi lunghezza, e chiedere spiegazioni AI a raffica."""
import functools, http.server, os, threading, json
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PAYLOAD = 'domanda ![foo [bar](x)](https://q/src/onerror=window.__xss=1//) fine'
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    esterne = []
    ctx.route('https://**/*', lambda r: ('accounts.google.com/gsi' in r.request.url or esterne.append(r.request.url), r.abort()))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: 'serviceWorker' in str(e) or err.append('pageerror: ' + str(e)))   # Playwright legge serviceWorker anche nei frame in sandbox
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    # --- U-001 ---
    html = pg.evaluate('(s) => htmlCarta(s)', PAYLOAD)
    pg.evaluate("(h) => { const d = document.createElement('div'); d.id = 'prova-xss'; d.innerHTML = h; document.body.appendChild(d); }", html)
    pg.wait_for_timeout(300)
    ok(pg.evaluate('window.__xss') is None, 'U-001: il payload di X2 non esegue codice (%s)' % html)
    attr = pg.evaluate("[...document.querySelectorAll('#prova-xss img')].map(i => i.getAttributeNames().join(','))")
    ok(attr == ['class,alt'], 'U-001: l’immagine ha solo class e alt, niente onerror né src inventati (%s)' % attr)
    ok(pg.evaluate("document.querySelector('#prova-xss img').alt") == 'foo [bar', 'U-001: l’alt resta testo (%r)' % pg.evaluate("document.querySelector('#prova-xss img').alt"))
    ok('](https://q/src/onerror=window.__xss=1//)' in pg.evaluate("document.querySelector('#prova-xss').textContent"), 'U-001: il resto del payload resta testo visibile')
    ok(pg.evaluate("document.querySelectorAll('#prova-xss a').length") == 0, 'U-001: nessun link nato dall’alt')
    # cose che devono continuare a funzionare
    h2 = pg.evaluate("htmlCarta('H_{2}O ![schema _{x}](https://esempio.it/a.png) e **forte**')")
    ok('H<sub>2</sub>O' in h2 and '<strong>forte</strong>' in h2 and 'src="https://esempio.it/a.png"' in h2 and 'alt="schema _{x}"' in h2,
       'U-001: formule, grassetto e immagine come prima; l’alt non riceve <sub> (%s)' % h2)
    h3 = pg.evaluate("htmlCarta('![a](drive:abc) e \\u00010\\u0002')")
    ok('data-drive="abc"' in h3 and h3.count('<img') == 1, 'U-001: immagine Drive e segnaposto finti nel testo ignorati (%s)' % h3)
    ok(pg.evaluate("htmlCarta('Formula {{CO_{2}}}', 'mostra')").count('CO<sub>2</sub>') == 1, 'completamento con pedice come prima')

    # --- U-002: risultati dal quiz in sandbox ---
    ostile = {'imc': 'quiz-risultato', 'pct': 50, 'giuste': 1, 'totale': 2, 'livelli': [['L1', 1, 2]], 'debole': 'x' * 900, 'errori': False,
              'sbagliate': [['q' * 900, 'g', 's'], 'non-una-riga', ['', 'vuota', '']] + [['d%d' % i, 'g', ''] for i in range(300)],
              'dettagli': [{'id': 'x', 'q': 'finta', 'giusta': 'a', 'ok': True}], 'tentativo': 'falso', 'verifica': True, 'extra': 1}
    srcdoc = '<script>parent.postMessage(%s, "*"); parent.postMessage({imc:"quiz-risultato", pct: 150}, "*");</script>' % json.dumps(ostile)
    r = pg.evaluate("""(srcdoc) => new Promise(res => {
      const ric = [];
      const fr = document.createElement('iframe'); fr.className = 'visore-frame'; fr.setAttribute('sandbox', 'allow-scripts'); fr.srcdoc = srcdoc;
      document.body.appendChild(fr);
      Cattura.osserva(fr, 'scheda-prova', 'Prova', d => ric.push(d));
      setTimeout(() => res(ric), 800);
    })""", srcdoc)
    ok(len(r) == 1, 'U-002: arriva un solo risultato; pct 150 rifiutato (%d)' % len(r))
    d = r[0] if r else {}
    ok(sorted(d.keys()) == sorted(['imc', 'pct', 'giuste', 'totale', 'errori', 'debole', 'livelli', 'sbagliate']),
       'U-002: solo i campi della SPIA, niente dettagli/tentativo/verifica (%s)' % sorted(d.keys()))
    ok(len(d.get('debole', '')) == 200 and len(d['sbagliate'][0][0]) == 400, 'U-002: stringhe accorciate (200/400)')
    ok(len(d['sbagliate']) == 198 and all(isinstance(x, list) and x[0] for x in d['sbagliate']),
       'U-002: prime 200 righe, poi scartate le 2 non valide o vuote (%d)' % len(d['sbagliate']))

    # --- U-002: spiegazioni AI a raffica ---
    srcdoc2 = ('<script>var n=0;addEventListener("message",function(e){if(e.data&&e.data.imc==="spiega-risposta")parent.postMessage({imc:"eco",r:e.data},"*")});'
               'var d={q:"Domanda?",opts:["a","b"],corretta:"a",scelta:"b",cit:"",passi:"",titolo:"t"};'
               'for(var i=0;i<5;i++)parent.postMessage({imc:"spiega-chiedi",k:i,l:"breve",forza:true,d:d},"*");'
               'parent.postMessage({imc:"spiega-chiedi",k:9,l:"breve",d:{q:{toString:1},corretta:"a"}},"*");</script>')
    eco = pg.evaluate("""(srcdoc) => new Promise(res => {
      const r = []; addEventListener('message', e => { if (e.data && e.data.imc === 'eco') r.push(e.data.r); });
      const fr = document.createElement('iframe'); fr.className = 'visore-frame'; fr.setAttribute('sandbox', 'allow-scripts'); fr.srcdoc = srcdoc;
      document.body.appendChild(fr); setTimeout(() => res(r), 1500);
    })""", srcdoc2)
    errori = [x.get('errore', '') for x in eco]
    ok(len(eco) == 6, 'U-002: ogni richiesta riceve una risposta (%d)' % len(eco))
    ok(sum('Un attimo' in e for e in errori) == 4, 'U-002: 4 richieste su 5 fermate dal limite di una ogni 2 s (%s)' % errori)
    ok(any('Non riesco a leggere' in e for e in errori), 'U-002: domanda non di testo rifiutata')
    ok(not esterne, 'nessuna richiesta verso l’esterno (%s)' % esterne[:3])
    b.close()
srv.shutdown()
print('TUTTO OK sicurezza_contenuti: alt delle immagini, risultati e spiegazioni dal quiz in sandbox' if not err else 'FALLITO: ' + '; '.join(err))
