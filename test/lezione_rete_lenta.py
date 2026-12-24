"""24/12/2026: PDF a blocchi su rete lenta. Preparazione di lezione_figure_lente.py (Drive simulato con una banda sola: due scarichi insieme vanno a metà velocità).
Un secondo di prova vale dieci: le scadenze da 10 s in su durano un decimo, e così gli scarichi.
- G 1 Mbit/s: il primo tentativo scade, «Prova di nuovo» si riattacca alla risposta in arrivo;
- R blocco che da solo chiede 190 s, premendo appena compare l'errore: mai più di due richieste vive, aperta in circa 245 s (prima 395 s e 5 scarichi): il secondo parte a 135 s;
- V blocco perso con il resto di Drive che risponde: il secondo scarico parte a 135 s e la lezione si apre.
Tutte le altre durate, senza schermo: test/scarichi_lenti.mjs.
Uso: python3 test/lezione_rete_lenta.py"""
import os
_q = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_figure_lente.py'); _s = open(_q, encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], _q, 'exec'))
with sync_playwright() as pw:
    b = pw.chromium.launch()
    ERR = "() => [...document.querySelectorAll('.visore button')].some(b => b.textContent === 'Prova di nuovo')"
    # rete a 1 Mbit/s: un blocco da 9 MB (12 in base64) in 96 s, qui 9,6. Il primo tentativo scade a 60; il secondo tentativo riprende la risposta in arrivo, senza un altro scarico
    ctx, pg, _ = prova(IT, 'banda', salvato=False, corto=True); pg.wait_for_function(ERR, timeout=30000); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1100"))
    pg.evaluate("() => { __t0 = performance.now(); }"); pg.get_by_role('button', name='Prova di nuovo', exact=True).click(); pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000); s = pg.evaluate("() => [Math.round((performance.now() - __t0) / 100), __tot]")
    ok(s[0] <= 65 and s[1] == 1 and not pg.perr, 'G rete a 1 Mbit/s: il secondo tentativo arriva in fondo dopo %d s, richieste del blocco in tutto %d %s' % (s[0], s[1], pg.perr[:1])); ctx.close()
    # 0,5 Mbit/s: il blocco da solo chiede 190 s. Si preme appena compare l'errore: mai più di due richieste vive, e si apre in circa 245 s (prima 395 s e 5 scarichi)
    ctx, pg, _ = prova(IT, 'banda', 19000, salvato=False, corto=True); n = 0
    while n < 8 and pg.wait_for_function("() => document.querySelector('.lz-testo p:not(.scheletro)') ? 'testo' : (%s)() && 'errore'" % ERR, timeout=40000).json_value() == 'errore':
        n += 1; pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1050")); pg.get_by_role('button', name='Prova di nuovo', exact=True).click()
    s = pg.evaluate("() => [Math.round((performance.now() - __tb) / 100), __max, __tot]"); ok(s[0] <= 260 and s[1] <= 2 and s[2] <= 2 and not pg.perr, 'R blocco da 190 s: aperta %d s dopo la prima richiesta, %d tentativi, richieste vive %d, in tutto %d %s' % (s[0], n, s[1], s[2], pg.perr[:1])); ctx.close()
    # V la prima risposta del blocco va persa, le altre arrivano
    ctx, pg, _ = prova(IT, 'perso', salvato=False, corto=True); n = 0
    while n < 6 and pg.wait_for_function("() => document.querySelector('.lz-testo p:not(.scheletro)') ? 'testo' : (%s)() && 'errore'" % ERR, timeout=40000).json_value() == 'errore':
        n += 1; pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1050")); pg.get_by_role('button', name='Prova di nuovo', exact=True).click()
    s = pg.evaluate("() => [Math.round((performance.now() - __tb) / 100), __tot]"); ok(125 <= s[0] <= 155 and s[1] == 2 and not pg.perr, 'V blocco perso: aperta %d s dopo la prima richiesta, %d tocchi, richieste %d %s' % (s[0], n, s[1], pg.perr[:1])); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
