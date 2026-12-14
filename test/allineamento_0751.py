"""Allineamento v0.75.1 (06/12/2026, interventi approvati dall'utente dopo l'Ondata 0).
1  pillola «Coda in corso · N/M» mentre la coda dei piani lavora da sola; toccandola si apre il foglio della coda.
2  testo della coda: continua anche a foglio chiuso.
3  «Usato da» e il riquadro «Studio» del libro: un solo calcolo dei piani.
4  una sola costante di lotto (LOTTO_DOMANDE) per Crea quiz e coda.
6  ridisegno in sottofondo: il campo in cui si scrive tiene testo, fuoco e cursore; i pannelli aperti restano aperti;
   il generatore «van 't Hoff» non restituisce più null con glucosio e NaCl."""
import functools, http.server, os, threading, time
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PULISCI = "() => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto, .tendina-menu').forEach(x => x.remove()); document.querySelectorAll('dialog.dialogo-sfondo[open]').forEach(d => d.close()); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("typeof Stato !== 'undefined'"); pg.wait_for_timeout(300); pg.evaluate(PULISCI)

    # --- 1 e 2: pillola della coda in sottofondo, testo della coda ---
    ids = pg.evaluate("""async () => { await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto(); const acc = CodaQuiz.accountAttuale();
      IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const m = mockCervello({ modello: 'mock-ok' });
      IA.chiedi = async (msg, fase, o) => { await new Promise(z => setTimeout(z, 250)); return m(msg, { ...(o || {}), fase }); };
      const T = s => s + ' La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
      const ids = [];
      for (const [i, t] of ['Prima unità', 'Seconda unità'].entries())
        ids.push((await CodaQuizRunner.creaDaTesto(acc, T(t), { quantita: 2, materia: 'Biologia', argomento: 'membrana ' + i, step: '3.' + (i + 1), maxPerBatch: 2 })).id);
      void CreaQuiz.proseguiPiani(); return ids; }""")
    pill = pg.locator('[data-coda-sottofondo]')
    pill.wait_for(timeout=10000)
    ok('Coda in corso' in pill.inner_text() and '/2 unità' in pill.inner_text(), '1: pillola «Coda in corso · N/2 unità» mentre la coda lavora da sola (%s)' % pill.inner_text())
    ok(pill.get_attribute('aria-label') and 'Tocca per aprire la coda' in pill.get_attribute('aria-label'), '1: la pillola dice che si tocca per aprire la coda')
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), '1: a 360 px la pillola non fa scorrere la pagina')
    pill.click(); pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000)
    ok(pg.locator('[data-coda-sottofondo]').count() == 0 and pg.locator('[data-coda-aperta]').count() == 1, '1: toccata la pillola, si apre il foglio della coda e la pillola sparisce')
    ok('anche a foglio chiuso' in pg.locator('.foglio').inner_text(), '2: il foglio dice che la coda continua anche a foglio chiuso')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    STATI = "async (ids) => { const L = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return ids.map(id => (L.find(x => x.id === id) || {}).stato); }"
    t0 = time.time(); s = None
    while time.time() - t0 < 60:
        s = pg.evaluate(STATI, ids)
        if all(x == 'completato' for x in s): break
        pg.wait_for_timeout(400)
    pg.wait_for_timeout(300)
    ok(all(x == 'completato' for x in s) and pg.locator('[data-coda-sottofondo]').count() == 0, '1: a coda finita la pillola sparisce (%s)' % s)

    # --- 4: una sola costante di lotto ---
    c = pg.evaluate("""async () => { const acc = CodaQuiz.accountAttuale();
      const l = await CodaQuizRunner.creaDaTesto(acc, 'La mitosi comprende profase, metafase, anafase e telofase; la citodieresi divide il citoplasma.', { quantita: 12, materia: 'Biologia' });
      return [LOTTO_DOMANDE, l.specifica.maxPerBatch]; }""")
    ok(c == [6, 6], '4: LOTTO_DOMANDE = 6 (il valore che costa meno in quiz_venti) ed è il lotto predefinito della coda (%s)' % c)

    # --- 3: «Usato da» e «Studio» con un solo calcolo ---
    pg.evaluate(PULISCI)
    pg.evaluate("""async () => { await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      await Stato.salva({ id: 'lib-u', type: 'libro', updatedAt: 0, nome: 'Fisiologia di prova', materia: 'Biologia', cartella: 'Biologia', pdf: [{ nome: 'fisio.pdf', id: 'drv-lib-u', pagine: 300 }] });
      const g = ymd(piuGiorni(oggi(), 40)), fin = [1,2,3,4,5,6,0].map(x => ({ giornoSettimana: x, oraInizio: '15:00', oraFine: '19:00' }));
      const v = { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: ['drv-lib-u'], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
      const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '1.1 Cuore ..... 1\\n1.2 Rene ..... 50', materia: 'Biologia', titolo: 'Piano Fisiologia' }));
      r.piano.vincoliAI = { ...(r.piano.vincoliAI || {}), sorgentiDriveIds: ['drv-lib-u'] }; r.piano.unita.forEach(u => { delete u.fileId; });   // legato al libro solo dalle sorgenti
      PianiAI.salvaPiano(r.piano);
      if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }""")
    pg.wait_for_selector('.bib-riga'); pg.locator('.bib-riga', has_text='Fisiologia di prova').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    studio = pg.locator('.bib-scheda', has_text='Studio').first.inner_text()
    usato = pg.locator('.bib-scheda', has_text='Usato da').first.inner_text()
    ok('Piano Fisiologia' in studio and pg.locator('[data-bib=prepara]').count() == 1, '3: il riquadro «Studio» trova il piano anche se le unità non hanno fileId (%s)' % studio.replace('\n', ' | '))
    ok('1 elemento salvato' in usato or 'elementi salvati' in usato, '3: «Usato da» conta lo stesso piano (%s)' % usato.replace('\n', ' | '))

    # --- 6a: il campo in cui si scrive sopravvive al ridisegno ---
    pg.evaluate(PULISCI); pg.evaluate("UI.q = ''; vai('cerca')"); pg.wait_for_selector('input.rapido')
    pg.locator('input.rapido').click(); pg.keyboard.type('osm')
    pg.evaluate("Stato.salva({ id: 'nota-ridisegno', type: 'nota', updatedAt: 0, titolo: 'x', testo: 'y', tag: [] }); 0"); pg.wait_for_timeout(150)
    pg.keyboard.type('osi')
    f = pg.evaluate("() => { const e = document.activeElement; return [e && e.classList.contains('rapido'), e && e.value, UI.q, e && e.selectionStart]; }")
    ok(f == [True, 'osmosi', 'osmosi', 6], '6: un salvataggio in sottofondo a metà scrittura non toglie fuoco né lettere (%s)' % f)

    # --- 6b: un pannello aperto resta aperto al ridisegno (la matrice dei concetti, come nel test «matrice») ---
    pg.evaluate(PULISCI)
    pg.evaluate("""async () => { await caricaMotoreStudio(); const sk = 'C-3.1.1-1', B = await Banca.carica(3), et = Concetti.etichette(B.schede[sk].focus);
      const m = Concetti.aggiorna(undefined, { id: 'mem-con-ridisegno', chiave: Concetti.chiave(sk, et[0]), sk, etichetta: et[0], ripiego: false, nEt: et.length },
        [{ ok: false }, { ok: false }], ymd(new Date())); Stato.salva(m, true); UI.studioVista = 'statistiche'; vai('studio'); }""")
    pg.wait_for_selector('.pad-scheda', timeout=10000)
    pg.locator('.pad-scheda').first.locator('summary').click(); pg.wait_for_selector('.pad-matrice', timeout=10000)
    pg.evaluate("Stato.salva({ id: 'nota-ridisegno', type: 'nota', updatedAt: 0, titolo: 'x2', testo: 'y', tag: [] }); 0"); pg.wait_for_timeout(300)
    ok(pg.locator('details.pad-scheda[open]').count() == 1, '6: dopo un salvataggio in sottofondo il pannello aperto resta aperto (%d aperti)' % pg.locator('details.pad-scheda[open]').count())
    ok(pg.locator('.pad-matrice').first.is_visible(), '6: la matrice dei concetti è ancora visibile')

    # --- 6c: generatore van 't Hoff con glucosio e NaCl ---
    pg.evaluate("EserciziGen.carica()")   # 14/12: modelli nel chunk esercizi.js
    g = pg.evaluate("""() => { const M = Generatori.MODELLI.find(x => x.id === 'c-vanthoff'), r = Math.random, out = [];
      try { for (const k of [0.99, 0.01]) { Math.random = () => k; const d = Generatori.genera(M); out.push(d ? [d.o.length, new Set(d.o).size] : null); } } finally { Math.random = r; }
      return out; }""")
    ok(g == [[5, 5], [5, 5]], '6: van \'t Hoff con glucosio (i = 1) e NaCl (i = 2): 5 opzioni diverse, mai null (%s)' % g)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
