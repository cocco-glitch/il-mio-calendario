"""27/12 (R55): l'app tiene al massimo 10 PDF presi da Drive e toglieva il meno usato senza guardare se l'originale c'è ancora: eliminato su Drive, spariva l'ultima copia, senza dirlo (3 su 3).
Ora esce solo se Drive risponde che c'è e non è nel cestino. Cestino, 404, 403, errore, Drive muto = non lo so, resta; si riguarda al prossimo PDF scaricato. Il controllo parte dopo: aprire il PDF nuovo non lo aspetta.
Dentro Claude lo stesso, col connettore.
Il file cambiato su Drive: resta la versione nuova, la vecchia esce (com'era). Drive finto, dati inventati. Uso: python3 test/pdf_originale.py"""
import json, os, sys, threading
from playwright.sync_api import sync_playwright
from comune import servi, attesa, artefatto, Vero
from drive_finto import Drive, dispositivo, sync
srv, BASE = servi(os.path.abspath('dist')); err = []
def ok(c, m, x=''):
    print('  ok  ' + m if c else ' FAIL %s %s' % (m, x), flush=True)
    if not c: err.append(m)
def mette(d, i): d.f['drv-%d' % i] = d._tocca({'id': 'drv-%d' % i, 'name': 'Dispensa %d.pdf' % i, 'parents': ['root'], 'mimeType': 'application/pdf', 'trashed': False, 'body': '%PDF finto ' + str(i)})
QUI = "async () => { const c = await caches.open('imc-pdf'); return (await c.keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1]).split('@')[0]); }"
CE = "async id => { const c = await caches.open('imc-pdf'); return (await c.keys()).some(r => decodeURIComponent(r.url.split('/__pdf/')[1]).split('@')[0] === id); }"
AVV = "() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join(' ')"
PRENDI = "async i => { try { return new TextDecoder().decode(await PdfCache.prendi('drv-' + i)); } catch (e) { return 'ERRORE: ' + e.message; } }"
NEGA = {'403': [403, '{"error":{"code":403,"message":"The user does not have sufficient permissions for this file."}}'], 'guasto': [503, 'x'], 'troppe': [429, 'x']}
def chieste(d, n, i=1): return sum(x.endswith('/files/drv-%d' % i) for x in d.log[n:])
def guasto(d, caso):
    if caso == 'cestino': d.f['drv-1']['trashed'] = True
    elif caso == 'non scaricabile': d.f['drv-1']['capabilities'] = {'canDownload': False}   # condiviso, e il proprietario ha tolto lo scaricamento (A)
    elif caso == 'eliminato': d.f.pop('drv-1')
    elif caso in NEGA: d.prima = lambda m, p, c: NEGA[caso] if p.endswith('/files/drv-1') else None
with sync_playwright() as p:
    b = Vero(p.chromium)   # 28/12: cartella vera, le copie devono reggere la ricarica
    def pieno():
        d = Drive(); [mette(d, i) for i in range(1, 15)]; pg = dispositivo(b, BASE, d); sync(pg)
        for i in range(1, 11): pg.evaluate(PRENDI, i)
        return d, pg
    for caso in ('sano', 'cestino', 'eliminato', '403', 'guasto', 'troppe', 'non scaricabile'):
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
    pg.evaluate(PRENDI, 12); pg.evaluate(PRENDI, 1); pg.evaluate('() => __lascia()'); pg.wait_for_function("() => !PdfCache.opz.guarda"); ok(pg.evaluate(CE, 'drv-1'), 'riaperto mentre si chiedeva: resta'); q = pg.evaluate(QUI); ok(len(q) == 10, 'e chi è entrato durante il controllo non lascia un PDF di troppo (%d)' % len(q), q); pg.context.close()
    # memoria piena mentre entra il PDF nuovo, e l'originale del meno usato non c'è più: il nuovo si legge lo stesso e lo si dice, il vecchio resta, gli appunti anche
    d, pg = pieno(); guasto(d, 'eliminato'); pg.evaluate("async () => { await Stato.salva({ id: 'nota', type: 'appunto', updatedAt: 0, titolo: 'Nota', testo: 'scritta prima' }); const v = Cache.prototype.put; Cache.prototype.put = function (u, r) { return /__pdf/.test(u) ? Promise.reject(new DOMException('x', 'QuotaExceededError')) : v.call(this, u, r); }; }")
    x = pg.evaluate(PRENDI, 11); pg.wait_for_function("() => !PdfCache.opz.guarda"); q = pg.evaluate(QUI); a = pg.evaluate(AVV)
    ok(x == '%PDF finto 11' and sorted(q) == sorted('drv-%d' % i for i in range(1, 11)) and pg.evaluate(PRENDI, 1) == '%PDF finto 1', 'memoria piena: il nuovo si legge, i dieci di prima restano tutti', [x, q]); ok('spazio' in a or 'piena' in a, 'memoria piena: lo dice', a)
    pg.evaluate("async () => { await Stato.salva({ ...Stato.prendi('nota'), testo: 'scritta dopo' }); await Stato.scritto(); }"); pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate("() => Stato.prendi('nota').testo") == 'scritta dopo', 'memoria piena: l’appunto c’è, con l’ultima modifica'); pg.context.close()
    # il file cambia su Drive: la versione nuova prende il posto della vecchia
    d, pg = pieno(); d.f['drv-3']['body'] = '%PDF finto 3 nuovo'; d._tocca(d.f['drv-3']); pg.reload(); pg.wait_for_selector('.tabbar'); sync(pg); x = pg.evaluate(PRENDI, 3); q = pg.evaluate(QUI); ok(x == '%PDF finto 3 nuovo' and q.count('drv-3') == 1, 'cambiato su Drive: una versione sola, la nuova', [x, q]); pg.context.close()
    # 27/12 (criteri di A): l'originale c'è ma non è più quello. Svuotato o sovrascritto, la copia di qui è l'ultima buona: non esce né quando è di troppo né riaprendolo
    for caso, corpo in (('svuotato', ''), ('sovrascritto', '<html>non è un pdf</html>')):
        d, pg = pieno(); d.f['drv-1']['body'] = corpo; d._tocca(d.f['drv-1']); pg.evaluate(PRENDI, 11); pg.wait_for_function("() => !PdfCache.opz.guarda"); ok(pg.evaluate(CE, 'drv-1'), caso + ': la copia di troppo resta', pg.evaluate(QUI))
        pg.reload(); pg.wait_for_selector('.tabbar'); sync(pg); x = pg.evaluate(PRENDI, 1); a = pg.evaluate(AVV); ok(x == '%PDF finto 1' and 'vuoto o rovinato: apro la copia salvata qui' in a, caso + ': con la rete si apre la copia buona, e lo si dice', [x, a]); pg.wait_for_function("() => !PdfCache.opz.guarda"); v = pg.evaluate("async () => { const c = await caches.open('imc-pdf'), l = []; for (const r of await c.keys()) if (decodeURIComponent(r.url.split('/__pdf/')[1]).startsWith('drv-1@')) l.push(await (await c.match(r)).text()); return l; }"); ok('%PDF finto 1' in v, caso + ': riaperto, la copia buona resta', v)
        d.f['drv-13']['body'] = corpo; x = pg.evaluate(PRENDI, 13); ok(x == 'ERRORE: Il file su Drive non è un PDF leggibile.' and not pg.evaluate(CE, 'drv-13'), caso + ' e mai salvato qui: si dice, e non si salva', x); ok(not pg.errori, caso + ': nessun errore di pagina', pg.errori); pg.context.close()
    # PDF buoni un po' strani: qualche byte prima di %PDF (la norma lo ammette nei primi 1.024), e protetto da password
    d, pg = pieno(); [d.f[i].update(body=c) for i, c in (('drv-13', '\n' * 1000 + '%PDF-1.4 dopo mille byte'), ('drv-14', '%PDF-1.6 1 0 obj /Encrypt 5 0 R'))]; x = [pg.evaluate(PRENDI, i) for i in (13, 14)]; ok('dopo mille' in x[0] and 'Encrypt' in x[1] and pg.evaluate(CE, 'drv-13') and pg.evaluate(CE, 'drv-14'), 'byte prima di %PDF e PDF protetto: si aprono e si salvano', x); pg.context.close()
    # sopra i 20 MB la versione vecchia usciva all'inizio dello scarico: con la rete caduta a metà non restava né l'una né l'altra
    d, pg = pieno(); d.f['drv-1']['body'] = '%PDF nuovo'; d._tocca(d.f['drv-1']); pg.reload(); pg.wait_for_selector('.tabbar'); sync(pg)
    x = pg.evaluate("""async () => { PdfCache.opz.soglia = 1000; const v = Drive.firma; Drive.firma = (u, o) => /drv-1.*alt=media/.test(String(u)) ? Promise.resolve(new Response(new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode('%PDF' + 'x'.repeat(5000))); setTimeout(() => c.error(new TypeError('network error')), 50); } }), { headers: { 'content-length': '900000' } })) : v(u, o);
      return PdfCache.prendi('drv-1').then(() => 'aperto', e => 'ERRORE: ' + e.message); }"""); v = pg.evaluate("async () => { const c = await caches.open('imc-pdf'), l = []; for (const r of await c.keys()) if (decodeURIComponent(r.url.split('/__pdf/')[1]).startsWith('drv-1@')) l.push((await (await c.match(r)).text()).slice(0, 14)); return l; }")
    ok(x.startswith('ERRORE') and '%PDF finto 1' in v, 'grande e cambiato, rete caduta a metà: la versione di prima resta', [x, v])
    x = pg.evaluate("async () => { const v = Drive.firma; Drive.firma = async () => { throw new TypeError('Failed to fetch'); }; const x = await PdfCache.prendi('drv-1').then(x => new TextDecoder().decode(x), e => 'ERRORE: ' + e.message); Drive.firma = v; return x; }"); ok(x == '%PDF finto 1', 'e senza rete, anche senza riavviare, si apre quella (A)', x)
    pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { Drive.firma = async () => { throw new TypeError('Failed to fetch'); }; }"); x = pg.evaluate(PRENDI, 1); ok(x == '%PDF finto 1', 'e senza rete si apre la versione di prima, non quella a metà', x); pg.context.close()
    # dentro Claude: Drive dal connettore, 6 PDF. Il cestino si cerca per titolo; eliminato o muto = resta
    s2, B2 = servi(artefatto())
    VISORE = """() => { const S = window.__S = { via: '', cestino: [] }, F = id => ({ id, title: id + '.pdf', mimeType: 'application/pdf', modifiedTime: 'm1' });
      const callTool = async (s, t, i) => { if (t === 'search_files') return { payload: { files: /trashed = true/.test(i.query) ? S.cestino.map(F) : [] } }; if (i.fileId === S.via) throw Object.assign(new Error('non trovato'), { code: 'not_found' }); return { payload: t === 'download_file_content' ? { content: btoa('%PDF ' + i.fileId), mimeType: 'application/pdf' } : F(i.fileId) }; };
      window.claude = { use: async x => x === 'mcp' ? { callTool } : null }; }"""
    for caso, cosa in (('sano', ''), ('cestino', "__S.cestino = ['drv-9', 'drv-1']"), ('eliminato', "__S.via = 'drv-1'")):
        c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', service_workers='block'); c.add_init_script('(%s)()' % VISORE); pg = c.new_page(); pg.goto(B2 + 'index.html'); pg.wait_for_selector('.tabbar')
        l = [pg.evaluate(PRENDI, i) for i in range(1, 7)]; pg.evaluate('() => { %s; }' % cosa); l.append(pg.evaluate(PRENDI, 7)); pg.wait_for_function("() => !PdfCache.opz.guarda"); q = pg.evaluate(QUI)
        ok(l == ['%%PDF drv-%d' % i for i in range(1, 8)] and len(q) == (6 if caso == 'sano' else 7) and ('drv-1' in q) == (caso != 'sano'), 'dentro Claude, %s: %s (%d PDF)' % (caso, 'esce il meno usato' if caso == 'sano' else 'resta', len(q)), [l, q]); c.close()
    # i libri grandi dentro Claude si leggono a blocchi di byte grezzi, chiesti con la data del libro: non cominciano con %PDF e si devono aprire, restare, e poi uscire dal limite di 6
    c = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 740}, locale='it-IT', service_workers='block'); c.add_init_script('(%s)()' % VISORE.replace("btoa('%PDF ' + i.fileId)", "btoa('byte grezzi ' + i.fileId)")); pg = c.new_page(); pg.goto(B2 + 'index.html'); pg.wait_for_selector('.tabbar')
    l = [pg.evaluate("i => PdfCache.intero('drv-' + i, undefined, 'data-del-libro').then(x => new TextDecoder().decode(x), e => 'ERRORE: ' + e.message)", i) for i in range(1, 8)]; pg.wait_for_function("() => !PdfCache.opz.guarda"); q = pg.evaluate(QUI)
    ok(l == ['byte grezzi drv-%d' % i for i in range(1, 8)] and len(q) == 6 and 'drv-1' not in q, 'dentro Claude, blocchi di un libro grande: si leggono, e il limite di 6 vale (%d)' % len(q), [l, q]); c.close()
    s2.shutdown()
    b.close()
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); sys.exit(1 if err else 0)
