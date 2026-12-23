"""23/12/2026 (revisione 3.3, voci 19 × 36): i minuti di studio della lezione ad alta voce. Il registro d'uso (07-uso.ts) alimenta il «Tempo di studio»
e la taratura del piano: qui 6 minuti (il doppio dei 3 d'inattività) passano con l'orologio
simulato, senza toccare lo schermo. Misurato a mano anche su 20.
- A mentre legge: contano lezione e ascolto.
- B in pausa, a lettura finita, ad audio dell'app spento: l'ascolto non conta, la lezione conta al più i 3 minuti dall'ultimo tocco. Prima 20 minuti di
  pausa valevano 20 minuti di studio e di ascolto.
- E a schermo bloccato la voce che continua conta, anche se il browser sveglia la pagina una volta al minuto; la pausa no; il dispositivo addormentato
  8 ore con la lettura aperta vale al più un minuto e poco.
- D chi legge senza voce ha la stessa regola dei 3 minuti.
- C dopo più di 3 minuti di silenzio (pausa lunga, domande) la lettura che riparte conta di nuovo. Prima l'ascolto usciva dal registro.
Simulati: window.claude (lezione e voce), orologio. Chromium 360×780 su dist-artefatto."""
import os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_lettore.py')
exec(open(_p).read().split('with sync_playwright() as pw:')[0].replace('__file__', '_p'))   # finti e libro del lettore

USO = "() => { dispatchEvent(new Event('pagehide')); const o = { lz: 0, voc: 0 }; Stato.tutti('uso').forEach(r => r.l.forEach(x => { if (x[0] in o) o[x[0]] += x[3]; })); return [o.lz, o.voc]; }"
IPAD = "(() => { const s = CSS.supports.bind(CSS); CSS.supports = (...a) => a[0] === '-webkit-touch-callout' || s(...a); })()"   # come sull'iPad: senza il disegno ogni 120 ms, che con l'orologio simulato costa un minuto
SCHERMO = "no => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => no }); Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => no ? 'hidden' : 'visible' }); document.dispatchEvent(new Event('visibilitychange')); }"
def lezione(b, voce=True):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    for x in (IPAD, SAMPLE, TTS, MASCOTTE_SPENTA): ctx.add_init_script(x)
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e))); pg.clock.install(time='2026-12-23T09:00:00+01:00')
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { localStorage.setItem('imc-ascolta', '%d'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); })" % voce)
    pg.wait_for_selector('.lz-dom .lz-q', timeout=20000)
    if not voce: aspetta(pg, "() => typeof Uso !== 'undefined'"); return ctx, pg
    aspetta(pg, "() => __s.sb > 0"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __tts.active() && typeof Uso !== 'undefined'"); return ctx, pg
MIN = 60 * 1000
pausa = lambda pg: pg.locator('.lz-voce [data-az="pausa"]').click()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx, pg = lezione(b); pg.clock.run_for(6 * MIN); lz, voc = pg.evaluate(USO)
    ok(lz >= 350 and voc >= 350, 'A legge per 6 minuti senza un tocco: contano lezione e ascolto (%d s, %d s)' % (lz, voc)); ctx.close()
    ctx, pg = lezione(b, voce=False); pg.clock.run_for(6 * MIN); lz, voc = pg.evaluate(USO)
    ok(170 <= lz <= 185 and voc == 0, 'D chi legge senza voce: gli stessi 3 minuti dall\'ultimo tocco (%d s, %d s)' % (lz, voc)); ctx.close()
    for nome, f in (('in pausa', pausa), ('a lettura finita', lambda pg: pg.evaluate("() => { while (__passo()); }")), ('ad audio spento', lambda pg: pg.evaluate("() => { __s.suono = false; return __tts.stop(); }"))):
        ctx, pg = lezione(b); f(pg); pg.clock.run_for(6 * MIN); lz, voc = pg.evaluate(USO)
        ok(lz <= 185 and voc <= 5, 'B 6 minuti %s: niente ascolto, lezione al più 3 minuti (%d s, %d s)' % (nome, lz, voc))
        if nome == 'ad audio spento': ctx.close(); continue
        n = pg.evaluate("() => __s.letture.length"); prima = voc
        if nome == 'in pausa': pausa(pg)
        else: pg.locator('.lz-nav .btn', has_text='Avanti').click(); pg.clock.run_for(3000); pg.wait_for_function("n => __s.letture.length > n && __tts.active()", arg=n, timeout=8000)
        pg.clock.run_for(2 * MIN); voc = pg.evaluate(USO)[1] - prima
        ok(voc >= 110, 'C 6 minuti %s, poi legge per 2: l\'ascolto conta di nuovo (%d s)' % (nome, voc)); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2]); ctx.close()
    for nome, f, attesi in (('la voce continua', lambda pg: None, (350, 370)), ('in pausa', pausa, (0, 5))):
        ctx, pg = lezione(b); f(pg); pg.evaluate(SCHERMO, True); a = pg.evaluate(USO)
        for _ in range(6): pg.clock.fast_forward(60 * 1000)   # ogni timer scatta una volta sola, come in secondo piano
        x = pg.evaluate(USO); lz, voc = x[0] - a[0], x[1] - a[1]; ok(all(attesi[0] <= y <= attesi[1] for y in (lz, voc)), 'E schermo bloccato 6 minuti, %s (%d s, %d s)' % (nome, lz, voc))
        if nome != 'in pausa': pg.clock.fast_forward(8 * 60 * MIN); y = pg.evaluate(USO); ok(y[1] - x[1] <= 75, 'E dispositivo addormentato 8 ore: %d s in più' % (y[1] - x[1])); pg.evaluate(SCHERMO, False); pg.clock.run_for(2 * MIN); z = pg.evaluate(USO); ok(z[1] - y[1] >= 110, 'E al risveglio l\'ascolto conta ancora (%d s)' % (z[1] - y[1]))
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
