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
    r = pg.evaluate("""() => { const s = Stato.prendi('ics-corsouniit'), ec = Stato.tutti('evento').filter(e => e.serieId === 'ics-corsouniit'), ny = Stato.tutti('evento').find(e => e.titolo === 'Call New York'), t = Stato.tutti('task').find(x => x.titolo === 'Consegna relazione');
      return { titolo: s && s.titolo, rrule: !!(s && s.rrule), exdate: s && s.exdate, ecc: ec.map(e => e.titolo + '@' + e.inizio), ny: ny && ny.inizio, task: t && [t.scadenza, t.priorita, t.fatto] }; }""")
    ok(r['titolo'] == 'Anatomia' and r['rrule'] and sorted(r['exdate']) == ['2026-12-14', '2026-12-21'], 'U-013: la serie resta tale; RECURRENCE-ID e CANCELLED diventano eccezioni (%s)' % r)
    ok(r['ecc'] == ['Anatomia (recupero)@2026-12-15T14:00'], 'U-013: l\'occorrenza modificata è un evento staccato con serieId (%s)' % r['ecc'])
    ok(r['ny'] == '2026-12-10T15:00', 'U-013: TZID America/New_York 9:00 → 15:00 ora di Roma (%s)' % r['ny'])
    ok(r['task'] == ['2026-12-20', 3, False] and e1['attivita'] == 1, 'U-013: VTODO importato come attività con scadenza e priorità (%s, %s)' % (r['task'], e1))
    ok(e1['nuovi'] == 2 and e1['eccezioni'] == 2, 'U-013: avviso giusto, 2 eventi nuovi + 2 eccezioni (spostata e annullata), nessuna contata due volte (%s)' % e1)
    # U-013: reimport. Invariato → niente; modificato qui → resta com'è; cambiato solo nel file → aggiornato
    e2 = pg.evaluate("ics => importaIcs(ics)", ICS)
    ok(e2['nuovi'] == 0 and e2['aggiornati'] == 0 and e2['eccezioni'] == 0 and e2['invariati'] >= 2, 'U-013: reimport identico non tocca nulla (%s)' % e2)
    pg.evaluate("() => { const s = Stato.prendi('ics-corsouniit'); s.titolo = 'Anatomia — aula 3'; s.note = 'portare atlante'; Stato.salva(s); }")
    e3 = pg.evaluate("ics => importaIcs(ics.replace('SUMMARY:Anatomia\\r\\n', 'SUMMARY:Anatomia umana\\r\\n'))", ICS)
    r = pg.evaluate("() => [Stato.prendi('ics-corsouniit').titolo, Stato.prendi('ics-corsouniit').note]")
    ok(r == ['Anatomia — aula 3', 'portare atlante'] and e3['conservati'] == 1, 'U-013: evento modificato nell\'app non sovrascritto dal reimport (%s, %s)' % (r, e3))
    e4 = pg.evaluate("ics => importaIcs(ics.replace('SUMMARY:Call New York', 'SUMMARY:Call New York (spostata)'))", ICS)
    ok(pg.evaluate("Stato.tutti('evento').some(e => e.titolo === 'Call New York (spostata)')") and e4['aggiornati'] == 1, 'U-013: evento non toccato qui → aggiornato dal file (%s)' % e4)
    # UID costruito ad arte su un evento dell'app (bassa): non lo sovrascrive
    pg.evaluate("Stato.salva({ id: '11111111-2222-4333-8444-555555555555', type: 'evento', updatedAt: 0, titolo: 'Mio esame', inizio: '2026-12-20T09:00', fine: '2026-12-20T12:00', tuttoIlGiorno: false, checklist: [] })")
    e5 = pg.evaluate("() => importaIcs('BEGIN:VCALENDAR\\nBEGIN:VEVENT\\nUID:11111111-2222-4333-8444-555555555555@il-mio-calendario\\nDTSTART:20261220T080000Z\\nSUMMARY:Sostituito\\nEND:VEVENT\\nEND:VCALENDAR')")
    ok(pg.evaluate("Stato.prendi('11111111-2222-4333-8444-555555555555').titolo") == 'Mio esame' and e5['conservati'] == 1, 'U-013: UID di un evento dell\'app in un file esterno non lo sovrascrive (%s)' % e5)
    b.close()
srv.shutdown()
print('\n'.join(e for e in err if e.startswith('pageerror'))[:1500]); print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
