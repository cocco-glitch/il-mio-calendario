"""U-077: «Quiz da rifare» fantasma dopo «Modifica» di una domanda.
«Modifica domanda» in un quiz creato in app toglie la domanda dal quiz e la mette «da rivedere», ma la sua statq (sq-<id>)
con la scadenza FSRS resta: QuizRifare.dovute() controllava solo che il quiz esistesse, quindi la contava, mentre
QuizRifare.domande() non la trovava più. Oggi prometteva «2 quiz da rifare» e il quiz ne apriva 1 (o nessuno).
Ora conta solo le domande che ci sono ancora; la statq non si cancella (lo storico resta se la domanda torna nel quiz).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PREPARA = """() => {
  const d = (id, q) => ({ id, sk: 'qc-u077', t: 'mcq', lv: 'Applicativo', q, o: ['giusta', 'b', 'c', 'd', 'e'], ew: ['', '', '', ''], e: 'perché sì' });
  Stato.salva({ id: 'qc-u077', type: 'qcreato', updatedAt: 1, titolo: 'Osmosi', materia: 'B', argomento: 'osmosi', cosa: '', fonti: [],
    domande: [d('qc-u077-1', 'Che cosa attraversa la membrana nell\\'osmosi?'), d('qc-u077-2', 'Verso dove si sposta il solvente?')], creato: '2026-11-01', modelli: [], scartate: 0, minuti: 10 }, true);
  for (const id of ['qc-u077-1', 'qc-u077-2'])
    Stato.salva({ id: 'sq-' + id, type: 'statq', updatedAt: 1, sk: 'qc-u077', n: 1, ok: 0, ultima: '2026-11-01', esito: false, c: {},
      neuro: { due: '2026-11-02', s: 1, d: 5 } }, true);
  Stato.notifica();
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(PREPARA)
    ok(pg.evaluate("QuizRifare.dovute().filter(s => s.sk === 'qc-u077').length") == 2, 'prima: 2 domande del quiz da rifare')

    # «Modifica domanda» dal quiz, percorso reale
    pg.evaluate("CreaQuiz.apri(Stato.prendi('qc-u077'))")
    pg.locator('summary', has_text='Anteprima e banca delle domande').click()
    pg.locator('summary', has_text='Che cosa attraversa la membrana').click()
    pg.locator('button', has_text='Modifica domanda').first.click()
    pg.wait_for_selector('.foglio textarea')
    pg.locator('.foglio textarea').first.fill('Che cosa attraversa la membrana semipermeabile nell\'osmosi?')
    pg.locator('.foglio button', has_text='Salva').last.click()
    pg.wait_for_function("() => (Stato.prendi('qc-u077').domande.length === 1)")
    r = pg.evaluate("(() => { const r = Stato.prendi('qc-u077'); return [r.domande.map(d => d.id), (r.daRivedere || []).length]; })()")
    ok(r == [['qc-u077-2'], 1], 'la domanda modificata esce dal quiz e va «da rivedere» (%s)' % r)

    # la coda conta solo ciò che il quiz può davvero aprire
    dov = pg.evaluate("QuizRifare.dovute().filter(s => s.sk === 'qc-u077').map(s => s.id)")
    ok(dov == ['sq-qc-u077-2'], 'dopo: conta solo la domanda rimasta (%s)' % dov)
    dom = pg.evaluate("(async () => (await QuizRifare.domande()).domande.filter(d => d.sk === 'qc-u077').map(d => d.id))()")
    ok(dom == ['qc-u077-2'], 'conta e quiz aperto coincidono (%s)' % dom)
    ok(pg.evaluate("!!Stato.prendi('sq-qc-u077-1') && !Stato.prendi('sq-qc-u077-1').deleted"), 'la statq della domanda modificata resta, con lo storico')

    # se la domanda torna nel quiz con lo stesso id, torna anche tra le dovute
    pg.evaluate("(() => { const r = Stato.prendi('qc-u077'); Stato.salva({ ...r, domande: [...r.domande, r.daRivedere[0].domanda], daRivedere: [] }, true); })()")
    ok(len(pg.evaluate("QuizRifare.dovute().filter(s => s.sk === 'qc-u077')")) == 2, 'rimessa nel quiz, la domanda torna da rifare con la sua scadenza')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
