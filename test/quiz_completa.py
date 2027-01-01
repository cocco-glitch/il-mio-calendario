"""N78 (31/12, scelta dell'utente): niente tetto di 200 domande sul totale di un piano, e «Completa».
Ogni argomento riceve ciò che gli serve; uno già pronto ma sotto il necessario si completa nello stesso lavoro e nello stesso quiz: solo le mancanti,
senza toccare domande, risposte e statistiche che ci sono (anche tolte o corrette a mano, e nate prima di questa versione).
Servizi simulati: IA.chiedi → mockCervello (0 token); rete esterna bloccata."""
import datetime, os, re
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
    # 1. tanti argomenti: niente tetto, il conto, «Ferma» e «Riprendi»
    g = pagina(b); r = g.evaluate(CREA, [31, 7, None]); ok(r.get('n') == 31, 'piano di 31 argomenti con 7 domande ciascuno', r); serve = r['serve']
    ok(r['tot'] > 200 and min(serve.values()) > 7, 'necessario senza tetto: %d domande, da %d a %d per argomento' % (r['tot'], min(serve.values()), max(serve.values())))
    giornata(g, r['id']); foto(g, '1-aperta'); ok(not g.evaluate(FUORI), 'schermata a 360 px senza scorrimento laterale')
    ok('7 domande su %d' % serve[r['uid'][0]] in g.inner_text('.gg-arg'), 'la riga dice quante ce ne sono e quante ne servono', g.inner_text('.gg-arg'))
    g.locator('[data-completa]').click(); piede = g.inner_text('[data-giornata-piede]'); foto(g, '2-completa')
    ok('31 argomenti' in piede and '%d domande da aggiungere' % (r['tot'] - 31 * 7) in piede and 'Stima dai tuoi ultimi quiz' in piede and g.locator('.gg-va .btn').inner_text() == 'Completa', 'conto delle sole mancanti, stima misurata e «Completa»', piede)
    g.evaluate("() => { window.__lento = 60; }"); g.locator('.gg-va .btn').click(); g.wait_for_selector('[data-avanzamento]:not([hidden]) .fasi li')
    g.wait_for_function("n => +(document.querySelector('[data-avanzamento] .anello')?.getAttribute('aria-label') || '0').split(' ')[0] > n", arg=31 * 7); foto(g, '3-in-corso')
    g.get_by_role('button', name='Ferma', exact=True).click(); g.get_by_role('button', name='Riprendi', exact=True).wait_for(); foto(g, '4-ferma')
    n0 = g.evaluate("() => __chiamate"); st = g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.stato)")
    ok(g.evaluate("() => __chiamate") == n0 and not {'in_coda', 'in_esecuzione'} & set(st) and len(st) == 31, '«Ferma»: nessuna chiamata dopo, 31 lavori e non 62', [n0, st])
    g.context.close()
    # 2. «Completa» fino in fondo, su lavori nati prima: una domanda corretta a mano, una tolta, le statistiche
    g = pagina(b); r = g.evaluate(CREA, [3, 7, None]); pid = r['id']; prima = g.evaluate("""async pid => { const L = ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid);
      const a = { ...L[0], domande: L[0].domande.slice() }; a.domande[1] = { ...a.domande[1], q: 'Corretta a mano da me?' }; const tolta = a.domande.splice(3, 1)[0].id; await ArchivioQuiz.salvaQuiz(a);
      const d = L[1].domande[0].id; await Stato.salva({ id: 'sq-' + d, type: 'statq', updatedAt: 0, sk: L[1].id, esito: true, n: 3, neuro: { due: '2027-02-01', iv: 9 } }); await Stato.salva({ id: 'mq-' + L[2].domande[0].id, type: 'modq', updatedAt: 0, sk: L[2].id, qid: L[2].domande[0].id, nascosta: true }); await Stato.scritto(); return { tolta, quiz: L[0].id, stat: 'sq-' + d, nasc: 'mq-' + L[2].domande[0].id }; }""", pid)
    STAT = "([a, b]) => JSON.stringify([Stato.prendi(a), Stato.prendi(b)])"; q0, s0 = g.evaluate(QUIZ, pid), g.evaluate(STAT, [prima['stat'], prima['nasc']])
    def corsa():
        giornata(g, pid)
        if g.locator('[data-completa]').is_visible(): g.locator('[data-completa]').click()
        g.locator('.gg-va .btn').dblclick(); attendi_async(g, "async s => { const l = await CodaQuiz.lista(CodaQuiz.accountAttuale()); return l.every(x => x.stato === 'completato' && x.specifica.quantita === s[x.specifica.microstep]); }", r['serve'], 90000); g.wait_for_function(FINE)
    corsa(); q1 = g.evaluate(QUIZ, pid)
    ok(sorted(q1) == sorted(q0) and all(len(v) == 1 and v[0][0] == q0[u][0][0] for u, v in q1.items()), 'stesso quiz per argomento, nessun secondo quiz', {u: [x[0] for x in v] for u, v in q1.items()})
    togli = lambda d: {k: v for k, v in d.items() if k != 'updatedAt'}
    ok(all([togli(d) for d in q1[u][0][1][:len(q0[u][0][1])]] == [togli(d) for d in q0[u][0][1]] for u in q0), 'le domande che c’erano sono identiche, anche quella corretta a mano')
    ok(prima['tolta'] not in [d['id'] for v in q1.values() for d in v[0][1]], 'la domanda tolta non torna')
    ok(all(len(v[0][1]) == r['serve'][u] - (v[0][0] == prima['quiz']) for u, v in q1.items()), 'aggiunte esattamente le mancanti', [{u: len(v[0][1]) for u, v in q1.items()}, r['serve']])
    ok(g.evaluate(STAT, [prima['stat'], prima['nasc']]) == s0 and 'nascosta' in s0, 'statistiche, data di ripasso e domanda nascosta non cambiano')
    n0 = g.evaluate("() => __chiamate"); giornata(g, pid); ok(g.locator('.gg-va .btn').is_disabled() and not g.locator('[data-completa]').is_visible(), 'niente da completare: il pulsante è spento')
    ok(g.evaluate("() => __chiamate") == n0, 'e nessuna chiamata')
    # 3. un altro dispositivo: il quiz è arrivato da Drive, la coda no
    g.evaluate("async pid => { await CodaQuiz.svuotaTutto(); const r = ArchivioQuiz.quizTutti().find(r => r.pianoId === pid); await ArchivioQuiz.salvaQuiz({ ...r, domande: r.domande.slice(0, 5) }); await Stato.scritto(); }", pid)
    q0 = g.evaluate(QUIZ, pid); corto = [u for u, v in q0.items() if len(v[0][1]) == 5]; ok(len(corto) == 1, 'premessa: un argomento sceso a 5 domande', {u: len(v[0][1]) for u, v in q0.items()})
    giornata(g, pid); ok('%d domande da aggiungere' % (r['serve'][corto[0]] - 5) in g.inner_text('.gg-riep') or g.locator('.gg-arg', has_text='5 domande su').count() == 1, 'senza coda conta le domande del quiz salvato', g.inner_text('.gg-elenco'))
    g.evaluate("u => { document.querySelectorAll('input[data-uid]').forEach(x => { x.checked = x.dataset.uid === u; }); document.querySelector('.gg-cosa select').dispatchEvent(new Event('change')); }", corto[0]); g.locator('.gg-va .btn').click(); g.wait_for_function(FINE, timeout=90000)
    q1 = g.evaluate(QUIZ, pid); ok({u: [len(x[1]) for x in v] for u, v in q1.items()} == {u: [r['serve'][u] if u in corto else len(v[0][1])] for u, v in q0.items()}, 'solo le mancanti, nello stesso quiz', {u: [len(x[1]) for x in v] for u, v in q1.items()})
    ok([d['id'] for d in q1[corto[0]][0][1][:5]] == [d['id'] for d in q0[corto[0]][0][1]], 'le 5 di prima restano in testa'); g.context.close()
    # 4. app chiusa a metà: riaperta, finisce senza rifare e senza perdere
    g = pagina(b); r = g.evaluate(CREA, [2, 7, None]); pid = r['id']; g.evaluate("() => { window.__lento = 120; }"); giornata(g, pid); g.locator('[data-completa]').click(); g.locator('.gg-va .btn').click()
    g.wait_for_function("() => +(document.querySelector('[data-avanzamento] .anello')?.getAttribute('aria-label') || '0').split(' ')[0] > 14"); c = g.context; fatte = g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.risultati.map(q => q.id))"); g.close()
    g = c.new_page(); g.set_default_timeout(20000); g.goto(BASE + 'index.html'); g.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
    g.evaluate("async () => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); const m = mockCervello({ modello: 'mock-ok' }); IA.chiedi = (x, fase, o) => m(x, { ...(o || {}), fase }); void CreaQuiz.proseguiPiani(); }")
    fin = attesa(lambda: attendi_async(g, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).every(l => l.stato === 'completato')", 60000)); dopo = g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.risultati.map(q => q.id))")
    ok(fin and len(dopo) == 2 and all(any(d[:len(f)] == f for d in dopo) for f in fatte) and sorted(map(len, dopo)) == sorted(r['serve'].values()), 'app chiusa a metà: riprende da sola, tiene le fatte e arriva al necessario', [list(map(len, fatte)), list(map(len, dopo)), g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.stato, l.ultimoErrore, l.prossimoTentativoIl && l.prossimoTentativoIl - Date.now()])")]); c.close()
    # 4b. la fonte non basta: si ferma, dice quante ne mancano e perché; al singolare
    g = pagina(b); r = g.evaluate(CREA, [1, 7, None])
    for fatte, frase in ((7, 'Ne mancano %d: da queste pagine non sono uscite altre domande valide.' % (r['tot'] - 7)), (r['tot'] - 1, 'Ne manca 1: da queste pagine non sono uscite altre domande valide.')):
        r = g.evaluate(CREA, [1, fatte, None]); giornata(g, r['id'])
        if fatte > 7: ok('1 argomento · 1 domanda da aggiungere' in g.inner_text('.gg-riep'), 'conto al singolare', g.inner_text('.gg-riep'))
        g.evaluate("() => { const m = mockCervello({ modello: 'mock-ok', doppione: true }); IA.chiedi = async (x, fase, o) => { const y = await m(x, { ...(o || {}), fase }); if (y.j && y.j.domande) y.j.domande = []; return y; }; }"); g.locator('.gg-va .btn').click()
        ok(attesa(lambda: g.wait_for_function("f => document.querySelector('[data-avanzamento] .msg2')?.textContent === f", arg=frase, timeout=60000)), 'fonte che non basta: «%s»' % frase, [g.inner_text('[data-avanzamento]')[:300], g.evaluate("async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => [l.stato, l.ultimoErrore])")])
    g.context.close()
    # 4c. N120: i minuti del piano non tagliano più; il limite di 200 si dice solo quando c'è
    MINUTI = """([pid, k]) => { const p = Studio.pkPiani().find(x => x.id === pid), u = p.unita.map(x => x.uid); let v = new Set();
      for (const y of p.giorni) for (const x of y.voci) if (u.slice(0, k).includes(x.uid)) { x.min = v.has(x.uid) || x.isRipassoFSRS ? 0 : 14; if (!x.isRipassoFSRS) v.add(x.uid); } if (k === 2) { p.unita[2].pagine = [1, 900]; p.unita[2].pagineStampate = undefined; } PianiAI.salvaPiano(p); }"""
    def scegli(g, *u): g.evaluate("u => { document.querySelectorAll('input[data-uid]').forEach(x => { x.checked = u.includes(x.dataset.uid); }); document.querySelector('.gg-cosa select').dispatchEvent(new Event('change')); }", list(u)); return g.inner_text('.gg-stima')
    def quanto(g, n): g.locator('.gg-cosa select').select_option(n); return int((re.search(r'(\d+) domand', g.inner_text('.gg-riep')) or [0, 0])[1])
    g = pagina(b); r = g.evaluate(CREA, [3, 0, None]); g.evaluate(MINUTI, [r['id'], 2]); giornata(g, r['id'])
    u = r['uid']; x = [scegli(g, u[0]), scegli(g, u[0], u[1]), scegli(g, u[0], u[2]), scegli(g, u[2])]
    ok(not any('solito' in t or 'minut' in t for t in x) and [t.endswith('Al massimo 200 domande per argomento.') for t in x] == [False, False, True, True], 'niente più «Meno domande del solito»; il limite di 200 solo quando c’è', x)
    scegli(g, u[0]); n = [quanto(g, i) for i in '123']; ok(7 < n[0] < n[1] < n[2] and n[1] == r['serve'][u[0]], 'con 14 minuti: Poche < Normale < Tante, e Normale è il necessario', [n, r['serve']]); ok(not g.evaluate(FUORI), 'a 360 px sta tutto'); foto(g, '6-poco-tempo')
    # N120, scelta dell'utente: «In base al tempo» rimette il limite di prima, per questa volta; la riga dice quanto ci vuole a farle
    DURA = '[data-tempo]'; t2 = [g.inner_text(DURA)]; n4 = quanto(g, '4'); t2.append(g.inner_text(DURA)); ok(n4 == 7 and t2 == ['Per farle tutte: circa %d minuti, contando 1 minuto a domanda.' % n[2], 'Per farle tutte: circa 7 minuti, contando 1 minuto a domanda.'], '«In base al tempo»: 7 domande in 14 minuti, e la durata segue la scelta', [n4, t2]); ok(not g.evaluate(FUORI), 'a 360 px sta tutto anche così'); foto(g, '6b-in-base-al-tempo')
    g.evaluate("async () => { const g = new Date().toISOString(); for (let i = 0; i < 4; i++) await Stato.salva({ id: 'sq-t' + i, type: 'statq', updatedAt: 0, sk: 't', n: 5, ok: 5, ultima: '2027-01-01', esito: true, confidenceLog: [20, 50, 50, 80, 9000].map(s => ({ ts: g, corretto: true, livelloCertezza: 'alta', tempoRispostaMs: s * 1000 })) }); }")
    g.locator('.gg-va .btn').click(); ok(attesa(lambda: g.wait_for_function(FINE, timeout=60000)) and [len(v[0][1]) for v in g.evaluate(QUIZ, r['id']).values()] == [7], 'generate 7, non una di più', g.evaluate("pid => ArchivioQuiz.quizTutti().filter(q => q.pianoId === pid).map(q => q.domande.length)", r['id']))
    giornata(g, r['id']); ok(g.locator('.gg-cosa select').input_value() == '2' and '7 domande pronte' in g.inner_text('.gg-elenco'), 'riaperta: di nuovo «Normale», e chi ha finito col tempo resta pronto', g.inner_text('.gg-elenco'))
    scegli(g, u[1]); ok('al tuo ritmo di 50 secondi a domanda' in g.inner_text(DURA), 'con almeno 20 risposte usa la mediana dell’utente (50 s, con una pagina lasciata aperta 2 ore e mezza)', g.inner_text(DURA)); g.context.close()
    # 4d. N120: pronto col numero ridotto di prima (7 in 14 minuti) = resta pronto ovunque; aggiungere è una scelta
    g = pagina(b); r = g.evaluate(CREA, [3, 7, 2]); pid = r['id']; u = r['uid']; g.evaluate(MINUTI, [pid, 3])
    g.evaluate("async pid => { for (const q of ArchivioQuiz.quizTutti()) if (q.pianoId === pid) { const { chieste, ...z } = q; await ArchivioQuiz.salvaQuiz(z); } await Stato.scritto(); }", pid)   # com'è il quiz fatto prima di questa versione
    CORTI = "id => caricaChunk('giornata.js', () => typeof PreparaGiornata !== 'undefined').then(() => PreparaGiornata.corti(id)).then(s => [...s])"
    giornata(g, pid); t = g.inner_text('.gg-elenco'); q0 = g.evaluate(QUIZ, pid); ok(t.count('7 domande pronte') == 2 and t.count('da preparare') == 1 and g.locator('[data-completa]').is_hidden() and g.evaluate(CORTI, pid) == [], 'i due già pronti restano pronti, nella giornata e nella riga del giorno', [t, g.evaluate(CORTI, pid)])
    scegli(g, *u[:2]); ok(g.locator('.gg-va .btn').is_disabled() and '2 già pronti' in g.inner_text('.gg-riep'), 'scelti: niente da fare, 0 richieste', g.inner_text('.gg-riep'))
    n3 = quanto(g, '3'); ok(n3 > 2 * (r['serve'][u[0]] - 7), '«Tante» li propone da completare', n3); scegli(g, u[0]); m1 = re.search(r'(\d+) domand', g.inner_text('.gg-riep'))[1]; c0 = g.evaluate("() => __chiamate"); g.locator('.gg-va .btn').click(); tante = 7 + int(m1)
    ok(attesa(lambda: g.wait_for_function("([pid, u, n]) => ArchivioQuiz.quizTutti().find(q => q.pianoId === pid && q.uid === u).domande.length >= n && document.querySelector('[data-avanzamento]')?.classList.contains('fatto')", arg=[pid, u[0], tante], timeout=60000)) and g.evaluate("() => __chiamate") > c0, 'generazione finita')
    q1 = g.evaluate(QUIZ, pid); n1 = len(q1[u[0]][0][1]); ok(n1 == tante, 'aggiunte fino a «Tante», non una di più', [n1, tante]); ok([d['id'] for d in q1[u[0]][0][1][:7]] == [d['id'] for d in q0[u[0]][0][1]] and q1[u[1]] == q0[u[1]] and u[2] not in q1, 'le 7 di prima restano in testa, l’altro pronto non si tocca')
    ok(g.evaluate("id => ArchivioQuiz.quizTutti().find(q => q.pianoId === id[0] && q.uid === id[1]).chieste", [pid, u[0]]) == n1, 'il quiz porta con sé quante ne sono state chieste')
    # fermo a metà dopo aver chiesto il numero pieno: da completare anche senza la coda (un altro dispositivo)
    g.evaluate("async ([pid, u]) => { await CodaQuiz.svuotaTutto(); const q = ArchivioQuiz.quizTutti().find(q => q.pianoId === pid && q.uid === u); await ArchivioQuiz.salvaQuiz({ ...q, domande: q.domande.slice(0, 9) }); await Stato.scritto(); }", [pid, u[0]])
    ok(g.evaluate(CORTI, pid) == [u[0]], 'chiesto il numero pieno e fermo a 9: da completare; l’altro resta pronto', g.evaluate(CORTI, pid)); giornata(g, pid); ok('9 domande su %d' % r['serve'][u[0]] in g.inner_text('.gg-elenco') and g.inner_text('.gg-elenco').count('7 domande pronte') == 1, 'e la giornata dice la stessa cosa', g.inner_text('.gg-elenco')); g.context.close()
    # 5a. doppioni fra argomenti della stessa materia, 0 token: due lingue, tre materie; simili ma diverse passano
    g = pagina(b); g.evaluate("() => caricaStrumentiQuiz()"); D = lambda q, giusta, cit: {'domanda': q, 'opzioni': [giusta, 'un’altra cosa', 'niente di questo'], 'esatta': 0, 'citazioni': [{'t': cit}]}
    v = [D('Quale ione entra nella cellula durante la depolarizzazione?', 'Il sodio', 'durante la depolarizzazione il sodio entra nella cellula'), D('What happens to the equilibrium price when demand rises?', 'It rises', 'when demand rises the equilibrium price rises as well'), D('Qual è la velocità finale di un corpo lanciato a 12 m/s?', '12 m/s', 'senza attrito la velocità del corpo resta costante nel tempo')]
    doppie = [D('Durante la depolarizzazione quale ione entra nella cellula?', 'Il sodio', 'altra pagina del libro con parole diverse da quelle'), D('Che ione passa per primo?', 'Il sodio', 'durante la depolarizzazione il sodio entra nella cellula'), D('When demand rises, what happens to the equilibrium price?', 'It rises', 'another page of the very same book, other words')]
    altrui = v; diverse = [D('Quale ione esce dalla cellula durante la ripolarizzazione?', 'Il potassio', 'durante la ripolarizzazione il potassio esce dalla cellula'), D('What happens to the equilibrium quantity when supply falls?', 'It falls', 'when supply falls the equilibrium quantity falls as well'), D('Qual è la velocità finale di un corpo lanciato a 30 m/s?', '30 m/s', 'il moto rettilineo uniforme conserva la velocità iniziale')]
    # 31/12 (difetto trovato da D): fra argomenti diversi la somiglianza non basta, serve la stessa risposta; se è un numero, anche gli stessi dati
    buone = [D('Dove avviene la fotosintesi nella cellula vegetale?', 'Nei cloroplasti', 'z'), D('What happens to the equilibrium quantity when demand rises?', 'It rises sharply', 'z'), D('Un corpo passa da 5 m/s a 25 m/s con a = 4 m/s². Quanto tempo impiega?', '5 s', 'a costante')]
    simili = [D('Dove avviene la glicolisi nella cellula vegetale?', 'Nel citoplasma', 'z'), D('What happens to the equilibrium price when demand rises?', 'It rises', 'z'), D('Un corpo a 20 m/s frena con a = 4 m/s². Quanto tempo impiega?', '5 s', 'a costante')]
    g.evaluate("() => caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined')"); y = g.evaluate("([a, l, v, d]) => [a.map(q => CodaQuizQualita.doppia(q, CervelloQuiz.confrontabili(q, l))), d.map(q => CodaQuizQualita.doppia(q, CervelloQuiz.confrontabili(q, v))), a.map(q => CervelloQuiz.confrontabili(q, l.map(x => ({ ...x, qui: true }))).length)]", [buone, simili, v, doppie]); ok(y == [[False] * 3, [True] * 3, [3] * 3], 'fra argomenti diversi: simili con risposta o dati diversi tenute, doppioni veri presi; nello stesso argomento si confrontano tutte', y)
    x = g.evaluate("([v, a, b]) => [a.map(q => CodaQuizQualita.doppia(q, v)), b.map(q => CodaQuizQualita.doppia(q, v))]", [v, doppie, diverse]); ok(x == [[True] * 3, [False] * 3], 'doppioni riconosciuti in tutta la materia, simili ma diverse tenute', x)
    ms = g.evaluate("([v, q]) => { const l = Array.from({ length: 1000 }, (_, i) => ({ ...v[i % 3], domanda: v[i % 3].domanda + ' caso' + i })), t = performance.now(); for (const x of q) CodaQuizQualita.doppia(x, l); return (performance.now() - t) / q.length; }", [v, diverse]); ok(ms < 150, 'confronto con 1.000 domande: %d ms per domanda' % ms, ms); g.context.close()
    # 5d. (misura di D) l'AI rifà solo domande di un ALTRO argomento: si scartano prima dei revisori, 9 gruppi a vuoto = 9 scritture, poi si ferma e lo dice
    g = pagina(b); r = g.evaluate(CREA, [2, 7, None]); v = g.evaluate("""async ([pid, u]) => { const acc = CodaQuiz.accountAttuale(), m = mockCervello({ modello: 'mock-ok' }), n = { scritture: 0, revisioni: 0 }; let copia = null;
      const p = Studio.pkPiani().find(x => x.id === pid), L = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, pid)), piano = i => PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: [L[i].micro] }), T = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
      const chiama = async (x, o) => { const y = await m(x, o || {}); if (y.j && y.j.domande) { if (copia) { n.scritture++; y.j.domande = copia.slice(0, y.j.domande.length).map(d => ({ ...d })); } else (chiama.c = chiama.c || []).push(...y.j.domande.map(d => ({ ...d }))); } else if (copia) n.revisioni++; return y; };
      const corsa = async i => { await CodaQuizRunner.creaPianoDaTesto(acc, T, { quantita: 1, materia: 'Biologia', argomento: L[i].titolo, step: '1', pianoId: pid }, piano(i)); for (let k = 0; k < 40; k++) if ((await CodaQuizRunner.avanza(acc, undefined, { chiama })).esito === 'vuoto') break; };
      await corsa(0); copia = chiama.c; await corsa(1); const l = (await CodaQuiz.lista(acc)).find(l => l.specifica.microstep === u[1]); return [n.scritture, n.revisioni, l.stato, l.risultati.length]; }""", [r['id'], r['uid']]); ok(v[0] <= 9 and v[1] == 0 and v[2:] == ['in_pausa', 7], 'solo doppioni di un altro argomento: %d scritture, %d revisioni, poi si ferma' % (v[0], v[1]), v); g.context.close()
    # 5. piano senza quiz e senza misure
    g = pagina(b); r = g.evaluate(CREA, [31, 0, None]); giornata(g, r['id']); foto(g, '5-senza-misure'); t = g.inner_text('[data-giornata-piede]')
    ok('richieste all’AI' in t and 'Stima dai' not in t and g.locator('.gg-va .btn').inner_text() == 'Genera', 'senza misure non inventa il tempo', t)
    g.context.close()
    # 5b. due dispositivi con lo stesso Drive: prima uno dopo l'altro (niente rifatto), poi insieme senza rete fra loro (niente perso)
    # la ripresa automatica dell'app è spenta: prendeva un lavoro in attesa senza passare da `chiama`, e la prova contava un argomento mai fatto
    AVVIA = """async ([pid, chi, lotti]) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); CodaQuizUI.prosegui = async () => undefined; IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
      if (!window.__m) { __m = mockCervello({ modello: 'mock-ok' }); window.__chiamate = 0; localStorage.setItem('_mockCervello', chi === 'a' ? '3000' : '7000'); } const chiama = async (x, o) => { __chiamate++; if (window.__lento) await new Promise(z => setTimeout(z, __lento)); return __m(x, o || {}); };
      const p = Studio.pkPiani().find(x => x.id === pid), L = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, pid)), q = PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: L.map(u => u.micro) }), acc = CodaQuiz.accountAttuale();
      const T = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.', n0 = __chiamate;
      await CodaQuizRunner.creaPianoDaTesto(acc, T, { quantita: 1, materia: 'Biologia', argomento: 'Argomento 1', step: '1', pianoId: pid }, q);
      for (let i = 0; i < (lotti || 40); i++) { const x = await CodaQuizRunner.avanza(acc, undefined, { chiama }); if (x.esito === 'vuoto') break; } await Stato.scritto(); return [__chiamate - n0, q.totale]; }"""
    drv = Drive(); A = dispositivo(b, BASE, drv); B = dispositivo(b, BASE, drv, 1); a_mano(A); a_mano(B)
    for x in (A, B): x.evaluate(MOCK_CERVELLO); x.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e)))
    sync(A); pid = A.evaluate(CREA, [1, 7, None])['id']; sync(A); sync(B); L = lambda x: {u: [[d['id'], d['q']] for d in v[0][1]] for u, v in x.evaluate(QUIZ, pid).items()}; tutte = lambda x: [d for v in L(x).values() for d in v]
    ok(len(tutte(B)) == 7 and L(A) == L(B), 'premessa: il quiz di A è arrivato su B', [L(A), L(B)]); primi = tutte(A)
    A.evaluate(AVVIA, [pid, 'a', 1]); meta = len(tutte(A)); sync(A); sync(B); n, tot = B.evaluate(AVVIA, [pid, 'b', 0]); sync(B); sync(A); A.evaluate("() => ArchivioQuiz.migra()"); n2 = A.evaluate(AVVIA, [pid, 'a', 0])[0]; sync(A); sync(B)
    ok(7 < meta < tot and L(A) == L(B) and len(tutte(A)) == tot and n2 == 0, 'uno dopo l’altro: B fa solo le mancanti (%d, poi %d), A non rifà niente' % (meta, tot), [meta, tot, len(tutte(A)), len(tutte(B)), n, n2])
    ok(tutte(A)[:7] == primi and all(len(v) == 1 for v in A.evaluate(QUIZ, pid).values()), 'uno dopo l’altro: le 7 di prima in testa, un solo quiz'); A.context.close(); B.context.close()
    # 5b2. insieme con Drive che funziona (soglia 78-5 di D): B parte mentre A lavora, un gruppo per volta a turno; al massimo un gruppo in più
    drv = Drive(); A = dispositivo(b, BASE, drv); B = dispositivo(b, BASE, drv, 1); a_mano(A); a_mano(B)
    for x in (A, B): x.evaluate(MOCK_CERVELLO)
    sync(A); pid = A.evaluate(CREA, [1, 7, None])['id']; sync(A); sync(B); giri = 0
    while giri < 8:
        n = [x.evaluate(AVVIA, [pid, c, 1])[0] for x, c in ((A, 'a'), (B, 'b'))]; giri += 1
        if n == [0, 0]: break
    for x in (A, B) * 3: sync(x); x.evaluate("() => ArchivioQuiz.migra()")
    ok(tot <= len(tutte(A)) <= tot + 6 and L(A) == L(B), 'insieme, con Drive in linea: al massimo un gruppo in più (%d su %d)' % (len(tutte(A)), tot), [len(tutte(A)), len(tutte(B)), giri]); A.context.close(); B.context.close()
    # 5b3. (rosso di D, 14 mancanti) lavorano davvero nello stesso momento: chiamate lente, B parte dopo A; il gruppo già partito resta, poi si chiedono solo le mancanti
    drv = Drive(); A = dispositivo(b, BASE, drv); B = dispositivo(b, BASE, drv, 1); a_mano(A); a_mano(B)
    for x in (A, B): x.evaluate(MOCK_CERVELLO); x.evaluate('() => { window.__lento = 1200; }')
    sync(A); pid = A.evaluate(CREA, [1, 1, None])['id']; sync(A); sync(B); A.evaluate("() => { window.__lento = 1200; }"); PARTI = '(a) => { window.__fine = 0; void (' + AVVIA + ')(a).then(() => { window.__fine = 1; }, e => { window.__fine = String(e); }); }'
    A.evaluate(PARTI, [pid, 'a', 0]); A.wait_for_function('() => __chiamate > 1'); B.evaluate(PARTI, [pid, 'b', 0])
    for x in (A, B): x.wait_for_function('() => window.__fine', timeout=90000)
    for x in (A, B) * 3: sync(x); x.evaluate("() => ArchivioQuiz.migra()")
    ok(tot <= len(tutte(A)) <= tot + 6 and L(A) == L(B) and [x.evaluate('() => __fine') for x in (A, B)] == [1, 1], 'nello stesso momento, chiamate lente: al massimo un gruppo in più (%d su %d)' % (len(tutte(A)), tot), [len(tutte(A)), len(tutte(B)), A.evaluate('() => __fine'), B.evaluate('() => __fine')]); A.context.close(); B.context.close()
    # 5b4. (misura di D, 31/12: 9 in più) più argomenti: la risposta dell'AI arriva su B quando A ha già finito quell'argomento. Si riconta prima di salvare, argomento per argomento
    GRUPPO = """async ([pid, chi, fermo, uid]) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); CodaQuizUI.prosegui = async () => undefined; IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
      const acc = CodaQuiz.accountAttuale(); if (!window.__m) { __m = mockCervello({ modello: 'mock-ok' }); localStorage.setItem('_mockCervello', chi === 'a' ? '3000' : '7000');
        const p = Studio.pkPiani().find(x => x.id === pid), L = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, pid)), q = PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: L.map(u => u.micro) });
        await CodaQuizRunner.creaPianoDaTesto(acc, 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.', { quantita: 1, materia: 'Biologia', argomento: 'Argomento 1', step: '1', pianoId: pid }, q); }
      window.__ferma = fermo; window.__attende = 0; window.__esito = null; const chiama = async (x, o) => { while (window.__ferma) { __attende = 1; await new Promise(z => setTimeout(z, 50)); } return __m(x, o || {}); };
      const soloLavori = (await CodaQuiz.lista(acc)).filter(l => l.specifica.microstep === uid).map(l => l.id), vai = async () => { for (let i = 0; i < 40; i++) { const x = await CodaQuizRunner.avanza(acc, undefined, { chiama, soloLavori }); if (fermo || x.esito !== 'checkpoint') { await Stato.scritto(); return __esito = [x.esito, x.lavoro && x.lavoro.stato, x.errore || '']; } } return __esito = ['troppi']; };
      if (fermo) { void vai().catch(e => { __esito = [String(e)]; }); return 0; } return await vai(); }"""
    CODA = "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).map(l => l.stato)"
    def coppia(n):
        drv = Drive(); A = dispositivo(b, BASE, drv); B = dispositivo(b, BASE, drv, 1); a_mano(A); a_mano(B)
        for x in (A, B): x.evaluate(MOCK_CERVELLO); x.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e)))
        sync(A); r = A.evaluate(CREA, [n, 1, None]); sync(A); sync(B); return drv, A, B, r['id'], r['serve']
    def fine(A, B, pid, serve):
        for x in (A, B) * 3: sync(x); x.evaluate("() => ArchivioQuiz.migra()")
        q = L(A); return {u: len(q.get(u, [])) - v for u, v in serve.items()}, q == L(B)
    for n in (2, 3):
        drv, A, B, pid, serve = coppia(n); esiti = []
        for u in serve:   # l'ordine della coda cambia da un dispositivo all'altro: qui lavorano sullo stesso argomento
            B.evaluate(GRUPPO, [pid, 'b', True, u]); B.wait_for_function('() => window.__attende'); esiti.append(A.evaluate(GRUPPO, [pid, 'a', False, u])[0]); sync(A)
            B.evaluate('() => { window.__ferma = false; }'); B.wait_for_function('() => window.__esito', timeout=40000); esiti.append(B.evaluate('() => __esito')[:2])
        piu, uguali = fine(A, B, pid, serve)
        ok(set(piu.values()) == {0} and uguali, '%d argomenti, risposta arrivata ad argomento già finito: 0 in più per argomento, %d in tutto' % (n, sum(piu.values())), [piu, uguali, esiti])
        ok(esiti == ['completato', ['completato', 'completato']] * n and set(B.evaluate(CODA)) == {'completato'}, '%d argomenti: il gruppo tolto non è a vuoto, il lavoro si chiude completo' % n, [esiti, B.evaluate(CODA)]); A.context.close(); B.context.close()
    # la sincronizzazione non riesce proprio lì: si salva col conto di prima, niente si perde
    drv, A, B, pid, serve = coppia(2); prima = len(tutte(B)); B.evaluate(GRUPPO, [pid, 'b', True, next(iter(serve))]); B.wait_for_function('() => window.__attende'); drv.prima = lambda m, u, c: (500, '{}')
    B.evaluate('() => { window.__ferma = false; }'); B.wait_for_function('() => window.__esito', timeout=60000); dopo = L(B); drv.prima = None; n3 = sum(map(len, dopo.values())); esito = B.evaluate('() => __esito')
    ok(n3 > prima and esito[0] == 'checkpoint', 'sincronizzazione fallita prima di salvare: il gruppo si salva lo stesso (da %d a %d)' % (prima, n3), esito)
    piu, uguali = fine(A, B, pid, serve); ids = {d[0] for d in tutte(A)}; ok(uguali and all(d[0] in ids for v in dopo.values() for d in v), 'poi Drive torna: tutte arrivano anche all’altro', [piu, uguali]); A.context.close(); B.context.close()
    # liberi, nello stesso momento e con chiamate lente: può restare solo il gruppo (fino a 6) che i due stanno salvando insieme
    for n in (2, 3):
        drv, A, B, pid, serve = coppia(n)
        for x in (A, B): x.evaluate('() => { window.__lento = 1200; }')
        A.evaluate(PARTI, [pid, 'a', 0]); A.wait_for_function('() => __chiamate > 1'); B.evaluate(PARTI, [pid, 'b', 0])
        for x in (A, B): x.wait_for_function('() => window.__fine', timeout=240000)
        piu, uguali = fine(A, B, pid, serve); print('  NUMERI liberi %d argomenti: in più %s, totale %d' % (n, list(piu.values()), sum(piu.values())))
        ok(uguali and all(0 <= v <= 6 for v in piu.values()), '%d argomenti nello stesso momento: al massimo un gruppo in più per argomento' % n, [piu, uguali]); A.context.close(); B.context.close()
    # 5d2. N78.f (31/12) «Annulla» e poi la stessa richiesta: riparte con le domande già pagate. Prima 0 chiamate, lo schermo diceva «Pronti: 6 domande» e il quiz non c'era
    RIFAI = """async ([pid, come]) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); CodaQuizUI.prosegui = async () => undefined; IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
      const acc = CodaQuiz.accountAttuale(), m = mockCervello({ modello: 'mock-ok' }), p = Studio.pkPiani().find(x => x.id === pid), L = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, pid)), piano = (intensita = 2) => PianificazioneQuiz.calcola({ modalita: 'auto', intensita, microstep: L.map(u => u.micro) });
      let n = 0, porta = null, apri = () => undefined; const chiama = async (x, o) => { n++; if (porta) await porta; return m(x, o || {}); };
      const IT = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.', EN = 'The cell membrane contains a phospholipid bilayer with selective transport proteins.\\n\\nActive transport uses ATP to move ions against their gradient.';
      const chiedi = async (t = IT, q = piano()) => (await CodaQuizRunner.creaPianoDaTesto(acc, t, { quantita: 1, materia: 'Biologia', argomento: 'Argomento 1', step: '1', pianoId: pid }, q))[0], passo = () => CodaQuizRunner.avanza(acc, undefined, { chiama }), tutto = async () => { for (let i = 0; i < 40; i++) if ((await passo()).esito === 'vuoto') break; };
      const l = await chiedi(), serve = l.specifica.quantita, ris = async () => (await CodaQuiz.lista(acc)).map(x => [x.id === l.id, x.stato, x.risultati.length]); let gia = [], extra = null;
      if (come === 'pronte') { await passo(); }
      if (come === 'volo') { porta = new Promise(z => { apri = z; }); const a = passo(); while (!n) await new Promise(z => setTimeout(z, 20)); await CodaQuiz.annulla(acc, l.id); const r = await chiedi(), b = await passo(); extra = [r.stato, b.esito, n]; apri(); porta = null; extra.push((await a).esito); await tutto(); }
      else { gia = (await CodaQuiz.lista(acc))[0].risultati.map(q => q.id); if (come !== 'mai') await CodaQuiz.annulla(acc, l.id); if (come === 'elimina') extra = [await CodaQuiz.elimina(acc, l.id), (await CodaQuiz.lista(acc)).length];
        const r = await (come === 'numero' ? chiedi(IT, piano(3)) : come === 'lingua' ? chiedi(EN) : chiedi()); if (come === 'numero' || come === 'lingua') extra = [r.id !== l.id, r.risultati.length, r.specifica.quantita]; await tutto(); }
      await Stato.scritto(); const q = ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid && !r.deleted); return { n, serve, lavori: await ris(), quiz: q.map(r => r.domande.length), tenute: gia.every(i => q.some(r => r.domande.some(d => d.id === 'q-drv-' + i))) && gia.length, extra }; }"""
    R = {}
    for come in ('mai', 'subito', 'pronte', 'volo', 'numero', 'lingua', 'elimina'):
        A = dispositivo(b, BASE, Drive()); a_mano(A); A.evaluate(MOCK_CERVELLO); A.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e))); pid = A.evaluate(CREA, [1, 0, None])['id']; R[come] = A.evaluate(RIFAI, [pid, come]); A.context.close()
    pieno = lambda r: r['quiz'] == [r['serve']] and r['lavori'] == [[True, 'completato', r['serve']]]; n0 = R['mai']['n']
    ok(pieno(R['mai']) and n0 > 3, 'premessa: senza annullare, un quiz pieno con %d chiamate' % n0, R['mai']); ok(pieno(R['subito']) and R['subito']['n'] == n0, 'annullato prima del primo gruppo e richiesto: riparte e finisce', R['subito'])
    ok(pieno(R['pronte']) and R['pronte']['n'] == n0 and R['pronte']['tenute'] > 0, 'annullato con %s domande pronte: restano, e nessuna chiamata in più' % R['pronte']['tenute'], R['pronte'])
    x = R['volo']; ok(pieno(x) and x['n'] == n0 and x['extra'] == ['in_esecuzione', 'vuoto', 1, 'checkpoint'], 'annullato con una chiamata in volo e richiesto: aspetta quella, non ne paga un’altra', x)
    for come in ('numero', 'lingua'): x = R[come]; ok(x['extra'][:2] == [True, 0] and x['quiz'] == [x['extra'][2]] and x['lavori'].count([True, 'annullato', 0]) == 1, 'richiesta con %s: un lavoro nuovo, quello annullato resta annullato' % ('un altro numero' if come == 'numero' else 'un’altra fonte in inglese'), x)
    ok(R['elimina']['extra'] == [True, 0] and pieno(R['elimina']), '«Elimina» dopo «Annulla»: come prima, si riparte da zero', R['elimina'])
    # 5d3. N78.g (difetto trovato da D) l'innesto nel quiz cade: il lavoro risultava completo, le domande pagate restavano fuori dal quiz e niente diceva che mancavano
    FERME = """async ([pid, come]) => { await caricaStrumentiQuiz(); await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined'); IA.impostaChiave('groq', 'gsk_' + 'x'.repeat(48));
      const acc = CodaQuiz.accountAttuale(), m = mockCervello({ modello: 'mock-ok' }), p = Studio.pkPiani().find(x => x.id === pid), L = PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, pid)), q = PianificazioneQuiz.calcola({ modalita: 'auto', intensita: 2, microstep: L.map(u => u.micro) });
      let n = 0; const chiama = async (x, o) => { n++; return m(x, o || {}); }, T = 'La membrana cellulare contiene un doppio strato di fosfolipidi con proteine di trasporto selettivo.\\n\\nIl trasporto attivo usa ATP per spostare ioni contro gradiente.';
      const quiz = () => ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid && !r.deleted).map(r => [r.domande.length, new Set(r.domande.map(d => d.id)).size]), vero = ArchivioQuiz.salvaQuiz, prosegui = CodaQuizUI.prosegui;
      await CodaQuiz.svuotaTutto(); if (come === 'campo') { const r = Stato.prendi(ArchivioQuiz.quizTutti()[0].id); delete r.modelli; await Stato.salva(r); } else ArchivioQuiz.salvaQuiz = async () => { throw new Error('innesto caduto'); };
      CodaQuizUI.prosegui = async () => undefined; await CodaQuizRunner.creaPianoDaTesto(acc, T, { quantita: 1, materia: 'Biologia', argomento: 'Argomento 1', step: '1', pianoId: pid }, q); for (let i = 0; i < 40; i++) if ((await CodaQuizRunner.avanza(acc, undefined, { chiama })).esito === 'vuoto') break;
      const cade = quiz(), l = (await CodaQuiz.lista(acc))[0]; ArchivioQuiz.salvaQuiz = vero; CodaQuizUI.prosegui = prosegui; const pagate = n;
      if (come === 'piano') { Stato.elimina('pk-' + pid); await prosegui(); return { cade, dopo: quiz(), n: n - pagate }; }
      const riapri = come === 'completa' ? () => CodaQuiz.coperti(acc, pid) : prosegui; await riapri(); const dopo = quiz(), r = ArchivioQuiz.quizTutti().find(r => r.pianoId === pid), via = r.domande[r.domande.length - 1].id;
      await ArchivioQuiz.salvaQuiz({ ...r, domande: r.domande.filter(d => d.id !== via) }); const v = Stato.ver; await riapri(); await CodaQuiz.coperti(acc, pid); await Stato.scritto();
      return { cade, stato: l.stato, dopo, serve: q.totale, tolta: quiz(), ferma: Stato.ver === v, n: n - pagate }; }"""
    for come, nome in (('campo', 'quiz senza il campo «modelli»'), ('riapri', 'innesto caduto, app riaperta'), ('completa', 'innesto caduto, si riguarda che cosa manca'), ('piano', 'innesto caduto, poi piano eliminato')):
        A = dispositivo(b, BASE, Drive()); a_mano(A); A.evaluate(MOCK_CERVELLO); A.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e))); pid = A.evaluate(CREA, [1, 8, None])['id']; x = A.evaluate(FERME, [pid, come]); A.context.close()
        if come == 'piano': ok(x['cade'] == x['dopo'] and x['n'] == 0, nome + ': niente quiz nuovi', x); continue
        s1 = x['serve']; ok((x['cade'] == [[s1, s1]] if come == 'campo' else x['cade'] == [[8, 8]]) and x['stato'] == 'completato' and x['dopo'] == [[s1, s1]] and x['n'] == 0, nome + ': le domande già pagate sono nel quiz (%d), 0 chiamate, 0 doppie' % s1, x)
        ok(x['tolta'] == [[s1 - 1, s1 - 1]] and x['ferma'], nome + ': una domanda tolta a mano non torna, e riaprire non scrive niente', x)
    # 5d4. (rilievo di D) domande ferme qui, e intanto l'altro dispositivo ha scritto le stesse con altre parole: entrano solo le diverse, in italiano e in inglese; la doppia non si ritenta
    A = dispositivo(b, BASE, Drive()); a_mano(A); A.evaluate(MOCK_CERVELLO); A.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e))); pid = A.evaluate(CREA, [1, 3, None])['id']
    x = A.evaluate("""async ([pid, altre, doppie, diverse]) => { await caricaStrumentiQuiz(); CodaQuizUI.prosegui = async () => undefined; const acc = CodaQuiz.accountAttuale(), uid = (await CodaQuiz.lista(acc))[0].specifica.microstep;
      const r = ArchivioQuiz.quizTutti().find(r => r.pianoId === pid), b = altre.map((q, i) => ({ id: 'q-drv-cv-altro' + i, sk: r.id, t: 'mcq', lv: 'Applicativo', q: q.domanda, o: q.opzioni, e: ['x'], ew: [], cit: q.citazioni })); await ArchivioQuiz.salvaQuiz({ ...r, domande: [...r.domande, ...b] });
      await CodaQuiz.svuotaTutto(); const l = await CodaQuiz.aggiungi(acc, { tipo: 'testo', id: 'fermo', versione: 'sha256:' + 'b'.repeat(64) }, { quantita: 6, serve: 9, materia: 'Biologia', argomento: 'Argomento 1', step: '1', microstep: uid, pianoId: pid, quizId: r.id }, Date.now(), { pagine: [{ n: 1, testo: 'x' }], pagineVuote: 0 });
      const ris = [...doppie, ...diverse].map((q, i) => ({ ...q, opzioni: [...q.opzioni, 'una quarta cosa', 'una quinta cosa'], id: 'cv-mia' + i, motore: 'cervello', tipo: 'mcq', livello: 'Applicativo', spiegazione: 'Dal libro', passi: ['Dal libro'], spiegazioneDistrattori: ['no', 'no', 'no', 'no'], fonte: 'Libro' }));
      const db = await new Promise((ok, ko) => { const q = indexedDB.open(CodaQuiz.NOME_DB); q.onsuccess = () => ok(q.result); q.onerror = () => ko(q.error); }); await new Promise(z => { const t = db.transaction('lavori', 'readwrite'); t.objectStore('lavori').put({ ...l, stato: 'completato', risultati: ris }); t.oncomplete = z; }); db.close();
      const vedi = () => ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid && !r.deleted).map(r => r.domande.map(d => d.q)), p = async () => (await CodaQuiz.coperti(acc, pid)).get(uid).pronte;
      const n1 = await p(), q1 = vedi(), v = Stato.ver, l1 = JSON.stringify(await CodaQuiz.lista(acc)), n2 = await p(); return { n1, n2, q: q1, uguale: JSON.stringify(vedi()) === JSON.stringify(q1) && Stato.ver === v && JSON.stringify(await CodaQuiz.lista(acc)) === l1, lavoro: (await CodaQuiz.lista(acc)).map(l => [l.stato, l.risultati.length, CodaQuiz.incompleta(l)]) }; }""", [pid, altrui, doppie, diverse]); A.context.close()
    dentro = x['q'][0]; ok(len(x['q']) == 1 and all(q['domanda'] in dentro for q in diverse + altrui) and not any(q['domanda'] in dentro for q in doppie) and len(dentro) == 9, 'domande ferme: le 3 diverse entrano, le 3 riscritte no (IT ed EN)', x)
    ok(x['uguale'] and x['n1'] == x['n2'] == 9 and x['lavoro'] == [['completato', 3, False]], 'domande ferme: le doppie non contano come pronte e non si ritentano', x)
    # 5d5. (rilievo di D) domande ferme di un lavoro senza un quiz suo, e intanto l'altro dispositivo ha creato il quiz dell'argomento: entrano in quello, non ne nasce un secondo
    A = dispositivo(b, BASE, Drive()); a_mano(A); A.evaluate(MOCK_CERVELLO); A.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e))); pid = A.evaluate(CREA, [1, 0, None])['id']
    x = A.evaluate("""async ([pid, avvia]) => { const vero = ArchivioQuiz.salvaQuiz; ArchivioQuiz.salvaQuiz = async () => { throw new Error('innesto caduto'); }; await eval(avvia)([pid, 'a', 0]); ArchivioQuiz.salvaQuiz = vero; const acc = CodaQuiz.accountAttuale(), L = await CodaQuiz.lista(acc), uid = L[0].specifica.microstep;
      const prima = ArchivioQuiz.quizTutti().length; await ArchivioQuiz.salvaQuiz({ id: 'qc-coda-altrui', type: 'qcreato', updatedAt: 0, titolo: 'Altrui', argomento: 'Altrui', materia: 'Biologia', cosa: 'coda del piano', pianoId: pid, uid, codaId: 'cq-altrui', fonti: [], domande: [{ id: 'q-drv-cv-suo', sk: 'qc-coda-altrui', t: 'mcq', lv: 'Applicativo', q: 'Una domanda tutta diversa?', o: ['zeta', 'eta', 'teta', 'iota'], e: ['x'], ew: [], cit: [] }], creato: new Date().toISOString(), modelli: [], scartate: 0 });
      await CodaQuiz.coperti(acc, pid); const vedi = () => ArchivioQuiz.quizTutti().filter(r => r.pianoId === pid && !r.deleted).map(r => [r.uid === uid, r.id === 'qc-coda-altrui', r.domande.length]).sort(), v1 = vedi(); await CodaQuiz.coperti(acc, pid); return { prima, v1, uguale: JSON.stringify(vedi()) === JSON.stringify(v1), ferme: L.map(l => l.risultati.length) }; }""", [pid, AVVIA]); A.context.close()
    ok(x['prima'] == 0 and x['ferme'][0] > 7 and x['v1'] == [[True, True, 1 + x['ferme'][0]]] and x['uguale'], 'recupero: nel quiz che l’argomento ha già, uno solo (%d domande)' % x['v1'][0][2], x)
    # 5c. Drive fermo prima di partire (scaduto, errore, muto): avviso e nessuna chiamata senza un tocco; fermo a metà: lo dice e continua
    drv = Drive(); A = dispositivo(b, BASE, drv); a_mano(A); A.evaluate(MOCK_CERVELLO); sync(A); pid = A.evaluate(CREA, [2, 7, None])['id']; sync(A)
    for come, js in (('errore', "Drive.sincronizza = async () => { Drive.cambia('errore', 'prova'); }"), ('accesso scaduto', "Drive.sincronizza = async () => { Drive.cambia('attesa', 'prova'); }"), ('nessuna risposta', "Drive.sincronizza = () => { Drive.cambia('incorso'); return new Promise(() => {}); }")):
        A.evaluate('() => { Drive.stato.ultimoSync = Date.now() - 7e5; Drive.cambia("ok"); ' + js + '; window.__chiamate = 0; }'); giornata(A, pid); A.locator('.gg-va .btn').click()
        d = A.locator('.dialogo'); visto = attesa(lambda: d.get_by_text('Non riesco a sincronizzare').wait_for(timeout=26000)); n = A.evaluate('() => __chiamate')
        d.get_by_role('button', name='Annulla', exact=True).click(); d.wait_for(state='detached'); ok(visto and n == 0 and A.evaluate('() => __chiamate') == 0 and A.locator('[data-giornata]').count() == 1, 'Drive fermo prima (%s): avvisa, 0 chiamate, «Annulla» non parte' % come, [visto, n])
    # 31/12 (difetto trovato da D): Drive sano ma lento, lo stato passa da «attesa» a «in corso» e non si vede mai «ok»: 90 secondi (orologio finto) senza avviso; poi smette di riuscire: avviso fra 30 e 36 s
    v = A.evaluate("""() => { const vero = Date.now; let t = vero(); Date.now = () => t; const falsi = []; let dopo = 0; Drive.stato.ultimoSync = t; Drive.cambia('ok'); CodaQuizUI.syncFerma();
      for (let i = 1; i <= 60; i++) { t += 1500; Drive.cambia(i % 2 ? 'attesa' : 'incorso'); if (i % 5 === 0) Drive.stato.ultimoSync = t; if (CodaQuizUI.syncFerma()) falsi.push(i); }
      while (!CodaQuizUI.syncFerma() && dopo < 90) { t += 1500; dopo += 1.5; Drive.cambia(dopo % 3 ? 'attesa' : 'incorso'); } Date.now = vero; Drive.stato.ultimoSync = vero(); Drive.cambia('ok'); return [falsi.length, dopo]; }"""); ok(v[0] == 0 and 30 <= v[1] <= 36, 'Drive lento ma sano: nessun avviso falso; se smette di riuscire, avviso dopo %s s' % v[1], v)
    # 31/12 (difetto trovato da D): Drive funziona, ma al tocco una sync è già in corso, o sta per partire: nessun avviso
    for come, js in (('già in corso', "Drive.stato.ultimoSync = Date.now() - 7e5; Drive.cambia('incorso'); Drive.sincronizza = async () => {}; setTimeout(() => { Drive.stato.ultimoSync = Date.now(); Drive.cambia('ok'); Drive.cambia('attesa'); }, 900);"), ('in partenza', "Drive.stato.ultimoSync = Date.now() - 6e4; Drive.cambia('attesa'); Drive.sincronizza = async () => {};")):
        A.evaluate('() => { window.__p = null; ' + js + ' void CodaQuizUI.puoPartire().then(x => { window.__p = x; }); }'); ok(attesa(lambda: A.wait_for_function('() => window.__p !== null', timeout=8000)) and A.evaluate('() => window.__p') is True and not A.locator('.dialogo').count(), 'sync %s al tocco: parte senza avviso' % come)
        A.evaluate("() => document.querySelectorAll('.dialogo-sfondo').forEach(x => x.remove())")
    A.evaluate("() => { Drive.sincronizza = async () => { Drive.stato.ultimoSync = Date.now(); Drive.cambia('ok'); }; IA.pianificaBudgetCaratteri = async () => ({ caratteri: 30000 }); IA.budgetComune = async () => null; window.__lento = 150; }"); A.locator('.gg-va .btn').click(); A.wait_for_function("() => __chiamate > 1"); prima = A.inner_text('[data-avanzamento] .msg2')
    A.evaluate("() => { Drive.sincronizza = async () => { Drive.cambia('errore', 'prova'); }; Drive.cambia('errore', 'prova'); }"); dice = attesa(lambda: A.wait_for_function("() => /Non riesco a sincronizzare: se generi anche/.test(document.querySelector('[data-avanzamento] .msg2')?.textContent || '')", timeout=8000))
    fin = attesa(lambda: attendi_async(A, "async () => (await CodaQuiz.lista(CodaQuiz.accountAttuale())).every(l => l.stato === 'completato' && l.specifica.quantita > 7)", None, 60000)); ok('sincronizzare' not in prima and dice and fin, 'Drive fermo a metà: lo dice a schermo e finisce', [prima, dice, fin]); A.context.close()
    drv = Drive(); A = dispositivo(b, BASE, drv); B = dispositivo(b, BASE, drv, 1); a_mano(A); a_mano(B)
    for x in (A, B): x.evaluate(MOCK_CERVELLO)
    pid = A.evaluate(CREA, [1, 7, None])['id']; A.evaluate("() => CodaQuiz.svuotaTutto()"); sync(A); sync(B); primi = tutte(A)
    for x in (A, B): x.evaluate("() => { window.__s = Drive.sincronizza; Drive.sincronizza = async () => { Drive.cambia('errore', 'prova'); }; }")
    A.evaluate(AVVIA, [pid, 'a', 0]); B.evaluate(AVVIA, [pid, 'b', 0]);
    for x in (A, B): x.evaluate("() => { Drive.sincronizza = window.__s; Drive.cambia('ok'); }")
    fa, fb = tutte(A), tutte(B)
    for x in (A, B) * 3: sync(x); x.evaluate("() => ArchivioQuiz.migra()")
    ids = {d[0] for d in tutte(A)}; ok(len(ids) == 7 + 2 * (tot - 7) and L(A) == L(B) and {d[0] for d in fa + fb} == ids and len({d[1] for d in tutte(A)}) == len(ids), 'insieme, senza vedersi: stesso elenco, nessuna domanda persa né doppia (%d)' % len(ids), [len(fa), len(fb), len(tutte(A)), len(tutte(B)), sorted(tutte(A)) == sorted(tutte(B)), L(A) == L(B), {d[0] for d in fa + fb} == ids, len({d[1] for d in tutte(A)})]); A.context.close(); B.context.close()
    # 6. layout nuovo: il giorno dice che c'è da preparare anche quando il quiz c'è ma è corto; completato, la riga se ne va
    c = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', reduced_motion='reduce'); c.add_init_script(OROLOGIO); c.add_init_script(MOCK_CERVELLO); c.add_init_script("localStorage.setItem('imc-rami', '1')"); c.route('https://**/*', lambda r: r.abort())
    g = c.new_page(); g.set_default_timeout(20000); g.on('pageerror', lambda e: ok(False, 'errore di pagina', str(e))); g.goto(BASE + 'index.html'); g.wait_for_function("() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')")
    for quante, vuole in ((7, True), (60, False)):
        r = g.evaluate(CREA, [2, quante, None]); g.evaluate("""async pid => { for (const p of Studio.pkPiani()) if (p.id !== pid) await Stato.salva({ ...Stato.rec.get('pk-' + p.id), deleted: true });
          await caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined'); for (const x of await CodaQuiz.lista(CodaQuiz.accountAttuale())) if (x.specifica.pianoId === pid) await CodaQuizQualita.innestaUnita({ ...x, specifica: { ...x.specifica, carte: true } }); vai('studio'); disegnaDaDati(); }""", r['id'])
        if vuole: ok(attesa(lambda: g.wait_for_function("() => /Prepara\\n2 argomenti/.test(document.querySelector('main').innerText)", timeout=15000)), 'layout nuovo: 7 domande su %d, il giorno offre di preparare' % r['serve'][r['uid'][0]], g.inner_text('main')[:500])
        else: ok(not g.evaluate('id => caricaChunk("giornata.js", () => typeof PreparaGiornata !== "undefined").then(() => PreparaGiornata.corti(id)).then(s => s.size)', r['id']) and attesa(lambda: g.wait_for_function("() => !/Prepara\\n/.test(document.querySelector('main').innerText)", timeout=8000)), 'layout nuovo: domande a posto, la riga non c’è', g.inner_text('main')[:500])
    c.close()
    b.close()
  srv.shutdown(); print('TUTTO OK' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(bool(err))
