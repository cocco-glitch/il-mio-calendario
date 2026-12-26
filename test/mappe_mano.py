"""Mappe concettuali sul foglio a mano (14/12/2026, richiesta dell'utente). 0 token, tutto locale.
La mappa vera a tutta larghezza sopra il foglio; la scrittura sotto scende «a blocco, senza deformazioni» per farle spazio; la sua
fascia è riservata (dentro non si scrive e non entra altro); tenuta premuta: lungo() con Sposta (si richiude nel primo rettangolo e
vibra), In cima, In fondo, Togli; ↶ annulla. I tagli passano sempre fra due righe, mai dentro un tratto.
- A ⋯ › Inserisci › Collega una mappa: entra fra la 2ª e la 3ª riga; le prime due restano, la terza scende esattamente dell'altezza della fascia.
- B una riga scritta attraverso la fascia perde solo la parte dentro; un gruppo spostato col lazo dentro la fascia ne esce in blocco.
- C tenuto premuto: 6 voci; «In cima al foglio»: tutte le righe scendono, nessuna si deforma.
- D Sposta: richiusa (1 rettangolo) e vibrante; Esc annulla; trascinata in fondo, le righe tornano dov'erano; ↶ la riporta in cima.
- E Togli dal foglio: la scrittura risale dov'era; miniatura delle pagine con la cornice; 0 errori JS.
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

def aspetta(pg, cond, ms=5000):
    attesa(lambda: pg.wait_for_function(cond, timeout=ms))

def premi(pg, sel):
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo') && performance.now() - lungoAppena > 620")
    pg.dispatch_event(sel, 'contextmenu'); pg.wait_for_selector('.lungo-voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")

SEME = """() => { const n = Date.now();
  Stato.salva({ id: 'mp-1', type: 'mappa', updatedAt: n, titolo: 'Potenziale d’azione', creato: '2026-12-14', legami: [],
    nodi: [{ id: 'n1', t: 'Potenziale d’azione', padre: null }, { id: 'n2', t: 'Depolarizzazione', padre: 'n1' }, { id: 'n3', t: 'Ripolarizzazione', padre: 'n1' },
           { id: 'n4', t: 'Canali Na+', padre: 'n2', rel: 'si apre con' }] });
  const riga = y => codTratto('#1f2a44', 3, 'p', [[100, y, .5], [300, y + 6, .5], [600, y, .5]]);
  Stato.salva({ id: 'ap-m', type: 'appunto', updatedAt: n, titolo: 'Fisiologia a mano', creato: '2026-12-14', testo: '',
    mano: { t: [riga(100), riga(300), riga(600), codTratto('#1f2a44', 3, 'p', [[700, 480, .5], [720, 520, .5], [700, 560, .5]])], h: 1414, sf: 'righe' } });   // una lettera alta proprio dove guardi
  vai('appunti'); apriAppunto(Stato.prendi('ap-m')); }"""
DATI = "() => { const m = Stato.prendi('ap-m').mano; return { y: m.t.map(s => decodTratto(s).p.map(q => q[1])), mp: m.mp || [], h: m.h }; }"
SALVATO = "() => JSON.stringify(Stato.prendi('ap-m').mano.mp || []) !== %r"
EV = '''([pts]) => { const c = document.querySelector('.mano-vivo'), r = c.getBoundingClientRect(), s = c.clientWidth / 1000, st = document.querySelector('.mano-foglio').scrollTop;
  const e = (n, x, y) => c.dispatchEvent(new PointerEvent(n, { pointerId: 9, pointerType: 'pen', pressure: .6, clientX: r.left + x * s, clientY: r.top + y * s - st, bubbles: true, cancelable: true }));
  e('pointerdown', pts[0][0], pts[0][1]); pts.slice(1).forEach(q => e('pointermove', q[0], q[1])); const l = pts[pts.length - 1]; e('pointerup', l[0], l[1]); }'''

def leggi(pg, prima=None):
    if prima is not None: aspetta(pg, SALVATO % prima)
    return pg.evaluate(DATI)

def righe(d):
    """Le tre righe di partenza: per ciascuna, lo spostamento comune e se è rimasta identica (tutti i punti spostati dello stesso dy)."""
    out = []
    for ys, y0 in zip(d['y'][:3], (100, 300, 600)):
        base = [y0, y0 + 6, y0]
        dys = [round(a - b, 3) for a, b in zip(ys, base)]
        out.append((dys[0], len(set(dys)) == 1))
    return out

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', has_touch=True)
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar'); pg.evaluate('() => disegnoMano()')
    pg.evaluate(SEME); pg.wait_for_selector('.mano-vivo')
    pg.evaluate("() => { const f = document.querySelector('.mano-foglio'); f.scrollTop = 0; }")

    # A: Collega una mappa dal ⋯ del foglio
    pg.locator('.mano-barra > .tendina-btn').click()
    pg.locator('.tendina-menu button', has_text='Collega una mappa').click(); pg.wait_for_selector('.dialogo')
    pg.locator('.dialogo .btn', has_text='Potenziale').click()
    pg.wait_for_selector('.mano-mappa .mp-nodo')
    d = leggi(pg, '[]'); r = righe(d); mp = d['mp']
    alta = d['y'][3]
    ok(len(mp) == 1 and 308 < mp[0]['y'] < 592 and mp[0]['h'] > 80 and not any(mp[0]['y'] < y < mp[0]['y'] + mp[0]['h'] for y in alta),
       'A la mappa entra fra la 2ª e la 3ª riga, mai dentro un tratto: la lettera alta resta intera fuori dalla fascia (%s, %s)' % (mp, alta))
    ok(r[0] == (0, True) and r[1] == (0, True), 'A le righe sopra restano dov’erano (%s)' % r[:2])
    ok(mp and r[2][1] and abs(r[2][0] - mp[0]['h']) < .01, 'A la riga sotto scende esattamente dell’altezza della fascia, intera (%s, h %s)' % (r[2], mp and mp[0]['h']))
    n = pg.eval_on_selector('.mano-mappa', 'e => e.querySelectorAll(".mp-nodo").length')
    geo = pg.evaluate("() => { const e = document.querySelector('.mano-mappa'), v = document.querySelector('.mano-vivo'); return { top: e.offsetTop, w: e.offsetWidth, s: v.clientWidth / 1000 }; }")
    ok(n == 4 and abs(geo['top'] - mp[0]['y'] * geo['s']) < 2 and abs(geo['w'] - 920 * geo['s']) < 2, 'A la mappa vera (4 rettangoli) occupa la sua fascia a tutta larghezza (%s, %s)' % (n, geo))
    alto = pg.evaluate("() => { const e = document.querySelector('.mano-mappa'), n = [...e.querySelectorAll('.mp-nodo')].map(x => x.getBoundingClientRect()); return (Math.max(...n.map(r => r.bottom)) - Math.min(...n.map(r => r.top))) / (document.querySelector('.mano-vivo').clientWidth / 1000); }")
    ok(mp and 0 <= mp[0]['h'] - alto <= 40 + 2, 'A la fascia è alta quanto la mappa, più i margini (%.0f su %s)' % (alto, mp and mp[0]['h']))
    leggibile = pg.eval_on_selector('.mano-mappa .mp-nodo', 'e => e.getBoundingClientRect().height')
    ok(leggibile >= 24, 'A a 360 px i rettangoli restano leggibili (%.0f px di altezza)' % leggibile)

    # B: dentro la fascia non si scrive; il lazo non ci lascia niente
    fy0, fy1 = mp[0]['y'], mp[0]['y'] + mp[0]['h']
    prima = str(len(d['y']))
    pg.evaluate(EV, [[[800, fy0 - 60 + (fy1 - fy0 + 120) * i / 30] for i in range(31)]])   # una riga verticale che attraversa la fascia
    aspetta(pg, "() => Stato.prendi('ap-m').mano.t.length > 4")
    d = leggi(pg); dentro = [y for ys in d['y'][4:] for y in ys if fy0 < y < fy1]
    ok(len(d['y']) > 4 and not dentro, 'B una riga scritta attraverso la fascia perde solo la parte dentro (%d pezzi, %d punti dentro)' % (len(d['y']) - 4, len(dentro)))
    pg.click('.mano-barra button[aria-label^="Lazo"]')
    pg.evaluate(EV, [[[60, 60], [700, 60], [700, 140], [60, 140], [60, 62]]]); pg.wait_for_selector('.mano-azioni:not([hidden])')
    pg.evaluate(EV, [[[300, 100], [300, (fy0 + fy1) / 2 - 100], [300, (fy0 + fy1) / 2 - 20]]])
    aspetta(pg, "() => decodTratto(Stato.prendi('ap-m').mano.t[0]).p[0][1] !== 100")
    d = leggi(pg); r0 = d['y'][0]
    ok(not any(fy0 - 1 < y < fy1 + 1 for y in r0) and len(set(round(a - b, 3) for a, b in zip(r0, [100, 106, 100]))) == 1,
       'B la riga trascinata col lazo dentro la fascia ne esce intera (%s; fascia %d-%d)' % ([round(y) for y in r0], fy0, fy1))
    pg.click('.mano-barra button[aria-label="Annulla"]'); aspetta(pg, "() => decodTratto(Stato.prendi('ap-m').mano.t[0]).p[0][1] === 100")
    ok(leggi(pg)['y'][0] == [100, 106, 100], 'B ↶ annulla lo spostamento col lazo')
    pg.click('.mano-barra button[aria-label^="Penna"]')

    # C: tenuto premuto e «In cima al foglio»
    premi(pg, '.mano-mappa')
    vv = pg.eval_on_selector_all('.lungo-voce', 'v => v.map(x => x.querySelector(".lungo-t").textContent)')
    ok(vv == ['Apri la mappa', 'Sposta', 'In cima al foglio', 'In fondo al foglio', 'Riporta in un appunto', 'Togli dal foglio'], 'C tenuto premuto: 6 voci (%s)' % vv)
    s0 = pg.evaluate("() => JSON.stringify(Stato.prendi('ap-m').mano.mp)")
    pg.locator('.lungo-voce', has_text='In cima').click()
    d = leggi(pg, s0); r = righe(d); h = d['mp'][0]['h']
    ok(d['mp'][0]['y'] == 0 and all(x[1] and abs(x[0] - h) < .01 for x in r), 'C in cima: tutte le righe scendono della fascia, intere (%s, h %s)' % (r, h))

    # D: Sposta (richiusa e vibrante), Esc, trascinata in fondo, ↶
    premi(pg, '.mano-mappa'); pg.locator('.lungo-voce', has_text='Sposta').first.click(); pg.wait_for_selector('.mano-mappa.mp-sposta')
    st = pg.evaluate("() => { const e = document.querySelector('.mano-mappa.mp-sposta'); return { n: e.querySelectorAll('.mp-nodo').length, vibra: document.getAnimations().some(a => a.animationName === 'mpVibra'), posto: !!document.querySelector('.mano-posto'), linea: !!document.querySelector('.mano-linea') }; }")
    ok(st == {'n': 1, 'vibra': True, 'posto': True, 'linea': True}, 'D Sposta: richiusa nel primo rettangolo, vibra, posto e linea d’arrivo (%s)' % st)
    pg.keyboard.press('Escape'); pg.wait_for_selector('.mano-mappa:not(.mp-sposta) .mp-nodo >> nth=3')
    ok(leggi(pg)['mp'][0]['y'] == 0, 'D Esc annulla: la mappa resta in cima')
    s0 = pg.evaluate("() => JSON.stringify(Stato.prendi('ap-m').mano.mp)")
    premi(pg, '.mano-mappa'); pg.locator('.lungo-voce', has_text='Sposta').first.click(); pg.wait_for_selector('.mano-mappa.mp-sposta')
    sc = geo['s']; meta = (600 + h + 60) * sc
    pg.evaluate("""([dy]) => { const e = document.querySelector('.mano-mappa.mp-sposta'), r = e.getBoundingClientRect(), x = r.left + 20, y = r.top + 10;
      const ev = (n, yy) => e.dispatchEvent(new PointerEvent(n, { pointerId: 5, pointerType: 'touch', clientX: x, clientY: yy, bubbles: true }));
      ev('pointerdown', y); for (let i = 1; i <= 10; i++) ev('pointermove', y + dy * i / 10); ev('pointerup', y + dy); }""", [meta])
    d = leggi(pg, s0); r = righe(d)
    ok(d['mp'] and d['mp'][0]['y'] > 600 and r == [(0, True)] * 3, 'D trascinata in fondo: le righe tornano dov’erano, intere (%s, mappa a y %s)' % (r, d['mp'] and d['mp'][0]['y']))
    s0 = pg.evaluate("() => JSON.stringify(Stato.prendi('ap-m').mano.mp)")
    pg.click('.mano-barra button[aria-label="Annulla"]')
    d = leggi(pg, s0)
    ok(d['mp'] and d['mp'][0]['y'] == 0, '↶ riporta la mappa in cima (%s)' % d['mp'])

    # E0 allineamento: esportazione con la mappa disegnata; «Leggi la mia scrittura» lascia la mappa collegata nel testo
    px = pg.evaluate("""() => new Promise(ok => { const m = Stato.prendi('ap-m').mano, b = m.mp[0], img = new Image();
      img.onload = () => { const c = document.createElement('canvas'); c.width = 1000; c.height = img.height; const g = c.getContext('2d'); g.drawImage(img, 0, 0);
        const d = g.getImageData(500, b.y + 20, 440, b.h - 40).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 200) n++; ok(n); };
      img.src = immagineMano(m, 1000); })""")
    ok(px > 300, 'E l’esportazione del foglio disegna la mappa (rettangoli e curve) dentro la fascia (%d punti scuri nella metà destra)' % px)
    pg.evaluate("async () => { window.__visto = null; await caricaChunk('mano-editor.js', () => typeof leggiImmagine !== 'undefined'); leggiImmagine = async (_p, img) => { window.__visto = img; return 'Riga letta a mano'; }; }")
    pg.locator('.mano-barra > .tendina-btn').click(); pg.locator('.tendina-menu button', has_text='Leggi la mia scrittura').first.click()
    pg.locator('button', has_text='Aggiungi al testo').click()
    aspetta(pg, "() => (Stato.prendi('ap-m').testo || '').includes('Riga letta')")
    tx = pg.evaluate("() => Stato.prendi('ap-m').testo")
    ok('Riga letta a mano' in tx and '[[🗺 Potenziale d’azione]]' in tx, 'E «Leggi la mia scrittura»: il testo letto e la mappa collegata nel testo (%r)' % tx)
    vis = pg.evaluate("""() => new Promise(ok => { const b = Stato.prendi('ap-m').mano.mp[0], img = new Image();
      img.onload = () => { const c = document.createElement('canvas'), s = img.width / 1000; c.width = img.width; c.height = img.height; const g = c.getContext('2d'); g.drawImage(img, 0, 0);
        const d = g.getImageData(60 * s, (b.y + 12) * s, 880 * s, (b.h - 24) * s).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 200) n++; ok(n); };
      img.src = window.__visto; })""")
    ok(vis == 0, 'E all’AI arriva la pagina senza i rettangoli della mappa, che resta collegata a parte (%d punti scuri nella fascia)' % vis)

    # E: Togli dal foglio, miniatura delle pagine, errori
    s0 = pg.evaluate("() => JSON.stringify(Stato.prendi('ap-m').mano.mp)")
    pg.evaluate("() => { const m = Stato.prendi('ap-m').mano; window.__img = immagineMano(m, 300).length; }")
    ok(pg.evaluate('window.__img') > 1000, 'E la miniatura del foglio si disegna con la cornice della mappa')
    premi(pg, '.mano-mappa'); pg.locator('.lungo-voce', has_text='Togli').click()
    d = leggi(pg, s0); r = righe(d)
    ok(not d['mp'] and r == [(0, True)] * 3 and not pg.query_selector('.mano-mappa'), 'E Togli dal foglio: la scrittura risale dov’era (%s)' % r)
    ok(not perr, 'E nessun errore JS (%s)' % perr[:3])

    # F allineamento: il backup conta le mappe col loro nome; chi ha solo mappe non vede «Inizia in 3 passi» in Oggi
    rie = pg.evaluate("() => caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.riepilogo([Stato.prendi('mp-1')]))")
    ok('1 mappa' in rie and 'altri' not in rie, 'F il riepilogo del backup nomina la mappa (%r)' % rie)
    c2 = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); p2 = c2.new_page()
    p2.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); p2.wait_for_selector('.tabbar'); p2.evaluate('() => disegnoMano()')
    ok(p2.locator('.inizia-3').count() == 1 and p2.locator('.og-riepilogo').count() == 0, 'F senza dati Oggi mostra la guida di benvenuto al posto delle tessere (controllo di partenza)')
    p2.evaluate("() => { Stato.salva({ id: 'mp-9', type: 'mappa', updatedAt: Date.now(), titolo: 'Sola', creato: '2026-12-14', legami: [], nodi: [{ id: 'n1', t: 'Sola', padre: null }] }); vai('oggi'); }")
    p2.wait_for_selector('.oggi-testa')
    ok(p2.locator('.inizia-3').count() == 0 and p2.locator('.og-riepilogo').count() == 1, 'F con una sola mappa salvata, Oggi non la tratta come «nessun dato»: pagina normale, senza guida (19/12)')
    c2.close()
    b.close()

print('Mappe sul foglio a mano: ' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
if err: raise SystemExit(1)
