"""25/12/2026 (dalla caccia dopo 6g.1.ab: «dall'errore al sistema»): dove l'app svuota il dispositivo da sola, ciò che cambia fra il controllo e la cancellazione non si perde. 360 px, Drive finto, dati inventati.
- V1 cambio di account: una modifica dell'account di prima fatta dopo il controllo, da questa finestra (a) o da un'altra (b): ci si ferma e si dice, il dato resta; V2 senza modifiche il cambio procede e svuota.
- V3 «Salva e scollega» da un altro dispositivo: modifica (a) durante l'invio, (b) dopo i controlli, (c) dopo i controlli da una seconda finestra: arriva su Drive, poi il dispositivo si svuota ed esce;
- V4 un dispositivo fermo si scollega al primo giro, anche se chi lo chiede ha l'app di prima (IMC_BASE_DIST); V5 uno che cambia di continuo non resta in un giro di invii e non perde niente;
- V6 l'invio non riesce: l'impronta «spedito» non si scrive e non si svuota; V7 app chiusa fra l'invio e lo svuotamento: alla riapertura niente è perso e lo scollegamento si completa;
- V8 «Scollega subito» resta com'era: non manda niente e si svuota anche con modifiche.
Uso: python3 test/svuota_account.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, a_mano, dispositivo, sync, tutto_su, crea, vede

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
SALVA = "async id => { await Stato.salva({ id, type: 'task', updatedAt: 0, titolo: id }); await Stato.scritto(); }"
CAMBIO = "() => Privacy.primaDiUnire('altra@prova.it').then(v => 'svuotato:' + v, e => e.message)"
with sync_playwright() as p:
    b = p.chromium.launch()
    def app():
        d = Drive(); pg = dispositivo(b, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => Drive.sincronizza(true)"); pg.wait_for_function("() => Drive.stato.sync === 'ok'")
        pg.evaluate(SALVA, 'prima'); pg.evaluate("async () => { await caricaChunk('proteggi.js', () => typeof Proteggi !== 'undefined'); for (let i = 0; i < 20 && Drive.nonSpediti(Drive.stato.email); i++) { await Drive.sincronizza(false); await new Promise(r => setTimeout(r, 200)); } }"); return d, pg
    d, pg = app(); r = pg.evaluate(CAMBIO); ok(r == 'svuotato:true' and not pg.evaluate("() => !!Stato.prendi('prima')") and 'prima' in d.record(), 'V2 tutto su Drive: il cambio procede e svuota', r); pg.context.close()
    for n in 'ab':
        d, pg = app(); due = dispositivo(b, BASE, d, ctx=pg.context) if n == 'b' else None
        if due: due.evaluate("() => { window.__senzaRete = true; }")
        pg.evaluate("() => { const v = Proteggi.cambio; window.__k = 0; Proteggi.cambio = async e => { await v(e); if (!__k++) { __pausa = 1; await new Promise(r => { window.__via = r; }); } }; window.__pausa = 0; window.__r = 0; (%s)().then(x => { window.__r = x; }); }" % CAMBIO); pg.wait_for_function('() => window.__pausa')
        (due or pg).evaluate(SALVA, 'tardi'); pg.evaluate('() => __via()'); pg.wait_for_function('() => window.__r', timeout=30000); r = pg.evaluate('() => __r'); c = pg.evaluate("() => !!Stato.prendi('tardi')")
        ok(c and '1 modifica' in r and 'Rientra con' in r, 'V1 (%s) modifica dopo il controllo: ci si ferma, si dice, il dato resta' % n, [r, c]); pg.context.close()
    vecchia = os.environ.get('IMC_BASE_DIST'); srv2, BASE2 = servi(vecchia) if vecchia else (None, BASE)
    def coppia(modo=True, base=BASE):
        d = Drive(); x, c = dispositivo(b, base, d), dispositivo(b, BASE, d); a_mano(x); a_mano(c); sync(x); tutto_su(c); tutto_su(x)
        x.evaluate("async ([i, m]) => { const r = Stato.prendi(i); r.revocato = m; await Stato.salva(r); }", [c.evaluate('() => Privacy.idDispositivo()'), modo]); tutto_su(x); return d, x, c
    uscito = lambda c: c.wait_for_function('() => !Drive.collegato', timeout=30000)
    invii = lambda d: sum(r.startswith(('POST', 'PATCH')) and '/upload/' in r for r in d.log)
    FERMA = "async () => { await Privacy.conAltrui(); const v = Stato.svuotaLocale; Stato.svuotaLocale = async function (...x) { if (!window.__f) { window.__f = 1; await new Promise(k => { window.__v = k; }); } return v.apply(this, x); }; }"
    LENTO = "() => { const v = window.fetch; window.fetch = async (...x) => { const r = await v(...x); if (String(x[0]).includes('/upload/') && !window.__f) { window.__f = 1; await new Promise(k => { window.__v = k; }); } return r; }; }"
    for n, come, due in (('a', LENTO, False), ('b', FERMA, False), ('c', FERMA, True)):
        try:
            d, x, c = coppia(); w = dispositivo(b, BASE, d, ctx=c.context) if due else None
            if w: w.add_init_script('window.__senzaRete = true;'); w.evaluate("() => { window.__senzaRete = true; }")   # anche dopo che si è ricaricata: se no si scollega pure lei, e questa finestra si ricarica mentre la si guarda
            c.evaluate(come); crea(c, 'prima', 'x'); c.evaluate("() => { void Drive.sincronizza(false); }"); c.wait_for_function('() => window.__f', timeout=20000); crea(w or c, 'tardi', 'x'); c.evaluate('() => __v()'); uscito(c)
            ok({'prima', 'tardi'} <= set(d.record()) and vede(c, 'tardi') is None, 'V3 (%s) «Salva e scollega»: la modifica dell’ultimo istante è su Drive, poi si svuota' % n, ['tardi' in d.record(), vede(c, 'tardi')]); x.context.close(); c.context.close()
        except Exception as e: ok(False, 'V3 (%s) si è fermata prima della fine' % n, str(e)[:160])   # ogni caso da solo: senza la correzione V3 si fermava qui e V7 non girava mai
    d, x, c = coppia(base=BASE2); crea(c, 'solo', 'x'); d.log.clear(); sync(c); n = c.evaluate('() => Drive.collegato'); ok(not n and 'solo' in d.record() and vede(c, 'solo') is None, 'V4 dispositivo fermo: scollegato al primo giro%s' % (' (lo chiede l’app di prima)' if vecchia else ''), [n, 'solo' in d.record()]); x.context.close(); c.context.close()
    d, x, c = coppia(); c.evaluate("() => { let n = 0; const v = Stato.svuotaLocale; Stato.svuotaLocale = async function (...a) { void Stato.salva({ id: 'n' + n++, type: 'task', updatedAt: 0, titolo: 'x' }); await Stato.scritto(); window.__n = n; return v.apply(this, a); }; }"); d.log.clear(); c.evaluate("() => { void Drive.sincronizza(false); }"); c.wait_for_function('() => window.__n >= 2', timeout=30000); q = invii(d); n = c.evaluate('() => __n')
    ok(q <= 3 * n + 2 and c.evaluate("() => !!Stato.prendi('n0') && Drive.collegato"), 'V5 cambia di continuo: un invio ogni 3 secondi circa, niente perso (%d invii in %d giri)' % (q, n), c.evaluate('() => Drive.stato.messaggio')); x.context.close(); c.context.close()
    d, x, c = coppia(); crea(c, 'solo', 'x'); era = c.evaluate("() => localStorage.getItem('imc-spedito')"); d.prima = lambda m, u, k: (500, 'guasto') if u.startswith('/upload/') else None; sync(c)
    ok(vede(c, 'solo') is not None and c.evaluate("() => localStorage.getItem('imc-spedito')") == era and c.evaluate('() => Drive.nonSpediti(Drive.stato.email)') > 0, 'V6 invio non riuscito: non si svuota e niente risulta spedito'); d.prima = None; sync(c); uscito(c); ok('solo' in d.record(), 'V6 al giro dopo parte e si scollega'); x.context.close(); c.context.close()
    try:
        d, x, c = coppia(); c.evaluate(FERMA); crea(c, 'solo', 'x'); c.evaluate("() => { void Drive.sincronizza(false); }"); c.wait_for_function('() => window.__f', timeout=20000); crea(c, 'tardi', 'x')
        # 25/12: alla riapertura l'app spedisce e si scollega da sola: con gli invii fermi finché non si è guardato, il controllo non dipende da chi arriva prima
        d.prima = lambda m, u, k: (500, 'guasto') if u.startswith('/upload/') else None; c.reload(); c.wait_for_selector('.tabbar'); qui = vede(c, 'solo') is not None and vede(c, 'tardi') is not None; d.prima = None
        c.evaluate("() => { void Drive.sincronizza(true); }"); uscito(c); ok(qui and {'solo', 'tardi'} <= set(d.record()) and vede(c, 'solo') is None, 'V7 app chiusa prima di svuotare: riaperta c’è tutto, poi si spedisce e si scollega', [qui, 'tardi' in d.record()]); x.context.close(); c.context.close()
    except Exception as e: ok(False, 'V7 si è fermata prima della fine', str(e)[:160])   # ogni caso da solo: senza la correzione V3 si fermava qui e V7 non girava mai
    # V9 (25/12, rilievo di D): si scrive in un appunto, coi tasti, mentre un altro dispositivo ha chiesto lo scollegamento
    for modo in (True, 'subito'):
        d, x, c = coppia(modo); crea(c, 'ap', 'Lezione', 'appunto', testo=''); c.evaluate("() => { apriAppunto(Stato.prendi('ap')); }"); t = c.locator('.appunto-testo'); t.click(); c.keyboard.type('Il nervo'); c.evaluate("() => { void Drive.sincronizza(false); }")
        tutto = 'Il nervo vago scende nel collo.'; c.keyboard.type(tutto[8:], delay=60); uscito(c); c.keyboard.type(' dopo'); c.evaluate("() => new Promise(r => { const f = performance.now() + 2000, g = () => performance.now() > f ? r() : requestAnimationFrame(g); g(); })")
        r = (d.record().get('ap') or {}).get('testo'); q = c.evaluate("async () => [document.querySelectorAll('dialog[open]').length, (await DB.apri()).filter(r => r.type === 'appunto').length, document.body.inert]")
        ok(q == [0, 0, False] and (r == tutto if modo is True else r != tutto), 'V9 (%s) appunto aperto mentre si scrive: %s, e qui non resta' % ('salva' if modo is True else 'subito', 'su Drive c’è tutto' if modo is True else 'non parte'), [r, q]); x.context.close(); c.context.close()
    # V10 (6g.1.at): si cambia ancora mentre dati.json sale, sullo stesso record che la schermata ha in mano: la versione nuova risultava già su Drive e non partiva più
    CAMBIA = "() => { const a = Stato.prendi('ap'); a.testo = 'inizio e fine'; void Stato.salva(a); __v(); }"
    DATI = LENTO.replace("includes('/upload/')", "includes('/upload/') && String(x[0]).includes(JSON.parse(localStorage.getItem('imc-idDati') || '0') || '?')"); assert DATI != LENTO   # proprio dati.json, non il backup del giorno
    for modo in ('sync', 'elimina', 'esci', 'scollega'):
        if modo == 'scollega': d, x, c = coppia()
        else: d, x = Drive(), None; c = dispositivo(b, BASE, d); a_mano(c); sync(c); c.wait_for_function("() => !!Stato.prendi('pk-piano-raffinamento') && !!Stato.prendi('pk-step-3')"); tutto_su(c)   # i pacchetti del sito, arrivati dopo l'accesso, farebbero partire un invio in più
        crea(c, 'ap', 'L', 'appunto', testo='inizio')
        if modo != 'scollega': tutto_su(c); c.evaluate("() => { const a = Stato.prendi('ap'); a.testo = 'inizio e'; void Stato.salva(a); }")   # il giro breve: Drive già letto, backup di oggi già fatto
        c.evaluate(DATI); c.evaluate("() => { void %s; }" % ('Privacy.esci(true)' if modo == 'esci' else 'Drive.sincronizza(false)')); c.wait_for_function('() => window.__f', timeout=20000)
        c.evaluate("() => { void Stato.elimina('ap'); __v(); }" if modo == 'elimina' else CAMBIA)
        if modo in ('sync', 'elimina'):
            c.wait_for_function("() => Drive.stato.sync !== 'incorso'"); ok(c.evaluate('() => Drive.nonSpediti(Drive.stato.email)') > 0, 'V10 (%s) cambiato durante l’invio: risulta ancora da spedire' % modo); sync(c); r = d.record()['ap']
            ok(r.get('deleted') if modo == 'elimina' else r.get('testo') == 'inizio e fine', 'V10 (%s) e alla sync dopo è su Drive' % modo, r); d.log.clear(); sync(c); sync(c); ok(invii(d) == 0, 'V10 (%s) poi, senza modifiche, nessun invio in più' % modo, invii(d))
        else:
            uscito(c); r = d.record()['ap'].get('testo'); ok(r == 'inizio e fine', 'V10 (%s) scritto durante l’invio: è su Drive prima di cancellare' % modo, r)
        c.context.close(); x and x.context.close()
    d, x, c = coppia('subito'); crea(c, 'segreto', 'x'); sync(c); uscito(c); ok('segreto' not in d.record() and vede(c, 'segreto') is None, 'V8 «Scollega subito»: niente parte, si svuota lo stesso'); x.context.close(); c.context.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
