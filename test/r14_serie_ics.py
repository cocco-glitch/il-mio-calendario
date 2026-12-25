# R14 (08/12/2026) — serie ricorrenti e import .ics, le due perdite di dati di gravità alta del calendario.
# U-014: un solo modulo Serie (editor, trascinamento, eliminazione): «Tutta la serie» sposta anche i giorni della settimana,
#        le eccezioni e la data di fine; eliminare la serie toglie anche gli eventi staccati (niente orfani).
# U-013: RECURRENCE-ID = eccezione della serie (prima sovrascriveva la serie), TZID convertito in ora di Roma, VTODO → attività,
#        reimport che non sovrascrive le modifiche fatte nell'app. 0 chiamate esterne. IMC_TEST_DIST = altra build (prova rossa).
import os, json, http.server
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SERIE = "{ id: 'serie-1', type: 'evento', updatedAt: 0, titolo: 'Palestra', inizio: '2026-12-07T18:00', fine: '2026-12-07T19:00', tuttoIlGiorno: false, rrule: { freq: 'W', interval: 1, byday: [0, 3], until: '2026-12-31' }, exdate: ['2026-12-10'], promemoria: [], checklist: [] }"
ICS = "\r\n".join([
    'BEGIN:VCALENDAR', 'BEGIN:VEVENT', 'UID:corso@uni.it', 'DTSTART;TZID=Europe/Rome:20261207T090000', 'DTEND;TZID=Europe/Rome:20261207T110000',
    'RRULE:FREQ=WEEKLY;BYDAY=MO', 'SUMMARY:Anatomia', 'END:VEVENT',
    'BEGIN:VEVENT', 'UID:corso@uni.it', 'RECURRENCE-ID;TZID=Europe/Rome:20261214T090000', 'DTSTART;TZID=Europe/Rome:20261215T140000',
    'DTEND;TZID=Europe/Rome:20261215T160000', 'SUMMARY:Anatomia (recupero)', 'END:VEVENT',
    'BEGIN:VEVENT', 'UID:corso@uni.it', 'RECURRENCE-ID;TZID=Europe/Rome:20261221T090000', 'STATUS:CANCELLED', 'DTSTART;TZID=Europe/Rome:20261221T090000', 'SUMMARY:Anatomia', 'END:VEVENT',
    'BEGIN:VEVENT', 'UID:ny@uni.it', 'DTSTART;TZID=America/New_York:20261210T090000', 'DTEND;TZID=America/New_York:20261210T100000', 'SUMMARY:Call New York', 'END:VEVENT',
    'BEGIN:VTODO', 'UID:todo@uni.it', 'DUE;VALUE=DATE:20261220', 'PRIORITY:1', 'SUMMARY:Consegna relazione', 'END:VTODO', 'END:VCALENDAR'])

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block').new_page()
    pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')

    # U-014: «Tutta la serie» spostata di un giorno (lun/gio → mar/ven), con l'eccezione e la fine che seguono
    r = pg.evaluate("""() => { Stato.salva(%s); const ev = Stato.prendi('serie-1'); Serie.sposta(ev, 24 * 60, 24 * 60); const e = Stato.prendi('serie-1');
      const giorni = occorrenze(e, new Date(2026, 11, 7), new Date(2026, 11, 21)).map(o => ymd(o.inizio)); return { byday: e.rrule.byday, exdate: e.exdate, until: e.rrule.until, giorni, inizio: e.inizio }; }""" % SERIE)
    ok(r['byday'] == [1, 4] and r['giorni'] == ['2026-12-08', '2026-12-15', '2026-12-18'] and r['inizio'] == '2026-12-08T18:00',
       'U-014: tutta la serie +1 giorno → martedì e venerdì, il giovedì escluso resta escluso (venerdì 11) (%s)' % r)
    ok(r['exdate'] == ['2026-12-11'] and r['until'] == '2027-01-01', 'U-014: eccezione e data di fine spostate con la serie (%s)' % r)
    # U-014: «Solo questo evento» dal trascinamento in griglia e poi «Elimina tutta la serie»: niente eventi orfani
    pg.evaluate("() => { const ev = Stato.prendi('serie-1'); void spostaOccorrenza(occorrenze(ev, new Date(2026, 11, 15), new Date(2026, 11, 16))[0], 60, 0); }")
    pg.get_by_role('button', name='Solo questo evento').click()
    r = pg.evaluate("""() => { const figli = Stato.tutti('evento').filter(e => e.serieId === 'serie-1'); const ev = Stato.prendi('serie-1');
      return { figli: figli.map(f => f.inizio), escluso: ev.exdate.includes('2026-12-15') }; }""")
    ok(r['figli'] == ['2026-12-15T19:00'] and r['escluso'], 'U-014: trascinamento «Solo questo evento» → evento staccato alle 19 con serieId, il giorno esce dalla serie (%s)' % r)
    pg.evaluate("() => { const ev = Stato.prendi('serie-1'); eliminaEvento(ev, occorrenze(ev, new Date(2026, 11, 8), new Date(2026, 11, 9))[0]); }")
    pg.get_by_role('button', name='Tutta la serie').click()
    r = pg.evaluate("() => Stato.tutti('evento').filter(e => e.id === 'serie-1' || e.serieId === 'serie-1').length")
    ok(r == 0, 'U-014: eliminare tutta la serie toglie anche gli eventi staccati (%d rimasti)' % r)

    # U-013: RECURRENCE-ID, CANCELLED, TZID, VTODO (import ed export .ics nel chunk ics.js, caricato al primo uso)
    pg.evaluate("caricaChunk('ics.js', () => typeof importaIcs !== 'undefined')")
    ok(pg.evaluate("typeof importaIcs") == 'function', 'U-013: ics.js caricato su richiesta (non è in app.js)')
    e1 = pg.evaluate("ics => importaIcs(ics)", ICS)
    pg.evaluate("() => { window.CORSO = Stato.tutti('evento').find(e => e.titolo === 'Anatomia').id; }")   # l'id dato al primo import: i successivi devono tornare qui
    r = pg.evaluate("""() => { const s = Stato.prendi(CORSO), ec = Stato.tutti('evento').filter(e => e.serieId === CORSO), ny = Stato.tutti('evento').find(e => e.titolo === 'Call New York'), t = Stato.tutti('task').find(x => x.titolo === 'Consegna relazione');
      return { titolo: s && s.titolo, rrule: !!(s && s.rrule), exdate: s && s.exdate, ecc: ec.map(e => e.titolo + '@' + e.inizio), ny: ny && ny.inizio, task: t && [t.scadenza, t.priorita, t.fatto] }; }""")
    ok(r['titolo'] == 'Anatomia' and r['rrule'] and sorted(r['exdate']) == ['2026-12-14', '2026-12-21'], 'U-013: la serie resta tale; RECURRENCE-ID e CANCELLED diventano eccezioni (%s)' % r)
    ok(r['ecc'] == ['Anatomia (recupero)@2026-12-15T14:00'], 'U-013: l\'occorrenza modificata è un evento staccato con serieId (%s)' % r['ecc'])
    ok(r['ny'] == '2026-12-10T15:00', 'U-013: TZID America/New_York 9:00 → 15:00 ora di Roma (%s)' % r['ny'])
    ok(r['task'] == ['2026-12-20', 3, False] and e1['attivita'] == 1, 'U-013: VTODO importato come attività con scadenza e priorità (%s, %s)' % (r['task'], e1))
    ok(e1['nuovi'] == 2 and e1['eccezioni'] == 2, 'U-013: avviso giusto, 2 eventi nuovi + 2 eccezioni (spostata e annullata), nessuna contata due volte (%s)' % e1)
    # U-013: reimport. Invariato → niente; modificato qui → resta com'è; cambiato solo nel file → aggiornato
    e2 = pg.evaluate("ics => importaIcs(ics)", ICS)
    ok(e2['nuovi'] == 0 and e2['aggiornati'] == 0 and e2['eccezioni'] == 0 and e2['invariati'] >= 2, 'U-013: reimport identico non tocca nulla (%s)' % e2)
    pg.evaluate("() => { const s = Stato.prendi(CORSO); s.titolo = 'Anatomia — aula 3'; s.note = 'portare atlante'; Stato.salva(s); }")
    e3 = pg.evaluate("ics => importaIcs(ics.replace('SUMMARY:Anatomia\\r\\n', 'SUMMARY:Anatomia umana\\r\\n'))", ICS)
    r = pg.evaluate("() => [Stato.prendi(CORSO).titolo, Stato.prendi(CORSO).note]")
    ok(r == ['Anatomia — aula 3', 'portare atlante'] and e3['conservati'] == 1, 'U-013: evento modificato nell\'app non sovrascritto dal reimport (%s, %s)' % (r, e3))
    e4 = pg.evaluate("ics => importaIcs(ics.replace('SUMMARY:Call New York', 'SUMMARY:Call New York (spostata)'))", ICS)
    ok(pg.evaluate("Stato.tutti('evento').some(e => e.titolo === 'Call New York (spostata)')") and e4['aggiornati'] == 1, 'U-013: evento non toccato qui → aggiornato dal file (%s)' % e4)
    # UID costruito ad arte su un evento dell'app (bassa): non lo sovrascrive
    pg.evaluate("Stato.salva({ id: '11111111-2222-4333-8444-555555555555', type: 'evento', updatedAt: 0, titolo: 'Mio esame', inizio: '2026-12-20T09:00', fine: '2026-12-20T12:00', tuttoIlGiorno: false, checklist: [] })")
    e5 = pg.evaluate("() => importaIcs('BEGIN:VCALENDAR\\nBEGIN:VEVENT\\nUID:11111111-2222-4333-8444-555555555555@il-mio-calendario\\nDTSTART:20261220T080000Z\\nSUMMARY:Sostituito\\nEND:VEVENT\\nEND:VCALENDAR')")
    ok(pg.evaluate("Stato.prendi('11111111-2222-4333-8444-555555555555').titolo") == 'Mio esame' and e5['conservati'] == 1, 'U-013: UID di un evento dell\'app in un file esterno non lo sovrascrive (%s)' % e5)
    # 25/12: una fine prima dell'inizio vale come una fine che manca (un'ora; un giorno se dura tutto il giorno). Si guarda l'ora di qui, a fusi convertiti. Dal pulsante, con un file vero
    ROMA, NY, TOKYO, LA, GIORNO = 'TZID=Europe/Rome:', 'TZID=America/New_York:', 'TZID=Asia/Tokyo:', 'TZID=America/Los_Angeles:', 'VALUE=DATE:'
    CASI = [('girato', ROMA + '20270111T100000', ROMA + '20270111T090000', '11T10:00', '11T11:00'), ('girato, la sera', ROMA + '20270111T233000', ROMA + '20270111T220000', '11T23:30', '12T00:30'),
        ('senza fine', ROMA + '20270111T100000', None, '11T10:00', '11T11:00'), ('fine uguale', ROMA + '20270111T100000', ROMA + '20270111T100000', '11T10:00', '11T10:00'),
        ('passa la mezzanotte', ROMA + '20270111T220000', ROMA + '20270112T013000', '11T22:00', '12T01:30'),
        ('volo Tokyo-Los Angeles, atterra «prima»', TOKYO + '20270111T170000', LA + '20270111T100000', '11T09:00', '11T19:00'), ('volo Roma-New York', ROMA + '20270111T120000', NY + '20270111T150000', '11T12:00', '11T21:00'),
        ('volo New York-Roma, di notte', NY + '20270111T200000', ROMA + '20270112T090000', '12T02:00', '12T09:00'), ('girato, ma non sembra', NY + '20270111T100000', ROMA + '20270111T150000', '11T16:00', '11T17:00'),
        ('un giorno', GIORNO + '20270111', GIORNO + '20270112', '11T00:00', '11T23:59'), ('due giorni', GIORNO + '20270111', GIORNO + '20270113', '11T00:00', '12T23:59'), ('un giorno, senza fine', GIORNO + '20270111', None, '11T00:00', '11T23:59'),
        ('un giorno, girato', GIORNO + '20270111', GIORNO + '20270109', '11T00:00', '11T23:59'), ('un giorno, fine con l’ora', GIORNO + '20270111', ROMA + '20270111T100000', '11T00:00', '11T23:59')]
    # 25/12: DURATION al posto di DTEND (chi scrive il file sceglie uno dei due); se ci sono tutti e due vale DTEND
    D = lambda n, ini, dur, i, f, fine=None: (n, ini, fine, i, f, dur)
    CASI += [D('dura 2 ore', ROMA + '20270111T100000', 'PT2H', '11T10:00', '11T12:00'), D('dura 1 ora e mezza', ROMA + '20270111T100000', 'PT1H30M', '11T10:00', '11T11:30'), D('dura 45 minuti', ROMA + '20270111T100000', '+PT45M', '11T10:00', '11T10:45'), D('dura 5400 secondi', ROMA + '20270111T100000', 'PT5400S', '11T10:00', '11T11:30'),
        D('dura un giorno e 2 ore', ROMA + '20270111T100000', 'P1DT2H0M0S', '11T10:00', '12T12:00'), D('dura una settimana', ROMA + '20270111T100000', 'P1W', '11T10:00', '18T10:00'), D('dura 3 ore, passa la mezzanotte', ROMA + '20270111T230000', 'PT3H', '11T23:00', '12T02:00'), D('dura 8 ore, da New York', NY + '20270111T200000', 'PT8H', '12T02:00', '12T10:00'),
        D('dura un giorno, cambia l’ora', ROMA + '20270327T100000', 'P1D', '27T10:00', '28T10:00'), D('dura 24 ore, cambia l’ora', ROMA + '20270327T100000', 'PT24H', '27T10:00', '28T11:00'),
        D('tutto il giorno, dura 1', GIORNO + '20270111', 'P1D', '11T00:00', '11T23:59'), D('tutto il giorno, dura 3', GIORNO + '20270111', 'P3D', '11T00:00', '13T23:59'), D('tutto il giorno, dura 48 ore', GIORNO + '20270111', 'PT48H', '11T00:00', '12T23:59'), D('tutto il giorno, dura 2 settimane', GIORNO + '20270111', 'P2W', '11T00:00', '24T23:59'),
        D('durata negativa', ROMA + '20270111T100000', '-PT2H', '11T10:00', '11T11:00'), D('durata zero', ROMA + '20270111T100000', 'PT0S', '11T10:00', '11T11:00'), D('durata vuota', ROMA + '20270111T100000', 'P', '11T10:00', '11T11:00'), D('durata illeggibile', ROMA + '20270111T100000', '2 ore', '11T10:00', '11T11:00'), D('durata impossibile', ROMA + '20270111T100000', 'P99999999999D', '11T10:00', '11T11:00'),
        D('tutto il giorno, durata negativa', GIORNO + '20270111', '-P2D', '11T00:00', '11T23:59'), D('tutto il giorno, durata zero', GIORNO + '20270111', 'P0D', '11T00:00', '11T23:59'),
        D('fine e durata', ROMA + '20270111T100000', 'PT5H', '11T10:00', '11T10:30', ROMA + '20270111T103000'), D('fine girata e durata', ROMA + '20270111T100000', 'PT5H', '11T10:00', '11T15:00', ROMA + '20270111T090000')]
    LEGGI = "t => Stato.tutti('evento').filter(e => e.titolo.startsWith(t)).map(e => [e.titolo, e.inizio.slice(8), e.fine.slice(8)])"
    def file(l, casi): return '\r\n'.join(['BEGIN:VCALENDAR'] + [r for i, c in enumerate(casi) for r in ['BEGIN:VEVENT', 'UID:%s%d@uni.it' % (l[:2], i), 'DTSTART;' + c[1]] + (['DTEND;' + c[2]] if c[2] else []) + (['DURATION:' + c[5]] if len(c) > 5 else []) + (['BEGIN:VALARM', 'TRIGGER:-PT10M', 'REPEAT:2', 'DURATION:PT5M', 'END:VALARM'] if i % 2 else []) + ['SUMMARY:%s: %s' % (l, c[0]), 'END:VEVENT']] + ['END:VCALENDAR'])
    def importa(nome, testo):
        pg.evaluate("() => { document.getElementById('avvisi').textContent = ''; UI.altroSez = 'calendario'; vai('altro'); }"); pg.locator('input[accept^=".ics"]').set_input_files({'name': nome, 'mimeType': 'text/calendar', 'buffer': testo.encode()})
        pg.get_by_role('button', name='Nessuna categoria').click(); pg.wait_for_function("n => document.getElementById('avvisi').textContent.includes('Da ' + n)", arg=nome); return pg.evaluate("() => document.getElementById('avvisi').textContent")
    for l in ('Chimica', 'Contract law'):
        a = importa(l + '.ics', file(l, CASI)); r = {x[0]: x[1:] for x in pg.evaluate(LEGGI, l)}
        ok(len(r) == len(CASI) and '%d nuovi' % len(CASI) in a, '%s: nessun evento scartato (%d, %s)' % (l, len(r), a))
        for n, _, _, i, f, *_ in CASI: ok(r.get(l + ': ' + n) == [i, f], '%s, %s: %s – %s (%s)' % (l, n, i, f, r.get(l + ': ' + n)))
        a = importa(l + '.ics', file(l, CASI)); ok('%d già uguali' % len(CASI) in a, '%s: reimportato, niente cambia (%s)' % (l, a))
        # importato con l'app di prima (fine girata, impronta di allora) e mai toccato: il reimport lo raddrizza; toccato qui: resta com'è
        pg.evaluate("t => { for (const e of Stato.tutti('evento').filter(e => e.titolo === t + ': girato' || e.titolo === t + ': un giorno, girato')) { e.fine = e.tuttoIlGiorno ? '2027-01-09T23:59' : '2027-01-11T09:00'; e.ics = impronta(JSON.stringify([e.titolo, e.inizio, e.fine, e.tuttoIlGiorno, e.luogo || '', e.note || '', e.rrule || null, e.promemoria || []])); if (e.tuttoIlGiorno) e.note = 'mia'; Stato.salva(e, true); } }", l)
        a = importa(l + '.ics', file(l, CASI)); r = {x[0]: x[1:] for x in pg.evaluate(LEGGI, l)}
        ok(r[l + ': girato'] == ['11T10:00', '11T11:00'] and r[l + ': un giorno, girato'][1] == '09T23:59' and '1 aggiornato' in a and '1 non sovrascritto' in a, '%s: già importato girato → raddrizzato; se modificato qui resta (%s)' % (l, a))
    b.close()
srv.shutdown()
print('\n'.join(e for e in err if e.startswith('pageerror'))[:1500]); print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
