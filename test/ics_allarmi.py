"""25/12/2026, import .ics: ciò che sta dentro un allarme (VALARM) non è dell'evento. Dati inventati, servizi spenti, dal pulsante «Importa .ics».
Prima la DESCRIPTION dell'allarme prendeva il posto delle note e il suo UID quello dell'evento: di più eventi con lo stesso UID d'allarme ne restava uno.
- note, titolo, durata e identità restano dell'evento, i promemoria si leggono ancora; anche per serie, occorrenze spostate, attività e per il file esportato da qui;
- chi aveva già importato (evento sotto l'UID dell'allarme): stesso inizio e stesso titolo → si aggiorna quello e la nota torna; se no nasce un evento nuovo, mai due eventi in uno.
Uso: python3 test/ics_allarmi.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def allarme(uid=None, titolo=None, trigger='-PT15M', testo='This is an event reminder'):
    return ['BEGIN:VALARM', *(['UID:' + uid] if uid else []), 'TRIGGER:' + trigger, *(['SUMMARY:' + titolo] if titolo else []), 'DESCRIPTION:' + testo, 'REPEAT:2', 'DURATION:PT5M', 'ACTION:DISPLAY', 'END:VALARM']
def voce(uid, titolo, ora='10', nota=None, *altro, tipo='VEVENT', giorno='20270111', allarmi=()):
    r = 'Europe/Rome:%sT%s' % (giorno, ora)
    return ['BEGIN:' + tipo, 'UID:' + uid, *(['DTSTART;TZID=' + r + '0000', 'DTEND;TZID=' + r + '4500'] if tipo == 'VEVENT' else ['DUE;TZID=' + r + '0000']),
            'SUMMARY:' + titolo, *(['DESCRIPTION:' + nota] if nota else []), *altro, *[x for a in allarmi for x in a], 'END:' + tipo]
EV = "() => Stato.tutti('evento').map(e => [e.titolo, e.inizio.slice(8), e.note || '', e.promemoria, e.id]).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : 1)"
AT = "() => Stato.tutti('task').map(e => [e.titolo, e.note || '', e.id])"

with sync_playwright() as p:
    b = p.chromium.launch()
    for L, A, B, N in (('it', 'Chimica organica', 'Diritto privato', 'Portare il camice\\, aula 3'), ('en', 'Contract law', 'Organic chemistry', 'Bring the lab coat\\, room 3')):
        nota = N.replace('\\', '')
        def apri():
            ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx)
            pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + '/index.html' if not BASE.endswith('.html') else BASE, 'owner')); pg.wait_for_selector('.tabbar'); return pg
        def importa(pg, *voci):
            testo = '\r\n'.join(['BEGIN:VCALENDAR', *[x for v in voci for x in v], 'END:VCALENDAR'])
            pg.evaluate("() => { document.getElementById('avvisi').textContent = ''; UI.altroSez = 'calendario'; vai('altro'); }")
            pg.locator('input[accept^=".ics"]').set_input_files({'name': 'corso.ics', 'mimeType': 'text/calendar', 'buffer': testo.encode()})
            pg.get_by_role('button', name='Nessuna categoria').click(); pg.wait_for_function("() => document.getElementById('avvisi').textContent.trim()"); return pg.inner_text('#avvisi')

        pg = apri()
        importa(pg, voce('a@x', A, '10', N, allarmi=[allarme()]), voce('b@x', B, '15', None, allarmi=[allarme(titolo='Alarm notification')]))
        r = pg.evaluate(EV)
        ok([x[2] for x in r] == [nota, ''], '%s, note: restano quelle dell’evento, e chi non ne ha resta senza (%s)' % (L, [x[2] for x in r]))
        ok([x[0] for x in r] == [A, B], '%s, il titolo di un avviso non diventa quello dell’evento (%s)' % (L, [x[0] for x in r]))
        ok([x[3] for x in r] == [[15], [15]], '%s, i promemoria si leggono ancora' % L)

        pg = apri(); tre = [voce('a@x', A, '10', N, allarmi=[allarme('AL1'), allarme('AL2', trigger='-P1D')]), voce('b@x', B, '10', None, allarmi=[allarme('AL1')]), voce('c@x', A, '15', None, allarmi=[allarme('AL1')])]
        importa(pg, *tre); r = pg.evaluate(EV)
        ok([(x[0], x[1]) for x in r] == [(A, '11T10:00'), (A, '11T15:00'), (B, '11T10:00')], '%s, tre eventi con lo stesso UID d’allarme restano tre (%s)' % (L, [x[:2] for x in r]))
        ok(len(r) == 3 and r[0][3] == [15, 1440], '%s, due promemoria dello stesso evento' % L)
        importa(pg, *tre); ok(pg.evaluate(EV) == r, '%s, reimportato: niente cambia, nessun doppione' % L)

        # chi aveva già importato: l'app di prima salvava l'evento sotto l'UID dell'allarme e col suo testo nelle note
        def prima(uid_al, titolo, ora='10', *altro, **k): return voce(uid_al, titolo, ora, 'This is an event reminder', *altro, allarmi=[allarme()], **k)
        pg = apri(); importa(pg, prima('AL1', A)); vecchio = pg.evaluate(EV)[0][4]
        importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); r = pg.evaluate(EV)
        ok(len(r) == 1 and r[0][4] == vecchio and r[0][2] == nota, '%s, già importato: si aggiorna quello, la nota torna, nessun doppione (%s)' % (L, r))
        importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); ok(pg.evaluate(EV) == r, '%s, e reimportando ancora niente cambia' % L)

        pg = apri(); importa(pg, prima('AL1', A)); pg.evaluate("t => { const e = Stato.tutti('evento')[0]; Stato.salva({ ...e, note: t }); }", 'mia ' + L)
        importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); r = pg.evaluate(EV)
        ok(len(r) == 1 and r[0][2] == 'mia ' + L, '%s, già importato e nota riscritta qui: resta la mia (%s)' % (L, r))

        pg = apri(); importa(pg, prima('AL1', A)); importa(pg, *tre); r = pg.evaluate(EV)
        ok([(x[0], x[1], x[2]) for x in r] == [(A, '11T10:00', nota), (A, '11T15:00', ''), (B, '11T10:00', '')], '%s, già importato uno di tre: tornano gli altri due, anche quello alla stessa ora (%s)' % (L, r))
        pg = apri(); importa(pg, prima('AL1', B)); importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); r = pg.evaluate(EV)
        ok([x[0] for x in r] == [A, B], '%s, stessa ora ma altro titolo: non si fondono (%s)' % (L, r))
        pg = apri(); importa(pg, prima('AL1', A)); due = [voce(u, A, '10', n, allarmi=[allarme('AL1')]) for u, n in (('a@x', 'uno'), ('b@x', 'due'))]; importa(pg, *due); importa(pg, *due[::-1]); r = pg.evaluate(EV)
        ok(sorted(x[2] for x in r) == ['due', 'uno'], '%s, due eventi uguali per ora e titolo restano due, in qualunque ordine arrivino (%s)' % (L, r))
        pg = apri(); importa(pg, voce('AL1', 'Alarm notification', '10', 'x', allarmi=[allarme()])); importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1', titolo='Alarm notification')])); r = pg.evaluate(EV)
        ok([x[:3] for x in r] == [[A, '11T10:00', nota]], '%s, già importato col titolo dell’avviso: torna il titolo giusto (%s)' % (L, r))

        # serie e occorrenza spostata
        SERIE, SPOST = 'RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=3', 'RECURRENCE-ID;TZID=Europe/Rome:20270118T100000'
        serie = [voce('s@x', A, '10', N, SERIE, allarmi=[allarme('AL1')]), voce('s@x', A, '16', N, SPOST, giorno='20270119', allarmi=[allarme('AL2')])]
        VEDI = "() => Stato.tutti('evento').flatMap(e => occorrenze(e, new Date(2027, 0, 1), new Date(2027, 1, 28)).map(o => dtStr(o.inizio).slice(5))).sort()"
        LEGATA = "() => { const s = Stato.tutti('evento').find(e => e.rrule), x = Stato.tutti('evento').find(e => !e.rrule); return [Stato.tutti('evento').length, x?.serieId === s?.id, s?.note, x?.note]; }"
        GIUSTE = ['01-11T10:00', '01-19T16:00', '01-25T10:00']
        pg = apri(); importa(pg, *serie); ok(pg.evaluate(VEDI) == GIUSTE and pg.evaluate(LEGATA) == [2, True, nota, nota], '%s, serie con un’occorrenza spostata (%s, %s)' % (L, pg.evaluate(VEDI), pg.evaluate(LEGATA)))
        pg = apri(); importa(pg, prima('AL1', A, '10', SERIE), prima('AL2', A, '16', SPOST, giorno='20270119')); n0 = pg.evaluate(VEDI); importa(pg, *serie)
        ok(len(n0) == 4 and pg.evaluate(VEDI) == GIUSTE and pg.evaluate(LEGATA) == [2, True, nota, nota], '%s, serie già importata: l’occorrenza torna legata e non si vede due volte (%s → %s, %s)' % (L, n0, pg.evaluate(VEDI), pg.evaluate(LEGATA)))

        # attività
        pg = apri(); importa(pg, voce('t@x', A, '10', N, tipo='VTODO', allarmi=[allarme('AL1')]), voce('u@x', B, '10', None, tipo='VTODO', allarmi=[allarme('AL1')])); r = pg.evaluate(AT)
        ok(sorted(x[:2] for x in r) == [[A, nota], [B, '']], '%s, due attività con lo stesso UID d’allarme restano due, con le loro note (%s)' % (L, r))
        pg = apri(); importa(pg, prima('AL1', A, tipo='VTODO')); importa(pg, voce('t@x', A, '10', N, tipo='VTODO', allarmi=[allarme('AL1')])); r = pg.evaluate(AT); ok(len(r) == 1 and r[0][2] == 'ics-AL1', '%s, attività già importata: nessun doppione (%s)' % (L, r))

        # il file esportato da qui
        pg = apri(); importa(pg, voce('a@x', A, '10', N)); pg.evaluate("() => { const e = Stato.tutti('evento')[0]; Stato.salva({ ...e, promemoria: [10, 60] }); }"); prima_ = pg.evaluate(EV)
        testo = pg.evaluate("() => esportaIcs()"); pg = apri()
        pg.evaluate("() => { UI.altroSez = 'calendario'; vai('altro'); }"); pg.locator('input[accept^=".ics"]').set_input_files({'name': 'mio.ics', 'mimeType': 'text/calendar', 'buffer': testo.encode()}); pg.get_by_role('button', name='Nessuna categoria').click(); pg.wait_for_function("() => Stato.tutti('evento').length")
        ok(pg.evaluate(EV) == prima_, '%s, esportato da qui e importato su un altro dispositivo: uguale, note comprese (%s)' % (L, pg.evaluate(EV)))
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
