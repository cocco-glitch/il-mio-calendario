"""Audit 17/12 n. 16 (19/12): icone e font (e fino al 20/12 le voci eSpeak) non si riscaricano a ogni versione dell'app.
Prima: a ogni versione il worker riscaricava 5,7 MB (102 file), di cui 3,0 MB che non cambiano mai (voci 2,1 MB, icone 0,86 MB,
font 0,06 MB). Ora stanno nella cache «imc-statici», con chiave = percorso + impronta del contenuto calcolata dalla build:
- un file con la stessa impronta non si riscarica (prova: lo si toglie dal server e l'aggiornamento riesce lo stesso);
- un file che cambia contenuto senza cambiare nome arriva nuovo (impronta diversa) e la voce vecchia sparisce;
- la banca quiz (/studio/) sta in «imc-studio» e sopravvive all'aggiornamento.
Il server è una copia di dist/, così il test cambia i file «sul server» come farebbe un rilascio."""
import os, re, json, shutil, tempfile, hashlib
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async, attesa

dist = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
tmp = tempfile.mkdtemp(); radice = os.path.join(tmp, 'd'); shutil.copytree(dist, radice)
srv, _ = servi(radice)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

def impronta(rel):
    with open(os.path.join(radice, rel), 'rb') as f: return hashlib.sha256(f.read()).hexdigest()[:12]

SW = os.path.join(radice, 'sw.js')
with open(SW, encoding='utf-8') as f: testo_sw = f.read()
m = re.search(r'const STATICI = (\{[^}]*\});', testo_sw)
statici = json.loads(m.group(1)) if m else {}
attesi = {d + '/' + f for d in ('icone', 'font') for f in os.listdir(os.path.join(radice, d))} - {'font/OFL.txt'}   # V1 (20/12): niente più voci eSpeak
ok(m is not None and set(statici) == attesi, 'build: STATICI elenca icone e font (%d attesi, %d trovati)' % (len(attesi), len(statici)))
ok(not os.path.exists(os.path.join(radice, 'voci')) and not any(k.startswith('voci/') for k in statici), 'V1: nessuna voce eSpeak in dist/ né in STATICI')
ok(all(statici.get(k) == impronta(k) for k in attesi), 'build: l’impronta di ogni file è lo sha256 del contenuto (12 cifre)')

CHIAVI = """async (n) => (await (await caches.open(n)).keys()).map(r => { const u = new URL(r.url); return u.pathname.replace(/^\\//, '') + u.search; })"""
AGGIORNA = """async () => { const reg = await navigator.serviceWorker.getRegistration(); await reg.update();
  const w = reg.installing || reg.waiting; if (!w) return 'nessun worker nuovo';
  if (w.state !== 'installed') { const st = await new Promise(ok => { w.addEventListener('statechange', () => (w.state === 'installed' || w.state === 'redundant') && ok(w.state)); setTimeout(() => ok('scaduto:' + w.state), 15000); }); if (st !== 'installed') return st; }
  await new Promise(ok => { navigator.serviceWorker.addEventListener('controllerchange', ok, { once: true }); reg.waiting.postMessage('salta'); }); return 'ok'; }"""
LUNGHEZZA = """async (u) => { try { const r = await fetch(u); return r.ok ? (await r.arrayBuffer()).byteLength : -r.status; } catch (e) { return -1; } }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }")
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => (!!navigator.serviceWorker.controller)')

    # --- installazione: i file immutabili in «imc-statici», non nella cache della versione ---
    vecchia = pg.evaluate("async () => (await caches.keys()).find(n => /^imc-[a-z0-9]{8,}$/.test(n))")
    nella_statici = set(pg.evaluate(CHIAVI, 'imc-statici'))
    ok(nella_statici == {k + '?h=' + v for k, v in statici.items()} and nella_statici, 'imc-statici ha ogni file immutabile con la sua impronta (%d voci)' % len(nella_statici))
    nella_versione = {k.split('?')[0] for k in pg.evaluate(CHIAVI, vecchia)} if vecchia else set()
    ok(vecchia and not (nella_versione & attesi), 'la cache della versione non contiene più icone e font (%d in comune)' % len(nella_versione & attesi))
    ok('app.js' in nella_versione and 'index.html' in nella_versione, 'la cache della versione ha ancora i file dell’app')

    # banca quiz: un file di studio letto prima dell'aggiornamento
    studio = next(f for f in sorted(os.listdir(os.path.join(radice, 'studio'))) if f.endswith('.json'))
    ok(pg.evaluate(LUNGHEZZA, 'studio/' + studio) > 0, 'il file di studio %s si legge' % studio)
    ok(attesa(attendi_async, pg, "async (u) => !!(await (await caches.open('imc-studio')).match(u, { ignoreSearch: true }))", 'studio/' + studio, timeout=5000), 'il file di studio entra in imc-studio')

    # --- rilascio nuovo: build diversa, un font tolto dal server (stessa impronta), un'icona cambiata (impronta nuova) ---
    font = sorted(k for k in statici if k.startswith('font/'))[0]
    lungo_font = os.path.getsize(os.path.join(radice, font))
    os.remove(os.path.join(radice, font))
    icona = 'icone/icona-180.png'
    with open(os.path.join(radice, icona), 'ab') as f: f.write(b'\0' * 37)
    vecchia_imp, nuova_imp = statici[icona], impronta(icona)
    nuovo_sw = testo_sw.replace(vecchia[4:], 'zzzzzzzz').replace('"%s":"%s"' % (icona, vecchia_imp), '"%s":"%s"' % (icona, nuova_imp))
    ok(nuovo_sw.count(nuova_imp) == 1, 'preparazione: impronta nuova dell’icona scritta nel worker')
    with open(SW, 'w', encoding='utf-8') as f: f.write(nuovo_sw)
    esito = pg.evaluate(AGGIORNA)
    ok(esito == 'ok', 'l’aggiornamento riesce anche se il font non è più sul server: non lo riscarica (%s)' % esito)
    pg.wait_for_selector('.tabbar')
    try: attendi_async(pg, "async (v) => !(await caches.keys()).includes(v)", vecchia, timeout=10000)
    except Exception: ok(False, 'la cache della versione vecchia sparisce dopo «Aggiorna»')

    ok(pg.evaluate(LUNGHEZZA, font) == lungo_font, 'il font arriva dalla cache imc-statici (%d byte)' % lungo_font)
    ok(pg.evaluate(LUNGHEZZA, icona) == os.path.getsize(os.path.join(radice, icona)), 'l’icona cambiata arriva nuova (stesso nome, impronta diversa)')
    chiavi = set(pg.evaluate(CHIAVI, 'imc-statici'))
    ok(icona + '?h=' + vecchia_imp not in chiavi and icona + '?h=' + nuova_imp in chiavi, 'in imc-statici resta solo l’impronta nuova dell’icona')
    ok(len(chiavi) == len(statici), 'imc-statici non cresce a ogni versione (%d voci, attese %d)' % (len(chiavi), len(statici)))
    ok(pg.evaluate("async (u) => !!(await (await caches.open('imc-studio')).match(u, { ignoreSearch: true }))", 'studio/' + studio), 'la banca quiz (imc-studio) resta dopo «Aggiorna»')
    ctx.set_offline(True)
    ok(pg.evaluate(LUNGHEZZA, 'studio/' + studio) > 0, 'offline il file di studio si legge ancora dopo l’aggiornamento')
    ok(pg.evaluate(LUNGHEZZA, 'icone/' + sorted(os.listdir(os.path.join(radice, 'icone')))[0]) > 0, 'offline un\'icona si legge dalla cache')
    ctx.set_offline(False)
    b.close()
srv.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
for e in err:
    if e.startswith('pageerror'): print(' FAIL ' + e[:300])
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
