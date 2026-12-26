"""26/12/2026: un avviso molto prima dell'inizio deve suonare. L'import .ics leggeva «una settimana prima» (-P1W) come 0 minuti: corretto quello,
l'avviso non suonava più affatto, perché l'app guardava gli eventi dei prossimi 3 giorni e le notifiche sul telefono dei prossimi 4.
Dal pulsante «Importa .ics», poi l'orologio finto va al momento giusto. Dati inventati, rete chiusa: di ntfy si legge solo ciò che partirebbe.
- eventi e serie, da 3 giorni a 4 settimane prima: un avviso, all'ora giusta, nell'app e sul telefono; un minuto prima niente;
- oltre 4 settimane (il massimo che accetta Google Calendar) suona a 4 settimane; dopo l'inizio suona all'inizio, mai prima;
- senza avvisi lontani si guardano gli stessi giorni di prima.
Uso: python3 test/avvisi_lontani.py"""
import datetime as dt, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
INIZIO = dt.datetime(2027, 2, 22, 10, 0)   # lunedì, ora solare come tutto gennaio e febbraio
# avviso nel file, quanto prima deve suonare
CASI = [('-P3D', dt.timedelta(days=3)), ('-P5D', dt.timedelta(days=5)), ('-P1W', dt.timedelta(days=7)), ('-P10D', dt.timedelta(days=10)), ('-P4W', dt.timedelta(days=28)), ('-P5W', dt.timedelta(days=28)), ('PT15M', dt.timedelta(0))]
APP = "() => { document.getElementById('avvisi').textContent = ''; controllaAvvisi(); return document.getElementById('avvisi').textContent; }"
TEL = "() => Notifiche.calcola().filter(n => n.chiave.startsWith('ev:')).map(n => [dtStr(new Date(n.at)), n.titolo])"

with sync_playwright() as p:
    b = p.chromium.launch()
    for L, TIT in (('it', 'Esame di chimica'), ('en', 'Contract law exam')):
        def apri(trigger, *altro):
            ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx)
            pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.set_fixed_time('2027-01-04T12:00:00+01:00')
            pg.goto(ruolo_url(BASE + '/index.html' if not BASE.endswith('.html') else BASE, 'owner')); pg.wait_for_selector('.tabbar')
            pg.evaluate("() => { const i = Stato.prendi('impostazioni') || {}; Stato.salva({ ...i, id: 'impostazioni', type: 'impostazioni', ntfyTitoli: true }, true); UI.altroSez = 'calendario'; vai('altro'); }")
            righe = ['BEGIN:VCALENDAR', 'BEGIN:VEVENT', 'UID:e@uni', 'DTSTART;TZID=Europe/Rome:20270222T100000', 'DTEND;TZID=Europe/Rome:20270222T110000', 'SUMMARY:' + TIT, *altro, 'BEGIN:VALARM', 'TRIGGER:' + trigger, 'ACTION:DISPLAY', 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR']
            pg.locator('input[accept^=".ics"]').set_input_files({'name': 'esami.ics', 'mimeType': 'text/calendar', 'buffer': '\r\n'.join(righe).encode()})
            pg.get_by_role('button', name='Nessuna categoria').click(); pg.wait_for_function("() => Stato.tutti('evento').length === 1"); return pg
        def alle(pg, t): pg.clock.set_fixed_time(t.strftime('%Y-%m-%dT%H:%M:%S+01:00'))
        def prova(nome, pg, quando):
            alle(pg, quando - dt.timedelta(minutes=2)); pg.evaluate(APP); alle(pg, quando - dt.timedelta(minutes=1)); presto = pg.evaluate(APP)
            tel = pg.evaluate(TEL); alle(pg, quando + dt.timedelta(seconds=20)); ora = pg.evaluate(APP); alle(pg, quando + dt.timedelta(minutes=1)); dopo = pg.evaluate(APP)
            ok(TIT not in presto and ora.count(TIT) == 1 and TIT not in dopo, '%s, %s: nell’app suona una volta, alle %s (%r)' % (L, nome, quando.strftime('%d/%m %H:%M'), ora[:60]))
            ok([quando.strftime('%Y-%m-%dT%H:%M'), TIT] in tel and len(tel) == 1, '%s, %s: sul telefono parte per la stessa ora (%s)' % (L, nome, tel))
        for trigger, prima in CASI: prova(trigger, apri(trigger), INIZIO - prima)
        # una serie: l'avviso della terza volta, una settimana prima, cade con la seconda
        prova('serie, -P1W', apri('-P1W', 'RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=4'), INIZIO + dt.timedelta(days=7))
        # quanto avanti si guarda: come prima finché non c'è un avviso lontano
        FIN = "() => { const v = occorrenzeTra, l = []; occorrenzeTra = (a, z) => { l.push((z - Date.now()) / 864e5); return v(a, z); }; try { controllaAvvisi(); Notifiche.calcola(); } finally { occorrenzeTra = v; } return l; }"
        for trigger, atteso in (('-PT15M', [3, 4]), ('-P1D', [3, 4])):
            r = [round(x, 2) for x in apri(trigger).evaluate(FIN)[:2]]; ok(r == atteso, '%s, %s: si guardano gli stessi giorni di prima (%s)' % (L, trigger, r))
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
