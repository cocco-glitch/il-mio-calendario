"""P8, lapidi magre (21/12/2026, proposta 8 approvata da B): una lapide eliminata da oltre 30 giorni tiene solo
id, tipo, data (+1 ms), deleted e acc; il record intero va prima nel cestino locale (CopieLocali, tipo «cestino», tetto
4 MB di testo, escono per primi i più vecchi). Esclusi i libri (Cestino della Biblioteca) e i tipi di servizio.
Percorso provato a 360 px: lapidi vecchie → Stato.snellisci → ricarica → Altro › Dati e backup › Copie automatiche →
riga del cestino → «Solo mancanti o eliminati» → gli elementi tornano. Esempi di più tipi (evento, appunto, carta, quiz)."""
import os, subprocess, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

RAD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

G = 86400000
TESTO = 'Paragrafo di prova con abbastanza parole da pesare come un appunto vero. ' * 40
PREPARA = """([g, testo]) => { const ora = Date.now(), v = ora - 40 * g, r = ora - 10 * g;
  const l = [
    { id: 'p8-ev', type: 'evento', updatedAt: v, deleted: true, titolo: 'Lezione eliminata', inizio: '2026-10-01T09:00', fine: '2026-10-01T10:00', note: testo },
    { id: 'p8-ap', type: 'appunto', updatedAt: v, deleted: true, titolo: 'Appunto eliminato', testo, acc: 'utente@example.com' },
    { id: 'p8-ca', type: 'carta', updatedAt: v, deleted: true, f: 'Fronte', r: testo },
    { id: 'p8-qz', type: 'quiz', updatedAt: v, deleted: true, titolo: 'Quiz eliminato', domande: [{ q: testo, o: ['a', 'b'] }] },
    { id: 'p8-li', type: 'libro', updatedAt: v, deleted: true, nome: 'Libro nel Cestino', materia: 'x', pdf: [], fonte: 'auto', mappa: null },
    { id: 'p8-re', type: 'appunto', updatedAt: r, deleted: true, titolo: 'Eliminato da poco', testo },
    { id: 'p8-vi', type: 'appunto', updatedAt: v, titolo: 'Vivo e vecchio', testo } ];
  Stato.unisci(l); return l.map(x => x.updatedAt); }"""
MISURA = "() => JSON.stringify({ formato: 'il-mio-calendario', versione: 1, records: Stato.esportaTutto() }).length"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("localStorage.setItem('imc-accLocale', '\"utente@example.com\"')")   # i dati di questo dispositivo sono suoi: le sue copie si ripristinano
    date = pg.evaluate(PREPARA, [G, TESTO])
    pg.evaluate("() => new Promise(r => setTimeout(r, 300))")
    prima = pg.evaluate(MISURA)
    n = pg.evaluate("Stato.snellisci()")
    dopo = pg.evaluate(MISURA)
    ok(n == 4, 'snelliti 4 su 7: evento, appunto, carta, quiz (%d)' % n)
    print('       byte del file dati (stessa forma di dati.json): %d → %d (−%d, −%.1f %%)' % (prima, dopo, prima - dopo, 100 * (prima - dopo) / prima))
    ok(dopo < prima - 4 * 2000, 'dati.json più leggero di almeno 8 kB')
    m = pg.evaluate("() => ['p8-ev', 'p8-ap', 'p8-ca', 'p8-qz'].map(id => Stato.rec.get(id))")
    ok(all(sorted(x.keys()) == (['acc', 'deleted', 'id', 'type', 'updatedAt'] if x['id'] == 'p8-ap' else ['deleted', 'id', 'type', 'updatedAt']) for x in m),
       'le magre tengono solo id, tipo, data, deleted (e acc se c\'era): %s' % [sorted(x.keys()) for x in m])
    ok(all(x['updatedAt'] == date[0] + 1 and x['deleted'] is True for x in m), 'data + 1 ms, così la magra vince nella sincronizzazione')
    ok(m[1].get('acc') == 'utente@example.com', 'acc tenuto (filtro dell\'account)')
    ok(pg.evaluate("() => Stato.rec.get('p8-li').nome") == 'Libro nel Cestino', 'il libro eliminato resta intero (lo ripristina il Cestino della Biblioteca)')
    ok(pg.evaluate("() => Stato.rec.get('p8-re').testo.length") > 1000, 'la lapide di 10 giorni resta intera')
    ok(pg.evaluate("() => !Stato.rec.get('p8-vi').deleted && Stato.rec.get('p8-vi').testo.length > 1000"), 'il record vivo e vecchio non si tocca')
    ok(pg.evaluate("Stato.snellisci()") == 0, 'seconda passata: niente da fare (idempotente)')
    # cestino: i record interi, in una sola copia
    c = pg.evaluate("CopieLocali.elenco().then(l => l.filter(c => c.tipo === 'cestino'))")
    ok(len(c) == 1 and c[0]['n'] == 4, 'una copia «cestino» con 4 record (%s)' % c)
    ok(pg.evaluate("CopieLocali.leggi('cestino-utente@example.com').then(l => l.find(r => r.id === 'p8-ev').note.length)") > 1000, 'il cestino ha il record intero (le note dell\'evento)')
    # pareggio: la lapide intera di un dispositivo che non ha snellito non torna
    pg.evaluate("t => Stato.unisci([{ id: 'p8-ap', type: 'appunto', updatedAt: t, deleted: true, titolo: 'Appunto eliminato', testo: 'x'.repeat(500) }])", date[1])
    ok(pg.evaluate("() => !('testo' in Stato.rec.get('p8-ap'))"), 'unione con la lapide intera di un altro dispositivo: resta la magra')
    # ricarica: l'evento magro (senza date) è una lapide, non un record opaco
    pg.reload(); pg.wait_for_selector('.tabbar')
    ok(pg.evaluate("() => { const r = Stato.rec.get('p8-ev'); return !!r && r.deleted === true && !('inizio' in r); }"), 'dopo la ricarica l\'evento magro è una lapide in Stato')
    ok(pg.evaluate("() => Stato.esportaTutto().length === Stato.esporta().length"), 'nessun record opaco dopo la ricarica')
    ok(pg.evaluate("() => !Stato.tutti('evento').some(e => e.id === 'p8-ev')"), 'l\'evento magro non compare nelle viste')
    # tetto: 4 MB di testo, escono per primi i più vecchi, mai quelli appena arrivati
    t = pg.evaluate("""async g => { const big = (id, t) => ({ id, type: 'appunto', updatedAt: t, deleted: true, testo: 'y'.repeat(1500000) });
      const ora = Date.now(); await CopieLocali.cestino([big('p8-t1', ora - 90 * g), big('p8-t2', ora - 80 * g)]);
      await CopieLocali.cestino([big('p8-t3', ora - 200 * g)]);
      const l = await CopieLocali.leggi('cestino-utente@example.com'); return l.map(r => r.id); }""", G)
    ok('p8-t3' in t and 'p8-t1' not in t and 'p8-t2' in t, 'oltre 4 MB esce il più vecchio già nel cestino; l\'arrivato resta anche se più vecchio (%s)' % t)
    # ripristino dall'interfaccia: riparto dal cestino dei 4 record
    pg.evaluate("""async () => { const d = await new Promise(r => { const q = indexedDB.open('imc-copie'); q.onsuccess = () => r(q.result); });
      await new Promise(r => { const t = d.transaction('copie', 'readwrite'); t.objectStore('copie').delete('cestino-utente@example.com'); t.oncomplete = r; }); }""")
    pg.evaluate("""() => CopieLocali.cestino(['p8-ev', 'p8-ap', 'p8-ca', 'p8-qz'].map(id => ({ ...Stato.rec.get(id), testo: 'ripreso dal cestino', titolo: 'Dal cestino ' + id,
      inizio: '2026-10-01T09:00', fine: '2026-10-01T10:00', f: 'F', r: 'R', updatedAt: Stato.rec.get(id).updatedAt - 1 })))""")
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }")
    pg.get_by_role('button', name='Copie automatiche').click(position={'x': 10, 'y': 10})
    pg.wait_for_selector('.riga-copia')
    riga = pg.locator('.riga-copia').filter(has_text='eliminati, o sostituiti da un’altra versione')
    ok(riga.count() == 1, 'la riga del cestino dice «eliminati, o sostituiti da un’altra versione»')
    ok('4 elementi' in (riga.inner_text() if riga.count() else ''), 'e quanti sono (4 elementi)')
    pg.wait_for_function("() => !document.getAnimations().some(a => a.playState === 'running')")
    largo = pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    tagliati = pg.evaluate("() => [...document.querySelectorAll('.riga-copia span, .riga-copia button')].filter(x => x.scrollWidth > x.clientWidth + 1 || x.getBoundingClientRect().right > innerWidth).map(x => x.textContent)")
    ok(largo <= 1 and not tagliati, '360 px: niente scorrimento (+%d px) né testo tagliato (%s)' % (largo, tagliati))
    pg.screenshot(path='test/artifacts/p8-cestino-360.png')
    riga.get_by_role('button', name='Ripristina…').click()
    pg.get_by_role('button', name='Solo mancanti o eliminati').click()
    pg.wait_for_function("() => { const r = Stato.rec.get('p8-ap'); return r && !r.deleted; }", timeout=5000)
    tornati = pg.evaluate("() => ['p8-ev', 'p8-ap', 'p8-ca', 'p8-qz'].filter(id => { const r = Stato.rec.get(id); return r && !r.deleted; }).length")
    ok(tornati == 4, 'ripristinati dal cestino i 4 elementi (%d)' % tornati)
    ok(pg.evaluate("() => Stato.tutti('evento').some(e => e.id === 'p8-ev')"), 'l\'evento ripreso è di nuovo nel calendario')
    # ---- scout D (21/12): cestino per account, letture fallite, ripristino durante la copia, campo «tolto», niente «Unisci» ----
    ACC = "e => { localStorage.setItem('imc-email', JSON.stringify(e)); localStorage.setItem('imc-accLocale', JSON.stringify(e)); }"
    ELE = "CopieLocali.elenco().then(l => l.filter(c => c.tipo === 'cestino').map(c => [c.k, c.n]))"
    SCRIVI = "([id, acc]) => CopieLocali.cestino([{ id, type: 'appunto', updatedAt: Date.now() - 40 * 864e5, deleted: true, titolo: 'Di ' + id, testo: 'x', ...(acc ? { acc } : {}) }])"
    pg.evaluate("() => localStorage.removeItem('imc-accLocale')")
    ok(pg.evaluate(SCRIVI, ['p8-senza', '']) is True, 'senza account il cestino si scrive')
    pg.evaluate(SCRIVI, ['p8-terzo', 'tre@example.com'])   # versione vecchia: record di un altro account rimasti qui
    pg.evaluate("e => Privacy.primaDiUnire(e)", 'uno@example.com')
    s = pg.evaluate("CopieLocali.elenco().then(async l => { const c = l.filter(x => x.tipo === 'cestino'); return [c.length, c.length ? (await CopieLocali.leggi(c[0].k)).map(r => r.id) : []]; })")
    ok(s[0] == 1 and 'p8-senza' in s[1] and 'p8-terzo' not in s[1], 'primo accesso: il cestino di prima dell\'accesso passa all\'account, come i dati (%s)' % s)
    pg.evaluate(SCRIVI, ['p8-uno', 'uno@example.com']); uno = pg.evaluate(ELE)
    pg.evaluate(ACC, 'due@example.com')
    ok(pg.evaluate(ELE) == [], 'cambio di account: il cestino dell\'altro account non compare (%s)' % pg.evaluate(ELE))
    ok(len(uno) == 1 and pg.evaluate("k => CopieLocali.leggi(k)", uno[0][0]) == [], 'e non si legge nemmeno conoscendone la chiave')
    pg.evaluate(SCRIVI, ['p8-due', 'due@example.com'])
    due = pg.evaluate("CopieLocali.elenco().then(l => CopieLocali.leggi(l.find(c => c.tipo === 'cestino').k)).then(l => l.map(r => r.id))")
    ok(due == ['p8-due'], 'il cestino del secondo account ha solo i suoi record (%s)' % due)
    pg.evaluate(ACC, 'uno@example.com')
    ok(pg.evaluate(ELE) == uno, 'tornando al primo account il suo cestino c\'è ancora, intero (%s)' % pg.evaluate(ELE))
    # lettura fallita ≠ cestino vuoto
    r = pg.evaluate("""async () => { const v = IDBObjectStore.prototype.get; IDBObjectStore.prototype.get = function () { throw new Error('lettura rotta'); };
      Stato.unisci([{ id: 'p8-rotta', type: 'appunto', updatedAt: Date.now() - 40 * 864e5, deleted: true, titolo: 'T', testo: 'intero', acc: 'uno@example.com' }]);
      const n = await Stato.snellisci(); IDBObjectStore.prototype.get = v; return [n, Stato.rec.get('p8-rotta').testo]; }""")
    ok(r == [0, 'intero'] and pg.evaluate(ELE) == uno, 'lettura del cestino fallita: non si scrive e non si snellisce (%s, %s)' % (r, pg.evaluate(ELE)))
    # ripristinato sul posto mentre si scrive la copia; «tolto» resta nella magra
    r = pg.evaluate("""async () => { const v = Date.now() - 40 * 864e5;
      Stato.unisci([{ id: 'p8-posto', type: 'appunto', updatedAt: v, deleted: true, titolo: 'T', testo: 'x' }, { id: 'p8-tolto', type: 'pacchetto', updatedAt: v, deleted: true, tolto: 'account', contenuto: { id: 'x' } }]);
      const p = Stato.snellisci(); Stato.rec.get('p8-posto').deleted = false; await p;
      const a = Stato.rec.get('p8-posto'), t = Stato.rec.get('p8-tolto'); return [!!a.deleted, a.testo || '', t.tolto || '', 'contenuto' in t]; }""")
    ok(r[:2] == [False, 'x'], 'ripristinato sul posto durante la copia: resta vivo e intero (%s)' % r[:2])
    ok(r[2:] == ['account', False], 'la magra tiene «tolto»: il programma del sito può tornare al proprietario (%s)' % r[2:])
    # nel cestino «Unisci» non c'è (non ripristinerebbe nulla); nelle altre copie sì
    pg.evaluate("() => CopieLocali.giornaliera()"); pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.altroSez = 'dati'; vai('altro'); }")
    def scelte(testo):
        pg.get_by_role('button', name='Copie automatiche').click(position={'x': 10, 'y': 10}); pg.wait_for_selector('.riga-copia'); intro = pg.locator('dialog[open]').last.inner_text()
        riga = pg.locator('.riga-copia').filter(has_text='eliminati, o sostituiti da un’altra versione') if testo else pg.locator('.riga-copia').filter(has_not_text='eliminati, o sostituiti da un’altra versione')
        riga.first.get_by_role('button', name='Ripristina…').click(); pg.get_by_role('button', name='Ripristina tutto').wait_for()
        v = pg.locator('dialog[open] button').all_inner_texts(); t = pg.locator('dialog[open]').last.inner_text(); pg.keyboard.press('Escape'); pg.wait_for_selector('dialog[open]', state='detached'); return v, t, intro
    v, t, intro = scelte(True)
    ok('Unisci' not in v and '«Unisci»' not in t and 'Solo mancanti o eliminati' in v and 'Ripristina tutto' in v, 'cestino: «Solo mancanti» e «Ripristina tutto», senza «Unisci» (%s)' % v)
    ok('cestino' in intro.lower(), 'l\'introduzione nomina il cestino')
    v, t, _ = scelte(False)
    ok('Unisci' in v and '«Unisci»' in t, 'copia del giorno: «Unisci» resta (%s)' % v)
    ctx.close()

    # ---- due account sullo stesso dispositivo: A crea ed elimina, B entra e ripristina, poi A rientra ----
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    ENTRA = "async e => { localStorage.setItem('imc-email', JSON.stringify(e)); await Privacy.primaDiUnire(e); localStorage.setItem('imc-email', JSON.stringify(e)); return Privacy.accLocale(); }"
    # il controllo «c'è qualcosa solo qui?» ha il suo test (cambio_account): qui risponde sempre «niente», nelle due domande che fa (Proteggi.cambio prima, Drive.nonSpediti all'ultimo momento, 25/12)
    pg.evaluate("async () => { await Privacy.conProteggi(); Proteggi.cambio = async () => {}; Drive.nonSpediti = () => 0; }")
    pg.evaluate(ENTRA, 'a@example.com')
    pg.evaluate("() => { for (const i of [1, 2]) Stato.salva({ id: 'du-a' + i, type: 'appunto', updatedAt: 0, titolo: 'Segreto di A ' + i, testo: 'testo di A' }, true); }")
    pg.evaluate("async () => { await CopieLocali.giornaliera(); Stato.elimina('du-a2'); const r = Stato.rec.get('du-a2'); r.updatedAt = Date.now() - 40 * 864e5; await Stato.snellisci(); }")
    ok(pg.evaluate(ELE)[0][1] == 1, 'A: una copia del giorno e un elemento nel cestino')
    r = pg.evaluate("async () => { Drive.nonSpediti = () => 1; try { await Privacy.primaDiUnire('b@example.com'); return 'entra'; } catch (e) { return e.message; } finally { Drive.nonSpediti = () => 0; } }")
    ok('NON sono stati cancellati' in r and pg.evaluate("() => [Privacy.accLocale(), !!Stato.prendi('du-a1')]") == ['a@example.com', True], 'all\'ultimo momento qualcosa di A è solo qui: B è fermato e i dati di A restano (%s)' % r)
    ok(pg.evaluate(ENTRA, 'b@example.com') == 'b@example.com' and pg.evaluate("() => !Stato.esportaTutto().some(r => r.id.startsWith('du-a'))"), 'entra B: i dati di A non sono più qui')
    pg.evaluate("() => Stato.salva({ id: 'du-b1', type: 'appunto', updatedAt: 0, titolo: 'Di B', testo: 'x' }, true)")
    for modo in ('Solo mancanti o eliminati', 'Ripristina tutto'):
        pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); UI.altroSez = 'dati'; vai('altro'); }")
        pg.get_by_role('button', name='Copie automatiche').click(position={'x': 10, 'y': 10}); pg.wait_for_selector('.riga-copia')
        ok(pg.locator('.riga-copia').filter(has_text='eliminati, o sostituiti da un’altra versione').count() == 0, 'B: il cestino di A non è in elenco')
        pg.locator('.riga-copia').first.get_by_role('button', name='Ripristina…').click(); pg.get_by_role('button', name=modo).wait_for()
        t = pg.locator('dialog[open]').last.inner_text()
        ok('di un altro account, non ripristinati' in t, 'B, «%s»: la scelta dice quanti elementi sono di un altro account' % modo)
        pg.get_by_role('button', name=modo).click(); pg.wait_for_selector('#avvisi .avviso')
        ok('di un altro account, non ripristinati' in pg.locator('#avvisi').inner_text(), 'B, «%s»: lo dice anche l\'esito (%s)' % (modo, pg.locator('#avvisi').inner_text()[:120]))
        dati = pg.evaluate("() => JSON.stringify(Stato.esportaTutto())")   # la stessa lista che va in dati.json
        ok('di A' not in dati and 'a@example.com' not in dati and 'du-b1' in dati, 'B, «%s»: nessun record di A nei dati né in ciò che va su Drive' % modo)
    pg.evaluate(ENTRA, 'a@example.com')
    ok([x[1] for x in pg.evaluate(ELE)] == [1], 'A rientra e ritrova il suo cestino (%s)' % pg.evaluate(ELE))
    r = pg.evaluate("async () => { const l = await CopieLocali.elenco(), g = l.find(c => c.tipo === 'giorno'); return (await CopieLocali.leggi(g.k)).filter(r => r.id.startsWith('du-a')).length; }")
    ok(r == 2, 'la copia del giorno di A è ancora intera: niente cancellato (%d)' % r)
    ctx.close()

    # ---- senza account noto (PWA dopo «Esci e cancella», artefatto) la barriera non vale: sono i dati dell'utente ----
    def ripristina(pg, cestino, modo='Solo mancanti o eliminati'):
        pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.querySelectorAll('#avvisi .avviso').forEach(a => a.remove()); UI.altroSez = 'dati'; vai('altro'); }")
        pg.get_by_role('button', name='Copie automatiche').click(position={'x': 10, 'y': 10}); pg.wait_for_selector('.riga-copia')
        f = dict(has_text='eliminati, o sostituiti da un’altra versione') if cestino else dict(has_not_text='eliminati, o sostituiti da un’altra versione')
        pg.locator('.riga-copia').filter(**f).first.get_by_role('button', name='Ripristina…').click(); pg.get_by_role('button', name=modo).wait_for()
        t = pg.locator('dialog[open]').last.inner_text(); pg.get_by_role('button', name=modo).click(); pg.wait_for_selector('#avvisi .avviso'); return t + pg.locator('#avvisi').inner_text()
    COPIE = """async () => { const v = Date.now() - 40 * 864e5, a = 'a@example.com';
      Stato.unisci([{ id: 'sa-1', type: 'appunto', updatedAt: Date.now() - 1000, titolo: 'Appunto di A', testo: 'testo di A', acc: a }, { id: 'sa-2', type: 'appunto', updatedAt: v, deleted: true, titolo: 'Eliminato di A', testo: 'testo di A', acc: a }]);
      await CopieLocali.giornaliera(); await Stato.snellisci(); Stato.elimina('sa-1'); return [Privacy.accLocale(), (await CopieLocali.elenco()).map(c => c.tipo).sort()]; }"""
    VIVI = "() => ['sa-1', 'sa-2'].map(id => { const r = Stato.prendi(id); return r ? r.testo : ''; })"
    subprocess.run(['node', 'build-artefatto.mjs'], cwd=RAD, check=True, capture_output=True)
    srvA, BASE_A = servi(os.path.join(RAD, 'dist-artefatto'))
    for nome, url in (('PWA senza account', ruolo_url(BASE + 'index.html', 'ospite')), ('artefatto', BASE_A + 'index.html')):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        if nome == 'artefatto': ctx.add_init_script("window.claude = { complete: async () => '' };")
        pg = ctx.new_page(); pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(url); pg.wait_for_selector('.tabbar'); ok(pg.evaluate("() => IN_ARTEFATTO") is (nome == 'artefatto'), '%s: è la build giusta' % nome)
        c = pg.evaluate(COPIE); ok(c == ['', ['cestino', 'giorno']], '%s: nessun account noto, una copia del giorno e il cestino (%s)' % (nome, c))
        t = ripristina(pg, False) + ripristina(pg, True)
        ok(pg.evaluate(VIVI) == ['testo di A'] * 2 and 'altro account' not in t, '%s: copia del giorno e cestino rimettono tutto, senza nota (%s)' % (nome, pg.evaluate(VIVI)))
        if nome != 'artefatto':   # poi accede un altro account: i record di A rimessi qui non entrano nei suoi dati
            ripristina(pg, False, 'Ripristina tutto')
            pg.evaluate("async () => { await Privacy.conProteggi(); Proteggi.cambio = async () => {}; Drive.nonSpediti = () => 0; }"); pg.evaluate(ENTRA, 'b@example.com')
            dati = pg.evaluate("() => JSON.stringify(Stato.esportaTutto())")
            ok('di A' not in dati and 'a@example.com' not in dati, 'copia di A ripristinata senza account, poi accede B: nessun record di A nei suoi dati né in ciò che va su Drive')
            ok(pg.evaluate("async () => { const l = await CopieLocali.elenco(); let n = 0; for (const c of l) n += (await CopieLocali.daRipristinare(c))[0].filter(r => r.acc === 'a@example.com').length; return n; }") == 0, 'e B non può rimetterli nemmeno dalle copie')
        ctx.close()
    srvA.shutdown()
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
