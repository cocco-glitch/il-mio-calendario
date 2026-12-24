"""U-029: riaprire un quiz (dal piano, da «I miei quiz», dalla scheda) ripartiva dalla domanda 1 e lasciava ogni volta
un altro tentativo aperto (record quizsessione non finito). Ora QuizApp.apri riprende la sessione non finita dello stesso
quiz (stessa scheda, stesso modo, stesse domande) e lo dice con un avviso che offre «Ricomincia».
Un sottoinsieme diverso delle domande (per esempio «Domande 6–10») resta un quiz a parte.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

QUIZ = """() => {
  const d = (i, q) => ({ id: 'qc-u029-' + i, sk: 'qc-u029', t: 'mcq', lv: 'Applicativo', q, o: ['giusta ' + i, 'sbagliata a', 'sbagliata b', 'sbagliata c'], e: 'perché' });
  Stato.salva({ id: 'qc-u029', type: 'qcreato', updatedAt: 1, titolo: 'Quiz U029', materia: 'B', argomento: 'osmosi', cosa: '', fonti: [],
    domande: [d(1, 'Prima domanda U029?'), d(2, 'Seconda domanda U029?'), d(3, 'Terza domanda U029?')], creato: '2026-11-01', modelli: [], scartate: 0 }, true);
}"""
APERTE = "() => Stato.tutti('quizsessione').filter(r => r.scheda && r.scheda.id === 'qc-u029' && !r.deleted && r.stato && r.stato.P && !r.stato.finito).map(r => [r.id, r.stato.cur])"
TITOLO = "() => document.querySelector('dialog.visore[open] .qz-domanda')?.textContent || ''"

def chiudi(pg):
    # il visore che contiene il quiz, non l'elenco «Quiz creati in app» aperto dal «Chiudi» precedente
    pg.locator('dialog.visore[open]:has(.qz-domanda) .visore-testa button', has_text='Chiudi').last.click()
    try: pg.wait_for_function("() => !document.querySelector('dialog.visore[open] .qz-domanda')")
    except Exception:   # diagnosi per la CI: quali visori restano aperti e con quali pulsanti
        print('  STATO', pg.evaluate("() => [...document.querySelectorAll('dialog')].map(d => [d.open, (d.querySelector('.visore-titolo') || {}).textContent, [...d.querySelectorAll('.visore-testa button')].map(b => b.textContent)])"),
              pg.evaluate("[...document.querySelectorAll('.avviso, .dialogo-sfondo')].map(a => a.textContent.slice(0, 80))"))
        raise

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(QUIZ)

    # 1. prima apertura: domanda 1; rispondo e vado alla 2, poi chiudo
    pg.evaluate("CreaQuiz.apri(Stato.prendi('qc-u029'))"); pg.wait_for_selector('dialog.visore[open] .qz-domanda')
    prima = pg.evaluate(TITOLO)
    if pg.locator('[data-cert="3"]').count(): pg.click('[data-cert="3"]')
    pg.locator('.qz-opz-b').first.click(); pg.wait_for_selector('#qz-why')
    pg.click('[data-az="avanti"]')
    pg.wait_for_function("t => (document.querySelector('dialog.visore[open] .qz-domanda')?.textContent || '') !== t", arg=prima)
    seconda = pg.evaluate(TITOLO)
    pg.wait_for_function(APERTE.replace('.map(r => [r.id, r.stato.cur])', '.some(r => r.stato.cur === 1)'))
    chiudi(pg)
    # «Chiudi» riporta all'elenco «Quiz creati in app» (chunk crea.js, asincrono): se arriva dopo il quiz riaperto gli sta sopra
    # e intercetta i clic (CI 48254757031), quindi si aspetta che sia aperto prima di riaprire il quiz
    pg.wait_for_function("() => [...document.querySelectorAll('dialog.visore[open]')].some(d => (d.dataset.titolo || '').includes('Quiz creati in app'))")
    a1 = pg.evaluate(APERTE)
    ok(len(a1) == 1 and a1[0][1] == 1, 'chiuso alla seconda domanda: 1 tentativo aperto, posizione 2 (%s)' % a1)

    # 2. riapro lo stesso quiz: riprende dalla 2, nessun tentativo nuovo, avviso con «Ricomincia»
    pg.evaluate("CreaQuiz.apri(Stato.prendi('qc-u029'))"); pg.wait_for_selector('dialog.visore[open] .qz-domanda')
    ok(pg.evaluate(TITOLO) == seconda, 'riaperto: riprende dalla seconda domanda (%r)' % pg.evaluate(TITOLO)[:60])
    a2 = pg.evaluate(APERTE)
    ok(len(a2) == 1 and a2[0][0] == a1[0][0], 'nessun tentativo aperto in più (%s)' % a2)
    avv = pg.locator('.avviso', has_text='Riprendi dalla domanda 2 di 3')
    ok(avv.count() == 1, 'l\'avviso dice da dove riprende')

    # 3. «Ricomincia» dall'avviso: di nuovo dalla prima, con un tentativo nuovo
    avv.get_by_role('button', name='Ricomincia').click()
    pg.wait_for_function("t => (document.querySelector('dialog.visore[open] .qz-domanda')?.textContent || '') !== t", arg=seconda)
    ok(pg.evaluate("Stato.tutti('quizsessione').filter(r => r.scheda && r.scheda.id === 'qc-u029').length") >= 1 and pg.evaluate(TITOLO) != seconda,
       '«Ricomincia» riparte dall\'inizio')
    # 24/12 (6h.17): «Ricomincia» premuto per sbaglio si annulla: tornano la domanda e la risposta già data, anche dopo aver richiuso il quiz
    an = pg.locator('.avviso').get_by_role('button', name='Annulla'); ok(an.count() == 1, '«Ricomincia» si può annullare')
    if an.count():
        an.click(); pg.wait_for_function("t => (document.querySelector('dialog.visore[open] .qz-domanda')?.textContent || '') === t", arg=seconda)
        chiudi(pg); pg.evaluate("CreaQuiz.apri(Stato.prendi('qc-u029'))"); pg.wait_for_selector('dialog.visore[open] .qz-domanda')
        ok(pg.evaluate(TITOLO) == seconda and pg.locator('.avviso', has_text='Riprendi dalla domanda 2 di 3').count() == 1, '«Annulla» rimette il quiz com\'era, anche richiudendolo')
        pg.locator('.avviso', has_text='Riprendi dalla domanda 2 di 3').click(position={'x': 12, 'y': 8}); pg.click('[data-az="prec"]'); pg.wait_for_function("t => (document.querySelector('dialog.visore[open] .qz-domanda')?.textContent || '') === t", arg=prima); ok(pg.locator('#qz-why').count() == 1, 'la prima risposta è ancora data')
    chiudi(pg)

    # 4. un sottoinsieme diverso delle domande è un altro quiz: non riprende quello intero
    pg.evaluate("(() => { const r = Stato.prendi('qc-u029'); QuizApp.apri({ tipo: 'step', id: 'qc', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] }, 'B', r.titolo, { id: r.id, k: 1, n: 1, titolo: r.titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' }, () => r.domande.slice(2), { statiche: true, occh: 'x', titolo: r.titolo }); })()")
    pg.wait_for_selector('dialog.visore[open] .qz-domanda')
    ok('Terza domanda U029' in pg.evaluate(TITOLO) and pg.locator('.avviso', has_text='Riprendi dalla domanda').count() == 0, 'sottoinsieme diverso: quiz nuovo, nessuna ripresa')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
