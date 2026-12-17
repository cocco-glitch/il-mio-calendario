"""17/12/2026, allineamento 1 di «Prepara la giornata con i PDF oltre 10 MB» (scelta dell'utente): Crea quiz in Claude.
Crea quiz scaricava il PDF intero dal connettore di Drive (tetto 10 MB) in due punti: la ricerca automatica delle fonti
(CreaQuiz.interni.leggi) e «Estrai pagine» delle fonti trovate (paginePdf → estrai). Ora, se il PDF non arriva, il testo salvato
della stessa versione (testoAlPosto → FontiStudioDrive.alPosto), come lettore e coda. Build vera dell'artefatto, Chromium 360 px.
- A leggi: biologia IT e economics EN, pagine scelte dalle parole chiave nel testo salvato; il PDF intero è chiesto e rifiutato.
- B «✨ Crea un quiz» › Cerca le fonti › «Estrai pagine» (economics EN, pagine 1-2): testo nel campo, formato 'spazi'; pagine fuori
    dal libro: «Scegli pagine PDF tra 1 e 2.».
- C senza testo salvato: leggi dice che il testo non è ancora su Drive (10 MB, PWA) e salta la fonte; «Estrai pagine» lo spiega.
- nessun errore JS, niente scorrimento orizzontale.
Servizi simulati: window.claude (connettore «Google Drive»: rifiuto oltre 10 MB, testo salvato in base64), Trova.fonti (ricerca su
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
EOL = {
    'pdfG': ['Prefazione e ringraziamenti degli autori del volume. ', 'La membrana cellulare\ncontiene un doppio strato fosfolipidico con proteine di trasporto. ',
             'Il trasporto attivo usa ATP\nper spostare ioni contro gradiente nella membrana.\n'],
    'pdfE': ['Market equilibrium occurs\nwhere demand meets supply at the equilibrium price. ', 'A price ceiling below equilibrium\ncreates a shortage of the good.\n'],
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
LEGGI = """async ([id, nome, chiavi, arg]) => { const passi = [];
  const r = await CreaQuiz.interni.leggi({ id, name: nome, mimeType: 'application/pdf', cartella: 'Libri', perche: [] }, chiavi, 20000, t => passi.push(t), arg);
  return { r, passi }; }"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(testi):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.route('https://**/*', lambda r: r.abort())
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("typeof Stato !== 'undefined' && typeof CreaQuiz !== 'undefined' && !!document.querySelector('.tabbar')")
        pg.evaluate(CONNETTORE, PDF + testi)
        return pg, errs

    # ---------- A. ricerca automatica (leggi), IT ed EN ----------
    pg, errs = pagina([testo_file('pdfG'), testo_file('pdfE')])
    a = pg.evaluate(LEGGI, ['pdfG', 'Fasano bio.pdf', ['membrana', 'trasporto'], 'membrana cellulare'])
    r = a['r'] or {}
    ok(r.get('pagine') == '2,3' and '[[Fasano bio, p. 2]]' in r.get('testo', '') and 'doppio strato fosfolipidico' in r.get('testo', ''),
       'A IT: pagine 2 e 3 dal testo salvato, la prefazione no: %s' % {k: r.get(k) for k in ('pagine',)})
    ok(any('testo salvato' in p for p in a['passi']), 'A IT: il passo dice che legge il testo salvato: %s' % a['passi'])
    c = pg.evaluate("() => __c.chiamate")
    ok('download_file_content:pdfG' in c and 'download_file_content:txt-pdfG' in c, 'A IT: PDF intero chiesto e rifiutato, poi il testo salvato')
    e = pg.evaluate(LEGGI, ['pdfE', 'Mankiw economics.pdf', ['equilibrium', 'demand'], 'market equilibrium'])['r'] or {}
    ok('[[Mankiw economics, p. 1]]' in e.get('testo', '') and 'demand meets supply' in e.get('testo', ''), 'A EN: pagina 1 dal testo salvato: %s' % e.get('pagine'))

    # ---------- B. «Estrai pagine» dalla scheda ----------
    pg.evaluate("""() => { Trova.fonti = async () => [{ id: 'pdfE', name: 'Mankiw economics.pdf', mimeType: 'application/pdf', cartella: 'Libri', perche: ['equilibrium'] }];
      document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); void CreaQuiz.nuovo({ argomento: 'Market equilibrium', materia: 'Economics' }); }""")
    pg.get_by_role('button', name='Cerca le fonti nel Drive').click()
    pg.get_by_role('button', name='Estrai pagine').first.wait_for(timeout=8000)
    pg.get_by_text('Avanzate (facoltative)').click()   # il campo delle pagine sta in «Avanzate»
    campo = pg.locator('fieldset:has(legend:text("Estratti PDF")) input.campo')
    campo.fill('1-2')
    pg.get_by_role('button', name='Estrai pagine').first.click()
    pg.wait_for_function("() => /Pagine estratte|Scegli pagine|non è ancora|rifiutato/.test(document.querySelector('fieldset p[role=status]')?.textContent || '')", timeout=10000)
    st = pg.evaluate("() => document.querySelector('fieldset p[role=status]').textContent")
    tx = pg.evaluate("() => document.querySelector('.foglio textarea, [role=dialog] textarea').value")
    ok(st == 'Pagine estratte: 1, 2', 'B stato: %r' % st)
    ok('[[Mankiw economics.pdf, p. 1]]\nMarket equilibrium occurs where demand meets supply at the equilibrium price.' in tx and 'creates a shortage of the good.' in tx,
       'B testo delle pagine nel campo, formato spazi: %r' % tx[:160])
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'B 360 px senza scorrimento')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'creaquiz_pdf_grande_B.png'))
    campo.fill('5')
    pg.get_by_role('button', name='Estrai pagine').first.click()
    pg.wait_for_function("() => /Scegli pagine/.test(document.querySelector('fieldset p[role=status]')?.textContent || '')", timeout=8000)
    ok(pg.evaluate("() => document.querySelector('fieldset p[role=status]').textContent") == 'Scegli pagine PDF tra 1 e 2.', 'B pagine fuori dal libro: limite dal testo salvato')
    ok(not errs, 'A/B nessun errore JS (%s)' % errs[:2])
    pg.context.close()

    # ---------- C. senza testo salvato ----------
    pg, errs = pagina([])
    a = pg.evaluate(LEGGI, ['pdfG', 'Fasano bio.pdf', ['membrana'], 'membrana'])
    ok(a['r'] is None and any('non è ancora su Drive' in p and '10 MB' in p for p in a['passi']), 'C leggi salta la fonte e lo spiega: %s' % a['passi'][-1:])
    pg.evaluate("""() => { Trova.fonti = async () => [{ id: 'pdfG', name: 'Fasano bio.pdf', mimeType: 'application/pdf', cartella: 'Libri', perche: ['membrana'] }];
      document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); void CreaQuiz.nuovo({ argomento: 'Membrana cellulare', materia: 'Biologia' }); }""")
    pg.get_by_role('button', name='Cerca le fonti nel Drive').click()
    pg.get_by_role('button', name='Estrai pagine').first.click()
    pg.wait_for_function("() => /non è ancora|rifiutato/.test(document.querySelector('fieldset p[role=status]')?.textContent || '')", timeout=10000)
    st = pg.evaluate("() => document.querySelector('fieldset p[role=status]').textContent")
    ok(st.startswith('Il testo di «Fasano bio.pdf» non è ancora su Drive') and 'PWA' in st, 'C «Estrai pagine» lo spiega: %r' % st[:120])
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'creaquiz_pdf_grande_C.png'))
    ok(not errs, 'C nessun errore JS (%s)' % errs[:2])
    br.close()

srv.shutdown()
print('\n%s' % ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
