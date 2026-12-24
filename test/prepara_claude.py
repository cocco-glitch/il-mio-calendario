"""17/12/2026 (richiesta dell'utente): «possiamo mettere nella PWA un tasto che prepari esplicitamente un libro per Claude?».
Nella pagina del libro in Biblioteca, scheda «Claude»: lo stato a parole («Da preparare» / «✓ Pronto per Claude») e, nella PWA,
«Prepara per Claude» (CopiaPdf.preparaLibro): versione di Drive nel libro, testo salvato su Drive, errori a vista.
- A libro di biologia (IT) con il PDF su Drive: «Da preparare» → tocco → testo salvato con l'id e la versione di Drive, versione
    scritta nel libro, «✓ Pronto per Claude»; riaperta la pagina lo stato viene da Drive (una ricerca sola).
- B libro di economics (EN) con un PDF solo su un altro dispositivo: il tocco dice perché non si può, a parole.
- C secondo tocco con il testo di quella versione già su Drive: nessuna seconda lettura del PDF, sempre «✓ Pronto per Claude».
- D (allineamento 3) tocco prolungato sul libro: 6 voci, «Prepara per Claude» sopra «Nel cestino…»; apre la panoramica e avvia il tasto.
- E (allineamento 5) «I miei dati»: sotto «Leggibili anche in Claude» il libro da preparare, che apre la sua pagina.
- F (allineamenti 1 e 2) lettore in Claude e blocchi interrotti rimandano a «Prepara per Claude».
- G (allineamento 4) Studio, «Scarica i PDF del libro»: il libro della Biblioteca passa da «Prepara per Claude» e il tasto lo dice.
- tutorial «bibclaude» sul tasto; niente scorrimento orizzontale a 360 px; nessun errore JS.
Servizi simulati: Drive (api, collegato), PdfCache.prendi, TestoPdf.tutte, FontiStudioDrive.salvaTesto; rete esterna bloccata."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, ai_libri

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
    if (/^files\\/pdfBio$/.test(p)) { __s.meta = (__s.meta || 0) + 1; return { modifiedTime: mod }; }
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
    ai_libri(pg, nome); pg.locator('.bib-riga', has_text=nome).locator('.bib-apri').click(); pg.wait_for_selector('.bib-dettaglio')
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

    # C. secondo tocco: il testo di questa versione è già su Drive
    apri(pg, 'Biologia di prova')
    pg.locator('[data-prepara-claude]').click()
    pg.wait_for_function("() => !document.querySelector('[data-prepara-claude]').disabled")
    ok(pg.evaluate(STATO) == '✓ Pronto per Claude' and len(pg.evaluate('() => __s.salvati')) == 1, 'C secondo tocco: nessuna seconda lettura del PDF (%r, %s)' % (pg.evaluate(STATO), pg.evaluate('() => __s.salvati')))
    r = pg.evaluate("async () => { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); const v = []; for (const f of [() => PreparaTutti.libro(Stato.prendi('lib-pc-bio')), () => CopiaPdf.copiaTutti()]) { const p = f(); v.push(Schermo.occupato()); await p; v.push(Schermo.occupato()); } return v; }")
    ok(r == [True, False, True, False], 'C mentre si prepara o si copia il lavoro è segnato in corso, e l’app aggiornata non si ricarica a metà (N34): %s' % r)

    # D. tocco prolungato sul libro (allineamento 3)
    pg.evaluate("() => { BibliotecaPagina.stato.libro = ''; vai('oggi'); vai('biblioteca'); }"); ai_libri(pg)
    m0 = pg.evaluate('() => __s.meta')
    ai_libri(pg, 'Biologia di prova'); pg.locator('.bib-riga', has_text='Biologia di prova').locator('.bib-apri').click(button='right'); pg.wait_for_selector('.lungo-menu .lungo-t')
    voci = pg.locator('.lungo-menu .lungo-t').all_inner_texts()
    ok(len(voci) == 6 and voci[-2:] == ['Prepara per Claude', 'Nel cestino…'], 'D tocco prolungato: 6 voci, «Prepara per Claude» sopra «Nel cestino…» (%s)' % voci)
    pg.wait_for_function('() => performance.now() - lungoAppena > 520')   # lungo() ignora i clic nei 500 ms dopo l'apertura
    pg.locator('.lungo-menu .lungo-voce', has_text='Prepara per Claude').click()
    pg.wait_for_function("(m) => __s.meta > m && document.querySelector('[data-prepara-claude]') && !document.querySelector('[data-prepara-claude]').disabled", arg=m0)
    ok(pg.evaluate(STATO) == '✓ Pronto per Claude', 'D la voce apre la panoramica e avvia «Prepara per Claude» (%r)' % pg.evaluate(STATO))

    # E. «I miei dati» (allineamento 5)
    pg.evaluate("async () => { await caricaChunk('spazio.js', () => typeof Spazio !== 'undefined'); const b = document.createElement('div'); b.id = 'prova-spazio'; document.body.append(b); await Spazio.disegna(b); }")
    pg.wait_for_selector('#prova-spazio [data-da-preparare]')
    riga = pg.locator('#prova-spazio [data-da-preparare]').inner_text()
    ok(riga == 'Da preparare: Economics test', 'E elenco dei libri da preparare: %r' % riga)
    pg.evaluate("() => document.querySelector('#prova-spazio [data-da-preparare] button').click()")   # il riquadro di prova sta sotto l'app, fuori dallo schermo
    pg.wait_for_function("() => /Economics test/.test((document.querySelector('.bib-dettaglio') || {}).textContent || '')")
    ok(pg.locator('[data-prepara-claude]').count() == 1, 'E il nome apre la pagina del libro con il tasto')
    pg.evaluate("() => document.getElementById('prova-spazio').remove()")

    # F. messaggi del lettore in Claude e dei blocchi interrotti (allineamenti 1 e 2)
    v = pg.evaluate("() => FontiStudioDrive.vista('testo', 1).textContent")
    ok('Prepara per Claude' in v and 'attendi la conferma' not in v, 'F1 lettore: rimanda al tasto (%r)' % v[:110])
    pg.evaluate("""async () => { await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined'); Drive.sottocartella = async () => { throw new Error('Drive 500'); };
      await PdfPezzi.prepara({ id: 'pdfGrande', modificato: 'v1' }, new Blob([new Uint8Array(9.5e6)]), 'Economics test.pdf', true); }""")
    a = pg.evaluate("() => Array.from(document.querySelectorAll('#avvisi .avviso')).map(x => x.textContent).find(t => /interrotta/.test(t)) || ''")
    ok('Prepara per Claude' in a and 'Economics test.pdf' in a, 'F2 blocchi interrotti: rimanda al tasto (%r)' % a)

    # G. Studio, «Scarica i PDF del libro» (allineamento 4)
    k = pg.evaluate("""() => { for (const pk of Studio.pkStep()) for (const mat of pk.materie || []) if (pk.risorse && pk.risorse.libri && pk.risorse.libri[mat.m])
      for (const sub of mat.sotto || mat.sottostep || []) return sub.k; return null; }""")
    if k:
        m0 = pg.evaluate('() => __s.meta')
        pg.evaluate("""(k) => { Studio.pdfPagina = async () => ({ id: 'pdfBio', nome: 'Biologia prova.pdf' }); FontiStudioDrive.scaricaLibro = async () => {}; UI.studioSub = k; vai('studio'); }""", k)
        pg.get_by_role('button', name='Scarica i PDF del libro (apertura immediata)').click()
        TROVA = "() => Array.from(document.querySelectorAll('#avvisi .avviso')).map(a => a.textContent).find(t => /pronti anche offline|per Claude no/.test(t))"
        pg.wait_for_function(TROVA)
        t = pg.evaluate(TROVA)
        ok(t == 'PDF del libro pronti anche offline e in Claude ✓' and pg.evaluate('() => __s.meta') > m0, 'G Studio: il libro passa da «Prepara per Claude» (%r)' % t)
        pg.evaluate("() => { UI.studioSub = null; }")
    else: ok(False, 'G nessun sottostep con un libro in Studio')

    # tutorial
    ok(pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); const v = Aiuti.ELENCO.find(x => x.id === 'bibclaude'); return !!v && v.sel === '[data-prepara-claude]' && /Prepara per Claude/.test(v.testo); }"),
       'tutorial «bibclaude» punta al tasto')
    ok(not errors, 'nessun errore JS (%s)' % errors[:2])
    b.close()

print('\nTUTTO OK' if not err else '\n%d controlli falliti' % len(err))
raise SystemExit(1 if err else 0)
