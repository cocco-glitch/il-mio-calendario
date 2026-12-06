"""«Pronta» = tutte le domande richieste fatte bene (regola dell'utente, 06/12/2026).
Prima: un'unità con 0 buone e 11 bocciate risultava «completata» (le bocciate occupavano i posti) e dopo 3 giri «Rigenera» spariva.
- A: coda, 0/11 buone + 11 bocciate → non «completato» ma «in pausa» con il motivo; incompleta.
- B: modalità «verifica quello che hai studiato»: le buone in attesa della verifica dello studente contano (scelta dell'utente) → completata.
- C: 8/11 → in pausa, e le 8 buone sono già nel quiz dell'unità (scelta dell'utente).
- D: «Rigenera» funziona anche sulle bocciate del percorso storico (prima: «nessuna domanda in coda da rigenerare»).
- E: coda del cervello dopo 3 giri: «Rigenera tutte» c'è ancora (scelta dell'utente), con «Elimina tutte».
- F: Crea quiz con domande a 3 tentativi: «Rigenera tutte» c'è ancora.
- G: Centro passo 4: conta le fatte bene sulle attese e propone di completare le schede."""
import functools, http.server, os, re, threading
from playwright.sync_api import sync_playwright

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizQualita !== 'undefined'")
    pg.evaluate("CodaQuiz.svuotaTutto()"); ACC = pg.evaluate("CodaQuiz.accountAttuale()")
    # domande nel formato della coda (quiz-v4), id distinti
    DOM = """(n, pre) => Array.from({ length: n }, (_, i) => ({ id: pre + '-' + (i + 1), tipo: 'mcq', livello: 2, domanda: 'Quale struttura trasporta l’acqua nella cellula, caso ' + pre + ' ' + i + '?',
      opzioni: ['Acquaporina', 'Actina', 'Miosina', 'Tubulina'], esatta: 0, spiegazione: 'Le acquaporine sono canali per l’acqua [[Manuale, p. 3]].', fonte: 'Pagina 3' }))"""
    ESITI = "(qs, stato) => qs.map(d => ({ id: d.id, domanda: d, stato, tentativi: stato === 'da_rivedere' ? 3 : 0, motivi: stato === 'pronta' ? [] : ['bocciata di prova'], pagine: [] }))"
    def lavoro(nome, spec, pronte, bocciate):
        return pg.evaluate("""async ([acc, nome, spec, np, nb, DOMs, ESITIs]) => {
          const DOM = eval(DOMs), ESITI = eval(ESITIs);
          const l0 = await CodaQuiz.aggiungi(acc, { tipo: 'pdf', id: nome, versione: 'v1' }, spec);
          await CodaQuiz.acquisisciLease(acc, 'prova', Date.now(), 120000); const l = await CodaQuiz.prossimo(acc, 'prova', Date.now(), [l0.id]);
          const es = [...ESITI(DOM(np, nome + '-b'), 'pronta'), ...ESITI(DOM(nb, nome + '-x'), 'da_rivedere')];
          const x = await CodaQuiz.salvaBatchQualita(acc, l.id, { id: 'cp-' + nome, da: 1, richieste: np + nb, ottenute: np, provider: 'prova', modello: 'prova', salvatoIl: Date.now() }, es, spec.quantita, Date.now());
          await CodaQuiz.rilasciaLease(acc, 'prova');
          return { id: x.id, stato: x.stato, motivo: x.ultimoErrore, buone: (x.risultati || []).length, incompleta: typeof CodaQuiz.incompleta === 'function' ? CodaQuiz.incompleta(x) : null };
        }""", [ACC, nome, spec, pronte, bocciate, DOM, ESITI])
    a = lavoro('zero', {'quantita': 11, 'materia': 'Biologia', 'argomento': 'acqua'}, 0, 11)
    ok(a['stato'] != 'completato', 'A: 0/11 buone + 11 bocciate non è «completata» (%s)' % a['stato'])
    ok(a['stato'] == 'in_pausa' and '0/11 fatte bene' in (a['motivo'] or ''), 'A: in pausa con il motivo «0/11 fatte bene…» (%s)' % a['motivo'])
    ok(a['incompleta'] is True, 'A: segnata da completare')
    bv = lavoro('verifica', {'quantita': 5, 'studioVerifica': True}, 5, 0)
    ok(bv['stato'] == 'completato', 'B: 5/5 buone in attesa della verifica dello studente → completata (%s)' % bv['stato'])
    c = lavoro('parziale', {'quantita': 11, 'pianoId': 'pk-prova', 'microstep': '3.3.1', 'step': '3.3', 'argomento': 'acqua'}, 8, 3)
    ok(c['stato'] == 'in_pausa' and c['buone'] == 8 and '8/11' in (c['motivo'] or ''), 'C: 8/11 → in pausa, «8/11 fatte bene» (%s, %s)' % (c['stato'], c['motivo']))
    inn = pg.evaluate("async id => { const l = (await CodaQuiz.lista('%s')).find(x => x.id === id); const y = await CodaQuizQualita.innestaUnita(l); const q = y.innestoId && Stato.prendi(y.innestoId); return q ? q.domande.length : 0; }" % ACC, c['id'])
    ok(inn == 8, 'C: le 8 buone sono già nel quiz dell’unità (%d)' % inn)
    d = pg.evaluate("async id => { try { const x = await CodaQuiz.rigeneraCoda('%s', id); return [x.stato, (x.revisioni || []).length]; } catch (e) { return ['errore', String(e.message || e)]; } }" % ACC, c['id'])
    ok(d == ['in_coda', 0], 'D: «Rigenera» sulle 3 bocciate del percorso storico → di nuovo in coda (%s)' % d)

    # E: coda del cervello, 3 giri di rigenerazione, poi altre 2 bocciate
    e = pg.evaluate("""async ([acc, DOMs]) => {
      const DOM = eval(DOMs), l0 = await CodaQuiz.aggiungi(acc, { tipo: 'pdf', id: 'cervello', versione: 'v1' }, { quantita: 4, materia: 'Biologia', argomento: 'membrana' });
      const giro = async g => { await CodaQuiz.acquisisciLease(acc, 'prova', Date.now(), 120000); const l = await CodaQuiz.prossimo(acc, 'prova', Date.now(), [l0.id]);
        const sosp = DOM(2, 'cv' + g).map(d => ({ domanda: { ...d, motore: 'cervello' }, motivo: 'il revisore ha scelto un’altra opzione' }));
        const x = await CodaQuiz.salvaCervello(acc, l.id, { id: 'cv-' + g, da: 1, richieste: 2, ottenute: 0, provider: 'prova', modello: 'prova', salvatoIl: Date.now() }, [], sosp, 4, Date.now());
        await CodaQuiz.rilasciaLease(acc, 'prova'); return x; };
      for (let g = 0; g < 3; g++) { await giro(g); await CodaQuiz.rigeneraCoda(acc, l0.id); }
      const x = await giro(3); return [x.rigenerazioni, (x.revisioni || []).length]; }""", [ACC, DOM])
    ok(e[0] == 3 and e[1] == 2, 'E: preparazione — 3 giri fatti, 2 bocciate in coda (%s)' % e)
    pg.evaluate("() => CodaQuizUI.apri()")
    pg.wait_for_selector('[data-coda-rivedere]', timeout=10000)
    blocchi = pg.locator('[data-coda-rivedere]').all_inner_texts()
    print('     coda:', [x[:120].replace('\n', ' ') for x in blocchi])
    ok(pg.locator('[data-coda-rivedere] button', has_text=re.compile(r'^Rigenera tutte')).count() >= 1, 'E: dopo 3 giri «Rigenera tutte» c’è ancora')
    ok(pg.locator('[data-coda-rivedere] button', has_text=re.compile(r'^Elimina tutte')).count() >= 1, 'E: dopo 3 giri ci sono anche «Elimina tutte» e «Scrivila tu»')
    zero = pg.locator('section.card[data-coda-id="%s"]' % a['id'])
    ok(zero.get_by_role('button', name='Riprendi').count() == 0 and zero.inner_text().count('0/11 fatte bene') == 1, 'E: unità in pausa per le bocciate: niente «Riprendi» a vuoto, motivo scritto una volta')
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); }")

    # F: Crea quiz con 2 domande arrivate a 3 tentativi
    pg.evaluate("""() => { const q = i => ({ id: 'qc-f-x' + i, sk: 'qc-f', t: 'mcq', lv: 'Applicativo', q: 'Domanda difficile ' + i + '?', o: ['Giusta', 'B', 'C', 'D'], e: ['perché'] });
      Stato.salva({ id: 'qc-f', type: 'qcreato', updatedAt: 0, titolo: 'Prova F', argomento: 'prova', materia: 'Bio', cosa: 'mcq', domande: [], creato: new Date().toISOString(), modelli: [], scartate: 0,
        daRivedere: [{ domanda: q(1), motivo: 'ambigua', tentativi: 3 }, { domanda: q(2), motivo: 'ambigua', tentativi: 3 }] }); CreaQuiz.apri(Stato.prendi('qc-f')); }""")
    pg.wait_for_selector('.visore', timeout=5000)
    ok(pg.get_by_role('button', name=re.compile(r'^Rigenera tutte \(2\)')).count() == 1, 'F: Crea quiz a 3 tentativi: «Rigenera tutte (2)» c’è ancora')
    ok(pg.get_by_role('button', name='Scrivila tu').count() == 2, 'F: restano anche «Scrivila tu» ed «Elimina»')
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); }")

    # G: Centro passo 4, 1 scheda (18 attese) con 6 domande difettose
    CRE = {'id': 'cre-biologia-3.3', 'type': 'creazione', 'updatedAt': 0, 'materia': 'bio', 'nomeMateria': 'Biologia', 'step': '3.3', 'intensita': 'standard',
           'piano': {'step': '3.3', 'blocchi': ['A'], 'avvisi': [], 'schede': [{'n': 1, 'micro': ['3.3.1'], 'categoria': 'prioritaria', 'blocco': 'Membrane'}]},
           'schede': [{'n': 1, 'stato': 'arrivata', 'parteId': 'prq-biologia-3.3-s1'}], 'esiti': {}, 'fonti': {'libri': [], 'slide': [], 'guide': [], 'indici': [], 'quiz': [], 'vietati': []}}
    PARTE = {'id': 'prq-biologia-3.3-s1', 'type': 'parteq', 'updatedAt': 0, 'quiz': [{'id': 'biologia-3.3-S01-%02d' % (k + 1), 'scheda': 'S01', 'domanda': 'Quale proteina %d?' % k, 'opzioni': ['A', 'B', 'C', 'D'], 'esatta': 0, 'concetto': 'osmosi'} for k in range(6)]}
    pg.evaluate("([c, p]) => { Stato.salva(c, true); Stato.salva(p, true); conStrumentiQuiz(() => CentroUI.apri()); }", [CRE, PARTE])
    pg.wait_for_selector('.centro-zona', timeout=10000)
    t = pg.locator('.centro-zona').inner_text()
    ok('0/18 fatte bene' in t and 'pronte da importare' not in t, 'G: «0/18 fatte bene» invece di «pronte da importare» (%s)' % t[:90].replace('\n', ' '))
    g = pg.locator('.centro-zona button', has_text='Avanti: Prova')
    ok(g.count() == 0 and pg.locator('.centro-zona button', has_text=re.compile('^Correggi')).count() >= 1, 'G: domande difettose e mancanti: prima «Correggi», niente «Avanti: Prova»')

    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
