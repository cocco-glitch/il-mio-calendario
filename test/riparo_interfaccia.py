"""23/12/2026, caccia agli errori, zona interfaccia (A). Dati inventati, rete chiusa, AI simulata. Un caso per difetto: [A-n]."""
import os, re, subprocess
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attesa, giorno_con_piano, FERMO
RAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(RAD, 'dist'))
FOTO, err = os.environ.get('IMC_FOTO'), []
PUL = "() => { document.querySelectorAll('dialog[open], .aiuto, .tendina-menu, .lungo-sfondo').forEach(x => x.remove()); document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); }"
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def pagina(br, w=360, h=780, tema='chiaro', scala=1):
    ctx = br.new_context(viewport={'width': w, 'height': h}, has_touch=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); ctx.route('https://**/*', lambda r: r.abort()); giorno_con_piano(ctx)
    pg = ctx.new_page(); pg.set_default_timeout(8000); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(base + 'index.html', 'owner'))
    pg.wait_for_function("() => Studio.pkStep().length >= 3", timeout=20000)
    pg.evaluate("([t, s]) => { const i = imp(); i.tema = t; i.scala = s; Stato.salva(i); applicaTema(); disegna(); }", [tema, scala]); return pg
def apri(pg, js, sel=None):
    pg.evaluate(PUL); pg.evaluate('() => { ' + js + ' }')
    if sel: pg.locator(sel).first.wait_for()
    pg.wait_for_function(FERMO)   # fine dell'entrata: qui si misurano posizioni
def foto(pg, n):
    if FOTO: pg.screenshot(path=os.path.join(FOTO, n + '.png'))
def doppio(pg, loc, ms):
    """Due tocchi nello stesso punto a distanza di `ms`, come un dito: il secondo cade su ciò che c'è lì in quel momento."""
    r = loc.bounding_box(); pg.mouse.click(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2, click_count=2, delay=ms / 2); pg.wait_for_function(FERMO)
def indietro(pg, cond): pg.evaluate("history.back()"); return attesa(pg.wait_for_function, cond, timeout=2000)
FUORI = "s => { const c = document.querySelector(s), r = c.getBoundingClientRect(); return [c.scrollWidth - c.clientWidth, ...[...c.querySelectorAll('*')].map(e => Math.round(e.getBoundingClientRect().right - r.right))].reduce((a, b) => Math.max(a, b), 0); }"

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = pagina(br)
    # [A-1] Indietro chiude prima il menu aperto, e solo quello
    apri(pg, "UI.studioSub = null; vaiStudio('piano')", 'main .tendina-btn'); pg.locator('main .tendina-btn').first.click(); pg.locator('.tendina-menu').wait_for()
    ok(indietro(pg, "() => !document.querySelector('.tendina-menu')") and pg.evaluate("UI.scheda") == 'studio', 'A-1 tendina aperta: Indietro la chiude e resta in Studio')
    ok(indietro(pg, "() => UI.scheda === 'oggi'"), 'A-1 il secondo Indietro torna a Oggi, come prima')
    apri(pg, "vai('biblioteca')"); pg.locator('.tabbar button').nth(2).dispatch_event('contextmenu'); pg.locator('.lungo-menu').wait_for()
    ok(indietro(pg, "() => !document.querySelector('.lungo-sfondo')") and pg.evaluate("UI.scheda") == 'biblioteca', 'A-1 menu del tocco prolungato: Indietro lo chiude e resta nella pagina')
    pg.wait_for_function("() => performance.now() - lungoAppena > 500")   # dopo un tocco prolungato l'app ignora i clic per mezzo secondo
    apri(pg, "apriAppunto()", 'dialog[open] .tendina-btn'); pg.locator('dialog[open] .tendina-btn').first.click(); pg.locator('.tendina-menu').wait_for()
    ok(indietro(pg, "() => !document.querySelector('.tendina-menu')") and pg.locator('dialog[open]').count() == 1, 'A-1 menu dentro un visore: si chiude il menu, il visore resta')
    # [A-8] doppio tocco su «Salva»: un evento solo e niente finestra «Nuovo» aperta dal + che sta sotto
    for ms in (80, 200, 350):
        apri(pg, "vai('oggi'); apriEvento(undefined, undefined, { inizio: oggi() })", 'dialog[open] input'); n = pg.evaluate("Stato.tutti('evento').length"); pg.locator('dialog[open] input').first.fill('Doppio %d' % ms)
        doppio(pg, pg.locator('dialog[open] button', has_text='Salva').first, ms); r = pg.evaluate("[Stato.tutti('evento').length, document.querySelectorAll('dialog[open]').length]")
        ok(r == [n + 1, 0], 'A-8 doppio tocco su Salva a %d ms: un evento, nessuna finestra (%s)' % (ms, r))
    apri(pg, "vai('cal', 'mese')", '.cal-nav'); att = pg.evaluate("() => { const d = new Date(UI.giorno || oggi()); return [0, -2].map(k => new Date(d.getFullYear(), d.getMonth() + k, 1).toLocaleDateString('it-IT', { month: 'long', year: 'numeric' })); }"); doppio(pg, pg.get_by_label('Precedente'), 120)
    r = pg.locator('.cal-titolo').inner_text().lower(); ok(r == att[1], 'A-8 due tocchi veri sullo stesso pulsante contano due volte (%s → %s)' % (att[0], r))
    apri(pg, "foglio({ titolo: 'Sotto', corpo: h('p', null, 'uno') }); foglio({ titolo: 'Sopra', corpo: h('p', null, 'due') })", 'dialog[open] .btn-testo'); doppio(pg, pg.locator('dialog[open] .btn-testo', has_text='Chiudi').last, 120)
    ok(pg.locator('dialog[open]').count() == 0, 'A-8 due «Chiudi» di fila chiudono due fogli sovrapposti')
    # [A-3] lezione di 2 concetti: un doppio tocco su «Avanti» va al secondo, non la chiude (build per Claude, risposte simulate)
    subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True); srv2, base2 = servi(os.path.join(RAD, 'dist-artefatto'))
    ns = {}; exec(re.search(r"^ANAT = .*?(?=^with sync_playwright)", open(os.path.join(RAD, 'test', 'lezione_schermate.py'), encoding='utf8').read(), re.S | re.M).group(0), ns)
    for w, h in ((390, 844), (820, 1180)):
        ctx = br.new_context(viewport={'width': w, 'height': h}, has_touch=True, locale='it-IT', service_workers='block'); ctx.add_init_script(ns['SAMPLE']); pz = ctx.new_page(); pz.goto(base2 + 'index.html'); pz.wait_for_selector('.tabbar')
        pz.evaluate("""a => Promise.all([Stato.salva({ id: 'lz-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia di prova', materia: 'Anatomia', fonte: 'auto', mappa: { fonte: 'mano', affidabilita: 'esatta', tratti: [{ pdfDa: 1, pdfA: 4, stampDa: 41 }] },
          pdf: [{ nome: 'anat.pdf', id: 'locale-lzanat', versione: 'v1', pagine: 4 }] }), TestoPdf.inCache('bib:locale-lzanat', 'eol', a)])""", ns['ANAT'])
        for ms in (80, 350):
            pz.evaluate(PUL); pz.evaluate("() => { Stato.tutti('lezione').forEach(x => Stato.elimina(x.id)); void caricaChunk('lezione.js', () => typeof Lezione !== 'undefined').then(() => Lezione.apri('lz-anat', [1, 2, 3, 4], { titolo: 'Plesso brachiale', concetti: ['radici del plesso brachiale', 'nervo mediano'] })); }")
            pz.wait_for_function("() => /p\\. 41/.test(document.querySelector('.lz-testo')?.textContent || '')", timeout=15000); pz.locator('.lz-nav .btn', has_text='Avanti').wait_for(); pz.wait_for_function(FERMO); a = pz.locator('.lz-nav .btn', has_text='Avanti'); a.scroll_into_view_if_needed(); doppio(pz, a, ms)
            r = pz.evaluate("(document.querySelector('dialog[open] .lz-pos') || {}).textContent || 'chiusa'"); ok('2 di 2' in r, 'A-3 %d px, doppio tocco a %d ms: %s' % (w, ms, r))
        pz.locator('.lz-nav .btn', has_text='Fine').click(); ok(attesa(pz.locator('dialog[open] .lz').wait_for, state='detached', timeout=2000), 'A-3 un tocco vero su «Fine» chiude la lezione'); ctx.close()
    srv2.shutdown()
    # [A-5] la parte delle schede in «Crea piano» (I4, era «Genera un piano» in 5 passi) sta nello schermo a 360 in ogni sezione, con i margini e le lettere al centro
    apri(pg, "UI.altroSez = 'studio'; vai('altro')", 'button:has-text("Crea piano")'); pg.locator('button:has-text("Crea piano")').first.click(); pg.locator('.pai-parti button:has-text("Schede dei corsi")').click(); pg.locator('.pai-schede').wait_for(); pg.wait_for_function(FERMO)
    MARG = "() => { const v = [...document.querySelectorAll('.modulo > *')].filter(e => e.offsetHeight).map(e => Math.round(e.getBoundingClientRect().left)); return [Math.min(...v), Math.max(...v)]; }"
    pezzi = pg.locator('.pai-schede > details > summary').all(); ok(len(pezzi) == 4, 'A-5 quattro sezioni piegate (%d)' % len(pezzi))
    for k in range(5):
        if k: pezzi[k - 1].click(); pg.wait_for_function(FERMO)
        if k == 4: pg.wait_for_selector('.gen-anteprima .gen-giorno-riga')
        r = pg.evaluate("() => { const c = document.querySelector('dialog[open] .modulo').parentElement; return c.scrollWidth - c.clientWidth; }"); a, z = pg.evaluate(MARG); foto(pg, 'piano-%d' % (k + 1))
        ok(r == 0 and a >= 12, 'A-5 sezione %d: niente fuori a destra (%s px), margine sinistro %s px' % (k, r, a)); ok(a == z, 'A-5 sezione %d: ogni gruppo parte dallo stesso bordo (%s, %s px)' % (k, a, z))
    s = pg.evaluate("() => Math.max(...[...document.querySelectorAll('.pai-giorni label')].map(g => { const a = g.getBoundingClientRect(), q = document.createRange(); q.selectNodeContents(g.querySelector('span')); const b = q.getBoundingClientRect(); return Math.abs(a.left + a.width / 2 - b.left - b.width / 2); }))")
    ok(s < 1.5, 'A-5 nome del giorno al centro del suo riquadro (scarto %.1f px)' % s)
    # [A-6] titoli delle materie ed etichetta «debole» ≥ 4,5:1 con ogni colore della tavolozza; [A-13] opzioni non scelte ≥ 4,5:1
    AUD = open(os.path.join(RAD, 'test', 'a11y_audit.js'), encoding='utf8').read()
    for tema in ('chiaro', 'scuro'):
        pg.context.close(); pg = pagina(br, tema=tema); apri(pg, "vai('oggi')")
        pg.evaluate("""async () => { await caricaChunk('progressi.js', () => typeof sezionePuntiDeboli !== 'undefined');
          window.puntiDeboli = () => ({ quiz: 3, gruppi: PALETTE_MATERIE.map((c, i) => ({ nome: 'Materia ' + i, colore: c, righe: [{ tipo: 'Calcolo', ok: 3, tot: 10 }] })) });
          foglio({ titolo: 'Colori', corpo: h('div', null, sezionePuntiDeboli(), PALETTE_MATERIE.map((c, i) => h('div.card', null, h('h2.card-titolo', { style: { '--c': c } }, 'Card ' + i), h('h2.sub-titolo', { style: { '--c': c } }, 'Step ' + i), h('h3.pad-nome', { style: { '--c': c } }, 'Concetti ' + i))),
            h('div.qz', null, h('button.qz-opz-b.spento', { disabled: true }, h('span.qz-lett', null, 'A'), h('span', null, 'Un’opzione non scelta')))) }); }""")
        pg.wait_for_function(FERMO); foto(pg, 'colori-' + tema); r = [(x['testo'][:22], x['r']) for x in pg.evaluate('(' + AUD + ')(null)')['contrasto']]
        k = [x for x in r if x[0] != 'A' and 'opzione' not in x[0]]; ok(not k, 'A-6 %s: titoli ed etichette ≥ 4,5:1 (%s)' % (tema, k[:4]))
        k = [x for x in r if x[0] == 'A' or 'opzione' in x[0]]; ok(not k, 'A-13 %s: opzione non scelta ≥ 4,5:1 (%s)' % (tema, k))
    src = {f: open(os.path.join(RAD, 'src', f), encoding='utf8').read() for f in ('su-richiesta/07-progressi.ts', 'su-richiesta/07-pianoschede.ts', 'su-richiesta/07-padronanzaui.ts', '07-studio.ts')}
    r = [f for f, t in src.items() if re.search(r"titolo'|pad-nome'", t) and re.search(r"(?:titolo|pad-nome)', \{ style: \{ color: (?:g\.colore|col\b|coloreMateria|m ===)", t)]; ok(not r, 'A-6 nessun titolo scritto col colore puro della materia (%s)' % r)
    # [A-7] conferma di eliminazione: il fuoco parte da «Annulla»; dopo l'eliminazione c'è «Annulla» e rimette tutto
    for tipo, crea, f in (('evento', "{ id: 'rip-e', type: 'evento', updatedAt: 0, titolo: 'Da togliere', inizio: ymd(oggi()) + 'T10:00', fine: ymd(oggi()) + 'T11:00' }", 'eliminaEvento'),
                          ('task', "{ id: 'rip-t', type: 'task', updatedAt: 0, titolo: 'Da togliere', priorita: 0, fatto: false }", 'eliminaTask'), ('esame', "{ id: 'rip-x', type: 'esame', updatedAt: 0, nome: 'Da togliere', data: '2027-02-10' }", 'eliminaEsame')):
        vivo = "() => Stato.tutti('%s').filter(x => x.id.startsWith('rip-')).length" % tipo
        apri(pg, "Stato.salva(%s); const r = Stato.tutti('%s').find(x => x.id.startsWith('rip-')); %s(r)" % (crea, tipo, f), '.dialogo'); a = pg.evaluate("document.activeElement.innerText"); pg.keyboard.press('Enter'); pg.locator('.dialogo').wait_for(state='detached')
        ok(a == 'Annulla' and pg.evaluate(vivo) == 1, 'A-7 %s: Invio su «Eliminare?» non elimina (fuoco su «%s»)' % (tipo, a))
        apri(pg, "Stato.salva(%s); %s(Stato.tutti('%s').find(x => x.id.startsWith('rip-')))" % (crea, f, tipo), '.dialogo'); pg.locator('.dialogo .pericolo').click(); pg.locator('.dialogo').wait_for(state='detached'); d = pg.evaluate(vivo)
        b = pg.locator('#avvisi .avviso button', has_text='Annulla'); c = attesa(b.first.wait_for, timeout=2000)
        if c: b.first.click()
        ok(d == 0 and c and attesa(pg.wait_for_function, '() => (' + vivo + ')() === 1', timeout=2000), 'A-7 %s: eliminato, «Annulla» lo rimette (%s, %s)' % (tipo, d, c))
    # verifica di D (23/12): I-1 «Solo questo evento», I-3 pulsanti a sola icona, I-4 «Annulla» non copre una modifica arrivata dopo
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); Stato.salva({ id: 'se1', type: 'evento', updatedAt: 0, titolo: 'Lab', inizio: '2026-12-21T10:00', fine: '2026-12-21T11:00', rrule: { freq: 'W', interval: 1 } }); const e = Stato.prendi('se1'), o = occorrenzeTra(new Date(2026, 11, 21), new Date(2026, 11, 22)).find(x => x.ev.id === 'se1'); eliminaEvento(e, o); }")
    pg.locator('.dialogo button', has_text='Solo questo evento').click(); b = pg.locator('#avvisi .avviso button', has_text='Annulla'); c = attesa(b.first.wait_for, timeout=2000); d = pg.evaluate("(Stato.prendi('se1').exdate || []).length")
    if c: b.first.click()
    ok(c and d == 1 and pg.evaluate("(Stato.prendi('se1').exdate || []).length") == 0, 'I-1 «Solo questo evento»: tolto, e «Annulla» lo rimette (%s)' % d)
    pg.evaluate("() => { document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); Stato.salva({ id: 'tk9', type: 'task', updatedAt: 0, titolo: 'prima', priorita: 0, fatto: false }); eliminaConAnnulla(['tk9'], 'Via.'); const r = { ...Stato.rec.get('tk9'), titolo: 'cambiato altrove', updatedAt: Date.now() + 5000 }; delete r.deleted; Stato.unisci([r]); }")
    pg.locator('#avvisi .avviso button', has_text='Annulla').first.click(); ok(pg.evaluate("Stato.prendi('tk9').titolo") == 'cambiato altrove', 'I-4 «Annulla» non copre ciò che un altro dispositivo ha cambiato dopo')
    pg.evaluate("() => { window.__ic = 0; const f = (id, et, fn) => { const b = document.createElement('button'); b.id = id; b.setAttribute('aria-label', et); b.style.cssText = 'position:fixed;left:100px;top:300px;width:60px;height:60px;z-index:99999'; b.onclick = fn; return b; }; document.body.append(f('ic2', 'Elimina', () => { window.__ic++; })); const d = document.createElement('dialog'); d.append(f('ic1', 'Chiudi', () => d.remove())); document.body.append(d); d.showModal(); }")
    pg.mouse.click(130, 330); pg.mouse.click(130, 330); ok(pg.evaluate("window.__ic") == 0 and pg.locator('#ic1').count() == 0, 'I-3 doppio tocco su un\'icona: il secondo non preme l\'icona sotto'); pg.evaluate("document.getElementById('ic2').remove()")
    pg.evaluate("() => { window.__v = ''; chiedi('Prima', [{ testo: 'Uno', valore: 'u' }]).then(() => chiedi('Quali pagine?', [{ testo: 'Inserisci', valore: 'i' }], '', '')).then(v => { window.__v = v; }); }")
    pg.locator('.dialogo button', has_text='Uno').click(trial=True)   # 24/12: una conferma non sente il dito nei primi 400 ms; qui si aspetta che il pulsante sia attivo
    q = pg.locator('.dialogo button', has_text='Uno').bounding_box(); pg.mouse.click(q['x'] + 20, q['y'] + 20); i = pg.locator('.dialogo input'); i.wait_for(timeout=2000); i.fill('6-7')
    pg.locator('.dialogo button', has_text='Inserisci').click(); ok(attesa(pg.wait_for_function, "() => window.__v === '6-7'", timeout=1500), 'A-8 chi scrive fra due tocchi non viene bloccato')
    for ms in (40, 120, 300):   # Z-1: due domande di fila nello stesso punto, la seconda elimina
        pg.evaluate("() => { window.__v = ''; chiedi('Prima', [{ testo: 'Avanti', valore: 'a' }]).then(() => chiedi('Seconda', [{ testo: 'Elimina tutto', valore: 'x', pericolo: true }])).then(v => { window.__v = v; }); }")
        pg.locator('.dialogo button', has_text='Avanti').click(trial=True)
        q = pg.locator('.dialogo button', has_text='Avanti').bounding_box(); x, y = q['x'] + 20, q['y'] + 20; pg.mouse.click(x, y); pg.wait_for_timeout(ms); pg.mouse.click(x, y)
        resta = pg.evaluate("window.__v") == '' and pg.locator('.dialogo button', has_text='Elimina tutto').count() == 1; pg.locator('.dialogo button', has_text='Elimina tutto').click()
        ok(resta and attesa(pg.wait_for_function, "() => window.__v === 'x'", timeout=1500), 'Z-1 doppio tocco a %d ms: «Elimina tutto» resta da confermare, poi si preme' % ms)
    apri(pg, "chiedi('Tenere?', [{ testo: 'Tieni', valore: 'a' }, { testo: 'Butta', valore: 'b', pericolo: true }])", '.dialogo'); ok(pg.evaluate("document.activeElement.innerText") == 'Tieni', 'A-7 prima scelta innocua: il fuoco resta lì')
    # [A-16] calendario: partendo da oggi, due tocchi rapidi nello stesso punto su «Successivo» vanno avanti di due mesi
    apri(pg, "UI.data = oggi(); vai('cal', 'mese')", '.cal-nav'); att = pg.evaluate("() => { const d = oggi(); return new Date(d.getFullYear(), d.getMonth() + 2, 1).toLocaleDateString('it-IT', { month: 'long', year: 'numeric' }); }")
    doppio(pg, pg.locator('.cal-nav button[aria-label=Successivo]'), 120); foto(pg, 'A16'); r = pg.locator('.cal-titolo').inner_text().lower(); ok(r == att, 'A-16 due tocchi su «Successivo» da oggi: %s (atteso %s)' % (r, att))
    # [A-9] «Ripasso su misura»: etichetta e menu di ogni filtro sulla stessa riga, menu incolonnati
    apri(pg, "caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.apri())", '.ripasso-filtro'); foto(pg, 'misura')
    r = pg.evaluate("() => [...document.querySelectorAll('.ripasso-filtro')].map(l => { const a = l.querySelector('span').getBoundingClientRect(), b = l.querySelector('select').getBoundingClientRect(); return [Math.round(b.left), Math.round(b.right), Math.abs((a.top + a.bottom - b.top - b.bottom) / 2) < 3, Math.round(l.getBoundingClientRect().top)]; })")
    ok(len(r) == 5 and len({x[0] for x in r}) == 1 and len({x[1] for x in r}) == 1 and all(x[2] for x in r) and len({x[3] for x in r}) == 5, 'A-9 cinque filtri in colonna (%s)' % r)
    # [A-10] fila delle attività della sessione: 3, 10 o 16, tutte dentro lo schermo
    for n in (3, 10, 16):
        apri(pg, "foglio({ titolo: 'Sessione', corpo: h('div.modulo', null, h('div.sessione-segmenti', null, Array.from({ length: %d }, () => h('span.segmento-studio', null, icona('libri', 16))))) })" % n, '.sessione-segmenti'); foto(pg, 'segmenti-%d' % n)
        r = pg.evaluate(FUORI, '.sessione-segmenti'), pg.evaluate(FUORI, 'dialog[open] .foglio-corpo'); ok(r == (0, 0), 'A-10 %d attività: niente tagliato a destra (%s)' % (n, r))
    # [A-11] Oggi a 360 px con testo «Molto grande»: il rito della giornata resta dentro la scheda «Adesso»
    pg.context.close(); pg = pagina(br, scala=1.25); apri(pg, "vai('oggi')", '.card.adesso')
    pg.evaluate("() => { document.querySelectorAll('.adesso-testa > .rituale').forEach(x => x.remove()); document.querySelector('.adesso-testa').append(h('div.rituale', null, h('button.btn-testo', { type: 'button' }, icona('luna', 18), ' Chiudi la giornata'))); }"); foto(pg, 'oggi-125')
    r = pg.evaluate(FUORI, '.card.adesso'); ok(r <= 0, 'A-11 niente esce dalla scheda (%s px)' % r)
    # [A-12] «Studia ·»: campi in colonna, larghi uguali, il campo del PDF compreso
    apri(pg, "const s = Studio.pkStep()[0]; caricaFontiStudio().then(() => { const d = foglio({ titolo: 'x', corpo: h('div.modulo.fonti-prepara', null, h('label', null, 'Libro', h('select', null, h('option', null, 'Uno'))), h('label', null, 'PDF dal dispositivo', h('input', { type: 'file' })), h('label', null, 'Pagine', h('input', { type: 'text' }))) }); })", '.fonti-prepara'); foto(pg, 'fonti')
    r = pg.evaluate("() => [...document.querySelectorAll('.fonti-prepara > label > *')].map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.right), b.height >= 44]; })"); ok(len(r) == 3 and len({(x[0], x[1]) for x in r}) == 1 and all(x[2] for x in r), 'A-12 tre campi con gli stessi bordi, alti almeno 44 px (%s)' % r)
    # [A-2] «Molto grande» vale anche per fogli, conferme, visori, menu e avvisi, senza che nulla esca dallo schermo; [A-4] il timer non copre la barra
    ALTO = "s => { const e = [...document.querySelectorAll(s)].find(x => x.checkVisibility() && x.textContent.trim()), r = document.createRange(); r.selectNodeContents(e); return r.getClientRects()[0].height; }"
    LARGHI = "() => { const c = [...document.querySelectorAll('dialog[open], .tendina-menu, .lungo-menu')].pop() || document.getElementById('avvisi'); return [...c.querySelectorAll('*')].filter(e => { const r = e.getBoundingClientRect(); return e.checkVisibility() && !e.closest('svg') && r.width && (r.right > innerWidth + 1 || r.left < -1); }).length; }"
    PUNTI = [('foglio', "apriEvento(undefined, undefined, { inizio: oggi() })", 'dialog[open] .foglio-titolo'), ('conferma', "void chiedi('Eliminare?', [{ testo: 'Elimina', valore: 'x', pericolo: true }], 'Testo di prova')", '.dialogo-testo'),
             ('visore', "apriAppunto()", 'dialog[open] .visore-titolo'), ('avviso', "vai('oggi'); avviso('Copia fatta', 20000)", '#avvisi .avviso'),
             ('tendina', "vai('cal', 'agenda'); document.querySelector('main .st-azioni').click()", '.tendina-menu button'), ('menu lungo', "vai('oggi'); document.querySelectorAll('.tabbar button')[2].dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }))", '.lungo-menu button')]
    TIMER = "() => { const r = s => document.querySelector(s).getBoundingClientRect(); return Math.round(r('.tabbar').top - r('#timer-barra').bottom); }"
    alt = {}
    for s in (1, 1.25):
        pz = pagina(br, scala=s)
        for n, js, sel in PUNTI:
            apri(pz, js, sel); alt[n, s] = pz.evaluate(ALTO, sel)
            if s > 1: foto(pz, 'A2-' + n.replace(' ', '-')); ok(pz.evaluate(LARGHI) == 0, 'A-2 %s a 1,25: niente fuori dallo schermo a 360 px' % n)
        apri(pz, "vai('oggi'); Timer.avvia({ titolo: 'Prova', durata: 25 })", '#timer-barra'); d = pz.evaluate(TIMER); foto(pz, 'A4-%s' % s); ok(0 <= d <= 20, 'A-4 testo a %s: il timer sta sopra la barra delle schede (distanza %d px)' % (s, d))
        # la penna scrive dove si tocca: il segno cade sotto il dito anche con il testo ingrandito
        apri(pz, "apriAppunto()", 'dialog[open]'); pz.locator('dialog[open] button', has_text='A mano').first.click(); pz.locator('.mano-vivo').wait_for(); pz.wait_for_function(FERMO)
        z = pz.evaluate("() => { const v = document.querySelector('.mano-vivo'), r = v.getBoundingClientRect(); return r.width / v.offsetWidth; }"); ok(abs(z - 1) < .01, 'A-2 foglio a mano a %s: un pixel del dito è un pixel del foglio (%.2f)' % (s, z))
        pz.context.close()
    for n, _, _ in PUNTI: ok(1.2 <= alt[n, 1.25] / alt[n, 1] <= 1.3, 'A-2 %s: il testo cresce con la scelta (%.0f → %.0f px)' % (n, alt[n, 1], alt[n, 1.25]))
    # nel quiz a 1,25 le tre certezze si leggono intere («Abbastanza» era tagliato)
    pz = pagina(br, scala=1.25); apri(pz, "conCrea(() => CreaQuiz.leggero({ titolo: 'Prova' }))", '.cql-leggi'); m = pz.locator('dialog select').first; m.select_option(index=m.locator('option').count() - 1); pz.locator('dialog input:visible').first.fill('Storia')
    pz.get_by_label('Domande in JSON o testo').fill('{"domande": [{"q": "Quale trattato chiuse la guerra dei Trent anni nel 1648 in Europa centrale?", "opzioni": ["Pace di Vestfalia", "Pace di Augusta", "Trattato di Utrecht", "Congresso di Vienna"], "corretta": 0, "spiegazione": "La pace di Vestfalia chiuse la guerra nel 1648."}]}')
    pz.locator('.cql-leggi').click(); pz.locator('.cql-salva').click(); pz.locator('dialog.visore .qz-cert .chip').first.wait_for(); pz.wait_for_function(FERMO); foto(pz, 'A2-quiz')
    t = pz.evaluate("() => [...document.querySelectorAll('.qz-cert .chip')].map(b => b.innerText.trim() + (b.scrollWidth > b.clientWidth + 1 || b.getBoundingClientRect().right > b.parentElement.getBoundingClientRect().right + 1 ? ' TAGLIATO' : ''))"); ok(len(t) == 3 and not any('TAGLIATO' in x for x in t), 'A-2 quiz a 1,25: le tre certezze si leggono intere (%s)' % t); pz.context.close()
    pz = pagina(br, w=844, h=390, scala=1.25); apri(pz, "vai('oggi'); document.querySelectorAll('.tabbar button')[2].dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }))", '.lungo-menu'); r = pz.locator('.lungo-menu').bounding_box()
    ok(r['y'] >= 0 and r['y'] + r['height'] <= 390, 'A-2 telefono di traverso: il menu lungo sta nello schermo (%d–%d di 390)' % (r['y'], r['y'] + r['height'])); pz.context.close()
    br.close()
srv.shutdown()
print('TUTTO OK riparo_interfaccia' if not err else 'FALLITI: ' + ' | '.join(err)); raise SystemExit(1 if err else 0)
