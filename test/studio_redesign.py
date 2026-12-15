# Redesign 4 (unslop, 15/12): Studio › Corsi › Schede a 360 px. Prima ogni argomento diceva «pag. 21 / 19 / 24» e una
# legenda in fondo spiegava «pag. = prioritarie / raffinamento / totali (unione, non somma)»; accanto al selettore dello
# step c'era la parola «totale» da sola. Ora: «24 pagine» (unione, oracolo calcolato qui), niente legenda, niente «totale».
import re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    for tema in ('light', 'dark'):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', color_scheme=tema)
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.wait_for_function("() => Studio.pkStep().length >= 1", timeout=20000)
        pg.evaluate("() => { UI.studioSub = null; vaiStudio('schede'); }"); pg.wait_for_selector('main .voce-lista.sotto')
        r = pg.evaluate("""() => { const pk = Studio.pkStep().find(p => p.id === UI.studioStep) || Studio.pkStep().slice(-1)[0];
          const sub = pk.materie.flatMap(m => m.sottostep), main = document.querySelector('main');
          return { righe: [...main.querySelectorAll('.voce-lista.sotto')].map(b => b.querySelector('.voce-sotto').textContent),
                   attese: sub.map(s => Studio.numeri(Studio.schedeDi(s)).pagT.size),
                   totali: [...main.querySelectorAll('.totale-riga')].map(e => e.textContent),
                   testa: main.querySelector('.titolo-step').textContent, testo: main.innerText,
                   oriz: document.documentElement.scrollWidth > innerWidth } }""")
        n = len(r['righe'])
        ok(n >= 1 and n == len(r['attese']), '%s: %d argomenti in elenco' % (tema, n))
        giuste = [re.search(r'(\d+) pagin[ae]$', t) and int(re.search(r'(\d+) pagin[ae]$', t).group(1)) == a for t, a in zip(r['righe'], r['attese'])]
        ok(n and all(giuste), '%s: ogni argomento dice «N pagine» e N è l\'unione delle pagine delle sue schede (%s)' % (tema, r['righe'][:2]))
        ok(not re.search(r'pag\. \d+ / \d+', r['testo']) and 'unione, non somma' not in r['testo'], '%s: niente «pag. a / b / c» né legenda per decifrarlo' % tema)
        ok(r['totali'] and all(re.search(r'\d+ pagin[ae]$', t) for t in r['totali']), '%s: i totali per materia dicono le pagine a parole (%s)' % (tema, r['totali'][:1]))
        ok('totale' not in r['testa'].lower(), '%s: accanto al selettore dello step non c\'è più «totale» da solo (%r)' % (tema, r['testa']))
        ok(not r['oriz'], '%s: niente scorrimento orizzontale a 360 px' % tema)
        ctx.close()
    b.close()
print('TUTTO OK studio_redesign' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
