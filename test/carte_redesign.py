"""Redesign della sessione flashcard (unslop, 15/12): a 360 px la carta e i voti non toccano i bordi e stanno
sullo stesso bordo della testata; a fine sessione la barra dei modi sparisce; gli intervalli dei voti non sono
testo piccolo (≥ 13 px); il riepilogo dei mazzi non cita altre app. Nessuna AI."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
DATI = re.search(r"DATI = '''(.*?)'''", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'carte_ripasso.py')).read(), re.S).group(1)
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

BORDI = """() => { const r = s => { const e = [...document.querySelectorAll(s)].filter(x => x.checkVisibility()).pop(); return e ? e.getBoundingClientRect() : null; };
  const c = r('.carta'), v = r('.carte-voti') || r('.carte-mostra'), chiudi = [...document.querySelectorAll('.visore-testa button')].filter(x => x.checkVisibility()).map(x => x.getBoundingClientRect()).sort((a, b) => a.left - b.left)[0];
  return { carta: c && [c.left, innerWidth - c.right], voti: v && [v.left, innerWidth - v.right], chiudi: chiudi && (chiudi.left + parseFloat(getComputedStyle([...document.querySelectorAll('.visore-testa button')].find(x => x.getBoundingClientRect().left === chiudi.left)).paddingLeft)) }; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for tema in ('light', 'dark'):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, service_workers='block', color_scheme=tema, locale='it-IT', timezone_id='Europe/Rome')
        pg = ctx.new_page(); ai = []
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.on('request', lambda r: ai.append(r.url) if any(h in r.url for h in ('groq.com', 'googleapis.com', 'requesty', 'cohere', 'anthropic')) else None)
        pg.clock.set_fixed_time('2026-11-12T09:00:00+01:00')
        pg.goto(BASE + 'index.html?ruolo=owner'); pg.wait_for_selector('.tabbar')
        pg.evaluate(DATI); pg.evaluate("UI.studioVista = 'carte'; vai('studio')"); pg.wait_for_selector('.mazzo-riga')
        riep = pg.locator('main').inner_text()
        ok('Anki' not in riep and 'al massimo 20 nuove al giorno' in riep, '[%s] riepilogo senza confronti con altre app, tetto delle nuove detto' % tema)
        pg.locator('.studia-ora').first.click(); pg.wait_for_selector('.carta')
        pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')")
        f = pg.evaluate(BORDI)
        ok(f['carta'][0] >= 12 and f['carta'][1] >= 12, '[%s] la carta non tocca i bordi (%s)' % (tema, f['carta']))
        ok(abs(f['voti'][0] - f['carta'][0]) <= 1 and abs(f['voti'][1] - f['carta'][1]) <= 1, '[%s] «Mostra risposta» sugli stessi bordi della carta (%s / %s)' % (tema, f['voti'], f['carta']))
        pg.click('.carte-mostra'); pg.wait_for_selector('.carte-voti')
        f = pg.evaluate(BORDI)
        ok(abs(f['voti'][0] - f['carta'][0]) <= 1 and abs(f['voti'][1] - f['carta'][1]) <= 1, '[%s] i 4 voti sugli stessi bordi della carta (%s)' % (tema, f['voti']))
        ok(f['chiudi'] is not None and abs(f['carta'][0] - f['chiudi']) <= 8, '[%s] carta allineata a «Chiudi» della testata (%.0f / %.0f)' % (tema, f['carta'][0], f['chiudi'] or -1))
        px = pg.evaluate("Math.min(...[...document.querySelectorAll('.voto small')].map(e => parseFloat(getComputedStyle(e).fontSize)))")
        ok(px >= 13, '[%s] intervalli dei voti ≥ 13 px (%s)' % (tema, px))
        for _ in range(10):
            if pg.locator('.carte-fine').count(): break
            if pg.locator('.carte-mostra').count(): pg.click('.carte-mostra')
            pg.click('.voto-3')
        pg.wait_for_selector('.carte-fine')
        ok(not pg.locator('.carte-modi').last.is_visible(), '[%s] a fine sessione la barra dei modi non c’è più' % tema)
        fb = pg.evaluate("(() => { const f = document.querySelector('.carte-fine .btn').getBoundingClientRect(); return [f.left, innerWidth - f.right]; })()")
        ok(abs(fb[0] - f['carta'][0]) <= 1, '[%s] «Fine» sugli stessi bordi della carta (%s)' % (tema, fb))
        ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), '[%s] nessun overflow a 360 px' % tema)
        ok(not ai, '[%s] nessuna richiesta AI' % tema)
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK carte_redesign' if not err else 'FALLITO: ' + '; '.join(err))
