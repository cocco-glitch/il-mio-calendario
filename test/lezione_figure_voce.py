"""23/12/2026: figure in ritardo con la voce accesa, e Wind nel lettore. Seconda parte di lezione_figure_lente.py (stessa preparazione, stessi servizi
simulati): divisa in due perché insieme sfioravano i 120 s del pre-push.
- H voce accesa, figura lenta: mentre la voce parla la pagina sta ferma; la figura entra da sé alla pausa, a fine lettura o spegnendo la voce. Voce di Claude;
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
    FIG = "() => document.querySelectorAll('.lz-fig img').length"
    for come in ('pausa', 'fine', 'spenta', 'avanti'):
        ctx, pg, _ = prova(IT, 'tardi', voce=True, scritta=True); pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()")
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2300"))
        pg.evaluate("() => { window.__mosso = 0; new MutationObserver(l => { if (LezioneVoce.parla) __mosso += l.filter(m => [...m.addedNodes].some(n => n.nodeType === 1 && (n.matches('.lz-fig, .avviso, .btn') || n.querySelector('.lz-fig')))).length; }).observe(document.body, { childList: true, subtree: true }); __via(); }")
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 2500")); pg.evaluate("() => __passo()"); pg.locator('.lz-voce [data-az=avanti]').click()   # da un paragrafo all'altro, e il salto: non è una pausa
        pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 700")); prima = pg.evaluate(FIG)
        {'pausa': lambda: pg.locator('.lz-voce [data-az=pausa]').click(), 'spenta': lambda: pg.locator('[data-az=ascolta]').click(), 'avanti': lambda: pg.get_by_role('button', name='Avanti', exact=True).click(),
         'fine': lambda: pg.evaluate("() => { while (__passo()); }")}[come]()
        pg.wait_for_function("() => document.querySelectorAll('.lz-fig img').length === 1", timeout=8000)
        ok(prima == 0 and pg.evaluate("() => __mosso") == 0 and not pg.perr, 'H voce accesa, %s: ferma mentre parla, poi la figura entra da sola %s' % (come, pg.perr[:1])); ctx.close()
    # I matrice: nessuna attesa senza fine e nessuna figura persa
    for modo in ('lento', 'mai', 'rifiuta'):
        for voce in (False, True):
            ctx, pg, _ = prova(EN, 'ok' if modo == 'lento' else modo, 3000 if modo == 'lento' else 0, voce=voce, scritta=True)
            pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000)
            if voce: pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()", timeout=8000)
            if modo == 'lento':
                pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 5000"))
                if voce: pg.locator('.lz-voce [data-az=pausa]').click()
                else: pg.get_by_role('button', name='Mostra le figure', exact=True).click()
                pg.wait_for_selector('.lz-testo .lz-fig img', timeout=8000); esito = 'figura entrata'
            else: esito = 'testo leggibile'
            ok(not pg.perr, 'I %s, voce %s: %s %s' % (modo, 'accesa' if voce else 'spenta', esito, pg.perr[:1])); ctx.close()
    # M Drive torna a rispondere: riaperta la lezione le figure ci sono, senza riavviare l'app
    ctx, pg, x = prova(IT, 'rifiuta', scritta=True); pg.wait_for_selector('.lz-fig', timeout=8000); senza = pg.evaluate(FIG)
    pg.evaluate("() => { __poi = true; document.querySelector('dialog.visore[open]').dispatchEvent(new Event('cancel', { cancelable: true })); }"); pg.wait_for_function("() => !document.querySelector('.lz')", timeout=8000)
    pg.evaluate("() => { Lezione.apri('ft', [2], { titolo: 'Prova' }); }"); pg.wait_for_selector('.lz-testo .lz-fig img', timeout=8000)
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
