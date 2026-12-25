"""23/12/2026 (varco trovato da D): un'operazione in più passaggi comincia con l'account UNO e, a metà, si esce ed entra DUE. Drive.firma protegge la singola richiesta;
qui si prova l'operazione intera: fermata dentro OGNI sua richiesta, una alla volta, mentre DUE entra. Dopo: nessuna richiesta con il token di DUE porta dati di UNO
o tocca file e cartelle di UNO. Quando DUE prende il posto di UNO la pagina si ricarica (25/12): per questo la richiesta di UNO riparte appena l'account è DUE, prima che la pagina se ne vada; se DUE è fermato, dopo. Due Drive separati, dati inventati. Operazioni: ponte (invio e lettura), testo dei PDF, blocchi dei PDF, copia dei PDF, audio, allegati, appunti, calendario.
Uso: python3 test/varco_account.py"""
import json, os, re, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comune import servi
from drive_finto import Drive, a_mano, crea
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
GIS = """window.__chi=sessionStorage.chi||'uno'; window.google={accounts:{oauth2:{initTokenClient:()=>(window.__pronto=1,{requestAccessToken(){ const t=__chi; setTimeout(()=>this.callback({access_token:t,expires_in:3600,scope:'https://www.googleapis.com/auth/drive.readonly'}),0)}}),revoke:(t,c)=>c&&c()}}};
const vera=window.fetch; window.__n=0; window.__ferma=0; window.__corso=0;
window.fetch=async(url,o={})=>{ const u=String(url); if(!u.includes('googleapis.com')) return vera(url,o);
 let c=o.body||''; if(o.body instanceof FormData) c=JSON.stringify({meta:JSON.parse(await o.body.get('metadata').text()),testo:await o.body.get('file').slice(0,3e5).text()}); else if(typeof c!=='string') c='(byte) '+new TextDecoder().decode(new Uint8Array(c.buffer||c).slice(0,200));
 const t=(new Headers(o.headers||{}).get('Authorization')||'').replace('Bearer ',''); const conta=window.__conta&&t==='uno'&&!u.includes('/userinfo');
 __corso++; try { const [st,x]=await __drv(t,o.method||'GET',u,String(c)); const qui=conta&&++__n===window.__passo; if(qui&&!window.__corpo){ window.__ferma=1; await new Promise(k=>{ window.__via=k; }); }
 const aMeta=()=>new ReadableStream({async pull(c){ window.__ferma=1; await new Promise(k=>{ window.__via=k; }); c.enqueue(new TextEncoder().encode(x)); c.close(); }});   // la risposta è arrivata, il contenuto no
 return new Response(st===204?null:qui&&window.__corpo?aMeta():x,{status:st,headers:{'content-type':'application/json',...(u.includes('uploadType=resumable')?{Location:'https://www.googleapis.com/upload/drive/v3/files?ripresa=1'}:{})}}); } finally { __corso--; } };"""
OP = {
 'ponte, invio': "async () => { __ponte.forse(Date.now() + 1e8, true).then(x => { __fine = String(x); }); }",
 'ponte, lettura da Claude': "async () => { __ponte.daClaude().then(x => { __fine = 'uniti ' + x; }, e => { __fine = e.message; }); }",
 'testo di un PDF': "async () => { FontiStudioDrive.salvaTesto({ id: 'pdfuno', modificato: 'v1' }, ['MARCA-UNO pagina'.repeat(3), 'MARCA-UNO due']).then(() => { __fine = 'ok'; }, e => { __fine = e.message; }); }",
 'blocchi di un PDF': "async () => { await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined'); window.caricaPdfJs = async () => { throw Error('PDF finto'); }; PdfPezzi.prepara({ id: 'pdfuno', modificato: 'v1' }, new Blob(['MARCA-UNO'.repeat(2100000)]), '', true).then(() => { __fine = 'ok'; }, e => { __fine = e.message; }); }",
 'copia di un PDF': "async () => { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); window.__copia().then(x => { __fine = 'restano ' + x; }, e => { __fine = e.message; }); }",
 'allegati': "async () => { const r = await Allegati.metti('data:image/png;base64,MARCAUNO' + 'A'.repeat(3000)); __fine = r ? '' : 'non messo'; Allegati.caricaInAttesa().then(x => { __fine = 'caricati ' + x; }, e => { __fine = e.message; }); }",
 'appunto su Drive': "async () => { Appunti.suDrive({ id: 'ap-x', type: 'appunto', updatedAt: 1, titolo: 'MARCA-UNO', testo: 'MARCA-UNO' }).then(() => { __fine = 'ok'; }, e => { __fine = e.message; }); }",
 'specchio di Google Calendar': "async () => { imp().gcal = true; localStorage.removeItem('imc-gcal-inviati'); GCal.allinea(true).then(x => { __fine = 'inviati ' + x; }, e => { __fine = e.message; }); }",
}
# letture: ciò che UNO ha chiesto non deve entrare nei dati, nelle chiavi o nel lettore di DUE. Due modi: fermata prima della risposta e a metà del contenuto
LEGGI = {
 'lettura di appunti importati': "async () => { await caricaChunk('biblioteca-appunti.js', () => typeof appuntiDaDrive !== 'undefined'); appuntiDaDrive([{ id: __id.md, name: 'a.md' }, { id: __id.md2, name: 'b.md' }]).then(n => { __fine = 'importati ' + n; }, e => { __fine = e.message; }); }",
 'lettura dei pacchetti di studio': "async () => { Studio.caricaDaDrive().then(n => { __fine = 'trovati ' + n; }, e => { __fine = e.message; }); }",
 'lettura delle chiavi AI': "async () => { IA.impostaChiave('groq', ''); Spiega.pronta().then(si => { __fine = 'chiave ' + si; }, e => { __fine = e.message; }); }",
 'lettura del testo di un PDF': "async () => { FontiStudioDrive.testo('MARCA.pdf').then(p => { __fine = 'pagine ' + p.length; }, e => { __fine = e.message; }); }",
 'lettura di un PDF': "async () => { PdfCache.prendi(__id.pdf).then(x => { __fine = 'byte ' + x.length; }, e => { __fine = e.message; }); }",
}
SEMINA = """async () => { const st = Drive.idCartella('studio'), mette = (n, d, t) => Drive.carica(n, d, t, 'application/json');
 window.__id = { md: await mette('a.md', st, '# MARCA-UNO appunto\\n\\ntesto MARCA-UNO'), md2: await mette('b.md', st, '# MARCA-UNO due\\n\\naltro MARCA-UNO'), pdf: await mette('MARCA.pdf', st, 'MARCA-UNO '.repeat(400)) };
 await mette('piano.json', st, JSON.stringify({ formato: 'pacchetto-studio', versione: 1, tipo: 'piano', id: 'piano-uno', titolo: 'MARCA-UNO piano', aggiornato: '2030-01-01', giorniTeoria: 1, giorni: [] }));
 await mette('chiave-ai.json', Drive.idCartella('dati'), JSON.stringify({ v: 2, chiavi: { groq: 'gsk_MARCA' } })); }"""
RESTI = """async () => { const o = []; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (localStorage.getItem(k).includes('MARCA')) o.push(k); } return o; }"""
SOLO_OP, provate = os.environ.get('SOLO_OP', ''), 0   # (non SOLO, che è di tutti.sh: con SOLO=varco_account qui non si provava niente e il test passava) SOLO_OP=lettura: solo le operazioni con quella parola nel nome
with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, op, corpo_lento in [(n, o, 0) for n, o in OP.items()] + [(n, o, k) for n, o in LEGGI.items() for k in (0, 1)]:
        if SOLO_OP not in nome: continue
        provate += 1
        passi = dentro = 0; male = []; esiti = set()
        for passo in range(1, 30):
            due = {'uno': Drive(), 'due': Drive()}; due['due'].n = 5000; log = []
            def chiama(t, m, u, c):
                log.append((t, m, u, c))
                if '/userinfo' in u: return [200, json.dumps({'email': t + '@example.com'})]
                if '/calendar/v3/' in u: return [204, ''] if m == 'DELETE' else [200, json.dumps({'id': 'cal-' + t, 'items': []})]
                if 'ripresa=1' in u: return [200, json.dumps({'id': 'pdf-' + t})]
                if 'uploadType=resumable' in u: return [200, '{}']
                return due[t].chiama(m, u, c)
            c = b.new_context(bypass_csp=True, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); c.route('https://**/*', lambda r: r.abort()); c.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto')); c.expose_function('__drv', chiama); c.add_init_script(GIS)
            q = c.new_page(); pe = []; q.on('pageerror', lambda e: pe.append(str(e))); q.goto(base + 'index.html'); q.wait_for_selector('.tabbar'); a_mano(q)
            q.evaluate("async () => { HASH_AMMESSI.push(hashEmail('uno@example.com'), hashEmail('due@example.com')); await caricaFontiDrive(); window.__ponte = { ...Ponte }; Ponte.forse = async () => 'spento'; Drive.precarica(); }"); q.wait_for_function('() => window.__pronto'); q.evaluate('() => { Drive.login(); }')   # 25/12 (rosso in CI 51783010733): prima che lo script di Google sia arrivato, login() chiede solo di toccare di nuovo
            q.wait_for_function("() => Drive.stato.email === 'uno@example.com' && Drive.stato.sync === 'ok'", timeout=20000); crea(q, 'di-uno', 'MARCA-UNO evento')
            if nome == 'copia di un PDF': q.evaluate("async () => { await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); window.__copia = CopiaPdf.copiaTutti; CopiaPdf.copiaTutti = async () => 0; await PdfCache.conserva('locale-x', new TextEncoder().encode('MARCA-UNO pdf'), 'v1'); await Stato.salva({ id: 'lib', type: 'libro', updatedAt: 0, nome: 'MARCA-UNO', fonte: 'auto', mappa: null, pdf: [{ nome: 'MARCA-UNO.pdf', id: 'locale-x', versione: 'v1', pagine: 1 }] }); }")
            if nome == 'ponte, lettura da Claude':   # un invio di Claude nella cartella di UNO
                q.evaluate("async () => { const cart = await Drive.sottocartella('ponte'); await Drive.carica('claude.s1.p1.json', cart, JSON.stringify({ formato: 'imc-ponte-claude-1', serie: 's1', salvatoIl: new Date().toISOString(), parte: 0, parti: 1, da: 0, records: [{ id: 'da-claude', type: 'appunto', updatedAt: Date.now(), titolo: 'MARCA-UNO', testo: '' }] }), 'application/json'); }")
            q.evaluate("async () => { await Stato.scritto(); await Drive.sincronizza(false); }"); q.wait_for_function("() => Drive.stato.sync === 'ok' && __corso === 0", timeout=20000)
            if nome in LEGGI: q.evaluate(SEMINA)
            q.evaluate("([n, lento]) => { window.__fine = ''; window.__passo = n; __n = 0; window.__conta = 1; window.__corpo = lento; }", [passo, corpo_lento]); q.evaluate(op)
            q.wait_for_function('() => __ferma || __fine', timeout=30000)
            if not q.evaluate('() => __ferma'): esiti.add(q.evaluate('() => __fine')); c.close(); break   # l'operazione ha meno richieste di così
            passi += 1; q.evaluate("() => { Drive.logout(); __chi = sessionStorage.chi = 'due'; Drive.login(); const t = setInterval(() => { if (Drive.stato.email === 'due@example.com') { clearInterval(t); __via(); } }); }")
            # DUE entra, oppure è fermato perché qui c'è qualcosa di solo UNO (immagini e PDF non ancora su Drive): vanno bene tutti e due
            q.wait_for_function("() => typeof Drive !== 'undefined' && Drive.stato.email === 'due@example.com' && Drive.stato.sync === 'ok' || typeof Drive !== 'undefined' && /Solo su questo dispositivo ci sono cose di uno@/.test(Drive.stato.messaggio)", timeout=20000); entrato = q.evaluate('() => !!Drive.stato.email'); dentro += entrato; suoi = set(due['uno'].f)
            q.evaluate('() => window.__via?.()'); q.wait_for_function('() => (!window.__via || __fine) && __corso === 0', timeout=30000); q.evaluate('() => new Promise(r => setTimeout(r, 60))'); q.wait_for_function('() => __corso === 0')
            for t, m, u, corpo in log:
                if t == 'due' and ('MARCA' in corpo or 'cal-uno' in u or re.search(r'\b(' + '|'.join(suoi) + r')\b', u + corpo)): male.append('%d %s %s' % (passo, m, u.split('googleapis.com')[1][:50]))
            if 'MARCA' in json.dumps([x.get('body', '') + x['name'] for x in due['due'].f.values()]): male.append('%d nel Drive di DUE' % passo)
            if entrato and q.evaluate("() => Stato.esporta().some(r => JSON.stringify(r).includes('MARCA'))"): male.append('%d dati di UNO in quelli di DUE' % passo)
            if entrato and nome in LEGGI: male += ['%d resta %s' % (passo, x) for x in q.evaluate(RESTI)]; f = q.evaluate("() => window.__fine || ''"); male += ['%d %s consegnati a DUE' % (passo, f)] if f.startswith('byte') else []
            if pe: male.append('errore di pagina ' + pe[0])
            c.close()
        ok(passi > 0 and not male, '%s: fermata in ognuna delle %d richieste (DUE entrato in %d), con lui non parte niente di UNO %s; senza interruzioni finisce (%s)' % (nome + (', a metà del contenuto' if corpo_lento else ''), passi, dentro, male[:3], ', '.join(esiti)))
    b.close()
ok(provate > 0, 'operazioni provate: %d' % provate)
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
