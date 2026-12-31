"""04/12 (Blocco A): pagine del libro senza vicoli ciechi.
- PDF SENZA etichette di pagina, numeri stampati in fondo (scarto +2) e testatine: «Estrai indice» ricava la mappa dai
  numeri stampati; i quiz dall'indice trovano le pagine; il piano usa l'indice della Biblioteca (stessi titoli).
- Libro con indice salvato ma senza mappa: il piano non rilegge più il PDF col vecchio lettore (Pianificatore.righeIndice).
- PDF senza numeri leggibili: il quiz dall'indice chiede UNA pagina del PDF, la salva come ancora e prosegue."""
import functools, http.server, os, re, threading
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(QUI, 'bib_indice.py'), encoding='utf-8').read(); ns = {}
exec(src[src.index('def pdf('):src.index('CON = pdf(')], ns); pdf = ns['pdf']
INDICE = ['Indice', 'Capitolo 1 Le cellule ..... 1', '1.1 La membrana plasmatica ..... 2', '1.2 Il nucleo ..... 4', 'Capitolo 2 Il DNA ..... 6', '2.1 Replicazione del DNA ..... 6', '2.2 Trascrizione ..... 9']
CORPO = ['Le cellule sono unita', 'La membrana plasmatica', 'membrana e trasporto', 'Il nucleo', 'nucleo e cromatina', 'Il DNA e la replicazione', 'forcella di replicazione', 'polimerasi', 'La trascrizione', 'RNA polimerasi', 'maturazione']
CON_NUMERI = pdf([['Biologia vera'], INDICE] + [['Capitolo %d  Biologia vera' % (1 if k < 6 else 2), t, 'testo di prova della pagina', str(k)] for k, t in enumerate(CORPO, 1)])
SENZA_NUMERI = pdf([['Biologia muta'], INDICE] + [[t, 'testo di prova della pagina senza numero'] for t in CORPO])

srv, _ = servi(os.path.join(QUI, '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LIBRO = """async ([id, a, indice]) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio();
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined');
  await PdfCache.conserva('locale-' + id, new Uint8Array(a), 'v1');
  await Stato.salva({ id, type: 'libro', updatedAt: 0, nome: 'Biologia ' + id, materia: 'Biologia', fonte: 'auto', mappa: null,
    ...(indice ? { indice, indicePdf: 'locale-' + id } : {}), pdf: [{ nome: id + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 13 }] }, true);
}"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 800}).new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    # 1. Estrai indice su un PDF senza etichette: mappa dai numeri stampati (pagina PDF = stampata + 2)
    pg.evaluate(LIBRO, ['bv', list(CON_NUMERI), None])
    r = pg.evaluate("""async () => { await Biblioteca.estraiIndice(Stato.prendi('bv')); const l = Stato.prendi('bv');
      return { m: l.mappa, q: l.indice.map((v, i) => FontiStudio.daIndice(l, i).intervalli.map(x => x.da + '-' + x.a).join(',')) }; }""")
    ok(r['m'] and r['m']['fonte'] == 'auto-stampati' and r['m']['tratti'][0]['pdfDa'] - r['m']['tratti'][0]['stampDa'] == 2, 'mappa dai numeri stampati, scarto +2: %s' % r['m'])
    ok(r['q'][:3] == ['4-5', '6-7', '8-10'], 'quiz dall’indice: pagine PDF dei capitoli (%s)' % r['q'])
    u = pg.evaluate("""async () => { const f = await Biblioteca.leggiFonte('locale-bv');
      return Pianificatore.unitaDaStruttura(MappaPiano.strutturaDaFonti([f])).map(x => x.titolo + ' ' + (x.pagine || []).join('-')); }""")
    ok(u[:3] == ['La membrana plasmatica 4-5', 'Il nucleo 6-7', 'Replicazione del DNA 8-10'] and u[3].startswith('Trascrizione 11'), 'piano: titoli dell’indice della Biblioteca e pagine PDF (%s)' % u)

    # 2. Indice salvato, mappa assente: il piano misura la mappa e NON usa il vecchio lettore
    pg.evaluate(LIBRO, ['bi', list(CON_NUMERI), [{'capitolo': '1.1 La membrana plasmatica', 'pagina': 2}, {'capitolo': '1.2 Il nucleo', 'pagina': 4}, {'capitolo': '2.1 Replicazione del DNA', 'pagina': 6}, {'capitolo': '2.2 Trascrizione', 'pagina': 9}]])
    r = pg.evaluate("""async () => { let vecchio = 0; const o = Pianificatore.righeIndice; Pianificatore.righeIndice = (...a) => { vecchio++; return o(...a); };
      const f = await Biblioteca.leggiFonte('locale-bi'); Pianificatore.righeIndice = o;
      return { vecchio, sintetico: f.pagine.length === 1 && !f.coda, testo: f.pagine[0], m: Stato.prendi('bi').mappa }; }""")
    ok(r['vecchio'] == 0 and r['sintetico'], 'libro con indice: il piano usa l’indice salvato, mai il vecchio lettore')
    ok(r['m'] and r['m']['tratti'][0]['pdfDa'] - r['m']['tratti'][0]['stampDa'] == 2 and '1.1 La membrana plasmatica ..... 4' in r['testo'], 'mappa misurata e salvata sul libro, pagine PDF nella fonte')

    # 3. PDF senza numeri: il quiz dall'indice chiede una pagina, la salva come ancora e va alla conferma
    pg.evaluate(LIBRO, ['bm', list(SENZA_NUMERI), [{'capitolo': '1.1 La membrana plasmatica', 'pagina': 2}, {'capitolo': '1.2 Il nucleo', 'pagina': 4}, {'capitolo': '2.1 Replicazione del DNA', 'pagina': 6}]])
    pg.evaluate("async () => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined'); QuizPiano.daLibro(Stato.prendi('bm')); }")
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Il nucleo').click()
    pg.get_by_text('A che pagina del PDF inizia?').wait_for()
    ok('p. 4 del libro' in pg.locator('dialog.dialogo-sfondo').inner_text(), 'una sola domanda, con la pagina stampata dell’argomento')
    pg.locator('dialog.dialogo-sfondo input').fill('6'); pg.get_by_role('button', name='Salva').click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
    t = pg.locator('.qp').inner_text()
    l = pg.evaluate("Stato.prendi('bm')")
    ok('Il nucleo' in t and 'pp. 6–7' in t, 'conferma con le pagine PDF ricavate dall’ancora: %s' % t.replace('\n', ' ')[:160])
    ok(l['fonte'] == 'mano' and l['ancore'] == [{'stampata': 4, 'pdf': 6}], 'ancora salvata sul libro (%s)' % l.get('ancore'))
    pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("async () => { QuizPiano.daLibro(Stato.prendi('bm')); }")
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='La membrana').click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
    ok(pg.locator('dialog.dialogo-sfondo').count() == 0 and 'pp. 4–5' in pg.locator('.qp').inner_text(), 'secondo capitolo: nessuna nuova domanda, pagine dalla stessa ancora')
    r = pg.evaluate("[pagTesto(5, 5), pagTesto(5, 8), pagTesto('5'), pagTesto('5–8'), pagTesto('3, 7–9')]")
    ok(r == ['p. 5', 'pp. 5–8', 'p. 5', 'pp. 5–8', 'pp. 3, 7–9'], 'argomento di una sola pagina: «p. 5», non «pp. 5–5» (%s)' % r)

    # 4. Intervento 3: «Automatica» senza pagine note apre l'indice filtrato sull'argomento (non il vecchio modulo)
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); QuizPiano.perArgomento('Replicazione semiconservativa del DNA'); }")
    au = pg.locator('.qp .voce-lista', has_text='Automatica'); au.wait_for()
    t = au.evaluate('e => e.textContent')   # textContent: il foglio entra con un'animazione
    ok('nell’indice' in t, 'Automatica: titolo non identico, cerca l’argomento nell’indice dei libri (%s)' % t)
    au.click(); pg.locator('.qp-vicini').wait_for()
    # 31/12 (N74.a): titolo non identico → non si sceglie da soli: il capitolo giusto primo fra i vicini, l'avviso, l'indice intero sotto
    ok(pg.locator('.qp-vicini .voce-titolo').all_inner_texts() == ['2.1 Replicazione del DNA · Biologia ' + x for x in ('bm', 'bi', 'bv')] and pg.locator('.qp-indice:not(.qp-vicini) .voce-lista').count() == 3
       and 'Non sono sicuro di quale capitolo parla di «Replicazione semiconservativa del DNA»' in pg.locator('.qp').inner_text() and pg.get_by_label('Cerca nell’indice del libro').input_value() == '' and pg.locator('.foglio', has_text='Crea un quiz').count() == 0,
       'Automatica: capitolo giusto in cima, avviso e indice intero sotto, niente modulo «Crea un quiz»')
    pg.locator('.qp-vicini .voce-lista').first.click(); pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for(); t = pg.locator('.qp').inner_text()
    ok('bm.pdf pp. 8–13' in t.replace('\n', ' '), 'toccando il primo vicino: conferma con le pagine del suo libro (%s)' % t.replace('\n', ' ')[:160])

    # 5. Intervento 5: un PDF del piano fuori dalla Biblioteca ci entra e usa lo stesso lettore d'indice (mai righeIndice sul PDF)
    r = pg.evaluate("""async (a) => { await PdfCache.conserva('locale-fuori', new Uint8Array(a), 'fuori');
      const prima = Stato.tutti('libro').length, f = await Biblioteca.leggiFonte('locale-fuori', false, undefined, undefined, 'Biologia');
      const l = Stato.tutti('libro').find(x => x.pdf.some(p => p.id === 'locale-fuori'));
      return { nuovo: Stato.tutti('libro').length - prima, indice: l && (l.indice || []).length, sintetico: f.pagine.length === 1 && !f.coda, m: l && l.mappa && l.mappa.fonte }; }""", list(CON_NUMERI))
    ok(r['nuovo'] == 1 and r['indice'] == 4 and r['sintetico'] and r['m'] == 'auto-stampati', 'PDF del piano fuori dalla Biblioteca: entra come libro, indice e mappa salvati (%s)' % r)
    # 5b. A2 (04/12): dalla scheda Indice del libro, «Quiz» su una voce va dritto alla conferma con le pagine PDF
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); vai('biblioteca'); }")
    ai_libri(pg, 'Biologia bv'); pg.locator('.bib-apri', has_text='Biologia bv').first.click()
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click()
    pg.get_by_role('button', name='Quiz su 1.2 Il nucleo').click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).wait_for()
    ok('Il nucleo' in pg.locator('.qp').inner_text() and 'pp. 6–7' in pg.locator('.qp').inner_text(), 'Indice del libro → «Quiz» → conferma in 2 tocchi (%s)' % pg.locator('.qp').inner_text().replace('\n', ' ')[:120])
    pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove())"); pg.locator('.bib-indietro').first.click()
    # 6. Simulazione studente 04/12: titoli lunghi interi, scarto della Biblioteca nel messaggio, materia scritta in «Aggiungi materiali»
    lungo = '4.2 Accoppiamento eccitazione-contrazione nel muscolo scheletrico e cardiaco'
    t = pg.evaluate("(r) => Pianificatore.unitaDaStruttura('fileId | file | pagine | titolo\\nx | x.pdf | 3-5 | ' + r).map(u => u.titolo)", lungo)
    ok(any(x.endswith('scheletrico e cardiaco') for x in t), 'titolo di %d caratteri non troncato a 60 (%s)' % (len(lungo), t))
    r = pg.evaluate("async () => (await Biblioteca.leggiFonte('locale-bv')).bib")
    ok(r == {'voci': 4, 'scarto': 2} or (r and r['scarto'] == 2), 'fonte dall’indice della Biblioteca: voci e scarto per il messaggio «Piano creato» (%s)' % r)
    pg.evaluate("() => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); Studio.pkStep = () => []; Stato.tutti('materia').forEach(m => Stato.salva({ ...m, deleted: true })); Stato.tutti('libro').forEach(l => Stato.salva({ ...l, materia: '' })); vai('biblioteca'); }")
    pg.get_by_role('button', name=re.compile('Aggiungi$')).click()
    campo = pg.locator('.foglio .campo-materia-nuova'); campo.wait_for()
    ok(campo.is_visible() and pg.get_by_role('button', name=re.compile('Dal dispositivo')).is_enabled(), 'app senza materie: la materia si scrive nel foglio, niente vicolo cieco')
    campo.fill('Fisiologia')
    with pg.expect_file_chooser() as fc: pg.get_by_role('button', name=re.compile('Dal dispositivo')).click()
    fc.value.set_files(files=[{'name': 'Fisio.pdf', 'mimeType': 'application/pdf', 'buffer': bytes(CON_NUMERI)}])
    pg.wait_for_function("() => /aggiunt/.test(document.querySelector('.foglio').innerText)", timeout=30000)
    r = pg.evaluate("() => { const m = Stato.tutti('materia').find(x => !x.deleted && x.nome === 'Fisiologia'); return { m: !!m, l: Stato.tutti('libro').some(l => !l.deleted && m && l.materia === m.codice && l.pdf.some(p => p.nome === 'Fisio.pdf')) }; }")
    ok(r == {'m': True, 'l': True}, 'materia creata dal foglio e libro aggiunto sotto di lei (%s)' % r)
    ok(not [e for e in err if 'FAIL' not in e and not e.startswith(' ')], 'nessun errore JS: %s' % err[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
