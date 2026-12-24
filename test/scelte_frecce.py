"""23/12 (D, 3.3): scelte uniche da tastiera, una regola sola (`frecce`, 04-componenti.ts) per «Colore accento» e «Il tuo Wind».
- A con Tab si entra una volta sola nel gruppo, sulla scelta in uso;
- B le frecce (tutte e quattro, in giro), Inizio e Fine spostano il fuoco e non scelgono: scegliere un colore d'accento chiude il foglio;
- C Spazio sceglie, e il Tab torna sulla scelta nuova."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FUOCO = "() => { const a = document.activeElement; return a.getAttribute('role') === 'radio' ? a.getAttribute('aria-label') || a.textContent : null; }"
GRUPPO = """g => { const r = [...document.querySelectorAll('.foglio [role=radiogroup][aria-label="' + g + '"] [role=radio]')];
  return { nomi: r.map(b => b.getAttribute('aria-label') || b.textContent), tab: r.filter(b => b.tabIndex === 0).map(b => b.getAttribute('aria-label') || b.textContent),
    si: r.filter(b => b.getAttribute('aria-checked') === 'true').map(b => b.getAttribute('aria-label') || b.textContent) }; }"""

def giro(pg, gruppo):
    """A e B su un gruppo aperto; lascia il fuoco sulla seconda scelta dopo quella in uso."""
    g = pg.evaluate(GRUPPO, gruppo); n = g['nomi']; i = n.index(g['si'][0]) if g['si'] else 0
    ok(g['tab'] == [n[i]], 'A «%s»: un solo punto di Tab, sulla scelta in uso (%s)' % (gruppo, g['tab']))
    pg.locator('.foglio [role=radiogroup][aria-label="%s"] [role=radio]' % gruppo).nth(i).focus()
    visti = []
    for t in ('ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp', 'ArrowUp', 'End', 'ArrowRight', 'Home', 'ArrowLeft'): pg.keyboard.press(t); visti.append(pg.evaluate(FUOCO))
    k = len(n); attesi = [n[j % k] for j in (i + 1, i + 2, i + 1, i, i - 1, k - 1, 0, 0, k - 1)]
    ok(visti == attesi, 'B «%s»: frecce in giro, Inizio e Fine %s' % (gruppo, '' if visti == attesi else (visti, attesi)))
    ok(pg.evaluate(GRUPPO, gruppo)['si'] == g['si'], 'B «%s»: spostarsi non sceglie' % gruppo)
    pg.keyboard.press('Home'); [pg.keyboard.press('ArrowRight') for _ in range((i + 2) % k)]
    return n[(i + 2) % k]

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block').new_page(); pg.set_default_timeout(10000)
    pg.on('pageerror', lambda e: js.append(str(e))); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    def colori():
        pg.evaluate("() => { UI.altroSez = 'aspetto'; vai('altro'); }"); pg.get_by_role('button', name=re.compile('^Colore accento: ')).click(); pg.wait_for_selector('.foglio [role=radio]')
    colori(); nuovo = giro(pg, 'Colore accento'); pg.keyboard.press('Space'); pg.wait_for_selector('.foglio-sfondo', state='detached'); colori(); g = pg.evaluate(GRUPPO, 'Colore accento')
    ok(g['si'] == [nuovo] and g['tab'] == [nuovo], 'C «Colore accento»: Spazio sceglie «%s» (%s)' % (nuovo, g['si'])); pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio-sfondo', state='detached')
    pg.evaluate("() => caricaChunk('wind-aspetto.js', () => typeof WindAspetto !== 'undefined').then(() => WindAspetto.apri())"); pg.wait_for_selector('.foglio details.personalizza')
    for riga, gruppo in (('Stile', 'Stile'), ('Colori', 'Anello'), ('In testa', 'In testa')):
        pg.locator('details.personalizza', has=pg.locator('summary > span:first-child', has_text=riga)).locator('summary').click(); nuovo = giro(pg, gruppo); pg.keyboard.press('Space'); g = pg.evaluate(GRUPPO, gruppo)
        ok(g['si'] == [nuovo] and g['tab'] == [nuovo], 'C «%s»: Spazio sceglie «%s» (%s)' % (gruppo, nuovo, g['si']))
    pg.get_by_role('button', name='Torna allo standard').click(); g = pg.evaluate(GRUPPO, 'In testa')
    ok(g['tab'] == g['si'] and len(g['si']) == 1, 'C dopo «Torna allo standard» il Tab è sulla scelta in uso (%s)' % g['tab'])
    ok(not js, 'nessun errore JS: %s' % js[:2]); b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
