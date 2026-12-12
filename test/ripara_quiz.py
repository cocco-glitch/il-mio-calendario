"""⭐ Scarto minimo (09/12/2026, utente: «ogni domanda anche lontanamente salvabile va aggiustata»). Giri v4: 34% delle candidate
scartate, 20-25 su 33 per difetti di forma. Ora una multipla con soli difetti riparabili va ai revisori con l'elenco «correggi»: il revisore
delle correzioni restituisce i campi corretti nella STESSA chiamata (nessuna chiamata in più: la patch separata del 07/12 costava 1,38× token per
pronta, test riparazione_quiz). Il filtro ricontrolla i campi nuovi.
- A: un distrattore in inglese («The sample mean always increases») → riparato in italiano → pronta, nessuno scarto (rosso sul codice di prima).
- B: la riparazione lascia il difetto → scartata come prima.
- C: difetto di sostanza (citazione che non c'è nelle fonti) → non va ai revisori, nessuna riparazione chiesta, scartata.
- D: la corretta marcatamente più lunga → riparata accorciandola → pronta.
- F-I (stessa chiamata del revisore delle correzioni, 0 chiamate in più): «perché» falso riscritto → pronta; senza testo → sospesa;
  distrattore anch'esso corretto sostituito → pronta; corretta non sostenuta → sospesa comunque.
- J-L (09/12 notte, giro v5: 16 riparazioni su 33 ignorate): il revisore copia le chiavi dell'ingresso nei «campi_nuovi» → valgono come «opzioni» e «perche»:
  {corretta, distrattori:[{n, opzione, perche}]} (anche solo i distrattori cambiati), {corretta, opzioni: i 4 distrattori, perche: 4},
  {opzioni: 5, perche: 5 con il primo vuoto per la corretta}.
- M-N (10/12 notte, giro v6: 6 scarti su 36 per «servono 5 opzioni», gpt-oss-120b ne scrive 4): con 4 opzioni la domanda va al revisore con «correggi»,
  che aggiunge il quinto distrattore e il suo «perché» nella stessa chiamata → pronta; senza distrattore nuovo → scartata come prima.
- O-P (10/12, giudici Opus: distrattori deboli o assurdi = primo difetto delle pronte bocciate, 25/52 nel v5 e 6/7 nel v6c): il revisore delle correzioni
  segnala i distrattori deboli e li riscrive nella stessa chiamata → pronta col distrattore nuovo; senza testo nuovo resta pronta com'era (ripara, non scarta).
- Q-R (10/12, giro v6e fisica: 2 sospese su 46 «passaggi errati (Riferimento alla pagina da rimuovere.)», ma il rimando alla pagina nei passaggi
  lo chiede il prompt di scrittura): un rilievo sui passaggi che chiede solo di togliere il rimando alla pagina non sospende → pronta; un rilievo
  di sostanza sui passaggi senza passaggi nuovi → sospesa come prima. Rilievo in italiano per statistica, in inglese per biologia.
- Due materie (statistica, biologia), fonti in italiano. E: nessun errore JS.
Servizi simulati: mock del cervello (test/mock_cervello.py) con i campi nuovi del revisore scritti qui."""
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
  'Statistica': 'Il test del chi quadrato confronta frequenze osservate e attese: con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99. Le frequenze attese devono essere almeno 5 in ogni cella.',
  'Biologia': 'Le proteine di membrana trasportano ioni attraverso il doppio strato fosfolipidico. Il colesterolo si inserisce tra i fosfolipidi e riduce la fluidità della membrana alle alte temperature.',
}
RIP = r"""
window.mockRip = modo => { window._rip = null;
  const base = mockCervello({ prov: 'mock', ripara: d => { window._rip = d.correggi; const ds = d.distrattori.map(x => x.opzione);
    const it = o => /The sample/.test(o) ? 'La media del campione resta costante' : o, k = ds.findIndex(o => /The sample/.test(o));
    // 09/12 notte (giro v5, Cohere): le chiavi dell'ingresso copiate nei campi nuovi
    // 10/12 notte (giro v6, gpt-oss-120b: 6 candidate su 36 con 4 opzioni e 3 «perché»): il revisore aggiunge il distrattore mancante
    if (modo === 'quattro') return { corretta: d.corretta, distrattori: [{ n: 4, opzione: 'Dipende soltanto dal valore iniziale del sistema', perche: 'La fonte non lega il fenomeno al solo valore iniziale del sistema.' }] };
    if (modo === 'quattro-no') return {};
    if (modo === 'chiavi-cd') return { corretta: d.corretta, distrattori: [{ n: k + 1, opzione: it(ds[k]), perche: '«' + it(ds[k]) + '» è sbagliata: la media non resta costante.' }] };
    if (modo === 'chiavi-o4') return { corretta: d.corretta, opzioni: ds.map(it), perche: d.distrattori.map(x => x.perche) };
    if (modo === 'chiavi-p5') return { opzioni: [d.corretta, ...ds.map(it)], perche: ['', ...d.distrattori.map(x => x.perche)] };
    return modo === 'male' ? { opzioni: [d.corretta, ...ds] } : modo === 'lunga' ? { opzioni: ['Giusta breve', ...ds] }
      : { opzioni: [d.corretta, ...ds.map(o => /The sample/.test(o) ? 'La media del campione resta costante' : o)] }; } });
  return async (m, o) => {
    // 09/12: il revisore delle correzioni segna un «perché» falso, un distrattore anch'esso corretto o la corretta non sostenuta, con o senza il testo nuovo
    if (m[0].content.includes('revisore delle correzioni') && /^(perche|distrattore|corretta|debole|pagina)/.test(modo)) { const v = JSON.parse(m[1].content.split('\n')[1]);
      // 10/12 (giro v6e fisica): rilievo sui passaggi che chiede solo di togliere il rimando alla pagina (it/en), oppure di sostanza
      const pg = modo === 'pagina-it' ? 'Riferimento alla pagina da rimuovere.' : modo === 'pagina-en' ? 'Remove the page reference from the steps.' : modo === 'pagina-calcolo' ? 'Il calcolo del passaggio 2 è errato: il valore critico non è quello della fonte.' : '';
      return { prov: 'mock', modello: 'mock', j: { correzioni: v.map(d => ({ i: d.i, corretta_ok: modo !== 'corretta-no', passaggi_ok: !pg, problema: pg || 'da correggere',
        perche_ok: [true, modo.startsWith('perche') ? false : true, true, true], distrattori_errati: [modo.startsWith('distrattore') || modo === 'corretta-no' ? false : true, true, true, true],
        // 10/12 (giudici Opus v5/v6c: distrattori deboli o assurdi = primo difetto, 25 su 52 e 6 su 7): il revisore li segnala e li riscrive
        ...(modo.startsWith('debole') ? { distrattori_deboli: [true, false, false, false] } : {}),
        ...(modo === 'debole' ? { distrattori_nuovi: { 1: { opzione: 'Opzione plausibile riscritta', perche: 'La fonte descrive un meccanismo diverso da questo.' } } } : {}),
        ...(modo === 'perche' ? { perche_nuovi: { 2: 'Questo valore non è quello indicato dalla fonte per il caso descritto.' } } : {}),
        ...(modo === 'distrattore' || modo === 'corretta-no' ? { distrattori_nuovi: { 1: { opzione: 'Opzione sbagliata riscritta', perche: 'La fonte descrive un meccanismo diverso da questo.' } } } : {}) })) } }; }
    const r = await base(m, o);
    if (r.j && Array.isArray(r.j.domande)) r.j.domande.forEach(d => {
      if (modo === 'inglese' || modo === 'male' || modo.startsWith('chiavi')) d.o[1] = 'The sample mean always increases with time';
      if (modo.startsWith('quattro')) { d.o = d.o.slice(0, 4); d.ew = d.ew.slice(0, 3); }
      if (modo === 'lunga') d.o[0] = 'Giusta ma scritta in modo molto più lungo e dettagliato di tutte le altre opzioni, con molte parole in più';
      if (modo === 'sostanza') d.cit = [{ t: 'Questa frase non compare in nessuna delle fonti caricate per il quiz.', f: d.cit[0].f }]; });
    return r; }; };
0
"""
GIRO = """async ([modo, materia, testo]) => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const l = await CodaQuizRunner.creaDaTesto(acc, testo, { quantita: 1, materia, maxPerBatch: 1 }, 'rip-' + modo + materia);
  const chiama = mockRip(modo); let r, k = 0;
  do { r = await CodaQuizRunner.avanza(acc, 'rip', { chiama, soloLavori: [l.id] }); } while (r.esito === 'checkpoint' && ++k < 1);
  const x = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
  return { pronte: (x.risultati || []).length, o: (x.risultati || []).map(d => d.opzioni || d.o), chiesta: !!window._rip, sospese: (x.revisioni || x.sospese || []).map(s => (s.motivi || [s.motivo]).join(' · ')) }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    # 12/12: dal commit bf8d827 F è per difetto (il «perché» dei distrattori non si scrive né si rivede); qui si prova la riparazione
    # dei «perché» del braccio A, che si accende con 'sempre'. Il caso G2 prova invece il percorso per difetto.
    ctx.add_init_script("localStorage.setItem('imc-quiz-perche', 'sempre')")
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(RIP)
    for mat, testo in FONTI.items():
        a = pg.evaluate(GIRO, ['inglese', mat, testo])
        ok(a['pronte'] == 1 and a['chiesta'] and not any('The sample' in str(x) for x in a['o']), 'A (%s): distrattore in inglese riparato → pronta (%d, chiesta %s, %s)' % (mat, a['pronte'], a['chiesta'], a['sospese']))
        bm = pg.evaluate(GIRO, ['male', mat, testo])
        ok(bm['pronte'] == 0 and bm['chiesta'], 'B (%s): riparazione che lascia il difetto → scartata (%d, %s)' % (mat, bm['pronte'], bm['o']))
        c = pg.evaluate(GIRO, ['sostanza', mat, testo])
        ok(c['pronte'] == 0 and not c['chiesta'], 'C (%s): citazione assente dalle fonti → nessuna riparazione chiesta, scartata (%d, chiesta %s)' % (mat, c['pronte'], c['chiesta']))
        f = pg.evaluate(GIRO, ['perche', mat, testo])
        ok(f['pronte'] == 1, 'F (%s): «perché» falso riscritto dal revisore nella stessa chiamata → pronta (%d, %s)' % (mat, f['pronte'], f['sospese']))
        g = pg.evaluate(GIRO, ['perche-vuoto', mat, testo])
        ok(g['pronte'] == 0 and g['sospese'], 'G (%s): «perché» falso senza testo nuovo → sospesa come prima (%s)' % (mat, g['sospese']))
        pg.evaluate("localStorage.removeItem('imc-quiz-perche')"); g2 = pg.evaluate(GIRO, ['perche-vuoto', mat, testo]); pg.evaluate("localStorage.setItem('imc-quiz-perche', 'sempre')")
        ok(g2['pronte'] == 1 and not g2['sospese'], 'G2 (%s): con F per difetto il «perché» non si rivede → pronta (%d, %s)' % (mat, g2['pronte'], g2['sospese']))
        h = pg.evaluate(GIRO, ['distrattore', mat, testo])
        ok(h['pronte'] == 1 and any('Opzione sbagliata riscritta' in str(x) for x in h['o']), 'H (%s): distrattore anch\'esso corretto sostituito → pronta (%d)' % (mat, h['pronte']))
        i = pg.evaluate(GIRO, ['corretta-no', mat, testo])
        ok(i['pronte'] == 0, 'I (%s): corretta non sostenuta → sospesa anche con i testi nuovi (%d)' % (mat, i['pronte']))
        for modo in ('chiavi-cd', 'chiavi-o4', 'chiavi-p5'):
            j = pg.evaluate(GIRO, [modo, mat, testo])
            ok(j['pronte'] == 1 and j['chiesta'] and not any('The sample' in str(x) for x in j['o']) and len(j['o'][0] if j['o'] else []) == 5,
               'J-L (%s, %s): campi nuovi con le chiavi dell\'ingresso → riparata, pronta (%d, %s, %s)' % (mat, modo, j['pronte'], j['o'], j['sospese']))
        db = pg.evaluate(GIRO, ['debole', mat, testo])
        ok(db['pronte'] == 1 and any('Opzione plausibile riscritta' in str(x) for x in db['o']), 'O (%s): distrattore debole riscritto dal revisore nella stessa chiamata → pronta col distrattore nuovo (%d, %s)' % (mat, db['pronte'], db['o']))
        dv = pg.evaluate(GIRO, ['debole-vuoto', mat, testo])
        ok(dv['pronte'] == 1 and not any('Opzione plausibile riscritta' in str(x) for x in dv['o']), 'P (%s): distrattore debole senza testo nuovo → resta pronta com\'era, nessuno scarto (%d, %s)' % (mat, dv['pronte'], dv['sospese']))
        pq = pg.evaluate(GIRO, ['pagina-it' if mat == 'Statistica' else 'pagina-en', mat, testo])
        ok(pq['pronte'] == 1, 'Q (%s): rilievo sui passaggi solo per il rimando alla pagina → non sospende, pronta (%d, %s)' % (mat, pq['pronte'], pq['sospese']))
        pr = pg.evaluate(GIRO, ['pagina-calcolo', mat, testo])
        ok(pr['pronte'] == 0 and any('passaggi errati' in x for x in pr['sospese']), 'R (%s): passaggi errati nel calcolo senza passaggi nuovi → sospesa come prima (%d, %s)' % (mat, pr['pronte'], pr['sospese']))
        q4 = pg.evaluate(GIRO, ['quattro', mat, testo])
        ok(q4['pronte'] == 1 and q4['chiesta'] and q4['o'] and len(q4['o'][0]) == 5, 'M (%s): 4 opzioni → il revisore aggiunge il quinto distrattore → pronta (%d, chiesta %s, %s)' % (mat, q4['pronte'], q4['chiesta'], q4['sospese']))
        q4n = pg.evaluate(GIRO, ['quattro-no', mat, testo])
        ok(q4n['pronte'] == 0 and q4n['chiesta'], 'N (%s): 4 opzioni senza distrattore nuovo → scartata (%d, chiesta %s)' % (mat, q4n['pronte'], q4n['chiesta']))
        d = pg.evaluate(GIRO, ['lunga', mat, testo])
        ok(d['pronte'] == 1 and d['chiesta'], 'D (%s): corretta marcatamente più lunga accorciata → pronta (%d, %s)' % (mat, d['pronte'], d['sospese']))
    ok(not pagina_err, 'E: nessun errore JS (%s)' % pagina_err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
