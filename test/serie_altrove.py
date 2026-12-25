"""25/12/2026 (rilievo di D): si modifica una ripetizione di un evento mentre su un altro dispositivo la serie cambia ora o giorno. Prima lo spostamento scritto qui si sommava all'ora nuova:
serie delle 9, qui 11:00, di là 14:00 → 16:00, un'ora mai scritta da nessuno. Inizio e fine ora vanno insieme, come un campo solo. Dai pulsanti, 360 px, due serie inventate (IT, EN), rete chiusa.
- S1 ora cambiata qui e di là: niente salvato, il foglio lo dice e mostra la ripetizione com'è ora; il secondo «Salva» senza altro non la sposta; S2 «Rimetti il mio» riporta l'ora e il giorno scritti qui;
- S3 lo stesso se qui cambia solo la durata, o solo il giorno; S4 qui solo il titolo: non chiede, e la ripetizione staccata prende l'ora (e il giorno) di adesso, non quella di prima;
- S7 la ripetizione toccata è stata eliminata di là: con «Solo questo evento» non ricompare; se è stata staccata, il salvataggio va su quella, senza doppioni;
- S8 evento singolo, qui l'inizio e di là la fine: chiede, e non si salva mai una fine prima dell'inizio, nemmeno se si salva prima e si sincronizza dopo; S9 eventi già salvati così (o arrivati da un file): ogni vista si apre;
- S5 la stessa ora sui due: resta quella; S6 cambio dell'ora legale: spostando di una settimana la serie resta alla sua ora.
Uso: python3 test/serie_altrove.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % str(dato)[:300]))
    if not c: err.append(m)
# di là: `Serie.sposta` vera su una copia, poi l'ingresso della sincronizzazione
DILA = """([dI, dF, c]) => { const viva = Stato.rec.get('ev1'), r = JSON.parse(JSON.stringify(viva)), salva = Stato.salva; if (dI || dF) { Stato.salva = () => undefined; try { Serie.sposta(r, dI, dF); } finally { Stato.salva = salva; } }
  Object.assign(r, c || {}); r.updatedAt = Math.max(Date.now(), viva.updatedAt) + 5; if (r.mt) for (const k of [...Object.keys(r.mt), 'inizio', 'fine', 'rrule', ...Object.keys(c || {})]) r.mt[k] = r.updatedAt; Stato.unisci([r], 'unisci', true); }"""
TUTTI = "() => Stato.tutti('evento').map(e => [e.titolo, e.inizio, e.fine, !!e.rrule, (e.exdate || []).join()]).sort((a, b) => b[3] - a[3])"
CONF = '(inizio, fine). Ricontrolla, poi salva.'

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for nome, giorni in (('Fisica', [0]), ('Contract law', None)):   # con e senza i giorni della settimana scelti
        print(nome); EV = {'id': 'ev1', 'type': 'evento', 'updatedAt': 0, 'titolo': nome, 'inizio': '2027-01-11T09:00', 'fine': '2027-01-11T10:00', 'tuttoIlGiorno': False, 'promemoria': [], 'checklist': [], 'rrule': {'freq': 'W', 'interval': 1, **({'byday': giorni} if giorni else {})}}
        def apri(giorno='2027-01-25'):   # la ripetizione che si tocca nel calendario: prima è un lunedì, la terza
            x = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); chiudi_rete(x, forza=True); pg = x.new_page(); pg.on('pageerror', lambda e: ok(False, 'pageerror ' + str(e)))
            pg.clock.install(time='2026-12-25T09:00:00+01:00'); pg.set_default_timeout(8000); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("e => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); Stato.salva(e, true); }", EV)
            pg.evaluate("g => { const o = occorrenzeDelGiorno(daYmd(g))[0]; apriEvento(o.ev, o); }", giorno); pg.locator('.foglio').wait_for(); return pg
        def metti(pg, tipo, i, v): c = pg.locator('.foglio input[type=%s]' % tipo).nth(i); c.fill(v); c.dispatch_event('change')
        def salva(pg, quale='Tutta la serie'): pg.locator('.foglio-testa button', has_text='Salva').last.click(); pg.locator('dialog[open] button', has_text=quale).last.click()
        chiuso = lambda pg: pg.locator('.foglio').wait_for(state='detached'); tutti = lambda pg: pg.evaluate(TUTTI)
        campi = lambda pg: [pg.locator('.foglio input[type=%s]' % t).nth(i).input_value() for i in (0, 1) for t in ('date', 'time')]
        def detto(pg):
            try: pg.wait_for_function("f => document.getElementById('avvisi').textContent.includes(f)", arg=CONF, timeout=4000); return True
            except Exception: return False
        S = lambda i, f, ex='', t=nome: [t, i, f, True, ex]

        for quale in ('Tutta la serie', 'Solo questo evento'):
            pg = apri(); metti(pg, 'time', 0, '11:00'); pg.evaluate(DILA, [300, 300, None]); salva(pg, quale); s = detto(pg); r = tutti(pg)
            ok(s and r == [S('2027-01-11T14:00', '2027-01-11T15:00')], 'S1 «%s», 11:00 qui e 14:00 di là: niente salvato, il foglio lo dice' % quale, [r, pg.locator('#avvisi').inner_text()])
            if s:
                ok(campi(pg) == ['2027-01-25', '14:00', '2027-01-25', '15:00'], 'S1 il foglio mostra la ripetizione com’è ora', campi(pg)); q = pg.locator('.qui-avevi').inner_text(); ok('11:00' in q and '12:00' in q and '25 gennaio' in q, 'S1 «Qui avevi scritto» dice giorno e ora', q)
                salva(pg, quale); chiuso(pg); r = tutti(pg); ok(r == ([S('2027-01-11T14:00', '2027-01-11T15:00')] if quale[0] == 'T' else [S('2027-01-11T14:00', '2027-01-11T15:00', '2027-01-25'), [nome, '2027-01-25T14:00', '2027-01-25T15:00', False, '']]), 'S1 il secondo «Salva» non sposta niente', r)
            pg.context.close()
        for che, tocca, dopo, serie in (('l’ora', lambda pg: metti(pg, 'time', 0, '11:00'), ['2027-01-25', '11:00', '2027-01-25', '12:00'], ['2027-01-11T11:00', '2027-01-11T12:00']),
                ('la durata', lambda pg: metti(pg, 'time', 1, '10:45'), ['2027-01-25', '09:00', '2027-01-25', '10:45'], ['2027-01-11T09:00', '2027-01-11T10:45']),
                ('il giorno', lambda pg: metti(pg, 'date', 0, '2027-01-26'), ['2027-01-26', '09:00', '2027-01-26', '10:00'], ['2027-01-12T09:00', '2027-01-12T10:00'])):
            pg = apri(); tocca(pg); pg.evaluate(DILA, [300, 300, None]); salva(pg); s = detto(pg); r = tutti(pg); ok(s and r == [S('2027-01-11T14:00', '2027-01-11T15:00')], 'S3 qui solo %s: niente salvato, il foglio lo dice' % che, r)
            if s:
                pg.locator('.qui-avevi button', has_text='Rimetti il mio').click(); pg.wait_for_function("h => [...document.querySelectorAll('.foglio input[type=time]')].map(x => x.value).join() === h", arg=dopo[1] + ',' + dopo[3]); ok(campi(pg) == dopo and tutti(pg)[0][1] == '2027-01-11T14:00', 'S2 «Rimetti il mio», %s: torna nel foglio, non ancora salvato' % che, [campi(pg), tutti(pg)])
                salva(pg); chiuso(pg); r = tutti(pg); ok(r == [S(*serie)], 'S2 e «Salva» vale per tutta la serie', r)
                if giorni: ok(pg.evaluate("() => Stato.prendi('ev1').rrule.byday") == [1 if che == 'il giorno' else 0], 'S2 i giorni della settimana seguono')
            pg.context.close()
        # S4: qui solo il titolo
        for nota, m, i, f, g in (('di là alle 14', 300, '2027-01-11T14:00', '2027-01-11T15:00', '2027-01-25'), ('di là due giorni dopo', 2880, '2027-01-13T09:00', '2027-01-13T10:00', '2027-01-27')):
            for quale in ('Tutta la serie', 'Solo questo evento'):
                pg = apri(); pg.locator('.foglio .titolo-grande').fill('Aula nuova'); pg.evaluate(DILA, [m, m, None]); salva(pg, quale); chiuso(pg); r = tutti(pg)
                ok(r == ([S(i, f, t='Aula nuova')] if quale[0] == 'T' else [S(i, f, g), ['Aula nuova', g + i[10:], g + f[10:], False, '']]), 'S4 «%s», qui il titolo, %s: non chiede e valgono tutti e due' % (quale, nota), r); pg.context.close()
        # S5, S6
        pg = apri(); metti(pg, 'time', 0, '11:00'); pg.evaluate(DILA, [120, 120, None]); salva(pg); chiuso(pg); r = tutti(pg); ok(r == [S('2027-01-11T11:00', '2027-01-11T12:00')], 'S5 le 11 qui e di là: restano le 11', r); pg.context.close()
        for da, a, i in (('2027-03-22', '2027-03-29', '2027-01-18'), ('2027-10-25', '2027-11-01', '2027-01-18'), ('2027-10-25', '2027-11-02', '2027-01-19')):
            pg = apri(da); metti(pg, 'date', 0, a); salva(pg); chiuso(pg); r = tutti(pg); ok(r == [S(i + 'T09:00', i + 'T10:00')], 'S6 dal %s al %s: la serie resta alle 9' % (da, a), r); pg.context.close()
        pg = apri('2027-03-22'); metti(pg, 'date', 0, '2027-03-30'); pg.evaluate(DILA, [300, 300, None]); salva(pg); s = detto(pg); ok(s and campi(pg) == ['2027-03-22', '14:00', '2027-03-22', '15:00'], 'S6 e se di là cambia l’ora, chiede', tutti(pg)); pg.context.close()
        pg = apri('2027-04-05'); metti(pg, 'time', 0, '11:00'); salva(pg); chiuso(pg); r = tutti(pg); ok(r == [S('2027-01-11T11:00', '2027-01-11T12:00')], 'S6 una ripetizione dopo il cambio dell’ora: 11:00 anche a gennaio', r); pg.context.close()
        # S7: qui il titolo, «Solo questo evento»
        STACCA = "c => { const viva = Stato.rec.get('ev1'), r = JSON.parse(JSON.stringify(viva)); r.exdate = c.via; r.updatedAt = Date.now() + 5; if (r.mt) r.mt = undefined; Stato.unisci([r, ...c.figli.map((f, i) => ({ ...r, rrule: undefined, exdate: undefined, serieId: 'ev1', id: 'ev-s' + i, ...f }))], 'unisci', true); }"
        via = {'via': ['2027-01-25'], 'figli': []}; LA = {'inizio': '2027-01-25T16:00', 'fine': '2027-01-25T17:00'}
        def titolo(c): pg = apri(); pg.locator('.foglio .titolo-grande').fill('Aula nuova'); pg.evaluate(STACCA, c); salva(pg, 'Solo questo evento'); return pg
        def frase(pg, f):
            try: pg.wait_for_function("f => document.getElementById('avvisi').textContent.includes(f)", arg=f, timeout=4000); return True
            except Exception: return False
        SER = S('2027-01-11T09:00', '2027-01-11T10:00', '2027-01-25')
        pg = titolo(via); f = frase(pg, 'Questo evento non c’è più: è stato eliminato da un altro dispositivo.'); r = tutti(pg); ok(f and r == [SER] and pg.locator('.foglio').count() == 1, 'S7 ripetizione eliminata di là: non ricompare, il foglio lo dice', r); pg.context.close()
        pg = titolo({**via, 'figli': [LA]}); chiuso(pg); r = tutti(pg); ok(r == [SER, ['Aula nuova', *LA.values(), False, '']], 'S7 ripetizione staccata di là alle 16: il titolo va su quella, nessun doppione', r); pg.context.close()
        pg = titolo({**via, 'figli': [{**LA, 'titolo': 'Di là'}]}); f = frase(pg, 'Cambiato su un altro dispositivo: «Di là» (titolo). Ricontrolla, poi salva.'); r = tutti(pg); ok(f and r == [SER, ['Di là', *LA.values(), False, '']] and campi(pg)[1] == '16:00', 'S7 staccata e col titolo cambiato: si apre quella, con l’avviso', r)
        if f: pg.locator('.qui-avevi button', has_text='Rimetti il mio').click(); pg.wait_for_function("() => document.querySelector('.foglio .titolo-grande')?.value === 'Aula nuova'"); pg.locator('.foglio-testa button', has_text='Salva').last.click(); chiuso(pg); r = tutti(pg); ok(r == [SER, ['Aula nuova', *LA.values(), False, '']], 'S7 «Rimetti il mio» e «Salva» valgono sulla staccata', r)
        pg.context.close()
        pg = titolo({'via': ['2027-01-25', '2027-02-01'], 'figli': [{'inizio': '2027-02-01T16:00', 'fine': '2027-02-01T17:00'}]}); f = frase(pg, 'Questo evento non c’è più'); r = tutti(pg); ok(f and sorted(x[0] for x in r) == [nome, nome], 'S7 eliminata questa e staccata un’altra: quella non si tocca', r); pg.context.close()
        # S8, S9
        def uno(): pg = apri(); pg.keyboard.press('Escape'); chiuso(pg); pg.evaluate("e => { Stato.salva({ ...e, id: 'ev2', titolo: 'Solo', rrule: undefined }, true); Stato.elimina('ev1'); apriEvento(Stato.prendi('ev2')); }", EV); pg.locator('.foglio').wait_for(); return pg
        FINE = "f => { const r = JSON.parse(JSON.stringify(Stato.rec.get('ev2'))); r.fine = f; r.updatedAt = Date.now() + 5; r.mt = undefined; Stato.unisci([r], 'unisci', true); }"
        su = lambda pg: pg.locator('.foglio-testa button', has_text='Salva').last.click()
        for di_la, che in (('2027-01-11T09:45', 'finirebbe prima dell’inizio'), ('2027-01-11T12:00', 'andrebbe d’accordo')):
            pg = uno(); metti(pg, 'time', 0, '09:50'); metti(pg, 'time', 1, '10:00'); pg.evaluate(FINE, di_la); su(pg); f = detto(pg); r = tutti(pg); ok(f and r == [['Solo', '2027-01-11T09:00', di_la, False, '']] and campi(pg)[1::2] == ['09:00', di_la[11:]], 'S8 evento singolo, qui l’inizio e di là la fine (%s): chiede' % che, r)
            if f: pg.locator('.qui-avevi button', has_text='Rimetti il mio').click(); pg.wait_for_function("() => document.querySelector('.foglio input[type=time]')?.value === '09:50'"); su(pg); chiuso(pg); r = tutti(pg); ok(r == [['Solo', '2027-01-11T09:50', '2027-01-11T10:00', False, '']], 'S8 «Rimetti il mio» rimette tutti e due', r)
            pg.context.close()
        pg = uno(); metti(pg, 'time', 0, '09:50'); metti(pg, 'time', 1, '10:00'); prima = pg.evaluate("() => JSON.parse(JSON.stringify(Stato.rec.get('ev2')))"); su(pg); chiuso(pg); pg.evaluate("r => { r.fine = '2027-01-11T09:45'; r.updatedAt = Date.now() + 5; Stato.unisci([r], 'unisci', true); }", prima); r = tutti(pg); ok(r[0][1] <= r[0][2], 'S8 salvato qui e di là, poi la sincronizzazione: mai la fine prima dell’inizio', r)
        pg.evaluate("() => { const r = Stato.prendi('ev2'); r.inizio = '2026-12-25T15:00'; r.fine = '2026-12-25T14:00'; Stato.salva(r); }")
        for v in ('oggi', 'giorno', 'settimana', 'mese', 'agenda'): pg.evaluate("v => v === 'oggi' ? vai('oggi') : vai('cal', v, oggi())", v); ok('Solo' in pg.locator('main, #app, body').first.inner_text(), 'S9 fine prima dell’inizio, vista «%s»: si apre e lo mostra' % v)
        pg.context.close()
    b.close()
print('\n%s' % ('TUTTO OK' if not err else '%d FALLITI' % len(err))); raise SystemExit(1 if err else 0)
