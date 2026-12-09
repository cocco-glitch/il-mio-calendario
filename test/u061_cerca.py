"""U-061: Cerca.
Prima «Nessun risultato» compariva subito e restava SOTTO i risultati dello studio arrivati dopo (chunk preparazione.js);
non trovava libri della Biblioteca, flashcard e varie impostazioni (per esempio «soglia», «problemi tecnici»).
Ora «Nessun risultato» arriva solo dopo la ricerca nello studio e solo se non c'è niente; libri e flashcard hanno la loro
sezione e si aprono dal risultato; le parole delle impostazioni coprono le righe di Studio e AI e di Dati e backup.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

DATI = """() => {
  Appunti.salva(Appunti.nuovo({ titolo: 'Tonicità U061', testo: '# Idea\\n- acqua\\n' }));
  Stato.salva({ id: 'lib-u061', type: 'libro', updatedAt: 0, nome: 'Fisiologia di Guyton', materia: 'B', pdf: [{ nome: 'guyton-cap1.pdf', pagine: 40 }], fonte: 'auto', mappa: null }, true);
  const m = Carte.nuovoMazzo('Membrane U061'); Carte.riempi(m.id, [{ f: 'Pompa sodio-potassio', r: '3 Na fuori, 2 K dentro' }]);
  Stato.salva({ id: 'lib-u061-vuoto', type: 'libro', updatedAt: 0, nome: 'Guyton senza file', materia: 'B', pdf: [], fonte: 'auto', mappa: null }, true);
  Stato.notifica();
}"""
NESSUNO = "() => [...document.querySelectorAll('main .vuoto')].filter(e => /Nessun risultato/.test(e.textContent)).length"
SEZIONI = "() => [...document.querySelectorAll('main .card-titolo, main h2')].map(e => e.textContent.trim())"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(DATI)
    pg.evaluate("UI.q = ''; vai('cerca')"); pg.wait_for_selector('input.rapido')
    ok('libri, flashcard' in pg.inner_text('main'), 'il messaggio iniziale dice che cerca anche libri e flashcard')

    def cerca(t):
        pg.fill('input.rapido', t)
        pg.wait_for_function("() => document.querySelector('main [data-cerca-studio]') || [...document.querySelectorAll('main .vuoto')].some(e => /Nessun risultato/.test(e.textContent))", timeout=10000)
        return pg.evaluate(SEZIONI)

    # 1. solo risultati dello studio: nessun «Nessun risultato» (prima restava sotto)
    s = cerca('tonicità')
    ok(any(x.startswith('Appunti') for x in s) and pg.evaluate(NESSUNO) == 0, 'risultati solo nello studio: nessun «Nessun risultato» (%s, %d)' % (s, pg.evaluate(NESSUNO)))
    # 2. niente da nessuna parte: un solo «Nessun risultato»
    cerca('zzqqxx')
    ok(pg.evaluate(NESSUNO) == 1, 'nessuna corrispondenza: un solo «Nessun risultato» (%d)' % pg.evaluate(NESSUNO))
    # 3. impostazioni
    for parola, gruppo in (('soglia', 'Studio e AI'), ('problemi tecnici', 'Dati e backup')):
        pg.fill('input.rapido', parola)
        try: pg.locator('main .voce-titolo', has_text=gruppo).first.wait_for(timeout=5000); trovato = True
        except Exception: trovato = False
        ok(trovato, '«%s» porta a Impostazioni › %s' % (parola, gruppo))
    # 4. flashcard: sezione e apertura dell'editor della carta
    s = cerca('sodio')
    ok(any(x.startswith('Flashcard') for x in s), 'trova la flashcard (%s)' % s)
    pg.locator('main [data-cerca-studio] .voce-lista', has_text='Pompa sodio-potassio').click()
    pg.wait_for_selector('.foglio textarea')
    ok(pg.locator('.foglio textarea').first.input_value() == 'Pompa sodio-potassio', 'il risultato apre la carta nell\'editor')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.foglio')")
    # 5. libro: sezione e apertura nella Biblioteca
    pg.evaluate("UI.q = ''; vai('cerca')"); pg.wait_for_selector('input.rapido')
    s = cerca('guyton')
    ok('Libri · 1' in s, 'trova il libro della Biblioteca, non quello senza PDF che la Biblioteca non mostra (%s)' % s)
    pg.locator('main [data-cerca-studio] .voce-lista', has_text='Fisiologia di Guyton').click()
    try:
        pg.wait_for_selector('.bib-indietro', timeout=10000)
        ok('Fisiologia di Guyton' in pg.inner_text('main'), 'il risultato apre la scheda del libro in Biblioteca')
    except Exception:
        ok(False, 'il risultato apre la scheda del libro in Biblioteca (nessun «← indietro»)')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
