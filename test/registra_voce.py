"""Registrazione in aula e voce che legge (24/12/2026, revisione 3.3): la voce non deve finire nella registrazione né sentirsi in aula.
- A la lezione sta leggendo e parte «Registra ora»: al via del registratore la voce tace già, la lezione resta in pausa; «Riprendi» la fa ripartire da lì.
- B mentre si registra lezione, quiz e flashcard aperti non leggono da soli; lo dice un avviso, una volta sola. Finita la registrazione la carta dopo si sente.
- C concetto finito, poi si registra e si va a quello dopo: resta zitta.
- D «Riprendi» premuto mentre si registra: legge, e continua anche al concetto dopo (l'ha chiesto lo studente).
- E «Trascrizione pronta» aperta sopra la lezione che legge: ascoltando l'audio la voce tace e resta in pausa.
- F la voce non c'era (lezione ferma con «Riprendi») e quella di Claude torna: da sola riparte, ma non mentre si registra.
Microfono finto di Chromium; voce, trascrizione e AI simulate; dist-artefatto."""
import os, re
_p3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_interruzioni.py')
exec(open(_p3, encoding='utf-8').read().split('\nwith sync_playwright() as pw:')[0].replace('__file__', '_p3'))
SPIAREC = "(() => { const M = window.MediaRecorder; window.__rec = []; window.MediaRecorder = class extends M { constructor(...a) { super(...a); __rec.push(this); } start(...a) { this.parlava = __tts.active() && !__pau; super.start(...a); } }; })()"
FINTI = """async () => { await caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined'); Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] });
  IA.trascrivi = async () => ({ segments: [{ start: 0, end: 1, text: 'Oggi parliamo della membrana cellulare.', avg_logprob: -0.1 }] });
  window.__avv = []; const visti = new WeakSet(); new MutationObserver(() => document.querySelectorAll('#avvisi > *').forEach(n => { if (!visti.has(n) && /Sto registrando/.test(n.textContent || '')) { visti.add(n); __avv.push(n.textContent); } })).observe(document.body, { childList: true, subtree: true });
  void lezioneAudioUI({ titolo: 'Cellula', step: '', testo: '' }, () => {}); }"""
def registra(pg): pg.evaluate(FINTI); pg.get_by_text('Registra ora').click(); pg.wait_for_function("() => __rec.at(-1)?.state === 'recording'"); calma(pg)
LEGGIBILI = "() => { const p = document.querySelector('.audio-pillola').getBoundingClientRect(), a = [...document.querySelectorAll('#avvisi .avviso')].map(x => x.getBoundingClientRect()); return a.length > 0 && a.every(r => (r.bottom <= p.top || r.top >= p.bottom) && r.top >= 0 && r.bottom <= innerHeight); }"
def ferma_reg(pg): pg.locator('.audio-pillola .audio-fine').first.click(); pg.wait_for_function("() => __rec.at(-1).state === 'inactive'")
def via_tutto(pg):   # dal tasto «Chiudi», finché non resta nessun visore (il quiz chiuso torna all'elenco): così la pillola passa a quello sotto
    for _ in range(5):
        pg.evaluate("() => [...document.querySelectorAll('dialog.visore')].at(-1)?.querySelector('.visore-testa .btn-testo').click()"); calma(pg)
    pg.wait_for_function("() => !document.querySelector('dialog.visore') && !(__tts.active() && !__pau)")
def riapri(pg): pg.evaluate("() => { const l = Lezione.tutte()[0]; void Lezione.apri(l.fileId, l.pagine); }"); pg.wait_for_selector('.lz-voce')
def zitta(pg, m, n):   # calma: la voce ha avuto il tempo di partire? si aspetta che il chunk della voce sia pronto e che la pagina sia ferma
    pg.evaluate("() => VoceStudio.claude()"); [calma(pg) for _ in range(6)]; v = pg.evaluate("() => [__s.letture.length, __tts.active() && !__pau]"); ok(v == [n, False], m + ' (%s, attese %d letture)' % (v, n))
N = "() => __s.letture.length"
QUIZ = "async () => { await Stato.salva({ id: 'qc-in', type: 'qcreato', updatedAt: 0, titolo: 'Quiz', materia: 'Fisiologia', argomento: 'x', cosa: 'mcq', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: [{ id: 'in-q1', sk: 'qc-in', t: 'mcq', lv: 'Sbarramento', q: 'Quale ione esce?', o: ['Il potassio', 'Il sodio', 'Il calcio', 'Il cloro'], e: 'Esce il potassio.', cit: [{ t: 'x', f: 'fisio.pdf, p. 11' }] }] }, true); await caricaStrumentiQuiz(); CreaQuiz.apri(Stato.prendi('qc-in')); }"
AVANTI = "() => { const b = [...document.querySelectorAll('.lz-nav .btn')].find(x => /Avanti/.test(x.textContent)); b.click(); }"

with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx, pg = lezione(b, extra=(SPIAREC,)); secondo(pg); registra(pg)
    ok(pg.evaluate("() => __rec[0].parlava") is False, 'A al via del registratore la voce tace già'); dopo(pg, DICE, 'A la lezione resta in pausa', 'Riprendi'); riprendi(pg); dopo(pg, ULT, 'A «Riprendi»: stesso paragrafo', ['p1', '']); fine(ctx, pg, 'A')

    ctx, pg = lezione(b, extra=(SPIAREC,)); via_tutto(pg); registra(pg); n = pg.evaluate(N); riapri(pg); zitta(pg, 'B lezione aperta mentre si registra: zitta', n)
    dopo(pg, DICE, 'B la lezione offre «Riprendi»', 'Riprendi'); ok(pg.evaluate("() => document.querySelector('.lz-voce-n').textContent") == 'Voce in pausa', 'B e la barra lo dice')
    dopo(pg, LEGGIBILI, 'B a 360 px la pillola non copre gli avvisi')
    if os.environ.get('IMC_FOTO'): pg.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'registra_lezione.png'))
    via_tutto(pg); pg.evaluate(QUIZ); pg.wait_for_selector('.qz-opz-b'); zitta(pg, 'B quiz: zitto', n); via_tutto(pg)
    pg.evaluate(CARTE); pg.wait_for_selector('.carta'); zitta(pg, 'B flashcard: zitte', n); ok(pg.evaluate("() => __avv.length") == 1, 'B un avviso solo in tutta la registrazione (%s)' % pg.evaluate("() => __avv"))
    ferma_reg(pg); pg.locator('.carte-mostra').click(); dopo(pg, "n => __s.letture.length === n + 1 && __s.letture.at(-1).r[0].text.includes('3 sodio')", 'B finita la registrazione il retro si sente', n); fine(ctx, pg, 'B')

    ctx, pg = lezione(b, extra=(SPIAREC,)); secondo(pg); pg.evaluate("() => __passo()"); dopo(pg, DICE, 'C concetto letto', 'Riascolta'); registra(pg); n = pg.evaluate(N); pg.evaluate(AVANTI); pg.wait_for_function("() => /2 di 2|pompa/i.test(document.querySelector('.lz').textContent)")
    zitta(pg, 'C concetto dopo, mentre si registra: zitta', n); dopo(pg, DICE, 'C e offre «Riprendi»', 'Riprendi')
    riprendi(pg); dopo(pg, "n => __s.letture.length === n + 1 && __tts.active()", 'C «Riprendi»: legge', n); fine(ctx, pg, 'C')
    ctx, pg = lezione(b, extra=(SPIAREC,)); registra(pg); riprendi(pg); dopo(pg, "() => __tts.active() && !__pau", 'D «Riprendi» mentre si registra: legge'); n = pg.evaluate(N); pg.evaluate(AVANTI)
    dopo(pg, "n => __s.letture.length === n + 1 && __s.letture.at(-1).r[0].text.startsWith('Concetto 2')", 'D e continua da sola al concetto dopo', n); fine(ctx, pg, 'D')

    ctx, pg = lezione(b, extra=(SPIAREC,)); via_tutto(pg); registra(pg); pg.wait_for_function("t => performance.now() > t + 1200", arg=pg.evaluate('performance.now()')); ferma_reg(pg); pg.get_by_role('button', name=re.compile('Trascrizione pronta')).wait_for(); riapri(pg); parte(pg); secondo(pg)
    pg.get_by_role('button', name=re.compile('Trascrizione pronta')).click(); pg.wait_for_selector('audio', state='attached'); ok(pg.evaluate("() => LezioneVoce.parla"), 'E la trascrizione si apre sopra la lezione che legge'); pg.evaluate("() => document.querySelector('audio').play()")
    dopo(pg, "() => !LezioneVoce.parla && !(__tts.active() && !__pau)", 'E ascoltando la registrazione la voce tace'); chiudi_foglio(pg); dopo(pg, DICE, 'E chiuso il foglio c’è «Riprendi»', 'Riprendi'); fine(ctx, pg, 'E')
    TARDI = "(() => { const v = window.setTimeout, u = window.claude.use; let via; const p = new Promise(r => { via = r; }); window.__torna = () => via(window.__tts); window.claude.use = c => c === 'tts' ? p : u(c); window.setTimeout = (f, ms, ...x) => v(f, ms === 15000 ? 50 : ms, ...x); Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: undefined }); })()"
    parte = lambda pg: dopo(pg, DICE, 'F senza voce la lezione si ferma su «Riprendi»', 'Riprendi')
    for reg in (False, True):
        ctx, pg = lezione(b, extra=(SPIAREC, TARDI))
        if reg: registra(pg)
        n = pg.evaluate(N); pg.evaluate("() => { __accendi(); __torna(); }")
        if not reg: dopo(pg, "n => __s.letture.length === n + 1 && __tts.active()", 'F senza registrare: tornata la voce, riparte da sé', n)
        else:
            zitta(pg, 'F mentre si registra: tornata la voce, resta zitta', n); dopo(pg, DICE, 'F e offre ancora «Riprendi»', 'Riprendi')
            ferma_reg(pg); riprendi(pg); dopo(pg, "n => __s.letture.length === n + 1 && __tts.active()", 'F finita la registrazione «Riprendi» legge', n)
        fine(ctx, pg, 'F')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
