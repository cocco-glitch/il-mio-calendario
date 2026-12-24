"""23/12/2026: figure in ritardo con la voce accesa, e Wind nel lettore. Seconda parte di lezione_figure_lente.py (stessa preparazione, stessi servizi
simulati): divisa in due perché insieme sfioravano i 120 s del pre-push.
- H voce accesa, figura lenta: mentre la voce parla la pagina sta ferma; la figura entra da sé alla pausa, a fine lettura o spegnendo la voce. Voce di Claude;
- S la figura entra sopra il paragrafo ascoltato: quello resta dov'è, in pausa e a voce appena spenta; T l'avviso non resta a figure entrate;
- I matrice blocco lento, muto, rifiutato × voce accesa e spenta × testo salvato o no: mai un'attesa senza fine, mai una figura persa;
- M Drive torna a rispondere: basta riaprire la lezione, senza riavviare l'app;
- L Wind nel lettore: se la figura della pagina non arriva, la domanda parte lo stesso;
Uso: python3 test/lezione_figure_voce.py"""
import os
_q = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_figure_lente.py'); _s = open(_q, encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], _q, 'exec'))
with sync_playwright() as pw:
    b = pw.chromium.launch()
    # H lezione già scritta, figura in 4 s o su comando, voce accesa: niente si muove mentre parla, poi entra da sola
    FIG = "() => [...document.querySelectorAll('.lz-testo > p .lz-rim')].filter(r => r.fig.i).length"
    for come in ('pausa', 'fine', 'spenta', 'avanti'):
        ctx, pg, _ = prova(IT, 'tardi', voce=True, scritta=True); pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()")
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2300"))
        pg.evaluate("() => { window.__mosso = 0; new MutationObserver(l => { if (LezioneVoce.parla) __mosso += l.filter(m => [...m.addedNodes].some(n => n.nodeType === 1 && (n.matches('.lz-rim, .lz-altre, .avviso, .btn') || n.querySelector('.lz-rim')))).length; }).observe(document.body, { childList: true, subtree: true }); __via(); }")
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2500")); pg.evaluate("() => __passo()"); pg.locator('.lz-voce [data-az=avanti]').click()   # da un paragrafo all'altro, e il salto: non è una pausa
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 700")); prima = pg.evaluate(FIG)
        {'pausa': lambda: pg.locator('.lz-voce [data-az=pausa]').click(), 'spenta': lambda: pg.locator('[data-az=ascolta]').click(), 'avanti': lambda: pg.get_by_role('button', name='Avanti', exact=True).click(),
         'fine': lambda: pg.evaluate("() => { while (__passo()); }")}[come]()
        pg.wait_for_function("() => document.querySelectorAll('.lz-testo > p .lz-rim').length === 1", timeout=8000)
        ok(prima == 0 and pg.evaluate("() => __mosso") == 0 and not pg.perr, 'H voce accesa, %s: ferma mentre parla, poi la figura entra da sola %s' % (come, pg.perr[:1])); ctx.close()
    # S spiegazione lunga: il nome toccabile entra sopra il paragrafo ascoltato, che resta dov'è (in pausa e a voce appena spenta)
    LUNGA = IT[:3] + ('\\n\\n'.join(['La Figura 2.1 mostra i fasci [p. 2].'] + ['Il nervo mediano nasce da due fasci e scende lungo il braccio fino alla mano, dove porta la sensibilità alle prime dita. ' * 2 + '[p. 2].'] * 6),)
    for come in ('pausa', 'spenta'):
        ctx, pg, _ = prova(LUNGA, 'tardi', voce=True, scritta=True); pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()"); pg.evaluate("() => { for (let i = 0; i < 4; i++) __passo(); }")
        pg.wait_for_function("() => [...document.querySelectorAll('.lz-testo > p')].indexOf(document.querySelector('.lz-testo p.ora')) === 3"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2300")); pg.evaluate("() => __via()"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2500"))
        Y = "() => Math.round(document.querySelectorAll('.lz-testo > p')[3].getBoundingClientRect().top)"
        # tocco e misura nello stesso istante: a voce spenta la barra si accorcia di 49 px subito, la figura entra dopo (24/12: misurando prima del tocco era rosso a caso).
        # Il tocco è del codice: il clic di Playwright scorre la pagina da sé (70 px). In quell'istante non c'è ancora una figura e il paragrafo non salta:
        # in pausa resta fermo, a voce spenta sale al più dell'altezza della barra che si chiude
        su0, y, su1, y0, n = pg.evaluate("s => { const y = %s, su = () => document.querySelector('.lz-testo').scrollTop + document.querySelector('dialog.visore[open] .visore-corpo').scrollTop, a = [su(), y()]; document.querySelector(s).click(); return [...a, su(), y(), document.querySelectorAll('.lz-testo > p .lz-rim').length]; }" % Y, '.lz-voce [data-az=pausa]' if come == 'pausa' else '[data-az=ascolta]'); pg.wait_for_function("() => document.querySelectorAll('.lz-testo > p .lz-rim').length === 1", timeout=8000); y1 = pg.evaluate(Y)
        ok(n == 0 and ((su0, y) == (su1, y0) if come == 'pausa' else 0 <= y - y0 <= 60) and abs(y1 - y0) <= 2 and 0 < y1 < 780 and not pg.perr, 'S %s: il paragrafo ascoltato resta dov è (tocco %d → %d, scorrimento %d → %d, figure %d; poi %d) %s' % (come, y, y0, su0, su1, n, y1, pg.perr[:1])); ctx.close()
    # T a voce spenta il nome diventa toccabile da solo, senza avvisi; accesa la voce, la lettura parte già con la figura
    ctx, pg, _ = prova(IT, 'tardi', voce=True, scritta=True); pg.wait_for_function("() => __s.sb > 0"); pg.locator('[data-az=ascolta]').click(); pg.wait_for_function("() => !document.querySelector('.lz.ascolto')"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2300")); pg.evaluate("() => __via()")
    pg.wait_for_selector('.lz-testo .lz-rim', timeout=8000); n = pg.locator('.avviso').count(); sb = pg.evaluate('() => __s.sb'); pg.locator('[data-az=ascolta]').click(); pg.wait_for_function("n => __s.sb > n", arg=sb); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()", timeout=8000)
    r = pg.evaluate("() => __s.letture.at(-1).r.map(x => [x.id, x.gapBeforeMs || 0])"); ok(n == 0 and ['p0', 900] in r and not pg.perr, 'T a voce spenta entrano da sole, 0 avvisi; poi la voce si ferma prima della figura (%s) %s' % (r, pg.perr[:1])); ctx.close()
    # I matrice: nessuna attesa senza fine e nessuna figura persa
    for modo in ('lento', 'mai', 'rifiuta'):
        for voce in (False, True):
            ctx, pg, _ = prova(EN, 'ok' if modo == 'lento' else modo, 3000 if modo == 'lento' else 0, voce=voce, scritta=True)
            pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000)
            if voce: pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()", timeout=8000)
            if modo == 'lento':
                pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 5000"))
                if voce: pg.locator('.lz-voce [data-az=pausa]').click()
                pg.wait_for_selector('.lz-testo .lz-rim', timeout=8000); esito = 'figura entrata'
            else: esito = 'testo leggibile'
            ok(not pg.perr, 'I %s, voce %s: %s %s' % (modo, 'accesa' if voce else 'spenta', esito, pg.perr[:1])); ctx.close()
    # M Drive torna a rispondere: riaperta la lezione le figure ci sono, senza riavviare l'app
    ctx, pg, x = prova(IT, 'rifiuta', scritta=True); pg.wait_for_selector('.lz-rim', timeout=8000); senza = pg.evaluate(FIG)
    pg.evaluate("() => { __poi = true; document.querySelector('dialog.visore[open]').dispatchEvent(new Event('cancel', { cancelable: true })); }"); pg.wait_for_function("() => !document.querySelector('.lz')", timeout=8000)
    pg.evaluate("() => { Lezione.apri('ft', [2], { titolo: 'Prova' }); }"); pg.wait_for_function("() => document.querySelector('.lz-testo .lz-rim')?.fig.i", timeout=8000)
    ok(senza == 0 and not pg.perr, 'M blocco rifiutato, poi Drive risponde: riaperta la lezione la figura c è %s' % pg.perr[:1]); ctx.close()
    # L Wind nel lettore: testo salvato, blocco muto. Misura quando la domanda arriva a Claude
    ctx, pg, _ = prova(IT, 'mai', corto=True); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.querySelector('button')?.click())")
    pg.evaluate("""async () => { await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); await caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined'); const l = Stato.prendi('ft'), u = window.claude.use; window.__dom = 0;
      window.claude.use = async c => c !== 'sample' ? u(c) : async (t, o) => { if (JSON.stringify(t).includes('mostra la figura di questa pagina')) __dom ||= performance.now(); return { text: '{"risposta":"Ecco."}' }; }; void Lettore.apri(l, l.pdf[0], 2); }""")
    pg.wait_for_function("() => Lettore.ora()", timeout=20000); pg.evaluate("() => { Mascotte.imposta(true); Mascotte.apri(); window.__inv = performance.now(); void Mascotte.invia('Che cosa mostra la figura di questa pagina?'); }")
    try: pg.wait_for_function("() => __dom", timeout=20000); s = pg.evaluate("() => Math.round((__dom - __inv) / 100)")
    except Exception: s = None
    ok(s is not None and s <= 20 and not pg.perr, 'L Wind nel lettore, figura che non arriva: la domanda parte dopo %s s %s' % (s, pg.perr[:1])); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
