"""Scout D (19/12), ruolo C: i cursori del volume in Altro › Aspetto › «Suoni e voce» erano del blu di sistema
(accent-color: auto) invece del colore dell'app; lo stesso il cursore «Larghezza» del pannello Libro nel quiz.
Misura prima: 4 cursori su 4 con accent-color auto, in tema chiaro e scuro. Ora una regola sola in style.css
(input[type=range] prende --accento) vale per tutti i cursori, presenti e futuri."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
FOTO = os.environ.get('IMC_FOTO')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# colore calcolato di --accento (lo stesso formato di accentColor: rgb(...))
COLORI = """(sel) => { const p = document.createElement('i'); p.style.color = 'var(--accento)'; document.body.appendChild(p);
  const acc = getComputedStyle(p).color; p.remove();
  return { acc, cursori: [...document.querySelectorAll(sel)].map(e => [e.getAttribute('aria-label') || e.className, getComputedStyle(e).accentColor]) }; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for schema in ('light', 'dark'):
        pg = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2 if FOTO else 1, color_scheme=schema).new_page()
        pg.on('pageerror', lambda e: err.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('.tabbar')
        # 1. percorso reale: Altro › Aspetto › «Suoni e voce»
        pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove()); UI.altroSez = 'aspetto'; vai('altro')")
        pg.get_by_role('button', name=re.compile('^Suoni e voce: ')).click()
        pg.wait_for_selector('.foglio input[type=range]')
        r = pg.evaluate(COLORI, '.foglio input[type=range]')
        ok(len(r['cursori']) == 4 and all(c == r['acc'] for _, c in r['cursori']), '%s: i 4 cursori del volume hanno il colore dell\'app %s · %s' % (schema, r['acc'], r['cursori']))
        if FOTO: pg.locator('.foglio').last.screenshot(path=os.path.join(FOTO, 'cursori_%s.png' % schema))
        # 2. il cursore «Larghezza» del pannello Libro (07-quizsessione.ts): stesso contenitore, senza aprire un PDF
        r = pg.evaluate("""(c) => { const l = document.createElement('label'); l.className = 'qz-libro-larghezza';
          const i = document.createElement('input'); i.type = 'range'; i.setAttribute('aria-label', 'Larghezza del pannello Libro');
          l.appendChild(i); document.body.appendChild(l); const r = (new Function('return ' + c))()('.qz-libro-larghezza input'); l.remove(); return r; }""", COLORI)
        ok(len(r['cursori']) == 1 and r['cursori'][0][1] == r['acc'], '%s: il cursore «Larghezza» del pannello Libro ha il colore dell\'app · %s' % (schema, r['cursori']))
        pg.close()
    b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); raise SystemExit(1)
print('TUTTO OK')
