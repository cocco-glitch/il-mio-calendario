"""U-194 (G2B-04, R9): da ospite con il piano vuoto «▶ Studia ora» proponeva e avviava 50 minuti di solo «🔁 Richiamo finale»
(scrivere i concetti chiave di oggi senza aver studiato niente). Il motore aggiunge il richiamo a ogni sessione da 15 min in su;
il foglio contava tutte le voci, richiamo compreso, quindi «Inizia» partiva. Ora il foglio conta solo le voci di studio:
se sono zero non avvia niente e dice cosa fare, con gli stessi ingressi di «Inizia in 3 passi» («＋ Crea piano», «📚 Apri la Biblioteca»).
A) ospite, 360 px, rete chiusa: percorso vero tasto Oggi tenuto premuto › «Studia ora» → foglio senza richiamo, stato vuoto, «Inizia» non crea sessioni.
B) i due pulsanti portano dove dicono (scelta del piano; Biblioteca) e chiudono il foglio.
C) controllo: col programma del sito (proprietario locale) la sessione parte ancora, con studio e richiamo finale."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def apri(b, ruolo):
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.errori = []
    pg.on('pageerror', lambda e: pg.errori.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', ruolo)); pg.wait_for_selector('.tabbar')
    return pg

FOGLIO = '.foglio:has-text("Quanto tempo hai?")'   # titolo «▶ Studia ora»: il ▶ diventa un'icona

def apri_foglio(pg):
    # percorso dell'ospite: Oggi mostra «Inizia in 3 passi» (niente scheda «Adesso»); «Studia ora» è nel menu del tasto Oggi
    # (tocco prolungato = tasto destro, regola ⭐ dei tasti multifunzione)
    pg.evaluate("vai('oggi'); 0")
    pg.locator('.tabbar >> text=Oggi').click(button='right')
    voce = pg.get_by_role('menuitem', name='Studia ora'); voce.wait_for()
    pg.wait_for_function('() => performance.now() - lungoAppena > 520')   # lungo() ignora i clic nei 500 ms dopo l'apertura (il rilascio del dito non sceglie)
    voce.click()
    pg.wait_for_selector(FOGLIO)
    return pg.locator(FOGLIO)

with sync_playwright() as p:
    b = p.chromium.launch()

    # A) ospite col piano vuoto
    pg = apri(b, 'ospite')
    ok(pg.evaluate("[Dominio.ruolo(), Studio.pkPiani().length]") == ['ospite', 0], 'A: ospite senza piani (%s)' % pg.evaluate("[Dominio.ruolo(), Studio.pkPiani().length]"))
    f = apri_foglio(pg)
    t = f.inner_text()
    ok('Richiamo finale' not in t, 'A: il foglio non propone una sessione di solo «Richiamo finale»')
    ok('Non c\'è ancora niente da studiare' in t, 'A: il foglio dice che non c\'è niente da studiare')
    ok(f.get_by_role('button', name='Crea piano').is_visible() and f.get_by_role('button', name='Apri la Biblioteca').is_visible(),
       'A: stato vuoto con «＋ Crea piano» e «📚 Apri la Biblioteca»')
    ok(pg.evaluate('document.documentElement.scrollWidth <= innerWidth') and pg.evaluate(
        "(() => { const c = document.querySelector('.foglio-corpo'); return c.scrollWidth <= c.clientWidth; })()"),
       'A: niente scorrimento orizzontale a 360 px')
    pg.screenshot(path=os.environ.get('FOTO', 'u194-vuoto.png')) if '--foto' in sys.argv else None
    f.get_by_role('button', name='Inizia', exact=True).click()
    pg.wait_for_function("() => [...document.querySelectorAll('#avvisi .avviso')].some(a => a.textContent.includes('serve un piano'))", timeout=5000)   # l'avviso arriva dopo il clic; B3 (19/12): stesso testo del foglio
    ok(pg.evaluate("Stato.tutti('sessioneora').length") == 0 and not pg.evaluate("Timer.attivo()"), 'A: «Inizia» non crea sessioni né avvia il timer')
    ok(pg.locator(FOGLIO).count() == 1, 'A: il foglio resta aperto')
    ok('serve un piano, o un libro' in ' '.join(pg.locator('#avvisi .avviso').all_inner_texts()), 'A: «Inizia» spiega cosa fare (avviso, stesso testo del foglio)')

    # B) i pulsanti dello stato vuoto
    pg.locator(FOGLIO).get_by_role('button', name='Apri la Biblioteca').click()
    pg.wait_for_function("() => UI.scheda === 'biblioteca'", timeout=5000)
    ok(pg.locator(FOGLIO).count() == 0, 'B: «📚 Apri la Biblioteca» chiude il foglio e apre la Biblioteca')
    f = apri_foglio(pg)
    f.get_by_role('button', name='Crea piano').click()
    pg.wait_for_selector('dialog[open] .campo-materia-nuova', state='attached', timeout=5000)   # I4 (23/12): un modulo solo, senza la scelta «Ho una data d’esame»
    ok(pg.locator(FOGLIO).count() == 0, 'B: «＋ Crea piano» chiude il foglio e apre il modulo del piano (ingresso unico)')
    ok(not pg.errori, 'A-B: nessun errore di pagina (%s)' % pg.errori[:2])
    pg.context.close()

    # C) controllo: con un piano la sessione parte ancora
    pc = apri(b, 'owner')
    pc.wait_for_function("() => Studio.pkStep().length >= 3", timeout=20000)
    f = apri_foglio(pc)
    ok('Non c\'è ancora niente da studiare' not in f.inner_text(), 'C: con il programma niente stato vuoto')
    f.get_by_role('button', name='Inizia', exact=True).click()
    pc.wait_for_function("() => Stato.tutti('sessioneora').length === 1", timeout=5000)
    tipi = pc.evaluate("Stato.tutti('sessioneora')[0].voci.map(v => v.tipo)")
    ok(any(x not in ('pausa', 'richiamo') for x in tipi) and tipi[-1] == 'richiamo', 'C: sessione con studio e richiamo finale in coda (%s)' % tipi)
    ok(not pc.errori, 'C: nessun errore di pagina (%s)' % pc.errori[:2])
    pc.context.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
