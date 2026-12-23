"""23/12/2026 (utente, iPad: «quando Wind parla della Figura 2.1 si apra da sé»): la figura nominata si apre dalle sue parole mentre la voce ne parla.
- G1 il paragrafo va alla voce diviso prima della figura, con 900 ms di silenzio prima e dopo; gli altri paragrafi restano interi;
- G2 figura tagliata o fuori schermo: nel silenzio cresce dalle parole; non copre la frase letta, la barra di Wind né «Indietro» e «Avanti»; il suo posto resta;
- G3 iPad: mentre la voce parla con la figura aperta la pagina sta ferma;
- G4 finito il paragrafo rientra; con due figure nello stesso paragrafo ce n'è sempre una sola;
- G5 pausa: resta; paragrafo dopo e chiusura: si toglie; tocco: si apre il visore grande e resta;
- G6 figura già tutta visibile: si accende solo il bordo, senza riquadro né scorrimento;
- G7 scorrimento con la rotella o con la tastiera: la figura si toglie e non torna alla frase dopo («Per frase»);
- G8 «riduci movimento»: la figura c'è, nessuna animazione;
- G9 computer: l'evidenziatore parola per parola continua nel pezzo della figura, non ricomincia dall'inizio del paragrafo; la barra pure;
- G10 voce del sistema: la figura cresce e rientra nel silenzio fra due frasi, mai mentre la voce parla;
- G11 browser senza evidenziatore (CSS Highlight): la figura si apre lo stesso, 0 errori;
- G13 miniature lente: la lettura le aspetta al massimo 2 secondi, poi parte lo stesso senza figura;
- G12 voce spenta con la figura aperta: si toglie e il suo posto si riaccende.
Italiano e inglese, due materie. Simulati: window.claude (lezione e voce) da test/lezione_lettore.py, PDF da test/lezione_figure.py, iPad come in test/lezione_ferma.py.
Che la voce vera non si tagli si prova solo su un iPad."""
import os, re
QUI = os.path.dirname(os.path.abspath(__file__)); leggi = lambda n: open(os.path.join(QUI, n), encoding='utf8').read(); src = leggi('lezione_lettore.py')
exec(compile(src[src.index('import json'):src.index('with sync_playwright()')], 'lezione_lettore.py', 'exec'))
f = leggi('lezione_ferma.py'); exec(compile(f[f.index('IPAD = '):f.index('ns = {}')], 'lezione_ferma.py', 'exec'))
exec(compile(f[f.index('LIBRO_FIG = '):f.index('# apre la figura')], 'lezione_ferma.py', 'exec'))
ns = {}; exec(re.search(r"^def pdf\(.*?(?=^SAMPLE = )", leggi('lezione_figure.py'), re.S | re.M).group(0).replace("('Figura', 'Table')", "('Figur', 'Table')"), ns)
IT = dict(pag=[['Il plesso brachiale'], ['I tronchi si dividono e formano i fasci attorno all arteria.', 'Figura 2.1 I tronchi diventano fasci', 'Il nervo mediano nasce da due fasci.'], ['Il braccio']], tx=
  "I tronchi del plesso si dividono e poi si riuniscono in modo diverso [p. 42].\n\nOgni tronco dà due rami, uno davanti e uno dietro. La Figura 2.1 mostra come i tronchi diventano fasci attorno all'arteria. Il fascio che sta dietro raccoglie tutti i rami posteriori [p. 42].\n\nIl nervo mediano nasce invece da due fasci diversi [p. 42].", nome='Anatomia')
EN = dict(pag=[['Demand'], ['When price rises buyers purchase less of the good.', 'Figure 2.1 The demand curve slopes down'], ['When price rises producers offer more of the good.', 'Figure 2.2 The supply curve slopes up']], tx=
  "Quando il prezzo sale, chi compra di solito ne prende di meno [p. 42].\n\nLe due curve raccontano due punti di vista diversi. La Figure 2.1 scende, perché a prezzi alti si compra di meno del bene. La Figure 2.2 invece sale, perché a prezzi alti conviene produrre di più [p. 43].\n\nIl punto in cui si incrociano è l'equilibrio del mercato [p. 42].", nome='Economia')
PRIMA = dict(IT, tx=IT['tx'].replace('Ogni tronco dà due rami, uno davanti e uno dietro. ', ''))
RISP = """tx => { const u = window.claude.use; window.claude.use = async c => c !== 'sample' ? u(c) : async (t, o) => ({ text: t.map(x => x.content).join('').includes('domande di verifica')
  ? JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 42].' } }) : tx, modelTierApplied: o.modelTier, modelApplied: null }); }"""
STATO = """() => { const R = e => { const x = e.getBoundingClientRect(); return { a: Math.round(x.top), b: Math.round(x.bottom), s: Math.round(x.left), d: Math.round(x.right) }; }, el = document.querySelectorAll('.lz-apre'), hl = [...(CSS.highlights.get('lz-detto') || [])][0];
  const copre = (x, y) => x.a < y.b - 1 && y.a < x.b - 1 && x.s < y.d - 1 && y.s < x.d - 1, bar = document.querySelector('.lz-voce'), nav = document.querySelector('.lz-nav'), pp = [...document.querySelectorAll('.lz-testo p')], fg = document.querySelector('.lz-fig');
  return { n: el.length, copreFrase: !!(el[0] && hl) && copre(R(el[0]), R(hl)), copreBarra: !!el[0] && copre(R(el[0]), R(bar)), copreNav: !!(el[0] && nav) && getComputedStyle(nav).position !== 'static' && copre(R(el[0]), R(nav)),
    dentro: !el[0] || R(el[0]).b <= innerHeight && R(el[0]).a >= 0, dida: el[0]?.querySelector('.lz-dida').textContent.slice(0, 10), posto: document.querySelectorAll('.lz-posto').length, bordo: document.querySelectorAll('.lz-accesa').length,
    distanza: Math.round(fg.getBoundingClientRect().bottom - pp[1].getBoundingClientRect().top), cima: Math.round(pp[1].getBoundingClientRect().top), visore: !!document.querySelector('.fig-zoom'), ora: pp.findIndex(p => p.classList.contains('ora')) }; }"""
TASTO = "t => [...document.querySelectorAll('.lz-voce button')].find(b => b.textContent === t).click()"   # il clic di Playwright fa scorrere la pagina, un dito no
CONTA = "() => { window.__anim = 0; const a = Element.prototype.animate; Element.prototype.animate = function (...x) { if (this.closest('.lz-apre')) __anim++; return a.apply(this, x); }; }"
VS = leggi('lezione_ascolta.py'); exec(compile(VS[VS.index('VOCE = '):VS.index('})()"""', VS.index('VOCE = ')) + 7], 'lezione_ascolta.py', 'exec'))
# quando comincia e finisce ogni frase detta dal sistema, e com'è la figura in quel momento
DICE = """(() => { window.__dice = []; window.__lento = 150; const s = speechSynthesis, v = s.speak; s.speak = u => { const e = document.querySelector('.lz-apre'), r = { t: u.text, su: performance.now(), apre: !!e, posto: document.querySelectorAll('.lz-posto').length,
  muove: !!e && [e, ...e.children].some(x => x.getAnimations().some(a => a.playState === 'running')) }, f = u.onend; __dice.push(r); u.onend = () => { r.giu = performance.now(); f && f(); }; v(u); }; })()"""
SENZA = "delete window.Highlight; delete CSS.highlights;"
SILENZIO = "() => __pos(60000)"   # fine della riga: la posizione tace e dopo 180 ms si passa avanti nel silenzio
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def apri(L, w, hh, ipad=True, frasi=False, ridotto=False, altro=(), sistema=False, mute=False):
        ctx = b.new_context(viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce' if ridotto else 'no-preference')
        for x in ([IPAD] if ipad else []) + [SAMPLE] + ([VOCE, DICE] if sistema else [TTS]) + ['(%s)(%s)' % (RISP, json.dumps(L['tx'])), MASCOTTE_SPENTA] + (["localStorage.setItem('imc-voce-frasi', '1')"] if frasi else []) + list(altro): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(CONTA)
        if mute: pg.evaluate("async () => { await caricaFigure(); FigureLibro.pronte = () => { window.__attesa = performance.now(); return new Promise(() => {}); }; }")
        pg.evaluate(LIBRO_FIG.replace("'Anatomia'", json.dumps(L['nome'])).replace('[2], {', '[2, 3], {'), [['\n'.join(r) for r in L['pag']], ns['pdf'](L['pag'])])
        if sistema: return ctx, pg
        pg.wait_for_selector('.lz-fig img', timeout=20000); pg.wait_for_selector('.lz-rim')
        aspetta(pg, "() => __s.sb > 0"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1 && __tts.active()")
        return ctx, pg
    def avanti_fino(pg, id):
        """Porta la voce all'inizio della riga prima di `id`, poi al silenzio che la precede."""
        rr = [r['id'] for r in pg.evaluate("() => __s.letture.at(-1).r")]
        for _ in range(rr.index(id) - 1): pg.evaluate("() => __passo()")
        aspetta(pg, FERME); pg.evaluate(SILENZIO)
    APERTA = "() => !!document.querySelector('.lz-apre')"; CHIUSA = "() => !document.querySelector('.lz-apre, .lz-posto, .lz-accesa')"
    for nome, L, w, hh in (('360 px, anatomia', IT, 360, 780), ('iPad orizzontale, economia', EN, 1180, 820)):
        ctx, pg = apri(L, w, hh); rr = [(r['id'], r.get('gapBeforeMs')) for r in pg.evaluate("() => __s.letture[0].r")]; prima = pg.evaluate(STATO)
        atteso = [('t', None), ('p0', 600), ('p1', 600), ('p1.1', 900)] + ([('p1.2', 900)] if L is EN else []) + [('p2', 900), ('q', 600)]
        ok(rr == atteso and not any('fig' in r for r in pg.evaluate("() => __s.letture[0].r")), 'G1 %s: righe e silenzi (%s)' % (nome, rr))
        avanti_fino(pg, 'p1.1')
        if L is EN:   # la prima delle due si vede già tutta, la seconda è sotto il bordo dello schermo
            aspetta(pg, "() => !!document.querySelector('.lz-accesa')"); pg.evaluate("() => __passo()"); x = pg.evaluate(STATO); ok(x['n'] == 0 and x['bordo'] == 1, 'G4 %s: prima figura, già visibile, solo il bordo (%s)' % (nome, x)); aspetta(pg, FERME); pg.evaluate(SILENZIO)
        aspetta(pg, APERTA); n = pg.evaluate("() => __anim"); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(STATO)
        ok(x['n'] == 1 and n > 0 and x['dentro'] and not (x['copreFrase'] or x['copreBarra'] or x['copreNav']) and x['posto'] == 1 and x['bordo'] == 0 and x['distanza'] == prima['distanza'] and x['dida'].endswith('2.2' if L is EN else '2.1'), 'G2 %s: cresce e non copre niente, il posto resta (%s)' % (nome, x))
        m = pg.evaluate(MISURA); ok(m['cambi'] == 0 and m['hl'] == 0 and m['anim'] == 0, 'G3 %s: pagina ferma con la figura aperta (%s)' % (nome, m))
        pg.evaluate(SILENZIO); aspetta(pg, CHIUSA); x = pg.evaluate(STATO); ok(x['ora'] == 2 and x['distanza'] == prima['distanza'], 'G4 %s: finito il paragrafo rientra (%s)' % (nome, x))
        ok(not pg.perr, 'G4 %s: nessun errore di pagina %s' % (nome, pg.perr[:2])); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()")
    aspetta(pg, FERME); pg.evaluate(TASTO, 'Pausa'); aspetta(pg, "() => __s.ev.includes('pause')"); x = pg.evaluate(STATO); ok(x['n'] == 1 and not x['copreFrase'], 'G5 in pausa la figura resta (%s)' % x)
    pg.evaluate(TASTO, 'Riprendi'); aspetta(pg, "() => __s.ev.includes('resume')"); pg.locator('.lz-apre').click(); pg.wait_for_selector('.fig-zoom img'); x = pg.evaluate(STATO)
    ok(x['visore'] and x['n'] == 0 and x['posto'] == 0, 'G5 toccata: si apre il visore grande (%s)' % x); pg.evaluate("() => __passo()"); aspetta(pg, "() => document.querySelectorAll('.lz-testo p')[2].classList.contains('ora')")
    ok(pg.evaluate(STATO)['visore'], 'G5 il visore resta anche al paragrafo dopo'); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.locator('.lz-voce [data-az=avanti]').click(); aspetta(pg, CHIUSA)
    ok(pg.evaluate("() => __s.letture.length") == 2, 'G5 paragrafo dopo: figura tolta, lettura ripartita'); ctx.close()
    ctx, pg = apri(IT, 820, 1180); p = pg.evaluate(STATO); avanti_fino(pg, 'p1.1'); aspetta(pg, "() => !!document.querySelector('.lz-accesa')"); x = pg.evaluate(STATO)
    ok(x['n'] == 0 and x['bordo'] == 1 and x['cima'] == p['cima'], 'G6 già tutta visibile: solo il bordo, niente scorrimento (%s)' % x); pg.evaluate("() => __passo()"); pg.evaluate(SILENZIO); aspetta(pg, CHIUSA); ctx.close()
    ctx, pg = apri(IT, 360, 780, frasi=True); rr = [r['id'] for r in pg.evaluate("() => __s.letture[0].r")]; avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); pg.mouse.move(180, 300); pg.mouse.wheel(0, -120); aspetta(pg, CHIUSA)
    pg.evaluate("() => __passo()"); aspetta(pg, "() => [...CSS.highlights.get('lz-detto')][0].toString().startsWith('Il fascio')"); x = pg.evaluate(STATO); ok('p1.2' in rr and x['n'] == 0 and x['posto'] == 0, 'G7 scorrimento a mano: tolta e non torna alla frase dopo (%s)' % x); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); pg.evaluate("() => { const z = document.querySelector('.lz-testo'); z.tabIndex = -1; z.focus({ preventScroll: true }); }"); pg.keyboard.press('PageUp'); aspetta(pg, CHIUSA)
    ok(pg.evaluate(STATO)['n'] == 0, 'G7 tastiera: tolta'); ctx.close()
    # la figura nominata nella prima frase del paragrafo: lo scorrimento dell'app verso il paragrafo non la chiude
    ctx, pg = apri(PRIMA, 360, 780); rr = [(r['id'], r.get('gapBeforeMs')) for r in pg.evaluate("() => __s.letture[0].r")]; avanti_fino(pg, 'p1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(STATO)
    ok(rr[2] == ('p1', 900) and len(rr) == 5 and x['n'] == 1 and not (x['copreFrase'] or x['copreBarra']), 'G2 nominata nella prima frase (%s, %s)' % (rr, x)); ctx.close()
    ctx, pg = apri(IT, 360, 780, ridotto=True); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); x = pg.evaluate(STATO); n = pg.evaluate("() => __anim"); ok(x['n'] == 1 and n == 0, 'G8 riduci movimento: figura aperta, %d animazioni' % n); ctx.close()
    # computer: prima della figura l'evidenziatore sta nella prima frase, con la figura parte da lì in avanti e non ricomincia dal paragrafo
    LUCE = "() => ([...(CSS.highlights.get('lz-detto') || [])][0] || '').toString()"; BARRA = "() => +(document.querySelector('.lz-traccia .ora i').style.transform.match(/[\\d.]+/) || [0])[0]"
    ctx, pg = apri(IT, 1180, 820, ipad=False); avanti_fino(pg, 'p1.1'); pg.evaluate("() => __passo()"); u = "() => document.querySelectorAll('.lz-testo p')[1].textContent.indexOf('La Figura 2.1')"; aspetta(pg, "() => /La Figura 2\\.1 mostra come/.test([...(CSS.highlights.get('lz-detto') || [])][0]?.toString())")
    pg.evaluate("() => __pos(1200)"); aspetta(pg, "() => +(document.querySelector('.lz-traccia .ora i').style.transform.match(/[\\d.]+/) || [0])[0] > .3"); l, k, q = pg.evaluate(LUCE), pg.evaluate(u), pg.evaluate(BARRA)
    ok(l.startswith('Ogni tronco') and k + 10 < len(l) < k + 90 and .3 < q < .75, 'G9 computer: evidenziato fino a «…%s», barra a %.2f' % (l[-25:], q)); ok(not pg.perr, 'G9 nessun errore di pagina %s' % pg.perr[:2]); ctx.close()
    for nome, L, w, hh, ipad in (('360 px, anatomia', IT, 360, 780, True), ('computer, economia', EN, 1180, 820, False)):
        ctx, pg = apri(L, w, hh, ipad=ipad, sistema=True); aspetta(pg, "() => __dice.some(d => /^(Ora le domande|Now the questions)/.test(d.t))", 20000); dd = pg.evaluate("() => __dice")
        qui = [d for d in dd if '2.2' in d['t'] or '2 punto 2' in d['t'] or 'due punto due' in d['t']] if L is EN else [d for d in dd if 'mostra come i tronchi' in d['t']]
        k = dd.index(qui[0]) if qui else 0; sil = [round(dd[j]['su'] - dd[j - 1]['giu']) for j in (k, k + 1)] if qui else []
        ok(bool(qui) and qui[0]['apre'] and qui[0]['posto'] == 1 and not dd[k + 1]['apre'] and dd[k + 1]['posto'] == 0 and not any(d['muove'] for d in dd) and pg.evaluate("() => __anim") >= 2 and all(850 <= x < 2500 for x in sil), 'G10 voce del sistema, %s: si muove solo nei silenzi (%s ms)' % (nome, sil)); ok(not pg.perr, 'G10 nessun errore di pagina %s' % pg.perr[:2]); ctx.close()
    ctx, pg = apri(IT, 360, 780, altro=(SENZA,)); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); ok(pg.locator('.lz-apre').count() == 1 and not pg.perr, 'G11 senza evidenziatore: la figura si apre, 0 errori %s' % pg.perr[:2]); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => document.querySelector('[data-az=ascolta]').click()"); aspetta(pg, CHIUSA); ok(pg.locator('.lz-apre, .lz-posto').count() == 0, 'G12 voce spenta: figura tolta'); ctx.close()
    ctx, pg = apri(IT, 360, 780, sistema=True, mute=True); aspetta(pg, "() => __dice.length > 0", 15000); q = pg.evaluate("() => __dice[0].su - __attesa"); ok(1900 < q < 4000, 'G13 miniature che non arrivano: la lettura parte lo stesso dopo %.0f ms' % q); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
