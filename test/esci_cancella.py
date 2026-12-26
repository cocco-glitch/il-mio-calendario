"""25/12/2026 (6g.1.ab, difetto ALTO confermato da D): «Esci e cancella» non butta via ciò che cambia mentre esce. 360 px, Drive finto, dati inventati. La cancellazione è quella vera; si ferma solo la ricarica.
- X1 sincronizzazione già in corso: si aspetta, poi si esce (prima: «Drive non raggiungibile» con Drive che rispondeva);
- X2 modifica fatta con la domanda aperta e X5 mentre i PDF si copiano: su Drive prima di cancellare, e il libro sa della sua copia; X3 e X6 lo stesso, ma poi la rete cade: non si cancella niente;
- X7 niente PDF e niente domanda: modifica mentre l'ultima sincronizzazione carica (il caso più comune); X8 modifica da una seconda finestra con la domanda aperta, X9 mentre i PDF si copiano;
- X10 la seconda finestra scrive nell'ultimo istante, dopo il controllo: la cancellazione si ferma, si rispedisce e poi si cancella; X11 cambia in continuazione: dopo 6 giri non si cancella e si dice;
- X15 seconda finestra con un appunto aperto e non ancora salvato, X16 che salva di continuo, X17 fermata per una cancellazione poi annullata: niente sparisce senza dirlo;
- X19 GUASTO riprodotto (6g.1.ao): seconda finestra col timer della ricarica in ritardo (700 ms invece di 1, come in secondo piano) che salva ogni 60 ms; primo tentativo annullato (forzato), secondo riuscito:
  rimetteva sul disco svuotato 8-12 record. X20 lo stesso, ma sempre annullato: ciò che aveva tenuto da parte deve tornare sul disco;
- X14 il disco non si rilegge: non si cancella e si dice, senza riprovare a vuoto;
- X12 un PDF aggiunto dopo il sì alla domanda: si richiede; X13 il motivo detto è quello vero (Drive pieno); X4 senza rete «Da Drive» dice che manca la connessione.
Uso: python3 test/esci_cancella.py"""
import json, os
from playwright.sync_api import sync_playwright
from comune import attesa, servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
SALVA = "async id => { await Stato.salva({ id, type: 'task', updatedAt: 0, titolo: id }); await Stato.scritto(); }"
# l'uscita ricarica la pagina: la si ferma per leggere com'è finita
# `__via` = cancellazioni finite; Drive.logout ferma tutto prima della ricarica
SPIA = """() => { window.__via = 0; window.__avvisi = []; const v = Stato.svuotaLocale; Stato.svuotaLocale = async function (...a) { const r = await v.apply(this, a); if (r !== false) window.__via++; return r; }; { const a = DB.annuncia, r = DB.rinuncia, ora = () => { window.__detto = performance.timeOrigin + performance.now(); }; DB.annuncia = x => { if (x.svuota === 1) ora(); a(x); }; DB.rinuncia = x => { ora(); r(x); }; } Drive.logout = () => { throw new Error('fine'); };
  new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => __avvisi.push(n.textContent || '')))).observe(document.body, { childList: true, subtree: true }); }"""
ESCI = "() => { window.__fine = 0; Privacy.esci(true).catch(() => 0).finally(() => { window.__fine = 1; }); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    def app():
        d = Drive(); pg = dispositivo(b, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => Drive.sincronizza(true)"); pg.wait_for_function("() => Drive.stato.sync === 'ok'"); pg.evaluate("async () => { await caricaChunk('proteggi.js', () => typeof Proteggi !== 'undefined'); }"); pg.evaluate(SPIA); return d, pg
    male = lambda pg: [x for x in pg.evaluate('() => __avvisi') if 'on cancello nulla' in x]

    # La seconda finestra. L'app legge il segno della cancellazione all'avvio: se in questa pagina l'ha letto dopo l'ultimo messaggio dell'altra (`__detto`), non si ricarica più.
    # 25/12: si leggeva appena c'era `.tabbar`, che c'è anche nella pagina che sta per ricaricarsi: «Execution context was destroyed», ogni tanto
    LETTO = "{ const v = Storage.prototype.getItem; Storage.prototype.getItem = function (k) { if (k === 'imc-svuotato') window.__letto ||= performance.timeOrigin + performance.now(); return v.call(this, k); }; }"
    def seconda(d, pg, prima=''):
        due = dispositivo(b, BASE, d, ctx=pg.context); due.add_init_script(LETTO + prima); due.evaluate("() => { window.__senzaRete = true; %s }" % prima); return due
    def ricaricata(due, pg):
        t = pg.evaluate('() => window.__detto || 0')
        if t: due.wait_for_function("t => window.__letto > t && !!document.querySelector('.tabbar')", arg=t, timeout=20000)

    # X1
    d, pg = app(); pg.evaluate("() => { const v = window.fetch; window.__lento = 700; window.fetch = async (...a) => { if (String(a[0]).includes('googleapis')) await new Promise(r => setTimeout(r, __lento)); return v(...a); }; }")
    pg.evaluate(SALVA, 'prima'); pg.evaluate("() => { void Drive.sincronizza(false); }"); pg.wait_for_function("() => Drive.stato.sync === 'incorso'"); pg.evaluate(SALVA, 'durante'); pg.evaluate(ESCI); pg.wait_for_function('() => __fine === 1', timeout=60000)
    ok(pg.evaluate('() => __via') == 1 and not male(pg), 'X1 sincronizzazione già partita: si aspetta e poi si esce', [pg.evaluate('() => __via'), male(pg)]); ok({'prima', 'durante'} <= set(d.record()), 'X1 le modifiche fatte prima e durante sono su Drive', sorted(d.record())); pg.context.close()

    # X2, X3
    for rete in (True, False):
        d, pg = app(); pg.evaluate("() => localStorage.setItem('imc-allegati-attesa', '[{}]')"); pg.evaluate(ESCI); t = pg.locator('.dialogo button', has_text='Esci e cancellale'); t.wait_for(); pg.evaluate(SALVA, 'tardi')
        if not rete: pg.evaluate("() => { window.__senzaRete = true; }")
        t.click(); pg.wait_for_function('() => __fine === 1', timeout=60000); v = pg.evaluate('() => __via')
        if rete: ok(v == 1 and 'tardi' in d.record(), 'X2 modifica fatta con la domanda aperta: su Drive prima di cancellare', [v, sorted(d.record())])
        else: ok(v == 0 and male(pg) and pg.evaluate("() => !!Stato.prendi('tardi')"), 'X3 la rete cade in quel momento: non si cancella niente, e si dice', [v, male(pg)])
        pg.context.close()

    # X5: la modifica arriva mentre i PDF si copiano su Drive (la copia finta aspetta e poi scrive il suo id nel libro, come quella vera; e come quella vera fa un giro alla volta: `corsa`)
    d, pg = app(); pg.evaluate("""async () => { const h = 'a'.repeat(64); await Stato.salva({ id: 'lib-x', type: 'libro', updatedAt: 0, nome: 'Dispensa', materia: 'Storia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Dispensa.pdf', id: 'locale-' + h, versione: h, pagine: 3 }] }); await Stato.scritto();
      await Drive.sincronizza(false); await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); let corsa = null; CopiaPdf.copiaTutti = () => corsa ||= (async () => { window.__copia = 1; await new Promise(r => { window.__via2 = r; }); const l = Stato.prendi('lib-x'); l.pdf[0].drive = 'copia-1'; await Stato.salva(l); return 0; })().finally(() => { corsa = null; }); }""")
    pg.evaluate(ESCI); pg.wait_for_function('() => window.__copia'); pg.evaluate(SALVA, 'tardi-copia'); pg.evaluate('() => __via2()'); pg.wait_for_function('() => __fine === 1', timeout=60000); r = d.record()
    ok(pg.evaluate('() => __via') == 1 and 'tardi-copia' in r, 'X5 modifica fatta mentre i PDF si copiano: su Drive prima di cancellare', sorted(r)); ok((r.get('lib-x') or {}).get('pdf', [{}])[0].get('drive') == 'copia-1', 'X5 anche il libro sa della sua copia su Drive', r.get('lib-x')); pg.context.close()

    DOMANDA = "() => localStorage.setItem('imc-allegati-attesa', '[{}]')"   # un'immagine che non sale: la domanda compare
    COPIA = """async () => { const h = 'a'.repeat(64); await Stato.salva({ id: 'lib-x', type: 'libro', updatedAt: 0, nome: 'Dispensa', materia: 'Storia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Dispensa.pdf', id: 'locale-' + h, versione: h, pagine: 3 }] }); await Stato.scritto();
      await Drive.sincronizza(false); await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); let corsa = null; CopiaPdf.copiaTutti = () => corsa ||= (async () => { if (Stato.prendi('lib-x').pdf[0].drive) return 0; if (window.__senzaRete) return 1; window.__copia = 1; await new Promise(r => { window.__via2 = r; }); if (window.__senzaRete) return 1; const l = Stato.prendi('lib-x'); l.pdf[0].drive = 'copia-1'; await Stato.salva(l); return 0; })().finally(() => { corsa = null; }); }"""
    fine = lambda pg: pg.wait_for_function('() => __fine === 1', timeout=90000)
    conferma = lambda pg: pg.locator('.dialogo button', has_text='Esci e cancellale')
    # X6: copia, modifica, poi la rete cade
    d, pg = app(); pg.evaluate(COPIA); pg.evaluate(ESCI); pg.wait_for_function('() => window.__copia'); pg.evaluate(SALVA, 'tardi'); pg.evaluate("() => { window.__senzaRete = true; __via2(); }"); pg.wait_for_function("() => __fine === 1 || !!document.querySelector('.dialogo')", timeout=60000)
    if conferma(pg).is_visible(): conferma(pg).click()
    fine(pg); ok(pg.evaluate('() => __via') == 0 and pg.evaluate("() => !!Stato.prendi('tardi')") and any('on cancello nulla' in x for x in pg.evaluate('() => __avvisi')), 'X6 modifica durante la copia, poi la rete cade: non si cancella niente, e si dice', [pg.evaluate('() => __via'), pg.evaluate('() => __avvisi')[-2:]]); pg.context.close()
    # X7
    d, pg = app(); pg.evaluate(SALVA, 'prima'); pg.evaluate("""() => { const v = window.fetch; window.fetch = async (...a) => { const su = String(a[0]).includes('/upload/') && !window.__su; if (su) { window.__su = 1; const r = await v(...a); await new Promise(ok => { window.__libera = ok; }); return r; } return v(...a); }; }""")
    pg.evaluate(ESCI); pg.wait_for_function('() => window.__libera'); pg.evaluate(SALVA, 'tardi'); pg.evaluate('() => __libera()'); fine(pg); ok(pg.evaluate('() => __via') == 1 and 'tardi' in d.record(), 'X7 senza PDF e senza domanda, modifica durante l’ultimo caricamento: su Drive prima di cancellare', [pg.evaluate('() => __via'), 'tardi' in d.record()]); pg.context.close()
    # X8, X9: seconda finestra
    for n in ('X8', 'X9'):
        d, pg = app(); due = seconda(d, pg)   # non spedisce lei: conta solo ciò che fa la prima
        pg.evaluate(DOMANDA if n == 'X8' else COPIA); pg.evaluate(ESCI)
        if n == 'X8': conferma(pg).wait_for()
        else: pg.wait_for_function('() => window.__copia')
        due.evaluate(SALVA, 'due'); conferma(pg).click() if n == 'X8' else pg.evaluate('() => __via2()'); fine(pg)
        ok(pg.evaluate('() => __via') == 1 and 'due' in d.record(), n + ' modifica dalla seconda finestra ' + ('con la domanda aperta' if n == 'X8' else 'durante la copia') + ': su Drive prima di cancellare', [pg.evaluate('() => __via'), 'due' in d.record()]); pg.context.close()
    # X10: scrive sul disco dopo il controllo, e la prima finestra non ne riceve notizia
    d, pg = app(); due = seconda(d, pg)
    pg.evaluate("""() => { const v = DB.soli; window.__giri = 0; DB.soli = async () => { await v(); if (__giri++) return; await new Promise((ok, no) => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const d = q.result, n = [...d.objectStoreNames].find(x => /rec/.test(x)) || d.objectStoreNames[0], t = d.transaction(n, 'readwrite'); t.objectStore(n).put({ id: 'ultimo', type: 'task', titolo: 'ultimo', updatedAt: Date.now() + 1 }); t.oncomplete = () => { d.close(); ok(); }; t.onerror = no; }; q.onerror = no; }); }; }""")
    pg.evaluate(ESCI); fine(pg); ok(pg.evaluate('() => [__via, __giri]') == [1, 2] and 'ultimo' in d.record(), 'X10 scritta nell’ultimo istante: ci si ferma, si rispedisce, poi si cancella', [pg.evaluate('() => [__via, __giri]'), 'ultimo' in d.record()])
    ok(pg.evaluate("() => !Stato.prendi('ultimo')"), 'X10 alla fine il dispositivo è vuoto'); pg.context.close()
    # X11
    d, pg = app(); pg.evaluate("() => { let n = 0; const v = Drive.sincronizza; Drive.sincronizza = async (...a) => { await v(...a); await Stato.salva({ id: 'n' + n++, type: 'task', updatedAt: 0, titolo: 'x' }); }; }"); pg.evaluate(ESCI); fine(pg)
    ok(pg.evaluate('() => __via') == 0 and any('modific' in x and 'on cancello nulla' in x for x in pg.evaluate('() => __avvisi')) and not pg.evaluate('() => document.body.inert'), 'X11 cambia di continuo: non si cancella, si dice e l’app si usa ancora', [pg.evaluate('() => __via'), pg.evaluate('() => __avvisi')[-2:]]); pg.context.close()
    # X12
    d, pg = app(); pg.evaluate(DOMANDA); pg.evaluate(ESCI); conferma(pg).wait_for(); pg.evaluate("() => { localStorage.setItem('imc-allegati-attesa', '[{},{}]'); }"); pg.evaluate(SALVA, 'x'); conferma(pg).click(); pg.wait_for_function("() => __fine === 1 || /2 immagini/.test(document.querySelector('.dialogo')?.innerText || '')", timeout=30000)
    if pg.evaluate('() => !__fine'): pg.locator('.dialogo button.btn.neutro', has_text='Annulla').click()
    fine(pg); ok(pg.evaluate('() => __via') == 0, 'X12 qualcosa in più solo qui dopo il sì: si richiede, e «Annulla» non cancella'); pg.context.close()
    # X13
    d, pg = app(); pg.evaluate(SALVA, 'y'); d.prima = lambda m, u, c: (403, json.dumps({'error': {'code': 403, 'message': "The user's Drive storage quota has been exceeded.", 'errors': [{'reason': 'storageQuotaExceeded'}]}})) if u.startswith('/upload/') else None
    pg.evaluate(ESCI); fine(pg); a = [x for x in pg.evaluate('() => __avvisi') if 'on cancello nulla' in x]; ok(pg.evaluate('() => __via') == 0 and a and 'non raggiungibile' not in a[0], 'X13 Drive pieno: non si cancella, e il motivo è quello (%s)' % (a[:1] or ''), pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio]')); pg.context.close()

    # X14: il disco non si rilegge
    d, pg = app(); pg.evaluate("() => { window.__letture = 0; DB.apri = async () => { __letture++; throw new Error('disco'); }; }"); pg.evaluate(ESCI); fine(pg); a = [x for x in pg.evaluate('() => __avvisi') if 'NON sono stati cancellati' in x]
    ok(pg.evaluate('() => [__via, __letture, document.body.inert, !!Stato.prendi("impostazioni")]') == [0, 1, False, True] and a and not [x for x in pg.evaluate('() => __avvisi') if 'dispositivo: .' in x], 'X14 il disco non si legge: non si cancella, si dice, un tentativo solo', [pg.evaluate('() => [__via, __letture]'), a[:1]]); pg.context.close()

    # X15: nella seconda finestra un appunto aperto, col testo appena scritto e non ancora salvato
    d, pg = app(); due = seconda(d, pg); due.evaluate("async () => { await Stato.salva({ id: 'ap-x', type: 'appunto', updatedAt: 0, titolo: 'Lezione', testo: 'prima' }); await Stato.scritto(); apriAppunto(Stato.prendi('ap-x')); }")
    t = due.locator('.visore textarea, dialog textarea').first; t.wait_for(); pg.wait_for_function("() => !!Stato.prendi('ap-x')"); pg.evaluate("async () => { await Drive.sincronizza(false); }")
    pg.evaluate("() => { const v = DB.soli; DB.soli = async () => { window.__stop = 1; await v(); }; }"); t.fill('prima e anche questo'); pg.evaluate("() => { window.__fine = 0; Privacy.esci(true).catch(() => 0).finally(() => { window.__fine = 1; }); }"); fine(pg)
    r = (d.record().get('ap-x') or {}).get('testo'); ok(pg.evaluate('() => __via') == 1 and r == 'prima e anche questo', 'X15 seconda finestra, appunto aperto non ancora salvato: il testo è su Drive', r); pg.context.close()
    # X18 (rilievo di D): si continua a scrivere coi tasti mentre l'altra finestra aspetta 2 s in più: l'appunto è un modale, `inert` sul body non lo fermava. Ciò che è entrato nella casella è su Drive
    for _ in range(3):
        d, pg = app(); due = seconda(d, pg); due.evaluate("async () => { await Stato.salva({ id: 'ap-y', type: 'appunto', updatedAt: 0, titolo: 'Lezione', testo: '' }); await Stato.scritto(); apriAppunto(Stato.prendi('ap-y')); addEventListener('input', e => { sessionStorage.v = e.target.value; }, true); }")
        pg.wait_for_function("() => !!Stato.prendi('ap-y')"); pg.evaluate("async () => { await Drive.sincronizza(false); }"); due.locator('.appunto-testo').click(); due.keyboard.type('Il nervo')
        pg.evaluate("() => { const v = DB.soli; DB.soli = async () => { await v(); const f = Date.now() + 2000; await new Promise(r => { const g = () => Date.now() > f ? r() : setTimeout(g, 20); g(); }); }; }"); pg.evaluate(ESCI); due.keyboard.type(' vago scende nel collo e nel torace', delay=60); fine(pg)
        ricaricata(due, pg); v = due.evaluate('() => sessionStorage.v'); r = (d.record().get('ap-y') or {}).get('testo'); ok(pg.evaluate('() => __via') == 1 and r == v and v.startswith('Il nervo'), 'X18 si scrive coi tasti durante l’attesa: su Drive c’è ciò che si vedeva', [r, v]); pg.context.close()
    # X16: la seconda finestra salva di continuo (ogni 5 ms): niente sparisce senza dirlo; X17: se la cancellazione si annulla, ciò che è arrivato dopo lo stop resta sul disco
    OGNI = "() => { sessionStorage.n = 0; window.__t = setInterval(() => { const k = 'w' + sessionStorage.n++; void Stato.salva({ id: k, type: 'task', updatedAt: 0, titolo: k }); }, %d); }"
    for ms in (5, 20, 40, 40, 60, 90):
        d, pg = app(); due = seconda(d, pg); due.evaluate(OGNI % ms); due.wait_for_function('() => sessionStorage.n > 5'); pg.evaluate(ESCI); fine(pg); via = pg.evaluate('() => __via')
        ricaricata(due, pg)
        if not via: due.evaluate('() => { clearInterval(window.__t); }')   # mai provato a cancellare: scrive ancora
        due.evaluate('() => Stato.scritto()'); disco = set(due.evaluate("async () => (await DB.apri()).filter(r => /^w\\d/.test(r.id)).map(r => r.id)")); su = set(d.record()); tutti = {'w%d' % k for k in range(due.evaluate('() => +sessionStorage.n'))}; persi = tutti - su - disco
        if persi and via: attesa(lambda: due.wait_for_function("() => document.body.innerText.includes('non salvat')", timeout=6000))
        detto = due.evaluate("() => document.body.innerText.includes('non salvat')") if via else any('on cancello nulla' in x for x in pg.evaluate('() => __avvisi'))
        ok(not persi and (via or detto) and not (via and disco) or bool(via and persi and detto), 'X16 salva ogni %d ms: %s, %d modifiche, %d non salvate%s' % (ms, 'cancellato' if via else 'non cancellato e detto', len(tutti), len(persi), ', e si dice' if persi else ''), [via, len(disco), detto]); pg.context.close()
    d, pg = app(); due = seconda(d, pg)
    pg.evaluate("() => { const v = DB.soli; DB.soli = async () => { await v(); window.__ferma = 1; await new Promise(r => { window.__va = r; }); }; window.__no = Stato.svuotaLocale(() => false).then(x => { window.__esito = x; }); }"); pg.wait_for_function('() => window.__ferma'); due.evaluate("() => { sessionStorage.stop = 1; void Stato.salva({ id: 'dopo-stop', type: 'task', updatedAt: 0, titolo: 'x' }); window.__era = 1; }"); b1 = due.evaluate('() => document.body.inert')
    pg.evaluate('() => __va()'); pg.wait_for_function('() => window.__esito === false'); due.wait_for_function("() => !window.__era && !!document.querySelector('.tabbar')", timeout=20000); ok(b1 and due.evaluate("() => !!Stato.prendi('dopo-stop')") and not due.evaluate('() => document.body.inert'), 'X17 cancellazione annullata: la seconda finestra non si toccava, e ciò che ha salvato dopo lo stop c’è ancora', [b1, due.evaluate("() => !!Stato.prendi('dopo-stop')")]); pg.context.close()

    # X19: primo tentativo annullato, secondo riuscito, e la seconda finestra è lenta a ricaricarsi (dietro, il browser rallenta i timer): ciò che aveva tenuto da parte tornava sul disco svuotato.
    # X20: sempre annullato: ciò che aveva tenuto da parte c'è ancora
    LENTA = "{ const v = window.setTimeout; window.setTimeout = (f, ms, ...a) => v(f, ms === 1 ? 700 : ms, ...a); }"
    # Salva solo da quando è ferma: se salvasse anche prima, con un invio lento «Esci» si fermerebbe (giusto) senza mai provare a cancellare, e qui non si proverebbe niente
    for n, ultimo, giri in (('X19', 'f', 2), ('X20', '() => false', 6)):
        d, pg = app(); due = seconda(d, pg, LENTA); due.evaluate((OGNI % 60).replace('setInterval(() => {', 'setInterval(() => { if (!document.body.inert) return;'))
        pg.evaluate("() => { const v = Stato.svuotaLocale; window.__k = 0; Stato.svuotaLocale = function (f, ...a) { return v.call(this, __k++ ? %s : () => false, ...a); }; }" % ultimo); pg.evaluate(ESCI); fine(pg); ricaricata(due, pg); due.evaluate('() => Stato.scritto()')
        disco = set(due.evaluate("async () => (await DB.apri()).filter(r => /^w\\d/.test(r.id)).map(r => r.id)")); tutti = {'w%d' % k for k in range(due.evaluate('() => +sessionStorage.n'))}
        k = pg.evaluate('() => __k'); ok(k == giri and len(tutti) > 3, n + ' il caso c’è stato: %d tentativi, %d modifiche nella finestra ferma' % (k, len(tutti)))
        if n == 'X19' and tutti - set(d.record()): attesa(lambda: due.wait_for_function("() => document.body.innerText.includes('non salvat')", timeout=6000)); ok(due.evaluate("() => document.body.innerText.includes('non salvat')"), 'X19 e ciò che non è arrivato su Drive si dice (%d modifiche)' % len(tutti - set(d.record())))
        if n == 'X19': ok(pg.evaluate('() => [__k, __via]') == [2, 1] and not disco, 'X19 al secondo tentativo si cancella: la finestra lenta non rimette niente sul disco', [pg.evaluate('() => [__k, __via]'), len(disco), len(tutti)])
        else:
            persi = tutti - disco - set(d.record()); detto = not persi or bool(due.evaluate("() => /non salvat/.test(document.body.innerText)")) or attesa(lambda: due.wait_for_function("() => /non salvat/.test(document.body.innerText)", timeout=6000)) is not False
            ok(pg.evaluate('() => __via') == 0 and len(persi) <= 1 and detto, 'X20 non si cancella: ciò che la finestra lenta aveva tenuto da parte torna sul disco (%d modifiche, %d nate mentre si ricaricava e dette)' % (len(tutti), len(persi)), sorted(persi)[:5])
        pg.context.close()

    # X4
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT'); ctx.route('**/*google*/**', lambda r: r.abort()); pg = ctx.new_page(); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { Drive.login = () => { window.__login = (window.__login || 0) + 1; }; }")
    ok(pg.evaluate('() => serveGoogle()') is True, 'X4 con la rete e senza accesso si chiede l’accesso'); pg.get_by_text('Accedi a Google, poi tocca di nuovo.').first.wait_for(); ctx.set_offline(True)
    r = pg.evaluate('() => [serveGoogle(), window.__login]'); t = pg.get_by_text('Connessione assente o instabile: riprova quando sei online.'); pg.wait_for_function("() => /Connessione assente|poi tocca di nuovo/.test(document.body.innerText)"); ok(r == [True, 1] and t.count() > 0, 'X4 senza rete: lo dice, e non apre l’accesso', r); ctx.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
