"""24/12/2026 (voce dell'utente): in Biblioteca «Seleziona tutti (N)» accanto a «Fine», per i libri della cartella aperta e per i file di un libro.
- T1 vale solo per ciò che si vede: cartella aperta senza sottocartelle, ricerca, vista «Preferiti»; «Togli tutti (N)» quando sono tutti scelti, e le caselle restano;
- T2 tutti meno 3, «Nel cestino»: restano i 3; «Annulla» rimette gli altri, uguali a prima e nella stessa cartella, anche dopo la riapertura; tempi con 37 e con 300 libri (CPU 4x);
- T3 un libro con 37 file: gli stessi tasti per i suoi file, e «Annulla» li rimette nello stesso ordine;
- T4 360 px e testo 1 e 1,5: niente fuori dallo schermo, tasti che si toccano, «Annulla» visibile senza scorrere.
- T5 i libri coi numeri in ordine: «Lecture 2» prima di «Lecture 10».
- T6 scelti ma nascosti da una ricerca: la barra li conta e il cestino chiede conferma;
- T7 svuotata una cartella intera, «Annulla» la riapre.
Percorso in Chromium: Biblioteca › Fisica › Seleziona › Seleziona tutti › Nel cestino › Annulla. Dati inventati, fisica ed economia, IT ed EN. Simulati: niente rete (servizi esterni bloccati)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

srv, URL = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SEMINA = """async n => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove());
  const libro = (id, nome, materia, piu) => ({ id, type: 'libro', updatedAt: 0, nome, materia, cartella: '', pdf: [{ id: 'drv-' + id, nome: nome + '.pdf', pagine: 10 }], fonte: 'auto', mappa: null, ...piu });
  const l = [libro('E1', 'Principles of Economics', 'Economia'), libro('E2', 'Macroeconomia', 'Economia', { preferito: true }), libro('S1', 'Lab reports', 'Fisica', { cartella: 'Laboratorio' }),
    libro('G1', 'Dispense complete', 'Economia', { pdf: Array.from({ length: 37 }, (_, i) => ({ id: 'drv-g' + i, nome: 'Parte ' + (i + 1) + '.pdf', pagine: 5 })) })];
  for (let i = 1; i <= n; i++) l.push(libro('F' + i, (i % 2 ? 'Lezione ' : 'Lecture ') + i, 'Fisica', i === 5 ? { preferito: true } : {}));
  for (const x of l) await Stato.salva(x, true); vai('biblioteca'); }"""
FOTO = "() => JSON.stringify(Stato.tutti('libro').filter(l => !l.deleted).map(l => [l.id, l.nome, Cartelle.di(l.id), !!l.preferito, l.pdf.map(p => [p.id, p.nome, p.pagine]), (l.pdfCestino || []).length]).sort((a, b) => a[0] < b[0] ? -1 : 1))"
RIGHE = "() => document.querySelectorAll('.bib-riga').length"
SCELTI = "() => [...BibliotecaPagina.stato.scelti].length"

def pagina(b, n, scala=1, cpu=1):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', has_touch=True); ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.pe = []; pg.on('pageerror', lambda e: pg.pe.append(str(e))); pg.goto(URL); pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    if scala != 1: pg.evaluate("s => { Stato.salva({ ...imp(), scala: s }, true); applicaTema(); }", scala)
    pg.evaluate(SEMINA, n); ai_libri(pg, 'Lezione 1')
    if cpu > 1: ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': cpu})
    return pg
tasto = lambda pg, t: pg.locator('.bib-centro button, .bib-dettaglio button', has_text=t).first
def tempo(pg, js):   # dal tocco alla schermata ridisegnata, in ms
    return pg.evaluate("async js => { const t = performance.now(); eval(js); await new Promise(r => requestAnimationFrame(() => setTimeout(r))); return Math.round(performance.now() - t); }", js)
CLIC = "[...document.querySelectorAll('button')].find(b => b.textContent.trim().startsWith('%s') && b.offsetParent).click()"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = pagina(b, 37); prima = pg.evaluate(FOTO)
    o = pg.locator('.bib-riga .bib-tit').all_inner_texts(); o = [int(x.split()[-1]) for x in o if 'Lecture' in x] + [int(x.split()[-1]) for x in o if 'Lezione' in x]; ok(o == list(range(2, 37, 2)) + list(range(1, 38, 2)), 'T5 libri in ordine di numero: 2 prima di 10 (%s…)' % o[:6])
    ok(pg.locator('button', has_text='Seleziona tutti').count() == 0, 'T1 senza «Seleziona» il tasto non c’è')
    pg.get_by_role('button', name='Seleziona', exact=True).click(); t = tasto(pg, 'tutti (').inner_text(); tasto(pg, 'tutti (').click()
    ok(t == 'Seleziona tutti (37)' and pg.evaluate(SCELTI) == 37 and pg.evaluate("() => BibliotecaPagina.stato.scelti.has('S1')") is False and tasto(pg, 'tutti (').inner_text() == 'Togli tutti (37)', 'T1 cartella Fisica: 37 libri, non quello della cartella Laboratorio («%s» → «%s», %d)' % (t, tasto(pg, 'tutti (').inner_text(), pg.evaluate(SCELTI)))
    tasto(pg, 'Togli tutti').click(); ok(pg.evaluate(SCELTI) == 0 and pg.locator('.bib-riga input').count() == 37 and tasto(pg, 'tutti (').inner_text() == 'Seleziona tutti (37)', 'T1 «Togli tutti» svuota la scelta e lascia le caselle')
    c = pg.locator('input[type=search]').first; c.fill('Lecture 1'); pg.wait_for_function("() => document.querySelectorAll('.bib-riga').length === 5"); t = tasto(pg, 'tutti (').inner_text(); tasto(pg, 'tutti (').click()
    ok(t == 'Seleziona tutti (5)' and pg.evaluate(SCELTI) == 5, 'T1 con una ricerca prende solo i libri trovati (%s)' % t)
    c = pg.locator('input[type=search]').first; c.fill(''); pg.wait_for_function("() => document.querySelectorAll('.bib-riga').length === 37"); ok(tasto(pg, 'tutti (').inner_text() == 'Seleziona tutti (37)' and pg.evaluate(SCELTI) == 5, 'T1 tolta la ricerca i 5 restano scelti e il tasto torna a «Seleziona tutti (37)»')
    pg.get_by_role('button', name='Fine', exact=True).click(); pg.evaluate("() => { BibliotecaPagina.stato.vista = 'preferiti'; disegna(); }"); pg.get_by_role('button', name='Seleziona', exact=True).click(); tasto(pg, 'tutti (').click()
    ok(pg.evaluate("() => [...BibliotecaPagina.stato.scelti].sort().join()") == 'E2,F5', 'T1 vista «Preferiti»: solo i due preferiti'); pg.get_by_role('button', name='Fine', exact=True).click()
    # dal tocco prolungato (senza «Seleziona»): «Togli tutti» non deve far sparire le caselle
    pg.evaluate("() => { const s = BibliotecaPagina.stato; s.vista = 'tutti'; s.scelti.add('F1'); disegna(); }"); tasto(pg, 'tutti (').click(); tasto(pg, 'Togli tutti').click(); ok(pg.locator('.bib-riga input').count() == 37, 'T1 cominciando dal tocco prolungato le caselle restano')
    ok(not pg.pe and pg.evaluate(FOTO) == prima, 'T1 scegliere non cambia nessun libro (%s)' % pg.pe[:2]); pg.context.close()

    for n, cpu in ((37, 1), (37, 4), (300, 4)):
        pg = pagina(b, n, cpu=cpu); prima = pg.evaluate(FOTO); pg.get_by_role('button', name='Seleziona', exact=True).click(); t1 = tempo(pg, CLIC % 'Seleziona tutti')
        for k in ('Lezione 1', 'Lecture 2', 'Lezione 7'): pg.get_by_label('Seleziona il libro ' + k, exact=True).uncheck()
        ok(tasto(pg, 'tutti (').inner_text() == 'Seleziona tutti (%d)' % n and pg.evaluate(SCELTI) == n - 3, 'T2 %d libri, CPU %dx: tolti i 3 da tenere, ne restano scelti %d' % (n, cpu, pg.evaluate(SCELTI)))
        pg.locator('.bib-sel').scroll_into_view_if_needed(); t2 = tempo(pg, CLIC % 'Nel cestino'); pg.wait_for_selector('.bib-msg button:has-text("Annulla")'); pg.wait_for_function("n => document.querySelectorAll('.bib-riga').length === 3 && Stato.tutti('libro').filter(l => (l.pdfCestino || []).length).length === n", arg=n - 3)
        m = pg.locator('.bib-msg span').first.inner_text(); an = pg.locator('.bib-msg button', has_text='Annulla'); y = an.bounding_box(); ok(m.startswith('%d libri (%d PDF) nel cestino' % (n - 3, n - 3)) and pg.evaluate("() => [...document.querySelectorAll('.bib-riga .bib-tit')].map(x => x.textContent.replace('★ ', '')).join()") == 'Lecture 2,Lezione 1,Lezione 7', 'T2 nel cestino: «%s»; restano i 3 da tenere' % m)
        ok(y and 0 <= y['y'] and y['y'] + y['height'] <= 780, 'T4 «Annulla» si vede subito, senza scorrere (%s)' % y)
        t3 = tempo(pg, CLIC % 'Annulla'); pg.wait_for_function("n => document.querySelectorAll('.bib-riga').length === n", arg=n); dopo = pg.evaluate(FOTO); ok(dopo == prima, 'T2 «Annulla» rimette tutti i %d libri, uguali e nella stessa cartella' % (n - 3))
        print('        tempi in ms: scegli tutti %d, nel cestino %d, annulla %d' % (t1, t2, t3)); ok(max(t1, t2, t3) < 3000, 'T2 ogni passo sotto i 3 secondi (%s)' % [t1, t2, t3])
        pg.wait_for_function("() => /Ripristinati/.test(document.querySelector('.bib-msg')?.textContent || '')"); pg.reload(); pg.wait_for_function("() => typeof Stato !== 'undefined' && Stato.tutti('libro').length > 10"); pg.evaluate("() => vai('biblioteca')"); ai_libri(pg, 'Lezione 1')
        ok(pg.evaluate(FOTO) == prima and not pg.pe, 'T2 anche dopo la riapertura (%s)' % pg.pe[:2]); pg.context.close()

    pg = pagina(b, 3); prima = pg.evaluate(FOTO); pg.evaluate("() => { const s = BibliotecaPagina.stato; s.libro = 'G1'; s.tab = 'file'; disegna(); }"); pg.wait_for_selector('.bib-file')
    t = tasto(pg, 'tutti (').inner_text(); tasto(pg, 'tutti (').click(); ok(t == 'Seleziona tutti (37)' and pg.locator('.bib-file input:checked').count() == 37 and tasto(pg, 'tutti (').inner_text() == 'Togli tutti (37)', 'T3 i 37 file di un libro (%s)' % t)
    pg.get_by_label('PDF Parte 4.pdf', exact=True).uncheck(); pg.locator('.bib-sel button', has_text='Nel cestino').click(); pg.wait_for_function("() => document.querySelectorAll('.bib-file').length === 1"); ok(pg.locator('.bib-file .bib-tit').inner_text() == 'Parte 4.pdf' and pg.locator('button', has_text='tutti (').count() == 0, 'T3 resta la parte tolta dalla scelta; con un file solo il tasto non serve')
    pg.locator('.bib-msg button', has_text='Annulla').click(); pg.wait_for_function("() => document.querySelectorAll('.bib-file').length === 37"); ok(pg.evaluate(FOTO) == prima, 'T3 «Annulla» rimette i 36 file nello stesso ordine'); pg.evaluate("() => { BibliotecaPagina.stato.libro = ''; disegna(); }"); ok(pg.locator('.bib-riga input').count() == 0, 'T3 tornando ai libri non si sta selezionando'); pg.context.close()

    for scala in (1, 1.5):
        pg = pagina(b, 37, scala); pg.get_by_role('button', name='Seleziona', exact=True).click()
        for passo in ('scegli', 'scelti'):
            r = pg.evaluate("() => { const f = [...document.querySelectorAll('.bib-intesta button, .bib-sel button')].filter(x => x.offsetParent).map(x => { const r = x.getBoundingClientRect(); return [x.textContent, Math.round(r.left), Math.round(r.right), Math.round(r.height)]; }); return [document.documentElement.scrollWidth, f]; }")
            ok(r[0] <= 360 and all(x[1] >= 0 and x[2] <= 360 for x in r[1]), 'T4 360 px, testo %s, %s: niente fuori (%s)' % (scala, passo, r)); tasto(pg, 'tutti (').scroll_into_view_if_needed()
            if os.environ.get('FOTO'): pg.screenshot(path='%s/bibtutti-%s-%s.png' % (os.environ['FOTO'], scala, passo))
            tasto(pg, 'tutti (').click()
        pg.context.close()

    # T6 (24/12, rilievo di D): la scelta sopravvive alla ricerca, quindi «Nel cestino» prende anche libri che non si vedono: la barra lo dice e chiede conferma
    for scala in (1, 1.5):
        pg = pagina(b, 37, scala); prima = pg.evaluate(FOTO); via = "() => Stato.tutti('libro').filter(l => (l.pdfCestino || []).length).length"; barra = lambda: pg.locator('.bib-sel b').inner_text(); giu = lambda: pg.locator('.bib-sel button', has_text='Nel cestino').click()
        cerca = lambda q, n: (pg.locator('input[type=search]').first.fill(q), pg.wait_for_function("n => document.querySelectorAll('.bib-riga').length === n", arg=n))
        pg.get_by_role('button', name='Seleziona', exact=True).click(); tasto(pg, 'tutti (').click(); ok(barra() == '37 libri selezionati', 'T6 testo %s: tutti a schermo, la barra non parla di nascosti (%s)' % (scala, barra()))
        cerca('Lecture 1', 5); ok(barra() == '37 libri selezionati, 32 non visibili qui', 'T6 testo %s: dopo la ricerca la barra conta i nascosti (%s)' % (scala, barra()))
        giu(); d = pg.locator('.dialogo'); d.wait_for(); m = d.inner_text(); r = d.bounding_box()
        ok('Spostare nel cestino 37 libri?' in m and '32 non sono visibili in questo elenco.' in m and pg.evaluate(via) == 0 and r['x'] >= 0 and r['x'] + r['width'] <= 360 and pg.evaluate('document.documentElement.scrollWidth') <= 360, 'T6 testo %s: prima chiede, senza cestinare niente (%s)' % (scala, m.replace('\n', ' / ')))
        d.get_by_role('button', name='Annulla').click(); d.wait_for(state='detached'); ok(pg.evaluate(via) == 0 and pg.evaluate(SCELTI) == 37 and pg.evaluate(FOTO) == prima, 'T6 testo %s: con «Annulla» non cambia niente e la scelta resta' % scala)
        giu(); d.wait_for(); d.get_by_role('button', name='Nel cestino').click(); pg.wait_for_function("() => Stato.tutti('libro').filter(l => (l.pdfCestino || []).length).length === 37"); ok(pg.locator('.bib-msg span').first.inner_text().startswith('37 libri (37 PDF) nel cestino') and pg.evaluate(SCELTI) == 0, 'T6 testo %s: con «Nel cestino» vanno tutti e 37' % scala); pg.context.close()
    pg = pagina(b, 37); pg.get_by_role('button', name='Seleziona', exact=True).click(); pg.get_by_label('Seleziona il libro Lecture 2', exact=True).check(); pg.locator('input[type=search]').first.fill('Lezione 7'); pg.wait_for_function("() => document.querySelectorAll('.bib-riga').length === 4")
    m = pg.locator('.bib-sel b').inner_text(); pg.locator('.bib-sel button', has_text='Nel cestino').click(); pg.locator('.dialogo').wait_for(); d = pg.locator('.dialogo').inner_text(); ok(m == '1 libro selezionato, 1 non visibile qui' and 'Spostare nel cestino 1 libro?' in d and '1 non è visibile in questo elenco.' in d, 'T6 al singolare (%s / %s)' % (m, d.replace('\n', ' / '))); pg.context.close()

    # T7 (24/12, rilievo di D): una cartella nata dalla materia sparisce quando si svuota; «Annulla» deve riaprirla coi suoi libri
    pg = pagina(b, 37); prima = pg.evaluate(FOTO); qui = pg.locator('.bib-centro').get_attribute('data-qui'); pg.get_by_role('button', name='Seleziona', exact=True).click(); tasto(pg, 'tutti (').click(); pg.locator('.bib-sel button', has_text='Nel cestino').click()
    pg.locator('.bib-msg button', has_text='Annulla').wait_for(); ok(pg.locator('.dialogo').count() == 0, 'T7 se i libri si vedono tutti non chiede niente'); pg.locator('.bib-msg button', has_text='Annulla').click(); pg.wait_for_function("() => /Ripristinati/.test(document.querySelector('.bib-msg')?.textContent || '')")
    dopo = pg.locator('.bib-centro').get_attribute('data-qui'); ok(qui and dopo == qui and pg.locator('.bib-riga').count() == 37 and pg.evaluate(FOTO) == prima and not pg.pe, 'T7 dopo «Annulla» si torna nella cartella con i 37 libri (%s → %s, %d)' % (qui, dopo, pg.locator('.bib-riga').count())); pg.context.close()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
