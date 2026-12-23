"""23/12/2026 (revisione 3.3, voci 19 × 36): i minuti di studio della lezione ad alta voce. Il registro d'uso (07-uso.ts) alimenta il «Tempo di studio»
e la taratura del piano: qui 20 minuti passano con l'orologio simulato, senza toccare lo schermo.
- A mentre legge: contano lezione e ascolto.
- B in pausa, a lettura finita, ad audio dell'app spento: l'ascolto non conta, la lezione conta al più i 3 minuti dall'ultimo tocco. Prima 20 minuti di
  pausa valevano 20 minuti di studio e di ascolto.
- C dopo più di 3 minuti di silenzio (pausa lunga, domande) la lettura che riparte conta di nuovo. Prima l'ascolto usciva dal registro.
Simulati: window.claude (lezione e voce), orologio. Chromium 360×780 su dist-artefatto."""
import os
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_lettore.py')
exec(open(_p).read().split('with sync_playwright() as pw:')[0].replace('__file__', '_p'))   # finti e libro del lettore

USO = "() => { dispatchEvent(new Event('pagehide')); const o = { lz: 0, voc: 0 }; Stato.tutti('uso').forEach(r => r.l.forEach(x => { if (x[0] in o) o[x[0]] += x[3]; })); return [o.lz, o.voc]; }"
def lezione(b):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    for x in (SAMPLE, TTS, MASCOTTE_SPENTA): ctx.add_init_script(x)
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e))); pg.clock.install(time='2026-12-23T09:00:00+01:00')
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(LIBRO, ['lz-bio', 'Fisiologia', 'Fisiologia', BIO])
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => { localStorage.setItem('imc-ascolta', '1'); Lezione.apri('lz-bio', [1, 2, 3], { titolo: 'Membrana', concetti: ['potenziale di membrana', 'pompa sodio potassio'] }); })")
    pg.wait_for_selector('.lz-dom .lz-q', timeout=20000); aspetta(pg, "() => __s.sb > 0"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __tts.active() && typeof Uso !== 'undefined'"); return ctx, pg
MIN = 60 * 1000
pausa = lambda pg: pg.locator('.lz-voce [data-az="pausa"]').click()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx, pg = lezione(b); pg.clock.run_for(20 * MIN); lz, voc = pg.evaluate(USO)
    ok(lz >= 1190 and voc >= 1190, 'A legge per 20 minuti: contano lezione e ascolto (%d s, %d s)' % (lz, voc)); ctx.close()
    for nome, f in (('in pausa', pausa), ('a lettura finita', lambda pg: pg.evaluate("() => { while (__passo()); }")), ('ad audio spento', lambda pg: pg.evaluate("() => { __s.suono = false; return __tts.stop(); }"))):
        ctx, pg = lezione(b); f(pg); pg.clock.run_for(20 * MIN); lz, voc = pg.evaluate(USO)
        ok(lz <= 185 and voc <= 5, 'B 20 minuti %s: niente ascolto, lezione al più 3 minuti (%d s, %d s)' % (nome, lz, voc))
        if nome == 'ad audio spento': ctx.close(); continue
        n = pg.evaluate("() => __s.letture.length"); prima = voc
        if nome == 'in pausa': pausa(pg)
        else: pg.locator('.lz-nav .btn', has_text='Avanti').click(); pg.clock.run_for(3000); pg.wait_for_function("n => __s.letture.length > n && __tts.active()", arg=n, timeout=8000)
        pg.clock.run_for(10 * MIN); voc = pg.evaluate(USO)[1] - prima
        ok(voc >= 590, 'C 20 minuti %s, poi legge per 10: l\'ascolto conta di nuovo (%d s)' % (nome, voc)); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2]); ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
