"""U-056 allineamento 2 (08/12): Biblioteca › indice del libro a 360 px. La pagina dell'argomento («pp. 131–1139 ⚠ 1009 pagine»)
non andava mai a capo (176-206 px), così schiacciava il titolo fino a 50 px su 5 righe e, nelle righe ⚠ (9 px in più di bordo),
spingeva «Quiz» fuori dallo schermo. Scelta dell'utente: pagina e avviso su una seconda riga sotto il titolo, «Quiz» resta in fila,
più il tocco prolungato sull'argomento (⭐ tasti multifunzione: Apri nel lettore · Quiz · Correggi la pagina) con la sua voce tutorial.
A) 360 px, rete chiusa, proprietario: ogni titolo ≥ 200 px, «3.1 Eredità legata al sesso» su 1 riga, pagina sotto il titolo,
   «Quiz» intero dentro lo schermo e dentro la riga (anche nelle righe ⚠), niente scorrimento orizzontale.
B) tocco prolungato sull'argomento: le 3 voci; «Correggi la pagina» apre la domanda della pagina. Tocco normale invariato
   (riga ⚠ fuori ordine → domanda della pagina). C) voce tutorial «lungoindice» in ELENCO, ancorata a un argomento."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, ai_libri

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

IND = [('Capitolo 1 La cellula', 1), ('1.1 Membrana plasmatica', 2), ('1.2 Trasporto di membrana: diffusione facilitata, trasporto attivo primario e secondario', 9),
       ('1.3 Il nucleo', 15), ('Capitolo 2 Acidi nucleici', 21), ('2.1 Replicazione del DNA nei procarioti e negli eucarioti', 22),
       ('2.2 Trascrizione', 30), ('2.3 Maturazione dell\'mRNA: capping, poliadenilazione e splicing alternativo', 36), ('2.4 Traduzione', 33),
       ('Capitolo 3 Genetica mendeliana e non mendeliana', 120), ('3.1 Eredità legata al sesso', 131), ('3.2 Alberi genealogici', 1140), ('3.3 Pneumoultramicroscopicosilicovulcanoconiosi', 1150)]   # una parola da ~350 px senza spazi né trattini
VOCI_LUNGO = "() => [...document.querySelectorAll('.lungo-menu .lungo-t')].map(b => b.textContent.trim())"
MISURA = """() => [...document.querySelectorAll('ol.bib-indice li')].map(li => { const a = li.querySelector('.bib-arg'), [t, pp] = a.querySelectorAll(':scope > span'), q = li.querySelector('.bib-quiz');
  const rt = t.getBoundingClientRect(), rp = pp.getBoundingClientRect(), rq = q.getBoundingClientRect(), rl = li.getBoundingClientRect(), lh = parseFloat(getComputedStyle(t).lineHeight) || 20;
  return { t: t.textContent, dubbio: li.classList.contains('bib-dubbio'), tit: Math.round(rt.width), righe: Math.round(rt.height / lh), sotto: rp.top >= rt.bottom - 1,
           quiz: rq.right <= innerWidth + 0.5 && rq.right <= rl.right + 0.5 && rq.width >= 44, pag: pp.textContent,
           esce: t.scrollWidth > t.clientWidth + 1 || a.scrollWidth > a.clientWidth + 1 }; })"""

def chiudi(pg):
    pg.keyboard.press('Escape')
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo:not(.esce)')", timeout=3000)
    pg.wait_for_function('() => performance.now() - lungoAppena > 520')   # lungo() ignora i clic nei 500 ms dopo l'apertura

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("""async (ind) => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
      await Stato.salva({ id: 'bu1', type: 'libro', updatedAt: 0, nome: 'Biologia di prova', materia: 'Biologia', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'Biologia.pdf', id: 'locale-bu1', versione: 'v1', pagine: 1200 }], indice: ind.map(([c, p]) => ({ capitolo: c, pagina: p })) }, true);
      vai('biblioteca'); }""", IND)
    ai_libri(pg, 'Biologia di prova'); pg.locator('.bib-apri', has_text='Biologia di prova').first.click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('ol.bib-indice')

    # A) misure
    m = pg.evaluate(MISURA)
    ok(len(m) == len(IND), 'A: %d argomenti in elenco' % len(m))
    ok(any(r['dubbio'] and 'fuori ordine' in r['pag'] for r in m) and any(r['dubbio'] and 'pagine' in r['pag'] for r in m), 'A: ci sono righe ⚠ (lunghe e fuori ordine)')   # il ⚠ diventa un'icona: si legge il testo
    stretti = [(r['t'][:20], r['tit']) for r in m if r['tit'] < 200]
    ok(not stretti, 'A: ogni titolo è largo ≥ 200 px (min %d px%s; prima 50)' % (min(r['tit'] for r in m), '; stretti: %s' % stretti if stretti else ''))
    e31 = next(r for r in m if r['t'].startswith('3.1'))
    ok(e31['righe'] == 1, 'A: «3.1 Eredità legata al sesso» su 1 riga (%d; prima 5)' % e31['righe'])
    ok(all(r['sotto'] for r in m), 'A: pagina e avviso sotto il titolo in ogni riga')
    escono = [r['t'][:20] for r in m if r['esce']]
    ok(not escono, 'A: nessun testo esce dalla riga, anche con una parola lunghissima (%s)' % escono)
    fuori = [r['t'][:20] for r in m if not r['quiz']]
    ok(not fuori, 'A: «Quiz» intero, ≥ 44 px, dentro lo schermo e la riga, anche nelle righe ⚠ (fuori: %s)' % fuori)
    ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'A: niente scorrimento orizzontale a 360 px')

    # B) tocco prolungato e tocco normale
    arg = pg.locator('ol.bib-indice li', has_text='1.1 Membrana plasmatica').locator('.bib-arg')
    arg.click(button='right')
    try: pg.wait_for_selector('.lungo-menu', timeout=3000); vl = pg.evaluate(VOCI_LUNGO)
    except Exception: vl = []
    ok(vl == ['Apri nel lettore', 'Quiz', 'Correggi la pagina'], 'B: tocco prolungato sull\'argomento: Apri nel lettore · Quiz · Correggi la pagina (%s)' % vl)
    if vl:
        pg.wait_for_function('() => performance.now() - lungoAppena > 520')   # lungo() ignora i clic nei 500 ms dopo l'apertura
        pg.locator('.lungo-menu [role=menuitem]', has_text='Correggi la pagina').click()
        try: pg.wait_for_selector('text=Pagina di «1.1 Membrana plasmatica»', timeout=3000); c = True
        except Exception: c = False
        ok(c, 'B: «Correggi la pagina» apre la domanda della pagina di quell\'argomento')
        if c: pg.keyboard.press('Escape'); pg.wait_for_selector('text=Pagina di «1.1 Membrana plasmatica»', state='detached', timeout=3000)
        pg.wait_for_function('() => performance.now() - lungoAppena > 520')
    pg.locator('ol.bib-indice li', has_text='2.4 Traduzione').locator('.bib-arg').click()
    try: pg.wait_for_selector('text=Pagina di «2.4 Traduzione»', timeout=3000); c = True
    except Exception: c = False
    ok(c, 'B: controllo, il tocco normale su una riga ⚠ fuori ordine apre ancora la domanda della pagina')
    if c: pg.keyboard.press('Escape')
    ok(pg.locator('ol.bib-indice .bib-quiz').count() == len(IND), 'B: «Quiz» resta in fila su ogni argomento (1 tocco)')

    # C) tutorial
    a = pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return Aiuti.ELENCO.find(x => x.id === 'lungoindice'); }")
    ok(bool(a) and 'biblioteca' in a['dove'] and pg.locator(a['sel']).count() == len(IND) and 'Tieni premuto' in a['testo'],
       'C: voce tutorial «lungoindice» in ELENCO, ancorata agli argomenti (%s)' % (a and a['sel']))

    pg.screenshot(path=os.environ.get('FOTO', 'u056-bib-indice.png')) if '--foto' in sys.argv else None
    ok(not errori, 'nessun errore di pagina (%s)' % errori[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
