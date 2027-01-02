"""Due account Google e due Drive separati, tutti finti, per i test con più finestre (26/12: usciti da cambio_account.py, li usa anche due_finestre.py). Non è un test."""
import json
from playwright.sync_api import sync_playwright
from comune import servi, gsi_pronto, attesa, FERMO as QUIETE
from drive_finto import Drive, a_mano, crea
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
GIS = """window.__chi=sessionStorage.chi||'uno'; window.__senzaRete=!!sessionStorage.senza; window.google={accounts:{oauth2:{initTokenClient:()=>(window.__gsiPronto=true,{requestAccessToken(){const t=__chi;window.__risposto=0;setTimeout(async()=>{await this.callback({access_token:t,expires_in:3600});window.__risposto=1},0)}}),revoke:(t,c)=>c&&c()}}};
const vera=window.fetch; window.fetch=async(url,o={})=>{ const u=String(url); if(!u.includes('googleapis.com')) return vera(url,o); if(window.__senzaRete) throw new TypeError('Failed to fetch');
 let c=o.body||''; if(o.body instanceof FormData) c=JSON.stringify({meta:JSON.parse(await o.body.get('metadata').text()),testo:await o.body.get('file').text()});
 const h=new Headers(o.headers||{}).get('Authorization')||''; const [st,t]=await __drv(h.replace('Bearer ',''),o.method||'GET',u,String(c)); return new Response(t,{status:st,headers:{'content-type':'application/json'}}); };"""
CREA = "Stato.salva({ id: 'ultimo', type: 'appunto', updatedAt: 0, titolo: 'ULTIMO di UNO', testo: '' })"
FERMO = "() => typeof Drive !== 'undefined' && Drive.stato.sync !== 'incorso'"   # mentre la pagina si ricarica `Drive` non c'è: senza `typeof` l'errore di questa attesa contava come errore dell'app
class Caso:
    senza_csp = False   # 26/12: la CSP dell'app resta attiva, come in WebKit che non la lascia spegnere: un `eval` nel banco deve cadere qui, non in CI
    def __init__(s, b):
        s.due = {'uno': Drive(), 'due': Drive()}; s.due['due'].n = 500; s.errori = []
        def chiama(t, m, u, c): return [200, json.dumps({'email': t + '@example.com'})] if '/userinfo' in u else s.due[t].chiama(m, u, c)
        s.c = b.new_context(bypass_csp=s.senza_csp, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        s.c.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        s.c.expose_function('__drv', chiama); s.c.add_init_script(GIS); s.a = s.apri()
    def pronta(s, q):
        q.wait_for_selector('.tabbar'); a_mano(q)
        q.evaluate("async () => { HASH_AMMESSI.push(hashEmail('uno@example.com'), hashEmail('due@example.com')); Drive.precarica(); await Privacy.conProteggi(); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); }"); gsi_pronto(q); return q
    def apri(s, rete=True):   # rete=False: senza Drive già dall'apertura, e anche dopo che si ricarica (GIS lo rilegge da sessionStorage)
        q = s.c.new_page(); rete or q.add_init_script('sessionStorage.senza = 1; window.__senzaRete = true;'); q.on('pageerror', lambda e: s.errori.append(str(e))); q.goto(base + 'index.html'); return s.pronta(q)
    def entra(s, chi, q=None):
        q = q or s.a; q.evaluate("c => { __chi = sessionStorage.chi = c; window.__qui = 1; Drive.stato.messaggio = '…'; Drive.login(); }", chi)
        q.wait_for_function("() => typeof Drive !== 'undefined' && (window.__qui ? window.__risposto && Drive.stato.sync !== 'incorso' && Drive.stato.messaggio !== '…' : Drive.stato.sync === 'ok')", timeout=20000)
        if not q.evaluate('() => window.__qui'): s.pronta(q); q.wait_for_function(FERMO, timeout=20000)   # DUE è entrato: la pagina si è ricaricata
        return q.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio, Drive.stato.email]')
    def uno_dentro(s):
        s.entra('uno'); crea(s.a, 'vecchio', 'VECCHIO di UNO')
        for _ in range(6):
            s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
            if s.a.evaluate("() => Drive.nonSpediti('uno@example.com')") == 0: return
        raise AssertionError('UNO non arriva mai tutto su Drive')
    def su(s, chi): return json.dumps([x.get('body', '') + x.get('name', '') for x in s.due[chi].f.values()])
    def esce(s, d, aperta=False):
        """In `a` «Esci soltanto», con la finestra `d` accanto. Da R73 `d` se ne accorge e si ricarica da sola, portando via ciò che la prova ci ha messo: qui si aspetta che sia ripartita. `aperta`: ha un testo aperto, quindi resta com'è."""
        d.evaluate("si => { window.__prima = 1; if (si) { const t = h('textarea', { id: 'prova-aperta' }); t.value = 'appunti a metà'; document.body.append(t); } }", aperta); d.wait_for_function(FERMO, timeout=20000); s.a.evaluate('() => Drive.logout()')
        attesa(lambda: d.wait_for_function("() => localStorage.getItem('imc-email') === '\"\"'", timeout=5000)); attesa(lambda: d.evaluate('() => void Drive.sincronizza(false)'))   # la ricarica può essere già partita da sé
        if aperta: ok(d.evaluate("() => window.__prima === 1 && Drive.stato.email === 'uno@example.com' && Drive.altrove()") is True, 'la finestra col testo aperto resta ferma, com\'era')
        else: d.wait_for_function("() => !window.__prima && typeof Drive !== 'undefined' && !Drive.stato.email && !!document.querySelector('.tabbar')", timeout=20000); s.pronta(d)
    def altra(s, d):
        """In `a`, __altra() fa scrivere la finestra `d` e aspetta che abbia cominciato. L'app può chiederlo due volte: se intanto `d` si ricarica lo dice (3), e chi non c'è più non si aspetta. Se non ha scritto niente cade `fine`."""
        d.evaluate("() => { const c = new BroadcastChannel('prova'); c.onmessage = e => { if (e.data === 1) { void %s; c.postMessage(2); } }; addEventListener('pagehide', () => c.postMessage(3)); }" % CREA)
        s.a.evaluate("() => { const c = new BroadcastChannel('prova'); let via = false, fatto = () => 0; c.onmessage = e => { if (e.data === 3) via = true; if (e.data > 1) fatto(); }; window.__altra = () => via ? Promise.resolve() : new Promise(r => { fatto = r; c.postMessage(1); }); }")
    def fine(s, t, testo='ULTIMO di UNO'):
        """I tre fatti sempre veri, poi UNO rientra."""
        for _ in range(2): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
        chi = s.a.evaluate('() => Drive.stato.email'); qui = testo in s.a.evaluate('() => JSON.stringify(Stato.esportaTutto())')
        ok('di UNO' not in s.su('due'), t + ': nel Drive di DUE niente di UNO')
        ok(testo in s.su('uno') or qui and chi != 'due@example.com', t + ': la modifica non si perde (dentro: %s, qui: %s, Drive di UNO: %s)' % (chi or 'nessuno', qui, testo in s.su('uno')))
        if not chi and qui:
            s.entra('uno'); s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000); ok(testo in s.su('uno'), t + ': UNO rientra e la modifica parte')
        else: ok(testo in s.su('uno'), t + ': UNO non deve rientrare, la modifica è già nel suo Drive')   # il controllo c'è sempre: prima spariva
        ok(not s.errori, t + ': nessun errore di pagina %s' % s.errori[:2]); s.c.close()
