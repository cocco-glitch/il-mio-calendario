"""16/12/2026: un PDF di Drive aperto nel lettore della PWA lascia il suo testo su Drive, così il libro si apre anche in Claude
(prima il testo partiva solo dal collegamento a una scheda: il lettore lo scaricava tutto e non lo salvava).
- A PWA (dist/): Lettore.apri di un libro della Biblioteca → testo-<id>-<versione>.json nella cartella «Testi», versione di Drive
    (driveModificato) scritta nel libro, avviso «si apre anche in Claude»; seconda apertura: nessuna nuova scrittura.
- B PWA, PDF «locale-…» con la copia su Drive (intervento A): il testo si salva col file della copia.
- C artefatto (dist-artefatto/): stesso libro, PDF oltre i 10 MB che il connettore non dà → il lettore mostra il testo salvato.
Pagine di due materie e due lingue (biologia IT, economics EN). Servizi simulati: Drive (api, cerca, scaricaTesto, sottocartella,
carica, collegato), PdfCache.prendi, caricaPdfJs, TestoPdf.apri e TestoPdf.tutte (si prova il percorso, non pdf.js)."""
import os, json, subprocess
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

PAGINE = ['La mitosi produce due cellule figlie identiche.', 'Marginal cost is the cost of one more unit of output.',
          'Il DNA si duplica nella fase S del ciclo cellulare.']
FINTI = """([files, pagine, pdfRotto]) => {
  window.__f = { files, scritture: [], avvisi: [] };
  Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true });
  Drive.api = async (perc) => { const id = perc.split('/')[1]; const f = __f.files.find(x => x.id === id); return { modifiedTime: f ? f.modifiedTime : undefined }; };
  Drive.cerca = async (t, mime) => __f.files.filter(f => f.name.startsWith(t) && (!mime || f.mimeType === mime));
  Drive.scaricaTesto = async id => __f.files.find(f => f.id === id).testo;
  Drive.sottocartella = async n => 'cart-' + n;
  Drive.carica = async (nome, parent, testo, mime) => { __f.scritture.push(nome); const id = 'f' + __f.files.length; __f.files.push({ id, name: nome, mimeType: mime, parent, testo }); return id; };
  PdfCache.prendi = async () => { if (pdfRotto) throw new Error(pdfRotto); return new Uint8Array([37, 80, 68, 70]); };
  window.caricaPdfJs = async () => ({});
  const pag = { getViewport: () => ({ width: 300, height: 400 }), render: () => ({ promise: Promise.resolve(), cancel() {} }), getTextContent: async () => ({ items: [] }), cleanup() {} };
  TestoPdf.apri = async () => ({ numPages: pagine.length, getPage: async () => pag, getPageLabels: async () => null, destroy: async () => {} });
  TestoPdf.chiudi = async () => {};
  TestoPdf.tutte = async (dati) => { await dati(); return pagine; };
  const av = window.avviso; window.avviso = (t, ...r) => { __f.avvisi.push(String(t)); return av(t, ...r); };
}"""
def libro(pdf):
    return {'id': 'l1', 'type': 'libro', 'updatedAt': 0, 'titolo': 'Biologia', 'pdf': [pdf]}
PDF_DRIVE = {'id': 'pdfB', 'nome': 'Fasano bio.pdf'}
FILE_B = {'id': 'pdfB', 'name': 'Fasano bio.pdf', 'mimeType': 'application/pdf', 'modifiedTime': '2026-12-10T09:00:00.000Z'}

with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(base):
        pg = br.new_context(viewport={'width': 360, 'height': 780}).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Drive !== 'undefined' && typeof caricaChunk === 'function'")
        pg.evaluate("caricaChunk('lettore.js', () => typeof Lettore !== 'undefined')")
        return pg, errs
    def leggi(pg, l):
        pg.evaluate("(l) => { Stato.salva(l); void Lettore.apri(Stato.prendi('l1'), Stato.prendi('l1').pdf[0], 1); }", l)

    # ---------- A. PWA, PDF di Drive ----------
    pg, errs = apri(base1)
    pg.evaluate(FINTI, [[FILE_B], PAGINE, None])
    leggi(pg, libro(PDF_DRIVE))
    pg.wait_for_function("() => __f.scritture.length > 0", timeout=8000)
    f = pg.evaluate("() => __f")
    testi = [x for x in f['files'] if x['name'].startswith('testo-')]
    ok(len(testi) == 1 and testi[0]['parent'] == 'cart-Testi' and testi[0]['name'].startswith('testo-pdfB-'), 'A testo salvato in «Testi» dal lettore: %s' % [x['name'] for x in testi])
    j = json.loads(testi[0]['testo']) if testi else {}
    ok(j.get('formato') == 'imc-testo-1' and j.get('pagine') == PAGINE, 'A tutte le pagine nel formato imc-testo-1')
    pg.wait_for_function("() => Stato.prendi('l1').pdf[0].driveModificato", timeout=5000)
    ok(pg.evaluate("() => Stato.prendi('l1').pdf[0].driveModificato") == FILE_B['modifiedTime'], 'A versione di Drive scritta nel libro')
    pg.wait_for_function("() => __f.avvisi.some(a => a.includes('Claude'))", timeout=5000)
    ok(any('Fasano bio.pdf' in a and 'Claude' in a for a in pg.evaluate("() => __f.avvisi")), 'A avviso: si apre anche in Claude')
    pg.evaluate("() => { document.querySelector('.visore .btn-testo, [aria-label=Chiudi]')?.click(); __f.scritture = []; }")
    leggi(pg, pg.evaluate("() => Stato.prendi('l1')"))
    pg.wait_for_function("() => document.querySelector('.pdf-num') && /1 \\/ 3/.test(document.querySelector('.pdf-num').textContent)", timeout=5000)
    pg.evaluate("() => new Promise(r => setTimeout(r, 300))")
    ok(pg.evaluate("() => __f.scritture") == [], 'A seconda apertura: nessuna nuova scrittura su Drive')
    pg.screenshot(path=os.path.join(QUI, 'artifacts', 'lettore_testo_drive.png'))
    ok(not errs, 'A nessun errore JS (%s)' % errs[:2])
    files = f['files']
    libroA = pg.evaluate("() => Stato.prendi('l1')")

    # ---------- B. PWA, PDF del dispositivo con la copia su Drive ----------
    pg, errs = apri(base1)
    pg.evaluate(FINTI, [[{**FILE_B, 'id': 'copiaC'}], PAGINE, None])
    leggi(pg, libro({'id': 'locale-abc', 'nome': 'Fasano bio.pdf', 'versione': 'abc', 'drive': 'copiaC'}))
    pg.wait_for_function("() => __f.scritture.length > 0", timeout=8000)
    ok(any(n.startswith('testo-copiaC-') for n in pg.evaluate("() => __f.scritture")), 'B PDF del dispositivo: testo salvato col file della copia su Drive')
    ok(not errs, 'B nessun errore JS (%s)' % errs[:2])

    # ---------- C. artefatto: il PDF non arriva, il testo sì ----------
    pg, errs = apri(base2)
    pg.evaluate(FINTI, [files, ['NON DEVE USCIRE'], 'File too large for download, over limit of 10 MB'])
    leggi(pg, libroA)
    pg.wait_for_function("() => document.querySelector('.fonti-estratto')", timeout=8000)
    ok('mitosi' in pg.inner_text('.fonti-estratto'), 'C artefatto: il lettore mostra il testo salvato della pagina 1')
    ok(pg.evaluate("() => __f.scritture") == [], 'C artefatto: nessuna scrittura su Drive')
    ok(not errs, 'C nessun errore JS (%s)' % errs[:2])

    # ---------- D. artefatto: il libro non ha ancora la versione di Drive (dati della PWA non ancora arrivati) ----------
    pg, errs = apri(base2)
    pg.evaluate(FINTI, [files, ['NON DEVE USCIRE'], 'File too large for download, over limit of 10 MB'])
    senza = {**libroA, 'pdf': [{k: v for k, v in libroA['pdf'][0].items() if k != 'driveModificato'}]}
    leggi(pg, senza)
    pg.wait_for_function("() => document.querySelector('.fonti-estratto') || /Non riesco/.test(document.body.innerText)", timeout=8000)
    ok(pg.locator('.fonti-estratto').count() == 1 and 'mitosi' in pg.inner_text('.fonti-estratto'), 'D senza versione nel libro: la chiede a Drive e mostra il testo salvato')
    ok(not errs, 'D nessun errore JS (%s)' % errs[:2])
    br.close()
srv1.shutdown(); srv2.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK'); import sys; sys.exit(1 if err else 0)
