"""U-166 (09/12): «Correggi una pagina» nella scheda Indice accettava un numero romano per un argomento in mezzo a pagine in
cifre (e viceversa), e una pagina non valida chiudeva il dialogo senza dire nulla. Ora: tra due vicini dello stesso tipo
il tipo opposto è rifiutato con un avviso e l'indice non cambia; ai bordi di una sequenza (prefazione in romani, poi cifre)
si accetta tutto; una pagina non valida dice come scriverla. Una correzione normale si salva (invariato)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

IND = [{'capitolo': 'Prefazione', 'pagina': 'xi'}, {'capitolo': '1 Le cellule', 'pagina': 1}, {'capitolo': '2 Il DNA', 'pagina': 10}, {'capitolo': '3 Le proteine', 'pagina': 20}]
VOCI = "() => (Stato.prendi('lb-u166').indice || []).map(v => v.capitolo + ' → ' + v.pagina)"

def correggi(pg, arg, t):
    pg.evaluate("() => { window.__avvisi = []; }")
    pg.locator('.bib-indice-menu').click(); pg.locator('.tendina-menu button', has_text='Correggi una pagina').first.click()
    pg.locator('.bib-arg', has_text=arg).click(); pg.wait_for_selector('dialog input')
    prima = pg.evaluate(VOCI)
    pg.locator('dialog input').fill(t); pg.locator('dialog button', has_text='Salva').click()
    pg.wait_for_function("(p) => window.__avvisi.length > 1 || JSON.stringify((Stato.prendi('lb-u166').indice || []).map(v => v.capitolo + ' → ' + v.pagina)) !== JSON.stringify(p)", arg=prima)
    return ' '.join(pg.evaluate("() => window.__avvisi"))

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800})
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { const a = window.avviso; window.avviso = (t, ...r) => { (window.__avvisi = window.__avvisi || []).push(String(t)); return a(t, ...r); }; }")
    pg.evaluate("""(ind) => Stato.salva({ id: 'lb-u166', type: 'libro', updatedAt: 0, nome: 'Biologia U166', materia: 'Biologia', fonte: 'auto', mappa: null,
      indice: ind, pdf: [{ nome: 'bio.pdf', id: 'locale-u166', versione: 'v1', pagine: 40 }] }, true)""", IND)
    pg.evaluate("() => vai('biblioteca')"); ai_libri(pg, 'Biologia U166'); pg.locator('.bib-apri', has_text='Biologia U166').click(); pg.wait_for_selector('.bib-dettaglio')
    pg.locator('.bib-dettaglio .segmenti button', has_text='Indice').click(); pg.wait_for_selector('.bib-indice-menu')
    prima = pg.evaluate(VOCI)
    a = correggi(pg, '2 Il DNA', 'xii')
    ok(pg.evaluate(VOCI) == prima and 'vicini hanno pagine in cifre' in a, 'romano tra due pagine in cifre: rifiutato con avviso (%s)' % a)
    a = correggi(pg, '2 Il DNA', '3x')
    ok(pg.evaluate(VOCI) == prima and 'Scrivi la pagina in cifre' in a, 'pagina non valida: lo dice e niente cambia (%s)' % a)
    correggi(pg, 'Prefazione', 'xiii')
    ok(pg.evaluate(VOCI)[0] == 'Prefazione → xiii', 'bordo della sequenza: il romano della prefazione si accetta')
    correggi(pg, '2 Il DNA', '12')
    ok(pg.evaluate(VOCI)[2] == '2 Il DNA → 12', 'correzione in cifre salvata (invariato)')
    b.close()

print('U-166: %d controlli falliti' % len(err) if err else 'TUTTO OK U-166')
raise SystemExit(1 if err else 0)
