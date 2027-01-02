"""Aiuti condivisi degli E2E (R15, U-121). Uso: `from comune import servi, chiudi_rete` (python mette test/ nel percorso).

- servi(): server statico di dist/ su una porta scelta dal sistema (porta 0): due test in parallelo, o un altro agente
  sulla stessa macchina, non si contendono più 8765/8767/... Restituisce (server, base) con base = 'http://HOST:PORTA/'.
- chiudi_rete(ctx): con IMC_RETE_CHIUSA=1 rifiuta ogni richiesta verso un host non locale (page.route), così un E2E
  non dipende da Internet e non parla con servizi veri per sbaglio. Da chiamare SUBITO dopo new_context, prima delle
  route finte del test: Playwright prova per prime le route registrate per ultime, quindi i finti Drive/AI vincono e
  il blocco vede solo ciò che nessun finto ha servito. pdf.js da cdnjs passa se il gancio PDFJS_DIR lo serve in locale.
- ruolo_url(url, ruolo): K-12, aggiunge `ruolo=ospite|owner` all'indirizzo (vale solo su 127.0.0.1/localhost/file:).
"""
import atexit, functools, glob, hashlib, http.server, io, os, re, secrets, shutil, subprocess, tempfile, threading, time
from urllib.parse import urlsplit

RADICE = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')  # IMC_TEST_DIST: prova una build fatta altrove (09/12)
LOCALI = ('127.0.0.1', '127.0.0.2', 'localhost', '[::1]')
RETE_CHIUSA = os.environ.get('IMC_RETE_CHIUSA') == '1'


# 25/12: ogni test ha la sua build dell'artefatto. build-artefatto.mjs cancella e riscrive la cartella: con dist-artefatto/ in comune, due test insieme se la toglievano a
# vicenda. La cartella nasce alla prima build e si cancella alla fine, anche se il test cade; quella di un test ucciso (nessuna uscita) la toglie il primo che passa dopo 6 ore
_ARTEFATTO = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist-artefatto'))
if not os.environ.get('IMC_ARTEFATTO_QUI'):   # c'è già: test lanciato da un altro test, usa la sua
    def _eta(d):
        try: return time.time() - os.path.getmtime(d)
        except FileNotFoundError: return 0   # l'ha appena tolta il suo test: niente da fare
    for _d in glob.glob(os.path.join(tempfile.gettempdir(), 'imc-artefatto-*')):
        if _eta(_d) > 6 * 3600: shutil.rmtree(_d, ignore_errors=True)
    os.environ['IMC_ARTEFATTO_QUI'] = os.path.join(tempfile.gettempdir(), 'imc-artefatto-%d-%s' % (os.getpid(), secrets.token_hex(6)))
    atexit.register(shutil.rmtree, os.environ['IMC_ARTEFATTO_QUI'], ignore_errors=True)


def artefatto():
    """La build dell'artefatto di questo test (la fa, se manca)."""
    d = os.environ['IMC_ARTEFATTO_QUI']
    if not os.path.exists(os.path.join(d, 'index.html')): subprocess.run(['node', 'build-artefatto.mjs'], cwd=os.path.dirname(_ARTEFATTO), check=True, capture_output=True)
    return d


PROPRIETARIO = 'proprietario@example.com'   # N149: indirizzo inventato, dominio riservato (RFC 2606). Nelle prove è lui l'account che l'app ammette
def _finto_proprietario():
    """N149 (02/01/2027): nelle prove nessun indirizzo vero. L'app ammette solo l'account di cui conosce l'hash: i server di prova danno app.js con l'hash di PROPRIETARIO
    al posto di quello vero (stessa lunghezza: byte e misure non cambiano). Vale per ogni prova che importa questo file, senza chiederlo: chi copia il finto Google da
    un'altra prova leggendone il testo (sync_tocco, libro_unione…) se lo dimenticava, e l'app rispondeva «non è autorizzato»."""
    G, vera, hash = http.server.SimpleHTTPRequestHandler, http.server.SimpleHTTPRequestHandler.send_head, []
    def impronta():   # come hashEmail() in src/06-drive.ts, alla prima richiesta
        if not hash:
            sale = 'imc-account-v1|'; h = hashlib.sha256((sale + PROPRIETARIO).encode()).hexdigest()
            for _ in range(2000): h = hashlib.sha256((sale + h).encode()).hexdigest()
            hash.append(h.encode())
        return hash[0]
    def testa(s):
        f = s.translate_path(s.path)
        if os.path.basename(f) not in ('app.js', 'anteprima.html') or not os.path.isfile(f): return vera(s)
        with open(f, 'rb') as x: corpo = re.sub(rb'(HASH_PROPRIETARIO\s*=\s*["\'])[0-9a-f]{64}', lambda m: m[1] + impronta(), x.read())
        s.send_response(200); s.send_header('Content-type', s.guess_type(f)); s.send_header('Content-Length', str(len(corpo)))
        s.send_header('Last-Modified', s.date_time_string(os.path.getmtime(f))); s.end_headers(); return io.BytesIO(corpo)
    G.send_head = testa
_finto_proprietario()


def servi(radice=RADICE, host='127.0.0.1'):
    """Serve `radice` in HTTP/1.1 su host:porta libera, in un thread. Restituisce (srv, 'http://host:porta/'). dist-artefatto/ diventa la build di questo test."""
    if os.path.realpath(radice) == _ARTEFATTO: radice = artefatto()
    if os.environ.get('IMC_TEST_DIST') and os.path.realpath(radice) == os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')): radice = RADICE   # 24/12: chi scriveva «dist» a mano ignorava IMC_TEST_DIST, e un confronto fra due build misurava due volte la stessa
    http.server.ThreadingHTTPServer.request_queue_size = 128   # Windows: coda più ampia per i caricamenti in parallelo
    gestore = type('Gestore', (http.server.SimpleHTTPRequestHandler,), {'protocol_version': 'HTTP/1.1', 'log_message': lambda *a: None})
    srv = http.server.ThreadingHTTPServer((host, 0), functools.partial(gestore, directory=radice))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://%s:%d/' % (host, srv.server_address[1])


def locale(url):
    """True per data:, blob:, file: e per gli host di prova (127.0.0.x, localhost, *.localhost)."""
    s = urlsplit(url)
    if s.scheme in ('data', 'blob', 'file', 'about', 'chrome-extension'): return True
    h = (s.hostname or '').lower()
    return h in LOCALI or h.startswith('127.') or h.endswith('.localhost')


def chiudi_rete(ctx, forza=False):
    """Con IMC_RETE_CHIUSA=1 (o forza=True) blocca gli host non locali. Restituisce la lista degli indirizzi bloccati."""
    bloccati = []
    if not (RETE_CHIUSA or forza): return bloccati
    pdfjs = bool(os.environ.get('PDFJS_DIR'))
    def filtro(r):
        u = r.request.url
        if locale(u) or (pdfjs and u.startswith('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/')): r.fallback(); return
        bloccati.append(u); r.abort('blockedbyclient')
    ctx.route('**/*', filtro)
    return bloccati


def ruolo_url(url, ruolo):
    """K-12: 'http://h/index.html#x' → 'http://h/index.html?ruolo=ospite#x'."""
    base, _, frammento = url.partition('#')
    return base + ('&' if '?' in base else '?') + 'ruolo=' + ruolo + ('#' + frammento if frammento else '')


def attendi_async(pg, condizione, arg=None, timeout=10000):
    """Aspetta una condizione ASINCRONA in pagina (es. «async (id) => (await CodaQuiz.lista(...)).some(...)»).
    08/12: `pg.wait_for_function("async ...")` NON aspetta: la promessa restituita conta come «vera» e l'attesa passa subito
    (provato: `wait_for_function("async () => false")` non va in timeout). Qui la condizione gira in pagina in un ciclo
    (ogni 100 ms) e scrive l'esito in window; si aspetta quel valore. Nessuna attesa fissa."""
    k = '__attesa_%d' % attendi_async.n; attendi_async.n += 1
    pg.evaluate("""([k, arg, ms]) => { window[k] = false; const f = %s, fine = Date.now() + ms;
      (async () => { while (Date.now() < fine) { try { if (await f(arg)) { window[k] = true; return; } } catch (e) { /* si riprova */ }
        await new Promise(r => setTimeout(r, 100)); } })(); }""" % condizione, [k, arg, timeout])
    pg.wait_for_function('k => window[k] === true', arg=k, timeout=timeout + 1000)
attendi_async.n = 0


def attesa(fn, *a, **k):
    """Audit 17/12 n. 13: un'attesa di Playwright come CONTROLLO. Esegue fn(*a, **k) (wait_for_function, wait_for_selector,
    locator.wait_for, expect(...).to_*, attendi_async…) e restituisce True se riesce, False se scade o fallisce, senza eccezione.
    Al posto di «attesa; ok(True, msg)» si scrive ok(attesa(...), msg): il FAIL dice quale passo non è arrivato e il test
    prosegue. Al posto di «try: attesa / except: pass» (attesa tollerante seguita da un controllo) si scrive attesa(...).
    Il motivo dell'ultimo fallimento resta in attesa.errore, per i messaggi."""
    try:
        fn(*a, **k); attesa.errore = ''; return True
    except Exception as e:   # noqa: BLE001 — TimeoutError di Playwright o predicato che lancia: per il test è «non arrivato»
        attesa.errore = str(e).split('\n')[0][:200]; return False
attesa.errore = ''


def finche(pg, vero, secondi=10):
    """26/12: aspetta una condizione tenuta in Python (richieste viste, liste riempite dagli eventi della pagina), controllata a ogni fotogramma. Ritorna se si è avverata."""
    fine = time.monotonic() + secondi
    while not vero():
        if time.monotonic() > fine: return False
        pg.evaluate("() => new Promise(r => requestAnimationFrame(r))")
    return True

def guardia(pagina, secondi=60):
    """24/12: `evaluate` e `close` di Playwright non hanno un tempo massimo: su una scheda che si ricarica possono restare appesi e il test muore dopo 600 s senza dire dove.
    Dopo `secondi` nello stesso passo stampa riga, comando e ultimi caricamenti della pagina, e chiude con errore. Sta fuori dalla pagina: durante una ricarica lì dentro non gira niente."""
    import sys, threading, time
    g = guardia.__dict__
    if 'passo' not in g:
        g['passo'], g['pagine'] = None, []
        def veglia():
            while True:
                time.sleep(1); p = g['passo']
                if p and time.time() - p[0] > p[1]:
                    print(' FAIL fermo da %d s alla riga %s: %s\n%s' % (p[1], p[2], p[3], '\n'.join('        %s: %s' % (k, ', '.join(l[-6:])) for k, l in g['pagine'][-6:])), flush=True); os._exit(1)
        threading.Thread(target=veglia, daemon=True).start()
    storia = []; g['pagine'].append((pagina.evaluate("() => document.title || location.pathname") + ' n. %d' % (len(g['pagine']) + 1), storia))
    ora = lambda che: lambda *_: storia.append(time.strftime('%H:%M:%S ') + che)
    for ev, che in (('framenavigated', 'ricaricata'), ('load', 'pronta'), ('crash', 'CADUTA'), ('close', 'chiusa')): pagina.on(ev, ora(che))
    def avvolgi(nome, fn):
        def f(*a, **k):
            prima = g['passo']; g['passo'] = (time.time(), secondi, sys._getframe(1).f_lineno, nome + ' ' + str(a[0] if a else '')[:160])
            try: return fn(*a, **k)
            finally: g['passo'] = prima
        return f
    for nome in ('evaluate', 'close', 'wait_for_function'): setattr(pagina, nome, avvolgi(nome, getattr(pagina, nome)))
    return pagina


def gsi_pronto(pg, secondi=15):
    """19/12 (instabili p0_record_opachi & co.): con pg.clock.install() l'orologio finto muove i timer, ma la libreria Google
    (<script> gsi/client, servito dalla route finta) arriva in tempo REALE con il suo onload. aspetta() faceva 100 giri da
    100 ms finti, circa 1 s reale: su un runner carico lo script arrivava dopo e la sync restava «spento». Qui si aspetta in
    tempo reale (fino a `secondi`) il segnale del Google finto: window.__gsiPronto, messo da initTokenClient, che l'app chiama
    solo dopo l'onload dello script. (Resource Timing non serve: Chromium non registra le richieste servite da una route.)"""
    import time
    fine = time.monotonic() + secondi
    while not pg.evaluate('() => !!window.__gsiPronto'):
        if time.monotonic() > fine: return False
        attesa(pg.wait_for_event, 'requestfinished', timeout=200)   # torna alla prima richiesta finita, al più dopo 200 ms reali
    return True


def accedi(pg, secondi=15):
    """26/12 (rosso di altro_account in CI): «Accedi» toccato prima che lo script di Google sia arrivato dice solo «tocca di nuovo tra un secondo», e il test aspettava
    invano una sync mai partita. Qui lo script si aspetta davvero, poi UN tocco solo. Il Google finto deve mettere window.__gsiPronto (vedi gsi_pronto)."""
    if not gsi_pronto(pg, secondi): raise AssertionError('lo script di Google non è arrivato in %d s: %s' % (secondi, pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio]')))
    pg.evaluate('() => { Drive.login(); }')


def voce_penna(pg, testo):
    """F (09/12): opzioni della penna, sfondo, tutto schermo, lettura AI e PDF stanno nel ⋯ della barra della penna."""
    pg.locator('.mano-barra > .tendina-btn').click()
    pg.locator('.tendina-menu button', has_text=testo).first.click()


def apri_pieghe(pg):
    """19/12: il pilota di Progressi è sempre attivo e piega gli approfondimenti (.pr-piega). Si aspetta che abbia decorato
    la pagina (piega presente) e le si apre tutte, così i test leggono il testo come prima."""
    pg.wait_for_selector('.pr-piega', state='attached')
    pg.evaluate("document.querySelectorAll('.pr-piega').forEach(d => d.open = true)")


def scegli_materia(pg, dentro, nome):
    """U-035 M (11/12): i selettori delle materie partono da «Scegli la materia…» (prima la prima, in silenzio).
    Sceglie `nome` se c'è, altrimenti lo scrive come materia nuova (anche quando l'elenco è vuoto e c'è solo il testo)."""
    sel = pg.locator(dentro + ' .campo-materia select')
    if sel.count():   # l'ultimo: il foglio aperto per ultimo sta in fondo alla pagina
        if nome in sel.last.evaluate("s => [...s.options].map(o => o.textContent)"):
            sel.last.select_option(label=nome); return
        sel.last.select_option('__nuova__')
    pg.locator(dentro + ' input.campo-materia-nuova').last.fill(nome)

def azione_piano(pg, testo):
    """Redesign Piano (14/12): le azioni del piano stanno nel menu unico «⋯ Altre azioni del piano».
    Senza piano resta il pulsante «＋ Crea piano» dello stato vuoto.
    25/12 (N62): si tocca il bordo del pulsante, qui e nei test che chiudono un foglio e toccano subito sotto. Playwright tocca il centro, e due tocchi in 500 ms a meno di 24 px sono un doppio
    tocco: l'app scarta apposta il secondo (08-lungo.ts, A-8), e il test è rosso solo quando la macchina è veloce."""
    menu = pg.get_by_role('button', name='Altre azioni del piano')
    if menu.count():
        menu.first.click(position={'x': 6, 'y': 10}); pg.wait_for_selector('.tendina-menu')
        pg.locator('.tendina-menu button', has_text=testo).first.click()
    else:
        pg.locator('button', has_text=testo).first.click()


# 15/12/2026: la mascotte è predefinita e nasconde «Chiedi o aggiungi…». I test del campo di Oggi provano il percorso con la
# mascotte spenta dall'utente (imc-mascotte = '0'), che è quello in cui il campo esiste; non tocca una scelta già fatta.
MASCOTTE_SPENTA = "try { if (localStorage.getItem('imc-mascotte') === null) localStorage.setItem('imc-mascotte', '0'); } catch (e) {}"

# 25/12/2026: il piano di partenza finisce alla vigilia del secondo appello. Chi misura l'aspetto delle sue voci (codici nel Mese, azioni in Agenda) dopo non ne trovava più:
# l'orologio della pagina parte da un giorno che ne ha. Solo per prove di aspetto: chi prova le date se le sceglie da sé.
def provate(dom, *frasi):
    """N79 (31/12): le domande finte di una lezione con la «prova», la frase della spiegazione finta che dà la risposta: senza, l'app le scarta se la spiegazione non le regge.
    Una frase vale per tutte; più frasi: una per domanda, l'ultima anche per il «Perché…?»."""
    l = dom.get('domande', []) + ([dom['perche']] if dom.get('perche') else [])
    for k, d in enumerate(l): d.setdefault('prova', frasi[min(k, len(frasi) - 1)])
    return dom

def giorno_con_piano(ctx, quando='2026-12-25T10:00:00+01:00'):
    ctx.add_init_script("{const D=Date,k=D.parse('%s')-D.now();window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}" % quando)

# 21/12/2026 (O2 di C, ok dell'utente): attese «animazioni finite». Un'animazione infinita (spinner .btn[aria-busy], .audio-giro, Wind in
# mano o in ascolto, rimbalzo) non finisce mai: aspettarla dava un timeout. Un'animazione «both/forwards» finita resta in getAnimations()
# come «finished»: contare la lunghezza non bastava. Si aspetta che nessuna animazione FINITA sia ancora in corso.
FERMA = "(a => a.playState !== 'running' || (a.effect && a.effect.getComputedTiming().iterations === Infinity))"
class Vero:
    """Un browser con la sua cartella su disco a ogni caso, come quello di chi studia. Le finestre temporanee di WebKit (`new_context`, come la navigazione privata) rifiutano i Blob in IndexedDB, e a ogni ricarica svuotano `caches`, anche su una pagina vuota (28/12)."""
    def __init__(s, m): s.m = m
    def new_context(s, **k): return s.m.launch_persistent_context(tempfile.mkdtemp(), **k)
    def close(s): pass
FERMO = "() => document.getAnimations().every(" + FERMA + ")"
def abbina(pg, k, testo):
    """Quiz «Collegamento» (22/12): collega la voce `k` a sinistra alla casella di destra con quel testo, con i tocchi di chi usa l'app.
    Una voce già collegata, toccata, scioglie il suo legame e resta scelta."""
    s = pg.locator('[data-abb="s%d"]' % k); s.click()
    if s.get_attribute('aria-pressed') != 'true': raise AssertionError('voce %d non scelta' % k)
    pg.locator('[data-abb^=d]').filter(has=pg.get_by_text(testo, exact=True)).first.click()

def fermo(sel, sotto=False):
    """Come FERMO, solo per gli elementi `sel` (con `sotto` anche i discendenti); vero anche se non ce n'è nessuno."""
    return "() => [...document.querySelectorAll(%r)].every(e => e.getAnimations(%s).every(%s))" % (sel, '{ subtree: true }' if sotto else '', FERMA)


def pdf_testo(pagine, schema=None, etichette=None):
    """157: PDF minimo con testo vero (niente OCR) (Helvetica 14). `schema`: albero dei segnalibri [(titolo, pagina da 1, [figli])]; `etichette`: /PageLabels /Nums."""
    n = len(pagine); ogg = [None, None]
    pag_id = [3 + 2 * i for i in range(n)]
    for i, righe in enumerate(pagine):
        flusso = ' '.join('BT /F1 14 Tf 72 %d Td (%s) Tj ET' % (720 - 20 * k, r) for k, r in enumerate(righe))
        ogg += ['<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>' % (3 + 2 * n, 4 + 2 * i),
                '<< /Length %d >>\nstream\n%s\nendstream' % (len(flusso), flusso)]
    ogg.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    extra = ''
    if schema:
        rad = len(ogg) + 1; ogg.append(None)
        def nodi(lista, padre):
            ids = []
            for t, p, f in lista:
                ids.append(len(ogg) + 1); ogg.append(None)
            for k, (t, p, f) in enumerate(lista):
                me = ids[k]; s = '<< /Title (%s) /Parent %d 0 R /Dest [%d 0 R /Fit]' % (t, padre, pag_id[p - 1])
                if k: s += ' /Prev %d 0 R' % ids[k - 1]
                if k + 1 < len(ids): s += ' /Next %d 0 R' % ids[k + 1]
                if f:
                    fi = nodi(f, me); s += ' /First %d 0 R /Last %d 0 R /Count %d' % (fi[0], fi[-1], len(fi))
                ogg[me - 1] = s + ' >>'
            return ids
        top = nodi(schema, rad)
        ogg[rad - 1] = '<< /Type /Outlines /First %d 0 R /Last %d 0 R /Count %d >>' % (top[0], top[-1], len(top))
        extra += ' /Outlines %d 0 R' % rad
    if etichette: extra += ' /PageLabels << /Nums [%s] >>' % etichette
    ogg[0] = '<< /Type /Catalog /Pages 2 0 R%s >>' % extra
    ogg[1] = '<< /Type /Pages /Kids [%s] /Count %d >>' % (' '.join('%d 0 R' % x for x in pag_id), n)
    d = bytearray(b'%PDF-1.4\n'); off = []
    for i, o in enumerate(ogg, 1): off.append(len(d)); d.extend(('%d 0 obj\n%s\nendobj\n' % (i, o)).encode('latin-1'))
    x = len(d); d.extend(('xref\n0 %d\n0000000000 65535 f \n' % (len(ogg) + 1)).encode())
    for o in off: d.extend(('%010d 00000 n \n' % o).encode())
    d.extend(('trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(ogg) + 1, x)).encode())
    return list(d)


WIND = 'dialog.con-wind[open] .masc-tasto'
def wind(pg, titolo='Wind di prova'):
    """18/12 (Fase 1): Wind non sta più sulle schermate principali, solo nei visori marcati con conWind (lettore, quiz, lezione).
    Apre un visore con Wind se non ce n'è uno aperto e restituisce il tasto."""
    pg.wait_for_function("() => typeof Mascotte !== 'undefined' && Mascotte.accesa", timeout=30000)
    if not pg.locator(WIND).count():
        pg.evaluate("t => { conWind(visore(t)); }", titolo)
        pg.wait_for_selector(WIND, timeout=8000)
    return pg.locator(WIND).first


def aiuti_con_archivio():
    """19/12: sorgente di src/su-richiesta/07-aiuti.ts più le righe NOVITA spostate in test/novita_archivio.json (in app ne restano 12),
    scritte come in TS (['data', 'testo', ['voci']], apostrofi con \\'): i test che cercano una riga NOVITA vecchia la trovano lì."""
    import json as _json
    qui = os.path.dirname(os.path.abspath(__file__))
    src = open(os.path.join(qui, '..', 'src', 'su-richiesta', '07-aiuti.ts'), encoding='utf-8').read()
    arch = _json.load(open(os.path.join(qui, 'novita_archivio.json'), encoding='utf-8'))
    return src + '\n' + '\n'.join("    ['%s', '%s', [%s]]," % (d, t.replace("'", "\\'"), ', '.join("'%s'" % v for v in vv)) for d, t, vv in arch)


def chiudi_fogli(pg, n=3):
    """19/12 (Fase 1 punto 6): Esc finché non resta nessun foglio aperto. La scelta della voce si apre sopra il foglio
    «Suoni e voce» di Aspetto: un solo Esc chiude quella in cima e lascia l'altro."""
    for _ in range(n):
        if not pg.locator('.foglio-sfondo').count(): return
        pg.keyboard.press('Escape'); pg.wait_for_timeout(250)
    pg.wait_for_selector('.foglio-sfondo', state='detached')


def ai_libri(pg, nome=None, timeout=30000):
    """Biblioteca a cartelle (23/12/2026): dalla pagina aperta alla riga del libro `nome` (senza nome: il primo), toccando i riquadri come lo studente.
    Il percorso sta solo qui. Se la riga c'è già non fa niente; se il libro non c'è, fallisce per tempo scaduto."""
    pg.wait_for_function("n => { return typeof BibliotecaPagina !== 'undefined' && document.querySelector('.bib-centro') && Stato.tutti('libro').some(x => (x.pdf || []).length && x.nome.includes(n)); }", arg=nome or '', timeout=timeout)
    # i riquadri da toccare, in ordine: nessuno se la riga è già a schermo, prima «Biblioteca» se è aperta un'altra cartella
    passi = pg.evaluate("""n => { if ([...document.querySelectorAll('.bib-riga')].some(r => r.textContent.includes(n))) return [];
      const l = Stato.tutti('libro').find(x => (x.pdf || []).length && x.nome.includes(n)), giu = Cartelle.percorso(Cartelle.di(l.id)).map(c => c.id); return document.querySelector('.bc-perc') ? ['', ...giu] : giu; }""", nome or '')
    for c in passi:
        pg.locator('%s[data-dest="%s"]' % ('.bc-cart' if c else '.bc-perc ', c.replace('"', '\\"'))).click(); pg.wait_for_function("c => document.querySelector('.bib-centro')?.dataset.qui === c", arg=c)
    pg.locator('.bib-riga', has_text=nome or '').first.wait_for(timeout=timeout)


def disco(pg, come='libero'):
    """23/12: la memoria del dispositivo per le prove di «salvato». 'pieno' rifiuta ogni scrittura, 'muto' non risponde mai finché non torna 'libero' (le scritture in attesa partono allora, e si tocca «Riprova»)."""
    pg.evaluate("""come => { const vera = window.__salvaDB = window.__salvaDB || DB.salva, attesa = window.__inAttesa = window.__inAttesa || [];
      DB.salva = come === 'pieno' ? () => Promise.reject(new DOMException('piena', 'QuotaExceededError')) : come === 'muto' ? l => new Promise((ok, ko) => attesa.push(() => vera(l).then(ok, ko))) : vera;
      if (come === 'libero') { attesa.splice(0).forEach(f => f()); void Stato.ritenta(); } }""", come)


def ricalcolo_pronto(pg, timeout=60000):
    """L'anteprima di «Ricalcola» (07-ricalcola.ts) ha finito il conto, scala dei tagli compresa, e «Conferma» riceve i tocchi (R46: `.ric-fermo` = mezzo secondo di pausa dopo ogni «Conferma»)."""
    pg.wait_for_function("() => document.querySelector('.ric-esito > section') && !document.querySelector('.ric-attesa, .ric-fermo')", timeout=timeout)


def conferma_ricalcolo(pg):
    """«Conferma» come l'utente: se qualcosa resta fuori il primo tocco apre l'elenco, il secondo salva. Rende quanti argomenti erano fuori."""
    ricalcolo_pronto(pg); fuori = int(pg.locator('.ric-num strong').nth(2).inner_text()); b = pg.locator('.foglio-testa button.forte', has_text='Conferma').last
    b.click()
    if fuori: pg.locator('[data-ric=fuori][open]').wait_for(); ricalcolo_pronto(pg); b.click()
    pg.wait_for_function("() => !document.querySelector('.ric')", timeout=60000)
    return fuori


def dito(pg):
    """Il dito sullo schermo: tocca('touchStart' | 'touchMove' | 'touchEnd', x, y). In Chromium è un tocco vero (sessione CDP); in WebKit, dove quella sessione non c'è, sono gli stessi eventi creati dalla pagina: provano chi li ascolta, non lo scorrimento del browser."""
    if pg.context.browser.browser_type.name == 'chromium':
        cdp = pg.context.new_cdp_session(pg); return lambda tipo, x, y: cdp.send('Input.dispatchTouchEvent', {'type': tipo, 'touchPoints': [] if tipo == 'touchEnd' else [{'x': x, 'y': y}]})
    return lambda tipo, x, y: pg.evaluate("""([tipo, x, y]) => { if (tipo === 'touchStart') window.__sotto = document.elementFromPoint(x, y); const p = { clientX: x, clientY: y, identifier: 1, target: __sotto }, e = new Event(tipo.toLowerCase(), { bubbles: true, cancelable: true });
      Object.assign(e, { touches: tipo === 'touchEnd' ? [] : [p], targetTouches: tipo === 'touchEnd' ? [] : [p], changedTouches: [p] }); __sotto.dispatchEvent(e); }""", [tipo, x, y])


# Aiuti per le prove «l'app va dietro o viene chiusa» (26/12/2026, R29). Solo eventi standard, nessuna sessione CDP: girano anche in WebKit, il motore di iPhone e iPad.
# Tre uscite: «dietro, disco lento» = passa in secondo piano con le scritture ancora aperte e il sistema la toglie (senza pagehide, come fa iOS); «dietro» = lo stesso col disco
# com'è; «via» = si va davvero su un'altra pagina, con il pagehide del browser. In secondo piano è simulato solo il segnale (visibilitychange): il resto è il browser.
USCITE = ('dietro, disco lento', 'dietro', 'via')
LENTA = """ms => { const tx0 = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (st, modo, ...a) { const t = tx0.call(this, st, modo, ...a);
  if (modo === 'readwrite') { const s = t.objectStore([].concat(typeof st === 'string' ? st : [...st])[0]), z = Date.now(), gira = () => { if (Date.now() - z < ms) try { s.count().onsuccess = gira; } catch (_) {} }; gira(); } return t; }; }"""
DIETRO = """() => { for (const [k, v] of [['visibilityState', 'hidden'], ['hidden', true]]) Object.defineProperty(document, k, { get: () => v, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"""
def apri_app(ctx, url):
    pg = ctx.new_page(); pg.er = []; pg.on('pageerror', lambda e: pg.er.append(str(e))); pg.goto(url); pg.wait_for_selector('.tabbar'); return pg
def testimone(pg):   # già sul disco prima di cominciare: se manca dopo, è la prova a non funzionare in questo browser, non l'app
    pg.evaluate("async () => { localStorage.setItem('prova-testimone', 'si'); Stato.salva({ id: 'ap-testimone', type: 'appunto', titolo: 'Testimone', testo: 'Era già salvato.', creato: '2026-12-25' }); await Stato.scritto(); }")
def esci_e_riapri(ctx, pg, uscita, url):
    """Chiude nel modo chiesto e riapre: (pagina nuova, il testimone c'è, errori di prima)."""
    if uscita == 'via': pg.goto('about:blank')
    else: pg.evaluate(DIETRO)
    er = pg.er; pg.close(); nuova = apri_app(ctx, url)
    return nuova, nuova.evaluate("() => localStorage.getItem('prova-testimone') === 'si' && !!Stato.prendi('ap-testimone')"), er
