"""Redesign della Biblioteca (unslop, 15/12), 360 px: «4 libri · Seleziona» con lo spazio; la panoramica del libro non
ripete nome e materia già scritti in testata; la versione si legge «file · su Drive» (niente «file.pdf: Drive»);
«Dettagli tecnici» con la freccia dell'app. Libri di tre materie, nessuna AI."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ai_libri

root = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
LIBRI = re.search(r'LIBRI = """(.*?)"""', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bib_pilota.py')).read(), re.S).group(1)
srv, BASE = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); ai = []
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.on('request', lambda r: ai.append(r.url) if any(h in r.url for h in ('groq.com', 'generativelanguage', 'requesty', 'cohere', 'anthropic')) else None)
    pg.goto(BASE + 'index.html?ruolo=owner'); pg.wait_for_selector('.tabbar')
    pg.evaluate(LIBRI); ai_libri(pg)
    t = pg.locator('.bib-intesta .tenue').inner_text()
    ok(t == '1 libro · Seleziona', 'conteggio e «Seleziona» separati da « · » (%r)' % t)
    ok(pg.get_by_role('button', name='Seleziona', exact=True).count() == 1, '«Seleziona» ha il nome senza il punto')
    pg.get_by_role('button', name='Seleziona', exact=True).click(); pg.locator('.bib-riga input[type=checkbox]').first.check(); pg.wait_for_selector('.bib-sel')
    sel = pg.locator('.bib-sel').inner_text()
    ok(not any(c in sel for c in '📁🗑') and '1 libro selezionato' in sel and 'Sposta in…' in sel, 'barra di selezione senza emoji (%r)' % sel.replace('\n', ' | '))
    pg.get_by_role('button', name='Fine', exact=True).click(); pg.wait_for_selector('.bib-sel', state='detached')
    ai_libri(pg, 'Campbell'); pg.locator('.bib-riga', has_text='Campbell').click(); pg.wait_for_selector('.bib-schede')
    sch = pg.locator('.bib-schede').inner_text()
    ok(sch.count('Campbell Biologia') <= 1 + sch.count('Campbell Biologia.pdf'), 'la panoramica non ripete il nome del libro (%d volte)' % sch.count('Campbell Biologia'))
    ok('.pdf:' not in sch and 'Campbell Biologia.pdf · su Drive' in sch, 'versione «file · su Drive»')
    f = pg.evaluate("""(() => { const s = document.querySelector('.bib-schede summary'); return [getComputedStyle(s).display, getComputedStyle(s, '::after').borderRightWidth]; })()""")
    ok(f[0] != 'list-item' and f[1] != '0px', '«Dettagli tecnici» con la freccia dell’app (%s)' % f)
    ok(not pg.evaluate('document.documentElement.scrollWidth > innerWidth + 1'), 'nessun overflow a 360 px')
    ok(not ai, 'nessuna richiesta AI')
    b.close()
srv.shutdown()
print('TUTTO OK bib_redesign' if not err else 'FALLITO: ' + '; '.join(err))
