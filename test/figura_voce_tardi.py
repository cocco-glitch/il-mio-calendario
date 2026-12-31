"""24/12/2026: figure arrivate a lettura iniziata (PDF lento, oltre i 2 secondi che la voce le aspetta). Prima, per tutto il concetto, la figura non si apriva più.
- R1 arrivano prima del paragrafo che le nomina: entrano nel silenzio prima di quello e la figura si apre alla sua frase; nessuna frase tagliata, saltata o ripetuta;
- R2 arrivano mentre se ne parla: la voce non si ferma, la figura entra a fine lettura o in pausa, come prima;
- R4 il paragrafo comincia col nome della figura e la lettura riparte proprio da lì (figure in ritardo, o «Paragrafo dopo»): la figura si apre prima che la voce di Claude cominci, non sul primo suono;
- R3 niente entra e niente si muove mentre la voce parla.
Voce del sistema e di Claude, italiano e inglese. Simulati come in figura_voce.py; il PDF si apre a comando. Uso: python3 test/figura_voce_tardi.py"""
import os, sys, textwrap
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
_a, _w = _s.index('import os, re'), _s.index('with sync_playwright() as pw:')
exec(compile(_s[_a:_w], os.path.join(QUI, 'figura_voce.py'), 'exec'))
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    def avanti_fino(')])
# (31/12, F, segnalato da D) con la voce di Claude window.__parla non lo impostava nessuno e il contatore delle entrate era cieco: 0 per costruzione.
#   Qui la riga comincia all'evento 'line' e finisce quando la prova manda la posizione di fine (__pos oltre la durata), cioè il silenzio. Niente avanza da sé: la lettura resta pilotata dalla prova.
# il PDF si apre solo a comando; perClaude non lo aspetta. Il testo entra subito, la voce parte dopo i suoi 2 secondi
A = "        if mute:"; assert APRI.count(A[4:]) == 1
APRI = APRI.replace(A[4:], """    pg.evaluate("async () => { await caricaFigure(); FigureLibro.perClaude = async () => ({ img: [], nota: '' }); const v = TestoPdf.apri, a = new Promise(ok => { window.__pdf = ok; }); TestoPdf.apri = async (...x) => { await a; return v(...x); }; window.__entrate = 0; if (window.__tts) { window.__parla = false; __tts.onLine(() => { window.__parla = true; }); const q = window.__pos; window.__pos = ms => { if (ms >= 60000) window.__parla = false; return q(ms); }; } new MutationObserver(l => { const parla = window.__dice ? __dice.at(-1) && !__dice.at(-1).giu && speechSynthesis.speaking : window.__parla; if (parla && l.some(m => [...m.addedNodes].some(n => n.matches?.('.lz-rim, .lz-altre')))) __entrate++; }).observe(document.body, { childList: true, subtree: true }); }")
""" + A[4:]).replace("pg.wait_for_selector('.lz-testo .lz-rim', timeout=20000)", "pg.wait_for_selector('.lz-testo p:not(.scheletro)', timeout=20000)")
DICE = DICE.replace('apre: !!e,', "apre: !!e || !!document.querySelector('.lz-accesa'),"); assert 'lz-accesa' in DICE   # senza posto: solo il nome acceso
# (31/12, F, rosso di CI 53012579011, causa misurata da B) con la voce del sistema finta ogni frase dura `__lento` ms, 900 qui: su una macchina lenta
#   (CPU 8×) i ritagli diventano pronti dopo 840-1.170 ms, cioè già alla terza frase, e la premessa del caso «figure prima» salta. Non era un guasto dell'app, che
#   infatti non interrompeva niente. Qui la frase in corso dura finché FigureLibro.pronte() non è risolta, più il giro dei 250 ms con cui la lezione guarda se può
#   farle entrare: la frase dopo parte solo allora. Le pretese non cambiano.
FRENO = """() => { const v = speechSynthesis.speak.bind(speechSynthesis); let f = null;
  window.__freno = () => { f = Promise.resolve(FigureLibro.pronte()).then(() => new Promise(r => setTimeout(r, 400))); };
  speechSynthesis.speak = u => { const o = u.onend; u.onend = () => { if (!f) return o && o(); const p = f; f = null; p.then(() => o && o()); }; return v(u); }; }"""
FRASE = {'Anatomia': 'mostra come i tronchi', 'Economia': 'scende, perché'}
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    FIG = "() => document.querySelectorAll('.lz-testo .lz-rim').length > 0"; ARRIVA = "() => __pdf()"; PRONTA = "() => FigureLibro.pronte().then(x => x.length)"; FINITO = "() => document.querySelector('.lz-voce-n').textContent === 'Finito'"
    for L, w, hh in ((IT, 360, 780), (EN, 1180, 740)):
        f = FRASE[L['nome']]; testi = [p.split(' [p.')[0] for p in L['tx'].split('\n\n')]
        for quando in ('prima', 'durante'):
            ctx, pg = apri(L, w, hh, sistema=True); pg.evaluate("() => { __lento = 900; }"); pg.evaluate(FRENO); aspetta(pg, "() => __dice.length > 0", 15000)
            aspetta(pg, "() => __dice.at(-1).t.includes(%s)" % json.dumps(testi[0][:20] if quando == 'prima' else f), 20000); pg.evaluate(ARRIVA); pg.evaluate("() => __freno()"); pg.evaluate(PRONTA); aspetta(pg, FINITO, 30000); aspetta(pg, FIG)
            d = pg.evaluate("() => __dice"); detto = ' '.join(x['t'] for x in d[1:]); q = [x for x in d if f in x['t']]
            intero = all(detto.count(t[:25]) == 1 for t in testi) and all(x.get('giu') for x in d)
            aperta = len(q) == 1 and q[0]['apre']
            ok(intero and bool(aperta) == (quando == 'prima') and not any(x['muove'] for x in d) and pg.evaluate('() => __entrate') == 0 and pg.locator('.lz-testo .lz-rim').count() > 0 and not pg.perr, 'R sistema, %s, figure %s: %s, frasi intere %s, entrate mentre parla %s %s' % (L['nome'], quando, 'si apre' if aperta else 'non si apre', intero, pg.evaluate('() => __entrate'), pg.perr[:1])); ctx.close()
            ctx, pg = apri(L, w, hh); righe = lambda: pg.evaluate("() => __s.letture.at(-1).r"); n = 2 if quando == 'durante' else 1   # titolo → p0 (→ p1, che la nomina)
            for _ in range(n): pg.evaluate("() => __passo()")
            pg.evaluate(ARRIVA); pg.evaluate(PRONTA); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 400"))   # la lezione guarda ogni 250 ms se può farle entrare
            aspetta(pg, FERME); pg.evaluate(SILENZIO)
            if quando == 'prima':
                try: aspetta(pg, "() => __s.letture.length === 2 && __tts.active()", 8000)
                except Exception: ok(False, 'R Claude, %s, figure prima: non entrano nel silenzio prima del paragrafo che le nomina' % L['nome']); ctx.close(); continue
                rr = [r['id'] for r in righe()]; ora = pg.evaluate("() => [document.querySelectorAll('.lz-testo .lz-rim').length > 0, __entrate]")
                i = next(k for k, r in enumerate(righe()) if f in r['text']); [pg.evaluate("() => __passo()") for _ in range(i - 1)] if i else 0; aspetta(pg, FERME); pg.evaluate(SILENZIO); aspetta(pg, "() => !!document.querySelector('.lz-apre, .lz-accesa')", 8000)
                ok(rr[0] == 'p1' and ora == [True, 0] and not pg.perr, 'R Claude, %s, figure prima: riparte da %s, la figura si apre %s %s' % (L['nome'], rr[0], ora, pg.perr[:1]))
            else:
                x = pg.evaluate("() => [__s.letture.length, document.querySelectorAll('.lz-testo .lz-rim').length]"); pg.evaluate("() => { while (__passo()); }"); aspetta(pg, "() => document.querySelectorAll('.lz-testo .lz-rim').length > 0", 8000)
                ok(x == [1, 0] and not pg.perr, 'R Claude, %s, figure durante: la voce non si ferma, entrano a fine lettura %s %s' % (L['nome'], x, pg.perr[:1]))
            ctx.close()
    # R4: come sta la figura quando si chiede la voce (`speak`), non quando comincia a sentirsi
    ctx, pg = apri(PRIMA, 360, 780); pg.evaluate("() => { const v = __tts.speak.bind(__tts); window.__al = []; __tts.speak = (r, o) => { __al.push([r[0].id, !!document.querySelector('.lz-apre, .lz-accesa')]); return v(r, o); }; }")
    pg.evaluate("() => __passo()"); pg.evaluate(ARRIVA); pg.evaluate(PRONTA); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 400")); aspetta(pg, FERME); pg.evaluate(SILENZIO); aspetta(pg, "() => __al.length === 1"); tardi = pg.evaluate("() => __al[0]")
    pg.evaluate("() => { document.querySelector('.lz-voce [data-az=indietro]').click(); }"); aspetta(pg, "() => __al.length === 2 && __tts.active()"); pg.evaluate("() => { document.querySelector('.lz-voce [data-az=avanti]').click(); }"); aspetta(pg, "() => __al.length === 3 && __tts.active()"); salto = pg.evaluate("() => __al[2]")
    ok(tardi == ['p1', True] and salto == ['p1', True] and not pg.perr, 'R4 il paragrafo comincia con la figura: aperta prima della voce, figure in ritardo %s, saltando %s %s' % (tardi, salto, pg.perr[:1])); ctx.close()
    b.close()
print('TUTTO OK' if not err else '%d FALLITI' % len(err)); raise SystemExit(bool(err))
