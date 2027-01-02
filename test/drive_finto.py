"""Drive finto in comune fra più dispositivi veri (pagine con l'app), per i test della sincronizzazione: niente rete, dati inventati.
22/12/2026, dalla caccia ai difetti. File con versione, cartelle, cestino di Drive (trashed), 404, e un gancio `prima` per far fallire o ritardare
una richiesta: prima(metodo, percorso, corpo) → None oppure (stato, testo)."""
import datetime, json, re
from urllib.parse import urlparse, parse_qs
from comune import PROPRIETARIO as MAIL   # account inventato (N149)
GIS = """window.google={accounts:{oauth2:{initTokenClient:()=>({requestAccessToken(){setTimeout(()=>this.callback({access_token:'t',expires_in:3600}),0)}}),revoke:(t,c)=>c&&c()}}};
const vera=window.fetch; window.fetch=async(url,o={})=>{ const u=String(url); if(!u.includes('googleapis.com')) return vera(url,o); if(window.__senzaRete) throw new TypeError('Failed to fetch');
 let c=o.body||''; if(o.body instanceof FormData) c=JSON.stringify({meta:JSON.parse(await o.body.get('metadata').text()),testo:await o.body.get('file').text()});
 const [st,t]=await __drv(o.method||'GET',u,String(c)); return new Response(t,{status:st,headers:{'content-type':'application/json'}}); };"""

class Drive:
    def __init__(s): s.f = {}; s.n = 1; s.v = 1; s.log = []; s.prima = None
    def _tocca(s, x):
        s.v += 1; x['version'] = str(s.v); x['modifiedTime'] = (datetime.datetime(2026, 12, 22) + datetime.timedelta(seconds=s.v)).isoformat() + 'Z'; x.setdefault('createdTime', x['modifiedTime']); return x
    def chiama(s, metodo, url, corpo):
        u = urlparse(url); q = {k: v[0] for k, v in parse_qs(u.query).items()}; s.log.append(metodo + ' ' + u.path)
        if s.prima:
            r = s.prima(metodo, u.path, corpo)
            if r: return list(r)
        nudo = lambda x: {k: v for k, v in x.items() if k != 'body'}
        if u.path.endswith('/userinfo'): return [200, json.dumps({'email': MAIL})]
        m = re.search(r'/files/?([^/]*)$', u.path); i = m and m[1]
        if u.path.startswith('/upload/'):
            c = json.loads(corpo)
            if i and i not in s.f: return [404, '404 File not found']
            fid = i or 'f%d' % s.n
            if not i: s.n += 1; s.f[fid] = {'id': fid, 'parents': c['meta'].get('parents')}
            s.f[fid].update(name=c['meta']['name'], body=c['testo'], mimeType='application/json'); return [200, json.dumps(nudo(s._tocca(s.f[fid])))]
        if not i:
            if metodo == 'POST': fid = 'd%d' % s.n; s.n += 1; s.f[fid] = s._tocca({'id': fid, **json.loads(corpo)}); return [200, json.dumps({'id': fid})]
            t = q.get('q', ''); nome = re.search(r"name = '([^']+)'", t); par = re.search(r"'([^']+)' in parents", t); con = re.search(r"name contains '([^']+)'", t); cart = "mimeType = 'application/vnd.google-apps.folder'" in t
            l = [x for x in s.f.values() if not x.get('trashed') and (not nome or x['name'] == nome[1]) and (not par or par[1] in (x.get('parents') or [])) and (not cart or x.get('mimeType', '').endswith('folder')) and (not con or con[1] in x['name'])]
            k = q.get('orderBy', 'modifiedTime desc').split(' '); l.sort(key=lambda x: x.get(k[0], ''), reverse=k[-1] == 'desc')
            return [200, json.dumps({'files': [nudo(x) for x in l]})]
        if i not in s.f: return [404, '404 File not found']
        if q.get('alt') == 'media': return [200, s.f[i]['body']]
        if metodo == 'PATCH':
            x = s.f[i]; x.update(json.loads(corpo) if corpo else {})
            if 'addParents' in q: x['parents'] = [p for p in (x.get('parents') or []) if p != q.get('removeParents')] + [q['addParents']]
            return [200, json.dumps(nudo(s._tocca(x)))]
        if metodo == 'DELETE': raise AssertionError('DELETE verso Drive: l\'app non elimina mai file')
        return [200, json.dumps(nudo(s.f[i]))]
    def nomi(s, nome): return [x for x in s.f.values() if x['name'] == nome and not x.get('trashed')]
    def record(s): return {r['id']: r for x in s.nomi('dati.json') for r in json.loads(x['body'])['records']}

def dispositivo(b, base, drv, off=0, ctx=None, rete=True):
    """Una pagina con l'app su un dispositivo nuovo (o un'altra scheda di `ctx`); `off` = orologio spostato, in ms; `rete=False` = Drive non risponde già dall'apertura (staccata dopo, la sync d'avvio era già partita)."""
    if ctx is None:
        ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
        ctx.route('**/*google*/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
        ctx.expose_function('__drv', lambda m, u, c: drv.chiama(m, u, c)); ctx.add_init_script(GIS)
        if off: ctx.add_init_script('{const D=Date,k=%d;window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}' % off)
    pg = ctx.new_page(); rete or pg.add_init_script('window.__senzaRete = true;'); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e)))
    pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => document.querySelectorAll('.aiuto, .foglio-sfondo').forEach(x => x.remove())"); return pg

ATTESA = "() => Drive.stato.sync !== 'incorso' && Drive.stato.sync !== 'attesa'"
def sync(pg):
    # 26/12: a_mano ferma le sync programmate dopo, non quella già in partenza (3 s dopo una modifica). Se ne trova una in corso l'app torna subito, e quella può aver letto Drive prima dell'altro dispositivo: si aspetta che finisca, poi si chiede la propria
    pg.wait_for_function("() => Drive.stato.sync !== 'incorso'", timeout=20000); pg.evaluate("() => Drive.sincronizza(false)"); pg.wait_for_function("() => Drive.stato.sync !== 'incorso'", timeout=20000); return pg.evaluate('() => [Drive.stato.sync, Drive.stato.messaggio]')
def tutto_su(pg):
    """Sync finché qui non resta niente di suo: dopo un accesso l'app crea da sé alcuni record (materie), che partono con la sync dopo."""
    for _ in range(6):
        sync(pg)
        if pg.evaluate("() => Drive.nonSpediti(Drive.stato.email)") == 0: return
    raise AssertionError('qualcosa non arriva mai su Drive')
def a_mano(pg): pg.evaluate("() => { Drive.programma = () => {}; }")   # da qui la sync parte solo quando la chiede il test
def crea(pg, id, titolo, tipo='evento', **x):
    r = {'id': id, 'type': tipo, 'updatedAt': 0, 'titolo': titolo, **({'inizio': '2026-12-23T09:00', 'fine': '2026-12-23T10:00', 'tuttoIlGiorno': False} if tipo == 'evento' else {'testo': ''}), **x}
    pg.evaluate('async r => { await Stato.salva(r); }', r)
def cambia(pg, id, **x): pg.evaluate('async ([id, x]) => { await Stato.salva(Object.assign(Stato.prendi(id), x)); }', [id, x])
def vede(pg, id, campo='titolo'): return pg.evaluate('([id, c]) => { const r = Stato.rec.get(id); return r ? r.deleted ? "(eliminato)" : r[c] ?? null : null; }', [id, campo])
