"""24/12/2026: schermo bloccato, telefonata o altra app durante la lettura con la voce del dispositivo.
WebKit in quei casi svuota la coda e NON manda nessun evento alla frase in corso (SpeechSynthesis::suspend → stopPlatformSpeech, «we cannot fire error events here»).
Prima la lezione restava muta e segnava ancora «Pausa», e il tempo di studio continuava a contare.
- P1 la frase sparisce senza eventi (a schermo acceso, o a schermo spento e poi si torna): «Riprendi» sullo stesso paragrafo, niente riparte da sé, il tempo si ferma;
- P2 «Riprendi»: rilegge quel paragrafo dall'inizio e arriva in fondo;
- P4 chi sorveglia la voce si spegne sempre: a fine lettura, dopo una sospensione (la frase persa non finisce mai), con «Chiudi»;
- P3 nessun falso allarme: lettura normale, frase lunga, voce che tarda a partire, pausa dello studente.
La voce finta fa come il sorgente. Su un iPhone vero non è provata. Uso: python3 test/voce_sospesa.py"""
import json, os, re
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'lezione_ascolta.py'), encoding='utf8').read()
from comune import attesa
exec(compile(_s[_s.index('import json, os'):_s.index('with sync_playwright() as pw:')], 'lezione_ascolta.py', 'exec'))
VOCE_WK = """(() => { const O = Object.assign({ ms: 14, tarda: 0 }, window.__opz || {}), udito = window.__udito = []; let q = [], tm = 0, spento = false;
  Object.defineProperty(document, 'hidden', { get: () => spento, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => spento ? 'hidden' : 'visible', configurable: true });
  const parla = () => { const u = q[0]; if (!u) return; tm = setTimeout(() => { const r = { t: u.text, intero: false }; udito.push(r); u.onstart && u.onstart({}); tm = setTimeout(() => { r.intero = true; q.shift(); u.onend && u.onend({}); parla(); }, u.text.length * O.ms / u.rate); }, O.tarda); };
  window.__sospendi = () => { clearTimeout(tm); q = []; };   // nessun evento
  window.__schermo = si => { spento = !si; document.dispatchEvent(new Event('visibilitychange', { bubbles: true })); };
  const s = { get speaking() { return !!q.length; }, get pending() { return q.length > 1; }, paused: false, pause() {}, resume() {}, speak(u) { q.push(u); if (q.length === 1) parla(); }, cancel() { const c = q; clearTimeout(tm); q = []; for (const x of c) x.onerror && x.onerror({ error: 'canceled' }); },
    getVoices: () => [{ lang: 'it-IT', localService: true, name: 'it', voiceURI: 'it' }, { lang: 'en-US', localService: true, name: 'en', voiceURI: 'en' }] };
  Object.defineProperty(window, 'speechSynthesis', { value: s, configurable: true }); window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; this.lang = ''; this.rate = 1; } }; })()"""
PP = ['Il primo paragrafo dice che cosa fa la cellula quando è ferma.', 'Il secondo racconta come arriva il segnale e che cosa cambia ai due lati della parete.', 'Il terzo chiude con quello che conviene ricordare.']
RISP = """(() => { const u = window.claude.use; window.claude.use = async c => c !== 'sample' ? null : async (t, o) => { const f = await u(c), r = await f(t, o), p = t.map(x => typeof x.content === 'string' ? x.content : '').join(''); return p.includes('domande di verifica') ? r : { ...r, text: '%s' }; }; })()""" % '\\n\\n'.join(p + ' [p. 3].' for p in PP)
TIMER = "(() => { const v = window.__vivi = new Map(), I = window.setInterval, C = window.clearInterval; window.setInterval = (f, ms, ...a) => { const n = I(f, ms, ...a); v.set(n, ms); return n; }; window.clearInterval = n => { v.delete(n); C(n); }; })()"
VEGLIE = "() => [...__vivi.values()].filter(ms => ms === 300).length"   # la sorveglianza della voce
STATO = "() => [document.querySelector('.lz-voce-n').textContent, document.querySelector('.lz-voce [data-az=pausa]').textContent, LezioneVoce.parla]"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def lezione(lento=False, **opz):
        ctx = b.new_context(viewport={'width': 414, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', has_touch=True)
        for x in (SAMPLE, RISP, 'window.__opz = ' + json.dumps(opz), VOCE_WK, TIMER, MASCOTTE_SPENTA): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.presi = []; lento and pg.route('**/voci-locali.js*', lambda r: pg.presi.append(r)); pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO]); pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
        pg.evaluate("() => { Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana'] }); }"); pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=10000); pg.locator('.visore [data-az="ascolta"]').click()
        return ctx, pg
    passa = lambda pg, ms: pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("ms => performance.now() + ms", ms), timeout=ms + 20000)
    secondo = lambda pg: aspetta(pg, "() => __udito.at(-1)?.t.startsWith('Il secondo')", 15000)
    FINITO = "() => document.querySelector('.lz-voce-n').textContent === 'Finito'"
    for nome, prima, dopo in (('a schermo acceso (telefonata, notifica)', "() => __sospendi()", None), ('schermo bloccato e ritorno', "() => { __schermo(false); __sospendi(); }", "() => __schermo(true)")):
        ctx, pg = lezione(); secondo(pg); pg.evaluate(prima); passa(pg, 600); dopo and pg.evaluate(dopo)
        si = attesa(aspetta, pg, "() => document.querySelector('.lz-voce [data-az=pausa]').textContent === 'Riprendi'", 5000)
        passa(pg, 1500); x = pg.evaluate(STATO); n = pg.evaluate("() => __udito.length")
        ok(si and x == ['Paragrafo 2 di 3', 'Riprendi', False] and n == 3 and not pg.perr, 'P1 %s: %s, frasi dette %d %s' % (nome, x, n, pg.perr[:1]))
        if si:
            pg.locator('.lz-voce [data-az=pausa]').click(); aspetta(pg, FINITO, 15000); u = pg.evaluate("() => __udito.slice(3).filter(x => x.intero).map(x => x.t.slice(0, 10))"); ok(u == [PP[1][:10], PP[2][:10]], 'P2 %s: Riprendi → %s' % (nome, u))
            v = pg.evaluate(VEGLIE); ok(v == 0, 'P4 %s: finita la lettura nessuna sorveglianza resta accesa (%d)' % (nome, v))
        ctx.close()
    for nome, opz in (('lettura normale', {}), ('frasi da 4 secondi', {'ms': 45}), ('la voce tarda 1,2 s a ogni frase', {'tarda': 1200}), ('rete lenta: il pezzo della voce arriva dopo 3 s', {'lento': True})):
        ctx, pg = lezione(**opz); pg.evaluate("() => { window.__visti = new Set(); new MutationObserver(() => __visti.add(document.querySelector('.lz-voce [data-az=pausa]')?.textContent)).observe(document.body, { childList: true, subtree: true, characterData: true }); }")
        if opz.get('lento'): passa(pg, 3000); [r.continue_() for r in pg.presi]; assert pg.presi
        aspetta(pg, FINITO, 40000); u = pg.evaluate("() => [__udito.length, __udito.every(x => x.intero), [...__visti].includes('Riprendi')]"); ok(u == [4, True, False] and not pg.perr, 'P3 %s: nessun falso allarme %s' % (nome, u)); ctx.close()
    ctx, pg = lezione(); secondo(pg); pg.locator('.lz-voce [data-az=pausa]').click(); passa(pg, 2500); x = pg.evaluate(STATO); pg.locator('.lz-voce [data-az=pausa]').click(); aspetta(pg, FINITO, 15000); ok(x[:2] == ['Paragrafo 2 di 3', 'Riprendi'], 'P3 pausa dello studente: %s, poi arriva in fondo' % x); ctx.close()
    ctx, pg = lezione(); secondo(pg); n = pg.evaluate(VEGLIE); pg.locator('.visore[open] .visore-testa .btn-testo').first.click(); passa(pg, 700); x = pg.evaluate(VEGLIE); ok(n == 1 and x == 0, 'P4 «Chiudi» a metà paragrafo: accese %d, dopo %d' % (n, x)); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); srv.shutdown(); raise SystemExit(bool(err))
