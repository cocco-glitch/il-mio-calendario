# Redesign 4 (unslop, 15/12): Studio › Corsi › Schede a 360 px. Prima ogni argomento diceva «pag. 21 / 19 / 24» e una
# legenda in fondo spiegava «pag. = prioritarie / raffinamento / totali (unione, non somma)»; accanto al selettore dello
# step c'era la parola «totale» da sola. Ora: «24 pagine» (unione, oracolo calcolato qui), niente legenda, niente «totale».
# 19/12: gli argomenti sono in Studio › Progressi, nella card di ogni materia; il totale è nel titolo della sezione piegata.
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
        # 19/12 (Studio a 3 viste): l'elenco degli argomenti vive in Progressi, dentro la card di ogni materia (prima Altro › Schede, uno step alla volta)
        pg.evaluate("() => { UI.studioSub = null; vaiStudio('schede'); document.querySelectorAll('details.st-argomenti').forEach(d => d.open = true); }"); pg.wait_for_selector('main .voce-lista.sotto')
        r = pg.evaluate("""() => { const att = {}; Studio.pkStep().forEach(pk => pk.materie.forEach(m => m.sottostep.forEach(s => { att[s.n + ' · ' + s.titolo] = Studio.numeri(Studio.schedeDi(s)).pagT.size; })));
          const main = document.querySelector('main'), righe = [...main.querySelectorAll('details.st-argomenti .voce-lista.sotto')];
          return { righe: righe.map(b => b.querySelector('.voce-sotto').textContent),
                   attese: righe.map(b => att[b.querySelector('.voce-titolo').firstChild.textContent.trim()]),
                   totali: [...main.querySelectorAll('details.st-argomenti > summary')].map(e => e.textContent), testo: main.innerText,
                   oriz: document.documentElement.scrollWidth > innerWidth } }""")
        n = len(r['righe'])
        ok(n >= 1 and None not in r['attese'], '%s: %d argomenti in elenco, ognuno ritrovato nel suo corso' % (tema, n))
        giuste = [re.search(r'(\d+) pagin[ae]$', t) and int(re.search(r'(\d+) pagin[ae]$', t).group(1)) == a for t, a in zip(r['righe'], r['attese'])]
        ok(n and all(giuste), '%s: ogni argomento dice «N pagine» e N è l\'unione delle pagine delle sue schede (%s)' % (tema, r['righe'][:2]))
        ok(not re.search(r'pag\. \d+ / \d+', r['testo']) and 'unione, non somma' not in r['testo'], '%s: niente «pag. a / b / c» né legenda per decifrarlo' % tema)
        ok(r['totali'] and all(re.search(r'^\d+ argoment[oi]\s*\d+/\d+ pag\. schede fatte$', t.strip()) for t in r['totali']), '%s: il totale di ogni materia dice argomenti e pagine fatte (%s)' % (tema, r['totali'][:1]))
        ok(not re.search(r'(^|\n)totale(\n|$)', r['testo'], re.I), '%s: nessun «totale» da solo' % tema)
        ok(not r['oriz'], '%s: niente scorrimento orizzontale a 360 px' % tema)
        ctx.close()
    b.close()
print('TUTTO OK studio_redesign' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
