"""uso.py: R9, R10 e R12 di D su due build (PRIMA e IMC_TEST_DIST), da lanciare a macchina libera. 200 modifiche con record uguali; 500 salvataggi; apertura con 5.000 record; un archivio di PRIMA aperto con quella nuova."""
import json, os, statistics as st, sys, tempfile, functools, http.server, threading
from playwright.sync_api import sync_playwright
N, P = os.environ['IMC_TEST_DIST'], os.environ['PRIMA']; dove = {'d': P}
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=dove['d'], **k)
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
FISSA = "(() => { let t = 1766700000000; Date.now = () => ++t; let s = 7; Math.random = () => (s = s * 16807 % 2147483647) / 2147483647; })()"
MOD = """async () => { for (let i = 0; i < 200; i++) { const id = 'm' + i % 60, r = Stato.prendi(id); if (i % 11 === 10 && r) Stato.elimina(id); else await Stato.salva(r ? { ...r, titolo: 'T' + i, testo: 'x'.repeat(i) } : { id, type: ['appunto', 'task'][i % 2], updatedAt: 0, titolo: 'N' + i, testo: '', priorita: 0, fatto: false }); } await Stato.scritto(); }"""
DISCO = """() => new Promise(ok => { const r = indexedDB.open('il-mio-calendario'); r.onsuccess = () => { const g = r.result.transaction('records').objectStore('records').getAll(); g.onsuccess = () => { r.result.close(); ok(g.result.filter(x => /^[mg]\\d/.test(x.id)).map(({ updatedAt, ...x }) => JSON.stringify(x).replace(/dev-[0-9a-f-]{36}/g, 'dev')).sort()); }; }; })"""
SALVA = "async () => { const t = []; for (let i = 0; i < 500; i++) { const a = performance.now(); await Stato.salva({ id: 's' + i % 50, type: 'appunto', updatedAt: 0, titolo: 'S' + i, testo: 'x'.repeat(300) }); t.push(performance.now() - a); } return t; }"
def pronta(g): g.wait_for_selector('.tabbar'); g.wait_for_function("() => typeof Stato !== 'undefined' && Stato.rec.has('impostazioni')")
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(c, d): dove['d'] = d; g = c.new_page(); g.goto(U); pronta(g); return g
    r = {}
    for n, d in (('prima', P), ('nuova', N)):
        c = b.new_context(service_workers='block'); g = apri(c, d); g.evaluate(MOD); r[n] = g.evaluate(DISCO); c.close()
    print('R9 200 modifiche, record sul disco uguali:', r['prima'] == r['nuova'], len(r['nuova']))
    t = {'prima': [], 'nuova': []}; a = {'prima': [], 'nuova': []}
    for giro in range(8):
        for n, d in (('prima', P), ('nuova', N))[::1 if giro % 2 else -1]:
            c = b.new_context(service_workers='block'); g = apri(c, d); t[n] += g.evaluate(SALVA)
            g.evaluate("async () => { await DB.salva(Array.from({ length: 5000 }, (_, i) => ({ id: 'g' + i, type: 'appunto', updatedAt: 5 + i, titolo: 'G' + i, testo: 'y'.repeat(400) }))); }"); g.close()
            for _ in range(4):
                dove['d'] = d; g = c.new_page(); g.add_init_script("(() => { const i = setInterval(() => { if (typeof Stato !== 'undefined' && Stato.rec?.has('g4999')) { window.__pronta = performance.now(); clearInterval(i); } }, 1); })()"); g.goto(U); a[n].append(g.wait_for_function('() => window.__pronta').json_value()); g.close()
            c.close()
    for q, x in (('salvataggio ms', t), ('apertura con 5.000 record ms', a)): print('R10', q, {n: 'mediana %.2f, p95 %.2f (%d)' % (st.median(v), sorted(v)[int(len(v) * .95)], len(v)) for n, v in x.items()}, 'differenza %+.2f' % (st.median(x['nuova']) - st.median(x['prima'])))
    c = b.new_context(service_workers='block'); g = apri(c, P); g.evaluate(MOD); x = g.evaluate(DISCO); g.close(); g = apri(c, N); g.evaluate("() => Stato.salva({ id: 'dopo', type: 'appunto', updatedAt: 0, titolo: 'D', testo: '' })"); y = g.evaluate(DISCO); print('R12 archivio di prima aperto con la nuova, record uguali:', x == y, len(y)); b.close()
os._exit(0)
