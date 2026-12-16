"""16/12/2026: PDF vero in Claude oltre i 10 MB del connettore, a 0 click e senza interfaccia (requisito dell'utente).
- A PWA (dist/): FontiStudioDrive.dalLettore con un PDF oltre i 9 MB avvia PdfPezzi.prepara (sotto i 9 MB no).
- B PWA: PdfPezzi.prepara con pdf-lib vero taglia un PDF di 24 pagine (biologia IT + economics EN) in pezzi ≤ limite nella cartella
    «Pezzi», indice imc-pezzi-1 completo e contiguo, ogni pezzo con le sue pagine; seconda volta nessuna scrittura; ripresa da un indice
    a metà; dopo 3 tentativi non finiti smette.
- A2 allineamento 2: collegare il PDF a una scheda (identifica) avvia anche i pezzi.
- C artefatto (dist-artefatto/): PDF oltre i 10 MB che il connettore non dà → il lettore mostra il testo, poi da solo il PDF vero del
    pezzo (tela, pdf.js vero); pagina in un altro pezzo → scaricato da sé; vicino alla fine il successivo in anticipo; cache al massimo 6
    pezzi (il meno usato esce); nessun pulsante «Installa/Scarica»; allineamenti 1 e 3: immagine della pagina
    (figure di lezione e Wind) e «Leggi con l’OCR» dal pezzo aperto.
Servizi simulati: Drive (collegato, api, cerca, scaricaTesto, sottocartella, carica, firma). pdf-lib e pdf.js sono quelli veri."""
import os, json, subprocess, base64
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
RAD = os.path.join(QUI, '..')
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv1, base1 = servi(os.path.join(RAD, 'dist'))
srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FRASI = ['La mitosi produce due cellule figlie identiche', 'Marginal cost is the cost of one more unit of output',
         'Il DNA si duplica nella fase S del ciclo cellulare', 'Demand curves slope downward when prices rise']
MOD = '2026-12-10T09:00:00.000Z'
FINTI = """([files]) => {
  window.__f = { files, scritture: [], avvisi: [], scaricati: [], prepara: [] };
  Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true });
  Drive.api = async (perc) => { const id = perc.split('/')[1]; const f = __f.files.find(x => x.id === id); return { modifiedTime: f ? f.modifiedTime : undefined }; };
  Drive.cerca = async (t, mime) => __f.files.filter(f => f.name.startsWith(t) && (!mime || f.mimeType === mime));
  Drive.scaricaTesto = async id => __f.files.find(f => f.id === id).testo;
  Drive.sottocartella = async n => 'cart-' + n;
  Drive.carica = async (nome, parent, c, mime, esiste) => {
    __f.scritture.push(nome);
    const testo = typeof c === 'string' ? c : null, b64 = typeof c === 'string' ? null : await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(String(fr.result).split(',')[1]); fr.readAsDataURL(c); });
    const v = esiste && __f.files.find(f => f.id === esiste);
    if (v) { Object.assign(v, { testo, b64 }); return v.id; }
    const id = 'f' + __f.files.length; __f.files.push({ id, name: nome, mimeType: mime, parent, testo, b64, modifiedTime: '2026-12-16T10:00:00.000Z' }); return id;
  };
  Drive.firma = async (u) => {
    const id = decodeURIComponent(new URL(u).pathname.split('/').pop()), f = __f.files.find(x => x.id === id);
    if (!new URL(u).searchParams.has('alt')) return new Response(JSON.stringify({ modifiedTime: f && f.modifiedTime }));
    __f.scaricati.push(id);
    if (!f || !f.b64) return new Response('File too large for download, over limit of 10 MB', { status: 400 });
    const by = Uint8Array.from(atob(f.b64), c => c.charCodeAt(0));
    return new Response(by, { headers: { 'content-length': String(by.length) } });
  };
  const av = window.avviso; window.avviso = (t, ...r) => { __f.avvisi.push(String(t)); return av(t, ...r); };
}"""
CREA = """async (frasi) => {
  await new Promise((ok, ko) => { const s = document.createElement('script'); s.src = 'lib/pdf-lib-1.17.1/pdf-lib.min.js'; s.onload = ok; s.onerror = ko; document.head.appendChild(s); });
  const L = PDFLib, d = await L.PDFDocument.create(), font = await d.embedFont(L.StandardFonts.Helvetica);
  for (let i = 0; i < 24; i++) { const pg = d.addPage([300, 400]); pg.drawText(frasi[i % 4] + ' - pagina ' + (i + 1), { x: 10, y: 360, size: 7, font }); pg.drawRectangle({ x: 20, y: 40 + i * 10, width: 120, height: 60, color: L.rgb(i / 24, 0.4, 0.7) }); }
  const by = await d.save({ useObjectStreams: false });
  let s = ''; for (const x of by) s += String.fromCharCode(x); return btoa(s);
}"""

with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(base):
        pg = br.new_context(viewport={'width': 360, 'height': 780}).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Drive !== 'undefined' && typeof caricaChunk === 'function'")
        return pg, errs

    # ---------- A. aggancio nel lettore della PWA ----------
    pg, errs = apri(base1)
    pg.evaluate(FINTI, [[{'id': 'pdfB', 'name': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD}]])
    pg.evaluate("""async () => { await caricaChunk('fonti-drive.js', () => typeof FontiStudioDrive !== 'undefined'); await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined');
      TestoPdf.tutte = async () => ['x']; PdfPezzi.prepara = async (f, b, n) => { __f.prepara.push([f.id, f.modificato, b.size, n]); };
      await FontiStudioDrive.dalLettore(null, { id: 'pdfB', nome: 'Fasano bio.pdf' }, new Blob([new Uint8Array(5e6)]));
      await FontiStudioDrive.dalLettore(null, { id: 'pdfB', nome: 'Fasano bio.pdf' }, new Blob([new Uint8Array(9.5e6)])); }""")
    pr = pg.evaluate("() => __f.prepara")
    ok(len(pr) == 1 and pr[0][:2] == ['pdfB', MOD] and pr[0][2] == 9500000, 'A dal lettore: pezzi avviati solo oltre i 9 MB (%s)' % pr)
    # allineamento 2: collegare il PDF a una scheda (identifica) avvia anche i pezzi
    pg.evaluate("""async () => { __f.prepara = []; PdfCache.prendi = async () => new Uint8Array(9.5e6); PdfCache.conserva = async () => true;
      TestoPdf.con = async (d, fn) => fn({ numPages: 3, getPageLabels: async () => null });
      await caricaFontiStudio(); await FontiStudioDrive.identifica({ nome: 'Fasano bio.pdf' }); await new Promise(r => setTimeout(r, 300)); }""")
    pr = pg.evaluate("() => __f.prepara")
    ok(len(pr) == 1 and pr[0][:2] == ['pdfB', MOD], 'A collegamento a una scheda: pezzi avviati anche da lì (%s)' % pr)
    ok(not errs, 'A nessun errore JS (%s)' % errs[:2])

    # ---------- B. taglio vero con pdf-lib ----------
    pg, errs = apri(base1)
    pg.evaluate(FINTI, [[]])
    b64 = pg.evaluate(CREA, FRASI); size = len(base64.b64decode(b64)); LIM = size // 6
    pg.evaluate("""async ([b64, lim, mod]) => { await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined'); PdfPezzi.opz.lim = lim;
      window.__b = new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], { type: 'application/pdf' });
      await PdfPezzi.prepara({ id: 'pdfB', modificato: mod }, __b, 'Fasano bio.pdf'); }""", [b64, LIM, MOD])
    f = pg.evaluate("() => __f")
    pezzi = [x for x in f['files'] if x['name'].endswith('.pdf')]
    idx = [x for x in f['files'] if x['name'].startswith('pezzi-') and x['name'].endswith('.json')]
    ok(len(idx) == 1 and idx[0]['parent'] == 'cart-Pezzi' and idx[0]['name'].startswith('pezzi-pdfB-'), 'B indice nella cartella «Pezzi»: %s' % [x['name'] for x in idx])
    I = json.loads(idx[0]['testo']) if idx else {}
    zs = I.get('pezzi', [])
    ok(I.get('formato') == 'imc-pezzi-1' and I.get('completo') is True and I.get('pagine') == 24, 'B indice completo, 24 pagine')
    ok(len(zs) >= 7 and zs[0]['da'] == 1 and zs[-1]['a'] == 24 and all(zs[i]['a'] + 1 == zs[i + 1]['da'] for i in range(len(zs) - 1)), 'B pezzi contigui da 1 a 24 (%d pezzi)' % len(zs))
    ok(all(0 < z['byte'] <= LIM for z in zs) and len(pezzi) == len(zs), 'B ogni pezzo ≤ limite (%d B) e caricato' % LIM)
    conta = pg.evaluate("async (bs) => Promise.all(bs.map(async b => (await PDFLib.PDFDocument.load(Uint8Array.from(atob(b), c => c.charCodeAt(0)))).getPageCount()))", [x['b64'] for x in pezzi])
    ok(conta == [z['a'] - z['da'] + 1 for z in zs], 'B ogni pezzo ha le sue pagine (%s)' % conta)
    ok(any('Fasano bio.pdf' in a and 'Claude' in a for a in f['avvisi']), 'B avviso: PDF pronto anche in Claude')
    pg.evaluate("async ([mod]) => { __f.scritture = []; await PdfPezzi.prepara({ id: 'pdfB', modificato: mod }, __b, 'Fasano bio.pdf'); }", [MOD])
    ok(pg.evaluate("() => __f.scritture") == [], 'B seconda volta: nessuna scrittura')
    # ripresa: indice a metà (2 pezzi) → continua dal terzo
    pg.evaluate("""async ([mod]) => { const x = __f.files.find(f => f.name.endsWith('.json')), i = JSON.parse(x.testo);
      i.pezzi = i.pezzi.slice(0, 2); i.completo = false; x.testo = JSON.stringify(i); __f.scritture = [];
      await PdfPezzi.prepara({ id: 'pdfB', modificato: mod }, __b, ''); }""", [MOD])
    sc = pg.evaluate("() => __f.scritture")
    ok(sc and not any(n.endswith('.p1.pdf') or n.endswith('.p2.pdf') for n in sc) and any(n.endswith('.p3.pdf') for n in sc), 'B ripresa dal terzo pezzo (%s…)' % sc[:2])
    pg.evaluate("""async () => { localStorage.setItem('imc-pezzi:pdfZ@' + 'm', '3'); __f.scritture = []; await PdfPezzi.prepara({ id: 'pdfZ', modificato: 'm' }, __b, ''); }""")
    ok(pg.evaluate("() => __f.scritture") == [], 'B dopo 3 tentativi non finiti smette')
    ok(not errs, 'B nessun errore JS (%s)' % errs[:2])
    files = pg.evaluate("() => __f.files")
    zs = json.loads([x for x in files if x['name'].endswith('.json')][0]['testo'])['pezzi']   # dopo la ripresa: id dei pezzi dall'indice

    # ---------- C. artefatto: testo subito, poi PDF vero dai pezzi, senza pulsanti ----------
    pg, errs = apri(base2)
    testo = pg.evaluate("""([frasi, mod]) => ({ id: 'tx', name: 'testo-pdfB-' + sha256Hex(mod).slice(0, 8) + '.json', mimeType: 'application/json',
      testo: JSON.stringify({ formato: 'imc-testo-1', id: 'pdfB', modificato: mod, parte: 0, parti: 1, da: 0, pagine: Array.from({ length: 24 }, (_, i) => frasi[i % 4] + ' - pagina ' + (i + 1)) }) })""", [FRASI, MOD])
    pg.evaluate(FINTI, [files + [testo, {'id': 'pdfB', 'name': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD}]])
    pg.evaluate("caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')")
    pg.evaluate("(l) => { Stato.salva(l); void Lettore.apri(Stato.prendi('l1'), Stato.prendi('l1').pdf[0], 1); }",
                {'id': 'l1', 'type': 'libro', 'updatedAt': 0, 'titolo': 'Biologia', 'pdf': [{'id': 'pdfB', 'nome': 'Fasano bio.pdf', 'driveModificato': MOD}]})
    # la tela c'è fin dall'inizio (300 px di default): si aspetta la pagina disegnata dal pezzo, senza il testo sopra
    DISEGNATA = "() => document.querySelector('.lettore-area canvas.pdf-tela') && document.querySelector('.pdf-tela').width !== 300 && !document.querySelector('.lettore-area .fonti-estratto')"
    pg.wait_for_function(DISEGNATA, timeout=15000)
    ok(pg.locator('.lettore-area .fonti-estratto').count() == 0, 'C pagina 1: PDF vero sulla tela al posto del testo')
    sc = pg.evaluate("() => __f.scaricati")
    ok('pdfB' in sc and zs[0] and zs[0]['id'] in sc, 'C il PDF intero rifiutato, il pezzo 1 scaricato da sé')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'pdf_pezzi_artefatto.png'))
    # fluidità (16/12, revisione di ddcf6ff): pagina dopo nello stesso pezzo già aperto → niente testo «Carico…» in mezzo
    pg.evaluate("""() => { window.__lampi = 0; new MutationObserver(m => { if (document.querySelector('.lettore-area .fonti-estratto')) __lampi++; })
      .observe(document.querySelector('.lettore-area'), { childList: true, subtree: true });
      document.querySelector('[aria-label="Pagina successiva"]').click(); }""")
    pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('2 /')", timeout=5000)
    pg.wait_for_function(DISEGNATA, timeout=15000)
    ok(pg.evaluate("() => __lampi") == 0, 'C pagina dopo nello stesso pezzo: nessun lampo del testo (%d)' % pg.evaluate("() => __lampi"))
    pg.evaluate("() => document.querySelector('[aria-label=\"Pagina precedente\"]').click()")
    pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('1 /')", timeout=5000)
    pg.wait_for_function(DISEGNATA, timeout=15000)
    # allineamenti 1 e 3: immagine della pagina (figure per lezione e Wind) e OCR dal pezzo aperto
    img = pg.evaluate("async () => (await Lettore.ora().immagine(false)) || ''")
    ok(img.startswith('data:image/jpeg') and len(img) > 1000, 'C immagine della pagina dal pezzo (%d caratteri)' % len(img))
    pg.locator('.tendina-btn[aria-label="Azioni del lettore"]').click()
    ok(pg.get_by_text('Leggi con l’OCR').count() >= 1, 'C «Leggi con l’OCR» nel ⋯ anche col pezzo')
    pg.keyboard.press('Escape')
    # pagina nel penultimo pezzo
    n = zs[-2]['a']
    pg.evaluate("(n) => { for (let i = 1; i < n; i++) document.querySelector('[aria-label=\"Pagina successiva\"]').click(); }", n)
    pg.wait_for_function("(n) => document.querySelector('.pdf-num').textContent.startsWith(n + ' /')", arg=n, timeout=5000)
    pg.wait_for_function("(id) => __f.scaricati.includes(id)", arg=zs[-1]['id'], timeout=15000)
    ok(True, 'C pagina %d (fine del pezzo %d): il pezzo successivo scaricato in anticipo' % (n, len(zs) - 1))
    pg.wait_for_function(DISEGNATA, timeout=15000)
    # tutti gli 8 pezzi, uno alla volta: la cache ne tiene 6 (il meno usato esce, nessun tocco)
    for z in zs:
        pg.evaluate("(n) => { const c = +document.querySelector('.pdf-num').textContent.split(' ')[0]; for (let i = c; i > n; i--) document.querySelector('[aria-label=\"Pagina precedente\"]').click(); for (let i = c; i < n; i++) document.querySelector('[aria-label=\"Pagina successiva\"]').click(); }", z['da'])
        pg.wait_for_function("(id) => __f.scaricati.includes(id)", arg=z['id'], timeout=15000)
        pg.wait_for_function(DISEGNATA, timeout=15000)
    pg.evaluate("() => new Promise(r => setTimeout(r, 500))")
    uso = pg.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('imc-pdf-uso') || '{}'))")
    ok(len(uso) == 6, 'C cache dei pezzi al massimo 6 (%d voci)' % len(uso))
    tutti = pg.evaluate("() => document.body.innerText")
    ok('Installa' not in tutti and 'Disinstalla' not in tutti, 'C nessun pulsante Installa/Disinstalla')
    ok(not errs, 'C nessun errore JS (%s)' % errs[:2])
    br.close()
srv1.shutdown(); srv2.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
