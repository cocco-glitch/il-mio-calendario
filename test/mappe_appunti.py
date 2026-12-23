"""Mappe concettuali, blocco 2 (14/12/2026): le mappe negli Appunti. 0 token, tutto locale.
Scheda: docs/scouting/2026-12-14-mappe-concettuali.md; decisioni dell'utente del 14/12 (strada A: la mappa si sposta in Lettura;
tenuto premuto = lungo() con «Sposta»; vibrazione continua come eccezione alla regola dei 300 ms, ferma con «movimento ridotto»).
- A modello: «Riporta» trasforma un ramo in elenco con rientri, frase del legame davanti al figlio, collegamenti in fondo,
    rettangoli vuoti saltati; esempi da due materie (fisiologia in italiano, economics in inglese).
- B lista Appunti a 360 px: comandi su una riga (Nuovo appunto · Nuova mappa · ⋯ con Importa e Seleziona), cartella «Mappe» in testa
    con la miniatura (un rettangolo per concetto), ricerca anche nei rettangoli, tenuto premuto su una mappa con Elimina in fondo e in rosso.
- C Lettura: un appunto con [[🗺 titolo]] si apre in Lettura e mostra la mappa vera; il tocco la apre nell'editor; il collegamento
    dentro una frase apre la mappa.
- D «Sposta»: tenuto premuto → Sposta: la mappa si richiude nella radice e vibra (ferma con movimento ridotto), il posto è alto quanto
    la mappa aperta; frecce e Invio, dito trascinato in fondo, Esc che annulla, Sposta su, Togli dall'appunto con Annulla.
- E «Riporta in un appunto» dall'editor aperto dalla Lettura: il testo entra nell'appunto aperto; «Collega una mappa» scrive la riga.
- F «Crea» e assistente: Mappa nel «+»; il riconoscitore locale capisce «crea una mappa su …» ma non «mappa del libro».
Servizi simulati: nessuno."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def premi(pg, sel):
    """Tasto destro = tenuto premuto; lungo() ignora un secondo menu entro 600 ms dal primo (08-lungo.ts)."""
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo') && performance.now() - lungoAppena > 620")
    pg.dispatch_event(sel, 'contextmenu'); pg.wait_for_selector('.lungo-voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")   # i click nei 500 ms dopo l'apertura si ignorano

def voci(pg):
    return pg.eval_on_selector_all('.lungo-voce', 'v => v.map(x => [x.querySelector(".lungo-t").textContent, x.classList.contains("pericolo")])')

def aspetta(pg, cond, ms=3000):
    """Attende una condizione; se non arriva, prosegue e il controllo che segue fallisce col suo messaggio."""
    attesa(lambda: pg.wait_for_function(cond, timeout=ms))

MODELLO = """() => {
  const M = MappaModello;
  const a = M.nuova('Potenziale d’azione'), r = M.radice(a).id;
  const dep = M.aggiungi(a, r); dep.t = 'Depolarizzazione';
  const na = M.aggiungi(a, dep.id); na.t = 'Canali Na+'; na.rel = 'si apre con';
  const vuoto = M.aggiungi(a, r); const sotto = M.aggiungi(a, vuoto.id); sotto.t = 'Periodo refrattario';
  M.collega(a, na.id, sotto.id); a.legami[0].t = 'impedisce';
  const e = M.nuova('Elasticity of demand'), re = M.radice(e).id;
  const el = M.aggiungi(e, re); el.t = 'Elastic'; const ex = M.aggiungi(e, el.id); ex.t = 'Luxury goods'; ex.rel = 'for example';
  const inel = M.aggiungi(e, re); inel.t = 'Inelastic';
  return { tutta: M.testo(a), ramo: M.testo(a, dep.id), en: M.testo(e), enRamo: M.testo(e, el.id) };
}"""

SEME = """() => { const n = Date.now();
  Stato.salva({ id: 'mp-1', type: 'mappa', updatedAt: n, titolo: 'Potenziale d’azione', creato: '2026-12-14', legami: [],
    nodi: [{ id: 'n1', t: 'Potenziale d’azione', padre: null }, { id: 'n2', t: 'Depolarizzazione', padre: 'n1' }, { id: 'n3', t: 'Ripolarizzazione', padre: 'n1' },
           { id: 'n4', t: 'Canali Na+', padre: 'n2', rel: 'si apre con' }] });
  Stato.salva({ id: 'mp-2', type: 'mappa', updatedAt: n - 5, titolo: 'Elasticity of demand', creato: '2026-12-14', legami: [],
    nodi: [{ id: 'n1', t: 'Elasticity of demand', padre: null }, { id: 'n2', t: 'Luxury goods', padre: 'n1' }] });
  Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: n - 1, titolo: 'Fisiologia: membrana', creato: '2026-12-14',
    testo: '# Fasi\\nLa membrana si depolarizza.\\n\\n[[🗺 Potenziale d’azione]]\\n\\nPoi torna a riposo, vedi [[🗺 Elasticity of demand]].' });
  Stato.salva({ id: 'ap-2', type: 'appunto', updatedAt: n - 2, titolo: 'Demand', creato: '2026-12-14', testo: 'Price elasticity :: how quantity responds to price' });
  vai('appunti'); }"""
RIGHE = "() => document.querySelector('.appunto-testo').value.split('\\n')"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', has_touch=True)
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')

    # A: modello
    pg.evaluate("() => caricaChunk('mappe.js', () => typeof Mappe !== 'undefined')")
    m = pg.evaluate(MODELLO)
    ok(m['tutta'].split('\n') == ['- Potenziale d’azione', '  - Depolarizzazione', '    - si apre con → Canali Na+', '  - Periodo refrattario', '', 'Collegamenti:', '- Canali Na+ → impedisce → Periodo refrattario'],
       'A tutta la mappa: rientri, frase del legame, rettangolo vuoto saltato (il suo ramo sale), collegamenti in fondo (%r)' % m['tutta'])
    ok(m['ramo'] == '- Depolarizzazione\n  - si apre con → Canali Na+', 'A un ramo solo: parte da lui, senza i collegamenti che escono dal ramo (%r)' % m['ramo'])
    ok(m['en'].split('\n') == ['- Elasticity of demand', '  - Elastic', '    - for example → Luxury goods', '  - Inelastic'] and m['enRamo'] == '- Elastic\n  - for example → Luxury goods',
       'A stessa forma in inglese, altra materia (%r)' % m['en'])

    # B: lista
    pg.evaluate(SEME); pg.wait_for_selector('.mp-tessera .mp-mini svg')
    cartelle = pg.eval_on_selector_all('main .note-cartella', 'c => c.map(x => x.querySelector("h2").textContent)')
    ok(cartelle[:1] == ['Mappe · 2'], 'B la cartella «Mappe» viene prima degli appunti (%s)' % cartelle)
    rett = pg.eval_on_selector_all('.mp-tessera', 't => t.map(x => [x.querySelectorAll(".mp-mini-r").length, x.querySelectorAll(".mp-mini-l").length])')
    ok(sorted(rett) == [[2, 1], [4, 3]], 'B miniatura: un rettangolo per concetto e una curva per ramo (%s)' % rett)
    com = pg.eval_on_selector_all('.ap-comandi > *', 'b => b.map(x => [x.textContent.trim(), Math.round(x.getBoundingClientRect().top)])')
    ok(len(com) <= 5 and [c[0] for c in com][:2] == ['＋ Appunto', '＋ Mappa'] and len({c[1] for c in com}) == 1,
       'B comandi: ≤ 5, «＋ Appunto» e «＋ Mappa» con il ⋯ su una riga a 360 px (%s)' % com)
    pg.click('.ap-comandi .tendina-btn')
    ok(pg.locator('.tendina-menu button', has_text='Importa').count() == 1 and pg.locator('.tendina-menu button', has_text='Seleziona').count() == 1, 'B Importa e Seleziona nel ⋯')
    pg.keyboard.press('Escape')
    ok(pg.evaluate("document.documentElement.scrollWidth") <= 360, 'B nessuno scorrimento orizzontale')
    premi(pg, '.mp-tessera:has-text("Elasticity")'); v = voci(pg)
    ok([x[0] for x in v] == ['Apri', 'Riporta in un appunto', 'Elimina'] and v[-1][1], 'B tenuto premuto su una mappa: Apri · Riporta · Elimina in rosso (%s)' % v)
    pg.locator('.lungo-voce', has_text='Elimina').click(); pg.wait_for_selector('.dialogo')
    pg.locator('.dialogo button', has_text='Annulla').click(); pg.wait_for_selector('.dialogo', state='detached')
    ok(pg.evaluate("Stato.tutti('mappa').length") == 2, 'B «Elimina» chiede conferma: Annulla la lascia')
    pg.fill('main input[type=search]', 'luxury'); pg.wait_for_function("() => document.querySelectorAll('.mp-tessera').length === 1")
    ok(pg.locator('.mp-tessera').inner_text().startswith('Elasticity'), 'B la ricerca trova la mappa da un rettangolo («luxury»)')
    pg.fill('main input[type=search]', ''); pg.wait_for_function("() => document.querySelectorAll('.mp-tessera').length === 2")
    ant = pg.locator('.nota-tessera:has-text("Fisiologia") .nota-anteprima').inner_text()
    ok('[[' not in ant and '#' not in ant and 'Potenziale d’azione' in ant, 'B anteprima della tessera senza [[ ]] né # (%r)' % ant[:80])

    # C: Lettura
    pg.evaluate("() => apriAppunto(Stato.prendi('ap-1'))"); pg.wait_for_selector('.appunto-anteprima .mp-blocco .mp-nodo')
    ok(pg.locator('.appunto-anteprima').is_visible() and pg.locator('.appunto-testo').is_hidden(), 'C un appunto con una mappa si apre in Lettura')
    ok(pg.locator('.appunto-anteprima .mp-blocco .mp-nodo').count() == 4 and pg.locator('.appunto-anteprima .mp-blocco .mp-linea').count() == 3 and pg.locator('.mp-blocco .mp-rel').count() == 1,
       'C la mappa vera nell’appunto: 4 rettangoli, 3 curve, la frase del legame')
    lw = pg.evaluate("[...document.querySelectorAll('.mp-blocco .mp-nodo')].every(n => n.getBoundingClientRect().height >= 44 * .75 - 1)")
    ok(lw and pg.evaluate("document.documentElement.scrollWidth") <= 360, 'C mai sotto il 75%, nessuno scorrimento orizzontale della pagina')
    pg.click('.appunto-anteprima .mp-blocco'); pg.wait_for_selector('.mp .mp-radice')
    ok(pg.locator('.mp .mp-nodo').count() == 4, 'C il tocco apre la mappa nell’editor')
    pg.keyboard.press('Escape'); pg.wait_for_selector('dialog.mp-sfondo', state='detached')
    pg.locator('.appunto-anteprima a.ap-link', has_text='Elasticity').click()
    ok(attesa(lambda: pg.wait_for_selector('.mp .mp-radice:has-text("Elasticity")')), 'C il collegamento [[🗺 …]] dentro una frase apre la mappa')
    pg.keyboard.press('Escape'); pg.wait_for_selector('dialog.mp-sfondo', state='detached')

    # D: Sposta
    premi(pg, '.appunto-anteprima .mp-blocco'); v = voci(pg)
    ok([x[0] for x in v] == ['Apri la mappa', 'Sposta', 'Sposta su', 'Sposta giù', 'Riporta in un appunto', 'Togli dall’appunto'] and not any(x[1] for x in v),
       'D tenuto premuto sulla mappa: 6 voci con Sposta (%s)' % [x[0] for x in v])
    alta = pg.evaluate("document.querySelector('.appunto-anteprima .mp-blocco').offsetHeight")
    pg.locator('.lungo-voce', has_text='Sposta').first.click(); pg.wait_for_selector('.mp-sposta')
    st = pg.evaluate("""() => { const f = document.querySelector('.mp-sposta'); return { nodi: f.querySelectorAll('.mp-nodo').length, anim: getComputedStyle(f.querySelector('.mp-nodo')).animationName,
      posto: document.querySelector('.mp-posto').offsetHeight }; }""")
    ok(st['nodi'] == 1 and st['anim'] == 'mpVibra' and abs(st['posto'] - alta) <= 1, 'D Sposta: si richiude nella radice, vibra, il posto è alto quanto la mappa aperta (%s, %d)' % (st, alta))
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.mp-sposta')")
    ok(pg.evaluate(RIGHE)[3] == '[[🗺 Potenziale d’azione]]', 'D Esc annulla: la mappa resta dov’era')
    premi(pg, '.appunto-anteprima .mp-blocco'); pg.locator('.lungo-voce', has_text='Sposta').first.click(); pg.wait_for_selector('.mp-sposta')
    pg.keyboard.press('ArrowUp'); pg.keyboard.press('Enter'); pg.wait_for_function("() => !document.querySelector('.mp-sposta')")
    r = pg.evaluate(RIGHE)
    ok(r[0] == '[[🗺 Potenziale d’azione]]' and r[1] == '# Fasi', 'D frecce e Invio: la mappa va in cima all’appunto (%s)' % r[:3])
    ok(pg.evaluate("document.querySelector('.appunto-anteprima').firstElementChild.classList.contains('mp-blocco')"), 'D in Lettura la mappa è ora il primo pezzo, aperta')
    premi(pg, '.appunto-anteprima .mp-blocco'); pg.locator('.lungo-voce', has_text='Sposta').first.click(); pg.wait_for_selector('.mp-sposta')
    # T-2 (23/12): con il testo al massimo il blocco segue il dito, pixel per pixel (scappava: dito +60, blocco +75)
    SCALA = "s => document.documentElement.style.setProperty('--scala', String(s))"
    pg.evaluate(SCALA, 1.25); q = pg.locator('.mp-sposta').bounding_box(); pg.mouse.move(q['x'] + 30, q['y'] + 20); pg.mouse.down(); pg.mouse.move(q['x'] + 30, q['y'] + 80, steps=4)
    d = pg.locator('.mp-sposta').bounding_box()['y'] - q['y']; ok(abs(d - 60) <= 3, 'T-2 a 1,25 il blocco segue il dito: +60 px → %+.0f' % d)
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.mp-sposta')"); pg.mouse.up(); pg.evaluate(SCALA, 1)
    premi(pg, '.appunto-anteprima .mp-blocco'); pg.locator('.lungo-voce', has_text='Sposta').first.click(); pg.wait_for_selector('.mp-sposta')
    bx = pg.locator('.mp-sposta .mp-nodo').bounding_box(); fondo = pg.evaluate("document.querySelector('.appunto-anteprima').getBoundingClientRect().bottom")
    pg.mouse.move(bx['x'] + 20, bx['y'] + 20); pg.mouse.down(); pg.mouse.move(bx['x'] + 20, min(fondo + 40, 770), steps=8); pg.mouse.up()
    pg.wait_for_function("() => !document.querySelector('.mp-sposta')")
    r = [x for x in pg.evaluate(RIGHE) if x.strip()]
    ok(r[-1] == '[[🗺 Potenziale d’azione]]', 'D trascinata col dito in fondo: la riga della mappa è l’ultima (%s)' % r[-2:])
    premi(pg, '.appunto-anteprima .mp-blocco'); pg.locator('.lungo-voce', has_text='Sposta su').click()
    aspetta(pg, "() => document.querySelector('.appunto-testo').value.trim().split('\\n').pop() !== '[[🗺 Potenziale d’azione]]'")
    ok([x for x in pg.evaluate(RIGHE) if x.strip()][-2] == '[[🗺 Potenziale d’azione]]', 'D «Sposta su» la porta su di un pezzo')
    premi(pg, '.appunto-anteprima .mp-blocco'); pg.locator('.lungo-voce', has_text='Togli').click()
    aspetta(pg, "() => !document.querySelector('.appunto-anteprima .mp-blocco')")
    ok(pg.locator('.appunto-anteprima .mp-blocco').count() == 0 and pg.evaluate("Stato.tutti('mappa').length") == 2, 'D «Togli dall’appunto»: sparisce dall’appunto, resta negli Appunti')
    pg.locator('.avviso button', has_text='Annulla').click()
    aspetta(pg, "() => !!document.querySelector('.appunto-anteprima .mp-blocco')")
    ok(pg.locator('.appunto-anteprima .mp-blocco').count() == 1, 'D l’avviso permette di annullare')

    # E: Riporta dall'editor nell'appunto aperto; Collega una mappa
    pg.wait_for_selector('.appunto-anteprima .mp-blocco .mp-nodo'); pg.click('.appunto-anteprima .mp-blocco'); pg.wait_for_selector('.mp .mp-radice')
    premi(pg, '.mp .mp-nodo:has-text("Depolarizzazione")'); pg.locator('.lungo-voce', has_text='Riporta').click(); pg.wait_for_selector('.dialogo')
    sc = pg.eval_on_selector_all('.dialogo .btn:not(.neutro)', 'b => b.map(x => x.textContent)')
    ok(sc[0] == 'Fisiologia: membrana' and sc[-1] == 'Nuovo appunto', 'E la scelta parte dall’appunto da cui si è aperta la mappa (%s)' % sc)
    pg.locator('.dialogo .btn', has_text='Fisiologia').click(); pg.wait_for_selector('.dialogo', state='detached')
    ok('- Depolarizzazione\n  - si apre con → Canali Na+' in pg.evaluate("document.querySelector('.appunto-testo').value"), 'E il ramo entra nell’appunto aperto, come elenco')
    pg.keyboard.press('Escape'); pg.wait_for_selector('dialog.mp-sfondo', state='detached')
    pg.click('.appunto-barra button[aria-label="Lettura"]'); pg.wait_for_selector('.appunto-testo:visible')
    pg.evaluate("() => { const t = document.querySelector('.appunto-testo'), i = t.value.indexOf('La membrana si depolarizza.') + 27; t.focus(); t.setSelectionRange(i, i); }")   # cursore a fine riga piena
    pg.click('.appunto-barra > .tendina-btn'); pg.click('.tendina-menu button:has-text("Collega una mappa")'); pg.wait_for_selector('.dialogo')
    pg.locator('.dialogo .btn', has_text='Elasticity').click(); pg.wait_for_selector('.dialogo', state='detached')
    r = pg.evaluate(RIGHE); i = r.index('La membrana si depolarizza.') if 'La membrana si depolarizza.' in r else -1
    ok(i >= 0 and r[i + 1] == '[[🗺 Elasticity of demand]]', 'E «Collega una mappa» scrive [[🗺 titolo]] su una riga sua, sotto quella del cursore (%s)' % r[max(0, i):i + 2])

    # F: Crea e assistente
    ok([x['t'] for x in pg.evaluate("MenuLungo.nuovo().map(x => ({ t: x.t }))")][-1] == 'Mappa', 'F «Mappa» nel + (Crea)')
    cap = pg.evaluate("""() => ['crea una mappa concettuale sul ciclo di Krebs', 'fammi una mappa su elasticity of demand', 'apri la mappa del libro', 'nuovo appunto su glicolisi']
      .map(f => JSON.stringify(Locale.capisci(f)))""")
    ok('"tipo":"mappa","titolo":"Ciclo di Krebs"' in cap[0] and '"titolo":"Elasticity of demand"' in cap[1] and '"mappa"' not in cap[2] and '"appunto"' in cap[3],
       'F l’assistente locale capisce «crea una mappa su …», non «mappa del libro», e gli appunti restano appunti (%s)' % cap)

    # G: movimento ridotto
    pg.emulate_media(reduced_motion='reduce')
    pg.click('.appunto-barra button[aria-label="Lettura"]'); pg.wait_for_selector('.appunto-anteprima .mp-blocco .mp-nodo')   # di nuovo in Lettura
    premi(pg, '.appunto-anteprima .mp-blocco >> nth=0'); pg.locator('.lungo-voce', has_text='Sposta').first.click(); pg.wait_for_selector('.mp-sposta')
    ok(pg.evaluate("getComputedStyle(document.querySelector('.mp-sposta .mp-nodo')).animationName") == 'none', 'G con movimento ridotto la mappa da spostare non vibra')
    pg.keyboard.press('Escape')
    ok(not perr, 'G nessun errore JS (%s)' % perr[:2])
    b.close()

print('\nMappe negli Appunti: %s' % ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
