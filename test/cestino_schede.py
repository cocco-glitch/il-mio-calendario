"""23/12/2026 (due resti trovati da D sul cestino locale):
(a) due schede aperte insieme, 25 scritture a testa: prima 50 «scritto» e 28 voci nel cestino; la fila valeva in una scheda sola;
(b) 60 versioni messe da parte e scadute, 100 kB l'una: prima 39 nel cestino e nessuna più da parte. Chi risponde «scritto» deve ritrovarsi."""
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async

srv, _ = servi(); URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]; err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
DENTRO = "async () => { const c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'); return c ? (await CopieLocali.leggi(c.k)).map(r => r.id) : []; }"
RAFFICA = """n => Promise.all(Array.from({ length: 25 }, (_, i) => CopieLocali.cestino([{ id: n + i, type: 'appunto', updatedAt: Date.now(), titolo: n + i, testo: 'x'.repeat(3000) }], true)))
  .then(l => { window.__fatti = l; })"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for blocchi in (True, False):   # con e senza navigator.locks: la garanzia non deve dipenderne
        ctx = b.new_context(service_workers='block', locale='it-IT'); pe = []
        if not blocchi: ctx.add_init_script("Object.defineProperty(navigator, 'locks', { value: undefined })")
        x, y = ctx.new_page(), ctx.new_page()
        for q in (x, y): q.on('pageerror', lambda e: pe.append(str(e))); q.goto(URL); q.wait_for_selector('.tabbar')
        for q, n in ((x, 'a'), (y, 'b')): q.evaluate("n => { window.__fatti = null; void (%s)(n); }" % RAFFICA, n)   # partono insieme, senza aspettarsi
        for q in (x, y): q.wait_for_function('() => window.__fatti')
        si = sum(sum(q.evaluate('() => __fatti')) for q in (x, y)); trovati = set(x.evaluate(DENTRO))
        ok(si == 50 and len(trovati) == 50, '(a) due schede, 25 scritture a testa%s: %d «scritto», %d voci nel cestino' % ('' if blocchi else ', senza navigator.locks', si, len(trovati)))
        ok(not pe, 'nessun errore di pagina %s' % pe[:2]); ctx.close()
    ctx = b.new_context(service_workers='block', locale='it-IT'); x = ctx.new_page(); x.goto(URL); x.wait_for_selector('.tabbar')
    x.evaluate("""async () => { const T = Date.now(), l = [];
      for (let i = 0; i < 60; i++) { const id = 'p' + i; l.push({ id, type: 'appunto', updatedAt: T, titolo: 'sana ' + i, testo: '' },
        { id: 'parte:' + id, type: 'parte', updatedAt: T, dal: T - 31 * 864e5, da: { id, type: 'appunto', updatedAt: T - 40 * 864e5, titolo: 'vecchia ' + i, testo: 'x'.repeat(1e5) } }); }
      await DB.salva(l); }""")
    x.reload(); x.wait_for_selector('.tabbar'); attendi_async(x, "async () => await (async () => !(await DB.apri()).some(r => r.type === 'parte'))()", timeout=15000)
    dentro = {i for i in x.evaluate(DENTRO) if i.startswith('p')}; ok(len(dentro) == 60, '(b) 60 versioni da parte scadute da 100 kB: tolte da parte solo dopo, e %d su 60 sono nel cestino' % len(dentro))
    # 24/12 (D): spazio finito, 100 eliminati veri e 3.000 versioni di record vivi da 2 kB: escono prima le versioni
    n = x.evaluate("""async () => { const T = Date.now(), l = Array.from({ length: 3000 }, (_, i) => ({ id: 'v' + i, type: 'task', updatedAt: T - 9e8, titolo: 'viva ' + i, note: 'x'.repeat(2000) }));
      const conta = async () => { const c = (await CopieLocali.elenco()).find(c => c.tipo === 'cestino'), r = (await CopieLocali.leggi(c.k)).map(r => r.id); return [r.filter(i => i[0] === 'e').length, r.filter(i => i[0] === 'v').length]; };
      Stato.unisci(l.map(r => ({ ...r, titolo: 'nuova', updatedAt: T })), 'unisci'); await Stato.scritto(); if (!Stato.prendi('v2999')) throw new Error('le versioni devono essere di record vivi');
      await CopieLocali.cestino(Array.from({ length: 100 }, (_, i) => ({ id: 'e' + i, type: 'evento', updatedAt: T - 5e8, deleted: true, titolo: 'eliminato ' + i })));
      const si = await CopieLocali.cestino(l, true), a = await conta(); await CopieLocali.cestino([{ id: 'ultimo', type: 'evento', updatedAt: T, deleted: true, titolo: 'u' }]); return [si, ...a, ...await conta()]; }""")
    ok(n[:4] == [True, 100, 3000, 100] and 500 < n[4] < 3000, 'spazio finito: 100 eliminati su 100 restano, escono le versioni di record vivi %s' % n)
    # una scrittura che non riesce non toglie niente da parte
    x.evaluate("""async () => { const T = Date.now(); await DB.salva([{ id: 'q', type: 'appunto', updatedAt: T, titolo: 'sana', testo: '' },
      { id: 'parte:q', type: 'parte', updatedAt: T, dal: T - 31 * 864e5, da: { id: 'q', type: 'appunto', updatedAt: T - 40 * 864e5, titolo: 'vecchia', testo: 'x' } }]); }""")
    ctx.add_init_script("const put = IDBObjectStore.prototype.put; window.__no = 0; IDBObjectStore.prototype.put = function (v, k) { if (this.name === 'copie') { window.__no++; throw new DOMException('pieno', 'QuotaExceededError'); } return k === undefined ? put.call(this, v) : put.call(this, v, k); };")
    x.reload(); x.wait_for_selector('.tabbar'); x.wait_for_function('() => window.__no > 0'); x.evaluate("() => CopieLocali.cestino([], true)")   # la fila è vuota: il tentativo dell'avvio è finito
    ok(x.evaluate("async () => (await DB.apri()).some(r => r.id === 'parte:q')"), '(b) spazio finito: la versione resta da parte'); b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
