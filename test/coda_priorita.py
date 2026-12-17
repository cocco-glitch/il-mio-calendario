"""Coda dei quiz del piano: prima l'unità toccata e 2 giri automatici di rigenerazione (09/12/2026, scelte dell'utente).
Caso dell'utente: Cinematica ferma a 14/15 (1 bocciata), «Rigenera» → la coda passava a «Massa, peso e densità», più vecchia in coda.
- A: dopo «Rigenera» su un'unità la coda prende quella, non la più vecchia in coda.
- B: anche «Riprendi» (unità in pausa) la mette in testa; la più recente toccata vince.
- C: «Rigenera tutte» (stessa priorità) va nell'ordine del piano e prima delle unità mai toccate.
- D: 3 lotti a vuoto non mettono più in pausa: 2 giri automatici (le sospese in archivio), poi la pausa con il motivo.
- E: un giro automatico che trova le domande chiude l'unità «completata».
- G (17/12, scelta dell'utente: con Claude un'unità va finita): 5 giri automatici, un lotto con domande li azzera; pausa solo dopo
    18 lotti di fila a vuoto, con un motivo che parla delle pagine e non di «altri modelli»; fuori da Claude restano 2 giri (D).
- F: runner vero (CodaQuizRunner.avanza, cervello simulato): «Rigenera» su Cinematica la completa prima di toccare Massa."""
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
window._dom = (pre, i) => ({ id: pre + '-' + i, motore: 'cervello', tipo: 'mcq', livello: 2, domanda: 'Domanda ' + pre + ' numero ' + i + ' sul moto?', opzioni: ['a', 'b', 'c', 'd', 'e'], esatta: 0, spiegazione: 's', fonte: 'p. 3' });
window._unita = async (acc, nome, quantita, attesa = 3) => { const l = await CodaQuiz.aggiungi(acc, { tipo: 'pdf', id: nome, versione: 'v1' }, { quantita, argomento: nome }); await new Promise(r => setTimeout(r, attesa)); return l; };
// un lotto del cervello sull'unità id: np pronte, ns sospese
window._lotto = async (acc, id, np, ns, tot) => {
  await CodaQuiz.acquisisciLease(acc, 'prova', Date.now(), 120000);
  const l = await CodaQuiz.prossimo(acc, 'prova', Date.now(), [id]);
  if (!l) { await CodaQuiz.rilasciaLease(acc, 'prova'); return null; }
  const k = (l.checkpoint || []).length + 1, pre = id.slice(-6) + 'L' + k;
  const x = await CodaQuiz.salvaCervello(acc, l.id, { id: 'cv-' + k, da: 1, richieste: Math.max(3, np + ns), ottenute: np, provider: 'p', modello: 'm', salvatoIl: Date.now() },
    Array.from({ length: np }, (_, i) => _dom(pre + 'p', i)), Array.from({ length: ns }, (_, i) => ({ domanda: _dom(pre + 's', i), motivo: 'bocciata di prova' })), tot, Date.now());
  await CodaQuiz.rilasciaLease(acc, 'prova'); return x;
};
window._chi = async (acc, ids) => { await CodaQuiz.acquisisciLease(acc, 'prova', Date.now(), 120000); const l = await CodaQuiz.prossimo(acc, 'prova', Date.now(), ids);
  if (l) await CodaQuiz.pausa(acc, l.id); await CodaQuiz.rilasciaLease(acc, 'prova'); return l ? l.specifica.argomento : null; };
0   // senza: Playwright chiamerebbe la funzione restituita dall'ultima espressione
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

    # A: Massa più vecchia, in coda; Cinematica 14 pronte + 1 sospesa per 3 lotti → (prima) in pausa
    a = pg.evaluate("""async acc => { await CodaQuiz.svuotaTutto();
      const M = await _unita(acc, 'Massa', 13), C = await _unita(acc, 'Cinematica', 15);
      await _lotto(acc, C.id, 14, 1, 15); await _lotto(acc, C.id, 0, 1, 15); await _lotto(acc, C.id, 0, 1, 15);
      let c = (await CodaQuiz.lista(acc)).find(x => x.id === C.id);
      // portiamo Cinematica in pausa come sulla base (i giri automatici li prova D)
      if (c.stato !== 'in_pausa') { await CodaQuiz.pausa(acc, C.id); c = (await CodaQuiz.lista(acc)).find(x => x.id === C.id); }
      const r = await CodaQuiz.rigeneraCoda(acc, C.id);
      const scelto = await _chi(acc, [M.id, C.id]);
      return { stato: r.stato, scelto, M: M.id, C: C.id }; }""", ACC)
    ok(a['stato'] == 'in_coda', 'A: «Rigenera» rimette Cinematica in coda (%s)' % a['stato'])
    ok(a['scelto'] == 'Cinematica', 'A: dopo «Rigenera» la coda prende Cinematica, non Massa più vecchia (%s)' % a['scelto'])

    # B: «Riprendi» su un'unità in pausa la mette in testa; la più recente toccata vince
    bb = pg.evaluate("""async acc => { await CodaQuiz.svuotaTutto();
      const X = await _unita(acc, 'Uno', 5), Y = await _unita(acc, 'Due', 5), Z = await _unita(acc, 'Tre', 5);
      await CodaQuiz.pausa(acc, Z.id); await CodaQuiz.pausa(acc, Y.id);
      await CodaQuiz.riprendi(acc, Z.id, Date.now()); const primo = await _chi(acc, [X.id, Y.id, Z.id]);
      await CodaQuiz.riprendi(acc, Z.id, Date.now()); await new Promise(r => setTimeout(r, 3)); await CodaQuiz.riprendi(acc, Y.id, Date.now());
      const secondo = await _chi(acc, [X.id, Y.id, Z.id]);
      return [primo, secondo]; }""", ACC)
    ok(bb == ['Tre', 'Due'], 'B: «Riprendi» mette l’unità in testa; tra due toccate vince la più recente (%s)' % bb)

    # C: «Rigenera tutte» con la stessa ora: nell'ordine del piano, prima delle unità mai toccate
    c = pg.evaluate("""async acc => { await CodaQuiz.svuotaTutto();
      const N = await _unita(acc, 'Nuova', 5), P = await _unita(acc, 'Prima', 5), S = await _unita(acc, 'Seconda', 5);
      for (const u of [P, S]) { await _lotto(acc, u.id, 4, 1, 5); await CodaQuiz.pausa(acc, u.id); }
      const ora = Date.now(); for (const u of [S, P]) await CodaQuiz.rigeneraCoda(acc, u.id, ora);
      const ids = [N.id, P.id, S.id], out = [];
      for (let i = 0; i < 3; i++) out.push(await _chi(acc, ids));
      return out; }""", ACC)
    ok(c == ['Prima', 'Seconda', 'Nuova'], 'C: «Rigenera tutte» nell’ordine del piano, poi le unità nuove (%s)' % c)

    # D: 3 lotti a vuoto → giro automatico 1, poi 2, poi pausa con il motivo
    d = pg.evaluate("""async acc => { await CodaQuiz.svuotaTutto();
      const U = await _unita(acc, 'Vuota', 6); const st = [];
      await _lotto(acc, U.id, 5, 0, 6);
      for (let g = 0; g < 3; g++) { let x; for (let i = 0; i < 3; i++) x = await _lotto(acc, U.id, 0, 2, 6);
        st.push({ stato: x.stato, auto: x.autoGiri || 0, sospese: (x.revisioni || []).filter(CodaQuiz.bocciata).length, archivio: (x.revisioniStoriche || []).length, msg: x.ultimoErrore }); }
      return st; }""", ACC)
    ok(d[0]['stato'] == 'in_coda' and d[0]['auto'] == 1 and d[0]['sospese'] == 0 and d[0]['archivio'] == 6 and 'Giro automatico 1 di 2' in (d[0]['msg'] or ''),
       'D: dopo 3 lotti a vuoto non va in pausa: giro automatico 1 di 2, sospese in archivio (%s)' % d[0])
    ok(d[1]['stato'] == 'in_coda' and d[1]['auto'] == 2 and 'Giro automatico 2 di 2' in (d[1]['msg'] or ''), 'D: giro automatico 2 di 2 (%s)' % d[1])
    ok(d[2]['stato'] == 'in_pausa' and d[2]['sospese'] == 6 and 'dopo 2 giri automatici' in (d[2]['msg'] or ''),
       'D: dopo i 2 giri si ferma con il motivo e «Rigenera» per le sospese (%s)' % d[2])
    d4 = pg.evaluate("""async acc => { const U = (await CodaQuiz.lista(acc)).find(x => x.specifica.argomento === 'Vuota');
      const r = await CodaQuiz.rigeneraCoda(acc, U.id); return [r.stato, r.autoGiri || 0]; }""", ACC)
    ok(d4 == ['in_coda', 0], '«Rigenera» a mano dopo la pausa: di nuovo 2 giri automatici disponibili (%s)' % d4)

    # G: con Claude (claudeRuntime presente) 5 giri, azzerati da un lotto con domande; pausa dopo 18 lotti di fila a vuoto
    g = pg.evaluate("""async acc => { await CodaQuiz.svuotaTutto(); const vero = window.claudeRuntime; window.claudeRuntime = () => ({ use: async () => null });
      try {
        const U = await _unita(acc, 'Lunga', 20), giri = []; await _lotto(acc, U.id, 2, 0, 20);
        for (let g = 0; g < 3; g++) { let x; for (let i = 0; i < 3; i++) x = await _lotto(acc, U.id, 0, 1, 20); giri.push([x.stato, x.autoGiri, x.ultimoErrore]); }
        const dopo = await _lotto(acc, U.id, 1, 0, 20);
        let x, n = 0; do { x = await _lotto(acc, U.id, 0, 1, 20); n++; } while (x && x.stato === 'in_coda' && n < 40);
        return { giri, azzera: [dopo.stato, dopo.autoGiri || 0], fine: [x.stato, n, (x.risultati || []).length, x.ultimoErrore] };
      } finally { window.claudeRuntime = vero; } }""", ACC)
    ok([x[0] for x in g['giri']] == ['in_coda'] * 3 and [x[1] for x in g['giri']] == [1, 2, 3] and 'di 5' in (g['giri'][2][2] or ''),
       'G Claude: dopo 9 lotti a vuoto è ancora in coda, giro 3 di 5 (%s)' % g['giri'])
    ok(g['azzera'] == ['in_coda', 0], 'G Claude: un lotto con 1 domanda azzera i giri automatici (%s)' % g['azzera'])
    ok(g['fine'][0] == 'in_pausa' and g['fine'][1] == 18 and g['fine'][2] == 3 and '18 lotti di fila' in (g['fine'][3] or '') and 'altri modelli' not in (g['fine'][3] or ''),
       'G Claude: pausa solo dopo 18 lotti di fila a vuoto, 3 domande buone tenute, motivo sulle pagine (%s)' % g['fine'])

    # E: il giro automatico che trova le domande chiude l'unità
    e = pg.evaluate("""async acc => { await CodaQuiz.svuotaTutto();
      const U = await _unita(acc, 'Recupero', 6); await _lotto(acc, U.id, 5, 1, 6);
      for (let i = 0; i < 3; i++) await _lotto(acc, U.id, 0, 1, 6);
      const x = await _lotto(acc, U.id, 1, 0, 6);
      return [x.stato, (x.risultati || []).length, (x.revisioni || []).filter(CodaQuiz.bocciata).length]; }""", ACC)
    ok(e == ['completato', 6, 0], 'E: dopo il giro automatico l’unità si completa 6/6 (%s)' % e)

    # F: dal foglio della coda, con il cervello simulato: «Rigenera» su Cinematica la completa prima di toccare Massa
    f = pg.evaluate("""async acc => { await CodaQuiz.svuotaTutto();
      const pk = 'pk-prova-coda';
      const M = await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'massa', versione: 'v1' }, { quantita: 4, argomento: 'Massa', pianoId: pk, step: '1.1' }, Date.now(),
        { pagine: [{ n: 3, testo: 'La massa di un corpo misura la quantità di materia e si misura in chilogrammi nel Sistema Internazionale.' }], pagineVuote: 0 });
      await new Promise(r => setTimeout(r, 3));
      const C = await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'cinematica', versione: 'v1' }, { quantita: 4, argomento: 'Cinematica', pianoId: pk, step: '2.1' }, Date.now(),
        { pagine: [{ n: 9, testo: 'La velocità media è il rapporto tra lo spostamento e l’intervallo di tempo impiegato a percorrerlo.' }], pagineVuote: 0 });
      await _lotto(acc, C.id, 3, 1, 4); await CodaQuiz.pausa(acc, C.id); await CodaQuiz.pausa(acc, M.id); await CodaQuiz.riprendi(acc, M.id, 1);
      return { M: M.id, C: C.id }; }""", ACC)
    ok(pg.evaluate("async ([acc, id]) => (await CodaQuiz.lista(acc)).find(x => x.id === id).prioritaIl", [ACC, f['M']]) == 1, 'F: Massa in coda prima di Cinematica')
    # il runner con il cervello simulato: «Rigenera» di Cinematica, poi i passi della coda
    seq = pg.evaluate("""async ([acc, M, C]) => { const chiama = mockCervello({ prov: 'mock' }); const ordine = [];
      await CodaQuiz.rigeneraCoda(acc, C);
      for (let i = 0; i < 6; i++) { const r = await CodaQuizRunner.avanza(acc, undefined, { chiama, soloLavori: [M, C] });
        if (!r.lavoro) break; ordine.push(r.lavoro.specifica.argomento + ':' + r.lavoro.stato); if (r.esito === 'vuoto') break; }
      return ordine; }""", [ACC, f['M'], f['C']])
    primo_m = next((i for i, x in enumerate(seq) if x.startswith('Massa')), len(seq))
    ok(seq and seq[0].startswith('Cinematica') and 'Cinematica:completato' in seq[:primo_m],
       'F: dopo «Rigenera» la coda completa Cinematica prima di passare a Massa (%s)' % seq)
    ok(not pagina_err, 'nessun errore JS (%s)' % pagina_err[:2])
    b.close()

print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
