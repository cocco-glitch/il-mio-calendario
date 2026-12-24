"""Registrazione in aula e voce che legge (24/12/2026, revisione 3.3): la voce non deve finire nella registrazione né sentirsi in aula.
- A la lezione sta leggendo e parte «Registra ora»: al via del registratore la voce tace già, la lezione resta in pausa; «Riprendi» la fa ripartire da lì.
- B mentre si registra lezione, quiz e flashcard aperti non leggono da soli; lo dice un avviso, una volta sola. Finita la registrazione la carta dopo si sente.
- C concetto finito, poi si registra e si va a quello dopo: resta zitta.
- D «Riprendi» premuto mentre si registra: legge, e continua anche al concetto dopo (l'ha chiesto lo studente).
- E «Trascrizione pronta» aperta sopra la lezione che legge: ascoltando l'audio la voce tace e resta in pausa.
- F la voce non c'era (lezione ferma con «Riprendi») e quella di Claude torna: da sola riparte, ma non mentre si registra.
- G a registrazione aperta (anche in pausa) l'app non fa ripartire la voce da sé: «Avanti», «Annulla» della domanda a Wind, livello, errore, velocità, foglio «Voce»,
  audio dell'app; lezione aperta dopo, che leggeva, in pausa per una domanda o senza voce. La chiede solo lo studente («Riprendi», «Riprendi dal paragrafo»).
  Poi a caso, sei semi (SEME e GIRI per altri). Finita la registrazione, «Avanti» non riaccende la voce messa in pausa da lei: aspetta «Riprendi».
- H la pila delle pillole (registrazione, quiz pronto, trascrizione caduta) non copre i suoi tasti né, scorrendo, i comandi della lezione, a 360, 820 e 1180 px.
Microfono finto di Chromium; voce, trascrizione e AI simulate; dist-artefatto."""
import os, re
_p3 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_interruzioni.py')
exec(open(_p3, encoding='utf-8').read().split('\nwith sync_playwright() as pw:')[0].replace('__file__', '_p3'))
parte0 = parte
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

PRONTO = "() => impila(h('div.audio-pillola.pronta', { role: 'status' }, h('button.audio-fine', { type: 'button' }, '✓ 30/30 pronte — Apri')))"
CADUTA = "() => impila(h('div.audio-pillola.lavora.lez-parte.errore', { role: 'status' }, h('span.audio-giro'), h('span.audio-stato', null, '⚠️ La rete non risponde · l’audio resta salvato'), h('button', { type: 'button' }, '↻ Riprova'), h('button', { type: 'button' }, 'Scarica'), h('button', { type: 'button', 'aria-label': 'Chiudi' }, '✕')))"
# un tasto è raggiungibile se sta nello schermo visibile e i suoi quattro angoli (3 px dentro) e il centro sono suoi
COPERTI = """(sotto = 0) => [...document.querySelectorAll('.audio-pillola button, button.audio-pillola')].filter(b => b.checkVisibility()).flatMap(b => { const r = b.getBoundingClientRect(), H = innerHeight - sotto, m = Math.min(r.width, r.height) / 3;
  return [[r.left + m, r.top + m], [r.right - m, r.top + m], [r.left + m, r.bottom - m], [r.right - m, r.bottom - m], [r.x + r.width / 2, r.y + r.height / 2]].every(([x, y]) => x >= 0 && x <= innerWidth && y >= 0 && y <= H && b.contains(document.elementFromPoint(x, y))) && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= H ? [] : [b.textContent + b.ariaLabel]; })"""
# a fondo pagina l'ultimo comando sta sopra la pila, non sotto né dietro
ULTIMO = """s => { const l = [...document.querySelectorAll(s)].filter(x => x.checkVisibility()), u = l.at(-1); for (let q = u; q; q = q.parentElement) if (/auto|scroll/.test(getComputedStyle(q).overflowY)) q.scrollTop = 1e6; return [Math.round(u.getBoundingClientRect().bottom), Math.round(document.querySelector('#pillole').getBoundingClientRect().top)]; }"""
# si raggiunge scorrendo? come farebbe il dito: si prova con il comando a varie altezze
SOTTO = """async () => { const out = []; for (const b of document.querySelectorAll('.lz button')) { if (!b.checkVisibility() || b.disabled) continue; let si = false;
  for (const y of ['center', 'start', 'end']) for (const su of [0, 60, 120, 180]) { if (si) break; b.scrollIntoView({ block: y }); let q = b; while ((q = q.parentElement)) if (q.scrollHeight > q.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(q).overflowY)) { q.scrollTop -= su; break; }
    await new Promise(r => requestAnimationFrame(r)); const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); si = b.contains(e); } if (!si) out.push(b.textContent.slice(0, 20) || b.ariaLabel); } return out; }"""
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    ctx, pg = lezione(b, extra=(SPIAREC,)); secondo(pg); registra(pg)
    ok(pg.evaluate("() => __rec[0].parlava") is False, 'A al via del registratore la voce tace già'); dopo(pg, DICE, 'A la lezione resta in pausa', 'Riprendi'); riprendi(pg); dopo(pg, ULT, 'A «Riprendi»: stesso paragrafo', ['p1', '']); fine(ctx, pg, 'A')

    ctx, pg = lezione(b, extra=(SPIAREC,)); secondo(pg); registra(pg)
    for vw, vh in ((360, 640), (820, 1180), (1180, 820)):
        pg.set_viewport_size({'width': vw, 'height': vh}); pg.evaluate("() => document.querySelectorAll('#pillole > :not(.registra), #avvisi .avviso').forEach(x => x.remove())")
        for quante in (1, 3):
            if quante == 3: pg.evaluate(PRONTO); pg.evaluate(CADUTA)
            calma(pg); c, d = pg.evaluate(COPERTI), pg.evaluate(SOTTO); ok(not c and not d, 'H lezione a %d px con %d pillole: si toccano tutti i tasti delle pillole %s e tutti i comandi della lezione %s' % (vw, quante, c, d))
            u = pg.evaluate(ULTIMO, '.lz-nav .btn'); ok(u[0] <= u[1], 'H %d px, %d pillole: a fondo pagina «Avanti» sta sopra la pila %s' % (vw, quante, u))
    ok(pg.evaluate("() => { const c = document.querySelector('.visore-corpo:has(.lz)'); return c.scrollHeight - c.clientHeight; }") <= 1, 'H 1180 px: il corpo della lezione, bloccato, non si sposta')
    fine(ctx, pg, 'H')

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
    parte = parte0; APPESA = "(() => { const u = window.claude.use; window.claude.use = async c => { const f = await u(c); return c === 'sample' && f ? (...a) => window.__appesa ? new Promise(() => {}) : f(...a) : f; }; })()"
    def in_pausa(pg): pg.locator('.audio-pillola [aria-label=Pausa]').click(); pg.wait_for_function("() => __rec.at(-1).state === 'paused'")
    def domanda(pg): pg.evaluate("() => { window.__appesa = true; }"); pg.locator('.lz-chiedi input').fill('Quanti ioni?'); pg.locator('.lz-chiedi button').click(); pg.locator('.lz-azioni .btn', has_text='Annulla').wait_for()
    def annulla(pg): pg.locator('.lz-azioni .btn', has_text='Annulla').click(); pg.wait_for_function("() => !document.querySelector('.lz-azioni')")
    def avanti(pg): pg.evaluate(AVANTI); pg.wait_for_function("() => Lezione.tutte()[0].pos === 1")
    def dopo_reg(pg, gesti):
        registra(pg)
        for g in gesti: g(pg)
    aperta = lambda pg: (via_tutto(pg), registra(pg), riapri(pg), calma(pg))
    def voce_foglio(pg): foglio_voce(pg).select_option('airy'); chiudi_foglio(pg)
    casi = (('aperta dopo, «Avanti»', aperta, (avanti,)), ('aperta dopo, registrazione in pausa, «Avanti»', aperta, (in_pausa, avanti)), ('aperta dopo, domanda e «Annulla»', aperta, (domanda, annulla)), ('aperta dopo, domanda e «Avanti»', aperta, (domanda, avanti)),
        ('leggeva, «Avanti»', registra, (avanti,)), ('leggeva, domanda e «Annulla»', registra, (domanda, annulla)), ('in pausa per una domanda, «Annulla»', lambda pg: (domanda(pg), registra(pg)), (annulla,)), ('in pausa per una domanda, «Avanti»', lambda pg: (domanda(pg), registra(pg)), (avanti,)),
        ('aperta dopo, voce cambiata', aperta, (voce_foglio,)), ('leggeva, voce cambiata', registra, (voce_foglio,)))
    for nome, prima_, gesti in casi:
        ctx, pg = lezione(b, extra=(SPIAREC, APPESA)); prima_(pg); n = pg.evaluate(N); [g(pg) for g in gesti]; zitta(pg, 'G %s: zitta' % nome, n); dopo(pg, DICE, 'G %s: «Riprendi»' % nome, 'Riprendi')
        riprendi(pg); dopo(pg, "n => __s.letture.length > n - 1 && __tts.active() && !__pau", 'G %s: premuto, legge' % nome, n); fine(ctx, pg, 'G')
    ctx, pg = lezione(b, extra=(SPIAREC, APPESA)); aperta(pg); pg.locator('.lz-chiedi input').fill('Quanti ioni?'); pg.locator('.lz-chiedi button').click(); b_ = pg.locator('.lz-azioni .btn', has_text='Riprendi dal paragrafo'); b_.wait_for(); ok(not pg.evaluate("() => LezioneVoce.parla"), 'G domanda a Wind: la voce resta zitta'); b_.click(); dopo(pg, "() => __tts.active() && !__pau", 'G «Riprendi dal paragrafo» lo chiede lo studente: legge'); fine(ctx, pg, 'G')
    ctx, pg = lezione(b, extra=(SPIAREC,)); aperta(pg); n = pg.evaluate(N); ferma_reg(pg); avanti(pg); zitta(pg, 'G registrazione finita, «Avanti»: aspetta «Riprendi»', n); riprendi(pg); dopo(pg, "() => __tts.active() && !__pau", 'G e «Riprendi» legge'); fine(ctx, pg, 'G')
    for nome, gesto in (('«Annulla»', annulla), ('«Avanti»', avanti)):   # voluto (24/12): la pausa era della domanda e non si registra più
        ctx, pg = lezione(b, extra=(SPIAREC, APPESA)); domanda(pg); registra(pg); n = pg.evaluate(N); ferma_reg(pg); zitta(pg, 'G domanda aperta, registrazione finita: ancora zitta', n); gesto(pg)
        dopo(pg, "() => __tts.active() && !__pau", 'G poi %s: la voce riparte' % nome); fine(ctx, pg, 'G')
    parte = lambda pg: dopo(pg, DICE, 'G senza voce: «Riprendi»', 'Riprendi'); ctx, pg = lezione(b, extra=(SPIAREC, TARDI)); registra(pg); pg.evaluate("() => { __accendi(); __torna(); }"); n = pg.evaluate(N); avanti(pg); zitta(pg, 'G senza voce, poi torna, «Avanti»: zitta', n); fine(ctx, pg, 'G'); parte = parte0
    for seme in range(int(os.environ.get('SEME', 1)), int(os.environ.get('SEME', 1)) + int(os.environ.get('GIRI', 6))):
        rnd = random.Random(seme); ctx, pg = lezione(b, extra=(SPIAREC, APPESA)); (registra if seme % 2 else aperta)(pg); storia = []; n = pg.evaluate(N); male = ''
        if seme % 3 == 0: in_pausa(pg)
        for _ in range(25):
            a = rnd.choice(['conc+', 'conc+', 'conc-', 'livello', 'sbaglia', 'ritmo', 'voce', 'suono', 'scrivi', 'domanda', 'annulla'])
            if a == 'domanda': pg.evaluate("() => { window.__appesa = true; const i = document.querySelector('.lz-chiedi input'); i.value = 'Quanti?'; i.dispatchEvent(new InputEvent('input', { bubbles: true })); i.form.requestSubmit(); }"); r = True
            elif a == 'annulla': r = pg.evaluate("() => { const x = [...document.querySelectorAll('.lz-azioni .btn')].find(e => e.textContent === 'Annulla'); x?.click(); return !!x; }")
            else:
                if a in ('livello', 'sbaglia'): pg.evaluate("() => { window.__appesa = false; }")
                r = fa(pg, a, rnd)
            storia.append(a if r else '(' + a + ')'); calma(pg)
            if pg.evaluate("n => __s.letture.length !== n || __tts.active() && !__pau", n): male = 'parla dopo ' + ', '.join(storia[-6:]); break
        ok(not male, 'G seme %d: 25 tocchi a registrazione aperta, sempre zitta %s' % (seme, male)); fine(ctx, pg, 'G seme %d' % seme)
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
