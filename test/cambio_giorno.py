"""Cambio di giorno ad app aperta (22/12/2026, ruolo C; ok dell'utente via B dopo la misura della notte del 21/12). Prima, passata la
mezzanotte, Oggi e Calendario restavano su ieri finché qualcosa non ridisegnava, e «Nuovo → Evento» proponeva la data di ieri.
(a) Un punto solo (cambioGiorno, 09-main.ts), usato dal controllo ogni 30 s e dal ritorno in app: se il giorno è cambiato e il Calendario
    era sul giorno vecchio passa a oggi; un altro giorno scelto apposta non si tocca. Si aspetta se c'è un visore o si sta scrivendo.
(b) «Chiudi la giornata» tra le 00:00 e le 04:59 vale per il giorno prima, se non è già chiuso; il titolo dice quale giorno si chiude.
Orologio simulato, Europe/Rome, compresi i due cambi d'ora. Chromium 360 px, rete chiusa, nessuna AI."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, MASCOTTE_SPENTA

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
err = []; perr = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def apri(b, quando, ruolo='ospite'):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.clock.install(time=quando); pg.goto(ruolo_url(BASE + 'index.html', ruolo)); pg.wait_for_selector('.tabbar')
    if ruolo == 'owner': pg.wait_for_function("() => Studio.pkPiani().length > 0")   # dati di prova del sito: senza, Oggi mostra «Inizia in 3 passi»
    pg.clock.run_for(1500)   # il controllo ogni 30 s parte dopo il primo fotogramma
    pg.evaluate("() => { imp().modoEsame = 'no'; document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); }")
    return pg
VAI = {'Oggi': "vai('oggi')", 'giorno': "vai('cal', 'giorno')", 'settimana': "vai('cal', 'settimana')", 'mese': "vai('cal', 'mese')", 'agenda': "vai('cal', 'agenda')"}
DATA = "() => ymd(UI.data)"
SEGNO = "() => document.querySelector('.mese-cella.oggi')?.textContent.trim().slice(0, 2)"
def nuovo_evento(pg):
    """«Nuovo» → «Evento»: la data d'inizio proposta."""
    pg.evaluate("() => [...document.querySelectorAll('button[aria-label=\"Nuovo\"]')].find(b => b.offsetParent || b.classList.contains('fab')).click()")
    pg.clock.run_for(400); pg.locator('dialog[open] button', has_text='Evento').first.click(); pg.clock.run_for(600)
    pg.wait_for_selector('.foglio input[type=date]', state='attached')
    return pg.evaluate("() => document.querySelector('.foglio input[type=date]').value")

with sync_playwright() as p:
    b = p.chromium.launch()

    # ---- a1. le cinque viste a cavallo della mezzanotte ----
    for nome, js in VAI.items():
        pg = apri(b, '2026-12-21T23:59:40+01:00'); pg.evaluate('() => { %s; }' % js)
        pg.clock.run_for(50000)
        t = pg.locator('main').inner_text().lower()
        if nome == 'Oggi': ok('martedì 22 dicembre' in t and 'lunedì 21' not in t, 'a1 Oggi: passa da solo a martedì 22')
        elif nome == 'mese': ok(pg.evaluate(SEGNO) == '22', 'a1 mese: il segno di oggi è sul 22 (%s)' % pg.evaluate(SEGNO))
        ok(pg.evaluate(DATA) == '2026-12-22', 'a1 %s: il giorno mostrato è il 22 (%s)' % (nome, pg.evaluate(DATA)))
        d = nuovo_evento(pg); ok(d == '2026-12-22', 'a1 %s: «Nuovo → Evento» propone il 22 (%s)' % (nome, d)); pg.context.close()

    # ---- a2. subito dopo mezzanotte, prima del controllo dei 30 s, da Oggi ----
    pg = apri(b, '2026-12-21T23:59:56+01:00'); pg.evaluate("() => vai('oggi')"); pg.clock.run_for(5000)
    d = nuovo_evento(pg); ok(d == '2026-12-22', 'a2 da Oggi alle 00:00:02 «Nuovo → Evento» propone già il 22 (%s)' % d); pg.context.close()

    # ---- a3. un altro giorno scelto apposta non si tocca, né col controllo né tornando in app ----
    pg = apri(b, '2026-12-21T23:59:40+01:00'); pg.evaluate("() => vai('cal', 'mese', daYmd('2026-12-28'))"); pg.clock.run_for(50000)
    ok(pg.evaluate(DATA) == '2026-12-28' and pg.evaluate(SEGNO) == '22', 'a3 guardavo il 28: resta il 28, il segno di oggi passa al 22 (%s, %s)' % (pg.evaluate(DATA), pg.evaluate(SEGNO)))
    pg.context.close()
    for scelto, atteso in (('2026-12-28', '2026-12-28'), ('2026-12-21', '2026-12-22')):
        pg = apri(b, '2026-12-21T23:59:40+01:00'); pg.evaluate("d => vai('cal', 'mese', daYmd(d))", scelto)
        pg.clock.set_system_time('2026-12-22T07:00:00+01:00')   # telefono in tasca: i timer non sono scattati
        pg.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))")
        ok(pg.evaluate(DATA) == atteso and pg.evaluate(SEGNO) == '22', 'a3 ritorno in app la mattina dopo, ero sul %s: mostra il %s (%s)' % (scelto[8:], atteso[8:], pg.evaluate(DATA))); pg.context.close()

    # ---- a4. con un visore aperto si aspetta la chiusura; mentre si scrive il campo non si perde ----
    pg = apri(b, '2026-12-21T23:59:40+01:00'); pg.evaluate("() => { vai('oggi'); window.__v = visore('Prova'); }"); pg.clock.run_for(50000)
    ok('lunedì 21' in pg.locator('main').inner_text().lower(), 'a4 visore aperto: la schermata sotto aspetta')
    pg.evaluate("() => document.querySelector('dialog.visore .visore-testa button').click()"); pg.clock.run_for(800)
    ok('martedì 22' in pg.locator('main').inner_text().lower(), 'a4 chiuso il visore, Oggi è sul 22'); pg.context.close()
    pg = apri(b, '2026-12-21T23:59:40+01:00'); pg.evaluate("() => vai('appunti')"); pg.wait_for_selector('main input[type=search]')
    pg.clock.run_for(18000); pg.locator('main input[type=search]').first.click(); pg.evaluate("() => { document.querySelector('main input[type=search]').__mio = 1; }")
    for c in 'mitosi e meiosi': pg.keyboard.type(c); pg.clock.run_for(900)
    r = pg.evaluate("() => { const c = document.querySelector('main input[type=search]'); return [c.value, !!c.__mio, document.activeElement === c]; }")
    ok(r[0] == 'mitosi e meiosi' and r[2], 'a4 mentre scrivo a cavallo della mezzanotte: testo e cursore restano (%s)' % r); pg.context.close()

    # ---- a5. una carta che scade il 22 entra in Ripassa da sola ----
    pg = apri(b, '2026-12-21T23:59:35+01:00')
    pg.evaluate("""() => { Stato.salva({ id: 'cg-m', type: 'mazzo', updatedAt: 0, nome: 'Mazzo CG' }, true); Stato.salva({ id: 'cg-c', type: 'carta', updatedAt: 0, mazzo: 'cg-m', f: 'F', r: 'R', tipo: 'base' }, true);
      const v = Carte.coda()[0]; Carte.valuta(v, 2); UI.studioVista = 'carte'; vai('studio'); }""")
    prima = pg.evaluate("() => [Carte.coda().length, document.querySelector('main').innerText.includes('Ripassa ora')]")
    pg.clock.run_for(50000); dopo = pg.evaluate("() => [Carte.coda().length, document.querySelector('main').innerText.includes('Mazzo CG (1)')]")
    ok(prima[0] == 0 and dopo == [1, True], 'a5 carta votata «Difficile» il 21 (1 giorno): il 22 è in coda e a schermo (%s → %s)' % (prima, dopo)); pg.context.close()

    # ---- a6. cambio dell'ora: giorni di 25 e di 23 ore, prima e dopo ----
    for sera, dopo in (('2026-10-24T23:59:40+02:00', '2026-10-25'), ('2026-10-25T23:59:40+01:00', '2026-10-26'), ('2027-03-27T23:59:40+01:00', '2027-03-28'), ('2027-03-28T23:59:40+02:00', '2027-03-29')):
        pg = apri(b, sera); pg.evaluate("() => vai('cal', 'mese')"); pg.clock.run_for(50000)
        d = [pg.evaluate(DATA), pg.evaluate(SEGNO)]; d.append(nuovo_evento(pg))
        ok(d == [dopo, dopo[8:], dopo], 'a6 cambio dell\'ora, %s → %s (%s)' % (sera[:10], dopo, d)); pg.context.close()

    # ---- b. «Chiudi la giornata» dopo mezzanotte ----
    CHIUSE = "() => Stato.tutti('giorno').filter(g => g.chiuso).map(g => g.data).sort()"
    TITOLO = "() => document.querySelector('dialog[open] .foglio-titolo, .foglio .foglio-titolo, .foglio h2')?.textContent.trim()"
    RIGA = "() => !!document.querySelector('.card.adesso .rituale button[aria-label^=\"Chiudi la giornata\"]')"
    def chiudi(pg):
        pg.evaluate("() => apriChiusura()"); pg.wait_for_selector('.foglio .chips'); t = pg.evaluate(TITOLO); x = pg.locator('.foglio').inner_text()
        largo = pg.evaluate("() => { const e = document.querySelector('.foglio-titolo, .foglio h2'); return e.scrollWidth <= e.clientWidth + 1; }")
        pg.locator('.foglio button', has_text='Fatto').first.click(); pg.clock.run_for(900); return t, x, largo
    pg = apri(b, '2026-12-21T23:59:40+01:00', 'owner'); pg.evaluate("() => vai('oggi')"); r = [pg.evaluate(RIGA)]; pg.clock.run_for(50000); r.append(pg.evaluate(RIGA))
    ok(r == [True, True] and 'martedì 22' in pg.locator('main').inner_text().lower(), 'b0 a mezzanotte Oggi passa al 22 e la riga «Chiudi la giornata» non sparisce da sotto le dita (%s)' % r); pg.context.close()
    pg = apri(b, '2026-12-22T00:30:00+01:00', 'owner')
    pg.evaluate("() => vai('oggi')"); ok(pg.evaluate(RIGA), 'b1 alle 00:30 col 21 non chiuso, Oggi offre ancora «Chiudi la giornata»')
    t, x, largo = chiudi(pg)
    ok(t == 'Chiudi lunedì 21' and largo, 'b1 il titolo dice quale giorno, intero a 360 px (%s)' % t)
    ok('Step di ieri' in x and 'Step di oggi' not in x, 'b1 gli step sono quelli di ieri')
    ok(pg.evaluate(CHIUSE) == ['2026-12-21'], 'b1 chiude il 21, non il 22 (%s)' % pg.evaluate(CHIUSE))
    pg.evaluate("() => vai('oggi')"); ok(not pg.evaluate(RIGA), 'b1 chiuso il 21, la riga sparisce')
    t, x, _ = chiudi(pg); ok(t == 'Chiudi martedì 22' and pg.evaluate(CHIUSE) == ['2026-12-21', '2026-12-22'], 'b2 col 21 già chiuso vale per il 22, e il titolo lo dice (%s, %s)' % (t, pg.evaluate(CHIUSE)))
    pg.context.close()
    pg = apri(b, '2026-12-22T00:30:00+01:00', 'owner'); chiudi(pg); pg.clock.set_system_time('2026-12-22T21:00:00+01:00'); pg.evaluate("() => vai('oggi')")
    ok(pg.evaluate(RIGA), 'b3 la sera del 22 «Chiudi la giornata» c\'è (prima no: il 22 risultava già chiuso)'); pg.context.close()
    for ora, atteso in (('04:59', '2026-12-21'), ('05:00', '2026-12-22'), ('21:00', '2026-12-22')):
        pg = apri(b, '2026-12-22T%s:00+01:00' % ora, 'owner'); t, x, _ = chiudi(pg)
        ok(pg.evaluate(CHIUSE) == [atteso] and (t == 'Chiudi la giornata') == (ora >= '05'), 'b4 alle %s chiude il %s (%s)' % (ora, atteso[8:], t)); pg.context.close()
    # step spostati: dal 12/11 al 13/11 chiudendo alle 00:30 del 13 (C2.3 è nel piano di prova il 12)
    pg = apri(b, '2026-11-13T00:30:00+01:00', 'owner'); pg.wait_for_function("() => !!Studio.pkPiano()"); pg.evaluate("() => apriChiusura()"); pg.wait_for_selector('.foglio .chips')
    s = pg.locator('.foglio button', has_text='Sposta a oggi'); n = s.count()
    if n: s.first.click()
    pg.locator('.foglio button', has_text='Fatto').first.click(); pg.clock.run_for(900)
    r = pg.evaluate("() => { const g = Stato.prendi('g-2026-11-12') || {}; return [g.spostati || [], Studio.vociDelGiorno(daDt('2026-11-13')).map(x => x.v.k)]; }")
    ok(n > 0 and len(r[0]) == 1 and r[0][0] in r[1], 'b5 lo step di ieri si sposta a oggi (%s)' % r)
    ok('Oggi:' in pg.locator('#avvisi').inner_text(), 'b5 l\'avviso parla di oggi (%s)' % pg.locator('#avvisi').inner_text()[:60]); pg.context.close()
    pg = apri(b, '2026-10-01T00:30:00+02:00', 'owner'); t, x, largo = chiudi(pg); ok(t == 'Chiudi mercoledì 30' and largo, 'b5 il giorno dal nome più lungo sta nel titolo a 360 px (%s)' % t); pg.context.close()
    # giorno di 25 ore: +24 h dalle 00:30 del 25/10 è ancora il 25
    pg = apri(b, '2026-10-25T00:30:00+02:00', 'owner'); pg.evaluate("() => Stato.salva({ id: 'g-2026-10-24', type: 'giorno', updatedAt: 0, data: '2026-10-24', chiuso: true }, true)")
    pg.evaluate("() => { window.__g = []; const v = Studio.vociDelGiorno; Studio.vociDelGiorno = d => { window.__g.push(ymd(d)); return v(d); }; apriChiusura(); }"); pg.wait_for_selector('.foglio .chips')
    ok(set(pg.evaluate("() => window.__g")) == {'2026-10-25', '2026-10-26'}, 'b6 giorno di 25 ore: «domani» è il 26 (%s)' % sorted(set(pg.evaluate("() => window.__g")))); pg.context.close()
    ok(not perr, 'nessun errore JS (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
