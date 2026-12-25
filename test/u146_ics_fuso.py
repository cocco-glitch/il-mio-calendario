"""U-146 (09/12): l'esportazione .ics usava TZID=Europe/Rome senza il blocco VTIMEZONE che lo definisce. Lo standard
(RFC 5545 §3.6.5) lo richiede per ogni TZID: senza, Outlook e altri lettori rigorosi spostano le ore. Ora c'è
(ora legale e solare con le regole dell'Unione europea) e reimportare il file non crea eventi dal blocco del fuso."""
import os, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800}, timezone_id='Europe/Rome');   # il fuso dell'app (fuori Rome: parte M di U-146)
    pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaChunk('ics.js', () => typeof importaIcs !== 'undefined')")
    pg.evaluate("""() => { Stato.salva({ id: 'ev-u146a', type: 'evento', updatedAt: 0, titolo: 'Lezione estiva', inizio: '2026-07-15T09:00', fine: '2026-07-15T11:00', tuttoIlGiorno: false });
      Stato.salva({ id: 'ev-u146b', type: 'evento', updatedAt: 0, titolo: 'Lezione invernale', inizio: '2026-01-15T09:00', fine: '2026-01-15T11:00', tuttoIlGiorno: false }); }""")
    ics = pg.evaluate("esportaIcs()").replace('\r\n ', '')
    righe = ics.split('\r\n')
    tz = [r for r in righe if r.startswith('TZID:')]
    ok(tz == ['TZID:Europe/Rome'], 'un blocco VTIMEZONE per il TZID usato (%s)' % tz)
    ok('BEGIN:VTIMEZONE' in righe and righe.index('BEGIN:VTIMEZONE') < righe.index('BEGIN:VEVENT'), 'il fuso è definito prima degli eventi')
    blocco = '\n'.join(righe[righe.index('BEGIN:VTIMEZONE'):righe.index('END:VTIMEZONE') + 1])
    ok('TZOFFSETTO:+0200' in blocco and 'TZOFFSETTO:+0100' in blocco and 'BYMONTH=3;BYDAY=-1SU' in blocco and 'BYMONTH=10;BYDAY=-1SU' in blocco,
       'ora legale (+2, ultima domenica di marzo) e solare (+1, ultima domenica di ottobre)')
    # reimportare: nessun evento dal blocco del fuso, gli eventi tornano uguali
    pg.evaluate("() => { for (const id of ['ev-u146a', 'ev-u146b']) Stato.elimina(id); }")
    pg.evaluate("(t) => importaIcs(t)", ics)
    ev = pg.evaluate("() => Stato.tutti('evento').filter(e => /^Lezione (estiva|invernale)$/.test(e.titolo)).map(e => e.titolo + ' ' + e.inizio).sort()")
    ok(ev == ['Lezione estiva 2026-07-15T09:00', 'Lezione invernale 2026-01-15T09:00'], 'reimportato: stessi eventi alla stessa ora (%s)' % ev)
    tutti = pg.evaluate("() => Stato.tutti('evento').filter(e => /1970/.test(e.inizio)).length")
    ok(tutti == 0, 'nessun evento creato dal blocco del fuso (%d)' % tutti)
    ok(not js, 'nessun errore JS: %s' % js[:2])
    # parte M: un dispositivo fuori da Roma (New York) esporta l'ora vera; Roma la legge spostata del fuso, New York la rilegge uguale
    def pagina(fuso):
        q = b.new_page(viewport={'width': 360, 'height': 800}, timezone_id=fuso); q.on('pageerror', lambda e: js.append(str(e)))
        q.goto(URL); q.wait_for_selector('.tabbar'); q.evaluate("caricaChunk('ics.js', () => typeof importaIcs !== 'undefined')"); return q
    ny = pagina('America/New_York')
    ny.evaluate("""() => Stato.salva({ id: 'ev-u146ny', type: 'evento', updatedAt: 0, titolo: 'Lezione NY', inizio: '2026-07-15T09:00', fine: '2026-07-15T11:00', tuttoIlGiorno: false })""")
    ics2 = ny.evaluate("esportaIcs()").replace('\r\n ', '')
    ny.evaluate("() => Stato.elimina('ev-u146ny')"); ny.evaluate("(t) => importaIcs(t)", ics2)
    ev = ny.evaluate("() => Stato.tutti('evento').filter(e => e.titolo === 'Lezione NY').map(e => e.inizio + '/' + e.fine)")
    ok(ev == ['2026-07-15T09:00/2026-07-15T11:00'], 'fuori Roma: reimportato sullo stesso dispositivo alla stessa ora (%s)' % ev)
    pg.evaluate("(t) => importaIcs(t)", ics2)
    ev = pg.evaluate("() => Stato.tutti('evento').filter(e => e.titolo === 'Lezione NY').map(e => e.inizio)")
    ok(ev == ['2026-07-15T15:00'], 'le 9 di New York sono le 15 a Roma (%s)' % ev)
    # e un file di Roma letto a New York: 09:00 Europe/Rome d'estate = 03:00 a New York
    ny.evaluate("(t) => importaIcs(t)", ics)
    ev = ny.evaluate("() => Stato.tutti('evento').filter(e => e.titolo === 'Lezione estiva').map(e => e.inizio)")
    ok(ev == ['2026-07-15T03:00'], 'le 9 di Roma sono le 3 a New York (%s)' % ev)
    # 25/12: i nomi di fuso di Windows (Outlook). Le 12 di là, qui a Roma, d'inverno (11/01/2027) e d'estate (12/07/2027): ore attese scritte a mano
    WIN = [('W. Europe', '11 12:00', '12 12:00'), ('Romance', '11 12:00', '12 12:00'), ('Central Europe', '11 12:00', '12 12:00'), ('Central European', '11 12:00', '12 12:00'), ('GMT', '11 13:00', '12 13:00'),
           ('E. Europe', '11 11:00', '12 11:00'), ('FLE', '11 11:00', '12 11:00'), ('GTB', '11 11:00', '12 11:00'), ('Eastern', '11 18:00', '12 18:00'), ('Central', '11 19:00', '12 19:00'), ('Mountain', '11 20:00', '12 20:00'), ('Pacific', '11 21:00', '12 21:00'),
           ('Tokyo', '11 04:00', '12 05:00'), ('China', '11 05:00', '12 06:00'), ('India', '11 07:30', '12 08:30'), ('AUS Eastern', '11 02:00', '12 04:00')]
    NOMI = [(n + ' Standard Time', i, e) for n, i, e in WIN] + [('GMT', '11 13:00', '12 14:00'), ('Fuso Inventato Standard Time', '11 12:00', '12 12:00'), ('constructor Standard Time', '11 12:00', '12 12:00'), ('Eastern', '11 12:00', '12 12:00')]
    def importa_win(q):
        righe = ['BEGIN:VCALENDAR']
        for k, (n, _, _) in enumerate(NOMI):
            for s, g in (('i', '20270111'), ('e', '20270712')):
                righe += ['BEGIN:VEVENT', 'UID:w%d%s@x' % (k, s), 'DTSTART;TZID=%s:%sT120000' % ('"' + n + '"' if k % 2 else n, g), 'DTEND;TZID=%s:%sT133000' % (n, g), 'SUMMARY:W%d%s' % (k, s), 'END:VEVENT']
        q.evaluate("() => { document.getElementById('avvisi').textContent = ''; UI.altroSez = 'calendario'; vai('altro'); }"); q.locator('input[accept^=".ics"]').set_input_files({'name': 'outlook.ics', 'mimeType': 'text/calendar', 'buffer': '\r\n'.join(righe + ['END:VCALENDAR']).encode()})
        q.get_by_role('button', name='Nessuna categoria').click(); q.wait_for_function("() => document.getElementById('avvisi').textContent.includes('outlook.ics')")
        return q.evaluate("() => Object.fromEntries(Stato.tutti('evento').filter(e => /^W\\d+[ie]$/.test(e.titolo)).map(e => [e.titolo, [e.inizio.slice(8).replace('T', ' '), (new Date(e.fine) - new Date(e.inizio)) / 6e4]]))")
    r = importa_win(pg)
    for k, (n, i, e) in enumerate(NOMI): ok(r['W%di' % k] == [i, 90] and r['W%de' % k] == [e, 90], 'fuso «%s»: le 12 di là sono il %s d’inverno e il %s d’estate (%s, %s)' % (n, i, e, r['W%di' % k], r['W%de' % k]))
    ok(not js, 'nessun errore JS fuori Roma: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
