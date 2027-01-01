"""24/12/2026: come si muove la figura che si apre. Fino a N85 il testo scivolava per farle posto; dal 31/12 (utente: «sfondo sfocato») la figura sta sopra e il testo NON si muove.
Le animazioni si fermano appena create e si portano a mano a 0, 100, 200, 299, 300 e 600 ms: niente misure a tempo.
- S1 Wind apre: a ogni istante ogni riga e la barra sono dov'erano; si muovono solo il riquadro e lo sfondo, solo con `transform` e `opacity`, e a 300 ms è finito;
- S2 il riquadro nasce piccolo dal nome della figura, cresce sempre e finisce nella sua misura; lo sfondo si sfoca insieme;
- S3 «Avanti», un'altra figura o la chiusura finiscono subito il movimento: niente resta in corso;
- S4 «riduci movimento», o tocco dello studente mentre Wind legge: nessuna animazione, misura finale subito; tocco a voce spenta: cresce;
- S5 voce del sistema: a ogni frase detta niente si sta muovendo.
- S6 la figura non è mai più piccola di prima di N85 (misure prese il 31/12 sul codice di allora, stessa lezione): figura larga, alta e quadrata, iPad nei due versi, telefono, testo a 1 e a 1,3;
- S7 per tutto il tempo la frase che si sente è scritta sotto la figura, intera o che scorre, e lo sfondo è sfocato: mai parole tagliate senza poterle leggere.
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
A = "t => { for (const [a] of __a) a.currentTime = t; const e = document.querySelector('.lz-apre'); return { y: (%s)(), w: e ? +e.getBoundingClientRect().width.toFixed(1) : null, velo: +getComputedStyle(document.querySelector('.lz-velo')).opacity }; }" % DOVE
SOLO = "() => __a.length > 3 && __a.every(([, e, [k, o]]) => !!e.closest('.lz-apre, .lz-velo') && o.duration <= 300 && k.every(f => Object.keys(f).every(x => ['transform', 'opacity', 'offset'].includes(x))))"
CORRE = "() => [...document.querySelectorAll('.lz, .lz *, .lz-apre, .lz-apre *, .lz-velo')].filter(e => e.getAnimations().some(a => a.playState !== 'finished' && a.effect.getTiming().iterations !== Infinity && a instanceof CSSAnimation === false && a instanceof CSSTransition === false)).length"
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
        fine = pg.evaluate("() => { __a.forEach(([a]) => a.finish()); return document.querySelector('.lz-apre').getBoundingClientRect().width; }"); ww = [q[t]['w'] for t in q]
        ok(all(q[t]['y'] == prima for t in q) and solo, 'S1 %s: le righe e la barra non si muovono mai, solo il riquadro e lo sfondo, in 300 ms' % nome)
        ok(ww[0] < .5 * fine and ww == sorted(ww) and abs(ww[4] - fine) < 1 and abs(ww[5] - fine) < 1 and q[0]['velo'] == 0 and q[300]['velo'] == 1, 'S2 %s: nasce dal nome e cresce fino alla sua misura (%s, finale %s)' % (nome, ww, fine)); ctx.close()
    # S3
    for come in ('avanti', 'chiusa', 'altra'):
        ctx, pg = apri(EN2 if come == 'altra' else IT2, 360, 640, due=True); pg.evaluate(FERMA_A); a = verso(pg); n0 = pg.evaluate(CORRE)
        pg.evaluate({'avanti': "() => document.querySelector('.lz-voce [data-az=avanti]').click()", 'chiusa': "() => { FiguraVoce.via(); }", 'altra': "() => { FiguraVoce.apri(document.querySelectorAll('.lz-testo .lz-rim')[1], [], false, true); }"}[come])
        n1 = pg.evaluate(CORRE); z = pg.evaluate("() => [document.querySelectorAll('.lz-apre').length, document.querySelectorAll('.lz-velo').length]"); ok(n0 > 0 and n1 == 0 and z == ([1, 1] if come == 'altra' else [0, 0]) and not pg.perr, 'S3 %s: movimento finito subito, niente di doppio (%d → %d in corso, %s) %s' % (come, n0, n1, z, pg.perr[:1])); ctx.close()
    # S4
    ctx, pg = apri(IT2, 360, 640, ridotto=True); pg.evaluate(SENZA_MOTO); a = verso(pg); z = pg.evaluate(DOVE); ok(pg.evaluate("() => __n") == 0 and z == a and pg.locator('.lz-apre').count() == 1, 'S4 riduci movimento: aperta, 0 animazioni, testo fermo'); ctx.close()
    ctx, pg = apri(IT2, 360, 640); pg.evaluate(SENZA_MOTO); pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()"); ok(pg.evaluate("() => [__n, document.querySelectorAll('.lz-apre').length, __tts.active()]") == [0, 1, True], 'S4 tocco mentre Wind legge: aperta, 0 animazioni')
    pg.evaluate("() => { FiguraVoce.via(); document.querySelector('[data-az=ascolta]').click(); }"); aspetta(pg, "() => !document.querySelector('.lz.ascolto')"); pg.evaluate("() => document.querySelector('.lz-testo .lz-rim').click()"); ok(pg.evaluate("() => __n") > 3, 'S4 tocco a voce spenta: cresce (%d animazioni)' % pg.evaluate("() => __n")); ctx.close()
    # S5
    for w, hh in ((360, 640), (1180, 742)):
        ctx, pg = apri(IT3, w, hh, sistema=True, altro=["(() => { window.__mossi = []; const s = speechSynthesis, v = s.speak; s.speak = u => { __mossi.push((%s)()); v.call(s, u); }; })()" % CORRE]); aspetta(pg, "() => document.querySelector('.lz-voce-n')?.textContent === 'Finito'", 40000)
        m = pg.evaluate("() => __mossi"); ok(len(m) >= 4 and not any(m) and not pg.perr, 'S5 %d×%d, voce del sistema: %d frasi, niente si muove quando comincia una frase (%s) %s' % (w, hh, len(m), m, pg.perr[:1])); ctx.close()
    # S6 e S7. Le figure finte prendono il posto del ritaglio; larghezze di prima misurate sul commit ac00a5bd con la stessa lezione
    FINTA = "async ([w, h]) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, w, h); const i = document.querySelector('.lz-testo .lz-rim').fig.i; i.src = c.toDataURL(); await i.decode(); }"
    LEGGE = """() => { const a = document.querySelector('.lz-apre'), i = a.querySelector('img').getBoundingClientRect(), s = a.querySelector('.lz-dice'), p = s.querySelector('p:not([hidden])'), v = getComputedStyle(document.querySelector('.lz-velo')), r = a.getBoundingClientRect(), t = a.querySelector('.lz-tasti').getBoundingClientRect();
      return { w: Math.round(i.width), forma: i.width / i.height, frase: p.textContent.slice(0, 10), scorre: s.matches('.scorre'), taglia: s.scrollHeight > s.clientHeight + 1, slot: s.clientHeight, dentro: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && t.bottom <= r.bottom + 1, sfuma: v.backdropFilter, lato: a.scrollWidth <= a.clientWidth && s.scrollWidth <= s.clientWidth }; }"""
    BASE = dict(IT, tx="A riposo il canale del sodio resta chiuso [p. 42].\n\nQuando la membrana si depolarizza il canale cambia forma in pochi istanti. La Figura 2.1 mostra lo stesso canale in tre stati: chiuso, aperto e inattivato. Nel terzo il poro è aperto, ma una parte della proteina lo tappa dall'interno, e il sodio non passa più [p. 42].\n\nPer questo un secondo impulso deve aspettare [p. 42].")
    for (w, hh, sc), prima in (((1180, 820, 1), (500, 186, 349)), ((820, 1180, 1), (775, 147, 275)), ((360, 780, 1), (323, 157, 296)), ((360, 780, 1.3), (323, 149, 281))):
        for forma, m in zip(((980, 300), (420, 760), (560, 540)), prima):
            ctx, pg = apri(BASE, w, hh); pg.evaluate("s => document.documentElement.style.setProperty('--scala', String(s))", sc); pg.evaluate(FINTA, forma); verso(pg); aspetta(pg, FERME); x = pg.evaluate(LEGGE); pg.evaluate("() => __passo()"); aspetta(pg, FERME); pg.evaluate(SILENZIO); aspetta(pg, "() => document.querySelector('.lz-dice > p').textContent.startsWith('Nel terzo')"); y = pg.evaluate(LEGGE)
            ok(x['w'] >= m and y['w'] == x['w'] and abs(x['forma'] / (forma[0] / forma[1]) - 1) < .02 and x['dentro'] and x['lato'] and y['lato'], 'S6 %d×%d, testo %s, figura %d×%d: larga %d, prima %d' % (w, hh, sc, *forma, x['w'], m))
            ok(x['frase'] == 'La Figura ' and y['frase'].startswith('Nel terzo') and all(z['taglia'] == z['scorre'] and z['slot'] > 30 for z in (x, y)) and 'blur' in x['sfuma'] and not pg.perr, 'S7 %d×%d, testo %s: la frase detta è scritta sotto%s, sfondo %s %s' % (w, hh, sc, ' e scorre' if y['scorre'] else ' intera', x['sfuma'], pg.perr[:1])); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
