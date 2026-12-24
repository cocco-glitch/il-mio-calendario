"""Allineamenti di L-B (21/12/2026, ruolo A; approvati dall'utente alle 12:55). Nella PWA la lezione si crea solo in Claude:
gli altri ingressi dicono la stessa cosa del tasto di «Studia», cioè ci sono se la lezione c'è e altrimenti avvisano.
- A lettore, menu ⋯: «Lezione con Wind · pp. A–B» solo se una lezione di Claude copre la pagina aperta; apre quella lezione.
- B Wind nel lettore: «Lezione con Wind da qui» (tieni premuto) solo se la lezione c'è, e la apre subito (0 token: niente scheda
    «Da p./A p.»); l'azione AI «lezione» senza lezione → «Da completare in Claude…». Nel prompt di Wind l'azione è «riprende».
- C «A lezione» della padronanza e voce L1 del piano restano visibili, anche senza chiave: senza lezione → «Da completare in
    Claude…» (non «Scegli prima le pagine…» né «Il PDF di questa unità…»); con la lezione della scheda → la apre.
- D «Perché…?» senza chiave: autovalutazione a 0 token. Dopo la risposta scritta: la risposta attesa e «Ci sono» / «Mi manca
    qualcosa»; l'esito si salva come stato della risposta, l'impronta della lezione non cambia, 0 chiamate AI.
- E in Claude (dist-artefatto/) nulla cambia: menu ⋯ con «Lezione con Wind · pp.» anche senza lezioni, «Perché…?» con «Controlla».
Due materie e due lingue (fisiologia IT, economics EN). Chromium 360×780. Servizi simulati: PDF (PdfCache, pdf.js), rete chiusa
nella PWA, IA contata (finta solo nel caso B dell'azione), `sample` finto in Claude."""
import json, os, subprocess, time
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
srv, BASE = servi()
srvA, BASE_A = servi(os.path.join(RAD, 'dist-artefatto'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PAGINE = ['Il potenziale di membrana a riposo dipende dai gradienti degli ioni.', 'I canali del potassio aperti a riposo lasciano uscire il potassio.',
          'La pompa sodio potassio usa ATP per portare fuori tre ioni sodio.', 'Market equilibrium is where quantity demanded equals quantity supplied.',
          'A price ceiling below equilibrium causes a shortage.', 'A price floor above equilibrium causes a surplus.']
FINTI = """pagine => {
  window.__av = []; const av = window.avviso; window.avviso = (t, ...r) => { __av.push(String(t)); return av(t, ...r); };
  PdfCache.prendi = async () => new Uint8Array([37, 80, 68, 70]); window.caricaPdfJs = async () => ({});
  const pag = { getViewport: () => ({ width: 300, height: 400 }), render: () => ({ promise: Promise.resolve(), cancel() {} }), getTextContent: async () => ({ items: [] }), cleanup() {} };
  TestoPdf.apri = async () => ({ numPages: pagine.length, getPage: async () => pag, getPageLabels: async () => null, destroy: async () => {} });
  TestoPdf.chiudi = async () => {}; TestoPdf.tutte = async d => { await d(); return pagine; };
  window.__ia = []; for (const k of ['testo', 'chiedi']) { const f = IA[k]; IA[k] = async (m, ...r) => { __ia.push(JSON.stringify(m)); if (window.__iaFinta) return __iaFinta(m); return f(m, ...r); }; }
  return Stato.salva({ id: 'lal', type: 'libro', updatedAt: 0, nome: 'Fisiologia ed economia', materia: 'Fisiologia', fonte: 'auto', mappa: null,
    pdf: [{ nome: 'Fis.pdf', id: 'pdfAL', versione: 'v1', pagine: pagine.length }] }, true); }"""
LZ = dict(id='', type='lezione', v=1, fileId='lal', pagine=[3, 4], titolo='Pompa ed equilibrio', livello='media', pos=0, voce='sk-al',
  schermate=[dict(concetto='Pompa sodio potassio', pagine=[3], testo='La pompa porta fuori tre ioni sodio usando ATP [p. 3].', livello='media',
                  domande=[dict(q='Che cosa usa la pompa?', opts=['ATP', 'Luce', 'Calore', 'Niente'], giusta='ATP', spieg='ATP [p. 3].', esiti=[]),
                           dict(q='Perché la pompa ha bisogno di energia?', giusta='Perché porta gli ioni contro il loro gradiente [p. 3].', perche=True, esiti=[])]),
             dict(concetto='Market equilibrium', pagine=[4], testo='Equilibrium: quantity demanded equals quantity supplied [p. 4].', livello='media', domande=[])])
METTI = "([r, t]) => { Stato.salva(JSON.parse(JSON.stringify(r)), true); Stato.rec.get(r.id).updatedAt = t; }"
IMPRONTA = """async id => { const r = Stato.rec.get(id);
  const c = [r.fileId, r.pagine, r.schermate.map(s => [s.concetto, s.pagine, s.testo, s.domande.map(d => [d.q, d.opts || null, d.giusta, d.spieg || '', !!d.perche])])];
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(JSON.stringify(c))); return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join(''); }"""
LETTORE = "async () => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'); void Lettore.apri(Stato.prendi('lal'), Stato.prendi('lal').pdf[0], 1); }"
NUM = "n => new RegExp('^' + n + ' \\\\/ 6').test(document.querySelector('.pdf-num')?.textContent || '')"
CHIUDI = "() => { [...document.querySelectorAll('dialog.visore')].forEach(d => d.querySelector('.visore-testa .btn-testo')?.click()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('.foglio-sfondo, .lungo-sfondo').forEach(x => x.remove()); }"
LZ_APERTA = "() => /Concetto 1 di 2/.test(document.querySelector('.lz-pos')?.textContent || '')"
CREA_PIANO = """async () => { await caricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined'); await Studio.pronto(); const oggi = new Date(); oggi.setHours(0, 0, 0, 0);
  const U = [{ uid: 'U1', titolo: 'Pompa', prereq: [], densita: 3, minutiBase: 90, concettiChiave: [], fileId: 'pdfAL', nomeFile: 'Fis.pdf', pagine: [1, 3] }];
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi, 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-al', titolo: 'Piano allinea' }));
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano);
  const p = Studio.pkPiani().find(q => q.id === 'ai-al'); for (const g of p.giorni) for (const w of g.voci) if (w.uid === 'U1' && w.livelloCognitivo === 1 && !w.isRipassoFSRS) return MenuLungo.voce(w, p, g).map(y => y.t);
  return null; }"""

def menu_lettore(pg):
    pg.locator('dialog.visore[open]').last.get_by_role('button', name='Azioni del lettore').click()
    pg.wait_for_selector('.tendina-menu [role=menuitem]')
    v = [x.strip() for x in pg.get_by_role('menuitem').all_inner_texts()]
    return v
def vai_pagina(pg, n):
    for k in range(1, 7):   # il libro finto ha 6 pagine: una pagina alla volta, ogni passo atteso sul numero
        if pg.evaluate(NUM, n): return
        cur = pg.evaluate("() => parseInt(document.querySelector('.pdf-num')?.textContent || '0', 10)")
        pg.wait_for_function(PRONTO)   # 08-lungo.ts:11: un clic entro 500 ms da un menu lungo si ignora apposta
        pg.locator('dialog.visore[open]').last.get_by_role('button', name='Pagina successiva').click()
        pg.wait_for_function("c => parseInt(document.querySelector('.pdf-num')?.textContent || '0', 10) > c", arg=cur, timeout=4000)
    ok(pg.evaluate(NUM, n), 'il lettore arriva a pagina %d' % n)
RIGA = "s => [...document.querySelectorAll(s)].map(e => { const r = e.getBoundingClientRect(); return { x: r.x, y: r.top, w: r.width }; })"   # una sola lettura
PRONTO = "() => performance.now() - lungoAppena > 650"   # 08-lungo.ts: due menu lunghi a meno di 600 ms sono un tocco solo
def lungo_wind(pg):
    pg.wait_for_function(PRONTO); pg.locator('dialog.visore[open] .masc-tasto').dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu .lungo-voce')
    v = [x.strip() for x in pg.locator('.lungo-menu .lungo-t').all_inner_texts()]
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.lungo-sfondo')"); return v   # lo sfondo resta 160 ms e prende il tocco successivo

with sync_playwright() as p:
    br = p.chromium.launch()
    # ======================= PWA, senza chiave =======================
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    chiudi_rete(ctx, forza=True); ctx.add_init_script("try { localStorage.setItem('imc-mascotte', '1'); } catch (e) {}")
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { ['imc-groq-chiave', 'imc-gemini-chiave'].forEach(k => localStorage.removeItem(k)); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); }")
    ok(not pg.evaluate("() => IN_ARTEFATTO || IA.unaChiave"), 'PWA senza chiave AI')
    pg.evaluate(FINTI, PAGINE)
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    LZ['id'] = pg.evaluate("([f, p]) => Lezione.idDi(f, p)", [LZ['fileId'], LZ['pagine']])
    pg.evaluate(METTI, [LZ, int(time.time() * 1000) - 3_600_000])
    H = pg.evaluate(IMPRONTA, LZ['id'])

    # ---- A. lettore, menu ⋯ ----
    pg.evaluate(LETTORE); pg.wait_for_function(NUM, arg=1, timeout=15000)
    v1 = menu_lettore(pg)
    ok(not any(x.startswith('Lezione con Wind') for x in v1), 'A p. 1 (nessuna lezione la copre): niente «Lezione con Wind» nel menu ⋯ (%s)' % v1)
    pg.keyboard.press('Escape'); pg.wait_for_function("() => !document.querySelector('.tendina-menu')")
    vai_pagina(pg, 3)
    v3 = menu_lettore(pg)
    ok('Lezione con Wind · pp. 3–4' in v3, 'A p. 3: «Lezione con Wind · pp. 3–4», le pagine della lezione di Claude (%s)' % v3)
    if 'Lezione con Wind · pp. 3–4' in v3:
        pg.get_by_role('menuitem', name='Lezione con Wind · pp. 3–4', exact=True).click()
        ok(attesa(lambda: pg.wait_for_function(LZ_APERTA, timeout=8000)), 'A la voce apre la lezione di Claude')
    else: pg.keyboard.press('Escape')
    pg.evaluate(CHIUDI)

    # ---- B. Wind nel lettore ----
    pg.evaluate(LETTORE); pg.wait_for_function(NUM, arg=1, timeout=15000); pg.wait_for_selector('dialog.visore[open] .masc-tasto', timeout=5000)
    w1 = lungo_wind(pg)
    ok('Lezione con Wind da qui' not in w1 and len(w1) <= 6, 'B p. 1, Wind tenuto premuto: niente «Lezione con Wind da qui» (%s)' % w1)
    vai_pagina(pg, 3)
    w3 = lungo_wind(pg)
    ok('Lezione con Wind da qui' in w3 and len(w3) <= 6, 'B p. 3: «Lezione con Wind da qui» c\'è (%s)' % w3)
    if 'Lezione con Wind da qui' in w3:
        pg.wait_for_function(PRONTO); pg.locator('dialog.visore[open] .masc-tasto').dispatch_event('contextmenu'); pg.wait_for_selector('.lungo-menu .lungo-voce')
        pg.wait_for_function("() => performance.now() - lungoAppena >= 500"); pg.locator('.lungo-menu .lungo-voce', has_text='Lezione con Wind da qui').click()
        ok(attesa(lambda: pg.wait_for_function(LZ_APERTA, timeout=8000)), 'B la lezione di Claude si apre subito (0 token, niente scheda da confermare)')
        ok(pg.locator('.masc-azione .masc-num').count() == 0, 'B nessuna scheda «Da p./A p.»')
    pg.evaluate(CHIUDI)
    # azione AI «lezione» su pagine senza lezione (chiave e AI finte): avviso, niente scheda
    pg.evaluate("() => { localStorage.setItem('imc-groq-chiave', 'gsk_finta'); window.__iaFinta = m => ({ j: { risposta: 'Ecco.', azioni: [{ tipo: 'lezione', da: 1, a: 2 }] }, modello: 'finto' }); }")
    pg.evaluate(LETTORE); pg.wait_for_function(NUM, arg=1, timeout=15000); pg.wait_for_selector('dialog.visore[open] .masc-tasto', timeout=5000)
    pg.locator('dialog.visore[open] .masc-tasto').click(); pg.get_by_label('Messaggio per la mascotte').fill('spiegami le pagine 1 e 2'); pg.keyboard.press('Enter')
    ok(attesa(lambda: pg.wait_for_function("() => /Da completare in Claude/.test(document.querySelector('.masc-chat')?.innerText || '')", timeout=8000)),
       'B azione AI «lezione» senza lezione → «Da completare in Claude…» (%r)' % pg.evaluate("() => (document.querySelector('.masc-chat')?.innerText || '').slice(-200)"))
    ok(pg.locator('.masc-azione .masc-num').count() == 0, 'B nessuna scheda «Da p./A p.» che non potrebbe partire')
    sis = next((x for x in pg.evaluate("() => __ia") if 'Sei Wind, mascotte' in x), '')
    ok('già creata in Claude' in sis, 'B nel prompt di Wind l\'azione «lezione» riprende una lezione già creata in Claude')
    pg.evaluate("() => { localStorage.removeItem('imc-groq-chiave'); window.__iaFinta = null; }"); pg.evaluate(CHIUDI)

    # ---- C. padronanza e piano ----
    pg.evaluate("() => { __av.length = 0; window.__ia.length = 0; }")
    pg.evaluate("() => Lezione.perConcetto({ id: 'sk-nessuna', titolo: 'Scheda senza lezione' }, 'qualcosa', '')")
    ok(attesa(lambda: pg.wait_for_function("() => __av.some(a => a.startsWith('Da completare in Claude'))", timeout=4000)), 'C «A lezione» senza lezione → «Da completare in Claude…» (%s)' % pg.evaluate("() => __av"))
    pg.evaluate("() => Lezione.perConcetto({ id: 'sk-al', titolo: 'Scheda della pompa' }, 'Market equilibrium', '')")
    ok(attesa(lambda: pg.wait_for_function("() => /Concetto 2 di 2/.test(document.querySelector('.lz-pos')?.textContent || '')", timeout=8000)),
       'C «A lezione» con la lezione della scheda → la apre sul concetto debole')
    pg.evaluate(CHIUDI); pg.evaluate("() => { __av.length = 0; }")
    pg.wait_for_function("() => typeof Pianificatore !== 'undefined' || caricaChunk('piano-crea.js', () => typeof Pianificatore !== 'undefined')", timeout=8000)
    m = pg.evaluate(CREA_PIANO) or []
    ok('Lezione con Wind' in m, 'C voce L1 del piano: «Lezione con Wind» visibile anche senza chiave (%s)' % m)
    pg.evaluate("() => Lezione.dalPiano(Studio.pkPiani().find(q => q.id === 'ai-al'), { k: 'voce-senza-lezione', t: 'X', sorgenteRef: null })")
    ok(attesa(lambda: pg.wait_for_function("() => __av.some(a => a.startsWith('Da completare in Claude'))", timeout=4000)), 'C voce L1 senza lezione → «Da completare in Claude…» (%s)' % pg.evaluate("() => __av"))
    ok(pg.evaluate("() => __ia.length") == 0, 'C nessuna chiamata AI')

    # ---- D. «Perché…?» senza chiave: autovalutazione ----
    pg.evaluate("id => { Stato.rec.get(id).pos = 0; }", LZ['id'])   # C l'ha lasciata sul concetto 2
    pg.evaluate("([l, p]) => { Lezione.apri(l, p); }", ['lal', [3, 4]]); pg.wait_for_function(LZ_APERTA, timeout=8000)
    box = pg.locator('.lz-dom .lz-q.qz-elabora')
    box.locator('textarea').fill('Perché spinge gli ioni dove sono già tanti.')
    ok(box.get_by_role('button', name='Confronta', exact=True).count() == 1, 'D senza chiave il tasto dice «Confronta» (non «Controlla»: nessuno legge la risposta)')
    box.get_by_role('button', name='Confronta', exact=True).click()
    ok(attesa(lambda: pg.wait_for_function("() => /contro il loro gradiente/.test(document.querySelector('.lz-dom .qz-elabora')?.innerText || '')", timeout=4000)), 'D compare la risposta attesa dal libro')
    ok(box.get_by_role('button', name='Ci sono', exact=True).count() == 1 and box.get_by_role('button', name='Mi manca qualcosa', exact=True).count() == 1, 'D «Ci sono» e «Mi manca qualcosa»')
    bb = pg.evaluate(RIGA, '.lz-dom .qz-elabora .bottoni button')
    ok(len(bb) == 2 and all(x['x'] >= 0 and x['x'] + x['w'] <= 360 for x in bb), 'D i due tasti stanno nei 360 px (%s)' % bb)
    box.get_by_role('button', name='Mi manca qualcosa', exact=True).click()
    pg.wait_for_selector('.lz-dom .qz-elabora .qz-verdetto')
    r = pg.evaluate("id => JSON.parse(JSON.stringify(Stato.rec.get(id)))", LZ['id']); d = r['schermate'][0]['domande'][1]
    ok(d.get('esiti') == [0] and d.get('risposta') == 'Perché spinge gli ioni dove sono già tanti.' and d.get('giudizio'), 'D esito, risposta e autovalutazione salvati come stato della risposta (%s)' % {k: d.get(k) for k in ('esiti', 'giudizio')})
    ok('Valutata da te' in pg.locator('.lz-dom .qz-elabora').inner_text(), 'D a schermo si legge che l\'ha valutata lo studente')
    ok(pg.evaluate(IMPRONTA, LZ['id']) == H, 'D impronta della lezione invariata')
    ok(pg.evaluate("() => __ia.length") == 0, 'D 0 chiamate AI (%d)' % pg.evaluate("() => __ia.length"))
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'D 360 px: niente scorrimento orizzontale')
    if os.environ.get('FOTO'): pg.screenshot(path=os.environ['FOTO'])
    pg.evaluate(CHIUDI)
    ok(not perr, 'PWA: nessun errore di pagina (%s)' % perr[:3])
    ctx.close()

    # ======================= Claude: nulla cambia =======================
    ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script("window.claude = { use: async c => c === 'sample' ? async () => ({ text: '{}' }) : null }; try { localStorage.setItem('imc-mascotte', '0'); } catch (e) {}")
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(BASE_A + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => IN_ARTEFATTO")
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate(FINTI, PAGINE)
    pg.evaluate(LETTORE); pg.wait_for_function(NUM, arg=1, timeout=15000)
    v = menu_lettore(pg)
    ok('Lezione con Wind · pp. 1–5' in v, 'E Claude, menu ⋯: «Lezione con Wind · pp. 1–5» anche senza lezioni (crea) (%s)' % v)
    pg.keyboard.press('Escape'); pg.evaluate(CHIUDI)
    pg.evaluate("s => { TestoPdf.tutte = async () => s; const l = Stato.prendi('lal'); l.pdf[0].id = 'locale-al'; Stato.salva(l, true); }", PAGINE)   # libro letto in Claude
    pg.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')")
    LZ['id'] = pg.evaluate("([f, p]) => Lezione.idDi(f, p)", [LZ['fileId'], LZ['pagine']]); pg.evaluate(METTI, [LZ, int(time.time() * 1000) - 3_600_000])
    pg.evaluate("([l, p]) => { Lezione.apri(l, p); }", ['lal', [3, 4]])
    ok(attesa(lambda: pg.wait_for_function(LZ_APERTA, timeout=8000)), 'E Claude: la lezione si apre (%r)' % pg.evaluate("() => (document.querySelector('dialog.visore[open]')?.innerText || '').slice(0, 200)"))
    ok(pg.locator('.lz-dom .qz-elabora').get_by_role('button', name='Controlla', exact=True).count() == 1, 'E Claude: «Perché…?» con «Controlla» (lo giudica Claude)')
    ok(not perr, 'Claude: nessun errore di pagina (%s)' % perr[:3])
    br.close()
srv.shutdown(); srvA.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
