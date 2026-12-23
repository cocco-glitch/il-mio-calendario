"""Intervento B (15/12/2026): testo dei libri su Drive, provato nelle due build vere in Chromium a 360 px.
- A PWA (dist/): testoLibro di un libro con il PDF su Drive estrae il testo una volta e lo salva nella cartella «Testi»
    come testo-<id>-<versione>.json (formato imc-testo-1); la seconda chiamata non riapre il PDF.
- B artefatto (dist-artefatto/, rifatta qui con build-artefatto.mjs): con gli stessi file di Drive e un PDF che il connettore non
    restituisce (oltre i 10 MB) testoLibro ricompone le pagine dal JSON, nello stesso ordine e con gli stessi numeri, senza aprire
    il PDF e senza scrivere su Drive.
- C artefatto senza testo salvato: l'errore dice dei 10 MB e di aprire il libro una volta dall'app del sito.
- nessun errore JS nelle due build.
Pagine di due materie e due lingue (fisiologia IT, economics EN). Servizi simulati: Drive (cerca, scaricaTesto, sottocartella, carica,
collegato), PdfCache.prendi e TestoPdf.tutte (pdf.js non serve: si prova il percorso del testo, non l'estrazione)."""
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

PAGINE = ['Il potenziale di riposo della membrana è di circa -70 mV.', 'Market equilibrium occurs where demand meets supply.',
          'La pompa sodio-potassio scambia 3 Na+ con 2 K+.']
FINTI = """([files, pagine, pdfRotto]) => {
  window.__f = { files, scritture: [], aperture: 0 };
  Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true });
  Drive.cerca = async (t, mime) => __f.files.filter(f => f.name.startsWith(t) && (!mime || f.mimeType === mime));
  Drive.scaricaTesto = async id => __f.files.find(f => f.id === id).testo;
  Drive.sottocartella = async n => 'cart-' + n;
  Drive.carica = async (nome, parent, testo, mime, idEs) => { __f.scritture.push(nome); const id = 'f' + __f.files.length; __f.files.push({ id, name: nome, mimeType: mime, parent, testo }); return id; };
  PdfCache.prendi = async () => { if (pdfRotto) throw new Error(pdfRotto); return new Uint8Array([37, 80, 68, 70]); };
  TestoPdf.tutte = async (dati, k) => { await dati(); __f.aperture++; return pagine; };
}"""
LIBRO = "({ id: 'l1', type: 'libro', titolo: 'Fisiologia', pdf: [{ nome: 'Guyton.pdf', segmentoDa: 1 }] })"
PDF = [{'id': 'pdfA', 'name': 'Guyton.pdf', 'mimeType': 'application/pdf', 'modifiedTime': '2026-12-01T10:00:00.000Z'}]

with sync_playwright() as p:
    br = p.chromium.launch()
    def apri(base):
        pg = br.new_context(viewport={'width': 360, 'height': 780}).new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof caricaFontiDrive === 'function' && typeof Drive !== 'undefined'"); pg.evaluate('() => caricaFontiDrive()')   # 23/12: testoLibro sta in fonti-drive.js
        return pg, errs

    # ---------- A. PWA ----------
    pg, errs = apri(base1)
    pg.evaluate(FINTI, [PDF, PAGINE, None])
    r = pg.evaluate("async () => (await testoLibro(" + LIBRO + ")).map(x => x.n + ':' + x.testo.slice(0, 12))")
    pg.wait_for_function("() => __f.scritture.length > 0", timeout=5000)
    f = pg.evaluate("() => __f")
    ok(r == ['1:Il potenzial', '2:Market equil', '3:La pompa sod'], 'A pagine numerate dal PDF: %s' % r)
    testi = [x for x in f['files'] if x['name'].startswith('testo-')]
    ok(len(testi) == 1 and testi[0]['parent'] == 'cart-Testi' and testi[0]['name'].startswith('testo-pdfA-') and testi[0]['name'].endswith('.json'), 'A salvato nella cartella «Testi»: %s' % [(x['name'], x.get('parent')) for x in testi])
    j = json.loads(testi[0]['testo']) if testi else {}
    ok(j.get('formato') == 'imc-testo-1' and j.get('pagine') == PAGINE and j.get('parti') == 1, 'A formato imc-testo-1 con tutte le pagine')
    pg.evaluate("async () => { __f.aperture = 0; await testoLibro(" + LIBRO + "); }")
    ok(pg.evaluate("() => __f.aperture") == 0, 'A seconda volta: nessuna nuova apertura del PDF (testo dalla cache o da Drive)')
    ok(not errs, 'A nessun errore JS (%s)' % errs[:2])
    files = f['files']

    # ---------- B. artefatto con il testo salvato ----------
    pg, errs = apri(base2)
    ok(pg.evaluate("() => IN_ARTEFATTO"), 'B la build dell\'artefatto ha IN_ARTEFATTO acceso')
    pg.evaluate(FINTI, [files, ['NON DEVE USCIRE'], 'file troppo grande per il connettore'])
    r = pg.evaluate("async () => (await testoLibro(" + LIBRO + ")).map(x => x.n + ':' + x.testo.slice(0, 12))")
    ok(r == ['1:Il potenzial', '2:Market equil', '3:La pompa sod'], 'B stesse pagine e numeri dal JSON di Drive: %s' % r)
    g = pg.evaluate("() => ({ a: __f.aperture, s: __f.scritture })")
    ok(g['a'] == 0 and g['s'] == [], 'B nessuna apertura del PDF e nessuna scrittura su Drive: %s' % g)
    ok(not errs, 'B nessun errore JS (%s)' % errs[:2])

    # ---------- C. artefatto senza testo salvato ----------
    pg, errs = apri(base2)
    pg.evaluate(FINTI, [PDF, PAGINE, 'Drive non ha restituito il contenuto del file'])
    msg = pg.evaluate("async () => { try { await testoLibro(" + LIBRO + "); return 'nessun errore'; } catch (e) { return e.message; } }")
    ok('10 MB' in msg and 'dal sito' in msg and 'Guyton.pdf' in msg, 'C errore spiegato a parole: %s' % msg[:160])
    ok(pg.evaluate("() => __f.scritture.length") == 0, 'C nessuna scrittura su Drive')
    ok(not errs, 'C nessun errore JS (%s)' % errs[:2])
    br.close()
srv1.shutdown(); srv2.shutdown()
print('FALLITI: ' + str(len(err)) if err else 'TUTTO OK')
