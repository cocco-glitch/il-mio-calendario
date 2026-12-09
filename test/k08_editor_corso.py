"""K-08 (parte dell'editor del corso): «+ Materia» e Invio non crea più il record `materia` finché il corso non si salva
(prima: materie orfane se si annullava); due materie nuove con lo stesso inizio («Anatomia», «Anatomia patologica»)
hanno codici diversi (prima: stesso codice, collisione delle schede); la rinomina di una materia aggiorna anche il suo
record (prima: solo il corso). Rosso prima: 3 controlli."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MAT = "() => Stato.tutti('materia').filter(m => !m.deleted).map(m => [m.codice, m.nome]).sort()"
CORSI = "() => Studio.pkStep().filter(p => p.proprio).map(p => [p.titolo, p.materie.map(m => [m.m, m.nome])])"

def nuova(pg, nome):
    c = pg.locator('.foglio input[placeholder^="+ Materia"]'); c.fill(nome); c.press('Enter')

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof editorCorso === 'function'")
    pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo, .aiuto').forEach(x => x.remove()); 0")
    prima = pg.evaluate(MAT)

    # 1) Invio su due materie, poi Annulla → «Non salvare»: nessun record materia nuovo
    pg.evaluate("editorCorso()"); pg.wait_for_selector('.foglio input.titolo-grande')
    pg.locator('.foglio input.titolo-grande').fill('Corso K08')
    nuova(pg, 'Anatomia'); nuova(pg, 'Anatomia patologica')
    codici = pg.locator('.foglio .cat-riga input[type=text]').evaluate_all("l => l.length")
    pg.locator('.foglio-testa button', has_text='Annulla').click()
    pg.locator('dialog[open] button', has_text='Non salvare').click(); pg.wait_for_selector('.foglio', state='detached')
    ok(pg.evaluate(MAT) == prima, 'Annulla: nessuna materia orfana (%s)' % [x for x in pg.evaluate(MAT) if x not in prima])

    # 2) stesse due materie, Salva: codici diversi, record creati col nome giusto
    pg.evaluate("editorCorso()"); pg.wait_for_selector('.foglio input.titolo-grande')
    pg.locator('.foglio input.titolo-grande').fill('Corso K08')
    nuova(pg, 'Anatomia'); nuova(pg, 'Anatomia patologica')
    pg.locator('.foglio-testa button.forte').click(); pg.wait_for_selector('.foglio', state='detached')
    corso = [c for c in pg.evaluate(CORSI) if c[0] == 'Corso K08']
    mats = corso[0][1] if corso else []
    ok(len(mats) == 2 and mats[0][0] != mats[1][0], 'codici diversi per «Anatomia» e «Anatomia patologica» (%s)' % mats)
    nuove = [x for x in pg.evaluate(MAT) if x not in prima]
    ok(sorted(nuove) == sorted([list(m) for m in mats]), 'Salva: un record per materia, codice e nome giusti (%s)' % nuove)

    # 3) rinomina dal corso: anche il record della materia cambia nome
    pg.evaluate("editorCorso(Studio.pkStep().find(p => p.titolo === 'Corso K08'))"); pg.wait_for_selector('.foglio .cat-riga')
    campo = pg.locator('.foglio .cat-riga input[type=text]').first
    campo.fill('Anatomia umana'); campo.dispatch_event('change')
    pg.locator('.foglio-testa button.forte').click(); pg.wait_for_selector('.foglio', state='detached')
    cod = mats[0][0] if mats else '?'
    rec = pg.evaluate("c => (Stato.prendi('mat-' + c) || {}).nome", cod)
    ok(rec == 'Anatomia umana', 'rinomina: il record mat-%s si chiama «Anatomia umana» (%s)' % (cod, rec))
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('K-08: %d controlli falliti' % len(err) if err else 'TUTTO OK K-08')
raise SystemExit(1 if err else 0)
