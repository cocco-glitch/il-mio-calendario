"""I5 (23/12/2026, proposta approvata dall'utente): menu, fogli, visori, figure e fumetti si chiudono tutti allo stesso modo: Esc, Indietro del telefono,
tocco fuori. Ogni gesto chiude SOLO ciò che sta in cima: quello che c'è sotto (la lezione, il quiz, la pagina) resta. 360×780.
Chromium su dist, rete chiusa. Servizi simulati: nessuno."""
from playwright.sync_api import sync_playwright, TimeoutError as Scaduto
from comune import servi, ruolo_url, chiudi_rete, MASCOTTE_SPENTA, FERMO

srv, _ = servi(); URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner'); err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
V = "const v = visore('Sotto'); v.corpo.append(h('button.btn.sotto-b', { type: 'button' }, 'Tasto sotto'), h('p', null, 'Testo sotto')); "
T = "const t = tendina('⋯', () => [{ testo: 'Prima voce', azione: () => { window.__scelta = 1; } }], 'Altro di prova'); t.classList.add('prova-t'); "
L = "[{ t: 'Prima voce', f: () => { window.__scelta = 1; } }], 'Prova'"
FIG = "await caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined'); FigureLibro.zoom(document.querySelector('.sotto-b'), 'icona-192.png', { dida: 'Figura di prova', s: '4' }); "
AIU = "await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); "
D = "[{ id: 'd1', t: 'mcq', lv: 'Base', q: 'Quale nervo innerva il deltoide?', o: ['Ascellare', 'Radiale', 'Ulnare', 'Mediano'], e: ['Perché sì.'], ew: ['', '', ''], r: 'Libro' }, { id: 'd2', t: 'mcq', lv: 'Base', q: 'What does the median split?', o: ['The sample', 'The mean', 'The range', 'The mode'], e: ['Yes.'], ew: ['', '', ''], r: 'Book' }]"
QUIZ = "void QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'ch', titolo: 'P', k: 1, n: 2 }, () => JSON.parse(JSON.stringify(" + D + ")), { occh: 'P', titolo: 'P', modo: 'studio', statiche: true }); await new Promise(r => { const f = () => document.querySelector('.qz-domanda') ? setTimeout(r, 300) : setTimeout(f, 50); f(); }); "
# nome, come si apre, che cosa si chiude, che cosa resta sotto, dove si tocca «fuori» (None = occupa tutto lo schermo)
SUP = [
  ('foglio', "foglio({ titolo: 'Prova', corpo: h('p', null, 'Testo') });", 'dialog.foglio-sfondo', '', (180, 12)),
  ('foglio sopra un visore', V + "foglio({ titolo: 'Prova', corpo: h('p', null, 'Testo') });", 'dialog.foglio-sfondo', '.visore', (180, 12)),
  ('domanda', "void chiedi('Sicuro?', [{ testo: 'Sì', valore: 's' }]);", 'dialog.dialogo-sfondo', '', (180, 12)),
  ('visore', V, '.visore', '', None),
  ('menu a tendina', T + "document.querySelector('main').prepend(t); t.click();", '.tendina-menu', '', (20, 700)),
  ('menu a tendina in un visore', V + T + "v.barra.append(t); t.click();", '.tendina-menu', '.visore', (20, 700)),
  ('menu del tocco lungo', "apriMenuLungo(document.querySelector('.tabbar button'), " + L + ");", '.lungo-sfondo:not(.esce)', '', (180, 60)),
  ('menu del tocco lungo in un visore', V + "apriMenuLungo(document.querySelector('.sotto-b'), " + L + ");", '.lungo-sfondo:not(.esce)', '.visore', (180, 700)),
  ('figura ingrandita', V + FIG, '.fig-zoom', '.visore', (180, 640)),
  ('fumetto in un quiz', QUIZ + AIU + "Aiuti.uno('quizstrumenti', true);", '.aiuto', '.visore', (180, 30)),
  ('pannello delle note del quiz', QUIZ + "document.querySelector('.visore [title=\"Note rapide\"]').click();", 'dialog.qz-pannello', '.visore', (180, 12)),
  ('tutorial', "void Dominio.tutorial();", 'dialog.tour', '', None),
  ('mappa', "apriMappa(); await new Promise(r => { const f = () => document.querySelector('.mp-sfondo') ? setTimeout(r, 300) : setTimeout(f, 50); f(); }); document.activeElement.blur();", 'dialog.mp-sfondo', '', None),
  ('foglio sopra una figura', V + FIG + "foglio({ titolo: 'Prova', corpo: h('p', null, 'Testo') });", 'dialog.foglio-sfondo', '.fig-zoom', (180, 12)),
  ('foglio sopra un fumetto', AIU + "Aiuti.mostra(); foglio({ titolo: 'Prova', corpo: h('p', null, 'Testo') });", 'dialog.foglio-sfondo', '', (180, 12)),
  ('foglio sopra il fumetto del quiz', QUIZ + AIU + "Aiuti.uno('quizstrumenti', true); foglio({ titolo: 'Prova', corpo: h('p', null, 'Testo') });", 'dialog.foglio-sfondo', '.visore .aiuto', (180, 12)),
  ('fumetto', AIU + "Aiuti.mostra ? Aiuti.mostra() : Aiuti.dopo('oggi', true);", '.aiuto', '', (180, 30)),
]
PRONTO = "() => document.querySelector('.tabbar') && UI.scheda"
def aperto(pg, sel): return pg.locator(sel).count() > 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, apri, sel, sotto, fuori in SUP:
        for gesto in ('Esc', 'Indietro', 'tocco fuori'):
            if gesto == 'tocco fuori' and not fuori: continue
            ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block', has_touch=True); chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
            pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e))); pg.goto('about:blank'); pg.goto(URL); pg.wait_for_function(PRONTO)
            pg.evaluate("() => vai('altro')"); pg.evaluate("() => vai('oggi')"); pg.locator('main').click(position={'x': 4, 'y': 4})
            pg.evaluate("async () => { " + apri + " }")
            try: pg.locator(sel).first.wait_for(timeout=4000)
            except Scaduto: ok(False, '%s: non si è aperto' % nome); ctx.close(); break
            pg.wait_for_function(FERMO); prima = pg.evaluate('UI.scheda')
            if gesto == 'Esc': pg.keyboard.press('Escape')
            elif gesto == 'Indietro': pg.go_back(wait_until='commit')
            else: pg.touchscreen.tap(*fuori)
            try: pg.wait_for_function("s => !document.querySelector(s)", arg=sel, timeout=2000); chiuso = True
            except Scaduto: chiuso = False
            resta = pg.url.startswith('http') and pg.evaluate('UI.scheda') == prima and (not sotto or aperto(pg, sotto)) and not pg.evaluate("() => !!window.__scelta || [...document.querySelectorAll('#avvisi .avviso')].some(a => /per uscire/.test(a.textContent))")
            ok(chiuso and resta, '%s · %s: %s' % (nome, gesto, 'si chiude solo lui' if chiuso and resta else ('NON si chiude' if not chiuso else 'si chiude') + ('' if resta else ', e sparisce o cambia anche ciò che c’è sotto'))); ctx.close()
    # 23/12 (D): selezionare il testo della nota e rilasciare fuori dal pannello del quiz non lo chiude; né premere fuori e rilasciare dentro
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e))); pg.goto(URL); pg.wait_for_function(PRONTO); pg.evaluate("async () => { " + QUIZ + "document.querySelector('.visore [title=\"Note rapide\"]').click(); }")
    d = pg.locator('dialog.qz-pannello'); d.wait_for(); pg.wait_for_function("() => [...document.styleSheets].some(s => /quiz-sessione[.]css/.test(s.href || ''))", timeout=15000); pg.wait_for_function(FERMO); q = d.locator('textarea').bounding_box(); dentro, fuori = (q['x'] + 30, q['y'] + 30), (180, 12)
    for nome, da, a in (('da dentro a fuori', dentro, fuori), ('da fuori a dentro', fuori, dentro)):
        pg.evaluate("() => { window.__clic = 0; document.addEventListener('click', () => { window.__clic = 1; }, { capture: true, once: true }); }")
        pg.mouse.move(*da); pg.mouse.down(); pg.mouse.move(*a, steps=4); pg.mouse.up(); pg.wait_for_function('() => window.__clic'); ok(pg.evaluate("() => !!document.querySelector('dialog.qz-pannello')?.open"), 'pannello delle note, tocco %s: resta aperto' % nome)
    ctx.close()
    # gesti che NON chiudono: spostare la figura con il dito, scorrere la pagina con un fumetto aperto
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); chiudi_rete(ctx, forza=True); ctx.add_init_script(MASCOTTE_SPENTA)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: js.append(str(e))); pg.goto(URL); pg.wait_for_function(PRONTO); pg.evaluate("async () => { " + V + FIG + " }"); pg.locator('.fig-zoom').wait_for(); pg.wait_for_function(FERMO)
    pg.mouse.move(180, 640); pg.mouse.down(); pg.mouse.move(120, 600, steps=4); pg.mouse.up(); q = pg.locator('.fig-zoom img').bounding_box(); pg.mouse.click(q['x'] + q['width'] / 2, q['y'] + q['height'] / 2); pg.wait_for_function(FERMO)
    ok(aperto(pg, '.fig-zoom'), 'figura ingrandita: trascinare o toccare la figura non chiude')
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.fig-zoom')"); pg.keyboard.press('Escape'); pg.evaluate("async () => { " + AIU + "Aiuti.mostra(); }"); pg.locator('.aiuto').wait_for()
    pg.mouse.move(180, 400); pg.mouse.wheel(0, 40); pg.wait_for_function(FERMO); ok(aperto(pg, '.aiuto'), 'fumetto: scorrere la pagina non lo chiude'); ctx.close()
    b.close()
ok(not js, 'nessun errore nella pagina %s' % js[:2])
srv.shutdown(); print('TUTTO OK chiudi_uguale' if not err else '%d FALLITI' % len(err)); raise SystemExit(1 if err else 0)
