"""23/12 (trovato da D): un token di Google vale solo se è dell'account collegato. Due Drive finti SEPARATI, uno per account: con uno solo che
risponde uguale a tutti il difetto non si vede. Prima della correzione i dati del proprietario finivano nel Drive dell'altro account."""
import http.server, json, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import gsi_pronto
from drive_finto import Drive, MAIL, a_mano, crea
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = 'http://127.0.0.1:%d/' % srv.server_address[1]
ALTRO = 'altra.persona@example.com'; errori = []; PASSI = [int(x) for x in os.environ.get('PASSI', '').split(',') if x]
def ok(c, t): print(('  ok  ' if c else ' FAIL ') + t); c or errori.append(t)
GIS = """window.__chi='mio'; window.__dura=3600; window.__chieste=[]; window.google={accounts:{oauth2:{initTokenClient:()=>(window.__gsiPronto=true,{requestAccessToken(o){__chieste.push(o); const t=__chi, d=__dura; setTimeout(()=>this.callback({access_token:t,expires_in:d}),0)}}),revoke:(t,c)=>c&&c()}}};
const vera=window.fetch; window.fetch=async(url,o={})=>{ const u=String(url); if(!u.includes('googleapis.com')) return vera(url,o);
 let c=o.body||''; if(o.body instanceof FormData) c=JSON.stringify({meta:JSON.parse(await o.body.get('metadata').text()),testo:await o.body.get('file').text()});
 const h=new Headers(o.headers||{}).get('Authorization')||''; if(u.includes('/userinfo')&&window.__giu==='rete') throw new TypeError('Failed to fetch'); if(u.includes('/userinfo')&&window.__lenta) await new Promise(k=>window.__via=k);
 if(window.__rit) await new Promise(k=>setTimeout(k,__rit));
 const [st,t]=await __drv(h.replace('Bearer ',''),o.method||'GET',u,String(c)); return new Response(t,{status:st,headers:{'content-type':'application/json'}}); };"""
FERMO = "() => typeof Drive !== 'undefined' && Drive.stato.sync !== 'incorso'"
with sync_playwright() as p:
    b = p.chromium.launch(); mio, altro = Drive(), Drive(); giu = []
    def chiama(t, m, u, c):
        if '/userinfo' in u: return giu[0] if giu else [200, json.dumps({'email': {'mio': MAIL, 'MIO': MAIL.upper()}.get(t, ALTRO)})]
        return (mio if t.lower() == 'mio' else altro).chiama(m, u, c)
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    ctx.expose_function('__drv', chiama); ctx.add_init_script(GIS)
    pg = ctx.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); a_mano(pg)
    stato = lambda: pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio, Drive.stato.email]')
    def sync(): pg.evaluate('() => Drive.sincronizza(false)'); pg.wait_for_function(FERMO, timeout=20000); return stato()
    def entra(): pg.evaluate("() => { Drive.stato.messaggio = '…'; Drive.login(); }"); pg.wait_for_function("() => Drive.stato.sync !== 'incorso' && Drive.stato.messaggio !== '…'", timeout=20000); return stato()

    # 1. primo accesso con un account non ammesso: come prima, resta fuori
    pg.evaluate("() => { __chi = 'altro'; }"); s = sync()
    ok(s[0] == 'errore' and s[2] == '' and not altro.log, 'primo accesso, account non ammesso: fuori, Drive mai letto (%s)' % s[1][:60])
    # 2. il proprietario entra; il suo token dura un attimo
    pg.evaluate("() => { __chi = 'mio'; __dura = 60; }"); crea(pg, 'ev-segreto', 'Visita medica'); s = sync()
    ok(s[0] in ('ok', 'attesa') and s[2] == MAIL, 'il proprietario entra (%s)' % s)
    pg.evaluate("() => { __dura = 3600; }"); s = sync(); ok(s[0] == 'ok' and 'ev-segreto' in mio.record(), 'i suoi dati arrivano sul suo Drive')
    # 3. riapre l'app: il rinnovo silenzioso torna con un altro account
    def riapri(chi):
        pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function(FERMO, timeout=20000); a_mano(pg); pg.evaluate("c => { __chi = c; }", chi)
    ctx.add_init_script("window.__chi = sessionStorage.chi || 'mio';"); pg.evaluate("() => { sessionStorage.chi = 'altro'; }"); riapri('altro'); crea(pg, 'ev-dopo', 'Scritto dopo'); s = sync()
    ok(s[0] == 'attesa' and 'altro account' in s[1] and s[2] == MAIL and not altro.log, 'rinnovo con un altro account: fermo, niente letto né scritto là (%s, richieste %d)' % (s[1], len(altro.log)))
    s = entra(); ok(s[0] == 'attesa' and 'altro account' in s[1] and s[2] == MAIL and not altro.log and not altro.f, 'accesso dal pulsante con un altro account: rifiutato, il suo Drive resta vuoto')
    ok('altro account Google' in (pg.locator('.avviso, .avvisi, [role=status], [role=alert]').all_inner_texts() and ' '.join(pg.locator('.avviso, .avvisi, [role=status], [role=alert]').all_inner_texts())), 'l’app lo dice')
    ok(pg.evaluate("() => !!Stato.prendi('ev-segreto') && !!Stato.prendi('ev-dopo')"), 'i dati qui restano')
    # 4. entra con quello giusto: Google mostra la scelta dell'account
    pg.evaluate("() => { __chi = 'mio'; }"); s = entra(); ok(s[0] == 'ok' and 'ev-dopo' in mio.record(), 'poi con quello giusto: tutto riparte (%s)' % s)
    ok(pg.evaluate("() => __chieste.at(-1).prompt") == 'select_account', 'dopo lo sbaglio Google fa scegliere l’account')
    # 5. permesso in più dato con un altro account: il token buono resta
    pg.evaluate("() => { __chi = 'altro'; }"); r = pg.evaluate("() => Drive.ampliaPermessi()"); crea(pg, 'ev-permesso', 'Dopo il permesso'); s = sync()
    ok(r is False and s[0] == 'ok' and 'ev-permesso' in mio.record() and not altro.log, 'permesso in più con un altro account: rifiutato, la sync resta sul Drive giusto')
    # 6. Google non dice chi è, o la rete manca: niente sync
    pg.evaluate("() => { sessionStorage.chi = 'mio'; sessionStorage.giu = 1; }"); ctx.add_init_script("if (sessionStorage.giu) window.__giu = 'rete';"); riapri('mio'); n = len(mio.log); s = sync()
    ok(s[0] == 'offline' and len(mio.log) == n, 'senza rete non si sa chi è: niente richieste a Drive (%s)' % s[1])
    pg.evaluate("() => { delete sessionStorage.giu; window.__giu = ''; }"); giu.append([503, 'giù']); s = sync(); giu.clear()
    ok(s[0] == 'errore' and 'guasto momentaneo' in s[1] and len(mio.log) == n, 'Google in errore: niente richieste a Drive (%s)' % s[1])
    giu.append([200, '{}']); s = sync(); giu.clear(); ok(s[0] == 'attesa' and 'quale account' in s[1] and len(mio.log) == n, 'Google non dice chi è: niente richieste a Drive (%s)' % s[1])
    s = sync(); ok(s[0] == 'ok', 'poi riparte da sola')
    pg.evaluate("() => { __chi = 'MIO'; }"); r = pg.evaluate('() => Drive.ampliaPermessi()'); ok(r is True, 'stesso indirizzo scritto in maiuscolo: è lo stesso account')
    # 7. «Esci» mentre si controlla chi è: il token non si prende
    pg.evaluate("() => { window.__lenta = 1; window.__r = Drive.ampliaPermessi(); }"); pg.wait_for_function('() => !!window.__via', timeout=5000)
    pg.evaluate("() => { Drive.logout(); __via(); }"); r = pg.evaluate("() => window.__r"); ok(r is False and pg.evaluate("() => !Drive.pronto && Drive.stato.email === ''"), 'uscita durante il controllo: resta fuori')
    pg.evaluate("() => { window.__lenta = 0; __chi = 'mio'; }"); s = entra(); s = stato() if s[0] == 'ok' else sync(); ok(s[0] == 'ok' and s[2] == MAIL, 'dopo «Esci» si rientra (%s)' % s)
    # 8. primo accesso, due finestre di Google insieme con due account TUTTI E DUE ammessi: account scritto e Drive usato devono essere gli stessi
    due = {'uno': Drive(), 'due': Drive()}
    def chiama2(t, m, u, c): return [200, json.dumps({'email': t + '@example.com'})] if '/userinfo' in u else due[t].chiama(m, u, c)
    for ritardo in (0, 1, 3, 8, 20, 60):
        due['uno'], due['due'] = Drive(), Drive(); due['due'].n = 500
        c2 = b.new_context(bypass_csp=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); c2.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        c2.expose_function('__drv', chiama2); c2.add_init_script(GIS); q = c2.new_page(); q.goto(BASE + 'index.html'); q.wait_for_selector('.tabbar'); a_mano(q)
        crea(q, 'ev-due', 'Visita'); gsi_pronto(q)
        q.evaluate("async ms => { HASH_AMMESSI.push(hashEmail('uno@example.com'), hashEmail('due@example.com')); __rit = 60; __chi = 'uno'; Drive.login(); if (ms) await new Promise(k => setTimeout(k, ms)); __chi = 'due'; Drive.login(); }", ritardo); q.wait_for_function("() => !!Drive.stato.email && Drive.stato.sync !== 'incorso'", timeout=20000); q.evaluate('() => { __rit = 0; }'); q.wait_for_function(FERMO, timeout=20000)
        for _ in range(3): q.evaluate('() => Drive.sincronizza(false)'); q.wait_for_function(FERMO, timeout=20000)
        chi = q.evaluate('() => Drive.stato.email').split('@')[0]; dove = [k for k in due if 'ev-due' in due[k].record()]
        ok(dove in ([], [chi]), 'due accessi insieme (%d ms): account «%s», dati in %s' % (ritardo, chi, dove)); c2.close()
    # 9. il token è scaduto: la sync lo rinnova e nello stesso momento un tocco ne chiede un altro. Il client di Google ha una risposta sola: la prima restava ad aspettare 20 s
    e = b.new_context(bypass_csp=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); e.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); e.expose_function('__drv', chiama); e.add_init_script(GIS)
    q = e.new_page(); q.goto(BASE + 'index.html'); q.wait_for_selector('.tabbar'); a_mano(q); q.evaluate("() => { __dura = 60; Drive.precarica(); }"); q.evaluate('() => Drive.sincronizza(false)'); q.wait_for_function(FERMO, timeout=20000); q.evaluate("() => { __dura = 3600; __chieste.length = 0; }")
    ms = q.evaluate("""async () => { const t = performance.now(); const p = Drive.sincronizza(false); document.body.click(); await p; while (Drive.stato.sync !== 'ok' && performance.now() - t < 25000) await new Promise(k => setTimeout(k, 20)); return Math.round(performance.now() - t); }"""); z = q.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio, __chieste.length]')
    ok(z[:2] == ['ok', ''] and z[2] >= 2 and ms < 8000, 'due rinnovi insieme (sync e tocco): valgono per tutti e due, in %d ms (%s)' % (ms, z)); e.close()
    # 10. dispositivo bloccato da 14 giorni: entrare con un altro account non lo apre
    e = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); e.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); e.expose_function('__drv', chiama); e.add_init_script(GIS + "window.__chi = sessionStorage.chi || 'mio';")
    q = e.new_page(); q.goto(BASE + 'index.html'); q.wait_for_selector('.tabbar'); a_mano(q); q.evaluate('() => Drive.sincronizza(false)'); q.wait_for_function(FERMO, timeout=20000); q.evaluate("async () => { await Blocco.accendi(true); await Stato.scritto(); const v = JSON.stringify({ a: Date.now() - 15 * 864e5, v: Date.now() }); localStorage.setItem('imc-blocco', v); sessionStorage.chi = 'altro'; }")
    q.reload(); q.locator('h1:text-is("Entra con Google")').wait_for(); q.wait_for_function("() => /altro account/.test(Drive.stato.messaggio)"); n = len(altro.log); q.get_by_role('button', name='Entra con Google').click(); q.get_by_text('Hai scelto un altro account Google').wait_for(timeout=8000)
    ok(q.locator('h1:text-is("Entra con Google")').count() == 1 and q.locator('.tabbar').count() == 0 and len(altro.log) == n and 'Visita' not in q.inner_text('body'), 'bloccato: con un altro account resta chiuso, lo dice e là non parte niente')
    q.reload(); q.locator('h1:text-is("Entra con Google")').wait_for(); ok(q.locator('.tabbar').count() == 0, 'e resta chiuso anche alla riapertura')
    q.evaluate("() => { sessionStorage.chi = 'mio'; __chi = 'mio'; }"); gsi_pronto(q); q.get_by_role('button', name='Entra con Google').click(); q.wait_for_selector('.tabbar', timeout=15000); ok(q.evaluate("() => !!Stato.prendi('ev-segreto')"), 'con quello giusto si apre, con i suoi dati'); e.close()
    # 11. (D, ALTO) una richiesta di UNO aspetta il token, «Esci», entra DUE: non deve partire con il token di DUE. Google qui risponde solo quando si vuole (__zitto)
    ZITTO = "{ const f = google.accounts.oauth2.initTokenClient; google.accounts.oauth2.initTokenClient = (...a) => { const c = f(...a), v = c.requestAccessToken; c.requestAccessToken = function (o) { if (window.__zitto) { __chieste.push(o); return; } v.call(this, o); }; return c; }; }"
    def coppia():
        due['uno'], due['due'] = Drive(), Drive(); due['due'].n = 500; c2 = b.new_context(bypass_csp=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); c2.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); c2.expose_function('__drv', chiama2); c2.add_init_script(GIS + ZITTO + "if (sessionStorage.chi) window.__chi = sessionStorage.chi;")   # quando DUE prende il posto di UNO la pagina si ricarica (25/12)
        q = c2.new_page(); q.errori = []; q.on('pageerror', lambda e: q.errori.append(str(e))); q.goto(BASE + 'index.html'); q.wait_for_selector('.tabbar'); a_mano(q)
        q.evaluate("async () => { HASH_AMMESSI.push(hashEmail('uno@example.com'), hashEmail('due@example.com')); Drive.precarica(); __chi = 'uno'; __dura = 60; }"); gsi_pronto(q); return q   # 26/12: prima un solo setTimeout(0). Con lo script di Google in ritardo «Accedi» diceva «tocca di nuovo» e il test aspettava 20 s una sync mai partita
    def entra2(q, chi):
        q.evaluate("c => { __zitto = 0; __chi = sessionStorage.chi = c; __dura = 3600; Drive.login(); }", chi)
        try: q.wait_for_function("c => typeof Drive !== 'undefined' && Drive.stato.email === c + '@example.com' && Drive.stato.sync === 'ok'", arg=chi, timeout=20000)
        except Exception:   # stesse attese: in più il registro dice dove si è fermato (in CI il 26/12 si leggeva solo «Timeout 20000ms»)
            print('  STATO', q.evaluate("() => ({ drive: Drive.stato, client: !!window.__gsiPronto, chieste: __chieste.length, avvisi: [...document.querySelectorAll('.avviso')].map(x => x.innerText), ms: Math.round(performance.now()) })")); raise
    corpi = lambda k: json.dumps([x.get('body', '') + x.get('name', '') for x in due[k].f.values()])
    q = coppia(); q.evaluate('() => Drive.sincronizza(false)'); q.wait_for_function("() => Drive.stato.email === 'uno@example.com' && Drive.stato.sync !== 'incorso'", timeout=20000)
    q.evaluate('async () => { __zitto = 1; await new Promise(r => setTimeout(r, 400)); __chieste.length = 0; }')   # i rinnovi già partiti per UNO arrivano: da qui il token è scaduto e Google tace
    q.evaluate("""() => { __zitto = 1; const f = new FormData(); f.append('metadata', new Blob(['{"name":"file-di-uno"}'])); f.append('file', new Blob(['DATI DI UNO']));
      sessionStorage.esito = ''; Drive.firma('https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart', { method: 'POST', body: f }).then(r => { sessionStorage.esito = 'partita ' + r.status; }, e => { sessionStorage.esito = e.message; }); }""")
    q.wait_for_function('() => __chieste.length >= 1'); q.evaluate('() => Drive.logout()'); entra2(q, 'due'); q.wait_for_function('() => !!sessionStorage.esito', timeout=25000)
    ok(q.evaluate('() => sessionStorage.esito') == 'NOLOGIN' and 'DATI DI UNO' not in corpi('due') and 'file-di-uno' not in corpi('due'), 'un file di UNO in attesa, «Esci», entra DUE: non parte (%s)' % q.evaluate('() => sessionStorage.esito'))
    ok(q.evaluate("() => Drive.logout() || Drive.firma('https://www.googleapis.com/drive/v3/files').then(() => 'partita', e => e.message)") == 'NOLOGIN', 'senza un account collegato non parte niente'); ok(not q.errori, 'nessun errore di pagina %s' % q.errori[:2]); q.context.close()
    # 12. la sync intera di UNO è a metà (dentro ogni sua richiesta, una alla volta), «Esci soltanto» ed entra DUE
    for passo in PASSI or range(1, 20):   # PASSI=4,4,4: solo questi, tante volte quante sono scritti (per misurare un rosso raro sotto carico)
        q = coppia(); entra2(q, 'uno'); crea(q, 'di-uno', 'Segreto di UNO'); q.evaluate("""n => { const f = window.fetch; let k = 0; window.fetch = async (u, o) => { if (String(u).includes('googleapis.com') && !String(u).includes('userinfo') && ++k === n) { window.__ferma = 1; await new Promise(r => { window.__via = r; }); } return f(u, o); }; void Drive.sincronizza(false).finally(() => { window.__finita = 1; }); }""", passo)
        q.wait_for_function('() => window.__ferma || window.__finita', timeout=20000)   # 25/12: prima 2,5 s e poi basta: una macchina lenta sembrava una sync con meno richieste
        if not q.evaluate('() => window.__ferma'): q.context.close(); break   # la sync ha meno richieste di così
        q.evaluate("() => { Drive.logout(); __chi = sessionStorage.chi = 'due'; Drive.login(); setTimeout(() => __via(), 60); }")
        # due esiti giusti: UNO aveva già spedito tutto e DUE è dentro, oppure qui resta qualcosa di solo UNO e DUE è fermato con la spiegazione
        q.wait_for_function("() => typeof Drive !== 'undefined' && ((Drive.stato.email === 'due@example.com' && Drive.stato.sync === 'ok') || (!Drive.stato.email && /Solo su questo dispositivo ci sono cose di uno@/.test(Drive.stato.messaggio)))", timeout=25000)
        dentro = q.evaluate('() => !!Drive.stato.email'); salvo = 'Segreto di UNO' in corpi('uno') if dentro else q.evaluate("() => !!Stato.prendi('di-uno')")
        dove = 'sync di UNO ferma alla richiesta %d, poi DUE (%s): ' % (passo, 'entra' if dentro else 'è fermato e gli si dice perché')
        ok('Segreto di UNO' not in corpi('due'), dove + 'nel suo Drive niente di UNO'); ok(salvo, dove + 'UNO non perde nulla'); ok(not q.errori, dove + 'nessun errore di pagina %s' % q.errori[:2]); q.context.close()
    if not PASSI: ok(8 < passo < 19, 'provate tutte le %d richieste della sync (almeno 8)' % (passo - 1))
    ok(not altro.log and not altro.f, 'nel Drive dell’altro account: nessuna richiesta, nessun file'); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2]); b.close()
print('ERRORI: %d' % len(errori) if errori else 'TUTTO OK'); sys.exit(1 if errori else 0)
