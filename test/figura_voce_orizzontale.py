"""25/12/2026: iPad in orizzontale, la figura nominata verso la fine del testo (trovato coi guasti N49.d; spazio in fondo approvato dall'utente).
Il testo scorre in una colonna sua: finito il testo la frase non poteva più salire, sotto non c'era posto e la figura dell'ultimo paragrafo non si apriva (10 su 64).
Fu messo uno spazio vuoto in fondo alla colonna. N85 (31/12): la figura sta sopra la lezione, il testo non deve più salire e lo spazio non c'è più.
- S1 quattro misure di iPad, testo breve, medio e dettagliato, figura in ogni paragrafo: si apre sempre, con la sua frase sotto e dentro lo schermo; anche col testo a 1,25;
- S2 Pausa e Riprendi, e lettura finita: il testo non si sposta; S3 a voce accesa nessuno spazio in fondo, e spegnerla non sposta il testo di un pixel;
- S4 iPad girato a metà frase: la figura si toglie e la lettura va avanti;
- S5 iPad in verticale e iPhone, dritto e coricato: nessuno spazio, e a voce spenta il testo non scivola (qui la barra si accorcia e il paragrafo resta subito dov'è).
Italiano e inglese, due materie. Voce simulata come in figura_voce.py. Uso: python3 test/figura_voce_orizzontale.py"""
import os, textwrap
from comune import attesa
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')])
LIVELLI = (('breve', 4, 50), ('media', 5, 72), ('dettagliata', 8, 80)); FRASE = 'Una frase di ogni giorno, che allunga il testo della lezione e non nomina niente di particolare. ' * 20
def testo(L, n, parole, pos):   # n paragrafi; la figura nella seconda frase del paragrafo `pos`
    p = [' '.join(FRASE.split()[:parole]) + ' [p. 42].'] * n; nome = 'La Figura 2.1 mostra' if L is IT else 'La Figure 2.1 scende'; assert nome in L['tx']
    p[pos] = 'Prima una cosa semplice, che si capisce subito. ' + nome + ' che cosa succede. ' + ' '.join(FRASE.split()[:parole - 14]) + ' [p. 42].'; return dict(L, tx='\n\n'.join(p))
COM = """() => { const e = document.querySelector('.lz-apre')?.getBoundingClientRect(), i = document.querySelector('.lz-apre img')?.getBoundingClientRect(), f = [...(CSS.highlights.get('lz-detto') || [])][0]?.getBoundingClientRect(), z = document.querySelector('.lz > .lz-testo');
  return { img: Math.round(i?.height || 0), sotto: (p => p ? Math.round(p.getBoundingClientRect().top - i.bottom) : null)(document.querySelector('.lz-dice > p:not([hidden])')), frase: document.querySelector('.lz-dice > p')?.textContent.slice(0, 13), dentro: !!e && e.bottom <= innerHeight, spazio: parseFloat(getComputedStyle(z, '::after').height) || 0, su: Math.round(z.scrollTop), riga: (p => Math.round(parseFloat(getComputedStyle(p).fontSize) * (p.currentCSSZoom || 1)))(document.querySelector('.lz-testo p')) }; }"""
CIMA = "() => Math.round([...document.querySelectorAll('.lz-testo p')].at(-1).getBoundingClientRect().top)"
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def alla_figura(L, w, hh, n, parole, pos, scala=1, **k):
        ctx, pg = apri(testo(L, n, parole, pos), w, hh, **k); pg.evaluate("s => document.documentElement.style.setProperty('--scala', String(s))", scala); id = next((x['id'] for x in pg.evaluate("() => __s.letture[0].r") if x['id'].endswith('.1')), None); avanti_fino(pg, id)
        attesa(aspetta, pg, "() => document.querySelector('.lz-apre, .lz-accesa')", 6000); aspetta(pg, FERME); return ctx, pg
    for w, hh in ((1180, 820), (1180, 740), (1024, 690), (1366, 950)):
        for (lv, n, parole), scala in [(x, 1) for x in LIVELLI] + [(LIVELLI[1], 1.25)]:
            L = EN if lv == 'media' and scala == 1 else IT; out = []
            for pos in range(n):
                ctx, pg = alla_figura(L, w, hh, n, parole, pos, scala=scala); x = pg.evaluate(COM); alto = x['riga']; out.append(x['img'] if x['sotto'] is not None and 0 <= x['sotto'] <= 16 and x['frase'].startswith('La Figur') and x['dentro'] and not pg.perr else 0); ctx.close()
            ok(min(out) >= 100, 'S1 %d×%d, %s, testo a %s: la figura si apre in ogni paragrafo (altezza immagine %s, carattere %s px)' % (w, hh, lv, scala, out, alto))
    for L, w, hh in ((IT, 1180, 740), (EN, 1024, 690)):
        for ridotto in (False, True):
            n = 'riduci movimento' if ridotto else 'movimento'; ctx, pg = alla_figura(L, w, hh, 5, 72, 4, ridotto=ridotto); a = pg.evaluate(CIMA)
            pg.evaluate(TASTO, 'Pausa'); aspetta(pg, "() => document.querySelector('[data-az=pausa]').textContent === 'Riprendi'"); p = pg.evaluate(CIMA); pg.evaluate(TASTO, 'Riprendi'); aspetta(pg, "() => document.querySelector('[data-az=pausa]').textContent === 'Pausa'"); r = pg.evaluate(CIMA)
            ok(a == p == r, 'S2 %d×%d, %s: Pausa e Riprendi non spostano il testo (%s)' % (w, hh, n, [a, p, r]))
            spazio = pg.evaluate(COM)['spazio']
            # voce spenta: ogni fotogramma, dove si vede l'ultimo paragrafo
            y = pg.evaluate("""async () => { const p = [...document.querySelectorAll('.lz-testo p')].at(-1), y = [p.getBoundingClientRect().top], z = document.querySelector('.lz > .lz-testo'); document.querySelector('[data-az=ascolta]').click();
              const t0 = performance.now(); do { await new Promise(requestAnimationFrame); await new Promise(ok => { const c = new MessageChannel(); c.port1.onmessage = ok; c.port2.postMessage(0); }); y.push(p.getBoundingClientRect().top); } while (performance.now() - t0 < 100 || p.getAnimations().length);
              return { y: y.map(Math.round), spazio: parseFloat(getComputedStyle(z, '::after').height) || 0, fine: Math.round(z.scrollHeight - z.clientHeight - z.scrollTop) }; }""")
            tot = max(y['y']) - min(y['y'])
            ok(len(set(y['y'])) == 1 and spazio == y['spazio'] == 0 and not pg.perr, 'S3 %d×%d, %s: spazio in fondo %s e %s, spenta la voce il testo resta fermo (%d px in %d fotogrammi)' % (w, hh, n, spazio, y['spazio'], tot, len(y['y']) - 1)); ctx.close()
        ctx, pg = alla_figura(L, w, hh, 5, 72, 4); pg.set_viewport_size({'width': hh, 'height': w}); attesa(aspetta, pg, CHIUSA, 5000); x = pg.evaluate(COM); n = pg.evaluate("() => __tts.active()"); ok(x['spazio'] == x['img'] == 0 and n and not pg.perr, 'S4 girato a metà frase: figura chiusa, nessuno spazio, la voce continua (%s, %s)' % (x, n)); ctx.close()
        ctx, pg = alla_figura(L, w, hh, 5, 72, 4); a = pg.evaluate(CIMA)
        for _ in range(9):
            if not pg.evaluate("() => __tts.active()"): break
            pg.evaluate("() => __passo()")
        aspetta(pg, CHIUSA); aspetta(pg, FERME); f = pg.evaluate(CIMA); ok(f == a and not pg.perr, 'S2 lettura finita dopo la figura: il testo resta dov’è (%d → %d)' % (a, f)); ctx.close()
    for L, w, hh in ((IT, 820, 1100), (EN, 768, 950), (IT, 414, 800), (EN, 390, 664), (IT, 896, 360), (EN, 844, 340)):
        ctx, pg = apri(testo(L, 5, 72, 4), w, hh); pg.evaluate("() => { document.querySelector('.lz').parentElement.scrollTop = 60; }"); x = pg.evaluate(COM)
        n = pg.evaluate("() => { document.querySelector('[data-az=ascolta]').click(); return new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(() => ok([...document.querySelectorAll('.lz-testo > *')].flatMap(e => e.getAnimations()).length)))); }"); ok(x['spazio'] == 0 == n and not pg.perr, 'S5 %d×%d: nessuno spazio aggiunto, voce spenta senza scivolo (%d movimenti)' % (w, hh, n)); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
