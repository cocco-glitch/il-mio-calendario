"""24/12/2026 (N49, richiesta dell'utente: «lezione solo a lettere»): le figure non stanno più nella pagina, si aprono toccando il loro nome.
- L1 voce spenta: nessuna immagine nella pagina; il tocco apre il riquadro sopra la lezione sfocata (N85, 31/12), con l'immagine già pronta nello stesso istante e la didascalia sotto; il nome dice
  «chiudi la figura»; un tocco dov'è il nome, «Chiudi», tocco fuori ed Esc la chiudono, la lezione resta e il fuoco torna al nome; il tocco sulla figura la apre a tutto schermo;
- L2 voce accesa: il tocco non ferma la lettura e non fa partire nessun movimento; la figura resta mentre Wind va avanti e la pagina non si sposta; se Wind ne nomina un'altra si apre quella;
- L3 dopo che Wind l'ha aperta e chiusa si riapre dal nome, e l'immagine si vede (il movimento di prima la lasciava trasparente); chiusa dallo studente, Wind non la riapre finché ne parla;
- L4 anche dalla rispiegazione la figura si apre intera, con la didascalia;
- L5 riga «Altre figure»: ogni nome apre la sua, nel riquadro o a tutto schermo; paragrafo più alto dello schermo: il riquadro è grande come negli altri casi;
- L6 telefono in orizzontale: senza posto per il riquadro si apre a tutto schermo; «Avanti» a figura aperta non lascia niente.
Italiano e inglese, tocchi veri. Simulati come in figura_voce.py, di cui usa l'impalcatura. Uso: python3 test/lezione_lettere.py"""
import os, textwrap
from comune import attesa
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(QUI, 'figura_voce.py'), encoding='utf8').read()
exec(compile(_s[_s.index('import os, re'):_s.index('with sync_playwright() as pw:')], os.path.join(QUI, 'figura_voce.py'), 'exec'))
A = "service_workers='block',"; APRI = textwrap.dedent(_s[_s.index('    def apri(L, w, hh'):_s.index('    for nome, L, w, hh in')]); assert APRI.count(A) == 1; APRI = APRI.replace(A, A + ' has_touch=True,')
ORA = """() => { const R = e => e && (r => [r.left, r.top, r.right, r.bottom].map(Math.round))(e.getBoundingClientRect()), a = document.querySelector('.lz-apre'), rr = [...document.querySelectorAll('.lz-rim')], r = rr.find(x => /chiudi/.test(x.ariaLabel)), i = a?.querySelector('img');
  return { apre: R(a), n: document.querySelectorAll('.lz-apre').length, dida: a?.querySelector('.lz-dida').textContent || '', alta: i ? i.clientHeight : 0, sotto: (d => !!d && !d.hidden && d.getBoundingClientRect().height > 10 && d.getBoundingClientRect().top >= i.getBoundingClientRect().bottom)(a?.querySelector('.lz-dida')), vista: i ? +getComputedStyle(i).opacity : 0, nome: r?.ariaLabel || '', sua: R(r), par: R(r?.closest('p, .lz-altre')), fuoco: document.activeElement.className, zoom: document.querySelector('.fig-zoom')?.getAttribute('aria-label') || '',
    lz: document.querySelectorAll('.lz').length, dentro: document.querySelectorAll('.lz img').length, muove: a ? [a, ...a.children].some(x => x.getAnimations().some(k => k.playState === 'running')) : false, su: [...document.querySelectorAll('dialog, dialog *')].map(e => e.scrollTop).filter(Boolean).join() }; }"""
# il punto dello sfondo più lontano dai tasti (Chromium sposta il tocco del dito sul tasto più vicino): a 360×640 il riquadro arriva alla barra e ne resta libera una striscia in cima
VUOTO = """() => { for (const d of [40, 24]) for (let y = d + 2; y < innerHeight; y += 8) for (let x = d + 5; x < innerWidth - d; x += 20) if ([-1, -.5, 0, .5, 1].every(a => [-1, -.5, 0, .5, 1].every(b => { const e = document.elementFromPoint(x + a * d, y + b * d); return e?.closest('.lz, .lz-velo') && !e.closest('button, a, input'); }))) return [x, y]; }"""
def intera(x, w, hh): return x['apre'][0] >= 0 and x['apre'][1] >= 0 and x['apre'][2] <= w and x['apre'][3] <= hh and x['alta'] >= 100 and x['sotto']
CHIUDI = '.lz-tasti button'
with sync_playwright() as pw:
    b = pw.chromium.launch(); exec(APRI)
    def spenta(L, w, hh, **k):
        ctx, pg = apri(L, w, hh, **k); pg.evaluate("() => document.querySelector('[data-az=ascolta]').click()"); aspetta(pg, "() => !document.querySelector('.lz.ascolto')"); return ctx, pg
    # il tocco come lo fa il dito (Playwright scorre la pagina da sé se il nome è nascosto)
    def tocca(pg, sel, k=0): pg.locator(sel).nth(k).tap()
    NOME = '.lz-testo > p .lz-rim'; CALMA = "() => !document.querySelector('.lz-apre')?.getAnimations({ subtree: true }).some(a => a.playState === 'running')"
    for L, w, hh in ((IT, 360, 640), (EN, 414, 794), (IT, 1180, 742), (EN, 820, 1180)):
        ctx, pg = spenta(L, w, hh); nome = '%d×%d' % (w, hh); x = pg.evaluate(ORA); ok(x['dentro'] == 0 and pg.locator(NOME).count() == (2 if L is EN else 1), 'L1 %s: solo lettere, nessuna immagine nella pagina (%d)' % (nome, x['dentro']))
        x = pg.evaluate("() => { document.querySelector('%s').click(); return (%s)(); }" % (NOME, ORA)); n, alta = x['n'], x['alta']; aspetta(pg, CALMA); x = pg.evaluate(ORA); ok(n == 1 and alta >= 100 and intera(x, w, hh) and x['nome'].endswith('2.1, chiudi la figura') and x['fuoco'] == 'lz-foto', 'L1 %s: aperta nello stesso istante, intera, con la didascalia sotto (%s)' % (nome, x))
        tocca(pg, CHIUDI); x = pg.evaluate(ORA); ok(x['n'] == 0 and x['nome'] == '' and x['fuoco'] == 'lz-rim', 'L1 %s: «Chiudi», chiusa e il fuoco è sul nome (%s, aperte %d, scorsa %s)' % (nome, x['fuoco'], x['n'], x['su']))
        pg.evaluate("() => document.querySelector('%s').click()" % NOME); aspetta(pg, CALMA); pg.evaluate("() => document.querySelector('%s').click()" % NOME); x = pg.evaluate(ORA); ok(x['n'] == 0 and x['fuoco'] == 'lz-rim', 'L1 %s: il nome attivato di nuovo la chiude' % nome)
        tocca(pg, NOME); aspetta(pg, CALMA); pg.touchscreen.tap(*pg.evaluate(VUOTO)); x = pg.evaluate(ORA); ok(x['n'] == 0 and x['lz'] == 1, 'L1 %s: tocco fuori, chiusa' % nome)
        tocca(pg, NOME); aspetta(pg, CALMA); pg.keyboard.press('Escape'); x = pg.evaluate(ORA); ok(x['n'] == 0 and x['lz'] == 1 and x['fuoco'] == 'lz-rim', 'L1 %s: Esc chiude la figura e non la lezione' % nome)
        tocca(pg, NOME); aspetta(pg, CALMA); tocca(pg, '.lz-foto'); pg.wait_for_selector('.fig-zoom img'); x = pg.evaluate(ORA); pg.get_by_role('button', name='Chiudi la figura').tap(); pg.wait_for_selector('.fig-zoom', state='detached'); y = pg.evaluate(ORA)
        ok('2.1' in x['zoom'] and x['n'] == 0 and y['lz'] == 1 and y['fuoco'] == 'lz-rim' and not pg.perr, 'L1 %s: tocco sulla figura, a tutto schermo; chiusa si torna al nome (%s) %s' % (nome, x['zoom'][:12], pg.perr[:1])); ctx.close()
    # L2, voce di Claude: si legge il primo paragrafo, lo studente apre la 2.1
    ctx, pg = apri(EN, 414, 794); pg.evaluate("() => __passo()"); aspetta(pg, FERME); pg.evaluate("() => { __anim = 0; }"); x = pg.evaluate("() => { document.querySelector('%s').click(); return (%s)(); }" % (NOME, ORA)); n = pg.evaluate("() => [__anim, __s.letture.length, __tts.active(), document.querySelector('[data-az=pausa]').textContent]")
    ok(x['n'] == 1 and '2.1' in x['dida'] and not x['muove'] and n == [0, 1, True, 'Pausa'], 'L2 Claude: aperta in un colpo solo, la lettura continua (%s)' % n)
    pg.evaluate(SILENZIO); pg.evaluate("() => __passo()"); aspetta(pg, FERME); y = pg.evaluate(ORA); ora = pg.evaluate(STATO)['ora']; ok(ora == 1 and y['n'] == 1 and y['apre'] == x['apre'] and y['su'] == x['su'], 'L2 Claude: Wind passa al paragrafo dopo, figura e pagina restano dove sono (paragrafo %s, %s)' % (ora, y['apre']))
    tocca(pg, '[data-az=pausa]'); aspetta(pg, "() => __s.ev.includes('pause')"); y = pg.evaluate(ORA); ok(y['n'] == 1, 'L2 Claude: un tasto fa il tasto e la figura resta'); tocca(pg, '[data-az=pausa]'); aspetta(pg, "() => __s.ev.includes('resume')")
    for _ in range(2): pg.evaluate(SILENZIO); aspetta(pg, FERME); pg.evaluate("() => __passo()"); aspetta(pg, FERME)
    y = pg.evaluate(ORA); ok(y['n'] == 1 and '2.2' in y['dida'] and not pg.perr, 'L2 Claude: Wind nomina la 2.2, si apre quella (%s) %s' % (y['dida'][:12], pg.perr[:1])); ctx.close()
    # L2, voce del sistema: nessuna frase tagliata o ridetta, niente si muove mentre parla
    ctx, pg = apri(IT, 1180, 742, sistema=True); pg.evaluate("() => { __lento = 700; }"); aspetta(pg, "() => __dice.length === 2 && speechSynthesis.speaking", 15000); tocca(pg, NOME); x = pg.evaluate(ORA); parla = pg.evaluate("() => speechSynthesis.speaking && __dice.length === 2")
    aspetta(pg, "() => document.querySelector('.lz-voce-n')?.textContent === 'Finito'", 25000); y = pg.evaluate(ORA); d = pg.evaluate("() => __dice.map(x => [x.t.slice(0, 20), !!x.giu, x.muove])"); ok(x['n'] == 1 and parla and len({t for t, *_ in d}) == len(d) and all(g and not m for _, g, m in d) and y['n'] == 1 and y['apre'] == x['apre'] and not pg.perr, 'L2 sistema: %d frasi, tutte intere e una volta sola; la figura resta fino in fondo %s' % (len(d), pg.perr[:1])); ctx.close()
    # L3
    ctx, pg = apri(IT, 360, 780); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => { __passo(); __passo(); }"); aspetta(pg, FERME); pg.evaluate(SILENZIO); si = attesa(aspetta, pg, CHIUSA, 5000); ok(si, 'L3 finito di parlarne, Wind toglie la figura')
    if si: pg.evaluate("() => __passo()"); aspetta(pg, FERME); tocca(pg, NOME); aspetta(pg, CALMA)
    x = pg.evaluate(ORA)
    ok(x['n'] == 1 and x['vista'] == 1 and x['alta'] >= 100, 'L3 aperta e chiusa da Wind, poi riaperta dal nome: l immagine si vede (opacità %s, alta %s)' % (x['vista'], x['alta'])); ctx.close()
    ctx, pg = apri(IT, 360, 780, frasi=True); avanti_fino(pg, 'p1.1'); aspetta(pg, APERTA); pg.evaluate("() => __passo()"); aspetta(pg, FERME); tocca(pg, CHIUDI); x = pg.evaluate(ORA); pg.evaluate("() => __passo()"); aspetta(pg, "() => [...CSS.highlights.get('lz-detto')][0].toString().startsWith('Il fascio')"); aspetta(pg, FERME); y = pg.evaluate(ORA); tocca(pg, NOME); z = pg.evaluate(ORA)
    ok(x['n'] == y['n'] == 0 and z['n'] == 1 and not pg.perr, 'L3 chiusa dallo studente: alla frase dopo Wind non la riapre, il nome sì (%d, %d, %d) %s' % (x['n'], y['n'], z['n'], pg.perr[:1])); ctx.close()
    # L4: la rispiegazione sta nella colonna delle domande (da 1000 px in orizzontale)
    for w, hh in ((1180, 742), (360, 780)):
        ctx, pg = spenta(IT, w, hh); pg.evaluate("() => { const r = document.createElement('div'), p = document.createElement('p'); r.className = 'lz-ripara'; p.textContent = 'Riguarda la Figura 2.1: i fasci stanno attorno all’arteria.'; r.append(p); document.querySelector('.lz-dom').append(r); FigureLibro.lega(); }")
        tocca(pg, '.lz-ripara .lz-rim'); aspetta(pg, CALMA); x = pg.evaluate(ORA); ok(x['n'] == 1 and intera(x, w, hh), 'L4 %d×%d, rispiegazione: intera, con la didascalia (%s)' % (w, hh, x['apre'])); ctx.close()
    # L5
    ALTRE = dict(IT, tx="I tronchi del plesso si dividono e poi si riuniscono in modo diverso [p. 42].\n\nIl nervo mediano nasce invece da due fasci diversi [p. 43].", pag=[IT['pag'][0], ['I tronchi diventano fasci.', 'Figura 2.1 I tronchi diventano fasci'], ['Dai fasci di questa figura nascono i nervi del braccio.', 'Figura 2.2 I nervi del braccio']])
    EN2 = dict(EN, tx="Buyers purchase less when the price rises [p. 42].\n\nProducers offer more of the good when it rises [p. 43].")
    for L, w, hh, F in ((ALTRE, 414, 794, 'Figura'), (EN2, 1180, 742, 'Figure')):
        ctx, pg = apri(L, w, hh); aspetta(pg, "() => document.querySelectorAll('.lz-altre .lz-rim').length === 2"); pg.evaluate("() => document.querySelector('[data-az=ascolta]').click()"); t = pg.evaluate("() => [...document.querySelectorAll('.lz-altre')].map(x => x.textContent)"); viste = []
        for k in range(2):
            tocca(pg, '.lz-altre .lz-rim', k); aspetta(pg, CALMA); x = pg.evaluate(ORA); viste.append([x['dida'][:10] or x['zoom'][:10], 'riquadro' if x['n'] else 'tutto schermo']); pg.keyboard.press('Escape'); aspetta(pg, "() => !document.querySelector('.fig-zoom, .lz-apre')")
        ok(t == ['Altre figure: %s 2.1 · %s 2.2' % (F, F)] and [v[0] for v in viste] == [F + ' 2.1', F + ' 2.2'] and pg.evaluate(ORA)['lz'] == 1 and not pg.perr, 'L5 %d×%d: %s → %s %s' % (w, hh, t, viste, pg.perr[:1])); ctx.close()
    LUNGO = dict(IT, tx="La Figura 2.1 mostra i fasci. " + 'Il nervo mediano nasce da due fasci e scende lungo il braccio fino alla mano. ' * 24 + '[p. 42].'); ctx, pg = spenta(LUNGO, 360, 640); tocca(pg, NOME); aspetta(pg, CALMA); x = pg.evaluate(ORA)
    alto = x['par'][3] - x['par'][1]; ok(alto > 800, 'L5 premessa: il paragrafo (alto %d) supera di molto lo schermo (640), con qualsiasi carattere' % alto)
    ok(x['n'] == 1 and intera(x, 360, 640) and x['apre'][2] - x['apre'][0] == 360, 'L5 paragrafo lungo: riquadro intero, largo quanto il telefono (%s)' % x['apre']); ctx.close()
    # L6
    ctx, pg = spenta(IT, 740, 360); pg.evaluate("() => document.documentElement.style.setProperty('--scala', '1.25')"); tocca(pg, NOME); aspetta(pg, CALMA); x = pg.evaluate(ORA); ok(bool(x['zoom']) != bool(x['n']) and (x['zoom'] or x['alta'] >= 100), 'L6 740×360: %s' % ('a tutto schermo' if x['zoom'] else 'riquadro alto %d' % x['alta'])); ctx.close()
    ctx, pg = spenta(IT, 414, 794, due=True); tocca(pg, NOME); aspetta(pg, CALMA); pg.evaluate("() => [...document.querySelectorAll('.lz-nav button')].find(b => b.textContent === 'Avanti').click()"); x = pg.evaluate(ORA); ok(x['n'] == 0 and pg.locator('.lz-velo').count() == 0 and not pg.perr, 'L6 «Avanti» a figura aperta: non resta niente %s' % pg.perr[:1]); ctx.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
