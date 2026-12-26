"""24/12/2026 (video dell'utente, iPhone): toccata la barra per andare al paragrafo 3, la voce legge il 3 e lo schermo segna il 4, avanti di uno per 11 secondi.
Causa, letta nel sorgente di WebKit (Source/WebCore/Modules/speech/SpeechSynthesis.cpp e WebSpeechSynthesisClient.cpp): chi parla è un altro processo, e
`didFinishSpeaking()` non dice QUALE frase è finita: l'evento va a quella corrente. Se dopo cancel() si parla subito, la fine della frase annullata, che arriva
qualche decina di ms dopo, chiude quella nuova: l'app passa avanti, e della fine vera non sa più niente.
La voce finta qui sotto fa come quel sorgente; RITARDO = quanto tarda la fine dell'annullata, SORDA = dopo una fine falsa cancel() non ferma più niente (visto nel video).
- L lezione: tocco sul 3º tratto, «dopo» tre volte, «prima», pausa e ripresa, velocità: si sente ogni paragrafo una volta e intero, e lo schermo segna quello che si sente;
- D `dici` da solo (quiz, flashcard): la lettura nuova si sente tutta e la promessa si chiude quando ha finito davvero;
- N mai muta e mai due volte: voce che non manda `start`, frasi corte, nessun ritardo quando non c'era niente da annullare.
Uso: python3 test/voce_annullata.py"""
import json, os, re
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'lezione_ascolta.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import json, os'):_s.index('with sync_playwright() as pw:')], 'lezione_ascolta.py', 'exec'))
IOS = """(() => { const O = window.__ios = Object.assign({ ritardo: 60, tipo: 'end', senzaStart: false, ms: 9 }, window.__opz || {}); const udito = window.__udito = [], ipc = (f, t = 2) => setTimeout(f, t);
  const schermo = () => { const s = [...document.querySelectorAll('.lz-traccia span')]; return { n: document.querySelector('.lz-voce-n')?.textContent || '', pieni: s.map(x => +(x.firstChild.style.transform === 'scaleX(1)')).join('') }; };
  // chi parla: un altro processo, una coda sua, un solo «avvisami quando finisce»
  let av = [], mio = null, avviso = false, tm = 0;
  const parla = () => { const u = av[0]; if (!u) return; const r = { t: u.text, da: performance.now(), a: 0, intero: false, su: schermo() }; u.r = r; udito.push(r);
    ipc(() => O.senzaStart || (cur && cur.onstart && cur.onstart({})), 3); setTimeout(() => { if (!r.a) r.meta = schermo(); }, u.text.length * O.ms / u.rate * .6);
    tm = setTimeout(() => { r.a = performance.now(); r.intero = true; av.shift(); if (mio === u) mio = null; if (avviso) { avviso = false; ipc(fine); } parla(); }, u.text.length * O.ms / u.rate); };
  const via = { speak(u) { avviso = true; mio = u; av.push(u); if (av.length === 1) parla(); },
    cancel() { if (!mio) return; clearTimeout(tm); const c = av; av = []; mio = null; if (!c.length) return; if (c[0].r) c[0].r.a = performance.now(); setTimeout(() => { mio = null; if (avviso) { avviso = false; O.tipo === 'end' ? fine() : sbaglio(); } }, O.ritardo); } };
  // la pagina (SpeechSynthesis.cpp)
  let cur = null, q = []; const avvia = u => { cur = u; ipc(() => via.speak(u)); };
  const chiusa = f => { if (!cur) return; const u = cur; cur = null; f(u); if (q.length && q[0] === u) { q.shift(); if (q.length) avvia(q[0]); } };
  const fine = () => chiusa(u => u.onend && u.onend({})), sbaglio = () => chiusa(u => u.onerror && u.onerror({ error: 'canceled' }));
  class U { constructor(t) { this.text = t; this.lang = ''; this.rate = 1; } }
  const s = { get speaking() { return !!cur; }, get pending() { return q.length > 1; }, paused: false, pause() {}, resume() {}, speak(u) { q.push(u); if (q.length === 1) avvia(u); },
    cancel() { const c = q; q = []; const u = cur; cur = null; ipc(() => via.cancel()); for (const x of c) x.onerror && x.onerror({ error: 'canceled' }); void u; },
    getVoices: () => [{ lang: 'it-IT', localService: true, name: 'it' }, { lang: 'en-US', localService: true, name: 'en' }] };
  Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = U; })()"""
PP = ['Il primo paragrafo dice che cosa fa la cellula quando è ferma e aspetta un segnale.', 'Il secondo racconta come arriva il segnale e che cosa cambia ai due lati della parete.', 'Il terzo spiega perché la risposta non torna mai indietro lungo la stessa strada.', 'Il quarto confronta due casi e mostra che cosa li rende diversi fra loro.', 'Il quinto chiude con quello che conviene ricordare prima delle domande.']
TESTO = '\\n\\n'.join(p + ' [p. 3].' for p in PP)
RISP = """(() => { const u = window.claude.use; window.claude.use = async c => c !== 'sample' ? null : async (t, o) => { const f = await u(c), r = await f(t, o), p = t.map(x => typeof x.content === 'string' ? x.content : '').join(''); return p.includes('domande di verifica') ? r : { ...r, text: '%s' }; }; })()""" % TESTO
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def pagina(**opz):
        ctx = b.new_context(viewport={'width': 414, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
        for x in (SAMPLE, RISP, 'window.__opz = ' + json.dumps(opz), IOS, MASCOTTE_SPENTA): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        return ctx, pg
    k_di = lambda t: next((i + 1 for i, p in enumerate(PP) if t.startswith(p[:12])), 0)
    AZ = lambda az, n=1, ogni=30: "() => { for (let i = 0; i < %d; i++) setTimeout(() => document.querySelector('.lz-voce [data-az=%s]').click(), i * %d); }" % (n, az, ogni)
    BARRA = "() => { const s = document.querySelectorAll('.lz-traccia span')[2].getBoundingClientRect(), x = s.x + s.width / 2, y = s.y + s.height / 2, t = document.querySelector('.lz-traccia'); for (const k of ['pointerdown', 'pointerup']) t.dispatchEvent(new PointerEvent(k, { bubbles: true, clientX: x, clientY: y, pointerId: 1 })); }"
    # nome, da quale paragrafo si parte, che cosa si fa, che cosa si deve sentire dopo
    GESTI = (('tocco sul 3º tratto', 1, [BARRA], [3, 4, 5]), ('dopo ×3', 1, [AZ('avanti', 3)], [4, 5]), ('dopo ×2 lenti', 1, [AZ('avanti', 2, 200)], [3, 4, 5]), ('prima', 3, [AZ('indietro')], [2, 3, 4, 5]),
             ('pausa e ripresa subito', 2, [AZ('pausa', 2, 60)], [2, 3, 4, 5]), ('velocità', 2, [AZ('ritmo')], [2, 3, 4, 5]))
    for ritardo, tipo, quali in ((0, 'end', GESTI[:1]), (20, 'end', GESTI[:2]), (60, 'end', GESTI), (100, 'end', GESTI[:1]), (60, 'error', GESTI[:1]), (400, 'end', GESTI[:2])):
        for nome, parte, fa, atteso in quali:
            ctx, pg = pagina(ritardo=ritardo, tipo=tipo); pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
            pg.evaluate("() => { Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana'] }); }"); pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=10000); pg.locator('.visore [data-az="ascolta"]').click()
            aspetta(pg, "() => __udito.at(-1)?.t.startsWith(%s) && performance.now() - __udito.at(-1).da > 150" % json.dumps(PP[parte - 1][:12]), 15000); n = pg.evaluate("() => __udito.length")
            for f in fa: pg.evaluate(f)
            try: aspetta(pg, "() => __udito.at(-1).intero && __udito.at(-1).t.startsWith(%s) && document.querySelector('.lz-voce-n').textContent === 'Finito'" % json.dumps(PP[4][:12]), 15000); fin = True
            except Exception: fin = False
            u = pg.evaluate("n => __udito.slice(n)", n); interi = [k_di(x['t']) for x in u if x['intero']]
            sfasati = ['si sente %d, schermo %s' % (k_di(x['t']), x[q]['n']) for x in u for q in ('su', 'meta') if x['intero'] and x.get(q) and not x[q]['n'].startswith('Paragrafo %d ' % k_di(x['t']))]
            presto = [k_di(x['t']) for x in u if x['intero'] and x.get('meta') and x['meta']['pieni'][k_di(x['t']) - 1] == '1']
            ok(fin and interi == atteso and not sfasati and not presto and not pg.perr, 'L %s, fine dell annullata dopo %d ms (%s): si sentono %s, sfasati %s, segnati letti prima della fine %s %s' % (nome, ritardo, tipo, interi, sfasati[:2], presto, pg.perr[:1])); ctx.close()
    # D: `dici` da solo, come lo usano quiz e flashcard. La prima lettura si interrompe a metà
    DICI = """async ([a, b, dopo]) => { await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); __udito.length = 0; void VoceStudio.dici(a); await new Promise(r => setTimeout(r, dopo)); const t0 = performance.now(), x = await VoceStudio.dici(b), t1 = performance.now();
      await new Promise(r => setTimeout(r, 900)); const i = __udito.filter(u => u.intero); return { x, interi: i.map(u => u.t), ritardo: Math.round((i.at(-1)?.a ?? 1e9) - t1), attesa: Math.round((__udito.find(u => u.t === i.at(-b.length)?.t)?.da ?? 1e9) - t0) }; }"""
    A = ['Quale di questi ioni entra nella cellula quando la membrana si apre?', 'A: il sodio.', 'B: il potassio.']; B = ['Giusto.', 'La risposta è:', 'il sodio.', 'Entra perché fuori ce n è molto di più.']
    for ritardo, tipo in ((0, 'end'), (60, 'end'), (100, 'error'), (200, 'end')):
        ctx, pg = pagina(ritardo=ritardo, tipo=tipo); r = pg.evaluate(DICI, [A, B, 400]); ok(r['interi'][-4:] == B and abs(r['ritardo']) < 60 and r['x'] is not False and len(r['interi']) == 4 and not pg.perr, 'D quiz, fine dell annullata dopo %d ms (%s): %s' % (ritardo, tipo, r)); ctx.close()
    # N: voce che non manda mai `start`; niente da annullare = nessuna attesa in più
    ctx, pg = pagina(senzaStart=True, ms=30); r = pg.evaluate(DICI, [A, B, 900]); ok(r['interi'] == B and abs(r['ritardo']) < 60, 'N senza `start`: ogni frase una volta sola %s' % r); ctx.close()
    # frasi vere brevissime dopo un'interruzione: la fine vera arriva presto ma non è quella falsa, quindi si sentono una volta sola. 16 ms a lettera = il doppio della velocità di una voce a 2×
    for corta in ('Sì.', 'Osmosi.'):
        for ritardo in (0, 200):
            ctx, pg = pagina(ritardo=ritardo, ms=16); r = pg.evaluate(DICI, [A, [corta], 400]); u = pg.evaluate("c => __udito.filter(x => x.t === c).length", corta); ok(u == 1 and r['interi'][-1:] == [corta] and r['x'] is not False and not pg.perr, 'N «%s» dopo un interruzione, fine dell annullata a %d ms: detta %d volta %s' % (corta, ritardo, u, r['interi'])); ctx.close()
    ctx, pg = pagina(); r = pg.evaluate(DICI, [['Sì.'], ['No.'], 700]); ok(r['interi'] == ['Sì.', 'No.'] and r['attesa'] < 80, 'N niente da annullare: parte subito (%s ms)' % r['attesa']); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); srv.shutdown(); raise SystemExit(bool(err))
