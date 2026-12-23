"""Fusione F4 (intervento 4, B13 dell'altro artefatto): categoria P/R delle domande dei quiz.
P = prioritaria (nucleo per l'esame), R = raffinamento (dettagli, eccezioni, confronti fini). Una sola preferenza (imp().quizCategoria)
per Crea quiz, coda dei piani e import da Drive; la regola entra nel prompt, la categoria nello schema, nella domanda e nel filtro all'avvio.
⭐ universalità: fonti di due materie (biologia in italiano, economia in inglese) e livelli in entrambe le lingue."""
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

BIO = ('La membrana plasmatica è formata da un doppio strato di fosfolipidi con proteine integrali e periferiche. '
       'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente, come fa la pompa sodio-potassio. '
       'La diffusione facilitata usa proteine canale o carrier senza consumo diretto di energia.')
ECO = ('Price elasticity of demand measures how strongly the quantity demanded responds to a change in price. '
       'When demand is elastic, a price cut raises total revenue because quantity grows proportionally more than price falls. '
       'Goods with close substitutes usually have more elastic demand than necessities without substitutes.')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    # 1. regola e decisione (puro)
    r = pg.evaluate("""() => { const C = CategoriaQuiz;
      return { e: C.regola('essenziali'), r: C.regola('raffinamento'), x: C.regola('altro'), v: [C.valida('raffinamento'), C.valida(undefined), C.valida('boh')],
        forzP: C.decidi({ cat: 'R' }, 'essenziali'), forzR: C.decidi({ cat: 'P' }, 'raffinamento'),
        dichiarate: [C.decidi({ cat: 'p' }), C.decidi({ cat: 'Raffinamento' }), C.decidi({ cat: 'refinement' }), C.decidi({ cat: 'Essenziale' })].map(x => x.cat).join(''),
        stimate: ['Sbarramento', 'Applicativo', 'Problema', 'Trabocchetto', 'Analysis', 'Evaluation', 'Recall', 'Synthesis'].map(lv => C.decidi({ lv })).map(x => x.cat + (x.catStimata ? '~' : '')).join(' '),
        conta: C.conta([{ cat: 'P' }, { cat: 'R' }, {}, { cat: 'R' }]), filtra: C.filtra([{ cat: 'P' }, { cat: 'R' }, {}], 'P').length }; }""")
    ok('SOLO domande di tipo PRIORITARIA' in r['e'] and '"cat": "P"' in r['e'], 'regola «essenziali»: solo prioritarie, cat P')
    ok('SOLO domande di tipo RAFFINAMENTO' in r['r'] and 'differenza fine' in r['r'] and '"cat": "R"' in r['r'], 'regola «raffinamento»: solo raffinamento, cat R')
    ok('2 domande su 3 prioritarie' in r['x'], 'regola «entrambi» (anche per valori sconosciuti): circa 2 su 3 prioritarie')
    ok(r['v'] == ['raffinamento', 'entrambi', 'entrambi'], 'valida: valori sconosciuti → entrambi (%s)' % r['v'])
    ok(r['forzP'] == {'cat': 'P'} and r['forzR'] == {'cat': 'R'}, 'la scelta dell\'utente vince sulla categoria del modello')
    ok(r['dichiarate'] == 'PRRP', 'categoria dichiarata dal modello letta in italiano e in inglese (%s)' % r['dichiarate'])
    ok(r['stimate'] == 'P~ P~ R~ R~ R~ R~ P~ R~', 'senza categoria: stimata dal livello, IT ed EN, segnata «~» (%s)' % r['stimate'])
    ok(r['conta'] == {'P': 1, 'R': 2, 'senza': 1} and r['filtra'] == 2, 'conta e filtra: le domande senza categoria contano come prioritarie')

    # 2. motore: regola nel prompt e categoria nelle domande, due materie e due lingue
    g = pg.evaluate("""async ([bio, eco]) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      const prompt = [];
      // il modello dichiara P sulle domande dispari e R sulle pari; con «stima» non dichiara nulla
      const chiama = (stima) => { const m0 = mockCervello({ varia: true }); return async (m, o) => { prompt.push(m[0].content); const x = await m0(m, o);
        if (x.j && x.j.domande) x.j.domande.forEach((d, i) => { if (!stima) d.cat = i % 2 ? 'R' : 'P'; }); return x; }; };
      const run = (materia, testo, categoria, stima) => CervelloQuiz.daPagine({ materia, argomento: materia === 'Biologia' ? 'membrana' : 'elasticity', extra: '', categoria, nome: 'Libro', id: 'f-' + materia, n: 4, gia: [],
        pagine: [{ n: 1, testo }], chiama: chiama(stima) }, () => {});
      const cats = g => g.pronte.map(d => d.cat + (d.catStimata ? '~' : '')).join('');
      const a = await run('Biologia', bio, 'raffinamento'), pa = prompt.slice();
      prompt.length = 0; const e = await run('Economics', eco, 'essenziali'), pe = prompt.slice();
      prompt.length = 0; const m = await run('Economics', eco, 'entrambi'), pm = prompt.slice();
      const s = await run('Biologia', bio, 'entrambi', true);
      return { a: cats(a), e: cats(e), m: cats(m), s: cats(s), pa: pa[0], pe: pe[0], pm: pm[0] }; }""", [BIO, ECO])
    ok(g['a'] and set(g['a']) == {'R'}, 'biologia IT, «solo raffinamento»: tutte R anche se il modello ne dichiara P (%s)' % g['a'])
    ok(g['e'] and set(g['e']) == {'P'}, 'economia EN, «solo prioritarie»: tutte P (%s)' % g['e'])
    ok('P' in g['m'] and 'R' in g['m'] and '~' not in g['m'], 'economia EN, «entrambe»: tengono la categoria dichiarata dal modello (%s)' % g['m'])
    ok(g['s'] and all(c in 'PR~' for c in g['s']) and g['s'].count('~') == len(g['s']) // 2, 'senza categoria dal modello: stimata dal livello e segnata (%s)' % g['s'])
    ok('SOLO domande di tipo RAFFINAMENTO' in g['pa'] and 'SOLO domande di tipo PRIORITARIA' in g['pe'] and '2 domande su 3' in g['pm'], 'la regola della categoria scelta entra nel prompt di sistema')
    ok('"cat"' in g['pm'], 'il formato JSON richiesto al modello comprende "cat"')

    # 3. import da Drive e coda: «categoria» del file → cat; la coda prende la preferenza ricordata
    d = pg.evaluate("""async () => { await caricaStrumentiQuiz();
      const q = c => ({ id: 'x' + c, domanda: 'Quale processo sposta ioni contro gradiente?', opzioni: ['A', 'B', 'C', 'D'], esatta: 0, spiegazione: 's', categoria: c });
      const cerv = { motore: 'cervello', id: 'c1', tipo: 'mcq', domanda: 'Which goods have more elastic demand?', opzioni: ['A', 'B', 'C', 'D', 'E'], passi: ['p'], categoria: 'raffinamento' };
      const a = ImportaQuiz.domanda(q('raffinamento'), 'sk', 'k'), b = ImportaQuiz.domanda(q('prioritaria'), 'sk', 'k'), c = ImportaQuiz.domanda(q(''), 'sk', 'k'), e = ImportaQuiz.domanda(cerv, 'sk', 'k');
      const i = imp(); i.quizCategoria = 'raffinamento'; Stato.salva(i);
      await caricaChunk('strumenti-quiz.js', () => typeof CodaQuizRunner !== 'undefined');
      return { a: a.cat, b: b.cat, c: c.cat || null, e: e && e.cat, sp: CodaQuizRunner.specifica ? CodaQuizRunner.specifica({ quantita: 5 }).categoria : 'n/d' }; }""")
    ok(d['a'] == 'R' and d['b'] == 'P' and d['c'] is None and d['e'] == 'R', 'import da Drive: raffinamento → R, prioritaria → P, assente → nessuna (%s)' % d)
    ok(d['sp'] in ('raffinamento', 'n/d'), 'coda dei piani: senza scelta usa la preferenza ricordata (%s)' % d['sp'])

    # 4. selettore «Tipo di domande», ricordato (18/12: il modulo «Crea un quiz» è tolto; il selettore resta nella coda dei piani)
    pg.evaluate("() => { const i = imp(); i.quizCategoria = 'entrambi'; Stato.salva(i); const s = CategoriaQuiz.selettore(); s.id = 'sel-prova'; document.body.append(s); }")
    sel = pg.locator('#sel-prova')
    sel.select_option('essenziali')
    ok(pg.evaluate("() => imp().quizCategoria") == 'essenziali', 'la scelta resta come preferenza unica (imp().quizCategoria)')
    pg.evaluate("() => document.getElementById('sel-prova').remove()")

    # 5. avvio di un quiz con entrambe le categorie: filtro e etichette
    pg.evaluate("""async () => { await ArchivioQuiz.pronto();
      const dom = (i, cat) => ({ id: 'qc-cat-' + i, sk: 'qc-cat', t: 'mcq', lv: 'Sbarramento', q: 'Domanda ' + i + ' sul brano?', o: ['Giusta', 'B', 'C', 'D', 'E'], e: ['x'], ...(cat ? { cat } : {}) });
      const r = { id: 'qc-cat', type: 'qcreato', updatedAt: 0, titolo: 'Categorie', materia: 'Biologia', argomento: 'membrana', cosa: 'misto', fonti: [], minuti: 30,
        domande: [dom(1, 'P'), dom(2, 'R'), dom(3, 'R'), dom(4), dom(5, 'P')], creato: new Date().toISOString(), modelli: [], scartate: 0 };
      await ArchivioQuiz.salvaQuiz(r);
      window.__avviate = null; const vero = QuizApp.apri; QuizApp.apri = (pk, m, t, s, dd, o) => { window.__avviate = dd().map(d => d.id); };
      window.__prima = typeof QuizCreato !== 'undefined';
      CreaQuiz.apri({ ...ArchivioQuiz.quiz('qc-cat'), id: 'qc-altro', titolo: 'Altro quiz' }); CreaQuiz.apri(ArchivioQuiz.quiz('qc-cat')); }""")   # rete lenta: un quiz, poi un altro
    filtro = pg.locator('label:has-text("Categoria") select')
    filtro.wait_for(state='visible')
    ok(not pg.evaluate("window.__prima"), 'la scheda del quiz (quiz-creato.js) non si carica all\'avvio')
    n = pg.evaluate("() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(() => ok(document.querySelectorAll('dialog.visore[open]').length))))")
    ok(n == 1, 'un quiz e subito un altro mentre il file arriva: si apre solo l\'ultimo (%s)' % n)
    testi = filtro.locator('option').all_inner_texts()
    ok(testi == ['Tutte (5)', 'Solo prioritarie (3)', 'Solo raffinamento (2)'], 'filtro all\'avvio con i conteggi (senza categoria = prioritaria): %s' % testi)
    ok(pg.locator('.etichetta.raff').count() == 2 and pg.locator('.etichetta.prior').count() == 2, 'anteprima: etichette PRIOR./RAFF. sulle domande con categoria')
    filtro.select_option('R')
    pg.locator('button:has-text("Inizia con")').click()
    pg.wait_for_function("() => window.__avviate")
    ok(pg.evaluate("() => window.__avviate") == ['qc-cat-2', 'qc-cat-3'], '«Solo raffinamento» avvia solo le 2 domande R')
    w = pg.evaluate("() => document.documentElement.scrollWidth")
    ok(w <= 360, 'nessuno scorrimento orizzontale a 360 px (%s)' % w)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
