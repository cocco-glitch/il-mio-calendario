"""Citazioni per numero di frase (09/12/2026, caso peggiore del collaudo: 25 scarti su 53 per «citazione non trovata»; Cohere senza citazioni
o con citazioni tradotte). Le frasi delle fonti hanno un numero ⟨n⟩ nel prompt di scrittura; il modello risponde {"s": n} e l'app incolla la frase.
Universale: vale per fonti in qualsiasi lingua e materia (qui una fonte in inglese e domande in italiano).
- A: il prompt di scrittura numera le frasi delle FONTI (⟨1⟩ …) e chiede {"s":…}; lo schema JSON vuole "s" intero; il formato JSON finale non chiede più {"t","f"}.
- F: l'intestazione «[[file, p. n]]» resta intera e senza numero (il punto di «p.» non la spezza) e la citazione incollata porta file e pagina.
- B: risposta con {"s": n} → la domanda è pronta e la citazione è la frase ESATTA della fonte (in inglese), senza ⟨n⟩.
- C: risposta con un numero che non esiste ({"s": 999}) → «citazione non trovata», nessuna pronta.
- D: un modello che scrive ancora il testo con il numero davanti («⟨2⟩ The expected…») → il numero si toglie e la citazione vale.
- E: nessun errore JS. Servizi simulati: mock del cervello (test/mock_cervello.py), qui riscritte solo le citazioni della scrittura."""
import os, re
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

TESTO = ('The chi-square test compares observed and expected frequencies in each category. '
         'The expected frequency in each cell must be at least five for the test to be valid. '
         'With two degrees of freedom and alpha equal to 0.05 the critical value is 5.99.')
NUM = r"""
window.mockNum = modo => { const base = mockCervello({ prov: 'mock' }); window._gen = ''; window._sch = null;
  return async (m, o) => { const r = await base(m, o);
    if (m[0].content.includes('Sei un docente esperto') && r.j && Array.isArray(r.j.domande)) { window._gen = m.map(x => x.content).join('\n'); window._sch = o && o.schema;
      const riga = window._gen.split('\n').find(l => /^⟨\d+⟩ The expected frequency/.test(l)) || '', n = +((riga.match(/^⟨(\d+)⟩/) || [])[1] || 0);
      r.j.domande.forEach(d => { d.cit = modo === 'numero' ? [{ s: n }] : modo === 'inesistente' ? [{ s: 999 }] : [{ t: riga, f: 'x' }]; }); }
    return r; }; };
0
"""
GIRO = """async ([modo, testo]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 1, materia: 'Statistica', maxPerBatch: 1 }, 'num-' + modo);
  const chiama = mockNum(modo); let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'num', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 1);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { cf: (x.risultati || []).map(d => (d.citazioni || d.cit || []).map(c => c.f || '')), pronte: (x.risultati || []).length, cit: (x.risultati || []).map(d => (d.citazioni || d.cit || []).map(c => c.t || c.testo || c)),
           sospese: (x.revisioni || x.sospese || []).map(s => (s.motivi || [s.motivo]).join(' · ')), stato: JSON.stringify(x).slice(0, 3000), gen: window._gen, sch: window._sch }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(NUM)
    nu = pg.evaluate(GIRO, ['numero', TESTO])
    g = nu['gen']; it = (((nu['sch'] or {}).get('properties', {}).get('domande', {}).get('items', {}).get('properties', {})).get('cit', {}).get('items', {}))
    ok('⟨1⟩ ' in g and '{"t","f"}' not in g and '{"s":12}' in g and it.get('required') == ['s'] and it.get('properties', {}).get('s', {}).get('type') == 'integer',
       'A: frasi numerate nel prompt, risposta {"s":…} e schema con "s" intero (%s… · %s)' % (g[g.find('FONTI:'):g.find('FONTI:') + 60].replace('\n', ' '), it))
    esatta = 'The expected frequency in each cell must be at least five for the test to be valid.'
    ok(re.search(r'(?m)^\[\[[^\]\n]*p\. ?\d+\]\]$', nu['gen'] or '') and not re.search(r'⟨\d+⟩ \[\[', nu['gen'] or '') and nu['cf'] and 'p.' in nu['cf'][0][0],
       'F: intestazione [[…, p. n]] intera e senza numero; la citazione porta file e pagina (%s)' % (nu['cf'],))
    ok(nu['pronte'] == 1 and nu['cit'] and nu['cit'][0] == [esatta], 'B: {"s": n} → pronta con la frase esatta della fonte (%d, %s, %s)' % (nu['pronte'], nu['cit'], nu['sospese']))
    ie = pg.evaluate(GIRO, ['inesistente', TESTO])
    ok(ie['pronte'] == 0 and '"citazione":' in ie['stato'] and '"esercizio"' not in ie['stato'], 'C: {"s": 999} → citazione non trovata (%d, %s)' % (ie['pronte'], ie['sospese']))
    te = pg.evaluate(GIRO, ['testo', TESTO])
    ok(te['pronte'] == 1 and te['cit'] and te['cit'][0] == [esatta], 'D: testo con «⟨n⟩» davanti → numero tolto, citazione valida (%d, %s, %s)' % (te['pronte'], te['cit'], te['sospese']))
    ok(not pagina_err, 'E: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
