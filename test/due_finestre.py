"""26/12/2026 (R44): due finestre aperte, una resta ferma più dei 3 s che l'altra le concede (telefono carico, finestra dietro) mentre di là si cambia account o si cancellano i dati.
Al risveglio riscriveva i dati di UNO e avvisava l'altra, che li salvava come suoi: finivano nel Drive di DUE (16 volte su 16) e a UNO non arrivavano mai. Banco e misure: docs/audit/r44-due-finestre.
A cambio di account: niente di UNO a DUE (Drive, schermo, Cerca, copie, backup), si dice, e UNO al rientro la ripristina dai tasti, uguale carattere per carattere; B «Cancella i dati»: non torna niente,
si dice soltanto, nessuna copia; C l'avviso letto in ritardo da chi ha già cancellato; D togliere un record da una finestra di prima non tocca quello di DUE; E dopo una cancellazione due finestre si parlano come prima;
F finestra ferma chiusa appena si sveglia; G copie d'emergenza lasciate dall'app di prima, senza firma: rientrano, ma non da un altro account;
H scritte fra l'ultima rilettura e lo svuotamento, e cancellazione annullata;
L (27/12) il cestino lento o che rifiuta: la finestra ferma si ricaricava dopo 2 s e le modifiche sparivano (rosso in CI, WebKit); ora passano dalla copia d'emergenza, anche quelle arrivate nell'attesa;
M (27/12) già cancellati quando la finestra lo scopre: la scrittura ancora in volo, l'appunto aperto e ciò che si scrive mentre la pagina si ricarica sparivano, o si diceva di averli messi in «Copie automatiche» e non c'erano;
I dopo una cancellazione, una finestra che non riesce ad aprire l'archivio (ripiego su localStorage) e una normale si sentono ancora.
Simulati: Google e due Drive separati (test/comune_account.py). Uso: python3 test/due_finestre.py [caso…]"""
import os, re, sys
from comune_account import *
SOLO = sys.argv[1:] or (['cambio', 'cancella', 'chiusa'] if os.environ.get('IMC_BROWSER') == 'webkit' else []); CASI = {}   # Fumo WebKit: i tre casi principali, meno di 2 minuti
def caso(f): CASI[f.__name__] = f; return f
TITOLO, TESTO = 'NUOVO di UNO «è» 🧪', 'riga uno di UNO\n\n- Na⁺/K⁺ :: 3 e 2\n\ttab, "virgolette" e \\ barra\nultima '
def senti(ms, cosa):
    """Al segnale si ferma `ms`, poi esegue `cosa` e lascia scritto (sessionStorage, che regge la ricarica) che l'ha fatta davvero: senza, «DUE non vede niente» sarebbe vero anche se non fosse successo nulla.
    `cosa` è codice della funzione, non testo da `eval`: WebKit rispetta la CSP dell'app e lo bloccava (26/12, 7 rossi in CI)."""
    return """() => { const c = new BroadcastChannel('prova'); c.onmessage = e => { if (e.data !== 1) return; c.postMessage(2);
  setTimeout(() => { const f = performance.now() + %d; while (performance.now() < f); %s; sessionStorage.prova = Stato.prendi('dopo')?.titolo || 'fatto'; }, 0); }; }""" % (ms, cosa)
def ha_scritto(ferma, t, atteso=None): ok(ferma.evaluate('() => sessionStorage.prova') == (atteso or TITOLO), t + ' la finestra ferma ha scritto davvero (%s)' % ferma.evaluate('() => sessionStorage.prova'))
CHIEDI = "() => new Promise(r => { const c = new BroadcastChannel('prova'); c.onmessage = e => { if (e.data === 2) { c.close(); r(); } }; c.postMessage(1); })"
SCRIVE = "{ const r = Stato.prendi('vecchio'); r.titolo = 'RISCRITTO di UNO'; void Stato.salva(r); void Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: %s, testo: %s }); }" % (json.dumps(TITOLO), json.dumps(TESTO))
DISCO = """(tutto) => new Promise((ok, ko) => { const r = indexedDB.open('il-mio-calendario'); r.onerror = () => ko(r.error); r.onsuccess = () => { const g = r.result.transaction('records').objectStore('records').getAll();
  g.onsuccess = () => { r.result.close(); ok(tutto ? JSON.stringify(g.result) : g.result.map(x => x.id).filter(x => ['vecchio', 'dopo', 'tardi'].includes(x))); }; }; })"""
COPIE = """() => new Promise(ok => { const r = indexedDB.open('imc-copie'); r.onsuccess = () => { const d = r.result; if (!d.objectStoreNames.length) { d.close(); return ok([]); } const g = d.transaction('copie').objectStore('copie').getAll(); g.onsuccess = () => { d.close(); ok(g.result.filter(c => c.tipo === 'cestino').map(c => c.k)); }; }; })"""
DETTO = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).filter(x => /non salvat/.test(x)).join(' | ')"
# che strada ha preso la finestra ferma prima di ricaricarsi, coi tempi: un rosso in CI deve dire da sé perché
RAMO = """() => { const t0 = {}, N = (k, o, f) => { const v = o[f]; o[f] = async function (...a) { const t = performance.now(), d = x => { const l = JSON.parse(sessionStorage.ramo || '[]'); l.push(k + ' ' + x + ' (' + Math.round(performance.now() - t) + ' ms)'); sessionStorage.ramo = JSON.stringify(l); };
  d('parte'); try { const r = await v.apply(o, a); d(k === 'epoca' ? 'cambio=' + !!r?.cambio : r); return r; } catch (e) { d('errore ' + e); throw e; } }; }; N('epoca', DB, 'uno'); N('cestino', CopieLocali, 'cestino');
  // chi arriva prima, e quante scritture sono in volo in quel momento
  let volo = 0; const E = x => { const l = JSON.parse(sessionStorage.ramo || '[]'); l.push(x + ', in volo ' + volo + ' @' + Math.round(performance.now()) + ' ms'); sessionStorage.ramo = JSON.stringify(l); }, sv = DB.salva;
  DB.salva = function (...a) { volo++; E('scrive'); return sv.apply(DB, a).then(x => { volo--; E('scritto ' + x); return x; }, e => { volo--; E('scrittura caduta'); throw e; }); };
  addEventListener('storage', e => { if (e.key === 'imc-svuotato') E('SEGNO'); }, true); const c = window.__ramoC = new BroadcastChannel('il-mio-calendario'); c.addEventListener('message', e => { if (e.data?.svuota) E('MESSAGGIO'); });
  addEventListener('pagehide', () => { const l = JSON.parse(sessionStorage.ramo || '[]'); l.push('ricarica, io=' + !!Drive.stato.email + ', in copia ' + JSON.parse(localStorage.getItem('imc-non-salvati') || '[]').length); sessionStorage.ramo = JSON.stringify(l); }); }"""
def ramo(q): return 'ramo: ' + ' → '.join(json.loads(q.evaluate("() => sessionStorage.ramo || '[]'")))
RICARICATA = "() => !window.__prima && !!document.querySelector('.tabbar') && typeof Drive !== 'undefined' && typeof Stato !== 'undefined' && Stato.rec.size > 0"
def sincro(s, q):
    for _ in range(2): q.evaluate('() => Drive.sincronizza(false)'); q.wait_for_function(FERMO, timeout=20000)
COPIA_EM = "localStorage.getItem('imc-non-salvati')"
# si chiude prima di ricaricarsi: senza timer non riparte da sola
CHIUDE = SCRIVE[:-1] + " window.setTimeout = () => 0; dispatchEvent(new PageTransitionEvent('pagehide')); window.__copia = " + COPIA_EM + " || '-'; }"
def due(b, ms, cosa=SCRIVE):
    """UNO dentro in due finestre: `ferma` aspetta un segnale, si blocca `ms` e poi esegue `cosa`."""
    s = Caso(b); s.uno_dentro(); ferma, s.a = s.a, s.apri(); ferma.evaluate('() => { window.__prima = 1; }'); ferma.evaluate(senti(ms, cosa)); return s, ferma
def entra_due(s, attesa=60):
    s.a.evaluate('() => Drive.logout()'); s.a.evaluate("ms => { const v = Stato.svuotaLocale, chiedi = %s; let una = 0; Stato.svuotaLocale = async function (...a) { if (!una++) { await chiedi(); await new Promise(r => setTimeout(r, ms)); } return v.apply(Stato, a); }; }" % CHIEDI, attesa)
    return s.entra('due')
def copie(q):
    """Altro › Dati e backup › «Copie automatiche», dai tasti."""
    q.evaluate("() => { document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); UI.altroSez = 'dati'; vai('altro'); }"); q.locator('.copie-btn').click(); q.locator('.foglio').get_by_text('Una al giorno').wait_for()
    return q.locator('.riga-copia').filter(has_text='eliminati, o sostituiti')

# in WebKit Blob.stream() carica un indirizzo blob: dalla rete, e il ricaricamento lo annulla con un errore di pagina (CI, 26/12): il cestino non deve usarlo
CONTA = "{ const v = Blob.prototype.stream; Blob.prototype.stream = function () { localStorage.provaFlussi = +(localStorage.provaFlussi || 0) + 1; return v.call(this); }; }"

@caso
def cambio(b):
    s, ferma = due(b, 4500); s.c.add_init_script(CONTA); [q.evaluate("() => " + CONTA) for q in (s.a, ferma)]; ferma.evaluate(RAMO); r = entra_due(s); ok(r[2] == 'due@example.com', 'A entra DUE (%s)' % r); ferma.wait_for_function(RICARICATA, timeout=20000); s.pronta(ferma); ha_scritto(ferma, 'A')
    detto = attesa(lambda: ferma.wait_for_function(DETTO, timeout=6000)); ok(detto and 'le trovi in Altro › Dati e backup › Copie automatiche.' in ferma.evaluate(DETTO) and '2 modifiche non salvate' in ferma.evaluate(DETTO), 'A la finestra ferma dice che cosa non ha salvato (%s) %s' % (ferma.evaluate(DETTO), ramo(ferma)))
    for q in (s.a, ferma, s.a): sincro(s, q)
    s.a.reload(); s.pronta(s.a); sincro(s, s.a); ok('di UNO' not in s.su('due') and 'riga uno' not in s.su('due'), 'A nel Drive di DUE niente di UNO')
    ok('di UNO' not in s.a.evaluate(DISCO, True), 'A sul dispositivo, fra i dati di DUE, niente di UNO'); ok('di UNO' not in s.a.evaluate('() => JSON.stringify(Stato.esportaTutto())'), 'A nel backup di DUE niente di UNO')
    ok(copie(s.a).count() == 0, 'A in «Copie automatiche» DUE non vede la copia di UNO'); s.a.locator('.foglio').get_by_role('button', name='Chiudi').first.click()
    s.a.evaluate("() => vai('cerca')"); c = s.a.locator('input[type=search]').first; c.fill('di UNO'); s.a.wait_for_function("() => UI.q === 'di UNO'"); ok('NUOVO' not in s.a.locator('main').inner_text() and 'RISCRITTO' not in s.a.locator('main').inner_text(), 'A in Cerca DUE non trova niente di UNO')
    ok(s.a.evaluate(COPIE) == ['cestino-uno@example.com'], 'A la copia c’è, ed è di UNO (%s)' % s.a.evaluate(COPIE))
    # UNO rientra
    s.a.evaluate("() => { document.activeElement?.blur(); UI.q = ''; vai('oggi'); Drive.logout(); }"); ferma.evaluate('() => Drive.logout()'); r = s.entra('uno'); sincro(s, s.a); ok(r[2] == 'uno@example.com' and s.a.evaluate("() => !Stato.prendi('dopo') && Stato.prendi('vecchio').titolo") == 'VECCHIO di UNO', 'A UNO rientra: c’è ciò che era sul suo Drive (%s)' % r)
    c = copie(s.a); ok(c.count() == 1, 'A UNO vede la sua copia'); c.get_by_role('button', name='Ripristina…').click(); s.a.get_by_role('button', name='Ripristina tutto').click(); s.a.wait_for_function("() => !!Stato.prendi('dopo')", timeout=10000)
    ok(s.a.evaluate("() => { const r = Stato.prendi('dopo'); return [r.titolo, r.testo]; }") == [TITOLO, TESTO], 'A ripristinata dai tasti: uguale carattere per carattere'); ok(s.a.evaluate("() => Stato.prendi('vecchio').titolo") == 'RISCRITTO di UNO', 'A e anche quella riscritta')
    sincro(s, s.a); ok('ultima ' in s.su('uno') and 'di UNO' not in s.su('due'), 'A e ora è sul Drive di UNO, non su quello di DUE'); ok(s.a.evaluate('() => localStorage.provaFlussi') is None, 'A il cestino non passa da Blob.stream (%s)' % s.a.evaluate('() => localStorage.provaFlussi')); ok(not s.errori, 'A nessun errore di pagina %s' % s.errori[:2]); s.c.close()
LENTO = "{ const V = CompressionStream; window.CompressionStream = function (...a) { const t = new TransformStream({ async start() { await new Promise(r => setTimeout(r, 2500)); } }), c = new V(...a); return { writable: t.writable, readable: t.readable.pipeThrough(c) }; }; }"
RIFIUTA = "{ const v = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (x, ...a) { const r = v.call(this, x, ...a); if (this.name === 'copie' && !localStorage.provaSana) this.transaction.abort(); return r; }; }"
def tornata(s, ferma): ferma.wait_for_function(RICARICATA, timeout=30000); s.pronta(ferma); attesa(lambda: ferma.wait_for_function(DETTO, timeout=6000)); return ferma.evaluate(DETTO)
def riprende(s, ferma, t, ids):
    s.a.evaluate("() => { vai('oggi'); Drive.logout(); }"); ferma.evaluate('() => Drive.logout()'); s.entra('uno'); sincro(s, s.a); c = copie(s.a); ok(c.count() == 1, t + ' UNO vede la sua copia')
    c.get_by_role('button', name='Ripristina…').click(); s.a.get_by_role('button', name='Ripristina tutto').click(); ok(attesa(lambda: s.a.wait_for_function("l => l.every(i => /di UNO/.test(Stato.prendi(i)?.titolo))", arg=ids, timeout=10000)) and s.a.evaluate("() => Stato.prendi('dopo').testo") == TESTO, t + ' e le riprende tutte dai tasti')
@caso
def lento(b):
    """Il cestino ci mette più dei 2 s concessi, e nell'attesa arriva un'altra scrittura."""
    s, ferma = due(b, 4500, SCRIVE[:-1] + " setTimeout(() => void Stato.salva({ id: 'tardi', type: 'appunto', updatedAt: 0, titolo: 'TARDI di UNO', testo: '' }), 700); }"); ferma.evaluate('() => ' + LENTO); entra_due(s); d = tornata(s, ferma)
    ok('3 modifiche non salvate' in d and 'le trovi in Altro' in d, 'L cestino lento: si dice quante e dove (%s)' % d); [sincro(s, q) for q in (s.a, ferma, s.a)]; ok(s.a.evaluate(COPIE) == ['cestino-uno@example.com'] and s.a.evaluate(COPIE.replace('c.k', 'c.n')) == [3], 'L sono nel cestino di UNO, una volta sola (%s)' % s.a.evaluate(COPIE.replace('c.k', 'c.n')))
    ok('di UNO' not in s.su('due') and 'di UNO' not in s.a.evaluate(DISCO, True) and copie(s.a).count() == 0 and ferma.evaluate('() => ' + COPIA_EM) is None, 'L niente a DUE, e la copia d’emergenza è vuota'); s.a.locator('.foglio').get_by_role('button', name='Chiudi').first.click(); riprende(s, ferma, 'L', ['dopo', 'vecchio', 'tardi']); s.c.close()
@caso
def rifiuta(b):
    """Il cestino non scrive, né prima né dopo la ricarica: non si promette niente e non si butta niente; quando torna a scrivere, ci vanno."""
    s, ferma = due(b, 4500); s.c.add_init_script(RIFIUTA); [q.evaluate('() => ' + RIFIUTA) for q in (s.a, ferma)]; entra_due(s); d = tornata(s, ferma); ok('2 modifiche non salvate' in d and 'trovi in' not in d and s.a.evaluate(COPIE) == [], 'L cestino che rifiuta: si dice, senza promettere (%s)' % d)
    ferma.evaluate('() => { localStorage.provaSana = 1; window.__prima = 1; location.reload(); }'); d = tornata(s, ferma); ok('2 modifiche non salvate' in d and 'le trovi in Altro' in d and s.a.evaluate(COPIE) == ['cestino-uno@example.com'], 'L alla riapertura ci vanno, e si contano una volta (%s)' % d)
    ok('di UNO' not in s.su('due'), 'L niente a DUE'); s.c.close()
@caso
def annullata_lenta(b):
    """Cancellazione annullata mentre il disco non risponde: la finestra ferma si ricaricava dopo 5 s e le modifiche sparivano."""
    s, ferma = due(b, 3600); ferma.evaluate("() => { const v = DB.salva; let n = 0; DB.salva = function (l) { return l.some(r => /di UNO/.test(r.titolo)) && n++ ? new Promise(() => 0) : v.call(DB, l); }; }"); s.a.evaluate("() => { const v = DB.apri; DB.apri = async function () { const r = await v.apply(DB); await new Promise(ok => setTimeout(ok, 2500)); return r; }; }")
    s.a.evaluate(CHIEDI); s.a.evaluate("() => Stato.svuotaLocale(() => false, 'cambio')"); d = tornata(s, ferma); ferma.evaluate('() => Stato.scritto()'); t = ferma.evaluate(DISCO, True); ok('NUOVO di UNO' in t and 'RISCRITTO di UNO' in t and d == '', 'L annullata col disco fermo: alla riapertura sono fra i dati, senza avvisi (%s)' % d); s.c.close()
# Il segno in localStorage arriva prima del messaggio fra finestre, e la scrittura partita prima di saperlo resta in volo %d ms: l'ordine del rosso di WebKit in CI, qui forzato
SEGNO_PRIMA = """{ const d = Object.getOwnPropertyDescriptor(BroadcastChannel.prototype, 'onmessage'); Object.defineProperty(BroadcastChannel.prototype, 'onmessage', { get() { return d.get.call(this); }, set(f) { d.set.call(this, this.name === 'il-mio-calendario' ? e => window.__prima ? setTimeout(() => f(e), 60) : f(e) : f); } }); }"""
VOLO = """() => { const v = IDBObjectStore.prototype.get, g = Storage.prototype.getItem, vecchio = localStorage.getItem('imc-svuotato'); let sa = false; addEventListener('storage', e => { if (e.key === 'imc-svuotato') sa = true; }, true);
  Storage.prototype.getItem = function (k) { return k === 'imc-svuotato' && !sa ? vecchio : g.call(this, k); };
  IDBObjectStore.prototype.get = function (k) { const q = v.call(this, k); if (k !== '~epoca' || this.transaction.mode !== 'readwrite') return q; const t = this, fine = performance.now() + %d, r = {}; let x; q.onsuccess = function giro() { x ??= q.result; if (performance.now() < fine) { v.call(t, 'x').onsuccess = giro; return; } r.result = x; sessionStorage.volo = 1; r.onsuccess?.(); }; return r; }; }"""
def segno_prima(b, cosa):
    def con_ramo(x): x[1].evaluate(RAMO); return x
    nuovo = b.new_context
    def con(*a, **k): c = nuovo(*a, **k); c.add_init_script(SEGNO_PRIMA); return c
    b.new_context = con
    try: return con_ramo(due(b, 7000, cosa))   # 7 s: di là hanno già finito, e la finestra lo scopre a cose fatte
    finally: b.new_context = nuovo
@caso
def volo(b):
    s, ferma = segno_prima(b, SCRIVE[:-1] + " addEventListener('pagehide', () => void Stato.salva({ id: 'tardi', type: 'appunto', updatedAt: 0, titolo: 'TARDI di UNO', testo: '' })); }"); ferma.evaluate(VOLO % 20); entra_due(s); d = tornata(s, ferma)
    ok(ferma.evaluate('() => sessionStorage.volo') == '1', 'M la scrittura è rimasta in volo, ed è finita prima della ricarica'); ok('3 modifiche non salvate' in d and 'le trovi in Altro' in d, 'M in volo e durante la ricarica: si dice quante e dove (%s) %s' % (d, ramo(ferma)))
    [sincro(s, q) for q in (s.a, ferma, s.a)]; ok('di UNO' not in s.su('due') and 'di UNO' not in s.a.evaluate(DISCO, True), 'M niente a DUE'); riprende(s, ferma, 'M', ['dopo', 'vecchio', 'tardi']); ok(not s.errori, 'M nessun errore di pagina %s' % s.errori[:2]); s.c.close()
@caso
def aperto(b):
    """L'appunto aperto, scritto e non ancora salvato, è l'unica modifica: 4 record, perché la riga con « :: » fa anche una flashcard e i suoi due mazzi."""
    s, ferma = segno_prima(b, "{ const t = document.querySelector('.appunto-testo'); t.value = %s; t.dispatchEvent(new Event('input', { bubbles: true })); }" % json.dumps(TESTO)); ferma.evaluate("() => apriAppunto({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: %s, testo: '' })" % json.dumps(TITOLO)); ferma.wait_for_selector('.appunto-testo'); ferma.evaluate(VOLO % 0); entra_due(s); d = tornata(s, ferma)
    ok('4 modifiche non salvate' in d and 'le trovi in Altro' in d, 'M appunto aperto: si dice che cosa e dove (%s) %s' % (d, ramo(ferma))); [sincro(s, q) for q in (s.a, ferma, s.a)]; ok('di UNO' not in s.su('due') and 'riga uno' not in s.a.evaluate(DISCO, True), 'M l’appunto aperto non va a DUE'); riprende(s, ferma, 'M appunto aperto:', ['dopo']); s.c.close()
@caso
def libero(b):
    """Ramo di misura, solo se chiesto: la scrittura resta in volo 20 ms ma l'ordine fra segno e messaggio è quello vero del browser. Non giudica: stampa chi è arrivato primo e che cosa si è perso."""
    if 'libero' not in SOLO: return
    s, ferma = due(b, 7000); ferma.evaluate(RAMO); i = VOLO.index('  Storage.prototype.getItem ='); ferma.evaluate((VOLO[:i] + VOLO[VOLO.index('\n', i) + 1:]) % 20); entra_due(s); d = tornata(s, ferma); q = ramo(ferma)
    primo = min((q.find(x), x) for x in ('SEGNO', 'MESSAGGIO') if x in q)[1] if 'SEGNO' in q or 'MESSAGGIO' in q else 'nessuno'; n = re.search(r'(\d+) modific', d)
    for x in (s.a, ferma, s.a): sincro(s, x)
    print('LIBERO primo %s | avviso: %s%s | cestino %s | %s' % (primo, n[1] if n else 'NIENTE', ', dice dove' if 'trovi in' in d else '', s.a.evaluate(COPIE.replace('c.k', 'c.n')), q[:700])); s.c.close()
@caso
def cancella(b):
    s, ferma = due(b, 4500); s.a.evaluate(CHIEDI); s.a.evaluate("async () => { Drive.logout(); await Privacy.svuotaAccount(); }"); ferma.wait_for_function(RICARICATA, timeout=20000); ha_scritto(ferma, 'B')
    detto = attesa(lambda: ferma.wait_for_function(DETTO, timeout=6000)); ok(detto and '2 modifiche non salvate' in ferma.evaluate(DETTO) and 'Rientra' not in ferma.evaluate(DETTO), 'B si dice che cosa non si è salvato (%s)' % ferma.evaluate(DETTO))
    ok(s.a.evaluate(DISCO, False) == [], 'B sul disco non torna niente (%s)' % s.a.evaluate(DISCO, False)); ok(s.a.evaluate(COPIE) == [], 'B e non resta nessuna copia (%s)' % s.a.evaluate(COPIE)); ok(not s.errori, 'B nessun errore di pagina %s' % s.errori[:2]); s.c.close()
@caso
def avviso_tardi(b):
    s = Caso(b); s.uno_dentro(); altra, s.a = s.a, s.apri(); s.a.evaluate("() => { window.__arrivati = 0; new BroadcastChannel('il-mio-calendario').onmessage = e => { if (e.data.r) __arrivati++; }; }")
    r = s.a.evaluate("async () => { const ep = DB.epoca; Drive.logout(); await Privacy.svuotaAccount(); return ep; }")   # l'avviso, nato prima della cancellazione, arriva adesso
    altra.wait_for_selector('.tabbar'); n = s.a.evaluate('() => __arrivati'); altra.evaluate("ep => { const c = new BroadcastChannel('il-mio-calendario'); c.postMessage({ r: [{ id: 'tardi', type: 'appunto', updatedAt: Date.now(), titolo: 'TARDI di UNO', testo: '' }], ep }); }", r)
    s.a.wait_for_function('n => __arrivati > n', arg=n, timeout=8000); s.a.evaluate("() => Stato.salva({ id: 'mio', type: 'appunto', updatedAt: 0, titolo: 'mio', testo: '' })")   # una scrittura dopo: se lo avesse accettato sarebbe già sul disco
    ok(s.a.evaluate(DISCO, False) == [] and s.a.evaluate("() => !Stato.prendi('tardi') && !!Stato.prendi('mio')"), 'C un avviso di prima della cancellazione non rimette niente (%s)' % s.a.evaluate(DISCO, False)); s.c.close()
@caso
def togliere(b):
    s, ferma = due(b, 7000, "window.__fatto = DB.rimuovi(['comune'])"); r = entra_due(s); s.a.evaluate("() => Stato.salva({ id: 'comune', type: 'appunto', updatedAt: 0, titolo: 'di DUE', testo: '' })"); ok(r[2] == 'due@example.com' and ferma.evaluate('() => 1') == 1, 'D DUE è dentro e ha il suo record')
    ferma.wait_for_function(RICARICATA, timeout=20000); ha_scritto(ferma, 'D', 'fatto'); ok('"comune"' in s.a.evaluate(DISCO, True) and s.a.evaluate("() => !!Stato.prendi('comune')"), 'D la finestra di prima non toglie il record di DUE'); s.c.close()
@caso
def dopo(b):
    s = Caso(b); s.a.evaluate("async () => { await Privacy.svuotaAccount(); }"); d = s.apri(); d.wait_for_function("() => DB.epoca > 0"); ok(d.evaluate('() => DB.epoca') == s.a.evaluate('() => DB.epoca'), 'E stessa epoca nelle due finestre')
    for x, y, i in ((s.a, d, 'da-uno'), (d, s.a, 'da-due')): crea(x, i, i); ok(attesa(lambda: y.wait_for_function('i => !!Stato.prendi(i)', arg=i, timeout=5000)), 'E dopo una cancellazione le finestre si parlano come prima (%s)' % i)
    s.a.evaluate("() => DB.rimuovi(['da-uno'])"); ok(attesa(lambda: d.wait_for_function("() => !Stato.prendi('da-uno')", timeout=5000)) and '"da-uno"' not in d.evaluate(DISCO, True), 'E e togliere un record funziona'); ok('~epoca' not in d.evaluate('() => JSON.stringify(Stato.esportaTutto())') and not s.errori, 'E l’epoca non entra nei dati né nel backup %s' % s.errori[:2]); s.c.close()
@caso
def chiusa(b):
    """La finestra ferma viene chiusa appena si sveglia: resta solo la copia d'emergenza."""
    s, ferma = due(b, 4500, CHIUDE); r = entra_due(s); ok(r[2] == 'due@example.com', 'F entra DUE'); ferma.wait_for_function('() => window.__copia', timeout=20000); c = ferma.evaluate('() => window.__copia'); ha_scritto(ferma, 'F'); ferma.close()
    ok('di UNO' in c, 'F la copia d’emergenza è scritta'); s.a.reload(); s.pronta(s.a); ok(attesa(lambda: s.a.wait_for_function(DETTO, timeout=6000)) and 'Rientra con l’account di prima: le trovi in Altro › Dati e backup › Copie automatiche.' in s.a.evaluate(DETTO), 'F si dice quante e dove (%s)' % s.a.evaluate(DETTO)); sincro(s, s.a)
    ok('di UNO' not in s.su('due') and 'di UNO' not in s.a.evaluate(DISCO, True), 'F niente di UNO a DUE'); ok(s.a.evaluate(COPIE) == ['cestino-uno@example.com'], 'F sono nel cestino di UNO'); ok(not s.errori, 'F nessun errore di pagina %s' % s.errori[:2]); s.c.close()
@caso
def copia_di_prima(b):
    """Copie d'emergenza lasciate dall'app di oggi, senza epoca né firma."""
    METTI = "([id, acc]) => localStorage.setItem('imc-non-salvati', JSON.stringify([{ id, type: 'appunto', updatedAt: Date.now(), titolo: 'SENZA FIRMA di UNO', testo: '', ...(acc ? { acc } : {}) }]))"
    s = Caso(b); s.a.evaluate(METTI, ['g0', '']); s.a.reload(); s.pronta(s.a); ok(s.a.evaluate("() => !!Stato.prendi('g0')"), 'G mai entrato con Google: rientra')
    s.uno_dentro()
    for i, acc in (('g1', 'uno@example.com'), ('g2', '')): s.a.evaluate(METTI, [i, acc]); s.a.reload(); s.pronta(s.a); ok(attesa(lambda: s.a.wait_for_function('i => !!Stato.prendi(i)', arg=i, timeout=5000)) and s.a.evaluate(DETTO) == '', 'G account unico (%s): rientra, senza avvisi' % (acc or 'voce senza account'))
    s.a.wait_for_function('() => !' + COPIA_EM); sincro(s, s.a); ok('g1' in s.su('uno') and 'g2' in s.su('uno') and '~di' not in s.su('uno'), 'G e arriva sul suo Drive, senza firma')
    s.a.evaluate('() => Drive.logout()'); s.entra('due'); s.a.evaluate(METTI, ['g3', 'uno@example.com']); s.a.reload(); s.pronta(s.a); sincro(s, s.a)
    ok('di UNO' not in s.su('due') and s.a.evaluate("() => !Stato.prendi('g3')"), 'G account cambiato: DUE non la vede'); ok(attesa(lambda: s.a.wait_for_function(DETTO, timeout=6000)) and 'la trovi in Altro' in s.a.evaluate(DETTO) and s.a.evaluate(COPIE) == ['cestino-uno@example.com'], 'G si dice dov’è, ed è nel cestino di UNO (%s)' % s.a.evaluate(DETTO)); ok(not s.errori, 'G nessun errore %s' % s.errori[:2]); s.c.close()
@caso
def bordo(b):
    """La finestra ferma si sveglia fra l'ultima rilettura del disco e lo svuotamento: scriveva davvero, e poi si cancellava senza dirlo. E se la cancellazione si annulla non si perde niente."""
    s, ferma = due(b, 3600); s.a.evaluate("() => { const v = DB.svuota; DB.svuota = async function (...a) { await new Promise(r => setTimeout(r, 1500)); return v.apply(DB, a); }; }"); r = entra_due(s); ok(r[2] == 'due@example.com', 'H entra DUE')
    ferma.wait_for_function(RICARICATA, timeout=20000); s.pronta(ferma); ha_scritto(ferma, 'H'); ok(attesa(lambda: ferma.wait_for_function(DETTO, timeout=6000)) and '2 modifiche' in ferma.evaluate(DETTO), 'H scritte troppo tardi: si dice (%s)' % ferma.evaluate(DETTO)); sincro(s, ferma); ok('di UNO' not in s.su('due') and s.a.evaluate(COPIE) == ['cestino-uno@example.com'], 'H e sono nel cestino di UNO, non da DUE'); s.c.close()
    s, ferma = due(b, 3600); s.a.evaluate("() => { const v = DB.apri; DB.apri = async function () { const r = await v.apply(DB); await new Promise(ok => setTimeout(ok, 2500)); return r; }; }"); s.a.evaluate(CHIEDI); no = s.a.evaluate("() => Stato.svuotaLocale(() => false, 'cambio')")
    ferma.wait_for_function(RICARICATA, timeout=20000); s.pronta(ferma); ha_scritto(ferma, 'H annullata:'); t = ferma.evaluate(DISCO, True); ok(not no and 'NUOVO di UNO' in t and 'RISCRITTO di UNO' in t and ferma.evaluate(DETTO) == '' and ferma.evaluate('() => DB.epoca') == 0, 'H cancellazione annullata: le modifiche restano, nessun avviso, epoca di prima'); ok(not s.errori, 'H nessun errore di pagina %s' % s.errori[:2]); s.c.close()
@caso
def archivio_ridotto(b):
    """26/12: dopo una cancellazione chi stava in localStorage non sapeva l'epoca: ogni avviso, nei due versi, era scartato fino alla ricarica (6 su 6)."""
    s = Caso(b); s.a.evaluate("async () => { await Privacy.svuotaAccount(); }"); s.a.reload(); s.pronta(s.a); q = s.c.new_page()
    q.add_init_script("{ const o = indexedDB.open.bind(indexedDB); indexedDB.open = (n, ...a) => { if (n !== 'il-mio-calendario') return o(n, ...a); const r = { error: new DOMException('rotto', 'UnknownError') }; setTimeout(() => r.onerror?.(new Event('error')), 5); return r; }; }")
    q.goto(base + 'index.html'); s.pronta(q); ok(q.evaluate('() => DB.modo') == 'ls' and s.a.evaluate('() => DB.epoca') > 0, 'I una finestra in archivio ridotto, e c’è già stata una cancellazione'); ok(q.evaluate('() => DB.epoca') == s.a.evaluate('() => DB.epoca'), 'I sanno la stessa epoca')
    for x, y, i in ((q, s.a, 'da-ridotta'), (s.a, q, 'da-normale')): crea(x, i, i); ok(attesa(lambda: y.wait_for_function('i => !!Stato.prendi(i)', arg=i, timeout=5000)), 'I l’altra finestra la vede subito (%s)' % i)
    s.a.evaluate('() => Stato.scritto()'); ok('"da-ridotta"' in s.a.evaluate(DISCO, True), 'I e quella normale la mette nell’archivio'); s.c.close()

with sync_playwright() as p:
    b = p.chromium.launch()
    for n, f in CASI.items():
        if SOLO and n not in SOLO: continue
        try: f(b)
        except Exception as e: ok(False, n + ' si è interrotto: ' + str(e)[:900].replace('\n', ' '))
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
