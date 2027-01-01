"""N123 (01/01): «Pausa» e «Annulla» nella coda non buttano domande già pagate.
Prima: «Annulla» toglieva dallo studio le domande pronte del lavoro (6 su 6, anche dopo un riavvio); «Pausa» o «Annulla» mentre l'AI rispondeva buttavano il gruppo in volo.
Servizi simulati: IA.chiedi → mockCervello (0 token); rete esterna bloccata."""
import datetime, os
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
from comune import servi, FERMO, attesa, attendi_async
from mock_cervello import MOCK_CERVELLO
from drive_finto import Drive, dispositivo as _dispositivo, sync, a_mano

srv, BASE = servi(); err = []
# 31/12: verso le 17-18 il piano di prova (studio 9-19) non fa in tempo a mettere tutti e due gli argomenti in «oggi» e ne sposta uno a domani: è giusto, ma due controlli qui sotto li vogliono insieme. Sempre le 10 di Roma (ORA=17:30 per provarne un'altra)
def _sposta(ora): n = datetime.datetime.now(ZoneInfo('Europe/Rome')); h, m = map(int, ora.split(':')); return round((n.replace(hour=h, minute=m, second=0, microsecond=0) - n).total_seconds() * 1000)
def orologio(ora): return '{const D=Date,k=%d;window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}' % _sposta(ora)
SPOSTA = _sposta(os.environ.get('ORA', '10:00')); OROLOGIO = orologio(os.environ.get('ORA', '10:00'))   # la sera: completa_sera.py
def dispositivo(b, base, drv, off=0): return _dispositivo(b, base, drv, off + SPOSTA)
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c or d == '' else ' -> %s' % (d,)))
    if not c: err.append(m)
FOTO = os.environ.get('FOTO')
# piano con N argomenti; `fatte` = quante domande ha già ognuno (lavoro completato e quiz innestato come li lascia la versione di prima)
CREA = """async ([n, fatte, con]) => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); await CodaQuiz.svuotaTutto(); localStorage.removeItem('_mockCervello');
  const g = ymd(piuGiorni(oggi(), 60)), fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '09:00', oraFine: '19:00' }));
  const righe = Array.from({ length: n }, (_, i) => (1 + Math.floor(i / 5)) + '.' + (1 + i % 5) + ' Argomento ' + (i + 1) + ' ..... ' + (1 + i * 12)).join('\\n');
  const v = { materiaCodice: 'B', archetipo: 'scienze_sperimentali', sorgentiDriveIds: ['pdf-bio'], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 8 };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: righe, materia: 'Biologia', titolo: 'Biologia' })); if (!r.piano) return { errore: JSON.stringify(r).slice(0, 300) };
  PianiAI.salvaPiano(r.piano); const pid = r.piano.id, acc = CodaQuiz.accountAttuale();
  IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48)); const buono = mockCervello({ modello: 'mock-ok' }); window.__chiamate = 0; window.__lento = 0;
  IA.chiedi = async (m, fase, o) => { __chiamate++; if (window.__lento) await new Promise(z => setTimeout(z, __lento)); return buono(m, { ...(o || {}), fase }); };
  const T = s => 'Argomento ' + s + '. La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
  Drive.scaricaBlob = async () => new Blob(['%PDF-1.4']);
  // il PDF non si legge: il lavoro nasce da un testo, ma con lo stesso aggiungiPiano dell'app
  CodaQuizRunner.creaPianoDaFileConId = (acc, voci, spec, piano) => CodaQuizRunner.creaPianoDaTesto(acc, T('unico'), spec, piano);
  const L = PianificazioneQuiz.daPianoAI(Studio.pkPiani().find(x => x.id === pid), (v, g) => Studio.dataVoce(v, g, pid)), q = PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: L.map(u => u.micro) });
  if (fatte) {
    const db = await new Promise((ok, ko) => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => ok(q.result); q.onerror = () => ko(q.error); });
    for (const u of L.slice(0, con ?? n)) {
      const l = await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'vecchio', versione: 'sha256:' + 'a'.repeat(64) }, { quantita: fatte, materia: 'Biologia', argomento: u.titolo, step: '1', microstep: u.micro.id, pianoId: pid }, Date.now(), { pagine: [{ n: 1, testo: T(u.titolo) }], pagineVuote: 0 });
      const ris = Array.from({ length: fatte }, (_, i) => ({ id: 'cv-' + l.id.slice(-8) + '-1-' + (i + 1), motore: 'cervello', tipo: 'mcq', livello: 'Applicativo', domanda: 'Vecchia domanda ' + (i + 1) + ' su ' + u.titolo + ' sigla' + u.micro.id + i + '?', opzioni: ['risposta' + u.micro.id + i, 'b' + i, 'c' + i, 'd' + i], esatta: 0, spiegazione: 'Dal libro ' + i, passi: ['Dal libro ' + i], spiegazioneDistrattori: ['no b', 'no c', 'no d'], fonte: 'Libro', sottoStep: u.micro.id }));
      const x = { ...l, stato: 'completato', risultati: ris, checkpoint: [{ id: 'cv-1', da: 1, richieste: fatte, ottenute: fatte, provider: 'x', modello: 'x', salvatoIl: 1, misure: [{ fase: 'genera', caratteri: 9000, tokIn: 3000, tokOut: 2500, ms: 21000 }, { fase: 'complex', caratteri: 7000, tokIn: 2500, tokOut: 900, ms: 12000 }] }] };
      await new Promise((ok, ko) => { const tx = db.transaction('lavori', 'readwrite'); tx.objectStore('lavori').put(x); tx.oncomplete = ok; tx.onerror = () => ko(tx.error); });
      await CodaQuizQualita.innestaUnita(x);
      // com'era prima di questa versione: innestato, ma senza l'elenco delle domande già messe
      await new Promise((ok, ko) => { const tx = db.transaction('lavori', 'readwrite'), s = tx.objectStore('lavori'), k = s.getAll(); k.onsuccess = () => { for (const y of k.result) if (y.id === l.id) { delete y.innestate; s.put(y); } }; tx.oncomplete = ok; tx.onerror = () => ko(tx.error); });
    }
    db.close(); await Stato.scritto();
  }
  return { id: pid, n: L.length, tot: q.totale, serve: Object.fromEntries(q.perMicrostep.map(x => [x.id, x.quantita])), uid: L.map(u => u.micro.id), errore: '' };
}"""
QUIZ = "(pid) => { const o = {}; for (const r of ArchivioQuiz.quizTutti()) if (r.pianoId === pid && !r.deleted) (o[r.uid] = o[r.uid] || []).push([r.id, r.domande.map(d => ({ ...d }))]); return o; }"
FUORI = "() => document.documentElement.scrollWidth > innerWidth + 1"
def pagina(b, w=360):
    c = b.new_context(viewport={'width': w, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce', device_scale_factor=2 if FOTO else 1)
    c.add_init_script(OROLOGIO); c.add_init_script(MOCK_CERVELLO); c.route('https://**/*', lambda r: r.abort()); g = c.new_page(); g.set_default_timeout(20000); g.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e)))
    g.goto(BASE + 'index.html'); g.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))"); return g
def giornata(g, pid):
    g.evaluate("id => { document.querySelectorAll('.foglio-sfondo, .aiuto').forEach(x => x.remove()); conGiornata(id); }", pid)
    g.wait_for_function("() => !!(document.querySelector('[data-giornata-piede] .gg-riep') || {}).textContent"); g.wait_for_function(FERMO)
def foto(g, n):
    if FOTO: g.wait_for_function(FERMO); g.screenshot(path=os.path.join(FOTO, n + '.png'))
FINE = "() => document.querySelector('[data-avanzamento]')?.classList.contains('fatto')"

if __name__ == '__main__':
  with sync_playwright() as p:
    b = p.chromium.launch()
    STATI = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.stato, (l.risultati || []).length])"
    PRONTE = "async pid => [ArchivioQuiz.quizTutti().filter(q => q.pianoId === pid && !q.deleted).map(q => q.domande.length), (await CodaQuiz.coperti(CodaQuiz.accountAttuale(), pid)).get('U1')?.pronte || 0]"
    LAVORO = """async ([pid, avanza]) => { const L = PianificazioneQuiz.daPianoAI(Studio.pkPiani().find(x => x.id === pid)), q = PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: L.map(u => u.micro) });
      const t = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo. Il trasporto attivo usa ATP per spostare ioni contro gradiente.';
      await CodaQuizRunner.creaPianoDaTesto(CodaQuiz.accountAttuale(), t, { quantita: 1, materia: 'Biologia', argomento: 'x', step: '1', microstep: 'U1', pianoId: pid }, q); if (avanza) await CodaQuizRunner.avanza(CodaQuiz.accountAttuale()); }"""
    def coda(g, pid): g.evaluate("pid => { document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove()); CodaQuizUI.apri({ pianoId: pid }); }", pid); g.wait_for_selector('[data-coda-id]')
    def tocca(g, t): g.locator('[data-coda-id]').get_by_role('button', name=t, exact=True).first.click()
    def riapri(g):
        c = g.context; g.evaluate("() => Stato.scritto()"); g.close(); g = c.new_page(); g.set_default_timeout(20000); g.goto(BASE + 'index.html'); g.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
        g.evaluate("""async () => { await caricaStrumentiQuiz(); window.__chiamate = 0; IA.chiedi = async () => { __chiamate++; throw new Error('nessuna chiamata qui'); }; await CodaQuizQualita.ferme(await CodaQuiz.lista(CodaQuiz.accountAttuale())); }"""); return g
    for tasto, volo, atteso in (('Annulla', False, ['annullato', 6]), ('Pausa', True, ['in_pausa', 12]), ('Annulla', True, ['annullato', 12])):
        nome = '«%s» %s: ' % (tasto, 'mentre genera' if volo else 'a coda ferma'); g = pagina(b); r = g.evaluate(CREA, [1, 0, None]); pid = r['id']; g.evaluate(LAVORO, [pid, True]); c0 = g.evaluate('() => __chiamate')
        ok(g.evaluate(STATI) == [['in_coda', 6]], nome + 'premessa, 6 domande pronte solo nella coda')
        if volo: g.evaluate("() => { __lento = 500; window.__fine = CodaQuizRunner.avanza(CodaQuiz.accountAttuale()); }"); g.wait_for_function("n => __chiamate > n", arg=c0)
        coda(g, pid); tocca(g, tasto)
        if volo: g.evaluate("() => window.__fine")
        ok(attesa(lambda: g.wait_for_function("n => ArchivioQuiz.quizTutti().some(q => q.domande.length === n)", arg=atteso[1], timeout=8000)) and g.evaluate(STATI) == [atteso] and g.evaluate(PRONTE, pid) == [[atteso[1]], atteso[1]], nome + 'le domande pagate restano nel quiz, il lavoro è fermo', [g.evaluate(STATI), g.evaluate(PRONTE, pid)])
        g = riapri(g); ok(g.evaluate(PRONTE, pid) == [[atteso[1]], atteso[1]] and g.evaluate('() => __chiamate') == 0, nome + 'dopo un riavvio è uguale, senza chiamate', g.evaluate(PRONTE, pid))
        if tasto == 'Annulla' and not volo:   # tolto dalla coda le domande restano; rifatto dal piano si aggiungono solo le mancanti
            coda(g, pid); tocca(g, 'Elimina'); g.wait_for_function("() => !document.querySelector('[data-coda-id]')"); ok(g.evaluate(PRONTE, pid) == [[6], 6], nome + '«Elimina» toglie il lavoro, non le domande')
            g.evaluate(LAVORO, [pid, False]); x = g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.stato, l.specifica.quantita, !!l.specifica.quizId])"); ok(x == [['in_coda', r['tot'] - 6, True]], nome + 'rifatto: solo le mancanti, nello stesso quiz', x)
        g.context.close()
    # Pausa e subito Riprendi mentre il gruppo è in volo
    g = pagina(b); r = g.evaluate(CREA, [1, 0, None]); g.evaluate(LAVORO, [r['id'], True]); c0 = g.evaluate('() => __chiamate')
    g.evaluate("() => { __lento = 500; window.__fine = CodaQuizRunner.avanza(CodaQuiz.accountAttuale()); }"); g.wait_for_function("n => __chiamate > n", arg=c0)
    g.evaluate("async () => { const a = CodaQuiz.accountAttuale(), [l] = await CodaQuiz.lista(a); await CodaQuiz.pausa(a, l.id); await CodaQuiz.riprendi(a, l.id); await window.__fine; }"); ok(g.evaluate(STATI) == [['in_coda', 12]], '«Pausa» e subito «Riprendi»: il gruppo in volo si salva', g.evaluate(STATI)); g.context.close()
    # lavori annullati prima di questa cura: le domande tornano, ma non accanto a un quiz già rifatto
    for rifatto in (False, True):
        g = pagina(b); r = g.evaluate(CREA, [1, 0, None]); pid = r['id']; g.evaluate(LAVORO, [pid, True]); g.evaluate("async () => { const a = CodaQuiz.accountAttuale(), [l] = await CodaQuiz.lista(a); await CodaQuiz.annulla(a, l.id); }")
        if rifatto: g.evaluate("async pid => { await ArchivioQuiz.pronto(); const q = ImportaQuiz.domanda({ id: 'z1', domanda: 'Quale molecola fornisce energia alla pompa sodio potassio?', opzioni: ['ATP', 'DNA', 'RNA', 'Acqua'], esatta: 0, spiegazione: 'ATP', fonte: 'Libro' }, 'qc-coda-altro', '1'); await ArchivioQuiz.salvaQuiz({ id: 'qc-coda-altro', type: 'qcreato', updatedAt: 0, titolo: 'x', argomento: 'x', materia: 'Biologia', cosa: 'coda del piano', pianoId: pid, uid: 'U1', codaId: 'altro', fonti: [], domande: [q], creato: new Date().toISOString(), modelli: [], scartate: 0 }); }", pid)
        g = riapri(g); ok(g.evaluate(PRONTE, pid)[0] == ([1] if rifatto else [6]), 'annullato prima della cura, ' + ('e poi rifatto: il quiz nuovo non si tocca' if rifatto else 'le 6 domande tornano nel quiz'), g.evaluate(PRONTE, pid)); g.context.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK · N123 coda_annulla'); raise SystemExit(bool(err))
