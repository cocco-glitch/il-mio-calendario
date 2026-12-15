# Redesign 10 (15/12): fine quiz a 360 px. Prima i tre traguardi (serie, padronanze, giorni) stavano sopra il punteggio
# e «2 / 3» cominciava a 290 px; «Da rivedere» aveva il triangolo nativo; «Esporta (appunti + .imcpack):» mandava i chip su
# due righe. Ora: punteggio in cima, traguardi subito sotto, freccia dell'app, «Esporta:» con i 3 chip su una riga.
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async
srv, BASE = servi()
QUI = os.path.dirname(os.path.abspath(__file__))
FISSO = open(os.path.join(QUI, 'quiz_redesign.py'), encoding='utf-8').read().split('FISSO = """')[1].split('"""')[0]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    for tema in ('light', 'dark'):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, color_scheme=tema, service_workers='block', locale='it-IT')
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.goto(BASE + 'index.html?ruolo=owner'); pg.wait_for_selector('.tabbar')
        # CI: la banca arriva dopo la tabbar; senza questa attesa trovaScheda restituisce null (stessa attesa di quiz_redesign)
        attendi_async(pg, """async () => { const B = await Banca.carica(3); return Object.keys(B.schede).some(k => k[0] === 'C' && trovaScheda(k)); }""", timeout=15000)
        pg.evaluate("() => Stato.salva({ ...imp(), modoEsame: 'no' }, true)")
        pg.evaluate(FISSO); pg.wait_for_selector('.qz-domanda')
        for k, giusta in enumerate(['Un tratto di DNA che codifica', 'La temperatura', 'Il gruppo carbossilico']):
            if pg.locator('.qz-cert [data-cert]').count(): pg.click('.qz-cert [data-cert="%d"]' % (3 if k == 0 else 2))
            pg.evaluate("""([g, sbaglia]) => { const b = [...document.querySelectorAll('.qz-carta button')].filter(x => x.closest('.qz-opz, .qz-opzioni, ol, ul') && !x.closest('.qz-cert') && x.textContent.trim().length > 3);
                const i = b.findIndex(x => x.textContent.includes(g)); (sbaglia ? b.find((x, j) => j !== i) : b[i]).click(); }""", [giusta, k == 0])
            pg.wait_for_selector('[data-az=avanti]'); pg.click('[data-az=avanti]')
        pg.wait_for_selector('.qz-punti'); pg.wait_for_selector('.qz-traguardi')
        r = pg.evaluate("""() => { const y = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().top) : -1; };
          const exp = [...document.querySelectorAll('.qz-export .chip')].map(c => Math.round(c.getBoundingClientRect().top));
          const sm = document.querySelector('details.qz-altre > summary');
          return { punti: y('.qz-punti'), trag: y('.qz-traguardi'), livelli: y('.qz-livelli'), exp, etichetta: document.querySelector('.qz-export span').textContent,
                   triangolo: sm ? getComputedStyle(sm).display === 'list-item' : null, freccia: sm ? getComputedStyle(sm, '::after').content : '' } }""")
        ok(0 <= r['punti'] < r['trag'] < r['livelli'], '%s: punteggio (%d px), poi traguardi (%d), poi livelli (%d)' % (tema, r['punti'], r['trag'], r['livelli']))
        ok(r['punti'] < 200, '%s: il punteggio si vede subito, a %d px (prima 290)' % (tema, r['punti']))
        ok(r['triangolo'] is False and r['freccia'] not in ('none', ''), '%s: «Da rivedere» con la freccia dell\'app' % tema)
        ok(r['etichetta'] == 'Esporta:' and len(set(r['exp'])) == 1 and len(r['exp']) == 3, '%s: «Esporta:» e i 3 chip su una riga (%s)' % (tema, r['exp']))
        ctx.close()
    b.close()
print('TUTTO OK finequiz_redesign' if not err else 'FALLITI: %d' % len(err)); sys.exit(1 if err else 0)
