"""24/12/2026: figura aperta dalla voce con lo sfondo scurito.
- T1 mentre cresce e mentre rientra il riquadro non copre mai le parole della frase (prima nasceva sopra «Figura 2.1», proprio mentre la voce lo dice);
- T2 sotto lo sfondo scurito ogni tasto risponde al primo tocco: Pausa, frecce, barra, «Chiedi a Wind», altoparlante, Chiudi;
- T3 un tocco sullo sfondo, dove non c'è un tasto, chiude la figura e non fa partire altro (N49, 24/12: prima non faceva niente);
- T4 schermo bloccato (o telefonata) a figura aperta: figura chiusa, sfondo normale, «Riprendi» sullo stesso paragrafo, niente riparte da sé (voce_sospesa.py ha gli altri casi).
- T5 iPhone (24/12, video e prova dell'utente): Safari applicava lo scorrimento due volte, la pagina finiva in fondo e la figura si toglieva subito. Con la differenza riapplicata al
  fotogramma dopo la pagina torna al suo posto e la figura resta; se intanto c'è un dito che scorre, vince il dito.
Tocchi veri (touchscreen), voce simulata come in figura_voce.py. Uso: python3 test/figura_voce_tocchi.py"""
import os, textwrap
from comune import attesa
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
A = "service_workers='block',"; APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')]); assert APRI.count(A) == 1; APRI = APRI.replace(A, A + ' has_touch=True,')
# a ogni istante del movimento (il testo che scivola, poi il riquadro): di quanti px il riquadro visibile sale sopra il fondo della frase (o del nome della figura)
COPRE = """() => { const el = document.querySelector('.lz-apre'), an = [el, ...document.querySelectorAll('.lz, .lz *')].flatMap(e => e.getAnimations()).filter(a => a.effect.getTiming().iterations !== Infinity); an.forEach(a => a.pause());
  const f = () => Math.max(...[...CSS.highlights.get('lz-detto')].map(r => r.getBoundingClientRect().bottom), document.querySelector('.lz-rim').getBoundingClientRect().bottom), fine = Math.max(...an.map(a => a.effect.getComputedTiming().endTime));
  let max = -99, viste = 0; for (let t = 0; t < fine; t += 10) { an.forEach(a => { a.currentTime = Math.min(t, a.effect.getComputedTiming().endTime - 1); }); if (+getComputedStyle(el).opacity) { viste++; max = Math.max(max, f() - el.getBoundingClientRect().top); } } an.forEach(a => a.finish()); return [viste, Math.round(max)]; }"""
COSA = "() => [__s.letture.length, document.querySelector('.lz-voce-n').textContent, document.querySelector('[data-az=pausa]')?.textContent, document.querySelectorAll('dialog[open], .foglio-sfondo').length, document.activeElement?.tagName, !!document.querySelector('.lz-apre')]"
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def aperta(L, w, hh):
        ctx, pg = apri(L, w, hh); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); return ctx, pg
    for L, w, hh in ((IT, 360, 780), (IT, 414, 800), (EN, 820, 1180), (EN, 1180, 740)):
        ctx, pg = aperta(L, w, hh); x = pg.evaluate(COPRE); ok(x[0] > 15 and x[1] <= 0, 'T1 %d×%d, cresce: mai sopra le parole (%s)' % (w, hh, x))
        aspetta(pg, FERME); pg.evaluate("() => FiguraVoce.chiudi(true)"); x = pg.evaluate(COPRE); ok(x[0] > 15 and x[1] <= 0, 'T1 %d×%d, rientra: mai sopra le parole (%s)' % (w, hh, x)); ctx.close()
    CASI = {'Pausa': ("document.querySelector('[data-az=pausa]')", "p => document.querySelector('[data-az=pausa]').textContent !== p[2]"),
      'paragrafo dopo': ("document.querySelector('[data-az=avanti]')", "p => __s.letture.length > p[0]"), 'paragrafo prima': ("document.querySelector('[data-az=indietro]')", "p => __s.letture.length > p[0]"),
      'barra': ("document.querySelector('.lz-traccia').lastElementChild", "p => __s.letture.length > p[0]"), 'Chiedi a Wind': ("document.querySelector('.lz input, .lz textarea')", "() => /INPUT|TEXTAREA/.test(document.activeElement.tagName)"),
      'altoparlante': ("document.querySelector('[data-az=ascolta]')", "() => document.querySelector('[data-az=ascolta]').getAttribute('aria-pressed') === 'false'"),
      'Chiudi': ("[...document.querySelectorAll('dialog button')].find(b => b.textContent.trim() === 'Chiudi')", "() => !document.querySelector('.lz-testo')")}
    for w, hh in ((414, 800), (1180, 740)):
        for nome, (el, fatto) in CASI.items():
            ctx, pg = aperta(IT, w, hh); aspetta(pg, FERME); p = pg.evaluate(COSA); r = pg.evaluate("() => { const r = (%s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }" % el); pg.touchscreen.tap(*r)
            try: aspetta(pg, '() => (%s)(%s)' % (fatto, json.dumps(p)), 4000); si = True
            except Exception: si = False
            ok(si and not pg.perr, 'T2 %d×%d, «%s» risponde al primo tocco %s' % (w, hh, nome, '' if si else pg.evaluate(COSA))); ctx.close()
        ctx, pg = aperta(IT, w, hh); aspetta(pg, FERME); p = pg.evaluate(COSA)
        # a meno di 24 px da un tasto il browser dà il tocco al tasto (il dito è largo): lì si parla di T2
        punti = pg.evaluate("""() => { const T = 'button, a, input, textarea, [role=slider], [role=button], label, summary, .lz-rim, .lz-apre', rr = [...document.querySelectorAll(T)].map(e => e.getBoundingClientRect()).filter(r => r.width), out = [];
          for (let y = 6; y < innerHeight; y += 14) for (let x = 6; x < innerWidth; x += 34) if (!rr.some(r => x > r.left - 24 && x < r.right + 24 && y > r.top - 24 && y < r.bottom + 24)) out.push([x, y]); return out; }""")
        pg.touchscreen.tap(*punti[len(punti) // 2]); y = pg.evaluate(COSA)
        for q in punti[::max(1, len(punti) // 25)]: pg.touchscreen.tap(*q)
        x = pg.evaluate(COSA); x[4] = y[4] = p[4]; ok(len(punti) > 25 and p[5] and x == y == p[:5] + [False] and not pg.perr, 'T3 %d×%d: %d punti dello sfondo, la figura si chiude e niente parte (%s → %s)' % (w, hh, len(punti), p, x)); ctx.close()
    ctx, pg = apri(IT, 414, 800, sistema=True); pg.evaluate("() => { __lento = 3000; const s = speechSynthesis, v = s.speak; s.speak = u => { v(u); window.__u = u; }; }"); aspetta(pg, APERTA, 30000); aspetta(pg, "() => speechSynthesis.speaking"); n = pg.evaluate("() => __dice.length")
    pg.evaluate("() => { __u.onend = __u.onerror = null; speechSynthesis.cancel(); }")   # WebKit svuota la coda senza dire niente
    chiusa = attesa(aspetta, pg, CHIUSA, 5000)
    pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 1500")); x = pg.evaluate("() => [document.querySelector('.lz-voce-n').textContent, document.querySelector('[data-az=pausa]').textContent, document.querySelectorAll('.lz-apre, .lz-velo, .lz-rim[aria-label*=chiudi]').length, __dice.length]"); ok(chiusa and x == ['Paragrafo 2 di 3', 'Riprendi', 0, n] and not pg.perr, 'T4 schermo bloccato a figura aperta: %s, frasi %d %s' % (x, n, pg.perr[:1])); ctx.close()
    # T5: qualunque sia il modo di scorrere, un fotogramma dopo la stessa differenza un'altra volta
    DOPPIO = "dito => { const v = FiguraVoce.apri, sc = () => [...document.querySelectorAll('dialog, dialog *')].find(e => e.scrollHeight > e.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(e).overflowY)); FiguraVoce.apri = (...x) => { const e = sc(), a = e.scrollTop; v(...x); const b = e.scrollTop; window.__salto = [a, b]; if (dito) document.dispatchEvent(new Event('touchmove', { bubbles: true })); requestAnimationFrame(() => { e.scrollTop += b - a; __salto.push(e.scrollTop); }); }; window.__su = () => sc().scrollTop; }"
    for L, w, hh in ((IT, 414, 720), (EN, 360, 640)):
        for dito in (False, True):
            ctx, pg = apri(L, w, hh); pg.evaluate(DOPPIO, dito); avanti_fino(pg, 'p1.1'); aspetta(pg, "() => window.__salto?.length === 3"); pg.wait_for_function("t => performance.now() > t", arg=pg.evaluate("() => performance.now() + 700"))
            x = pg.evaluate("() => [...__salto, __su(), document.querySelectorAll('.lz-apre').length]"); giusto = x[4] == 0 if dito else abs(x[3] - x[1]) < 2 and x[4] == 1
            ok(x[2] - x[1] > 24 and giusto and not pg.perr, 'T5 %d×%d, scorrimento doppio%s: da %d a %d, poi %d → resta a %d, figure %d %s' % (w, hh, ' col dito che scorre' if dito else '', *x, pg.perr[:1])); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
