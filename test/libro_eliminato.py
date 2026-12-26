"""24/12 (trovato da D): un libro eliminato intero e poi riaggiunto rinasceva vuoto sopra quello vecchio, con lo stesso id: persi indice, pagine confermate e letture, senza domande,
e dal cestino non si ripristinava più. Chi riaggiunge il suo PDF deve ritrovarlo com'era. Chromium a 360 px, materie diverse, titoli in italiano e in inglese.
- E1 Biblioteca › Aggiungi › Dal dispositivo, lo stesso PDF (dalle schermate); E2 tre parti insieme; E3 da Drive, un libro eliminato e uno nuovo insieme;
- E4 stesso titolo ma un altro file: si chiede. Nuova versione = torna con i suoi dati; libro diverso = quello eliminato resta nel cestino; Annulla = niente cambia, byte compresi;
- E5 «Studia › fonti» (la sua stessa chiamata); E6 l'indice letto per un piano non tocca il libro eliminato; E7 Centro di creazione: i dati restano, i PDF nel cestino;
- E8 un titolo diverso con lo stesso id corto («Lez 1.2», «Lez 1_2») non copre quello eliminato; E9 due dispositivi: il libro ripristinato vince sulla lapide, in tutt'e due i versi;
- E10 «Elimina per sempre» non cancella i byte che servono a un libro eliminato; E11 un libro eliminato di un altro account non torna; E12 eliminata la materia, i suoi libri restano.
Il libro si elimina con Stato.elimina, come facevano le versioni vecchie: oggi il cestino sposta i PDF e il libro resta. Servizi simulati: la scelta dei file di Drive."""
import os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
with open(os.path.join(QUI, 'v063_centro.py'), encoding='utf8') as f: src = f.read()
ns = {}; exec(src[src.index('def pdf_libro'):src.index('PDF = os.path')], ns)
D = tempfile.mkdtemp()
def pdf(nome, testo, dove=''):
    os.makedirs(os.path.join(D, dove), exist_ok=True); f = os.path.join(D, dove, nome); ns['pdf_libro'](f, {3: [testo]}); return f
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# i dati che si perdevano: indice, pagine confermate, letture, verifiche, preferito, misura e ancore
RICCO = """async ([id, extra]) => { const l = Stato.prendi(id), p = l.pdf[0]; await Stato.salva({ ...l, preferito: true, indicePdf: p.id, indice: [{ capitolo: 'Uno', pagina: 1 }, { capitolo: 'Two', pagina: 9 }], fonte: 'mano',
  ancore: [{ stampata: 1, pdf: 3 }], misurata: null, mappa: { fonte: 'mano', tratti: [{ pdfDa: 3, pdfA: 24, stampDa: 1 }], affidabilita: 'esatta' }, risoluzioniStudio: { 'X1.1': { libro: l.nome, intervalli: [{ file: p.nome, da: 3, a: 5 }], quando: 5 } },
  lettureStudio: { 'X1.1': { chiave: 'X1.1', firma: 'f', lette: ['3', '4'], quando: 6, ultima: { file: p.nome, pagina: 4 } } }, ...extra }); }"""
DATI = "id => { const l = Stato.rec.get(id); if (!l) return null; const { updatedAt, deleted, pdf, pdfCestino, pdfVia, mappaPer, ...x } = l; return JSON.stringify(StatQC.canon(x)); }"
VIVO = "id => !!Stato.prendi(id)"
PDFS = "id => (Stato.rec.get(id)?.pdf || []).map(p => p.nome)"
LIBRI = "() => Stato.tutti('libro').map(l => [l.id, l.nome, l.pdf.length])"

with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina():
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => Studio.pkStep().length > 0")
        pg.evaluate("async () => { for (const r of Stato.tutti('libro')) { Stato.elimina(r.id); Stato.rec.delete(r.id); } for (const [c, n] of [['ECO', 'Economia'], ['STO', 'Storia']]) await Stato.salva({ id: 'mat-' + c, type: 'materia', updatedAt: 0, codice: c, nome: n }); await caricaBibliotecaUI(); await caricaFontiStudio(); }")
        return ctx, pg
    def aggiungi(pg, file, materia):
        """Dalle schermate: Biblioteca, Aggiungi, materia, file. Torna il testo mostrato."""
        pg.locator('.tabbar button', has_text='Biblioteca').click(); pg.get_by_role('button', name='Aggiungi').first.click(); m = pg.locator('.foglio, dialog').last
        m.locator('select[aria-label="Materia"]').select_option(label=materia); m.locator('input[type=file]').set_input_files(file)
        s = m.locator('[aria-live=polite]').first; pg.wait_for_function("() => [...document.querySelectorAll('.foglio [aria-live=polite], dialog [aria-live=polite]')].some(x => /aggiunt|cestino|presente|annullato|Errore/.test(x.textContent))"); return s.text_content(), m
    def chiudi(m): m.get_by_role('button', name='Fatto').click()
    def drive(pg, file, mat): return pg.evaluate("async ([fs, m]) => { serveGoogle = () => false; scegliFileDrive = async () => fs; return BibliotecaUI.daDrive(m, ''); }", [file, mat])
    unico = lambda pg: pg.evaluate("() => Stato.tutti('libro')[0].id")

    # E1
    ctx, pg = pagina(); f = pdf('Manuale di macroeconomia.pdf', 'Il prodotto interno lordo.'); _, m = aggiungi(pg, f, 'Economia'); chiudi(m); lid = unico(pg); pg.evaluate(RICCO, [lid, {}]); prima = pg.evaluate(DATI, lid)
    pg.evaluate("id => Stato.elimina(id)", lid); t, m = aggiungi(pg, f, 'Economia')
    ok(pg.evaluate(VIVO, lid) and pg.evaluate(DATI, lid) == prima and pg.evaluate(PDFS, lid) == [os.path.basename(f)], 'E1 stesso PDF: il libro torna con indice, pagine e letture'); ok('era nel cestino, ripristinato com’era' in t and '1 PDF aggiunto' not in t, 'E1 lo dice (%s)' % t)
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth") and len(pg.evaluate(LIBRI)) == 1, 'E1 un libro solo, niente esce dallo schermo a 360 px'); chiudi(m)
    # E1b: il gesto di oggi (PDF nel cestino, il libro resta) continua a funzionare
    pg.evaluate("id => { const l = Stato.prendi(id); return Stato.salva(BibliotecaUI.cestinaPdf(l, new Set(l.pdf.map(p => p.id)), Date.now())); }", lid); t, m = aggiungi(pg, f, 'Economia'); chiudi(m); ok(pg.evaluate(DATI, lid) == prima and pg.evaluate(PDFS, lid) == [os.path.basename(f)], 'E1b PDF nel cestino di oggi: torna con i suoi dati (%s)' % t)
    # E12: tolta la materia (il suo record; il corso di prova non ne ha altri), il libro resta e riaggiungerlo non lo tocca
    r = pg.evaluate('''async id => { Stato.elimina('mat-ECO'); const l = Stato.prendi(id), q = l.pdf[0], f = new File([await PdfCache.prendi(q.id, undefined, q.versione)], q.nome, { type: 'application/pdf' }); const a = await BibliotecaUI.daDispositivo([f], 'ECO', ''); await Stato.salva({ id: 'mat-ECO', type: 'materia', updatedAt: 0, codice: 'ECO', nome: 'Economia' }); return a.note; }''', lid)
    ok(pg.evaluate(VIVO, lid) and pg.evaluate(DATI, lid) == prima and len(r) == 1 and 'già presente' in r[0], 'E12 materia eliminata: il libro resta com’era (%s)' % r)
    # E4: stesso titolo, altro file
    altro = pdf('Manuale di macroeconomia.pdf', 'Seconda edizione, testo nuovo.', 'due')
    for scelta, etichetta in (('annulla', None), ('diverso', 'È un libro diverso'), ('versione', 'È una nuova versione')):
        if scelta != 'annulla': pg.evaluate("id => { for (const l of Stato.tutti('libro')) if (l.id !== id) { Stato.elimina(l.id); Stato.rec.delete(l.id); } }", lid)
        if pg.evaluate(VIVO, lid): pg.evaluate("id => Stato.elimina(id)", lid)
        pg.locator('.tabbar button', has_text='Biblioteca').click(); pg.get_by_role('button', name='Aggiungi').first.click(); m = pg.locator('.foglio, dialog').last; m.locator('select[aria-label="Materia"]').select_option(label='Economia'); m.locator('input[type=file]').set_input_files(altro)
        try:
            dom = pg.get_by_role('button', name='È un libro diverso'); dom.wait_for(timeout=8000)
            if etichetta: pg.get_by_role('button', name=etichetta).click()
            else: pg.keyboard.press('Escape')
            pg.wait_for_function("() => [...document.querySelectorAll('[aria-live=polite]')].some(x => /aggiunt|annullato|Errore/.test(x.textContent))"); chiesto = True
        except Exception as e: chiesto = False; print('   ', scelta, str(e)[:120])
        vivo = pg.evaluate(VIVO, lid); dati = pg.evaluate(DATI, lid); libri = pg.evaluate(LIBRI)
        if scelta == 'versione':
            c = pg.evaluate("id => { const l = Stato.prendi(id); return l && [l.indice?.length, Object.keys(l.lettureStudio || {}).length, Object.keys(l.risoluzioniStudio || {}).length, l.pdf[0].precedenti?.length, l.preferito]; }", lid); ok(chiesto and c == [2, 1, 1, 1, True] and len(libri) == 1, 'E4 nuova versione: il libro torna con indice, letture e pagine, la versione di prima tra le precedenti (%s)' % c)
        else: ok(chiesto and not vivo and dati == prima and len(libri) == (1 if scelta == 'diverso' else 0), 'E4 %s: il libro eliminato resta nel cestino, intero (%s)' % (scelta, libri))
        pg.evaluate("() => document.querySelectorAll('.foglio-sfondo, dialog').forEach(x => x.remove())"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate("async () => { await caricaBibliotecaUI(); await caricaFontiStudio(); }")
    ctx.close()

    # E2: tre parti insieme
    ctx, pg = pagina(); parti = [pdf('World History %d-%d.pdf' % x, 'Part from page %d.' % x[0]) for x in ((1, 24), (25, 48), (49, 72))]; _, m = aggiungi(pg, parti, 'Storia'); chiudi(m); lid = unico(pg); pg.evaluate(RICCO, [lid, {}]); prima = pg.evaluate(DATI, lid); pg.evaluate("id => Stato.elimina(id)", lid)
    t, m = aggiungi(pg, parti, 'Storia'); chiudi(m); ok(pg.evaluate(DATI, lid) == prima and pg.evaluate(PDFS, lid) == [os.path.basename(x) for x in parti] and len(pg.evaluate(LIBRI)) == 1, 'E2 tre parti insieme: un libro solo, com’era (%s)' % t); ok(t.count('ripristinato com’era') == 1, 'E2 lo dice una volta')
    # una parte nuova di un libro eliminato: torna il libro, con la parte in più, e il conto la dice aggiunta
    pg.evaluate("id => Stato.elimina(id)", lid); t, m = aggiungi(pg, pdf('World History 73-96.pdf', 'Part from page 73.'), 'Storia'); chiudi(m); ok(pg.evaluate(DATI, lid) == prima and len(pg.evaluate(PDFS, lid)) == 4 and '1 PDF aggiunto' in t and 'era nel cestino, ripristinato com’era' in t, 'E2 parte nuova: torna il libro con la parte in più (%s)' % t)
    # E10: i byte di un libro eliminato
    pg.evaluate("id => Stato.elimina(id)", lid); r = pg.evaluate("""async id => { const l = Stato.rec.get(id), q = l.pdf[0]; await Stato.salva({ id: 'lib-altro', type: 'libro', updatedAt: 0, nome: 'Altro', materia: 'ECO', pdf: [], pdfCestino: [{ ...q, via: 1 }], fonte: 'auto', mappa: null });
      chiedi = async () => 's'; const fatto = await BibliotecaUI.eliminaPerSempre(Stato.prendi('lib-altro'), Stato.prendi('lib-altro').pdfCestino[0], () => {}); return [fatto, await PdfCache.presente(q.id + '@' + q.versione)]; }""", lid)
    ok(r == [True, True], 'E10 «Elimina per sempre»: i byte restano, servono al libro eliminato (%s)' % r); ctx.close()

    # E3: Drive, insieme a un libro nuovo. Il record di prima sa la versione del file, la scelta su Drive no: la numerazione non si sospende
    ctx, pg = pagina(); drive(pg, [{'id': 'drv1', 'name': 'Storia moderna.pdf'}], 'STO'); lid = unico(pg); pg.evaluate("async id => { const l = Stato.prendi(id); await Stato.salva({ ...l, pdf: [{ ...l.pdf[0], versione: '2026-01-01', pagine: 24 }] }); }", lid); pg.evaluate(RICCO, [lid, {}]); prima = pg.evaluate(DATI, lid); pg.evaluate("id => Stato.elimina(id)", lid)
    a = drive(pg, [{'id': 'drv1', 'name': 'Storia moderna.pdf'}, {'id': 'drv2', 'name': 'Early modern Europe.pdf'}], 'STO')
    ok(pg.evaluate(DATI, lid) == prima and pg.evaluate("id => Stato.prendi(id)?.pdf[0].versione", lid) == '2026-01-01' and len(pg.evaluate(LIBRI)) == 2 and a['ids'] == ['drv1', 'drv2'] and len(a['note']) == 1, 'E3 da Drive in gruppo: uno torna com’era, uno nasce (%s)' % a['note'])
    # E6: l'indice letto per un piano
    pg.evaluate("id => Stato.elimina(id)", lid); pg.evaluate("""async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); PdfCache.prendi = async () => new Uint8Array(1); TestoPdf.con = async (_, f) => f({ numPages: 24, getPageLabels: async () => null }); TestoPdf.pagina = async (_, n) => 'Pagina ' + n + ' con testo a sufficienza per non sembrare una scansione.'; }""")
    e6 = pg.evaluate("async () => { try { const f = await Biblioteca.leggiFonte('drv1', false, undefined, undefined, 'STO'); return f && f.nome; } catch (e) { return String(e); } }")
    ok(e6 == 'drv1' and not pg.evaluate(VIVO, lid) and pg.evaluate(DATI, lid) == prima, 'E6 indice letto per un piano: il libro eliminato resta nel cestino, intero (%s)' % e6)
    # 6g.1.y (24/12): un PDF di Drive fuori dalla Biblioteca, letto per un piano: il libro prende il nome del file, mai l'id; un libro che ha già quel nome, vivo o nel cestino, non si tocca
    LEGGI = "async ([id, m]) => { await Biblioteca.leggiFonte(id, false, undefined, undefined, m); return Stato.tutti('libro').filter(l => l.pdf.some(p => p.id === id)).map(l => [l.nome, l.pdf[0].nome]); }"
    TITOLI = "() => Stato.tutti('libro').map(l => l.nome + ' ' + l.pdf.map(p => p.id)).sort()"
    pg.evaluate("() => { const v = Drive.api; window.__nomi = { drvA: 'Istologia: tessuti.pdf', drvB: 'Contract Law.pdf', drvC: 'Storia moderna.pdf', drvD: 'Early modern Europe.pdf' }; Drive.api = async (u, o) => { const n = __nomi[u.replace('files/', '')]; if (o?.query?.fields !== 'name') return v(u, o); if (!n) throw new Error('Drive 404'); return { name: n }; }; }")
    r = [pg.evaluate(LEGGI, ['drvA', 'BIO']), pg.evaluate(LEGGI, ['drvB', 'DIR'])]; ok(r == [[['Istologia: tessuti', 'Istologia: tessuti.pdf']], [['Contract Law', 'Contract Law.pdf']]], '6g.1.y il libro nato da un piano ha il nome del file (%s)' % r)
    # il nome è già di un altro libro, eliminato (drvC, Storia moderna) o vivo (drvD, Early modern Europe): quello resta com'è, questo nasce a parte e il piano ne prende le pagine, non quelle dell'altro
    t = pg.evaluate(TITOLI); r = [pg.evaluate(LEGGI, [x, 'STO']) for x in ('drvC', 'drvD', 'drvZ')]; ora = pg.evaluate(TITOLI)
    ok(r == [[['Storia moderna', 'Storia moderna.pdf']], [['Early modern Europe', 'Early modern Europe.pdf']], [['drvZ', 'drvZ']]] and set(t) < set(ora) and len(ora) == len(t) + 3 and pg.evaluate(DATI, lid) == prima and not pg.evaluate(VIVO, lid), '6g.1.y nome già preso, da un libro nel cestino o vivo: quello non si tocca, il nuovo nasce a parte; Drive che non risponde: la fonte del piano c’è lo stesso, col suo id per nome (%s)' % r)
    FONTE = "ids => ids.map(([id, nome]) => { const x = fonteUnita({ vincoliAI: { sorgentiDriveIds: [id] } }, { fileId: id, nomeFile: nome, pagine: [3, 5] }); return x ? x.f.id : null; })"
    r = pg.evaluate(FONTE, [['drvC', 'Storia moderna.pdf'], ['drvD', 'Early modern Europe.pdf'], ['drv2', 'Early modern Europe.pdf']]); ok(r == ['drvC', 'drvD', 'drv2'], '6g.1.y due file con lo stesso nome: l’unità del piano apre il suo PDF, non l’altro (%s)' % r)
    pg.evaluate("() => { const l = Stato.tutti('libro').find(x => x.pdf.some(p => p.id === 'drvD')); return Stato.salva({ ...l, preferito: true }).then(() => Stato.elimina(l.id)); }"); pg.evaluate(LEGGI, ['drvD', 'STO']); r = pg.evaluate("() => Stato.tutti('libro').filter(x => x.pdf.some(p => p.id === 'drvD')).map(x => !!x.preferito)")
    ok(r == [True] and len(pg.evaluate(TITOLI)) == len(ora), '6g.1.y eliminato e riletto per un altro piano: torna lui coi suoi dati, non un terzo (%s)' % r)
    # 25/12: il nome che mancava arriva alla lettura dopo, sullo stesso libro; così anche per un libro nato con la versione online (145a0389), che aveva l'id di Drive per nome e per nome del file
    ONLINE = "async ([id, m, più]) => { await Stato.salva({ id: FontiStudio.idLibro(m, id), type: 'libro', updatedAt: 0, nome: id, materia: m, pdf: [{ nome: id, id, pagine: 24 }], fonte: 'auto', mappa: null, ...più }); }"
    TUTTO = "id => Stato.tutti('libro').filter(l => l.pdf.some(p => p.id === id)).map(l => [l.id, l.nome, l.pdf.length, l.risoluzioniStudio?.X?.intervalli[0].file || ''])"
    for d, m, più in (('1AbC-x_Y', 'DIR', {'risoluzioniStudio': {'X': {'libro': '1AbC-x_Y', 'intervalli': [{'file': '1AbC-x_Y', 'da': 3, 'a': 5}], 'quando': 5}}}), ('1Zz_9-K', 'BIO', {'indicePdf': '1Zz_9-K', 'indice': [{'capitolo': '1.%d Voce' % i, 'pagina': i} for i in (1, 2, 3)], 'mappa': {'fonte': 'mano', 'tratti': [{'pdfDa': 3, 'pdfA': 24, 'stampDa': 1}], 'affidabilita': 'esatta'}})): pg.evaluate(ONLINE, [d, m, più])
    pg.evaluate("() => Object.assign(__nomi, { drvZ: 'Modern Art.pdf', '1AbC-x_Y': 'Contract Law.pdf', '1Zz_9-K': 'Botanica.pdf' })"); [pg.evaluate(LEGGI, x) for x in (['drvZ', 'STO'], ['1AbC-x_Y', 'DIR'], ['1Zz_9-K', 'BIO'])]; r = [pg.evaluate(TUTTO, x) for x in ('drvZ', '1AbC-x_Y', '1Zz_9-K')]
    ok(r == [[['lib-sto-drvz', 'Modern Art', 1, '']], [['lib-dir-1abc-x-y', 'Contract Law', 1, '1AbC-x_Y']], [['lib-bio-1zz-9-k', 'Botanica', 1, '']]] and pg.evaluate(FONTE, [['1AbC-x_Y', '1AbC-x_Y']]) == ['1AbC-x_Y'], '6g.1.y nato con l’id per nome (anche online, anche con l’indice): resta un libro, stesso id e stesse pagine confermate, col nome vero (%s)' % r)
    pg.evaluate("async () => { const l = Stato.tutti('libro').find(x => x.nome === 'Modern Art'); await Stato.salva({ ...l, nome: 'Il mio titolo' }); }"); pg.evaluate(LEGGI, ['drvZ', 'STO']); ok(pg.evaluate(TUTTO, 'drvZ')[0][1] == 'Il mio titolo', '6g.1.y un titolo scelto dallo studente resta'); ctx.close()

    # 6g.1.y su due dispositivi (25/12, D): lo stesso nome di file, letto per un piano da ognuno prima della sincronia, nei due ordini. Con la versione online da una parte: il suo record di allora
    FINTI = "async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiStudio(); PdfCache.prendi = async () => new Uint8Array(1); TestoPdf.con = async (_, f) => f({ numPages: 24, getPageLabels: async () => null }); TestoPdf.pagina = async (_, n) => 'Pagina ' + n + ' con testo a sufficienza per non sembrare una scansione.'; Drive.api = async () => ({ name: 'Storia.pdf' }); }"
    LIBRI2 = "() => JSON.parse(JSON.stringify([...Stato.rec.values()].filter(r => r.type === 'libro')))"; UNISCI = "r => { Stato.unisci(r, 'unisci', true); }"
    for online in (False, True):
        for ia, ib in (('1AbC-x_Y', '1Zz_9-K'), ('1AbC-x_Y', '1AbC-x_Y')):
            for primo in (0, 1):
                (ca, a), (cb, q) = pagina(), pagina(); a.evaluate(FINTI); q.evaluate(FINTI)
                a.evaluate(ONLINE, [ia, 'STO', {}]) if online else a.evaluate(LEGGI, [ia, 'STO']); q.evaluate(LEGGI, [ib, 'STO']); x, y = (q, a) if primo else (a, q); y.evaluate(UNISCI, x.evaluate(LIBRI2)); x.evaluate(UNISCI, y.evaluate(LIBRI2))
                r = [g.evaluate(FONTE, [[ia, 'Storia.pdf'], [ib, 'Storia.pdf']]) for g in (a, q)]; n = [len(g.evaluate(LIBRI)) for g in (a, q)]
                ok(r == [[ia, ib]] * 2 and n == [len({ia, ib})] * 2, '6g.1.y due dispositivi%s, %s, ordine %d: ogni piano apre il suo PDF (%s, libri %s)' % (', uno con la versione online' if online else '', 'due file con lo stesso nome' if ia != ib else 'lo stesso file', primo, r, n)); ca.close(); cb.close()

    # E5, E7, E8, E11
    ctx, pg = pagina(); f = pdf('Principles of Microeconomics.pdf', 'Supply and demand.'); _, m = aggiungi(pg, f, 'Economia'); chiudi(m); lid = unico(pg); pg.evaluate(RICCO, [lid, {}]); prima = pg.evaluate(DATI, lid); pg.evaluate("id => Stato.elimina(id)", lid)
    pg.evaluate("""async id => { const q = Stato.rec.get(id).pdf[0], f = new File([await PdfCache.prendi(q.id, undefined, q.versione)], q.nome, { type: 'application/pdf' }); await BibliotecaUI.daDispositivo([f], 'ECO', '', undefined, { nome: 'Principles of Microeconomics' }); }""", lid); ok(pg.evaluate(VIVO, lid) and pg.evaluate(DATI, lid) == prima, 'E5 da «Studia › fonti»: il libro torna com’era')
    if pg.evaluate(VIVO, lid): pg.evaluate("id => Stato.elimina(id)", lid)
    r = pg.evaluate("""async id => { await caricaStrumentiQuiz(); const l = Centro.libroDa('ECO', { nome: 'Principles of Microeconomics', pdf: ['Principles of Microeconomics.pdf'] }, null); return [l.id === id, l.indice?.length, Object.keys(l.lettureStudio || {}).length, Object.keys(l.risoluzioniStudio || {}).length, l.preferito, (l.pdfCestino || []).length, !!l.deleted]; }""", lid); ok(r == [True, 2, 1, 1, True, 1, False], 'E7 Centro: indice, letture e pagine restano, il PDF è nel cestino (%s)' % r)
    r = pg.evaluate("""async () => { await Stato.salva({ id: FontiStudio.idLibro('STO', 'Lez 1.2'), type: 'libro', updatedAt: 0, nome: 'Lez 1.2', materia: 'STO', pdf: [{ nome: 'Lez 1.2.pdf', id: 'dA' }], fonte: 'auto', mappa: null, indice: [{ capitolo: 'A', pagina: 1 }] }); const id = FontiStudio.idLibro('STO', 'Lez 1.2'); Stato.elimina(id);
      serveGoogle = () => false; scegliFileDrive = async () => [{ id: 'dB', name: 'Lez 1_2.pdf' }]; await BibliotecaUI.daDrive('STO', ''); const l = Stato.rec.get(id); return [l.nome, !!l.deleted, l.pdf[0].id, Stato.tutti('libro').filter(x => x.nome === 'Lez 1_2').length]; }"""); ok(r == ['Lez 1.2', True, 'dA', 1], 'E8 titolo diverso, stesso id corto: due libri, quello eliminato resta (%s)' % r)
    r = pg.evaluate("""async () => { const id = 'lib-sto-diario'; await Stato.salva({ id, type: 'libro', updatedAt: 0, nome: 'Diario', materia: 'STO', pdf: [{ nome: 'Diario.pdf', id: 'dX' }], fonte: 'auto', mappa: null, indice: [{ capitolo: 'Privato', pagina: 1 }] }); Stato.elimina(id); Stato.rec.get(id).acc = 'altra@example.com'; const era = localStorage.getItem('imc-email'); localStorage.setItem('imc-email', JSON.stringify('io@example.com'));
      scegliFileDrive = async () => [{ id: 'dX', name: 'Diario.pdf' }]; await BibliotecaUI.daDrive('STO', ''); if (era === null) localStorage.removeItem('imc-email'); else localStorage.setItem('imc-email', era); return (Stato.prendi(id)?.indice || []).length; }"""); ok(r == 0, 'E11 il libro eliminato di un altro account non torna (%s)' % r)
    ctx.close()

    # E9: due dispositivi. A e B hanno la lapide; A riaggiunge il PDF
    ca, a = pagina(); drive(a, [{'id': 'drv9', 'name': 'Diritto commerciale.pdf'}], 'ECO'); lid = unico(a); a.evaluate(RICCO, [lid, {}]); prima = a.evaluate(DATI, lid); a.evaluate("id => Stato.elimina(id)", lid); lapide = a.evaluate("id => JSON.parse(JSON.stringify(Stato.rec.get(id)))", lid)
    cb, q = pagina(); q.evaluate("r => { Stato.unisci([r], 'unisci', true); }", lapide); a.wait_for_function("t => Date.now() > t", arg=lapide['updatedAt']); drive(a, [{'id': 'drv9', 'name': 'Diritto commerciale.pdf'}], 'ECO'); rec = a.evaluate("id => JSON.parse(JSON.stringify(Stato.rec.get(id)))", lid)
    q.evaluate("r => { Stato.unisci([r], 'unisci', true); }", rec); a.evaluate("r => { Stato.unisci([r], 'unisci', true); }", lapide)
    for x, nome in ((a, 'chi l’ha riaggiunto'), (q, 'l’altro dispositivo')): ok(x.evaluate(VIVO, lid) and x.evaluate(DATI, lid) == prima, 'E9 dopo la sync, %s: libro com’era' % nome)
    ca.close(); cb.close(); b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nERRORI: %d %s' % (len(err), err[:3])); raise SystemExit(1 if err else 0)
