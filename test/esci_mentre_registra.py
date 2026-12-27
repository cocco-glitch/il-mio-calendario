"""27/12/2026 (R54, trovato da A): una lezione che si registra in un'altra finestra mentre qui si esce cancellando, o si cambia account.
Il controllo guardava i blocchi salvati: il primo arriva dopo 10 s, e una lezione cominciata mentre l'uscita aspettava Drive si riduceva al primo pezzo già copiato.
- A registra da meno di 10 s: «Esci e cancella» e il cambio di account si fermano e lo dicono; la lezione continua ed è salvata intera.
- B la lezione comincia mentre l'uscita aspetta Drive, o con la domanda di «Cancella i dati» aperta: come A.
- C la lezione comincia a cancellazione già partita: non si registra, e si dice. Prima sembrava registrare e non restava niente.
- D la finestra che registrava si è chiusa: l'uscita non resta bloccata.
- E «Scollega questo dispositivo» chiesto da un altro: aspetta la lezione (già in corso, o cominciata subito prima di cancellare) e poi scollega.
- F l'archivio rifiuta l'audio (finestra privata di Safari): l'app lo dice subito, e dopo «Fine» l'audio resta in memoria e non si spaccia per salvato.
Due finestre dello stesso browser, microfono finto di Chromium, due Drive finti. Su WebKit (Fumo WebKit) o con «finto» il registratore è finto
in pagina: lì il microfono di prova non esiste, e ciò che conta è che una finestra legga i lucchetti dell'altra. Le finestre temporanee di WebKit (`new_context`, come la navigazione privata) rifiutano i Blob in IndexedDB («Error preparing Blob/File
data»): lì niente registrazione si salva, quindi A–E usano una cartella vera, e F proprio quella temporanea."""
import os, sys, tempfile
from comune_account import sync_playwright, ok, err, srv, Caso, attesa, FERMO
APRI = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { const M = window.MediaRecorder; window.MediaRecorder = class extends M { constructor(...a) { super(...a); window.__r = this; } };
  lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}); })"""
FINTO = os.environ.get('IMC_BROWSER') == 'webkit' or 'finto' in sys.argv
MIC = """(() => { const t = Object.assign(new EventTarget(), { stop() {} }), s = { getTracks: () => [t], getAudioTracks: () => [t] };
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => s } });
  window.MediaRecorder = class { static isTypeSupported() { return true; } constructor(_, o) { this.state = 'inactive'; this.mimeType = o?.mimeType || 'audio/mp4'; } start() { this.state = 'recording'; }
    requestData() { setTimeout(() => this.ondataavailable?.({ data: new Blob(['voce'], { type: this.mimeType }) }), 0); } pause() { this.state = 'paused'; } resume() { this.state = 'recording'; }
    stop() { this.state = 'inactive'; this.requestData(); setTimeout(() => this.onstop?.(), 5); } }; })()"""
VIVA = "() => typeof __r !== 'undefined' && __r.state === 'recording' && !!document.querySelector('.audio-pillola.registra')"
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.dataset.testo).join(' | ')"
FRASE = 'Una lezione audio è ancora in corso'
ESCI = "() => { window.__esce = 1; void Privacy.esci(true).finally(() => { window.__esce = 0; }); }"
def libero(q): q.evaluate("async () => { for (let i = 0; i < 200; i++) { if (!(await navigator.locks.query()).held.some(x => x.name.startsWith('imc-reg-'))) return; await new Promise(k => setTimeout(k, 25)); } throw Error('lucchetto ancora preso dopo 5 s'); }")   # la pillola sparisce un attimo prima del lucchetto
def bottone(q): q.evaluate(APRI); q.get_by_role('button', name='Registra ora').click()
def registra(q): bottone(q); q.wait_for_function(VIVA)
def caso(b, **x):
    s = Caso(b); s.c.add_init_script(MIC) if FINTO else s.c.grant_permissions(['microphone']); s.uno_dentro(); d = s.apri(); d.wait_for_function("() => Stato.prendi('vecchio')")
    for _ in range(6):   # con una modifica in sospeso il cambio di account si ferma per quella, e il rosso non si vede (A)
        if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: break
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    return s, d
SALVA = """async () => { for (let i = 0; i < 100; i++) { __r.requestData(); const l = await new Promise(async ok => { const q = (await dbAudio()).transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => ok(q.result); }); if (l.some(m => m.n > 0)) return l.length; await new Promise(k => setTimeout(k, 50)); } return 0; }"""
def restano(s, d, t, come):
    """La cancellazione non è avvenuta, si è detto perché, e la lezione arriva intera nell'archivio."""
    detto = attesa(lambda: s.a.wait_for_function("f => (document.querySelector('#avvisi')?.textContent || '').includes(f) || (Drive.stato.messaggio || '').includes(f)", arg=FRASE, timeout=20000))
    ok(detto, t + ', %s: si ferma e lo dice (%s)' % (come, (s.a.evaluate(AVVISI) + ' / ' + s.a.evaluate('() => Drive.stato.messaggio'))[:160]))
    ok(attesa(lambda: d.wait_for_function(VIVA, timeout=3000)), t + ', %s: la lezione continua' % come)
    ok(s.a.evaluate("() => !!Stato.prendi('vecchio')"), t + ', %s: niente cancellato' % come)
    try: n = d.evaluate(SALVA)
    except Exception as e: n = str(e)[:60]
    ok(n == 1, t + ', %s: la lezione è nell’archivio (%s)' % (come, n)); ok(not s.errori, t + ', %s: nessun errore di pagina %s' % (come, s.errori[:1])); s.c.close()

WK = os.environ.get('IMC_BROWSER') == 'webkit'
class Vero:
    """Un browser con la sua cartella su disco a ogni caso, come quello di chi studia."""
    def __init__(s, m): s.m = m
    def new_context(s, **k): return s.m.launch_persistent_context(tempfile.mkdtemp(), **k)
    def close(s): pass
RIFIUTA = """(() => { const v = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (x, ...k) { if (x instanceof Blob) throw new DOMException('Error preparing Blob/File data to be stored in object store', 'UnknownError'); return v.call(this, x, ...k); }; })()"""
with sync_playwright() as p:
    b = Vero(p.webkit if WK else p.chromium) if FINTO else p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    s, d = caso(b); registra(d); s.a.evaluate(ESCI); restano(s, d, 'A registra da meno di 10 s', '«Esci e cancella»')
    s, d = caso(b); registra(d); s.a.evaluate("() => { Drive.logout(); __chi = sessionStorage.chi = 'due'; Drive.login(); }"); restano(s, d, 'A registra da meno di 10 s', 'cambio di account')

    s, d = caso(b)   # l'uscita aspetta Drive finché la lezione non è cominciata
    s.a.evaluate("() => { const v = Drive.sincronizza; window.__via = new Promise(k => { window.__lascia = k; }); Drive.sincronizza = async (...a) => { window.__aspetta = 1; await __via; return v(...a); }; Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'x', testo: '' }); }")
    s.a.evaluate(ESCI); s.a.wait_for_function('() => window.__aspetta'); registra(d)
    d.evaluate(SALVA); s.a.evaluate('() => __lascia()')   # col primo pezzo già in archivio: si dice della lezione in corso, non «1 registrazione audio» (col sì si buttava)
    restano(s, d, 'B comincia mentre l’uscita aspetta Drive', '«Esci e cancella»')

    s, d = caso(b)   # «Cancella i dati»: la lezione comincia mentre la domanda è aperta
    s.a.evaluate("() => { void caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.cancellaQui()); }"); via = s.a.get_by_role('button', name='Cancella i dati', exact=True); via.wait_for(); registra(d); via.click(); restano(s, d, 'B comincia mentre la domanda è aperta', '«Cancella i dati»')

    s, d = caso(b)   # a cancellazione partita, ferma prima dello svuotamento
    s.a.evaluate("() => { const v = Stato.svuotaLocale; window.__via = new Promise(k => { window.__lascia = k; }); Stato.svuotaLocale = async function (...a) { window.__cancella = 1; await __via; return v.apply(this, a); }; }")
    s.a.evaluate(ESCI); s.a.wait_for_function('() => window.__cancella'); bottone(d)
    ok(attesa(lambda: d.wait_for_function("() => /cancellando i dati/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=5000)), 'C a cancellazione partita: lo dice (%s)' % d.evaluate(AVVISI)[:90])
    ok(not d.locator('.audio-pillola').count(), 'C a cancellazione partita: nessuna pillola che finge di registrare')
    s.a.evaluate('() => __lascia()'); fatta = attesa(lambda: s.a.wait_for_function("() => typeof Stato !== 'undefined' && !window.__cancella && !!document.querySelector('.tabbar') && !Stato.prendi('vecchio')", timeout=20000))
    # quale delle quattro manca (D, 27/12): «dati ancora qui» era un difetto vero (R73), non lentezza
    COME = "() => [typeof Stato === 'undefined' && 'app non partita', !!window.__cancella && 'mai ricaricata', !document.querySelector('.tabbar') && 'barra assente', typeof Stato !== 'undefined' && !!Stato.prendi('vecchio') && 'dati ancora qui', typeof Drive !== 'undefined' && 'account: ' + (Drive.stato.email || 'nessuno')].filter(Boolean).join(', ')"
    ok(fatta, 'C la cancellazione finisce (%s; altra finestra: %s)' % (s.a.evaluate(COME), d.evaluate(COME))); s.c.close()

    # un pezzo è già salvato e la copia su Drive è spenta: l'uscita chiede di quella registrazione, e con il sì finisce
    s, d = caso(b); registra(d); d.evaluate(SALVA); d.close(); libero(s.a); s.a.evaluate('() => { imp().audioSuDrive = false; }'); s.a.evaluate(ESCI); FATTO = "() => typeof Stato !== 'undefined' && !window.__esce && !!document.querySelector('.tabbar') && !Stato.prendi('vecchio')"
    si = s.a.get_by_role('button', name='Esci e cancellale'); ok(attesa(lambda: si.wait_for(timeout=20000)), 'D finestra chiusa mentre registrava: l’uscita non resta bloccata, e chiede della registrazione salvata'); si.click()
    ok(attesa(lambda: s.a.wait_for_function(FATTO, timeout=20000)), 'D finestra chiusa mentre registrava: l’uscita va fino in fondo'); s.c.close()

    SCOLLEGA = "() => { const d = Stato.rec.get(Privacy.idDispositivo()); void Stato.salva({ ...d, revocato: true }).then(() => Drive.sincronizza(false)); }"
    ASPETTA = "() => (Drive.stato.messaggio || '').includes('la registrazione in corso')"
    VIA = "() => !Stato.prendi('vecchio') && !Drive.stato.email"
    for quando in ('già in corso', 'cominciata subito prima di cancellare'):
        s, d = caso(b); t = 'E «Scollega», lezione ' + quando; s.a.evaluate('() => Privacy.dispositivo()'); d.evaluate('() => { Privacy.scollegato = () => false; }')   # se no anche questa finestra si scollega da sé, prima di registrare
        if quando == 'già in corso': registra(d); s.a.evaluate(SCOLLEGA)
        else:
            s.a.evaluate("async () => { await Privacy.conAltrui(); const v = Privacy.svuotaAccount; window.__via = new Promise(k => { window.__lascia = k; }); Privacy.svuotaAccount = async (...a) => { window.__cancella = 1; await __via; return v(...a); }; }")
            s.a.evaluate(SCOLLEGA); s.a.wait_for_function('() => window.__cancella'); registra(d); s.a.evaluate('() => __lascia()')
        ok(attesa(lambda: s.a.wait_for_function(ASPETTA, timeout=20000)), t + ': aspetta e lo dice (%s)' % s.a.evaluate('() => Drive.stato.messaggio')[:90])
        ok(s.a.evaluate("() => !!Stato.prendi('vecchio')") and attesa(lambda: d.wait_for_function(VIVA, timeout=3000)), t + ': niente cancellato, la lezione continua')
        if attesa(lambda: d.get_by_role('button', name='Annulla la registrazione').click(timeout=5000)): d.get_by_role('button', name="Annulla e butta l'audio").click(); d.wait_for_function("() => !document.querySelector('.audio-pillola')")
        libero(s.a); s.a.evaluate('() => { void Drive.sincronizza(false); }'); ok(attesa(lambda: s.a.wait_for_function(VIA, timeout=20000)), t + ': finita la lezione, si scollega (%s)' % s.a.evaluate('() => Drive.stato.sync + " " + Drive.stato.messaggio')[:120]); ok(not s.errori, t + ': nessun errore di pagina %s' % s.errori[:1]); s.c.close()
    b.close()
    # F: su WebKit rifiuta davvero la finestra temporanea; altrove lo stesso errore è messo a mano
    t = 'F l’archivio rifiuta l’audio'; b = p.chromium.launch(args=[] if FINTO else ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']); s, d = caso(b)
    if not WK: d.evaluate(RIFIUTA)
    registra(d); d.evaluate('() => { const v = __r.ondataavailable; window.__byte = 0; __r.ondataavailable = e => { __byte += e.data.size; return v.call(__r, e); }; }')
    ok(attesa(lambda: d.wait_for_function("() => { if (!__byte) __r.requestData(); return [...document.querySelectorAll('#avvisi .avviso')].some(x => (x.dataset.testo || '').includes('Non riesco a salvare l\\'audio su questo dispositivo')); }", polling=100, timeout=9000)), t + ': lo dice subito (%s)' % d.evaluate(AVVISI)[-110:])
    ok(d.evaluate(VIVA), t + ': la lezione continua'); d.get_by_role('button', name='Fine e trascrivi').click()
    MEM = "() => { const x = document.querySelector('.audio-pillola.errore')?.textContent || ''; return x.includes('solo in memoria') && x.includes('Scarica'); }"
    ok(attesa(lambda: d.wait_for_function(MEM, timeout=30000)), t + ': dopo «Fine» dice che è solo in memoria, e si può scaricare'); ok('resta salvato' not in d.evaluate("() => document.querySelector('.audio-pillola')?.textContent || ''"), t + ': non si spaccia per salvato')
    with d.expect_download(timeout=10000) as giu: d.locator('.audio-pillola').get_by_role('button', name='Scarica', exact=True).click()
    f = open(giu.value.path(), 'rb').read(); n = d.evaluate('() => __byte'); ok(len(f) == n > 0, t + ': l’audio scaricato è intero (%d byte su %d)' % (len(f), n)); s.c.close(); b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); sys.exit(1 if err else 0)
