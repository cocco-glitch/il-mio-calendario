"""P2 «Biblioteca a cartelle» (23/12/2026): la schermata usata come la usa lo studente, a 360 (anche testo 1,25), 390, 402, 412, 430 e 1024×768.
A riquadri con il conto, tutto dentro lo schermo, tocchi ≥ 44 px; B cartella nuova e sottocartella, percorso per risalire; C «Sposta in…»: l'albero, dove non si può è spento; D rinomina ed
elimina (con conferma, il contenuto sale) con «Annulla»; E la ricerca guarda ovunque e dice il posto; F filtro; G scheda del libro; H cartella vuota; I Wind sa la novità. Dati inventati."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, ai_libri
QUI = os.path.dirname(os.path.abspath(__file__)); srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
DATI = """async z => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); imp().scala = z; applicaTema(); const l = (id, nome, m, x) => Stato.salva({ id, type: 'libro', updatedAt: 0, nome, materia: m, pdf: [{ id: 'drv-' + id, nome: nome + '.pdf', pagine: 90 }], fonte: 'auto', mappa: null, ...x });
  await l('l1', 'Cell biology', 'Biologia'); await l('l2', 'Biologia vegetale', 'Biologia'); await l('l3', 'Storia romana', 'Storia', { pdf: [{ id: 'locale-abc', nome: 's.pdf', versione: 'abc', pagine: 5 }] }); vai('biblioteca'); }"""
TITOLI, LARGO = "() => [...document.querySelectorAll('.bc-cart')].map(x => [x.querySelector('.bib-tit').textContent, x.querySelector('.bib-sotto').textContent])", "() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('.pagina.bib *, .foglio *')].every(x => x.getBoundingClientRect().right <= innerWidth + 1)"
TOCCHI = "() => [...document.querySelectorAll('.bc-cart, .bc-perc button, .bc-nuova, .bib-apri, .foglio .bc-riga')].filter(x => x.offsetParent && x.getBoundingClientRect().height < 43.5).map(x => x.textContent)"
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, z in ((360, 780, 1), (360, 780, 1.25), (390, 844, 1), (402, 874, 1), (412, 915, 1), (430, 932, 1), (1024, 768, 1)):
        n = '%d×%d%s: ' % (w, h, '' if z == 1 else ' testo 1,25'); c = b.new_context(viewport={'width': w, 'height': h}, locale='it-IT', service_workers='block'); c.route('https://**/*', lambda r: r.abort()); pg = c.new_page(); pe = []; pg.on('pageerror', lambda e: pe.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate(DATI, z); pg.locator('.bc-cart').first.wait_for(); msg = lambda t: pg.locator('.bib-msg', has_text=t).wait_for(timeout=5000)
        r = pg.evaluate(TITOLI); ok(r == [['Biologia', '2 libri'], ['Storia', '1 libro']] and pg.evaluate(LARGO) and not pg.evaluate(TOCCHI), n + 'A riquadri con il conto, niente fuori, tocchi larghi (%s, %s)' % (r, pg.evaluate(TOCCHI)))
        if w > 360: ok(not pe, n + 'nessun errore'); c.close(); continue
        def nuova(nome): pg.get_by_role('button', name='＋ Cartella').click(); pg.locator('.dialogo input').fill(nome); pg.get_by_role('button', name='Crea', exact=True).click()
        nuova('Esami passati di anatomia e fisiologia umana'); msg('creata'); pg.locator('.bc-cart', has_text='Biologia').click(); pg.locator('.bc-perc').wait_for(); nuova('Lezioni'); msg('creata'); pg.locator('.bc-cart', has_text='Lezioni').click(); pg.locator('.bib-centro', has_text='Qui non c’è ancora niente').wait_for()
        ok(pg.locator('.bc-perc button').all_inner_texts() == ['Biblioteca', 'Biologia'] and pg.evaluate(LARGO), n + 'B sottocartella, percorso (%s); H vuota: dice che cosa fare' % pg.locator('.bc-perc button').all_inner_texts())
        nuova('lezioni di oggi'); msg('creata'); pg.locator('.bc-perc button', has_text='Biologia').click(); pg.wait_for_function("() => document.querySelectorAll('.bib-riga').length === 2"); nuova('LEZIONI'); msg('c’è già'); ok(len(pg.evaluate(TITOLI)) == 1, n + 'B stesso nome nello stesso posto: non se ne crea un’altra')
        # C
        pg.locator('.bib-apri', has_text='Cell').click(button='right'); pg.locator('.lungo-menu').wait_for(); v = pg.locator('.lungo-t').all_inner_texts(); pg.wait_for_function('() => performance.now() - lungoAppena > 500'); pg.get_by_role('menuitem', name='Sposta in…').click(); pg.locator('.foglio .bc-riga').first.wait_for()
        l = [[x.split('\n')[0], y] for x, y in zip(pg.locator('.foglio .bc-riga').all_inner_texts(), pg.evaluate("() => [...document.querySelectorAll('.foglio .bc-riga')].map(x => x.disabled)"))]
        ok(len(v) <= 6 and l == [['Biblioteca', False], ['Biologia', True], ['Lezioni', False], ['lezioni di oggi', False], ['Esami passati di anatomia e fisiologia umana', False], ['Storia', False]] and pg.evaluate(LARGO) and not pg.evaluate(TOCCHI), n + 'C «Sposta in…»: l’albero, spento dov’è già (%s)' % l)
        pg.locator('.foglio .bc-riga', has_text='lezioni di oggi').click(); msg('«Cell biology» è in «lezioni di oggi»'); pg.locator('.bc-perc button', has_text='Biblioteca').click(); pg.locator('.bc-cart', has_text='Biologia').click(button='right'); pg.locator('.lungo-menu').wait_for(); pg.wait_for_function('() => performance.now() - lungoAppena > 500'); pg.get_by_role('menuitem', name='Sposta in…').click(); pg.locator('.foglio .bc-riga').first.wait_for()
        ok(pg.evaluate("() => [...document.querySelectorAll('.foglio .bc-riga')].filter(x => x.disabled).map(x => x.querySelector('.voce-titolo').textContent)") == ['Biblioteca', 'Biologia', 'Lezioni', 'lezioni di oggi'], n + 'C una cartella: spente lei e le sue sottocartelle'); pg.keyboard.press('Escape'); pg.locator('.foglio').wait_for(state='detached')
        # D
        ai_libri(pg, 'Cell biology'); m = lambda t: (pg.get_by_role('button', name=': altro').click(), pg.get_by_role('menuitem', name=t).click()); m('Rinomina'); pg.locator('.dialogo input').fill('Oggi'); pg.get_by_role('button', name='Salva', exact=True).click(); msg('Ora si chiama «Oggi»'); ok('Oggi' in pg.locator('.bv-viste').inner_text(), n + 'D rinominata da «⋯»')
        m('Elimina la cartella…'); t = pg.locator('.dialogo').inner_text(); pg.get_by_role('button', name='Elimina la cartella', exact=True).click(); msg('Il contenuto è in «Lezioni»'); ok('I libri non si eliminano: 1 libro in «Lezioni»' in t and pg.locator('.bib-riga', has_text='Cell biology').count() == 1, n + 'D eliminata: si chiede, e il libro è nella cartella sopra (%s)' % t.replace('\n', ' ')[:110])
        pg.get_by_role('button', name='Annulla').first.click(); msg('Cartella rimessa'); ok(pg.evaluate(TITOLI) == [['Oggi', '1 libro']], n + 'D «Annulla» la rimette col suo contenuto')
        # E, F
        cerca = pg.locator('.bib-cerca'); cerca.fill('biolog'); pg.wait_for_function("() => document.querySelectorAll('.bib-riga').length === 2"); r = [pg.evaluate(TITOLI), sorted(x.split(' · ')[0] for x in pg.locator('.bib-riga .bib-sotto').all_inner_texts())]; ok(r[0] == [['Biologia', '1 cartella, 1 libro']] and r[1] == ['in Biologia', 'in Oggi'], n + 'E cerca in tutte le cartelle e dice dov’è (%s)' % r)
        cerca.fill('oggi'); pg.wait_for_function("() => document.querySelectorAll('.bc-cart').length === 1"); ok(pg.evaluate(TITOLI) == [['Oggi', 'in Lezioni']], n + 'E trova anche le cartelle'); cerca.fill('')
        pg.locator('.bv-viste').click(); pg.get_by_role('menuitem', name='Su Drive').click(); pg.wait_for_function("() => document.querySelectorAll('.bib-riga').length === 2 && !document.querySelector('.bc-cart')"); ok(pg.locator('.bib-centro').inner_text().count('Su Drive ·') >= 1, n + 'F filtro «Su Drive»: i libri di tutte le cartelle')
        pg.locator('.bv-viste').click(); pg.get_by_role('menuitem', name='Ovunque').click(); pg.locator('.bv-viste').click(); pg.get_by_role('menuitem', name='Biblioteca').click()
        # G, I
        ai_libri(pg, 'Cell biology'); pg.locator('.bib-apri', has_text='Cell').click(); s = pg.locator('.bib-scheda', has_text='Cartella').first.inner_text(); ok('Biologia › Lezioni › Oggi' in s and 'Sposta in…' in s, n + 'G la scheda del libro dice il percorso e lo sposta (%s)' % s.replace('\n', ' '))
        g = pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return [Aiuti.guida(), Aiuti.novita()]; }"); ok('trascinalo' in g[0] and 'cartelle e sottocartelle' in g[1], n + 'I Wind sa spiegarlo'); ok(not pe, n + 'nessun errore di pagina %s' % pe[:2]); c.close()
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err))); raise SystemExit(1 if err else 0)
