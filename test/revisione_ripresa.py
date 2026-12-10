"""Revisione ripresa senza riscrivere il lotto (10/12/2026, collaudo notturno con AI vera: fisica-it v6, 22 chiamate di scrittura
per 24 pronte contro 12 per 36 nel v5, 5.777 token per pronta contro 1.465). Nella coda dei piani un revisore senza quota (429,
sovraccarico, risposta malformata) rimandava il lotto e le domande già scritte si buttavano: al tentativo dopo si riscrivevano da capo.
Ora le candidate non revisionate restano da parte (stesse pagine) e il tentativo dopo fa solo la revisione.
Regola di forma della coda, vale per qualsiasi fonte: qui statistica in inglese e biologia in italiano.
- A: revisore che fallisce una volta (errore transitorio) → il lotto torna in coda; al tentativo dopo NON si riscrive (1 sola chiamata
     di scrittura) e le domande diventano pronte.
- B: le candidate si contano una volta sola nelle misure (niente doppio conteggio nello scarto).
- C: se al tentativo dopo cambiano le pagine del lotto, le candidate tenute da parte non valgono: si riscrive (nessuna citazione fuori pagina).
- D: nessun errore JS. Servizi simulati: AI (mock del cervello, test/mock_cervello.py), con il revisore che lancia un errore transitorio."""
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

FONTI = {
    'en': ('Statistica', 'The chi-square test compares observed and expected frequencies in each category of a table. '
           'The expected frequency in each cell must be at least five for the test to be valid. '
           'With two degrees of freedom and alpha equal to 0.05 the critical value is 5.99.'),
    'it': ('Biologia', 'Le acquaporine sono proteine di membrana che formano canali selettivi per il passaggio dell’acqua. '
           'Il trasporto attivo primario usa direttamente l’energia dell’ATP per spostare i soluti contro gradiente. '
           'La pompa sodio-potassio porta fuori tre ioni sodio e dentro due ioni potassio per ogni ATP idrolizzato.'),
}
FALLISCE = r"""
window.mockRipresa = (cadute) => { const base = mockCervello({ prov: 'mock' }); window._gen = 0; window._rev = 0;
  return async (m, o) => {
    if (m[0].content.includes('Sei un docente esperto')) window._gen++;
    if (m[0].content.includes('revisore') && !m[0].content.includes('revisore delle correzioni')) {
      window._rev++;
      if (window._rev <= cadute) { const e = new Error('Limite gratuito raggiunto su tutti i modelli: riprova tra qualche minuto.'); e.transitorio = true; e.riprovaIl = Date.now() + 300; throw e; }
    }
    return base(m, o); }; };
0
"""
GIRO = """async ([lingua, materia, testo, cambiaPagine]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 3, materia, maxPerBatch: 3 }, 'ripresa-' + lingua);
  const chiama = mockRipresa(1), esiti = []; let r, k = 0;
  do {
    r = await CodaQuizRunner.avanza(acc, 'ripresa', { chiama, soloLavori: [l.id] }); esiti.push(r.esito);
    if (r.esito === 'rimandato') {
      if (cambiaPagine) { const db = await new Promise((ok, ko) => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => ok(q.result); q.onerror = () => ko(q.error); });
        const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
        await new Promise((ok, ko) => { const tx = db.transaction('lavori', 'readwrite'); tx.objectStore('lavori').put({ ...x, input: { ...x.input, pagine: x.input.pagine.map(p => ({ ...p, n: p.n + 40 })) } }); tx.oncomplete = ok; tx.onerror = () => ko(tx.error); }); db.close(); }
      await new Promise(ok => setTimeout(ok, Math.max(0, (r.prossimoTentativoIl || 0) - Date.now()) + 50));
    }
  } while (r.esito !== 'completato' && ++k < 6);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  const cand = (x.checkpoint || []).flatMap(c => (c.misure || []).filter(m => m.fase === 'esito')).reduce((t, m) => t + (m.candidate || 0), 0);
  return { esiti, gen: window._gen, rev: window._rev, pronte: (x.risultati || []).length, cand, stato: x.stato }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(FALLISCE)
    for lingua, (materia, testo) in FONTI.items():
        r = pg.evaluate(GIRO, [lingua, materia, testo, False])
        ok(r['esiti'][0] == 'rimandato' and r['stato'] == 'completato' and r['pronte'] == 3,
           'A (%s): revisore caduto una volta → lotto rimandato, poi 3/3 pronte (%s)' % (lingua, r))
        ok(r['gen'] == 1 and r['rev'] == 2, 'A (%s): una sola scrittura, la revisione si rifà sulle stesse candidate (scritture %d, revisioni %d)' % (lingua, r['gen'], r['rev']))
        ok(r['cand'] == 3, 'B (%s): candidate contate una volta (%d)' % (lingua, r['cand']))
    c = pg.evaluate(GIRO, ['en', FONTI['en'][0], FONTI['en'][1], True])
    ok(c['gen'] == 2 and c['pronte'] == 3, 'C: pagine del lotto cambiate → le candidate tenute da parte non valgono, si riscrive (%s)' % c)
    ok(not pagina_err, 'D: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
if err:
    print('\n%d FALLITI' % len(err)); raise SystemExit(1)
print('\nTUTTO OK')
