"""26/12/2026: un avviso importato una settimana prima si leggeva «10080 minuti prima». Ora «7 giorni prima», «3 ore prima», coi singolari giusti; un conto non tondo resta in minuti.
Dai comandi veri: «Importa .ics», poi il foglio dell'evento: stesso testo sul pulsante dell'avviso, fra le scelte di «+ Aggiungi avviso» e nel riquadro «Qui avevi scritto»; salvare non cambia i minuti;
a 360 e 430 px e con testo 1,25 il pulsante resta nel foglio. IT ed EN, dati inventati, rete chiusa. Uso: python3 test/avvisi_testo.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
SCELTE = {0: "All'ora dell'evento", 5: '5 minuti prima', 10: '10 minuti prima', 30: '30 minuti prima', 60: '1 ora prima', 120: '2 ore prima', 1440: '1 giorno prima', 2880: '2 giorni prima'}
TESTI = {**SCELTE, 1: '1 minuto prima', 45: '45 minuti prima', 90: '90 minuti prima', 180: '3 ore prima', 720: '12 ore prima', 1500: '25 ore prima', 1441: '1441 minuti prima', 4320: '3 giorni prima', 10080: '7 giorni prima', 40320: '28 giorni prima'}
# avviso nel file, minuti, testo
FILE = [('-P1W', 10080, '7 giorni prima'), ('-P1D', 1440, '1 giorno prima'), ('-PT1H', 60, '1 ora prima'), ('-PT36H', 2160, '36 ore prima'), ('-PT100M', 100, '100 minuti prima')]

with sync_playwright() as p:
    b = p.chromium.launch()
    for L, TIT in (('it', 'Esame di chimica'), ('en', 'Contract law exam')):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.set_fixed_time('2027-01-04T12:00:00+01:00')
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { UI.altroSez = 'calendario'; vai('altro'); }")
        righe = ['BEGIN:VCALENDAR', 'BEGIN:VEVENT', 'UID:e@uni', 'DTSTART;TZID=Europe/Rome:20270222T100000', 'DTEND;TZID=Europe/Rome:20270222T110000', 'SUMMARY:' + TIT] + [r for t, _, _ in FILE for r in ('BEGIN:VALARM', 'TRIGGER:' + t, 'ACTION:DISPLAY', 'END:VALARM')] + ['END:VEVENT', 'END:VCALENDAR']
        pg.locator('input[accept^=".ics"]').set_input_files({'name': 'esami.ics', 'mimeType': 'text/calendar', 'buffer': '\r\n'.join(righe).encode()})
        pg.get_by_role('button', name='Nessuna categoria').click(); pg.wait_for_function("() => Stato.tutti('evento').length === 1")
        def foglio(): pg.evaluate("() => apriEvento(Stato.tutti('evento')[0])"); pg.wait_for_selector('.foglio .titolo-grande'); pg.locator('.ev-altri > summary').click()
        chip = pg.locator('.gruppo:has(.gruppo-titolo:text("Avvisi")) .chip.attivo'); att = [t for _, _, t in sorted(FILE, key=lambda x: x[1])]
        foglio(); r = [t.replace('✕', '').strip() for t in chip.all_inner_texts()]; ok(r == att, '%s, dal file .ics al foglio: %s' % (L, r))
        sel = pg.locator('.gruppo:has(.gruppo-titolo:text("Avvisi")) select'); r = sel.locator('option').all_inner_texts(); ok(r == ['+ Aggiungi avviso'] + list(SCELTE.values()), '%s, le scelte restano quelle di prima, con le stesse parole (%d)' % (L, len(r)))
        sel.select_option('2880'); r = [t.replace('✕', '').strip() for t in chip.all_inner_texts()]; ok('2 giorni prima' in r and len(r) == 6, '%s, scelto «2 giorni prima»: il pulsante dice lo stesso (%s)' % (L, r))
        for w in (360, 430):
            for z in (1, 1.25):
                pg.set_viewport_size({'width': w, 'height': 780}); pg.evaluate("async z => { await Stato.salva({ ...imp(), scala: z }, true); applicaTema(); }", z)
                fuori = pg.evaluate("() => { const f = document.querySelector('.foglio').getBoundingClientRect(); return [...document.querySelectorAll('.foglio .chip.attivo')].filter(c => { const r = c.getBoundingClientRect(); return r.width && (r.left < f.left || r.right > f.right || c.scrollWidth > c.clientWidth + 1); }).length; }"); ok(fuori == 0, '%s, %d px, testo %s: ogni avviso sta nel foglio' % (L, w, z))
        pg.click('.foglio-testa >> text=Salva'); pg.wait_for_selector('.foglio', state='detached')
        r = pg.evaluate("() => Stato.tutti('evento')[0].promemoria"); ok(r == sorted([m for _, m, _ in FILE] + [2880]), '%s, salvato: i minuti sono quelli (%s)' % (L, r)); ctx.close()
    pg = b.new_page(); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    r = {m: pg.evaluate("m => testoPromemoria(m)", m) for m in TESTI}; ok(r == TESTI, 'ogni conto, coi singolari (%s)' % {m: t for m, t in r.items() if t != TESTI[m]})
    r = pg.evaluate("() => diciCampo('promemoria', [30, 10080])"); ok(r == '30 minuti prima\n7 giorni prima', 'riquadro «Qui avevi scritto»: stesse parole (%r)' % r)
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
