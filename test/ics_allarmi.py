"""25/12/2026, import .ics: ciò che sta dentro un allarme (VALARM) non è dell'evento. Dati inventati, servizi spenti, dal pulsante «Importa .ics».
Prima la DESCRIPTION dell'allarme prendeva il posto delle note e il suo UID quello dell'evento: di più eventi con lo stesso UID d'allarme ne restava uno.
- note, titolo, durata e identità restano dell'evento, i promemoria si leggono ancora; anche per serie, occorrenze spostate, attività e per il file esportato da qui;
- UID lunghi uguali nei primi 60 caratteri (Outlook) o diversi solo per un segno: eventi, serie e attività restano separati, in qualunque ordine e anche da file diversi;
- quando suona: settimane, giorni, ore e secondi si leggono tutti; un avviso dopo l'inizio (l'app non ne ha) suona all'inizio, mai prima; un file già importato si corregge, se il promemoria non è stato cambiato qui;
- chi aveva già importato (evento sotto l'id di allora o sotto l'UID dell'allarme): stesso inizio e stesso titolo → si aggiorna quello e la nota torna; se no nasce un evento nuovo, mai due eventi in uno.
Uso: python3 test/ics_allarmi.py"""
import os, re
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

        def invecchia(pg, *uid):
            # l'id che dava l'app di prima: i primi 60 caratteri dell'UID senza i segni
            for u in uid:
                c = re.sub('[^a-zA-Z0-9-]', '', u)
                n = pg.evaluate("([id, u]) => { let n = 0; for (const e of [...Stato.tutti('evento'), ...Stato.tutti('task')]) { if (e.id === id || e.id === id + '-20270118') { n++; continue; } const m = e.id.match(/^(ics-.*?)-[a-z0-9]+(-\\d{8})?$/); if (m && m[1] === 'ics-' + u.slice(-40)) { Stato.rec.delete(e.id); Stato.salva({ ...e, id: id + (m[2] || '') }); n++; } } return n; }", ['ics-' + c[:60], c])
                assert n == 1, (u, n)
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
        pg = apri(); importa(pg, prima('AL1', A)); invecchia(pg, 'AL1'); vecchio = pg.evaluate(EV)[0][4]
        importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); r = pg.evaluate(EV)
        ok(len(r) == 1 and r[0][4] == vecchio and r[0][2] == nota, '%s, già importato: si aggiorna quello, la nota torna, nessun doppione (%s)' % (L, r))
        importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); ok(pg.evaluate(EV) == r, '%s, e reimportando ancora niente cambia' % L)

        pg = apri(); importa(pg, prima('AL1', A)); invecchia(pg, 'AL1'); pg.evaluate("t => { const e = Stato.tutti('evento')[0]; Stato.salva({ ...e, note: t }); }", 'mia ' + L)
        importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); r = pg.evaluate(EV)
        ok(len(r) == 1 and r[0][2] == 'mia ' + L, '%s, già importato e nota riscritta qui: resta la mia (%s)' % (L, r))

        pg = apri(); importa(pg, prima('AL1', A)); invecchia(pg, 'AL1'); importa(pg, *tre); r = pg.evaluate(EV)
        ok([(x[0], x[1], x[2]) for x in r] == [(A, '11T10:00', nota), (A, '11T15:00', ''), (B, '11T10:00', '')], '%s, già importato uno di tre: tornano gli altri due, anche quello alla stessa ora (%s)' % (L, r))
        pg = apri(); importa(pg, prima('AL1', B)); invecchia(pg, 'AL1'); importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1')])); r = pg.evaluate(EV)
        ok([x[0] for x in r] == [A, B], '%s, stessa ora ma altro titolo: non si fondono (%s)' % (L, r))
        pg = apri(); importa(pg, prima('AL1', A)); invecchia(pg, 'AL1'); due = [voce(u, A, '10', n, allarmi=[allarme('AL1')]) for u, n in (('a@x', 'uno'), ('b@x', 'due'))]; importa(pg, *due); importa(pg, *due[::-1]); r = pg.evaluate(EV)
        ok(sorted(x[2] for x in r) == ['due', 'uno'], '%s, due eventi uguali per ora e titolo restano due, in qualunque ordine arrivino (%s)' % (L, r))
        pg = apri(); importa(pg, voce('AL1', 'Alarm notification', '10', 'x', allarmi=[allarme()])); invecchia(pg, 'AL1'); importa(pg, voce('a@x', A, '10', N, allarmi=[allarme('AL1', titolo='Alarm notification')])); r = pg.evaluate(EV)
        ok([x[:3] for x in r] == [[A, '11T10:00', nota]], '%s, già importato col titolo dell’avviso: torna il titolo giusto (%s)' % (L, r))

        # serie e occorrenza spostata
        SERIE, SPOST = 'RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=3', 'RECURRENCE-ID;TZID=Europe/Rome:20270118T100000'
        serie = [voce('s@x', A, '10', N, SERIE, allarmi=[allarme('AL1')]), voce('s@x', A, '16', N, SPOST, giorno='20270119', allarmi=[allarme('AL2')])]
        VEDI = "() => Stato.tutti('evento').flatMap(e => occorrenze(e, new Date(2027, 0, 1), new Date(2027, 1, 28)).map(o => dtStr(o.inizio).slice(5))).sort()"
        LEGATA = "() => { const s = Stato.tutti('evento').find(e => e.rrule), x = Stato.tutti('evento').find(e => !e.rrule); return [Stato.tutti('evento').length, x?.serieId === s?.id, s?.note, x?.note]; }"
        GIUSTE = ['01-11T10:00', '01-19T16:00', '01-25T10:00']
        pg = apri(); importa(pg, *serie); ok(pg.evaluate(VEDI) == GIUSTE and pg.evaluate(LEGATA) == [2, True, nota, nota], '%s, serie con un’occorrenza spostata (%s, %s)' % (L, pg.evaluate(VEDI), pg.evaluate(LEGATA)))
        pg = apri(); importa(pg, prima('AL1', A, '10', SERIE), prima('AL2', A, '16', SPOST, giorno='20270119')); invecchia(pg, 'AL1', 'AL2'); n0 = pg.evaluate(VEDI); importa(pg, *serie)
        ok(len(n0) == 4 and pg.evaluate(VEDI) == GIUSTE and pg.evaluate(LEGATA) == [2, True, nota, nota], '%s, serie già importata: l’occorrenza torna legata e non si vede due volte (%s → %s, %s)' % (L, n0, pg.evaluate(VEDI), pg.evaluate(LEGATA)))

        # attività
        pg = apri(); importa(pg, voce('t@x', A, '10', N, tipo='VTODO', allarmi=[allarme('AL1')]), voce('u@x', B, '10', None, tipo='VTODO', allarmi=[allarme('AL1')])); r = pg.evaluate(AT)
        ok(sorted(x[:2] for x in r) == [[A, nota], [B, '']], '%s, due attività con lo stesso UID d’allarme restano due, con le loro note (%s)' % (L, r))
        pg = apri(); importa(pg, prima('AL1', A, tipo='VTODO')); invecchia(pg, 'AL1'); importa(pg, voce('t@x', A, '10', N, tipo='VTODO', allarmi=[allarme('AL1')])); r = pg.evaluate(AT); ok(len(r) == 1 and r[0][2] == 'ics-AL1', '%s, attività già importata: nessun doppione (%s)' % (L, r))

        # il file esportato da qui
        pg = apri(); importa(pg, voce('a@x', A, '10', N)); pg.evaluate("() => { const e = Stato.tutti('evento')[0]; Stato.salva({ ...e, promemoria: [10, 60] }); }"); prima_ = pg.evaluate(EV)
        testo = pg.evaluate("() => esportaIcs()"); pg = apri()
        pg.evaluate("() => { UI.altroSez = 'calendario'; vai('altro'); }"); pg.locator('input[accept^=".ics"]').set_input_files({'name': 'mio.ics', 'mimeType': 'text/calendar', 'buffer': testo.encode()}); pg.get_by_role('button', name='Nessuna categoria').click(); pg.wait_for_function("() => Stato.tutti('evento').length")
        ok(pg.evaluate(EV) == prima_, '%s, esportato da qui e importato su un altro dispositivo: uguale, note comprese (%s)' % (L, pg.evaluate(EV)))

        # identità: UID lunghi alla maniera di Outlook (stessi primi 60) e UID diversi solo per un segno
        O = '040000008200E00074C5B7101A82E008' + '0' * 48; note = lambda r: sorted(x[2] for x in r)
        FAM = {'lunghi': [O + '34000000AAAA1111', O + '34000000BBBB2222', O + '34000000CCCC3333'], 'segni': ['corso_1@x', 'corso1@x', 'corso1x']}
        for nome, us in FAM.items():
            tre = [voce(us[0], A, '10', 'uno'), voce(us[1], B, '12', 'due'), voce(us[2], A, '15', 'tre')]
            pg = apri(); importa(pg, *tre); r = pg.evaluate(EV); ok(note(r) == ['due', 'tre', 'uno'], '%s, UID %s: tre eventi restano tre (%s)' % (L, nome, note(r)))
            importa(pg, *tre[::-1]); importa(pg, tre[1], tre[2], tre[0]); ok(pg.evaluate(EV) == r and len(r) == 3, '%s, UID %s: righe in altro ordine, niente cambia e nessun doppione' % (L, nome))
            pg = apri(); [importa(pg, x) for x in tre]; r = pg.evaluate(EV); ok(note(r) == ['due', 'tre', 'uno'], '%s, UID %s: da tre file separati restano tre (%s)' % (L, nome, note(r)))
            for verso in (1, -1):   # l'app di prima teneva solo l'ultimo dei tre, sotto l'id accorciato
                pg = apri(); importa(pg, tre[2]); invecchia(pg, us[2]); v = pg.evaluate(EV)[0][4]; importa(pg, *tre[::verso]); r = pg.evaluate(EV); importa(pg, *tre[::-verso])
                ok(note(r) == ['due', 'tre', 'uno'] and [x[4] for x in r if x[2] == 'tre'] == [v] and pg.evaluate(EV) == r, '%s, UID %s, già importati con l’app di prima: tornano gli altri due, quello che c’era resta sé stesso (%s)' % (L, nome, note(r)))
            pg = apri(); att = [voce(u, t, '10', n, tipo='VTODO') for u, t, n in zip(us, (A, B, A + ' 2'), ('uno', 'due', 'tre'))]; importa(pg, *att); importa(pg, *att[::-1]); r = pg.evaluate(AT)
            ok(sorted(x[1] for x in r) == ['due', 'tre', 'uno'], '%s, UID %s: tre attività restano tre, anche al secondo import (%s)' % (L, nome, sorted(x[1] for x in r)))
            # due serie, ognuna con la sua occorrenza spostata: lo stesso UID della serie non è uno scontro
            due = [voce(us[0], A, '10', 'uno', SERIE), voce(us[1], B, '12', 'due', 'RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=2'), voce(us[0], A, '16', 'uno sp', SPOST, giorno='20270119'), voce(us[1], B, '17', 'due sp', SPOST, giorno='20270120')]
            LEGAMI = "() => Stato.tutti('evento').filter(e => !e.rrule).map(e => [e.note, Stato.prendi(e.serieId || '')?.note]).sort()"
            for verso in (1, -1):
                pg = apri(); importa(pg, *due[::verso]); r = pg.evaluate(EV); vis = pg.evaluate(VEDI); importa(pg, *due[::-verso])
                ok(pg.evaluate(LEGAMI) == [['due sp', 'due'], ['uno sp', 'uno']] and vis == ['01-11T10:00', '01-11T12:00', '01-19T16:00', '01-20T17:00', '01-25T10:00'] and pg.evaluate(EV) == r, '%s, UID %s: due serie, ogni occorrenza spostata resta della sua (%s, %s)' % (L, nome, pg.evaluate(LEGAMI), vis))

        # già importato con l'app di prima, UID breve: se il file cambia ora o titolo si aggiorna quello, come sempre
        for nome, nuova, attesi in (('spostato', voce('a@x', A, '16', 'n'), 1), ('rinominato', voce('a@x', B, '10', 'n'), 1), ('spostato e rinominato', voce('a@x', B, '16', 'n'), 2)):
            pg = apri(); importa(pg, voce('a@x', A, '10', 'n')); invecchia(pg, 'a@x'); importa(pg, nuova); importa(pg, nuova); r = pg.evaluate(EV)
            ok(len(r) == attesi and [B if 'rin' in nome else A, '11T16:00' if 'spo' in nome else '11T10:00'] in [x[:2] for x in r], '%s, già importato e %s nel file: %s (%s)' % (L, nome, 'si aggiorna' if attesi == 1 else 'nel dubbio uno nuovo, quello di prima resta', [x[:2] for x in r]))
        pg = apri(); importa(pg, voce('s@x', A, '10', 'n', SERIE)); invecchia(pg, 's@x'); importa(pg, voce('s@x', A, '10', 'n', 'STATUS:CANCELLED', SPOST, giorno='20270118'))
        ok(pg.evaluate(VEDI) == ['01-11T10:00', '01-25T10:00'], '%s, serie già importata, un file con la sola occorrenza annullata: sparisce quella (%s)' % (L, pg.evaluate(VEDI)))

        # 26/12: quando suona. L'app conta i minuti prima dell'inizio
        QUANDO = [('-PT15M', [15]), ('-P1W', [10080]), ('-P2W', [20160]), ('-P5W', [40320]), ('-P1D', [1440]), ('-P1DT2H30M', [1590]), ('-PT900S', [15]), ('-P0DT0H15M0S', [15]), ('PT0S', [0]), ('-PT0M', [0]), ('PT15M', [0]), ('+PT15M', [0]), ('PT9H', [0]), ('P1D', [0]), ('19760401T005545Z', [])]
        def suona(pg, *v): importa(pg, *v); return {x[0]: x[3] for x in pg.evaluate(EV)}
        tutti = [voce('t%d@x' % i, '%s %02d' % (A, i), allarmi=[allarme(trigger=t)]) for i, (t, _) in enumerate(QUANDO)]
        pg = apri(); r = suona(pg, *tutti); male = [(t, m, r.get('%s %02d' % (A, i))) for i, (t, m) in enumerate(QUANDO) if r.get('%s %02d' % (A, i)) != m]
        ok(not male, '%s, %d forme di avviso, ognuna al suo momento (%s)' % (L, len(QUANDO), male)); ok(suona(pg, *tutti) == r and len(r) == len(QUANDO), '%s, avvisi: reimportato, niente cambia' % L)
        r = suona(apri(), voce('z@x', A, allarmi=[allarme(trigger='PT5M'), allarme(trigger='PT10M'), allarme(trigger='-P1W')])); ok(r[A] == [0, 10080], '%s, due avvisi dopo l’inizio ne fanno uno solo all’inizio (%s)' % (L, r))
        # importato con l'app di prima (0 invece di una settimana, 15 prima invece che dopo): si corregge se qui non è stato cambiato
        pg = apri(); due = [voce('p@x', A, allarmi=[allarme(trigger='-P1W')]), voce('q@x', B, allarmi=[allarme(trigger='PT15M')])]; importa(pg, *due)
        pg.evaluate("([t, mio]) => { for (const e of Stato.tutti('evento')) { e.promemoria = [e.titolo === t ? 0 : 15]; e.ics = impronta(JSON.stringify([e.titolo, e.inizio, e.fine, e.tuttoIlGiorno, e.luogo || '', e.note || '', e.rrule || null, e.promemoria])); if (e.titolo !== t) e.promemoria = [mio]; Stato.salva(e, true); } }", [A, 60])
        r = suona(pg, *due); ok(r == {A: [10080], B: [60]}, '%s, già importato con l’avviso sbagliato: si corregge; quello cambiato da te resta (%s)' % (L, r))

        # nati qui: identità invariata, esportando e reimportando nello stesso posto o altrove
        pg = apri(); pg.evaluate("t => { Stato.salva({ id: '11111111-2222-4333-8444-555555555555', type: 'evento', updatedAt: 0, titolo: t, inizio: '2027-01-11T10:00', fine: '2027-01-11T11:00', tuttoIlGiorno: false, note: 'mia', promemoria: [10], checklist: [] }); }", A)
        importa(pg, voce('a@x', B, '12', 'loro')); pg.evaluate("caricaChunk('ics.js', () => typeof importaIcs !== 'undefined')"); r = pg.evaluate(EV); righe = pg.evaluate("() => esportaIcs()").split('\r\n')
        importa(pg, righe[1:-2]); ok(pg.evaluate(EV) == r and len(r) == 2, '%s, esportato e reimportato qui: stessi id, nessun doppione' % L)
        q = apri(); importa(q, righe[1:-2]); ok(q.evaluate(EV) == r, '%s, esportato e importato altrove: stessi id (%s)' % (L, [x[4] for x in q.evaluate(EV)]))
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
