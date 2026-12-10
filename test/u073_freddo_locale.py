"""U-073 I1+I2: la Prova a freddo con le domande già nell'app (banca pubblicata, copia locale, pacchetto) si fa in QuizApp,
senza chiedere Google; il risultato resta un pretest (niente statq, niente tentativo, punteggio della scheda intatto).
Solo se la scheda esiste solo come quiz HTML su Drive si passa dal quiz di Drive (e lì serve Google).
I2: finita la prova, la voce «Prova a freddo» della sessione aperta si spunta da sola.
"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

FINTA = """async () => {
  await caricaMotoreStudio();
  window.__login = 0; Drive.login = () => { window.__login++; };
  for (const r of Stato.tutti('sessioneora')) Stato.elimina(r.id);
  window.__vera = Banca.scheda;
  Banca.scheda = async (pk, m, micro, s) => ({ domande: [
    { id: 'u073-1', sk: s.id, t: 'fill', lv: 'Completamento', q: 'Quanto vale 40 + 2?', a: ['42'], show: '42', e: 'Somma: 42.' },
    { id: 'u073-2', sk: s.id, t: 'fill', lv: 'Completamento', q: 'Quanto vale 6 × 7?', a: ['42'], show: '42', e: 'Prodotto: 42.' }], immagini: {}, fonte: 'banca' });
  Stato.salva({ id: 'sor-u073', type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 25, obiettivo: 'ordinaria', voci: [
    { tipo: 'freddo', titolo: '🧊 Prova a freddo Bio 2.2', sotto: 'Prima di leggere', min: 10, k: 'B2.2', metodo: 'diagnostico', livello: 5 },
    { tipo: 'freddo', titolo: '🧊 Prova a freddo Chi 2.3', sotto: 'Prima di leggere', min: 10, k: 'C2.3', metodo: 'diagnostico', livello: 5 }] }, true);
  StudiaOraUI.sessione();
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.set_default_timeout(8000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("!!Studio.pkPiano() && Studio.pkStep().length >= 3 && !!Freddo.scheda('B2.2')")
    sid = pg.evaluate("Freddo.scheda('B2.2').id")
    pg.evaluate(FINTA)

    # 1. Dalla sessione: Prova a freddo di Bio 2.2 con le domande nell'app → QuizApp, nessun accesso a Google
    pg.get_by_role('button', name='Prova a freddo Bio 2.2', exact=True).first.click()
    pg.get_by_role('button', name='Inizia la prova', exact=True).click()
    try: pg.wait_for_selector('dialog.visore[open] .qz-domanda', timeout=5000)
    except Exception: pass
    ok(pg.locator('dialog.visore[open] .qz-domanda').count() == 1, 'domande locali: la prova si apre nel quiz dell\'app')
    ok(pg.locator('dialog.visore[open] iframe').count() == 0, 'nessun quiz HTML da Drive')
    ok(pg.evaluate('window.__login') == 0, 'nessuna richiesta di accesso a Google')
    if pg.locator('dialog.visore[open] .qz-domanda').count():
        ok('Prova a freddo' in pg.locator('dialog.visore[open] .qz-occhiello').inner_text(), 'occhiello «Prova a freddo»')
        for risposta in ('42', '0'):
            pg.fill('#qz-ans', risposta); pg.locator('.qz-fill button[type=submit]').click()
            pg.click('[data-az="avanti"]')
        pg.wait_for_selector('.qz-punti', timeout=5000)
    pg.wait_for_function("!!Freddo.rec('B2.2')"); pg.evaluate('Stato.scritto()')
    r = pg.evaluate("Freddo.rec('B2.2')")
    ok(bool(r) and r.get('pct') == 50 and r.get('schedaId') == sid, 'pretest salvato: 50%% sulla scheda %s (%s)' % (sid, r))
    ok(pg.evaluate("Stato.tutti('statq').filter(s => /^sq-u073/.test(s.id)).length") == 0, 'nessuna statq: la prova a freddo non conta')
    ok(pg.evaluate("Stato.tutti('quizsessione').filter(q => q.scheda && q.scheda.id === '%s').length" % sid) == 0, 'nessun tentativo di quiz salvato')
    ok(not pg.evaluate("Studio.prog('%s')" % sid), 'punteggio della scheda NON toccato')
    # I2: la voce della sessione si spunta da sola, l'altra no
    try: pg.wait_for_function("(Stato.prendi('sor-u073').voci[0] || {}).fatto === true", timeout=3000)
    except Exception: pass
    voci = pg.evaluate("Stato.prendi('sor-u073').voci.map(v => !!v.fatto)")
    ok(voci == [True, False], 'I2: voce «Prova a freddo Bio 2.2» spuntata da sola, Chi 2.3 no (%s)' % voci)
    while pg.locator('dialog.visore[open] .visore-testa button', has_text='Chiudi').count():
        pg.locator('dialog.visore[open] .visore-testa button', has_text='Chiudi').last.click()

    # 2. Scheda solo su Drive (banca senza domande): ripiego sul quiz HTML di Drive, che chiede Google
    login0 = pg.evaluate('window.__login')
    pg.evaluate("() => { Banca.scheda = async () => { throw new Error('Questa scheda non è ancora nella banca: accedi a Google per estrarla dal quiz.'); }; }")
    pg.evaluate("() => { void avviaProvaAFreddo('C2.3'); }")
    pg.get_by_role('button', name='Inizia la prova', exact=True).click(); pg.wait_for_function('n => window.__login > n', arg=login0)
    ok(pg.evaluate('window.__login') == login0 + 1, 'scheda solo su Drive: si chiede l\'accesso a Google (ripiego)')
    ok(pg.locator('dialog.visore[open] .qz-domanda').count() == 0, 'scheda solo su Drive: nessun quiz vuoto nell\'app')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
