"""07/12 (riparazione mirata, fase 0 «prima la misura»): MisuraQuiz registra per ogni chiamata AI anche la risposta (`uscita`),
i token veri del fornitore se dichiarati (`tokIn`/`tokOut`) e la durata; per ogni giro una voce `esito` con candidate, pronte e
bocciate per classe di motivo. Nella coda dei piani le misure finiscono nel checkpoint del lotto e nel quiz dell'unità.
Serve a calcolare «token per domanda pronta» prima e dopo la riparazione (docs/scouting/2026-12-07-riparazione-quiz.md)."""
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

TESTO = ('La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali e periferiche. '
         'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente, come fa la pompa sodio-potassio. '
         'La diffusione facilitata usa proteine canale o carrier senza consumo diretto di energia.')
# il mock risponde come i modelli veri; qui aggiunge i token dichiarati dal fornitore (usage), 100 in + 20 out per chiamata
CON_USO = "window.mockConUso = (opz) => { const m = mockCervello(opz); return async (...a) => ({ ...(await m(...a)), uso: { in: 100, out: 20 } }); };"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.add_init_script(MOCK_CERVELLO + CON_USO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    g = pg.evaluate("""async (t) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      const uso = window.mockConUso, run = (opz) => CervelloQuiz.daPagine({ materia: 'Biologia', argomento: 'membrana', extra: '', nome: 'Libro', id: 'f1', n: 5, gia: [],
        pagine: [{ n: 1, testo: t }], chiama: uso(opz) }, () => {});
      const a = await run({ lunga: true }), c = await run({ sbaglia: i => i === 0 });
      return { a: a.misure, c: c.misure, pronteA: a.pronte.length, pronteC: c.pronte.length }; }""", TESTO)
    chiamate = [m for m in g['a'] if m['fase'] != 'esito']
    # 09/12 (⭐ scarto minimo): la domanda con la corretta più lunga va prima alla riparazione (il mock non la corregge), misurata a parte
    ok([m['fase'] for m in chiamate] == ['genera', 'ripara', 'revisiona', 'revisiona'] and (chiamate[1].get('candidate') or 0) >= 1 and chiamate[1].get('pronte') == 0, 'una misura per chiamata: scrittura, riparazione (le multiple con la corretta più lunga, 0 riparate), revisore cieco, revisore delle correzioni (%s)' % [(m['fase'], m.get('candidate'), m.get('pronte')) for m in chiamate])
    ok(all(m['caratteri'] > 0 and m['uscita'] > 0 and m['ms'] >= 0 for m in chiamate), 'ogni chiamata ha prompt, risposta e durata (%s)' % [(m['caratteri'], m['uscita']) for m in chiamate])
    ok(all(m.get('tokIn') == 100 and m.get('tokOut') == 20 for m in chiamate), 'token veri del fornitore registrati quando dichiarati')
    esito = [m for m in g['a'] if m['fase'] == 'esito']
    ok(len(esito) == 1 and esito[0]['candidate'] == 5 and esito[0]['revisionate'] == 1 and esito[0]['pronte'] == g['pronteA'] == 1 and esito[0]['motivi'] == {'lunga': 4} and 'riparate' not in esito[0],
       'esito del giro: 5 candidate, 1 pronta, 4 bocciate «lunga» (quota della corretta più lunga) (%s)' % esito)
    esC = [m for m in g['c'] if m['fase'] == 'esito'][0]
    ok(esC['candidate'] == 5 and esC['revisionate'] == 5 and esC['pronte'] == g['pronteC'] == 4 and esC['motivi'] == {'rev-altra': 1},
       'il revisore che sceglie un\'altra opzione conta come «rev-altra» (%s)' % esC)
    # coda dei piani: le misure del lotto nel checkpoint e, all'innesto dell'unità, nel quiz (qcreato.misure)
    q = pg.evaluate("""async (t) => { await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale(), chiama = window.mockConUso({});
      const l0 = await CodaQuizRunner.creaDaTesto(acc, t, { quantita: 2, materia: 'Biologia', argomento: 'membrana', step: '3.1', maxPerBatch: 2 });
      for (let i = 0; i < 6; i++) { const e = await CodaQuizRunner.avanza(acc, undefined, { chiama }); if (e.esito === 'completato' || e.esito === 'vuoto') break; }
      const l = (await CodaQuiz.lista(acc)).find(x => x.id === l0.id), cps = l.checkpoint || [];
      const finto = { ...l, stato: 'completato', specifica: { ...l.specifica, pianoId: 'p-misura', microstep: 'u1' } };
      finto.innestoId = 'qc-coda-' + l.id.replace(/[^a-z0-9-]/gi, '').slice(-24);
      await CodaQuizQualita.innestaUnita(finto); const r = Stato.prendi(finto.innestoId);
      return { stato: l.stato, cps: cps.map(c => (c.misure || []).map(m => m.fase)), quiz: (r && r.misure || []).length, attese: cps.reduce((n, c) => n + (c.misure || []).length, 0) }; }""", TESTO)
    ok(q['stato'] == 'completato' and q['cps'] and all('genera' in f and 'esito' in f for f in q['cps']), 'coda: ogni lotto salva le sue misure nel checkpoint (%s · %s)' % (q['stato'], q['cps']))
    ok(q['quiz'] == q['attese'] > 0, 'innesto dell\'unità: il quiz porta tutte le misure dei lotti (%s di %s)' % (q['quiz'], q['attese']))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
