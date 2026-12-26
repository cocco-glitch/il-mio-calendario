"""Biblioteca da tastiera (26/12/2026, voce 5.4): scelta una vista, o messo e tolto il filtro «Dove sono i file», il fuoco resta sul comando appena usato. Prima andava perso
e con Tab si ripartiva dall'inizio della pagina. 360 e 1024 px, dati inventati. Uso: python3 test/bib_fuoco.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
DATI = """async () => { for (const [i, nome, id] of [[1, 'Fisiologia', 'drv1'], [2, 'Microeconomics', 'locale-abc'], [3, 'Statistica', 'drv3']]) await Stato.salva({ id: 'lib-' + i, type: 'libro', updatedAt: 0, nome, materia: nome, fonte: 'auto', mappa: null, indice: [], pdf: [{ nome: nome + '.pdf', id, pagine: 10, versione: 'a' }] }); vai('biblioteca'); }"""
FUOCO = "() => document.activeElement === document.body ? 'perso' : document.activeElement.textContent"
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (360, 1024):
        c = b.new_context(viewport={'width': w, 'height': 780}, service_workers='block', locale='it-IT', reduced_motion='reduce'); chiudi_rete(c, forza=True)
        pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(DATI); pg.locator('.bv-viste').wait_for()
        def scegli(sel, voce): pg.locator(sel).focus(); pg.keyboard.press('Enter'); m = pg.locator('[role^=menuitem]').filter(has_text=voce).first; m.wait_for(); m.focus(); pg.keyboard.press('Enter')
        for v in ('Tutti i libri', 'Recenti', 'Preferiti', 'Nel cestino', 'Biblioteca', 'Tutti i libri'):
            scegli('.bv-viste', v); pg.locator('.bv-viste', has_text=v).wait_for(); attesa(lambda: pg.wait_for_function('() => document.activeElement !== document.body', timeout=3000)); r = pg.evaluate(FUOCO); ok(r.startswith(v), '%d px, vista «%s»: il fuoco resta sul titolo' % (w, v), r)
        scegli('.bc-filtro', 'Su Drive'); pg.locator('.bc-filtro', has_text='✕').wait_for(); r = pg.evaluate(FUOCO); ok(r == 'Su Drive ✕' and pg.locator('.bib-apri').count() == 2, '%d px, filtro messo: il fuoco è sulla ✕ per toglierlo' % w, r)
        pg.keyboard.press('Enter'); pg.locator('.bc-filtro', has_text='Dove').wait_for(); r = pg.evaluate(FUOCO); ok(r.startswith('Dove sono i file') and pg.locator('.bib-apri').count() == 3, '%d px, filtro tolto: il fuoco torna al menu' % w, r); c.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(bool(err))
