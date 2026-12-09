"""Tasti del foglio della coda dei quiz (09/12/2026, analisi «quali tasti fanno cosa» chiesta dall'utente).
- A: «Riprova le unità in pausa» riprende TUTTE le unità in pausa del foglio, nell'ordine del piano (prima: solo la prima; le altre restavano in pausa).
- B: «Riprendi» su un'unità ferma (3 lotti a vuoto dopo i 2 giri automatici) le ridà 3 lotti e i 2 giri automatici: un solo lotto
     a vuoto non la rimette in pausa (prima tornava in pausa subito, con lo stesso messaggio, perché la finestra dei 3 lotti non ripartiva).
Servizi simulati: AI (IA.chiedi = mockCervello; in B il mock scrive domande con 1 sola opzione, scartate dai controlli locali)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from mock_cervello import MOCK_CERVELLO

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TESTO = 'Il test del chi quadrato confronta frequenze osservate e attese in ogni cella della tabella. Con 2 gradi di libertà e alfa 0,05 il valore critico è 5,99 secondo la tabella dei valori critici.'
INDICE = '\\n'.join('%d.%d Argomento %d.%d ..... %d' % (c, s, c, s, 1 + ((c - 1) * 4 + s - 1) * 10) for c in (1, 2) for s in (1, 2))
# piano di 4 unità; 3 lavori in pausa «fermi» (3 lotti a vuoto dopo 2 giri automatici), 0 domande, nessuna bocciata
CREA = """async () => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaStrumentiQuiz(); await CodaQuiz.svuotaTutto();
  const g = ymd(piuGiorni(oggi(), 60)), fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' }));
  const v = { materiaCodice: 'S', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '%s', materia: 'Statistica', titolo: 'Piano esame' }));
  PianiAI.salvaPiano(r.piano); const piano = r.piano, acc = CodaQuiz.accountAttuale();
  const lista = PianificazioneQuiz.daPianoAI(piano, (x, y) => Studio.dataVoce(x, y, piano.id));
  const db = await new Promise((ok, ko) => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => ok(q.result); q.onerror = () => ko(q.error); });
  const vuoti = [1, 2, 3, 4, 5, 6, 7, 8, 9].map(i => ({ id: 'cv-' + i + '-2-r0', da: 1, richieste: 2, ottenute: 0, provider: 'mock', modello: 'mock', salvatoIl: Date.now() }));
  const ids = [];
  for (const [k, u] of lista.slice(0, 3).entries()) {
    const l = await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'testo-' + u.micro.id, versione: 'sha256:' + String(k).repeat(64) },
      { quantita: 2, materia: 'Statistica', argomento: u.titolo, step: '1', microstep: u.micro.id, pianoId: piano.id, maxPerBatch: 2 }, Date.now() + k, { pagine: [{ n: 1, testo: '%s' }], pagineVuote: 0 });
    await new Promise((ok, ko) => { const tx = db.transaction('lavori', 'readwrite');
      tx.objectStore('lavori').put({ ...l, stato: 'in_pausa', checkpoint: vuoti, giroDa: 6, autoGiri: 2, ultimoErrore: '3 lotti di fila senza domande valide anche dopo 2 giri automatici: «Rigenera» per riprovare con altri modelli' });
      tx.oncomplete = ok; tx.onerror = () => ko(tx.error); });
    ids.push(l.id);
  }
  db.close();
  return { id: piano.id, ids };
}""" % (INDICE, TESTO)
STATI = "async (ids) => { const ls = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return ids.map(id => { const l = ls.find(x => x.id === id); return [l.stato, (l.risultati || []).length]; }); }"
ROTTE = r"""window.mockRotte = () => { const base = mockCervello({ prov: 'mock' });
  return async (m, o) => { const r = await base(m, o); if (r.j && Array.isArray(r.j.domande)) r.j.domande.forEach(d => { d.o = [d.o[0]]; }); return r; }; };
0"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort()); ctx.add_init_script(MOCK_CERVELLO)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
    r = pg.evaluate(CREA)
    ok(pg.evaluate(STATI, r['ids']) == [['in_pausa', 0]] * 3, 'premessa: 3 unità del piano in pausa, ferme, 0 domande')
    # l'AI finta risponde bene: le unità ripartite si completano
    pg.evaluate("() => { IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const m = mockCervello({ prov: 'groq' }); IA.chiedi = (msg, fase, o) => m(msg, o); }")
    pg.evaluate("(id) => CodaQuizUI.apri({ pianoId: id, tutte: true })", r['id'])
    hud = pg.locator('.cq-hud'); hud.locator('.msg').wait_for(timeout=20000)
    riprova = hud.get_by_role('button', name='Riprova le unità in pausa')
    ok(riprova.count() == 1, 'A: il foglio offre «Riprova le unità in pausa»')
    if riprova.count():
        riprova.click()
        # (wait_for_function con una funzione async esce subito, la Promise è «vera»: la pagina segna window._fine)
        pg.evaluate("""(ids) => { window._fine = false; const t = setInterval(async () => { const ls = await CodaQuiz.lista(CodaQuiz.accountAttuale());
          if (ids.every(id => !['in_pausa', 'in_coda', 'in_esecuzione'].includes(ls.find(x => x.id === id).stato))) { window._fine = true; clearInterval(t); } }, 500); }""", r['ids'])
        try: pg.wait_for_function("() => window._fine === true", timeout=180000)
        except Exception: pass
        s = pg.evaluate(STATI, r['ids'])
        ok(s == [['completato', 2]] * 3, 'A: «Riprova le unità in pausa» riprende e completa tutte e 3 le unità (%s)' % s)
        pv = pg.evaluate("async (ids) => { const ls = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return [...new Set(ids.flatMap(id => (ls.find(x => x.id === id).risultati || []).map(d => d.prov)))]; }", r['ids'])
        ok(pv == ['groq:mock'], 'ogni domanda pronta porta fornitore e modello che l\'ha scritta (resa per modello): %s' % pv)
    pg.keyboard.press('Escape')
    # B: un'unità ferma, «Riprendi», un lotto a vuoto: resta in coda (finestra dei 3 lotti ripartita), non torna in pausa
    pg.evaluate(ROTTE)
    b2 = pg.evaluate("""async () => { const acc = CodaQuiz.accountAttuale(); await CodaQuiz.svuotaTutto();
      const l = await CodaQuizRunner.creaDaTesto(acc, '%s', { quantita: 2, materia: 'Statistica', maxPerBatch: 2 }, 'riprova');
      const chiama = mockRotte(); let r, k = 0, giri = [];
      do { r = await CodaQuizRunner.avanza(acc, 'riprova', { chiama, soloLavori: [l.id] }); k++; } while (r.esito === 'checkpoint' && k < 20);
      const prima = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
      await CodaQuiz.riprendi(acc, l.id);
      r = await CodaQuizRunner.avanza(acc, 'riprova', { chiama, soloLavori: [l.id] });
      const dopo = (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
      return { lotti: k, prima: [prima.stato, prima.autoGiri, (prima.checkpoint || []).length], dopo: [dopo.stato, dopo.autoGiri || 0, (dopo.checkpoint || []).length] }; }""" % TESTO)
    ok(b2['prima'][0] == 'in_pausa' and b2['prima'][1] == 2, 'B: premessa, l’unità si ferma dopo i 2 giri automatici (%s)' % b2)
    ok(b2['dopo'][0] == 'in_coda' and b2['dopo'][1] == 0 and b2['dopo'][2] == b2['prima'][2] + 1, 'B: dopo «Riprendi» un lotto a vuoto non la rimette in pausa (%s)' % b2)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
raise SystemExit(1 if err else 0)
