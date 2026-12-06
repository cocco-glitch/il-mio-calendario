"""06/12/2026 · Regola ⭐ dei tasti multifunzione: tenuto premuto (qui: tasto destro = evento contextmenu, già gestito da lungo())
un tasto con più funzioni apre le sue scorciatoie. Interventi 1–6 nell'ordine dell'utente:
1 voce evento · 2 voce promemoria · 4 «+» Nuovo · 3 libro in Biblioteca · 5 appunto in vista elenco · 6 giorno del mese.
Per ogni menu: voci attese, al massimo 6, quelle pericolose in fondo e in rosso, il tocco normale invariato, l'effetto delle scorciatoie.
Uso: PYTHONPATH=test python3 test/tasti_lunghi.py   (stampa «TUTTO OK» se verde)"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
FAIL = []
def ok(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: FAIL.append(msg)

SEME = """() => { const d = new Date(), g = ymd(d), g1 = ymd(piuGiorni(d, 1));   // eventi da domani: l'agenda di oggi può nascondere quelli già passati
  Stato.salva({ id: 'ev-uno', type: 'evento', updatedAt: 0, titolo: 'Ricevimento', inizio: g1 + 'T10:00', fine: g1 + 'T11:00' });
  Stato.salva({ id: 'ev-serie', type: 'evento', updatedAt: 0, titolo: 'Palestra', inizio: g1 + 'T18:00', fine: g1 + 'T19:00', rrule: { freq: 'W', interval: 1 } });
  Stato.salva({ id: 'tk-1', type: 'task', updatedAt: 0, titolo: 'Comprare il libro', fatto: false, priorita: 0, scadenza: g + 'T12:00' });
  Stato.salva({ id: 'bk-1', type: 'libro', updatedAt: 0, nome: 'Campbell Biologia', materia: 'Biologia', cartella: 'Biologia', preferito: false, pdf: [{ nome: 'Campbell.pdf', id: 'drv-bk-1', pagine: 120 }], fonte: 'auto', mappa: null }, true);
  Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 1, titolo: 'Mitocondri', testo: 'Il mitocondrio produce ATP.', creato: g }, true); }"""

def menu(pg, loc):
    """Tasto destro sull'elemento → testi delle voci del menu lungo, classi pericolo."""
    # lungo() ignora un secondo tocco prolungato entro 600 ms dal precedente (è lo stesso gesto): si aspetta come farebbe una persona
    pg.wait_for_function("() => performance.now() - lungoAppena > 650")
    loc.click(button='right')
    pg.wait_for_selector('.lungo-menu .lungo-voce')
    # lungo() ignora i click nei 500 ms dopo l'apertura (sono il rilascio del dito): si tocca una voce come farebbe una persona, dopo
    pg.wait_for_function("() => performance.now() - lungoAppena > 520")
    return pg.evaluate("""() => Array.from(document.querySelectorAll('.lungo-menu .lungo-voce')).map(b => [b.querySelector('.lungo-t').textContent, b.classList.contains('pericolo')])""")

def regole(voci, nome):
    ok(len(voci) <= 6, nome + ': al massimo 6 voci (%d)' % len(voci))
    per = [i for i, v in enumerate(voci) if v[1]]
    ok(all(i >= len(voci) - len(per) for i in per), nome + ': le voci pericolose sono in fondo')

def scegli(pg, testo):
    pg.locator('.lungo-menu .lungo-voce', has_text=testo).first.click()
    pg.wait_for_selector('.lungo-sfondo', state='detached')

def chiudi_tutto(pg):
    pg.keyboard.press('Escape')
    pg.wait_for_function("() => !document.querySelector('dialog[open], .lungo-sfondo')")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, locale='it-IT'); chiudi_rete(ctx)
    pg = ctx.new_page(); errori = []
    pg.on('pageerror', lambda e: errori.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate(SEME)

    # 1. voce evento (agenda)
    pg.evaluate("() => { UI.vista = 'agenda'; UI.data = new Date(); vai('cal'); }"); pg.wait_for_selector('.agenda .voce-lista')
    riga = pg.locator('.agenda button.voce-lista', has_text='Ricevimento').first
    v = menu(pg, riga)
    ok([x[0] for x in v] == ['Modifica', 'Duplica', 'Elimina…'], '1 evento: Modifica · Duplica · Elimina… (%s)' % v); regole(v, '1 evento')
    n0 = pg.evaluate("() => Stato.tutti('evento').filter(e => e.titolo === 'Ricevimento').length")
    scegli(pg, 'Duplica'); pg.wait_for_selector('dialog.foglio[open], .foglio')
    ok(pg.evaluate("() => Stato.tutti('evento').filter(e => e.titolo === 'Ricevimento').length") == n0 + 1, '1 evento: «Duplica» crea una copia e la apre')
    chiudi_tutto(pg)
    v = menu(pg, pg.locator('.agenda button.voce-lista', has_text='Palestra').first)
    scegli(pg, 'Elimina…'); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    testi = pg.locator('dialog.dialogo-sfondo[open] button').all_inner_texts()
    ok('Solo questo evento' in testi and 'Tutta la serie' in testi, '1 evento: «Elimina…» su una serie chiede conferma, solo questo o tutta la serie (%s)' % testi)
    pg.locator('dialog.dialogo-sfondo[open] button', has_text='Solo questo evento').click()
    pg.wait_for_function("() => (Stato.prendi('ev-serie').exdate || []).length === 1")
    ok(True, '1 evento: «Solo questo evento» aggiunge l\'eccezione alla serie')
    pg.locator('.agenda button.voce-lista', has_text='Ricevimento').first.click(); pg.wait_for_selector('dialog.foglio[open], .foglio')
    ok(pg.locator('.foglio button', has_text='Elimina').count() >= 1, '1 evento: il tocco normale apre ancora l\'editor')
    chiudi_tutto(pg)

    # tocco prolungato vero (pointerdown touch tenuto) con un ridisegno a dito premuto: il menu resta vicino alla voce, non nell'angolo
    bx = pg.locator('.agenda button.voce-lista', has_text='Ricevimento').first.bounding_box()
    pg.evaluate("""([x, y]) => { document.elementFromPoint(x, y).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: x, clientY: y, pointerType: 'touch', isPrimary: true, button: 0 }));
      disegna(); }""", [bx['x'] + bx['width'] / 2, bx['y'] + bx['height'] / 2])
    pg.wait_for_selector('.lungo-menu')
    alto = pg.evaluate("() => parseFloat(document.querySelector('.lungo-menu').style.top)")
    ok(abs(alto - (bx['y'] + bx['height'] + 8)) < 2 or abs(alto + pg.evaluate("document.querySelector('.lungo-menu').offsetHeight") + 8 - bx['y']) < 2,
       '1 evento: tenuto premuto con un ridisegno in mezzo, il menu sta accanto alla voce (top %d, voce %d–%d)' % (alto, bx['y'], bx['y'] + bx['height']))
    chiudi_tutto(pg)

    # 2. voce promemoria
    pg.evaluate("() => vai('task')"); pg.wait_for_selector('.voce-lista.task')
    corpo = pg.locator('.voce-lista.task .voce-corpo', has_text='Comprare il libro').first
    v = menu(pg, corpo)
    ok([x[0] for x in v] == ['Segna fatto', 'Rimanda a domani', 'Modifica', 'Elimina…'], '2 promemoria: Segna fatto · Rimanda a domani · Modifica · Elimina… (%s)' % v); regole(v, '2 promemoria')
    scegli(pg, 'Rimanda a domani')
    ok(pg.evaluate("() => Stato.prendi('tk-1').scadenza === ymd(piuGiorni(oggi(), 1)) + 'T12:00'"), '2 promemoria: «Rimanda a domani» sposta la scadenza di un giorno, stessa ora')
    v = menu(pg, pg.locator('.voce-lista.task .voce-corpo', has_text='Comprare il libro').first)
    scegli(pg, 'Elimina…'); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    ok(pg.locator('dialog.dialogo-sfondo[open] button', has_text='Elimina').count() == 1, '2 promemoria: «Elimina…» chiede conferma')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')")
    ok(pg.evaluate("() => !!Stato.prendi('tk-1') && !Stato.prendi('tk-1').deleted"), '2 promemoria: annullando la conferma resta')

    # 4. «+» Nuovo (FAB): stesse voci del tocco normale
    pg.evaluate("() => { UI.vista = 'giorno'; vai('cal'); }"); pg.wait_for_selector('.fab')
    v = menu(pg, pg.locator('.fab'))
    ok([x[0] for x in v] == ['Evento', 'Promemoria', 'Nota', 'Appunto'], '4 «+»: Evento · Promemoria · Nota · Appunto (%s)' % v); regole(v, '4 «+»')
    scegli(pg, 'Promemoria'); pg.wait_for_selector('dialog.foglio[open], .foglio')
    tit = pg.locator('.foglio h2').first.inner_text().strip()
    ok(tit == 'Nuovo promemoria', '4 «+»: «Promemoria» apre l\'editor del promemoria («%s»)' % tit)
    chiudi_tutto(pg)
    pg.locator('.fab').click(); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    testi = [t.strip() for t in pg.locator('dialog.dialogo-sfondo[open] button').all_inner_texts()]
    ok(all(x in testi for x in ['Evento', 'Promemoria', 'Nota', 'Appunto']), '4 «+»: il tocco normale offre le stesse 4 scelte, una sola lista (%s)' % testi)
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')")

    # 3. libro in Biblioteca
    pg.evaluate("() => vai('biblioteca')"); pg.wait_for_selector('.bib-apri')
    v = menu(pg, pg.locator('.bib-apri', has_text='Campbell').first)
    # «Apri» non c'è: è il tocco normale (06/12, tolto per stare nel tetto di biblioteca-pagina.js)
    ok([x[0] for x in v] == ['Leggi', 'Indice', 'Aggiungi ai preferiti', 'Nel cestino…'], '3 libro: Leggi · Indice · Preferiti · Nel cestino… (%s)' % v); regole(v, '3 libro')
    scegli(pg, 'Aggiungi ai preferiti')
    pg.wait_for_function("() => Stato.prendi('bk-1').preferito === true")
    ok(True, '3 libro: «Aggiungi ai preferiti» lo segna')
    menu(pg, pg.locator('.bib-apri', has_text='Campbell').first); scegli(pg, 'Indice')
    pg.wait_for_selector('.bib-dettaglio [role=tab][aria-selected=true]')
    ok(pg.locator('.bib-dettaglio [role=tab][aria-selected=true]').inner_text().strip() == 'Indice', '3 libro: «Indice» apre il libro sulla sezione Indice')
    pg.evaluate("() => vai('biblioteca')")

    # 5. appunto in vista elenco (stesse voci della griglia)
    pg.evaluate("() => { UI.apVista = 'griglia'; vai('appunti'); }"); pg.wait_for_selector('.nota-tessera')
    vg = menu(pg, pg.locator('.nota-tessera', has_text='Mitocondri').first); chiudi_tutto(pg)
    pg.evaluate("() => { UI.apVista = 'elenco'; disegna(); }"); pg.wait_for_selector('button.voce-lista', state='attached')
    ve = menu(pg, pg.locator('button.voce-lista', has_text='Mitocondri').first)
    ok([x[0] for x in ve] == [x[0] for x in vg] and ve[0][0] == 'Apri', '5 appunto: in elenco le stesse voci della griglia (%s)' % ve); regole(ve, '5 appunto')
    chiudi_tutto(pg)

    # 6. giorno del mese
    pg.evaluate("() => { UI.vista = 'mese'; UI.data = new Date(); vai('cal'); }"); pg.wait_for_selector('.mese-cella.oggi')
    v = menu(pg, pg.locator('.mese-cella.oggi'))
    ok([x[0] for x in v] == ['Apri il giorno', 'Agenda da qui', 'Nuovo evento', 'Nuovo promemoria'], '6 giorno: Apri · Agenda da qui · Nuovo evento · Nuovo promemoria (%s)' % v); regole(v, '6 giorno')
    scegli(pg, 'Agenda da qui'); pg.wait_for_selector('.agenda')
    ok(pg.evaluate("() => UI.vista") == 'agenda', '6 giorno: «Agenda da qui» apre l\'agenda')

    # tastiera: Maiusc+F10 sul pulsante a fuoco apre lo stesso menu (contextmenu)
    pg.locator('.agenda button.voce-lista', has_text='Ricevimento').first.focus(); pg.keyboard.press('Shift+F10')
    try: pg.wait_for_selector('.lungo-menu', timeout=3000); tast = True
    except Exception: tast = False
    ok(tast, 'tastiera: Maiusc+F10 apre le scorciatoie')
    ok(not errori, 'nessun errore nella pagina (%s)' % errori[:2])
    b.close()
print('TUTTO OK' if not FAIL else 'ERRORI: %d' % len(FAIL))
for f in FAIL: print('  ' + f)
