"""17/12/2026, allineamento 4 di «Prepara la giornata con i PDF oltre 10 MB» (scelta dell'utente): Centro, «Ripara errori»
dell'indice e 📎 «Pagine da un libro» in Claude. Scaricavano il PDF intero (Biblioteca.file / PdfCache.prendi → connettore di
Drive, tetto 10 MB): in Claude un libro grande dava «Drive ha rifiutato la richiesta». Ora, se il PDF non arriva, il testo salvato
della stessa versione (pdfOTesto → FontiStudioDrive.alPosto); «Ripara errori» prova prima il PDF a blocchi (PdfPezzi).
Build vera dell'artefatto, Chromium 360 px.
- A Centro (testiPagine, materiale e verifica delle citazioni): biologia IT (PDF del dispositivo con copia su Drive) ed economics EN
    (PDF trovato su Drive per nome), pagine 3-4 dal testo salvato in formato 'spazi'.
- B «Ripara errori», biologia IT: pagina con una cifra in più, voce ripetuta, argomento mancante, cercati nel testo salvato
    (libro spostato di 2 pagine): le tre proposte come col PDF vero.
- C 📎 di «Scrivi o importa domande» (18/12: il modulo «Crea un quiz» è tolto), economics EN: libro › «3-4» › nel campo il testo delle pagine 3-4 citato «[[… p. 3-4.pdf, p. 3]]»;
    Biblioteca.perAppunti dà agli Appunti un file di testo con le pagine 3-4.
- D senza testo salvato: Centro e 📎 spiegano che il testo non è ancora su Drive (10 MB, PWA).
- nessun errore JS, niente scorrimento orizzontale.
Servizi simulati: window.claude (connettore «Google Drive»: rifiuto oltre 10 MB, ricerca per titolo, testo salvato in base64),
rete esterna bloccata."""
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
ARG = {1: '1.1 La cellula', 4: '1.2 La membrana', 7: '2.1 Il nucleo', 10: '2.2 I ribosomi', 13: '2.3 Il Golgi', 16: '3.1 Il DNA', 18: '3.2 La replicazione', 20: '3.3 La trascrizione'}
# biologia: 22 pagine PDF, il libro comincia a pagina PDF 3 (pagina 1 stampata); una riga per elemento come la PWA ('eol')
BIO = ['Biologia da riparare\n', 'Indice\n' + ''.join('%s ..... %d\n' % (t, n) for n, t in ARG.items())] + \
      [''.join(x + '\n' for x in ([ARG[n]] if n in ARG else []) + ['Pagina %d del libro con il testo della spiegazione.' % n]) for n in range(1, 21)]
ECO = ['Contents\n', 'Preface\n', 'Market equilibrium occurs\nwhere demand meets supply. ', 'A price ceiling below equilibrium\ncreates a shortage.\n',
       'Elasticity measures responsiveness.\n']
EOL = {'pdfG': BIO, 'pdfE': ECO}
def testo_file(fid):
    corpo = json.dumps({'formato': 'imc-testo-1', 'id': fid, 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': EOL[fid]})
    return {'id': 'txt-' + fid, 'title': 'testo-' + fid + '-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json', 'mimeType': 'application/json',
            'modifiedTime': MOD, 'b64': base64.b64encode(corpo.encode()).decode()}
PDF = [{'id': 'pdfG', 'title': 'Biologia da riparare.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '225503560'},
       {'id': 'pdfE', 'title': 'Mankiw economics.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '41943040'}]
CONNETTORE = """(files) => { window.__c = { chiamate: [], files };
  window.claude = { use: async c => c !== 'mcp' ? null : { callTool: async (s, tool, inp) => {
    __c.chiamate.push(tool + ':' + (inp.fileId || inp.query || ''));
    if (tool === 'search_files') { const m = /(?:title|name) (?:contains|=) '([^']+)'/.exec(inp.query || ''); return { payload: { files: __c.files.filter(f => !m || f.title.includes(m[1])) } }; }
    const f = __c.files.find(x => x.id === inp.fileId); if (!f) throw new Error('not found');
    if (tool === 'get_file_metadata') return { payload: f };
    if (f.mimeType === 'application/pdf') throw new Error('File too large for download, over limit of 10 MB. For downloading larger files, use the standard Google Drive API.');
    return { payload: { content: f.b64, mimeType: f.mimeType } }; } } };
}"""
LIBRI = """async (mod) => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  await caricaStrumentiQuiz(); await caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined');   // come la scheda Indice della Biblioteca
  await caricaChunk('diagnosi-indice.js', () => typeof DiagnosiIndice !== 'undefined');
  const v = [['1.1 La cellula', 1], ['1.2 La membrana', 4], ['2.1 Il nucleo', 7], ['2.2 I ribosomi', 100], ['2.3 Il Golgi', 13], ['3.1 Il DNA', 16], ['3.1 Il DNA', 16], ['3.3 La trascrizione', 20]];
  Stato.salva({ id: 'lib-bio', type: 'libro', updatedAt: 0, nome: 'Biologia da riparare', materia: 'Biologia', fonte: 'auto', mappa: null,
    indice: v.map(([capitolo, pagina]) => ({ capitolo, pagina })),
    pdf: [{ nome: 'Biologia da riparare.pdf', id: 'locale-bio1', drive: 'pdfG', versione: 'a'.repeat(64), pagine: 22, driveModificato: mod }] }, true);
  Stato.salva({ id: 'lib-eco', type: 'libro', updatedAt: 0, nome: 'Mankiw economics', materia: 'Economics', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Mankiw economics.pdf', id: 'locale-mk1', drive: 'pdfE', versione: 'b'.repeat(64), pagine: 5, driveModificato: mod }] }, true); }"""
CENTRO = """async ([pdf]) => { const passi = [];
  const l = { id: 'x', nome: 'Libro', materia: 'M', pdf: [pdf] };
  try { const t = await CentroUI.interni.testiPagine(l, [3, 4], m => passi.push(m)); return { t: Object.fromEntries(t), passi }; }
  catch (e) { return { e: e.message, passi }; } }"""
PAGINE = """() => { window.__pr = Biblioteca.perAppunti().then(r => r && r !== 'dev' ? r.f.text().then(t => ({ nome: r.f.name, tipo: r.f.type, t, n: (r.pagine || []).length })) : r, e => ({ e: e.message })); }"""   # la promessa resta in pagina: finisce solo dopo le scelte nei dialoghi

def scegli_libro(pg, nome, pagine):
    pg.locator('dialog button', has_text=nome).first.click()
    pg.locator('dialog input').last.wait_for(state='visible')
    pg.locator('dialog input').last.fill(pagine)
    pg.locator('dialog button', has_text='Inserisci').click()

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

    # ---------- A. Centro: testo delle pagine 3-4, IT ed EN ----------
    pg, errs = pagina(PDF + [testo_file('pdfG'), testo_file('pdfE')])
    a = pg.evaluate(CENTRO, [{'nome': 'Biologia da riparare.pdf', 'id': 'locale-bio1', 'drive': 'pdfG', 'versione': 'a' * 64, 'pagine': 22, 'driveModificato': MOD}])
    ok(a.get('t') == {'3': '1.1 La cellula Pagina 1 del libro con il testo della spiegazione.', '4': 'Pagina 2 del libro con il testo della spiegazione.'},
       'A IT: PDF del dispositivo, pagine 3-4 dalla copia su Drive: %s' % a)
    e = pg.evaluate(CENTRO, [{'nome': 'Mankiw economics.pdf'}])
    ok(e.get('t') == {'3': 'Market equilibrium occurs where demand meets supply.', '4': 'A price ceiling below equilibrium creates a shortage.'},
       'A EN: PDF trovato su Drive per nome, pagine 3-4 dal testo salvato: %s' % e)
    c = pg.evaluate("() => __c.chiamate")
    ok('download_file_content:pdfE' in c and 'download_file_content:txt-pdfE' in c, 'A EN: PDF intero chiesto e rifiutato, poi il testo salvato')

    # ---------- B. «Ripara errori» dell'indice dal testo salvato ----------
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); void DiagnosiIndice.apri(Stato.prendi('lib-bio'), () => {}); }")
    pg.wait_for_function("() => document.querySelector('.foglio .dx-lista') || /⚠|Non |non /.test(document.querySelector('.dx-ripara [role=status]')?.textContent || '')", timeout=30000)
    fg = pg.locator('.foglio')
    righe = fg.locator('.dx-lista li').all_inner_texts()
    ok(len(righe) == 3 and '2.2 I ribosomi: p. 100 → 10' in righe[0] and 'ripetuto' in righe[1] and '3.2 La replicazione → p. 18' in righe[2],
       'B: le tre proposte dal testo salvato, come col PDF vero: %s' % (righe or fg.inner_text()[:160]))
    ok(not pg.evaluate("() => { const e = document.querySelector('.foglio'); return e.scrollWidth > e.clientWidth + 1; }"), 'B: a 360 px il foglio non scorre di lato')
    pg.wait_for_function("() => document.querySelector('.foglio').getAnimations({ subtree: true }).every(a => a.playState !== 'running')")   # foto dopo l'entrata del foglio
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'centro_appunti_pdf_grande_B.png'))
    fg.locator('button', has_text='Annulla').click()

    # ---------- C. 📎 «Pagine da un libro»: Crea quiz e Appunti ----------
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); CreaQuiz.leggero({ titolo: 'Market equilibrium', materia: 'Economics' }); }")
    pg.get_by_text('Pagine di riferimento (facoltative)').click()   # 18/12: il 📎 sta in «Scrivi o importa» (modulo «Crea un quiz» tolto)
    pg.get_by_role('button', name='Pagine da un libro o dal dispositivo').click()
    scegli_libro(pg, 'Mankiw economics', '3-4')
    pg.wait_for_function("() => /Pagine estratte|non è ancora|Scegli pagine/.test(document.querySelector('fieldset')?.closest('form, .foglio, main, body').textContent)", timeout=20000)
    campo = pg.evaluate("() => [...document.querySelectorAll('textarea')].map(t => t.value).join(' ')")
    ok('[[Mankiw economics p. 3-4.pdf, p. 3]]' in campo and 'demand meets supply' in campo and 'price ceiling' in campo,
       'C Crea quiz: il testo delle pagine 3-4 nel campo, citato col nome del PDF: %r' % campo[:120])
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'C: niente scorrimento orizzontale a 360 px')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'centro_appunti_pdf_grande_C.png'))
    pg.evaluate(PAGINE)
    scegli_libro(pg, 'Biologia da riparare', '3-4')
    r = pg.evaluate("() => __pr")
    ok(r and r.get('tipo') == 'text/plain' and r.get('nome') == 'Biologia da riparare p. 3-4.txt' and r.get('n') == 22
       and r.get('t', '').startswith('[p. 3] 1.1 La cellula Pagina 1') and '[p. 4] Pagina 2' in r.get('t', ''),
       'C Appunti: file di testo con le pagine 3-4 dal testo salvato: %s' % r)
    ok(not errs, 'A-C: nessun errore JS: %s' % errs[:3])
    pg.context.close()

    # ---------- D. senza testo salvato ----------
    pg, errs = pagina(PDF)
    e = pg.evaluate(CENTRO, [{'nome': 'Mankiw economics.pdf'}])
    ok(e.get('e', '').startswith('Il testo di «Mankiw economics.pdf» non è ancora su Drive') and '10 MB' in e.get('e', '') and 'PWA' in e.get('e', ''),
       'D Centro: spiega che il testo non è ancora su Drive: %s' % e.get('e', e)[:120])
    pg.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); CreaQuiz.leggero({ titolo: 'Market equilibrium', materia: 'Economics' }); }")
    pg.get_by_text('Pagine di riferimento (facoltative)').click()   # 18/12: il 📎 sta in «Scrivi o importa» (modulo «Crea un quiz» tolto)
    pg.get_by_role('button', name='Pagine da un libro o dal dispositivo').click()
    scegli_libro(pg, 'Mankiw economics', '3-4')
    pg.wait_for_function("() => /non è ancora su Drive/.test(document.querySelector('fieldset')?.parentElement.textContent || '')", timeout=20000)
    ok('non è ancora su Drive' in pg.locator('fieldset', has_text='Estratti PDF').inner_text(), 'D Crea quiz: il 📎 spiega che il testo non è ancora su Drive')
    ok(not errs, 'D: nessun errore JS: %s' % errs[:3])
    pg.context.close()
    br.close()

srv.shutdown()
print('\n%d controlli falliti' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
