"""D5.8 (U4): nessun prompt/confirm nativo. chiedi() con un campo di testo: focus nel campo, Invio o pulsante restituiscono il testo,
Annulla null; senza campo resta il dialogo di scelta. Flashcard: «Nuovo mazzo» e «Rinomina» passano dal dialogo dell'app."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import FERMO, attesa, servi
root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
ok = []
def check(c, m): ok.append(c); print('  ok ' if c else 'FAIL', m)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT')
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    nativi = []; pg.on('dialog', lambda d: (nativi.append(d.type), d.dismiss()))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(800)
    # testo: Invio restituisce il valore, Annulla null, Esc null
    r = pg.evaluate("""async () => { const p = chiedi('Nome', [{ testo: 'Crea', valore: '' }], 'Es.', 'abc'); await new Promise(r => setTimeout(r, 50));
      const i = document.querySelector('dialog .dialogo input'); const foc = document.activeElement === i; i.value = 'Mazzo X'; i.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' })); return [await p, foc]; }""")
    check(r == ['Mazzo X', True], 'campo di testo: focus e Invio restituisce il testo %s' % r)
    r = pg.evaluate("""async () => { const p = chiedi('Nome', [{ testo: 'Crea', valore: '' }], '', 'x'); await new Promise(r => setTimeout(r, 50));
      [...document.querySelectorAll('dialog .dialogo button')].find(b => b.textContent === 'Crea').click(); return await p; }""")
    check(r == 'x', 'pulsante restituisce il testo %r' % r)
    r = pg.evaluate("""async () => { const p = chiedi('Nome', [{ testo: 'Crea', valore: '' }], '', 'x'); await new Promise(r => setTimeout(r, 50));
      [...document.querySelectorAll('dialog .dialogo button')].find(b => b.textContent === 'Annulla').click(); return await p; }""")
    check(r is None, 'Annulla restituisce null')
    r = pg.evaluate("""async () => { const p = chiedi('Sì?', [{ testo: 'Sì', valore: 's' }]); await new Promise(r => setTimeout(r, 50));
      const n = document.querySelectorAll('dialog .dialogo input').length; document.querySelector('dialog .dialogo button').click(); return [await p, n]; }""")
    check(r == ['s', 0], 'senza campo resta un dialogo di scelta %s' % r)
    # 23/12 (CI 51375532622): un avviso compare sotto il dito fra giù e su. Il clic va allo sfondo, ma il foglio non si chiude
    for nome, apre, via in (('foglio', "foglio({ titolo: 'Prova', corpo: h('button.btn', { type: 'button', id: 'sonda' }, 'Tocca') })", '.foglio-sfondo'), ('dialogo', "void chiedi('Sonda', [{ testo: 'Tocca', valore: 's' }])", '.dialogo-sfondo')):
        pg.evaluate('() => { ' + apre + '; }'); d = pg.locator('dialog' + via + '[open]'); d.wait_for(); pg.wait_for_function(FERMO)
        d.locator('button', has_text='Tocca').click(trial=True)   # 24/12: una conferma non sente il dito nei primi 400 ms; qui si aspetta che il pulsante sia attivo
        q = d.locator('button', has_text='Tocca').bounding_box(); x, y = q['x'] + q['width'] / 2, q['y'] + q['height'] / 2
        pg.mouse.move(x, y); pg.mouse.down()
        pg.evaluate("([s, x, y]) => { const d = document.querySelector('dialog' + s + '[open]'); window.__clic = null; d.addEventListener('click', e => { window.__clic = e.target === d; }, true); d.append(h('div', { id: 'sopra', style: { position: 'fixed', left: x - 30 + 'px', top: y - 30 + 'px', width: '60px', height: '60px', zIndex: '9999' } })); }", [via, x, y])
        pg.mouse.up(); pg.wait_for_function('() => window.__clic !== null')
        check(pg.evaluate('window.__clic') is True and d.count() == 1, nome + ': un avviso sotto il dito a metà tocco non lo chiude')
        pg.evaluate("() => document.getElementById('sopra')?.remove()"); pg.mouse.click(180, 4)
        check(attesa(d.wait_for, state='detached', timeout=3000) and d.count() == 0, nome + ': un tocco sullo sfondo lo chiude ancora')
    # 23/12 (D): premuto fuori e rilasciato dentro, o testo selezionato e rilasciato fuori, non chiudono. Il pannello del quiz: chiudi_uguale.py
    for nome, apre, via in (('foglio', "foglio({ titolo: 'Prova', corpo: h('p', null, 'Testo da selezionare') })", '.foglio-sfondo'), ('dialogo', "void chiedi('Testo da selezionare', [{ testo: 'Tocca', valore: 's' }])", '.dialogo-sfondo')):
        for verso in ('da fuori a dentro', 'da dentro a fuori'):
            pg.evaluate('() => { ' + apre + '; }'); d = pg.locator('dialog' + via + '[open]'); d.wait_for(); pg.wait_for_function(FERMO)
            d.locator('button').last.click(trial=True)   # come sopra: il dito conta da quando la finestra è attiva
            q = d.get_by_text('Testo da selezionare').bounding_box(); dentro, fuori = (q['x'] + 20, q['y'] + q['height'] / 2), (180, 4); da, a = (fuori, dentro) if verso == 'da fuori a dentro' else (dentro, fuori)
            pg.evaluate("s => { window.__clic = null; document.querySelector('dialog' + s + '[open]').addEventListener('click', e => { window.__clic = e.target.tagName; }, true); }", via)
            pg.mouse.move(*da); pg.mouse.down(); pg.mouse.move(*a, steps=4); pg.mouse.up(); pg.wait_for_function('() => window.__clic')
            check(pg.evaluate('window.__clic') == 'DIALOG' and d.count() == 1, '%s, tocco %s: resta aperto' % (nome, verso)); pg.mouse.click(180, 4); d.wait_for(state='detached')
    # Flashcard: nuovo mazzo dal pulsante
    pg.evaluate("UI.studioVista = 'carte'; vai('studio')"); pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    btn = pg.locator('button', has_text='Nuovo mazzo').first
    if btn.count():
        btn.click(); pg.wait_for_selector('dialog .dialogo input')
        pg.fill('dialog .dialogo input', 'Sonda mazzo'); pg.locator('dialog .dialogo button', has_text='Crea').click(); pg.wait_for_timeout(600)
        check(pg.evaluate("Carte.mazzi().some(m => m.nome === 'Sonda mazzo')"), 'Flashcard: «Nuovo mazzo» crea il mazzo dal dialogo')
        pg.evaluate("document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate("opzioniMazzo(Carte.mazzi().find(m => m.nome === 'Sonda mazzo'))"); pg.wait_for_timeout(300)
        pg.locator('dialog .dialogo button', has_text='Rinomina').click(); pg.wait_for_selector('dialog .dialogo input')
        check(pg.input_value('dialog .dialogo input') == 'Sonda mazzo', 'Rinomina: il campo parte dal nome attuale')
        pg.fill('dialog .dialogo input', 'Sonda due'); pg.wait_for_timeout(500); pg.keyboard.press('Enter'); pg.wait_for_timeout(400)
        check(pg.evaluate("Carte.mazzi().some(m => m.nome === 'Sonda due')"), 'Rinomina salva il nuovo nome')
    else: check(False, 'pulsante «Nuovo mazzo» presente')
    check(not nativi, 'nessun dialogo nativo %s' % nativi)
    check(not errs, 'nessun errore %s' % errs)
    ctx.close(); b.close()
srv.shutdown()
print('TUTTO OK' if all(ok) else 'FALLITO')
