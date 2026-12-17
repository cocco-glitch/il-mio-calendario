"""17/12/2026 (richiesta dell'utente): «possiamo mettere nella PWA un tasto che prepari esplicitamente un libro per Claude?».
Nella pagina del libro in Biblioteca, scheda «Claude»: lo stato a parole («Da preparare» / «✓ Pronto per Claude») e, nella PWA,
«Prepara per Claude» (CopiaPdf.preparaLibro): versione di Drive nel libro, testo salvato su Drive, errori a vista.
- A libro di biologia (IT) con il PDF su Drive: «Da preparare» → tocco → testo salvato con l'id e la versione di Drive, versione
    scritta nel libro, «✓ Pronto per Claude»; riaperta la pagina lo stato viene da Drive (una ricerca sola).
- B libro di economics (EN) con un PDF solo su un altro dispositivo: il tocco dice perché non si può, a parole.
- tutorial «bibclaude» sul tasto; niente scorrimento orizzontale a 360 px; nessun errore JS.
Servizi simulati: Drive (api, collegato), PdfCache.prendi, TestoPdf.tutte, FontiStudioDrive.salvaTesto; rete esterna bloccata."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MOD = '2026-10-16T09:41:02.696Z'
PREPARA = """async (mod) => {
  await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined'); await caricaFontiDrive();
  await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined');
  window.__s = { salvati: [], nomi: [], ricerche: 0 };
  Object.defineProperty(Drive, 'collegato', { get: () => true, configurable: true });
  window.serveGoogle = () => false;
  const api = Drive.api;
  Drive.api = async (p, o) => {
    if (/^files\\/pdfBio$/.test(p)) return { modifiedTime: mod };
    if (p === 'files' && /testo-/.test(o.query.q)) { __s.ricerche++; return { files: __s.nomi.map(name => ({ id: 'x', name })) }; }
    if (p === 'files' && /imcHash/.test(o.query.q)) return { files: [] };
    return api(p, o);
  };
  PdfCache.prendi = async (id, avanza, v, soloLocale) => { if (id.startsWith('locale-')) throw new Error('PDF locale non più in cache'); avanza && avanza(5, 10); return new Uint8Array(64); };
  TestoPdf.tutte = async () => ['La glicolisi avviene nel citoplasma. ', 'Produce due molecole di piruvato.\\n'];
  FontiStudioDrive.salvaTesto = async (f, pagine) => { __s.salvati.push([f.id, f.modificato, pagine.length]); __s.nomi.push('testo-' + f.id + '-' + sha256Hex(f.modificato).slice(0, 8) + '.json'); };
  await Stato.salva({ id: 'lib-pc-bio', type: 'libro', updatedAt: 0, nome: 'Biologia di prova', materia: 'BIO', cartella: 'Biologia', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Biologia prova.pdf', id: 'pdfBio', pagine: 900 }] });
  await Stato.salva({ id: 'lib-pc-eco', type: 'libro', updatedAt: 0, nome: 'Economics test', materia: 'ECO', cartella: 'Economia', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Economics test.pdf', id: 'locale-ec0', versione: 'ec0' }] });
  if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('biblioteca'); }"""
STATO = "() => (document.querySelector('[data-stato-claude]') || {}).textContent || ''"

def apri(pg, nome):
    pg.evaluate("() => { if (typeof BibliotecaPagina !== 'undefined') BibliotecaPagina.stato.libro = ''; vai('oggi'); vai('biblioteca'); }")
    pg.wait_for_selector('.bib-riga'); pg.locator('.bib-riga', has_text=nome).locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
    pg.wait_for_function("() => { const s = document.querySelector('[data-stato-claude]'); return s && s.textContent !== 'Controllo…'; }")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA, MOD)

    # A. biologia, PDF su Drive
    apri(pg, 'Biologia di prova')
    ok(pg.locator('.bib-scheda', has_text='Claude').count() == 1, 'A scheda «Claude» nella panoramica del libro')
    ok(pg.evaluate(STATO).startswith('Da preparare'), 'A prima: «Da preparare» (%r)' % pg.evaluate(STATO))
    tasto = pg.locator('[data-prepara-claude]')
    ok(tasto.count() == 1 and tasto.inner_text() == 'Prepara per Claude', 'A nella PWA c’è il tasto «Prepara per Claude»')
    ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), 'A niente scorrimento orizzontale a 360 px')
    tasto.click()
    pg.wait_for_function("() => /Pronto per Claude|Non preparato/.test((document.querySelector('[data-stato-claude]') || {}).textContent || '')")
    ok(pg.evaluate(STATO) == '✓ Pronto per Claude', 'A dopo il tocco: «✓ Pronto per Claude» (%r)' % pg.evaluate(STATO))
    ok(pg.evaluate('() => __s.salvati') == [['pdfBio', MOD, 2]], 'A testo salvato con id e versione di Drive: %s' % pg.evaluate('() => __s.salvati'))
    ok(pg.evaluate("() => Stato.prendi('lib-pc-bio').pdf[0].driveModificato") == MOD, 'A versione di Drive scritta nel libro (serve a Claude per trovare il testo)')
    ok(not tasto.is_disabled(), 'A il tasto torna usabile')
    pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts', 'prepara_claude_A.png'))
    r0 = pg.evaluate('() => __s.ricerche')
    apri(pg, 'Biologia di prova')
    ok(pg.evaluate(STATO) == '✓ Pronto per Claude', 'A riaperta la pagina: lo stato viene da Drive (%r)' % pg.evaluate(STATO))
    ok(pg.evaluate('() => __s.ricerche') == r0 + 1, 'A una ricerca sola su Drive per lo stato')

    # B. economics, PDF solo su un altro dispositivo
    apri(pg, 'Economics test')
    pg.locator('[data-prepara-claude]').click()
    pg.wait_for_function("() => /Pronto per Claude|Non preparato/.test((document.querySelector('[data-stato-claude]') || {}).textContent || '')")
    s = pg.evaluate(STATO)
    ok(s.startswith('Non preparato') and 'Economics test.pdf' in s and 'altro dispositivo' in s, 'B errore a parole, con il nome del file: %r' % s)

    # tutorial
    ok(pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); const v = Aiuti.ELENCO.find(x => x.id === 'bibclaude'); return !!v && v.sel === '[data-prepara-claude]' && /Prepara per Claude/.test(v.testo); }"),
       'tutorial «bibclaude» punta al tasto')
    ok(not errors, 'nessun errore JS (%s)' % errors[:2])
    b.close()

print('\nTUTTO OK' if not err else '\n%d controlli falliti' % len(err))
raise SystemExit(1 if err else 0)
