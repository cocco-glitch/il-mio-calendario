#!/usr/bin/env python3
"""23/12: il disegno della scrittura a mano sta in mano-disegno.js (fuori da app.js) e arriva con la prima pagina a mano da mostrare.
A avvio, Oggi e Appunti senza pagine a mano: il file non si chiede; B griglia degli Appunti: la miniatura arriva da sola, la tessera non cambia misura,
il file si chiede una volta sola; C vista Cornell; D editor aperto a freddo con due tocchi: uno solo, e scrive; E file che non arriva: l'app resta viva e
alla riapertura la miniatura c'è; F un allegato già caricato entra nella miniatura; G app installata e senza rete: miniatura, editor, e il primo tratto
dato appena compare il foglio resta; H copia su Drive a freddo: il PNG della pagina parte. Uso: python3 test/mano_disegno.py"""
from playwright.sync_api import sync_playwright
from comune import servi, attesa, attendi_async, FERMO
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
CREA = """im => { for (const k of ['Istologia', 'Vela']) Stato.salva({ id: 'ap-' + k, type: 'appunto', updatedAt: 0, titolo: k, testo: '## Uno\\n\\nTesto.', creato: '2026-12-23',
  mano: { t: ['#1f2a44|14|p|' + Array.from({ length: 40 }, (_, i) => [80 + i * 20, 300 + (i % 7) * 30, 50 + i % 9].join(',')).join(' ')], h: 1414, sf: 'righe', ...(im ? { im: [{ s: im, x: 0, y: 700, w: 1000, h: 500 }] } : {}) } }); }"""
IMG = "document.querySelector('.nota-anteprima img')"
# pixel scuri (tratto) e rossi (allegato) nella miniatura
PIXEL = "s => new Promise(ok => { const i = new Image(); i.onload = () => { const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data; let n = 0, r = 0; for (let k = 0; k < d.length; k += 4) { if (d[k] < 90 && d[k + 2] < 130) n++; if (d[k] > 200 && d[k + 1] < 60) r++; } ok([n, r]); }; i.src = s; })"
def apri(b, blocca=False):
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); pg = ctx.new_page(); pg.set_default_timeout(15000); pg.chiesti = []; pg.errs = []; pg.chiuso = blocca
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    def via(r):
        pg.chiesti.append(r.request.url)
        r.abort() if pg.chiuso else r.fallback()
    pg.route('**/mano-disegno.js*', via); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar'); return pg
def griglia(pg): pg.evaluate("() => { UI.apVista = 'griglia'; vai('appunti'); disegna(); }"); pg.wait_for_function(FERMO)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = apri(b); griglia(pg)
    ok(pg.chiesti == [] and pg.evaluate("() => typeof disegnaMano === 'undefined' && typeof PerfectFreehand === 'undefined'"), 'A avvio e Appunti senza pagine a mano: il file non si chiede')
    pg.evaluate(CREA, None); t0 = pg.evaluate("() => { disegna(); window.__m = [...document.querySelectorAll('.nota-tessera')].map(e => e.offsetHeight); return performance.now(); }")
    ok(attesa(pg.wait_for_function, "() => [...document.querySelectorAll('.nota-anteprima img')].filter(i => i.naturalWidth === 360).length === 2"), 'B le due miniature arrivano da sole (%d ms)' % (pg.evaluate('performance.now()') - t0))
    n, _ = pg.evaluate(PIXEL, pg.evaluate(IMG + '.src')); ok(n > 200 and len(pg.chiesti) == 1 and pg.evaluate("() => [...document.querySelectorAll('.nota-tessera')].map(e => e.offsetHeight).join() === window.__m.join()"), 'B tratto disegnato (%d pixel), file chiesto una volta, tessere della stessa misura' % n)
    ok(pg.evaluate("() => { disegna(); return [...document.querySelectorAll('.nota-anteprima img')].every(i => i.src.startsWith('data:image/png')); }"), 'B al ridisegno la miniatura c\'è subito')
    pg.evaluate("() => apriCornell(Stato.prendi('ap-Istologia'))"); ok(attesa(pg.wait_for_function, "() => document.querySelector('img.cornell-mano')?.naturalWidth === 1200"), 'C la pagina intera nella vista Cornell'); pg.context.close()
    pg = apri(b); pg.evaluate(CREA, None); pg.evaluate("() => apriCornell(Stato.prendi('ap-Vela'))"); a = pg.locator('img.cornell-mano').bounding_box()['height']; attesa(pg.wait_for_function, "() => document.querySelector('img.cornell-mano').naturalWidth === 1200"); z = pg.locator('img.cornell-mano').bounding_box()['height']
    ok(a > 300 and abs(a - z) < 2, 'C a freddo lo spazio è già quello giusto (%d, %d px)' % (a, z)); pg.context.close()
    # D
    pg = apri(b); pg.evaluate(CREA, None); pg.evaluate("() => { const a = Stato.prendi('ap-Vela'); apriAppunto(a); }"); ok(attesa(pg.wait_for_selector, '.mano-vivo') and pg.locator('.mano-vivo').count() == 1, 'D l\'editor si apre a freddo')
    pg.context.close(); pg = apri(b); pg.evaluate("() => { window.__c = document.createElement('div'); document.body.append(window.__c); void Promise.all([editorMano(), editorMano()]).then(() => { window.__p = paginaMano(window.__c, undefined, () => {}, 'righe'); }); }")
    ok(attesa(pg.wait_for_function, "() => window.__p && document.querySelectorAll('.mano-vivo').length === 1") and len(pg.chiesti) == 1, 'D due richieste insieme: un file solo, l\'editor è pronto con il disegno'); ok(not pg.errs, 'D nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()
    # E
    pg = apri(b, True); pg.evaluate(CREA, None); griglia(pg); attesa(pg.wait_for_function, "() => !document.querySelector('script[src*=mano-disegno]')"); ok(len(pg.chiesti) >= 1 and pg.locator('.nota-tessera').count() == 2 and not pg.errs, 'E senza il file le tessere restano e si aprono, nessun errore (%s)' % pg.errs[:2])
    pg.chiuso = False; pg.evaluate("() => { vai('oggi'); vai('appunti'); }"); ok(attesa(pg.wait_for_function, "() => document.querySelector('.nota-anteprima img')?.naturalWidth === 360"), 'E tornata la rete, riaprendo la vista la miniatura c\'è'); pg.context.close()
    # F
    pg = apri(b); rosso = pg.evaluate("() => { const c = document.createElement('canvas'); c.width = 100; c.height = 50; const g = c.getContext('2d'); g.fillStyle = '#e01010'; g.fillRect(0, 0, 100, 50); return c.toDataURL('image/png'); }"); pg.evaluate(CREA, rosso); griglia(pg)
    pg.wait_for_function("() => { const i = document.querySelector('.nota-anteprima img'); return i && i.naturalWidth === 360 && MINIATURE.size === 2; }"); n, r = pg.evaluate(PIXEL, pg.evaluate(IMG + '.src')); ok(n > 200 and r > 5000, 'F tratto e allegato nella miniatura (%d, %d pixel)' % (n, r)); ok(not pg.errs, 'F nessun errore di pagina %s' % pg.errs[:2]); pg.context.close()
    # G: il primo tratto parte nello stesso istante in cui compare il foglio
    ctx = b.new_context(viewport={'width': 1024, 'height': 768}, locale='it-IT', service_workers='allow'); pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
    pg.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }"); attendi_async(pg, "async () => { for (const k of await caches.keys()) for (const r of await (await caches.open(k)).keys()) if (r.url.includes('mano-disegno.js')) return true; return false; }", timeout=30000)
    pg.evaluate(CREA, None); pg.evaluate("async () => { await Stato.salva(Stato.prendi('ap-Vela')); }"); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => !!navigator.serviceWorker.controller'); ctx.set_offline(True)
    ok(pg.evaluate("() => typeof disegnaMano === 'undefined'"), 'G riaperta: il disegno non è ancora caricato'); griglia(pg); ok(attesa(pg.wait_for_function, "() => document.querySelector('.nota-anteprima img')?.naturalWidth === 360"), 'G senza rete la miniatura c\'è: il file è già nella cache dell\'app')
    pg.evaluate("""() => { window.__fatto = 0; const mo = new MutationObserver(() => { const v = document.querySelector('.mano-vivo'); if (!v || window.__fatto || !v.getBoundingClientRect().width) return; window.__fatto = 1; const r = v.getBoundingClientRect();
      const e = (t, x, y, el) => el.dispatchEvent(new PointerEvent(t, { pointerId: 7, pointerType: 'pen', isPrimary: true, clientX: r.left + x, clientY: r.top + y, pressure: t === 'pointerup' ? 0 : .5, buttons: t === 'pointerup' ? 0 : 1, bubbles: true, cancelable: true }));
      e('pointerdown', 200, 300, v); for (let i = 1; i < 12; i++) e('pointermove', 200 + i * 12, 300 + i * 3, v); e('pointerup', 332, 333, v); }); mo.observe(document.body, { childList: true, subtree: true, attributes: true }); apriAppunto(Stato.prendi('ap-Vela')); }""")
    ok(attesa(pg.wait_for_function, "() => window.__fatto && Stato.prendi('ap-Vela').mano.t.length === 2") and not errs, 'G senza rete l\'editor si apre e il primo tratto, dato appena compare il foglio, resta (%s, %s)' % (pg.evaluate("() => [window.__fatto, Stato.prendi('ap-Vela').mano.t.length]"), errs[:2])); ctx.close()
    # H
    pg = apri(b); pg.evaluate(CREA, None); r = pg.evaluate("async () => { const l = [], D = { sottocartella: async () => 'c', carica: async (n, c, x, t) => { l.push([n, t, x.size || x.length]); return 'id-' + l.length; } }; Drive.per = () => D; await Appunti.suDrive(Stato.prendi('ap-Vela')); return l; }")
    ok([x[:2] for x in r] == [['Vela.png', 'image/png'], ['Vela.md', 'text/markdown']] and r[0][2] > 5000 and not pg.errs, 'H copia su Drive a freddo: parte anche il PNG della pagina (%s)' % r); b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(bool(err))
