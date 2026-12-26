"""24/12/2026: «Carte sostituite per errore». Fino alla 0.90 una flashcard aggiunta eliminava una carta simile dello stesso mazzo e ne prendeva i ripassi (ff1d3094). Qui si ritrovano e si rimettono, una per una.
VECCHIA = la regola di allora, copiata da 952c20c1 (riempi + eredita): i dati di prova nascono come nacquero quelli veri.
- R1 una fila di sostituzioni (nervi I–VI): trovate tutte tranne quella mai ripassata e coperta due volte; ognuna con i SUOI ripassi, non quelli presi a sua volta;
- R2 niente falsi allarmi: eliminata a mano, eliminata e poi riaggiunta simile, mazzo eliminato, refuso corretto in un appunto, risposta corretta, carta sostituita dall'app di oggi;
- R3 storie a caso, anche con carte tutte simili fra loro, lette nell'ordine di una riapertura (per id): rimesse in ordine sparso, ogni carta finisce coi suoi voti e solo quelli; chi aveva preso il posto tiene i suoi e torna da ripassare oggi; «Annulla» rimette registro, stato e data di prima;
- R4 due dispositivi veri (Drive finto): «Lascia così» e «Rimetti» arrivano all'altro, reggono alla riapertura e i ripassi ereditati non rientrano; «Annulla» dopo la sincronizzazione regge;
- R5 schermate a 360, 390, 412, 430 px e testo 1,25: niente tagliato, i testi approvati, la riga sparisce finite le carte; R6 senza carte da decidere non si scarica nessun file.
Dati inventati, medicina ed economia, IT ed EN. Simulati: Google Drive e accesso."""
import os
from playwright.sync_api import sync_playwright
from comune_sostituite import N, PRONTO, RIAPRI, TOLTE, VECCHIA, Drive, a_mano, BASE, dispositivo, esito, fila, nuovo, ok, ora, sync
STORIA = r"""async seme => { let a = seme * 77; const c = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }, int = n => Math.floor(c() * n), M = 'mz-s' + seme;
  G.mazzo(M, 'S'); return { M, passi: Array.from({ length: 12 + int(10) }, () => [c() < .4 ? 'a' : 'v', int(1e6), 1 + int(4), 2 + int(3)]), ordine: Array.from({ length: 12 }, c), annulla: Array.from({ length: 12 }, () => c() < .3) }; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = nuovo(b); fila(pg)
    r = pg.evaluate(TOLTE); print('      ', r)
    ok(sorted(x[0] for x in r) == sorted(N % n for n in ('II', 'III', 'IV', 'V')), 'R1 trovate le quattro ripassate della fila; la I, mai ripassata e coperta due volte, no')
    ok({x[0]: x[1] for x in r} == {N % 'II': 1, N % 'III': 2, N % 'IV': 1, N % 'V': 1} and all(x[2] == N % 'VI' for x in r), 'R1 a ognuna i suoi ripassi (1, 2, 1, 1) e «Al suo posto» il nervo VI, l’unica rimasta')
    # R2
    pg2 = nuovo(b)
    pg2.evaluate("() => { G.mazzo('mz-x', 'Capitali'); G.aggiungi('mz-x', 'Capitale della Norvegia?', 'Oslo'); G.vota('Capitale della Norvegia?', 3); G.mazzo('mz-y', 'Econ'); G.aggiungi('mz-y', 'What is a price floor?', 'A minimum price'); G.vota('What is a price floor?', 3); G.mazzo('mz-z', 'Via'); G.aggiungi('mz-z', 'Dov’è il fegato?', 'A destra'); G.vota('Dov’è il fegato?', 3); }"); ora(pg2)
    pg2.evaluate("() => { Stato.elimina(G.di('Capitale della Norvegia?').id); for (const id of [G.di('Dov’è il fegato?').id, 'mz-z']) Stato.elimina(id); }"); ora(pg2)
    pg2.evaluate("() => { G.aggiungi('mz-x', 'Capitale della Norveggia?', 'Oslo'); const c = G.di('What is a price floor?'); Stato.salva({ ...c, id: 'cr-altra', deleted: undefined }, true); Stato.elimina(c.id); const m = Stato.prendi('mem-cr-' + c.id); Stato.salva({ ...m, id: 'mem-cr-cr-altra', er: 'carta:cr-altra' }, true); Stato.elimina(m.id); G.aggiungi('mz-y', 'What is a price floor?', 'A minimum legal price'); }")
    AP = "t => Appunti.salva({ ...(Stato.prendi('ap-L') || Appunti.nuovo({ id: 'ap-L', titolo: 'L' })), testo: t })"
    pg2.evaluate(AP, 'Dove si trova il ribosmoa? :: Nel citoplasma'); pg2.evaluate("() => G.vota('Dove si trova il ribosmoa?', 3)"); ora(pg2); pg2.evaluate(AP, 'Dove si trova il ribosoma? :: Nel citoplasma')
    r = pg2.evaluate(TOLTE); ok(r == [], 'R2 nessun falso allarme %s' % r)
    pg2.evaluate("() => vaiStudio('carte')"); pg2.wait_for_selector('.mazzo-riga'); ok(pg2.locator('[data-sostituite]').count() == 0, 'R2 e nessuna riga in Flashcard'); pg2.context.close()
    # R3
    no = dict(voti=0, resto=0, oggi=0, stato=0, annulla=0, elenco=0); tot = rim = ann = 0; primo = None
    STATO = "M => { const o = {}; for (const c of Stato.tutti('carta', true).filter(c => c.mazzo === M)) { const m = Stato.prendi('mem-cr-' + c.id); o[c.f] = m ? { g: m.log.map(x => x[0] + x[1]), k: m.log.map(G.K), n: m.n, d: +m.d.toFixed(6), s: +m.s.toFixed(6), due: m.due, l: m.lapsi } : null; } return o; }"
    PAROLE = ['alfa', 'beta', 'gamma', 'delta', 'kappa', 'sigma', 'omega', 'theta']
    for seme in range(1, 101):   # dal 61 ogni carta somiglia a tutte le altre (D): ogni nuova prende la storia di tutte quelle prima
        S = pg.evaluate(STORIA, seme); M = S['M']; miei = {}; ultima = None; g = -40
        for t, x, voto, sec in S['passi']:
            if t == 'a' or not ultima:
                f = ('Che cosa misura il parametro %s nel modello lineare numero %d di regressione?' % (PAROLE[len(miei) % 8], seme) if seme < 61 else 'Which organ stores vitamin %s in case %d?' % ('CBDKEAPF'[len(miei) % 8], seme)) if len(miei) < 8 else ultima
                if f not in miei: g += 1; ora(pg, g); pg.evaluate("([m, f]) => G.aggiungi(m, f, 'Risposta di ' + f)", [M, f]); miei[f] = []; ultima = f
            else: g += x % 2; ora(pg, g); miei[ultima].append(pg.evaluate("([f, g, s]) => G.vota(f, g, s)", [ultima, voto, sec]))
        ora(pg); pg.evaluate(RIAPRI); l = [x for x in pg.evaluate("M => ImportaCarte.tolte().filter(t => t.c.mazzo === M).map(t => t.c.f)", M)]; tot += len(l)
        if set(l) != {f for f, v in miei.items() if v and f != ultima} | ({x for x in l if not miei[x]}): no['elenco'] += 1; primo = primo or ('elenco', seme)
        for q, (peso, f) in enumerate(sorted(zip(S['ordine'], l))):
            prima = pg.evaluate(STATO, M); ora(pg)
            if S['annulla'][q]:
                pg.evaluate("async ([M, f]) => { const a = await ImportaCarte.rimetti(ImportaCarte.tolte().find(t => t.c.mazzo === M && t.c.f === f)); await a(); }", [M, f]); dopo = pg.evaluate(STATO, M); ann += 1
                nudo = lambda o: {k: v and {x: y for x, y in v.items() if x != 'k'} for k, v in o.items()}
                if nudo(dopo) != nudo(prima): no['annulla'] += 1; primo = primo or ('annulla', seme, f, prima, dopo)
            pg.evaluate("async ([M, f]) => { await ImportaCarte.rimetti(ImportaCarte.tolte().find(t => t.c.mazzo === M && t.c.f === f)); }", [M, f]); rim += 1
        fine = pg.evaluate(STATO, M); oggiK = pg.evaluate("() => ymd(new Date())")
        for f, v in miei.items():
            m = fine.get(f)
            if f not in l and f != ultima: continue
            if [x[0:15] for x in (m['k'] if m else [])] != [x[0:15] for x in v]: no['voti'] += 1; primo = primo or ('voti', seme, f, v, m)
            if m and m['n'] != len(v): no['stato'] += 1; primo = primo or ('stato', seme, f, v, m)
        if any(miei[x] for x in l) and fine.get(ultima) and fine[ultima]['due'] != oggiK: no['oggi'] += 1; primo = primo or ('oggi', seme, fine[ultima])
    ok(tot > 100 and ann > 30 and not any(no.values()), 'R3 100 mazzi a caso, 40 con carte tutte simili fra loro, %d carte rimesse, %d «Annulla»: ognuna coi suoi voti, la rimasta torna oggi %s %s' % (rim, ann, no, primo or '')); pg.context.close()
    # R3b: la risposta corretta non fa una carta nuova: la storia è una, prima e dopo «Rimetti»
    q = nuovo(b); q.evaluate("() => G.mazzo('mz-n', 'Vitamine')")
    for i, (f, r) in enumerate((('Which organ stores vitamin A?', 'The liver'), ('Which organ stores vitamin A?', 'The liver (stellate cells)'), ('Which organ stores vitamin D?', 'Fat'))): ora(q, -9 + i * 2); q.evaluate("([f, r]) => { G.aggiungi('mz-n', f, r); G.vota(f, 3); }", [f, r])
    ora(q); q.evaluate(RIAPRI); r = q.evaluate(TOLTE); q.evaluate("async () => { await ImportaCarte.rimetti(ImportaCarte.tolte()[0]); }"); v = q.evaluate("() => [ImportaCarte.tolte().length, G.log(G.di('Which organ stores vitamin A?')).length, G.log(G.di('Which organ stores vitamin D?')).length]")
    ok(r == [['Which organ stores vitamin A?', 2, 'Which organ stores vitamin D?']] and v == [0, 2, 1], 'R3 risposta corretta e poi carta sostituita: una voce sola coi 2 ripassi, rimessa resta una %s %s' % (r, v)); q.context.close()
    # R4
    d = Drive(); a, c = nuovo(b, d), nuovo(b, d); fila(a); pari = lambda n=1: [(ora(x), sync(x)) for _ in range(n) for x in (a, c)]
    CONT = "() => [ImportaCarte.tolte().map(t => t.c.f.slice(26, -1)).sort().join(), ...['II', 'III', 'VI'].map(n => { const c = Carte.carte().find(x => x.f === 'Che cosa innerva il nervo ' + n + '?'); return c ? G.log(c).length : null; })]"
    pari(2); r = a.evaluate(CONT), c.evaluate(CONT); ok(r[0] == r[1] == ['II,III,IV,V', None, None, 6], 'R4 lo stesso elenco sui due dispositivi %s' % (r,))
    RIM = "async n => { window._a = await ImportaCarte.rimetti(ImportaCarte.tolte().find(t => t.c.f.endsWith(' ' + n + '?'))); }"
    ora(a); a.evaluate(RIM, 'III'); pari(3); r = a.evaluate(CONT), c.evaluate(CONT); ok(r[0] == r[1] == ['II,IV,V', None, 2, 4], 'R4 rimesso il III: 2 ripassi suoi, il VI scende da 6 a 4, su tutti e due %s' % (r,))
    ora(c); c.evaluate(RIM, 'II'); pari(2); ora(c); c.evaluate("() => window._a()"); pari(3); r = a.evaluate(CONT), c.evaluate(CONT); ok(r[0] == r[1] == ['II,IV,V', None, 2, 4], 'R4 rimesso il II, sincronizzato e poi annullato: come prima su tutti e due %s' % (r,))
    ora(c); c.evaluate(RIM, 'II'); pari(3); r = a.evaluate(CONT), c.evaluate(CONT); ok(r[0] == r[1] == ['IV,V', 1, 2, 3], 'R4 e rimesso di nuovo %s' % (r,))
    a.evaluate("() => vaiStudio('carte')"); a.locator('[data-sostituite] button').click(); a.get_by_role('button', name='Lascia così: ' + N % 'IV').click(); a.wait_for_function("() => document.querySelectorAll('.sostituita').length === 1"); pari(2)
    for x in (a, c): x.reload(); x.wait_for_selector('.tabbar'); x.evaluate(VECCHIA); x.evaluate(PRONTO)
    r = a.evaluate(CONT), c.evaluate(CONT); ok(r[0] == r[1] == ['V', 1, 2, 3], 'R4 «Lascia così» sul IV: resta fuori dall’elenco dopo la riapertura, su tutti e due %s' % (r,)); a.context.close(); c.context.close()
    # R5
    for larg, scala in ((360, 1), (390, 1), (412, 1), (430, 1), (360, 1.25)):
        q = nuovo(b); q.set_viewport_size({'width': larg, 'height': 740}); fila(q); q.evaluate("s => { Stato.salva({ ...imp(), scala: s }, true); applicaTema(); vaiStudio('carte'); }", scala); q.wait_for_selector('[data-sostituite]')
        t = q.locator('[data-sostituite]').inner_text().split('\n'); fuori = "() => [...document.querySelectorAll('[data-sostituite] *, .foglio *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1 || e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow === 'hidden'); }).length"
        f1 = q.evaluate(fuori); q.locator('[data-sostituite] button').click(); q.wait_for_selector('.sostituita'); q.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); f2 = q.evaluate(fuori); alt = q.evaluate("() => Math.min(...[...document.querySelectorAll('.sostituita .btn')].map(e => e.getBoundingClientRect().height))")
        righe = q.locator('.sostituita').nth(1).inner_text(); ok(t[:2] == ['4 carte sostituite per errore', 'Sparite aggiungendone una simile'] and not f1 and not f2 and alt >= 44, 'R5 %d px, testo %s: niente fuori, pulsanti da %d px %s' % (larg, scala, alt, t))
        if larg == 360 and scala == 1:
            dett = [x for x in righe.split('\n') if x]; print('      ', dett)
            ok(dett[0] == N % 'III' and dett[2] == 'Nervi cranici · tolta il 10 dic · 2 ripassi' and dett[3] == 'Al suo posto: «%s»' % (N % 'VI') and dett[-2:] == ['Rimetti', 'Lascia così'], 'R5 la carta come nello schizzo approvato')
            if os.environ.get('FOTO'): q.screenshot(path=os.environ['FOTO'] + '/foglio.png')
            q.get_by_role('button', name='Rimetti: ' + N % 'III').click(); q.wait_for_function("() => document.querySelectorAll('.sostituita').length === 3"); av = q.locator('.avviso').last; ok('Carta rimessa.' in av.inner_text() and 'Annulla' in av.inner_text(), 'R5 avviso «Carta rimessa.» con «Annulla»')
            av.get_by_role('button', name='Annulla').click(); q.wait_for_function("() => document.querySelectorAll('.sostituita').length === 4")
            for i in range(4): q.locator('.sostituita .btn:not(.neutro)').first.click(); q.wait_for_function("n => document.querySelectorAll('.sostituita').length === n", arg=3 - i)
            q.wait_for_function("() => !document.querySelector('.foglio') && !document.querySelector('[data-sostituite]')"); ok(q.evaluate("() => Carte.carte().length") == 5, 'R5 «Annulla» la rimette in elenco; rimesse tutte, il foglio si chiude, la riga sparisce e le carte sono 5')
        q.context.close()
    # R7 (25/12): con l'elenco aperto la carta viene rimessa da un altro dispositivo: «Lascia così» e «Rimetti» non la rieliminano e non la toccano più
    for t in ('Lascia così: ', 'Rimetti: '):
        q = nuovo(b); fila(q); q.evaluate("() => vaiStudio('carte')"); q.locator('[data-sostituite] button').click(); q.locator('.sostituita').first.wait_for(); k = q.evaluate("f => { const r = JSON.parse(JSON.stringify([...Stato.rec.values()].find(x => x.f === f && x.deleted))); delete r.deleted; r.sost = r.updatedAt; r.esito = 'r'; r.updatedAt = Date.now() + 5; Stato.unisci([r], 'unisci', true); return r.id; }", N % 'III')
        STA = "id => { const r = Stato.rec.get(id); return [!r.deleted, r.updatedAt, r.esito]; }"; p = q.evaluate(STA, k); ora(q); q.get_by_role('button', name=t + N % 'III').click(); q.wait_for_function("() => document.querySelectorAll('.sostituita').length === 3"); r = q.evaluate(STA, k); ok(r == p and r[0], 'R7 «%s» su una carta già rimessa altrove: resta com’è %s' % (t[:-2], [p, r])); q.context.close()
    # R6
    q = dispositivo(b, BASE, Drive()); a_mano(q); q.evaluate("() => { Stato.salva({ id: 'mz-v', type: 'mazzo', nome: 'V', updatedAt: 0 }); Stato.salva({ id: 'cr-v', type: 'carta', mazzo: 'mz-v', tipo: 'base', f: 'D?', r: 'R', updatedAt: 0 }); vaiStudio('carte'); }"); q.wait_for_selector('.mazzo-riga'); q.wait_for_function("() => typeof Taratura !== 'undefined'")
    ok(q.evaluate("() => typeof ImportaCarte") == 'undefined', 'R6 senza carte eliminate da guardare non si scarica niente'); b.close()
esito()
