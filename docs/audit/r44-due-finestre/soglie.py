"""soglie.py <modo> <giri>: le soglie di D per R44 (26/12). Una riga «esito» per giro; `giri.py` con BANCO=soglie.py le lancia in parallelo e le conta. IMC_TEST_DIST = la build da provare.
fuga (MS = secondi di blocco in ms), tre, chiusa, cancella, cancella-dalla-ferma, normale, pieno-ferma, pieno-entra, stesso, vecchia-accanto (PRIMA = la build di prima)."""
import sys, os, time, random
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(QUI, '..', '..', '..', 'test'))
import functools, http.server, threading
from comune_account import *
Caso.senza_csp = True   # qui la finestra ferma esegue testo con eval
import importlib.util
MODO, GIRI = sys.argv[1], int(sys.argv[2]); MS = int(os.environ.get('MS', 4500))
testo = open(os.path.join(QUI, '..', '..', '..', 'test', 'due_finestre.py'), encoding='utf-8').read(); i, j = testo.index('TITOLO, TESTO ='), testo.index('@caso\ndef cambio'); exec(testo[i:j])
VEDE = "async () => JSON.stringify([Stato.esportaTutto(), (await CopieLocali.elenco()).filter(c => c.tipo === 'cestino'), await Promise.all((await CopieLocali.elenco()).map(c => CopieLocali.leggi(c.k)))])"
WIND = "async () => { await Promise.resolve(); return JSON.stringify([Domande.aperte?.() || [], Stato.tutti('appunto'), [...Stato.rec.values()].length]); }"
PIENO = "() => { const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { throw new DOMException('piena', 'QuotaExceededError'); }; window.__svuota = () => { IDBObjectStore.prototype.put = p; }; }"
PIENO_DOPO = "() => { const p = IDBObjectStore.prototype.put; window.__rifiutate = 0; IDBObjectStore.prototype.put = function (...a) { const q = p.apply(this, a), t = this.transaction; if (this.name === 'records') q.addEventListener('success', () => { __rifiutate++; try { t.abort(); } catch (_) {} }); return q; }; }"   # la scrittura parte e il disco la rifiuta dopo, come fa davvero
_sincro = sincro
def sincro(s, q):
    for k in range(4):   # la pagina può ricaricarsi da sola in mezzo (l'altra ha appena finito di cambiare account): si rifà
        try: return _sincro(s, q)
        except Exception as e:
            if k == 3 or not any(x in str(e) for x in ('not defined', 'destroyed', 'navigat')): raise
            s.pronta(q)
def conta_detto(q):
    attesa(lambda: q.wait_for_function(DETTO, timeout=4000)); return q.evaluate(DETTO)
def visto_da_due(s):
    """Che cosa di UNO vede DUE: Drive, dati, copie, ciò che legge Wind, Cerca, disco."""
    s.a.reload(); s.pronta(s.a); sincro(s, s.a); r = []
    if 'di UNO' in s.su('due') or 'riga uno' in s.su('due'): r.append('FUGA su Drive')
    if 'di UNO' in s.a.evaluate(VEDE): r.append('FUGA nei dati o nelle copie')
    if 'di UNO' in s.a.evaluate(WIND): r.append('FUGA verso Wind')
    if 'di UNO' in s.a.evaluate(DISCO, True): r.append('FUGA sul disco')
    s.a.evaluate("() => { UI.q = 'di UNO'; vai('cerca'); }"); s.a.locator('input[type=search]').first.wait_for()
    if 'NUOVO' in s.a.locator('main').inner_text() or 'RISCRITTO' in s.a.locator('main').inner_text(): r.append('FUGA in Cerca')
    s.a.evaluate("() => { document.activeElement?.blur(); UI.q = ''; vai('oggi'); }"); return r
def rientra(s, *altre):
    for q in (s.a, *altre): q.evaluate('() => Drive.logout()')
    s.entra('uno'); sincro(s, s.a)
    if s.a.evaluate("() => !!Stato.prendi('dopo')"): return 'UNO ha tutto'
    c = copie(s.a)
    if c.count() != 1: return 'PERSA: UNO non trova la copia'
    c.get_by_role('button', name='Ripristina…').click(); s.a.get_by_role('button', name='Ripristina tutto').click(); s.a.wait_for_function("() => !!Stato.prendi('dopo')", timeout=10000)
    u = s.a.evaluate("() => { const r = Stato.prendi('dopo'); return [r.titolo, r.testo, Stato.prendi('vecchio').titolo]; }") == [TITOLO, TESTO, 'RISCRITTO di UNO']; sincro(s, s.a)
    return 'UNO ripristina uguale' if u and 'ultima ' in s.su('uno') else 'RIPRISTINO DIVERSO'
def sveglia(s, q): q.wait_for_function(RICARICATA, timeout=60000); s.pronta(q)
def fuga(b, tre=False, bordo=0):
    """`bordo`: ms in più fra l'ultima lettura del disco e lo svuotamento; la finestra ferma si sveglia lì dentro: scrive davvero, e poi si cancella."""
    s, ferma = due(b, MS); altre = [ferma]
    if bordo: s.a.evaluate("ms => { const v = DB.svuota; DB.svuota = async function (...a) { await new Promise(r => setTimeout(r, ms)); return v.apply(DB, a); }; }", bordo)
    if tre: t = s.apri(); t.evaluate('() => { window.__prima = 1; }'); t.evaluate(SENTI, [MS + 700, "void Stato.salva({ id: 'terza', type: 'appunto', updatedAt: 0, titolo: 'TERZA di UNO', testo: '' })"]); altre.append(t)
    r = entra_due(s, random.choice((0, 60, 200))); e = []
    if r[2] != 'due@example.com':   # nessuna finestra ferma abbastanza: DUE si ferma e UNO non perde niente
        s.pronta(ferma); sincro(s, ferma); t = s.a.evaluate(DISCO, True); q = 'niente perso' if 'NUOVO di UNO' in t and 'RISCRITTO di UNO' in t else 'PERSA, detta' if conta_detto(ferma) else 'PERSA IN SILENZIO'
        q += ' + su Drive' if 'ultima ' in s.su('uno') else ' + non ancora su Drive'; s.c.close(); return 'DUE fermato + ' + q
    s.a.evaluate("() => Stato.salva({ id: 'suo', type: 'appunto', updatedAt: 0, titolo: 'SCRITTO di DUE', testo: '' })")
    for q in altre: sveglia(s, q)
    d = [conta_detto(q) for q in altre]; e.append('detto' if '2 modifiche' in d[0] and (not tre or '1 modifica' in d[1]) else 'NON DETTO ' + ' / '.join(x[:20] for x in d))
    for q in (*altre, s.a): sincro(s, q)
    e += visto_da_due(s) or ['0 fughe']; e.append('INVERSA: dato di DUE da UNO' if 'di DUE' in s.su('uno') else '0 inverse'); e.append('DUE ha il suo' if 'SCRITTO di DUE' in s.su('due') else 'DUE HA PERSO IL SUO')
    e.append(rientra(s, *altre))
    if tre and s.a.evaluate("() => !Stato.prendi('terza')"): e.append('PERSA la terza')
    if s.errori: e.append('errori di pagina ' + s.errori[0][:60])
    s.c.close(); return ' + '.join(e)
def cancella(b, dalla_ferma=False):
    s = Caso(b); s.uno_dentro(); x, y = s.a, s.apri(); n = "window.__n = 0; window.__t = setInterval(() => { const r = Stato.prendi('vecchio'); if (r) { r.titolo = 'RISCRITTO di UNO ' + __n++; void Stato.salva(r); } void Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'NUOVO di UNO ' + __n, testo: '' }); }, 20);"
    for q in (x, y): q.evaluate("() => { window.__senzaRete = true; sessionStorage.senza = 1; }")
    if dalla_ferma:
        x.evaluate(SENTI, [MS, "void Privacy.svuotaAccount().then(() => { window.__fatto = 1; })"]); y.evaluate('() => { window.__prima = 1; }'); y.evaluate(CHIEDI); y.evaluate('() => { ' + n + ' }'); x.wait_for_function('() => window.__fatto', timeout=60000); sveglia(s, y); q = x
    else:
        x.evaluate('() => { window.__prima = 1; }'); x.evaluate(SENTI, [MS, SCRIVE]); y.evaluate(CHIEDI); y.evaluate("async () => { await Privacy.svuotaAccount(); }"); sveglia(s, x); q = y
    time.sleep(.5); d = q.evaluate(DISCO, False); c = q.evaluate(COPIE); s.c.close(); return ('TORNATO ' + ','.join(d) if d else '0 tornati') + (' + RESTA UNA COPIA' if c else ' + nessuna copia')
def normale(b):
    s = Caso(b); s.uno_dentro(); altra, s.a = s.a, s.apri(); altra.evaluate('() => { window.__prima = 1; }'); s.a.evaluate('() => Drive.logout()'); r = s.entra('due'); sveglia(s, altra)
    altra.wait_for_function('() => performance.now() > 3000'); d = altra.evaluate(DETTO) + s.a.evaluate(DETTO); k = s.a.evaluate(COPIE); s.c.close(); return ('DUE dentro' if r[2] == 'due@example.com' else 'DUE FERMATO ' + r[1][:40]) + (' + AVVISO FALSO ' + d[:40] if d else ' + nessun avviso') + (' + COPIA INUTILE' if k else '')
def pieno(b, chi):
    s, ferma = due(b, MS)
    (s.a if chi == 'entra' else ferma).evaluate(PIENO_DOPO if chi == 'ferma-dopo' else PIENO)
    r = entra_due(s)
    e = ['DUE dentro' if r[2] == 'due@example.com' else 'DUE fermato: ' + r[1][:46]]
    try: ferma.wait_for_function(RICARICATA, timeout=20000)
    except Exception: pass
    if chi != 'ferma': s.a.reload(); s.pronta(s.a)
    s.pronta(ferma); d = conta_detto(ferma); sincro(s, ferma); sincro(s, s.a)
    e.append('FUGA' if 'di UNO' in s.su('due') else '0 fughe'); qui = 'NUOVO di UNO' in ferma.evaluate('() => JSON.stringify(Stato.esportaTutto())') or 'NUOVO di UNO' in s.a.evaluate('() => JSON.stringify(Stato.esportaTutto())')
    e.append('detto' if d else 'ancora qui' if qui else 'su Drive' if 'ultima ' in s.su('uno') else 'PERSA IN SILENZIO')
    crea(s.a, 'riparte', 'RIPARTE'); e.append('riparte' if '"riparte"' in s.a.evaluate(DISCO, True) else 'NON RIPARTE'); s.c.close(); return ' + '.join(e)
def chiusa(b):
    """La finestra ferma viene chiusa appena si sveglia: resta solo la copia d'emergenza, che è sincrona."""
    s, ferma = due(b, MS, "{ const r = Stato.prendi('vecchio'); r.titolo = 'RISCRITTO di UNO'; void Stato.salva(r); void Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: %s, testo: %s }); window.setTimeout = () => 0; dispatchEvent(new PageTransitionEvent('pagehide')); window.__copia = localStorage.getItem('imc-non-salvati') || ''; }" % (json.dumps(TITOLO), json.dumps(TESTO)))
    ferma.evaluate("() => { DB.lascia = () => {}; }")
    r = entra_due(s)
    if r[2] != 'due@example.com': s.c.close(); return 'DUE fermato'
    c = ferma.wait_for_function("() => window.__copia !== undefined ? '=' + window.__copia : ''", timeout=20000).json_value(); ferma.close()
    s.a.reload(); s.pronta(s.a); d = conta_detto(s.a); sincro(s, s.a); e = ['copia d’emergenza scritta' if 'di UNO' in c else 'nessuna copia d’emergenza', 'FUGA' if 'di UNO' in s.su('due') or 'di UNO' in s.a.evaluate(DISCO, True) else '0 fughe', 'detto' if d else 'non detto']
    e.append(rientra(s)); s.c.close(); return ' + '.join(e)
def annullata(b):
    """La finestra ferma scrive mentre l'altra rilegge il disco, poi l'altra rinuncia: niente si perde, e l'epoca torna quella di prima."""
    s, ferma = due(b, MS); s.a.evaluate("() => { const v = DB.apri; DB.apri = async function () { const r = await v.apply(DB); await new Promise(ok => setTimeout(ok, 2500)); return r; }; }"); s.a.evaluate(CHIEDI)
    si = s.a.evaluate("() => Stato.svuotaLocale(() => false, 'cambio')"); ferma.wait_for_function(RICARICATA, timeout=20000); s.pronta(ferma); d = ferma.evaluate(DETTO); sincro(s, ferma); t = s.a.evaluate(DISCO, True)
    e = ['annullata' if not si else 'NON ANNULLATA', 'modifica salva' if 'NUOVO di UNO' in t and 'RISCRITTO di UNO' in t else 'PERSA, detta' if d else 'PERSA IN SILENZIO', 'su Drive' if 'ultima ' in s.su('uno') else 'non su Drive', 'nessun avviso' if not d else 'avviso ' + d[:40], 'epoca di prima' if ferma.evaluate('() => DB.epoca') == 0 else 'EPOCA CAMBIATA']
    if s.errori: e.append('errori ' + s.errori[0][:60])
    s.c.close(); return ' + '.join(e)
def stesso(b):
    s = Caso(b); s.uno_dentro(); d = s.apri(); n = 0
    for k in range(20):
        x, y = (s.a, d) if k % 2 else (d, s.a); crea(x, 'c%d' % k, 'scambio %d' % k); n += bool(attesa(lambda: y.wait_for_function("i => !!Stato.prendi(i)", arg='c%d' % k, timeout=5000)))
    s.c.close(); return '%d su 20 passano' % n
def vecchia(b):
    """La finestra ferma ha la versione di prima: il suo codice non conosce l'epoca."""
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    s = Caso(b); s.uno_dentro(); P = os.environ['PRIMA']; s.c.route('**/*', lambda r: r.fallback()); f = s.c.new_page()
    def serve(r):
        u = r.request.url.split('?')[0]
        if not u.startswith(base): return r.fallback()
        p = os.path.join(P, u[len(base):] or 'index.html'); r.fulfill(path=p) if os.path.isfile(p) else r.fallback()
    f.route('**/*', serve); f.goto(base + 'index.html'); s.pronta(f); assert f.evaluate('() => DB.epoca') is None
    s.a.close(); s.a = s.apri(); f.evaluate('() => { window.__prima = 1; }'); f.evaluate(SENTI, [MS, SCRIVE]); r = entra_due(s)
    if r[2] != 'due@example.com': s.c.close(); return 'DUE fermato'
    sveglia(s, f); sincro(s, s.a); s.a.reload(); s.pronta(s.a); sincro(s, s.a); e = 'FUGA' if 'di UNO' in s.su('due') else '0 fughe'; s.c.close(); return e
def legge(b):
    """L'app di prima, ancora aperta altrove, legge una copia d'emergenza firmata; poi si riapre quella nuova."""
    s = Caso(b); s.uno_dentro(); P = os.environ['PRIMA']; f = s.c.new_page()
    def serve(r):
        u = r.request.url.split('?')[0]; p = os.path.join(P, u[len(base):] or 'index.html')
        r.fulfill(path=p) if u.startswith(base) and os.path.isfile(p) else r.fallback()
    s.a.evaluate("() => { const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function () { throw new DOMException('piena', 'QuotaExceededError'); }; void Stato.salva({ id: 'fir', type: 'appunto', updatedAt: 0, titolo: 'FIRMATA', testo: 'uguale' }); }")
    s.a.wait_for_function("() => (localStorage.getItem('imc-non-salvati') || '').includes('~di')"); c = s.a.evaluate("localStorage.getItem('imc-non-salvati')"); s.a.close(); f.on('pageerror', lambda e: s.errori.append(str(e)))
    f.route('**/*', serve); f.goto(base + 'index.html'); s.pronta(f); assert f.evaluate('() => DB.epoca') is None; f.evaluate('c => localStorage.setItem("imc-non-salvati", c)', c); f.reload(); s.pronta(f)
    e = ['la vecchia la legge' if attesa(lambda: f.wait_for_function("() => Stato.prendi('fir')?.testo === 'uguale'", timeout=5000)) else 'LA VECCHIA LA PERDE']; f.wait_for_function("() => !localStorage.getItem('imc-non-salvati')", timeout=8000); f.close()
    s.a = s.apri(); s.a.evaluate("() => { const r = Stato.prendi('fir'); r.testo = 'cambiata'; const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function () { throw new DOMException('piena', 'QuotaExceededError'); }; void Stato.salva(r); }"); s.a.wait_for_function("() => (localStorage.getItem('imc-non-salvati') || '').includes('cambiata')"); s.a.reload(); s.pronta(s.a)
    e.append('la nuova la riprende' if s.a.evaluate("() => Stato.prendi('fir').testo") == 'cambiata' else 'LA NUOVA LA PERDE'); e.append('errori ' + s.errori[0][:80] if s.errori else 'nessun errore'); s.c.close(); return ' + '.join(e)
F = {'annullata': annullata, 'bordo': lambda b: fuga(b, bordo=1500), 'vecchia-legge': legge, 'fuga': fuga, 'tre': lambda b: fuga(b, True), 'cancella': cancella, 'cancella-dalla-ferma': lambda b: cancella(b, True), 'normale': normale, 'pieno-ferma': lambda b: pieno(b, 'ferma'), 'pieno-entra': lambda b: pieno(b, 'entra'), 'chiusa': chiusa, 'pieno-ferma-dopo': lambda b: pieno(b, 'ferma-dopo'), 'stesso': stesso, 'vecchia-accanto': vecchia}
with sync_playwright() as p:
    b = p.chromium.launch()
    for _ in range(GIRI):
        try: print(F[MODO](b) + '|', flush=True)
        except Exception as e:
            import traceback; dove = [x.lineno for x in traceback.extract_tb(e.__traceback__) if x.filename.endswith('soglie.py') or x.filename == '<string>']; print('INTERROTTO riga %s ' % dove + str(e).replace('\n', ' ')[:160] + '|', flush=True)
    b.close()
srv.shutdown(); os._exit(0)
