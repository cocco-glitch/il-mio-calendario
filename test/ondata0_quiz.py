"""Ondata 0 (06/12/2026), parte quiz e coda: U-028, U-033, U-034, G, D.
U-028  le domande importate dalla coda (q-drv-*) non sono «esercizi a numeri»: il tentativo parte con info.statiche e senza gen.
U-033  le unità di un piano entrano in coda nell'ordine del piano (creatoIl crescente), non in ordine casuale per id.
U-034  la coda dei piani prosegue da sola a foglio chiuso (CreaQuiz.proseguiPiani), e non corre se il foglio è aperto.
G      l'ultimo lotto chiede almeno 3 domande (entro il lotto adattivo) quando ne manca 1.
D      scheda del libro in Biblioteca: «Prepara i quiz dell'esame» (se un piano usa il libro) e «Crea piano» su quel libro."""
import functools, http.server, os, threading, time
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PULISCI = "() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto, .tendina-menu').forEach(x => x.remove()); document.querySelectorAll('dialog.dialogo-sfondo[open]').forEach(d => d.close()); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (typeof Stato !== 'undefined')"); pg.wait_for_timeout(300); pg.evaluate(PULISCI)

    # --- G: dimensione dell'ultimo lotto ---
    g = pg.evaluate("""async () => { await caricaStrumentiQuiz();
      const L = (fatti, cps) => ({ specifica: { quantita: 5, maxPerBatch: 5 }, risultati: Array.from({ length: fatti }, (_, i) => ({ id: 'r' + i })), revisioni: [], checkpoint: cps || [] });
      const vuoto = { richieste: 5, ottenute: 0 };
      return [CodaQuizRunner.grandezzaBatch(L(0)), CodaQuizRunner.grandezzaBatch(L(4)), CodaQuizRunner.grandezzaBatch(L(3)),
              CodaQuizRunner.grandezzaBatch(L(4, [vuoto])), CodaQuizRunner.grandezzaBatch(L(5))]; }""")
    ok(g[0] == 5, 'G: primo lotto pieno, 5 domande (%s)' % g[0])
    ok(g[1] == 3, 'G: manca 1 domanda → se ne chiedono 3, non 1 (%s)' % g[1])
    ok(g[2] == 3, 'G: mancano 2 → 3 (%s)' % g[2])
    ok(g[3] == 2, 'G: dopo un lotto vuoto il lotto adattivo (2) resta il tetto (%s)' % g[3])
    ok(g[4] == 0, 'G: quiz pieno → 0 (%s)' % g[4])

    # --- U-033: ordine del piano ---
    o = pg.evaluate("""async () => { await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale(), ora = Date.now();
      const quote = ['zeta', 'alfa', 'mu', 'beta'].map(id => ({ id, quantita: 2 }));
      const piano = { totale: 8, perMicrostep: quote };
      const ls = CodaQuiz.lavoriDaPiano(acc, { tipo: 'testo', id: 'u033', versione: 'v1' }, { materia: 'Biologia' }, piano, ora);
      const salvati = await CodaQuiz.aggiungiPiano(acc, { tipo: 'testo', id: 'u033', versione: 'v1' }, { materia: 'Biologia' }, piano, ora);
      await CodaQuiz.acquisisciLease(acc, undefined, ora + 10); const primo = await CodaQuiz.prossimo(acc, undefined, ora + 10);
      return { creati: ls.map(l => l.creatoIl - ora), micro: salvati.map(l => l.specifica.microstep), salvati: salvati.map(l => l.creatoIl - ora), primo: primo && primo.specifica.microstep }; }""")
    ok(o['creati'] == [0, 1, 2, 3], 'U-033: creatoIl crescente nell’ordine del piano (%s)' % o['creati'])
    ok(o['salvati'] == [0, 1, 2, 3] and o['micro'] == ['zeta', 'alfa', 'mu', 'beta'], 'U-033: aggiungiPiano conserva l’ordine (%s, %s)' % (o['salvati'], o['micro']))
    ok(o['primo'] == 'zeta', 'U-033: la coda parte dalla prima unità del piano, non dalla prima per id (%s)' % o['primo'])

    # --- U-034: la coda prosegue a foglio chiuso ---
    ids = pg.evaluate("""async () => { await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale();
      IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const m = mockCervello({ modello: 'mock-ok' }); IA.chiedi = (msg, fase, o) => m(msg, { ...(o || {}), fase });
      const T = s => s + ' La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
      const ids = [];
      for (const [i, t] of ['Prima unità', 'Seconda unità'].entries())
        ids.push((await CodaQuizRunner.creaDaTesto(acc, T(t), { quantita: 2, materia: 'Biologia', argomento: 'membrana ' + i, step: '3.' + (i + 1), maxPerBatch: 2 })).id);
      return ids; }""")
    STATI = "async (ids) => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return ids.map(id => { const l = L.find(x => x.id === id); return [l.stato, (l.risultati || []).length]; }); }"
    # con il foglio della coda aperto, proseguiPiani non corre (lo guida il foglio)
    pg.evaluate("() => { CodaQuizUI.apri(); }"); pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000)
    pg.evaluate("() => { window._av = 0; const a = CodaQuizRunner.avanza; CodaQuizRunner.avanza = (...x) => { window._av++; return a(...x); }; return CreaQuiz.proseguiPiani(); }")
    ok(pg.evaluate("window._av") == 0, 'U-034: con il foglio della coda aperto la ripresa in sottofondo non parte')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    ok(pg.locator('[data-coda-aperta]').count() == 0, 'U-034: il foglio della coda si chiude con Esc')
    t0, s = time.time(), None
    while time.time() - t0 < 60:
        s = pg.evaluate(STATI, ids)
        if all(x[0] == 'completato' for x in s): break
        pg.wait_for_timeout(400)
    ok(all(x == ['completato', 2] for x in s), 'U-034: a foglio chiuso le 2 unità finiscono da sole, senza tocchi (%s)' % s)
    ok(pg.evaluate("window._av") > 0, 'U-034: il lavoro l’ha fatto la ripresa in sottofondo (%d lotti)' % pg.evaluate("window._av"))
    ok(pg.get_by_text('Coda dei piani completata', exact=False).count() >= 1, 'U-034: avviso finale «Coda dei piani completata»')

    # --- U-028: domande della coda importate = statiche ---
    pg.evaluate(PULISCI)
    q = pg.evaluate("""async () => {
      const d = i => ({ id: 'q-drv-u028-' + i, t: 'mcq', lv: 2, q: 'Domanda statica numero ' + i + ' sulla membrana?', o: ['Giusta ' + i, 'Sbagliata A', 'Sbagliata B', 'Sbagliata C'], e: 'Spiegazione ' + i, r: 'p. 1', gen: true });
      await Stato.salva({ id: 'qc-u028', type: 'qcreato', updatedAt: 0, titolo: 'Quiz U-028', argomento: 'Membrana', materia: 'Biologia', creato: new Date().toISOString(), fonti: [], domande: [d(1), d(2), d(3)], scartate: 0, modelli: [] });
      CreaQuiz.apri(Stato.prendi('qc-u028')); }""")
    pg.wait_for_selector('.visore .qz-domanda', timeout=20000); pg.wait_for_timeout(400)
    r = pg.evaluate("() => { const s = Stato.tutti('quizsessione').filter(x => x.scheda && x.scheda.id === 'qc-u028').pop(); return s && { statiche: !!(s.info && s.info.statiche), gen: s.dati.domande.filter(x => x.gen).length, n: s.dati.domande.length }; }")
    ok(r and r['statiche'], 'U-028: il tentativo è registrato come domande statiche (%s)' % r)
    ok(r and r['n'] == 3 and r['gen'] == 0, 'U-028: il vecchio flag gen:true delle q-drv-* è tolto (%s)' % r)
    pg.evaluate(PULISCI)

    # --- D: scheda del libro ---
    pg.evaluate("""async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      await Stato.salva({ id: 'lib-d', type: 'libro', updatedAt: 0, nome: 'Biologia di prova', materia: 'Biologia', cartella: 'Biologia', pdf: [{ nome: 'bio.pdf', id: 'drv-lib-d', pagine: 120 }] });
      await Stato.salva({ id: 'lib-e', type: 'libro', updatedAt: 0, nome: 'Libro senza piano', materia: 'Chimica', cartella: 'Chimica', pdf: [{ nome: 'chi.pdf', id: 'drv-lib-e', pagine: 80 }] }); }""")
    piano = pg.evaluate("""async () => {
      await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined');
      const g = ymd(piuGiorni(oggi(), 40)), fin = [1,2,3,4,5,6,0].map(x => ({ giornoSettimana: x, oraInizio: '15:00', oraFine: '19:00' }));
      const v = { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
      const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '1.1 Cellula ..... 1\\n1.2 Membrana ..... 20\\n1.3 Trasporto ..... 40', materia: 'Biologia', titolo: 'Piano Biologia D' }));
      if (!r.piano) return null;
      r.piano.unita.forEach(u => { u.fileId = 'drv-lib-d'; u.nomeFile = 'bio.pdf'; });
      PianiAI.salvaPiano(r.piano); return r.piano.id; }""")
    ok(bool(piano), 'D: piano di prova sul libro (%s)' % piano)
    def apri_libro(id_):
        pg.evaluate(PULISCI); pg.evaluate("(id) => { if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }", id_); ai_libri(pg, pg.evaluate("(id) => Stato.prendi(id).nome", id_))
        pg.locator('.bib-riga', has_text=pg.evaluate("(id) => Stato.prendi(id).nome", id_)).locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    apri_libro('lib-d')
    prep = pg.locator('[data-bib=prepara]'); crea = pg.locator('[data-bib=piano]')
    ok(prep.count() == 1 and prep.is_visible() and 'Prepara la giornata' in prep.inner_text(), 'D + G-2: «Prepara la giornata» nella scheda del libro con un piano (%r)' % (prep.count() and prep.inner_text()))
    ok('Piano Biologia D' in pg.locator('.bib-dettaglio').inner_text(), 'D: la scheda nomina il piano che usa il libro')
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'D: a 360 px la scheda non scorre di lato')
    if os.environ.get('FOTO_G2'): prep.scroll_into_view_if_needed(); pg.screenshot(path=os.environ['FOTO_G2'])
    prep.click(); pg.wait_for_selector('[data-giornata]', timeout=20000)
    ok(pg.evaluate("""(id) => { const p = Studio.pkPiani().find(x => x.id === id), d = new Set(p.giorni.filter(g => g.voci.some(v => v.uid)).map(g => g.data));
      const r = [...document.querySelectorAll('[data-giornata] [data-giorno]')].map(x => x.dataset.giorno); return r.length > 0 && r.every(x => d.has(x)); }""", piano), 'G-2: si apre «Prepara la giornata» sulle giornate del piano del libro')
    pg.keyboard.press('Escape'); pg.wait_for_selector('[data-giornata]', state='detached', timeout=5000)
    apri_libro('lib-e')
    ok(pg.locator('[data-bib=prepara]').count() == 0 and 'Nessun piano usa ancora questo libro' in pg.locator('.bib-dettaglio').inner_text(), 'D: senza piano niente «Prepara», solo «Crea piano»')
    pg.locator('[data-bib=piano]').click(); pg.wait_for_selector('.foglio', timeout=10000); pg.wait_for_timeout(300)
    sel = pg.evaluate("() => { const s = document.querySelector('[aria-label=\"Libro della Biblioteca del piano\"]'); return s && (s.value || (s.querySelector('[aria-checked=true], .attivo') || {}).textContent); }")
    ok(sel in ('lib-e', 'Libro senza piano'), 'D: «Crea piano» apre il piano proprio su quel libro (%s)' % sel)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
