"""K-08 (wizard del piano): scrivere una materia nuova e non arrivare al piano (critico, profilo non compilato o
foglio chiuso) non lascia più un record `materia` orfano; il record nasce solo col piano salvato, con il nome scritto.
Aprire il wizard da un libro con una materia sconosciuta non crea nulla finché il piano non c'è.
La 156 mostra la scala dei gradini al posto di «Piano critico» (scegliere un gradino crea il piano).
Rosso prima: record «Biochimica K08» creato al primo tentativo fallito e «Fisiologia K08» all'apertura."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n: '\n'.join('%d Capitolo %d ..... %d' % (i + 1, i + 1, 1 + i * 12) for i in range(n))
MAT = "n => Stato.tutti('materia').filter(m => !m.deleted && m.nome === n).map(m => m.codice)"

def apri(pg, da_libro=None):
    pg.evaluate("""(l) => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(l || false); }""", da_libro)
    pg.wait_for_selector('.pai-base .prof-riga')

def compila(pg, nome, n, ore):
    nuova = pg.locator('.pai-base input.campo-materia-nuova')
    if not nuova.is_visible():
        sel = pg.locator('.pai-base .campo-materia select'); sel.select_option('__nuova__')
    nuova.fill(nome)
    pg.locator('.pai-base textarea[aria-label="Indice del libro"]').first.fill(INDICE(n))
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill(str(ore))
    pg.locator('details.pai-avanzate > summary').click()
    pg.locator('details.pai-indice > summary').click()   # U-188: indice e AI in una riga piegata dentro «Avanzate»
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")

    # 1) tentativo critico (400 capitoli in 0,5 h al giorno): la scala dei gradini (156), niente piano, niente materia
    apri(pg); compila(pg, 'Biochimica K08', 400, 0.5)
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_selector('.pai-scala', timeout=20000)
    ok(pg.evaluate(MAT, 'Biochimica K08') == [], 'tentativo critico: nessun record materia (%s)' % pg.evaluate(MAT, 'Biochimica K08'))

    # 2) stesso nome, piano possibile: piano salvato e record creato col codice del piano
    pg.locator('.pai-base textarea[aria-label="Indice del libro"]').first.fill(INDICE(4)); pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill('3')
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano", timeout=30000)
    cod = pg.evaluate(MAT, 'Biochimica K08')
    piano = pg.evaluate("() => (Studio.pkPiani().find(p => p.id === UI.studioPiano) || {}).vincoliAI?.materiaCodice")
    ok(len(cod) == 1 and cod[0] == piano, 'piano salvato: un record «Biochimica K08» con il codice del piano (%s / %s)' % (cod, piano))

    # 3) wizard aperto da un libro con materia sconosciuta, poi chiuso: niente record
    pg.evaluate("""() => Stato.salva({ id: 'lib-k08', type: 'libro', updatedAt: Date.now(), nome: 'Libro K08', materia: 'Fisiologia K08', fonte: 'auto', mappa: null,
      pdf: [], indice: [{ capitolo: '1 Cuore', pagina: 1 }, { capitolo: '2 Rene', pagina: 20 }, { capitolo: '3 Polmone', pagina: 40 }] }, true)""")
    apri(pg, 'lib-k08')
    ok(pg.evaluate(MAT, 'Fisiologia K08') == [], 'apertura dal libro: nessun record materia (%s)' % pg.evaluate(MAT, 'Fisiologia K08'))
    ok(pg.locator('.pai-base .campo-materia select').evaluate("s => s.options[s.selectedIndex].text") == 'Fisiologia K08', 'la materia del libro è proposta nel menu')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('K-08 wizard: %d controlli falliti' % len(err) if err else 'TUTTO OK K-08 wizard')
raise SystemExit(1 if err else 0)
