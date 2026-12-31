"""28/12/2026 (voce 6): il registro dei PDF sul dispositivo (imc-pdf-uso) con due salvataggi insieme.
Aggiungere o eliminare un PDF teneva in mano il registro durante la scrittura su disco: un libro di Drive scaricato in quel momento perdeva la sua riga,
senza rete non si apriva più, e sopra i 20 MB i suoi pezzi venivano tolti. Rete finta, byte inventati."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST', os.path.abspath('dist')))
err = []
def ok(c, m, x=''):
    print('  ok  ' + m if c else '  FAIL %s %s' % (m, x), flush=True)
    if not c: err.append(m)
REG = "() => Object.keys(JSON.parse(localStorage['imc-pdf-uso'] || '{}')).map(k => k.split('@')[0]).sort()"
CH = "async () => [...new Set((await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1]).split('@')[0]))].sort()"
# Drive risponde per ogni id; `__fermo` = (metodo della cache, id) che aspetta il via del test
FINTA = """() => { window.__data = '2026-12-20T10:00:00Z'; Drive.firma = async (u, o) => { if (/fields=trashed/.test(u)) return new Response(JSON.stringify({ trashed: false, modifiedTime: window.__data })); if (/fields=modifiedTime/.test(u)) return new Response(JSON.stringify({ modifiedTime: window.__data }));
    const n = window.__grande || 2000; const pdf = new Uint8Array(n).fill(65); pdf.set(new TextEncoder().encode('%PDF-1.4')); return new Response(pdf, { headers: { 'content-length': String(n) } }); };
  for (const m of ['put', 'delete']) { const v = Cache.prototype[m]; Cache.prototype[m] = async function (k, ...r) { const f = window.__fermo; if (f && f[0] === m && String(k.url || k).includes(f[1])) { window.__qui = 1; while (window.__fermo) await new Promise(x => setTimeout(x, 10)); } return v.call(this, k, ...r); }; } }"""
SENZA = "() => { Drive.firma = async () => { throw new TypeError('Failed to fetch'); }; }"
APRI = "id => PdfCache.prendi(id).then(x => x.length || x.size, e => 'NO: ' + e.message)"

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    def insieme(gesto, ferma, due=False, grande=0, prima=''):
        """`gesto` si ferma a metà su disco; intanto si scarica «drvX»; poi il gesto finisce. Dopo un ricarico, senza rete, «drvX» si apre?"""
        A = dispositivo(b, BASE, Drive()); B = dispositivo(b, BASE, Drive(), ctx=A.context) if due else A
        for q in {A, B}: q.evaluate(FINTA)
        if prima: A.evaluate(prima)
        A.evaluate("([g, f]) => { window.__fermo = f; (0, eval)('(' + g + ')')().finally(() => { window.__f = 1; }); }", [gesto, ferma]); A.wait_for_function('() => window.__qui')
        B.evaluate("async n => { window.__grande = n; await PdfCache.prendi('drvX'); }", grande); A.evaluate('() => { window.__fermo = null; }'); A.wait_for_function('() => window.__f')
        r = [A.evaluate(REG), A.evaluate(CH)]; A.reload(); A.wait_for_selector('.tabbar'); A.evaluate(SENZA); return r + [A.evaluate(APRI, 'drvX')]
    AGG = "async () => { await PdfCache.conserva('locale-aa', new Uint8Array(5000), 'h'); }"
    for nome, due, g in (('stessa finestra', False, 0), ('due finestre', True, 0), ('libro da 25 MB a pezzi', False, 25000000)):
        r = insieme(AGG, ['put', 'locale-aa'], due, g); ok(r == [['drvX', 'locale-aa']] * 2 + [g or 2000], 'aggiungo un PDF mentre se ne scarica un altro, %s: tutti e due nel registro, e si apre senza rete' % nome, r)
    r = insieme("async () => { await PdfCache.libera('locale-bb'); }", ['delete', 'locale-bb'], prima="async () => { await PdfCache.conserva('locale-bb', new Uint8Array(5000), 'h'); }")
    ok(r == [['drvX']] * 2 + [2000], 'elimino un PDF mentre se ne scarica un altro: resta solo il secondo, e si apre senza rete', r)

    # senza intoppi: le regole di prima
    A = dispositivo(b, BASE, Drive()); A.evaluate(FINTA)
    A.evaluate("async () => { for (let i = 0; i < 12; i++) await PdfCache.prendi('drv' + String(i).padStart(2, '0')); for (const i of ['aa', 'bb']) await PdfCache.conserva('locale-' + i, new Uint8Array(5000), 'h'); }")
    A.wait_for_function('() => !PdfCache.opz.guarda')   # R55: il meno usato esce dopo aver chiesto a Drive se l'originale c'è
    att = ['drv%02d' % i for i in range(2, 12)] + ['locale-aa', 'locale-bb']; r = [A.evaluate(REG), A.evaluate(CH)]; ok(r == [att] * 2, 'dodici libri di Drive: restano gli ultimi dieci, i PDF del dispositivo non escono mai', r)
    A.reload(); A.wait_for_selector('.tabbar'); A.evaluate(FINTA); A.evaluate("async () => { window.__data = '2026-12-24T10:00:00Z'; await PdfCache.prendi('drv05'); }")
    r = A.evaluate("async () => (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1])).filter(k => k.startsWith('drv05'))"); ok(r == ['drv05@2026-12-24T10:00:00Z'], 'versione nuova di un libro: la vecchia esce', r)
    A.evaluate("async () => { await PdfCache.conserva('locale-aa', new Uint8Array(6000), 'h2'); }"); r = A.evaluate("() => Object.keys(JSON.parse(localStorage['imc-pdf-uso'])).filter(k => k.startsWith('locale-aa'))"); ok(r == ['locale-aa@h2'], 'versione nuova di un PDF del dispositivo: la vecchia esce', r)
    b.close()
print('\nTUTTO OK' if not err else '\n%d FALLITI' % len(err)); sys.exit(1 if err else 0)
