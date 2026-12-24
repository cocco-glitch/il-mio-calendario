"""24/12/2026: figura aperta dalla voce con lo sfondo scurito.
- T1 mentre cresce e mentre rientra il riquadro non copre mai le parole della frase (prima nasceva sopra «Figura 2.1», proprio mentre la voce lo dice);
- T2 sotto lo sfondo scurito ogni tasto risponde al primo tocco: Pausa, frecce, barra, «Chiedi a Wind», altoparlante, Chiudi;
- T3 un tocco sullo sfondo, dove non c'è un tasto, non fa partire niente.
Tocchi veri (touchscreen), voce simulata come in figura_voce.py. Uso: python3 test/figura_voce_tocchi.py"""
import os, textwrap
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
A = "service_workers='block',"; APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')]); assert APRI.count(A) == 1; APRI = APRI.replace(A, A + ' has_touch=True,')
# a ogni istante del movimento: di quanti px il riquadro sale sopra il fondo della frase (o del nome della figura)
COPRE = """() => { const el = document.querySelector('.lz-apre'), an = el.getAnimations(); an.forEach(a => a.pause()); const f = Math.max(...[...CSS.highlights.get('lz-detto')].map(r => r.getBoundingClientRect().bottom), document.querySelector('.lz-rim').getBoundingClientRect().bottom);
  let max = -99; for (let t = 0; t < 300; t += 10) { an.forEach(a => { a.currentTime = Math.min(t, a.effect.getTiming().duration - 1); }); max = Math.max(max, f - el.getBoundingClientRect().top); } const n = an.length; an.forEach(a => a.finish()); return [n, Math.round(max)]; }"""
COSA = "() => [__s.letture.length, document.querySelector('.lz-voce-n').textContent, document.querySelector('[data-az=pausa]')?.textContent, document.querySelectorAll('dialog[open], .foglio-sfondo').length, document.activeElement?.tagName, !!document.querySelector('.lz-apre')]"
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def aperta(L, w, hh):
        ctx, pg = apri(L, w, hh); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); return ctx, pg
    for L, w, hh in ((IT, 360, 780), (IT, 414, 800), (EN, 820, 1180), (EN, 1180, 740)):
        ctx, pg = aperta(L, w, hh); x = pg.evaluate(COPRE); ok(x[0] and x[1] <= 0, 'T1 %d×%d, cresce: mai sopra le parole (%s)' % (w, hh, x))
        aspetta(pg, FERME); pg.evaluate("() => FiguraVoce.chiudi(true)"); x = pg.evaluate(COPRE); ok(x[0] and x[1] <= 0, 'T1 %d×%d, rientra: mai sopra le parole (%s)' % (w, hh, x)); ctx.close()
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
        for q in punti[::max(1, len(punti) // 25)]: pg.touchscreen.tap(*q)
        x = pg.evaluate(COSA); x[4] = p[4]; ok(len(punti) > 25 and x == p and not pg.perr, 'T3 %d×%d: %d punti dello sfondo, niente parte (%s → %s)' % (w, hh, len(punti), p, x)); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
