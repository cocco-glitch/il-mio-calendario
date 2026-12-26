"""25/12/2026: cambiare account Google su un dispositivo non perde ciò che UNO ha fatto all'ultimo momento e non lo porta nel Drive di DUE.
L'app controllava che tutto fosse su Drive, poi passava del tempo e cancellava. Qui ogni tratto in mezzo è allungato e ci cade una modifica.
Sempre veri: la modifica è nel Drive di UNO o ancora qui; nel Drive di DUE non c'è niente di UNO; fermato DUE, UNO rientra e la modifica parte.
Simulati: Google e due Drive separati (test/drive_finto.py). Dati inventati."""
import json, sys
from playwright.sync_api import sync_playwright
from comune import servi, gsi_pronto, FERMO as QUIETE
from drive_finto import Drive, a_mano, crea
srv, base = servi(); err = []; SOLO = sys.argv[1:]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
GIS = """window.__chi=sessionStorage.chi||'uno'; window.__senzaRete=!!sessionStorage.senza; window.google={accounts:{oauth2:{initTokenClient:()=>(window.__gsiPronto=true,{requestAccessToken(){const t=__chi;window.__risposto=0;setTimeout(async()=>{await this.callback({access_token:t,expires_in:3600});window.__risposto=1},0)}}),revoke:(t,c)=>c&&c()}}};
const vera=window.fetch; window.fetch=async(url,o={})=>{ const u=String(url); if(!u.includes('googleapis.com')) return vera(url,o); if(window.__senzaRete) throw new TypeError('Failed to fetch');
 let c=o.body||''; if(o.body instanceof FormData) c=JSON.stringify({meta:JSON.parse(await o.body.get('metadata').text()),testo:await o.body.get('file').text()});
 const h=new Headers(o.headers||{}).get('Authorization')||''; const [st,t]=await __drv(h.replace('Bearer ',''),o.method||'GET',u,String(c)); return new Response(t,{status:st,headers:{'content-type':'application/json'}}); };"""
FERMO = "() => Drive.stato.sync !== 'incorso'"
class Caso:
    def __init__(s, b):
        s.due = {'uno': Drive(), 'due': Drive()}; s.due['due'].n = 500; s.errori = []
        def chiama(t, m, u, c): return [200, json.dumps({'email': t + '@example.com'})] if '/userinfo' in u else s.due[t].chiama(m, u, c)
        s.c = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        s.c.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        s.c.expose_function('__drv', chiama); s.c.add_init_script(GIS); s.a = s.apri()
    def pronta(s, q):
        q.wait_for_selector('.tabbar'); a_mano(q)
        q.evaluate("async () => { HASH_AMMESSI.push(hashEmail('uno@example.com'), hashEmail('due@example.com')); Drive.precarica(); await Privacy.conProteggi(); document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove()); }"); gsi_pronto(q); return q
    def apri(s):
        q = s.c.new_page(); q.on('pageerror', lambda e: s.errori.append(str(e))); q.goto(base + 'index.html'); return s.pronta(q)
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
    def altra(s, d):
        """In `a`, __altra() fa scrivere la finestra `d` e aspetta che abbia cominciato."""
        d.evaluate("() => { const c = new BroadcastChannel('prova'); c.onmessage = e => { if (e.data === 1) { void %s; c.postMessage(2); } }; }" % CREA)
        s.a.evaluate("() => { window.__altra = () => new Promise(r => { const c = new BroadcastChannel('prova'); c.onmessage = e => { if (e.data === 2) { c.close(); r(); } }; c.postMessage(1); }); }")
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
CREA = "Stato.salva({ id: 'ultimo', type: 'appunto', updatedAt: 0, titolo: 'ULTIMO di UNO', testo: '' })"
CASI = {}
def caso(f): CASI[f.__name__] = f; return f
SEGNA = "() => { window.__stessa = 1; }"   # sparisce se la pagina si ricarica
def fermato(q): return [x for x in q.evaluate("() => [Drive.stato.messaggio, ...[...document.querySelectorAll('.avviso')].map(x => x.textContent)]") if 'cambiare account' in x or 'cose di' in x]

# --- I casi di tutti i giorni, con UN account: niente messaggi, niente ricarica
@caso
def stesso_account(b):
    s = Caso(b); s.uno_dentro(); crea(s.a, 'visita', 'VISITA di UNO', 'evento'); s.a.evaluate(SEGNA)
    s.a.evaluate("() => apriEvento(Stato.prendi('visita'))"); t = s.a.locator('.foglio input[type=text]').first; t.fill('VISITA di UNO spostata')
    r = s.entra('uno'); ok(r[0] == 'ok' and r[2] == 'uno@example.com' and not fermato(s.a), 'stesso account, evento aperto: l\'accesso si rinnova senza messaggi (%s)' % r)
    ok(s.a.evaluate('() => window.__stessa === 1') and s.a.locator('.foglio').is_visible() and t.input_value() == 'VISITA di UNO spostata', 'stesso account: niente ricarica, il foglio e il testo restano')
    s.a.locator('.foglio').get_by_role('button', name='Salva').first.click(); s.a.wait_for_function("() => Stato.prendi('visita').titolo === 'VISITA di UNO spostata'")
    s.a.evaluate('() => Drive.logout()'); s.a.evaluate("() => apriEvento(Stato.prendi('visita'))"); s.a.locator('.foglio').wait_for(); r = s.entra('uno')
    ok(r[0] == 'ok' and s.a.evaluate('() => window.__stessa === 1') and s.a.locator('.foglio').is_visible() and not fermato(s.a), 'uscito e rientrato con lo stesso account e un evento aperto: come prima (%s)' % r); s.a.keyboard.press('Escape')
    s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000); ok('VISITA di UNO spostata' in s.su('uno') and not s.errori, 'stesso account: la modifica è su Drive %s' % s.errori[:2]); s.c.close()
@caso
def collega_file(b):
    s = Caso(b); s.uno_dentro(); s.a.reload(); s.a.wait_for_selector('.tabbar'); s.a.evaluate("() => { Drive.logout(); Drive.precarica(); }"); s.a.evaluate(SEGNA); crea(s.a, 'visita', 'VISITA di UNO', 'evento'); s.a.evaluate("() => { HASH_AMMESSI.push(hashEmail('uno@example.com')); apriEvento(Stato.prendi('visita')); }")
    s.a.evaluate("() => document.querySelectorAll('.foglio details').forEach(d => { d.open = true; })"); p = s.a.locator('.foglio button', has_text='Drive').first; s.a.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); p.click(timeout=5000); s.a.wait_for_function("() => Drive.stato.email === 'uno@example.com' && Drive.stato.sync !== 'incorso'", timeout=20000)
    ok(s.a.evaluate('() => window.__stessa === 1') and s.a.locator('.foglio').count() >= 1 and not fermato(s.a), 'l\'accesso dal pulsante dentro l\'evento, stesso account: il foglio resta, niente messaggi (%s)' % p.inner_text() ); ok(not s.errori, 'accesso dall\'evento: nessun errore %s' % s.errori[:2]); s.c.close()
@caso
def primo_ingresso(b):
    s = Caso(b); crea(s.a, 'prima', 'SCRITTO PRIMA di UNO'); s.a.evaluate(SEGNA); crea(s.a, 'visita', 'VISITA di UNO', 'evento'); s.a.evaluate("() => apriEvento(Stato.prendi('visita'))"); s.a.locator('.foglio').wait_for(); r = s.entra('uno')
    ok(r[0] in ('ok', 'attesa') and r[2] == 'uno@example.com' and s.a.evaluate('() => window.__stessa === 1') and s.a.locator('.foglio').is_visible() and not fermato(s.a), 'primo ingresso, dati senza account e un evento aperto: entra senza messaggi né ricarica (%s)' % r)
    s.a.keyboard.press('Escape'); s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000); ok('SCRITTO PRIMA di UNO' in s.su('uno') and not s.errori, 'primo ingresso: i dati di prima sono suoi, sul suo Drive %s' % s.errori[:2]); s.c.close()

@caso
def controllo_lento(b):
    s = Caso(b); s.uno_dentro(); s.a.evaluate('() => Drive.logout()')
    s.a.evaluate("() => { const v = caches.open.bind(caches); caches.open = async n => { if (!window.__fatto) { window.__fatto = 1; await new Promise(r => setTimeout(r, 150)); void %s; await new Promise(r => setTimeout(r, 150)); } return v(n); }; }" % CREA)
    s.entra('due'); s.fine('modifica mentre si conta ciò che è solo qui')
@caso
def finestra_lenta(b):
    s = Caso(b); s.uno_dentro(); d = s.apri(); s.a.evaluate('() => Drive.logout()')
    d.evaluate("() => { DB.lascia = () => undefined; navigator.locks.query().then(q => { window.__k = q.held.map(x => x.name).find(n => /-scheda$/.test(n)); navigator.locks.request(__k, { mode: 'shared' }, () => new Promise(() => 0)); }); }"); d.wait_for_function('() => !!window.__k')
    s.a.evaluate("() => { const v = DB.soli; DB.soli = async () => { const p = v(); await new Promise(r => setTimeout(r, 100)); void %s; return p; }; }" % CREA)
    s.entra('due'); s.fine('modifica mentre si aspetta l\'altra finestra')
@caso
def seconda_finestra(b):
    s = Caso(b); s.uno_dentro(); d = s.apri(); s.a.evaluate('() => Drive.logout()')
    s.altra(d)
    s.a.evaluate("() => { const v = DB.annuncia; DB.annuncia = x => { if (x.svuota === 5000 && !window.__fatto) { window.__fatto = 1; } return v(x); }; const o = caches.open.bind(caches); caches.open = async n => { if (!window.__g) { window.__g = 1; await __altra(); await new Promise(r => setTimeout(r, 200)); } return o(n); }; }")
    s.entra('due'); s.fine('modifica nella seconda finestra mentre si conta')
@caso
def seconda_all_ultimo(b):
    s = Caso(b); s.uno_dentro(); d = s.apri(); s.a.evaluate('() => Drive.logout()')
    s.altra(d)
    s.a.evaluate("() => { const v = Stato.svuotaLocale; Stato.svuotaLocale = async (...a) => { await __altra(); return v.apply(Stato, a); }; }")
    s.entra('due'); s.fine('modifica nella seconda finestra un attimo prima della cancellazione')
@caso
def cancellazione_lenta(b):
    """Dopo l'ultimo sì la pagina è ferma (nessun tocco arriva) e ciò che salvasse un timer non si scrive: non è di DUE."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate('() => { window.__copia = JSON.parse(JSON.stringify(Stato.prendi("vecchio"))); Drive.logout(); }')
    s.a.evaluate("() => { const v = DB.svuota; DB.svuota = async p => { sessionStorage.ferma = document.body.inert; __copia.titolo = 'ULTIMO di UNO'; void Stato.salva(__copia); await new Promise(r => setTimeout(r, 150)); void Stato.salva(__copia); return v(p); }; }")
    r = s.entra('due'); ok(r[2] == 'due@example.com' and s.a.evaluate('() => sessionStorage.ferma') == 'true', 'mentre il disco cancella la pagina è ferma')
    s.fine('un timer salva mentre il disco cancella', 'VECCHIO di UNO')
@caso
def scheda_aperta(b):
    s = Caso(b); s.uno_dentro(); s.a.evaluate('() => { window.__copia = JSON.parse(JSON.stringify(Stato.prendi("vecchio"))); Drive.logout(); }')
    r = s.entra('due'); ok(r[2] == 'due@example.com', 'tutto spedito: DUE entra (%s)' % r)
    s.a.evaluate("() => { if (window.__copia) { __copia.titolo = 'VECCHIO di UNO, ritoccato'; void Stato.salva(__copia); } }"); s.fine('scheda di UNO rimasta aperta, salvata dopo che è entrato DUE', 'VECCHIO di UNO')
@caso
def evento_aperto(b):
    """L'evento di UNO è aperto con una modifica, entra DUE: fermato, con il motivo. Chiuso e salvato, la modifica resta di UNO."""
    s = Caso(b); s.uno_dentro(); crea(s.a, 'visita', 'VISITA di UNO', 'evento')
    for _ in range(3): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    s.a.evaluate("() => { Drive.logout(); apriEvento(Stato.prendi('visita')); }"); t = s.a.locator('.foglio input[type=text]').first; t.fill('ULTIMO di UNO'); r = s.entra('due')
    ok(not r[2] and 'salva o chiudi quello che hai aperto' in r[1] and t.input_value() == 'ULTIMO di UNO', 'evento di UNO aperto: DUE è fermato, il testo resta (%s)' % r[1])
    s.a.locator('.foglio').get_by_role('button', name='Salva').first.click(); s.a.locator('.foglio').wait_for(state='detached'); r = s.entra('due'); ok(not r[2] and 'cose di uno@' in r[1], 'salvato: DUE è fermato perché la modifica è solo qui (%s)' % r[1][:80])
    s.fine('evento di UNO aperto')
@caso
def campi_scritti(b):
    """Testo scritto fuori dai fogli: una riga in «Chiedi o aggiungi». Vuotata, DUE entra."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate("() => { Drive.logout(); vai('oggi'); }"); c = s.a.locator('.rapido').first; c.fill('chiamare il dentista'); s.a.evaluate('() => document.activeElement.blur()'); r = s.entra('due')
    ok(not r[2] and 'salva o chiudi' in r[1] and c.input_value() == 'chiamare il dentista', 'riga scritta e non inviata: DUE è fermato, il testo resta'); c.fill(''); r = s.entra('due'); ok(r[2] == 'due@example.com', 'riga vuotata: DUE entra (%s)' % r[1]); s.fine('riga scritta', 'VECCHIO di UNO')
@caso
def lavori_nascosti(b):
    """Ciò che l'utente non vede non ferma DUE: schermo tenuto da una copia, coda in sottofondo, timer di studio."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate("() => { Drive.logout(); Schermo.tieni('coda:sottofondo'); Schermo.tieni('lavoro1'); }"); ok(s.a.evaluate('() => !Aggiornamento.libero() && !Aggiornamento.aperto()'), 'occupata per l\'aggiornamento, ma niente di aperto')
    r = s.entra('due'); ok(r[2] == 'due@example.com', 'lavori in sottofondo: DUE entra (%s)' % r[1]); s.fine('lavori in sottofondo', 'VECCHIO di UNO')
@caso
def drive_pieno(b):
    s = Caso(b); s.uno_dentro(); s.due['uno'].prima = lambda m, u, c: (403, '{"error":{"errors":[{"reason":"storageQuotaExceeded"}],"message":"storageQuotaExceeded"}}') if u.startswith('/upload/') else None
    s.a.evaluate("() => %s" % CREA); s.a.evaluate('() => Privacy.esci(false)'); r = s.entra('due'); ok(not r[2] and '1 modifica' in r[1], 'Drive di UNO pieno: DUE è fermato (%s)' % r[1][:90]); s.due['uno'].prima = None; s.fine('Drive di UNO pieno')
@caso
def senza_rete(b):
    s = Caso(b); s.uno_dentro(); s.a.evaluate("() => %s" % CREA); s.a.evaluate('async () => { __senzaRete = true; await Privacy.esci(false); __senzaRete = false; }'); r = s.entra('due'); ok(not r[2], 'rete caduta: DUE è fermato'); s.fine('rete caduta durante l\'ultima sincronia')
@caso
def ultima_sincronia(b):
    s = Caso(b); s.uno_dentro(); crea(s.a, 'prima', 'PRIMA di UNO')
    s.a.evaluate("async () => { const f = window.fetch; window.fetch = async (u, o) => { const r = await f(u, o); if (String(u).includes('/upload/') && !window.__fatto) { window.__fatto = 1; await %s; } return r; }; await Privacy.esci(false); }" % CREA)
    s.entra('due'); s.fine('modifica durante l\'ultima sincronia')
@caso
def chiusa_a_meta(b):
    for dove, ferma in (('prima del disco', "DB.svuota = () => new Promise(() => { window.__fermo = 1; })"), ('dopo i dati', "Stato.svuotaLocale = (v => async (...a) => { await v.apply(Stato, a); window.__fermo = 1; await new Promise(() => 0); })(Stato.svuotaLocale)"),
                        ('dopo le preferenze', "caches.delete = () => { window.__fermo = 1; return new Promise(() => 0); }"), ('prima delle registrazioni', "Allegati.svuota = () => { window.__fermo = 1; return new Promise(() => 0); }")):
        s = Caso(b); s.uno_dentro(); t = 'app chiusa a metà, ' + dove
        s.a.evaluate("async () => { const d = await dbAudio(); await new Promise(r => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); t.objectStore('reg').put({ id: 'r1', nome: 'Lezione di UNO', tipo: 'audio/mp4', n: 1, quando: '2026-12-20T09:00:00Z', drive: 'x', driveN: 1, mis: 4 }, 'r1'); t.objectStore('pezzi').put(new Blob(['voce']), 'r1|0'); t.oncomplete = r; }); d.close(); const c = await caches.open('imc-pdf'); await c.put('/__pdf/abc@1', new Response('PDF di UNO')); Drive.logout(); await Privacy.conAltrui(); CopieVere.diPrima = async () => {}; %s; __chi = sessionStorage.chi = 'due'; Drive.login(); }" % ferma)
        # R49: con registrazioni o PDF di prima il cambio ora si ferma (copie_vere, V9); qui si prova la cancellazione interrotta, quindi quel controllo si salta
        s.a.wait_for_function('() => !!window.__fermo', timeout=15000); s.a.reload(); s.pronta(s.a)
        r = s.entra('due')
        resto = s.a.evaluate("async () => { const d = await dbAudio(); const n = await new Promise(r => { const q = d.transaction('reg').objectStore('reg').getAll(); q.onsuccess = () => r(q.result.length); }); d.close(); return [n, (await (await caches.open('imc-pdf')).keys()).length, JSON.stringify(Stato.esportaTutto()).includes('di UNO')]; }")
        ok(r[2] == 'due@example.com', t + ': era tutto su Drive, DUE entra (%s)' % r[1][:140]); ok(resto == [0, 0, False] or not r[2], t + ': DUE non trova registrazioni, PDF o dati di UNO %s' % resto); s.fine(t, 'VECCHIO di UNO')
@caso
def riapre_dopo_la_chiusura(b):
    """Chiusa a metà: chiunque riapra, anche senza rete, la cancellazione finisce prima di mostrare qualcosa. UNO rientra e ha tutto."""
    for chi, rete in (('due', False), ('uno', True), ('uno', False)):
        s = Caso(b); s.uno_dentro(); t = 'riapre %s %s' % (chi.upper(), 'con la rete' if rete else 'senza rete')
        s.a.evaluate("async () => { const c = await caches.open('imc-pdf'); await c.put('/__pdf/abc@1', new Response('PDF di UNO')); Drive.logout(); caches.delete = () => { window.__fermo = 1; return new Promise(() => 0); }; __chi = 'due'; Drive.login(); }")
        s.a.wait_for_function('() => !!window.__fermo', timeout=15000); s.c.set_offline(False); s.a.evaluate("r => { sessionStorage.chi = r[0]; sessionStorage.senza = r[1] ? '' : '1'; }", [chi, rete]); s.a.reload(); s.a.wait_for_selector('.tabbar')
        z = s.a.evaluate("async () => [(await (await caches.open('imc-pdf')).keys()).length, JSON.stringify(Stato.esportaTutto()).includes('di UNO'), localStorage.getItem('imc-svuota'), Privacy.accLocale()]"); ok(z == [0, False, None, ''], t + ': la cancellazione è finita prima di entrare %s' % z)
        s.a.evaluate("() => { sessionStorage.senza = ''; window.__senzaRete = false; }"); s.pronta(s.a); r = s.entra(chi); ok(r[2] == chi + '@example.com', t + ': poi entra (%s)' % r[1])
        if chi == 'uno': ok(s.a.evaluate("() => Stato.prendi('vecchio')?.titolo") == 'VECCHIO di UNO', t + ': ritrova i suoi dati')
        s.fine(t, 'VECCHIO di UNO')
@caso
def esci_a_meta(b):
    """«Esci e cancella» e l'app si chiude mentre cancella: alla riapertura niente dati, PDF, registrazioni, chiavi AI, e l'account non è più collegato (se no la sincronia riporterebbe tutto)."""
    for dove, ferma in (('dopo i dati', "Stato.svuotaLocale = (v => async (...a) => { await v.apply(Stato, a); window.__fermo = 1; await new Promise(() => 0); })(Stato.svuotaLocale)"),
                        ('prima dei PDF', "caches.delete = () => { window.__fermo = 1; return new Promise(() => 0); }"), ('prima delle registrazioni', "Allegati.svuota = () => { window.__fermo = 1; return new Promise(() => 0); }")):
        s = Caso(b); s.uno_dentro(); t = '«Esci e cancella» chiuso a metà, ' + dove
        s.a.evaluate("async () => { const c = await caches.open('imc-pdf'); await c.put('/__pdf/abc@1', new Response('PDF di UNO')); localStorage.setItem('imc-gemini-chiave', '\"finta\"'); %s; void Privacy.esci(true); }" % ferma)
        s.a.wait_for_function('() => !!window.__fermo', timeout=15000); s.a.reload(); s.pronta(s.a); s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
        z = s.a.evaluate("async () => [(await (await caches.open('imc-pdf')).keys()).length, JSON.stringify(Stato.esportaTutto()).includes('di UNO'), localStorage.getItem('imc-svuota'), localStorage.getItem('imc-gemini-chiave'), Drive.stato.email, Privacy.accLocale()]")
        ok(z == [0, False, None, None, '', ''], t + ': alla riapertura è finito e si è fuori %s' % z); r = s.entra('uno'); ok(r[2] == 'uno@example.com' and s.a.evaluate("() => !!Stato.prendi('vecchio')"), t + ': UNO rientra e ritrova tutto (%s)' % r[1]); s.fine(t, 'VECCHIO di UNO')
@caso
def senza_ricarica(b):
    """«Salva e scollega» cancella e resta aperta: da lì si deve poter salvare ancora. Solo chi poi ricarica la pagina smette di scrivere."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate(SEGNA); s.a.evaluate("async () => { await Privacy.svuotaAccount(() => true); Drive.logout(); }"); crea(s.a, 'dopo', 'SCRITTO DOPO'); s.a.evaluate('() => Stato.scritto()')
    ok(s.a.evaluate('() => window.__stessa === 1'), 'cancellato senza ricaricare: la pagina è la stessa'); s.a.reload(); s.pronta(s.a); ok(s.a.evaluate("() => [Stato.prendi('dopo')?.titolo, !!Stato.prendi('vecchio')]") == ['SCRITTO DOPO', False], 'cancellato senza ricaricare: ciò che si scrive dopo resta, i dati di prima no')
    ok(not s.errori, 'cancellato senza ricaricare: nessun errore %s' % s.errori[:2]); s.c.close()
@caso
def guasto_a_meta(b):
    """Un archivio dà errore dopo che i dati sono già cancellati: la pagina si ricarica e finisce, non resta aperta senza salvare più niente."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate(SEGNA); s.a.evaluate("async () => { const c = await caches.open('imc-pdf'); await c.put('/__pdf/abc@1', new Response('PDF di UNO')); Allegati.svuota = () => Promise.reject(Error('archivio')); void Privacy.esci(true).catch(() => 0); }")
    s.a.wait_for_function("() => !window.__stessa && !!document.querySelector('.tabbar')", timeout=15000); s.pronta(s.a); crea(s.a, 'dopo', 'SCRITTO DOPO'); s.a.evaluate('() => Stato.scritto()'); s.a.reload(); s.pronta(s.a)
    z = s.a.evaluate("() => [Stato.prendi('dopo')?.titolo, !!Stato.prendi('vecchio'), localStorage.getItem('imc-svuota'), Drive.stato.email]"); ok(z == ['SCRITTO DOPO', False, None, ''], 'errore a metà di «Esci e cancella»: finisce da sé e poi si salva %s' % z); s.c.close()
@caso
def foglio_nell_altra(b):
    """Un evento cambiato e non salvato nella SECONDA finestra mentre nella prima entra DUE: non va nel Drive di DUE. Limite noto: quel testo si perde quando la finestra si ricarica."""
    s = Caso(b); s.uno_dentro(); crea(s.a, 'visita', 'VISITA di UNO', 'evento')
    for _ in range(3): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    d = s.apri(); d.evaluate("() => { Drive.programma = () => {}; apriEvento(Stato.prendi('visita')); }"); d.locator('.foglio input[type=text]').first.fill('ULTIMO di UNO'); d.evaluate(SEGNA)
    s.a.evaluate('() => Drive.logout()'); r = s.entra('due'); ok(r[2] == 'due@example.com', 'foglio aperto nella seconda finestra: DUE entra (%s)' % r[1]); d.wait_for_function("() => !window.__stessa && !!document.querySelector('.tabbar')", timeout=20000)
    ok(not d.locator('.foglio').count(), 'foglio aperto nella seconda finestra: si è ricaricata, senza il foglio di UNO'); s.fine('foglio aperto nella seconda finestra', 'VISITA di UNO')
@caso
def una_cancellazione_sola(b):
    """La seconda finestra si ricarica mentre la prima sta ancora cancellando (qui 0,8 s in più): vede il segno, ma non ricomincia da capo."""
    s = Caso(b); s.uno_dentro(); conta = []; s.c.expose_function('__pulita', lambda n: conta.append(n))
    s.c.add_init_script("{ const v = IDBObjectStore.prototype.clear; IDBObjectStore.prototype.clear = function () { void __pulita(this.name); return v.call(this); }; const o = CacheStorage.prototype.delete; CacheStorage.prototype.delete = async function (n) { await new Promise(r => setTimeout(r, 400)); return o.call(this, n); }; }")
    s.a.reload(); s.pronta(s.a); d = s.apri(); d.evaluate(SEGNA); s.a.evaluate('() => Drive.logout()'); conta.clear(); r = s.entra('due'); ok(r[2] == 'due@example.com', 'due finestre: DUE entra (%s)' % r[1])
    crea(s.a, 'di-due', 'APPENA SCRITTO DA DUE'); s.a.evaluate('() => { window.__resto = 1; }'); d.wait_for_function("() => !window.__stessa && !!document.querySelector('.tabbar')", timeout=20000)   # l'altra si è ricaricata ed è ripartita: `finisci` viene prima della schermata
    ok(conta.count('reg') == 1, 'due finestre: si cancella una volta sola %s' % conta); ok(s.a.evaluate("() => [window.__resto, Stato.prendi('di-due')?.titolo]") == [1, 'APPENA SCRITTO DA DUE'], 'due finestre: ciò che DUE scrive subito dopo resta, e la sua pagina non si ricarica di nuovo'); d.close(); s.fine('due finestre', 'VECCHIO di UNO')
@caso
def scrive_dopo_il_segno(b):
    """Il segno c'è, i dati sono ancora qui e una finestra con la versione di prima (che non lo conosce) ci scrive: alla riapertura non si cancella niente."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate("async () => { localStorage.setItem('imc-svuota', String(Date.now())); await new Promise(r => setTimeout(r, 5)); await %s; await Stato.scritto(); Drive.logout(); }" % CREA); s.a.reload(); s.pronta(s.a)
    ok(s.a.evaluate("() => [!!Stato.prendi('ultimo'), !!Stato.prendi('vecchio'), localStorage.getItem('imc-svuota')]") == [True, True, None], 'scritto dopo il segno: niente cancellato'); r = s.entra('due'); ok(not r[2] and 'cose di uno@' in r[1], 'e DUE è fermato'); s.fine('scritto dopo il segno')
LEZIONE = """void (async () => { await Stato.salva({ id: 'l-gli', type: 'libro', updatedAt: 0, nome: 'Il glicine', materia: 'Giardinaggio', fonte: 'auto', mappa: null, pdf: [{ nome: 'g.pdf', id: 'locale-l-gli', versione: 'v1', pagine: 3 }] });
  await TestoPdf.inCache('bib:locale-l-gli', 'eol', ['Il glicine si avvolge ai sostegni.', 'La potatura si fa due volte.', 'Fine.']); await caricaMotoreStudio(); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
  await Stato.salva({ id: Lezione.idDi('l-gli', [1, 2]), type: 'lezione', v: 1, updatedAt: 0, fileId: 'l-gli', pagine: [1, 2], titolo: 'Il glicine', materia: 'Giardinaggio', livello: 'media', pos: 0, schermate: [{ concetto: 'La pianta', pagine: [1], livello: 'media', testo: 'Si avvolge ai sostegni [p. 1].', domande: [] }] }); void Lezione.apri('l-gli', [1, 2]); })()"""
@caso
def ogni_schermata(b):
    """Dove si scrive, `aperto()` se ne accorge; a schermata chiusa no."""
    s = Caso(b); s.uno_dentro(); a = s.a; ap = lambda: a.evaluate('() => Aggiornamento.aperto()'); D = "[{ id: 'q1', sk: 'x', t: 'mcq', q: 'Quanto fa 2 + 2?', o: ['4', '3', '5', '6'], c: 0, e: 'Fa 4.' }, { id: 'q2', sk: 'x', t: 'fill', q: '40 + 2?', a: ['42'], show: '42', e: '42.' }]"
    for scheda in ('oggi', 'cal', 'studio', 'altro'): a.evaluate('x => vai(x)', scheda); a.wait_for_function(QUIETE); ok(not ap(), 'scheda «%s» senza niente di scritto: libera' % scheda)
    a.evaluate("() => vai('oggi')")
    for n, f in (('evento', "apriEvento(undefined, undefined, { inizio: new Date() })"), ('promemoria', 'apriTask()'), ('appunto', 'apriAppunto()'),
                 ('quiz', "void QuizApp.apri({ id: 'x' }, 'Prova', 'x', { id: 'ca', titolo: 'P', k: 1, n: 2 }, () => %s, { occh: 'P', titolo: 'P', modo: 'studio' })" % D),
                 ('lezione', LEZIONE),
                 ('chat con Wind', "void caricaChunk('mascotte.js', () => typeof Mascotte !== 'undefined').then(() => Mascotte.apri())")):
        a.evaluate('() => { %s; }' % f); a.locator('dialog[open]').first.wait_for(timeout=8000); ok(ap(), n + ' in corso: se ne accorge')
        a.wait_for_function("() => { const d = [...document.querySelectorAll('dialog[open]')].at(-1); if (!d) return true; [...d.querySelectorAll('button')].find(x => /^(Chiudi|Annulla)$/.test(x.textContent))?.click(); return false; }", polling=250, timeout=8000)
        ok(not ap(), n + ' chiuso: libera')
    ok(not s.errori, 'nessun errore %s' % s.errori[:2]); s.c.close()
@caso
def avanti_e_indietro(b):
    s = Caso(b); s.uno_dentro(); s.a.evaluate('() => Privacy.esci(false)'); r = s.entra('due'); ok(r[2] == 'due@example.com', 'UNO → DUE: entra')
    crea(s.a, 'di-due', 'SCRITTO DA DUE'); s.a.evaluate('() => { __senzaRete = true; }'); s.a.evaluate('() => Privacy.esci(false)'); s.a.evaluate('() => { __senzaRete = false; }')
    r = s.entra('uno'); ok(not r[2] and 'due@example.com' in r[1], 'DUE → UNO con cose di DUE solo qui: fermato (%s)' % r[1][:90])
    s.entra('due'); s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000); s.a.evaluate('() => Privacy.esci(false)'); r = s.entra('uno'); ok(r[2] == 'uno@example.com', 'poi UNO rientra (%s)' % r[1][:120])
    for _ in range(2): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    t = s.a.evaluate('() => JSON.stringify(Stato.esportaTutto())'); ok('VECCHIO di UNO' in t and 'DA DUE' not in t, 'UNO ritrova i suoi dati e niente di DUE')
    ok('DA DUE' not in s.su('uno') and 'di UNO' not in s.su('due') and 'DA DUE' in s.su('due'), 'UNO → DUE → UNO: ogni Drive ha solo le cose del suo account'); ok(not s.errori, 'UNO → DUE → UNO: nessun errore %s' % s.errori[:2]); s.c.close()
@caso
def disco_illeggibile(b):
    """Il disco non si rilegge per un momento: DUE è fermato o entra, ma l'app non resta a girare."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate("() => { Drive.logout(); window.__giri = 0; const v = DB.apri; DB.apri = () => { __giri++; return Promise.reject(Error('disco')); }; setTimeout(() => { DB.apri = v; }, 6000); __chi = 'due'; Drive.stato.messaggio = '…'; Drive.login(); }")
    s.a.wait_for_function("() => Drive.stato.sync !== 'incorso' && Drive.stato.messaggio !== '…'", timeout=5000); r = s.a.evaluate("() => [__giri, Drive.stato.sync, Drive.stato.messaggio, Drive.stato.email]"); ok(r[1] != 'incorso' and r[0] < 20, 'disco che non si rilegge: entro 5 s si ferma (%s)' % r); s.c.close()
def finestra_su_uno(b, sorda):
    s = Caso(b); s.uno_dentro(); d = s.c.new_page(); d.on('pageerror', lambda e: s.errori.append('d ' + str(e))); d.goto(base + 'index.html'); d.wait_for_selector('.tabbar')
    d.evaluate("async () => { Drive.programma = () => {}; HASH_AMMESSI.push(hashEmail('uno@example.com'), hashEmail('due@example.com')); Drive.precarica(); }"); d.evaluate('() => Drive.sincronizza(false)'); d.wait_for_function(FERMO, timeout=20000)
    t = 'seconda finestra rimasta su UNO' + (', che non sente la prima' if sorda else '')
    if sorda: d.evaluate("() => { window.addEventListener('storage', e => e.stopImmediatePropagation(), true); BroadcastChannel.prototype.postMessage = () => {}; }")
    for _ in range(2): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    d.evaluate(SEGNA); s.a.evaluate('() => Drive.logout()'); r = s.entra('due'); print('       %s: %s' % (t, r))
    if r[2] and not sorda: d.wait_for_function("() => !window.__stessa && !!document.querySelector('.tabbar')", timeout=20000)
    d.wait_for_selector('.tabbar')
    try: d.evaluate("async () => { Drive.programma = () => {}; await %s; }" % CREA); d.evaluate('() => Drive.sincronizza(false)'); d.wait_for_function(FERMO, timeout=20000)
    except Exception as e: print('       (la finestra si è ricaricata: %s)' % str(e)[:80])
    s.a.reload(); s.pronta(s.a); print('       dopo: a=%s d=%s, ultimo in uno=%s due=%s' % (s.a.evaluate('() => Drive.stato.email'), d.evaluate('() => [Drive.stato.email, Drive.stato.messaggio.slice(0, 90)]'), 'ULTIMO' in s.su('uno'), 'ULTIMO' in s.su('due')))
    if r[2]: s.a.evaluate("() => { __chi = 'due'; }")
    for _ in range(2): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    ok('VECCHIO di UNO' not in s.su('due'), t + ': nel Drive di DUE i dati di UNO non ci sono'); ok('VECCHIO di UNO' in s.su('uno'), t + ': nel Drive di UNO ci sono ancora'); print('       ULTIMO: uno=%s due=%s' % ('ULTIMO' in s.su('uno'), 'ULTIMO' in s.su('due')))
    ok(not s.errori, t + ': nessun errore %s' % s.errori[:2]); s.c.close()
@caso
def seconda_su_uno(b): finestra_su_uno(b, False)
@caso
def seconda_sorda(b): finestra_su_uno(b, True)
# --- 25/12 (6g.1.ao): un annullamento, poi la cancellazione riuscita, con la seconda finestra che si ricarica tardi (dietro, il browser rallenta i timer) e intanto salva da sola:
# rimetteva sul disco svuotato ciò che aveva tenuto da parte. Le modifiche fatte dopo l'uscita non portano il nome dell'account: chi entra dopo le avrebbe prese per sue
LENTA = "{ const v = window.setTimeout; window.setTimeout = (f, ms, ...a) => v(f, ms === 1 || ms === 5000 ? %d : ms, ...a); }"
def residui(b, ms, esce):
    s = Caso(b); s.uno_dentro(); d = s.apri(); d.evaluate("() => { sessionStorage.senza = 1; window.__senzaRete = true; " + LENTA % ms + " window.__n = 0; window.__t = setInterval(() => { void Stato.salva({ id: 'w' + window.__n++, type: 'appunto', updatedAt: 0, titolo: 'RESTO di UNO', testo: '' }); }, 60); window.__vecchia = 1; }"); d.wait_for_function('() => window.__n > 3')
    s.a.evaluate("() => { const v = Stato.svuotaLocale; window.__k = 0; Stato.svuotaLocale = function (f, ...a) { return v.call(this, __k++ ? () => true : () => false, ...a); }; Proteggi.cambio = async () => undefined; }")   # il primo no è forzato; poi si lascia passare, per guardare solo i residui
    t = '%s, finestra lenta %d ms' % ('esci e poi DUE' if esce else 'cambio diretto', ms)
    if esce: s.a.evaluate("() => { sessionStorage.chi = 'due'; void Privacy.svuotaAccount(() => true).then(() => Privacy.svuotaAccount(() => true, true)).then(() => { Drive.logout(); location.reload(); }); }"); s.a.wait_for_function("() => typeof Drive !== 'undefined' && window.__k === undefined && !!document.querySelector('.tabbar')", timeout=20000); s.pronta(s.a)   # 26/12: con `!window.__k` valeva anche la pagina vecchia (__k parte da 0), che si ricaricava durante la lettura
    else: s.a.evaluate('() => Drive.logout()'); s.entra('due')
    d.wait_for_function("() => !window.__vecchia && !!document.querySelector('.tabbar')", timeout=30000)
    if esce: s.entra('due')
    s.a.reload(); s.pronta(s.a); r = s.entra('due')
    for _ in range(2): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    disco = s.a.evaluate("async () => (await DB.apri()).filter(r => /RESTO/.test(r.titolo || '')).map(r => r.acc || 'nessuno')"); vede = s.a.evaluate("() => Stato.esporta().filter(r => /RESTO/.test(r.titolo || '')).length")
    ok(r[2] == 'due@example.com' and not disco and not vede and 'RESTO' not in s.su('due'), t + ': di UNO non resta niente, né qui né nel Drive di DUE (disco: %s, DUE vede: %d, Drive di DUE: %d)' % ({x: disco.count(x) for x in set(disco)}, vede, s.su('due').count('RESTO'))); s.c.close()
@caso
def scritto_durante_invio(b):
    """6g.1.at: UNO scrive mentre dati.json sale, poi esce e entra DUE: prima risultava tutto spedito e DUE entrava, cancellando."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate("""() => { const v = window.fetch; window.fetch = async (u, o) => { const r = await v(u, o); if (String(u).includes('/upload/') && !window.__su) { window.__su = 1; await new Promise(k => { window.__via = k; }); } return r; };
      const a = Stato.prendi('vecchio'); a.testo = 'x'; void Stato.salva(a); void Drive.sincronizza(false); }"""); s.a.wait_for_function('() => window.__via')
    s.a.evaluate("() => { const a = Stato.prendi('vecchio'); a.testo = 'ULTIMO di UNO'; void Stato.salva(a); __via(); }"); s.a.wait_for_function(FERMO, timeout=20000); s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
    s.a.evaluate('() => Drive.logout()'); s.entra('due'); s.fine('modifica scritta durante l\'invio')
@caso
def rete_falsa(b):
    """25/12: UNO esce con la sync a metà, DUE entra e Google risponde piano: per un istante si leggeva «Rete assente» con la rete buona. Se la rete manca davvero si deve ancora dire."""
    s = Caso(b); s.uno_dentro(); s.a.evaluate("""() => { sessionStorage.stati = ''; Drive.ascolta(() => { sessionStorage.stati += Drive.stato.sync + ' ' + Drive.stato.messaggio + '|'; }); const v = window.fetch, tieni = n => new Promise(r => { window[n] = r; });
      window.fetch = async (u, o) => { u = String(u); if (u.includes('/userinfo')) await tieni('__google'); else if (u.includes('googleapis') && !window.__una) { window.__una = 1; await tieni('__drive'); } return v(u, o); }; void Drive.sincronizza(false); }""")
    s.a.wait_for_function('() => !!window.__drive'); s.a.evaluate("() => { Drive.logout(); sessionStorage.chi = __chi = 'due'; window.__qui = 1; Drive.login(); }"); s.a.wait_for_function('() => !!window.__google')
    s.a.evaluate("async () => { __drive(); for (let i = 0; i < 20; i++) await new Promise(r => requestAnimationFrame(r)); }"); ok(s.a.evaluate('() => !!window.__google && Drive.stato.email') == '' and 'Rete assente' not in s.a.evaluate('() => sessionStorage.stati'), 'la sync di UNO finisce mentre Google controlla DUE: niente «Rete assente» (%s)' % s.a.evaluate('() => sessionStorage.stati'))
    s.a.evaluate('() => __google()'); s.a.wait_for_function("() => typeof Drive !== 'undefined' && !window.__qui && Drive.stato.sync === 'ok' && Drive.stato.email === 'due@example.com'", timeout=20000); ok(not s.errori, 'e DUE entra'); s.c.close()
    s = Caso(b); s.a.evaluate("() => { const v = window.fetch; window.fetch = async (u, o) => { if (String(u).includes('/userinfo')) throw new TypeError('Failed to fetch'); return v(u, o); }; }"); r = s.entra('uno'); ok(r[0] == 'offline' and 'Rete assente' in r[1] and not r[2], 'Google non raggiungibile davvero: si dice (%s)' % r[1]); s.c.close()
@caso
def residui_appunto(b):
    """La strada senza niente di forzato (D): nella seconda finestra un appunto scritto coi tasti e non ancora salvato. Si salva al blocco, quindi il primo no viene da sé. Restano finti il ritardo e i salvataggi in sottofondo."""
    for ms in (1000, 3000):
        s = Caso(b); s.uno_dentro(); d = s.apri(); d.evaluate("() => { sessionStorage.senza = 1; window.__senzaRete = true; " + LENTA % ms + " window.__vecchia = 1; }"); crea(d, 'ap', 'RESTO appunto', 'appunto', testo=''); s.a.wait_for_function("() => !!Stato.prendi('ap')")
        s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
        s.a.evaluate("() => { sessionStorage.no = sessionStorage.si = 0; const v = Stato.svuotaLocale; Stato.svuotaLocale = async function (...a) { const r = await v.apply(this, a); sessionStorage[r ? 'si' : 'no']++; return r; }; }")
        d.evaluate("() => { apriAppunto(Stato.prendi('ap')); window.__n = 0; setInterval(() => { if (document.body.inert) void Stato.salva({ id: 'w' + window.__n++, type: 'appunto', updatedAt: 0, titolo: 'RESTO di UNO', testo: '' }); }, 60); }"); d.locator('.appunto-testo').click(); d.keyboard.type('scritto a mano')
        s.a.evaluate("() => { sessionStorage.chi = 'due'; window.__qui = 1; void Privacy.esci(true); }"); s.a.wait_for_function("() => typeof Drive !== 'undefined' && !window.__qui && !!document.querySelector('.tabbar')", timeout=60000); n = s.a.evaluate('() => [+sessionStorage.no, +sessionStorage.si]'); s.pronta(s.a)
        d.wait_for_function("() => !window.__vecchia && !!document.querySelector('.tabbar')", timeout=30000); s.a.reload(); s.pronta(s.a); r = s.entra('due')
        for _ in range(2): s.a.evaluate('() => Drive.sincronizza(false)'); s.a.wait_for_function(FERMO, timeout=20000)
        disco = s.a.evaluate("async () => (await DB.apri()).filter(r => /RESTO/.test(r.titolo || '')).length")
        ok(r[2] == 'due@example.com' and n[0] >= 1 and n[1] == 1 and not disco and 'RESTO' not in s.su('due'), 'esci e poi DUE, appunto non salvato, finestra lenta %d ms: tentativi [no, sì] %s, sul disco %d, nel Drive di DUE %d' % (ms, n, disco, s.su('due').count('RESTO')))
        ok('scritto a mano' in s.su('uno'), 'e il testo dell\'appunto è nel Drive di UNO'); s.c.close()
@caso
def residui_uscita(b): [residui(b, ms, True) for ms in (1000, 3000, 10000)]
@caso
def residui_cambio(b): [residui(b, ms, False) for ms in (1000, 3000, 10000)]

with sync_playwright() as p:
    b = p.chromium.launch()
    for n, f in CASI.items():
        if SOLO and n not in SOLO: continue
        try: f(b)
        except Exception as e: ok(False, n + ' si è interrotto: ' + str(e)[:900].replace('\n', ' '))
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
