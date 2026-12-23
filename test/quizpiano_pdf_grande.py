"""17/12/2026, allineamento 3 di «Prepara la giornata con i PDF oltre 10 MB» (scelta dell'utente): quiz del piano in Claude.
«Scelgo io le pagine» leggeva le etichette di pagina e «Genera il quiz» / «Le scrivo io» il testo scaricando il PDF intero
(Biblioteca.file → connettore di Drive, tetto 10 MB): in Claude un libro grande dava «⚠️ Drive ha rifiutato la richiesta».
Ora, se il PDF non arriva, le etichette dai blocchi di PdfPezzi (se ci sono) e il testo salvato della stessa versione
(FontiStudioDrive.alPosto col PdfLibro della Biblioteca: anche un PDF del dispositivo con la sua copia su Drive). Build vera dell'artefatto.
- A testo: biologia IT (PDF su Drive) e economics EN (PDF del dispositivo con copia su Drive), pagine 3-4 dal testo salvato, una
    riga per pagina come pdf.js ('spazi'); il passo dice che legge il testo salvato.
- B UI 360 px, economics EN: «Scelgo io le pagine» senza «⚠️» («Pagine del PDF»), 3-4 › Avanti › «Le scrivo io» apre il quiz
    leggero col testo delle pagine 3-4.
- C senza testo salvato: «Genera il quiz» spiega che il testo non è ancora su Drive (10 MB, PWA).
- nessun errore JS, niente scorrimento orizzontale.
Servizi simulati: window.claude (connettore «Google Drive»: rifiuto oltre 10 MB, testo salvato in base64), rete esterna bloccata."""
import os, json, subprocess, hashlib, base64
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
URL = ruolo_url(base + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MOD = '2026-12-01T10:00:00.000Z'
EOL = {
    'pdfG': ['Indice generale\n', 'Prefazione degli autori\n', 'La membrana cellulare\ncontiene un doppio strato fosfolipidico. ',
             'Il trasporto attivo usa ATP\nper spostare ioni contro gradiente.\n', 'I mitocondri producono energia.\n'],
    'pdfE': ['Contents\n', 'Preface\n', 'Market equilibrium occurs\nwhere demand meets supply. ', 'A price ceiling below equilibrium\ncreates a shortage.\n',
             'Elasticity measures responsiveness.\n'],
}
def testo_file(fid):
    corpo = json.dumps({'formato': 'imc-testo-1', 'id': fid, 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': EOL[fid]})
    return {'id': 'txt-' + fid, 'title': 'testo-' + fid + '-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json', 'mimeType': 'application/json',
            'modifiedTime': MOD, 'b64': base64.b64encode(corpo.encode()).decode()}
PDF = [{'id': 'pdfG', 'title': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '225503560'},
       {'id': 'pdfE', 'title': 'Mankiw economics.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '41943040'}]
CONNETTORE = """(files) => { window.__c = { chiamate: [], files };
  window.claude = { use: async c => c !== 'mcp' ? null : { callTool: async (s, tool, inp) => {
    __c.chiamate.push(tool + ':' + (inp.fileId || inp.query || ''));
    if (tool === 'search_files') { const m = /title contains '([^']+)'/.exec(inp.query || ''); return { payload: { files: __c.files.filter(f => !m || f.title.includes(m[1])) } }; }
    const f = __c.files.find(x => x.id === inp.fileId); if (!f) throw new Error('not found');
    if (tool === 'get_file_metadata') return { payload: f };
    if (f.mimeType === 'application/pdf') throw new Error('File too large for download, over limit of 10 MB. For downloading larger files, use the standard Google Drive API.');
    return { payload: { content: f.b64, mimeType: f.mimeType } }; } } };
}"""
# due libri della Biblioteca: biologia col PDF su Drive, economics col PDF del dispositivo e la sua copia su Drive (p.drive)
LIBRI = """async (mod) => { await caricaChunk('quiz-piano.js', () => typeof QuizPiano !== 'undefined');
  const libro = (mat, nome, pdf) => Stato.salva({ id: 'lib-' + mat, type: 'libro', updatedAt: 0, nome, materia: mat, fonte: 'auto', mappa: null, pdf: [pdf] }, true);
  libro('Biologia', 'Fasano bio', { nome: 'Fasano bio.pdf', id: 'pdfG', pagine: 5, driveModificato: mod });
  libro('Economics', 'Mankiw economics', { nome: 'Mankiw economics.pdf', id: 'locale-mk1', drive: 'pdfE', versione: 'b'.repeat(64), pagine: 5, driveModificato: mod }); }"""
TESTO = """async ([id, nome]) => { const passi = []; const t = await QuizPiano.interni.testo([{ id, nome, da: 3, a: 4 }], s => passi.push(s)); return { t, passi }; }"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(files):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.route('https://**/*', lambda r: r.abort())
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (typeof Stato !== 'undefined' && typeof CreaQuiz !== 'undefined' && !!document.querySelector('.tabbar'))")
        pg.evaluate(CONNETTORE, files); pg.evaluate(LIBRI, MOD)
        return pg, errs

    # ---------- A. testo delle pagine, IT ed EN ----------
    pg, errs = pagina(PDF + [testo_file('pdfG'), testo_file('pdfE')])
    a = pg.evaluate(TESTO, ['pdfG', 'Fasano bio.pdf'])
    ok(a['t'] == '[p. 3] La membrana cellulare contiene un doppio strato fosfolipidico.\n[p. 4] Il trasporto attivo usa ATP per spostare ioni contro gradiente.',
       'A IT: pagine 3-4 dal testo salvato, una riga per pagina: %r' % a['t'])
    ok(any('testo salvato' in p for p in a['passi']), 'A IT: il passo dice che legge il testo salvato: %s' % a['passi'])
    c = pg.evaluate("() => __c.chiamate")
    ok('download_file_content:pdfG' in c and 'download_file_content:txt-pdfG' in c, 'A IT: PDF intero chiesto e rifiutato, poi il testo salvato')
    e = pg.evaluate(TESTO, ['locale-mk1', 'Mankiw economics.pdf'])
    ok(e['t'].startswith('[p. 3] Market equilibrium occurs where demand meets supply.') and '[p. 4] A price ceiling' in e['t'],
       'A EN: PDF del dispositivo, pagine 3-4 dalla copia su Drive: %r' % e['t'][:60])

    # ---------- B. «Scelgo io le pagine» › «Le scrivo io» ----------
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); QuizPiano.daLibro(Stato.prendi('lib-Economics')); }")
    scelgo = pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine')
    pg.wait_for_function("() => document.querySelector('.qp')", timeout=10000)
    if scelgo.count(): scelgo.click()
    pg.get_by_label('Dalla pagina', exact=True).wait_for(timeout=15000)
    pg.wait_for_function("() => /Pagine (del PDF|stampate)|⚠|Non|non/.test(document.querySelector('.qp').textContent)", timeout=15000)
    qp = pg.locator('.qp').inner_text()
    ok('Pagine del PDF' in qp and '⚠' not in qp and 'rifiutato' not in qp, 'B: «Scelgo io le pagine» senza errore di Drive: %s' % qp[-120:].replace('\n', ' '))
    pg.get_by_label('Dalla pagina', exact=True).fill('3'); pg.get_by_label('Alla pagina', exact=True).fill('4')
    pg.get_by_role('button', name='Avanti', exact=True).click()
    pg.get_by_role('button', name='Le scrivo io', exact=True).click()
    pg.wait_for_function("() => !document.querySelector('.qp')", timeout=20000)
    # 23/12: il foglio si chiude prima che arrivi il chunk del quiz: si aspetta il testo nella casella (rosso in CI, 51351217232)
    pg.wait_for_function("() => [...document.querySelectorAll('textarea')].some(t => t.value.trim())", timeout=15000)
    t = pg.evaluate("() => [...document.querySelectorAll('textarea')].map(t => t.value).join(' ')")
    ok('[p. 3] Market equilibrium' in t and 'price ceiling' in t, 'B: «Le scrivo io» apre il quiz leggero col testo delle pagine 3-4: %r' % t[:70])
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'B: niente scorrimento orizzontale a 360 px')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'quizpiano_pdf_grande.png'))
    ok(not errs, 'A-B: nessun errore JS: %s' % errs[:3])
    pg.context.close()

    # ---------- C. senza testo salvato ----------
    pg, errs = pagina(PDF)
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); QuizPiano.daLibro(Stato.prendi('lib-Biologia')); }")
    pg.wait_for_function("() => document.querySelector('.qp')", timeout=10000)
    scelgo = pg.locator('.qp .voce-lista', has_text='Scelgo io le pagine')
    if scelgo.count(): scelgo.click()
    pg.get_by_label('Dalla pagina', exact=True).fill('3'); pg.get_by_label('Alla pagina', exact=True).fill('4')
    pg.get_by_role('button', name='Avanti', exact=True).click()
    pg.get_by_role('button', name='Genera il quiz', exact=True).click()
    pg.wait_for_function("() => /non è ancora su Drive|⚠/.test(document.querySelector('.qp [role=status]')?.textContent || '')", timeout=20000)
    s = pg.locator('.qp [role=status]').first.inner_text()
    ok('Il testo di «Fasano bio.pdf» non è ancora su Drive' in s and '10 MB' in s and 'PWA' in s, 'C: spiega che il testo non è ancora su Drive: %s' % s[:140])
    ok(not errs, 'C: nessun errore JS: %s' % errs[:3])
    pg.context.close()
    br.close()

srv.shutdown()
print('\n%d controlli falliti' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
