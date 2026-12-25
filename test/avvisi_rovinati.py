"""26/12/2026 (rilievo di D): un evento con gli avvisi di forma sbagliata («domani», 30, true, {a:1}, ["x"], arrivati da un file o da Drive) spegneva gli avvisi di TUTTI gli eventi:
nell'app, sul telefono e verso Google Calendar; il foglio di quell'evento non si apriva e l'esportazione .ics falliva. Contano solo i numeri di un vero elenco.
Per ogni forma: l'evento rovinato accanto a uno buono, IT ed EN. Orologio finto, rete chiusa, Google finto. Uso: python3 test/avvisi_rovinati.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
# forma -> avvisi che valgono
FORME = [('"domani"', []), ('30', []), ('true', []), ('{"a":1}', []), ('["x"]', []), ('null', []), ('[null,"30",{"a":1},[5],true]', []), ('["x",30]', [30]), ('[0,30]', [0, 30])]
METTI = """async ([f, tit, rotto]) => { for (const e of Stato.tutti('evento')) Stato.elimina(e.id);
  const ev = (id, titolo, promemoria) => Stato.salva({ id, type: 'evento', updatedAt: 0, titolo, inizio: '2027-02-22T10:00', fine: '2027-02-22T11:00', tuttoIlGiorno: false, categoriaId: '', promemoria }, true);
  ev('a-rotto', rotto, f); ev('b-buono', tit, [30]); await Stato.scritto(); }"""
APP = "() => { document.getElementById('avvisi').textContent = ''; controllaAvvisi(); return document.getElementById('avvisi').textContent; }"
TEL = "() => { try { return Notifiche.calcola().filter(n => n.chiave.startsWith('ev:')).map(n => n.chiave.split(':')[1] + ' ' + hm(new Date(n.at))).sort(); } catch (e) { return ['ERRORE ' + e.message]; } }"
GCAL = """async () => { const v = Drive.per, visti = {}; Drive.per = () => ({ ...v(), firma: async (u, o) => { const c = o && o.body ? JSON.parse(o.body) : {}; if (c.summary && c.reminders) visti[c.summary] = c.reminders.overrides.map(x => x.minutes);
    return new Response(JSON.stringify({ id: 'cal', items: [] }), { status: 200, headers: { 'content-type': 'application/json' } }); } });
  Stato.salva({ ...imp(), gcal: true, gcalId: 'cal', gcalCategorie: [] }, true); let e = ''; try { await GCal.allinea(true); } catch (x) { e = String(x); } finally { Drive.per = v; } return [visti, e]; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for L, TIT, ROTTO in (('it', 'Esame di chimica', 'Ricevimento'), ('en', 'Contract law exam', 'Office hours')):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx)
        pg = ctx.new_page(); pagina = []; pg.on('pageerror', lambda e: pagina.append(str(e))); pg.clock.set_fixed_time('2027-02-22T09:28:00+01:00')
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        for forma, valgono in FORME:
            pg.clock.set_fixed_time('2027-02-22T09:28:00+01:00'); pg.evaluate(METTI, [json.loads(forma), TIT, ROTTO]); n = '%s, %s: ' % (L, forma)
            tel = pg.evaluate(TEL); att = sorted(['b-buono 09:30'] + (['a-rotto 09:30'] if 30 in valgono else []) + (['a-rotto 10:00'] if 0 in valgono else []))
            ok(tel == att, n + 'sul telefono suona quello buono (%s)' % tel)
            try: pg.evaluate(APP); pg.clock.set_fixed_time('2027-02-22T09:30:20+01:00'); testo = pg.evaluate(APP)
            except Exception as e: testo = 'ERRORE ' + str(e)[:80]
            ok(testo.count(TIT) == 1 and (ROTTO in testo) == (30 in valgono), n + 'nell’app suona quello buono (%r)' % testo[:70])
            r = pg.evaluate(GCAL); ok(r == [{TIT: [30], ROTTO: valgono}, ''], n + 'Google Calendar li riceve tutti e due (%s)' % r)
            try: ics = pg.evaluate("async () => { await conIcs(); return esportaIcs(); }")
            except Exception as e: ics = 'ERRORE ' + str(e)[:80]
            ok(ics.count('BEGIN:VEVENT') == 2 and ics.count('BEGIN:VALARM') == 1 + len(valgono) and ics.count('TRIGGER:-PT30M') == 1 + valgono.count(30), n + 'l’esportazione .ics riesce (%r)' % ics[:40])
        # Google accetta da 0 a 40320 minuti (4 settimane), al più cinque avvisi: i negativi si scartano, quelli oltre valgono 4 settimane
        for forma, valgono in (([-30, 30], [30]), ([-1], []), ([40320, 40321, 50000, 10], [40320, 10]), ([-5, 0, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4])):
            pg.evaluate(METTI, [forma, TIT, ROTTO]); r = pg.evaluate(GCAL); ok(r == [{TIT: [30], ROTTO: valgono}, ''], '%s, %s: a Google Calendar arriva %s (%s)' % (L, forma, valgono, r))
        # il foglio dell'evento rovinato si apre dal calendario e, salvato, è a posto
        for forma in ('"domani"', '30'):
            pg.evaluate(METTI, [json.loads(forma), TIT, ROTTO])
            try: pg.evaluate("() => { vai('cal'); apriEvento(Stato.prendi('a-rotto')); }")
            except Exception as e: ok(False, '%s, %s: il foglio si apre (%s)' % (L, forma, str(e)[:80])); continue
            pg.wait_for_selector('.foglio .titolo-grande'); chip = pg.locator('.foglio .chip.attivo').filter(has_text='prima').count()
            pg.fill('.titolo-grande', ROTTO + ' 2'); pg.click('.foglio-testa >> text=Salva'); pg.wait_for_selector('.foglio', state='detached')
            r = pg.evaluate("() => { const e = Stato.prendi('a-rotto'); return [e.titolo, e.promemoria]; }"); ok(chip == 0 and r == [ROTTO + ' 2', []], '%s, %s: il foglio si apre, senza avvisi inventati, e si salva (%s)' % (L, forma, r))
        ok(not pagina, L + ': nessun errore di pagina (%s)' % pagina[:2]); ctx.close()
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
