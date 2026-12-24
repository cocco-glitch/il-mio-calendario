"""17/12/2026 (segnalazione dell'utente, foto da iPad): in Claude «Prepara la giornata» si fermava con
«Drive ha rifiutato la richiesta: File too large for download, over limit of 10 MB…». La coda scaricava il PDF intero dal connettore
di Drive di Claude (tetto 10 MB a download) e non passava dal testo salvato, come invece fanno lettore e pagine scelte (B1).
Provato nella build vera dell'artefatto (dist-artefatto/) in Chromium a 360 px, con il connettore simulato al suo confine (callTool).
- A libro della Biblioteca (PDF da 225 MB, biologia IT) con il testo salvato su Drive: «Prepara la giornata» crea i lavori dal testo
    salvato; pagine identiche al formato 'spazi' della PWA (stessa `versione`); nessun «Drive ha rifiutato» a schermo.
- B fonte Drive del piano senza libro in Biblioteca (economics EN, 40 MB): stessa cosa per l'altro ramo della coda.
- C stesso PDF SENZA testo salvato: a schermo la spiegazione (10 MB, aprirlo nella PWA), non l'errore grezzo; nessun lavoro.
- D conversione 'eol' → 'spazi' esatta su elementi di pdf.js di due materie e due lingue, pagina vuota compresa.
- E/F/G (seconda foto dell'utente, 17/12: «Il testo di «fonte-locale-8814…» non è ancora su Drive… Item not found: locale-…»): il piano
    ha come fonte l'id «locale-<sha256>» di un PDF caricato da un dispositivo. E: il libro in Biblioteca ha sostituito quel PDF con la
    copia di Drive (id vecchio in `precedenti`) → lavori dal testo salvato. F: nessun libro, il piano sa solo il nome del file → stesso
    file per nome su Drive e suo testo salvato (economics EN). G: né libro né nome → spiegazione senza l'id grezzo «fonte-locale-…».
- nessun errore JS, niente scorrimento orizzontale a 360 px.
Servizi simulati: window.claude (connettore «Google Drive»: search_files, get_file_metadata, download_file_content con il rifiuto
oltre 10 MB e il testo salvato in base64), nessuna chiave AI (la coda crea i lavori e si ferma), rete esterna bloccata."""
import os, json, subprocess, hashlib, base64
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, base = servi(os.path.join(RAD, 'dist-artefatto'))
URL = ruolo_url(base + 'index.html', 'owner')
err = []
def aspetta_lavori(pg, sigla):
    try: attendi_async(pg, "async () => (" + LAVORI + ")().then(x => x.length > 0)", timeout=15000); return True
    except Exception: ok(False, sigla + ' nessun lavoro creato; a schermo: %r' % pg.evaluate(STATO)[-220:]); return False
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MOD = '2026-12-01T10:00:00.000Z'
# testo salvato dalla PWA in formato 'eol' (ogni elemento seguito da spazio o a capo)
EOL = {
    'pdfG': ['La membrana cellulare\ncontiene un doppio strato fosfolipidico. ', 'Il trasporto attivo usa ATP\nper spostare ioni contro gradiente.\n', ''],
    'pdfE': ['Market equilibrium occurs\nwhere demand meets supply. ', 'A price ceiling below equilibrium\ncreates a shortage.\n'],
}
def testo_file(fid):
    nome = 'testo-' + fid + '-' + hashlib.sha256(MOD.encode()).hexdigest()[:8] + '.json'
    corpo = json.dumps({'formato': 'imc-testo-1', 'id': fid, 'modificato': MOD, 'parte': 0, 'parti': 1, 'da': 0, 'pagine': EOL[fid]})
    return {'id': 'txt-' + fid, 'title': nome, 'mimeType': 'application/json', 'modifiedTime': MOD, 'b64': base64.b64encode(corpo.encode()).decode()}
PDF = [{'id': 'pdfG', 'title': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '225503560'},
       {'id': 'pdfE', 'title': 'Mankiw economics.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD, 'fileSize': '41943040'}]
TROPPO = 'File too large for download, over limit of 10 MB. For downloading larger files, use the standard Google Drive API. See https://developers.google.com/workspace/drive'

# connettore «Google Drive» di Claude, simulato al confine (Artefatto.strumento → callTool)
CONNETTORE = """([pdf, testi, troppo]) => { window.__c = { chiamate: [], files: pdf.concat(testi) };
  const trova = id => __c.files.find(f => f.id === id);
  window.claude = { use: async c => c !== 'mcp' ? null : { callTool: async (server, tool, input) => {
    __c.chiamate.push(tool + ':' + (input.fileId || input.query || ''));
    if (tool === 'search_files') { const m = /title contains '([^']+)'/.exec(input.query || ''); return { payload: { files: __c.files.filter(f => !m || f.title.includes(m[1])) } }; }
    if (tool === 'get_file_metadata') { const f = trova(input.fileId); if (!f) throw Object.assign(new Error('not found'), { code: 'not_found' }); return { payload: f }; }
    if (tool === 'download_file_content') { const f = trova(input.fileId);
      if (!f) throw new Error('not found');
      if (f.mimeType === 'application/pdf') throw new Error(troppo);   // il PDF intero: oltre i 10 MB del connettore
      return { payload: { content: f.b64, mimeType: f.mimeType } }; }
    throw new Error('strumento non simulato: ' + tool); } } };
}"""
LOC = 'locale-' + '8814ee1b' * 8
PIANO = """async ([conLibro, loc]) => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await caricaFontiStudio(); await Studio.pronto(); await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto();
  if (conLibro) Stato.salva({ id: 'lib-bio', type: 'libro', updatedAt: 0, nome: 'Fasano', materia: 'Biologia', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Fasano bio.pdf', id: 'pdfG', ...(loc ? { precedenti: [{ id: loc, quando: 1 }] } : {}) }] }, true);
  const fonte = conLibro ? { fileId: loc || 'pdfG', nomeFile: 'Fasano bio.pdf' } : { fileId: loc || 'pdfE', nomeFile: loc === 'senza-nome' ? undefined : 'Mankiw economics.pdf' };
  if (loc === 'senza-nome') fonte.fileId = '""" + LOC + """';
  const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const U = [{ uid: 'U1', titolo: conLibro ? 'Membrana cellulare' : 'Market equilibrium', prereq: [], densita: 3, minutiBase: 60, concettiChiave: [], ...fonte, pagine: [1, 2] }];
  const v = { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [fonte.fileId], dataTarget: ymd(piuGiorni(oggi, 14)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-gg', titolo: 'Piano giornata' }));
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano);
  const p = Studio.pkPiani().find(p => p.id === 'ai-gg');
  return PianificazioneQuiz.daPianoAI(p, (vv, g) => Studio.dataVoce(vv, g, p.id)).map(u => u.micro.id); }"""
STATO = "() => { const f = document.querySelector('.foglio, [role=dialog]'); return f ? f.innerText : ''; }"
LAVORI = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.specifica.pianoId === 'ai-gg').map(l => ({ src: l.sorgente, pagine: (l.input && l.input.pagine || []).map(p => p.testo) }))"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def prova(conLibro, testi, loc=None):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.route('https://**/*', lambda r: r.abort())
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_function("() => (typeof Stato !== 'undefined' && typeof caricaChunk === 'function' && !!document.querySelector('.tabbar'))")
        pg.evaluate(CONNETTORE, [PDF, testi, TROPPO])
        ids = pg.evaluate(PIANO, [conLibro, loc])
        pg.evaluate("(ids) => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); CodaQuizUI.apri({ pianoId: 'ai-gg', unita: ids, carte: false }); }", ids)
        return pg, errs, ids

    # ---------- A. libro della Biblioteca, 225 MB, testo salvato ----------
    pg, errs, ids = prova(True, [testo_file('pdfG')])
    ok(len(ids) >= 1, 'A piano con argomenti: %s' % ids)
    aspetta_lavori(pg, 'A')
    lav = pg.evaluate(LAVORI)
    atteso = [t.replace('\n', ' ')[:-1] for t in EOL['pdfG']]
    ok(bool(lav) and lav[0]['pagine'][:2] == atteso[:2], 'A lavori dal testo salvato, formato spazi: %s' % (lav[0]['pagine'] if lav else None))
    c = pg.evaluate("() => __c.chiamate")
    ok(any(x == 'download_file_content:pdfG' for x in c), 'A il PDF intero è stato chiesto e rifiutato (percorso reale)')
    ok(any(x.startswith('download_file_content:txt-pdfG') for x in c), 'A testo salvato letto dal connettore')
    s = pg.evaluate(STATO)
    ok('rifiutato' not in s and 'too large' not in s, 'A nessun errore grezzo a schermo: %r' % s[:160])
    ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), 'A niente scorrimento orizzontale a 360 px')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'giornata_pdf_grande_A.png'))
    ok(not errs, 'A nessun errore JS (%s)' % errs[:2])
    pg.context.close()

    # ---------- B. fonte Drive del piano senza libro (EN) ----------
    pg, errs, ids = prova(False, [testo_file('pdfE')])
    aspetta_lavori(pg, 'B')
    lav = pg.evaluate(LAVORI)
    atteso = [t.replace('\n', ' ')[:-1] for t in EOL['pdfE']]
    ok(bool(lav) and lav[0]['pagine'] == atteso, 'B ramo «fonti del piano»: lavori dal testo salvato: %s' % (lav[0]['pagine'] if lav else None))
    ok(not errs, 'B nessun errore JS (%s)' % errs[:2])
    pg.context.close()

    # ---------- C. senza testo salvato: spiegazione, non errore grezzo ----------
    pg, errs, ids = prova(True, [])
    attesa(lambda: pg.wait_for_function("() => /non è ancora su Drive/.test((document.querySelector('.foglio, [role=dialog]') || {}).innerText || '')", timeout=15000))
    s = pg.evaluate(STATO)
    ok('Fasano bio.pdf' in s and '10 MB' in s and 'PWA' in s, 'C spiegazione con il nome del file, i 10 MB e la PWA: %r' % s[:200])
    ok(not s.lstrip().startswith('Drive ha rifiutato'), 'C non inizia con l’errore grezzo')
    ok(pg.evaluate(LAVORI) == [], 'C nessun lavoro creato')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'giornata_pdf_grande_C.png'))
    ok(not errs, 'C nessun errore JS (%s)' % errs[:2])

    pg.context.close()

    # ---------- E. fonte «locale-…» sostituita in Biblioteca dalla copia di Drive ----------
    pg, errs, ids = prova(True, [testo_file('pdfG')], LOC)
    aspetta_lavori(pg, 'E')
    lav = pg.evaluate(LAVORI)
    atteso = [t.replace('\n', ' ')[:-1] for t in EOL['pdfG']]
    ok(bool(lav) and lav[0]['pagine'][:2] == atteso[:2], 'E fonte «locale-…» → PDF attuale del libro, lavori dal testo salvato: %s' % (lav[0]['pagine'] if lav else None))
    ok(bool(lav) and lav[0]['src'].get('id') == LOC, 'E il lavoro tiene l’id del piano (le unità lo ritrovano per fileId): %s' % (lav[0]['src'] if lav else None))
    s = pg.evaluate(STATO)
    ok('fonte-locale' not in s and 'Item not found' not in s, 'E nessun errore a schermo: %r' % s[:160])
    ok(not errs, 'E nessun errore JS (%s)' % errs[:2])
    pg.context.close()

    # ---------- F. fonte «locale-…» senza libro: stesso file per nome su Drive (EN) ----------
    pg, errs, ids = prova(False, [testo_file('pdfE')], LOC)
    aspetta_lavori(pg, 'F')
    lav = pg.evaluate(LAVORI)
    atteso = [t.replace('\n', ' ')[:-1] for t in EOL['pdfE']]
    ok(bool(lav) and lav[0]['pagine'] == atteso, 'F fonte «locale-…» ritrovata per nome su Drive, lavori dal testo salvato: %s' % (lav[0]['pagine'] if lav else None))
    ok(not errs, 'F nessun errore JS (%s)' % errs[:2])
    pg.context.close()

    # ---------- G. fonte «locale-…» senza libro né nome: spiegazione leggibile ----------
    pg, errs, ids = prova(False, [], 'senza-nome')
    attesa(lambda: pg.wait_for_function("() => /non è ancora su Drive/.test((document.querySelector('.foglio, [role=dialog]') || {}).innerText || '')", timeout=15000))
    s = pg.evaluate(STATO)
    ok('solo su un dispositivo' in s and 'fonte-locale' not in s, 'G spiegazione leggibile, senza «fonte-locale-…»: %r' % s[:220])
    ok(pg.evaluate(LAVORI) == [], 'G nessun lavoro creato')
    ok(not errs, 'G nessun errore JS (%s)' % errs[:2])

    # ---------- D. 'eol' → 'spazi' esatto (funzione pura) ----------
    casi = [
        [{'str': 'Il potenziale', 'hasEOL': False}, {'str': 'd’azione', 'hasEOL': True}, {'str': 'si propaga.', 'hasEOL': True}],
        [{'str': 'Demand', 'hasEOL': False}, {'str': 'shifts', 'hasEOL': True}, {'str': 'right.', 'hasEOL': False}],
        [],
    ]
    r = pg.evaluate("""(casi) => casi.map(it => { const e = TestoPdf.formatta(it, 'eol'); return [e.replace(/\\n/g, ' ').slice(0, -1), TestoPdf.formatta(it, 'spazi')]; })""", casi)
    ok(all(a == b for a, b in r), 'D conversione esatta su IT, EN e pagina vuota: %s' % r)
    br.close()

srv.shutdown()
print('\n%s' % ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
