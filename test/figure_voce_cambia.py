"""24/12/2026: la figura che si apre da sé quando qualcosa cambia a metà (voci 5.8, 5.9, 5.10 e 6.7 di SISTEMA-FIGURE.md).
- A la voce di Claude arriva mentre legge quella del sistema con la figura aperta: niente si muove e niente parla in due; acceso l'audio, Claude riprende dal paragrafo della figura, la voce del
  sistema tace e la figura è una sola. Anche se l'audio si accende mentre la figura sta crescendo;
- B lezione chiusa con la figura aperta (tasto, o Esc due volte: la prima chiude la figura), o mentre cresce: voce ferma, niente resta a schermo, niente errori; riaperta, la lezione è pulita e la figura si apre di nuovo. Le due voci;
- C velocità cambiata con la figura aperta: con Claude la figura resta e la lettura non ricomincia; con la voce del sistema riparte il paragrafo e niente si muove mentre parla.
- D la stessa lezione, scritta in Claude, aperta nell'app installata (dist/): nome toccabile, visore, figura che si apre con la voce del telefono, chiusura pulita;
  senza il PDF il nome apre il libro alla pagina.
- T dito trascinato sopra la figura aperta: si toglie, la voce continua, alla frase dopo non torna; un tremolio o due dita che ingrandiscono non la tolgono.
Simulati: come in test/figura_voce.py, di cui usa l'impalcatura. Uso: python3 test/figure_voce_cambia.py"""
import os
QUI = os.path.dirname(os.path.abspath(__file__)); _f = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
PROVE = '''
    TARDI = """(() => { const v = window.setTimeout, u = window.claude.use; window.setTimeout = (f, ms, ...x) => v(f, ms === 15000 ? 300 : ms, ...x);
      const a = new Promise(ok => { window.__arriva = () => ok(window.__tts); }); window.claude.use = c => c === 'tts' ? a : u(c); })()"""
    QUANTE = "() => ({ apre: document.querySelectorAll('.lz-apre').length, posto: document.querySelectorAll('.lz-rim[aria-label*=chiudi]').length, bordo: document.querySelectorAll('.lz-accesa').length, sis: speechSynthesis.speaking, claude: !!window.__tts?.active(), letture: window.__s?.letture.length || 0 })"
    def fermi(pg, ms): pg.evaluate("ms => new Promise(ok => { const t = performance.now(), g = () => performance.now() - t < ms ? requestAnimationFrame(g) : ok(); g(); })", ms)
    IN_FIGURA = "() => __dice.length > 0 && __dice.at(-1).t.includes('mostra come i tronchi')"
    una = lambda x: x['apre'] + x['bordo'] == 1 and x['posto'] == x['apre']
    # ---------- A ----------
    for nome, quando in (('a figura aperta', IN_FIGURA), ('mentre cresce', APERTA)):
        ctx, pg = apri(IT, 360, 780, altro=(TTS, TARDI), sistema=True); aspetta(pg, APERTA, 20000); pg.evaluate("() => { __lento = 2500; }"); aspetta(pg, quando, 10000)
        pg.evaluate("() => { __arriva(); }"); aspetta(pg, "() => __s.sb > 0", 10000); x = pg.evaluate(QUANTE); ok(x['letture'] == 0 and not x['claude'] and una(x), 'A %s: Claude è arrivato e tace finché non si accende l audio, la figura resta (%s)' % (nome, x))
        n = pg.evaluate("() => { __accendi(); return __dice.length; }"); aspetta(pg, "() => __s.letture.length > 0", 10000); r = [z['id'] for z in pg.evaluate("() => __s.letture.at(-1).r")]; fermi(pg, 400); x = pg.evaluate(QUANTE)
        ok(r[0] == 'p1' and x['letture'] == 1 and x['claude'] and not x['sis'], 'A %s: acceso l audio legge solo Claude, dal paragrafo della figura (%s, %s)' % (nome, r, x))
        avanti_fino(pg, 'p1.1'); aspetta(pg, "() => !!document.querySelector('.lz-apre, .lz-accesa')"); pg.evaluate("() => __passo()"); aspetta(pg, FERME); x = pg.evaluate(QUANTE)
        ok(una(x) and pg.evaluate("() => __dice.length") == n and not pg.perr, 'A %s: con Claude la figura è una sola e la voce del sistema non dice altro (%s, %s)' % (nome, x, pg.perr[:2])); ctx.close()
    # ---------- B ----------
    CHIUDI = "() => document.querySelector('.lz').closest('dialog').querySelector('.visore-testa button').click()"
    for sis in (False, True):
        for come in ('tasto', 'Esc', 'mentre cresce'):
            ctx, pg = apri(IT, 360, 780, sistema=sis); voce = 'sistema' if sis else 'Claude'
            if not sis: avanti_fino(pg, 'p1.1')
            aspetta(pg, APERTA, 20000)
            if come != 'mentre cresce':
                if sis: pg.evaluate("() => { __lento = 2500; }"); aspetta(pg, IN_FIGURA, 10000)
                else: pg.evaluate("() => __passo()"); aspetta(pg, FERME)
            if come == 'Esc':   # N49: il primo Esc chiude solo la figura
                pg.keyboard.press('Escape'); x = pg.evaluate(QUANTE); ok(x['apre'] == 0 and pg.locator('.lz').count() == 1, 'B %s: il primo Esc chiude la figura, la lezione resta (%s)' % (voce, x)); pg.keyboard.press('Escape')
            else: pg.evaluate(CHIUDI)
            aspetta(pg, "() => !document.querySelector('.lz')"); n = pg.evaluate("() => (window.__dice || []).length + (window.__s?.letture.length || 0)"); fermi(pg, 1300); x = pg.evaluate(QUANTE)
            m = pg.evaluate("() => (window.__dice || []).length + (window.__s?.letture.length || 0)"); ok([x['apre'], x['posto'], x['bordo'], x['sis'], x['claude'], m - n] == [0, 0, 0, False, False, 0] and not pg.perr, 'B %s, %s: niente resta e la voce tace (%s, %s)' % (voce, come, x, pg.perr[:2]))
            pg.evaluate("() => { window.__lento = 150; const l = Lezione.tutte()[0]; Lezione.apri('" + ID + "', [2, 3], { titolo: 'Prova', concetti: ['fasci e figura'] }); }"); aspetta(pg, "() => !!document.querySelector('.lz-testo .lz-rim')", 15000)
            if not sis: aspetta(pg, "() => __tts.active()", 10000); avanti_fino(pg, 'p1.1') if 'p1.1' in [z['id'] for z in pg.evaluate("() => __s.letture.at(-1).r")][1:] else None
            aspetta(pg, "() => !!document.querySelector('.lz-apre, .lz-accesa')", 20000); x = pg.evaluate(QUANTE); ok(una(x) and not pg.perr, 'B %s, %s: riaperta, la figura si apre di nuovo (%s, %s)' % (voce, come, x, pg.perr[:2])); ctx.close()
    # ---------- C ----------
    RITMO = "() => document.querySelector('.lz-voce [data-az=ritmo]').click()"
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); a = pg.evaluate("() => { const r = document.querySelector('.lz-apre').getBoundingClientRect(); return [r.top, r.height]; }"); pg.evaluate(RITMO); fermi(pg, 500)
    z = pg.evaluate("() => { const r = document.querySelector('.lz-apre')?.getBoundingClientRect(); return [r && r.top, r && r.height]; }"); x = pg.evaluate(QUANTE); ok(z == a and x['letture'] == 1 and any(e.startswith('rate:') for e in pg.evaluate("() => __s.ev")) and not pg.perr, 'C Claude: velocità cambiata, la figura non si muove e la lettura continua (%s, %s)' % (x, pg.evaluate("() => __s.ev"))); ctx.close()
    ctx, pg = apri(IT, 360, 780, sistema=True); aspetta(pg, APERTA, 20000); pg.evaluate("() => { __lento = 1200; }"); aspetta(pg, IN_FIGURA, 10000); n = pg.evaluate("() => __dice.length"); pg.evaluate(RITMO)
    aspetta(pg, "() => __dice.length > %d && __dice.at(-1).t.includes('mostra come i tronchi')" % n, 15000); x = pg.evaluate(QUANTE); ok(una(x) and not pg.evaluate("() => __dice.some(d => d.muove)") and not pg.perr, 'C sistema: riparte il paragrafo, la figura è una sola e niente si muove mentre parla (%s, %s)' % (x, pg.perr[:2])); ctx.close()
    # ---------- D ----------
    ctx, pg = apri(IT, 360, 780); lz = pg.evaluate("() => JSON.parse(JSON.stringify(Lezione.tutte()[0]))"); ctx.close()
    srv2, base2 = servi(os.path.join(QUI, '..', 'dist'))
    for pdf_si in (True, False):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        for x in (IPAD, VOCE, DICE, MASCOTTE_SPENTA): ctx.add_init_script(x)
        pg = ctx.new_page(); pg.perr = []; pg.on('pageerror', lambda e: pg.perr.append(str(e))); pg.goto(base2 + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
        pg.evaluate("l => Stato.salva(l)", lz); src_ = LIBRO_FIG if pdf_si else LIBRO_FIG.replace("await PdfCache.conserva('locale-ft', new Uint8Array(pa), 'v1');", ''); assert pdf_si or src_ != LIBRO_FIG
        pg.evaluate(src_.replace('[2], {', '[2, 3], {'), [['\\n'.join(r) for r in IT['pag']], ns['pdf'](IT['pag'])]); aspetta(pg, "() => !!document.querySelector('.lz-rim')", 20000)
        x = pg.evaluate("() => ({ claude: !!window.claude, img: !!document.querySelector('.lz-rim').fig.i, nome: document.querySelector('.lz-rim').ariaLabel, nomi: document.querySelectorAll('.lz-testo > p .lz-rim').length })")
        ok(x == {'claude': False, 'img': pdf_si, 'nome': 'Figura 2.1, ' + ('apri la figura' if pdf_si else 'apri il libro a pagina 42'), 'nomi': 1}, 'D app installata, PDF %s: il nome apre la figura, o il libro (%s)' % ('sì' if pdf_si else 'no', x))
        if pdf_si:
            aspetta(pg, APERTA, 20000); aspetta(pg, IN_FIGURA, 10000); x = pg.evaluate(QUANTE); ok(una(x) and not pg.evaluate("() => __dice.some(d => d.muove)"), 'D con la voce del telefono la figura si apre e niente si muove mentre parla (%s)' % x)
            pg.evaluate("() => { const r = document.querySelector('.lz-rim'); if (!document.querySelector('.lz-apre')) r.click(); document.querySelector('.lz-apre').click(); }"); pg.wait_for_selector('.fig-zoom img'); x = pg.evaluate("() => [document.querySelector('.fig-zoom').getAttribute('aria-label').slice(0, 10), document.querySelector('.fig-zoom img').naturalWidth > 200]"); ok(x == ['Figura 2.1', True], 'D dal nome al visore (%s)' % x); pg.keyboard.press('Escape'); aspetta(pg, "() => !document.querySelector('.fig-zoom') && !!document.querySelector('.lz')")
        else: aspetta(pg, "() => __dice.some(d => d.t.includes('mostra come i tronchi'))", 20000); ok(pg.evaluate("() => document.querySelectorAll('.lz-apre, .lz-accesa').length") == 0, 'D senza PDF la voce legge e nessun riquadro si apre')
        pg.evaluate(CHIUDI); aspetta(pg, "() => !document.querySelector('.lz')"); x = pg.evaluate(QUANTE); ok([x['apre'], x['posto'], x['bordo'], x['sis']] == [0, 0, 0, False] and not pg.perr, 'D chiusa: niente resta (%s, %s)' % (x, pg.perr[:2])); ctx.close()
    # ---------- T: il dito sopra la figura (24/12, visto percorrendo la prova per l'iPad: copre quasi tutto lo schermo e lì lo scorrimento non faceva niente) ----------
    for nome, L, w, hh in (('360 px, anatomia', IT, 360, 780), ('iPad orizzontale, economia', EN, 1180, 820)):
        ctx, pg = apri(L, w, hh, frasi=True); avanti_fino(pg, 'p1.2' if L is EN else 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); d = ctx.new_cdp_session(pg); d.send('Emulation.setTouchEmulationEnabled', {'enabled': True})
        FOTOGRAMMI = "async n => { for (let i = 0; i < n; i++) await new Promise(requestAnimationFrame); }"
        def dito(dy):
            x, y = pg.evaluate("() => { const r = document.querySelector('.lz-apre').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
            for k in range(1, 9): d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y + dy * k / 8}]}); pg.evaluate(FOTOGRAMMI, 1)
            d.send('Input.dispatchTouchEvent', {'type': 'touchCancel', 'touchPoints': []}); pg.evaluate(FOTOGRAMMI, 20)
        x, y = pg.evaluate("() => { const r = document.querySelector('.lz-apre').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); P = lambda *q: [{'x': a, 'y': c, 'id': i} for i, (a, c) in enumerate(q)]
        d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': P((x, y))}); d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': P((x, y), (x + 30, y + 30))})
        for k in range(1, 9): d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': P((x - 6 * k, y - 8 * k), (x + 30 + 6 * k, y + 30 + 8 * k))}); pg.evaluate(FOTOGRAMMI, 1)
        d.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': P((x - 48, y - 64))}); d.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': P((x - 48, y - 110))}); d.send('Input.dispatchTouchEvent', {'type': 'touchCancel', 'touchPoints': []}); pg.evaluate(FOTOGRAMMI, 20)
        x = pg.evaluate(STATO); ok(x['n'] == 1, 'T %s: due dita che si allargano, e poi una sola che si muove, non la tolgono (%s, pagina ingrandita %.1f volte)' % (nome, x['n'], pg.evaluate('() => visualViewport.scale'))); d.send('Emulation.setPageScaleFactor', {'pageScaleFactor': 1}); pg.evaluate(FOTOGRAMMI, 5)
        dito(12); x = pg.evaluate(STATO); ok(x['n'] == 1, 'T %s: un dito che trema (12 px) non la toglie (%s)' % (nome, x['n']))
        dito(-120); x = pg.evaluate(STATO); ok(x['n'] == 0 and x['posto'] == 0 and not x['visore'] and pg.evaluate("() => __tts.active()"), 'T %s: dito sulla figura, si toglie e la voce continua (%s)' % (nome, x))
        q = pg.evaluate("() => [...CSS.highlights.get('lz-detto')][0].toString()"); pg.evaluate("() => __passo()"); pg.wait_for_function("q => [...(CSS.highlights.get('lz-detto') || [])].some(r => r.toString() !== q)", arg=q); pg.evaluate(FOTOGRAMMI, 20); x = pg.evaluate(STATO); ok(x['n'] == 0 and not pg.perr, 'T %s: alla frase dopo non torna (%s) %s' % (nome, x, pg.perr[:1])); ctx.close()
    srv2.shutdown()
    b.close()
'''
import re as _re
ID = _re.search(r"id: '([^']+)'", _re.search(r'^LIBRO_FIG = .*?(?=^\S+ = )', open(os.path.join(QUI, 'lezione_ferma.py'), encoding='utf8').read(), _re.S | _re.M).group(0)).group(1)
_i = _f.index('import os, re'); _j = _f.index("    for nome, L, w, hh in (('360 px, anatomia'")
exec(compile(_f[_i:_j] + PROVE, 'figura_voce+cambia', 'exec'))
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
