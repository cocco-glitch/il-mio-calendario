"""U-018 (09/12): specchio su Google Calendar.
- id in collisione: l'id Google si ricavava tenendo solo le cifre esadecimali dell'id («ev-1x2» e «ev-12» → «e1200»);
  ora un id non UUID usa un hash (gli UUID restano com'erano, niente doppioni sugli specchi esistenti) e l'evento
  copiato col vecchio id si cancella una volta;
- «Ricopia tutto» lasciava su Google i blocchi del piano non più attivi (orfani): la mappa degli inviati ripartiva vuota;
- l'interruttore di una categoria ricopiava tutto (una chiamata per evento): ora manda solo le differenze.
Google è simulato (fetch finto dentro la pagina, Drive.firma senza accesso vero)."""
import os, json
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FINTO = r"""
window.__gc = { cal: 'cal1', ev: {}, log: [] };
window.__finto = async (url, opz = {}) => {
  const u = new URL(url), G = window.__gc, m = opz.method || 'GET', j = (o, st = 200) => new Response(JSON.stringify(o), { status: st, headers: { 'content-type': 'application/json' } });
  if (/\/calendars\/[^/]+$/.test(u.pathname)) return j({ id: G.cal });
  const id = (u.pathname.match(/\/events\/?([^/]*)$/) || [])[1]; G.log.push(m + ' ' + id);
  if (m === 'PUT') { if (!G.ev[id]) return j({}, 404); G.ev[id] = JSON.parse(opz.body); return j(G.ev[id]); }
  if (m === 'POST') { const b = JSON.parse(opz.body); G.ev[b.id] = b; return j(b); }
  if (m === 'DELETE') { if (!G.ev[id]) return j({}, 404); delete G.ev[id]; return new Response(null, { status: 204 }); }
  return j({});
};
"""
EV = "(id, t, cat) => Stato.salva({ id, type: 'evento', updatedAt: 0, titolo: t, inizio: '2026-12-15T09:00', fine: '2026-12-15T10:00', tuttoIlGiorno: false, categoriaId: cat })"
CHIAMATE = "() => { const l = window.__gc.log; return { put: l.filter(x => x.startsWith('PUT')).length, post: l.filter(x => x.startsWith('POST')).length, del: l.filter(x => x.startsWith('DELETE')).length }; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(FINTO)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { Drive.firma = (u, o) => window.__finto(u, o); Object.defineProperty(navigator, 'onLine', { get: () => true }); const i = imp(); i.gcal = true; i.gcalId = 'cal1'; i.gcalCategorie = []; Stato.salva(i); }")
    pg.evaluate("() => { for (const e of Stato.tutti('evento')) Stato.elimina(e.id); localStorage.removeItem('imc-gcal-inviati'); }")
    pg.evaluate("async () => { await GCal.allinea(true); window.__gc.ev = {}; window.__gc.log = []; localStorage.removeItem('imc-gcal-inviati'); }")

    # 1. collisione: due id non UUID con le stesse cifre esadecimali
    pg.evaluate("(f) => { const ev = eval(f); ev('ev-1x2', 'Primo', 'cat-a'); ev('ev-12', 'Secondo', 'cat-a'); ev('11111111-2222-4333-8444-555555555555', 'Uuid', 'cat-b'); }", EV)
    pg.evaluate("GCal.allinea(true)")
    tit = sorted(x['summary'] for x in pg.evaluate("Object.values(window.__gc.ev)"))
    ok(tit == ['Primo', 'Secondo', 'Uuid'], 'due id con le stesse cifre esadecimali restano due eventi su Google (%s)' % tit)
    ok(pg.evaluate("!!window.__gc.ev['11111111222243338444555555555555']"), 'un id UUID tiene l\'id Google di prima (niente doppioni negli specchi esistenti)')

    # 2. migrazione: l'evento copiato col vecchio id («e1200») si cancella una volta, il nuovo resta
    pg.evaluate("""async () => { const G = window.__gc; G.ev = { e1200: { id: 'e1200', summary: 'Secondo (vecchio)' } }; G.log = [];
      localStorage.setItem('imc-gcal-inviati', JSON.stringify({ 'ev-12': 1 })); await GCal.allinea(); }""")
    tit = sorted(x['summary'] for x in pg.evaluate("Object.values(window.__gc.ev)"))
    ok('Secondo (vecchio)' not in tit and 'Secondo' in tit, 'migrazione: la copia col vecchio id sparisce, resta quella nuova (%s)' % tit)

    # 3. «Ricopia tutto» toglie i blocchi del piano rimasti su Google
    pg.evaluate("""async () => { const m = JSON.parse(localStorage.getItem('imc-gcal-inviati') || '{}'); m['piano:vecchio:1'] = 1; m['f:piano:vecchio:1'] = 'x';
      localStorage.setItem('imc-gcal-inviati', JSON.stringify(m)); window.__gc.log = []; await GCal.allinea(true); }""")
    m = pg.evaluate("JSON.parse(localStorage.getItem('imc-gcal-inviati'))")
    ok('piano:vecchio:1' not in m and pg.evaluate(CHIAMATE)['del'] >= 1, '«Ricopia tutto» cancella da Google il blocco del piano non più attivo (%s)' % pg.evaluate(CHIAMATE))

    # 4. interruttore di categoria: solo le differenze
    pg.evaluate("async () => { const i = imp(); i.gcalCategorie = ['cat-a']; Stato.salva(i); window.__gc.log = []; await GCal.allinea(); }")
    c = pg.evaluate(CHIAMATE)
    ok(c == {'put': 0, 'post': 0, 'del': 1} and not pg.evaluate("!!window.__gc.ev['11111111222243338444555555555555']"),
       'categoria tolta: 1 cancellazione, nessun reinvio degli altri (%s)' % c)
    pg.evaluate("async () => { const i = imp(); i.gcalCategorie = []; Stato.salva(i); window.__gc.log = []; await GCal.allinea(); }")
    c = pg.evaluate(CHIAMATE)
    ok(c['put'] + c['post'] <= 2 and c['del'] == 0 and pg.evaluate("!!window.__gc.ev['11111111222243338444555555555555']"),
       'categoria rimessa: torna solo il suo evento (%s)' % c)
    src = open(os.path.join(QUI, '..', 'src', '08-viste.ts'), encoding='utf-8').read()
    ok("salva({ gcalCategorie: Array.from(cats) }); GCal.allinea().catch" in src, 'l\'interruttore di categoria chiama l\'allineamento per differenze')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
