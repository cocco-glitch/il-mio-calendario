"""04/12: «Estrai indice» nella scheda Indice di un libro della Biblioteca. Legge le pagine d'indice del PDF e salva
gli argomenti sul libro (pronti per quiz, piani e lettore); «Estrai di nuovo» con «Annulla»; PDF senza indice = messaggio chiaro.
A 360 la scheda non scorre di lato. Screenshot in test/artifacts/bib-indice-360.png."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri, disco

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
os.makedirs('test/artifacts', exist_ok=True)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)

def pdf(pagine):
    """PDF minimo: una pagina per elenco di righe (Helvetica 14, una riga ogni 20 punti)."""
    n = len(pagine); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, righe in enumerate(pagine):
        flusso = ' '.join('BT /F1 14 Tf 72 %d Td (%s) Tj ET' % (720 - 20 * k, r) for k, r in enumerate(righe))
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)

CON = pdf([['Biologia di prova'], ['Indice', 'Capitolo 1 Le cellule ..... 1', '1.1 La membrana plasmatica ..... 2', '1.2 Il nucleo ..... 3', 'Capitolo 2 Il DNA ..... 4', '2.1 Replicazione del DNA ..... 4', '2.2 Trascrizione ..... 5'],
           ['Le cellule'], ['La membrana'], ['Il DNA'], ['Replicazione']])
SENZA = pdf([['Dispensa'], ['Solo testo senza indice'], ['Altra pagina']])
PREPARA = """async ([a, b]) => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  await PdfCache.conserva('locale-bi1', new Uint8Array(a), 'v1'); await PdfCache.conserva('locale-bi2', new Uint8Array(b), 'v1');
  Stato.salva({ id: 'bi1', type: 'libro', updatedAt: 0, nome: 'Biologia di prova', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Biologia.pdf', id: 'locale-bi1', versione: 'v1', pagine: 6 }] }, true);
  Stato.salva({ id: 'bi2', type: 'libro', updatedAt: 0, nome: 'Dispensa', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Dispensa.pdf', id: 'locale-bi2', versione: 'v1', pagine: 3 }] }, true);
  vai('biblioteca'); }"""
VOCI = "(id) => (Stato.prendi(id).indice || []).map(v => v.capitolo + ' → ' + v.pagina)"
MENU = '.bib-indice-menu'

def apri_indice(pg, nome, estrai=True):
    if pg.locator('.bib-indietro').count(): pg.locator('.bib-indietro').first.click(); pg.wait_for_timeout(200)
    ai_libri(pg, nome); pg.locator('.bib-apri', has_text=nome).first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('.bib-estrai, .bib-indice-menu')

def menu(pg, voce):
    pg.locator(MENU).click(); pg.locator('.tendina-menu button', has_text=voce).first.click()

def estrai(pg):
    pg.locator('.bib-estrai').click(); pg.wait_for_selector('.bib-indice li', timeout=30000); pg.wait_for_timeout(200)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(PREPARA, [CON, SENZA]); ai_libri(pg); pg.wait_for_timeout(200)
    apri_indice(pg, 'Biologia di prova')
    ok(pg.locator('.bib-estrai').inner_text().strip() == 'Estrai indice' and pg.locator('.bib-indice li').count() == 0, 'senza indice: pulsante «Estrai indice» e lista vuota')
    estrai(pg)
    voci = pg.evaluate(VOCI, 'bi1')
    ok(voci == ['1.1 La membrana plasmatica → 2', '1.2 Il nucleo → 3', '2.1 Replicazione del DNA → 4', '2.2 Trascrizione → 5'], 'solo gli argomenti salvati sul libro, niente «Capitolo N» (%s)' % voci)
    righe = pg.locator('.bib-indice li').all_inner_texts()
    ok(len(righe) == 4 and 'Indice estratto: 4 argomenti' in pg.locator('.bib-dettaglio').inner_text(), 'la scheda mostra gli argomenti e il messaggio')
    ok(pg.locator(MENU).count() == 1 and pg.locator('.bib-estrai').count() == 0, 'dopo l’estrazione le azioni stanno nel menu ⋯')
    ok(pg.evaluate("async () => { await caricaFontiStudio(); const l = Stato.prendi('bi1'), r = MappaPagine.dallIndice(l.indice, l.mappa, '1'); return r && r.stampDa === 2 && r.stampA === 3; }"), 'capitolo 1 ricavato dagli argomenti: pp. 2–3')
    piani = pg.evaluate("""async () => { await caricaFontiStudio(); await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined');
      const l = Stato.prendi('bi1'); await Stato.salva({ ...l, mappa: MappaPagine.daEtichette(['i', '1', '2', '3', '4', '5']) });
      const f = await Biblioteca.leggiFonte('locale-bi1'), u = p => Pianificatore.unitaDaStruttura(MappaPiano.strutturaDaFonti([f], p)).map(x => x.titolo + ' ' + x.pagine.join('-'));
      await Stato.salva({ ...Stato.prendi('bi1'), mappa: l.mappa }); return [u(1), u(undefined)]; }""")
    ok(piani[0] == ['Capitolo 1 3-4', 'Capitolo 2 5-6'] and len(piani[1]) == 4, 'piano dall’indice salvato: «Solo capitoli» = capitoli, predefinito = argomenti (%s)' % piani)
    sw = "(() => { const e = document.querySelector('.pagina.bib'); return e.scrollWidth > e.clientWidth + 1; })()"
    ok(not pg.evaluate(sw), 'a 360 px la scheda non scorre di lato')
    pg.screenshot(path='test/artifacts/bib-indice-360.png')
    # tocco su un argomento → lettore alla sua pagina (senza mappa: pagina stampata = pagina del PDF)
    pg.locator('.bib-arg', has_text='Replicazione').click(); pg.wait_for_selector('.pdf-num', timeout=30000); pg.wait_for_timeout(500)
    ok('4' in pg.locator('.pdf-num').inner_text(), 'l’argomento apre il lettore alla sua pagina (%s)' % pg.locator('.pdf-num').inner_text())
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog, .lettore').forEach(x => x.remove())")
    apri_indice(pg, 'Biologia di prova')
    # correzione a mano dal menu
    menu(pg, 'Correggi una pagina'); pg.locator('.bib-arg', has_text='Il nucleo').click(); pg.wait_for_selector('dialog input')
    pg.locator('dialog input').fill('3x'); pg.locator('dialog button', has_text='Salva').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate(VOCI, 'bi1')[1] == '1.2 Il nucleo → 3', 'pagina non valida: niente cambia')
    menu(pg, 'Correggi una pagina'); pg.locator('.bib-arg', has_text='Il nucleo').click(); pg.wait_for_selector('dialog input')
    pg.locator('dialog input').fill('4'); pg.locator('dialog button', has_text='Salva').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate(VOCI, 'bi1')[1] == '1.2 Il nucleo → 4', 'correzione a mano salvata sul libro')
    # «Estrai di nuovo» dal menu, poi «Annulla»
    pg.evaluate("() => { const l = Stato.prendi('bi1'); Stato.salva({ ...l, indice: [{ capitolo: 'Vecchia voce', pagina: 9 }] }); }"); pg.wait_for_timeout(200)
    menu(pg, 'Estrai di nuovo'); pg.wait_for_function("() => /Indice estratto/.test((document.querySelector('.bib-msg') || {}).textContent || '')", timeout=30000)
    pg.locator('.bib-msg button', has_text='Annulla').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("() => Stato.prendi('bi1').indice.map(v => v.capitolo)") == ['Vecchia voce'], '«Annulla» rimette l’indice di prima')
    # indice salvato con le vecchie voci di capitolo → suggerisce «Estrai di nuovo»
    pg.evaluate("() => { const l = Stato.prendi('bi1'); Stato.salva({ ...l, indice: [{ capitolo: '1 Le cellule', pagina: 1 }, { capitolo: '1.1 La membrana', pagina: 2 }, { capitolo: '2 Il DNA', pagina: 4 }] }); }"); pg.wait_for_timeout(300)
    ok('ha ancora le voci dei capitoli' in pg.locator('.bib-dettaglio').inner_text(), 'indice vecchio: la scheda suggerisce «Estrai di nuovo»')
    # più di 20 argomenti: elenco intero, intervalli e «Cerca argomento»
    pg.evaluate("() => { const l = Stato.prendi('bi1'); Stato.salva({ ...l, indice: Array.from({ length: 320 }, (_, i) => ({ capitolo: (1 + (i >> 4)) + '.' + (1 + i % 16) + ' Argomento ' + i, pagina: 10 + 2 * i })) }); }"); pg.wait_for_timeout(300)
    ok(pg.locator('.bib-indice li').count() == 320, 'indice di 320 argomenti mostrato per intero')
    ok('pp. 10–11' in pg.locator('.bib-indice li').first.inner_text(), 'ogni argomento ha il suo intervallo di pagine')
    pg.locator('.bib-indice-cerca').fill('argomento 317'); pg.wait_for_timeout(200)
    ok(pg.locator('.bib-indice li').count() == 1 and 'Argomento 317' in pg.locator('.bib-indice li').first.inner_text(), '«Cerca argomento» filtra l’elenco')
    ok(not pg.evaluate(sw), 'a 360 px l’elenco lungo non scorre di lato')
    pg.screenshot(path='test/artifacts/bib-indice-lungo-360.png')
    apri_indice(pg, 'Dispensa')
    pg.locator('.bib-estrai').click(); pg.wait_for_function("() => /Non ho trovato un indice/.test(document.body.innerText)", timeout=30000)
    ok(not pg.evaluate("() => (Stato.prendi('bi2').indice || []).length"), 'PDF senza indice: niente salvato e messaggio chiaro')
    # sommario su due colonne letto in disordine, 2.2 assente, pagina sbagliata al 3; indice analitico in fondo (p. 600)
    vuote = [['Testo del capitolo %d' % i] for i in range(26)]
    MISTO = pdf([['Biologia grande'], ['Indice', '1 Le cellule ..... 1', '2 Il DNA ..... 30', '1.1 La membrana ..... 5', '2.1 Replicazione ..... 35', '2.3 Trascrizione ..... 40', '3 Le proteine ..... 12']]
                + vuote[2:24] + [['Indice analitico', 'Acidi nucleici ..... 600', 'Batteri ..... 12', 'Cellula ..... 1', 'Zuccheri ..... 300'], ['Fine']])
    INFONDO = pdf(vuote[:24] + [['Indice analitico', 'Acidi nucleici ..... 600', 'Batteri ..... 12', 'Cellula ..... 1', 'Zuccheri ..... 300'],
                                ['Indice', '1 Introduzione ..... 1', '2 Metodo ..... 20', '2.1 Strumenti ..... 25', '3 Risultati ..... 40']])
    pg.evaluate("""async ([a, b]) => { await PdfCache.conserva('locale-bi3', new Uint8Array(a), 'v1'); await PdfCache.conserva('locale-bi4', new Uint8Array(b), 'v1');
      for (const [id, nome] of [['bi3', 'Biologia grande'], ['bi4', 'Sommario in fondo']]) Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: nome + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: 26 }] }, true); }""", [MISTO, INFONDO])
    pg.wait_for_timeout(200)
    apri_indice(pg, 'Biologia grande'); estrai(pg)
    voci = pg.evaluate(VOCI, 'bi3')
    ok(voci == ['1.1 La membrana → 5', '2.1 Replicazione → 35', '2.3 Trascrizione → 40', '3 Le proteine → 12'],
       'due colonne: argomenti rimessi in ordine di numero, indice analitico scartato (%s)' % voci)
    dubbie = pg.locator('.bib-indice li.bib-dubbio', has_text='fuori ordine')
    lunghe = pg.locator('.bib-indice li.bib-dubbio', has_text='30 pagine')
    ok(lunghe.count() == 1 and '1.1 La membrana' in lunghe.first.inner_text(), 'argomento di 30 pagine (pp. 5–34, mediana 5) segnato «⚠ 30 pagine»')
    ok(dubbie.count() == 1 and '3 Le proteine' in dubbie.first.inner_text() and 'fuori ordine' in dubbie.first.inner_text(), 'la pagina fuori ordine è segnata con ⚠')
    testo = pg.locator('.bib-dettaglio').inner_text()
    ok('manca 2.2' in testo and 'Ripara errori' in testo and pg.locator('.bib-ripara').count() == 1, 'l’argomento mancante 2.2 è segnalato, con «Ripara errori»')
    menu(pg, 'Solo da controllare')
    ok(pg.locator('.bib-indice li').count() == 2, '«Solo da controllare» lascia le voci ⚠ (fuori ordine e lunga)')
    ok(not pg.evaluate(sw), 'a 360 px la scheda con gli avvisi non scorre di lato')
    pg.screenshot(path='test/artifacts/bib-indice-avvisi-360.png')
    dubbie.first.locator('.bib-arg').click(); pg.wait_for_selector('dialog input')
    pg.locator('dialog input').fill('45'); pg.locator('dialog button', has_text='Salva').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate(VOCI, 'bi3')[3] == '3 Le proteine → 45' and dubbie.count() == 0, 'tocco sulla voce ⚠ → pagina corretta, avviso sparito')
    apri_indice(pg, 'Sommario in fondo'); estrai(pg)
    voci = pg.evaluate(VOCI, 'bi4')
    ok(voci == ['1 Introduzione → 1', '2.1 Strumenti → 25', '3 Risultati → 40'], 'sommario in fondo al PDF: preso lui, non l’indice analitico (%s)' % voci)
    ok(pg.locator('.bib-indice li.bib-dubbio').count() == 0 and 'Mancano' not in pg.locator('.bib-dettaglio').inner_text(), 'indice in ordine: nessun avviso')
    # «Ripara errori»: pagina con una cifra in più, voce ripetuta e argomento mancante, cercati nelle pagine vere (PDF spostato di 2)
    ARG = {1: '1.1 La cellula', 4: '1.2 La membrana', 7: '2.1 Il nucleo', 10: '2.2 I ribosomi', 13: '2.3 Il Golgi', 16: '3.1 Il DNA', 18: '3.2 La replicazione', 20: '3.3 La trascrizione'}
    RIPARA = pdf([['Biologia da riparare'], ['Indice'] + ['%s ..... %d' % (t, n) for n, t in ARG.items()]]
                 + [([ARG[n]] if n in ARG else []) + ['Pagina %d del libro con il testo della spiegazione.' % n] for n in range(1, 21)])
    pg.evaluate("""async (a) => { await PdfCache.conserva('locale-bi5', new Uint8Array(a), 'v1');
      const v = [['1.1 La cellula', 1], ['1.2 La membrana', 4], ['2.1 Il nucleo', 7], ['2.2 I ribosomi', 100], ['2.3 Il Golgi', 13], ['3.1 Il DNA', 16], ['3.1 Il DNA', 16], ['3.3 La trascrizione', 20]];
      Stato.salva({ id: 'bi5', type: 'libro', updatedAt: 0, nome: 'Biologia da riparare', materia: 'Biologia', fonte: 'auto', mappa: null, indice: v.map(([capitolo, pagina]) => ({ capitolo, pagina })),
        pdf: [{ nome: 'Ripara.pdf', id: 'locale-bi5', versione: 'v1', pagine: 22 }] }, true); }""", RIPARA)
    pg.set_viewport_size({'width': 360, 'height': 800}); pg.wait_for_timeout(200)
    apri_indice(pg, 'Biologia da riparare')
    ok('3 errori' in pg.locator('.bib-errori').inner_text() and 'manca 3.2' in pg.locator('.bib-errori').inner_text(), 'tre errori segnalati: cifra in più, ripetuto, 3.2 mancante (%s)' % pg.locator('.bib-errori').inner_text())
    sbagliate = pg.locator('.bib-indice li.bib-dubbio').all_inner_texts()
    ok(sum('fuori ordine' in t for t in sbagliate) == 1 and sum('ripetuto' in t for t in sbagliate) == 1, 'le voci sbagliate sono segnate con ⚠ (fuori ordine, ripetuto) (%s)' % sbagliate)
    pg.locator('.bib-ripara').click(); pg.wait_for_selector('.foglio .dx-lista', timeout=30000)
    fg = pg.locator('.foglio')
    righe = fg.locator('.dx-lista li').all_inner_texts()
    ok(len(righe) == 3 and fg.locator('.dx-lista input:checked').count() == 3, 'tre proposte, tutte sicure e già spuntate (%s)' % righe)
    ok('2.2 I ribosomi: p. 100 → 10' in righe[0] and 'ripetuto' in righe[1] and '3.2 La replicazione → p. 18' in righe[2], 'pagina vera trovata leggendo il libro (%s)' % righe)
    ok('3 errori trovati: 3 da applicare' in fg.inner_text(), 'riepilogo in una riga')
    ok([x.strip() for x in fg.locator('button').all_inner_texts()] == ['Annulla', 'Applica'], 'solo due pulsanti nel foglio: Annulla e Applica')
    ok(not pg.evaluate("(() => { const e = document.querySelector('.foglio'); return e.scrollWidth > e.clientWidth + 1; })()"), 'a 360 px il foglio non scorre di lato')
    pg.screenshot(path='test/artifacts/bib-ripara-360.png')
    disco(pg, 'pieno'); fg.locator('button', has_text='Applica').click(); pg.locator('.bib-msg', has_text='Non ancora salvato').wait_for(timeout=5000); disco(pg)   # 23/12: a disco pieno non dice «riparato»
    pg.wait_for_function("() => /Indice riparato/.test((document.querySelector('.bib-msg') || {}).textContent || '')", timeout=10000)
    voci = pg.evaluate(VOCI, 'bi5')
    ok(voci == ['%s → %d' % (t, n) for n, t in ARG.items()], 'indice riparato: in ordine, 3.2 al suo posto, doppione tolto (%s)' % voci)
    ok(pg.locator('.bib-errori').count() == 0 and pg.locator('.bib-indice li.bib-dubbio').count() == 0, 'dopo la riparazione nessun avviso')
    pg.locator('.bib-msg button', has_text='Annulla').click(); pg.wait_for_timeout(300)
    ok(len(pg.evaluate(VOCI, 'bi5')) == 8 and pg.locator('.bib-ripara').count() == 1, '«Annulla» rimette l’indice di prima')
    # 25/12: con «Ripara errori» aperto l'indice cambia, o il libro si elimina, su un altro dispositivo: niente correzioni per posizione su un indice diverso, il libro non torna
    for via in (0, 1):
        prima = pg.evaluate("() => JSON.stringify(Stato.rec.get('bi5'))"); pg.locator('.bib-ripara').click(); pg.wait_for_selector('.foglio .dx-lista', timeout=30000)
        pg.evaluate("via => { const r = JSON.parse(JSON.stringify(Stato.rec.get('bi5'))); r.updatedAt = Date.now() + 5; if (via) r.deleted = true; else r.indice.splice(0, 1); Stato.unisci([r], 'unisci', true); }", via)
        pg.locator('.foglio button', has_text='Applica').click(); pg.wait_for_function("t => document.getElementById('avvisi').textContent.includes(t)", arg='Questo libro non c’è più' if via else 'Cambiato su un altro dispositivo: «Biologia da riparare»')
        r = pg.evaluate("() => { const r = Stato.rec.get('bi5'); return r.deleted ? 'eliminato' : r.indice.map(x => x.pagina); }"); ok(r == ('eliminato' if via else [4, 7, 100, 13, 16, 16, 20]), '«Ripara errori», %s: resta com’è (%s)' % ('libro eliminato altrove' if via else 'indice cambiato altrove', r))
        if via: pg.locator('.foglio button', has_text='Annulla').click()
        else: pg.locator('.foglio').wait_for(state='detached')
        pg.evaluate("p => { const r = JSON.parse(p); r.updatedAt = Date.now() + 50; Stato.unisci([r], 'unisci', true); disegna(); }", prima); pg.locator('.bib-ripara').wait_for()
    for w in (768, 1280):
        pg.set_viewport_size({'width': w, 'height': 900}); pg.wait_for_timeout(200)
        ok(not pg.evaluate(sw), 'a %d px la scheda non scorre di lato' % w)
        pg.screenshot(path='test/artifacts/bib-indice-%d.png' % w)
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
# U-207 (09/12): impaginato OpenStax. «CHAPTER N» da solo sulla riga, il titolo a capo; in ogni capitolo righe senza numero
# («Introduction», «Key Terms», «Review Questions», «Problems») più numerose delle sezioni 1.1, 1.2. Prima prendevano un numero
# progressivo e finivano dopo l'ultimo capitolo («35 Critical Thinking Questions → 81»): pagine all'indietro, capitoli doppi.
# Testo sintetico (non di un libro vero).
OS = ['Contents', 'Preface 1']
for c, (tit, sez, da) in enumerate([('Cells', ['The Membrane', 'The Nucleus'], 3), ('Genes', ['DNA Replication', 'Transcription', 'Translation'], 9), ('Evolution', ['Natural Selection', 'Speciation'], 17)], 1):
    OS += ['CHAPTER %d' % c, '%s %d' % (tit, da), 'Introduction %d' % da]
    for i, t in enumerate(sez, 1): OS.append('%d.%d %s %d' % (c, i, t, da + i))
    f = da + len(sez) + 1
    OS += ['Key Terms %d' % f, 'Key Concepts and Summary %d' % f, 'Review Questions %d' % (f + 1), 'Critical Thinking Questions %d' % (f + 1), 'Problems %d' % (f + 1)]
OPENSTAX = pdf([['Biology OpenStax-like'], OS[:16], OS[16:]] + [['Pagina %d' % n] for n in range(1, 24)])
ATTESO = ['1.1 The Membrane → 4', '1.2 The Nucleus → 5', '2.1 DNA Replication → 10', '2.2 Transcription → 11', '2.3 Translation → 12',
          '3.1 Natural Selection → 18', '3.2 Speciation → 19']
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(service_workers='block').new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    voci = pg.evaluate("""async (a) => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      await PdfCache.conserva('locale-os1', new Uint8Array(a), 'v1');
      await Stato.salva({ id: 'os1', type: 'libro', updatedAt: 0, nome: 'Biology OpenStax-like', materia: 'Biologia', fonte: 'auto', mappa: null, pdf: [{ nome: 'os.pdf', id: 'locale-os1', versione: 'v1', pagine: 26 }] }, true);
      return (await Biblioteca.estraiIndice(Stato.prendi('os1'))).map(v => v.capitolo + ' → ' + v.pagina); }""", OPENSTAX)
    ok(voci == ATTESO, 'U-207 OpenStax: solo le sezioni numerate, in ordine, nessuna «Key Terms»/«Introduction» come argomento (%s)' % voci)
    pag = [int(v.rsplit('→ ', 1)[1]) for v in voci]
    ok(all(pag[i] <= pag[i + 1] for i in range(len(pag) - 1)), 'U-207 OpenStax: pagine mai all\'indietro')
    ok(not errors, 'U-207: nessun errore di pagina (%s)' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
