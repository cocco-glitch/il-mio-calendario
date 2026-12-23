"""157 (18/12, utente «approvo»): «Estrai indice» usa i segnalibri del PDF quando le pagine d'indice non danno argomenti.
Chunk indice-segnalibri.js, caricato solo in quel caso. Stessa regola dell'indice stampato: si salvano le voci che non ne
contengono altre; con due o più livelli le voci di primo livello senza figli sono apparato (copertina, indice analitico);
un titolo ripetuto 3+ volte (Summary, Key Terms) e, se la maggioranza è numerata, una voce senza numero sono apparato.
IT: PDF con etichette di pagina (pagine stampate). EN: PDF senza numeri (pagine del PDF), sottotitoli senza numero.
Un libro con l'indice stampato leggibile non carica il chunk. A 360 px la scheda Indice non scorre di lato."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, pdf_testo as pdf, ai_libri

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
os.makedirs('test/artifacts', exist_ok=True)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)

# IT: copertina e premessa (ii), poi pagine stampate 1–6; nessuna pagina d'indice leggibile
IT = pdf([['Patologia di prova'], ['Premessa']] + [['Testo della pagina %d del capitolo, senza indice' % i] for i in range(1, 7)],
         [('Copertina', 1, []), ('1 La flogosi', 3, [('1.1 Fagocitosi', 3, []), ('1.2 Mediatori', 5, [('1.2.1 Istamina', 5, [('Nota storica', 6, [])])]), ('Riepilogo', 6, [])]),
          ('2 Immunità', 7, [('2.1 Anticorpi', 8, []), ('Domande di verifica', 8, [])]), ('Indice analitico', 8, [])],
         '0 << /S /r >> 2 << /S /D >>')
# EN: nessun numero di pagina, sottotitoli senza numero
EN = pdf([[t + ': body text of the chapter, no contents page'] for t in ('Psychology test', 'Memory', 'Encoding', 'Retrieval', 'Sleep', 'Dreams', 'Emotion')],
         [('Chapter 1 Memory', 2, [('Encoding', 3, []), ('Retrieval', 4, []), ('Summary', 4, [])]), ('Chapter 2 Sleep', 5, [('Why We Dream', 6, []), ('Summary', 6, [])]),
          ('Chapter 3 Emotion', 7, [('Basic Emotions', 7, []), ('Summary', 7, [])])])
# indice stampato leggibile + segnalibri diversi: vince l'indice, il chunk non si carica
STAMPATO = pdf([['Biologia di prova'], ['Indice', '1.1 La membrana plasmatica ..... 2', '1.2 Il nucleo ..... 3', '2.1 Replicazione del DNA ..... 4'],
                ['La membrana'], ['Il nucleo'], ['Il DNA']], [('Segnalibro diverso', 3, [('Altro', 4, [])])])
PREPARA = """async (libri) => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  for (const [id, nome, b, n] of libri) { await PdfCache.conserva('locale-' + id, new Uint8Array(b), 'v1');
    Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: 'Prova', fonte: 'auto', mappa: null, pdf: [{ nome: nome + '.pdf', id: 'locale-' + id, versione: 'v1', pagine: n }] }, true); } }"""
VOCI = "(id) => (Stato.prendi(id).indice || []).map(v => v.capitolo + ' → ' + v.pagina)"
ESTRAI = "async (id) => { await Biblioteca.estraiIndice(Stato.prendi(id)); return typeof IndiceSegnalibri !== 'undefined'; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1])
    pg.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('main')")
    pg.evaluate(PREPARA, [['sg3', 'Biologia stampata', STAMPATO, 5], ['sg1', 'Patologia di prova', IT, 8], ['sg2', 'Psychology test', EN, 7]])
    caricato = pg.evaluate(ESTRAI, 'sg3')
    ok(pg.evaluate(VOCI, 'sg3') == ['1.1 La membrana plasmatica → 2', '1.2 Il nucleo → 3', '2.1 Replicazione del DNA → 4'] and not caricato,
       'indice stampato leggibile: vince lui e il chunk dei segnalibri non si carica (%s, caricato=%s)' % (pg.evaluate(VOCI, 'sg3'), caricato))
    pg.evaluate(ESTRAI, 'sg1'); v = pg.evaluate(VOCI, 'sg1')
    ok(v == ['1.1 Fagocitosi → 1', '1.2.1 Istamina → 3', '2.1 Anticorpi → 6'],
       'IT: argomenti dai segnalibri con le pagine stampate; niente copertina né indice analitico; voci senza numero tra voci numerate = apparato; sotto il 3° livello vale l’antenato (%s)' % v)
    ok(pg.evaluate("() => { const l = Stato.prendi('sg1'); return !!(l.mappa && l.mappa.tratti.length) && l.indicePdf === 'locale-sg1'; }"), 'IT: mappa delle pagine salvata con l’indice')
    pg.evaluate(ESTRAI, 'sg2'); v = pg.evaluate(VOCI, 'sg2')
    ok(v == ['Encoding → 3', 'Retrieval → 4', 'Why We Dream → 6', 'Basic Emotions → 7'], 'EN: sottotitoli senza numero, pagine del PDF; «Summary» ripetuto in ogni capitolo è apparato (%s)' % v)
    # dal libro al piano: le pagine arrivano giuste anche senza mappa (pagina del PDF = pagina del libro)
    u = pg.evaluate("""async () => { await caricaFontiStudio(); await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined');
      const f = await Biblioteca.leggiFonte('locale-sg1'); return Pianificatore.unitaDaStruttura(MappaPiano.strutturaDaFonti([f])).map(x => x.titolo + ' ' + x.pagine.join('-')); }""")
    ok(u == ['Fagocitosi 3-4', 'Istamina 5-7', 'Anticorpi 8-8'], 'IT: il piano usa le pagine del PDF ricavate dalla mappa (%s)' % u)
    # interfaccia a 360 px: scheda Indice del libro EN
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-centro')
    ai_libri(pg, 'Psychology test'); pg.locator('.bib-apri', has_text='Psychology test').first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('.bib-indice li')
    ok(pg.locator('.bib-indice li').count() == 4, 'la scheda Indice mostra i 4 argomenti')
    ok(not pg.evaluate("(() => { const e = document.querySelector('.pagina.bib'); return e.scrollWidth > e.clientWidth + 1; })()"), 'a 360 px la scheda non scorre di lato')
    pg.screenshot(path='test/artifacts/indice-segnalibri-360.png')
    ok(not pg.locator('text=PDF scansionato').count(), 'PDF con testo: nessun OCR')
    ok(not errors, 'nessun errore JS (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
