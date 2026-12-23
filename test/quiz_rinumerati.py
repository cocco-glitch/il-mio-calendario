"""Voce 5 (22/12/2026): con le vecchie schede archiviate un quiz che arriva con il loro numero («Biologia 1.1») prende un codice suo e non si riporta dietro i dati vecchi.
- N1 da file, N2 dal Centro, N3 dalla coda, ognuno dalla sua schermata: non torna nessun progresso, ricordo, flashcard o mazzo vecchio;
- N4 reimportare aggiorna il quiz nuovo, anche dopo essere tornati a «Visibili»; N5 un quiz arrivato prima dell'archivio non ne fa comparire un secondo;
- N6 due dispositivi mai sincronizzati e con corsi diversi scelgono lo stesso codice: dopo la sync un argomento solo;
- N7 con «Visibili» si importa come sempre; un argomento di un corso dell'utente e un'altra materia tengono il loro codice;
- N8 il dossier del Centro legge le statistiche dei quiz nuovi; N9 l'app chiama l'argomento per nome («Bio 1.1»), mai col codice.
Uso: python3 test/quiz_rinumerati.py (IMC_TEST_DIST = un'altra build)"""
from playwright.sync_api import sync_playwright
import json, os
from comune import servi, ruolo_url, chiudi_rete
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
leggi = lambda n: open(os.path.join(QUI, n), encoding='utf8').read()
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def pacchetto(n, titolo='Nuova', materia='Biologia', cod='B', quanti=2):
    m = {'materia': materia, 'stepId': materia.lower() + '-' + n, 'sottoStep': n, 'titolo': titolo, **({'codiceMateria': cod} if cod else {})}
    return {'meta': m, 'quiz': [{'sottoStep': n + '.1', 'domanda': '%s %s %d?' % (titolo, n, i), 'tipo': 'mcq', 'opzioni': ['a', 'b', 'c', 'd'], 'esatta': 0, 'spiegazione': 'x'} for i in range(quanti)]}
def dom(k):
    return {'scheda': 'S01', 'livello': 1 + k % 4, 'tipoItem': 'concetto', 'domanda': 'Domanda %d sulla glicolisi e il suo bilancio energetico?' % k, 'opzioni': ['Giusta %d' % k, 'Falsa a %d' % k, 'Falsa b %d' % k, 'Falsa c %d' % k], 'coppiaGemellaId': None,
            'erroreTipico': 'Confondere resa netta e lorda di ATP (%d)' % k, 'spiegazioneDistrattori': ['B è sbagliata perché confonde la fase preparatoria con quella di recupero %d' % k, 'C è sbagliata perché attribuisce il NADH al ciclo di Krebs invece che alla glicolisi %d' % k, 'D è sbagliata perché ignora le due molecole di ATP investite all inizio %d' % k],
            'distractorTypes': ['confusione di fase', 'attribuzione errata', 'omissione'], 'spiegazione': 'RISPOSTA ESATTA: A) Giusta. PERCHÉ GLI ALTRI NO: B) no. C) no. D) no.', 'fonte': '[[Manuale, p. %d]]' % k}
METTI = "v => { const i = imp(); i.vecchieSchede = v; return Stato.salva(i); }"
VISTI = "() => Object.fromEntries(['progresso', 'memoria', 'carta', 'mazzo', 'statq'].map(t => [t, Stato.tutti(t).map(r => r.id).sort()]))"
INN = "() => Stato.tutti('innesto').filter(x => x.nome === 'Biologia' && x.k !== 'B9.1').map(x => [x.k, x.banche.reduce((a, s) => a + (Stato.prendi('bq-' + s)?.domande || []).length, 0)]).sort()"
VEDO = "() => Studio.pkStep().flatMap(p => p.materie.filter(m => m.nome === 'Biologia').flatMap(m => m.sottostep.map(s => m.nome + ' ' + s.n)))"
IMPORTA = """async ([j, file]) => { await caricaImportaQuiz(); return ImportaDrive.salva(ImportaQuiz.traduci(ImportaQuiz.rinumera(j)), { corso: '', piano: '', data: ymd(oggi()) }, file).k; }"""
STUB = """([files]) => { Object.defineProperty(Drive, 'pronto', { get: () => true, configurable: true }); window.__files = files;
  Drive.cercaCartelle = async () => [{ id: 'cb', name: 'biologia quiz' }]; Drive.elencaTutti = async id => id === 'cb' ? Object.keys(files).map(n => ({ id: n, name: n })) : [];
  Drive.elencaCompleti = async id => (await Drive.elencaTutti(id)).map(f => ({ ...f, mimeType: 'application/json', modifiedTime: '2026-12-20T08:00:00Z' })); Drive.scaricaTesto = async id => JSON.stringify(window.__files[id]); }"""
CHIUDI = "() => document.querySelectorAll('.aiuto, .foglio-sfondo, .visore').forEach(e => e.remove())"
with sync_playwright() as p:
    b = p.chromium.launch(); guasti = []; etichette = []
    def pagina(scelta='archiviate', semina=True):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: guasti.append(str(e)[:200])); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_function('() => Studio.pkStep().length >= 3')
        if semina: pg.evaluate(leggi('semina_studio.js')); pg.evaluate(leggi('semina_vecchie.js'))
        if scelta: pg.evaluate(METTI, scelta)
        return ctx, pg
    def tornati(pg, prima):   # quanti dati vecchi sono ricomparsi, per tipo
        ora = pg.evaluate(VISTI); return {t: len(set(ora[t]) - set(prima[t])) for t in ora if set(ora[t]) - set(prima[t])}
    def da_file(pg, nome, k=None):
        pg.evaluate(CHIUDI); pg.evaluate("() => apriCrea('quiz')"); pg.locator('.crea .voce-lista', has_text='Quiz già pronti su Drive').click()
        r = pg.get_by_role('button', name='Importa ' + nome); r.wait_for(); etichetta = r.inner_text(); r.click(); pg.locator('.innesto-scelta button').wait_for(); etichette[:] = pg.evaluate("() => [...document.querySelectorAll('.innesto-scelta [aria-label]')].map(e => e.getAttribute('aria-label'))"); pg.locator('.innesto-scelta button').click()
        pg.locator('.foglio', has_text='domande in Banca').first.wait_for(); return etichetta
    # N1: da file
    ctx, pg = pagina(); prima = pg.evaluate(VISTI); F = 'biologia_1_1_quiz_v058.json'; pg.evaluate(STUB, [{F: pacchetto('1.1')}])
    e1 = da_file(pg, F); t1 = tornati(pg, prima)
    ok(t1 == {} and pg.evaluate(VEDO) == ['Biologia 1.1'] and e1 == 'Importa', 'N1 da file: «Biologia 1.1» compare e non torna nessun dato vecchio %s' % t1)
    # N9: come si chiama per l'utente
    k = pg.evaluate("() => Stato.tutti('innesto').find(x => x.nome === 'Biologia').k"); scritto = pg.evaluate("() => [...document.querySelectorAll('.foglio, #avvisi')].map(e => e.innerText).join(' ')")
    ok(pg.evaluate('k => Studio.sigla(k)', k) == 'Bio 1.1' and k not in scritto and 'Bio 1.1' in scritto and len(etichette) == 4 and all(x.endswith('Biologia 1.1') for x in etichette), 'N9 si chiama «Bio 1.1», anche per i lettori di schermo: il codice %s non si legge %s' % (k, etichette))
    # N4: reimportare
    pg.evaluate("j => { window.__files[Object.keys(window.__files)[0]] = j; }", pacchetto('1.1', quanti=3)); e4 = da_file(pg, F); n4 = pg.evaluate(INN)
    pg.evaluate(METTI, 'visibili'); e5 = da_file(pg, F); n5 = pg.evaluate(INN); pg.evaluate(METTI, 'archiviate')
    ok(e4 == e5 == 'Reimporta' and n4 == n5 == [[k, 3]] and tornati(pg, prima) == {}, 'N4 reimportare aggiorna il quiz nuovo (2 → 3 domande), anche con «Visibili»: uno solo %s %s' % (n4, n5))
    # N2: dal Centro, passi 3 → 7
    CRE = {'id': 'cre-biologia-2.2', 'type': 'creazione', 'updatedAt': 0, 'materia': 'B', 'nomeMateria': 'Biologia', 'step': '2.2', 'intensita': 'standard', 'piano': {'step': '2.2', 'blocchi': ['B1'], 'avvisi': [], 'schede': [{'n': 1, 'micro': ['2.2.1'], 'categoria': 'prioritaria', 'blocco': 'B1'}]}, 'schede': [{'n': 1, 'stato': 'da-fare'}], 'esiti': {}}
    pg.evaluate(CHIUDI); pg.evaluate("cre => { Stato.salva(cre, true); conStrumentiQuiz(() => CentroUI.apri()); }", CRE); pg.locator('.centro-zona').wait_for()
    pg.locator('textarea[aria-label^="Risposta dell"]').fill('```json\n' + json.dumps({'formato': 'quiz-v3', 'step': '2.2', 'quiz': [dom(i) for i in range(1, 19)]}, ensure_ascii=False) + '\n```')
    z = pg.locator('.centro-zona'); z.get_by_role('button', name='Leggi la risposta').click(); z.get_by_role('button', name='Avanti: Controllo').click(); z.get_by_role('button', name='Avanti: Prova').click()
    pg.get_by_role('button', name='Salta la prova: Importa').or_(pg.get_by_role('button', name='Avanti: Importa')).first.click(); pg.get_by_role('button', name='dove lo metto', exact=False).click(); pg.locator('.innesto-scelta button').click()
    nota = pg.locator('.centro-nota[role=status]', has_text='nei tuoi programmi').inner_text(); t2 = tornati(pg, prima)
    ok(t2 == {} and sorted(pg.evaluate(VEDO)) == ['Biologia 1.1', 'Biologia 2.2'] and '(Bio 2.2)' in nota, 'N2 dal Centro: «Biologia 2.2» compare e non torna nessun dato vecchio %s «%s»' % (t2, nota[:70]))
    # N3: dalla coda
    pg.evaluate(CHIUDI); idl = pg.evaluate("""async () => { await new Promise(r => conStrumentiQuiz(r)); const acc = CodaQuiz.accountAttuale(), l = await CodaQuizRunner.creaDaTesto(acc, 'La membrana cellulare contiene fosfolipidi.', { quantita: 1, materia: 'Biologia', codiceMateria: 'B', step: '7.2', microstep: '7.2.1', argomento: 'Membrane' }, 'rinumera'), t = Date.now();
      await CodaQuiz.acquisisciLease(acc, 'prova', t, 120000); await CodaQuiz.prossimo(acc, 'prova', t);
      const q = { id: 'r-S01-01', stepId: 'r', scheda: 'r-S01', sottoStep: '7.2.1', categoria: 'prioritaria', livelloCognitivo: 2, livello: 'L2', tipo: 'mcq', tipoItem: '', coppiaGemellaId: '', domanda: 'Quale struttura contiene fosfolipidi?', opzioni: ['La membrana', 'Il DNA', 'Il glicogeno', 'Il cromosoma'], esatta: 0, spiegazione: 'La membrana contiene fosfolipidi.' };
      await CodaQuiz.salvaBatchQualita(acc, l.id, { id: 'c1', da: 1, richieste: 1, ottenute: 1, provider: 'mock', modello: 'm', salvatoIl: t }, [{ id: q.id, domanda: q, stato: 'pronta', tentativi: 0, motivi: [], pagine: [1] }], 1, t); await CodaQuiz.rilasciaLease(acc, 'prova'); CodaQuizUI.apri(); return l.id; }""")
    pg.locator('[data-coda-id="%s"]' % idl).get_by_role('button', name='Innestalo nel piano').click(); av = pg.locator('.foglio [role=status], .foglio [aria-live]', has_text='Quiz innestato').first; av.wait_for(); t3 = tornati(pg, prima)
    ok(t3 == {} and sorted(pg.evaluate(VEDO)) == ['Biologia 1.1', 'Biologia 2.2', 'Biologia 7.2'] and 'Bio 7.2' in av.inner_text(), 'N3 dalla coda: «Biologia 7.2» compare e non torna nessun dato vecchio %s «%s»' % (t3, av.inner_text()[:90]))
    # N8: il dossier
    d = pg.evaluate("""k => { const i = Stato.prendi('inn-' + k), sk = i.banche[0], q = Stato.prendi('bq-' + sk).domande[0]; Stato.salva({ id: 'sq-' + q.id, type: 'statq', updatedAt: 0, sk, n: 7, ok: 1, ultima: ymd(oggi()), esito: false }); return [q.id, JSON.stringify(StrumentiQuiz.datiDossier('Biologia', 'B').stat.map(s => [s.qid, s.n]))]; }""", k)
    ok(d[0] in d[1], 'N8 il dossier di Biologia legge le risposte ai quiz nuovi %s' % d[1][:80])
    pg.evaluate(METTI, 'visibili'); v = pg.evaluate("() => [!!Studio.trovaSotto('B1.1'), Ripassi.ricordo('B1.1') > 0, Studio.fatta('B-1.1.1-1')]")
    ok(v == [True, True, True], 'N4 con «Visibili» la vecchia 1.1 torna con i suoi dati, accanto alla nuova'); ctx.close()
    # N5: un quiz arrivato prima dell'archivio
    ctx, pg = pagina('visibili'); a = pg.evaluate(IMPORTA, [pacchetto('5.1', 'Arrivato prima'), 'x.json']); pg.evaluate(METTI, 'archiviate'); v0 = pg.evaluate(VEDO); c = pg.evaluate(IMPORTA, [pacchetto('5.1', 'Arrivato prima'), 'x.json'])
    ok(a == 'B5.1' and v0 == [] and pg.evaluate(VEDO) == ['Biologia 5.1'] and pg.evaluate(IMPORTA, [pacchetto('5.1'), 'x.json']) == c, 'N5 quiz arrivato prima dell’archivio: reimportato, se ne vede uno solo'); ctx.close()
    # N7: chi tiene il suo codice
    ctx, pg = pagina('visibili'); r = [pg.evaluate(IMPORTA, [pacchetto('1.1'), 'x.json'])]; pg.evaluate(METTI, 'archiviate'); r += [pg.evaluate(IMPORTA, [x, 'x.json']) for x in (pacchetto('1.1', 'Storia', 'Storia', 'STO'), pacchetto('1.1', 'Mia', 'Anatomia', 'ANA'))]
    f = pg.evaluate("() => { const x = Stato.tutti('innesto').find(x => /^coda:/.test(x.file)); return x.k; }"); r.append(pg.evaluate(IMPORTA, [pacchetto(f[1:], 'Onde', 'Fisica', 'F'), 'x.json']))
    ok(r == ['B1.1', 'STO1.1', 'ANA1.1', f], 'N7 con «Visibili», per un’altra materia, per un corso dell’utente e per un quiz della coda già presente il codice non cambia %s' % r); ctx.close()
    # N6: due dispositivi
    c1, a = pagina(); c2, z = pagina(None); z.evaluate("t => Stato.unisci(JSON.parse(t))", a.evaluate("() => JSON.stringify(Stato.esporta())")); z.evaluate(METTI, 'archiviate')
    z.evaluate("""() => Stato.salva({ id: 'pk-corso-bio', type: 'pacchetto', updatedAt: 0, contenuto: { formato: 'pacchetto-studio', versione: 1, tipo: 'step', id: 'corso-bio', step: 1001, titolo: 'Corso', aggiornato: '', proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: nuovoCodice('Biologia'), nome: 'Biologia', libro: '', sottostep: [] }] } })""")
    due = [a.evaluate(IMPORTA, [pacchetto('1.1'), 'x.json']), z.evaluate(IMPORTA, [pacchetto('1.1', cod=''), 'x.json'])]
    for _ in (1, 2):
        ta, tz = (x.evaluate('() => JSON.stringify(Stato.esporta())') for x in (a, z)); a.evaluate('t => { Stato.unisci(JSON.parse(t)); }', tz); z.evaluate('t => { Stato.unisci(JSON.parse(t)); }', ta)
    n6 = [a.evaluate(INN), z.evaluate(INN)]
    ok(due[0] == due[1] != 'B1.1' and n6[0] == n6[1] == [[due[0], 2]] and a.evaluate(VEDO) == z.evaluate(VEDO) == ['Biologia 1.1'], 'N6 due dispositivi mai sincronizzati, uno con un corso di Biologia suo: stesso codice, dopo la sync un argomento solo %s %s' % (due, n6))
    scelta = z.evaluate("() => materieScelta().filter(x => x[1] === 'Biologia').length"); ok(scelta == 1, 'N6 «Biologia» compare una volta sola nei menu della materia (%s)' % scelta); c1.close(); c2.close()
    ok(not guasti, 'nessun errore di pagina %s' % guasti[:2]); b.close()
srv.shutdown() if hasattr(srv, 'shutdown') else None
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
