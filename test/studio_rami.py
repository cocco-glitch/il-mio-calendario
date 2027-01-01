"""N59.4 (26/12/2026, sì dell'utente: «costruisci Studio così, con il cerchio verde acqua»): Studio e Home › Oggi, un giorno alla volta (07-rami3giorno.ts, nel pezzo rami-voci).
- S1 la regola dell'anello, una funzione sola, coi casi limite: niente in programma, un minuto prima e dopo la fine, senza orario, mezzanotte, due piani, terzi esatti;
- S2 la striscia dice a voce gli stessi numeri dell'app; un altro giorno mostra le sue attività, tutte; S3 un tocco apre la schermata dell'argomento, col suo comando sopra la barra, e «Indietro» riporta al punto toccato (31/12, N92);
- S4 dentro «I tuoi piani»: ognuno col suo conto, Tutto il piano (le settimane sommate fanno il totale, il tocco porta al giorno), Ricalcola e Gestisci chiedono quale, Progressi;
- S5 «Prepara la giornata» conta gli argomenti a cui manca qualcosa e li trova già scelti; sparisce quando non manca niente; S6 giorno d'esame e giorno libero;
- S7 una risposta sola: Home, Oggi e Studio nominano la stessa attività a ogni passo, dalla prima all'ultima della giornata; S8 due piani: l'etichetta dice di quale;
- S9 niente tinta gialla prima dell'esame (14, 7, 1, 0 giorni, chiaro e scuro) col layout nuovo; spento, la tinta di sempre; S10 spento, la pagina non chiede nessuno dei pezzi nuovi;
- S13 «Adesso» segue l'ordine del piano (utente, 26/12): prima, dentro e dopo la fascia, prima saltata, due piani, senza orario, oggi finito, mezzanotte, L1 rimasta indietro; «Inizia» fa partire quella;
- S12 ogni riquadro di Studio, nei nove livelli, apre qualcosa; il piano intero in elenco e ritorno;
- S16 un livello più basso rimandato a dopo questa attività: accanto al suo nome, nella schermata, c'è il giorno: domani, altro mese, altro anno; tornato a oggi niente, già fatto la spunta;
- S17 (27/12, trovato da D) testo a 1,3 su 360 px: l'ora di un'attività non si spezza a metà, e in «Tutto il piano» i cerchi dei giorni non si toccano; a testo normale restano di 40 px;
- S11 44 px, niente fuori schermo né tagliato: 360, 414, 820 e 1180 px, due temi, testo normale e grande; su iPad gli strumenti accanto."""
from playwright.sync_api import sync_playwright
import re
from comune import servi, ruolo_url, chiudi_rete, attesa
from comune_ricalcola import CREA
from comune_rami import ATTESO, IN_HOME, IN_GIORNO, PRONTO, Raccolta, con_lato, di_lato
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
ACCENDI = "async () => { await caricaChunk('rami.js', () => typeof Rami !== 'undefined'); localStorage.setItem('imc-rami', '1'); vai('studio'); }"
MALE = con_lato("""() => { const m = document.querySelector('main'), v = e => { const b = e.getBoundingClientRect(); return b.width && b.height ? b : null; }, o = [];
  for (const e of m.querySelectorAll('.rm button')) { const b = v(e); if (b && (b.width < 43.5 || b.height < 43.5)) o.push('piccolo ' + (e.getAttribute('aria-label') || e.innerText).slice(0, 30) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height)); }
  for (const e of m.querySelectorAll('.rm *')) { const b = v(e); if (b && !e.closest('.rm-str') && (b.right > innerWidth + 1 || b.left < -1)) o.push('fuori ' + e.className + ' ' + e.textContent.slice(0, 20)); }
  for (const e of m.querySelectorAll('.rm b, .rm small, .rm h2, .rm h3, .rm-radici button')) if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') o.push('tagliato ' + e.textContent.slice(0, 30));
  return o; }""")
# [attività, giorno, ora attuale, colore, tratteggio, in ritardo]: oggi è il 13
A = lambda f, ora=None, m=50: {'fatto': f, 'ora': ora, 'min': m}
N = lambda f, t: [A(True, '09:00')] * f + [A(False, '09:00')] * (t - f)
CASI = [
    ('niente in programma', [], '2027-01-13', '10:00', 'vuoto', False, 0), ('solo voci che non si contano', [{'min': 5}], '2027-01-13', '10:00', 'vuoto', False, 0),
    ('domani, anche con una già fatta', N(1, 3), '2027-01-14', '23:59', 'futuro', False, 0), ('ieri 0 su 3', N(0, 3), '2027-01-12', '10:00', 'rosso', True, 0), ('ieri 1 su 4', N(1, 4), '2027-01-12', '10:00', 'rosso', True, 0),
    ('ieri un terzo esatto', N(1, 3), '2027-01-12', '10:00', 'giallo', True, 0), ('ieri due terzi esatti', N(2, 3), '2027-01-12', '10:00', 'giallo', True, 0), ('ieri 3 su 4', N(3, 4), '2027-01-12', '10:00', 'verde', True, 0), ('ieri tutto', N(3, 3), '2027-01-12', '10:00', 'chiuso', False, 0),
    ('oggi, un minuto prima della fine', [A(False, '09:00')], '2027-01-13', '09:49', 'orario', False, 0), ('oggi, il minuto della fine', [A(False, '09:00')], '2027-01-13', '09:50', 'orario', False, 0), ('oggi, un minuto dopo la fine', [A(False, '09:00')], '2027-01-13', '09:51', 'rosso', False, 1),
    ('oggi, finita in ritardo ma fatta', [A(True, '09:00'), A(False, '15:00')], '2027-01-13', '12:00', 'orario', False, 0), ('oggi, senza orario alle 23:59', [A(False)], '2027-01-13', '23:59', 'orario', False, 0), ('oggi tutto fatto', N(4, 4), '2027-01-13', '23:59', 'chiuso', False, 0),
    ('finisce dopo mezzanotte, alle 23:59', [A(False, '23:30', 60)], '2027-01-13', '23:59', 'orario', False, 0), ('la stessa a mezzanotte: è ieri', [A(False, '23:30', 60)], '2027-01-12', '00:00', 'rosso', True, 0), ('finisce a mezzanotte precisa', [A(False, '23:10', 50)], '2027-01-13', '23:59', 'orario', False, 0),
    ('due piani, uno in ritardo', [A(True, '08:00'), A(False, '09:00')] + [A(False, '09:30'), A(False, '18:00')], '2027-01-13', '12:00', 'rosso', False, 2), ('senza durata, un minuto dopo', [A(False, '09:00', None)], '2027-01-13', '09:01', 'rosso', False, 1)]
SEMINA = """async () => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'es-1', type: 'esame', nome: 'Test di prova', data: ymd(piuGiorni(oggi(), 14)), materie: ['BIO', 'CHI'] });
  s({ id: 'mat-BIO', type: 'materia', codice: 'BIO', nome: 'Biologia' }); s({ id: 'mat-CHI', type: 'materia', codice: 'CHI', nome: 'Chimica' });
  const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(x => x.id === 'ai-r2'))); p.titolo = 'Recupero di gennaio'; PianiAI.salvaPiano(p); await Stato.scritto(); }"""
CAPO = "() => document.querySelector('.capo .rm-tx b')?.innerText"; EV = "() => [...document.querySelectorAll('.rm-gg > .pros .rm-tx b, .rm-rg.ora b')].map(e => e.innerText)"
with sync_playwright() as p:
    b = p.chromium.launch()
    def pagina(dati=True, chiesti=None, **k):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce', **k); chiudi_rete(ctx, forza=True)
        g = ctx.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        if chiesti is not None: g.on('request', lambda r: chiesti.append(r.url.split('?')[0].split('/')[-1]))
        g.clock.install(time='2027-01-11T09:20:00+01:00'); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        if dati:
            for x in (['BIO', 'Biologia', 10, 16, {'gradino': 1}, 'ai-r1'], ['CHI', 'Chimica', 8, 16, {'gradino': 1}, 'ai-r2']): g.evaluate(CREA, x)
            g.evaluate('() => Stato.scritto()'); g.clock.set_system_time('2027-01-13T09:20:00+01:00'); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate('() => Studio.pronto()'); g.evaluate(SEMINA)
        return g
    # S10 prima di accendere; S9 spento
    chiesti = []; g = pagina(chiesti=chiesti)
    for s in ('oggi', 'cal', 'studio', 'biblioteca', 'appunti', 'altro'): g.evaluate("s => vai(s)", s); g.wait_for_function("s => document.querySelector('main').dataset.scheda.startsWith(s)", arg=s)
    nuovi = [x for x in chiesti if re.match(r'(rami|rami-voci|studio-rami|home-nuova)\.js$', x)]; ok('app.js' in chiesti and not nuovi, 'S10 spento, sei sezioni aperte: nessuno dei quattro pezzi nuovi chiesto (%d file letti)' % len(chiesti), nuovi)
    TINTA = """async ([gg, t, s]) => { Stato.salva({ ...imp(), tema: t }); applicaTema(); Stato.salva({ ...Stato.prendi('es-1'), data: ymd(piuGiorni(oggi(), gg)) }); vai(s); disegna(); const c = getComputedStyle(document.querySelector('#app'), '::before'), v = c.display !== 'none' && c.opacity !== '0';
      for (const a of document.getAnimations()) a.finish(); return getComputedStyle(document.querySelector('#app'), '::before').display !== 'none' && getComputedStyle(document.querySelector('#app'), '::before').opacity === '1'; }"""
    giro = [(gg, t) for gg in (14, 7, 1, 0) for t in ('chiaro', 'scuro')]
    v = [g.evaluate(TINTA, [gg, t, 'oggi']) for gg, t in giro]; ok(sum(v) == 8, 'S9 spento: la tinta di sempre, %d su 8' % sum(v), v)
    g.evaluate(ACCENDI); g.wait_for_selector('.rm-radici'); ok({'rami.js', 'rami-voci.js', 'studio-rami.js'} <= set(chiesti), 'S10 acceso: i pezzi arrivano (la prova li vede)', chiesti[-6:])
    v = {s: [g.evaluate(TINTA, [gg, t, s]) for gg, t in giro] for s in ('oggi', 'studio', 'cal')}; ok(not any(sum(x) for x in v.values()), 'S9 acceso: 0 su 8 in Home, Studio e Calendario', v)
    g.evaluate("() => { Stato.salva({ ...imp(), tema: 'chiaro' }); applicaTema(); Stato.salva({ ...Stato.prendi('es-1'), data: ymd(piuGiorni(oggi(), 14)) }); vai('studio'); }")
    # S1
    r = [g.evaluate("([l, d, o]) => { const a = RamiGiorno.anello(l.map(x => ({ ...x, fatto: x.fatto === null ? undefined : x.fatto, ora: x.ora || undefined, min: x.min || undefined })), d, new Date('2027-01-13T' + o + ':00')); return [a.c, a.tratto, a.tardi]; }", [l, d, o]) for _, l, d, o, *_ in CASI]
    male = [(c[0], x, list(c[4:])) for c, x in zip(CASI, r) if x != list(c[4:])]; ok(not male, 'S1 l’anello: %d casi su %d' % (len(CASI) - len(male), len(CASI)), male)
    # S2
    barra = lambda t: g.locator('.tabbar button', has_text=t).click()
    barra('Studio'); g.wait_for_selector('.rm-radici'); n = g.evaluate("() => stepDiOggi()"); et = g.get_attribute('.rm-g.oggi', 'aria-label')
    ok(re.search(r'\b%d fatt[ae] su %d\b' % (n[0], n[1]), et) and re.search(r'%d fatt[ae] su %d' % (n[0], n[1]), g.inner_text('.rm-capo2')), 'S2 oggi: «%s»' % et, [n, g.inner_text('.rm-capo2')])
    ieri = g.evaluate("() => ymd(piuGiorni(oggi(), -1))"); rit = g.evaluate("k => Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(d => d.voci.filter(v => !v.speciale && !/~(DIP|OFF)~/.test(v.k) && eStudio(v) && Studio.dataVoce(v, d, p.id) === k && !Studio.stepFatto(v.k, p)))).length", ieri)
    et = g.get_attribute('.rm-g[data-g="%s"]' % ieri, 'aria-label'); ok(rit > 0 and ('%d non fatt%s' % (rit, 'a' if rit == 1 else 'e')) in et and g.locator('.rm-g[data-g="%s"] .c[stroke-dasharray]' % ieri).count() == 1, 'S2 ieri: «%s», tratteggiato' % et, [rit, et])
    dom = g.evaluate("() => ymd(piuGiorni(oggi(), 1))"); att = g.evaluate("k => Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(d => d.voci.filter(v => !/~(DIP|OFF)~/.test(v.k) && eStudio(v) && Studio.dataVoce(v, d, p.id) === k))).length", dom)
    g.click('.rm-g[data-g="%s"]' % dom); g.wait_for_function("d => document.querySelector('.rm-g[aria-pressed=true]').dataset.g === d", arg=dom)
    t = g.locator('.rm-gg > .rm-b').all_inner_texts(); q = sum(int(m[1]) if (m := re.search(r'(\d+) ripassi', x)) else 1 for x in t); ok(q == att and '%d attività' % att in g.inner_text('.rm-capo2') and not g.locator('.rm-rg.ind').count(), 'S2 domani: %d attività, tutte sulla mappa; «Rimaste indietro» sta solo in oggi' % att, [q, t])
    ok(g.evaluate("() => document.activeElement?.dataset.g") == dom, 'S2 il fuoco resta sul giorno toccato'); barra('Studio'); ok(g.locator('.rm-g.oggi[aria-pressed=true]').count() == 1, 'S2 dalla barra si torna a oggi')
    # S8
    e = g.evaluate("() => [...document.querySelectorAll('.rm-gg > .rm-b')].filter(x => x.querySelector('[data-v^=v]') && !/\\d+ ripassi/.test(x.innerText)).map(x => [x.querySelector('[data-v]').dataset.v, x.querySelector('.rm-pt')?.innerText || ''])"); ok(any(x[1] == 'Recupero' for x in e) and all((x[1] == 'Recupero') == ('ai-r2' in x[0]) for x in e if x[1] or 'ai-r2' in x[0]), 'S8 «Recupero» sulle attività del secondo piano, niente sul primo, che ha il nome della materia', e)
    # S3
    menu3 = lambda t: (g.locator('.rm-st .tendina-btn').click(), g.locator('.tendina-menu button', has_text=t).click())
    fuori = []; conta = 0
    for h in (640, 780):
        g.set_viewport_size({'width': 360, 'height': h}); barra('Studio'); ids = g.evaluate("() => [...document.querySelectorAll('.rm-gg > .rm-b [data-v^=v]')].filter(e => !/\\d+ ripassi/.test(e.innerText)).map(e => e.dataset.v)")
        for i in ids:
            x = g.locator('.rm-gg [data-v="%s"]' % i)
            if not x.is_visible(): continue
            x.evaluate("n => { window.__y0 = null; n.addEventListener('pointerdown', () => { window.__y0 = n.getBoundingClientRect().top; }, { once: true }); }"); x.click(); g.wait_for_selector('.rm > .rm-sc .btn'); y0 = g.evaluate('() => window.__y0')
            z = g.evaluate("() => { const b = document.querySelector('.rm-cp > .btn').getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(); return { chi: document.querySelector('.rm-sc').dataset.v, pieni: document.querySelectorAll('.rm-sc .btn').length, sotto: t.top - b.bottom, cima: document.querySelector('main').scrollTop }; }"); conta += 1
            g.click('.indietro'); g.wait_for_selector('.rm-gg'); z['torna'] = abs(x.bounding_box()['y'] - y0)
            if z['chi'] != i or z['pieni'] != 1 or z['sotto'] < 0 or z['cima'] or z['torna'] > 2: fuori.append([h, i[-16:], y0, z])
    ok(conta >= 8 and not fuori, 'S3 %d aperture a 640 e 780 px: l’argomento toccato, un comando solo sopra la barra, e si torna al punto toccato' % conta, fuori[:3])
    vk = g.evaluate("() => { const x = studioDiOggi().filter(y => y.fatto === false && !y.v.speciale && !y.v.isRipassoFSRS).sort((a, b) => a.v.ora < b.v.ora ? -1 : 1)[0]; window.__x = x; return 'v|' + x.p.id + '|' + x.v.k; }"); g.set_viewport_size({'width': 360, 'height': 780}); barra('Studio'); g.click('.rm-gg [data-v="%s"]' % vk); g.wait_for_selector('.rm-sc .btn')
    nodi = [x.split('\n')[0] for x in g.locator('.rm-te b').all_inner_texts()]; ok([x for x in nodi if x in ('Lezione', 'Appunto', 'Flashcard', 'Quiz')] == ['Lezione', 'Appunto', 'Flashcard', 'Quiz', 'Quiz'], 'S3 gli strumenti, nell’ordine dei livelli: %s' % nodi, nodi)
    g.locator('.rm-st .tendina-btn').click(); g.wait_for_selector('.tendina-menu'); t = [x.strip() for x in g.locator('.tendina-menu button').all_inner_texts()]; menu = g.evaluate("() => MenuLungo.voce(__x.v, __x.p, __x.g).map(a => a.t.replace(' su ' + __x.v.t, ''))"); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('.tendina-menu')")
    RAMO = {'Quiz': 'Quiz', 'Lezione con Wind': 'Lezione', 'Flashcard': 'Flashcard', 'Nuovo appunto': 'Appunto', 'Costruisci la mappa': 'Mappa', 'Mappa dell’unità': 'Mappa', 'Avvia timer': 'Avvia il timer'}; pul = g.inner_text('.rm-cp > .btn').strip(); perse = [x for x in menu if x != 'Sposta' and x not in t and RAMO.get(x) not in nodi + t and x != pul]
    ok({'Chiedi a Wind', 'Vedi nel piano'} <= set(t) and not perse and len(t) <= 9, 'S3 «⋯»: %s; nessuna azione del menu persa' % t, [perse, menu, pul])
    f0 = n[0]; menu3('Segna fatto'); a3 = attesa(g.wait_for_function, "() => Studio.stepFatto(__x.v.k, __x.p)", timeout=5000); g.click('.indietro'); ok(a3 and attesa(g.wait_for_function, "n => new RegExp('\\\\b' + n + ' fatt[ae] su').test(document.querySelector('.rm-g.oggi').getAttribute('aria-label'))", arg=f0 + 1, timeout=5000) and g.evaluate("() => Studio.stepFatto(__x.v.k, __x.p)"), 'S3 «Segna fatto»: lo step è fatto e il cerchio avanza')
    g.evaluate("() => Studio.segnaStepAMano(__x.v.k, __x.p, false)"); g.click('.rm-gg [data-v="%s"]' % vk); g.wait_for_selector('.rm-sc'); menu3('Sposta'); ok(attesa(g.wait_for_selector, 'dialog[open], .foglio', timeout=5000), 'S3 «Sposta» apre la scelta del giorno'); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open], .foglio')")
    # S5
    barra('Studio'); g.wait_for_selector('.rm-rg.pre'); m = g.evaluate("() => { const o = {}; for (const { v, p, fatto } of studioDiOggi()) { if (fatto || !v.uid || v.speciale) continue; const t = new Set(Materiali.dellUnita(Materiali.di(p.id, v.uid)).map(x => x.t)); if (!(t.has('quiz') && t.has('carte'))) (o[p.id] ||= new Set()).add(v.uid); } return Object.fromEntries(Object.entries(o).map(([k, s]) => [k, [...s].sort()])); }")
    tot = sum(len(x) for x in m.values()); ok(tot > 0 and re.search(r'\b%d argoment' % tot, g.inner_text('.rm-rg.pre')) and 'quiz e flashcard per %d argoment' % tot in (g.get_attribute('.rm-rg.pre', 'aria-label') or g.inner_text('.rm-rg.pre')).lower(), 'S5 mancano quiz o flashcard a %d argomenti di %d piani' % (tot, len(m)), g.inner_text('.rm-rg.pre'))
    # N121: due piani insieme, senza «Quale piano prepari?»: ognuno con gli argomenti che gli mancano già scelti
    g.click('.rm-rg.pre'); scelti = attesa(g.wait_for_selector, 'input[data-uid]', timeout=20000) and g.evaluate("() => { const o = {}; document.querySelectorAll('input[data-uid]:checked').forEach(e => (o[e.dataset.p] ||= []).push(e.dataset.uid)); return Object.fromEntries(Object.entries(o).map(([k, l]) => [k, l.sort()])); }")
    ok(len(m) == 2 and g.locator('dialog[open] .dialogo-voce').count() == 0 and scelti == m, 'S5 due piani in una schermata sola, con gli argomenti che mancano già scelti: %s' % scelti, [scelti, m]); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open], .foglio')")
    # S4
    barra('Studio'); g.click('.rm-pn'); g.wait_for_function("() => document.querySelector('.testata h1').textContent === 'I tuoi piani'"); t = [x.replace('\n', ' ') for x in g.locator('.rm-b').all_inner_texts()]; cp = g.evaluate("() => Studio.pianiAttivi().map(p => { const u = new Set(p.giorni.flatMap(d => d.voci).filter(v => v.uid && !v.speciale).map(v => v.uid)); return u.size; })")
    ok(len(t) == 7 and all('su %d' % x in y for x, y in zip(cp, t[1:])) and all(any(q in y for y in t) for q in ('Tutto il piano', 'Progressi', 'Gestisci', 'Ricalcola', 'Scegli tu gli argomenti')), 'S4 due piani col loro conto (%s argomenti), poi le cinque strade' % cp, t)
    vaia = lambda x: g.locator('.rm-apri', has_text=re.compile(x)).first.click(); tit = lambda x: g.wait_for_function("t => document.querySelector('.testata h1').textContent === t", arg=x)
    for x, h, quanti in (('^Ricalcola', 'Ricalcola', 2), ('^Gestisci', 'I tuoi piani', 3)): vaia(x); g.wait_for_selector('.fila'); ok(g.locator('.rm-b').count() == quanti and g.inner_text('.testata h1') == h, 'S4 «%s» chiede quale piano' % x[1:], g.locator('.rm-b').all_inner_texts()); g.click('.indietro'); g.wait_for_function("() => !document.querySelector('.fila')")
    vaia('^Progressi'); tit('Progressi'); ok(g.locator('.rm-b').count() >= 3, 'S4 Progressi: preparazione, memoria, esami'); g.click('.indietro'); tit('I tuoi piani'); vaia('^Tutto il piano'); tit('Tutto il piano')
    s = [int(re.search(r'su (\d+)', x)[1]) for x in g.locator('.rm-wk h3 small').all_inner_texts() if 'su ' in x]; tt = int(re.search(r'su (\d+)', g.inner_text('.rm-gr'))[1]); vero = g.evaluate("() => Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(d => d.voci.filter(v => eStudio(v) && !/~(DIP|OFF)~/.test(v.k) && (!v.speciale || Studio.svolta(v, p) || (voceAvviabile(v) && !eRevisione(v)))))).length"); ok(len(s) >= 2 and sum(s) == tt == vero, 'S4 le settimane sommate fanno il totale del piano: %s = %d' % (s, tt), [s, tt, vero])
    g.click('.rm-wk [data-g="%s"]' % dom); tit('Studio'); ok(g.get_attribute('.rm-g[aria-pressed=true]', 'data-g') == dom, 'S4 toccato un giorno, ci si va')
    # S6
    es = g.evaluate("() => esameVicino().data"); g.evaluate("d => document.querySelector('.rm-str [data-g=\"' + d + '\"]').click()", es); g.wait_for_function("d => document.querySelector('.rm-g[aria-pressed=true]').dataset.g === d", arg=es); ok('esame' in g.get_attribute('.rm-g[aria-pressed=true]', 'aria-label') and 'Test di prova' in g.inner_text('.rm-gg') and g.locator('.rm-gg .btn', has_text='preparazione').count() == 1, 'S6 il giorno dell’esame: nome e preparazione', g.inner_text('.rm-gg'))
    lib = g.evaluate("() => [...document.querySelectorAll('.rm-str .rm-g')].find(b => b.dataset.g > ymd(oggi()) && /niente nel piano/.test(b.getAttribute('aria-label')))?.dataset.g || ''")
    if not lib: g.evaluate("k => { for (const p of Studio.pkPiani()) { const q = JSON.parse(JSON.stringify(p)); q.giorni = q.giorni.filter(d => d.data !== k); PianiAI.salvaPiano(q); } vai('studio'); }", dom); lib = dom
    g.evaluate("d => document.querySelector('.rm-str [data-g=\"' + d + '\"]').click()", lib); g.wait_for_function("d => document.querySelector('.rm-g[aria-pressed=true]').dataset.g === d", arg=lib); t = g.inner_text('.rm-gg'); ok('Niente nel piano' in t and 'Si riprende' in t, 'S6 un giorno libero dice quando si riprende', t); g.locator('.rm-gg .capo .btn').click(); ok(attesa(g.wait_for_function, "d => document.querySelector('.rm-g[aria-pressed=true]').dataset.g > d && document.querySelectorAll('.rm-gg [data-v]').length", arg=lib, timeout=5000), 'S6 e porta lì')
    # S11
    rac = Raccolta(MALE)
    for tema in ('chiaro', 'scuro'):
        for w, h in ((360, 780), (414, 896), (820, 1180), (1180, 820)):
            for sc in (1, 1.3):
                g.set_viewport_size({'width': w, 'height': h}); g.evaluate("([t, s]) => { Stato.salva({ ...imp(), tema: t, scala: s }); applicaTema(); }", [tema, sc]); barra('Studio'); g.wait_for_selector('.rm-radici'); dove = ['oggi']; rac.guarda(g, '%s %d x%s oggi' % (tema, w, sc))
                if w < h: g.click('.rm-gg [data-v="%s"]' % vk)
                ok(attesa(g.wait_for_selector, '.rm > .rm-sc .rm-li' if w < h else '.rm-lato .rm-sc .rm-li', timeout=5000), 'S11 %d px, %s, testo %s: argomento %s' % (w, tema, sc, 'a schermata intera' if w < h else 'accanto alla giornata')); rac.guarda(g, '%s %d x%s strumenti' % (tema, w, sc))
                if w < h: g.click('.indietro'); g.wait_for_selector('.rm-pn')
                g.click('.rm-pn'); tit('I tuoi piani'); rac.guarda(g, '%s %d x%s piano' % (tema, w, sc)); vaia('^Tutto il piano'); tit('Tutto il piano'); rac.guarda(g, '%s %d x%s tutto' % (tema, w, sc))
    e = rac.esito(g, 64); ok(e[0], 'S11 44 px, niente fuori schermo né tagliato: 4 schermate, 4 misure, 2 temi, 2 testi', e[1])
    # gli 8 casi rossi in WebKit nella CI di dedc2431 (27/12), coi numeri
    def apri_studio(v):
        barra('Studio'); g.wait_for_selector('.rm-radici')
        if v == 'strumenti': g.click('.rm-gg [data-v="%s"]' % vk); g.wait_for_selector('.rm-sc .rm-li')
        if v in ('piano', 'tutto'): g.click('.rm-pn'); tit('I tuoi piani')
        if v == 'tutto': vaia('^Tutto il piano'); tit('Tutto il piano')
    d = di_lato(g, [(v, lambda v=v: apri_studio(v)) for v in ('oggi', 'strumenti', 'piano', 'tutto')]); ok(d[0], 'S11 la pagina non si sposta di lato; con un elemento di 2 o 20 px in più il controllo lo vede', d[1])
    g.set_viewport_size({'width': 360, 'height': 780}); g.evaluate("() => { Stato.salva({ ...imp(), tema: 'chiaro', scala: 1 }); applicaTema(); }")
    # S12: ogni riquadro di Studio porta da qualche parte
    g.evaluate("async () => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'mz-9', type: 'mazzo', nome: 'Cellula' }); s({ id: 'ca-9', type: 'carta', tipo: 'base', mazzo: 'mz-9', f: 'a', r: 'b' }); s({ id: 'ap-9', type: 'appunto', titolo: 'Il cuore', testo: 'x' }); s({ id: 'lz-9', type: 'lezione', v: 1, fileId: 'x', pagine: [1], titolo: 'Lezione sola', livello: 'media', pos: 0, schermate: [{ concetto: 'c', pagine: [1], testo: 't', livello: 'media', domande: [] }] }); await Stato.scritto(); }")
    DOVE = "() => [UI.scheda, UI.studioVista, RamiPezzi.via().join('>'), document.querySelector('.testata h1')?.textContent, document.querySelectorAll('dialog[open], .foglio, .visore').length].join(' | ')"
    def apri(ids):
        g.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())")
        for _ in range(4):
            if g.evaluate("() => !document.querySelector('dialog[open], .foglio, .visore')"): break
            g.keyboard.press('Escape'); attesa(g.wait_for_function, "() => !document.querySelector('dialog[open], .foglio, .visore')", timeout=3000)
        g.evaluate("i => { vai('oggi'); RamiPezzi.metti('studio', []); vaiStudio('piano'); RamiPezzi.metti('studio', i); UI.pianoScorso = true; vai('studio'); }", ids); return attesa(g.wait_for_selector, '.pagina.rm', timeout=8000)
    fermi = []; aperti = {}; provati = saltati = 0
    for ids in (['piano'], ['piano', 'comevai'], ['piano', 'gestisci'], ['piano', 'gestisci', 'gp|ai-r1'], ['materie'], ['materie', 'mt|BIO'], ['ripassa'], ['materiali'], ['crea']):
        if not apri(ids): fermi.append([ids, 'non si apre']); continue
        nomi = [x.split('\n')[0] for x in g.locator('.rm-tx b').all_inner_texts()]; aperti[ids[-1]] = nomi
        for i, nome in enumerate(nomi[:9]):
            if nome.startswith(('⏸', 'Pausa')): saltati += 1; continue   # mette in pausa davvero: non è una schermata da aprire
            apri(ids); prima = g.evaluate(DOVE); g.locator('.rm-b > .rm-apri').nth(i).click()
            if not attesa(g.wait_for_function, "p => (" + DOVE + ")() !== p", arg=prima, timeout=12000): fermi.append([ids[-1], nome])
            provati += 1
    ok(provati >= 30 and saltati == 1 and not fermi, 'S12 %d riquadri toccati in 9 livelli di Studio: ognuno apre qualcosa («Pausa del piano» non toccata)' % provati, [saltati, fermi]); print('      ', aperti)
    apri(['crea']); g.locator('.rm button', has_text='Altre azioni').click(); g.wait_for_selector('.tendina-menu'); t = g.locator('.tendina-menu button').all_inner_texts(); ok(len(t) == 7, 'S12 Crea, «Altre azioni»: %s' % t, t); g.keyboard.press('Escape')
    apri(['piano', 'tutto']); g.locator('.rm button', has_text='in elenco').click(); ok(attesa(g.wait_for_selector, '#piano-oggi', timeout=8000), 'S12 «Giorno per giorno, in elenco»: il piano intero di sempre'); g.click('.indietro'); ok(attesa(g.wait_for_function, "() => document.querySelector('.testata h1').textContent === 'Tutto il piano'", timeout=5000), 'S12 e «Indietro» riporta ai cerchi', g.inner_text('.testata h1')); apri([])
    # S7: a ogni attività finita, tre schermate e una risposta
    casa = lambda: (barra('Home'), g.wait_for_function("() => document.querySelector('.capo .rm-tx b') && !/Preparo/.test(document.querySelector('.capo').innerText)"))
    def tre():   # la stessa attività per identificativo in Home, Oggi e Studio, e l'etichetta di Home
        casa(); h = g.evaluate(IN_HOME); k = g.inner_text('.capo .rm-k') if g.locator('.capo .rm-k').count() else ''; s = g.inner_text('.capo .rm-tx small'); g.locator('.rm-apri', has_text=re.compile('^Oggi')).first.click(); g.wait_for_selector('.rm-gg'); a = g.evaluate(IN_GIORNO); barra('Studio'); g.wait_for_selector('.rm-radici'); return h, a, g.evaluate(IN_GIORNO), k, s
    diverse = []; passi = 0; tot = g.evaluate("() => studioDiOggi().filter(x => x.fatto === false).length")
    while True:
        h, a, st, k, _ = tre(); at = g.evaluate(ATTESO); resta = g.evaluate("() => studioDiOggi().filter(x => x.fatto === false).length"); passi += 1; q = at['id'] if at else ''
        if h != q or a != st or (q and a != [q]): diverse.append([q, h, a, st])
        if not resta: break
        g.evaluate("() => { const x = studioDiOggi().filter(y => y.fatto === false)[0]; Studio.segnaStepAMano(x.v.k, x.p, true); }"); g.wait_for_function("n => studioDiOggi().filter(x => x.fatto === false).length < n", arg=resta)
    ok(passi == tot + 1 and passi > 5 and not diverse, 'S7 %d momenti della giornata: Home, Oggi e Studio hanno la stessa attività, la prima non fatta del piano' % passi, [passi, tot, diverse[:3]]); ok('tutto fatto' in g.get_attribute('.rm-g.oggi', 'aria-label'), 'S7 alla fine il cerchio è chiuso')
    h, a, st, k, s = tre(); at = g.evaluate(ATTESO); ok(at and at['d'] < '2027-01-13' and h == at['id'] and k == 'Adesso' and 'rimasta indietro, era' in s and 'rimasta indietro, era' in g.inner_text('.rm-rg.ora'), 'S13 oggi finito: «Adesso» è la più vecchia rimasta indietro, e lo dice (%s; %s)' % (at and at['d'], s), [at, h, k, s])
    ok(not g.locator('.rm-rg.pre').count(), 'S5 finite le attività, «Prepara la giornata» non c’è')
    # S13: l'ordine del piano, ora per ora
    g = pagina(); g.evaluate(ACCENDI); g.wait_for_selector('.rm-radici'); at = g.evaluate(ATTESO); o = at['o']; m = g.evaluate("id => studioDiOggi().find(x => 'v|' + x.p.id + '|' + x.v.k === id).v.min", at['id']); hh = lambda x: '%02d:%02d' % divmod(int(o[:2]) * 60 + int(o[3:]) + x, 60)
    alle = lambda t, gg='13': (g.clock.set_system_time('2027-01-%sT%s:00+01:00' % (gg, t)), g.evaluate("() => { vai('cal'); }"))
    v = []
    for t, e in ((hh(-1), 'Prossima, ' + o), (hh(0), 'Adesso, ' + o), (hh(m), 'Adesso, ' + o), (hh(m + 1), 'Adesso, era alle ' + o)): alle(t); r = tre(); v.append([t, r[3], r[3] == e and r[0] == at['id'] and r[1] == r[2] == [at['id']]])
    ok(all(x[2] for x in v), 'S13 prima, nella sua fascia, all’ultimo minuto, dopo: resta la stessa e cambia la scritta %s' % [x[:2] for x in v], v)
    alle(hh(-1)); casa(); a = g.inner_text('.capo .rm-k'); g.clock.run_for(65000); ok(a.startswith('Prossima') and attesa(g.wait_for_function, "() => document.querySelector('.capo .rm-k').innerText.startsWith('Adesso')", timeout=5000), 'S13 arrivata l’ora, «Prossima» diventa «Adesso» da sé', a)
    alle('12:00'); g.evaluate("id => { const x = studioDiOggi().filter(y => y.fatto === false && 'v|' + y.p.id + '|' + y.v.k !== id).sort((a, b) => a.v.ora < b.v.ora ? -1 : 1)[0]; Studio.segnaStepAMano(x.v.k, x.p, true); }", at['id']); r = tre(); ok(r[0] == at['id'] and r[1] == r[2] == [at['id']], 'S13 saltata la prima e fatta la seconda: resta la prima', r)
    g.locator('.rm-gg > .pros .rm-tk').click(); g.wait_for_function("id => { const e = document.querySelector('.rm-gg > .pros .rm-apri'); return e && e.dataset.v !== id; }", arg=at['id']); d = g.evaluate(ATTESO); st = g.evaluate(IN_GIORNO); g.evaluate("() => { const f = document.querySelector('.rm-rg.fatte'); if (f && f.getAttribute('aria-expanded') !== 'true') f.click(); }"); g.locator('.rm-gg > .rm-b:has([data-v="%s"]) .rm-tk' % at['id']).click(); ok(st == [d['id']] and attesa(g.wait_for_function, "id => document.querySelector('.rm-gg > .pros .rm-apri')?.dataset.v === id", arg=at['id'], timeout=5000), 'S13 segnata fatta si passa alla successiva senza riaprire, tolta la spunta torna', [st, d])
    # «Inizia» fa partire quella, con i minuti scritti
    g.evaluate(PRONTO, [at['id'], False, True]); casa(); mi = int(g.inner_text('.rm-min [aria-pressed=true]')); g.get_by_role('button', name='Inizia', exact=True).click(); g.wait_for_function('() => Timer.attivo()'); t = g.evaluate("() => JSON.parse(localStorage.getItem('imc-timer'))"); ok(at['id'].endswith('|' + t['k']) and t['durata'] == mi == m, 'S13 «Inizia» fa partire quella, coi minuti scritti (%s, %d)' % (t['titolo'], mi), [t, mi, m]); ok(attesa(g.wait_for_selector, 'dialog[open], .visore', timeout=12000), 'S13 e apre il suo primo passo'); g.evaluate("() => Timer.ferma()"); g.keyboard.press('Escape'); g.wait_for_function("() => !document.querySelector('dialog[open], .visore')")
    # mezzanotte, senza orario, L2 con la L1 rimasta indietro
    alle('00:01', '14'); r = tre(); at = g.evaluate(ATTESO); ok(at['d'] == '2027-01-14' and r[0] == at['id'] and r[1] == r[2] == [at['id']], 'S13 passata la mezzanotte: la prima del giorno nuovo', [at, r]); alle('09:20')
    MODI = "f => { for (const p of Studio.pianiAttivi()) { const q = JSON.parse(JSON.stringify(p)); new Function('q', 'k', f)(q, ymd(oggi())); PianiAI.salvaPiano(q); } }"
    g.evaluate(MODI, "for (const d of q.giorni) if (d.data === k) for (const v of d.voci) delete v.ora;"); r = tre(); at = g.evaluate(ATTESO); ok(at['o'] == '' and r[0] == at['id'] and r[1] == r[2] == [at['id']] and r[3] == 'Adesso', 'S13 senza orario: la prima della mappa, e solo «Adesso»', [at, r])
    g.evaluate(MODI, "if (q.id !== 'ai-r1') return; const t = q.giorni.flatMap(d => d.voci), l = n => t.find(v => v.uid === 'U9' && v.livelloCognitivo === n && !v.isRipassoFSRS), a = l(1), b = l(2); for (const d of q.giorni) d.voci = d.voci.filter(v => v.uid !== 'U9'); const m = q.giorni.find(d => d.data < k), o = q.giorni.find(d => d.data === k); m.voci.push({ ...a, ora: '20:00' }); o.voci.unshift({ ...b, ora: '06:00' });"); r = tre(); at = g.evaluate(ATTESO)
    ok(at['liv'] == 1 and at['d'] < '2027-01-13' and r[0] == at['id'] and r[1] == r[2] == [at['id']] and 'rimasta indietro' in r[4], 'S13 oggi tocca alla L2 ma la L1 è rimasta indietro: prima la L1 (%s)' % r[4], [at, r])
    g.evaluate(MODI, "if (q.id !== 'ai-r1') return; let a; for (const d of q.giorni) { a = d.voci.find(v => v.uid === 'U9' && v.livelloCognitivo === 1) || a; d.voci = d.voci.filter(v => !(v.uid === 'U9' && v.livelloCognitivo === 1)); } q.giorni.find(d => d.data > k && d.voci.length).voci.push(a);"); r = tre(); at = g.evaluate(ATTESO)
    dopo = g.evaluate("() => { const p = Studio.pianiAttivi().find(p => p.id === 'ai-r1'); for (const y of p.giorni) for (const v of y.voci) if (v.uid === 'U9' && v.livelloCognitivo === 1) return Studio.dataVoce(v, y, p.id); }"); ok(at['liv'] == 2 and at['d'] == '2027-01-13' and dopo > '2027-01-13' and r[0] == at['id'] and r[1] == r[2] == [at['id']], 'S13 la L1 rimandata a un giorno dopo (%s) non scavalca: resta la L2 di oggi' % dopo, [at, r, dopo])
    # S16 (26/12): il giorno della comprensione rimandata, nella schermata della L2 e mai in «Adesso». 31/12 (N92): sta accanto a «L1», non più in una riga che lo apriva
    ID2 = at['id']; RIGA = "() => [...document.querySelectorAll('.rm-li[data-l=\"1\"] h3 em')].map(e => e.innerText.replace(/\\s+/g, ' ').trim())"
    DATA1 = "d => { const p = JSON.parse(JSON.stringify(Studio.pianiAttivi().find(p => p.id === 'ai-r1'))); let a; for (const y of p.giorni) { a = y.voci.find(v => v.uid === 'U9' && v.livelloCognitivo === 1) || a; y.voci = y.voci.filter(v => !(v.uid === 'U9' && v.livelloCognitivo === 1)); } let y = p.giorni.find(y => y.data === d); if (!y) p.giorni.push(y = { ...p.giorni[0], data: d, voci: [] }); y.voci.push(a); p.giorni.sort((a, b) => a.data < b.data ? -1 : 1); PianiAI.salvaPiano(p); }"
    def riga16():
        casa(); barra('Studio'); g.wait_for_selector('.rm-gg'); g.locator('.rm-gg [data-v="%s"]' % ID2).first.click(); g.wait_for_selector('.rm-sc .rm-li'); return g.evaluate(RIGA)
    for giorno, atteso in [('2027-01-14', 'domani'), ('2027-01-17', 'domenica 17'), ('2027-01-21', 'gio 21 gen'), ('2027-02-04', 'gio 4 feb'), ('2028-01-04', '4 gen 2028')]:
        g.evaluate(DATA1, giorno); v = riga16(); ok(v == [atteso], 'S16 %s: «%s»' % (giorno, atteso), v)
    ok('omprensione è' not in g.evaluate("() => { vai('oggi'); return document.querySelector('main').innerText; }"), 'S16 in Home l’avviso non c’è')
    g.evaluate(DATA1, '2027-01-13'); v = riga16(); ok(v == [], 'S16 tornata a oggi: nessuna riga', v)
    g.evaluate(DATA1, '2027-01-14'); g.evaluate("async () => { const p = Studio.pianiAttivi().find(p => p.id === 'ai-r1'), a = p.giorni.flatMap(y => y.voci).find(v => v.uid === 'U9' && v.livelloCognitivo === 1); Studio.segnaStepAMano(a.k, p, true); await Stato.scritto(); }"); v = riga16(); q16 = g.evaluate("async () => (await AdattaPiano.svolto(Studio.pianiAttivi().find(p => p.id === 'ai-r1'))).fatti['U9~L1'].quota"); ok(v == [] and (g.locator('.rm-li[data-l="1"].si').count() == 1) == (q16 >= 1), 'S16 comprensione già fatta: nessun giorno, e la spunta come la dà «Ricalcola» (quota %s)' % q16, v)
    # ciò che c'è da ripassare: stesso numero ovunque, singolare giusto, con 0 niente riga
    g.evaluate("() => { for (const x of studioDiOggi()) if (x.v.isRipassoFSRS && !x.fatto) Studio.segnaStepAMano(x.v.k, x.p, true); }"); n0 = g.evaluate("() => CodaRipasso.conta()"); casa(); a = g.locator('.rm-rg.rp').count(); g.evaluate("async () => { const s = r => Stato.salva({ updatedAt: 0, ...r }, true); s({ id: 'mz-8', type: 'mazzo', nome: 'Cellula' }); s({ id: 'ca-8', type: 'carta', tipo: 'base', mazzo: 'mz-8', f: 'a', r: 'b' }); await Stato.scritto(); vai('cal'); }"); casa(); c = g.locator('.rm-rg.rp b').all_inner_texts(); barra('Studio'); g.wait_for_selector('.rm-radici'); c += g.locator('.rm-rg.rp b').all_inner_texts() + g.locator('.rm-radici .badge').all_inner_texts(); ok(n0 == 0 and a == 0 and c == ['1 cosa da ripassare', '1 da ripassare', '1'] and g.get_attribute('.rm-cop .rp', 'aria-label') == '1 cosa da ripassare', 'S13 niente da ripassare, niente riga; una sola: %s, a voce «1 cosa da ripassare»' % c, [n0, a, c])
    # S14: «Prepara» e «da ripassare» stanno su una riga, metà per uno; col testo grande una sotto l'altra; se ne resta una è larga quanto la mappa
    RIGA = "() => [...document.querySelectorAll('.rm-gg .rm-rg.pre, .rm-gg .rm-rg.rp')].map(e => { const r = e.getBoundingClientRect(), z = +imp().scala || 1; return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height / z), e.scrollWidth <= e.clientWidth + 1 && r.right <= innerWidth]; })"
    SC = "s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }"
    g.set_viewport_size({'width': 360, 'height': 780}); x = g.evaluate(RIGA); ok(len(x) == 2 and x[0][1] == x[1][1] and abs(x[0][2] - x[1][2]) <= 2 and x[0][3] >= 44 and all(y[4] for y in x), 'S14 a 360 px stanno affiancate, larghe uguali, %d px' % x[0][3], x)
    g.evaluate(SC, 1.3); casa(); barra('Studio'); g.wait_for_selector('.rm-cop'); y = g.evaluate(RIGA); ok(len(y) == 2 and y[1][1] > y[0][1] and y[0][0] == y[1][0] and all(k[4] and k[3] >= 44 for k in y), 'S14 col testo al 130% una sotto l’altra, niente tagliato', y); g.evaluate(SC, 1)
    g.evaluate("async () => { Stato.elimina('ca-8'); await Stato.scritto(); }"); casa(); barra('Studio'); g.wait_for_selector('.rm-rg.pre'); y = g.evaluate(RIGA); ok(len(y) == 1 and y[0][2] > 1.9 * x[0][2] and 'Prepara la giornata' in g.inner_text('.rm-rg.pre'), 'S14 se non c’è niente da ripassare «Prepara la giornata» è larga e per intero', [y, g.inner_text('.rm-rg.pre')])
    # S15: uno step di un corso lasciato aperto in Studio non deve coprire il piano per chi ci arriva da Oggi (U-058: a Studio si entra chiudendo lo step)
    barra('Studio'); k = g.evaluate("""async () => { await Stato.salva({ id: 'pk-corso-s', type: 'pacchetto', updatedAt: 0, contenuto: { id: 'corso-s', tipo: 'step', step: 1, titolo: 'Corso finto', aggiornato: ymd(oggi()), risorse: { libri: {}, quiz: {} }, materie: [{ m: 'BIO', nome: 'Biologia', libro: '', sottostep: [{ k: 'S1.1', n: '1.1', titolo: 'Primo passo', posizione: '', microstep: [] }] }] } }, true); vaiStudio('piano', { sub: 'S1.1' }); return Studio.trovaSotto('S1.1') && 'S1.1'; }"""); casa(); g.locator('.rm-apri', has_text=re.compile('^Oggi')).first.click(); g.wait_for_selector('.rm-pn')
    sub = g.evaluate('() => UI.studioSub'); g.click('.rm-pn'); ok(k and sub == k and attesa(g.wait_for_function, "() => UI.scheda === 'studio' && !UI.studioSub && document.querySelector('.testata h1').textContent === 'I tuoi piani' && !!document.querySelector('.pagina.rm')", timeout=5000), 'S15 step di un corso lasciato aperto: da Oggi «I piani» apre i piani, non lo step', [sub, k, g.inner_text('.testata h1')])
    # S17 testo a 1,3: larghezze sullo schermo, ingrandimento compreso
    ORE = "() => { const o = []; let n = 0; for (const k of document.querySelectorAll('main .rm-gg .rm-k')) for (const x of k.childNodes) if (x.nodeType === 3) for (const w of x.data.matchAll(/\\d+:\\d+/g)) { const q = document.createRange(); q.setStart(x, w.index); q.setEnd(x, w.index + w[0].length); n++; if (q.getClientRects().length > 1) o.push(x.data); } return [n, o]; }"
    CERCHI = "() => { const l = [...document.querySelectorAll('.rm-wk > div')].map(r => [...r.querySelectorAll('svg')].map(e => e.getBoundingClientRect())); return [Math.round(l[0][0].width * 10) / 10, Math.min(...l.flatMap(r => r.slice(1).map((b, i) => b.left - r[i].right)))]; }"
    g = pagina(); g.evaluate(ACCENDI); v = {}
    for sc in (1, 1.3):
        g.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", sc); barra('Studio'); g.wait_for_selector('.rm-str'); a = g.evaluate(ORE); g.evaluate("() => RamiPezzi.vaiA(['tutto'])"); g.wait_for_selector('.rm-wk'); v[sc] = [a, g.evaluate(CERCHI)]
    ok(all(v[k][0][0] and not v[k][0][1] for k in v), 'S17 testo normale e a 1,3: nessuna ora spezzata (%d guardate)' % v[1.3][0][0], v); ok(v[1][1][0] == 40 and all(v[k][1][1] > -.1 for k in v), 'S17 i cerchi non si coprono; a testo normale sono di 40 px, a 1,3 di %s' % v[1.3][1][0], v); g.context.close()
    # senza piani
    g = pagina(dati=False); g.evaluate(ACCENDI); g.wait_for_selector('.rm-b.capo'); t = [x.replace('\n', ' ') for x in g.locator('.rm-b').all_inner_texts()]; ok('Ancora da creare' in t[0] and all(any(q in x for x in t) for q in ('Materie', 'Ripassa', 'Materiali', 'Crea', 'Progressi')) and not g.locator('.rm-str').count(), 'S6 senza piani: crearne uno, e le altre strade restano', t)
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\n%d FALLITI: %s' % (len(err), err)); raise SystemExit(1 if err else 0)
