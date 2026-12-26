"""N59.2 (26/12/2026, via B): la Home come mappa che si scompone (rami.js), dietro l'interruttore. Dati finti: tre piani, un esame, impegni.
- R1 spento: Oggi di sempre, il pezzo non si carica; R2 acceso: 3-5 blocchi, uno solo principale, e i numeri sono quelli dell'app (step, ritardo, esame);
- R3 Oggi si scompone senza perdere niente: le parti della giornata, sommate, fanno il totale; R4 una voce: le stesse azioni del menu «⋯»; la spunta segna lo step, la seconda lo toglie;
- R5 si risale: antenati, tasto Indietro del telefono, barra; R6 un ramo che non c'è più si chiude da sé; R7 «Inizia» fa la durata scelta e comincia da ciò che c'è scritto;
- R8 44 px e niente fuori schermo a 360, 414, 820 e 1180 px, chiaro e scuro, testo grande; R9 «Riduci movimento»: nessuna animazione; R10 il fuoco va sul titolo del livello; R11 senza dati: «Inizia in 3 passi»;
- R12 «Adesso» dà una risposta sola: in Oggi è in evidenza la stessa attività, anche quando il motore non propone niente; R13 giornata chiusa: detta a parole, con la spunta verde;
- N59.10 (26/12, la bozza dell'utente è il modello): R16 testata a linea, freccia e nome del livello, guida nell'ingranaggio, carta liscia; R17 a 360×780 la Home sta in una schermata e gli avvisi restano; R18 «Inizia la giornata» è un ramo di Oggi;
  R19 dentro l'argomento i rami dei materiali, tratteggiati se da creare, e nessuna azione del menu persa; R20 senza il campo in fondo a Oggi, Wind e «+» creano le stesse cose;
- R14 l'interruttore si accende e si spegne da Altro senza ricaricare, vale solo qui e regge la riapertura; R15 se il pezzo non arriva resta l'Oggi di sempre."""
from playwright.sync_api import sync_playwright
import os, re, sys
from comune import servi, ruolo_url, chiudi_rete, attesa
from comune_ricalcola import CREA
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
SEMINA = """async () => { const k = ymd(oggi()), s = r => Stato.salva({ updatedAt: 0, ...r }, true);
  s({ id: 'es-1', type: 'esame', nome: 'Test di prova', data: ymd(piuGiorni(oggi(), 14)), materie: ['BIO', 'CHI', 'FIS'] });
  s({ id: 'ev-1', type: 'evento', titolo: 'Palestra', inizio: k + 'T18:30', fine: k + 'T19:30', tuttoIlGiorno: false, categoriaId: 'cat-salute' });
  s({ id: 'ta-1', type: 'task', titolo: 'Stampare il programma', scadenza: k, priorita: 0, fatto: false });
  s({ id: 'ta-0', type: 'task', titolo: 'Comprare i quaderni', scadenza: ymd(piuGiorni(oggi(), -2)), priorita: 0, fatto: false }); await Stato.scritto(); }"""
ACCENDI = "async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('oggi'); }"
MALE = """() => { const m = document.querySelector('main'), v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, o = [];
  for (const e of m.querySelectorAll('.rm button')) { const b = v(e); if (b && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + (e.getAttribute('aria-label') || e.innerText).slice(0, 30) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of m.querySelectorAll('.rm *')) { const b = v(e); if (b && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20)); }
  for (const e of m.querySelectorAll('.rm b, .rm small, .rm h2')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 30));
  return o; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(dati=True, **k):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', **k); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        if dati:
            for x in (['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1'], ['CHI', 'Chimica', 8, 16, {'gradino': 1}, 'ai-r2'], ['FIS', 'Fisica', 8, 16, {'gradino': 1}, 'ai-r3']): g.evaluate(CREA, x)
            g.evaluate('() => Stato.scritto()'); g.clock.set_system_time('2027-01-13T09:20:00+01:00'); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate('() => Studio.pronto()'); g.evaluate(SEMINA)
        g.evaluate("() => vai('oggi')"); return g
    casa = lambda: pg.click('.tabbar button >> nth=0')
    ramo = lambda t: pg.locator('.rm-apri', has_text=re.compile(t)).first.click()
    testi = lambda: pg.evaluate("() => [...document.querySelectorAll('.rm-b')].map(e => e.innerText.replace(/\\s+/g, ' ').trim())")
    tronco = lambda: pg.inner_text('.rm-tronco')
    pg = pagina(); ok(pg.locator('.oggi .adesso').count() == 1 and pg.evaluate("() => typeof Rami") == 'undefined' and not pg.locator('#rm-stili').count(), 'R1 spento: Oggi di sempre, niente pezzo nuovo né suoi stili')
    pg.evaluate(ACCENDI); pg.wait_for_selector('.rm-min'); t = testi(); n = pg.evaluate("() => { const s = stepDiOggi(), e = esameVicino(); return { f: s[0], tot: s[1], rit: Studio.inRitardo().length, gg: giorniA(e.data) }; }")
    ok(3 <= len(t) <= 5 and pg.locator('.rm-b.capo').count() == 1 and pg.locator('.rm .btn:not(.neutro)').count() == 1, 'R2 %d blocchi, uno principale, un solo pulsante pieno' % len(t), t)
    ok('%d su %d' % (n['f'], n['tot']) in t[1] and '%d giorni' % n['gg'] in t[2] and n['rit'] > 0 and '%d attività' % n['rit'] in t[3], 'R2 step di oggi, esame e ritardo come nell’app (%s)' % n, t)
    u = pg.evaluate("() => StudiaOra.componi(StudiaOraUI.adesso().minuti).filter(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo')[0].titolo"); ok(pg.inner_text('.capo .rm-tx b') in u, 'R7 «Adesso» nomina la prima attività della sessione (%s)' % u, t[0])
    # R16, R17: la testata, la carta e la misura della bozza
    z = pg.evaluate("() => { const c = (q, p) => getComputedStyle(document.querySelector(q), p), m = document.querySelector('main'); return { piu: c('.piu-testa').backgroundColor, aiuto: document.querySelectorAll('.aiuti-btn').length, ord: [...document.querySelectorAll('.testata-azioni button')].sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left).map(b => b.className.match(/piu|rm-ing/)?.[0] || b.getAttribute('aria-label')), punti: c('body', '::before').display, tinta: c('#app', '::before').display, alto: m.scrollHeight - m.clientHeight }; }")
    ok(z['piu'] == 'rgba(0, 0, 0, 0)' and not z['aiuto'] and z['ord'] == ['piu', 'Cerca', 'rm-ing'] and z['punti'] == z['tinta'] == 'none', 'R16 «+», lente e ingranaggio a linea, senza «?», su carta liscia', z)
    pieno = pg.evaluate("() => PianiAI.caricoGiorno(ymd(oggi()))?.innerText || ''"); ok(z['alto'] <= 0 and pieno and 'Giornata piena' in t[1], 'R17 tutta la Home a 360×780 senza scorrere, e la giornata piena si dice (%s)' % pieno[:40], [z, t])
    capo = lambda: pg.inner_text('.capo .rm-tx b'); prima = capo(); sott = pg.inner_text('.capo .rm-tx small'); ramo('^Oggi'); pg.wait_for_selector('.fila'); ok(capo() == prima and pg.inner_text('.capo .rm-tx small') == sott and pg.locator('.capo').count() == 1 and 'Adesso' in pg.inner_text('.capo'), 'R12 Home e Oggi danno la stessa risposta, con lo stesso sottotitolo: «%s», «%s»' % (prima, sott), [capo(), pg.inner_text('.capo .rm-tx small')])
    z = pg.evaluate("() => { const m = document.querySelector('main'); m.scrollTop = 1e6; const b = [...document.querySelectorAll('.rm-b')].pop().getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(); m.scrollTop = 0; return Math.round(t.top - b.bottom); }"); ok(z >= 8, 'R8 in fondo a Oggi l’ultimo riquadro si vede intero, %d px sopra la barra' % z, z)
    z = pg.evaluate("() => [...document.querySelectorAll('.rm-min button')].map(b => { const r = document.createRange(); r.selectNodeContents(b); const t = r.getBoundingClientRect(), q = b.getBoundingClientRect(); return Math.abs(t.left + t.right - q.left - q.right) / 2; })"); ok(z and max(z) <= 1, 'R16 le durate sono centrate nel loro tasto', z)
    t = testi(); somma = [0, 0]; ok(pieno[2:40].strip() in pg.inner_text('.rm > :first-child') and 'Come hai dormito?' in t[0], 'R17 R18 dentro Oggi: l’avviso intero è la prima cosa, il primo ramo è «Come hai dormito?»', t)
    for x in t:
        m = re.search(r'(?:Mattina|Pomeriggio|Sera|Senza orario) (\d+) su (\d+)', x)
        if m: somma[0] += int(m[1]); somma[1] += int(m[2])
    imp = sum(int(m[1]) for m in (re.search(r'(\d+) impegn', x) for x in t) if m)
    ok(somma == [n['f'], n['tot']] and imp == 3, 'R3 le parti della giornata fanno il totale: %s, e i 3 impegni ci sono' % somma, t)
    ok(any('1 scaduto' in x for x in t), 'R3 il promemoria scaduto si dice a parole', t); ok(pg.evaluate("() => document.activeElement === document.querySelector('.testata h1')") and pg.inner_text('.testata h1') == 'Oggi', 'R10 il fuoco è sul titolo del livello')
    ok(pg.get_by_role('button', name='Torna a Home').count() == 1 and not pg.locator('.rm-avi').count() and pg.locator('.piu-testa').count() == 1, 'R16 al primo livello: freccia, nome e «+», senza pastiglie')
    pg.locator('.rm-apri', has_text='Come hai dormito?').click(); ok(attesa(pg.wait_for_selector, '.foglio', timeout=8000), 'R18 apre «Inizia la giornata»'); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.foglio')")
    ramo('^dalle.*Mattina|Mattina'); pg.wait_for_function("() => /Mattina/.test(document.querySelector('.rm-tronco').innerText)"); t = testi(); rip = next((x for x in t if re.search(r'\d+ ripassi', x)), '')
    nm = pg.evaluate("() => studioDiOggi().filter(x => x.v.ora && x.v.ora < '13').length"); ok(len([x for x in t if 'ripassi' not in x]) + int((re.search(r'(\d+) ripassi', rip) or [0, 0])[1]) == nm, 'R3 la mattina ha tutte le sue %d voci' % nm, t)
    # una voce
    k = pg.evaluate("() => { const x = studioDiOggi().filter(y => !y.v.speciale && !y.v.isRipassoFSRS && y.v.ora < '13').sort((a, b) => a.v.ora < b.v.ora ? -1 : 1)[0]; window.__x = x; return x.v.k; }")
    fatto = lambda: pg.evaluate("() => Studio.stepFatto(__x.v.k, __x.p)")
    pg.locator('.rm-b:not(:has(.rm-pz)) > .rm-apri').first.click(); pg.wait_for_selector('.rm-piedi'); tit = pg.inner_text('.testata h1'); ok(pg.evaluate("() => { const f = document.querySelector('.rm-su').getBoundingClientRect(), i = document.querySelector('.rm-ing').getBoundingClientRect(); return i.top < f.bottom && i.left >= f.right; }") and pg.evaluate("() => { const h = document.querySelector('.rm-su h1'), v = h.textContent; h.textContent = 'La concentrazione'; const r = document.createRange(); r.selectNodeContents(h); const n = new Set([...r.getClientRects()].map(q => Math.round(q.top))).size; h.textContent = v; return n; }") == 1, 'R16 anche col nome dell’argomento i pulsanti restano sulla riga del titolo'); ok(tit.split(' (')[0] in pg.evaluate("() => __x.v.t") and not pg.locator('.piu-testa').count(), 'R4 si apre la voce toccata (%s)' % tit); ok(pg.evaluate("() => { const e = document.querySelector('.rm'), d = document.createElement('i'), c = x => { d.style.color = x; return getComputedStyle(d).color; }; e.append(d); const u = c(coloreChiave(__x.v.k)) === c('var(--c)'); d.remove(); return u; }"), 'R16 filo e rami dell’argomento hanno il colore della materia'); pg.wait_for_function("() => typeof StudioNuovo !== 'undefined' && document.querySelectorAll('.rm-b').length >= 4"); t = [x.split('\n')[0] for x in pg.locator('.rm-tx b').all_inner_texts()]
    voci = pg.evaluate("() => MenuLungo.voce(__x.v, __x.p, __x.g).map(a => a.t.replace(' su ' + __x.v.t, '')).filter(t => t !== 'Sposta')")
    pg.get_by_role('button', name='Altre azioni').click(); pg.wait_for_selector('.tendina-menu'); altre = [x.strip() for x in pg.locator('.tendina-menu button').all_inner_texts()]; pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.tendina-menu')")
    RAMO = {'Quiz': 'Quiz', 'Lezione con Wind': 'Lezione', 'Flashcard': 'Flashcard', 'Nuovo appunto': 'Appunti e mappa', 'Studia': 'Libri'}; perse = [x for x in voci if x not in altre and x not in t and RAMO.get(x) not in t]
    ok(not perse and {'Quiz', 'Flashcard', 'Appunti e mappa', 'Libri'} <= set(t) and len(t) <= 6, 'R19 rami %s; in «Altre azioni» %s: nessuna azione del menu persa' % (t[1:], altre), [voci, perse, t])
    # la stessa prova su ogni menu diverso che il piano sa dare (lezione, elaborazione, ripasso, trasferimento…)
    giro = pg.evaluate("() => { const v = new Map(); for (const p of Studio.pianiAttivi()) for (const g of p.giorni) for (const x of g.voci) if (!x.speciale) { const m = MenuLungo.voce(x, p, g).map(a => a.t.replace(' su ' + x.t, '')); v.set(m.join('|').replace(/\\d+/g, ''), { id: 'v|' + p.id + '|' + x.k, m }); } return [...v.values()]; }"); buchi = []; lunghe = []
    for y in giro:
        pg.evaluate("id => { RamiPezzi.taglia(0); RamiPezzi.apri(id)(); }", y['id']); pg.wait_for_selector('.rm-piedi'); pg.get_by_role('button', name='Altre azioni').click(); pg.wait_for_selector('.tendina-menu'); al = [q.strip() for q in pg.locator('.tendina-menu button').all_inner_texts()]; pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.tendina-menu')"); tt = [q.split('\n')[0] for q in pg.locator('.rm-tx b').all_inner_texts()]
        lunghe += [al] if len(al) > 7 else []; buchi += [[y['id'][-24:], q, tt, al] for q in y['m'] if q != 'Sposta' and q not in al and q not in tt and RAMO.get(q) not in tt]
    ok(not lunghe, 'R19 «Altre azioni» ha al massimo 7 voci', lunghe); ok(len(giro) >= 4 and not buchi, 'R19 %d menu diversi nel piano: nessuna azione persa in nessuno' % len(giro), buchi[:4]); pg.evaluate("k => { RamiPezzi.taglia(0); for (const x of ['oggi', 'f|Mattina', k]) RamiPezzi.apri(x)(); }", pg.evaluate("() => 'v|' + __x.p.id + '|' + __x.v.k")); pg.wait_for_selector('.rm-piedi')
    ok(pg.locator('.rm-b.tratteggio', has_text='Da creare').count() >= 2 and all(pg.locator('.rm-piedi .btn', has_text=x).count() == 1 for x in ('Chiedi a Wind', 'Segna fatto', 'Sposta')), 'R19 «Da creare» tratteggiati; sotto Chiedi a Wind, Segna fatto, Sposta', testi())
    pg.evaluate("async () => { Stato.salva({ id: 'ap-n59', type: 'appunto', titolo: 'Schema a matita', testo: 'Prova', sub: __x.v.k, subMano: 1 }); await Stato.scritto(); vai('oggi'); }"); r = pg.locator('.rm-b', has_text='Appunti e mappa'); ok(attesa(pg.wait_for_function, "() => [...document.querySelectorAll('.rm-b:not(.tratteggio)')].some(e => /Appunti e mappa/.test(e.innerText))", timeout=8000), 'R19 con un appunto il ramo non è più tratteggiato', testi())
    r.locator('.rm-apri').click(); pg.wait_for_selector('.fila'); l = testi(); ok('Schema a matita' in l[0] and any('Nuovo appunto' in x for x in l) and any('Nuova mappa' in x for x in l), 'R19 dentro il ramo: ciò che c’è, poi come aggiungerne', l); pg.click('.indietro'); pg.wait_for_selector('.rm-piedi')
    pg.get_by_role('button', name='Chiedi a Wind').click(); pg.wait_for_selector('.masc-corpo'); ok(attesa(pg.wait_for_function, "t => document.querySelector('.masc-corpo input').value.includes(t)", arg=tit, timeout=5000), 'R19 Wind si apre già sull’argomento'); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.masc-corpo')")
    pg.get_by_role('button', name='Segna fatto').click(); pg.wait_for_selector('text=Segna da fare'); a = fatto(); pg.get_by_role('button', name='Segna da fare').click(); pg.wait_for_selector('text=Segna fatto'); ok(a and not fatto(), 'R4 «Segna fatto» segna lo step, «Segna da fare» lo toglie')
    # si risale
    q = pg.locator('.rm-avi button').all_inner_texts(); pg.go_back(); pg.wait_for_function("() => /Mattina/.test(document.querySelector('.rm-tronco').innerText)"); ok(q == ['Home', 'Oggi', 'Mattina'] and pg.inner_text('.testata h1') == 'Mattina', 'R5 gli antenati in ordine, e Indietro del telefono sale di uno (%s)' % q)
    pg.locator('.rm-avi button').first.click(); pg.wait_for_selector('.rm-min'); ramo('^Esame'); pg.wait_for_function("() => /Test di prova/.test(document.querySelector('.rm-tronco').innerText)"); casa(); pg.wait_for_selector('.rm-min'); ok(not pg.locator('.rm-su, .rm-avi').count(), 'R5 dal primo antenato e dalla barra si torna alla Home')
    # rimaste indietro: la spunta toglie la riga; finite tutte, il ramo si chiude
    ramo('^Rimaste indietro'); pg.wait_for_selector('.fila'); pg.locator('.rm-tk').first.click(); ok(attesa(pg.wait_for_function, "n => new RegExp('^' + (n - 1) + ' ').test(document.querySelector('.rm-tronco').innerText)", arg=n['rit'], timeout=8000), 'R6 la spunta toglie la voce dal ritardo')
    pg.evaluate("async () => { for (const p of Studio.pianiAttivi()) for (const g of p.giorni) for (const v of g.voci) if (!v.speciale && Studio.dataVoce(v, g, p.id) < ymd(oggi()) && !Studio.stepFatto(v.k, p)) Studio.segnaStepAMano(v.k, p, true); }"); pg.wait_for_selector('.rm-min')
    ok(not pg.locator('.rm-su').count() and len(testi()) == 3, 'R6 senza più ritardi si torna alla Home, e il blocco non c’è', testi())
    # misure
    male = []
    for tema in ('chiaro', 'scuro'):
        for w, hh in ((360, 780), (414, 896), (820, 1180), (1180, 820)):
            for sc in (1, 1.3):
                pg.set_viewport_size({'width': w, 'height': hh}); pg.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); if (typeof applicaTema === 'function') applicaTema(); }", [tema, sc]); pg.wait_for_function("s => Math.abs(parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--scala') || 1) - s) < .01", arg=sc); casa(); pg.wait_for_selector('.rm-min')
                for v in ('', '^Oggi', '^Esame'):
                    if v: ramo(v); pg.wait_for_selector('.rm-su')
                    male += ['%s %dx%d x%s %s: %s' % (tema, w, hh, sc, v, y) for y in pg.evaluate(MALE)]
                    if v: casa(); pg.wait_for_selector('.rm-min')
    ok(not male, 'R8 44 px, niente fuori schermo né tagliato: 4 schermi, 2 temi, testo normale e grande', male[:8])
    pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => { Stato.salva({ ...imp(), tema: 'chiaro', scala: 1 }); }"); casa(); pg.wait_for_selector('.rm-min')
    pg.get_by_role('button', name='50 minuti').click(); pg.wait_for_selector('[aria-label="50 minuti"][aria-pressed=true]'); prima = pg.inner_text('.capo .rm-tx b'); pg.get_by_role('button', name='Inizia', exact=True).click(); pg.wait_for_function('() => !!sessioneAperta()'); s = pg.evaluate("() => { const s = sessioneAperta(); return [s.minuti, s.voci.filter(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo')[0].titolo]; }")
    ok(s[0] == 50 and prima in s[1], 'R7 «Inizia» avvia 50 minuti e comincia da «%s»' % prima, s)
    pg = pagina(reduced_motion='reduce'); pg.evaluate(ACCENDI); pg.wait_for_selector('.rm-min'); ramo('^Oggi'); pg.wait_for_selector('.fila'); ok(pg.evaluate("() => getComputedStyle(document.querySelector('.pagina.rm')).animationName") == 'none', 'R9 «Riduci movimento»: il livello non si muove')
    # R20: ciò che si scriveva nel campo in fondo a Oggi si fa da Wind, senza chiave, e dal «+»
    pg = pagina(); pg.evaluate(ACCENDI); pg.wait_for_selector('.rm-min'); ramo('^Oggi'); pg.wait_for_selector('.fila'); senza = not pg.locator('.rapido').count(); nuovi = "() => Stato.tutti('evento').filter(e => /dentista/i.test(e.titolo)).map(e => e.inizio)"
    pg.click('.rm-wind'); pg.fill('.masc-corpo input', 'Dentista domani alle 15'); pg.keyboard.press('Enter'); fatto2 = attesa(pg.wait_for_function, "() => Stato.tutti('evento').some(e => /dentista/i.test(e.titolo))", timeout=8000); ok(senza and fatto2 and pg.evaluate(nuovi) == ['2027-01-14T15:00'], 'R20 Wind senza chiave crea «Dentista domani alle 15»', [senza, pg.evaluate(nuovi), pg.inner_text('.masc-corpo')[-200:]]); pg.keyboard.press('Escape')
    pg.wait_for_function("() => !document.querySelector('.masc-corpo')"); ok(pg.inner_text('.testata h1') == 'Oggi', 'R20 chiusa la chat si è ancora dentro Oggi', pg.inner_text('.testata h1')); pg.click('.piu-testa'); pg.wait_for_selector('dialog[open]'); d = pg.inner_text('dialog[open]'); ok(all(x in d for x in ('Evento', 'Promemoria', 'Appunto', 'Mappa')), 'R20 «+» apre evento, promemoria, appunto e mappa', d); pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('dialog[open]')")
    pg.evaluate("() => { localStorage.setItem('imc-mascotte', '0'); vai('oggi'); }"); c = attesa(pg.wait_for_selector, '.rm .rapido', timeout=5000); sp = pg.evaluate("() => { const m = document.querySelector('main'); m.scrollTop = 1e6; const r = document.querySelector('.rm .rapido'); return r ? document.querySelector('.tabbar').getBoundingClientRect().top - r.getBoundingClientRect().bottom : -1; }"); ok(c and sp >= 12 and not pg.locator('.rm-wind').count(), 'R20 con Wind spento il campo in Oggi resta, staccato dalla barra (%d px)' % sp, sp)
    # R17: Modalità esame e «Com'è andato» non spariscono
    pg = pagina(); pg.evaluate(ACCENDI); pg.wait_for_selector('.rm-min'); pg.evaluate("() => { Stato.salva({ ...Stato.prendi('es-1'), data: ymd(piuGiorni(oggi(), 2)) }); vai('oggi'); }"); a = testi(); due = ['Giornata piena' in a[1] or not pg.evaluate('() => !!avvisiOggi()[0]'), 'Solo ripasso' in a[2]]; ramo('^Esame'); pg.wait_for_function("() => document.querySelector('.testata h1').textContent === 'Esame'")
    ok(pg.evaluate('() => !!avvisiOggi()[0]') and all(due) and pg.locator('.rm .oggi-modo button', has_text='Spegni').count() == 1, 'R17 giornata piena e «Modalità esame» insieme: ognuna nel suo blocco; intera e con «Spegni» dentro Esame', a); casa(); pg.evaluate("() => { Stato.salva({ ...Stato.prendi('es-1'), data: ymd(piuGiorni(oggi(), -1)) }); vai('oggi'); }")
    ok(pg.locator('.rm > .oggi-esito button', has_text='Rispondi').count() == 1, 'R17 il giorno dopo «Com’è andato» si chiede in Home', pg.inner_text('.rm')[-200:])
    # R12 bis, R13: restano solo lezioni che il motore non vede; poi niente
    pg = pagina(); pg.evaluate(ACCENDI); pg.wait_for_selector('.rm-min')
    pg.evaluate("async () => { for (const x of studioDiOggi()) if (x.v.isRipassoFSRS && !x.fatto) Studio.segnaStepAMano(x.v.k, x.p, true); for (const p of Studio.pianiAttivi()) for (const g of p.giorni) for (const v of g.voci) if (!v.speciale && Studio.dataVoce(v, g, p.id) < ymd(oggi()) && !Studio.stepFatto(v.k, p)) Studio.segnaStepAMano(v.k, p, true); await Stato.scritto(); vai('oggi'); }")
    pg.wait_for_function("() => typeof StudiaOraUI !== 'undefined' && document.querySelector('.capo .rm-tx b') && studioDiOggi().every(x => !x.v.isRipassoFSRS || x.fatto)"); z = pg.evaluate("() => ({ mot: StudiaOraUI.adesso().minuti, resta: studioDiOggi().filter(x => x.fatto === false).length, passate: studioDiOggi().filter(x => x.fatto === false && x.v.ora && x.v.ora < '09:20').map(x => Studio.nomeVoce(x.v)).sort() })"); prima = capo(); ramo('^Oggi'); pg.wait_for_selector('.fila')
    ok(z['resta'] > 0 and prima != 'Niente in scadenza' and capo() == prima, 'R12 %d da fare e motore a %d minuti: «Adesso» dice «%s», come Oggi' % (z['resta'], z['mot'], prima), [prima, testi()])
    ok(any(prima.split(' (')[0] in x for x in z['passate']), 'R12 è un’attività con l’orario già passato: non si salta (%d prima delle 09:20)' % len(z['passate']), [prima, z['passate']])
    pg.evaluate("async () => { for (const x of studioDiOggi()) if (x.fatto === false) Studio.segnaStepAMano(x.v.k, x.p, true); await Stato.scritto(); }"); pg.wait_for_function("() => { const [f, t] = stepDiOggi(); return t && f === t; }"); casa(); pg.wait_for_function("() => /Tutto fatto/.test(document.querySelector('.rm').innerText)")
    o = pg.locator('.rm-b', has_text='Tutto fatto'); ok(o.count() == 1 and o.locator('.rm-ok').count() == 1 and pg.locator('.rm-ok').count() == 1, 'R13 giornata chiusa: «Tutto fatto» e una spunta verde', testi()); ramo('^Oggi'); pg.wait_for_selector('.fila'); ok(pg.locator('.rm-ok').count() >= 2 and any('Tutto fatto' in x for x in testi()), 'R13 anche le parti della giornata', testi())
    # R12 ter: il motore parte dalle flashcard, che non sono una voce del piano di oggi
    pg = pagina(); pg.evaluate("async () => { const g = ymd(oggi()); Stato.salva({ id: 'mz-1', type: 'mazzo', nome: 'Biologia' }, true); for (let i = 0; i < 4; i++) Stato.salva({ id: 'ca-' + i, type: 'carta', tipo: 'base', mazzo: 'mz-1', f: 'Domanda ' + i, r: 'Risposta ' + i }, true); await Stato.scritto(); }"); pg.evaluate(ACCENDI); pg.wait_for_selector('.rm-min')
    u = pg.evaluate("() => { const v = StudiaOra.componi(StudiaOraUI.adesso().minuti).filter(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo'); return [v[0].tipo, v.map(x => x.tipo)]; }"); prima = capo(); ramo('^Oggi'); pg.wait_for_selector('.fila'); ok(capo() == prima and pg.locator('.capo').count() == 1, 'R12 il motore parte da «%s» (%s): in Oggi è in evidenza quella' % (prima, u[0]), [u, capo()])
    # R14
    pg = pagina(); pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }"); sel = pg.locator('label, .riga, .campo', has_text='Nuovo layout (in prova)').locator('select').last; sel.wait_for(); prima = pg.evaluate("() => JSON.stringify(imp())")
    pg.evaluate("() => { window.__sa = Dominio.senzaAI(); localStorage.setItem('imc-groq-chiave', 'gsk_finta'); vai('altro'); }"); pg.wait_for_selector('.set-pilota'); ok(pg.evaluate("() => __sa && !Dominio.senzaAI()") and attesa(sel.wait_for, timeout=5000), 'R14 l’interruttore c’è anche con una chiave AI'); pg.evaluate("() => { localStorage.removeItem('imc-groq-chiave'); vai('altro'); }"); sel.wait_for()
    sel.select_option('si'); pg.wait_for_function("() => typeof Rami !== 'undefined' && document.querySelector('.tabbar').innerText.includes('Home')"); casa(); pg.wait_for_selector('.rm-min'); a = pg.evaluate("() => JSON.stringify(imp())") == prima; ok(a and pg.inner_text('h1') == 'Home', 'R14 acceso da Altro: Home in alto e nella barra, impostazioni sincronizzate intatte')
    pg.reload(); ok(attesa(pg.wait_for_selector, '.rm-min'), 'R14 resta acceso dopo la riapertura'); pg.evaluate("() => { UI.altroSez = 'studio'; vai('altro'); }"); sel.wait_for(); sel.select_option('no'); pg.wait_for_function("() => document.querySelector('.tabbar').innerText.includes('Oggi')"); casa(); pg.wait_for_selector('.oggi .adesso'); ok(not pg.locator('.rm').count(), 'R14 spento da Altro: torna l’Oggi di sempre')
    # R15, R11
    for f in ('rami-voci.js', 'home-nuova.js'):
        pg = pagina(); pg.route('**/%s*' % f, lambda x: x.abort()); pg.evaluate("() => localStorage.setItem('imc-rami', '1')"); pg.reload(); pg.wait_for_selector('.oggi .adesso', timeout=60000); ok(not pg.locator('.rm').count(), 'R15 %s non arriva: Oggi di sempre' % f)
    pg = pagina(dati=False); pg.evaluate("() => localStorage.setItem('imc-rami', '1')"); pg.reload(); pg.wait_for_selector('.inizia-3'); ok(not pg.locator('.rm').count(), 'R11 senza dati: «Inizia in 3 passi»')
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
