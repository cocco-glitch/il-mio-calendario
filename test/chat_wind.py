"""26/12/2026 (N59, sì dell'utente): le ultime 30 chat con Wind, solo su questo dispositivo (07-rami8chat.ts, archivio imc-chat).
- W1 trenta: la 31ª toglie la più vecchia; 40 messaggi e 16.000 caratteri per chat, 200.000 in tutto; a Wind tornano al più 12 messaggi e 6.000 caratteri, da una domanda;
- W2 non sono record: né in Drive, né nel backup, né in localStorage;
- W3 sono di un account: chi è uscito senza cancellare le ritrova, un altro non le vede mai, e se ne resta una indietro si toglie;
- W4 «Cancella i dati» le toglie; dove l'archivio non c'è non lo crea e non aspetta;
- W5 due finestre: la stessa chat continuata di qua e di là diventa due chat; cancellata di là non torna; una finestra ferma 4,5 s mentre l'altra cancella tutto non ne fa ricomparire nessuna;
- W6 il browser dice «memoria piena»: le chat cedono il posto e la modifica si salva da sola; una chat che non ci sta lo dice, senza errori; W15 e la lista lo dice, una volta, finché non lo si legge;
- W16 (27/12, con R44) una finestra rimasta indietro non cancella le chat nate dopo una cancellazione, e mentre una cancellazione è in corso non si tolgono nemmeno le vecchie; finita, sì;
- W18 (27/12, R73) il giro vero: due finestre di UNO, «Esci e cancella» in una, l'altra si ricarica a metà e non ha più UNO. Se invece resta indietro, lì la chat funziona ma non si salva e non cancella niente;
- W19 (27/12, R73, scena di D) una finestra ferma mentre di là esce UNO ed entra DUE: appena si sblocca non cancella le chat di DUE e non gli lascia le sue. Chi usa l'app senza account salva e vede le sue, come prima (W1).
- W21-W22 (01/01) l'account sparisce, o i dati si cancellano, a salvataggio già cominciato: la chat non resta, né firmata né senza firma.
- W20 (27/12, condizione di B) dopo «Esci e cancella» nessuna chat torna né resta sul disco, nemmeno da una finestra ferma che salva appena si sblocca."""
import functools, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, attesa, attendi_async
from comune_account import Caso, FERMO, srv as srv2
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
CARICA = "() => caricaChunk('rami.js', () => typeof Rami !== 'undefined').then(() => caricaChunk('rami-voci.js', () => typeof RamiGiorno !== 'undefined')).then(() => caricaChunk('wind-rami.js', () => typeof ChatWind !== 'undefined')).then(() => 1)"
ELENCO = "() => ChatWind.elenco().then(l => l.map(c => c.t))"
SALVA = "async ([t, n, lung]) => { const m = []; for (let i = 0; i < n; i++) m.push({ role: i % 2 ? 'assistant' : 'user', content: (i ? 'riga ' + i + ' ' : t).padEnd(lung, '.') }); const c = { id: '', quando: 0, fin: 0, m }; return [await ChatWind.salva(c), c.id]; }"
# ciò che c'è davvero nell'archivio, senza passare dal codice che filtra
CRUDO = "async () => (await indexedDB.databases()).some(d => d.name === 'imc-chat') ? new Promise((ok, ko) => { const q = indexedDB.open('imc-chat'); q.onerror = () => ko(q.error); q.onsuccess = () => { const d = q.result; if (!d.objectStoreNames.length) { d.close(); return ok([]); } const g = d.transaction('chat').objectStore('chat').getAll(); g.onsuccess = () => { d.close(); ok(g.result.map(r => r.t)); }; }; }) : null"
def entrato(g, e):
    """`e` è l'account di questo dispositivo e la finestra si apre con lui: dal 27/12 (R73) cambiarlo sotto una finestra aperta è «un'altra finestra ha cambiato account», e lì le chat non si salvano."""
    g.evaluate("e => { localStorage.setItem('imc-accLocale', JSON.stringify(e)); localStorage.setItem('imc-email', JSON.stringify(e)); }", e); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate(CARICA)
with sync_playwright() as p:
    b = p.chromium.launch()
    def contesto():
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(c, forza=True); return c
    def apri(c, carica=True):
        g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar')
        if carica: g.evaluate(CARICA)
        return g
    c = contesto(); g = apri(c)
    for i in range(31): g.evaluate(SALVA, ['Domanda %02d ' % i, 2, 20])
    l = [x.strip('. ') for x in g.evaluate(ELENCO)]; ok(l == ['Domanda %02d' % i for i in range(30, 0, -1)], 'W1 trentuno chat: ne restano trenta, dalla più nuova, senza la prima', l)
    g.evaluate(SALVA, ['Lunga ', 60, 30]); m = g.evaluate("() => ChatWind.elenco().then(l => l[0].m)"); ok(len(m) == 40 and m[0]['role'] == 'user' and m[-1]['content'].startswith('riga 59'), 'W1 sessanta messaggi: restano gli ultimi quaranta, da una domanda', len(m))
    g.evaluate(SALVA, ['Pesante ', 30, 3000]); m = g.evaluate("() => ChatWind.elenco().then(l => l[0].m)"); n = sum(len(x['content']) for x in m); ok(8000 < n <= 16000 and m[0]['role'] == 'user', 'W1 una chat sta in 16.000 caratteri (%d)' % n, n)
    q = g.evaluate("m => ChatWind.contesto(m)", m + m); n = sum(len(x['content']) for x in q); ok(0 < len(q) <= 12 and n <= 6000 and q[0]['role'] == 'user', 'W1 «Riprendi» manda %d messaggi e %d caratteri' % (len(q), n), n)
    for i in range(20): g.evaluate(SALVA, ['Grossa %02d ' % i, 8, 2000])
    n = g.evaluate("() => ChatWind.elenco().then(l => [l.length, l.reduce((s, c) => s + c.m.reduce((n, x) => n + x.content.length, 0), 0)])"); ok(n[1] <= 200000 and n[0] >= 12, 'W1 in tutto %d chat e %d caratteri, al più 200.000' % tuple(n), n)
    q = g.evaluate("() => [JSON.stringify(Stato.esportaTutto()), JSON.stringify({ ...localStorage })].map(t => /Grossa|Pesante|imc-chat/.test(t))"); ok(q == [False, False], 'W2 non sono nei record (Drive e backup) né in localStorage', q)
    # W3
    g.evaluate("() => ChatWind.cancella()"); ok(g.evaluate(CRUDO) == [], 'W4 «Cancella tutte»: l’archivio è vuoto'); entrato(g, 'uno@example.com'); g.evaluate(SALVA, ['Di UNO', 2, 6]); ok(g.evaluate(ELENCO) == ['Di UNO'], 'W3 UNO vede la sua')
    g.evaluate("() => Drive.logout()"); a = g.evaluate(ELENCO); r = g.evaluate(SALVA, ['Da uscito', 2, 9]); ok(a == [] and g.evaluate(CRUDO) == ['Di UNO'], 'W3 «Esci» senza cancellare: non si vedono e non se ne scrivono', [a, r])
    entrato(g, 'uno@example.com'); ok(g.evaluate(ELENCO) == ['Di UNO'], 'W3 rientrato UNO, tornano')
    entrato(g, 'due@example.com'); a = g.evaluate(ELENCO); ok(a == [] and g.evaluate(CRUDO) == [], 'W3 rimasta indietro col conto di un altro: DUE non la vede, e non è più sul dispositivo', a); c.close()
    # W4 dalla funzione di sempre
    c = contesto(); g = apri(c); entrato(g, 'uno@example.com'); g.evaluate(SALVA, ['Di UNO', 2, 6]); ok(g.evaluate(CRUDO) == ['Di UNO'], 'W4 c’è'); g.evaluate("() => Privacy.svuotaAccount()"); ok(g.evaluate(CRUDO) == [], 'W4 «Cancella i dati»: l’archivio è vuoto', g.evaluate(CRUDO)); c.close()
    c = contesto(); g = apri(c, False); r = g.evaluate("async () => { const t = performance.now(); const si = await Privacy.svuotaAccount(); return [si, performance.now() - t, (await indexedDB.databases()).map(d => d.name)]; }"); ok(r[0] is True and 'imc-chat' not in r[2] and r[1] < 2000, 'W4 senza chat: non crea l’archivio e finisce in %d ms' % r[1], r); c.close()
    # W5
    c = contesto(); g = apri(c); d = apri(c); X = "async t => { __c.m.push({ role: 'user', content: t }, { role: 'assistant', content: 'sì' }); return ChatWind.salva(__c); }"
    g.evaluate("() => { window.__c = { id: '', quando: 0, fin: 0, m: [] }; }"); g.evaluate(X, 'Inizio'); d.evaluate("async () => { const v = (await ChatWind.elenco())[0]; window.__c = { id: v.id, quando: v.quando, fin: v.m.length, m: v.m }; }"); g.evaluate(X, 'Di qua'); d.evaluate(X, 'Di là')
    r = g.evaluate("() => ChatWind.elenco().then(l => l.map(c => c.m.filter(x => x.role === 'user').map(x => x.content)))"); ok(sorted(r) == [['Inizio', 'Di là'], ['Inizio', 'Di qua']], 'W5 la stessa chat in due finestre: due chat, niente di perso', r)
    d.evaluate("() => ChatWind.cancella()"); g.evaluate(X, 'Dopo'); r = g.evaluate("() => ChatWind.elenco().then(l => l.map(c => c.m.filter(x => x.role === 'user').map(x => x.content)))"); ok(r == [['Dopo']], 'W5 cancellata di là: qui restano solo i messaggi scritti dopo', r); c.close()
    for caso in ('cancella', 'entra DUE'):
        c = contesto(); g = apri(c); d = apri(c)
        for x in (g, d): entrato(x, 'uno@example.com')
        d.evaluate(SALVA, ['Prima', 2, 5])
        # la finestra d si blocca 4,5 s e, prima di sentire le altre, salva una chat
        g.evaluate("() => { window.__svuota = null; }"); d.evaluate("() => { setTimeout(() => { const t = Date.now(); while (Date.now() - t < 4500); window.name = 'ferma'; void ChatWind.salva({ id: '', quando: 0, fin: 0, m: [{ role: 'user', content: 'Tardi' }] }); }, 0); }")
        g.evaluate("() => Privacy.svuotaAccount()")
        if caso != 'cancella': entrato(g, 'due@example.com')
        ok(attesa(d.wait_for_function, "() => window.name === 'ferma'", timeout=20000), 'W5 %s: la finestra ferma si è svegliata' % caso); attesa(d.wait_for_selector, '.tabbar', timeout=9000)
        n = apri(c); a = n.evaluate(ELENCO); r = n.evaluate(CRUDO); ok(a == [] and r == [], 'W5 %s: alla riapertura nessuna chat di UNO, né a schermo né nell’archivio' % caso, [a, r]); c.close()
    # W16 l'epoca è un orario che cresce: più nuova = la finestra indietro sono io
    METTI = "([t, d]) => new Promise((ok, ko) => { const q = indexedDB.open('imc-chat', 1); q.onsuccess = () => { const b = q.result, x = b.transaction('chat', 'readwrite'), s = x.objectStore('chat'), g = s.getAll(); g.onsuccess = () => { const r = g.result[0]; s.put({ ...r, id: 'cw-' + t, t, e: DB.epoca + d }); }; x.oncomplete = () => { b.close(); ok(1); }; x.onerror = () => ko(x.error); }; q.onerror = () => ko(q.error); })"
    c = contesto(); g = apri(c); entrato(g, 'uno@example.com'); g.evaluate(SALVA, ['Vecchia', 2, 7]); g.evaluate("() => Privacy.svuotaAccount()"); g.reload(); g.wait_for_selector('.tabbar'); g.evaluate(CARICA); ok(g.evaluate('() => DB.epoca') > 1e12, 'W16 dopo una cancellazione l’epoca è un orario', g.evaluate('() => DB.epoca'))
    entrato(g, 'uno@example.com'); g.evaluate(SALVA, ['Mia', 2, 3]); g.evaluate(METTI, ['Di dopo', 5000]); a = g.evaluate(ELENCO); r = sorted(g.evaluate(CRUDO)); ok(a == ['Mia'] and r == ['Di dopo', 'Mia'], 'W16 nata dopo un’altra cancellazione: qui non si vede e non si cancella', [a, r])
    g.evaluate(METTI, ['Di prima', -5000]); g.evaluate("() => { const s = DB.segno; window.__s = s; DB.segno = () => ({ ...s(), corso: true }); }"); a = g.evaluate(ELENCO); r = sorted(g.evaluate(CRUDO)); ok(a == ['Mia'] and 'Di prima' in r, 'W16 mentre si cancella: la vecchia non si vede, e per ora resta', [a, r])
    g.evaluate("() => { DB.segno = window.__s; }"); a = g.evaluate(ELENCO); r = sorted(g.evaluate(CRUDO)); ok(a == ['Mia'] and r == ['Di dopo', 'Mia'], 'W16 finita la cancellazione, la vecchia va via', [a, r]); c.close()
    # W6 il browser risponde QuotaExceededError (simulato: la quota finta di Chromium non vale per IndexedDB, misurato il 26/12)
    # 27/12: si annulla in una microtask, prima che la transazione possa chiudersi. Con setTimeout(0) WebKit a volte aveva già scritto (CI 74b6ddbb); con 60 ms cadeva uguale in Chromium: [True, [1, 0]]
    c = contesto(); g = apri(c)
    for i in range(12): g.evaluate(SALVA, ['Grossa %02d ' % i, 8, 2000])
    g.evaluate("""() => { const o = IDBDatabase.prototype.transaction, via = IDBFactory.prototype.deleteDatabase; window.__pieno = 'records'; window.__no = 0; window.__tolte = 0;
      IDBFactory.prototype.deleteDatabase = function (n) { if (n === 'imc-chat') { __tolte++; if (__pieno === 'records') __pieno = ''; } return via.call(this, n); };
      IDBDatabase.prototype.transaction = function (...a) { const t = o.apply(this, a); if (a[0] === __pieno && a[1] === 'readwrite') { __no++; Object.defineProperty(t, 'error', { get: () => new DOMException('pieno', 'QuotaExceededError') }); Promise.resolve().then(() => t.abort()); } return t; };
      Stato.salva({ id: 'ev-pieno', type: 'evento', updatedAt: 0, titolo: 'Da non perdere', inizio: '2027-01-12T10:00', fine: '2027-01-12T11:00' }); }""")
    f = g.evaluate("async () => { const t = Date.now(); while (Date.now() - t < 25000) { if (await DB.uno('ev-pieno')) return true; await new Promise(r => setTimeout(r, 100)); } return false; }"); r = g.evaluate("() => [__no, __tolte]"); l = g.evaluate(ELENCO); ok(f and r[0] >= 1 and r[1] >= 1 and l == [], 'W6 disco pieno: le chat cedono il posto e la modifica si salva da sola', [f, r, l])
    # W15 e lo si dice: una riga nella lista, finché non la si legge; la chat aperta si risalva intera; ciò che cancella la persona non è «memoria piena»
    PERSA = "() => ChatWind.persa()"; RIGA = "() => [...document.querySelectorAll('main [role=status]')].map(e => e.innerText).join()"; LISTA = "() => { vai('wind'); RamiPezzi.vaiA(['chats']); }"; DUE = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"
    w = c.new_page(); w.add_init_script("localStorage.setItem('imc-rami', '1')"); w.goto(g.url); w.wait_for_selector('.rm-ing'); w.evaluate(LISTA); r = attesa(w.wait_for_function, "() => document.querySelector('main [role=status]')?.innerText.includes('la memoria del dispositivo era piena')", timeout=8000); ok(r and w.evaluate(PERSA), 'W15 la lista dice che le chat sono state cancellate e perché', w.inner_text('main'))
    r = w.evaluate("""async () => { const m = ['Prima', 'Uno', 'Dopo', 'Due'].map((content, i) => ({ role: i % 2 ? 'assistant' : 'user', content })), c = { id: 'cw-via', quando: 5, fin: 2, m }; await ChatWind.salva(c); return [(await ChatWind.elenco()).map(x => x.m.length), ChatWind.persa()]; }"""); ok(r == [[4], True], 'W15 la chat aperta in quel momento si risalva intera, e l’avviso resta finché non lo si legge', r)
    w.get_by_role('button', name='Ho capito').click(); w.evaluate(DUE); r = [w.evaluate(RIGA), w.evaluate(PERSA)]; w.reload(); w.wait_for_selector('.rm-ing'); w.evaluate(LISTA); w.wait_for_selector('.rm-rc'); ok(r == ['', False] and w.evaluate(RIGA) == '', 'W15 letto una volta, non torna', r)
    w.evaluate("async () => { await ChatWind.cancella(); await ChatWind.elenco(); }"); ok(w.evaluate(PERSA) is False, 'W15 cancellate dalla persona: nessun avviso'); w.close()
    g.evaluate("() => { __pieno = 'chat'; __no = 0; }"); r = g.evaluate(SALVA, ['Non ci sta', 8, 200]); n = g.evaluate('() => __no'); ok(r[0] is False and n == 3, 'W6 una chat che non ci sta: prova a tenerne meno, poi dice di no, senza errori', [r, n])
    g.evaluate("() => { __pieno = ''; }"); r = g.evaluate(SALVA, ['Ora sì', 2, 20]); ok(r[0] is True and len(g.evaluate(ELENCO)) == 1, 'W6 tornato lo spazio, si salva', r); c.close()
    # W17 (27/12) le due cose insieme, che vengono da due rami diversi (segnalaPiena, 01-util.ts): lo spazio non basta nemmeno senza le chat, quindi cedono il posto E la frase approvata resta a schermo; tornato lo spazio, salva da sola
    c = contesto(); g = apri(c); FRASE = "Memoria del dispositivo piena: non riesco a salvare qui le modifiche. Non chiudere l'app. Libera spazio e torna qui: si salvano da sole."
    for i in range(3): g.evaluate(SALVA, ['Grossa %02d ' % i, 8, 2000])
    prima = g.evaluate(CRUDO); g.evaluate("""() => { const o = IDBDatabase.prototype.transaction; window.__pieno = true;
      IDBDatabase.prototype.transaction = function (...a) { const t = o.apply(this, a); if (__pieno && a[0] === 'records' && a[1] === 'readwrite') { Object.defineProperty(t, 'error', { get: () => new DOMException('pieno', 'QuotaExceededError') }); Promise.resolve().then(() => t.abort()); } return t; };
      void Stato.salva({ id: 'ev-insieme', type: 'evento', updatedAt: 0, titolo: 'Da non perdere', inizio: '2027-01-12T10:00', fine: '2027-01-12T11:00' }); }""")
    r = attesa(g.wait_for_function, "t => [...document.querySelectorAll('#avvisi .avviso')].some(x => x.dataset.testo === t)", arg=FRASE, timeout=8000); attesa(attendi_async, g, 'async () => !(await (' + CRUDO + ')()).length', timeout=5000); l = g.evaluate(CRUDO); n = g.evaluate("() => Stato.nonSalvati"); a = g.evaluate("() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.dataset.testo)")
    ok(len(prima or []) == 3 and not l, 'W17 disco pieno: le chat hanno ceduto il posto', [prima, l]); ok(r and FRASE in a and n == 1, 'W17 e nello stesso momento la frase dice di non chiudere l’app', [a, n])
    g.evaluate("() => { __pieno = false; }"); r = attesa(g.wait_for_function, "() => Stato.nonSalvati === 0 && !/torna qui/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=25000); ok(r and g.evaluate("async () => !!(await DB.uno('ev-insieme'))"), 'W17 tornato lo spazio la modifica si salva da sola e la frase sparisce', a); c.close()
    # W18-W19 il giro vero, con due account e due Drive finti
    s = Caso(b); s.uno_dentro(); d = s.apri(); d.wait_for_function("() => Stato.prendi('vecchio')"); d.wait_for_function(FERMO, timeout=20000)
    for _ in range(6):
        if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: break
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    d.evaluate("() => { sessionStorage.senza = 1; window.__vecchia = 1; }")   # ricaricata, resta senza rete
    # A si ferma coi record già cancellati e imc-email ancora al suo posto: è lì che l'altra finestra, ricaricandosi, legge UNO
    s.a.evaluate("() => { const v = Allegati.svuota, via = new Promise(k => { window.__lascia = k; }); Allegati.svuota = async (...a) => { window.__meta = 1; await via; return v(...a); }; window.__prima = 1; void Privacy.esci(true); }")
    s.a.wait_for_function('() => window.__meta', timeout=30000); r = attesa(lambda: d.wait_for_function("() => !window.__vecchia && typeof Drive !== 'undefined' && !!Drive.stato", timeout=15000))
    s.a.evaluate('() => __lascia()'); s.a.wait_for_function("() => !window.__prima && !!document.querySelector('.tabbar')", timeout=20000); s.pronta(s.a); s.pronta(d); d.evaluate(CARICA)
    q = d.evaluate("() => [Drive.stato.email, JSON.parse(localStorage.getItem('imc-email') || '\"\"'), Drive.altrove()]"); ok(r and q == ['', '', False], 'W18 dopo «Esci e cancella» l’altra finestra, ricaricata a metà, non ha più UNO in memoria', [r, q])
    ok(not s.errori, 'W18 nessun errore di pagina', s.errori[:2]); s.c.close()
    # la stessa finestra se la ricarica non arriva: UNO in memoria, sul disco più nessuno
    c = contesto(); g = apri(c); entrato(g, 'uno@example.com'); g.evaluate(SALVA, ['Di prima', 2, 8]); d = c.new_page(); d.goto(BASE + 'manifest.webmanifest'); d.evaluate("() => { localStorage.setItem('imc-email', '\"\"'); localStorage.removeItem('imc-accLocale'); }")
    VIA = "() => localStorage.getItem('imc-email') === '\"\"' && localStorage.getItem('imc-accLocale') === null"; g.wait_for_function(VIA)   # 01/01: fra due finestre localStorage arriva in ritardo, e le due chiavi non insieme: sotto carico 43 volte su 300 `g` leggeva ancora UNO (CI 53053998191)
    r = g.evaluate(SALVA, ['Segreta di UNO', 2, 14]); g.evaluate("() => ChatWind.cancella()"); n = g.evaluate(CRUDO); ok(r == [True, ''] and n == ['Di prima'], 'W18 finestra rimasta indietro: la chat va avanti senza errori, non si salva e non cancella niente', [r, n]); c.close()
    # W21 (01/01) la stessa cosa con l'account che sparisce a salvataggio già cominciato: la chat finiva nell'archivio senza firma, cioè di chiunque, e al posto di «Di prima»
    c = contesto(); g = apri(c); entrato(g, 'uno@example.com'); g.evaluate(SALVA, ['Di prima', 2, 8])
    g.evaluate("() => { const o = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { if (this.name === 'imc-chat') { localStorage.setItem('imc-email', '\"\"'); localStorage.removeItem('imc-accLocale'); window.__meta = 1; } return o.apply(this, a); }; }")
    r = g.evaluate(SALVA, ['Segreta di UNO', 2, 14]); n = g.evaluate(CRUDO); ok(g.evaluate('() => __meta') == 1 and r == [True, ''] and n == ['Di prima'], 'W21 l’account sparisce a metà del salvataggio: la chat non si salva senza firma e non toglie le altre', [r, n]); c.close()
    # Il banco di W19, W20 e W22 (N104, 01/01): l'ordine lo danno i segnali, non i secondi. La finestra è ferma su una richiesta sincrona (/__ferma), a cui si risponde quando scatta `via`. Appena sveglia l'app la ricarica,
    # e a volte lo faceva a salvataggio non finito (rosso finto 1 su 30, oppure difetto non visto): il server trattiene la pagina nuova finché non scatta `libera`, cioè a salvataggio finito. Poi si tocca solo la pagina nuova:
    # su quella che se ne sta andando WebKit cade («Execution context was destroyed»). Se una pagina si blocca non scattano nemmeno i limiti di Playwright: dopo 120 s il guardiano dice quale prova è e chiude.
    base = srv2.RequestHandlerClass
    def banco(nome, secondi=120):
        via, libera = threading.Event(), threading.Event()
        class Segnali(base.func):
            def do_GET(q):
                if q.path == '/__svuotate': via.set()
                if q.path.startswith('/index.html') and via.is_set(): libera.wait(20)
                if q.path not in ('/__ferma', '/__svuotate'): return super().do_GET()
                t = b'via' if via.wait(40) else b'nessun segnale in 40 s'; q.send_response(200); q.send_header('Content-Length', str(len(t))); q.end_headers(); q.wfile.write(t)
        srv2.RequestHandlerClass = functools.partial(Segnali, **base.keywords)
        def appesa(): print(' FAIL %s è rimasta appesa per %d s: una pagina non risponde più' % (nome, secondi), flush=True); os._exit(1)
        t = threading.Timer(secondi, appesa); t.daemon = True; t.start(); return via, libera, t
    SINCRONA = "window.__sincrona = u => { const x = new XMLHttpRequest(); x.open('GET', u, false); x.send(); return x.responseText; };"
    FERMATI = "window.__ferma = 1; " + SINCRONA + " const fermati = () => { localStorage.ferma = 1; sessionStorage.sveglia = __sincrona('/__ferma'); }, chat = () => ChatWind.salva({ id: '', quando: 0, fin: 0, m: [{ role: 'user', content: 'Segreta di UNO' }] }), fine = () => { sessionStorage.salvata = 1; };"
    # di là si ascolta dalla nascita della transazione, cioè prima dell'app: dopo, a volte la ricarica era già partita e la richiesta non arrivava mai (pagina appesa, circa 1 su 90)
    SEGNALA = "window.__prima = 1; " + SINCRONA + " const o = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { const t = o.apply(this, a); if (this.name === 'imc-chat' && t.mode === 'readwrite') t.addEventListener('complete', () => { __sincrona('/__svuotate'); }); return t; };"
    def ripartite(s, d, libera):
        """Il salvataggio di `d` è finito: si lasciano passare le pagine nuove e si aspetta che ci siano, in tutte e due. Restituisce [risposta del segnale, salvataggio finito, d ricaricata]."""
        f = attesa(d.wait_for_function, '() => sessionStorage.salvata', timeout=50000); libera.set()
        for q in (s.a, d): r = attesa(q.wait_for_function, "() => !window.__prima && !window.__ferma && !!document.querySelector('.tabbar')", timeout=20000); s.pronta(q); q.wait_for_function(FERMO, timeout=20000)
        return [d.evaluate('() => sessionStorage.sveglia'), f, r]
    BENE = ['via', True, True]
    # W19 ferma mentre di là UNO esce cancellando, entra DUE e scrive a Wind; appena si sblocca, prima di sentire le altre, salva e cancella tutto
    via, libera, t = banco('W19'); s = Caso(b); s.uno_dentro(); d = s.apri(); d.wait_for_function("() => Stato.prendi('vecchio')"); d.wait_for_function(FERMO, timeout=20000)
    for _ in range(6):
        if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: break
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    d.evaluate(CARICA); s.a.evaluate("() => { window.__prima = 1; }")
    d.evaluate("() => { " + FERMATI + " setTimeout(() => { fermati(); window.name = 'sveglia ' + Drive.stato.email; void Promise.allSettled([chat(), ChatWind.cancella()]).then(fine); }, 0); }")
    s.a.wait_for_function('() => localStorage.ferma'); s.a.evaluate("() => { void Privacy.esci(true); }"); s.a.wait_for_function("() => !window.__prima && !!document.querySelector('.tabbar')", timeout=20000); s.pronta(s.a); s.entra('due'); s.a.evaluate(CARICA); s.a.evaluate(SALVA, ['Di DUE', 2, 6]); prima = s.a.evaluate(CRUDO)
    via.set(); r = ripartite(s, d, libera); s.a.evaluate(CARICA); n = [d.evaluate('() => window.name'), s.a.evaluate(ELENCO), s.a.evaluate(CRUDO)]
    ok(r == BENE and prima == ['Di DUE'] and n[0] == 'sveglia uno@example.com' and n[1] == ['Di DUE'], 'W19 finestra ferma, poi salva e «Cancella tutte»: la chat di DUE resta, quella di UNO DUE non la vede', [r, prima, n])
    ok(n[2] == ['Di DUE'], 'W19 e nell’archivio non resta niente di UNO', n[2]); ok(not s.errori, 'W19 nessun errore di pagina', s.errori[:2]); s.c.close(); t.cancel()
    # W20 la stessa finestra ferma salva e basta, senza cancellare: dopo «Esci e cancella» quella chat non resta nemmeno sul disco, e UNO rientrando non la ritrova
    via, libera, t = banco('W20'); s = Caso(b); s.uno_dentro(); d = s.apri(); d.wait_for_function("() => Stato.prendi('vecchio')"); d.wait_for_function(FERMO, timeout=20000)
    for _ in range(6):
        if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: break
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    d.evaluate(CARICA); d.evaluate(SALVA, ['Di prima', 2, 8]); c0 = d.evaluate(CRUDO); s.a.evaluate("() => { " + SEGNALA + " }")
    d.evaluate("() => { " + FERMATI + " setTimeout(() => { fermati(); void chat().finally(fine); }, 0); }")
    s.a.wait_for_function('() => localStorage.ferma'); s.a.evaluate("() => { void Privacy.esci(true); }"); r = ripartite(s, d, libera); n = s.a.evaluate(CRUDO); s.entra('uno'); s.a.evaluate(CARICA); n1 = s.a.evaluate(ELENCO)
    ok(r == BENE and c0 == ['Di prima'] and not n and not n1, 'W20 finestra ferma, poi salva: dopo «Esci e cancella» la chat non resta sul disco e non torna a UNO', [r, c0, n, n1]); s.c.close(); t.cancel()
    # W22 (01/01) ferma nel punto peggiore: epoca già letta, transazione delle chat non ancora aperta. Di là si cambia l'epoca e si svuota l'archivio; qui, sbloccandosi, scriveva: 9 volte su 10 la chat restava sul disco finché non si apriva Wind
    # «Di prima» c'è perché su WebKit, se l'archivio nasce in quell'istante, nessun altro lo può aprire finché la finestra non si sblocca: lì l'ordine cattivo non esiste (7 su 7, a 7 e a 12 s; con l'archivio già nato 5 su 5 di là si svuota prima)
    via, libera, t = banco('W22'); s = Caso(b); s.uno_dentro(); d = s.apri(); d.wait_for_function("() => Stato.prendi('vecchio')"); d.wait_for_function(FERMO, timeout=20000)
    for _ in range(6):
        if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: break
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    d.evaluate(CARICA); d.evaluate(SALVA, ['Di prima', 2, 8]); c0 = d.evaluate(CRUDO); s.a.evaluate("() => { " + SEGNALA + " }")
    d.evaluate("() => { " + FERMATI + " const o = IDBDatabase.prototype.transaction; let una = 1; IDBDatabase.prototype.transaction = function (...a) { if (this.name === 'imc-chat' && una) { una = 0; fermati(); } return o.apply(this, a); }; setTimeout(() => { void chat().finally(fine); }, 0); }")
    s.a.wait_for_function('() => localStorage.ferma'); s.a.evaluate("() => { void Privacy.esci(true); }"); r = ripartite(s, d, libera); n = s.a.evaluate(CRUDO)
    ok(r == BENE and c0 == ['Di prima'], 'W22 di là le chat sono state svuotate mentre questa finestra era ferma, e il salvataggio è arrivato in fondo', [r, c0]); ok(not n, 'W22 ferma con l’epoca già letta, poi scrive: dopo «Esci e cancella» sul disco non resta niente', n); ok(not s.errori, 'W22 nessun errore di pagina', s.errori[:2]); s.c.close(); t.cancel()
    b.close()
srv2.shutdown(); srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); raise SystemExit(1 if err else 0)
