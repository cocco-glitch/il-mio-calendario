"""Accorgimento 4a (06/12/2026): registro di calibrazione = i log per elemento già esistenti, più due cose che mancavano.
- A: il modo della carta (gira/scelta/scrivi) è il 5° elemento del log, compreso il ripiego «Scelta → Gira» con poche carte.
- B: i tentativi dei quiz restano fino a 30 (prima 10): una domanda difficile resta rigiocabile.
- C: contratto di riproduzione. Rigiocando il log da zero con Fsrs.passo si ritrovano ESATTAMENTE d e s salvati, per
  carte, sezioni di appunti, sotto-step, concetti e domande dei quiz (giorni locali, voto 0 = esposto e ripartenza,
  quiz arrotondati a 3 decimali, giorno del tentativo = giorno locale del ts). Se cambia W, Fsrs.passo o
  l'arrotondamento senza aggiornare il contratto in DECISIONI, questo test fallisce.
- D: a 360 px la sessione delle carte non scorre in orizzontale."""
import functools, http.server, json, os, threading
from playwright.sync_api import sync_playwright

RADICE = os.environ.get('IMC_TEST_DIST', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=RADICE))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Contratto di riproduzione (DECISIONI v0.79.0): log [giorno, voto, …] → stato FSRS.
REPLAY = """([log, opz = {}]) => { let st = null, prev = null;
  const gg = (a, b) => Math.max(0, Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5));
  for (const e of log) {
    if (e[1] === 0) { st = null; prev = null; continue; }            // voto 0 = solo esposto: il primo voto vero riparte da zero
    st = Fsrs.passo(st, e[1], prev ? gg(prev, e[0]) : 0);
    if (opz.arrotonda) st = { d: Math.round(st.d * 1000) / 1000, s: Math.round(st.s * 1000) / 1000 };
    prev = e[0];
  }
  return st; }"""
UGUALE = "([a, b]) => !!a && !!b && a.d === b.d && a.s === b.s"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-01T10:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => !!Studio.pkPiano() && Studio.pkStep().length >= 2")
    giorno = lambda g, h='10:00': pg.clock.set_system_time('%sT%s:00+01:00' % (g, h))

    # ---------- A: modo nel log, dall'interfaccia vera ----------
    CARTE = """([nome, n]) => { const m = Carte.nuovoMazzo(nome); for (let i = 0; i < n; i++) Stato.salva({ id: 'ca-' + nome + i, type: 'carta', updatedAt: 0, mazzo: m.id,
      f: 'Domanda ' + nome + ' ' + i, r: 'Risposta ' + nome + ' numero ' + i, tipo: 'base' }, true); return m.id; }"""
    MODI = "(mz) => Stato.tutti('memoria').filter(m => m.er.startsWith('carta:ca-' + mz)).map(m => [m.er, m.log.map(e => e[4] || null)])"
    pg.evaluate("() => { const i = imp(); i.modoCarte = 'scelta'; Stato.salva(i, true); }")
    pg.evaluate(CARTE, ['due', 2])
    pg.evaluate("() => avviaCarte(Carte.mazzi().filter(m => m.nome === 'due').map(m => m.id))")
    pg.wait_for_selector('.carte-mostra'); pg.click('.carte-mostra'); pg.click('.voto-3')
    ok(pg.evaluate(MODI, 'due')[0][1] == ['gira'], 'A: «Scelta» con 1 sola alternativa ripiega su «Gira», e nel log c’è «gira» (%s)' % pg.evaluate(MODI, 'due'))
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(150)

    pg.evaluate(CARTE, ['sei', 6])
    pg.evaluate("() => avviaCarte(Carte.mazzi().filter(m => m.nome === 'sei').map(m => m.id))")
    pg.wait_for_selector('.opzione')
    pg.locator('.opzione').first.click(); pg.locator('.carte-area .bottoni button', has_text='Avanti').click()
    pg.click('.carte-modi button:has-text("Scrivi")'); pg.wait_for_selector('.carte-campo')
    pg.fill('.carte-campo', 'non lo so'); pg.click('.carte-scrivi button'); pg.click('text=Era giusta')
    pg.click('.carte-modi button:has-text("Gira")'); pg.wait_for_selector('.carte-mostra')
    larga = pg.evaluate("document.documentElement.scrollWidth <= 360")
    pg.click('.carte-mostra'); pg.click('.voto-4')
    modi = sorted((x[1][0] for x in pg.evaluate(MODI, 'sei')), key=str)
    ok(modi == ['gira', 'scelta', 'scrivi'], 'A: una carta per modo → log con «scelta», «scrivi» e «gira» (%s)' % modi)
    ok(pg.evaluate("() => Stato.tutti('memoria').filter(m => m.er.startsWith('carta:ca-sei')).every(m => m.log[0].length === 5 && typeof m.log[0][3] === 'number')"),
       'A: il log tiene giorno, voto, –, secondi e modo (5 elementi)')
    ok(larga, 'D: a 360 px la sessione delle carte non scorre in orizzontale')
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(150)

    # ---------- B: tetto dei tentativi dei quiz ----------
    ok(pg.evaluate("Neuro.MAX_LOG") == 30, 'B: tetto dei tentativi per domanda = 30 (era 10)')

    # ---------- C1: carte (anche due ripassi nello stesso giorno, e un «Di nuovo») ----------
    seq = [('2026-11-01', 3), ('2026-11-01', 1), ('2026-11-03', 3), ('2026-11-09', 2), ('2026-11-20', 4), ('2026-12-28', 1), ('2026-12-29', 3)]
    pg.evaluate(CARTE, ['replay', 1])   # carta mai vista dalla sessione dell'interfaccia
    for g, v in seq:
        giorno(g); pg.evaluate("(v) => { const x = Carte.voci().find(y => y.c.id === 'ca-replay0' && !y.rev); Carte.valuta(x, v, 7, 'gira'); }", v)
    m = pg.evaluate("() => Stato.tutti('memoria').find(m => m.er === 'carta:ca-replay0')")
    r = pg.evaluate(REPLAY, [m['log'], {}])
    ok(len(m['log']) == len(seq) and pg.evaluate(UGUALE, [r, m]), 'C1: carte — il replay del log ritrova d e s esatti (%s vs %s)' % (r, {k: m[k] for k in ('d', 's')}))
    due = pg.evaluate("([m, st]) => { const d = new Date(m.ultimo + 'T12:00:00'); d.setDate(d.getDate() + (m.log[m.log.length - 1][1] === 1 ? 0 : Fsrs.intervallo(st.s, Ripassi.ritenzione(m.ultimo)))); return ymd(d); }", [m, r])
    ok(due == m['due'], 'C1: anche la scadenza si ritrova, con la ritenzione di quel giorno (%s = %s)' % (due, m['due']))

    # ---------- C2: sezione di un appunto ----------
    for g, v in [('2026-11-02', 2), ('2026-11-04', 3), ('2026-11-04', 4), ('2026-11-15', 1), ('2026-11-16', 3)]:
        giorno(g); pg.evaluate("(v) => Appunti.valutaSezione({ id: 'ap-calib' }, 's1', v)", v)
    m = pg.evaluate("() => Stato.prendi('mem-ap-calib-s1')")
    ok(pg.evaluate(UGUALE, [pg.evaluate(REPLAY, [m['log'], {}]), m]), 'C2: sezione di un appunto — replay esatto')

    # ---------- C3: sotto-step (apprendimento, ripasso, correzione dello stesso giorno, ripasso) ----------
    giorno('2026-11-12')
    k = pg.evaluate("() => { const t = Studio.trovaSotto('B2.2'); Studio.schedeDi(t.sub).filter(x => x.tipo === 'P').forEach(x => Studio.segna(x.id, { fatta: true, data: '2026-11-12', punteggio: 80 })); return t.k || 'B2.2'; }")
    pid = pg.evaluate("() => Studio.schedeDi(Studio.trovaSotto('B2.2').sub).find(x => x.tipo === 'P').id")
    for g, punti in [('2026-11-20', 40), ('2026-11-20', 90), ('2026-12-01', 60)]:
        giorno(g); pg.evaluate("([id, g, p]) => Studio.segna(id, { fatta: true, data: g, punteggio: p })", [pid, g, punti])
    m = pg.evaluate("() => Stato.tutti('memoria').find(m => m.er === 'sub:B2.2')")
    ok(m is not None and len(m['log']) == 3 and pg.evaluate(UGUALE, [pg.evaluate(REPLAY, [m['log'], {}]), m]),
       'C3: sotto-step — 3 voci nel log (la correzione sostituisce), replay esatto (%s)' % (m and m['log']))

    # ---------- C4: concetto (più quiz nello stesso giorno si sommano) ----------
    pg.evaluate("caricaMotoreStudio()"); pg.wait_for_function("() => typeof Concetti !== 'undefined'")
    m = pg.evaluate("""() => { let m; const base = { id: 'mem-con-calib', chiave: 'calib', sk: 'B2.2', etichetta: 'osmosi', ripiego: false };
      const E = (g, t, ill = 0) => [...Array(g).fill({ ok: true }), ...Array(t - g - ill).fill({ ok: false }), ...Array(ill).fill({ ok: false, caso: 'illusione_competenza' })];
      for (const [d, es] of [['2026-11-05', E(3, 4)], ['2026-11-05', E(2, 2)], ['2026-11-10', E(1, 4, 1)], ['2026-11-25', E(5, 5)]]) m = Concetti.aggiorna(m, base, es, d);
      return m; }""")
    ok(len(m['log']) == 3 and pg.evaluate(UGUALE, [pg.evaluate(REPLAY, [m['log'], {}]), m]), 'C4: concetto — una voce per giorno, replay esatto')

    # ---------- C5: domanda dei quiz (modo neuro), come registraStat; un tentativo a mezzanotte e mezza ----------
    tentativi = [('2026-11-01', '10:00', 3, True), ('2026-11-01', '18:00', 1, False), ('2026-11-02', '00:30', 2, True), ('2026-11-06', '09:00', 3, False),
                 ('2026-11-14', '21:00', 1, True), ('2026-11-30', '08:00', 3, True)] + [('2026-12-%02d' % (d + 1), '11:00', 2 + d % 2, d % 3 != 0) for d in range(24)]
    for g, h, cert, giusta in tentativi:
        giorno(g, h)
        pg.evaluate("""([cert, ok]) => { const r = window.__q || (window.__q = { neuro: undefined, log: [] }), oggi = ymd(new Date());
          r.log = Neuro.aggiungiTentativo(r.log, { ts: new Date().toISOString(), corretto: ok, livelloCertezza: cert, tempoRispostaMs: 4000 });
          const p = Neuro.pianifica(r.neuro, cert, ok, oggi, Ripassi.ritenzione(oggi));
          r.neuro = { iv: p.iv, ease: p.ease, due: p.due, reps: p.reps, ultimoCaso: p.ultimoCaso, d: p.d, s: p.s, ultimo: p.ultimo }; }""", [cert, giusta])
    q = pg.evaluate("() => window.__q")
    ok(len(tentativi) == 30 and len(q['log']) == 30, 'C5: 30 tentativi, tutti nel registro (col tetto vecchio ne restavano 10)')
    log = pg.evaluate("(l) => l.map(t => [ymd(new Date(t.ts)), Neuro.votoCaso(Neuro.caso(t.livelloCertezza, t.corretto), t.corretto)])", q['log'])
    ok(log[2][0] == '2026-11-02', 'C5: il tentativo delle 00:30 conta nel giorno locale (ts in UTC è ancora il giorno prima)')
    ok(pg.evaluate(UGUALE, [pg.evaluate(REPLAY, [log, {'arrotonda': True}]), q['neuro']]), 'C5: domanda dei quiz — replay esatto con arrotondamento a 3 decimali')
    pg.clock.set_system_time('2026-12-26T10:00:00+01:00')
    pg.evaluate("""() => { const r = window.__q; r.log = Neuro.aggiungiTentativo(r.log, { ts: new Date().toISOString(), corretto: true, livelloCertezza: 3, tempoRispostaMs: 1 }); }""")
    ok(pg.evaluate("() => window.__q.log.length") == 30, 'B: il 31° tentativo fa uscire il più vecchio (tetto 30)')

    ok(not [e for e in err if e.startswith('pageerror')], 'nessun errore di pagina')
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
