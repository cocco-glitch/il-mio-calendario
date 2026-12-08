"""R21 U-183 (08/12), parte sicura dell'avvio leggero:
1. i due font dell'interfaccia (Atkinson 400 e 700) sono precaricati da index.html (`<link rel=preload as=font crossorigin>`),
   esistono in dist/font e il browser li scarica dal preload (initiatorType «link»), non solo quando il CSS li chiede;
2. i pacchetti del sito (proprietario) si scaricano insieme e non uno alla volta: le richieste in volo arrivano a più di 1;
3. si importano comunque tutti e nell'ordine dell'indice (step 1-3 e piani come prima);
4. un pacchetto che non arriva non ferma gli altri (prima un errore di rete interrompeva l'elenco)."""
import os, re
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# 1. index.html: preload dei font usati da style.css
html = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
css = open(os.path.join(root, 'style.css'), encoding='utf-8').read()
font_css = sorted(set(re.findall(r'url\((font/[^)]+\.woff2)\)', css)))
pre = re.findall(r'<link rel="preload" href="([^"]+)" as="font" type="font/woff2" crossorigin>', html)
ok(font_css and sorted(pre) == font_css, '1: index.html precarica esattamente i font di style.css (%s)' % pre)
ok(all(os.path.exists(os.path.join(root, f)) for f in pre), '1: i font precaricati esistono in dist')

SPIA = r"""
window.__pk = { inVolo: 0, max: 0, richieste: [] };
const f0 = window.fetch;
window.fetch = function (u, ...r) {
  const s = String(u && u.url || u);
  if (!/studio\/[^/]+\.json/.test(s) || /indice\.json|\/banca\//.test(s)) return f0.call(this, u, ...r);
  const P = window.__pk; P.inVolo++; P.max = Math.max(P.max, P.inVolo); P.richieste.push(s.replace(/.*studio\//, ''));
  return f0.call(this, u, ...r).finally(() => { P.inVolo--; });
};
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for caso in ('tutti', 'uno-giu'):
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        ctx.route('https://**/*', lambda r: r.abort())
        if caso == 'uno-giu':
            ctx.route('**/studio/step-2.json', lambda r: r.abort())
        # un po' di latenza uguale per tutti i pacchetti, così la sovrapposizione si vede anche in locale
        def lento(r):
            import time; time.sleep(0.15); r.continue_()
        ctx.route(re.compile(r'.*/studio/(step-[13]|piano[^/]*)\.json'), lento)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.add_init_script(SPIA)
        pg.goto(ruolo_url(url, 'owner')); pg.wait_for_selector('.tabbar')
        if caso == 'tutti':
            pg.wait_for_function("() => Studio.pkStep().length >= 3 && Studio.pkPiani().length >= 1", timeout=15000)
            fonti = pg.evaluate("() => performance.getEntriesByType('resource').filter(e => /\\.woff2$/.test(e.name)).map(e => [e.name.replace(/.*\\//, ''), e.initiatorType])")
            ok(len(fonti) >= 2 and all(t == 'link' for _, t in fonti), '1: i font arrivano dal preload (%s)' % fonti)
            P = pg.evaluate("() => window.__pk")
            ok(P['max'] >= 2, '2: pacchetti del sito scaricati insieme (al massimo %d in volo; %s)' % (P['max'], P['richieste']))
            passi = pg.evaluate("() => Studio.pkStep().map(s => s.step)")
            ok(passi == [1, 2, 3], '3: importati tutti gli step, in ordine (%s)' % passi)
            ok(pg.evaluate("() => Studio.pkPiani().length") >= 1, '3: importati anche i piani')
        else:
            try: pg.wait_for_function("() => Studio.pkStep().length >= 2 && Studio.pkPiani().length >= 1", timeout=8000)
            except Exception: pass
            passi = pg.evaluate("() => Studio.pkStep().map(s => s.step)")
            ok(1 in passi and 3 in passi and 2 not in passi, '4: step-2 non arriva, gli altri sì (%s)' % passi)
        ok(not pagina_err, '%s: nessun errore in pagina (%s)' % (caso, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
