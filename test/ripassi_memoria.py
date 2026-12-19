"""Fusione F5b (interventi 8, 9; B15–B16 dell'altro artefatto): coda unica dei ripassi e «A memoria» delle pagine.
- Flashcard raggruppate per sotto-passo con il ricordo più basso; alternanza (mai due dello stesso sotto-passo di fila, mai tre della
  stessa materia); tetto in minuti con «oltre il tetto» rimandato.
- «A memoria»: libro chiuso → scrivi → confronta → voto 1–4 → stessa memoria FSRS dei ripassi (record 'pag:'), ripreso dalla coda.
- Richiamo serale scheda per scheda con «A memoria»; Studia ora non riceve ancora gli elementi «A memoria» (motore-studio al tetto)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico

RADICE = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(RADICE)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    ctx = classico(p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome'))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T10:00:00+01:00'); pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("!!Studio.pkPiano()")
    pg.evaluate("(() => { const i = imp(); i.widgetNascosti = []; i.modoEsame = 'no'; Stato.salva(i, true); })()")

    # 1. alternanza (pura)
    a = pg.evaluate("""() => { const e = (id, k, materia) => ({ id, k, materia, min: 3, n: 1 });
      const s = CodaRipasso.alterna([e('a1', 'B2.2', 'B'), e('a2', 'B2.2', 'B'), e('b1', 'C2.3', 'C')]).map(x => x.id);
      const m = CodaRipasso.alterna([e('x', 'B1.1', 'B'), e('y', 'B1.2', 'B'), e('z', 'B1.3', 'B'), e('w', 'C1.1', 'C')]).map(x => x.id);
      const solo = CodaRipasso.alterna([e('p', 'B2.2', 'B'), e('q', 'B2.2', 'B')]).map(x => x.id);
      return { s, m, solo }; }""")
    ok(a['s'] == ['a1', 'b1', 'a2'], 'alternanza: due dello stesso sotto-passo separati da un altro (%s)' % a['s'])
    ok(a['m'] == ['x', 'y', 'w', 'z'], 'alternanza: mai tre della stessa materia di fila se c\'è altro (%s)' % a['m'])
    ok(a['solo'] == ['p', 'q'], 'alternanza: senza alternative l\'ordine resta (%s)' % a['solo'])

    # 2. flashcard raggruppate per sotto-passo
    g = pg.evaluate("""() => { Stato.salva({ id: 'mz-t1', type: 'mazzo', updatedAt: 0, nome: 'Bio', sub: 'B2.2' }); Stato.salva({ id: 'mz-t2', type: 'mazzo', updatedAt: 0, nome: 'Lessico' });
      Stato.salva({ id: 'mz-t3', type: 'mazzo', updatedAt: 0, nome: 'Bio esercizi', sub: 'B2.2' });   // altro mazzo, stesso sotto-passo: stesso gruppo
      for (const [id, mz] of [['c1', 'mz-t1'], ['c2', 'mz-t1'], ['c3', 'mz-t2'], ['c4', 'mz-t3']]) Stato.salva({ id, type: 'carta', updatedAt: 0, mazzo: mz, f: 'Domanda ' + id, r: 'Risposta ' + id, tipo: 'base' });
      return CodaRipasso.per('carte').map(e => [e.titolo, e.k || null, e.n]); }""")
    tit = sorted(x[0] for x in g)
    ok(len(g) == 2 and any('(3)' in t and x[1] == 'B2.2' for x in g for t in [x[0]]) and any('Lessico (1)' in t for t in tit), 'flashcard: due mazzi dello stesso sotto-passo in un gruppo, uno per il mazzo senza sotto-passo (%s)' % g)

    # 3. «A memoria» delle pagine nella coda, tetto
    ids = pg.evaluate("Studio.schedeDi(Studio.trovaSotto('B2.2').sub).map(x => x.id).slice(0, 6)")
    pg.evaluate("""(ids) => ids.forEach((id, i) => Stato.salva({ id: 'mem-pag-' + id, type: 'memoria', updatedAt: 0, er: 'pag:' + id, d: 5, s: 2 + i, due: '2026-11-11', ultimo: '2026-11-05', n: 1, lapsi: 0, log: [['2026-11-05', 3]] }))""", ids)
    q = pg.evaluate("""() => { const i = imp(); i.ripassoMinuti = 10; Stato.salva(i, true);
      const pag = CodaRipasso.dovuti(undefined, true).filter(e => e.sorgente === 'pagine'), fuori = CodaRipasso.oltreTetto(undefined, true);
      return { n: pag.length, fuori: fuori.length, tit: pag[0] && pag[0].titolo, sotto: pag[0] && pag[0].sotto, studia: CodaRipasso.dovuti().filter(e => e.sorgente === 'pagine').length, tetto: CodaRipasso.tetto() }; }""")
    ok(q['tetto'] == 20 and q['fuori'] >= 1, 'tetto = doppio di «Ripassi al giorno» (10 → 20 min): il resto finisce «oltre il tetto» (%s fuori)' % q['fuori'])
    ok(q['tit'] and q['tit'].startswith('✍️ A memoria · ') and 'ricordo ' in q['sotto'], '«A memoria» nella coda con pagine e ricordo: %s · %s' % (q['tit'], q['sotto']))
    ok(q['studia'] == 0, 'Studia ora (dovuti senza «pagine») non riceve ancora gli elementi «A memoria»')
    # 19/12 (Oggi a 3 elementi): il riquadro «Ripassa» sta in Studio › Ripassa; in Oggi resta la tessera con il numero
    pg.evaluate("vaiStudio('carte')"); pg.wait_for_selector('.ripassa')
    t = pg.inner_text('.ripassa')
    ok('oltre il tetto di 20 min' in t, 'Studio › Ripassa dice a parole quanti ripassi tornano nei prossimi giorni: «%s»' % [l for l in t.split('\n') if 'tetto' in l])

    # 4. flusso «A memoria» dal riquadro Ripassa
    pg.evaluate("(() => { const i = imp(); i.ripassoMinuti = 60; Stato.salva(i, true); vai('oggi'); vaiStudio('carte'); })()"); pg.wait_for_selector('.ripassa')
    pg.locator('.ripassa button.voce-lista', has_text='A memoria').first.click()
    pg.wait_for_selector('textarea[aria-label="Cosa ricordi delle pagine"]')
    pg.click('button:has-text("Ho finito: confronta")')
    pg.wait_for_selector('#avvisi :text("Scrivi prima quello che ricordi")')
    ok(pg.locator('.foglio button:has-text("Molto")').is_hidden(), 'senza testo niente voto: prima si ricorda, poi si confronta')
    pg.fill('textarea[aria-label="Cosa ricordi delle pagine"]', 'Membrana: doppio strato fosfolipidico, proteine integrali')
    pg.click('button:has-text("Ho finito: confronta")')
    pg.click('.foglio button:has-text("Molto")')
    pg.wait_for_selector('#avvisi :text("di nuovo tra")')
    m = pg.evaluate("""() => Stato.tutti('memoria').filter(m => m.er.startsWith('pag:') && m.ultimo === '2026-11-12').map(m => ({ log: m.log, due: m.due, n: m.n }))""")
    ok(len(m) == 1 and m[0]['log'][-1] == ['2026-11-12', 3] and m[0]['due'] > '2026-11-12' and m[0]['n'] == 2, 'voto «Molto» = 3 nella memoria FSRS, prossimo ripasso dopo oggi (%s)' % m)
    w = pg.evaluate("() => document.documentElement.scrollWidth")
    ok(w <= 360, 'nessuno scorrimento orizzontale a 360 px (%s)' % w)

    # 5. richiamo serale scheda per scheda
    sid = ids[0]
    pg.evaluate("(id) => Studio.segna(id, { fatta: true, data: '2026-11-12', punteggio: 80 })", sid)
    pg.evaluate("conRituali(R => R.apriSerale())"); pg.wait_for_selector('.foglio button.voce-lista[aria-label^="A memoria: "]')
    pg.locator('.foglio').last.locator('button:has-text("Fatto")').click()
    pg.wait_for_selector('#avvisi :text("Fai almeno una scheda a memoria")')
    pg.locator('.foglio button.voce-lista[aria-label^="A memoria: "]').first.click()
    pg.wait_for_selector('textarea[aria-label="Cosa ricordi delle pagine"]')
    pg.fill('textarea[aria-label="Cosa ricordi delle pagine"]', 'Punti chiave della scheda')
    pg.click('button:has-text("Ho finito: confronta")'); pg.click('.foglio button:has-text("Metà")')
    pg.wait_for_selector('.foglio button.voce-lista[aria-label^="Fatto: "]')
    ok(pg.evaluate("Giornata.rec().ripassoSerale") is True, 'una scheda a memoria basta: ripasso serale segnato nel giorno')
    ok('1 di 1 fatte' in pg.locator('.foglio').last.inner_text(), 'il foglio dice quante schede sono fatte')
    ctx.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
