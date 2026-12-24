"""U-075 (R8, 11/12): i file JSON dei quiz che l'app scrive si rileggono da ogni ingresso; «Modifica» accetta 4 o 5 opzioni.
Prima (base 265c72c, provato in Chromium):
- I1: il .imcpack di «Esporta quiz» (domande raggruppate per scheda) dato a Crea quiz › «Leggi» dava 0 domande senza un avviso;
  la forma di Dominio.esporta (testo in `t`, tipo in `tipoDomanda`) non si leggeva.
- I2: l'editor aveva sempre 5 caselle: una domanda a 4 opzioni (Centro, quiz da Drive) non si salvava («Servono … 4 distrattori»).
- I3: sei controlli diversi della stessa forma; un distrattore doppio o vuoto faceva scartare la domanda invece di ripararla.
- I4: «Quiz già pronti» rispondeva «Formato imcpack-v1 sconosciuto» a un .imcpack; «Importa .imcpack» rifiutava {meta, quiz}.
Esempi di due materie (biologia, storia) e due lingue (it, en): le regole sono di struttura, non di una fonte.
Servizi simulati: nessuna chiave AI, rete esterna chiusa, nessun account Google, download e scelta file di Playwright. 360 px."""
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, attendi_async, attesa, disco

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

V = 'dialog.visore[open]'
D5 = {'id': 'u075-bio', 'sk': 'qc-u075', 't': 'mcq', 'lv': 'Applicativo', 'q': "Quale organello produce la maggior parte dell'ATP nella cellula eucariote?",
      'o': ['Mitocondrio', 'Ribosoma', 'Lisosoma', 'Nucleolo', 'Centriolo'], 'ew': ['a', 'b', 'c', 'd'], 'e': ['Passo 1', 'Passo 2']}
D_EN = {'id': 'u075-hist', 'sk': 'qc-u075-2', 't': 'mcq', 'lv': 'Applicativo', 'q': 'In which year did the Western Roman Empire traditionally fall?',
        'o': ['476 AD', '410 AD', '1453 AD', '800 AD'], 'e': 'Romulus Augustulus was deposed in 476.'}
D_FILL = {'id': 'u075-fill', 'sk': 'qc-u075', 't': 'fill', 'lv': 'Completamento', 'q': 'La battaglia di Waterloo fu combattuta nel ……', 'a': ['1815'], 'show': '1815', 'e': 'Nel 1815.'}
# Centro / Drive: 4 opzioni, «esatta» indica la corretta
CENTRO = {'meta': {'materia': 'Storia', 'sottoStep': '2.1'}, 'quiz': [{'id': 's-1', 'domanda': 'Chi fu il primo imperatore romano secondo la tradizione storiografica?',
          'opzioni': ['Giulio Cesare', 'Augusto', 'Nerone', 'Traiano'], 'esatta': 1, 'spiegazione': 'Augusto, dal 27 a.C.'}]}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', accept_downloads=True)
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.set_default_timeout(10000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')

    # ---------- I0 (24/12): «Esporta» sta in motore-studio.js; se il pezzo non arriva si dice, e al tocco dopo funziona ----------
    c0 = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome', accept_downloads=True); chiudi_rete(c0); c0.grant_permissions(['clipboard-read', 'clipboard-write'])
    p0 = c0.new_page(); p0.set_default_timeout(10000); p0.route('**/motore-studio.js*', lambda r: r.abort()); p0.goto(BASE + 'index.html'); p0.wait_for_selector('.tabbar')
    ESP = "ds => QuizApp.esporta(ds, 'tutti', 'Prova', 'scienze_sperimentali')"
    p0.evaluate(ESP, [D5, D_FILL]); p0.locator('.avviso', has_text='Strumenti di studio non disponibili').first.wait_for()
    ok(p0.evaluate("typeof esportaQuiz") == 'undefined', 'I0: senza il pezzo «Esporta» avvisa, nessun errore muto')
    p0.unroute('**/motore-studio.js*')
    with p0.expect_download() as d0: p0.evaluate(ESP, [D5, D_FILL])
    j0 = json.load(open(d0.value.path(), encoding='utf-8')); p0.locator('.avviso', has_text='testo compatto copiato').first.wait_for(); t0 = p0.evaluate("navigator.clipboard.readText()")
    ok(sum(len(v) for v in j0['domande'].values()) == 2 and '1. ' + D5['q'] in t0 and 'R: 1815' in t0, 'I0: al tocco dopo scarica il file e copia il testo (%s)' % t0[:80].replace('\n', ' / '))
    # l'editor di una domanda sta in studio-verifica.js: stesso patto, e due tocchi aprono una finestra sola
    ED0 = "d => { Editor.apri(d, 'qc-u075', () => {}, true); Editor.apri(d, 'qc-u075', () => {}, true); }"; FIN = p0.locator('.foglio', has_text='Modifica domanda')
    p0.route('**/studio-verifica.js*', lambda r: r.abort()); p0.evaluate(ED0, D5); p0.locator('.avviso', has_text='Editor non disponibile').first.wait_for()
    ok(FIN.count() == 0, 'I0: senza il pezzo dell\'editor un avviso, nessuna finestra a metà')
    p0.unroute('**/studio-verifica.js*'); p0.evaluate(ED0, D5); FIN.first.wait_for(); p0.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    ok(FIN.count() == 1 and FIN.locator('textarea').first.input_value() == D5['q'], 'I0: al tocco dopo l\'editor si apre, una volta sola con due tocchi (%d)' % FIN.count())
    c0.close()

    # ---------- I1: l'export dell'app rientra da Crea quiz › «Leggi» ----------
    with pg.expect_download() as dl:
        pg.evaluate("ds => QuizApp.esporta(ds, 'tutti', 'Prova U-075', 'scienze_sperimentali')", [D5, D_EN, D_FILL])
    testo_imc = open(dl.value.path(), encoding='utf-8').read()
    ok(json.loads(testo_imc).get('formato') == 'imcpack-v1', 'I1: «Esporta quiz» scarica un .imcpack (formato imcpack-v1)')
    pg.evaluate("() => CreaQuiz.leggero({})"); pg.locator(V + ' .pagina.modulo').wait_for()
    pg.locator(V + ' textarea[aria-label="Domande in JSON o testo"]').fill(testo_imc)
    pg.locator(V + ' .cql-leggi').click()
    pg.wait_for_function("s => document.querySelectorAll(s + ' .cql-domanda').length > 0 || [...document.querySelectorAll('.avviso')].length > 0", arg=V, timeout=5000)
    n = pg.locator(V + ' .cql-domanda').count()
    ok(n == 3, 'I1: il .imcpack esportato, incollato in Crea quiz e letto, dà 3 domande (base: 0 senza avviso) — %d' % n)
    univ = pg.evaluate("""ds => { const j = { formato: 'imcpack-v1', titolo: 'Corso', domande: { 'sk-a': ds.map(d => Dominio.universale(d)) } };
      const r = Neuro.importa(JSON.stringify(j), 'qc-y'); return { n: r.domande.length, tipi: r.domande.map(d => d.t + ':' + (d.o || d.a || []).length), q: r.domande.map(d => d.q) }; }""", [D5, D_EN, D_FILL])
    ok(univ['n'] == 3 and univ['tipi'] == ['mcq:5', 'mcq:4', 'fill:1'] and univ['q'][1].startswith('In which year'),
       'I1: anche la forma di Dominio.esporta (testo in «t», tipo in «tipoDomanda») si legge: 3 domande, 5/4 opzioni e un completamento (%s)' % univ)

    # ---------- I2: «Modifica» di una domanda a 4 opzioni ----------
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); }")
    pg.evaluate("() => CreaQuiz.leggero({})"); pg.locator(V + ' .pagina.modulo').wait_for()
    pg.locator(V + ' textarea[aria-label="Domande in JSON o testo"]').fill(json.dumps(CENTRO, ensure_ascii=False))
    pg.locator(V + ' .cql-leggi').click()
    pg.locator(V + ' .cql-domanda').first.wait_for()
    pg.locator(V + ' .cql-domanda button[aria-label="Modifica domanda"]').first.click()
    ED = '.foglio:has-text("Modifica domanda")'
    pg.locator(ED).last.wait_for()
    prima = pg.locator(ED + ' .ed-opz input').first.input_value()
    ok(prima == 'Augusto', 'I1: dal formato Centro/Drive la corretta è quella di «esatta» (Augusto), non la prima opzione (base: Giulio Cesare) — %r' % prima)
    caselle = pg.locator(ED + ' .ed-opz input').count()
    ok(caselle == 4, 'I2: l\'editor mostra 4 caselle per una domanda a 4 opzioni (base: 5, la quinta vuota) — %d' % caselle)
    pg.locator(ED + ' .ed-opz input').nth(3).fill('Caligola')
    pg.locator(ED + ' textarea').first.fill('Chi fu il primo imperatore romano, secondo la tradizione storiografica antica?')
    pg.locator(ED + ' button', has_text='Salva').last.click()
    pg.wait_for_function("() => ![...document.querySelectorAll('.foglio')].some(f => /Modifica domanda/.test(f.textContent))", timeout=5000)
    ok(pg.locator(V + ' .cql-domanda', has_text='storiografica antica').count() == 1, 'I2: la domanda a 4 opzioni modificata si salva (base: «Servono la risposta corretta e 4 distrattori»)')
    salvata = pg.evaluate("""() => new Promise(ok => Editor.apri({ id: 'u075-e', sk: 'x', t: 'mcq', lv: 'Applicativo', q: 'Domanda di prova con quattro opzioni distinte?', o: ['A uno', 'B due', 'C tre', 'D quattro'], e: '' }, 'x', d => ok(d && d.o), true)
      || setTimeout(() => { const f = [...document.querySelectorAll('.foglio')].pop(); [...f.querySelectorAll('button')].find(b => /Salva/.test(b.textContent)).click(); }, 50))""")
    ok(salvata == ['A uno', 'B due', 'C tre', 'D quattro'], 'I2: salvata con le sue 4 opzioni, nessuna aggiunta (%s)' % salvata)
    pg.evaluate("() => Editor.apri(null, 'x', () => {}, true)")
    pg.locator('.foglio:has-text("Nuova domanda")').last.wait_for()
    ok(pg.locator('.foglio:has-text("Nuova domanda") .ed-opz input').count() == 5, 'I2: una domanda nuova parte sempre da 5 caselle')
    pg.keyboard.press('Escape')

    # ---------- I3: un solo controllo della forma, che ripara prima di scartare ----------
    f = pg.evaluate("""() => [Neuro.formaMultipla(['Mitocondrio', 'Ribosoma', 'ribosoma ', '', 'Nucleo'], true), Neuro.formaMultipla(['476 AD', '410 AD', '476 AD']),
      Neuro.formaMultipla(['', 'a', 'b'], true), Neuro.formaMultipla(['Solo una'], true), Neuro.formaMultipla(['A', 'B', 'C', 'D'])]""")
    ok(f[0]['o'] == ['Mitocondrio', 'Ribosoma', 'Nucleo'] and f[0]['errore'] == '' and f[0]['tolti'] == [2, 3],
       'I3: con la riparazione via il distrattore doppio e quello vuoto, la domanda resta (%s)' % f[0])
    ok(f[1]['errore'] != '' and f[2]['errore'] != '' and f[3]['errore'] != '' and f[4]['errore'] == '',
       'I3: senza riparazione il doppio è un errore; corretta vuota e una sola opzione restano errori; 4 opzioni vanno bene (%s)' % [x['errore'] for x in f])
    rip = pg.evaluate("""() => { const x = { domanda: 'Which organelle is the site of protein synthesis in the cell?', opzioni: ['Ribosome', 'Golgi', 'golgi', 'Nucleus', 'Lysosome'], esatta: 0, perche: ['g', 'g2', 'n', 'l'] };
      const n = Neuro.importa(JSON.stringify([x]), 'qc-z'), d = Dominio.normalizzaDomanda({ q: x.domanda, o: x.opzioni, ew: x.perche }, 'sk-z', 'scienze_sperimentali');
      return { neuro: n.domande.map(q => [q.o, q.ew]), dominio: d && [d.o, d.ew] }; }""")
    atteso = [['Ribosome', 'Golgi', 'Nucleus', 'Lysosome'], ['g', 'n', 'l']]
    ok(rip['neuro'] == [atteso] and rip['dominio'] == atteso,
       'I3: Crea quiz e .imcpack riparano allo stesso modo (via il doppio e il suo «perché»), prima Crea quiz la scartava (%s)' % rip)
    statico = pg.evaluate("() => [EditorDomanda.apri, Dominio.normalizzaDomanda].map(f => /formaMultipla/.test(String(f)))")
    ok(statico == [True, True], 'I3: editor e import .imcpack usano lo stesso controllo (Neuro.formaMultipla) %s' % statico)

    # ---------- I4: ogni ingresso riconosce l'altro formato e lo porta al posto giusto ----------
    pg.keyboard.press('Escape'); pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); }")
    pg.evaluate("() => conImportaQuiz(() => ImportaQuiz.apri())")
    FG = '.foglio:has-text("Quiz già pronti")'
    pg.locator(FG + ' button[aria-label="Incolla testo"]').click()
    pg.locator(FG + ' textarea[aria-label="Testo da importare"]').fill(testo_imc)
    pg.locator(FG + ' button', has_text='Leggi').click()
    btn = pg.locator(FG + ' button', has_text='Importa come corso')
    try: btn.wait_for(timeout=5000); visto = True
    except Exception: visto = False
    riga = pg.locator(FG + ' .lista-drv').first.inner_text()
    ok(visto and 'sconosciuto' not in riga, 'I4: «Quiz già pronti» riconosce il .imcpack e offre «Importa come corso» (base: «Formato sconosciuto») — %r' % riga[:160])
    if visto:
        disco(pg, 'pieno'); btn.click(); no = attesa(pg.locator(FG + ' .lista-drv', has_text='Non ancora salvato').wait_for, timeout=5000); disco(pg)   # 23/12: più scritture insieme, a disco pieno
        ok(no and attesa(pg.locator(FG + ' .lista-drv', has_text='Lo trovi in Studio').wait_for, timeout=8000), 'a memoria piena non dice «Lo trovi in Studio»; appena salvato sì')
        ok(attesa(lambda: attendi_async(pg, "async () => Studio.pkStep().some(p => p.proprio && /Prova U-075/.test(p.titolo))")), 'I4: «Importa come corso» crea il corso del pacchetto (Studio, corso proprio «Prova U-075 · tutte»)')
    pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); }")
    cartella = tempfile.mkdtemp()
    percorso = os.path.join(cartella, 'centro-2.1.json'); open(percorso, 'w', encoding='utf-8').write(json.dumps(CENTRO, ensure_ascii=False))
    with pg.expect_file_chooser() as fc:
        pg.evaluate("() => { Dominio.importaDaFile(); }")
    fc.value.set_files(percorso)
    ok(attesa(lambda: pg.wait_for_function("() => [...document.querySelectorAll('.avviso')].some(a => /Quiz già pronti/.test(a.textContent))", timeout=5000)), 'I4: «Importa .imcpack» con un pacchetto {meta, quiz} indica «Quiz già pronti» (base: «Non è un pacchetto .imcpack»)')
    avv = pg.locator('.avviso', has_text='Quiz già pronti').first
    avv.locator('button').first.click()
    ok(attesa(lambda: pg.locator(FG).last.wait_for()), 'I4: il pulsante dell\'avviso apre «Quiz già pronti»')

    larg = pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    ok(larg <= 0, '360 px: nessuno scorrimento orizzontale (%d px)' % larg)
    ok(not pagina_err, 'nessun errore JS: %s' % pagina_err[:3])
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
sys.exit(1 if err else 0)
