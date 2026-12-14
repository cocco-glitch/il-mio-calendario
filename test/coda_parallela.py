"""Coda dei quiz con più passi insieme (14/12/2026, fusione F2, intervento 3: docs/scouting/2026-12-14-fusione-artefatti.md).
Runner vero (CodaQuizRunner.avanzaN) con il cervello simulato, che risponde con un ritardo per tenere i passi in volo insieme.
- A: con 3 unità in coda e 3 passi insieme, ogni passo lavora un'unità diversa (prossimo() marca in_esecuzione nella stessa transazione).
- B: mentre i passi sono in volo il lease è tenuto: un'altra scheda non lo prende; dopo l'ultimo passo è libero.
- C: il lease non si libera quando finisce il primo passo (contatore dei passi in volo): un passo lento tiene il lease.
- D: con una sola unità dovuta avanzaN fa un passo solo (come avanza), senza `tutti`.
- E: fuori da claude.ai IA.paralleli vale 1 (la PWA non cambia comportamento).
Universalità: testi di due materie (fisica, biologia) e in due lingue."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREP = r"""
window._unita3 = async acc => { await CodaQuiz.svuotaTutto(); const ids = [];
  const testi = [['Velocita', 'La velocità media è il rapporto tra lo spostamento e l’intervallo di tempo impiegato a percorrerlo.'],
    ['Mitosi', 'La mitosi è il processo con cui una cellula si divide in due cellule figlie geneticamente identiche alla cellula madre.'],
    ['Osmosis', 'Osmosis is the movement of water across a semipermeable membrane from a dilute solution to a concentrated one.']];
  for (const [nome, t] of testi) { const l = await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: nome.toLowerCase(), versione: 'v1' }, { quantita: 2, argomento: nome }, Date.now(),
    { pagine: [{ n: 1, testo: t }], pagineVuote: 0 }); ids.push(l.id); await new Promise(r => setTimeout(r, 3)); }
  return ids; };
// cervello simulato lento: ogni chiamata aspetta `ms` (il primo passo può essere più lento degli altri)
window._lento = (ms) => { const base = mockCervello({ prov: 'mock' }); let n = 0; return async (m, o) => { const k = n++; await new Promise(r => setTimeout(r, typeof ms === 'function' ? ms(k) : ms)); return base(m, o); }; };
0
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar')
    pg.evaluate("caricaStrumentiQuiz()"); pg.wait_for_function("() => typeof CodaQuiz !== 'undefined' && typeof CodaQuizRunner !== 'undefined'")
    pg.evaluate(PREP)
    ACC = pg.evaluate("CodaQuiz.accountAttuale()")

    # A + B: 3 passi insieme su 3 unità; durante il volo un'altra scheda prova a prendere il lease
    ab = pg.evaluate("""async acc => { const ids = await _unita3(acc);
      const corsa = CodaQuizRunner.avanzaN(acc, undefined, { chiama: _lento(300), soloLavori: ids, paralleli: 3 });
      await new Promise(r => setTimeout(r, 1000));
      const altraDurante = await CodaQuiz.acquisisciLease(acc, 'altra-scheda', Date.now(), 120000);
      const r = await corsa;
      const altraDopo = await CodaQuiz.acquisisciLease(acc, 'altra-scheda', Date.now(), 120000); await CodaQuiz.rilasciaLease(acc, 'altra-scheda');
      const lavori = (r.tutti || []).map(x => x.lavoro && x.lavoro.id).filter(Boolean);
      return { n: (r.tutti || []).length, distinti: new Set(lavori).size, esiti: (r.tutti || []).map(x => x.esito), altraDurante, altraDopo, esito: r.esito }; }""", ACC)
    ok(ab['n'] == 3 and ab['distinti'] == 3, 'A: 3 passi insieme, 3 unità diverse (%s)' % ab)
    ok(all(e in ('checkpoint', 'completato') for e in ab['esiti']) and ab['esito'] in ('checkpoint', 'completato'), 'A: ogni passo salva il suo lotto (%s)' % ab['esiti'])
    ok(ab['altraDurante'] is False and ab['altraDopo'] is True, 'B: lease tenuto durante il volo e libero dopo (%s)' % ab)

    # C: il primo passo finisce presto, gli altri due tardi: a metà corsa il lease è ancora tenuto
    c = pg.evaluate("""async acc => { const ids = await _unita3(acc);
      const corsa = CodaQuizRunner.avanzaN(acc, undefined, { chiama: _lento(k => k === 0 ? 20 : 2500), soloLavori: ids, paralleli: 3 });
      let primoFinito = false;
      for (let i = 0; i < 60 && !primoFinito; i++) { await new Promise(r => setTimeout(r, 100)); primoFinito = (await CodaQuiz.lista(acc)).some(x => x.stato !== 'in_esecuzione' && (x.checkpoint || []).length); }
      const altra = await CodaQuiz.acquisisciLease(acc, 'altra-scheda', Date.now(), 120000);
      await corsa; return { primoFinito, altra }; }""", ACC)
    ok(c['primoFinito'] and c['altra'] is False, 'C: finito il primo passo il lease resta agli altri due (%s)' % c)

    # D: una sola unità dovuta → un passo, senza `tutti`
    d = pg.evaluate("""async acc => { const ids = await _unita3(acc);
      const r = await CodaQuizRunner.avanzaN(acc, undefined, { chiama: _lento(10), soloLavori: [ids[1]], paralleli: 3 });
      return { tutti: 'tutti' in r, arg: r.lavoro && r.lavoro.specifica.argomento }; }""", ACC)
    ok(d['tutti'] is False and d['arg'] == 'Mitosi', 'D: con un\'unità sola un passo solo (%s)' % d)

    ok(pg.evaluate("IA.paralleli") == 1, 'E: fuori da claude.ai IA.paralleli = 1')
    ok(not pagina_err, 'nessun errore JS (%s)' % pagina_err[:2])
    b.close()

print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
