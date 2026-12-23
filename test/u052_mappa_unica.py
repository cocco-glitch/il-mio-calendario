"""R10 U-052 I3 (11/12): una sola mappa delle pagine per libro (MappaLibro) + firma di versione U-204.
1. Fonti › Origine della pagina, «Conferma la corrispondenza» (libro di biologia, due PDF a segmenti): prima sostituiva la mappa
   misurata con UNA ancora e lasciava la fonte A, così la misura successiva del Centro la cancellava. Ora: ancora sopra la misura,
   misura conservata, fonte B; `Centro.libroDa` con una misura nuova non perde l'ancora.
2. Domanda «A che pagina del PDF inizia?» (libro di storia senza numeri leggibili): prima sovrascriveva le ancore date prima
   con una sola. Ora si sommano; il primo tratto continua all'indietro come prima.
3. U-204 (libro di fisica): la misura porta la firma dei PDF (`mappaPer`); una versione nuova del PDF la sospende (U-204 resto,
   prima restava attiva con l'avviso) e «Estrai indice» rimisura sul PDF nuovo. 360 px, nessun servizio esterno."""
import os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
ns = {}; src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
src = open(os.path.join(QUI, 'bib_indice.py'), encoding='utf-8').read(); exec(src[src.index('def pdf('):src.index('CON = pdf(')], ns); pdf = ns['pdf']
cartella = tempfile.mkdtemp(); files = [os.path.join(cartella, n) for n in ['Parte1.pdf', 'Parte2.pdf']]
brano = 'Il trasportatore cotrasloca il soluto lungo il gradiente.'
ns['pdf_libro'](files[0], {23: [brano]}); ns['pdf_libro'](files[1], {2: [brano]})
# Storia: PDF senza numeri stampati. Fisica: numeri in fondo, scarto +2 (v1) e +3 (v2, una pagina in più davanti).
STORIA = pdf([['Storia muta'], ['Indice', '1.1 La Riforma ..... 2', '2.1 Assolutismo ..... 6']] + [[t, 'testo della pagina senza numero'] for t in ['Introduzione', 'La Riforma', 'Lutero', 'Calvino', 'Controriforma', 'Assolutismo', 'Luigi XIV']])
IND_FIS = ['Indice', 'Capitolo 1 Cinematica ..... 1', '1.1 Moto rettilineo ..... 2', '1.2 Moto circolare ..... 4', 'Capitolo 2 Dinamica ..... 6', '2.1 Leggi di Newton ..... 6', '2.2 Lavoro ..... 9']
CORPO = ['Cinematica', 'Moto rettilineo', 'velocita media', 'Moto circolare', 'periodo e frequenza', 'Dinamica', 'Leggi di Newton', 'forza e massa', 'Lavoro', 'energia cinetica', 'potenza']
FIS1 = pdf([['Fisica'], IND_FIS] + [['Capitolo %d  Fisica' % (1 if k < 6 else 2), t, 'testo della pagina', str(k)] for k, t in enumerate(CORPO, 1)])
FIS2 = pdf([['Fisica'], ['Prefazione'], IND_FIS] + [['Capitolo %d  Fisica' % (1 if k < 6 else 2), t, 'testo della pagina', str(k)] for k, t in enumerate(CORPO, 1)])
STIM = {'fonte': 'auto-stampati', 'affidabilita': 'stimata', 'tratti': [{'pdfDa': 3, 'pdfA': 20, 'stampDa': 1}, {'pdfDa': 22, 'pdfA': 60, 'stampDa': 19}]}
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LIBRO = """async () => { const l = Stato.tutti('libro').find(l => l.risoluzioniStudio); return l && JSON.parse(JSON.stringify(l)); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT').new_page()
    errori = []; pg.on('pageerror', lambda e: errori.append(str(e)))
    esterne = []; pg.on('request', lambda r: esterne.append(r.url) if '/generateContent' in r.url or '/chat/completions' in r.url or 'googleapis.com/drive/' in r.url else None)
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")

    # ---------- 1. Fonti › «Conferma la corrispondenza» (biologia) ----------
    pg.evaluate("async()=>{await caricaFontiStudio();const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_label('Scegli il PDF da studiare').set_input_files(files)
    pg.wait_for_function("() => (Stato.tutti('libro').some(l=>l.pdf.length===2))")
    pg.evaluate("""async m=>{const l=Stato.tutti('libro').find(l=>l.pdf.length===2);
      Stato.salva({...l,pdf:l.pdf.map((f,i)=>({...f,segmentoDa:i?25:1})),fonte:'auto',mappa:m,
        indice:[{capitolo:'1 Membrane',pagina:1},{capitolo:'2 Energia',pagina:5},{capitolo:'3 Trasporto',pagina:23},{capitolo:'4 Appendice',pagina:30}]},true);await Stato.scritto();}""", STIM)
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("async()=>{await caricaFontiStudio();const t=trovaScheda('C-3.1.1-1');FontiStudioUI.apri(t.pk,t.m,t.micro,t.s);}")
    pg.get_by_label('File PDF degli intervalli', exact=True).select_option('Parte2.pdf')
    pg.get_by_label('Intervalli di pagine del PDF', exact=True).fill('3-4')
    pg.get_by_role('button', name='Controlla queste pagine', exact=True).click(); pg.get_by_role('button', name='Conferma queste pagine', exact=True).click()
    pg.get_by_label('Pagina PDF corrente').wait_for(); pg.get_by_text('Salvato su questo dispositivo', exact=True).wait_for()
    pg.get_by_text('Origine della pagina', exact=True).click()
    origine = pg.locator('.fonti-origine')
    origine.get_by_text('pagina stampata 24 (stimata)', exact=False).wait_for()
    origine.get_by_label('Pagina stampata di questa pagina PDF', exact=True).fill('23')
    origine.get_by_role('button', name='Conferma la corrispondenza', exact=True).click()
    origine.get_by_text('pagina stampata 23', exact=False).wait_for()
    l = pg.evaluate(LIBRO)
    ok(l['fonte'] == 'mano' and l.get('ancore') == [{'stampata': 23, 'pdf': 27}], 'Conferma: ancora B sulla pagina assoluta 27 (fonte %s, ancore %s)' % (l['fonte'], l.get('ancore')))
    ok(l.get('misurata') == STIM, 'Conferma: la misura resta in «misurata» (%s)' % l.get('misurata'))
    ok({'pdfDa': 3, 'pdfA': 20, 'stampDa': 1} in l['mappa']['tratti'] and {'pdfDa': 27, 'pdfA': 60, 'stampDa': 23} in l['mappa']['tratti'],
       'Conferma: la mappa tiene il tratto misurato prima e mette l\'ancora sopra (%s)' % l['mappa']['tratti'])
    ok('Voci dell’indice: 3 Trasporto' in origine.inner_text(), 'Origine: la pagina è legata alla voce dell’indice')
    # misura nuova dal Centro (Strumenti quiz › Fonti): l'ancora non si perde
    n = pg.evaluate("""async m => { await caricaStrumentiQuiz(); const l = Stato.tutti('libro').find(l => l.risoluzioniStudio);
      const r = Centro.libroDa(l.materia, { nome: l.nome, pdf: l.pdf.map(f => f.nome), mappa: m }, l); return [r.fonte, r.ancore, r.mappa.tratti]; }""",
      {'fonte': 'auto-etichette', 'affidabilita': 'esatta', 'tratti': [{'pdfDa': 3, 'pdfA': 60, 'stampDa': 1}]})
    ok(n[0] == 'mano' and {'pdfDa': 27, 'pdfA': 60, 'stampDa': 23} in n[2], 'Centro.libroDa con una misura nuova: l\'ancora confermata resta (%s)' % n)

    # ---------- 2. Domanda «A che pagina del PDF inizia?» (storia) ----------
    pg.evaluate("""async a => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove());
      await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
      await PdfCache.conserva('locale-sto', new Uint8Array(a), 'v1');
      Stato.salva({ id: 'mat-STO', type: 'materia', updatedAt: 0, codice: 'STO', nome: 'Storia' });
      await Stato.salva({ id: 'sto', type: 'libro', updatedAt: 0, nome: 'Storia moderna', materia: 'STO', pdf: [{ nome: 'sto.pdf', id: 'locale-sto', versione: 'v1', pagine: 9 }],
        indice: [{ capitolo: '1.1 La Riforma', pagina: 2 }, { capitolo: '2.1 Assolutismo', pagina: 6 }], indicePdf: 'locale-sto',
        fonte: 'mano', ancore: [{ stampata: 6, pdf: 8 }], mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 8, pdfA: 99999, stampDa: 6 }] } }, true);
      await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.daLibro(Stato.prendi('sto')); }""", STORIA)
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='La Riforma').click()
    pg.get_by_text('A che pagina del PDF inizia?').wait_for()
    pg.locator('dialog.dialogo-sfondo input').fill('4'); pg.get_by_role('button', name='Salva').click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
    s = pg.evaluate("Stato.prendi('sto')")
    ok(s['ancore'] == [{'stampata': 2, 'pdf': 4}, {'stampata': 6, 'pdf': 8}], 'domanda: la risposta si aggiunge alle ancore di prima (%s)' % s['ancore'])
    ok(s['mappa']['tratti'] == [{'pdfDa': 3, 'pdfA': 7, 'stampDa': 1}, {'pdfDa': 8, 'pdfA': 99999, 'stampDa': 6}], 'domanda: mappa dalle due ancore, il primo tratto all\'indietro (%s)' % s['mappa']['tratti'])
    ok('pp. 4–7' in pg.locator('.qp').inner_text(), 'Quiz dall’indice: pagine PDF di «La Riforma» fino al capitolo dopo')

    # ---------- 3. U-204: firma di versione della mappa (fisica) ----------
    r = pg.evaluate("""async a => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove());
      await PdfCache.conserva('locale-fis1', new Uint8Array(a), 'v1');
      Stato.salva({ id: 'mat-FIS', type: 'materia', updatedAt: 0, codice: 'FIS', nome: 'Fisica' });
      await Stato.salva({ id: 'fis', type: 'libro', updatedAt: 0, nome: 'Fisica generale', materia: 'FIS', fonte: 'auto', mappa: null, pdf: [{ nome: 'fisica.pdf', id: 'locale-fis1', versione: 'v1', pagine: 13 }] }, true);
      await Biblioteca.estraiIndice(Stato.prendi('fis')); const l = Stato.prendi('fis'); return [l.mappaPer, l.mappa && l.mappa.tratti[0], indiceVecchio(l)]; }""", FIS1)
    ok(r[0] == [['fisica.pdf', 'locale-fis1', 'v1']] and r[1] and r[1]['pdfDa'] - r[1]['stampDa'] == 2 and r[2] is False, 'Estrai indice: mappa misurata con la firma del PDF (%s)' % r)
    # versione nuova (stesso nome) e indice segnato come letto dopo: con la firma la mappa vecchia si vede lo stesso
    r = pg.evaluate("""async a => { await PdfCache.conserva('locale-fis2', new Uint8Array(a), 'v2');
      const l = Stato.prendi('fis'); const u = Biblioteca.unisci(l, 'fis', 'FIS', 'Fisica generale', '', { nome: 'fisica.pdf', id: 'locale-fis2', versione: 'v2', pagine: 14 }, Date.now());
      const vecchia = mappaVecchia({ ...u, mappa: l.mappa, mappaPer: l.mappaPer, indiceIl: Date.now() + 1000 });
      await Stato.salva({ ...u, indiceIl: Date.now() + 1000 }, true); const x = Stato.prendi('fis'); return [vecchia, x.mappa, x.misurata, x.indicePdf]; }""", FIS2)
    # U-204 resto (11/12): prima la mappa vecchia restava attiva con l'avviso; ora la versione nuova la sospende
    ok(r[0] is True, 'firma: la mappa presa sulla v1 risulta vecchia anche con l\'indice letto dopo (la usa la migrazione)')
    ok(r[1] is None and r[2] is None and r[3] == 'locale-fis2', 'versione nuova: mappa della v1 sospesa, l\'indice segue il file nuovo (%s)' % r)
    pg.evaluate("() => { if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }")
    ai_libri(pg, 'Fisica generale'); pg.locator('.bib-riga', has_text='Fisica generale').locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    ok('Pagine sospese' not in pg.locator('.bib-dettaglio').inner_text(), 'Biblioteca › Panoramica: nessuna ancora da riprendere (la mappa era solo misurata)')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'u052-mappa-unica-360.png'))
    r = pg.evaluate("""async () => { await Biblioteca.estraiIndice(Stato.prendi('fis')); const l = Stato.prendi('fis'); return [l.mappaPer, l.mappa.tratti[0], indiceVecchio(l)]; }""")
    ok(r[0] == [['fisica.pdf', 'locale-fis2', 'v2']] and r[1]['pdfDa'] - r[1]['stampDa'] == 3 and r[2] is False, 'Estrai di nuovo: mappa rimisurata sul PDF nuovo (scarto +3), avviso spento (%s)' % r)

    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ok(not esterne, 'nessuna chiamata ad AI o Drive (%s)' % esterne[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
