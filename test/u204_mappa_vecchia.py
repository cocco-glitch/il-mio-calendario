"""R10 U-204 resto (11/12): una versione nuova di un PDF lasciava la mappa delle pagine della vecchia. Lettore, foglio Quiz
del piano e Centro la usavano (pagine sbagliate senza avviso), e le ancore messe a mano sulla vecchia restavano sopra la
misura nuova. Ora la mappa di una versione che non c'è più è SOSPESA (MappaLibro.sospendi): chi la usa rimisura o chiede,
le ancore restano da riprendere (Biblioteca › Panoramica: «Riprendi» / «Scarta»), e si riprendono da sole se la misura
nuova è uguale a quella vecchia (stessa numerazione: PDF annotato, refuso corretto).
1. Fisica (italiano, numerazione cambiata: una pagina in più davanti), versione nuova da «Aggiungi»: lettore senza le pagine
   stampate vecchie, Quiz › Dall'indice rimisura (+3, non +2), l'ancora resta sospesa, «Scarta» la toglie.
2. Cell Biology (inglese, stessa numerazione): «Estrai indice» rimisura, l'ancora torna da sola.
3. Storia (record di prima, senza firma): la migrazione all'avvio sospende la mappa; «Riprendi» rimette l'ancora.
4. Chimica, «Collega o aggiorna i PDF da Drive» (Studia › fonti) con byte nuovi: versione precedente conservata, mappa vecchia
   sospesa, misura nuova dalle etichette (prima scriveva la mappa a mano, senza misura né firma).
Allineamento (11/12): la sospensione toglie anche prova a 3 pagine e `pagineMano` (1, 5); il foglio Quiz tiene la misura in
memoria per versione del PDF (2, Economia); Centro › ⚙️ Pagine dice delle pagine sospese e rimanda alla Biblioteca (3, Ottica).
360 px; servizi simulati: solo il download da Drive (route di Playwright); nessuna AI."""
import os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
srv.RequestHandlerClass.log_message = lambda *a: None
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
ns = {}; src = open(os.path.join(QUI, 'bib_indice.py'), encoding='utf-8').read(); exec(src[src.index('def pdf('):src.index('CON = pdf(')], ns); pdf = ns['pdf']
src = open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8').read(); exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
MAN = os.path.join(tempfile.mkdtemp(), 'Manuale.pdf'); ns['pdf_libro'](MAN); MANUALE = open(MAN, 'rb').read()

IND_FIS = ['Indice', 'Capitolo 1 Cinematica ..... 1', '1.1 Moto rettilineo ..... 2', '1.2 Moto circolare ..... 4', 'Capitolo 2 Dinamica ..... 6', '2.1 Leggi di Newton ..... 6', '2.2 Lavoro ..... 9']
CORPO = ['Cinematica', 'Moto rettilineo', 'velocita media', 'Moto circolare', 'periodo e frequenza', 'Dinamica', 'Leggi di Newton', 'forza e massa', 'Lavoro', 'energia cinetica', 'potenza']
FIS1 = pdf([['Fisica'], IND_FIS] + [['Capitolo %d  Fisica' % (1 if k < 6 else 2), t, 'testo della pagina', str(k)] for k, t in enumerate(CORPO, 1)])
FIS2 = pdf([['Fisica'], ['Prefazione'], IND_FIS] + [['Capitolo %d  Fisica' % (1 if k < 6 else 2), t, 'testo della pagina', str(k)] for k, t in enumerate(CORPO, 1)])
IND_BIO = ['Contents', 'Chapter 1 Cells ..... 1', '1.1 The plasma membrane ..... 2', '1.2 The nucleus ..... 4', 'Chapter 2 Genetics ..... 6', '2.1 DNA replication ..... 6', '2.2 Transcription ..... 9']
BCORPO = ['Cells', 'The plasma membrane', 'lipid bilayer', 'The nucleus', 'nuclear envelope', 'Genetics', 'DNA replication', 'helicase', 'Transcription', 'RNA polymerase', 'promoter']
BIO1 = pdf([['Cell Biology'], IND_BIO] + [['Chapter %d  Cell Biology' % (1 if k < 6 else 2), t, 'page text', str(k)] for k, t in enumerate(BCORPO, 1)])
BIO2 = pdf([['Cell Biology'], IND_BIO] + [['Chapter %d  Cell Biology' % (1 if k < 6 else 2), t, 'page text, second printing', str(k)] for k, t in enumerate(BCORPO, 1)])
ANC = {'stampata': 9, 'pdf': 11}
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# libro misurato sulla v1 + un'ancora a mano; poi la v2 arriva da «Aggiungi» (dispositivo, stesso nome, «È una nuova versione»)
PREPARA = """async ([id, mat, nome, file, a, b, anc]) => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove());
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
  await caricaChunk('biblioteca-ui.js', () => typeof BibliotecaUI !== 'undefined');
  const v1 = await BibliotecaUI.daDispositivo([new File([new Uint8Array(a)], file)], mat, '', () => true, { id, nome, materia: mat });
  await Biblioteca.estraiIndice(Stato.prendi(id));
  const m = Stato.prendi(id); await Stato.salva({ ...MappaLibro.conAncore(m, anc), prova: { quando: '2026-12-10', ok: 3, tot: 3 }, pagineMano: { '1.1': { incluse: [5] } } });
  const prima = JSON.parse(JSON.stringify(Stato.prendi(id)));
  await BibliotecaUI.daDispositivo([new File([new Uint8Array(b)], file)], mat, '', () => true, { id, nome, materia: mat });
  return [prima, JSON.parse(JSON.stringify(Stato.prendi(id))), indiceVecchio(Stato.prendi(id))]; }"""
scarto = lambda l: l and l.get('mappa') and l['mappa']['tratti'] and l['mappa']['tratti'][0]['pdfDa'] - int(l['mappa']['tratti'][0]['stampDa'])

def panoramica(pg, nome):
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }")
    ai_libri(pg, nome); pg.locator('.bib-riga', has_text=nome).locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    return pg.locator('.bib-dettaglio')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT')
    pg = ctx.new_page(); errori = []; pg.on('pageerror', lambda e: errori.append(str(e)))
    esterne = []; pg.on('request', lambda r: esterne.append(r.url) if '/generateContent' in r.url or '/chat/completions' in r.url else None)
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate("""() => { Stato.salva({ id: 'mat-FIS', type: 'materia', updatedAt: 0, codice: 'FIS', nome: 'Fisica' });
      Stato.salva({ id: 'mat-BIO', type: 'materia', updatedAt: 0, codice: 'BIO', nome: 'Cell biology' });
      Stato.salva({ id: 'mat-STO', type: 'materia', updatedAt: 0, codice: 'STO', nome: 'Storia' }); }""")

    # ---------- 1. Fisica: numerazione cambiata ----------
    prima, dopo, vecchio = pg.evaluate(PREPARA, ['fis', 'FIS', 'Fisica generale', 'fisica.pdf', FIS1, FIS2, ANC])
    ok(scarto(prima) == 2 and prima.get('ancore') == [ANC], 'v1: misura (+2) e ancora a mano (%s, %s)' % (scarto(prima), prima.get('ancore')))
    ok(len(dopo['pdf']) == 1 and len(dopo['pdf'][0].get('precedenti') or []) == 1, 'v2 da «Aggiungi»: un PDF, la v1 tra le precedenti')
    ok(dopo.get('mappa') is None and not dopo.get('ancore') and not dopo.get('misurata'), 'v2: la mappa della v1 è sospesa, niente misura né ancore attive (%s)' % ((dopo.get('mappa') or {}).get('tratti'),))
    ok((dopo.get('sospesa') or {}).get('ancore') == [ANC], 'v2: l’ancora a mano resta da riprendere (%s)' % dopo.get('sospesa'))
    ok(vecchio is True, 'v2: l’indice della v1 resta segnato da ricontrollare')
    ok(prima.get('prova') and 'prova' not in dopo and 'pagineMano' not in dopo, 'allineamento 1 e 5: prova a 3 pagine e pagine corrette per microstep della v1 tolte (%s)' % [k for k in ('prova', 'pagineMano') if k in dopo])
    # lettore: niente «· p. N» presi dalla v1
    t = pg.evaluate("""async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); const l = Stato.prendi('fis');
      await Lettore.apri(l, l.pdf[0], 6); for (let i = 0; i < 50 && !/\\//.test((document.querySelector('.pdf-num') || {}).textContent || ''); i++) await new Promise(r => setTimeout(r, 100));
      const t = document.querySelector('.pdf-num').textContent; document.querySelectorAll('.visore').forEach(x => x.remove()); return t; }""")
    ok(t.startswith('6 / 14') and 'p. 4' not in t, 'Lettore sulla v2: nessuna pagina stampata della v1 (%r)' % t)
    # foglio Quiz › Dall'indice: rimisura sulla v2 (+3) invece di usare la v1 (+2)
    pg.evaluate("""async () => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.daLibro(Stato.prendi('fis')); }""")
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Moto circolare').click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
    l = pg.evaluate("Stato.prendi('fis')")
    ok(scarto(l) == 3 and 'pp. 7' in pg.locator('.qp').inner_text(), 'Quiz › Dall’indice: «Moto circolare» (p. 4) alla pagina PDF 7 della v2 (scarto %s)' % scarto(l))
    ok(l.get('mappaPer') == [['fisica.pdf', l['pdf'][0]['id'], l['pdf'][0]['versione']]], 'misura nuova firmata con la v2')
    ok((l.get('sospesa') or {}).get('ancore') == [ANC] and not l.get('ancore'), 'numerazione diversa: l’ancora della v1 resta sospesa, non sopra la misura nuova')
    d = panoramica(pg, 'Fisica generale')
    ok('confermata a mano sulla versione precedente' in d.inner_text(), 'Panoramica: la pagina sospesa è detta')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'u204-mappa-sospesa-360.png'))
    d.get_by_role('button', name='Scarta', exact=True).click()
    ok('Scartare le pagine sospese?' in pg.locator('dialog').inner_text(), '«Scarta» chiede conferma'); pg.locator('dialog').get_by_role('button', name='Scarta', exact=True).click(position={'x': 10, 'y': 10})
    pg.wait_for_function("() => (!Stato.prendi('fis').sospesa)")
    ok('confermata a mano' not in panoramica(pg, 'Fisica generale').inner_text() and scarto(pg.evaluate("Stato.prendi('fis')")) == 3, '«Scarta»: niente più ancore sospese, la misura della v2 resta')

    # ---------- 2. Cell Biology (inglese): stessa numerazione ----------
    prima, dopo, _ = pg.evaluate(PREPARA, ['bio', 'BIO', 'Cell Biology', 'cell.pdf', BIO1, BIO2, ANC])
    ok(scarto(prima) == 2 and dopo.get('mappa') is None and (dopo.get('sospesa') or {}).get('ancore') == [ANC], 'Cell Biology v2: mappa sospesa con l’ancora (%s)' % dopo.get('sospesa'))
    l = pg.evaluate("async () => { await Biblioteca.estraiIndice(Stato.prendi('bio')); return Stato.prendi('bio'); }")
    ok(scarto(l) == 2 and l.get('ancore') == [ANC] and not l.get('sospesa'), 'stessa numerazione: «Estrai indice» rimisura e l’ancora torna da sola (%s, %s)' % (l.get('ancore'), l.get('sospesa')))
    ok({'pdfDa': 11, 'pdfA': 13, 'stampDa': 9} in l['mappa']['tratti'] or any(x['pdfDa'] == 11 and x['stampDa'] == 9 for x in l['mappa']['tratti']), 'l’ancora è di nuovo nella mappa')

    # ---------- 3. Storia: record di prima, senza firma ----------
    pg.evaluate("""async () => { const ieri = Date.now() - 864e5;
      await Stato.salva({ id: 'sto', type: 'libro', updatedAt: 0, nome: 'Storia moderna', materia: 'STO', fonte: 'mano', ancore: [{ stampata: 6, pdf: 8 }],
        mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 8, pdfA: 99999, stampDa: 6 }] }, indice: [{ capitolo: '1 Riforma', pagina: 2 }], indiceIl: ieri,
        pdf: [{ nome: 'storia.pdf', id: 'locale-sto2', versione: 'w2', precedenti: [{ id: 'locale-sto1', versione: 'w1', quando: Date.now() }] }] }, true); await Stato.scritto(); }""")
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (Stato.prendi('sto') && !Stato.prendi('sto').mappa)", timeout=8000)
    s = pg.evaluate("Stato.prendi('sto')")
    ok(s.get('mappa') is None and (s.get('sospesa') or {}).get('ancore') == [{'stampata': 6, 'pdf': 8}], 'migrazione all’avvio: la mappa di prima della versione nuova è sospesa (%s)' % s.get('sospesa'))
    d = panoramica(pg, 'Storia moderna')
    d.get_by_role('button', name='Riprendi', exact=True).click()
    pg.wait_for_function("() => (!Stato.prendi('sto').sospesa)")
    s = pg.evaluate("Stato.prendi('sto')")
    a8 = [t['stampDa'] + 8 - t['pdfDa'] for t in s['mappa']['tratti'] if t['pdfDa'] <= 8 <= t['pdfA']] if s.get('mappa') else []
    ok(s.get('ancore') == [{'stampata': 6, 'pdf': 8}] and a8 == [6] and s.get('mappaPer') == [['storia.pdf', 'locale-sto2', 'w2']],
       '«Riprendi»: l’ancora torna nella mappa, firmata con la versione di adesso (%s)' % s.get('mappaPer'))
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(600)
    ok(pg.evaluate("!!Stato.prendi('sto').mappa && !Stato.prendi('sto').sospesa"), 'riavvio: la migrazione non la sospende di nuovo')

    # ---------- 4. Chimica: «Collega o aggiorna i PDF da Drive» con byte nuovi ----------
    scaricati = []
    pg.route('https://www.googleapis.com/drive/v3/files/drive-chim?alt=media', lambda r: (scaricati.append(1), r.fulfill(status=200, content_type='application/pdf', body=MANUALE)))
    pg.evaluate("""async () => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); await caricaFontiStudio();
      Drive.cerca = async () => [{ id: 'drive-chim', name: 'Manuale.pdf', modifiedTime: 'r9' }]; Drive.firma = (u, o) => fetch(u, o);
      const l = { id: FontiStudio.idLibro('Chimica', 'Manuale'), type: 'libro', updatedAt: 0, nome: 'Manuale', materia: 'Chimica', fonte: 'mano',
        pdf: [{ nome: 'Manuale.pdf', id: 'drive-chim', versione: 'vecchia', pagine: 24 }],
        misurata: { fonte: 'auto-stampati', affidabilita: 'stimata', tratti: [{ pdfDa: 3, pdfA: 24, stampDa: 1 }] }, mappaPer: [['Manuale.pdf', 'drive-chim', 'vecchia']],
        ancore: [{ stampata: 10, pdf: 13 }], mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 3, pdfA: 12, stampDa: 1 }, { pdfDa: 13, pdfA: 24, stampDa: 10 }] } };
      await Stato.salva(l, true); const t = trovaScheda('C-3.1.1-1'); FontiStudioUI.apri(t.pk, t.m, t.micro, t.s, { libro: l.id }); }""")
    pg.get_by_role('button', name='Collega o aggiorna i PDF da Drive', exact=True).click()
    pg.wait_for_function("() => ((Stato.tutti('libro').find(l => l.nome === 'Manuale') || {}).pdf || [{}])[0].driveModificato === 'r9'")
    c = pg.evaluate("Stato.tutti('libro').find(l => l.nome === 'Manuale')")
    v = c['pdf'][0]
    ok(len(scaricati) == 1 and len(v['versione']) == 64 and (v.get('precedenti') or [{}])[0].get('versione') == 'vecchia', 'Drive: versione nuova dai byte, la vecchia tra le precedenti (%s)' % (v.get('precedenti'),))
    ok(c.get('misurata') and c['misurata']['fonte'] == 'auto-etichette' and c.get('mappaPer') == [['Manuale.pdf', 'drive-chim', v['versione']]], 'Drive: misura nuova dalle etichette, firmata con la versione nuova (%s)' % c.get('mappaPer'))
    ok((c.get('sospesa') or {}).get('ancore') == [{'stampata': 10, 'pdf': 13}] and not c.get('ancore') and not any(x['pdfDa'] == 13 and x['stampDa'] == 10 for x in c['mappa']['tratti']),
       'Drive: l’ancora della versione vecchia è sospesa, non sopra la misura nuova (%s)' % c['mappa']['tratti'])

    # ---------- allineamento 2: foglio Quiz › «Scelgo io le pagine», misura in memoria per versione (Economia) ----------
    QP = """async () => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.daLibro(Stato.prendi('eco')); }"""
    def nota_pagine():
        pg.evaluate(QP); pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine').click()
        pg.wait_for_function("() => ([...document.querySelectorAll('.qp .tenue.piccolo')].some(x => /^Pagine (stampate|del PDF)/.test(x.textContent)))")
        return pg.evaluate("[...document.querySelectorAll('.qp .tenue.piccolo')].map(x => x.textContent).find(t => /^Pagine (stampate|del PDF)/.test(t))")
    pg.evaluate("""async ([a, b]) => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
      Stato.salva({ id: 'mat-ECO', type: 'materia', updatedAt: 0, codice: 'ECO', nome: 'Economia' });
      await PdfCache.conserva('locale-eco1', new Uint8Array(a), 'e1'); await PdfCache.conserva('locale-eco2', new Uint8Array(b), 'e2');
      await Stato.salva({ id: 'eco', type: 'libro', updatedAt: 0, nome: 'Macroeconomia', materia: 'ECO', fonte: 'auto', mappa: null, pdf: [{ nome: 'macro.pdf', id: 'locale-eco1', versione: 'e1', pagine: 24 }] }, true); }""", [list(MANUALE), FIS1])
    n1 = nota_pagine()
    pg.evaluate("async b => { const l = Stato.prendi('eco'); await Stato.salva(Biblioteca.unisci(l, 'eco', 'ECO', 'Macroeconomia', '', { nome: 'macro.pdf', id: 'locale-eco2', versione: 'e2', pagine: 13 }, Date.now()), true); }", FIS1)
    n2 = nota_pagine()
    ok(n1 == 'Pagine stampate sul libro.' and n2 == 'Pagine del PDF (mappa del libro non pronta).', 'Quiz › Scelgo io le pagine: la v1 con i numeri, la v2 senza (prima la misura della v1 restava in memoria) (%r → %r)' % (n1, n2))

    # ---------- allineamento 3: Centro › Fonti › ⚙️ Pagine dice delle pagine sospese (Ottica, fisica) ----------
    OTT = os.path.join(tempfile.mkdtemp(), 'Ottica.pdf'); open(OTT, 'wb').write(bytes(FIS1))
    pg.evaluate("""async () => { document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); await caricaStrumentiQuiz(); const id = Centro.idLibro('Fisica', 'Ottica');
      await Stato.salva({ id, type: 'libro', updatedAt: 0, nome: 'Ottica', materia: 'Fisica', fonte: 'mano', mappa: null, misurata: null, pdf: [{ nome: 'Ottica.pdf' }], indice: [{ capitolo: '1 Rifrazione', pagina: 3 }, { capitolo: '2 Lenti sottili', pagina: 9 }],
        sospesa: { misurata: null, ancore: [{ stampata: 3, pdf: 5 }, { stampata: 9, pdf: 11 }] } }, true);
      const r = StrumentiQuiz.raccoltaFonti(() => 'Fisica'); r.el.id = 'prova-fonti'; document.querySelector('main, .contenuto, body').prepend(r.el); }""")
    pg.locator('#prova-fonti').get_by_label('Scegli i PDF del libro da misurare').set_input_files(OTT)
    pg.locator('#prova-fonti').get_by_role('button', name='Pagine di Ottica: fonte, ancore, indice e prova').click()
    pg.wait_for_selector('.foglio')
    t = pg.evaluate("(document.querySelector('.foglio [data-sospese]') || {}).textContent || ''")
    ok('2 pagine confermate sulla versione precedente del PDF sono sospese' in t and 'Biblioteca' in t, 'Centro › ⚙️ Pagine: le pagine sospese sono dette, con il rimando alla Biblioteca (%r)' % t)
    ok(pg.evaluate("!!(Stato.tutti('libro').find(l => l.nome === 'Ottica') || {}).sospesa"), 'aprire il foglio non cancella le pagine sospese')
    ci = pg.evaluate("(document.querySelector('.foglio textarea[aria-label^=\"Incolla qui l’indice\"]') || {}).value || ''")
    ok('1 Rifrazione ..... 3' in ci and '2 Lenti sottili ..... 9' in ci, '17/12 allineamento: ⚙️ Pagine › C mostra l’indice già mappato in Biblioteca, da correggere (%r)' % ci[:60])

    ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '360 px: niente scorrimento orizzontale')
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ok(not esterne, 'nessuna chiamata ad AI (%s)' % esterne[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
