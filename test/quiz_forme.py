"""Forme dei campi dei modelli gratuiti (09/12/2026, dal collaudo della coda con AI vera, seme 2: 54% delle candidate scartate per «passi»).
Le forme vere registrate da test/corpus/coda_vera.py (campo `forma`):
- Gemini flash-lite: la correzione «e» è UNA stringa con i passaggi separati da a capo; anche «ew» a volte una stringa sola con 4 righe.
- gpt-oss-20b: «e» = [{"Cosa chiede": …, "Il concetto": …, "Passaggio 1": …}] o una lista di oggetti da una chiave;
  opzioni [{"o": "…"}], «ew» [{"o2": "…"}].
Prima: tutte scartate («correzione passo-passo troppo corta», «servono 5 opzioni», «servono 4 perché»), anche se il contenuto c'era.
- A: un lotto con queste forme dà domande pronte (forme riportate a liste di testi), nessun lotto rimandato.
- B: nelle pronte opzioni, passaggi e «perché» sono testi; i passaggi sono ≥ 3 e iniziano con «Cosa chiede».
- C: una forma davvero incompleta (1 sola opzione, 1 solo passaggio senza a capo) resta scartata: la normalizzazione non inventa.
- D: nessun errore JS."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# avvolge il mock: in scrittura riscrive i campi nelle forme dei modelli veri (modo: 'forme' = recuperabili, 'rotte' = incomplete)
FORME = r"""
window.mockForme = modo => { const base = mockCervello({ prov: 'mock' });
  return async (m, o) => { const r = await base(m, o);
    if (r.j && Array.isArray(r.j.domande)) r.j.domande.forEach((d, i) => { if (d.t === 'fill' || !Array.isArray(d.o)) return;
      if (modo === 'rotte') { d.o = [d.o[0]]; d.e = ['Cosa chiede: solo questo']; return; }
      if (i % 2 === 0) { d.e = d.e.join('\n'); d.ew = [d.ew.join('\n')]; }   // Gemini: una stringa con gli a capo
      else { d.e = [Object.fromEntries(d.e.map(x => x.split(': ')))]; d.o = d.o.map(x => ({ o: x })); d.ew = d.ew.map((x, k) => ({ ['o' + (k + 2)]: x })); }   // gpt-oss-20b
    });
    return r; }; };
0
"""

GIRO = """async ([modo, n]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, 'Il test del chi quadrato confronta frequenze osservate e attese: con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99. Le frequenze attese devono essere almeno 5 in ogni cella.', { quantita: n, materia: 'Statistica', maxPerBatch: n }, 'forme-' + modo);
  const chiama = mockForme(modo), esiti = []; let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'forme', { chiama, soloLavori: [l.id] }); esiti.push(r.esito + (r.errore ? ':' + r.errore : '')); } while (r.esito === 'checkpoint' && ++k < 4);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id), ds = x.risultati || [];
  return { esiti, stato: x.stato, pronte: ds.length, tipi: ds.map(d => [...new Set([...(d.opzioni || []), ...(d.passaggi || d.passi || []), ...(d.perche || d.ew || [])].map(v => typeof v))]),
    primo: ds.map(d => JSON.stringify(d).slice(0, 0) + ((d.passaggi || d.passi || [])[0] || String(d.spiegazione || '').slice(0, 40))), n: ds.map(d => (d.passaggi || d.passi || []).length),
    misure: (x.checkpoint || []).flatMap(c => (c.misure || []).filter(m => m.fase === 'esito').map(m => m.motivi)), errore: x.ultimoErrore || '' }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    # 12/12: F (perché dei distrattori su richiesta) è accesa per difetto; questo test controlla il braccio A, che resta con imc-quiz-perche = 'sempre'
    ctx.add_init_script("localStorage.setItem('imc-quiz-perche', 'sempre')")
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(FORME)
    a = pg.evaluate(GIRO, ['forme', 2])
    ok(not any(e.startswith('rimandato') for e in a['esiti']), 'A: nessun lotto rimandato (%s)' % a['esiti'])
    ok(a['stato'] == 'completato' and a['pronte'] == 2, 'A: le forme di Gemini e gpt-oss danno 2/2 pronte (%s, %d, %s, motivi %s)' % (a['stato'], a['pronte'], a['errore'][:80], a['misure']))
    ok(a['tipi'] and all(t == ['string'] for t in a['tipi']), 'B: opzioni, passaggi e «perché» sono testi (%s)' % a['tipi'])
    pg.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof FiltroQuiz !== 'undefined'); }")   # 09/12: il filtro sta in quiz-cervello.js
    c = pg.evaluate("""() => { const d = { t: 'mcq', q: 'Quale valore critico per 2 gradi di libertà?', o: [{ o: '5,99' }, { o: '3,84' }, { o: '7,81' }, { o: '9,49' }, { o: '1,00' }],
        e: [{ 'Cosa chiede': 'il valore critico', 'Il concetto': 'tabella', 'Passaggio 1': 'gl = 2', 'In sintesi': '5,99' }], ew: [{ o2: 'gl 1' }, { o3: 'gl 3' }, { o4: 'gl 4' }, { o5: 'a caso' }],
        cit: [{ t: 'con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99' }] };
      const g = { t: 'mcq', q: 'Quale valore critico per 2 gradi di libertà, alfa 0,05?', o: ['5,99', '3,84', '7,81', '9,49', '1,00'], e: 'Cosa chiede: il valore\\nIl concetto: tabella\\nPassaggio 1: gl = 2\\nIn sintesi: 5,99',
        ew: 'gl 1\\ngl 3\\ngl 4\\na caso', cit: [{ t: 'con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99' }] };
      const f = 'Il test: con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99.';
      const p1 = FiltroQuiz.controlla(d, f, []), p2 = FiltroQuiz.controlla(g, f, []);
      return { p1, p2, e1: d.e, o1: d.o, ew1: d.ew, e2: g.e, ew2: g.ew }; }""")
    ok(c['p1'] == [] and c['o1'] == ['5,99', '3,84', '7,81', '9,49', '1,00'] and len(c['e1']) == 4 and c['e1'][0].startswith('Cosa chiede') and c['ew1'] == ['gl 1', 'gl 3', 'gl 4', 'a caso'],
       'B: controlla riporta oggetti a testi (%s, %s, %s, %s)' % (c['p1'], c['o1'], c['e1'], c['ew1']))
    ok(c['p2'] == [] and len(c['e2']) == 4 and c['ew2'] == ['gl 1', 'gl 3', 'gl 4', 'a caso'], 'B: controlla divide le stringhe con gli a capo (%s, %s, %s)' % (c['p2'], c['e2'], c['ew2']))
    r = pg.evaluate(GIRO, ['rotte', 2])
    ok(r['pronte'] == 0, 'C: una forma incompleta resta scartata (%d pronte, %s)' % (r['pronte'], r['misure'][:1]))
    ok(not pagina_err, 'D: nessun errore JS (%s)' % pagina_err[:2])
    b.close()

print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
