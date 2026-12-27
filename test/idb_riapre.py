"""17/12/2026 (foto dell'utente da iPad): «Failed to execute 'transaction' on 'IDBDatabase': The database connection is closing».
iOS e iPadOS chiudono le connessioni IndexedDB quando l'app va in secondo piano; l'app riusava quella in cache e ogni
lettura o salvataggio falliva fino al riavvio. Qui si chiudono tutte le connessioni aperte dall'app (come fa il sistema)
e si controlla che ogni archivio la riapra da sé: dati dell'app (DB), coda quiz, immagini degli appunti, copie locali,
registrazioni audio. In più: connessione chiusa durante una scrittura → la scrittura si rifà una volta su una nuova."""
import os, http.server
from playwright.sync_api import sync_playwright
from comune import attendi_async, servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Ogni connessione aperta dall'app finisce in __conn; __sospendi() le chiude tutte, come iPadOS in secondo piano.
SPIA = """(() => {
  window.__conn = []; const o = IDBFactory.prototype.open;
  IDBFactory.prototype.open = function (...a) { const r = o.apply(this, a); r.addEventListener('success', () => window.__conn.push(r.result)); return r; };
  window.__sospendi = () => { for (const d of window.__conn.splice(0)) d.close(); };
})();"""
IN_IDB = """(id) => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const d = q.result, g = d.transaction('records').objectStore('records').get(id);
  g.onsuccess = () => { ok(g.result ? g.result.titolo : null); d.close(); }; }; })"""
REC = "(id) => ({ id, type: 'task', updatedAt: Date.now(), titolo: 'Titolo ' + id, priorita: 0, fatto: false })"
PROVA = "async (f) => { try { return { v: await f() }; } catch (e) { return { e: String(e && e.message || e) }; } }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(SPIA)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_function("() => typeof DB !== 'undefined' && DB.modo === 'idb'")
    ok(pg.evaluate('DB.modo') == 'idb', 'avvio: archivio completo')

    def dopo_sospensione(nome, codice):
        pg.evaluate('__sospendi()')
        r = pg.evaluate('async () => { try { return { v: await (' + codice + ')() }; } catch (e) { return { e: String(e && e.message || e) }; } }')
        ok('e' not in r, nome + ' dopo la chiusura della connessione: nessun errore (%s)' % r.get('e', 'ok'))
        return r.get('v')

    # 1. Archivio dell'app: salvare, rimuovere, rileggere
    dopo_sospensione('DB.salva', "() => DB.salva([(" + REC + ")('idb-1')])")
    ok(pg.evaluate(IN_IDB, 'idb-1') == 'Titolo idb-1', 'il record salvato dopo la chiusura è davvero in IndexedDB')
    ids = dopo_sospensione('DB.apri (rilettura)', "() => DB.apri().then(a => a.map(r => r.id))") or []
    ok('idb-1' in ids, 'la rilettura dopo la chiusura vede il record')
    dopo_sospensione('DB.rimuovi', "() => DB.rimuovi(['idb-1'])")
    ok(pg.evaluate(IN_IDB, 'idb-1') is None, 'la rimozione dopo la chiusura è avvenuta')
    ok(pg.evaluate('DB.modo') == 'idb', 'resta sull\u2019archivio completo (nessun ripiego su localStorage)')
    pg.evaluate("Stato.salva((" + REC + ")('idb-stato')); __sospendi(); Stato.salva((" + REC + ")('idb-stato2'))")
    attendi_async(pg, """() => new Promise(ok => { const q = indexedDB.open('il-mio-calendario'); q.onsuccess = () => { const d = q.result, g = d.transaction('records').objectStore('records').get('idb-stato2'); g.onsuccess = () => { ok(!!g.result); d.close(); }; }; })""")
    ok(pg.evaluate(IN_IDB, 'idb-stato2') == 'Titolo idb-stato2', 'Stato.salva dal flusso normale dell\u2019app arriva in IndexedDB dopo la chiusura')

    # 2. Connessione chiusa a metà scrittura: la transazione viene annullata, la scrittura si rifà una volta su una connessione nuova
    pg.evaluate("""() => { const t = IDBDatabase.prototype.transaction; let colpo = true;
      IDBDatabase.prototype.transaction = function (s, m) { const tx = t.call(this, s, m);
        if (colpo && s === 'records' && m === 'readwrite') { colpo = false; const d = this; window.__colpo = JSON.stringify(s); tx.addEventListener('abort', () => { window.__annullata = true; }); queueMicrotask(() => { try { tx.abort(); } catch (_) {} d.close(); }); }
        return tx; }; }""")
    pg.evaluate('window.__colpo = null')
    r = pg.evaluate(PROVA.replace('await f()', "await DB.salva([(" + REC + ")('idb-meta')])"))
    ok(pg.evaluate('window.__colpo') == '"records"', 'la chiusura a metà ha colpito proprio questa scrittura')
    ok(pg.evaluate('window.__annullata') is True, 'la scrittura è stata annullata davvero, prima di finire')   # 27/12: con l'annullamento in ritardo la scrittura era già sul disco, e la prova restava verde senza provare niente
    ok('e' not in r and pg.evaluate(IN_IDB, 'idb-meta') == 'Titolo idb-meta', 'chiusura a metà scrittura: rifatta su una connessione nuova (%s)' % r.get('e', 'ok'))

    # 3. Coda quiz (chunk strumenti-quiz.js)
    pg.evaluate("caricaChunk('strumenti-quiz.js', () => typeof CodaQuiz !== 'undefined')")
    pg.wait_for_function("() => typeof CodaQuiz !== 'undefined'")
    pg.evaluate("CodaQuiz.lista('prova@x')")
    v = dopo_sospensione('CodaQuiz.lista', "() => CodaQuiz.lista('prova@x').then(l => l.length)")
    ok(v == 0, 'la coda quiz si rilegge (vuota) dopo la chiusura')

    # 4. Immagini degli appunti
    png = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
    rif = pg.evaluate('(u) => Allegati.metti(u)', png)
    ok(bool(rif), 'immagine salvata (%s)' % rif)
    v = dopo_sospensione('Allegati.risolvi', "() => Allegati.risolvi(%r)" % rif) if rif else None
    ok(v == png, 'l\u2019immagine si rilegge dall\u2019archivio dopo la chiusura')

    # 5. Copie locali del dispositivo
    pg.evaluate("CopieLocali.giornaliera()")
    v = dopo_sospensione('CopieLocali.elenco', "() => CopieLocali.elenco().then(l => l.length)")
    ok((v or 0) >= 1, 'l\u2019elenco delle copie locali non è vuoto dopo la chiusura (%s)' % v)

    # 6. Registrazioni audio (chunk lezioni-audio.js)
    pg.evaluate("caricaChunk('lezioni-audio.js', () => typeof Registrazioni !== 'undefined')")
    pg.wait_for_function("() => typeof Registrazioni !== 'undefined'")
    m = "{ id: 'reg-1', nome: 'Lezione', tipo: 'audio/webm', n: 0, quando: '2026-12-17T10:00:00' }"
    ok(pg.evaluate("() => { const m = " + m + "; window.__m = m; return Registrazioni.aggiungi(m, new Blob(['a'])); }"), 'primo blocco audio salvato')
    v = dopo_sospensione('Registrazioni.aggiungi', "() => Registrazioni.aggiungi(__m, new Blob(['b']))")
    ok(v is True, 'il blocco audio registrato dopo la chiusura è salvato (prima: perso in silenzio)')
    n = pg.evaluate("() => Registrazioni.audio(__m).then(b => b.size)")
    ok(n == 2, 'la registrazione contiene entrambi i blocchi (%s byte)' % n)

    # 7. 26/12 (6g.1.bp): alla riapertura l'archivio non si apre UNA volta. Prima restava chiuso fino al riavvio: di una lezione registrata non si salvava nessun blocco
    pg.evaluate("() => { const o = IDBFactory.prototype.open; window.__guasta = ''; IDBFactory.prototype.open = function (n, ...a) { if (n !== __guasta) return o.call(this, n, ...a); __guasta = ''; const q = {}; setTimeout(() => q.onerror(new Event('error')), 5); return q; }; }")
    for nome, prova, vale in (('imc-audio', "() => Registrazioni.aggiungi(__m, new Blob(['c']))", True), ('imc-copie', "() => CopieLocali.elenco().then(l => !!l?.length)", True)):
        pg.evaluate('n => { __sospendi(); __guasta = n; }', nome); r = [pg.evaluate(prova), pg.evaluate(prova)]
        ok(r == [False, vale], nome + ' che non si apre una volta: la prima fallisce, la seconda riesce senza riavviare (%s)' % r)

    ok(not pagina_err, 'nessun errore di pagina (%s)' % pagina_err[:2])
    b.close()

print('\nTUTTO OK' if not err else '\n%d controlli falliti' % len(err))
raise SystemExit(1 if err else 0)
