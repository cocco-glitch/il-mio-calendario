"""17/12/2026, allineamento 2 di «Prepara la giornata con i PDF oltre 10 MB» (scelta dell'utente): Strumenti quiz in Claude.
Raccolta fonti › «📏 Misura pagine» e foglio «⚙️ Pagine» › «👁️ Mostra» scaricavano il PDF intero dal connettore di Drive
(tetto 10 MB): in Claude un libro grande dava «Drive ha rifiutato la richiesta». Ora, se il PDF non arriva, il testo salvato della
stessa versione (testoAlPosto → FontiStudioDrive.alPosto); la pagina vera dai blocchi di PdfPezzi se ci sono, se no le sue righe.
Build vera dell'artefatto, Chromium 360 px.
- A Misura, biologia IT e economics EN: numeri stampati letti dal testo salvato → mappa «pagine stimate», lettura misurata; il PDF
    intero è chiesto e rifiutato, poi il testo salvato.
- B «👁️ Mostra» senza blocchi: la nota dice inizio e fine della pagina dal testo salvato; nessun «⚠️».
- C senza testo salvato: la misura apre con la spiegazione (testo non ancora su Drive, 10 MB, PWA), non col rifiuto grezzo.
- nessun errore JS, niente scorrimento orizzontale.
Servizi simulati: window.claude (connettore «Google Drive»: rifiuto oltre 10 MB, testo salvato in base64), Drive.cerca (ricerca su
Drive), rete esterna bloccata."""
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
FRASI = {
    'pdfG': ['La membrana cellulare contiene un doppio strato fosfolipidico con proteine di trasporto.',
             'Il trasporto attivo usa ATP per spostare ioni contro gradiente nella membrana.',
             'I mitocondri producono energia attraverso la respirazione cellulare aerobica.'],
    'pdfE': ['Market equilibrium occurs where demand meets supply at the equilibrium price.',
             'A price ceiling below equilibrium creates a shortage of the good.',
             'Elasticity measures how much quantity responds to a change in price.'],
}
def pagine(fid, scarto):
    """8 pagine in formato 'eol': titolo, testo, numero stampato in fondo (pagina del libro = pagina del PDF − scarto)."""
    f = FRASI[fid]
    return ['Capitolo %d\n%s\n%s %s\n%d\n' % (1 + i // 4, f[i % 3], f[(i + 1) % 3], f[(i + 2) % 3], i + 1 - scarto) if i >= scarto
            else 'Indice generale del volume e ringraziamenti degli autori\n' for i in range(8)]
EOL = {'pdfG': pagine('pdfG', 2), 'pdfE': pagine('pdfE', 1)}
def testo_file(fid):
    corpo = json.dumps({'formato': 'imc-testo-1', 'id': fid, 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': EOL[fid]})
    return {'id': 'txt-' + fid, 'title': 'testo-' + fid + '-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json', 'mimeType': 'application/json',
            'modifiedTime': MOD, 'b64': base64.b64encode(corpo.encode()).decode()}
PDF = {'pdfG': {'id': 'pdfG', 'title': 'Fasano bio.pdf', 'name': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '225503560'},
       'pdfE': {'id': 'pdfE', 'title': 'Mankiw economics.pdf', 'name': 'Mankiw economics.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '41943040'}}
CONNETTORE = """(files) => { window.__c = { chiamate: [], files };
  window.claude = { use: async c => c !== 'mcp' ? null : { callTool: async (s, tool, inp) => {
    __c.chiamate.push(tool + ':' + (inp.fileId || inp.query || ''));
    if (tool === 'search_files') { const m = /title contains '([^']+)'/.exec(inp.query || ''); return { payload: { files: __c.files.filter(f => !m || f.title.includes(m[1])) } }; }
    const f = __c.files.find(x => x.id === inp.fileId); if (!f) throw new Error('not found');
    if (tool === 'get_file_metadata') return { payload: f };
    if (f.mimeType === 'application/pdf') throw new Error('File too large for download, over limit of 10 MB. For downloading larger files, use the standard Google Drive API.');
    return { payload: { content: f.b64, mimeType: f.mimeType } }; } } };
}"""
RACCOLTA = """([materia, file]) => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove());
  // la ricerca della raccolta è simulata; il resto (testo salvato in «Testi») passa dal connettore
  const cerca = window.__cerca = window.__cerca || Drive.cerca, cartelle = window.__cartelle = window.__cartelle || Drive.cercaCartelle;
  Drive.cerca = async (n, ...x) => n === materia ? [file] : ['syllabus', 'programma', 'appell'].includes(n) ? [] : cerca(n, ...x);
  Drive.cercaCartelle = async (n, ...x) => n === materia ? [] : cartelle(n, ...x);
  document.getElementById('prova-fonti')?.remove();
  const r = StrumentiQuiz.raccoltaFonti(() => materia); r.el.id = 'prova-fonti'; document.querySelector('main, .contenuto, body').prepend(r.el); }"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(files):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.route('https://**/*', lambda r: r.abort())
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (typeof Stato !== 'undefined' && typeof Drive !== 'undefined' && !!document.querySelector('.tabbar'))")
        pg.evaluate("() => caricaStrumentiQuiz()")
        pg.evaluate(CONNETTORE, files)
        return pg, errs
    def misura(pg, materia, fid):
        pg.evaluate(RACCOLTA, [materia, PDF[fid]])
        pg.locator('#prova-fonti').get_by_role('button', name='Cerca materiale su Drive').click()
        bm = pg.locator('#prova-fonti button[aria-label^="Misura pagine e leggibilità di "]').first
        bm.wait_for(timeout=8000)
        nome = bm.get_attribute('aria-label')[len('Misura pagine e leggibilità di '):]   # MasterPrompt.nomeLibro del file
        bm.click()
        esito = pg.locator('#prova-fonti .riga:has(button[aria-label="Misura pagine e leggibilità di %s"]) span[role=status]' % nome)
        pg.wait_for_function("e => !/scarico|leggo|Leggo/.test(e.textContent)", arg=esito.element_handle(), timeout=15000)
        return nome, esito.text_content()

    # ---------- A. Misura dal testo salvato, IT ed EN ----------
    pg, errs = pagina(list(PDF.values()) + [testo_file('pdfG'), testo_file('pdfE')])
    for materia, fid in [('Biologia', 'pdfG'), ('Economics', 'pdfE')]:
        nome, e = misura(pg, materia, fid)
        ok('pagine stimate' in e and 'lettura' in e and 'rifiutato' not in e, 'A %s: numeri stampati e lettura dal testo salvato: %s' % (materia, e))
        c = pg.evaluate("() => __c.chiamate")
        ok('download_file_content:' + fid in c and 'download_file_content:txt-' + fid in c, 'A %s: PDF intero chiesto e rifiutato, poi il testo salvato' % materia)

    # ---------- B. «👁️ Mostra» senza blocchi: righe dal testo salvato ----------
    pg.locator('#prova-fonti button[aria-label^="Pagine di "]').first.click()
    pg.get_by_text('leggo io i numeri (ancore)').click()
    pg.get_by_label('Pagina del PDF da guardare').fill('3')
    pg.get_by_role('button', name='Mostra la pagina del PDF').click()
    nota = pg.locator('p[aria-live=polite]:has-text("pagina 3")').first
    nota.wait_for(timeout=10000)
    pg.wait_for_function("e => !/^Carico/.test(e.textContent)", arg=nota.element_handle(), timeout=15000)
    t = nota.text_content()
    ok('solo come testo' in t and '«Capitolo 1»' in t and '«2»' in t and '⚠️' not in t, 'B: inizio e fine della pagina 3 dal testo salvato: %s' % t)
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'B: niente scorrimento orizzontale a 360 px')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'strumentiquiz_pdf_grande.png'))
    ok(not errs, 'A-B: nessun errore JS: %s' % errs[:3])
    pg.context.close()

    # ---------- C. senza testo salvato ----------
    pg, errs = pagina(list(PDF.values()))
    nome, e = misura(pg, 'Biologia', 'pdfG')
    ok(e.replace('⚠️', '').strip().startswith('Il testo di «Fasano bio.pdf» non è ancora su Drive') and '10 MB' in e and 'PWA' in e, 'C: spiega che il testo non è ancora su Drive: %s' % e)
    ok(not errs, 'C: nessun errore JS: %s' % errs[:3])
    pg.context.close()
    br.close()

srv.shutdown()
print('\n%d controlli falliti' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
