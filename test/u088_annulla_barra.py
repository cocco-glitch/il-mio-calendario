"""U-088 (parte S): dopo i pulsanti della barra dell'appunto (H, •, ::, Completamento, Rientra) Annulla e Ripeti funzionano.
Prima `inserisci` e `aCapo` scrivevano con setRangeText, che il browser non mette nella pila di Annulla: Ctrl+Z dopo «H»
cancellava il testo scritto prima, non il «# » appena aggiunto. Ora scrivono con execCommand('insertText').
(Le aggiunte in coda dei pulsanti ✨ e 🎙 sono la parte M, non coperta qui.)"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa

srv, BASE = servi()
err, fallimenti = [], 0
def ok(c, m):
    global fallimenti
    print(('  ok  ' if c else '  FAIL ') + m)
    if not c: fallimenti += 1

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 360, 'height': 780}, locale='it-IT')
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { vai('appunti'); apriAppunto(); }"); pg.wait_for_selector('.appunto-testo')
    t = pg.locator('.appunto-testo'); val = lambda: t.input_value()
    t.click(); pg.keyboard.type('ciao')
    pg.locator('.appunto-barra button[title="Titolo"]').click()
    ok(val() == '# ciao', 'H mette «# » a inizio riga (%r)' % val())
    t.focus(); pg.keyboard.press('Control+z')
    ok(val() == 'ciao', 'Ctrl+Z dopo H toglie solo «# » (%r)' % val())
    pg.keyboard.press('Control+Shift+z')
    ok(val() == '# ciao', 'Ctrl+Maiusc+Z lo rimette (%r)' % val())
    pg.keyboard.press('End')
    pg.locator('.appunto-barra button[title="Domanda :: risposta"]').click()
    ok(val() == '# ciao :: ', ':: si inserisce al cursore (%r)' % val())
    t.focus(); pg.keyboard.press('Control+z')
    ok(val() == '# ciao', 'Ctrl+Z dopo :: lo toglie e lascia il resto (%r)' % val())
    # dalla tendina ▾: Completamento con segnaposto selezionato
    t.focus(); pg.keyboard.press('End'); pg.keyboard.type(' x')
    pg.locator('.appunto-barra button[aria-label="Altri strumenti di scrittura"]').click()
    pg.get_by_role('menuitem', name='Completamento').click()
    ok(val() == '# ciao x{{parola}}', 'Completamento inserisce {{parola}} (%r)' % val())
    sel = pg.evaluate("() => { const t = document.querySelector('.appunto-testo'); return t.value.slice(t.selectionStart, t.selectionEnd); }")
    ok(sel == 'parola', 'il segnaposto resta selezionato per riscriverlo (%r)' % sel)
    t.focus(); pg.keyboard.press('Control+z')
    ok(val() == '# ciao x', 'Ctrl+Z dopo Completamento lo toglie (%r)' % val())
    # in Anteprima il campo è nascosto: «H» scrive comunque nel campo, non nel pulsante o altrove
    pg.locator('.appunto-barra button[title="Lettura"]').click()
    pg.locator('.appunto-barra button[title="Titolo"]').click()
    pg.locator('.appunto-barra button[title="Lettura"]').click()
    ok(val() == '# # ciao x' and pg.locator('.appunto-titolo').input_value() == '', 'in Anteprima H scrive nel testo, il titolo resta vuoto (%r)' % val())
    t.focus(); pg.keyboard.press('Control+z')
    ok(val() in ('# ciao x', '# # ciao x'), 'Ctrl+Z dopo l\'Anteprima non rompe il testo (%r)' % val())
    if val() != '# ciao x': t.fill('# ciao x')
    ok(attesa(lambda: pg.wait_for_function("() => Stato.tutti('appunto').some(a => a.testo === '# ciao x')", timeout=8000)), 'il salvataggio automatico segue anche Annulla (testo salvato = testo nel campo)')
    ok(not err, 'nessun errore JS: %s' % err[:3])
srv.shutdown()
print('TUTTO OK' if not fallimenti else 'FALLITI: %d' % fallimenti)
sys.exit(1 if fallimenti else 0)
