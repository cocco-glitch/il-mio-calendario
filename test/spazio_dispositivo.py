"""Intervento C (14/12): spazio del dispositivo in Altro → Dati e backup e avviso di memoria piena.
- il misuratore dice spazio usato e concesso a parole, con la barra (progressbar) e lo stato della protezione;
- un PDF scelto dal dispositivo (cache imc-pdf, id locale-…) è contato come «solo su questo dispositivo»;
- «memoria piena» (QuotaExceededError) nel salvataggio dei record → avviso con «Apri» che porta a Dati e backup, una volta al minuto;
- lo stesso avviso se cade l'apertura dell'archivio o se un record grande non ci sta (DataError di Chrome a disco pieno);
- un errore qualsiasi non è scambiato per memoria piena; 360 px senza scorrimento orizzontale.
"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }")
    pg.wait_for_selector('.spazio')
    t = pg.inner_text('.spazio')
    ok('Usati ' in t and 'concessi all' in t and 'Spazio sufficiente' in t, 'spazio usato e concesso detto a parole (%r)' % t[:90])
    barra = pg.evaluate("() => { const b = document.querySelector('.spazio [role=progressbar]'); return b && [b.getAttribute('aria-valuenow'), b.firstElementChild.style.transform]; }")
    ok(bool(barra) and barra[1].startswith('scaleX('), 'barra con valore e scaleX (%s)' % (barra,))
    ok('Protetto' in t or 'Non protetto' in t, 'stato della protezione detto')
    ok('solo su questo dispositivo' not in t, 'nessun PDF locale: niente avviso dei PDF')
    # un PDF scelto dal dispositivo
    pg.evaluate("""async () => { const c = await caches.open('imc-pdf'); await c.put(location.origin + '/__pdf/locale-abc@abc', new Response(new Uint8Array(10), { headers: { 'content-type': 'application/pdf' } }));
      await c.put(location.origin + '/__pdf/drive1@2026', new Response(new Uint8Array(10))); }""")
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }")
    pg.wait_for_function("() => /solo su questo dispositivo/.test(document.querySelector('.spazio')?.innerText || '')")
    t = pg.inner_text('.spazio')
    ok('1 PDF della Biblioteca è solo su questo dispositivo: collega Google Drive' in t, 'il PDF locale è contato, quello di Drive no (%r)' % t[-140:])
    larga = pg.evaluate("() => document.documentElement.scrollWidth")
    ok(larga <= 360, '360 px: niente scorrimento orizzontale (%d)' % larga)
    # errore qualsiasi: non è memoria piena
    r = pg.evaluate("() => [segnalaPiena(new Error('rete'), 'x'), segnalaPiena(null, 'x'), memoriaPiena({ code: 22 }), memoriaPiena({ name: 'NS_ERROR_DOM_QUOTA_REACHED' })]")
    ok(r == [False, False, True, True], 'riconosce solo la memoria piena (%s)' % r)
    ok(pg.locator('#avvisi .avviso', has_text='Memoria del dispositivo piena').count() == 0, 'nessun avviso per un errore qualsiasi')
    r = pg.evaluate("() => { segnalaPiena(new DOMException('pieno', 'QuotaExceededError'), 'il PDF scaricato'); pienaDetta = 0; const x = document.querySelector('#avvisi').textContent; document.querySelectorAll('#avvisi .avviso').forEach(e => e.remove()); return x; }")
    ok('il PDF scaricato' in r and 'torna qui' not in r, 'per un PDF niente «torna qui»: non si riscrive da solo (%r)' % r)
    # memoria piena nel salvataggio dei record (transazione IndexedDB annullata con QuotaExceededError)
    pg.evaluate("""() => { const orig = IDBDatabase.prototype.transaction;
      IDBDatabase.prototype.transaction = function (...a) { const tx = orig.apply(this, a);
        if (a[0] === 'records' && a[1] === 'readwrite') { Object.defineProperty(tx, 'error', { get: () => new DOMException('pieno', 'QuotaExceededError') }); queueMicrotask(() => { try { tx.abort(); } catch (_) {} }); }
        return tx; };
      vai('oggi'); Stato.salva({ id: 'prova-piena', type: 'task', updatedAt: 0, titolo: 'prova', fatto: false }); }""")
    pg.wait_for_selector('#avvisi .avviso:has-text("Memoria del dispositivo piena")', timeout=8000)
    av = pg.locator('#avvisi .avviso', has_text='Memoria del dispositivo piena')
    ok('non riesco a salvare qui le modifiche' in av.inner_text(), 'avviso dice cosa non è salvato (%r)' % av.inner_text()[:100])
    pg.evaluate("() => segnalaPiena(new DOMException('pieno', 'QuotaExceededError'), 'il PDF scaricato')")
    ok(pg.locator('#avvisi .avviso', has_text='Memoria del dispositivo piena').count() == 1, 'una volta al minuto: niente secondo avviso')
    av.locator('.avviso-azione').click()
    ok(attesa(lambda: pg.wait_for_selector('.spazio')), '«Apri» porta allo spazio in Dati e backup')
    # 26/12, misurato su un disco da 60 MB riempito davvero: a 0 byte cade già l'APERTURA dell'archivio; un record grande dà DataError
    for caso, come in (('un record grande che non ci sta (DataError)', "const orig = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { const tx = orig.apply(this, a); if (a[0] === 'records' && a[1] === 'readwrite') { Object.defineProperty(tx, 'error', { get: () => new DOMException('Failed to write blobs (IOError)', 'DataError') }); queueMicrotask(() => { try { tx.abort(); } catch (_) {} }); } return tx; };"),
                       ("l'archivio che non si apre più", "IDBDatabase.prototype.transaction = () => { throw new DOMException('chiusa dal sistema', 'InvalidStateError'); }; indexedDB.open = () => { const q = { error: new DOMException('Encountered full disk while opening backing store for indexedDB.open.', 'QuotaExceededError') }; setTimeout(() => q.onerror && q.onerror(new Event('error')), 0); return q; };")):
        q = ctx.new_page(); q.on('pageerror', lambda e: perr.append(str(e))); q.goto(ruolo_url(BASE + 'index.html', 'owner')); q.wait_for_selector('.tabbar'); q.evaluate('() => Stato.scritto()')
        q.evaluate("() => { window.__t = IDBDatabase.prototype.transaction; window.__o = indexedDB.open.bind(indexedDB); " + come + " void Stato.salva({ id: 'prova-piena-2', type: 'task', updatedAt: 0, titolo: 'prova', fatto: false }); }")
        ok(attesa(lambda: q.wait_for_selector('#avvisi .avviso:has-text("Memoria del dispositivo piena")', timeout=8000)), caso + ': dice che manca lo spazio, non solo «non salvata»')
        d = q.evaluate("() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).find(x => x.startsWith('Memoria')) || ''"); ok("Non chiudere l'app. Libera spazio e torna qui: si salvano da sole." in d, caso + ': dice che cosa fare (%r)' % d)
        q.locator('#avvisi .avviso', has_text='Memoria del dispositivo piena').get_by_role('button', name='Apri').click(); q.wait_for_selector('.spazio')
        q.evaluate("() => { document.dispatchEvent(new Event('visibilitychange')); }"); ok(attesa(lambda: q.wait_for_selector('#avvisi .avviso:has-text("torna qui: si salva")', timeout=5000)), caso + ': toccato «Apri» e tornati senza aver liberato spazio, si rivede entro 5 s')
        # torna lo spazio, senza chiudere: la modifica si salva da sola (fino a 10 s) e l'avviso se ne va
        q.evaluate("() => { IDBDatabase.prototype.transaction = __t; indexedDB.open = __o; }")
        ok(attesa(lambda: q.wait_for_function("() => Stato.nonSalvati === 0 && !/torna qui: si salva/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=20000)) and q.evaluate("async () => !!(await DB.uno('prova-piena-2'))"), caso + ': liberato lo spazio la modifica è salva e «torna qui» sparisce'); q.close()
    ok(not perr, 'nessun errore in pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('\nFALLITI %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
