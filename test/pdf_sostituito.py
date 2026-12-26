"""24/12: un PDF aggiunto dal dispositivo, copiato su Drive e poi sostituito con «È una nuova versione» non andava mai su Drive (la versione nuova ereditava la copia della vecchia):
l'app lo diceva copiato, gli altri dispositivi aprivano il file vecchio e «Esci e cancella» contava le versioni vecchie e non la nuova. Dai pulsanti, 360 px, due dispositivi con un Drive finto.
- S1 A aggiunge, sincronizza, sostituisce, sincronizza: due copie su Drive, ognuna con la sua impronta; la versione di prima resta tra le precedenti con la sua copia;
- S2 B apre il libro e legge la versione nuova; S3 «Esci e cancella» con la versione nuova non ancora copiata avvisa, e la Biblioteca non dice «+ Drive»;
- S4 una copia con un'impronta diversa (libro colpito prima della correzione) non si apre al posto del PDF e non finisce nella cache col suo nome;
- S5 ciò che descrive il file vecchio (impronta, pagine, data e grandezza su Drive, figure, prova delle pagine) non passa al nuovo, scelto dal dispositivo o da Drive;
- S6 (casi di D) due sostituzioni di fila, dall'altro dispositivo, prima di ogni copia, con la copia vecchia in viaggio, ritorno alla versione di prima, «È un libro diverso»: ogni PDF attivo ha la SUA copia.
- S7 libro già colpito con l'app di prima: riparato nei due ordini, col contenuto controllato su Drive e sui due dispositivi; anche se X l'ha già riparato da solo prima che Y sincronizzi.
Simulati: Drive e accesso (fetch e GIS)."""
import hashlib, json, os, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, attesa
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(); err = []
def pezzo(f, da, a):
    with open(os.path.join(QUI, f), encoding='utf8') as x: t = x.read()
    return t[t.index(da) + (len(da) if da.endswith('"""') else 0):t.index(a, t.index(da) + len(da))]
FINTO = pezzo('copia_pdf_drive.py', 'FINTO = r"""', '"""'); ns = {}; exec(pezzo('v063_centro.py', 'def pdf_libro', 'PDF = os.path'), ns); D = tempfile.mkdtemp()
def pdf(nome, testo, dove):
    os.makedirs(os.path.join(D, dove), exist_ok=True); f = os.path.join(D, dove, nome); ns['pdf_libro'](f, {3: [testo]})
    with open(f, 'rb') as x: return f, hashlib.sha256(x.read()).hexdigest()
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
NOME = 'Storia economica.pdf'; F1, H1 = pdf(NOME, 'Prima edizione: il baratto.', 'uno'); F2, H2 = pdf(NOME, 'Seconda edizione: la moneta.', 'due'); F3, H3 = pdf(NOME, 'Terza edizione: il credito.', 'tre')
LIBRO = "() => Stato.tutti('libro').find(l => l.nome === 'Storia economica')"
def copie(pg): return {v['appProperties']['imcHash']: k for k, v in pg.evaluate('window.__drive.files').items() if v.get('bin')}
with sync_playwright() as p:
    b = p.chromium.launch(); cielo = {'files': {}, 'next': 1, 'log': []}
    def dispositivo(nome):
        cielo['next'] = 100000 * ('ABXY'.index(nome) + 1)   # id di file mai uguali fra due dispositivi
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(nome + ' pageerror: ' + str(e)))
        for h in ('accounts', 'apis'): ctx.route('**/%s.google.com/**' % h, lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        pg.add_init_script('window.__drive = ' + json.dumps(cielo) + ';' + FINTO); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("new Promise(r => setTimeout(() => { Drive.login(); r(); }, 300))"); fermo(pg); return pg
    def fermo(pg): pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    def sincronizza(pg): pg.evaluate("() => Drive.sincronizza()"); fermo(pg); pg.evaluate("() => conCopiaPdf()"); pg.evaluate("() => Drive.sincronizza()"); fermo(pg); cielo.update(pg.evaluate('window.__drive'))
    def aggiungi(pg, f, sostituisce):
        pg.locator('.tabbar button', has_text='Biblioteca').click(); pg.get_by_role('button', name='Aggiungi').first.click(); m = pg.locator('.foglio, dialog').last
        m.locator('select[aria-label="Materia"]').select_option(label='Economia'); m.locator('input[type=file]').set_input_files(f)
        if sostituisce: pg.get_by_role('button', name='È una nuova versione').click()
        pg.wait_for_function("() => [...document.querySelectorAll('.foglio [aria-live=polite], dialog [aria-live=polite]')].some(x => /aggiunt/.test(x.textContent))"); m.get_by_role('button', name='Fatto').click()

    # S1
    a = dispositivo('A'); a.evaluate("() => Stato.salva({ id: 'mat-ECO', type: 'materia', updatedAt: 0, codice: 'ECO', nome: 'Economia' })")
    aggiungi(a, F1, False); sincronizza(a); c1 = copie(a); ok(list(c1) == [H1], 'S1 la prima edizione è copiata su Drive')
    aggiungi(a, F2, True); sincronizza(a); c2 = copie(a); q = a.evaluate(LIBRO)['pdf']; prec = q[0].get('precedenti') or [{}]
    ok(len(q) == 1 and q[0]['id'] == 'locale-' + H2 and H2 in c2 and q[0].get('drive') == c2.get(H2), 'S1 la versione nuova ha la sua copia su Drive (copie %d, drive %s)' % (len(c2), q[0].get('drive')))
    ok(c2.get(H1) == c1[H1] and len(prec) == 1 and prec[0].get('drive') == c1[H1] and prec[0].get('nome') == NOME, 'S1 quella di prima resta su Drive e tra le precedenti, con la sua copia')
    # S2
    bb = dispositivo('B'); bb.wait_for_function("h => Stato.tutti('libro').some(l => l.pdf[0]?.id === 'locale-' + h)", arg=H2, timeout=15000)
    bb.locator('.tabbar button', has_text='Biblioteca').click(); bb.get_by_text('Economia', exact=False).first.click(); bb.locator('button', has_text='Storia economica').first.click(); bb.locator('button', has_text='File').first.click(); bb.get_by_role('button', name='Leggi ' + NOME).click()
    r = bb.evaluate("async h => { try { const d = await PdfCache.prendi('locale-' + h, undefined, h); return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', d)), x => x.toString(16).padStart(2, '0')).join(''); } catch (e) { return String(e.message); } }", H2)
    ok(r == H2, 'S2 l’altro dispositivo riceve la versione nuova (%s)' % r[:60]); ok(attesa(lambda: bb.wait_for_selector('.lettore canvas, .visore canvas', timeout=15000)), 'S2 e il lettore la apre')
    # S3
    a.evaluate("() => { window.__drive.rotto = true; }"); aggiungi(a, F3, True); a.add_init_script('window.__drive.rotto = true'); a.reload(); a.wait_for_selector('.tabbar'); a.locator('.tabbar button', has_text='Biblioteca').click(); a.get_by_text('Economia', exact=False).first.click()
    riga = a.locator('button', has_text='Storia economica').first.inner_text(); ok('Su questo dispositivo' in riga and '+ Drive' not in riga, 'S3 la Biblioteca non dice «+ Drive» finché non è copiata (%s)' % riga.replace('\n', ' · '))
    a.evaluate("() => { void Privacy.esci(true); }"); av = attesa(lambda: a.wait_for_selector('.dialogo-titolo:has-text("PDF solo su questo dispositivo")', timeout=15000)); avviso = a.locator('.dialogo').last.inner_text() if av else ''; ok('Non ancora su Drive: 1 PDF della Biblioteca.' in avviso, 'S3 «Esci e cancella» avvisa per il PDF nuovo e solo per lui (%s)' % avviso.replace('\n', ' ')[:140])
    if av: a.locator('.dialogo button.btn.neutro', has_text='Annulla').click()
    # S4: il libro come lo lasciava l'app di prima
    bb.evaluate("async ([h, id]) => { const l = Stato.tutti('libro').find(l => l.nome === 'Storia economica'); await Stato.salva({ ...l, pdf: [{ ...l.pdf[0], id: 'locale-' + h, versione: h, drive: id }] }); }", [H3, c1[H1]])
    r = bb.evaluate("async h => { let e = ''; try { await PdfCache.prendi('locale-' + h, undefined, h); } catch (x) { e = String(x.message); } return [e, await PdfCache.presente('locale-' + h + '@' + h)]; }", H3)
    ok('seleziona di nuovo il file' in r[0] and not r[1], 'S4 la copia di un altro file non si apre e non resta in cache (%s)' % r)
    # S5
    r = bb.evaluate("""async () => { await caricaBibliotecaUI(); await caricaFontiStudio(); await caricaChunk('mappa-libro.js', () => typeof MappaLibro !== 'undefined'); const v = { nome: 'A.pdf', id: 'locale-1', versione: '1', pagine: 100, drive: 'd1', driveModificato: 'm1', byte: 9, figure: 'm1', segmentoDa: 7 };
      const l = { id: 'x', type: 'libro', updatedAt: 1, nome: 'A', materia: 'ECO', fonte: 'auto', mappa: null, pdf: [v], prova: { quando: '2026-12-01', ok: 3, tot: 3 }, pagineMano: { 'X1': { incluse: [4] } } }, u = p => Biblioteca.unisci(l, 'x', 'ECO', 'A', '', p, 5);
      const loc = u({ nome: 'A.pdf', id: 'locale-2', versione: '2', pagine: 90 }), dri = u({ nome: 'A.pdf', id: 'D2' }); return [Object.keys(loc.pdf[0]).sort(), loc.pdf[0].pagine, Object.keys(dri.pdf[0]).sort(), 'prova' in loc, 'pagineMano' in loc]; }""")
    ok(r == [['id', 'nome', 'pagine', 'precedenti', 'segmentoDa', 'versione'], 90, ['id', 'nome', 'precedenti', 'segmentoDa'], False, False], 'S5 niente del file vecchio passa al nuovo (%s)' % r)
    # S6: con la funzione di «Aggiungi»; ogni caso è un libro suo, su due dispositivi
    cielo['rotto'] = False; x, y = dispositivo('X'), dispositivo('Y'); AGG = "async ([b, nome, nuova]) => { await caricaBibliotecaUI(); await BibliotecaUI.daDispositivo([new File([new Uint8Array(b)], nome, { type: 'application/pdf' })], 'ECO', '', () => nuova); }"
    # Drive è uno solo: i file dei due dispositivi si uniscono, di quello che hanno tutti e due vale l'ultimo scritto. 26/12: prima quelli di `da` sostituivano quelli di `a`, e una copia
    # appena caricata da `a` spariva (rosso a caso in S7 con la macchina carica)
    UNISCI = "f => { const m = window.__drive.files; for (const [k, v] of Object.entries(f)) if (!m[k] || (v.modifiedTime || '') >= (m[k].modifiedTime || '')) m[k] = v; return m; }"
    def scambia(da, a): sincronizza(da); da.evaluate(UNISCI, a.evaluate(UNISCI, da.evaluate('window.__drive.files'))); sincronizza(a)
    def giuste(pg, titolo): return pg.evaluate("""async t => { const v = []; for (const l of Stato.tutti('libro').filter(l => l.nome.startsWith(t))) for (const p of l.pdf) v.push([l.nome, p.id.slice(7, 11), window.__drive.files[p.drive]?.appProperties?.imcHash === p.id.slice(7), (p.precedenti || []).map(x => x.id.slice(7, 11) + (!x.drive || window.__drive.files[x.drive]?.appProperties?.imcHash === x.id.slice(7) ? '' : ' con la copia di un altro'))]); return v.sort(); }""", titolo)
    def caso(nome, titolo, mosse, atteso):
        f = [pdf(titolo + '.pdf', '%s %d' % (titolo, i), '%s%d' % (titolo, i)) for i in range(3)]; h = [k[1][:4] for k in f]
        def agg(pg, i, nuova=True):
            with open(f[i][0], 'rb') as z: pg.evaluate(AGG, [list(z.read()), titolo + '.pdf', nuova])
        mosse(agg); v, w = giuste(x, titolo), giuste(y, titolo); a = [[n, h[i], True, [h[k] for k in pr]] for n, i, pr in atteso]; ok(v == a and w == a, 'S6 %s: %s' % (nome, v if v == w else (v, w)))
    TRATTIENI = "() => { const f = window.fetch; window.fetch = async (u, o) => { if (o?.method === 'PUT') await new Promise(r => { window.__via = r; }); return f(u, o); }; window.__rimetti = () => { window.fetch = f; window.__via?.(); }; }"
    def viaggio(agg): agg(x, 0); x.evaluate(TRATTIENI); x.evaluate("() => { window.__copia = conCopiaPdf(); }"); x.wait_for_function("() => !!window.__via"); agg(x, 1); x.evaluate("() => { window.__rimetti(); return window.__copia; }"); scambia(x, y)
    caso('due sostituzioni di fila', 'Alfa', lambda g: (g(x, 0), scambia(x, y), g(x, 1), g(x, 2), scambia(x, y)), [['Alfa', 2, [1, 0]]])
    caso('sostituito sull’altro dispositivo', 'Beta', lambda g: (g(x, 0), scambia(x, y), g(y, 1), scambia(y, x)), [['Beta', 1, [0]]])
    caso('sostituito prima di ogni copia', 'Gamma', lambda g: (g(x, 0), g(x, 1), scambia(x, y)), [['Gamma', 1, [0]]])
    caso('ritorno alla versione di prima', 'Delta', lambda g: (g(x, 0), scambia(x, y), g(x, 1), scambia(x, y), g(x, 0), scambia(x, y)), [['Delta', 0, [1]]])
    caso('libro diverso', 'Epsilon', lambda g: (g(x, 0), scambia(x, y), g(x, 1, False), scambia(x, y)), [['Epsilon (2)', 1, []], ['Epsilon', 0, []]])
    caso('sostituito con la copia vecchia in viaggio', 'Zeta', viaggio, [['Zeta', 1, [0]]])
    # S8 (B): la versione sostituita, copiata su Drive, non prende mai il posto di quella nuova sull'altro dispositivo: si guarda il contenuto che si apre
    LEGGI = "async t => { const l = Stato.tutti('libro').find(l => l.nome === t), p = l.pdf[0], imp = async b => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join(''); return [l.pdf.length, p.id.slice(7), await imp(await PdfCache.intero(p.id, undefined, p.versione)), (p.precedenti || []).map(v => [v.id.slice(7), !!v.drive])]; }"
    f = [pdf('Lambda.pdf', 'Lambda %d' % i, 'Lambda%d' % i) for i in range(2)]
    for i in (0, 1):
        with open(f[i][0], 'rb') as z: x.evaluate(AGG, [list(z.read()), 'Lambda.pdf', True])
    scambia(x, y); uno = y.evaluate(LEGGI, 'Lambda'); scambia(y, x); scambia(x, y); due = [pg.evaluate(LEGGI, 'Lambda') for pg in (x, y)]; ok(uno == [1, f[1][1], f[1][1], [[f[0][1], True]]] and due == [uno, uno], 'S8 sostituito prima di ogni copia: l’altro dispositivo apre la versione nuova, anche dopo altri due giri; la vecchia sta fra le precedenti con la sua copia (%s)' % uno[2:])
    # S7: libro già colpito con l'app di prima, e l'altro dispositivo che tiene i byte vecchi sotto l'impronta nuova. Si guarda il CONTENUTO su Drive, non l'etichetta
    COLPITO = """async ([id, h0, h1, b0]) => { const l = Stato.prendi(id), p = l.pdf[0]; await Stato.salva({ ...l, pdf: [{ nome: p.nome, id: 'locale-' + h1, versione: h1, pagine: 1, drive: b0.drive, precedenti: [{ id: 'locale-' + h0, versione: h0, pagine: 1, quando: 5 }] }] }); if (b0.sporca) await PdfCache.conserva('locale-' + h1, new Uint8Array(b0.byte), h1); await Stato.scritto(); }"""
    LEGGE = """async ([id, h]) => { const p = Stato.prendi(id).pdf[0], f = window.__drive.files, imp = async b => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join('');
      const v = (p.precedenti || [])[0] || {}; let letto = ''; try { letto = await imp(await PdfCache.prendi(p.id, undefined, p.versione)); } catch (e) { letto = String(e.message); } return [letto === h, !!f[p.drive]?.bin && await imp(new Uint8Array(f[p.drive].bin)) === h, !!f[v.drive]?.bin && 'locale-' + await imp(new Uint8Array(f[v.drive].bin)) === v.id]; }"""
    for titolo, prima, bugia, dasolo in (('Eta', 'x', False, False), ('Theta', 'y', False, False), ('Iota', 'x', True, False), ('Kappa', 'y', True, False), ('Rho', 'y', False, True), ('Sigma', 'y', True, True)):
        f = [pdf(titolo + '.pdf', '%s %d' % (titolo, i), '%s%d' % (titolo, i)) for i in range(2)]; byte = []
        for q in f:
            with open(q[0], 'rb') as z: byte.append(list(z.read()))
        x.evaluate(AGG, [byte[0], titolo + '.pdf', True]); scambia(x, y); id_, dr = x.evaluate("t => { const l = Stato.tutti('libro').find(l => l.nome === t); return [l.id, l.pdf[0].drive]; }", titolo); x.evaluate("async ([b, h]) => { await PdfCache.conserva('locale-' + h, new Uint8Array(b), h); }", [byte[1], f[1][1]])
        if bugia:   # caricato dall'altro dispositivo con l'app di prima: etichetta del nuovo, contenuto del vecchio
            for pg in (x, y): pg.evaluate("([k, h0, h1, b]) => { const f = window.__drive.files; f[k] = { ...Object.values(f).find(x => x.appProperties?.imcHash === h0), id: k, appProperties: { imcHash: h1 }, bin: b, sha256Checksum: h0 }; }", ['bugia' + titolo, f[0][1], f[1][1], byte[0]])
        for pg, sporca in ((x, False), (y, True)): pg.evaluate(COLPITO, [id_, f[0][1], f[1][1], {'drive': dr, 'sporca': sporca, 'byte': byte[0]}])
        if dasolo: attesa(lambda: x.wait_for_function("([id, h]) => window.__drive.files[Stato.prendi(id).pdf[0].drive]?.sha256Checksum === h", arg=[id_, f[1][1]], timeout=20000))   # la sincronizzazione automatica di X ripara prima che tocchi a Y
        quanti = len(cielo['files']) + (1 if bugia else 0); uno, due = (x, y) if prima == 'x' else (y, x); scambia(uno, due); scambia(due, uno); scambia(uno, due); r = [pg.evaluate(LEGGE, [id_, f[1][1]]) for pg in (x, y)]
        ok(r == [[True] * 3] * 2 and len(cielo['files']) >= quanti, 'S7 libro già colpito, copia per primo %s%s: su Drive e sui due dispositivi c’è il PDF nuovo, il vecchio resta alla sua versione (%s)' % ('chi ha il file giusto' if prima == 'x' else 'chi ha i byte vecchi', (', con un file dall’etichetta sbagliata' if bugia else '') + (', X l’ha già riparato da solo' if dasolo else ''), r))
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI %d: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
