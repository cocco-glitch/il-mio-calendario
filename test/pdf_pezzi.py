"""16/12/2026: PDF vero in Claude oltre i 10 MB del connettore, a 0 click e senza interfaccia (requisito dell'utente).
- A PWA (dist/): FontiStudioDrive.dalLettore con un PDF oltre i 9 MB avvia PdfPezzi.prepara (sotto i 9 MB no).
- B PWA: PdfPezzi.prepara divide in blocchi di byte grezzi ≤ limite (nessuna lettura del PDF) un PDF di 24 pagine (biologia IT +
    economics EN) con l'albero delle pagine rotto come «Fasano bio» (una voce di /Kids verso un oggetto che non esiste: pdf-lib si
    fermava con «Expected instance of e, but got instance of undefined», 16/12); indice imc-blocchi-1 completo, blocchi ricomposti =
    file originale byte per byte; seconda volta nessuna scrittura; ripresa da un indice a metà; dopo 3 tentativi non finiti smette;
    un errore mostra il motivo nell'avviso.
- A2 allineamento 2: collegare il PDF a una scheda (identifica) avvia anche i pezzi.
- C artefatto (dist-artefatto/): PDF oltre i 10 MB che il connettore non dà → il lettore mostra il testo, poi da solo il PDF vero
    (tela, pdf.js vero, letto a intervalli dai blocchi); solo i blocchi che servono, non tutto il file; cache al massimo 6 blocchi
    (il meno usato esce); nessun pulsante «Installa/Scarica»; allineamenti 1 e 3: immagine della pagina
    (figure di lezione e Wind) e «Leggi con l’OCR» dal pezzo aperto.
- D (26/12) un blocco che Drive non dà: al posto della pagina il testo salvato, non un foglio bianco; tornato il blocco, il PDF vero.
Servizi simulati: Drive (collegato, api, cerca, scaricaTesto, sottocartella, carica, firma). pdf.js è quello vero."""
import os, json, subprocess, base64, random
from playwright.sync_api import sync_playwright
from comune import attesa, servi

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
def crea_pdf(frasi, rotto=False):
    """24 pagine di testo con rumore incomprimibile + /Kids con un riferimento a un oggetto inesistente (struttura rotta)."""
    rnd = random.Random(7); out = bytearray(b'%PDF-1.4\n'); pos = {}
    def obj(n, corpo):
        pos[n] = len(out); out.extend(b'%d 0 obj\n' % n + corpo + b'\nendobj\n')
    kids = ' '.join('%d 0 R' % (4 + i * 2) for i in range(24)) + ' 999 0 R'
    obj(1, b'<< /Type /Catalog /Pages %d 0 R >>' % (555 if rotto else 2))   # rotto: l'errore esatto di pdf-lib su «Fasano bio»
    obj(2, ('<< /Type /Pages /Kids [%s] /Count 25 >>' % kids).encode())
    obj(3, b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    for i in range(24):
        t = (frasi[i % 4] + ' - pagina %d' % (i + 1)).encode('latin-1')
        rumore = b'%' + bytes(rnd.choice(b'0123456789abcdef') for _ in range(60000))
        cs = b'BT /F1 7 Tf 10 360 Td (' + t + b') Tj ET\n0.2 0.4 0.7 rg 20 %d 120 60 re f\n' % (40 + i * 10) + rumore + b'\n'
        obj(4 + i * 2, ('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 400] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>' % (5 + i * 2)).encode())
        obj(5 + i * 2, b'<< /Length %d >>\nstream\n' % len(cs) + cs + b'endstream')
    n = max(pos) + 1; xref = len(out)
    out.extend(b'xref\n0 %d\n0000000000 65535 f \n' % n)
    for k in range(1, n): out.extend(b'%010d 00000 n \n' % pos[k])
    out.extend(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (n, xref))
    return bytes(out)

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

    # ---------- B. blocchi di byte grezzi, anche con un PDF dalla struttura rotta ----------
    pg, errs = apri(base1)
    pg.evaluate(FINTI, [[]])
    orig = crea_pdf(FRASI); size = len(orig); LIM = size // 6 + 1; b64 = base64.b64encode(orig).decode()
    pg.evaluate("""async ([b64, lim, mod]) => { await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined'); PdfPezzi.opz.lim = lim;
      window.__b = new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], { type: 'application/pdf' });
      await PdfPezzi.prepara({ id: 'pdfB', modificato: mod }, __b, 'Fasano bio.pdf'); }""", [b64, LIM, MOD])
    f = pg.evaluate("() => __f")
    idx = [x for x in f['files'] if x['name'].startswith('pezzi-') and x['name'].endswith('.json')]
    ok(len(idx) == 1 and idx[0]['parent'] == 'cart-Pezzi' and idx[0]['name'].startswith('pezzi-pdfB-'), 'B indice nella cartella «Pezzi»: %s' % [x['name'] for x in idx])
    I = json.loads(idx[0]['testo']) if idx else {}
    bl = I.get('blocchi', [])
    ok(I.get('pagine') == 25 and I.get('scheletro', {}).get('tratti') and sum(n for _, n in I['scheletro']['tratti']) * 4096 < size / 2,
       'B scheletro dell\'apertura salvato (%s pezzi da 4 KB su %d) e 25 pagine' % (sum(n for _, n in I.get('scheletro', {}).get('tratti', [])), size // 4096))
    ok(I.get('formato') == 'imc-blocchi-1' and I.get('completo') is True and I.get('byte') == size, 'B indice imc-blocchi-1 completo, %d byte (%s)' % (size, {k: I.get(k) for k in ('formato', 'completo', 'byte')}))
    dati = [base64.b64decode(next(x for x in f['files'] if x['id'] == i)['b64']) for i in bl] if bl else []
    ok(len(bl) == 6 and all(0 < len(d) <= LIM for d in dati), 'B 6 blocchi, ognuno ≤ limite (%d B): %s' % (LIM, [len(d) for d in dati]))
    ok(b''.join(dati) == orig, 'B blocchi ricomposti = PDF originale byte per byte')
    ok(any('Fasano bio.pdf' in a and 'Claude' in a and 'pronto' in a for a in f['avvisi']), 'B avviso: PDF pronto anche in Claude (%s)' % f['avvisi'][-1:])
    pg.evaluate("async ([mod]) => { __f.scritture = []; await PdfPezzi.prepara({ id: 'pdfB', modificato: mod }, __b, 'Fasano bio.pdf'); }", [MOD])
    ok(pg.evaluate("() => __f.scritture") == [], 'B seconda volta: nessuna scrittura')
    # ripresa: indice a metà (2 blocchi) → continua dal terzo
    pg.evaluate("""async ([mod]) => { const x = __f.files.find(f => f.name.endsWith('.json')), i = JSON.parse(x.testo);
      i.blocchi = i.blocchi.slice(0, 2); i.completo = false; x.testo = JSON.stringify(i); __f.scritture = [];
      await PdfPezzi.prepara({ id: 'pdfB', modificato: mod }, __b, ''); }""", [MOD])
    sc = pg.evaluate("() => __f.scritture")
    ok(sc and not any(n.endswith('.b1') or n.endswith('.b2') for n in sc) and any(n.endswith('.b3') for n in sc), 'B ripresa dal terzo blocco (%s…)' % sc[:2])
    pg.evaluate("""async () => { localStorage.setItem('imc-pezzi:pdfZ@' + 'm', '3'); __f.scritture = []; await PdfPezzi.prepara({ id: 'pdfZ', modificato: 'm' }, __b, ''); }""")
    ok(pg.evaluate("() => __f.scritture") == [], 'B dopo 3 tentativi non finiti smette')
    # PDF che pdf-lib non sa leggere (catalogo verso un albero delle pagine introvabile): i blocchi non leggono il PDF, quindi passano
    rotto = crea_pdf(FRASI, True)
    pg.evaluate("async ([b64]) => { __f.scritture = []; await PdfPezzi.prepara({ id: 'pdfR', modificato: 'm' }, new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))]), 'Rotto.pdf', true); }", [base64.b64encode(rotto).decode()])
    fr = pg.evaluate("() => __f.files")
    ir = [json.loads(x['testo']) for x in fr if x['name'].startswith('pezzi-pdfR') and x['name'].endswith('.json')]
    br_ = [base64.b64decode(next(x for x in fr if x['id'] == i)['b64']) for i in ir[0].get('blocchi', [])] if ir else []
    ok(ir and ir[0].get('completo') is True and b''.join(br_) == rotto, 'B PDF che pdf-lib rifiuta («Expected instance…» di Fasano): blocchi completi e identici')
    # errore di Drive: l'avviso dice il motivo
    pg.evaluate("""async () => { const c = Drive.carica; Drive.carica = async () => { throw Error('Quota di Drive piena'); };
      await PdfPezzi.prepara({ id: 'pdfE', modificato: 'm' }, __b, 'Libro.pdf', true); Drive.carica = c; }""")
    ok(any('interrotta' in a and 'Quota di Drive piena' in a for a in pg.evaluate("() => __f.avvisi")), 'B errore: il motivo è nell\'avviso (%s)' % pg.evaluate("() => __f.avvisi")[-1:])
    ok(not errs, 'B nessun errore JS (%s)' % errs[:2])
    files = pg.evaluate("() => [...__f.files.filter(f => !f.name.includes('pdfE') && !f.name.includes('pdfR'))]")
    bl = json.loads([x for x in files if x['name'].startswith('pezzi-pdfB') and x['name'].endswith('.json')][0]['testo'])['blocchi']

    # ---------- C. artefatto: testo subito, poi PDF vero dai pezzi, senza pulsanti ----------
    pg, errs = apri(base2)
    testo = pg.evaluate("""([frasi, mod]) => ({ id: 'tx', name: 'testo-pdfB-' + sha256Hex(mod).slice(0, 8) + '.json', mimeType: 'application/json',
      testo: JSON.stringify({ formato: 'imc-testo-1', id: 'pdfB', modificato: mod, parte: 0, parti: 1, da: 0, pagine: Array.from({ length: 25 }, (_, i) => frasi[i % 4] + ' - pagina ' + (i + 1)) }) })""", [FRASI, MOD])
    pg.evaluate(FINTI, [files + [testo, {'id': 'pdfB', 'name': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD}]])
    pg.evaluate("caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')")
    pg.evaluate("(l) => { Stato.salva(l); void Lettore.apri(Stato.prendi('l1'), Stato.prendi('l1').pdf[0], 1); }",
                {'id': 'l1', 'type': 'libro', 'updatedAt': 0, 'titolo': 'Biologia', 'pdf': [{'id': 'pdfB', 'nome': 'Fasano bio.pdf', 'driveModificato': MOD}]})
    # la tela c'è fin dall'inizio (300 px di default): si aspetta la pagina disegnata dal pezzo, senza il testo sopra
    DISEGNATA = "() => document.querySelector('.lettore-area canvas.pdf-tela') && document.querySelector('.pdf-tela').width !== 300 && !document.querySelector('.lettore-area .fonti-estratto')"
    pg.wait_for_function(DISEGNATA, timeout=15000)
    ok(pg.locator('.lettore-area .fonti-estratto').count() == 0, 'C pagina 1: PDF vero sulla tela al posto del testo')
    sc = pg.evaluate("() => __f.scaricati")
    ok('pdfB' in sc and any(i in sc for i in bl), 'C il PDF intero rifiutato, i blocchi scaricati da sé (%s)' % sc)
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'pdf_pezzi_artefatto.png'))
    # fluidità (16/12, revisione di ddcf6ff): pagina dopo nello stesso pezzo già aperto → niente testo «Carico…» in mezzo
    pg.evaluate("""() => { window.__lampi = 0; new MutationObserver(m => { if (document.querySelector('.lettore-area .fonti-estratto')) __lampi++; })
      .observe(document.querySelector('.lettore-area'), { childList: true, subtree: true });
      document.querySelector('[aria-label="Pagina successiva"]').click(); }""")
    pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('2 /')", timeout=5000)
    pg.wait_for_function(DISEGNATA, timeout=15000)
    ok(pg.evaluate("() => __lampi") == 0, 'C pagina dopo: nessun lampo del testo (%d)' % pg.evaluate("() => __lampi"))
    pg.evaluate("() => document.querySelector('[aria-label=\"Pagina precedente\"]').click()")
    pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('1 /')", timeout=5000)
    pg.wait_for_function(DISEGNATA, timeout=15000)
    # allineamenti 1 e 3: immagine della pagina (figure per lezione e Wind) e OCR dal pezzo aperto
    img = pg.evaluate("async () => (await Lettore.ora().immagine(false)) || ''")
    ok(img.startswith('data:image/jpeg') and len(img) > 1000, 'C immagine della pagina dal pezzo (%d caratteri)' % len(img))
    pg.locator('.tendina-btn[aria-label="Azioni del lettore"]').click()
    ok(pg.get_by_text('Leggi con l’OCR').count() >= 1, 'C «Leggi con l’OCR» nel ⋯ anche col pezzo')
    pg.keyboard.press('Escape')
    # pagina 12: servono solo i blocchi di quella zona (più l'indice in fondo), non tutto il file
    pg.evaluate("() => { for (let i = 1; i < 12; i++) document.querySelector('[aria-label=\"Pagina successiva\"]').click(); }")
    pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('12 /')", timeout=5000)
    pg.wait_for_function(DISEGNATA, timeout=15000)
    pg.evaluate("() => new Promise(r => setTimeout(r, 1500))")
    usati = set(pg.evaluate("() => __f.scaricati")) & set(bl)
    ok(0 < len(usati) <= 3, 'C fino a p. 12: %d blocchi su %d' % (len(usati), len(bl)))
    pg.evaluate("() => { for (let i = 12; i < 24; i++) document.querySelector('[aria-label=\"Pagina successiva\"]').click(); }")
    pg.wait_for_function("() => document.querySelector('.pdf-num').textContent.startsWith('24 /')", timeout=5000)
    pg.wait_for_function(DISEGNATA, timeout=15000)
    pg.evaluate("() => new Promise(r => setTimeout(r, 500))")
    uso = pg.evaluate("() => Object.keys(JSON.parse(localStorage.getItem('imc-pdf-uso') || '{}'))")
    ok(0 < len(uso) <= 6, 'C cache dei blocchi al massimo 6 (%d voci)' % len(uso))
    tutti = pg.evaluate("() => document.body.innerText")
    ok('Installa' not in tutti and 'Disinstalla' not in tutti, 'C nessun pulsante Installa/Disinstalla')
    ok(not errs, 'C nessun errore JS (%s)' % errs[:2])
    # D (26/12). un blocco che Drive non dà: la pagina che ci sta dentro mostra il testo salvato, non un foglio bianco; le altre il PDF vero; tornato il blocco, anche quella
    pg, errs = apri(base2); via = bl[2]
    pg.evaluate(FINTI, [[f for f in files if f['id'] != via] + [testo, {'id': 'pdfB', 'name': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': MOD}]])
    pg.evaluate("caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')"); pg.evaluate("(l) => { Stato.salva(l); void Lettore.apri(Stato.prendi('l1'), Stato.prendi('l1').pdf[0], 9); }", {'id': 'l1', 'type': 'libro', 'updatedAt': 0, 'titolo': 'Biologia', 'pdf': [{'id': 'pdfB', 'nome': 'Fasano bio.pdf', 'driveModificato': MOD}]})
    r = attesa(lambda: pg.wait_for_function("t => document.querySelector('.lettore-area .fonti-estratto')?.innerText.includes(t) && !document.querySelector('.lettore-area canvas')", arg=FRASI[0] + ' - pagina 9', timeout=15000)); ok(r, 'D blocco che manca, p. 9: il testo della pagina, non un foglio bianco (%s)' % pg.locator('.lettore-area').inner_text()[:80])
    vai = lambda da, a: pg.evaluate("([n, t]) => { for (let i = 0; i < n; i++) document.querySelector('[aria-label=\"' + t + '\"]').click(); }", [abs(a - da), 'Pagina successiva' if a > da else 'Pagina precedente'])
    vai(9, 20); ok(attesa(lambda: pg.wait_for_function(DISEGNATA, timeout=15000)), 'D p. 20, in un altro blocco: il PDF vero')
    pg.evaluate("f => { __f.files.push(f); }", next(f for f in files if f['id'] == via)); vai(20, 9); ok(attesa(lambda: pg.wait_for_function(DISEGNATA, timeout=15000)), 'D tornato il blocco: p. 9 è il PDF vero'); ok(not errs, 'D nessun errore JS (%s)' % errs[:2])
    br.close()
srv1.shutdown(); srv2.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
