"""24/12/2026 (prova chiesta da D): una figura arriva in ritardo mentre una domanda a Wind è in attesa o la risposta è aperta.
Lezione già scritta e lunga, si legge il quarto paragrafo; la figura sta sotto il primo. La domanda mette in pausa la voce, e la pausa fa entrare le figure.
- N1 la domanda e la risposta non si spostano quando la figura entra;
- N2 la figura non si perde: c'è, una volta sola;
- N3 chiusa la risposta si torna dov'era il paragrafo, anche se sopra è entrata la figura; con la voce accesa la lettura riprende da lì.
Voce accesa e spenta, figura prima e dopo la risposta, 360 px e iPad. Simulati come in lezione_figure_lente.py. Uso: python3 test/figure_domanda.py"""
import os
_q = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lezione_figure_lente.py'); _s = open(_q, encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], _q, 'exec'))
LUNGA = IT[:3] + ('\\n\\n'.join(['La Figura 2.1 mostra i fasci [p. 2].'] + ['Il nervo mediano nasce da due fasci e scende lungo il braccio fino alla mano, dove porta la sensibilità alle prime dita. ' * 2 + '[p. 2].'] * 6),)
# la risposta di Wind arriva quando lo decide la prova
RISPOSTA = """() => { const u = window.claude.use; window.__chieste2 = 0; window.claude.use = async c => { const f = await u(c); return c !== 'sample' ? f : async (t, o) => { if (!JSON.stringify(t).includes('Perché i tronchi si dividono?')) return f(t, o);
  __chieste2++; await new Promise(ok => { window.__rispondi = ok; }); return { text: JSON.stringify({ esito: 'libro', risposta: 'I tronchi si dividono e formano i fasci [p. 2].', prove: [{ p: '2', frase: 'I tronchi si dividono e formano i fasci' }] }), modelTierApplied: o.modelTier, modelApplied: null }; }; }; }"""
FIG = "() => document.querySelectorAll('.lz-fig img').length"
DOVE = "() => { const r = e => e && Math.round(e.getBoundingClientRect().top), p = document.querySelectorAll('.lz-testo > p')[3]; return { box: r(document.querySelector('.lz-risp:not([hidden])')), par: r(p) }; }"
PRONTA = "() => { const r = document.querySelector('.lz-risp .lz-rt'); return r && !r.querySelector('.scheletro') && /formano i fasci/.test(r.textContent); }"
def passa(pg, ms): pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("ms => performance.now() + ms", ms))
with sync_playwright() as pw:
    b0 = pw.chromium.launch()
    class B:   # stessa preparazione, altra larghezza
        def __init__(s, w, h): s.v = {'width': w, 'height': h}
        def new_context(s, **k): return b0.new_context(**{**k, 'viewport': s.v})
    for (w, hh), voce, quando in (((360, 780), True, 'attesa'), ((360, 780), True, 'risposta'), ((360, 780), False, 'attesa'), ((1180, 820), True, 'attesa'), ((820, 1180), True, 'risposta')):
        nome = '%d×%d, voce %s, figura durante %s' % (w, hh, 'accesa' if voce else 'spenta', "l'attesa" if quando == 'attesa' else 'la risposta'); b = B(w, hh)
        ctx, pg, _ = prova(LUNGA, 'tardi', voce=voce, scritta=True); pg.wait_for_selector('.lz-testo p:not(.scheletro)'); pg.evaluate(RISPOSTA)
        if voce: pg.wait_for_function("() => __s.sb > 0"); pg.evaluate("() => __accendi()"); pg.wait_for_function("() => __tts.active()"); pg.evaluate("() => { for (let i = 0; i < 4; i++) __passo(); }"); pg.wait_for_function("() => [...document.querySelectorAll('.lz-testo > p')].indexOf(document.querySelector('.lz-testo p.ora')) === 3")
        else: pg.evaluate("() => document.querySelectorAll('.lz-testo > p')[3].scrollIntoView({ block: 'center' })")
        passa(pg, 2300); prima = pg.evaluate(DOVE); c = pg.get_by_role('textbox', name='Chiedi a Wind'); c.evaluate("e => e.focus({ preventScroll: true })"); c.evaluate("(e, q) => { e.value = q; e.form.requestSubmit(); }", 'Perché i tronchi si dividono?')
        pg.wait_for_function("() => window.__rispondi", timeout=8000)
        if quando == 'risposta': pg.evaluate("() => __rispondi()"); pg.wait_for_function(PRONTA, timeout=8000)
        passa(pg, 400); a = pg.evaluate(DOVE); n0 = pg.evaluate(FIG); pg.evaluate("() => __via()"); passa(pg, 1800); z = pg.evaluate(DOVE); entrata = pg.evaluate(FIG)
        ok(n0 == 0 and a['box'] is not None and abs(z['box'] - a['box']) <= 2, 'N1 %s: il riquadro della domanda resta dov è (%s → %s, figure %d → %d)' % (nome, a['box'], z['box'], n0, entrata))
        if quando == 'attesa': pg.evaluate("() => __rispondi()"); pg.wait_for_function(PRONTA, timeout=8000); passa(pg, 200); z2 = pg.evaluate(DOVE); ok(abs(z2['box'] - a['box']) <= 2, 'N1 %s: arrivata la risposta si vede dal suo inizio (%s → %s)' % (nome, a['box'], z2['box']))
        pg.locator('.lz-risp .lz-azioni button').first.click(); passa(pg, 700); fine = pg.evaluate(DOVE)
        ok(abs(fine['par'] - prima['par']) <= 4, 'N3 %s: chiusa la risposta il paragrafo torna dov era (%s → %s)' % (nome, prima['par'], fine['par']))
        if voce: ok(pg.evaluate("() => LezioneVoce.parla && document.querySelector('.lz-testo p.ora') === document.querySelectorAll('.lz-testo > p')[3]"), 'N3 %s: la lettura riprende da quel paragrafo' % nome)
        if voce: pg.locator('.lz-voce [data-az=pausa]').click()
        else:
            m = pg.get_by_role('button', name='Mostra le figure', exact=True); m.count() == 0 or m.click()
        ok(pg.evaluate("() => new Promise(ok => { const t = performance.now(), g = () => document.querySelectorAll('.lz-fig img').length === 1 ? ok(true) : performance.now() - t > 4000 ? ok(false) : requestAnimationFrame(g); g(); })") and not pg.perr, 'N2 %s: la figura c è, una volta sola %s' % (nome, pg.perr[:1])); ctx.close()
    b0.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
