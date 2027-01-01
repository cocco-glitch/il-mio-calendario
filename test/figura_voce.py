"""23/12/2026 (utente, iPad: «quando Wind parla della Figura 2.1 si apra da sé»): la figura nominata si apre dalle sue parole mentre la voce ne parla.
N85 (31/12, utente): la figura è grande, sopra la lezione sfocata; sotto c'è la frase che si sente, una alla volta; la barra di Wind resta nitida e si tocca; la pagina non si sposta più.
- G1 il paragrafo va alla voce diviso prima della figura, con 900 ms di silenzio prima e dopo, poi una frase alla volta con 500 ms in mezzo; gli altri paragrafi restano interi;
- G2 figura tagliata o fuori schermo: nel silenzio cresce dalle parole; sotto si legge la frase che si sente, la barra di Wind non è coperta e «Pausa» risponde; le righe non si spostano e il nome dice «chiudi la figura» (`posto`);
- G20 alla frase dopo cambia solo il testo sotto, nel silenzio: figura e tasti non si muovono di un pixel;
- G3 iPad: mentre la voce parla con la figura aperta la pagina sta ferma;
- G4 finito il paragrafo rientra; con due figure nello stesso paragrafo ce n'è sempre una sola;
- G5 pausa: resta; paragrafo dopo e chiusura: si toglie; tocco: si apre il visore grande e resta;
- G6 schermo con posto per tutto: si apre lo stesso (24/12, video dell'utente: col solo bordo sembrava che non si aprisse); dietro la lezione è sfocata, la frase sta sotto la figura;
- G7 scorrimento con la rotella o con la tastiera: la figura si toglie e non torna alla frase dopo («Per frase»);
- G8 «riduci movimento»: la figura c'è, nessuna animazione;
- G9 computer: l'evidenziatore parola per parola continua nel pezzo della figura, non ricomincia dall'inizio del paragrafo; la barra pure;
- G10 voce del sistema: la figura cresce e rientra nel silenzio fra due frasi, mai mentre la voce parla;
- G11 browser senza evidenziatore (CSS Highlight): la figura si apre lo stesso, 0 errori;
- G14 il paragrafo apre la SUA figura: «Tabella 2.1» non apre la Figura 2.1, «Figure 12.1» non apre la 2.1;
- G15 pausa premuta nel silenzio, mentre la figura si apre: la voce non riparte e niente si muove finché non si riprende; poi la figura si apre. Due voci;
- G16 «Avanti» con la figura aperta, o con i ritagli ancora in arrivo: nessuna figura del concetto prima resta a schermo;
- G17 telefono in orizzontale: mai un riquadro senza posto per l'immagine; telefono girato a figura aperta: si toglie e, alla frase dopo, le misure sono quelle nuove;
- G18 «Figura 3b» senza una 3b nel libro: voce e tocco aprono la stessa Figura 3, e il nome toccato a figura aperta la chiude;
- G19 figura nell'ultimo paragrafo, senza altre righe dopo: finita la voce rientra. Due voci;
- G13 ritagli lenti: la lettura le aspetta al massimo 2 secondi, poi parte lo stesso senza figura;
- G12 voce spenta con la figura aperta: si toglie e il nome dice di nuovo «apri la figura».
Italiano e inglese, due materie. Simulati: window.claude (lezione e voce) da test/lezione_lettore.py, PDF da test/lezione_figure.py, iPad come in test/lezione_ferma.py.
Che la voce vera non si tagli si prova solo su un iPad."""
import os, re
QUI = os.path.dirname(os.path.abspath(__file__)); leggi = lambda n: open(os.path.join(QUI, n), encoding='utf8').read(); src = leggi('lezione_lettore.py')
exec(compile(src[src.index('import json'):src.index('with sync_playwright()')], 'lezione_lettore.py', 'exec'))
f = leggi('lezione_ferma.py'); exec(compile(f[f.index('IPAD = '):f.index('ns = {}')], 'lezione_ferma.py', 'exec'))
exec(compile(f[f.index('LIBRO_FIG = '):f.index('# apre la figura')], 'lezione_ferma.py', 'exec'))
ns = {}; exec(re.search(r"^def pdf\(.*?(?=^SAMPLE = )", leggi('lezione_figure.py'), re.S | re.M).group(0).replace("('Figura', 'Table')", "('Figur', 'Tab')"), ns)
IT = dict(pag=[['Il plesso brachiale'], ['I tronchi si dividono e formano i fasci attorno all arteria.', 'Figura 2.1 I tronchi diventano fasci', 'Il nervo mediano nasce da due fasci.'], ['Il braccio']], tx=
  "I tronchi del plesso si dividono e poi si riuniscono in modo diverso [p. 42].\n\nOgni tronco dà due rami, uno davanti e uno dietro. La Figura 2.1 mostra come i tronchi diventano fasci attorno all'arteria. Il fascio che sta dietro raccoglie tutti i rami posteriori [p. 42].\n\nIl nervo mediano nasce invece da due fasci diversi [p. 42].", nome='Anatomia')
EN = dict(pag=[['Demand'], ['When price rises buyers purchase less of the good.', 'Figure 2.1 The demand curve slopes down'], ['When price rises producers offer more of the good.', 'Figure 2.2 The supply curve slopes up']], tx=
  "Quando il prezzo sale, chi compra di solito ne prende di meno [p. 42].\n\nLe due curve raccontano due punti di vista diversi. La Figure 2.1 scende, perché a prezzi alti si compra di meno del bene. La Figure 2.2 invece sale, perché a prezzi alti conviene produrre di più [p. 43].\n\nIl punto in cui si incrociano è l'equilibrio del mercato [p. 42].", nome='Economia')
PRIMA = dict(IT, tx=IT['tx'].replace('Ogni tronco dà due rami, uno davanti e uno dietro. ', ''))
RISP = """tx => { const u = window.claude.use; window.claude.use = async c => c !== 'sample' ? u(c) : async (t, o) => ({ text: t.map(x => x.content).join('').includes('domande di verifica')
  ? JSON.stringify({ domande: [], perche: { q: 'Perché?', attesa: 'Perché sì [p. 42].' } }) : tx, modelTierApplied: o.modelTier, modelApplied: null }); }"""
STATO = """() => { const R = e => { const x = e.getBoundingClientRect(); return { a: Math.round(x.top), b: Math.round(x.bottom), s: Math.round(x.left), d: Math.round(x.right) }; }, el = document.querySelectorAll('.lz-apre'), hl = [...(CSS.highlights.get('lz-detto') || [])][0];
  const copre = (x, y) => x.a < y.b - 1 && y.a < x.b - 1 && x.s < y.d - 1 && y.s < x.d - 1, bar = document.querySelector('.lz-voce') , pp = [...document.querySelectorAll('.lz-testo p')];
  const dice = el[0]?.querySelector('.lz-dice > p:not([hidden])'), q = document.querySelector('.lz-voce [data-az=pausa]').getBoundingClientRect(), piana = t => t.replace(/\\s+/g, ' ').trim();
  return { n: el.length, frase: dice ? piana(dice.textContent) : '', legge: !el[0] || !!dice && R(dice).b > R(dice).a && R(dice).a >= R(el[0].querySelector('img')).b && R(el[0]).b >= Math.min(R(dice).b, R(el[0].querySelector('.lz-dice')).b), pausa: !!document.elementFromPoint(q.x + q.width / 2, q.y + q.height / 2)?.closest('[data-az=pausa]'), copreBarra: !!el[0] && copre(R(el[0]), R(bar)), 
    dentro: !el[0] || R(el[0]).b <= innerHeight && R(el[0]).a >= 0, dida: el[0]?.querySelector('.lz-dida').textContent.slice(0, 10), posto: document.querySelectorAll('.lz-rim[aria-label*=chiudi]').length, bordo: document.querySelectorAll('.lz-accesa').length, veli: document.querySelectorAll('.lz-velo').length, misure: el[0] && [el[0], ...el[0].querySelectorAll('img, .lz-dice, .lz-tasti button')].map(e => Object.values(R(e))).flat().join(),
    distanza: Math.round((pp[2] || pp[1]).getBoundingClientRect().bottom - pp[1].getBoundingClientRect().top), cima: Math.round(pp[1].getBoundingClientRect().top), visore: !!document.querySelector('.fig-zoom'), ora: pp.findIndex(p => p.classList.contains('ora')) }; }"""
TASTO = "t => [...document.querySelectorAll('.lz-voce button')].find(b => b.textContent === t).click()"   # il clic di Playwright fa scorrere la pagina, un dito no
CONTA = "() => { window.__anim = 0; const a = Element.prototype.animate; Element.prototype.animate = function (...x) { if (this.closest('.lz-apre')) __anim++; return a.apply(this, x); }; }"
VS = leggi('lezione_ascolta.py'); exec(compile(VS[VS.index('VOCE = '):VS.index('})()"""', VS.index('VOCE = ')) + 7], 'lezione_ascolta.py', 'exec'))
# quando comincia e finisce ogni frase detta dal sistema, e com'è la figura in quel momento
DICE = """(() => { window.__dice = []; window.__lento = 150; const s = speechSynthesis, v = s.speak; s.speak = u => { const e = document.querySelector('.lz-apre'), r = { t: u.text, su: performance.now(), apre: !!e, posto: document.querySelectorAll('.lz-rim[aria-label*=chiudi]').length,
  muove: !!e && [e, ...e.children].some(x => x.getAnimations().some(a => a.playState === 'running')) }, f = u.onend; __dice.push(r); u.onend = () => { r.giu = performance.now(); f && f(); }; v(u); }; })()"""
SENZA = "delete window.Highlight; delete CSS.highlights;"
SILENZIO = "() => __pos(60000)"   # fine della riga: la posizione tace e dopo 180 ms si passa avanti nel silenzio
with sync_playwright() as pw:
    b = pw.chromium.launch()
    def apri(L, w, hh, ipad=True, frasi=False, ridotto=False, altro=(), sistema=False, mute=False, due=False, lente=False):
        ctx = b.new_context(viewport={'width': w, 'height': hh}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce' if ridotto else 'no-preference')
        for x in ([IPAD] if ipad else []) + [SAMPLE] + ([VOCE, DICE] if sistema else [TTS]) + ['(%s)(%s)' % (RISP, json.dumps(L['tx'])), MASCOTTE_SPENTA] + (["localStorage.setItem('imc-voce-frasi', '1')"] if frasi else []) + list(altro): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); pg.evaluate(CONTA)
        if mute: pg.evaluate("async () => { await caricaFigure(); FigureLibro.pronte = () => { window.__attesa = performance.now(); return new Promise(() => {}); }; }")
        if lente: pg.evaluate("async () => { await caricaFigure(); const v = PaginaLibro.conDida; window.__chieste = 0; const a = new Promise(ok => { window.__via = ok; }); FigureLibro.perClaude = async () => ({ img: [], nota: '' }); const m = FigureLibro.metti; FigureLibro.metti = (...x) => { PaginaLibro.conDida = async (...y) => { __chieste++; await a; return v(...y); }; return m(...x); }; }")
        pg.evaluate(LIBRO_FIG.replace("'Anatomia'", json.dumps(L['nome'])).replace('[2], {', '[2, 3], {').replace("concetti: ['fasci e figura']", "concetti: ['fasci e figura', 'secondo concetto']" if due else "concetti: ['fasci e figura']"), [['\n'.join(r) for r in L['pag']], ns['pdf'](L['pag'])])
        if sistema: return ctx, pg
        pg.wait_for_selector('.lz-testo .lz-rim', timeout=20000)
        aspetta(pg, "() => __s.sb > 0"); pg.evaluate("() => __accendi()"); aspetta(pg, "() => __s.letture.length === 1 && __tts.active()")
        return ctx, pg
    def avanti_fino(pg, id):
        """Porta la voce all'inizio della riga prima di `id`, poi al silenzio che la precede."""
        rr = [r['id'] for r in pg.evaluate("() => __s.letture.at(-1).r")]
        for _ in range(rr.index(id) - 1): pg.evaluate("() => __passo()")
        aspetta(pg, FERME); pg.evaluate(SILENZIO)
    APERTA = "() => !!document.querySelector('.lz-apre')"; CHIUSA = "() => !document.querySelector('.lz-apre, .lz-rim[aria-label*=chiudi], .lz-accesa, .lz-velo')"
    for nome, L, w, hh in (('360 px, anatomia', IT, 360, 780), ('iPad orizzontale, economia', EN, 1180, 820)):
        ctx, pg = apri(L, w, hh); rr = [(r['id'], r.get('gapBeforeMs')) for r in pg.evaluate("() => __s.letture[0].r")]; prima = pg.evaluate(STATO)
        atteso = [('t', None), ('p0', 600), ('p1', 600), ('p1.1', 900), ('p1.2', 900 if L is EN else 500)] + [('p2', 900)]
        ok(rr == atteso and not any('fig' in r for r in pg.evaluate("() => __s.letture[0].r")), 'G1 %s: righe e silenzi (%s)' % (nome, rr))
        avanti_fino(pg, 'p1.1')
        if L is EN:   # la prima delle due si vede già tutta, la seconda è sotto il bordo dello schermo
            aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(STATO); ok(x['n'] == x['veli'] == 1 and x['bordo'] == 0 and x['dida'].endswith('2.1'), 'G4 %s: prima figura, si apre (%s)' % (nome, x)); aspetta(pg, FERME); pg.evaluate(SILENZIO)
        aspetta(pg, APERTA); n = pg.evaluate("() => __anim"); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(STATO)
        ok(x['n'] == 1 and n > 0 and x['dentro'] and not x['copreBarra'] and x['legge'] and x['pausa'] and x['frase'].startswith('La Figure 2.2 invece' if L is EN else 'La Figura 2.1 mostra') and x['posto'] == 1 and x['bordo'] == 0 and x['veli'] == 1 and x['distanza'] == prima['distanza'] and x['dida'].endswith('2.2' if L is EN else '2.1'), 'G2 %s: cresce, sotto si legge la frase, la barra si tocca e le righe non si spostano (%s)' % (nome, x))
        m = pg.evaluate(MISURA); ok(m['cambi'] == 0 and m['hl'] == 0 and m['anim'] == 0, 'G3 %s: pagina ferma con la figura aperta (%s)' % (nome, m))
        if L is IT:   # G20: la frase dopo parla ancora della figura
            pg.evaluate(SILENZIO); aspetta(pg, "() => document.querySelector('.lz-dice > p')?.textContent.startsWith('Il fascio')"); y = pg.evaluate(STATO); ok(y['misure'] == x['misure'] and y['legge'] and y['n'] == 1 and pg.evaluate('() => __anim') == n and y['frase'].endswith('p. 42.') and 'La Figura' not in y['frase'], 'G20 %s: cambia solo la frase, il resto è fermo (%s)' % (nome, y['frase'])); pg.evaluate('() => __passo()'); aspetta(pg, FERME)
        pg.evaluate(SILENZIO); aspetta(pg, CHIUSA); x = pg.evaluate(STATO); ok(x['ora'] == 2 and x['distanza'] == prima['distanza'], 'G4 %s: finito il paragrafo rientra (%s)' % (nome, x))
        ok(not pg.perr, 'G4 %s: nessun errore di pagina %s' % (nome, pg.perr[:2])); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()")
    aspetta(pg, FERME); pg.evaluate(TASTO, 'Pausa'); aspetta(pg, "() => __s.ev.includes('pause')"); x = pg.evaluate(STATO); ok(x['n'] == 1 and x['legge'] and x['pausa'], 'G5 in pausa la figura resta (%s)' % x)
    pg.evaluate(TASTO, 'Riprendi'); aspetta(pg, "() => __s.ev.includes('resume')"); pg.locator('.lz-foto').click(); pg.wait_for_selector('.fig-zoom img'); x = pg.evaluate(STATO)
    ok(x['visore'] and x['n'] == 0 and x['posto'] == 0, 'G5 toccata: si apre il visore grande (%s)' % x); pg.evaluate("() => { __passo(); __passo(); }"); aspetta(pg, "() => document.querySelectorAll('.lz-testo p')[2].classList.contains('ora')")
    ok(pg.evaluate(STATO)['visore'], 'G5 il visore resta anche al paragrafo dopo'); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.locator('.lz-voce [data-az=avanti]').click(); aspetta(pg, CHIUSA)
    ok(pg.evaluate("() => __s.letture.length") == 2, 'G5 paragrafo dopo: figura tolta, lettura ripartita'); ctx.close()
    ctx, pg = apri(IT, 820, 1180); p = pg.evaluate(STATO); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); aspetta(pg, FERME); x = pg.evaluate(STATO)
    ok(x['n'] == x['veli'] == x['posto'] == 1 and x['bordo'] == 0 and x['legge'] and x['pausa'] and x['dentro'] and not x['copreBarra'], 'G6 c è posto per tutto: si apre, sotto c è la frase (%s)' % x); pg.evaluate("() => { __passo(); __passo(); }"); pg.evaluate(SILENZIO); aspetta(pg, CHIUSA); ctx.close()
    ctx, pg = apri(IT, 360, 780, frasi=True); rr = [r['id'] for r in pg.evaluate("() => __s.letture[0].r")]; avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); pg.mouse.move(180, 300); pg.mouse.wheel(0, -120); aspetta(pg, CHIUSA)
    pg.evaluate("() => __passo()"); aspetta(pg, "() => [...CSS.highlights.get('lz-detto')][0].toString().startsWith('Il fascio')"); x = pg.evaluate(STATO); ok('p1.2' in rr and x['n'] == 0 and x['posto'] == 0, 'G7 scorrimento a mano: tolta e non torna alla frase dopo (%s)' % x); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); pg.evaluate("() => { const z = document.querySelector('.lz-testo'); z.tabIndex = -1; z.focus({ preventScroll: true }); }"); pg.keyboard.press('PageDown'); aspetta(pg, CHIUSA)   # N85: la pagina non è più stata spostata dall'app, quindi in su non c'è niente
    ok(pg.evaluate(STATO)['n'] == 0, 'G7 tastiera: tolta'); ctx.close()
    # la figura nominata nella prima frase del paragrafo: lo scorrimento dell'app verso il paragrafo non la chiude
    ctx, pg = apri(PRIMA, 360, 780); rr = [(r['id'], r.get('gapBeforeMs')) for r in pg.evaluate("() => __s.letture[0].r")]; avanti_fino(pg, 'p1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(STATO)
    ok(rr[2:4] == [('p1', 900), ('p1.1', 500)] and len(rr) == 5 and x['n'] == 1 and x['legge'] and not x['copreBarra'], 'G2 nominata nella prima frase (%s, %s)' % (rr, x)); ctx.close()
    ctx, pg = apri(IT, 360, 780, ridotto=True); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); x = pg.evaluate(STATO); n = pg.evaluate("() => __anim"); ok(x['n'] == 1 and n == 0, 'G8 riduci movimento: figura aperta, %d animazioni' % n); ctx.close()
    # computer: prima della figura l'evidenziatore sta nella prima frase, con la figura parte da lì in avanti e non ricomincia dal paragrafo
    LUCE = "() => ([...(CSS.highlights.get('lz-detto') || [])][0] || '').toString()"; BARRA = "() => +(document.querySelector('.lz-traccia .ora i').style.transform.match(/[\\d.]+/) || [0])[0]"
    ctx, pg = apri(IT, 1180, 820, ipad=False); avanti_fino(pg, 'p1.1'); pg.evaluate("() => __passo()"); u = "() => document.querySelectorAll('.lz-testo p')[1].textContent.indexOf('La Figura 2.1')"; aspetta(pg, "() => /La Figura 2\\.1 mostra come/.test([...(CSS.highlights.get('lz-detto') || [])][0]?.toString())")
    pg.evaluate("() => __pos(1200)"); aspetta(pg, "() => +(document.querySelector('.lz-traccia .ora i').style.transform.match(/[\\d.]+/) || [0])[0] > .3"); l, k, q = pg.evaluate(LUCE), pg.evaluate(u), pg.evaluate(BARRA)
    ok(l.startswith('Ogni tronco') and k + 10 < len(l) < k + 90 and .3 < q < .75, 'G9 computer: evidenziato fino a «…%s», barra a %.2f' % (l[-25:], q)); ok(not pg.perr, 'G9 nessun errore di pagina %s' % pg.perr[:2]); ctx.close()
    for nome, L, w, hh, ipad in (('360 px, anatomia', IT, 360, 780, True), ('computer, economia', EN, 1180, 820, False)):
        ctx, pg = apri(L, w, hh, ipad=ipad, sistema=True); aspetta(pg, "() => document.querySelector('.lz-voce-n')?.textContent === 'Finito'", 20000); dd = pg.evaluate("() => __dice")
        qui = [d for d in dd if '2.2' in d['t'] or '2 punto 2' in d['t'] or 'due punto due' in d['t']] if L is EN else [d for d in dd if 'mostra come i tronchi' in d['t']]
        k = dd.index(qui[0]) if qui else 0; z = k + (1 if L is EN else 2); sil = [round(dd[j]['su'] - dd[j - 1]['giu']) for j in (k, z)] if qui else []; fra = [round(dd[j]['su'] - dd[j - 1]['giu']) for j in range(k + 1, z)]
        ok(bool(qui) and qui[0]['apre'] and qui[0]['posto'] == 1 and all(d['apre'] for d in dd[k:z]) and all(450 <= x < 1500 for x in fra) and not dd[z]['apre'] and dd[z]['posto'] == 0 and not any(d['muove'] for d in dd) and pg.evaluate("() => __anim") >= 2 and all(850 <= x < 2500 for x in sil), 'G10 voce del sistema, %s: si muove solo nei silenzi (%s ms, fra le frasi %s)' % (nome, sil, fra)); ok(not pg.perr, 'G10 nessun errore di pagina %s' % pg.perr[:2]); ctx.close()
    ctx, pg = apri(IT, 360, 780, altro=(SENZA,)); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); ok(pg.locator('.lz-apre').count() == 1 and not pg.perr, 'G11 senza evidenziatore: la figura si apre, 0 errori %s' % pg.perr[:2]); ctx.close()
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => document.querySelector('[data-az=ascolta]').click()"); aspetta(pg, CHIUSA); ok(pg.locator('.lz-apre, .lz-rim[aria-label*=chiudi]').count() == 0, 'G12 voce spenta: figura tolta'); ctx.close()
    ctx, pg = apri(IT, 360, 780, sistema=True, mute=True); aspetta(pg, "() => __dice.length > 0", 15000); q = pg.evaluate("() => __dice[0].su - (window.__attesa ?? NaN)"); ok(1900 < q < 4000, 'G13 ritagli che non arrivano: la lettura parte lo stesso dopo %.0f ms' % q); ctx.close()
    # G15, voce del sistema: pausa appena la figura comincia ad aprirsi (la voce del pezzo non è ancora partita)
    ctx, pg = apri(IT, 360, 780, sistema=True); aspetta(pg, APERTA, 20000); n = pg.evaluate("t => { [...document.querySelectorAll('.lz-voce button')].find(b => b.textContent === t).click(); return __dice.length; }", 'Pausa')
    x = pg.evaluate("async () => { const t = performance.now(); while (performance.now() - t < 1500) await new Promise(requestAnimationFrame); return [__dice.length, document.querySelectorAll('.lz-apre, .lz-rim[aria-label*=chiudi]').length]; }")
    ok(x == [n, 0], 'G15 sistema: in pausa la voce non riparte e la figura è via (%s, prima %d)' % (x, n)); pg.evaluate(TASTO, 'Riprendi'); 
    aspetta(pg, "() => __dice.length > %d && __dice.at(-1).t.includes('mostra come i tronchi')" % n, 15000); x = pg.evaluate("() => { return [!!document.querySelector('.lz-apre'), !!document.querySelector('.lz-accesa')]; }")
    ok(x == [True, False], 'G15 sistema: ripresa, la figura è aperta (%s)' % x)
    ok(not pg.evaluate("() => __dice.some(d => d.muove)") and not pg.perr, 'G15 sistema: ripresa, niente si muove mentre la voce parla %s' % pg.perr[:2]); ctx.close()
    # G15, voce di Claude: pausa prima dei 180 ms con cui si riconosce il silenzio
    ctx, pg = apri(IT, 360, 780); rr = [r['id'] for r in pg.evaluate("() => __s.letture.at(-1).r")]
    for _ in range(rr.index('p1.1') - 1): pg.evaluate("() => __passo()")
    aspetta(pg, FERME); pg.evaluate("t => { __pos(60000); [...document.querySelectorAll('.lz-voce button')].find(b => b.textContent === t).click(); }", 'Pausa')
    x = pg.evaluate("async () => { const t = performance.now(); while (performance.now() - t < 600) await new Promise(requestAnimationFrame); return document.querySelectorAll('.lz-apre, .lz-rim[aria-label*=chiudi]').length; }"); ok(x == 0, 'G15 Claude: in pausa niente si muove (%s)' % x)
    pg.evaluate(TASTO, 'Riprendi'); pg.evaluate("() => __passo()"); aspetta(pg, APERTA); ok(not pg.perr, 'G15 Claude: ripresa, la figura si apre %s' % pg.perr[:2]); ctx.close()
    # G16: due concetti; il secondo non nomina figure
    DUEC = "() => { let gia = 0; const u = window.claude.use; window.claude.use = async c => { const f = await u(c); return c !== 'sample' ? f : async (t, o) => { const r = await f(t, o); if (!r.text.startsWith('{') && gia++) r.text = 'Il nervo mediano nasce da due fasci diversi [p. 42].'; return r; }; }; }"
    for nome, lente in (('figura aperta', False), ('ritagli in arrivo', True)):
        ctx, pg = apri(IT, 360, 780, altro=('(%s)()' % DUEC,), due=True, lente=lente, sistema=lente)
        if lente: aspetta(pg, "() => window.__chieste > 0", 20000)
        else: avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA)
        pg.evaluate("t => [...document.querySelectorAll('.lz-nav button')].find(b => b.textContent === t).click()", 'Avanti'); aspetta(pg, "() => /nasce da due fasci/.test(document.querySelector('.lz-testo').textContent)", 15000)
        if lente: pg.evaluate("() => __via()")
        x = pg.evaluate("async () => { const t = performance.now(); while (performance.now() - t < 800) await new Promise(requestAnimationFrame); return [document.querySelectorAll('.lz-apre, .lz-rim[aria-label*=chiudi], .lz-accesa').length, document.querySelectorAll('.lz-testo > p .lz-rim').length]; }")
        ok(x == [0, 0] and not pg.perr, 'G16 Avanti, %s: niente resta del concetto prima (%s, %s)' % (nome, x, pg.perr[:2])); ctx.close()
    ALTA = "() => { const i = document.querySelector('.lz-apre img'), a = document.querySelector('.lz-apre'); return [!!a, i ? Math.round(i.getBoundingClientRect().height) : null, !a || a.getBoundingClientRect().bottom <= innerHeight + 1 && a.getBoundingClientRect().right <= innerWidth + 1]; }"
    for w, hh, t in ((780, 360, 1), (844, 390, 1), (740, 360, 1.25), (360, 640, 1), (360, 640, 1.25), (360, 780, 1.25)):
        ctx, pg = apri(IT, w, hh); pg.evaluate("s => document.documentElement.style.setProperty('--scala', String(s))", t)
        pg.evaluate("() => { const v = FiguraVoce.apri, su = () => [...document.querySelectorAll('dialog, dialog *')].map(e => e.scrollTop).join(); FiguraVoce.apri = (...x) => { const a = su(); v(...x); window.__ferma = document.querySelector('.lz-apre') ? null : a === su(); }; }"); avanti_fino(pg, 'p1.1'); aspetta(pg, "() => !!document.querySelector('.lz-apre, .lz-accesa')"); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(ALTA); ok(x[0] or pg.evaluate('() => __ferma'), 'G17 %d×%d: %s' % (w, hh, 'riquadro aperto' if x[0] else 'senza posto la pagina resta dov era')); z = pg.evaluate("() => getComputedStyle(document.querySelector('.lz-testo p')).fontSize")
        ok(x[2] and (not x[0] or x[1] >= 100), 'G17 %d×%d, testo %s (%s): immagine alta almeno 100 px, o nessun riquadro (%s)' % (w, hh, t, z, x)); hh < 400 or ok(x[0], 'G17 %d×%d, testo %s: in verticale si apre' % (w, hh, t)); ctx.close()
    ctx, pg = apri(IT, 360, 780, frasi=True); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); pg.set_viewport_size({'width': 780, 'height': 360})
    pg.evaluate("async () => { for (let i = 0; i < 20; i++) await new Promise(requestAnimationFrame); }"); x = pg.evaluate(ALTA); ok(not x[0], 'G17 girato a figura aperta: tolta (%s)' % x); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(ALTA) + [pg.locator('.lz-accesa').count()]; ok(x[2] and (x[0] and x[1] >= 100 or x[3] == 1), 'G17 frase dopo: di nuovo aperta con le misure nuove, o col nome acceso (%s)' % x); ok(not pg.perr, 'G17 nessun errore di pagina %s' % pg.perr[:2]); ctx.close()
    TRE = dict(IT, tx=IT['tx'].replace('Figura 2.1', 'Figura 2.1b')); ctx, pg = apri(TRE, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); x = pg.evaluate("() => document.querySelector('.lz-apre .lz-dida').textContent"); pg.evaluate("() => { const r = document.querySelector('.lz-rim'); r.click(); window.__via = !document.querySelector('.lz-apre'); r.click(); document.querySelector('.lz-foto').click(); }"); pg.wait_for_selector('.fig-zoom img'); y = pg.evaluate("() => document.querySelector('.fig-zoom').getAttribute('aria-label')")
    ok(pg.evaluate('() => __via') and x.startswith(y) and y.startswith('Figura 2.1 '), 'G18 riquadro b senza figura sua: voce e tocco aprono la stessa (%s | %s)' % (x[:30], y[:30])); ctx.close()
    ULT = dict(IT, tx=IT['tx'].rsplit('\n\n', 1)[0])
    for sis in (False, True):
        ctx, pg = apri(ULT, 360, 780, sistema=sis)
        if sis: aspetta(pg, "() => __dice.some(d => d.apre)", 20000); aspetta(pg, "() => __dice.at(-1).giu && !speechSynthesis.speaking", 15000)
        else:
            rr = [r['id'] for r in pg.evaluate("() => __s.letture[0].r")]; ok(rr[-2:] == ['p1.1', 'p1.2'], 'G19 la figura è nelle ultime righe (%s)' % rr); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => { __passo(); __passo(); __passo(); }")
        aspetta(pg, CHIUSA); ok(not pg.perr, 'G19 ultimo paragrafo, %s: rientra (%s)' % ('sistema' if sis else 'Claude', pg.perr[:2])); ctx.close()
    # tre nomi che finiscono con lo stesso numero, uno per paragrafo: quale didascalia si accende o si apre per ognuno
    SUA = """() => { const pp = [...document.querySelectorAll('.lz-testo > p')]; return pp.map(p => { const z = FiguraVoce.pezzi(p, [p.textContent], false).find(x => x.fig); if (!z) return null; FiguraVoce.apri(z.fig, [(r => (r.selectNodeContents(p), r))(document.createRange())], false);
      const d = (document.querySelector('.lz-apre') ? document.querySelector('.lz-apre .lz-dida') : document.querySelector('.lz-accesa').fig.d).textContent; FiguraVoce.chiudi(); return d.replace(/ p\\. .*$/, ''); }); }"""
    DUE = dict(IT, pag=[IT['pag'][0], ['I tronchi diventano fasci.', 'Figura 2.1 I tronchi diventano fasci'], ['Dai fasci di questa figura nascono i nervi del braccio.', 'Tabella 2.1 I nervi del braccio']], tx="Il testo parla dei fasci: li mostra la Figura 2.1 [p. 42].\n\nI nervi del braccio stanno nella Tabella 2.1 [p. 43].")
    DOD = dict(EN, pag=[EN['pag'][0], ['When price rises buyers purchase less.', 'Figure 2.1 The demand curve slopes down'], ['When price rises producers offer more.', 'Figure 12.1 The supply curve slopes up']], tx="Chi compra prende di meno, come mostra la Figure 2.1 [p. 42].\n\nChi vende offre di più, come mostra la Figure 12.1 [p. 43].")
    NUM = lambda L, a, x, b_, y: json.loads(json.dumps(L).replace(b_, '@@').replace(a, x).replace('@@', y))
    for nome, L, att in (('IT, figura e tabella', DUE, ['Figura 2.1 I tronchi diventano fasci', 'Tabella 2.1 I nervi del braccio']), ('EN, 3 e 13', NUM(DOD, '2.1', '3', '12.1', '13'), ['Figure 3 The demand curve slopes down', 'Figure 13 The supply curve slopes up']), ('EN, 1 e 11', NUM(DOD, '2.1', '1', '12.1', '11'), ['Figure 1 The demand curve slopes down', 'Figure 11 The supply curve slopes up']), ('EN, 2.1 e 12.1', DOD, ['Figure 2.1 The demand curve slopes down', 'Figure 12.1 The supply curve slopes up'])):
        for verso in (1, -1):   # anche con le pagine scambiate: la prima figura non deve vincere
            M = dict(L, pag=[L['pag'][0]] + L['pag'][1:][::verso], tx='\n\n'.join(L['tx'].split('\n\n')[::verso])); ctx, pg = apri(M, 360, 780); aspetta(pg, "() => document.querySelectorAll('.lz-testo .lz-rim').length === 2"); x = pg.evaluate(SUA)
            ok(x == att[::verso], 'G14 %s%s: ognuno la sua (%s)' % (nome, '' if verso > 0 else ', al contrario', x)); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
