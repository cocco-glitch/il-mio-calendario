"""U-030 (R8): Cerca trova e apre le domande di tutti gli archivi, non solo dei quiz creati in app.
Prima (preparazione.ts) leggeva solo `qcreato` e i risultati erano pulsanti disabilitati: si trovavano ma non si aprivano.
Ora (facciata ArchivioQuiz + chunk archivio-quiz.js) trova le domande dei quiz creati in app (anche quelle da rivedere),
dei pacchetti importati, della banca pubblicata (indice studio/banca/testi.json) e della coda di generazione; il tocco apre la sola
domanda nel motore con la risposta nascosta (coda e da rivedere senza statistiche); il tocco prolungato ha «Mostra la risposta».
Il punteggio del quiz d'origine non cambia (la domanda si apre con un id di scheda proprio). A 360 px, rete esterna chiusa.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

O5 = ['Il gradiente di soluto', 'La massa del pesce', 'La luce', 'Il rumore', 'Il colore']
EW = ['no', 'no', 'no', 'no']
DATI = """([o, ew]) => {
  const dom = (id, sk, q) => ({ id, sk, t: 'mcq', lv: 'Applicativo', q, o, ew, e: ['Spiegazione di ' + id] });
  Stato.salva({ id: 'qc-u030', type: 'qcreato', updatedAt: 0, titolo: 'Osmosi U030', materia: 'B', argomento: 'osmosi', cosa: 'prova', fonti: [],
    domande: [dom('q-u030-mio', 'qc-u030', 'Cosa guida l’osmosi nelle branchie dello zebrafish?')],
    daRivedere: [{ domanda: dom('q-u030-riv', 'qc-u030', 'Lo zebrafish beve acqua di mare? (sospesa)'), motivo: 'prova' }],
    creato: new Date().toISOString(), modelli: [], scartate: 0 }, true);
  Stato.salva({ id: 'bq-IMC-u030-1', type: 'bancaimc', updatedAt: 0, sk: 'IMC-u030-1', pk: 'imc-u030', domande: [dom('q-u030-imp', 'IMC-u030-1', 'Quale organo dello zebrafish regola i sali? (importata)')] }, true);
  Stato.salva({ id: 'dom-u030', type: 'domanda', updatedAt: 0, schedaId: 'C-3.1.1-1', titolo: 'Scheda HTML', q: 'Errore: lo zebrafish rigenera il cuore?', giusta: 'Sì, in poche settimane',
    volte: 2, giuste: 0, ultima: '2026-12-01', esito: 'sbagliata' }, true);
  Stato.salva({ id: 'pq-u030', type: 'propq', updatedAt: 0, sk: 'C-3.1.1-1', titolo: 'Scheda AI', quando: new Date().toISOString(), campi: dom('q-u030-pq', 'C-3.1.1-1', 'Proposta AI: lo zebrafish ha le pinne?') }, true);
  Stato.notifica();
}"""
CODA = """async () => { await caricaStrumentiQuiz(); const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
  const spec = { quantita: 1, materia: 'Biologia', argomento: 'Coda zebrafish', step: '3.3', microstep: '3.3.1' };
  const l0 = await CodaQuiz.aggiungi(acc, { tipo: 'pdf', id: 'u030', versione: 'v1' }, spec);
  await CodaQuiz.acquisisciLease(acc, 'prova', Date.now(), 120000); const l = await CodaQuiz.prossimo(acc, 'prova', Date.now(), [l0.id]);
  const d = { id: 'u030-coda', tipo: 'mcq', livello: 2, domanda: 'In coda: lo zebrafish espelle ammoniaca dalle branchie?', opzioni: ['Sì', 'No', 'Solo di notte', 'Mai'], esatta: 0,
    spiegazione: 'Le branchie espellono ammoniaca [[Manuale, p. 3]].', fonte: 'Pagina 3' };
  const x = await CodaQuiz.salvaBatchQualita(acc, l.id, { id: 'cp-' + l.id, da: 1, richieste: 1, ottenute: 1, provider: 'prova', modello: 'prova', salvatoIl: Date.now() },
    [{ id: d.id, domanda: d, stato: 'pronta', tentativi: 0, motivi: [], pagine: [] }], 1, Date.now());
  await CodaQuiz.rilasciaLease(acc, 'prova'); return x.stato; }"""
RIGHE = "() => [...document.querySelectorAll('main [data-cerca-domande] .voce-lista')].map(b => b.textContent.trim())"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.set_default_timeout(10000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => (!!trovaScheda('C-3.1.1-1'))")
    pg.evaluate(DATI, [O5, EW])
    ok(pg.evaluate(CODA) == 'completato', 'un lavoro della coda con una domanda pronta')
    pg.evaluate("UI.q = ''; vai('cerca')"); pg.wait_for_selector('input.rapido')

    def cerca(t, n=1):
        pg.fill('input.rapido', t)
        attesa(lambda: pg.wait_for_function("n => document.querySelectorAll('main [data-cerca-domande] .voce-lista').length >= n", arg=n, timeout=10000))
        return pg.evaluate(RIGHE)

    # 1. tutti gli archivi sul dispositivo e la coda
    r = cerca('zebrafish', 4)
    for testo, origine in (('branchie dello zebrafish', 'Miei'), ('(sospesa)', 'da rivedere'), ('(importata)', 'Importato'), ('espelle ammoniaca', 'In coda')):
        ok(any(testo in x and origine in x for x in r), 'trova «%s» con l\'origine «%s» (%s)' % (testo, origine, r))
    ok(pg.locator('main [data-cerca-domande] .voce-lista:disabled').count() == 0, 'nessun risultato «Domande» disabilitato')
    ok(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), 'nessuno scorrimento orizzontale a 360 px')
    pg.screenshot(path='test/u030-cerca-360.png')

    def apri(testo):
        pg.locator('main [data-cerca-domande] .voce-lista', has_text=testo).first.click()
        pg.wait_for_selector('.qz-occhiello'); pg.wait_for_selector('.qz-app')
        return pg.inner_text('.qz-occhiello'), pg.inner_text('.qz-app')

    def chiudi_quiz():   # «Chiudi» del visore: torna a Cerca (info.chiudi) con la stessa ricerca
        pg.locator('dialog.visore .visore-testa button', has_text='Chiudi').click()
        pg.wait_for_selector('dialog.visore', state='detached'); pg.wait_for_selector('input.rapido')

    # 2. tocco: la sola domanda nel motore; il quiz d'origine non riceve un tentativo
    occ, app = apri('branchie dello zebrafish')
    ok('Domanda trovata' in occ and 'Miei' in occ and 'branchie dello zebrafish' in app, 'si apre la domanda del quiz creato in app (%s)' % occ)
    ok('Spiegazione di q-u030-mio' not in app, 'la risposta resta nascosta prima di rispondere')
    chiudi_quiz(); cerca('zebrafish', 4)
    occ, app = apri('espelle ammoniaca')
    ok('In coda' in occ and 'senza statistiche' in occ and 'espelle ammoniaca' in app, 'la domanda in coda si apre in prova, senza statistiche (%s)' % occ)
    chiudi_quiz(); cerca('zebrafish', 4)
    occ, app = apri('(importata)')
    ok('Importato' in occ and 'regola i sali' in app, 'si apre la domanda del pacchetto importato (%s)' % occ)

    # 3. banca pubblicata (indice testi.json) e apertura con le domande intere della scheda
    chiudi_quiz(); r = cerca('trasformazione chimica')
    ok(any('trasformazione chimica' in x and 'Banca' in x for x in r), 'trova la domanda della banca pubblicata (%s)' % r)
    occ, app = apri('trasformazione chimica')
    ok('Banca' in occ and 'trasformazione chimica' in app, 'apre la domanda della banca nel motore (%s)' % occ)
    ok(pg.evaluate("Stato.tutti('quizsessione').every(s => s.scheda.id !== 'C-3.1.1-1')"),
       'nessuna sessione aperta sulla scheda d\'origine (id di scheda proprio)')

    # 4. tocco prolungato: «Mostra la risposta» e il quiz intero
    chiudi_quiz(); cerca('zebrafish', 4)
    riga = pg.locator('main [data-cerca-domande] .voce-lista', has_text='branchie dello zebrafish').first
    ok('ha-lungo' in (riga.get_attribute('class') or ''), 'il risultato ha il tocco prolungato')
    riga.dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu')
    voci = pg.locator('.lungo-menu .lungo-voce').all_text_contents()
    ok(len(voci) <= 6 and any('Mostra la risposta' in v for v in voci) and any('Apri il quiz intero' in v for v in voci), 'menu: Rispondi, Mostra la risposta, Apri il quiz intero (%s)' % voci)
    pg.wait_for_function('() => (performance.now() - lungoAppena > 520)')   # lungo() ignora i clic nei 500 ms dopo l\'apertura
    pg.locator('.lungo-menu .lungo-voce', has_text='Mostra la risposta').click()
    pg.wait_for_selector('.foglio')
    t = pg.inner_text('.foglio')
    ok('✓ Il gradiente di soluto' in t and 'Spiegazione di q-u030-mio' in t, '«Mostra la risposta» dà la risposta giusta e la spiegazione')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio', state='detached')

    # 5. (I2) errori dei quiz HTML e domande AI da approvare: si trovano e si aprono nella loro interfaccia di sempre
    r = cerca('zebrafish', 6)
    ok(any('rigenera il cuore' in x and 'Errore' in x for x in r) and any('ha le pinne' in x and 'Da approvare' in x for x in r), 'I2: trova l\'errore e la proposta AI (%s)' % r)
    pg.locator('main [data-cerca-domande] .voce-lista', has_text='rigenera il cuore').first.click()
    pg.wait_for_selector('.foglio .dom-voce')
    ok('Prima prova a rispondere' in pg.inner_text('.foglio') and not pg.locator('.foglio .dom-risposta').is_visible(), 'I2: l\'errore si apre nella scheda di Studio › Errori, risposta nascosta')
    pg.keyboard.press('Escape'); pg.wait_for_selector('.foglio', state='detached')
    pg.locator('main [data-cerca-domande] .voce-lista', has_text='ha le pinne').first.click()
    pg.wait_for_selector('.foglio')
    ok('da approvare' in pg.inner_text('.foglio').lower() and 'ha le pinne' in pg.inner_text('.foglio'), 'I2: la proposta apre la coda «Da approvare» della sua scheda')
    ok(not pagina_err, 'nessun errore JS: %s' % pagina_err[:3])
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
sys.exit(1 if err else 0)
