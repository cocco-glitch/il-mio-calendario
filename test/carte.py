# Test v0.18: flashcard — formati, import da Drive (file e cartella), ripasso FSRS, modalità, integrazioni.
import os, re, http.server, threading, functools, json
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, FERMO
RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TSV = "#separator:tab\n#html:false\nmitocondrio\tcentrale energetica della cellula\nribosoma\tsintesi proteica\nlisosoma\tdigestione intracellulare\n{{c1::ATP}} è la moneta energetica\t\n"
CSV = 'fronte;retro\n"pH; acido";"< 7"\nbase;"> 7"\n'
MD = "Che cos'è l'entalpia?\n---\nIl contenuto termico a pressione costante\n===\nCalore latente di fusione del ghiaccio\n---\n![grafico](curva.png) 334 J/g\n"
RN = "legge di Hess :: l'entalpia è funzione di stato\nprimo principio :: ΔU = Q − L\n"
JS = json.dumps({'tipo': 'carte', 'mazzo': 'Termodinamica', 'carte': [{'f': 'Q', 'r': 'calore'}, {'f': 'L', 'r': 'lavoro'}]})
FS = {  # finto Drive
    'cart': [{'id': 'f1', 'name': 'Cellula.tsv', 'mimeType': 'text/plain'}, {'id': 'sub', 'name': 'Chimica 2.2.4 Calore', 'mimeType': 'application/vnd.google-apps.folder'}],
    'sub': [{'id': 'f2', 'name': 'calore.md', 'mimeType': 'text/markdown'}, {'id': 'img', 'name': 'curva.png', 'mimeType': 'image/png'}, {'id': 'f3', 'name': 'leggi.md', 'mimeType': 'text/markdown'}],
}
TESTI = {'f1': TSV, 'f2': MD, 'f3': RN}

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => (!!Studio.pkPiano() && Studio.pkStep().length >= 3)")
    pg.evaluate("((fs, t) => { window.serveGoogle = () => false; Drive.elencaCompleti = async id => fs[id] || []; Drive.scaricaTesto = async id => t[id]; Drive.scaricaBlob = async () => new Blob(['x'], {type: 'image/png'}); })(%s, %s)" % (json.dumps(FS), json.dumps(TESTI)))

    # --- formati ---
    pg.evaluate("() => caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined')")   # 24/12: l'import sta nel chunk, non più in app.js
    t = pg.evaluate("ImportaCarte.daTesto(%s)" % json.dumps(TSV))
    ok(len(t) == 4 and t[0]['f'] == 'mitocondrio' and t[3]['f'] == '{{ATP}} è la moneta energetica', 'TSV Anki: 4 carte, cloze {{c1::}} normalizzato')
    c = pg.evaluate("ImportaCarte.daTesto(%s)" % json.dumps(CSV))
    ok(len(c) == 3 and c[1]['f'] == 'pH; acido' and c[1]['r'] == '< 7', 'CSV con ";" e virgolette')
    m = pg.evaluate("ImportaCarte.daMarkdown(%s)" % json.dumps(MD))
    ok(len(m) == 2 and m[1]['r'].startswith('![grafico](curva.png)'), 'Markdown: "===" tra carte, "---" tra lati')
    r = pg.evaluate("ImportaCarte.daMarkdown(%s)" % json.dumps(RN))
    ok(len(r) == 2 and r[1]['r'] == 'ΔU = Q − L', 'righe "domanda :: risposta"')
    j = pg.evaluate("ImportaCarte.leggi('t.json', %s)" % json.dumps(JS))
    for rotto in ('[null, {"f": "Capitale?", "r": "Roma"}, 7, "x", [null]]', '{"cards": [{"f": "Heart?", "r": "Pump"}, null]}', '{"mazzo": null, "carte": {"f": "no"}}', 'null'):   # 24/12 (D): una voce rotta non ferma tutto il file
        n = pg.evaluate("t => { try { return ImportaCarte.leggi('t.json', t).carte.length; } catch (e) { return e.message; } }", rotto); ok(n == (1 if '"r"' in rotto else 0), 'JSON con voci rotte: si leggono le altre %s → %s' % (rotto[:40], n))
    ok(j['nome'] == 'Termodinamica' and len(j['carte']) == 2, 'JSON a pacchetto')

    # --- import cartella Drive ---
    res = pg.evaluate("ImportaCarte.importaCartellaDrive('cart', 'Flashcard')")
    ok(res['carte'] == 8 and res['mazzi'] == 5, 'cartella Drive: %s' % res)
    sub = pg.evaluate("Carte.mazzi().find(m => m.nome.startsWith('Chimica')).sub")
    ok(sub == 'C2.2', 'sottocartella "Chimica 2.2.4" collegata a ' + str(sub))
    img = pg.evaluate("Carte.carte().find(c => c.r.includes('drive:img')) ? 1 : 0")
    ok(img == 1, 'immagine della cartella → drive:ID')
    # reimport: niente duplicati, i ripassi restano
    pg.evaluate("Carte.valuta(Carte.voci()[0], 3)")
    res2 = pg.evaluate("ImportaCarte.importaCartellaDrive('cart', 'Flashcard')")
    ok(res2['carte'] == 0 and pg.evaluate("Carte.carte().length") == 8 and pg.evaluate("Carte.mazzi().length") == 5, 'reimport: nessun duplicato')
    ok(pg.evaluate("Stato.tutti('memoria').filter(m => m.er.startsWith('carta:')).length") == 1, 'il ripasso fatto resta')

    # --- coda e FSRS ---
    n = pg.evaluate("Carte.conta()")
    ok(n['nuove'] == 7 and n['ripasso'] == 0, 'conta: 7 nuove, 0 da ripassare oggi (%s)' % n)
    iv = pg.evaluate("Carte.anteprima(Carte.voci()[1])")
    ok(iv[0] == 0 and iv[1] <= iv[2] <= iv[3] and iv[3] >= 3, 'intervalli sui tasti crescenti: %s' % iv)
    q = pg.evaluate("Carte.coda().map(v => v.c.mazzo)")
    # R15 U-122: prima «… or True» (sempre vero). Coppie adiacenti dello stesso mazzo = minimo inevitabile max(0, 2·mazzo più grande − n − 1)
    doppie, minimo = sum(q[k] == q[k-1] for k in range(1, len(q))), max(0, 2 * max(q.count(x) for x in q) - len(q) - 1)
    ok(len(q) == 7 and len(set(q)) >= 2 and doppie == minimo, 'coda mescolata tra mazzi: %d carte di %d mazzi, %d coppie dello stesso mazzo di fila (minimo %d)' % (len(q), len(set(q)), doppie, minimo))

    # --- sessione: modalità Gira con voti ---
    pg.evaluate("UI.studioVista = 'carte'; vai('studio')"); pg.wait_for_timeout(200)
    ok(pg.locator('text=Ripassa 7 carte').count() >= 1, 'vista Carte: pulsante Ripassa 7')
    pg.screenshot(path='test/carte-mazzi.png', full_page=True)
    pg.locator('button', has_text='Ripassa 7 carte').first.click(); pg.wait_for_selector('.carta')
    pg.click('.carte-mostra'); pg.wait_for_selector('.carte-voti')
    # T-3 (23/12): con il testo al massimo la carta segue il dito, pixel per pixel
    pg.wait_for_function(FERMO); pg.evaluate("() => document.documentElement.style.setProperty('--scala', '1.25')"); X = "() => { const m = new DOMMatrix(getComputedStyle(document.querySelector('.carta')).transform); return m.e * __z; }"
    pg.evaluate("() => { const c = document.querySelector('.carta'); window.__z = c.getBoundingClientRect().width / c.offsetWidth; }"); q = pg.locator('.carta').bounding_box()
    pg.mouse.move(q['x'] + 100, q['y'] + 40); pg.mouse.down(); pg.mouse.move(q['x'] + 150, q['y'] + 40, steps=3); pg.wait_for_function(FERMO); d = pg.evaluate(X); pg.mouse.move(q['x'] + 100, q['y'] + 40); pg.mouse.up()
    ok(abs(d - 50) <= 2, 'T-3 a 1,25 la carta segue il dito: +50 px → %+.0f' % d); pg.evaluate("() => document.documentElement.style.setProperty('--scala', '1')")
    ok(pg.locator('.carta.girata').count() == 1, 'la carta si gira')
    pg.screenshot(path='test/carte-girata.png')
    pg.click('.voto-1'); pg.wait_for_timeout(100)
    # R15 U-122: prima «Carte.coda().length >= 0» (sempre vero). Contatore esatto e voto «Di nuovo» salvato nella memoria della carta
    cc, mc = pg.inner_text('.carte-contatore').strip(), pg.evaluate("Stato.tutti('memoria').filter(m => m.er.startsWith('carta:')).map(m => m.log[m.log.length - 1][1])")
    ok(cc == '2/8' and len(mc) == 2 and sorted(mc)[0] == 1, '"Di nuovo": avanti e la carta torna in coda (contatore %s, ultimi voti %s)' % (cc, mc))
    tot0 = int(pg.inner_text('.carte-contatore').split('/')[1])
    ok(tot0 == 8, 'coda allungata a 8 dopo "Di nuovo"')
    # modalità Scrivi
    pg.click('.carte-modi button:has-text("Scrivi")'); pg.wait_for_selector('.carte-campo')
    fronte = pg.evaluate("document.querySelector('.carta-faccia.fronte').textContent")
    pg.fill('.carte-campo', 'risposta sbagliata'); pg.click('.carte-scrivi button')
    ok(pg.locator('.carte-campo.sbagliata').count() == 1 and pg.locator('text=Era giusta').count() == 1, 'Scrivi: errore riconosciuto + «Era giusta»')
    pg.click('text=Era giusta')
    # modalità Scelta
    pg.click('.carte-modi button:has-text("Scelta")'); pg.wait_for_timeout(150)
    if pg.locator('.opzione').count():
        ok(pg.locator('.opzione').count() == 4 and pg.locator('.opzione .forma').count() == 4, 'Scelta: 4 opzioni con forma')
        pg.screenshot(path='test/carte-scelta.png')
        pg.locator('.opzione').first.click()
        ok(pg.locator('.opzione.giusta').count() == 1, 'Scelta: la giusta viene evidenziata')
    else: ok(False, 'scelta multipla non mostrata')
    pg.click('.visore-testa button:has-text("Chiudi")'); pg.wait_for_timeout(200)

    # --- editor: crea carta con inversa ---
    mid = pg.evaluate("Carte.nuovoMazzo('Prova').id")
    pg.evaluate("editorCarta('%s')" % mid); pg.wait_for_selector('.foglio textarea')
    pg.locator('.foglio textarea').nth(0).fill('osmosi'); pg.locator('.foglio textarea').nth(1).fill('passaggio di solvente')
    pg.locator('.foglio .interruttore').click(); pg.locator('.foglio button:has-text("Salva")').click(); pg.wait_for_timeout(200)
    ok(pg.evaluate("Carte.carteDi('%s').length" % mid) == 1 and pg.evaluate("Carte.voci(['%s']).length" % mid) == 2, 'creata carta + inversa')
    ok(pg.locator('.foglio textarea').count() == 2, 'dopo il salvataggio si apre subito la prossima')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150)

    # --- integrazioni ---
    pg.evaluate("vai('oggi')"); pg.wait_for_timeout(200)   # 19/12: in Oggi la tessera conta i ripassi; il riquadro sta in Studio › Ripassa
    n = pg.evaluate("CodaRipasso.conta()")
    ok(n > 0 and pg.locator('.og-tessera', has_text='ripass').locator('b').inner_text().strip() == str(n), 'Oggi: la tessera dei ripassi conta anche carte (%d)' % n)
    pg.locator('.og-tessera', has_text='ripass').click(); pg.wait_for_timeout(300)
    ok(pg.locator('.card.ripassa', has_text='carte').count() == 1, 'carte nel riquadro «Ripassa» di Studio, aperto dalla tessera (v0.59)')
    pg.evaluate('caricaStrumentiQuiz()')   # blocco 4: Studia ora sta nel chunk su richiesta
    ok(any(v['tipo'] == 'carte' for v in pg.evaluate("StudiaOra.componi(60)")), 'voce in «Studia ora»')
    pg.evaluate("UI.studioStep = Studio.pkStep()[1].id; UI.studioSub = 'C2.2'; UI.studioVista = 'schede'; vai('studio')"); pg.wait_for_timeout(200)
    ok(pg.locator('button', has_text='Flashcard di Chi 2.2').count() == 1, 'sotto-step Chi 2.2: pulsante flashcard')
    pg.evaluate("UI.studioVista = 'piano'; UI.studioPiano = 'piano'; UI.studioSub = null; vai('studio')"); pg.wait_for_timeout(200)
    # R15 U-122: prima «count() >= 0 and '' in …» (sempre vero). Il sottotitolo della voce Chi 2.2 porta le sue carte
    nc = pg.evaluate("(() => { const n = Carte.conta(Carte.mazzi().filter(m => m.sub === 'C2.2').map(m => m.id)); return [n.nuove + n.ripasso, n.totale]; })()")
    attesa = ('%d carte oggi' % nc[0]) if nc[0] else ('%d carte' % nc[1])   # 🃏 diventa un'icona: nel testo resta il numero
    # U-056: il sottotitolo si legge dalla riga di Chi 2.2 (prima dal testo della pagina fino al pulsante «Studia», che ora è nel ⋯)
    sotto = pg.evaluate("(() => { const r = [...document.querySelectorAll('main .voce-lista.task')].find(x => /^Chi 2\\.2 · /.test(x.querySelector('.voce-titolo')?.textContent || '')); return r ? r.querySelector('.voce-sotto').textContent : null; })()")
    ok(nc[1] > 0 and sotto is not None and attesa in sotto, 'vista Piano: flashcard collegate nel sottotitolo di Chi 2.2 («%s» in %r)' % (attesa, sotto))
    pg.evaluate("UI.studioSub = 'B2.2'; UI.studioVista = 'schede'; disegna()"); pg.wait_for_timeout(150)
    pg.click('text=Crea flashcard per Bio 2.2'); pg.wait_for_selector('.foglio textarea')
    ok(pg.evaluate("Carte.mazzi().some(m => m.sub === 'B2.2')"), 'sotto-step senza carte: crea un mazzo già collegato')
    pg.keyboard.press('Escape')
    # export
    tsv = pg.evaluate("Carte.carteDi('%s').map(c => c.f + '\\t' + c.r).join('\\n')" % mid)
    ok(tsv == 'osmosi\tpassaggio di solvente', 'export TSV')

    # U-012 (R17): correggere un refuso nella domanda dell'appunto non perde la storia FSRS (dritta e inversa); domanda diversa = carta nuova
    u = pg.evaluate('''() => { const a = Appunti.nuovo({ titolo: 'U-012', testo: 'mitocondrio centrale :: produce ATP\\nosmosi :: passaggio di solvente' }); Appunti.salva(a);
      const idM = 'mz-ap-' + a.id.replace(/^ap-/, ''), c0 = Carte.carte().find(c => c.mazzo === idM && c.f.startsWith('mitocondrio'));
      c0.inversa = true; Stato.salva(c0); for (const v of Carte.voci([idM]).filter(v => v.c.id === c0.id)) Carte.valuta(v, 3);
      const mem0 = Stato.prendi('mem-cr-' + c0.id);
      a.testo = 'mitocondrio centrali :: produce ATP\\nosmosi :: passaggio di solvente'; const [nuove, tolte] = Appunti.salva(a);
      const c1 = Carte.carte().find(c => c.mazzo === idM && c.f.startsWith('mitocondrio')), m1 = Stato.prendi('mem-cr-' + c1.id), r1 = Stato.prendi('mem-cr-' + c1.id + '-r');
      a.testo = 'ribosoma :: sintesi proteica\\nosmosi :: passaggio di solvente'; Appunti.salva(a);
      const c2 = Carte.carte().find(c => c.mazzo === idM && c.f.startsWith('ribosoma'));
      return { cambiaId: c1.id !== c0.id, vecchiaVia: !Stato.prendi(c0.id), s: [mem0.s, m1 && m1.s, m1 && m1.er === 'carta:' + c1.id], inversa: !!c1.inversa && !!r1, orfane: !Stato.prendi('mem-cr-' + c0.id), tolte,
        nuovaSenzaStoria: !!c2 && !Stato.prendi('mem-cr-' + c2.id), carte: Carte.carte().filter(c => c.mazzo === idM).length }; }''')
    ok(u['cambiaId'] and u['vecchiaVia'] and u['s'][0] == u['s'][1] and u['s'][2] and u['orfane'], 'U-012: refuso corretto → la carta nuova eredita la storia FSRS, niente memoria orfana (%s)' % u)
    ok(u['inversa'] and u['tolte'] == 0, 'U-012: anche l\'inversa e il suo ripasso passano; la riscritta non conta come tolta (%s)' % u)
    ok(u['nuovaSenzaStoria'] and u['carte'] == 2, 'U-012: domanda davvero diversa → carta nuova senza storia (%s)' % u)

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
