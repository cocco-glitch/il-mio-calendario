"""Redesign di Studia ora (unslop, 15/12): nella scelta e nella sessione i gruppi a scomparsa usano la freccia
dell'app (niente triangolo nativo) e «Durata in minuti» ha aria tra etichetta e campo. 360 px, nessuna AI."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
FRECCE = """() => [...document.querySelectorAll('.foglio summary')].filter(s => s.checkVisibility()).map(s => ({ t: s.textContent.trim().slice(0, 30),
  nativo: getComputedStyle(s).display === 'list-item', freccia: getComputedStyle(s, '::after').content !== 'none' && getComputedStyle(s, '::after').borderRightWidth !== '0px' }))"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); ai = []
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.on('request', lambda r: ai.append(r.url) if any(h in r.url for h in ('groq.com', 'googleapis.com', 'requesty', 'cohere', 'anthropic')) else None)
    pg.clock.set_fixed_time('2026-11-12T15:00:00+01:00')
    pg.goto(BASE + 'index.html?ruolo=owner'); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!Studio.pkPiano() && Studio.pkStep().length >= 3)")
    pg.wait_for_selector('.card.adesso'); pg.click('.card.adesso >> text=Altra durata'); pg.wait_for_selector('.foglio >> text=Quanto tempo hai?')
    f = pg.evaluate(FRECCE)
    ok(f and all(not x['nativo'] and x['freccia'] for x in f), 'scelta: tutti i gruppi con la freccia dell’app (%s)' % f)
    g = pg.evaluate("""(() => { const l = [...document.querySelectorAll('.foglio label')].find(x => x.textContent.trim().startsWith('Durata in minuti')); const i = l.querySelector('input');
      const r = document.createRange(); r.selectNodeContents(l.firstChild); return i.getBoundingClientRect().left - r.getBoundingClientRect().right; })()""")
    ok(g >= 8, '«Durata in minuti» staccata dal campo (%.0f px)' % g)
    pg.click('.foglio >> text=25 min'); pg.click('.foglio button:has-text("Inizia")'); pg.wait_for_selector('.foglio >> text=Sessione in corso')
    f = pg.evaluate(FRECCE)
    ok(len(f) >= 2 and all(not x['nativo'] and x['freccia'] for x in f), 'sessione: tutti i gruppi con la freccia dell’app (%s)' % [x['t'] for x in f])
    ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'nessun overflow a 360 px')
    pg.keyboard.press('Escape'); pg.evaluate("document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("conRituali(R => R.apriMattino())"); pg.wait_for_selector('.foglio >> text=Quando e dove studi')
    g2 = pg.evaluate("""(() => { const l = [...document.querySelectorAll('.foglio label')].find(x => x.textContent.trim().startsWith('Inizio')); const i = l.querySelector('input');
      const r = document.createRange(); r.selectNodeContents(l.firstChild); return i.getBoundingClientRect().left - r.getBoundingClientRect().right; })()""")
    ok(g2 >= 8, 'mattino: «Inizio» staccata dal campo dell’ora (%.0f px)' % g2)
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK studiaora_redesign' if not err else 'FALLITO: ' + '; '.join(err))
