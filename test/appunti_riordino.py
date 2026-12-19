"""Riordino dell'editor appunti (11/12, scouting docs/scouting/2026-12-11-appunti-gesti.md, 4 voci confermate dall'utente, direzione unslop
«indice del quaderno»). Stesse funzioni, posti più chiari:
1. ⋯ dell'appunto a gruppi: «Studia» (6 voci), «Collega» (Drive, e Step e carte a mano), «Elimina» da sola in fondo sotto una linea;
2. barra del testo a 5 tasti, ✨ e 🎙 in cima alla ▾ (prima 7, o 5 solo nel pilota);
3. ⋯ della penna a gruppi «Foglio», «Inserisci», «Dito»; il dito con due voci brevi e la spunta su quella attiva;
4. tocco prolungato su ✒️ (anche tasto destro): scrivi col dito, scorri col dito, tipo e spessore; voce tutorial «manopenna».
Foto a 360 px in test/artifacts/ (fuori da git)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa

srv, base = servi()
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifacts'); os.makedirs(ART, exist_ok=True)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
GRUPPI = """() => [...document.querySelectorAll('.tendina-menu > *')].map(e => e.matches('[role=group]') ? [e.getAttribute('aria-label'), [...e.querySelectorAll('[role=menuitem]')].map(b => b.textContent.trim())]
  : e.matches('[role=separator]') ? ['—'] : ['', [e.textContent.trim()]])"""
FERMO = "() => document.getAnimations().every(a => a.playState !== 'running')"   # foto a animazioni finite
APRI = """modo => { document.querySelectorAll('.visore, .foglio-sfondo, .aiuto, .lungo-sfondo').forEach(x => x.remove());
  const i = imp(); i.modoAppunti = modo; Stato.salva(i, true);
  Stato.salva({ id: 'ap-rio', type: 'appunto', updatedAt: 1, titolo: 'Glicolisi', testo: '# Glicolisi\\n- 10 reazioni\\n- Resa :: 2 ATP', creato: '2026-12-11' }, true);
  vai('appunti'); apriAppunto(Stato.prendi('ap-rio')); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, has_touch=True, service_workers='block')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_function("() => typeof Appunti !== 'undefined' && !!document.querySelector('main')")

    # 2 barra del testo
    pg.evaluate(APRI, 'testo'); pg.wait_for_selector('.appunto-barra')
    vis = pg.evaluate("[...document.querySelectorAll('.appunto-barra > button')].filter(b => b.getClientRects().length).map(b => b.getAttribute('aria-label') || b.title)")
    ok(len(vis) == 5 and pg.evaluate("(b => b.scrollWidth <= b.clientWidth + 2)(document.querySelector('.appunto-barra'))"), '2: barra del testo a 5 tasti, senza scorrere a 360 px (%s)' % vis)
    pg.locator('.appunto-barra > .tendina-btn').click(); pg.wait_for_selector('.tendina-menu button')
    v = [x.strip() for x in pg.locator('.tendina-menu button').all_inner_texts()]
    ok(len(v) >= 2 and 'Domande con l' in v[0] and 'Lezione audio' in v[1], '2: ✨ e 🎙 in cima alla ▾ (%s)' % v[:2])
    pg.keyboard.press('Escape')

    # 1 ⋯ dell'appunto
    pg.get_by_role('button', name="Azioni dell'appunto").click(); pg.wait_for_selector('.tendina-menu button')
    g = pg.evaluate(GRUPPI); pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(ART, 'appunti-menu-360.png'))
    ok(len(g) == 4 and g[0][0] == 'Studia' and len(g[0][1]) == 6 and g[1][0] == 'Collega' and any('Drive' in x for x in g[1][1]) and g[2] == ['—'] and 'Elimina' in g[3][1][0],
       '1: ⋯ dell\'appunto = Studia (6), Collega, linea, Elimina (%s)' % g)
    ok(pg.locator('.tendina-menu .pericolo').count() == 1 and pg.evaluate("document.querySelector('.tendina-menu').lastElementChild.matches('.pericolo')"), '1: Elimina è l\'ultima, in rosso')
    ok(pg.evaluate("[...document.querySelectorAll('.tendina-gruppo')].every(e => e.getAttribute('aria-hidden') === 'true')"), '1: i titoli di gruppo non si leggono due volte (il gruppo ha già il nome)')
    pg.keyboard.press('ArrowDown'); ok(pg.evaluate("document.activeElement.textContent.includes('Vista Cornell')"), '1: le frecce passano da una voce all\'altra anche dentro i gruppi')
    pg.keyboard.press('Escape')

    # 3 ⋯ della penna
    pg.evaluate(APRI, 'mano'); pg.wait_for_selector('.mano-barra > .tendina-btn')
    pg.locator('.mano-barra > .tendina-btn').click(); pg.wait_for_selector('.tendina-menu button')
    g = pg.evaluate(GRUPPI); pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(ART, 'appunti-penna-menu-360.png'))
    nomi = [x[0] for x in g]
    ok(nomi == ['Foglio', 'Inserisci', 'Dito'], '3: ⋯ della penna = Foglio, Inserisci, Dito (%s)' % nomi)
    dito = g[2][1] if len(g) > 2 else []
    ok(len(dito) == 2 and sum(x.startswith('✓') for x in dito) == 1 and all('Dito:' in x for x in dito), '3: due voci brevi per il dito, una spuntata (%s)' % dito)
    ok(not any('tocca per' in x for gr in g for x in gr[1]), '3: niente voci-istruzione («tocca per…»)')
    ok(pg.evaluate("(m => m.scrollHeight <= m.clientHeight + 1)(document.querySelector('.tendina-menu'))"), '3: a 360×780 il ⋯ della penna entra intero, gruppo «Dito» compreso')
    prima = pg.evaluate("document.querySelector('.mano-foglio').classList.contains('dito')")
    pg.locator('.tendina-menu button', has_text='Dito: scrive' if not prima else 'Dito: scorre').click()
    ok(pg.evaluate("document.querySelector('.mano-foglio').classList.contains('dito')") != prima, '3: la voce del dito cambia davvero il modo')

    # 4 tocco prolungato su ✒️ (qui con il tasto destro, stesso evento contextmenu)
    pg.locator('.mano-attrezzi [aria-label^="Penna"]').click(button='right'); pg.wait_for_selector('.lungo-menu')
    voci = [x.strip() for x in pg.locator('.lungo-menu .lungo-t').all_inner_texts()]
    pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(ART, 'appunti-penna-lungo-360.png'))
    ok(any('Scrivi col dito' in x for x in voci) and any('Scorri col dito' in x for x in voci) and any('spessore' in x for x in voci) and len(voci) <= 6, '4: tieni premuto ✒️ = dito e tipo (%s)' % voci)
    ok(pg.evaluate("[...document.querySelectorAll('.lungo-menu .lungo-voce .ico svg')].every(s => s.innerHTML.length > 0)"), '4: icone del set dell\'app, non vuote')
    stato = pg.evaluate("document.querySelector('.mano-foglio').classList.contains('dito')")
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")   # il clic subito dopo il tocco prolungato si ignora apposta (08-lungo.ts)
    pg.locator('.lungo-menu .lungo-voce', has_text='Scorri col dito' if stato else 'Scrivi col dito').click()
    ok(attesa(lambda: pg.wait_for_function("s => document.querySelector('.mano-foglio').classList.contains('dito') !== s", arg=stato)), '4: la scelta dal tocco prolungato cambia il modo del dito')
    ok(pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return true; }") and
       pg.evaluate("document.querySelector('.mano-attrezzi [aria-label^=\"Penna\"]') !== null"), '4: il tasto del tutorial «manopenna» esiste')
    b.close()
srv.shutdown()
if err: raise SystemExit('\n'.join('KO ' + e for e in err))
print('TUTTO OK')
