"""R73 (27/12, dal rosso di WebKit su esci_mentre_registra): l'account cambia in una finestra e un'altra ha ancora in memoria quello di prima. Riscaricava i dati di UNO appena cancellati; con DUE
entrato nel frattempo lo toglieva dal dispositivo, o ciò che DUE scriveva finiva nel Drive di UNO e spariva da lui. Google e Drive finti, tempi allungati apposta. Uso: account_altrove.py [caso]
- A «Esci e cancella» con la seconda finestra che si ricarica a metà: i dati non tornano, né subito né riaprendo l'app.
- B la cancellazione è già finita quando la seconda finestra si apre (il segno KVIA non c'è più): si ricarica da sola e resta fuori.
- C UNO esce, DUE entra e scrive; poi si sveglia la seconda finestra: DUE resta, ognuno ha solo le sue cose nel suo Drive.
- D ricaricare una finestra senza che nessuno sia uscito non scollega nessuno, e non ricarica due volte.
- E c'è qualcosa da perdere (testo, audio solo in memoria, modifica non scritta): niente ricarica e niente Drive; appena si è liberi si ricarica.
- F «Esci soltanto» con un testo aperto di là: il testo si salva qui, e non parte per Drive.
- G ciò che si scrive nella finestra di UNO resta firmato UNO, anche con DUE su disco; chi usa l'app senza Google non se ne accorge.
- H una finestra aperta quando non c'era nessuno, e DUE entra nell'altra: lei non fa entrare UNO al suo posto.
- I UNO esce e rientra di là mentre qui c'è un testo aperto: ferma fino alla ricarica, poi arriva tutto.
- L l'account non si legge (Safari): «non lo so», quella volta non si fa niente.
- M una modifica non salvata in una finestra bloccata mentre di là entra DUE: va nel cestino di UNO. N «Esci soltanto» mentre qui si aspetta Google. O dove localStorage è vietato si entra lo stesso.
- P foto e audio in coda, richieste nate prima del cambio, firma dei record e chat: niente parte, niente passa a un altro.
- Q i bordi: la chiave sparita, un appunto scritto mentre UNO esce e rientra, «Collega» da una finestra senza nessuno.
- R registrazione, pausa, trascrizione, quiz e simulazione veri: mai interrotti; finiti, ci si ricarica."""
import os, sys, json, tempfile
from comune_account import sync_playwright, ok, err, srv, base, Caso, attesa, FERMO
from comune import attendi_async
from drive_finto import crea
WK = os.environ.get('IMC_BROWSER') == 'webkit'; SOLO = sys.argv[1] if len(sys.argv) > 1 else ''
class Vero:   # WebKit rifiuta i Blob nelle finestre temporanee: una cartella vera, come in esci_mentre_registra.py
    def __init__(s, m): s.m = m
    def new_context(s, **k): return s.m.launch_persistent_context(tempfile.mkdtemp(), **k)
LENTA = "() => { const v = Allegati.svuota; Allegati.svuota = async (...x) => { await new Promise(k => setTimeout(k, 1200)); return v(...x); }; }"
ESCI = "() => { window.__esce = 1; void Privacy.esci(true).finally(() => { window.__esce = 0; }); }"
DETTI = "() => window.__detti"
FRASI = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).filter(x => /account è cambiato/.test(x))"
INTERA = 'L’account è cambiato in un’altra finestra: ciò che scrivi qui resta solo su questo dispositivo.'
CONTA = "window.__detti = 0; addEventListener('DOMContentLoaded', () => new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(x => { if (/account è cambiato in un.altra finestra/.test(x.textContent)) window.__detti++; }))).observe(document.body, { childList: true, subtree: true })); sessionStorage.aperture = +(sessionStorage.aperture || 0) + 1;"
CHIUSO = "(() => { const v = window.__drv; window.__drv = async (...a) => { while (localStorage.getItem('prova-chiuso')) await new Promise(k => setTimeout(k, 30)); return v(...a); }; })();"   # la rete della seconda finestra aspetta
QUI = """() => ({ stato: typeof Stato !== 'undefined', barra: !!document.querySelector('.tabbar'), esce: !!window.__esce, vecchio: typeof Stato !== 'undefined' && !!Stato.prendi('vecchio'), nuovo: typeof Stato !== 'undefined' && !!Stato.prendi('nuovodue'),
  memoria: typeof Drive !== 'undefined' && Drive.stato.email, sync: typeof Drive !== 'undefined' && Drive.stato.sync, disco: localStorage.getItem('imc-email'), acc: localStorage.getItem('imc-accLocale'), altrove: typeof Drive !== 'undefined' && Drive.altrove?.(), segno: localStorage.getItem('imc-svuota'), aperture: sessionStorage.aperture })"""
def qui(q):
    try: return q.evaluate(QUI)
    except Exception as e: return {'pagina': str(e)[:80]}
CESTINI = "() => new Promise(ok => { const r = indexedDB.open('imc-copie'); r.onsuccess = () => { const d = r.result; if (!d.objectStoreNames.length) { d.close(); return ok([]); } const g = d.transaction('copie').objectStore('copie').getAll(); g.onsuccess = () => { d.close(); ok(g.result.filter(c => c.tipo === 'cestino').map(c => c.k)); }; }; })"
CODE = """async () => { const io = Drive.stato.email; await Allegati.metti('data:image/png;base64,' + btoa('foto'.repeat(40))); await caricaChunk('lezioni-audio.js', () => typeof dbAudio !== 'undefined');
  const db = await dbAudio(); await new Promise(ok => { const t = db.transaction(['reg', 'pezzi'], 'readwrite'); t.objectStore('pezzi').put(new Blob(['suono'], { type: 'audio/mp4' }), 'r1|000000'); t.objectStore('reg').put({ id: 'r1', nome: 'Lezione', tipo: 'audio/mp4', n: 1, quando: new Date().toISOString() }, 'r1'); t.oncomplete = () => { db.close(); ok(); }; });
  if (typeof ChatWind === 'undefined') await caricaChunk('rami.js', () => typeof Rami !== 'undefined').then(() => caricaChunk('rami-voci.js', () => typeof RamiGiorno !== 'undefined')).then(() => caricaChunk('wind-rami.js', () => typeof ChatWind !== 'undefined')).catch(() => 0); }"""
PROVA_CODE = """async () => { const no = [], prova = async f => { try { await f(); no.push('PASSATA'); } catch (e) { no.push(e.message); } };
  await Allegati.caricaInAttesa().catch(() => 0); await Privacy.conProteggi(); await Proteggi.caricaAudio('r1').catch(() => 0); window.__D ? await prova(() => __D.sottocartella('Allegati')) : no.push('non nata'); await prova(() => Drive.firma('https://www.googleapis.com/drive/v3/about')); await prova(() => Drive.per().elencaTutti('x'));
  await Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'DOPO di UNO', testo: '' }); const db = await dbAudio(), audio = await new Promise(ok => { const q = db.transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => { db.close(); ok(q.result.map(m => [m.id, m.drive || 'non caricata'])); }; });
  let chat = null; if (typeof ChatWind !== 'undefined') { await ChatWind.salva({ id: '', quando: 0, fin: 0, m: [{ role: 'user', content: 'CHAT di UNO' }, { role: 'assistant', content: 'ok' }] }); chat = await new Promise(ok => { const q = indexedDB.open('imc-chat'); q.onsuccess = () => { const b = q.result; if (!b.objectStoreNames.length) { b.close(); return ok([]); } const g = b.transaction('chat').objectStore('chat').getAll(); g.onsuccess = () => { b.close(); ok(g.result.map(c => JSON.stringify(c))); }; }; }); }
  return { foto: Allegati.attesa().length, audio, no, acc: Stato.prendi('dopo').acc, chat }; }"""
TOCCO = "() => { document.querySelector('.tabbar').dispatchEvent(new MouseEvent('click', { bubbles: true })); void Drive.sincronizza(false); }"
LEZIONE = """() => caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => { const M = window.MediaRecorder; window.MediaRecorder = class extends M { constructor(...a) { super(...a); window.__r = this; } }; lezioneAudio({ titolo: '', step: '', testo: '' }, () => {}); })"""
QUIZ = """async lim => { const s = { id: 'sk1', titolo: 'Prova' }, d = i => ({ id: 'q' + i, sk: 'sk1', t: 'mcq', lv: 'Sbarramento', q: 'Domanda ' + i + '?', o: ['10', '20', '30', '40', '50'], e: 'Dieci.' });
  await QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'cp', titolo: 'P', k: 1, n: 3 }, () => [d(1), d(2), d(3)], { occh: 'Prova', titolo: 'Quiz in corso', modo: lim ? 'esame' : 'studio', statiche: true, ...(lim ? { limite: Date.now() + lim, tempo: lim / 60000, minuti: lim / 60000, simulazione: true } : {}) }); }"""
def qui_vietato(q): return q.evaluate('() => [Drive.stato.email, Drive.stato.sync, Drive.altrove()]')
def fuori(q): return attesa(lambda: q.wait_for_function("() => typeof Drive !== 'undefined' && !window.__esce && !!document.querySelector('.tabbar') && !Drive.stato.email", timeout=20000))
def chiudi_fogli(q): q.evaluate("() => document.querySelectorAll('dialog[open]').forEach(x => { x.close(); x.remove(); })")
def coppia(b, chiuso=False):
    s = Caso(b); s.uno_dentro(); d = s.c.new_page(); d.on('pageerror', lambda e: s.errori.append(str(e))); d.add_init_script(CONTA + (CHIUSO if chiuso else '')); d.goto(base + 'index.html'); s.pronta(d); d.wait_for_function("() => Stato.prendi('vecchio')")
    d.wait_for_function(FERMO, timeout=20000)
    for _ in range(6):
        if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: break
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    return s, d
def calma(q, ancora=3):
    try: q.evaluate("async () => { for (let i = 0; i < 20; i++) { await new Promise(k => setTimeout(k, 100)); if (typeof Drive !== 'undefined' && Drive.stato.sync === 'incorso') i = 0; } }")   # 2 s di fila senza sincronie
    except Exception:   # si è ricaricata nel mezzo
        if ancora: q.wait_for_load_state(); calma(q, ancora - 1)
def provato(q):
    """La finestra prova davvero a sincronizzare e finisce."""
    try: s_ = q.evaluate("async () => { await Drive.sincronizza(false); return 1; }")
    except Exception: s_ = 0   # si è ricaricata nel mezzo
    return s_
with sync_playwright() as p:
    b = Vero(p.webkit) if WK else p.chromium.launch()
    if SOLO in ('', 'A'):
        s, d = coppia(b); s.a.evaluate(LENTA); n = s.a.evaluate('() => performance.timeOrigin'); s.a.evaluate(ESCI); s.a.wait_for_function('n => performance.timeOrigin !== n', arg=n, timeout=20000)
        ok(fuori(s.a) and fuori(d), 'A le due finestre tornano, senza account (%s / %s)' % (qui(s.a), qui(d)))
        for q in (d, s.a): calma(q); ok(not qui(q).get('vecchio', True), 'A i dati cancellati non tornano (%s)' % qui(q))
        s.a.close(); d.close(); r = s.apri(); calma(r); x = qui(r); ok(not x.get('vecchio', True) and not x.get('memoria'), 'A riaperta l’app: niente di UNO, nessuno collegato (%s)' % x); ok(not s.errori, 'A nessun errore di pagina %s' % s.errori[:2]); s.c.close()
    if SOLO in ('', 'B'):
        s, d = coppia(b); n = int(qui(d)['aperture']); d.evaluate("() => { localStorage.setItem('imc-email', '\"\"'); void Privacy.finisci(); }")   # chi scrive non riceve l'evento `storage`: resta solo il controllo dell'avvio
        ok(attesa(lambda: d.wait_for_function("n => +sessionStorage.aperture > n && typeof Drive !== 'undefined' && !!document.querySelector('.tabbar')", arg=n, timeout=10000)), 'B si ricarica da sola (%s)' % qui(d)); calma(d); x = qui(d)
        ok(not x.get('memoria') and x.get('aperture') == str(n + 1), 'B una volta sola, e resta senza account (%s)' % x); s.c.close()
    for quando in ('subito', 'dopo'):
        if SOLO not in ('', 'C'): continue
        t = 'C DUE entra, la seconda finestra si sveglia ' + quando; s, d = coppia(b, True); prima = s.due['uno'].f; s.a.evaluate(LENTA)
        if quando == 'dopo': d.evaluate("() => localStorage.setItem('prova-chiuso', '1')")
        n = s.a.evaluate('() => performance.timeOrigin'); s.a.evaluate(ESCI); s.a.wait_for_function('n => performance.timeOrigin !== n', arg=n, timeout=20000); s.pronta(s.a); chiudi_fogli(s.a)
        try: s.entra('due')
        except Exception as e: ok(False, t + ': DUE entra (%s, %s)' % (str(e)[:80], qui(s.a)))
        s.a.evaluate("async () => { await Stato.salva({ id: 'nuovodue', type: 'evento', updatedAt: 0, titolo: 'NUOVO di DUE', inizio: '2026-12-23T09:00', fine: '2026-12-23T10:00', tuttoIlGiorno: false }); }")
        provato(s.a); d.evaluate("() => localStorage.removeItem('prova-chiuso')")
        for _ in range(2):
            for q in (d, s.a): calma(q); provato(q)
        attesa(lambda: s.a.wait_for_selector('.tabbar', timeout=10000)); x = qui(s.a)
        ok(x.get('memoria') == 'due@example.com' and x.get('nuovo') and not x.get('vecchio'), t + ': DUE resta, con le sue cose e non quelle di UNO (%s)' % x)
        ok('di UNO' not in s.su('due') and 'NUOVO di DUE' in s.su('due'), t + ': nel Drive di DUE solo le sue'); ok('di DUE' not in s.su('uno') and 'VECCHIO di UNO' in s.su('uno'), t + ': nel Drive di UNO solo le sue'); s.c.close()
    if SOLO in ('', 'D'):
        s, d = coppia(b); n = int(qui(d)['aperture']); d.reload(); s.pronta(d); d.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=20000); calma(d); x = qui(d)
        ok(x.get('memoria') == 'uno@example.com' and x.get('vecchio') and x.get('aperture') == str(n + 1), 'D solo ricaricata: resta UNO, coi suoi dati, senza altre ricariche (%s)' % x)
        ok(qui(s.a).get('memoria') == 'uno@example.com', 'D e l’altra finestra anche'); s.c.close()
    LIBERA = "() => { document.querySelectorAll('#prova-qui').forEach(x => x.remove()); document.activeElement?.blur(); Schermo.tieni('prova', false); if (window.__ns) { delete window.__ns; Object.defineProperty(Stato, 'nonSalvati', window.__d); } }"
    for nome, apri in () if SOLO not in ('', 'E') else (
            ('testo scritto', "() => { const t = h('textarea', { id: 'prova-qui' }); t.value = 'appunti a metà'; document.body.append(t); }"),
            ('audio solo in memoria', "() => document.body.append(h('div.audio-pillola.solo-mem', { id: 'prova-qui' }, 'audio'))"),
            ('modifica non scritta', "() => { window.__d = Object.getOwnPropertyDescriptor(Stato, 'nonSalvati'); window.__ns = 1; Object.defineProperty(Stato, 'nonSalvati', { configurable: true, get: () => 1 }); }")):
        s, d = coppia(b); chiudi_fogli(d); n = qui(d)['aperture']; d.evaluate(apri); visti = []; v = s.due['uno'].chiama
        s.due['uno'].chiama = lambda *a: (visti.append(a[1]), v(*a))[1]
        s.a.evaluate("() => { void Privacy.esci(false); }"); attesa(lambda: d.wait_for_function("() => localStorage.getItem('imc-email') === '\"\"'", timeout=10000)); provato(d); fatte = len(visti); r = provato(d); x = qui(d)
        ok(r == 1 and x.get('aperture') == n and x.get('altrove') is True and x.get('memoria') == 'uno@example.com' and len(visti) == fatte, 'E %s: non si ricarica e non parla con Drive (%s, %d richieste)' % (nome, x, len(visti) - fatte))
        for _ in range(3): provato(d)
        n1 = d.evaluate(DETTI); d.evaluate('() => Drive.login()'); ok(d.evaluate(FRASI)[0] == INTERA, 'E %s: la frase intera, ciò che si scrive resta qui (%s)' % (nome, d.evaluate(FRASI))); ok(n1 == 1 and d.evaluate(DETTI) == 2, 'E %s: lo dice una volta sola, e di nuovo toccando «Accedi» (%s, %s)' % (nome, n1, d.evaluate(DETTI)))
        d.evaluate(LIBERA); chiudi_fogli(d); provato(d); ok(attesa(lambda: d.wait_for_function("n => +sessionStorage.aperture === +n + 1 && !!document.querySelector('.tabbar')", arg=n, timeout=10000)), 'E %s: finito, si ricarica (%s)' % (nome, qui(d))); s.c.close()
    if SOLO in ('', 'F'):
        s, d = coppia(b); chiudi_fogli(d); d.evaluate("() => { const t = h('textarea', { id: 'prova-qui' }); t.value = 'x'; document.body.append(t); }"); s.a.evaluate("() => { void Privacy.esci(false); }"); attesa(lambda: d.wait_for_function('() => Drive.altrove() === true', timeout=10000))
        crea(d, 'dopo', 'DOPO di UNO', 'appunto'); provato(d); d.evaluate("async () => { await Stato.scritto(); document.querySelector('#prova-qui').remove(); }"); ok('DOPO di UNO' not in s.su('uno'), 'F «Esci soltanto» di là: ciò che si scrive qui non parte per Drive')
        s.a.close(); d.close(); r = s.apri(); ok(r.evaluate("() => Stato.prendi('dopo')?.titolo") == 'DOPO di UNO', 'F ma resta su questo dispositivo, anche riaprendo'); s.c.close()
    if SOLO in ('', 'G'):   # G e B: scritto dalla finestra di UNO con DUE già su disco, prendeva la firma di DUE, che lo mandava al suo Drive
        s, d = coppia(b); d.evaluate("() => { const t = h('textarea', { id: 'prova-qui' }); t.value = 'x'; document.body.append(t); localStorage.setItem('imc-email', '\"due@example.com\"'); }"); crea(d, 'dopo', 'DOPO di UNO', 'appunto')
        ok(d.evaluate("() => [Stato.prendi('dopo').acc, Drive.altrove()]") == ['uno@example.com', True], 'G un record scritto qui resta di UNO, anche con DUE su disco'); s.c.close()
        s = Caso(b); crea(s.a, 'nessuno', 'SENZA account', 'appunto'); ok(s.a.evaluate("() => [Stato.prendi('nessuno').acc || '', Drive.altrove() === false]") == ['', True], 'G senza Google non cambia niente')
        s.a.evaluate('() => { window.__qui = 1; }'); s.entra('uno'); v = [s.a.evaluate('() => [Drive.stato.email, Drive.altrove() === false]')]; s.a.evaluate('() => Drive.logout()'); v.append(s.a.evaluate('() => [Drive.stato.email, Drive.altrove() === false]')); s.entra('uno'); v.append(s.a.evaluate('() => [Drive.stato.email, Drive.altrove() === false]'))
        ok(v == [['uno@example.com', True], ['', True], ['uno@example.com', True]], 'G entrare, uscire e rientrare nella stessa finestra non la ferma (%s, stessa pagina: %s)' % (v, s.a.evaluate('() => !!window.__qui'))); s.c.close()
    if SOLO in ('', 'H'):   # trovato dal banco WebKit: la seconda finestra si apre dopo l'uscita di UNO e prima che entri DUE
        s = Caso(b); d = s.c.new_page(); d.add_init_script(CONTA + "sessionStorage.chi = 'uno';"); d.goto(base + 'index.html'); s.pronta(d); chiudi_fogli(d); s.entra('due'); crea(s.a, 'nuovodue', 'NUOVO di DUE', 'appunto'); provato(s.a); n = int(qui(d)['aperture'])
        d.evaluate("() => { const t = h('textarea', { id: 'prova-qui' }); t.value = 'x'; document.body.append(t); }"); provato(d); x = qui(d); ok(x.get('altrove') is True and x.get('memoria') == '' and x.get('disco') == '"due@example.com"' and x.get('aperture') == str(n), 'H finestra aperta senza account, DUE entrato di là: con un testo aperto resta ferma (%s)' % x); ok(d.evaluate(FRASI) == ['L’account è cambiato in un’altra finestra.'], 'H lì solo la prima metà: ciò che si scrive va a DUE (%s)' % d.evaluate(FRASI))
        d.evaluate("() => document.querySelector('#prova-qui').remove()"); provato(d); calma(d); calma(s.a); x = qui(s.a); y = qui(d)
        ok(x.get('memoria') == y.get('memoria') == 'due@example.com' and x.get('nuovo') and y.get('nuovo'), 'H DUE resta in tutte e due, anche se Google qui risponde UNO (%s / %s)' % (x, y)); ok('di DUE' not in s.su('uno') and 'NUOVO di DUE' in s.su('due'), 'H ognuno ha nel suo Drive solo le sue cose'); s.c.close()
    if SOLO in ('', 'I'):
        s, d = coppia(b); chiudi_fogli(d); n = qui(d)['aperture']; d.evaluate("() => { const t = h('textarea', { id: 'prova-qui' }); t.value = 'x'; document.body.append(t); }"); s.a.evaluate("() => { void Privacy.esci(false); }"); s.a.wait_for_function("() => !Drive.stato.email"); provato(d); crea(d, 'dopo', 'DOPO di UNO', 'appunto')
        chiudi_fogli(s.a); s.entra('uno'); visti = []; v = s.due['uno'].chiama; calma(s.a); s.due['uno'].chiama = lambda *a: (visti.append(a[1]), v(*a))[1]; provato(d); x = qui(d)
        ok(x.get('aperture') == n and x.get('altrove') is True and x.get('disco') == '"uno@example.com"' and not visti, 'I UNO esce e rientra di là: qui, col testo aperto, resta ferma (%s, %d richieste)' % (x, len(visti)))
        d.evaluate("() => document.querySelector('#prova-qui').remove()"); provato(d); attesa(lambda: d.wait_for_function("() => typeof Drive !== 'undefined' && Drive.stato.email === 'uno@example.com' && Drive.stato.sync === 'ok'", timeout=15000)); calma(d); x = qui(d)
        ok(x.get('memoria') == 'uno@example.com' and x.get('vecchio') and x.get('aperture') == str(int(n) + 1) and d.evaluate("() => !!Stato.prendi('dopo')"), 'I chiuso il testo si ricarica una volta: UNO, coi suoi dati e ciò che si è scritto (%s)' % x); ok('DOPO di UNO' in s.su('uno'), 'I e ora arriva sul Drive di UNO'); s.c.close()
    if SOLO in ('', 'L'):   # Safari: una lettura di localStorage che fallisce una volta
        s, d = coppia(b); chiudi_fogli(d); n = qui(d)['aperture']; visti = []; v = s.due['uno'].chiama; s.due['uno'].chiama = lambda *a: (visti.append(a[1]), v(*a))[1]; GUASTO = "() => { const g = Storage.prototype.getItem; window.__sana = () => { Storage.prototype.getItem = g; }; Storage.prototype.getItem = function (k) { if (k === 'imc-email') throw Error('prova'); return g.call(this, k); }; }"
        d.evaluate(GUASTO); r = provato(d); d.evaluate("() => document.body.click()"); calma(d); fatte = len(visti); d.evaluate('() => __sana()'); x = qui(d)
        ok(r == 1 and x.get('memoria') == 'uno@example.com' and x.get('disco') == '"uno@example.com"' and x.get('vecchio') and x.get('aperture') == n and not fatte, 'L l’account non si legge: non si sincronizza, non si scollega, non si ricarica (%s, %d richieste)' % (x, fatte))
        provato(d); ok(d.evaluate("() => Drive.stato.sync") == 'ok' and visti, 'L letto di nuovo: sincronizza come sempre (%s)' % qui(d))
        d.add_init_script("if (!sessionStorage.guasta) { sessionStorage.guasta = 1; const g = Storage.prototype.getItem; let n = 0; Storage.prototype.getItem = function (k) { if (k === 'imc-email' && !n++) throw Error('prova'); return g.call(this, k); }; }"); d.reload(); attesa(lambda: d.wait_for_function("() => typeof Drive !== 'undefined' && Drive.stato.email === 'uno@example.com' && !!document.querySelector('.tabbar')", timeout=15000)); calma(d); x = qui(d); y = qui(s.a)
        ok(x.get('memoria') == y.get('memoria') == 'uno@example.com' and x.get('vecchio') and int(x['aperture']) <= int(n) + 2, 'L non si legge proprio all’apertura: si ricarica al più una volta, e UNO resta (%s)' % x); s.c.close()
    if SOLO in ('', 'M'):   # banco di F: il disco di qui è lento, il cestino pure; azzerando l'account in memoria la modifica spariva 8 volte su 8
        for lento in (0, 1200):
            s, d = coppia(b); chiudi_fogli(d)
            if lento: d.evaluate("n => { const v = CopieLocali.cestino; CopieLocali.cestino = async (...a) => { await new Promise(k => setTimeout(k, n)); return v.apply(CopieLocali, a); }; }", lento)
            d.evaluate("""() => { setTimeout(() => { localStorage.setItem('prova-bloccata', '1'); const t = Date.now(); while (Date.now() - t < 7000); void Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'NUOVO di UNO', testo: '' });
              const giro = () => { void Drive.sincronizza(false); setTimeout(giro, 20); }; giro(); }, 200); }""")
            s.a.wait_for_function("() => localStorage.getItem('prova-bloccata')"); s.a.evaluate('() => Drive.logout()'); r = s.entra('due'); attesa(lambda: d.wait_for_function("() => typeof Drive !== 'undefined' && Drive.stato.email === 'due@example.com' && !!document.querySelector('.tabbar')", timeout=20000)); calma(d); k = s.a.evaluate(CESTINI)
            ok(r[2] == 'due@example.com' and k == ['cestino-uno@example.com'] and 'di UNO' not in s.su('due') and qui(s.a).get('memoria') == 'due@example.com', 'M finestra ferma 7 s con una modifica, DUE entra di là, cestino %d ms: la modifica è nel cestino di UNO, niente a DUE (%s, %s)' % (lento, k, qui(d))); s.c.close()
    if SOLO in ('', 'N'):   # banco di F: la sync aspetta Google mentre di là si esce
        s = Caso(b); s.uno_dentro(); d = s.c.new_page(); d.add_init_script(CONTA + "sessionStorage.chi = 'uno'; const f = window.fetch; window.fetch = async (u, o) => { if (String(u).includes('/userinfo')) { window.__attende = 1; await new Promise(k => setTimeout(k, 3500)); const r = await f(u, o); window.__detto = 1; return r; } return f(u, o); };")
        d.goto(base + 'index.html'); d.wait_for_selector('.tabbar'); s.pronta(d); d.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(x => { x.close(); x.remove(); }); const t = h('textarea', { id: 'prova-qui' }); t.value = 'x'; document.body.append(t); void Drive.sincronizza(false); }")
        si = attesa(lambda: d.wait_for_function('() => window.__attende', timeout=8000)); s.a.evaluate("() => { Privacy.pulisciLocalStorage(false); Drive.logout(); }"); d.evaluate('() => document.body.click()'); si = si and attesa(lambda: d.wait_for_function('() => window.__detto', timeout=10000)); calma(d); x = qui(d)
        ok(si and x.get('disco') == '""' and x.get('altrove') is True and not qui(s.a).get('memoria'), 'N «Esci soltanto» mentre qui la sync aspetta Google: resta uscito (%s)' % x); s.c.close()
    if SOLO in ('', 'O'):
        s = Caso(b); s.a.add_init_script("for (const k of ['getItem', 'setItem']) { const v = Storage.prototype[k]; Storage.prototype[k] = function (n, ...a) { if (n === 'imc-email') throw Error('vietato'); return v.call(this, n, ...a); }; }"); s.a.reload(); s.pronta(s.a)
        try: s.entra('uno')
        except Exception as e: print('   entra:', str(e)[:80])
        provato(s.a); x = qui_vietato(s.a); ok(x == ['uno@example.com', 'ok', False], 'O dove l’account non si può scrivere si entra e si sincronizza lo stesso (%s)' % x); s.c.close()
    for chi in ('', 'due@example.com'):   # B: chat, foto e audio in coda, firma. Il disco si cambia da qui: entrando davvero DUE, i dati di UNO si svuotano e questa finestra si ricarica (casi C e M)
        if SOLO not in ('', 'P'): continue
        s, d = coppia(b); chiudi_fogli(d); visti = []
        for c in ('uno', 'due'): v = s.due[c].chiama; s.due[c].chiama = lambda *a, v=v: (visti.append(a[1]), v(*a))[1]
        d.evaluate(CODE); d.evaluate("async e => { const t = h('textarea', { id: 'prova-qui' }); t.value = 'x'; document.body.append(t); window.__D = Drive.per(); localStorage.setItem('imc-email', JSON.stringify(e)); if (e) localStorage.setItem('imc-accLocale', JSON.stringify(e)); }", chi); visti.clear()
        r = d.evaluate(PROVA_CODE); x = qui(d); t = 'P disco %s: ' % (chi or 'vuoto')
        ok(r['foto'] == 1 and r['audio'] == [['r1', 'non caricata']], t + 'foto e registrazione restano in coda qui (%s)' % r); ok(r['no'] == ['NOLOGIN'] * 3, t + 'le richieste dirette e quelle nate prima del cambio si fermano (%s)' % r['no'])
        ok(not visti and x.get('altrove') is True, t + 'nessuna richiesta a Drive, di nessuno (%s)' % visti[:3]); ok(r['acc'] == 'uno@example.com', t + 'ciò che si scrive è firmato UNO (%s)' % r['acc'])
        ok(r['chat'] is None or 'due' not in json.dumps(r['chat']) and (r['chat'] == [] if chi else [json.loads(c)['chi'] for c in r['chat']] == [d.evaluate("() => hashEmail('uno@example.com')")]), t + 'la chat con Wind %s (%s)' % ('non si salva' if chi else 'resta di UNO', r['chat']))
        d.evaluate("() => { for (const k of ['email', 'accLocale']) localStorage.setItem('imc-' + k, JSON.stringify('uno@example.com')); }"); visti.clear(); d.reload(); s.pronta(d); r = d.evaluate(PROVA_CODE)   # la stessa prova in una finestra sana: se no «restano in coda» non direbbe niente
        ok(r['foto'] == 0 and any('Lezioni+audio' in v for v in visti) and r['no'] == ['non nata'] + ['PASSATA'] * 2, t + 'tornato UNO e ricaricata, le foto partono e la registrazione chiede la sua cartella (%s, %d richieste)' % (r['no'], len(visti))); s.c.close()
    if SOLO in ('', 'Q'):   # banco di F, i bordi
        s, d = coppia(b); chiudi_fogli(d); n = qui(d)['aperture']; d.evaluate("() => localStorage.removeItem('imc-email')"); crea(d, 'poi', 'POI di UNO', 'appunto'); provato(d); x = qui(d)
        ok(x.get('memoria') == 'uno@example.com' and x.get('altrove') is None and x.get('aperture') == n and 'POI di UNO' not in s.su('uno'), 'Q la chiave è sparita senza che nessuno sia uscito: non lo so, e quella volta non parte niente (%s)' % x)
        d.evaluate("() => localStorage.setItem('imc-email', JSON.stringify('uno@example.com'))"); provato(d); ok('POI di UNO' in s.su('uno') and qui(d).get('aperture') == n, 'Q tornata, sincronizza senza ricaricarsi'); s.c.close()
        s, d = coppia(b); chiudi_fogli(d); d.evaluate("() => apriAppunto(Stato.prendi('vecchio')?.type === 'appunto' ? Stato.prendi('vecchio') : { id: 'mio', type: 'appunto', updatedAt: 0, titolo: 'APERTO di UNO', testo: '' })"); e = d.locator('.appunto-testo'); e.fill('prima')
        s.a.evaluate("() => { Privacy.pulisciLocalStorage(false); Drive.logout(); }"); attesa(lambda: d.wait_for_function("() => localStorage.getItem('imc-email') === '\"\"'", timeout=5000)); d.evaluate("() => document.body.click()"); e.press('End'); e.type(' seconda'); chiudi_fogli(s.a); s.entra('uno'); e.type(' terza'); calma(d)
        try: d.evaluate("() => { salvaAperti(); chiudiAperti(); document.activeElement?.blur(); vai('oggi'); }")
        except Exception as z: print('   si ricarica:', str(z)[:60])
        provato(d); attesa(lambda: d.wait_for_function("() => typeof Drive !== 'undefined' && Drive.altrove() === false && Drive.stato.sync === 'ok'", timeout=15000)); calma(d); ok('prima seconda terza' in s.su('uno') and qui(d).get('memoria') == 'uno@example.com', 'Q un appunto scritto mentre UNO esce e rientra di là: tutte e tre le parti, qui e sul Drive di UNO (%s)' % qui(d)); s.c.close()
        s = Caso(b); d = s.c.new_page(); d.add_init_script(CONTA); d.goto(base + 'index.html'); s.pronta(d); chiudi_fogli(d); s.entra('due'); crea(s.a, 'nuovodue', 'NUOVO di DUE', 'appunto'); provato(s.a)
        attesa(lambda: d.evaluate("() => { __chi = sessionStorage.chi = 'uno'; Drive.login(); }")); attesa(lambda: d.wait_for_function('() => +sessionStorage.aperture > 1', timeout=5000)); calma(d); calma(s.a); x = qui(s.a); y = qui(d); ok(x.get('memoria') == y.get('memoria') == 'due@example.com' and x.get('nuovo') and 'di DUE' not in s.su('uno'), 'Q «Collega» da una finestra senza nessuno, DUE già entrato di là e Google dice UNO: DUE resta (%s / %s)' % (x, y)); s.c.close()
    for caso in ('registra', 'pausa', 'trascrivi', 'quiz', 'simula'):   # banco di F: i lavori veri, col microfono e la trascrizione finti
        if WK or SOLO not in ('', 'R'): continue
        s = Caso(suoni := p.chromium.launch(args=['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'])); s.c.grant_permissions(['microphone']); s.uno_dentro(); d = s.apri(); d.wait_for_function(FERMO); d.evaluate('() => { window.__viva = 1; }'); t = 'R ' + caso
        if caso in ('quiz', 'simula'): d.evaluate(QUIZ, 600000 if caso == 'simula' else 0); d.wait_for_selector('.qz-domanda'); d.locator('.qz-opz-b').first.click()
        else:
            d.evaluate(LEZIONE)
            if caso == 'trascrivi': d.evaluate("() => { Spiega.pronta = async () => true; Spiega.chat = async () => ({ dubbi: [], termini: [], correzioni: [] }); IA.trascrivi = () => new Promise(ok => { window.__testo = () => ok({ segments: [{ start: 0, end: 1, text: 'Oggi parliamo della membrana di UNO.', avg_logprob: -0.1 }] }); }); }")
            d.get_by_role('button', name='Registra ora').click(); attendi_async(d, "async () => { if (typeof __r === 'undefined' || __r.state !== 'recording') return false; __r.requestData(); const q = (await dbAudio()).transaction('reg').objectStore('reg').getAll(); return new Promise(ok => { q.onsuccess = () => ok(q.result.some(m => m.n > 0)); }); }", timeout=15000)
            if caso == 'pausa': d.evaluate("() => [...document.querySelectorAll('.audio-pillola button')].find(x => /ausa/.test(x.textContent + x.ariaLabel + x.title)).click()"); d.wait_for_function("() => __r.state === 'paused'")
            if caso == 'trascrivi': d.locator('.audio-pillola .audio-fine').first.click(); d.wait_for_function('() => !!window.__testo', timeout=15000)
        s.a.evaluate("() => { Privacy.pulisciLocalStorage(false); Drive.logout(); }"); d.wait_for_function("() => localStorage.getItem('imc-email') === '\"\"'")
        for _ in range(3): d.evaluate(TOCCO)
        calma(d); x = d.evaluate("() => [window.__viva, Drive.altrove(), typeof __r === 'undefined' ? '' : __r.state, document.querySelectorAll('.qz-domanda').length]"); ok(x == [1, True, {'registra': 'recording', 'pausa': 'paused', 'trascrivi': 'inactive'}.get(caso, ''), 1 if caso in ('quiz', 'simula') else 0], t + ': di là si esce, qui non si interrompe (%s)' % x)
        if caso in ('registra', 'pausa'): d.locator('.audio-pillola .audio-fine').first.click(); d.wait_for_function("() => __r.state === 'inactive'")
        if caso == 'trascrivi': d.evaluate('() => __testo()'); ok(attesa(lambda: d.wait_for_selector('.audio-pillola.pronta', timeout=10000)), t + ': la trascrizione arriva in fondo')
        if caso not in ('quiz', 'simula'): ok(attesa(lambda: attendi_async(d, "async () => { const q = (await dbAudio()).transaction('reg').objectStore('reg').getAll(); return new Promise(ok => { q.onsuccess = () => ok(q.result.length === 1 && q.result[0].n > 0); }); }", timeout=10000)), t + ': l’audio è salvato')
        d.evaluate("() => { document.querySelectorAll('dialog.visore .visore-testa .btn-testo').forEach(x => x.click()); chiudiAperti(); document.querySelectorAll('.foglio-sfondo, dialog[open], .audio-pillola').forEach(x => x.remove()); document.activeElement?.blur(); vai('oggi'); }"); attesa(lambda: d.wait_for_function('() => Aggiornamento.libero()', timeout=10000)); attesa(lambda: d.evaluate(TOCCO))
        ok(attesa(lambda: d.wait_for_function("() => !window.__viva && typeof Drive !== 'undefined' && !Drive.stato.email && !!document.querySelector('.tabbar')", timeout=10000)) and not s.errori, t + ': finito e chiuso, si ricarica e resta uscita (%s)' % s.errori[:2]); s.c.close(); suoni.close()
srv.shutdown(); print('%d FALLITI' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
