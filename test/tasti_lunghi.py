"""06/12/2026 · Regola ⭐ dei tasti multifunzione: tenuto premuto (qui: tasto destro = evento contextmenu, già gestito da lungo())
un tasto con più funzioni apre le sue scorciatoie. Interventi 1–6 nell'ordine dell'utente:
1 voce evento · 2 voce promemoria · 4 «+» Nuovo (con Mappa dal 14/12) · 3 libro in Biblioteca · 5 appunto in vista elenco · 6 giorno del mese.
Allineamento 06/12 sera: 7 quiz creato (I miei quiz), anche dal ⋯ visibile della riga; 8 nota; 9 risultati di Cerca; 10 esame (Studio › Esami e Oggi).
Per ogni menu: voci attese, al massimo 6, quelle pericolose in fondo e in rosso, il tocco normale invariato, l'effetto delle scorciatoie.
Uso: PYTHONPATH=test python3 test/tasti_lunghi.py   (stampa «TUTTO OK» se verde)"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attesa, ai_libri

srv, BASE = servi(os.environ.get('IMC_TEST_DIST')) if os.environ.get('IMC_TEST_DIST') else servi()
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
    ok(attesa(lambda: pg.wait_for_function("() => (Stato.prendi('ev-serie').exdate || []).length === 1")), '1 evento: «Solo questo evento» aggiunge l\'eccezione alla serie')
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
    ok([x[0] for x in v] == ['Evento', 'Promemoria', 'Appunto', 'Mappa'], '4 «+»: Evento · Promemoria · Appunto · Mappa (D10: niente Nota; 14/12 mappe) (%s)' % v); regole(v, '4 «+»')
    scegli(pg, 'Promemoria'); pg.wait_for_selector('dialog.foglio[open], .foglio')
    tit = pg.locator('.foglio h2').first.inner_text().strip()
    ok(tit == 'Nuovo promemoria', '4 «+»: «Promemoria» apre l\'editor del promemoria («%s»)' % tit)
    chiudi_tutto(pg)
    pg.locator('.fab').click(); pg.wait_for_selector('dialog.dialogo-sfondo[open]')
    testi = [t.strip() for t in pg.locator('dialog.dialogo-sfondo[open] button').all_inner_texts()]
    ok(all(x in testi for x in ['Evento', 'Promemoria', 'Appunto', 'Mappa']) and 'Nota' not in testi, '4 «+»: il tocco normale offre le stesse 4 scelte, una sola lista (%s)' % testi)
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')")

    # 3. libro in Biblioteca
    pg.evaluate("() => vai('biblioteca')"); ai_libri(pg)
    v = menu(pg, pg.locator('.bib-apri', has_text='Campbell').first)
    # «Apri» non c'è: è il tocco normale (06/12, tolto per stare nel tetto di biblioteca-pagina.js)
    # 17/12: «Prepara per Claude» (PWA, libro con PDF di Drive), sopra «Nel cestino…»: 6 voci, il massimo della regola
    ok([x[0] for x in v] == ['Leggi', 'Sposta in…', 'Seleziona', 'Aggiungi ai preferiti', 'Prepara per Claude', 'Nel cestino…'], '3 libro: Leggi · Sposta in… (23/12, cartelle: al posto di Indice, che è una linguetta del libro) · Seleziona (09/12, U-178) · Preferiti · Prepara per Claude (17/12) · Nel cestino… (%s)' % v); regole(v, '3 libro')
    scegli(pg, 'Aggiungi ai preferiti')
    ok(attesa(lambda: pg.wait_for_function("() => Stato.prendi('bk-1').preferito === true")), '3 libro: «Aggiungi ai preferiti» lo segna')
    menu(pg, pg.locator('.bib-apri', has_text='Campbell').first); scegli(pg, 'Sposta in…'); pg.locator('.foglio .bc-riga').first.wait_for(); chiudi_tutto(pg)
    pg.locator('.bib-apri', has_text='Campbell').first.click(); pg.get_by_role('tab', name='Indice').click()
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
    pg.keyboard.press('Escape'); pg.wait_for_selector('.lungo-sfondo', state='detached')

    # 7. quiz creato (allineamento 06/12 sera): stesse voci dal tocco prolungato e dal ⋯ visibile
    pg.evaluate("""() => { const c = new Date().toISOString(), d = { id: 'd1', t: 'mcq', q: 'Che cosa?', o: ['a', 'b', 'c', 'd', 'e'], e: ['x', 'y', 'z'], ew: ['1', '2', '3', '4'], lv: 'Applicativo', r: 'r', cit: [] };
      Stato.salva({ id: 'qc-uno', type: 'qcreato', updatedAt: 0, titolo: 'Membrane', argomento: 'Membrane', materia: 'Biologia', creato: c, fonti: [], domande: [d] }, true);
      Stato.salva({ id: 'qc-due', type: 'qcreato', updatedAt: 0, titolo: 'Mitosi', argomento: 'Mitosi', materia: 'Biologia', creato: c, fonti: [], domande: [], ripresa: { argomento: 'Mitosi', materia: 'Biologia', fonti: [], nMcq: 3, nFill: 0 } }, true);
      CreaQuiz.elenco(); }""")
    riga = lambda t: pg.locator('.qc-riga', has_text=t).first
    riga('Membrane').wait_for()
    v = menu(pg, riga('Membrane').locator('button.voce-lista'))
    ok([x[0] for x in v] == ['Esporta quiz', 'Rinomina', 'Elimina…'], '7 quiz: Esporta quiz · Rinomina · Elimina… (%s)' % v); regole(v, '7 quiz')
    ok(v[-1][1], '7 quiz: «Elimina…» in rosso')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.lungo-sfondo', state='detached')
    riga('Membrane').locator('.tendina-btn').click(); pg.wait_for_selector('.tendina-menu button')
    vt = pg.evaluate("() => Array.from(document.querySelectorAll('.tendina-menu button')).map(b => b.textContent.trim())")
    ok(vt == [x[0] for x in v], '7 quiz: il ⋯ visibile ha le stesse voci (%s)' % vt)
    pg.locator('.tendina-menu button', has_text='Rinomina').click()
    pg.wait_for_selector('dialog.dialogo-sfondo[open] input')
    pg.fill('dialog.dialogo-sfondo[open] input', 'Membrane cellulari'); pg.locator('dialog.dialogo-sfondo[open] button', has_text='Salva').click()
    riga('Membrane cellulari').wait_for()
    ok(pg.evaluate("() => Stato.prendi('qc-uno').titolo") == 'Membrane cellulari' and len(pg.evaluate("() => Stato.prendi('qc-uno').domande")) == 1, '7 quiz: «Rinomina» cambia solo il titolo e l\'elenco si aggiorna')
    menu(pg, riga('Mitosi').locator('button.voce-lista')); scegli(pg, 'Rinomina')
    pg.wait_for_selector('.toast, [role=status]:has-text("generazione")', timeout=3000)
    ok(pg.evaluate("() => Stato.prendi('qc-due').titolo") == 'Mitosi' and not pg.locator('dialog.dialogo-sfondo[open]').count(), '7 quiz: durante la generazione «Rinomina» avvisa e non tocca il quiz')
    menu(pg, riga('Mitosi').locator('button.voce-lista')); scegli(pg, 'Elimina…')
    pg.wait_for_selector('dialog.dialogo-sfondo[open] button.pericolo'); pg.locator('dialog.dialogo-sfondo[open] button.pericolo').click()
    pg.wait_for_function("() => !Stato.prendi('qc-due')")   # prendi() non restituisce i record eliminati (lapidi)
    riga('Membrane cellulari').wait_for()
    ok(not riga('Mitosi').count(), '7 quiz: «Elimina…» chiede conferma, lo elimina e lo toglie dall\'elenco')
    pg.wait_for_function("() => performance.now() - lungoAppena > 650")
    riga('Membrane cellulari').locator('button.voce-lista').click()
    pg.wait_for_selector('dialog.visore[open][data-titolo*="Membrane cellulari"]')   # il quiz aperto e a fuoco: Esc arriva a lui
    ok(not pg.locator('.qc-riga').count(), '7 quiz: il tocco normale apre ancora il quiz')
    # chiudere il quiz riporta a «I miei quiz» (chiudi: elenco): si chiudono entrambi
    pg.keyboard.press('Escape'); pg.wait_for_selector('.qc-riga'); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')")

    # 8. (tolto il 09/12, D10: l'elenco Note non c'è più; le note sono appunti e hanno il menu degli appunti)

    # 9. risultati di Cerca: l'evento intero (come il tocco normale), anche per una serie
    pg.evaluate("() => { UI.q = 'Palestra'; vai('cerca'); }"); pg.wait_for_selector('button.voce-lista.ha-lungo')
    v = menu(pg, pg.locator('button.voce-lista.ha-lungo', has_text='Palestra').first)
    ok([x[0] for x in v] == ['Modifica', 'Duplica', 'Elimina…'], '9 Cerca, evento: Modifica · Duplica · Elimina… (%s)' % v); regole(v, '9 Cerca')
    scegli(pg, 'Elimina…'); pg.wait_for_selector('dialog.dialogo-sfondo[open] button.pericolo')
    bt = pg.evaluate("() => Array.from(document.querySelectorAll('dialog.dialogo-sfondo[open] button.pericolo')).map(b => b.textContent)")
    ok(bt == ['Elimina evento'], '9 Cerca: su una serie elimina la serie intera, senza «Solo questo evento» (%s)' % bt)
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog.dialogo-sfondo[open]')")
    # (la nota in Cerca è tolta il 09/12, D10: le note sono appunti)

    # 10. esame: in Studio › Esami il tocco apre l'editor (niente «Modifica» doppione); in Oggi anche «Modifica l'esame»
    pg.evaluate("() => { Stato.salva({ id: 'es-1', type: 'esame', updatedAt: 0, nome: 'Anatomia', data: ymd(piuGiorni(new Date(), 1)) }, true); UI.studioVista = 'esami'; UI.studioSub = null; vai('studio'); }")
    pg.wait_for_selector('.ha-lungo:has(> .esame-giorni)')
    v = menu(pg, pg.locator('button.voce-lista', has_text='Anatomia').first)
    rip = ['Ripianifica i ritardi'] if pg.evaluate("Ripianifica.fattibile()") else []   # U-153: la voce c'è solo se qualche step trova posto (i due casi a orologio fisso in u153_ripianifica)
    ok([x[0] for x in v] == ["Simulazione d'esame", 'Errori da rivedere', 'Statistiche'] + rip + ['Elimina…'], '10 esame in Studio (%s)' % v); regole(v, '10 esame Studio')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.lungo-sfondo', state='detached')
    pg.evaluate("() => vai('oggi')"); pg.wait_for_selector('.og-tessera.ha-lungo')   # 19/12: l'esame più vicino è la prima tessera di Oggi
    v = menu(pg, pg.locator('.og-tessera.ha-lungo[aria-label^="Anatomia"]').first)
    ok([x[0] for x in v][:1] == ["Modifica l'esame"] and v[-1] == ['Elimina…', True] and len(v) <= 6, '10 esame in Oggi: Modifica l\'esame … Elimina… (%s)' % v); regole(v, '10 esame Oggi')
    scegli(pg, "Modifica l'esame"); pg.wait_for_selector('input.titolo-grande')
    ok(pg.input_value('input.titolo-grande') == 'Anatomia', '10 esame in Oggi: «Modifica l\'esame» apre l\'editor di quell\'esame')
    chiudi_tutto(pg)
    # 24/12 (scimmia su WebKit, menu rimasto aperto): la pagina occupata al tocco, e gli Esc dopo più menu. `pointerdown` tiene occupata la pagina 600 ms
    MENU = "() => document.querySelectorAll('.lungo-sfondo:not(.esce)').length"
    OCCUPA = "() => { window.__occ = () => { const t = performance.now(); while (performance.now() - t < 600); }; document.addEventListener('pointerdown', window.__occ); }"
    pg.close(); pg = ctx.new_page(); pg.on('pageerror', lambda e: errori.append(str(e))); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate(SEME)
    pg.evaluate("() => vai('biblioteca')"); ai_libri(pg); libro = pg.locator('.pagina.bib [data-ogg="bk-1"]').first; libro.wait_for(); pg.wait_for_function("() => typeof Trascina !== 'undefined'"); pg.wait_for_function("() => performance.now() - lungoAppena > 650"); pg.evaluate(OCCUPA)
    for nome, loc in (('barra in basso', pg.locator('nav.tabbar button').first), ('riquadro della Biblioteca', libro)):
        pg.evaluate("() => vai('biblioteca')"); ai_libri(pg); loc.wait_for(); q = loc.bounding_box(); x, y = q['x'] + q['width'] / 2, q['y'] + q['height'] / 2
        pg.evaluate("() => { window.__aperti = 0; window.__oss = new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => { if (n.classList?.contains('lungo-sfondo')) window.__aperti++; }))); window.__oss.observe(document.body, { childList: true, subtree: true }); }")
        # Chromium dà la precedenza al dito e l'ordine sbagliato non viene mai: lo si mette in fila a mano (premi, pagina occupata, scatta il timer, arriva il rilascio)
        pg.evaluate("""async ([x, y]) => { const e = document.elementFromPoint(x, y), z = { bubbles: true, cancelable: true, clientX: x, clientY: y, button: 0, pointerId: 1, pointerType: 'touch' };
          e.dispatchEvent(new PointerEvent('pointerdown', z)); await new Promise(r => setTimeout(r, 20)); e.dispatchEvent(new PointerEvent('pointerup', z)); await new Promise(r => setTimeout(r, 250)); }""", [x, y]); n = pg.evaluate('() => { window.__oss.disconnect(); return window.__aperti; }')
        ok(n == 0, '%s: un tocco breve con la pagina occupata non apre il menu (%d)' % (nome, n)); pg.keyboard.press('Escape')
        pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.lungo-sfondo').forEach(x => x.remove()); vai('biblioteca'); }"); ai_libri(pg); loc.wait_for(); pg.wait_for_function("() => performance.now() - lungoAppena > 650")
        q = loc.bounding_box(); pg.mouse.move(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2); pg.mouse.down()
        if loc is libro: pg.wait_for_selector('.bc-su')
        else: pg.wait_for_selector('.lungo-menu')
        pg.mouse.up(); pg.wait_for_selector('.lungo-menu'); ok(pg.evaluate(MENU) == 1, '%s: tenuto premuto, anche se la pagina è lenta, il menu si apre' % nome); chiudi_tutto(pg)
    pg.evaluate("() => document.removeEventListener('pointerdown', window.__occ)"); tab = pg.locator('nav.tabbar button').first
    # la schermata si ridisegna fra il tocco e il rilascio (una sincronizzazione, un doppio tocco): il pulsante premuto non c'è più
    for su in (True, False):
        pg.wait_for_function("() => performance.now() - lungoAppena > 650"); tab.hover(); pg.evaluate("() => { window.__o = document.querySelector('nav.tabbar button'); window.__t = performance.now(); }"); pg.mouse.down(); pg.evaluate("() => window.disegna()"); nuovo = pg.evaluate("() => !__o.isConnected")
        if su: pg.mouse.up(); pg.wait_for_function("() => performance.now() - __t > 900"); ok(nuovo and pg.evaluate(MENU) == 0, 'ridisegno a metà di un tocco breve: il menu non si apre da solo')
        else:
            pg.wait_for_selector('.lungo-menu'); m = pg.locator('.lungo-menu').bounding_box(); q = tab.bounding_box(); pg.mouse.up(); ok(nuovo and m['y'] + m['height'] <= q['y'] and m['x'] < q['x'] + q['width'], 'ridisegno col dito ancora giù: il menu si apre sopra il pulsante nuovo'); chiudi_tutto(pg)
    pg.evaluate("() => { const o = document.querySelector('nav.tabbar button'); for (let i = 0; i < 3; i++) apriMenuLungo(o, MenuLungo.sezione('oggi')); document.querySelector('.lungo-sfondo').remove(); apriMenuLungo(o, MenuLungo.sezione('oggi')); document.activeElement.blur(); }")
    pg.keyboard.press('Escape'); ok(pg.evaluate(MENU) == 0, 'Esc chiude subito il menu, anche se prima ne sono stati sostituiti altri')
    ok(not errori, 'nessun errore nella pagina (%s)' % errori[:2])
    b.close()
print('TUTTO OK' if not FAIL else 'ERRORI: %d' % len(FAIL))
for f in FAIL: print('  ' + f)
