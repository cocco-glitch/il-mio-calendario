"""23/12 (trovato da D): un token di Google vale solo se è dell'account collegato. Due Drive finti SEPARATI, uno per account: con uno solo che
risponde uguale a tutti il difetto non si vede. Prima della correzione i dati del proprietario finivano nel Drive dell'altro account."""
import http.server, json, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from drive_finto import Drive, MAIL, a_mano, crea
DIST = os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=DIST, **k)
    def log_message(s, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = 'http://127.0.0.1:%d/' % srv.server_address[1]
ALTRO = 'altra.persona@example.com'; errori = []
def ok(c, t): print(('  ok  ' if c else ' FAIL ') + t); c or errori.append(t)
GIS = """window.__chi='mio'; window.__dura=3600; window.__chieste=[]; window.google={accounts:{oauth2:{initTokenClient:()=>({requestAccessToken(o){__chieste.push(o); const t=__chi, d=__dura; setTimeout(()=>this.callback({access_token:t,expires_in:d}),0)}}),revoke:(t,c)=>c&&c()}}};
const vera=window.fetch; window.fetch=async(url,o={})=>{ const u=String(url); if(!u.includes('googleapis.com')) return vera(url,o);
 let c=o.body||''; if(o.body instanceof FormData) c=JSON.stringify({meta:JSON.parse(await o.body.get('metadata').text()),testo:await o.body.get('file').text()});
 const h=new Headers(o.headers||{}).get('Authorization')||''; if(u.includes('/userinfo')&&window.__giu==='rete') throw new TypeError('Failed to fetch'); if(u.includes('/userinfo')&&window.__lenta) await new Promise(k=>window.__via=k);
 if(window.__rit) await new Promise(k=>setTimeout(k,__rit));
 const [st,t]=await __drv(h.replace('Bearer ',''),o.method||'GET',u,String(c)); return new Response(t,{status:st,headers:{'content-type':'application/json'}}); };"""
FERMO = "() => Drive.stato.sync !== 'incorso'"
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
        crea(q, 'ev-due', 'Visita'); q.wait_for_function('() => !!window.__pronto || (Drive.precarica(), window.__pronto = 1, false)')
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
    q.evaluate("() => { sessionStorage.chi = 'mio'; __chi = 'mio'; }"); q.get_by_role('button', name='Entra con Google').click(); q.wait_for_selector('.tabbar', timeout=15000); ok(q.evaluate("() => !!Stato.prendi('ev-segreto')"), 'con quello giusto si apre, con i suoi dati'); e.close()
    ok(not altro.log and not altro.f, 'nel Drive dell’altro account: nessuna richiesta, nessun file'); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2]); b.close()
print('ERRORI: %d' % len(errori) if errori else 'TUTTO OK'); sys.exit(1 if errori else 0)
