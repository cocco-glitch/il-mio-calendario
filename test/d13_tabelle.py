"""D13 (K-07, scelte dell'utente 09/12): le Tabelle non sono più un archivio parallelo.
(a) le righe con una data compaiono in tutte le viste del calendario (Agenda, Giorno, Settimana, e il giorno scelto nel Mese);
(b) niente modello «Studio» con materie fisse (Chimica, Biologia, Fisica) tra i modelli di una tabella nuova;
(c) la colonna Materia usa le materie dell'app: tipo di colonna «Materia», cella con lo stesso selettore delle altre schermate
    (`campoMateria`), valore = codice della materia; una vecchia colonna «Materia» a scelte fisse si converte da sola."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SEMI = """() => {
  Stato.salva({ id: 'mat-ANAT', type: 'materia', updatedAt: 0, codice: 'ANAT', nome: 'Anatomia', colore: '#e9a23b' }, true);
  const k = ymd(new Date());
  Stato.salva({ id: 'tab-d13', type: 'tabella', updatedAt: 0, nome: 'Ripassi', righe: [
      { id: 'r1', c: { t: 'Ripasso del cuore', d: k, m: 'Anatomia' } }, { id: 'r2', c: { t: 'Senza data', m: 'Botanica' } }],
    colonne: [{ id: 't', nome: 'Titolo', tipo: 'testo' }, { id: 'd', nome: 'Data', tipo: 'data' },
      { id: 'm', nome: 'Materia', tipo: 'selezione', opzioni: ['Chimica', 'Biologia', 'Fisica', 'Anatomia', 'Botanica'] }] }, true);
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate(SEMI)
    # (a) la riga datata in tutte le viste del calendario
    for vista, sel in [('agenda', '.agenda-voci'), ('settimana', '.gr-fascia'), ('giorno', '.gr-fascia'), ('mese', 'main')]:
        pg.evaluate("v => { UI.data = new Date(); vai('cal', v); }", vista)
        pg.wait_for_function("v => UI.vista === v", arg=vista)
        ok(pg.locator(sel, has_text='Ripasso del cuore').count() >= 1, '(a) %s: la riga della tabella con la data di oggi si vede' % vista)
    pg.evaluate("vai('cal', 'agenda')"); pg.wait_for_function("() => UI.vista === 'agenda'")
    pg.locator('.agenda-voci button', has_text='Ripasso del cuore').first.click()
    pg.wait_for_function("() => UI.scheda === 'studio' && UI.studioVista === 'tabelle'")
    ok(True, '(a) un tocco sulla riga apre la sua tabella')
    # (c) la vecchia colonna «Materia» a scelte fisse diventa colonna Materia dell'app
    pg.evaluate("UI.tabella = 'tab-d13'; vaiStudio('tabelle')")
    pg.wait_for_function("() => Stato.prendi('tab-d13').colonne.find(c => c.id === 'm').tipo === 'materia'")
    t = pg.evaluate("Stato.prendi('tab-d13')")
    ok(t['righe'][0]['c']['m'] == 'ANAT', '(c) «Anatomia» → codice della materia dell\'app (%s)' % t['righe'][0]['c']['m'])
    ok(t['righe'][1]['c']['m'] == 'Botanica', '(c) un nome che non è una materia resta com\'era, niente materie create di nascosto (%s)' % t['righe'][1]['c']['m'])
    ok(not pg.evaluate("Stato.tutti('materia').some(m => m.nome === 'Botanica')"), '(c) nessuna materia «Botanica» creata')
    sel = pg.locator('.campo-materia select').first
    ok(sel.count() == 1 and 'Anatomia' in sel.locator('option:checked').inner_text(), '(c) la cella usa il selettore delle materie (campoMateria) con «Anatomia» scelta')
    ok('＋ Nuova materia…' in sel.inner_text(), '(c) dal selettore si può creare una materia, come nelle altre schermate')
    # (b) niente modello «Studio» con materie fisse; il tipo di colonna «Materia» c'è
    pg.evaluate("UI.tabella = ''; vaiStudio('tabelle')"); pg.locator('button', has_text='+ Nuova tabella').click()
    pg.wait_for_selector('.foglio select')
    modelli = pg.locator('.foglio select').first.locator('option').all_inner_texts()
    ok(not any('Studio' in m or 'Chimica' in m for m in modelli), '(b) modelli senza «Studio» a materie fisse (%s)' % modelli)
    pg.keyboard.press('Escape')
    ok(pg.evaluate("TIPI_COL.some(([k]) => k === 'materia')"), '(c) tra i tipi di colonna c\'è «Materia»')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
