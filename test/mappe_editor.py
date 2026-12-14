"""Mappe concettuali, blocco 1 (14/12/2026): modello ed editor (chunk mappe.js). 0 token, tutto locale.
Scheda: docs/scouting/2026-12-14-mappe-concettuali.md. La mappa la costruisce lo studente: rettangoli da sinistra a destra,
linee curve, rami che si aprono e chiudono, «+» sul rettangolo scelto, tenuto premuto = lungo(), zoom a due dita, annulla.
- A modello (puro): rami in ordine, «accanto» dopo il fratello, elimina col sottoalbero e i collegamenti, collegamento che si toglie,
    ramo chiuso che nasconde i discendenti, disposizione senza sovrapposizioni e con la colonna allargata dalla frase del legame;
    esempi da due materie (fisiologia in italiano, economics in inglese).
- B editor a 360 px: «Nuova mappa» dal tocco prolungato di Appunti; si scrive, Tab = ramo, Maiusc+Tab = accanto, Invio chiude;
    record 'mappa' salvato col titolo della radice; una mappa vuota non si salva; riaperta torna uguale.
- C annulla (pulsante e Ctrl+Z), ramo chiuso col numero dei nascosti, tenuto premuto con ≤ 6 voci ed «Elimina» in fondo e in rosso,
    con conferma; frase del legame e collegamento trasversale disegnati.
- D vista: due dita ingrandiscono, Ctrl+rotella pure; «Rimetti in vista» non scende sotto il 75%; nessuno scorrimento orizzontale.
- E tutorial in ELENCO col selettore che esiste; Esc chiude e salva; nessun errore JS.
Servizi simulati: nessuno."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MODELLO = """() => {
  const M = MappaModello, out = {};
  // fisiologia (IT)
  const a = M.nuova('Potenziale d’azione'), r = M.radice(a).id;
  const dep = M.aggiungi(a, r); dep.t = 'Depolarizzazione';
  const rip = M.aggiungi(a, r); rip.t = 'Ripolarizzazione';
  const mezzo = M.accanto(a, dep.id); mezzo.t = 'Picco';
  const na = M.aggiungi(a, dep.id); na.t = 'Canali Na+';
  out.ordine = M.figli(a, r).map(n => n.t);
  out.accantoRadice = M.accanto(a, r).padre === r;
  out.legame = [M.collega(a, na.id, rip.id), a.legami.length, M.collega(a, rip.id, na.id), a.legami.length, M.collega(a, dep.id, na.id), M.collega(a, na.id, na.id)];
  M.collega(a, na.id, rip.id);
  dep.chiuso = 1; out.chiuso = M.visibili(a).map(n => n.t).includes('Canali Na+');
  out.riapre = (M.aggiungi(a, dep.id), !dep.chiuso);
  out.elimina = [M.elimina(a, dep.id), a.nodi.some(n => n.t === 'Canali Na+'), a.legami.length, M.elimina(a, r)];
  // economics (EN): disposizione
  const b = M.nuova('Fiscal policy'), rb = M.radice(b).id, sp = M.aggiungi(b, rb), tx = M.aggiungi(b, rb), de = M.aggiungi(b, sp.id), mu = M.aggiungi(b, sp.id);
  sp.t = 'Government spending'; tx.t = 'Taxation'; de.t = 'Budget deficit'; mu.t = 'Multiplier';
  const dim = id => ({ w: 100 + (id.length * 7) % 40, h: id === sp.id ? 80 : 44 });
  const p = M.disponi(b, dim), box = [...p.entries()];
  out.sovrap = box.some(([i, x]) => box.some(([j, y]) => i < j && x.x < y.x + y.w && y.x < x.x + x.w && x.y < y.y + y.h && y.y < x.y + x.h));
  out.colonne = [p.get(rb).x, p.get(sp.id).x === p.get(tx.id).x, p.get(de.id).x > p.get(sp.id).x + p.get(sp.id).w];
  const c = p.get(sp.id), f1 = p.get(de.id), f2 = p.get(mu.id);
  out.centro = Math.abs((c.y + c.h / 2) - ((f1.y + f1.h / 2 + f2.y + f2.h / 2) / 2)) < 0.5;
  const x0 = p.get(de.id).x; mu.rel = 'is amplified by a large multiplier'; out.largo = M.disponi(b, dim).get(de.id).x > x0;
  out.vuota = [M.vuota(M.nuova('')), M.vuota(b)];
  out.curva = M.curva({ x: 0, y: 0, w: 10, h: 10 }, { x: 50, y: 40, w: 10, h: 10 });
  return out; }"""

def nodo(pg, testo): return pg.locator('.mp-nodo', has_text=testo).first

SCRITTO = "() => !document.querySelector('.mp-t[contenteditable=\"plaintext-only\"], .mp-t[contenteditable=\"true\"]')"

def premi(pg, sel):
    """Tasto destro = tenuto premuto; lungo() ignora un secondo menu entro 600 ms dal primo (08-lungo.ts)."""
    pg.wait_for_function("() => !document.querySelector('.lungo-sfondo') && performance.now() - lungoAppena > 620")
    pg.dispatch_event(sel, 'contextmenu'); menu(pg)

def menu(pg):
    pg.wait_for_selector('.lungo-voce')
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")   # lungo() ignora i click nei 500 ms dopo l'apertura (08-lungo.ts)

def aspetta(pg, cond, ms=3000):
    """Attende una condizione; se non arriva, prosegue e il controllo che segue fallisce col suo messaggio."""
    try: pg.wait_for_function(cond, timeout=ms)
    except Exception: pass

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', has_touch=True)
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => caricaChunk('mappe.js', () => typeof Mappe !== 'undefined')")
    m = pg.evaluate(MODELLO)
    ok(m['ordine'] == ['Depolarizzazione', 'Picco', 'Ripolarizzazione'] and m['accantoRadice'], 'A ramo in fondo, «accanto» subito dopo il fratello, accanto alla radice = ramo (%s)' % m['ordine'])
    ok(m['legame'] == [True, 1, False, 0, None, None], 'A collegamento creato, tolto nell’altro verso, rifiutato fra padre e figlio e su sé stesso (%s)' % m['legame'])
    ok(not m['chiuso'] and m['riapre'], 'A un ramo chiuso nasconde i discendenti e si riapre quando gli si aggiunge un figlio')
    ok(m['elimina'] == [3, False, 0, 0], 'A elimina il nodo col sottoalbero e i collegamenti; la radice resta (%s)' % m['elimina'])
    ok(not m['sovrap'] and m['colonne'] == [0, True, True] and m['centro'], 'A disposizione da sinistra a destra: nessuna sovrapposizione, una colonna per livello, padre al centro dei figli (%s)' % m['colonne'])
    ok(m['largo'], 'A la frase del legame allarga la colonna dopo (la curva ha spazio per il testo)')
    ok(m['vuota'] == [True, False] and m['curva'] == 'M10 5C30 5 30 45 50 45', 'A mappa vuota riconosciuta; curva orizzontale ai due capi (%s)' % m['curva'])

    # B: dal tocco prolungato di Appunti
    pg.evaluate("() => vai('appunti')")
    premi(pg, '.tabbar button[aria-current="page"]')
    pg.locator('.lungo-voce', has_text='Nuova mappa').click(); pg.wait_for_selector('.mp-radice')
    pg.keyboard.press('Escape'); pg.wait_for_function(SCRITTO)   # Esc mentre scrive: chiude la scrittura
    ok(pg.locator('.mp').count() == 1, 'B Esc mentre si scrive chiude solo la scrittura')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.mp', state='detached')
    ok(pg.locator('.mp').count() == 0 and pg.evaluate("Stato.tutti('mappa').length") == 0, 'B una mappa nuova lasciata vuota non si salva')
    pg.evaluate("() => apriMappa()"); pg.wait_for_selector('.mp-radice')
    pg.keyboard.type('Potenziale d’azione'); pg.keyboard.press('Tab'); pg.keyboard.type('Depolarizzazione')
    pg.keyboard.press('Shift+Tab'); pg.keyboard.type('Ripolarizzazione'); pg.keyboard.press('Shift+Tab'); pg.keyboard.type('Periodo refrattario')
    pg.keyboard.press('Enter')
    nodo(pg, 'Depolarizzazione').click(); pg.keyboard.press('Tab'); pg.keyboard.type('Canali Na+'); pg.keyboard.press('Enter')
    aspetta(pg, "() => (Stato.tutti('mappa')[0]?.nodi || []).some(n => n.t === 'Canali Na+')")   # salvataggio dopo 500 ms
    rec = pg.evaluate("Stato.tutti('mappa').map(m => [m.titolo, m.nodi.map(n => n.t), m.nodi.filter(n => n.padre === m.nodi[0].id).length])")
    ok(len(rec) == 1 and rec[0][0] == 'Potenziale d’azione' and rec[0][1] == ['Potenziale d’azione', 'Depolarizzazione', 'Ripolarizzazione', 'Periodo refrattario', 'Canali Na+'] and rec[0][2] == 3,
       'B record mappa salvato: titolo dalla radice, 3 rami e 1 sotto-ramo in ordine (%s)' % rec)
    ok(pg.locator('.mp-linea').count() == 4 and pg.locator('.mp-foglio-titolo, .mp .foglio-titolo').inner_text() == 'Potenziale d’azione', 'B 4 linee curve; il titolo del foglio è la radice')

    # C: scelto con «+», annulla, ramo chiuso
    nodo(pg, 'Ripolarizzazione').click(); pg.keyboard.press('Enter')
    ok(pg.locator('.mp-nodo.scelto .mp-piu').count() == 1, 'C il rettangolo scelto mostra il «+»')
    pg.locator('.mp-nodo.scelto .mp-piu').click(); pg.keyboard.type('Canali K+'); pg.keyboard.press('Enter')
    ok(nodo(pg, 'Canali K+').count() == 1, 'C il «+» aggiunge un ramo e lo apre in scrittura')
    pg.locator('.mp button[aria-label="Annulla"]').click()
    ok(pg.locator('.mp-nodo').count() == 5, 'C Annulla toglie in un passo il ramo nuovo col suo testo (%d concetti)' % pg.locator('.mp-nodo').count())
    nodo(pg, 'Ripolarizzazione').click(); pg.keyboard.press('Enter'); pg.locator('.mp-nodo.scelto .mp-piu').click(); pg.keyboard.press('Enter')
    ok(pg.locator('.mp-nodo').count() == 5, 'C un ramo nuovo lasciato vuoto sparisce')
    giro = nodo(pg, 'Depolarizzazione').locator('.mp-giro'); giro.click()
    ok(nodo(pg, 'Canali Na+').count() == 0 and nodo(pg, 'Depolarizzazione').locator('.mp-giro').inner_text().strip() == '1'
       and nodo(pg, 'Depolarizzazione').locator('.mp-giro').get_attribute('aria-expanded') == 'false', 'C il ramo chiuso nasconde il figlio e mostra quanti sono')
    pg.keyboard.press('Control+z')
    ok(nodo(pg, 'Canali Na+').count() == 1, 'C Ctrl+Z riapre il ramo')

    # C: tenuto premuto
    premi(pg, '.mp-nodo:has-text("Periodo refrattario")')
    voci = pg.eval_on_selector_all('.lungo-voce', 'v => v.map(x => [x.querySelector(".lungo-t").textContent, x.classList.contains("pericolo")])')
    ok(len(voci) <= 6 and [v[0] for v in voci] == ['Chiedi alla mascotte', 'Aggiungi accanto', 'Frase del legame', 'Collega a…', 'Riporta in un appunto', 'Elimina'] and voci[-1][1] and not any(v[1] for v in voci[:-1]),
       'C tenuto premuto: 6 voci (il massimo), «Riporta in un appunto» dal blocco 2, «Elimina» in fondo e in rosso (%s)' % [v[0] for v in voci])
    pg.locator('.lungo-voce', has_text='Elimina').click(); pg.wait_for_selector('.dialogo')
    pg.locator('.dialogo button', has_text='Annulla').click(); pg.wait_for_selector('.dialogo', state='detached')
    ok(nodo(pg, 'Periodo refrattario').count() == 1, 'C «Elimina» chiede conferma: Annulla lascia il concetto')
    premi(pg, '.mp-nodo:has-text("Canali Na+")'); pg.locator('.lungo-voce', has_text='Frase del legame').click()
    pg.wait_for_selector('.dialogo input'); pg.fill('.dialogo input', 'si apre con'); pg.locator('.dialogo button', has_text='Salva').click(); pg.wait_for_selector('.dialogo', state='detached')
    ok(pg.locator('.mp-rel', has_text='si apre con').count() == 1, 'C la frase del legame sta sulla curva')
    premi(pg, '.mp-nodo:has-text("Canali Na+")'); pg.locator('.lungo-voce', has_text='Collega a').click()
    aspetta(pg, "() => !!document.querySelector('.mp-tela.mp-collega')")   # la voce parte 60 ms dopo il tocco (08-lungo.ts)
    ok(pg.locator('.mp-tela.mp-collega').count() == 1, 'C «Collega a…» chiede di toccare il secondo concetto')
    nodo(pg, 'Periodo refrattario').click(); pg.wait_for_selector('.dialogo input'); pg.locator('.dialogo button', has_text='Salva').click()
    aspetta(pg, "() => Stato.tutti('mappa')[0].legami.length === 1")
    ok(pg.locator('.mp-trasv').count() == 1 and pg.evaluate("Stato.tutti('mappa')[0].legami.length") == 1, 'C collegamento trasversale tratteggiato e salvato')

    # D: vista
    sc = lambda: pg.evaluate("+(/scale\\(([\\d.]+)\\)/.exec(document.querySelector('.mp-piano').style.transform) || [0, 1])[1]")
    s0 = sc()
    pg.evaluate("""() => { const t = document.querySelector('.mp-tela'), r = t.getBoundingClientRect(), ev = (tipo, id, x, y) => t.dispatchEvent(new PointerEvent(tipo, { pointerId: id, clientX: r.left + x, clientY: r.top + y, bubbles: true, isPrimary: id === 1 }));
      ev('pointerdown', 1, 150, 300); ev('pointerdown', 2, 210, 300); ev('pointermove', 1, 120, 300); ev('pointermove', 2, 240, 300); ev('pointerup', 1, 120, 300); ev('pointerup', 2, 240, 300); }""")
    s1 = sc()
    ok(abs(s1 / s0 - 2) < 0.05, 'D due dita che si allontanano del doppio raddoppiano lo zoom (%.2f → %.2f)' % (s0, s1))
    pg.mouse.move(180, 400); pg.keyboard.down('Control'); pg.mouse.wheel(0, 300); pg.keyboard.up('Control')
    aspetta(pg, "() => +(/scale\\(([\\d.]+)\\)/.exec(document.querySelector('.mp-piano').style.transform) || [0, 1])[1] < %f" % s1)
    ok(sc() < s1, 'D Ctrl + rotella rimpicciolisce (%.2f)' % sc())
    pg.locator('.mp-vista').click()
    ok(0.75 <= sc() <= 1 and pg.evaluate("document.documentElement.scrollWidth") <= 360, 'D «Rimetti in vista» tra 75%% e 100%%, nessuno scorrimento orizzontale (%.2f)' % sc())
    piccoli = pg.evaluate("[...document.querySelectorAll('.mp .foglio-testa button, .mp-vista')].filter(b => b.offsetParent && b.getBoundingClientRect().height < 44).length")
    ok(piccoli == 0, 'D pulsanti della testata e «Rimetti in vista» alti almeno 44 px')

    # E: tutorial, chiusura e riapertura
    src = open(os.path.join(QUI, '..', 'src', 'su-richiesta', '07-aiuti.ts'), encoding='utf-8').read()
    voce = src.split("id: 'mappe'")[1].split('}')[0] if "id: 'mappe'" in src else ''
    sel = voce.split("sel: '")[1].split("'")[0] if "sel: '" in voce else ''
    ok(sel and pg.locator(sel).count() == 1 and 'Tieni premuto' in voce, 'E voce tutorial «mappe» in ELENCO, col selettore presente nell’editor (%s)' % sel)
    pg.keyboard.press('Escape'); pg.wait_for_selector('.mp', state='detached')
    ok(pg.locator('.mp').count() == 0, 'E Esc chiude l’editor')
    pg.evaluate("() => apriMappa(Stato.tutti('mappa')[0].id)"); pg.wait_for_selector('.mp-radice')
    ok(pg.locator('.mp-nodo').count() == 5 and pg.locator('.mp-trasv').count() == 1 and pg.locator('.mp-rel').count() == 1, 'E riaperta, la mappa torna uguale (5 concetti, legame e frase: %s)' % [pg.locator(x).count() for x in ('.mp-nodo', '.mp-trasv', '.mp-rel')])
    ok(not perr, 'E nessun errore JS (%s)' % perr[:2])
    b.close()

print('\nMappe editor: %s' % ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
