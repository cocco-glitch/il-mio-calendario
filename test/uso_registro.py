"""R6a (16/12/2026): registro d'uso degli strumenti (chunk uso.js). Scheda docs/scouting/2026-12-16-registro-uso.md,
decisioni dell'utente: ibrido (registro solo per lezione, lettore, mappe, penna, ascolto + lettore unico dei record esistenti),
inattività 3 min, 12 mesi poi riassunto per settimana, solo trasparenza (riga in «Problemi tecnici»). Chromium 360 px,
orologio finto di Playwright, nessuna AI, nessuna spesa. Materiali di più materie e due lingue (anatomia IT, statistica EN)."""
import json, os, re
from playwright.sync_api import sync_playwright
from comune import servi, MASCOTTE_SPENTA, attesa

RAD = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
srv, base = servi(os.path.join(RAD, 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def pdf(pagine):
    n = len(pagine); kids = ' '.join('%d 0 R' % (3 + 2 * i) for i in range(n))
    ogg = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [%s] /Count %d >>' % (kids, n)]
    for i, righe in enumerate(pagine):
        flusso = ' '.join('BT /F1 14 Tf 72 %d Td (%s) Tj ET' % (720 - 20 * k, r) for k, r in enumerate(righe))
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)

ANAT = [['Il cuore e un organo muscolare cavo.', 'Il miocardio si contrae in modo ritmico.'], ['Le valvole impediscono il reflusso del sangue.']]
TESTO_UTENTE = 'Appunto segreto sul miocardio'   # testo scritto dallo studente: non deve mai finire nel registro

# il chunk esiste e app.js non contiene il modulo
p = os.path.join(RAD, 'dist', 'uso.js')
ok(os.path.exists(p), 'dist/uso.js esiste (chunk registrato in chunks.json)')
ok('function riassumi' not in open(os.path.join(RAD, 'dist', 'app.js'), encoding='utf-8').read(), 'il registro d\'uso non è in app.js')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.add_init_script(MASCOTTE_SPENTA)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); perr = []; pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.clock.install(time='2026-12-16T09:00:00+01:00')
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())")
    pg.evaluate("() => caricaChunk('uso.js', () => typeof Uso !== 'undefined')")
    dev = pg.evaluate("Privacy.idDispositivo()")
    REC = "() => Stato.tutti('uso').filter(r => !r.deleted)"
    riga = lambda s, k=None: [x for r in pg.evaluate(REC) for x in r['l'] if x[0] == s and (k is None or x[1] == k)]
    def avanti(sec, tocchi=True):   # avanza l'orologio; con tocchi = un tocco ogni 30 s
        for _ in range(int(sec // 30)):
            if tocchi: pg.evaluate("document.dispatchEvent(new PointerEvent('pointerdown'))")
            pg.clock.run_for(30000)

    # 1. tempo attivo: 4 min con tocchi, poi 10 min senza → contano 4 min + al massimo 3 min di soglia
    pg.evaluate("() => { const d = document.createElement('div'); d.id = 'finto'; document.body.append(d); Uso.a('let', 'locale-anat', d); }")
    avanti(240); avanti(600, tocchi=False)
    pg.evaluate("() => { document.getElementById('finto').remove(); }"); pg.clock.run_for(6000)
    r = riga('let', 'locale-anat')
    sec = r[0][3] if r else -1
    ok(r and 380 <= sec <= 400, 'lettura: ultimo tocco a 3:30 + 3 min di soglia, poi si ferma (%s s; atteso 390)' % sec)
    ok(r and r[0][4] == 1 and r[0][2] == 9 * 60, 'una apertura, primo minuto del giorno 09:00 (%s)' % (r[0] if r else '-'))
    ok(pg.evaluate("Uso.attivi().length") == 0, 'finestra chiusa → lo strumento esce dal cronometro')

    # 2. pagina nascosta: non conta
    pg.evaluate("() => { const d = document.createElement('div'); d.id = 'finto2'; document.body.append(d); Uso.a('map', 'mappa-stat', d); Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange')); }")
    avanti(120)
    pg.evaluate("() => { delete document.visibilityState; document.dispatchEvent(new Event('visibilitychange')); document.getElementById('finto2').remove(); }"); pg.clock.run_for(6000)
    m = riga('map', 'mappa-stat')
    ok(m and m[0][3] <= 10, 'app in secondo piano: il tempo non conta (%s s)' % (m[0][3] if m else '-'))

    # 3. ascolto: conta mentre la voce parla, anche senza tocchi
    pg.evaluate("() => { window.__parla = true; Uso.a('voc', '', undefined, () => window.__parla); }")
    avanti(300, tocchi=False); pg.evaluate("window.__parla = false"); avanti(300, tocchi=False); pg.clock.run_for(200000)
    v = riga('voc')
    ok(v and 270 <= v[0][3] <= 320, 'ascolto: 5 min di voce contati senza tocchi, poi fermo (%s s)' % (v[0][3] if v else '-'))

    # 3b. registrazione in pausa (intervento B): resta aperta anche oltre 3 min, conta solo mentre registra, finisce con null
    pg.evaluate("() => { window.__reg = 'pausa'; Uso.a('aul', 'reg-1', undefined, () => window.__reg); }")
    avanti(300, tocchi=False); pg.evaluate("window.__reg = true"); avanti(120, tocchi=False)
    ok('aul:reg-1' in pg.evaluate('Uso.attivi()'), 'registrazione: 5 min di pausa non la chiudono')
    pg.evaluate("window.__reg = null"); pg.clock.run_for(6000)
    au = riga('aul', 'reg-1')
    ok(au and 110 <= au[0][3] <= 130 and 'aul:reg-1' not in pg.evaluate('Uso.attivi()'), 'registrazione: contati solo i 2 min registrati, poi chiusa (%s s)' % (au[0][3] if au else '-'))

    # 4. ganci veri: lettore, mappe, penna, voce
    pg.evaluate("""async (pa) => { await caricaFontiStudio(); await PdfCache.conserva('locale-uso1', new Uint8Array(pa), 'v1');
      await Stato.salva({ id: 'uso-anat', type: 'libro', updatedAt: 0, nome: 'Anatomia', materia: 'Anatomia', fonte: 'auto', mappa: null,
        pdf: [{ nome: 'anat.pdf', id: 'locale-uso1', versione: 'v1', pagine: 2 }] });
      await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined');
      void Lettore.apri(Stato.prendi('uso-anat'), { nome: 'anat.pdf', id: 'locale-uso1', versione: 'v1', pagine: 2 }, 1); }""", pdf(ANAT))
    ok(attesa(lambda: pg.wait_for_function("() => Uso.attivi().includes('let:locale-uso1')", timeout=8000)), 'lettore aperto → registrato con l\'id del PDF')
    ok(pg.evaluate("[...document.querySelectorAll('.visore-corpo')].every(x => x.scrollWidth <= x.clientWidth + 1)"), 'niente scorrimento orizzontale a 360 px')
    pg.evaluate("() => document.querySelector('dialog.visore').chiudi()")
    # L-B (21/12): la PWA apre solo le lezioni create in Claude
    pg.evaluate("""async () => { await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
      Stato.salva({ id: Lezione.idDi('uso-anat', [1, 2]), type: 'lezione', updatedAt: 0, v: 1, fileId: 'uso-anat', pagine: [1, 2], titolo: 'Anatomia', livello: 'media', pos: 0,
        schermate: [{ concetto: 'Cuore', pagine: [1], testo: 'Il cuore [p. 1].', livello: 'media', domande: [] }, { concetto: 'Valvole', pagine: [2], testo: 'Le valvole [p. 2].', livello: 'media', domande: [] }] }, true);
      void Lezione.apri('uso-anat', [1, 2]); }""")
    ok(attesa(lambda: pg.wait_for_function("() => Uso.attivi().includes('lz:uso-anat:1-2')", timeout=8000)), 'lezione aperta → registrata con libro e pagine (uso-anat:1-2)')
    pg.evaluate("() => document.querySelectorAll('dialog.visore').forEach(d => d.chiudi())")
    pg.evaluate("""async () => { await caricaChunk('mappe.js', () => typeof MappaModello !== 'undefined'); await caricaChunk('mappe-editor.js', () => typeof MappeEditor !== 'undefined');
      MappeEditor.apri(undefined, { titolo: 'Inference' }); }""")
    ok(attesa(lambda: pg.wait_for_function("() => Uso.attivi().some(x => x.startsWith('map:'))", timeout=8000)), 'mappa aperta → registrata con l\'id della mappa')
    pg.evaluate("() => document.querySelectorAll('dialog').forEach(d => d.remove())"); pg.clock.run_for(6000)
    ok(not any(x.startswith('map:') for x in pg.evaluate('Uso.attivi()')), 'mappa chiusa → esce dal cronometro')
    pg.evaluate("""async () => { await caricaChunk('mano-editor.js', () => typeof paginaMano !== 'undefined'); const c = document.createElement('div'); c.id = 'mano'; document.body.append(c); paginaMano(c, undefined, () => {}, undefined, { mappe: { da: 'ap-anat1' } }); }""")
    ok(attesa(lambda: pg.wait_for_function("() => Uso.attivi().includes('pen:ap-anat1')", timeout=8000)), 'foglio a penna di un appunto → registrato con l\'id dell\'appunto (intervento D)')
    pg.evaluate("() => document.getElementById('mano').remove()")
    pg.evaluate("""async (t) => { await caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined'); const q = document.createElement('div'); q.className = 'qz-app'; q.id = 'qzfinto'; document.body.append(q); void VoceStudio.dici([t]); }""", TESTO_UTENTE)
    ok(attesa(lambda: pg.wait_for_function("() => Uso.attivi().includes('voc:quiz')", timeout=8000)), 'voce che legge un quiz → ascolto registrato come «quiz» (intervento D)')
    pg.evaluate("() => document.getElementById('qzfinto').remove()")
    pg.clock.run_for(200000); pg.evaluate("Uso.salva()")

    # 5. niente testo dell'utente, solo codici, id e numeri
    tutto = json.dumps(pg.evaluate(REC), ensure_ascii=False)
    ok(TESTO_UTENTE not in tutto and 'miocardio' not in tutto, 'nessun testo dell\'utente o del libro nel registro')
    forme = all(isinstance(x[0], str) and x[0] in ('lz', 'let', 'map', 'pen', 'voc', 'aul', 'ria') and isinstance(x[1], str) and len(x[1]) <= 80
                and all(isinstance(n, (int, float)) for n in x[2:]) for r in pg.evaluate(REC) for x in r['l'])
    ok(forme, 'righe = [strumento, id, minuto, secondi, aperture]')
    ids = [r['id'] for r in pg.evaluate(REC)]
    ok(ids == ['uso-2026-12-16-' + dev], 'un record per giorno e per dispositivo (%s)' % ids)

    # 6. due dispositivi nello stesso giorno: due record, il lettore unico li somma
    pg.evaluate("() => Stato.unisci([{ id: 'uso-2026-12-16-altro', type: 'uso', updatedAt: Date.now(), g: '2026-12-16', dev: 'altro', soglia: 180, l: [['let', 'locale-anat', 600, 100, 1]] }])")
    L = pg.evaluate("Uso.leggi('2026-12-16', '2026-12-16').filter(e => e.s === 'lettore' && e.k === 'locale-anat')")
    ok(len(L) == 2 and sum(e['sec'] for e in L) == sec + 100, 'due dispositivi: entrambi contati (%s)' % [e['sec'] for e in L])

    # 7. lettore unico: legge anche i record che già esistono (niente doppioni)
    pg.evaluate("""() => Stato.unisci([
      { id: 'mem-carta:x1', type: 'memoria', updatedAt: Date.now(), er: 'carta:x1', d: 5, s: 2, due: '2026-12-20', n: 2, lapsi: 0, log: [['2026-12-15', 3, 2, 12, 'gira'], ['2026-12-16', 1, 1, 20, 'scrivi']] },
      { id: 'mem-con:stat:p-value', type: 'memoria', updatedAt: Date.now(), er: 'con:stat:p-value', d: 5, s: 2, due: '2026-12-20', n: 1, lapsi: 0, ver: [['2026-12-16', 3, 4, 0]] },
      { id: 'ses-u1', type: 'sessione', updatedAt: Date.now(), data: '2026-12-16', inizio: '10:00', minuti: 25, k: 'Anatomia-1' },
      { id: 'sim-u1', type: 'simulazione', updatedAt: Date.now(), data: '2026-12-14', ora: '10:00', fileId: 'f1', nome: 'Statistics', pct: 70, giuste: 14, totale: 20, minuti: 30 },
      { id: 'pre-u1', type: 'pretest', updatedAt: Date.now(), k: 'Anatomia-1', schedaId: 's1', data: '2026-12-13', pct: 40, giuste: 2, totale: 5 }])""")
    E = pg.evaluate("Uso.leggi()")
    tipi = sorted({e['s'] for e in E})
    ok({'carte', 'verifica', 'timer', 'simulazione', 'pretest', 'lettore', 'mappe', 'penna', 'ascolto', 'lezione'} <= set(tipi), 'lettore unico: strumenti nuovi + record esistenti (%s)' % tipi)
    c = [e for e in E if e['s'] == 'carte']
    ok([(e['g'], e['sec'], e['esito']) for e in c] == [('2026-12-15', 12, 1), ('2026-12-16', 20, 0)], 'carte: secondi ed esito dal log FSRS (%s)' % c)
    vv = [e for e in E if e['s'] == 'verifica']
    ok(vv and vv[0]['esito'] == 0.75 and vv[0]['n'] == 4, 'verifica dei concetti: esito 3/4 (%s)' % vv)
    ok([e['g'] for e in E] == sorted(e['g'] for e in E), 'eventi in ordine di giorno')
    ok(len(pg.evaluate("Uso.leggi('2026-12-15', '2026-12-15')")) == 1, 'filtro per giorni (da, a)')

    # 8. dopo 12 mesi: riassunto per settimana di questo dispositivo, idempotente
    pg.evaluate("() => Stato.unisci([{ id: 'uso-2025-11-04-' + Privacy.idDispositivo(), type: 'uso', updatedAt: Date.now(), g: '2025-11-04', dev: Privacy.idDispositivo(), soglia: 180, l: [['lz', 'f1:1-5', 500, 900, 1]] },"
                "{ id: 'uso-2025-11-06-' + Privacy.idDispositivo(), type: 'uso', updatedAt: Date.now(), g: '2025-11-06', dev: Privacy.idDispositivo(), soglia: 180, l: [['lz', 'f1:1-5', 600, 300, 2]] },"
                "{ id: 'uso-2025-11-05-altro', type: 'uso', updatedAt: Date.now(), g: '2025-11-05', dev: 'altro', soglia: 180, l: [['let', 'f1', 600, 60, 1]] }])")
    n1 = pg.evaluate("Uso.riassumi('2026-12-16')"); n2 = pg.evaluate("Uso.riassumi('2026-12-16')")
    w = pg.evaluate("Stato.prendi('uso-s2025-11-03-' + Privacy.idDispositivo())")
    ok(n1 == 2 and n2 == 0, 'riassunto: 2 giorni vecchi di questo dispositivo, la seconda volta nessuno (%s, %s)' % (n1, n2))
    ok(w and w['sett'] == 1 and w['l'] == [['lz', 'f1:1-5', -1, 1200, 3]], 'settimana del 3/11/2025: secondi e aperture sommati (%s)' % (w and w['l']))
    ok(pg.evaluate("!!Stato.prendi('uso-2025-11-05-altro')"), 'i giorni di un altro dispositivo li riassume quel dispositivo')

    # 9. trasparenza: «Problemi tecnici» (ora in uso.js) con la riga del registro d'uso, Esporta e Svuota
    pg.evaluate("apriProblemi()")
    pg.wait_for_selector('.uso-riga')
    t = pg.inner_text('.uso-riga')
    ok(re.search(r'Registro d’uso: \d+ giorn', t) and 'nessun testo' in t, 'riga di trasparenza (%s)' % t)
    bot = pg.evaluate("[...document.querySelectorAll('.registro-azioni')].map(r => [r.getBoundingClientRect().right, r.scrollWidth <= r.clientWidth + 1])")
    ok(all(x[0] <= 360 and x[1] for x in bot), 'pulsanti dentro i 360 px (%s)' % bot)
    ok(pg.locator('pre.registro-anteprima').count() == 1, 'il registro dei problemi tecnici è ancora lì (anteprima)')
    pg.clock.run_for(2000)
    os.makedirs(os.path.join(RAD, 'test', 'artifacts'), exist_ok=True)
    pg.screenshot(path=os.path.join(RAD, 'test', 'artifacts', 'uso_registro.png'), scale='device')
    pg.get_by_role('button', name='Svuota l’uso').click()
    pg.get_by_role('button', name='Svuota', exact=True).last.click()
    ok(attesa(lambda: pg.wait_for_function("() => Stato.tutti('uso').every(r => r.deleted)")), 'Svuota l\'uso: tutti i record d\'uso cancellati (anche degli altri dispositivi)')
    ok(pg.evaluate("Stato.tutti('memoria').filter(r => !r.deleted).length") == 2, 'Svuota l\'uso non tocca carte e verifiche')
    ok(not perr, 'nessun errore di pagina (%s)' % perr[:2])
    b.close()

print('\nTUTTO OK' if not err else '\nUso: %d falliti' % len(err))
raise SystemExit(1 if err else 0)
