"""24/12/2026 (proposta E, da giudicare dall'utente sulla pagina di prova): quando si apre una figura il testo scivola al suo posto in 300 ms, prima saltava.
Le animazioni si fermano appena create e si portano a mano a 0, 100, 200, 299, 300 e 600 ms: niente misure a tempo.
- S1 Wind apre: al primo istante ogni riga è dov'era prima (nessuno scatto), sale sempre nello stesso verso, a 300 ms è nella posizione assoluta; si muove solo `transform`; la barra di Wind resta sopra;
- S2 il riquadro non si vede finché il testo viaggia: non copre parole;
- S3 un tocco, «Avanti» o la chiusura finiscono subito il movimento: le righe sono già al loro posto e niente resta in corso;
- S4 «riduci movimento», o tocco dello studente mentre Wind legge: nessuna animazione, posizione finale subito; tocco a voce spenta: scivola;
- S5 voce del sistema: a ogni frase detta niente si sta muovendo.
- S6 (difetto visto da B, 390×780) aperta la figura nessuna riga resta tagliata a metà sotto la barra o sul bordo della colonna; se c'è posto si vede il paragrafo intero, non solo dalla frase che nomina la figura.
- S7 (difetto visto da B) la parte chiara comprende tutto il paragrafo che si vede fino alla frase, non solo la frase: la riga che Wind sta leggendo non resta in ombra.
- S8 figura nominata nell'ultimo paragrafo, iPad in orizzontale: sotto non c'è posto e la colonna non scorre oltre. Il riquadro si apre sopra la frase, senza coprire la frase, la barra o il bordo della colonna. Telefono in orizzontale: posto non ce n'è neanche sopra, si accende il nome e la pagina resta dov'era.
Italiano e inglese; 360, 414 e 1180 px. Impalcatura di figura_voce.py. Uso: python3 test/figura_scivola.py"""
import os
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
import textwrap
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')])
# prima della figura un paragrafo lungo: la frase che la nomina sta in basso e deve salire
def lungo(L, prima): p = L['tx'].split('\n\n'); return dict(L, tx='\n\n'.join([prima + p[0]] + p[1:]))
# IT3: a 1180 px la colonna scorre solo se dopo c'è altro testo
IT2 = lungo(IT, 'Il nervo mediano nasce da due fasci e scende lungo il braccio fino alla mano. ' * 5); IT3 = lungo(IT, 'Il nervo mediano nasce da due fasci e scende lungo il braccio fino alla mano. ' * 5); IT3['tx'] += '\n\n' + '\n\n'.join(['Il braccio segue il plesso fino alla mano, dove il nervo porta la sensibilità alle prime dita. ' * 4 + '[p. 42].'] * 3); EN2 = lungo(EN, 'When the price of a good goes up, buyers look for something else to purchase. ' * 5)
FERMA_A = """() => { window.__a = []; window.__y0 = null; const v = Element.prototype.animate; Element.prototype.animate = function (...x) { const a = v.apply(this, x); if (this.closest('.lz, .lz-apre, .lz-velo')) { a.pause(); __a.push([a, this, x]); } return a; }; }"""
# posizione disegnata di ogni paragrafo e della barra
DOVE = "() => [...document.querySelectorAll('.lz-testo > p'), document.querySelector('.lz-bar')].map(e => +e.getBoundingClientRect().top.toFixed(1))"
A = "t => { for (const [a] of __a) a.currentTime = t; const e = document.querySelector('.lz-apre'); return { y: (%s)(), vede: e ? +getComputedStyle(e).opacity : null }; }" % DOVE
SOLO = "() => __a.filter(([, e]) => !e.closest('.lz-apre, .lz-velo')).every(([, , [k]]) => k.every(f => Object.keys(f).join() === 'transform'))"
CORRE = "() => [...document.querySelectorAll('.lz, .lz *')].filter(e => e.getAnimations().some(a => a.playState !== 'finished' && a.effect.getTiming().iterations !== Infinity && a instanceof CSSAnimation === false && a instanceof CSSTransition === false)).length"
SENZA_MOTO = "() => { window.__n = 0; const v = Element.prototype.animate; Element.prototype.animate = function (...x) { if (this.closest('.lz, .lz-apre, .lz-velo')) __n++; return v.apply(this, x); }; }"
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def verso(pg):
        """Porta la voce all'ultima frase prima della figura; torna dove sono le righe in quel momento, poi lascia passare il silenzio."""
        rr = [r['id'] for r in pg.evaluate("() => __s.letture.at(-1).r")]
        for _ in range(rr.index('p1.1') - 1): pg.evaluate("() => __passo()")
        aspetta(pg, FERME); y = pg.evaluate(DOVE); pg.evaluate(SILENZIO); aspetta(pg, "() => !!document.querySelector('.lz-apre')"); return y
    for L, w, hh in ((IT2, 360, 640), (EN2, 414, 794), (IT3, 1180, 742)):
        nome = '%d×%d' % (w, hh); ctx, pg = apri(L, w, hh); pg.evaluate(FERMA_A); prima = verso(pg); q = {t: pg.evaluate(A, t) for t in (0, 100, 200, 299, 300, 600)}; solo = pg.evaluate(SOLO)
        fine = pg.evaluate("() => { __a.forEach(([a]) => a.finish()); return (%s)(); }" % DOVE); d = [round(x - y) for x, y in zip(prima, fine)]; pp = range(len(fine) - 1)
        ok(max(d[:-1]) > 40 and all(abs(q[0]['y'][i] - prima[i]) <= 1 for i in range(len(fine))), 'S1 %s: al primo istante tutto è dov era (deve salire di %s px; barra %d)' % (nome, d[0], d[-1]))
        ok(all(q[0]['y'][i] >= q[100]['y'][i] >= q[200]['y'][i] >= q[299]['y'][i] >= fine[i] for i in pp) and q[300]['y'] == fine == q[600]['y'] and solo, 'S1 %s: sale sempre, a 300 ms è la posizione assoluta, si muove solo transform' % nome)
        ok([q[t]['vede'] for t in (0, 100, 200, 299)] == [0] * 4 and q[600]['vede'] == 1, 'S2 %s: il riquadro compare a testo fermo (%s)' % (nome, [q[t]['vede'] for t in q])); ctx.close()
    # S3
    for come in ('tocco', 'avanti', 'chiusa'):
        ctx, pg = apri(IT2, 360, 640, due=True); pg.evaluate(FERMA_A); a = verso(pg); n0 = pg.evaluate(CORRE)
        pg.evaluate({'tocco': "() => { document.querySelector('.lz-testo p').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); }", 'avanti': "() => document.querySelector('.lz-voce [data-az=avanti]').click()", 'chiusa': "() => { FiguraVoce.via(); }"}[come])
        n1 = pg.evaluate(CORRE); z = pg.evaluate(DOVE); ok(n0 > 0 and n1 == 0 and z[0] < a[0] - 40 and not pg.perr, 'S3 %s: movimento finito subito, testo al suo posto (%d → %d in corso, %s → %s) %s' % (come, n0, n1, a[0], z[0], pg.perr[:1])); ctx.close()
    # S4
    ctx, pg = apri(IT2, 360, 640, ridotto=True); pg.evaluate(SENZA_MOTO); a = verso(pg); z = pg.evaluate(DOVE); ok(pg.evaluate("() => __n") == 0 and z[0] < a[0] - 40, 'S4 riduci movimento: subito al suo posto, 0 animazioni (%s → %s)' % (a[0], z[0])); ctx.close()
    ctx, pg = apri(IT2, 360, 640); pg.evaluate(SENZA_MOTO); pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()"); ok(pg.evaluate("() => [__n, document.querySelectorAll('.lz-apre').length, __tts.active()]") == [0, 1, True], 'S4 tocco mentre Wind legge: aperta, 0 animazioni')
    pg.evaluate("() => { FiguraVoce.via(); document.querySelector('[data-az=ascolta]').click(); }"); aspetta(pg, "() => !document.querySelector('.lz.ascolto')"); pg.evaluate("() => { document.querySelector('.lz').parentElement.scrollTop = 0; }"); pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()"); ok(pg.evaluate("() => __n") > 4, 'S4 tocco a voce spenta: scivola (%d animazioni)' % pg.evaluate("() => __n")); ctx.close()
    # S5
    for w, hh in ((360, 640), (1180, 742)):
        ctx, pg = apri(IT3, w, hh, sistema=True, altro=["(() => { window.__mossi = []; const s = speechSynthesis, v = s.speak; s.speak = u => { __mossi.push((%s)()); v.call(s, u); }; })()" % CORRE]); aspetta(pg, "() => document.querySelector('.lz-voce-n')?.textContent === 'Finito'", 40000)
        m = pg.evaluate("() => __mossi"); ok(len(m) >= 4 and not any(m) and not pg.perr, 'S5 %d×%d, voce del sistema: %d frasi, niente si muove quando comincia una frase (%s) %s' % (w, hh, len(m), m, pg.perr[:1])); ctx.close()
    # S6: righe con le lettere a cavallo del bordo in alto (3 px di tolleranza: lo spazio fra le righe)
    TAGLIATE = """() => { const z = document.querySelector('.lz-testo'), bar = document.querySelector('.lz-bar').getBoundingClientRect(), p = document.querySelector('.lz-rim[aria-label*=chiudi]').closest('p'), q = p.getBoundingClientRect(), cima = Math.max(bar.right <= q.left ? 0 : bar.bottom, getComputedStyle(z).overflowY === 'auto' ? z.getBoundingClientRect().top : z.closest('.visore-corpo').getBoundingClientRect().top);
      const r = document.createRange(); r.selectNodeContents(z); const righe = [...r.getClientRects()].filter(x => x.height > 4 && x.height < 40), a = document.querySelector('.lz-apre'); return [righe.filter(x => x.top < cima - 3 && x.bottom > cima + 3).length, q.top >= cima, a.querySelector('img').clientHeight, Math.round(innerHeight - cima - 16 - (a.getBoundingClientRect().top - q.top))]; }"""
    LUCE = """() => { const p = document.querySelector('.lz-rim[aria-label*=chiudi]').closest('p'), v = document.querySelector('.lz-velo').getBoundingClientRect(), a = document.querySelector('.lz-apre').getBoundingClientRect(), bar = document.querySelector('.lz-bar').getBoundingClientRect(), r = document.createRange(); r.selectNodeContents(p);
      const cima = bar.right <= p.getBoundingClientRect().left ? 0 : bar.bottom, rr = [...r.getClientRects()].filter(x => x.height > 4 && x.height < 40 && x.top >= cima - 3 && x.bottom <= a.top + 3); return [rr.filter(x => x.top < v.top - 3 || x.bottom > v.bottom + 3 || x.left < v.left || x.right > v.right).length, rr.length]; }"""
    for L, w, hh in ((IT2, 360, 640), (EN2, 360, 640), (IT, 390, 780), (EN, 390, 780), (IT, 414, 896), (EN2, 820, 1180), (IT3, 1180, 742)):
        ctx, pg = apri(L, w, hh); verso(pg); aspetta(pg, FERME); n, intero, alta, posto = pg.evaluate(TAGLIATE); ok(n == 0 and alta >= 100 and (intero or posto < 300), 'S6 %d×%d: %d righe tagliate, paragrafo %s (posto %d px), figura alta %d' % (w, hh, n, 'intero' if intero else 'dalla frase', posto, alta))
        v = pg.evaluate(LUCE); ok(v[0] == 0, 'S7 %d×%d: %d righe del paragrafo in ombra su %d visibili' % (w, hh, v[0], v[1])); ctx.close()
    # S8: due paragrafi soli, la figura nel secondo
    def ultima(L, prima): p = L['tx'].split('\n\n'); return dict(L, tx='\n\n'.join([prima * 22 + p[0], p[1]]))
    ITU, ENU = ultima(IT, 'Il nervo mediano nasce da due fasci e scende lungo il braccio fino alla mano. '), ultima(EN, 'When the price of a good goes up, buyers look for something else to purchase. ')
    SOPRA = """() => { const a = document.querySelector('.lz-apre'), p = document.querySelector('.lz-rim[aria-label*=chiudi]').closest('p'), r = CSS.highlights.get('lz-detto'), f = document.querySelector('.lz-velo').getBoundingClientRect(), bar = document.querySelector('.lz-bar').getBoundingClientRect(), q = p.getBoundingClientRect(), z = document.querySelector('.lz-testo').getBoundingClientRect(), b = a.getBoundingClientRect();
      const n = document.createRange(); n.selectNode(document.querySelector('.lz-rim[aria-label*=chiudi]')); const y = n.getBoundingClientRect(); return { sopra: b.bottom <= y.top, copre: !(b.right <= bar.left || b.left >= bar.right || b.bottom <= bar.top || b.top >= bar.bottom), dentro: b.top >= Math.max(0, z.top) - 1, alta: a.querySelector('img').clientHeight, luce: f.top >= b.bottom - 1 && f.top <= y.top && f.bottom >= q.bottom }; }"""
    for L, w, hh in ((ITU, 1180, 742), (ENU, 1180, 742), (ITU, 1024, 768)):
        ctx, pg = apri(L, w, hh); rr = [r['id'] for r in pg.evaluate("() => __s.letture.at(-1).r")]
        for _ in range(rr.index('p1.1') - 1): pg.evaluate("() => __passo()")
        aspetta(pg, FERME); pg.evaluate(SILENZIO)
        try: aspetta(pg, "() => !!document.querySelector('.lz-apre')", 3000); aspetta(pg, FERME); x = pg.evaluate(SOPRA)
        except Exception: x = {}
        ok(x and x['sopra'] and not x['copre'] and x['dentro'] and x['luce'] and x['alta'] >= 200 and not pg.perr, 'S8 %d×%d, figura nell ultimo paragrafo: %s %s' % (w, hh, x or 'NON si apre', pg.perr[:1]))
        # il tocco dello studente fa lo stesso
        pg.evaluate("() => FiguraVoce.via()"); aspetta(pg, FERME); pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()"); ok(pg.evaluate("() => [document.querySelectorAll('.lz-apre').length, document.querySelectorAll('.fig-zoom').length]") == [1, 0], 'S8 %d×%d: anche col tocco il riquadro, non lo schermo intero' % (w, hh)); ctx.close()
    ctx, pg = apri(ITU, 740, 360); verso_ = [r['id'] for r in pg.evaluate("() => __s.letture.at(-1).r")]
    for _ in range(verso_.index('p1.1') - 1): pg.evaluate("() => __passo()")
    aspetta(pg, FERME); pg.evaluate(SILENZIO); aspetta(pg, "() => !!document.querySelector('.lz-accesa, .lz-apre')"); ok(pg.evaluate("() => [document.querySelectorAll('.lz-accesa').length, document.querySelectorAll('.lz-apre').length]") == [1, 0], 'S8 740×360: niente posto, si accende il nome'); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
