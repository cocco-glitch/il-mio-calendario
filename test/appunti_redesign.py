"""Redesign dell'editor degli appunti (unslop, 15/12), 360 px, modo Testo: titolo, «Collega a» e testo a 14 px dai bordi
come «Chiudi» (prima 0 px); il menu «Collega a uno step…» senza emoji; «Modello: Vuoto» con la freccia dell'app; anche «Altri dettagli» nell'editor degli eventi. Nessuna AI."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    for tema in ('light', 'dark'):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, service_workers='block', color_scheme=tema, locale='it-IT', timezone_id='Europe/Rome')
        pg = ctx.new_page(); ai = []
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.on('request', lambda r: ai.append(r.url) if any(h in r.url for h in ('groq.com', 'generativelanguage', 'requesty', 'cohere', 'anthropic')) else None)
        pg.goto(BASE + 'index.html?ruolo=owner'); pg.wait_for_selector('.tabbar')
        pg.evaluate("vai('appunti'); apriAppunto()"); pg.wait_for_selector('.appunto-testo')
        r = pg.evaluate("""(() => { const x = s => { const e = document.querySelector(s).getBoundingClientRect(); return [Math.round(e.left), Math.round(innerWidth - e.right)]; };
          return { titolo: x('.appunto > input, .appunto-titolo'), collega: x('.appunto-collega'), testo: x('.appunto-testo') }; })()""")
        ok(all(v[0] >= 12 and v[1] >= 12 for v in r.values()), '[%s] titolo, «Collega a» e testo staccati dai bordi (%s)' % (tema, r))
        ok(len({v[0] for v in r.values()}) == 1, '[%s] stesso bordo sinistro per i tre campi (%s)' % (tema, r))
        o = pg.locator('.appunto-collega option').first.inner_text()
        ok(not any(ord(c) > 0x2000 and c not in '…–—«»’' for c in o), '[%s] prima voce di «Collega» senza emoji (%r)' % (tema, o))
        f = pg.evaluate("(() => { const s = document.querySelector('.appunto-modelli > summary'); return [getComputedStyle(s).display, getComputedStyle(s, '::after').borderRightWidth]; })()")
        ok(f[0] != 'list-item' and f[1] != '0px', '[%s] «Modello» con la freccia dell’app (%s)' % (tema, f))
        ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), '[%s] nessun overflow a 360 px' % tema)
        pg.evaluate("document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); apriEvento()"); pg.wait_for_selector('details.ev-altri')
        f = pg.evaluate("(() => { const s = document.querySelector('details.ev-altri > summary'); return [getComputedStyle(s).display, getComputedStyle(s, '::after').borderRightWidth]; })()")
        ok(f[0] != 'list-item' and f[1] != '0px', '[%s] editor evento: «Altri dettagli» con la freccia dell’app (%s)' % (tema, f))
        ok(not ai, '[%s] nessuna richiesta AI' % tema)
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK appunti_redesign' if not err else 'FALLITO: ' + '; '.join(err))
