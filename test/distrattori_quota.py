"""05/12 (simulazione studente, intervento 5): «corretta più lunga» come nel validatore del progetto.
Con 5 opzioni la corretta è la più lunga nel 20% dei casi per puro caso: si scarta la singola domanda solo se è MARCATAMENTE
più lunga (≥ 1,65 volte e ≥ 22 caratteri oltre la mediana dei distrattori); di poco più lunga passa, ma al massimo in una domanda
su quattro dell'insieme (quota 25%). Prima si scartava anche con 1 carattere in più (77 dei 123 scarti locali nella simulazione)."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
srv.RequestHandlerClass.log_message = lambda *a: None
threading.Thread(target=srv.serve_forever, daemon=True).start()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TESTO = ('La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali e periferiche. '
         'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente, come fa la pompa sodio-potassio. '
         'La diffusione facilitata usa proteine canale o carrier senza consumo diretto di energia.')
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    r = pg.evaluate("""() => { const C = CreaQuiz.interni, base = 'Sbagliata con lunghezza media';
      return { no: C.correttaLunga(['Breve', base, base + ' x', base + ' y', base + ' z']), poco: C.correttaLunga([base + ' e tre', base, base + ' x', base + ' y', base + ' z']),
        marcata: C.correttaLunga(['Una risposta corretta molto più lunga e dettagliata di tutte', 'Uno', 'Due', 'Tre', 'Quattro']), costanti: C.LUNGA }; }""")
    ok(r['no'] == 0 and r['poco'] == 1 and r['marcata'] == 2, 'correttaLunga: 0 non è la più lunga, 1 di poco, 2 marcatamente (%s)' % r)
    ok(r['costanti'] == {'rapporto': 1.65, 'differenza': 22, 'quota': 0.25}, 'stesse soglie del validatore (biasRapporto, biasDifferenza, lungaMax) %s' % r['costanti'])
    v = pg.evaluate("""() => { const base = { t: 'mcq', lv: 'Applicativo', q: 'Quale processo sposta ioni contro gradiente usando ATP?', e: ['Cosa chiede: a', 'Il concetto: b', 'In sintesi: c'], ew: ['a', 'b', 'c', 'd'],
        cit: [{ t: 'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente', f: 'p. 1' }] }, F = arguments[0];
      const poco = { ...base, o: ['Il trasporto attivo primario', 'La diffusione semplice', 'La diffusione facilitata', 'L\\'osmosi attraverso acquaporine', 'La pinocitosi'] };
      const marcata = { ...base, o: ['Il trasporto attivo primario, che consuma ATP direttamente per ogni ione spostato', 'Diffusione', 'Osmosi', 'Pinocitosi', 'Filtrazione'] };
      return [poco, marcata].map(d => CreaQuiz.controlla(JSON.parse(JSON.stringify(d)), F, []).join(' | ')); }""".replace('arguments[0]', repr(TESTO)))
    ok(v[0] == '', 'controlla: corretta di poco più lunga passa («%s»)' % v[0])
    ok('la corretta è la più lunga' in v[1] and 'marcatamente' in v[1], 'controlla: corretta marcatamente più lunga scartata («%s»)' % v[1])
    g = pg.evaluate("""async (t) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      const run = (lunga) => CervelloQuiz.daPagine({ materia: 'Biologia', argomento: 'membrana', extra: '', nome: 'Libro', id: 'f1', n: 5, gia: [], pagine: [{ n: 1, testo: t }],
        chiama: mockCervello({ lunga }) }, () => {});
      const a = await run(true), b = await run(false);
      return { pronteL: a.pronte.length, scarti: a.difetti.map(d => d[1]), pronteN: b.pronte.length }; }""", TESTO)
    ok(g['pronteN'] == 5, 'lotto normale (corretta la più corta): 5/5 pronte (%s)' % g['pronteN'])
    ok(g['pronteL'] == 1 and len(g['scarti']) == 4 and all('in troppe domande' in s for s in g['scarti']),
       'lotto con la corretta sempre di poco più lunga: 1 su 5 passa (20%% ≤ quota 25%%), 4 scartate per la quota (%s pronte · %s)' % (g['pronteL'], g['scarti'][:1]))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
