"""N84 (31/12): due dispositivi che generano da zero lo stesso argomento prima di sincronizzarsi. Prima i lavori e le domande avevano gli stessi id
(richiesta e posizione): metà delle domande spariva e le loro risposte finivano su quelle dell'altro.
- D1 due e tre dispositivi, sync nei due ordini: tutte le domande, tutte le risposte, ognuna sulla SUA domanda (si confronta il testo); stesso elenco;
- D2 «Completa» dopo la sync: 0 chiamate; D3 la stessa domanda nata su due dispositivi: un id solo, risposte sommate, e la correzione a mano vale per entrambe;
- D4 una domanda nascosta o tolta e rigenerata identica resta via e non conta; D5 lavoro nato prima (id senza dispositivo, domande per posizione): si riprende
  quello, id e domande di prima identici; D6 la stessa richiesta due volte, anche se il browser non conserva l'id del dispositivo: un lavoro solo;
- D7 (solo in locale, VECCHIA_DIST = una build di prima) un dispositivo vecchio e uno nuovo, nei due ruoli.
Le risposte passano da Rigioco.segna, la funzione dei tasti del quiz. Servizi simulati: Drive (drive_finto), AI (mockCervello, 0 token)."""
import os, json
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO
from drive_finto import Drive, dispositivo, sync, a_mano
srv, BASE = servi(); err = []; GIRI = int(os.environ.get('GIRI', 1))
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c or d == '' else ' -> %s' % (d,)))
    if not c: err.append(m)
CREA = """async () => { await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); const g = ymd(piuGiorni(oggi(), 60)), fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '09:00', oraFine: '19:00' }));
  const r = await Pianificatore.creaPiano({ materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: ['pdf-bio'], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 8 }, PianiAI.dipendenze({ usaAI: false, testoIndice: '1.1 Argomento 1 ..... 1', materia: 'Biologia', titolo: 'Biologia' })); PianiAI.salvaPiano(r.piano); await Stato.scritto(); return r.piano.id; }"""
# base = da dove parte la numerazione del generatore finto (testi diversi con basi diverse); lotti = quanti passi, 0 = fino in fondo
GEN = """async ([pid, base, lotti]) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); if (base) localStorage.setItem('_mockCervello', base); const m = mockCervello({ modello: 'mock-ok' }), acc = CodaQuiz.accountAttuale(); let n = 0; const chiama = (x, o) => { n++; return m(x, o || {}); };
  const p = Studio.pkPiani().find(x => x.id === pid), L = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, pid)), q = PianificazioneQuiz.calcola({ modalita: 'auto', massimoTotale: 200, intensita: 2, microstep: L.map(u => u.micro) });
  const T = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  await CodaQuizRunner.creaPianoDaTesto(acc, T, { quantita: 1, materia: 'Biologia', argomento: 'Argomento 1', step: '1', pianoId: pid }, q); for (let i = 0; i < (lotti || 40); i++) if ((await CodaQuizRunner.avanza(acc, undefined, { chiama })).esito === 'vuoto') break; await Stato.scritto();
  return { n, serve: q.totale, lavori: (await CodaQuiz.lista(acc)).map(l => [l.id, l.stato, l.risultati.map(q => [String(q.id), q.domanda])]) }; }"""
Q = "pid => ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid && !r.deleted).sort((a, b) => a.id < b.id ? -1 : 1).map(r => [r.id, r.domande.map(d => [d.id, d.q])])"
# risponde alle prime n: giuste o sbagliate secondo il dispositivo; torna id e testo di ciò a cui ha risposto
RISP = """async ([pid, n, giusta]) => { const r = ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid && !r.deleted)[0], o = []; for (const d of r.domande.slice(0, n)) { const id = 'sq-' + d.id, s = Stato.prendi(id) || { id, type: 'statq', updatedAt: 0, sk: r.id, n: 0, ok: 0, ultima: '', esito: false, c: {} };
  Rigioco.segna(s, Privacy.idDispositivo(), { ts: new Date().toISOString(), corretto: giusta, livelloCertezza: 3, tempoRispostaMs: 5000 }, ''); await Stato.salva(s, true); o.push([d.id, d.q]); } await Stato.scritto(); return o; }"""
STAT = "ids => ids.map(x => { const s = Stato.prendi('sq-' + x); return s ? [s.n, s.ok] : null; })"
testi = lambda l: {d[1] for r in l for d in r[1]}
quante = lambda l: sum(len(r[1]) for r in l)

def insieme(b, basi, ordine, giro):
    """`basi`: un indirizzo per dispositivo. Tutti generano e rispondono prima di vedersi."""
    drv = Drive(); X = [dispositivo(b, u, drv, i * 7) for i, u in enumerate(basi)]
    for x in X: a_mano(x); x.evaluate(MOCK_CERVELLO)
    sync(X[0]); pid = X[0].evaluate(CREA); sync(X[0]); [sync(x) for x in X[1:]]
    g = [x.evaluate(GEN, [pid, str(1000 + 2000 * i + 100 * giro), 0]) for i, x in enumerate(X)]; prima = [x.evaluate(Q, pid) for x in X]; date = [x.evaluate(RISP, [pid, 5, i % 2 == 0]) for i, x in enumerate(X)]
    for _ in range(3):
        for i in ordine: sync(X[i]); X[i].evaluate("() => ArchivioQuiz.migra()")
    dopo = [x.evaluate(Q, pid) for x in X]; ora = dict(d for r in dopo[0] for d in r[1]); st = [X[0].evaluate(STAT, [d[0] for d in l]) for l in date]
    return X, pid, g, prima, dopo, date, ora, st

def controlla(nome, b, basi, ordine, giro):
    X, pid, g, prima, dopo, date, ora, st = insieme(b, basi, ordine, giro); tutti = set().union(*map(testi, prima)); n = g[0]['serve']
    ok(len(tutti) == n * len(X) and all(testi(d) == tutti for d in dopo) and all(d == dopo[0] for d in dopo), nome + ': %d domande su %d, stesso elenco' % (len(testi(dopo[0])), n * len(X)), [quante(p) for p in prima] + [quante(d) for d in dopo])
    ok(all(ora.get(i) == q for l in date for i, q in l) and all(s == [1, 1 if k % 2 == 0 else 0] for k, l in enumerate(st) for s in l), nome + ': %d risposte su %d, ognuna sulla sua domanda' % (sum(s[0] for l in st for s in l if s), 5 * len(X)), st)
    return X, pid

if __name__ == '__main__':
  with sync_playwright() as p:
    b = p.chromium.launch()
    for giro in range(GIRI):
        for ordine in ((0, 1), (1, 0)):
            X, pid = controlla('D1 due dispositivi, sync %s' % (ordine,), b, [BASE] * 2, ordine, giro)
            r = [x.evaluate(GEN, [pid, '', 0]) for x in X]; ok(all(y['n'] == 0 for y in r), 'D2 «Completa» dopo la sync: 0 chiamate', [y['n'] for y in r])
            for x in X: x.context.close()
        for x in controlla('D1 tre dispositivi', b, [BASE] * 3, (0, 1, 2), giro)[0]: x.context.close()
    # D3 stessa numerazione del generatore = stesse domande sui due dispositivi
    drv = Drive(); A, B = dispositivo(b, BASE, drv), dispositivo(b, BASE, drv, 7)
    for x in (A, B): a_mano(x); x.evaluate(MOCK_CERVELLO)
    sync(A); pid = A.evaluate(CREA); sync(A); sync(B); A.evaluate(GEN, [pid, '5000', 0]); B.evaluate(GEN, [pid, '5000', 0]); ra, rb = A.evaluate(RISP, [pid, 5, True]), B.evaluate(RISP, [pid, 5, False]); ok(ra == rb, 'D3 premessa: stesse domande, stessi id', [ra[:1], rb[:1]])
    A.evaluate("id => { const d = ArchivioQuiz.quizTutti()[0].domande.find(x => x.id === id); return Stato.salva({ id: 'mq-' + id, type: 'modq', updatedAt: 0, qid: id, sk: d.sk, campi: { q: 'Corretta a mano?' }, originale: d }); }", ra[0][0])
    for x in (A, B, A, B): sync(x); x.evaluate("() => ArchivioQuiz.migra()")
    v = [x.evaluate("([pid, id]) => { const l = ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid).flatMap(r => r.domande); return [new Set(l.map(d => d.id)).size, [...new Set(l.filter(d => d.id === id).map(d => Banca.conMod(d).q))], Stato.prendi('sq-' + id).n]; }", [pid, ra[0][0]]) for x in (A, B)]
    n = A.evaluate(GEN, [pid, '', 0]); ok(v[0] == v[1] == [n['serve'], ['Corretta a mano?'], 2] and n['n'] == 0, 'D3 un id per domanda, risposte di tutti e due, la correzione vale ovunque, niente da completare', [v, n['n'], n['serve']])
    for x in (A, B): x.context.close()
    # D4 nascosta e tolta, poi rigenerate identiche in un lavoro nuovo
    drv = Drive(); A = dispositivo(b, BASE, drv); a_mano(A); A.evaluate(MOCK_CERVELLO); sync(A); pid = A.evaluate(CREA); A.evaluate(GEN, [pid, '6000', 0])
    via = A.evaluate("""async pid => { const r = ArchivioQuiz.quizTutti().find(r => r.pianoId === pid), [a, b] = r.domande.map(d => d.id); await Stato.salva({ id: 'mq-' + a, type: 'modq', updatedAt: 0, qid: a, sk: r.id, nascosta: true });
      await ArchivioQuiz.salvaQuiz({ ...r, domande: r.domande.filter(d => d.id !== b) }); await CodaQuiz.svuotaTutto(); await Stato.scritto(); return [a, b]; }""", pid)
    r = A.evaluate(GEN, [pid, '6000', 12]); fatte = ['q-drv-' + d[0] for l in r['lavori'] for d in l[2]]; ok(r['n'] > 0 and fatte and not set(via) & set(fatte), 'D4 rigenerate identiche: la nascosta e la tolta non tornano fra le pronte', [via, fatte[:3]]); A.context.close()
    # D5 un lavoro di prima: id senza dispositivo, domande per posizione
    drv = Drive(); A = dispositivo(b, BASE, drv); a_mano(A); A.evaluate(MOCK_CERVELLO); sync(A); pid = A.evaluate(CREA); prima = A.evaluate(GEN, [pid, '7000', 1])
    A.evaluate("""async () => { const db = await new Promise(k => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => k(q.result); }), tx = db.transaction('lavori', 'readwrite'), s = tx.objectStore('lavori'); await new Promise(k => { const q = s.getAll(); q.onsuccess = () => { const l = q.result[0]; s.clear();
      const v = { ...l, id: l.richiesta, risultati: l.risultati.map((x, i) => ({ ...x, id: 'cv-' + l.richiesta.slice(-8) + '-1-' + (i + 1) })) }; delete v.richiesta; s.put(v); }; tx.oncomplete = k; }); db.close(); }""")
    v = A.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.id, l.risultati.map(q => [String(q.id), q.domanda])])"); r = A.evaluate(GEN, [pid, '', 0]); l = r['lavori']
    ok(len(v) == len(l) == 1 and v[0][1] and l[0][0] == v[0][0] and l[0][2][:len(v[0][1])] == v[0][1] and len(l[0][2]) == r['serve'], 'D5 lavoro nato prima: si riprende quello, le sue domande tengono l’id', [v, [[x[0], len(x[2])] for x in l]])
    A.context.close()
    # D9 la stessa domanda in due quiz (due dispositivi): in ogni prova esce una volta sola. D10 eliminato tutto il quiz su B, rifatto su A: vive, nei due ordini
    drv = Drive(); A, B = dispositivo(b, BASE, drv), dispositivo(b, BASE, drv, 7)
    for x in (A, B): a_mano(x); x.evaluate(MOCK_CERVELLO)
    sync(A); pid = A.evaluate(CREA); sync(A); sync(B); A.evaluate(GEN, [pid, '5000', 0]); B.evaluate(GEN, [pid, '5000', 0])
    for x in (A, B, A, B): sync(x)
    v = A.evaluate("""async pid => { const l = CreaQuiz.tutti().filter(r => r.pianoId === pid), tutte = l.flatMap(r => r.domande); await caricaMotoreStudio(); await caricaChunk('simula-piano.js', () => typeof SimulaPiano !== 'undefined'); const m = ComponiQuiz.intreccia(l.map(r => r.domande), 99);
      await QuizApp.apri({ tipo: 'step', id: 'qr', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] }, 'Biologia', 'x', { id: 'qr-prova', k: 1, n: 1, titolo: 'x', tipo: 'P', problemi: false, pagine: '', quizFile: '' }, () => tutte, { titolo: 'x' });
      return [l.length, tutte.length, new Set(tutte.map(d => d.id)).size, m.length]; }""", pid); A.wait_for_selector('.qz-domanda'); t = A.inner_text('.visore'); import re; su = re.search(r'Domande · (\d+)', t)
    ok(v[0] == 2 and v[1] == 2 * v[2] and v[3] == v[2] and su and int(su[1]) == v[2], 'D9 stessa domanda in due quiz: in un cumulativo e in un quiz misto esce una volta sola', [v, t[:200]])
    for x in (A, B): x.context.close()
    for ordine in ((0, 1), (1, 0)):
        drv = Drive(); X = [dispositivo(b, BASE, drv), dispositivo(b, BASE, drv, 7)]; A, B = X
        for x in X: a_mano(x); x.evaluate(MOCK_CERVELLO)
        sync(A); pid = A.evaluate(CREA); A.evaluate(GEN, [pid, '5000', 0]); sync(A); sync(B); q = A.evaluate(Q, pid); A.evaluate("async id => { await Stato.elimina(id); await CodaQuiz.svuotaTutto(); await Stato.scritto(); }", q[0][0]); r = A.evaluate(GEN, [pid, '5000', 0])
        B.evaluate("async id => { await Stato.elimina(id); await ArchivioQuiz.migra(); await Stato.scritto(); }", q[0][0])
        for _ in range(3):
            for i in ordine: sync(X[i]); X[i].evaluate('() => ArchivioQuiz.migra()')
        d = [x.evaluate(Q, pid) for x in X]; ok(d[0] == d[1] and testi(d[0]) == testi(q) and len(d[0]) == 1, 'D10 quiz eliminato e rifatto, sync %s: le domande vivono su tutti e due' % (ordine,), [quante(q), quante(d[0]), quante(d[1])])
        for x in X: x.context.close()
    # D8 l'impronta: spazi no, testo, risposta, opzioni e argomento sì (IT ed EN)
    drv = Drive(); A = dispositivo(b, BASE, drv); a_mano(A); v = A.evaluate("""async () => { await caricaStrumentiQuiz(); const f = (u, x) => CodaQuizRunner.idDomanda({ sorgente: { id: 'S' }, specifica: { pianoId: 'P', microstep: u } }, x), q = { t: 'mcq', q: 'Quale ione entra?', o: ['Il sodio', 'Il cloro'] }, e = { t: 'fill', q: 'A tax shifts the …… curve', a: ['demand'] };
      return [f('U1', q) === f('U1', { ...q, q: ' Quale  ione entra? ' }), new Set([f('U1', q), f('U2', q), f('U1', { ...q, q: 'Quale ione esce?' }), f('U1', { ...q, o: ['Il cloro', 'Il sodio'] }), f('U1', { ...q, o: ['Il sodio', 'Il calcio'] }), f('U1', e), f('U1', { ...e, a: ['supply'] })]).size]; }"""); ok(v == [True, 7], 'D8 id dal contenuto: uguale se è la stessa domanda, diverso se cambia testo, risposta, opzioni o argomento', v); A.context.close()
    # D6 due volte la stessa richiesta, con l'id del dispositivo che cambia
    drv = Drive(); A = dispositivo(b, BASE, drv); a_mano(A); n = A.evaluate("""async () => { await caricaStrumentiQuiz(); const acc = CodaQuiz.accountAttuale(), vero = Privacy.idDispositivo; let k = 0; const o = { quantita: 5, materia: 'Biologia', argomento: 'x' }, ids = []; ids.push((await CodaQuizRunner.creaDaTesto(acc, 'Un testo di prova.', o)).id, (await CodaQuizRunner.creaDaTesto(acc, 'Un testo di prova.', o)).id);
      Privacy.idDispositivo = () => 'dev-' + k++; ids.push((await CodaQuizRunner.creaDaTesto(acc, 'Un testo di prova.', o)).id); Privacy.idDispositivo = vero; return [ids, (await CodaQuiz.lista(acc)).length]; }"""); ok(len(set(n[0])) == 1 and n[1] == 1, 'D6 stessa richiesta tre volte: un lavoro solo', n); A.context.close()
    if os.environ.get('VECCHIA_DIST'):
        s2, V = servi(os.environ['VECCHIA_DIST'])
        for giro in range(GIRI):
            for nome, basi in (('vecchia e nuova', [V, BASE]), ('nuova e vecchia', [BASE, V])):
                for ordine in ((0, 1), (1, 0)):
                    for x in controlla('D7 %s, sync %s' % (nome, ordine), b, basi, ordine, giro)[0]: x.context.close()
        s2.shutdown()
    b.close()
  srv.shutdown(); print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(bool(err))
