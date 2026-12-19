"""U-076 (08/12): l'HUD di «Prepara i quiz dell'esame» contava solo le unità già in coda.
Scenario: piano AI di 12 unità, solo 2 hanno il loro lavoro (completo, 3/3). Si apre il foglio con tutte le 12 spuntate.
Prima: «Pronti: 6 domande su 2 unità», anello pieno, solo «Torna al piano»: sembrava tutto fatto.
Ora: il totale conta anche le 10 unità senza quiz, l'HUD lo dice e offre «Genera le 10 mancanti», che crea solo quelle.
Il testo «sulle pagine del libro» compare solo se il lavoro ha un libro (fonti), non per un testo incollato."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = '\\n'.join('%d.%d Argomento %d.%d ..... %d' % (c, s, c, s, 1 + ((c - 1) * 4 + s - 1) * 10) for c in (1, 2, 3) for s in (1, 2, 3, 4))
CREA = """async () => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto();
  const g = ymd(piuGiorni(oggi(), 60)), fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' }));
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '%s', materia: 'Chimica', titolo: 'Piano esame' }));
  PianiAI.salvaPiano(r.piano); const piano = r.piano, acc = CodaQuiz.accountAttuale();
  const lista = PianificazioneQuiz.daPianoAI(piano, (x, y) => Studio.dataVoce(x, y, piano.id));
  // due unità già fatte (3/3), scritte come le lascia la coda: testo incollato, quindi niente fonti
  const db = await new Promise((ok, ko) => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => ok(q.result); q.onerror = () => ko(q.error); });
  for (const u of lista.slice(0, 2)) {
    const l = await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'testo-' + u.micro.id, versione: 'sha256:' + 'a'.repeat(64) },
      { quantita: 3, materia: 'Chimica', argomento: u.titolo, step: '1', microstep: u.micro.id, pianoId: piano.id }, Date.now(), { pagine: [{ n: 1, testo: 'testo' }], pagineVuote: 0 });
    const d = [1, 2, 3].map(i => ({ id: u.micro.id + '-' + i, tipo: 'mcq', q: 'Domanda ' + i + ' su ' + u.titolo + '?', o: ['a', 'b', 'c', 'd'], c: 0 }));
    await new Promise((ok, ko) => { const tx = db.transaction('lavori', 'readwrite'); tx.objectStore('lavori').put({ ...l, stato: 'completato', risultati: d }); tx.oncomplete = ok; tx.onerror = () => ko(tx.error); });
  }
  db.close();
  return { id: piano.id, unita: lista.length, fatte: lista.slice(0, 2).map(u => u.micro.id) };
}""" % INDICE
LAVORI = "async (pid) => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).filter(l => l.specifica.pianoId === pid).map(l => String(l.specifica.microstep))"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))")
    r = pg.evaluate(CREA)
    ok(r['unita'] == 12 and len(r['fatte']) == 2, 'premessa: piano di 12 unità, 2 con il quiz già fatto (%s)' % r)
    pg.evaluate("(id) => CodaQuizUI.apri({ pianoId: id, tutte: true })", r['id'])
    hud = pg.locator('.cq-hud'); hud.locator('.msg').wait_for(timeout=20000)
    msg, msg2, anello = hud.locator('.msg').inner_text(), hud.locator('.msg2').inner_text(), hud.locator('svg.anello').get_attribute('aria-label')
    print('   HUD:', msg, '|', msg2, '|', anello)
    ok(not msg.startswith('Pronti'), 'con 10 unità spuntate senza quiz l’HUD non dice «Pronti» (%s)' % msg)
    ok('10' in msg and 'unità' in msg, 'l’HUD dice quante unità mancano (%s)' % msg)
    ok(anello.startswith('6 di ') and not anello.startswith('6 di 6'), 'l’anello conta anche le domande delle unità mancanti (%s)' % anello)
    ok('fatto' not in (hud.get_attribute('class') or '').split(), 'l’HUD non è nello stato «fatto»')
    ok('libro' not in msg2, 'senza libro (testo incollato) l’HUD non parla di «pagine del libro» (%s)' % msg2)
    gen = hud.get_by_role('button', name='Genera le 10 mancanti')
    ok(gen.count() == 1, 'azione «Genera le 10 mancanti» nell’HUD')
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'HUD a 360 px senza scorrimento laterale')
    if gen.count():
        # senza fonti Drive né testo, «Genera» si ferma con un messaggio: basta che le spunte siano diventate le sole mancanti
        gen.click()
        spunte = pg.evaluate("() => [...document.querySelectorAll('.foglio input[type=checkbox]:checked')].map(c => c.value)")
        ok(len(spunte) == 10 and not set(spunte) & set(r['fatte']), '«Genera le mancanti» lascia spuntate solo le 10 unità senza quiz (%d)' % len(spunte))
        ok(sorted(pg.evaluate(LAVORI, r['id'])) == sorted(r['fatte']), 'le 2 unità fatte non vengono duplicate nella coda')
    # nessuna unità spuntata senza quiz: l'HUD (che segue le spunte) torna a «Pronti», e senza libro dice «della fonte»
    pg.locator('.foglio button.chip', has_text='Nessuna').click()
    pg.wait_for_function("() => document.querySelector('.cq-hud .msg')?.textContent.startsWith('Pronti')", timeout=10000)
    m2 = hud.locator('.msg2').inner_text()
    ok('della fonte' in m2 and 'libro' not in m2, 'tutte le spuntate fatte: «Pronti» e il revisore controlla «la fonte», non «il libro» (%s)' % m2)
    ok('fatto' in (hud.get_attribute('class') or '').split() and hud.get_by_role('button', name='Genera le 10 mancanti').count() == 0, 'stato «fatto» e niente «Genera le mancanti»')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
