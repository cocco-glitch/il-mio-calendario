"""Variante B «fatti ancorati» (10/12/2026, proposta P1 dall'analisi di Gizmo; esperimento A/B, si attiva con localStorage imc-quiz-variante = 'fatti').
Prima chiamata: il modello estrae dalle FONTI numerate fatti atomici {s: numero della frase, f: fatto, k: termine chiave}. Locale a 0 token: tiene solo i
fatti con una frase vera, toglie i doppioni, sceglie fatti sparsi su tutto il testo. Seconda chiamata: una multipla per fatto, con il solo fatto e il suo
contesto (non tutta la fonte). La citazione la mette l'app dalla frase del fatto, non il modello.
- A: 3 pronte; ogni citazione è una frase vera della fonte, mai quella inventata dal modello nella seconda chiamata.
- B: fatti sparsi: tra le citazioni ci sono la prima e l'ultima frase del testo; il fatto con frase inesistente (999) e il doppione non entrano.
- C: la seconda chiamata non manda la fonte intera (niente «FONTI:», testo più corto della fonte) e ha un blocco per fatto.
- D: senza la variante il percorso è quello di sempre (nessuna chiamata «fatti»).
- E: se nessun fatto è valido, il lotto torna al percorso di sempre (⭐ scarto minimo): 3 pronte lo stesso.
- Due materie (fisiologia in italiano, economia in inglese). F: nessun errore JS.
Servizi simulati: mock del cervello (test/mock_cervello.py) con le due fasi della variante simulate in questo file."""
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

FONTI = {
  'Fisiologia': ' '.join([
    'La pompa sodio-potassio scambia tre ioni sodio con due ioni potassio consumando una molecola di ATP.',
    'Il potenziale di riposo del neurone è circa meno settanta millivolt nella maggior parte delle cellule nervose.',
    'I canali voltaggio-dipendenti del sodio si aprono quando la membrana raggiunge la soglia di eccitazione.',
    'La ripolarizzazione è dovuta soprattutto all\'uscita di ioni potassio attraverso canali dedicati.',
    'Durante il periodo refrattario assoluto nessuno stimolo può generare un nuovo potenziale d\'azione.',
    'La guaina mielinica aumenta la velocità di conduzione grazie alla conduzione saltatoria tra i nodi.',
    'Nei nodi di Ranvier si concentrano i canali del sodio che rigenerano il potenziale d\'azione.',
    'La sinapsi chimica libera neurotrasmettitori quando il calcio entra nel terminale presinaptico.',
    'L\'acetilcolina viene degradata nella fessura sinaptica dall\'enzima acetilcolinesterasi.',
    'Un potenziale postsinaptico eccitatorio avvicina la membrana alla soglia di scarica del neurone.',
    'La sommazione temporale somma potenziali che arrivano in rapida successione dalla stessa sinapsi.',
    'La sommazione spaziale somma potenziali che arrivano nello stesso momento da sinapsi diverse.',
    'Il cono di emergenza dell\'assone è la zona in cui di solito nasce il potenziale d\'azione.',
    'Le cellule gliali sostengono i neuroni e regolano la composizione del liquido extracellulare.',
    'Gli astrociti contribuiscono alla barriera ematoencefalica insieme alle cellule endoteliali.',
    'Gli oligodendrociti formano la mielina nel sistema nervoso centrale avvolgendo più assoni.']),
  'Economics': ' '.join([
    'When the government borrows more, interest rates in financial capital markets tend to rise.',
    'Higher interest rates can crowd out private investment by firms that would otherwise borrow.',
    'A budget deficit occurs when government spending exceeds tax revenue in a given year.',
    'The national debt is the total accumulated amount of past deficits minus past surpluses.',
    'Automatic stabilizers such as unemployment insurance increase spending during recessions.',
    'Expansionary fiscal policy uses tax cuts or spending increases to raise aggregate demand.',
    'Contractionary fiscal policy reduces aggregate demand to slow an economy that is overheating.',
    'The multiplier effect means that an initial change in spending has a larger final effect.',
    'A higher marginal propensity to save reduces the size of the spending multiplier in the model.',
    'Ricardian equivalence argues that households save more when they expect future tax increases.',
    'Discretionary fiscal policy requires new laws and therefore often acts with long time lags.',
    'Crowding out is weaker when the economy has many unemployed resources and idle capacity.',
    'Government borrowing from abroad can lead to a trade deficit through capital inflows.',
    'A balanced budget rule can force cuts in spending exactly when a recession reduces revenue.',
    'Public investment in infrastructure can raise long-run productivity and potential output.',
    'Sustainable debt requires that the debt-to-GDP ratio does not grow without limit over time.']),
}
FATTI = r"""
window.mockFatti = (modo) => { const base = mockCervello({ prov: 'mock' }); window._log = []; let k = 0;
  return async (m, o) => { const sys = m[0].content, us = m[1].content;
    if (sys.includes('fatti atomici')) { window._log.push({ tipo: 'fatti' });
      const nums = Array.from(us.matchAll(/⟨(\d+)⟩/g)).map(x => +x[1]);
      const fatti = modo === 'nessuno' ? [{ s: 999, f: 'Fatto inventato senza frase.', k: 'x' }]
        : nums.map(s => ({ s, f: 'Fatto atomico della frase ' + s, k: 'chiave ' + s })).concat([{ s: 999, f: 'Fatto inventato.', k: 'x' }, { s: nums[0], f: 'Doppione.', k: 'y' }]);
      return { prov: 'mock', modello: 'mock', j: { fatti } }; }
    if (us.includes('\n\nFATTI:\n')) { const n = +((us.match(/Scrivi (\d+) domande a risposta multipla/) || [])[1] || 0);
      window._log.push({ tipo: 'domande', n, lung: us.length, fonti: us.includes('FONTI:'), blocchi: (us.match(/\[F\d+\]/g) || []).length });
      const domande = Array.from({ length: n }, (_, i) => { k++; return { fi: i + 1, lv: 'Sbarramento', q: 'Quale affermazione su fat' + k + 'a fat' + k + 'b fat' + k + 'c fat' + k + 'd risulta corretta nel brano?',
        o: ['Giusta ' + k, 'Sbagliata A' + k + ' più lunga', 'Sbagliata B' + k + ' più lunga', 'Sbagliata C' + k + ' più lunga', 'Sbagliata D' + k + ' più lunga'],
        e: ['Cosa chiede: il punto del brano', 'Il concetto: quello citato', 'Passaggio 1: confronta le opzioni', 'In sintesi: vale la citazione'],
        ew: ['A errata', 'B errata', 'C errata', 'D errata'], r: 'x', cit: [{ t: 'Frase inventata dal modello che nella fonte non esiste affatto.' }] }; });
      return { prov: 'mock', modello: 'mock', j: { domande } }; }
    if (!sys.includes('revisore')) window._log.push({ tipo: 'genera' });
    return base(m, o); }; };
0;
"""
GIRO = """async ([variante, modo, materia, testo]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  if (variante) localStorage.setItem('imc-quiz-variante', 'fatti'); else localStorage.removeItem('imc-quiz-variante');
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 3, materia, maxPerBatch: 3 }, 'fatti-' + variante + modo + materia);
  const chiama = mockFatti(modo); let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'fatti', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 1);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).map(d => JSON.stringify(d)), sospese: (x.revisioni || []).map(s => (s.motivi || [s.motivo]).join(' · ')), log: window._log, esito: r.esito, errore: r.errore || '' }; }"""

def frasi(t):
    return [s for s in re.split(r'(?<=[.!?])\s+', t) if len(s) > 20]

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(FATTI)
    for mat, testo in FONTI.items():
        fr = frasi(testo)
        a = pg.evaluate(GIRO, [True, 'tutti', mat, testo])
        cit = [f for f in fr if any(f in d for d in a['pronte'])]
        ok(len(a['pronte']) == 3 and not a['sospese'] and not any('inventata' in d for d in a['pronte']) and len(cit) == 3,
           'A (%s): 3 pronte, ognuna con una frase vera della fonte come citazione, mai quella del modello (%d pronte, %d frasi citate, %s, %s %s)' % (mat, len(a['pronte']), len(cit), a['sospese'], a['esito'], a['errore'][:120]))
        ok(fr[0] in cit and fr[-1] in cit and not any('Doppione' in d or 'inventato' in d for d in a['pronte']),
           'B (%s): fatti sparsi su tutto il testo (prima e ultima frase citate), niente fatto senza frase né doppione (%s)' % (mat, [fr.index(c) for c in cit]))
        dom = [x for x in a['log'] if x['tipo'] == 'domande']
        ok(any(x['tipo'] == 'fatti' for x in a['log']) and dom and not dom[0]['fonti'] and dom[0]['lung'] < len(testo) and dom[0]['blocchi'] == 3,
           'C (%s): la seconda chiamata manda 3 fatti col contesto, non la fonte intera (%s, fonte %d caratteri)' % (mat, dom[:1], len(testo)))
        s = pg.evaluate(GIRO, [False, 'tutti', mat, testo])
        ok(len(s['pronte']) == 3 and not any(x['tipo'] in ('fatti', 'domande') for x in s['log']), 'D (%s): senza la variante, percorso di sempre (%d pronte, %s)' % (mat, len(s['pronte']), s['log']))
        e = pg.evaluate(GIRO, [True, 'nessuno', mat, testo])
        ok(len(e['pronte']) == 3 and any(x['tipo'] == 'genera' for x in e['log']), 'E (%s): nessun fatto valido → il lotto torna al percorso di sempre (%d pronte, %s)' % (mat, len(e['pronte']), e['log']))
    pg.evaluate("localStorage.removeItem('imc-quiz-variante')")
    ok(not pagina_err, 'F: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
