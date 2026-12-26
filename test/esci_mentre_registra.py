"""27/12/2026 (R54, trovato da A): una lezione che si registra in un'altra finestra mentre qui si esce cancellando, o si cambia account.
Il controllo guardava i blocchi salvati: il primo arriva dopo 10 s, e una lezione cominciata mentre l'uscita aspettava Drive si riduceva al primo pezzo già copiato.
- A registra da meno di 10 s: «Esci e cancella» e il cambio di account si fermano e lo dicono; la lezione continua ed è salvata intera.
- B la lezione comincia mentre l'uscita aspetta Drive, o con la domanda di «Cancella i dati» aperta: come A.
- C la lezione comincia a cancellazione già partita: non si registra, e si dice. Prima sembrava registrare e non restava niente.
- D la finestra che registrava si è chiusa: l'uscita non resta bloccata.
Due finestre dello stesso browser, microfono finto di Chromium, due Drive finti."""
import sys
from comune_account import sync_playwright, ok, err, srv, Caso, attesa, FERMO
APRI = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { const M = window.MediaRecorder; window.MediaRecorder = class extends M { constructor(...a) { super(...a); window.__r = this; } };
  lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}); })"""
VIVA = "() => typeof __r !== 'undefined' && __r.state === 'recording' && !!document.querySelector('.audio-pillola.registra')"
AVVISI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.dataset.testo).join(' | ')"
FRASE = 'Una lezione audio è ancora in corso'
ESCI = "() => { window.__esce = 1; void Privacy.esci(true).finally(() => { window.__esce = 0; }); }"
def bottone(q): q.evaluate(APRI); q.get_by_role('button', name='Registra ora').click()
def registra(q): bottone(q); q.wait_for_function(VIVA)
def caso(b, **x):
    s = Caso(b); s.c.grant_permissions(['microphone']); s.uno_dentro(); d = s.apri(); d.wait_for_function("() => Stato.prendi('vecchio')")
    for _ in range(6):   # con una modifica in sospeso il cambio di account si ferma per quella, e il rosso non si vede (A)
        if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: break
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    return s, d
def restano(s, d, t, come):
    """La cancellazione non è avvenuta, si è detto perché, e la lezione arriva intera nell'archivio."""
    detto = attesa(lambda: s.a.wait_for_function("f => (document.querySelector('#avvisi')?.textContent || '').includes(f) || (Drive.stato.messaggio || '').includes(f)", arg=FRASE, timeout=20000))
    ok(detto, t + ', %s: si ferma e lo dice (%s)' % (come, (s.a.evaluate(AVVISI) + ' / ' + s.a.evaluate('() => Drive.stato.messaggio'))[:160]))
    ok(attesa(lambda: d.wait_for_function(VIVA, timeout=3000)), t + ', %s: la lezione continua' % come)
    ok(s.a.evaluate("() => !!Stato.prendi('vecchio')"), t + ', %s: niente cancellato' % come)
    try: n = d.evaluate("""async () => { for (let i = 0; i < 100; i++) { __r.requestData(); const l = await new Promise(async ok => { const q = (await dbAudio()).transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => ok(q.result); }); if (l.some(m => m.n > 0)) return l.length; await new Promise(k => setTimeout(k, 50)); } return 0; }""")
    except Exception as e: n = str(e)[:60]
    ok(n == 1, t + ', %s: la lezione è nell’archivio (%s)' % (come, n)); ok(not s.errori, t + ', %s: nessun errore di pagina %s' % (come, s.errori[:1])); s.c.close()

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])
    s, d = caso(b); registra(d); s.a.evaluate(ESCI); restano(s, d, 'A registra da meno di 10 s', '«Esci e cancella»')
    s, d = caso(b); registra(d); s.a.evaluate("() => { Drive.logout(); __chi = sessionStorage.chi = 'due'; Drive.login(); }"); restano(s, d, 'A registra da meno di 10 s', 'cambio di account')

    s, d = caso(b)   # l'uscita aspetta Drive finché la lezione non è cominciata
    s.a.evaluate("() => { const v = Drive.sincronizza; window.__via = new Promise(k => { window.__lascia = k; }); Drive.sincronizza = async (...a) => { window.__aspetta = 1; await __via; return v(...a); }; Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'x', testo: '' }); }")
    s.a.evaluate(ESCI); s.a.wait_for_function('() => window.__aspetta'); registra(d); s.a.evaluate('() => __lascia()'); restano(s, d, 'B comincia mentre l’uscita aspetta Drive', '«Esci e cancella»')

    s, d = caso(b)   # «Cancella i dati»: la lezione comincia mentre la domanda è aperta
    s.a.evaluate("() => { void caricaChunk('backup.js', () => typeof Backup !== 'undefined').then(() => Backup.cancellaQui()); }"); via = s.a.get_by_role('button', name='Cancella i dati', exact=True); via.wait_for(); registra(d); via.click(); restano(s, d, 'B comincia mentre la domanda è aperta', '«Cancella i dati»')

    s, d = caso(b)   # a cancellazione partita, ferma prima dello svuotamento
    s.a.evaluate("() => { const v = Stato.svuotaLocale; window.__via = new Promise(k => { window.__lascia = k; }); Stato.svuotaLocale = async function (...a) { window.__cancella = 1; await __via; return v.apply(this, a); }; }")
    s.a.evaluate(ESCI); s.a.wait_for_function('() => window.__cancella'); bottone(d)
    ok(attesa(lambda: d.wait_for_function("() => /cancellando i dati/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=5000)), 'C a cancellazione partita: lo dice (%s)' % d.evaluate(AVVISI)[:90])
    ok(not d.locator('.audio-pillola').count(), 'C a cancellazione partita: nessuna pillola che finge di registrare')
    s.a.evaluate('() => __lascia()'); ok(attesa(lambda: s.a.wait_for_function("() => typeof Stato !== 'undefined' && !window.__cancella && !!document.querySelector('.tabbar') && !Stato.prendi('vecchio')", timeout=20000)), 'C la cancellazione finisce'); s.c.close()

    s, d = caso(b); registra(d); d.close(); s.a.wait_for_function("() => { navigator.locks.query().then(q => { window.__l = q.held.map(x => x.name); }); return window.__l && !__l.some(n => n.startsWith('imc-reg-')); }"); s.a.evaluate(ESCI)
    ok(attesa(lambda: s.a.wait_for_function("() => typeof Stato !== 'undefined' && !window.__esce && !!document.querySelector('.tabbar') && !Stato.prendi('vecchio')", timeout=20000)), 'D finestra chiusa mentre registrava: l’uscita va fino in fondo'); s.c.close()
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d FALLITI' % len(err)); sys.exit(1 if err else 0)
