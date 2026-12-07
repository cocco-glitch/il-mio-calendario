"""07/12 (riparazione mirata, fasi A e C — docs/scouting/2026-12-07-riparazione-quiz.md, progetto esecutivo).
A: le bocciate per sola FORMA (corretta lunga, contenuta, opzioni uguali, «ew», passi, 5 opzioni) vanno a UNA patch AI per giro,
   prima del revisore cieco, e non si riscrivono da capo: la patch cambia solo i campi autorizzati (DiagnosiQuiz.applicaPatch)
   e la domanda ripassa dai controlli locali. Doppioni, citazioni, testo, tipo e bocciature del revisore restano scarti.
C: il revisore delle correzioni riceve solo le pagine che contengono le citazioni (il revisore cieco vede ancora tutte le fonti)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

P1 = ('La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali e periferiche. '
      'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente, come fa la pompa sodio-potassio.')
P2 = 'Il potenziale d\'azione nasce quando la depolarizzazione supera la soglia e si aprono i canali del sodio voltaggio-dipendenti.'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    g = pg.evaluate("""async ([p1, p2]) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      const run = async (opz) => { const prompt = []; localStorage.removeItem('_mockCervello');
        const r = await CervelloQuiz.daPagine({ materia: 'Biologia', argomento: 'membrana', extra: '', nome: 'Libro', id: 'f1', n: 5, gia: [],
          pagine: [{ n: 1, testo: p1 }, { n: 2, testo: p2 }], chiama: mockCervello({ ...opz, budget: m => prompt.push(m) }) }, () => {});
        return { lezione: MemoriaIA.linee('quiz', 20).includes('corretta breve'), fasi: r.misure.map(m => m.fase), esito: r.misure.filter(m => m.fase === 'esito'), pronte: r.pronte.map(d => ({ q: d.q, o: d.o })), scartate: r.scartate,
          prompt: prompt.map(m => ({ sys: m[0].content, us: m[1].content })) }; };
      return { lunga: await run({ lunga: true }), vietata: await run({ lunga: true, vietata: true }), doppione: await run({ lunga: true, doppione: true }), sane: await run({}), inglese: await run({ inglese: true }) }; }""", [P1, P2])

    # A1 — la «corretta lunga» (quota) si ripara con una patch, senza una seconda scrittura
    a = g['lunga']; es = a['esito'][0]
    ok(a['fasi'].count('genera') == 1 and a['fasi'].count('ripara') == 1, 'una sola scrittura e una sola patch per giro (%s)' % a['fasi'])
    ok('ripara' in a['fasi'] and a['fasi'].index('ripara') < a['fasi'].index('revisiona'), 'la patch viene PRIMA del revisore cieco (%s)' % a['fasi'])
    ok(a['fasi'].count('revisiona') == 2, 'nessuna revisione in più: un revisore cieco + un revisore delle correzioni (%s)' % a['fasi'])
    ok(len(a['pronte']) == 5 and es['pronte'] == 5 and es['revisionate'] == 5, '5 pronte su 5 (prima 1): le 4 riparate passano dal revisore cieco (%s)' % es)
    ok(es.get('riparate') == 4 and es.get('riuscite') == 4, 'esito del giro: 4 mandate alla patch, 4 riuscite ai controlli (%s)' % es)
    ok(a['lezione'], 'la memoria impara la lezione anche dai difetti riparati («corretta breve»)')
    ok(all(d['o'][0].startswith('Giusta') and 'più lunga di poco' not in d['o'][0] for d in a['pronte'][1:]), 'la patch ha accorciato la corretta, che resta la prima')
    rp = [x for x in a['prompt'] if 'Correggi solo la forma' in x['sys']]
    ok(len(rp) == 1 and P1[:60] in rp[0]['us'] and P2[:60] not in rp[0]['us'], 'la patch riceve solo la pagina citata, non le fonti intere')
    # A2 — una patch che tocca un campo non autorizzato è rifiutata per intero: la domanda resta scartata
    v = g['vietata']; ev = v['esito'][0]
    ok(ev.get('riparate') == 4 and ev.get('riuscite') == 0 and len(v['pronte']) == 1, 'patch con campo «q» non autorizzato: rifiutata, 1 pronta come prima (%s)' % ev)
    ok(not any('cambiata dalla patch' in d['q'] for d in v['pronte']), 'nessuna domanda con il testo cambiato dalla patch')
    # A3 — i doppioni non vanno alla patch (si rigenerano)
    d = g['doppione']; ed = d['esito'][0]
    ok('ripara' not in d['fasi'] and not ed.get('riparate') and ed['motivi'].get('doppione', 0) >= 4, 'i doppioni non vanno alla patch (%s · %s)' % (d['fasi'], ed))
    # A4 — domande sane: nessuna patch, chiamate come prima
    s = g['sane']
    ok(s['fasi'] == ['genera', 'revisiona', 'revisiona', 'esito'] and len(s['pronte']) == 5, 'domande sane: nessuna chiamata di patch (%s)' % s['fasi'])
    # C — il revisore delle correzioni vede solo le pagine citate; il revisore cieco vede ancora tutte le fonti
    rc = [x for x in s['prompt'] if 'revisore delle correzioni' in x['sys']]
    cieco = [x for x in s['prompt'] if 'revisore severo' in x['sys']]
    ok(len(rc) == 1 and P1[:60] in rc[0]['us'] and P2[:60] not in rc[0]['us'], 'revisore delle correzioni: solo la pagina citata (p. 1), non la p. 2')
    ok(len(cieco) == 1 and P1[:60] in cieco[0]['us'] and P2[:60] in cieco[0]['us'], 'revisore cieco: tutte le fonti come prima')
    # 07/12 (misura con Cohere): il revisore delle correzioni può rispondere con le chiavi in inglese; il giudizio è lo stesso
    ok(len(g['inglese']['pronte']) == 5, 'revisore delle correzioni con chiavi inglesi («corrections», «issue»): 5 pronte su 5 (%s)' % g['inglese']['esito'])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
