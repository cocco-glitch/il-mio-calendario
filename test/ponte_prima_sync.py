"""20/12 (voce di B, punti iv e v-b del ponte artefatto → PWA). L'utente elimina i piani vecchi nell'artefatto; la serie claude.*.json con le
lapidi arriva su Drive. La PWA, riaperta con i piani vecchi in memoria, alla prima sync fa una scrittura automatica sul piano (qui la
migrazione del titolo, come fatica e de-load) PRIMA di aver unito le serie di Claude: updatedAt = adesso batte la lapide fatta prima in
Claude e il piano eliminato rinasce. Ora la prima sync dell'avvio, nella PWA, finisce dopo l'unione delle serie di Claude (C2 esteso).
Drive finto di test/sync.py (fetch e GIS simulati), 0 token."""
import os, re, sys, json
from playwright.sync_api import sync_playwright
from comune import servi, accedi

QUI = os.path.dirname(os.path.abspath(__file__))
FINTO = re.search(r'FINTO = r"""(.*?)"""', open(os.path.join(QUI, 'sync.py'), encoding='utf-8').read(), re.S).group(1)
srv, _ = servi(os.path.join(QUI, '..', 'dist'))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    drive = {'files': {}, 'next': 1, 'log': []}
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    ctx.route('**/apis.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    ctx.add_init_script('window.__drive = JSON.parse(sessionStorage.getItem("__drive") || "null") || ' + json.dumps(drive) + ';' + FINTO
                        + ';addEventListener("pagehide", () => sessionStorage.setItem("__drive", JSON.stringify(window.__drive)));')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    # 1. PWA collegata; su Drive (dati.json) c'è un piano AI vecchio, col titolo ISO che la migrazione automatica riscrive all'avvio
    accedi(pg)
    pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    pg.wait_for_function("() => Object.values(window.__drive.files).some(f => f.name === 'dati.p1.json')", timeout=20000)
    # 2. su Drive: il piano nei dati della PWA (un'ora fa) e, nella cartella del ponte, la serie di Claude con la lapide (5 minuti fa)
    pg.evaluate("""() => { const S = window.__drive, F = Object.values(S.files), cart = F.find(f => f.name === 'dati.p1.json').parents[0], k = 'mxprova-ab12';
        const c = { formato: 'pacchetto-studio', id: 'ai-t', tipo: 'piano', origine: 'ai_neuro', titolo: '🧠 Chimica entro 2027-01-11', aggiornato: '2026-12-01', giorni: [], unita: [], vincoliAI: { dataTarget: '2027-01-11', materiaCodice: 'C' } };
        const d = F.find(f => f.name === 'dati.json'), j = JSON.parse(d.body); j.records.push({ id: 'pk-ai-t', type: 'pacchetto', updatedAt: Date.now() - 3600e3, acc: 'proprietario@example.com', contenuto: c });
        d.body = JSON.stringify(j); d.modifiedTime = new Date().toISOString(); d.version = String(Date.now());
        const lapide = { id: 'pk-ai-t', type: 'pacchetto', updatedAt: Date.now() - 300000, deleted: true, acc: 'proprietario@example.com', contenuto: { ...c, titolo: 'eliminato' } };
        const id = 'c' + S.next++; S.files[id] = { id, name: 'claude.' + k + '.p1.json', parents: [cart], mimeType: 'application/json', modifiedTime: new Date().toISOString(),
          body: JSON.stringify({ formato: 'imc-ponte-claude-1', schemaVersion: 2, serie: k, salvatoIl: new Date().toISOString(), parte: 0, parti: 1, da: 0, records: [lapide] }) };
        // 02/01: due invii di Claude con la stessa statistica, e nel primo un conto nullo: unirli così come sono cade. Prima restava il secondo e le risposte del primo sparivano in silenzio
        [['inv1', 2, { legacy: null, A: { n: 2, ok: 1, xn: 0, xok: 0 } }, 120000], ['inv2', 1, { B: { n: 1, ok: 1, xn: 0, xok: 0 } }, 60000]].forEach(([k, n, c, fa]) => { const id = 'c' + S.next++; S.files[id] = { id, name: 'claude.' + k + '.p1.json', parents: [cart], mimeType: 'application/json', modifiedTime: new Date().toISOString(),
          body: JSON.stringify({ formato: 'imc-ponte-claude-1', schemaVersion: 2, serie: k, salvatoIl: new Date().toISOString(), parte: 0, parti: 1, da: 0, records: [{ id: 'sq-due', type: 'statq', sk: 'S-1', ultima: '', esito: true, n, ok: 1, c, updatedAt: Date.now() - fa, acc: 'proprietario@example.com' }] }) }; }); }""")
    # 3. la PWA si riapre (stesso dispositivo, stessa memoria): migrazioni all'avvio, prima sync, unione delle serie di Claude
    pg.reload(); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    # stato finale: o la lapide è arrivata, o la migrazione ha già riscritto il titolo (il guasto)
    pg.wait_for_function("() => { const r = Stato.rec.get('pk-ai-t'); return Drive.primaFatta && !!r && (!!r.deleted || !/2027-01-11/.test(r.contenuto.titolo)); }", timeout=15000)
    r = pg.evaluate("() => { const r = Stato.rec.get('pk-ai-t'); return { del: !!r.deleted, titolo: r.contenuto && r.contenuto.titolo, quando: Date.now() - r.updatedAt }; }")
    ok(r['del'], 'piano eliminato nell\'artefatto: la PWA non lo fa rinascere con una scrittura automatica (%s)' % r)
    r = pg.evaluate("() => { const q = Stato.rec.get('sq-due'); return q && [q.n, q.ok]; }")
    ok(r == [3, 2], 'due invii con la stessa statistica, uno rovinato: restano le risposte di tutti e due (%s)' % r)
    ctx.close()
    # 2. v-b: Google concede solo drive.file (consenso granulare su iPad): la PWA lo sa dal token e in Altro › Dati e backup chiede la lettura
    ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block')
    ctx.route('**/accounts.google.com/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body='// finto'))
    ctx.add_init_script('window.__drive = ' + json.dumps({'files': {}, 'next': 1, 'log': []}) + ';' + FINTO + """;(() => { const i = google.accounts.oauth2.initTokenClient;
      google.accounts.oauth2.initTokenClient = o => { const c = i(o); c.requestAccessToken = function () { setTimeout(() => this.callback({ access_token: 'tok', expires_in: 3600,
        scope: 'https://www.googleapis.com/auth/drive.file openid email' }), 0); }; return c; }; })();""")
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    accedi(pg)
    pg.wait_for_function("() => Drive.stato.sync === 'ok'", timeout=15000)
    ok(pg.evaluate("() => Drive.lettura") is False, 'token senza drive.readonly: Drive.lettura = false')
    pg.wait_for_function("() => /concedi la lettura/.test(localStorage.getItem('imc-ponte-cq') || '')", timeout=15000)
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }"); pg.wait_for_selector('[data-ponte]')
    ok(pg.get_by_role('button', name='Concedi lettura di Drive').count() == 1 and 'concedi la lettura' in pg.locator('[data-ponte]').inner_text(),
       'Altro › Dati e backup: la riga lo dice e c\'è «Concedi lettura di Drive»')
    ok(pg.evaluate("() => document.documentElement.scrollWidth") <= 360, '360 px: niente scorrimento orizzontale')
    ctx.close(); b.close()
srv.shutdown()
if err: print('\n'.join('FAIL ' + e for e in err)); sys.exit(1)
print('TUTTO OK')
