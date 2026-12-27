"""27/12 (R55): l'app tiene al massimo 10 PDF presi da Drive e toglieva il meno usato senza guardare se l'originale c'è ancora: eliminato su Drive, spariva l'ultima copia, senza dirlo (3 su 3).
Ora esce solo se Drive risponde che c'è e non è nel cestino. Cestino, 404, 403, errore, Drive muto = non lo so, resta; si riguarda al prossimo PDF scaricato. Il controllo parte dopo: aprire il PDF nuovo non lo aspetta.
Dentro Claude lo stesso, col connettore.
Il file cambiato su Drive: resta la versione nuova, la vecchia esce (com'era). Drive finto, dati inventati. Uso: python3 test/pdf_originale.py"""
import json, os, sys, threading
from playwright.sync_api import sync_playwright
from comune import servi, attesa, artefatto
from drive_finto import Drive, dispositivo, sync
srv, BASE = servi(os.path.abspath('dist')); err = []
def ok(c, m, x=''):
    print('  ok  ' + m if c else ' FAIL %s %s' % (m, x), flush=True)
    if not c: err.append(m)
def mette(d, i): d.f['drv-%d' % i] = d._tocca({'id': 'drv-%d' % i, 'name': 'Dispensa %d.pdf' % i, 'parents': ['root'], 'mimeType': 'application/pdf', 'trashed': False, 'body': '%PDF finto ' + str(i)})
QUI = "async () => { const c = await caches.open('imc-pdf'); return (await c.keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1]).split('@')[0]); }"
CE = "async id => { const c = await caches.open('imc-pdf'); return (await c.keys()).some(r => decodeURIComponent(r.url.split('/__pdf/')[1]).split('@')[0] === id); }"
PRENDI = "async i => { try { return new TextDecoder().decode(await PdfCache.prendi('drv-' + i)); } catch (e) { return 'ERRORE: ' + e.message; } }"
NEGA = {'403': [403, '{"error":{"code":403,"message":"The user does not have sufficient permissions for this file."}}'], 'guasto': [503, 'x'], 'troppe': [429, 'x']}
def chieste(d, n, i=1): return sum(x.endswith('/files/drv-%d' % i) for x in d.log[n:])
def guasto(d, caso):
    if caso == 'cestino': d.f['drv-1']['trashed'] = True
    elif caso == 'eliminato': d.f.pop('drv-1')
    elif caso in NEGA: d.prima = lambda m, p, c: NEGA[caso] if p.endswith('/files/drv-1') else None
with sync_playwright() as p:
    b = p.chromium.launch()
    def pieno():
        d = Drive(); [mette(d, i) for i in range(1, 15)]; pg = dispositivo(b, BASE, d); sync(pg)
        for i in range(1, 11): pg.evaluate(PRENDI, i)
        return d, pg
    for caso in ('sano', 'cestino', 'eliminato', '403', 'guasto', 'troppe'):
        d, pg = pieno(); n = len(d.log); guasto(d, caso); x = pg.evaluate(PRENDI, 11); ok(x == '%PDF finto 11', caso + ': il PDF nuovo si apre', x)
        visto = attesa(lambda: pg.wait_for_function("() => !PdfCache.opz.guarda") ); q = pg.evaluate(QUI); k = chieste(d, n)
        if caso == 'sano': ok(visto and 'drv-1' not in q and len(q) == 10 and k == 1, 'sano: esce il meno usato, dopo una richiesta sola (%d PDF, %d richieste)' % (len(q), k), q)
        else:
            ok(visto and 'drv-1' in q and len(q) == 11, caso + ': resta (%d PDF)' % len(q), q); d.prima = d.prima if caso == '403' else None; x = pg.evaluate(PRENDI, 1); ok(x == '%PDF finto 1', caso + ': e si riapre', x)
        if caso == 'guasto':   # Drive torna: al PDF dopo si riguarda, e la cache rientra nel limite. drv-1 è appena stato aperto: ora escono drv-2 e drv-3
            pg.evaluate(PRENDI, 12); pg.wait_for_function("() => !PdfCache.opz.guarda"); q = pg.evaluate(QUI); ok(len(q) == 10 and 'drv-1' in q and not {'drv-2', 'drv-3'} & set(q), 'guasto passato: si riguarda al PDF dopo, si torna a 10', q)
        ok(not pg.errori, caso + ': nessun errore di pagina', pg.errori); pg.context.close()
    # Drive non risponde al controllo: il PDF nuovo si apre lo stesso, e chi torna in uso mentre si chiede non esce
    d, pg = pieno(); n = len(d.log); pg.evaluate("() => { const v = Drive.firma; Drive.firma = (u, o) => /drv-1\\?fields=trashed/.test(String(u)) ? new Promise(k => { window.__lascia = () => k(v(u, o)); }) : v(u, o); }")
    x = pg.evaluate(PRENDI, 11); ok(x == '%PDF finto 11' and pg.evaluate('() => !!window.__lascia && PdfCache.opz.guarda'), 'muto: il PDF nuovo si apre mentre il controllo aspetta', x)
    pg.evaluate(PRENDI, 12); pg.evaluate(PRENDI, 1); pg.evaluate('() => __lascia()'); pg.wait_for_function("() => !PdfCache.opz.guarda"); ok(pg.evaluate(CE, 'drv-1'), 'riaperto mentre si chiedeva: resta'); pg.context.close()
    # memoria piena mentre entra il PDF nuovo, e l'originale del meno usato non c'è più: il nuovo si legge lo stesso e lo si dice, il vecchio resta, gli appunti anche
    d, pg = pieno(); guasto(d, 'eliminato'); pg.evaluate("async () => { await Stato.salva({ id: 'nota', type: 'appunto', updatedAt: 0, titolo: 'Nota', testo: 'scritta prima' }); const v = Cache.prototype.put; Cache.prototype.put = function (u, r) { return /__pdf/.test(u) ? Promise.reject(new DOMException('x', 'QuotaExceededError')) : v.call(this, u, r); }; }")
    x = pg.evaluate(PRENDI, 11); pg.wait_for_function("() => !PdfCache.opz.guarda"); q = pg.evaluate(QUI); a = pg.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join(' ')")
    ok(x == '%PDF finto 11' and sorted(q) == sorted('drv-%d' % i for i in range(1, 11)) and pg.evaluate(PRENDI, 1) == '%PDF finto 1', 'memoria piena: il nuovo si legge, i dieci di prima restano tutti', [x, q]); ok('spazio' in a or 'piena' in a, 'memoria piena: lo dice', a)
    pg.evaluate("async () => { await Stato.salva({ ...Stato.prendi('nota'), testo: 'scritta dopo' }); await Stato.scritto(); }"); pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate("() => Stato.prendi('nota').testo") == 'scritta dopo', 'memoria piena: l’appunto c’è, con l’ultima modifica'); pg.context.close()
    # il file cambia su Drive: la versione nuova prende il posto della vecchia
    d, pg = pieno(); d.f['drv-3']['body'] = '%PDF finto 3 nuovo'; d._tocca(d.f['drv-3']); pg.reload(); pg.wait_for_selector('.tabbar'); sync(pg); x = pg.evaluate(PRENDI, 3); q = pg.evaluate(QUI); ok(x == '%PDF finto 3 nuovo' and q.count('drv-3') == 1, 'cambiato su Drive: una versione sola, la nuova', [x, q]); pg.context.close()
    # dentro Claude: Drive dal connettore, 6 PDF. Il cestino si cerca per titolo; eliminato o muto = resta
    s2, B2 = servi(artefatto())
    VISORE = """() => { const S = window.__S = { via: '', cestino: [] }, F = id => ({ id, title: id + '.pdf', mimeType: 'application/pdf', modifiedTime: 'm1' });
      const callTool = async (s, t, i) => { if (t === 'search_files') return { payload: { files: /trashed = true/.test(i.query) ? S.cestino.map(F) : [] } }; if (i.fileId === S.via) throw Object.assign(new Error('non trovato'), { code: 'not_found' }); return { payload: t === 'download_file_content' ? { content: btoa('%PDF ' + i.fileId), mimeType: 'application/pdf' } : F(i.fileId) }; };
      window.claude = { use: async x => x === 'mcp' ? { callTool } : null }; }"""
    for caso, cosa in (('sano', ''), ('cestino', "__S.cestino = ['drv-9', 'drv-1']"), ('eliminato', "__S.via = 'drv-1'")):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', service_workers='block'); c.add_init_script('(%s)()' % VISORE); pg = c.new_page(); pg.goto(B2 + 'index.html'); pg.wait_for_selector('.tabbar')
        l = [pg.evaluate(PRENDI, i) for i in range(1, 7)]; pg.evaluate('() => { %s; }' % cosa); l.append(pg.evaluate(PRENDI, 7)); pg.wait_for_function("() => !PdfCache.opz.guarda"); q = pg.evaluate(QUI)
        ok(l == ['%%PDF drv-%d' % i for i in range(1, 8)] and len(q) == (6 if caso == 'sano' else 7) and ('drv-1' in q) == (caso != 'sano'), 'dentro Claude, %s: %s (%d PDF)' % (caso, 'esce il meno usato' if caso == 'sano' else 'resta', len(q)), [l, q]); c.close()
    s2.shutdown()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); sys.exit(1 if err else 0)
