"""Intervento C (14/12): spazio del dispositivo in Altro → Dati e backup e avviso di memoria piena.
- il misuratore dice spazio usato e concesso a parole, con la barra (progressbar) e lo stato della protezione;
- un PDF scelto dal dispositivo (cache imc-pdf, id locale-…) è contato come «solo su questo dispositivo»;
- «memoria piena» (QuotaExceededError) nel salvataggio dei record → avviso con «Apri» che porta a Dati e backup, una volta al minuto;
- lo stesso avviso se cade l'apertura dell'archivio o se un record grande non ci sta (DataError di Chrome a disco pieno);
- un errore che non dice la causa: «N modifiche non salvate… Non chiudere l'app», senza parlare di memoria; a 360 px, testo 1, 1,25 e 1,3, coi due layout, si legge intero e due avvisi insieme non si coprono;
- un errore qualsiasi non è scambiato per memoria piena; 360 px senza scorrimento orizzontale.
"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attesa
import os

srv, BASE = servi()
err = []
def ok(c, m, x=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c or x == '' else ' → %s' % (x,)))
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
        if (a[0] === 'records' && a[1] === 'readwrite') { Object.defineProperty(tx, 'error', { get: () => new DOMException('pieno', 'QuotaExceededError') }); setTimeout(() => { try { tx.abort(); } catch (_) {} }, 0); }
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
    for caso, come in (('un record grande che non ci sta (DataError)', "const orig = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { const tx = orig.apply(this, a); if (a[0] === 'records' && a[1] === 'readwrite') { Object.defineProperty(tx, 'error', { get: () => new DOMException('Failed to write blobs (IOError)', 'DataError') }); setTimeout(() => { try { tx.abort(); } catch (_) {} }, 0); } return tx; };"),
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
    # 27/12: un errore che non dice «memoria piena» (UnknownError: Chromium lo dà davvero a disco pieno; o nessun errore). La causa non si inventa, ma si dice di non chiudere: è lì che si perde
    ROTTO = "([ids, nome]) => { const t = window.__t = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { const tx = t.apply(this, a); if (a[0] === 'records' && a[1] === 'readwrite') { Object.defineProperty(tx, 'error', { get: () => nome ? new DOMException('x', nome) : null }); queueMicrotask(() => { try { tx.abort(); } catch (_) {} }); } return tx; }; for (const id of ids) void Stato.salva({ id, type: 'task', updatedAt: 0, titolo: 'prova', fatto: false }); }"
    # ogni avviso tutto a schermo, nessuno sopra un altro, ogni pulsante si tocca al centro
    LIBERI = "() => { const l = [...document.querySelectorAll('#avvisi .avviso')], r = l.map(x => x.getBoundingClientRect()); return { n: l.length, dentro: r.every(x => x.top >= 0 && x.left >= 0 && x.right <= innerWidth && x.bottom <= innerHeight), staccati: r.every((x, i) => r.every((y, j) => i === j || x.bottom <= y.top + .5 || y.bottom <= x.top + .5)), tasti: [...document.querySelectorAll('#avvisi button')].map(b => { const q = b.getBoundingClientRect(); return [b.textContent, b.contains(document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2)), Math.round(q.height)]; }), intero: l.every(x => x.scrollHeight <= x.clientHeight + 1 && x.scrollWidth <= x.clientWidth + 1 && getComputedStyle(x).textOverflow !== 'ellipsis'), largo: document.documentElement.scrollWidth }; }"
    for nuovo in (False, True):   # l'avviso ha colori e posto diversi nei due layout. Stesso contesto: in uno nuovo l'app sta ancora salvando i suoi pacchetti iniziali, e a volte l'avviso ne contava 9
        if nuovo: ctx.add_init_script("localStorage.setItem('imc-rami', '1')")
        for scala in (1, 1.25, 1.3):
            for nome, ids in (('UnknownError', ['pp-1']), (None, ['pp-1', 'pp-2']), ('QuotaExceededError', ['pp-1'])):
                q = ctx.new_page(); q.on('pageerror', lambda e: perr.append(str(e))); q.goto(ruolo_url(BASE + 'index.html', 'owner')); q.wait_for_selector('.tabbar'); q.evaluate("async z => { await Stato.salva({ ...imp(), scala: z }); applicaTema(); await Stato.scritto(); document.querySelectorAll('#avvisi .avviso').forEach(x => x.remove()); }", scala)
                q.evaluate(ROTTO, [ids, nome]); c = 'layout %s, %s, testo %s: ' % ('nuovo' if nuovo else 'di prima', nome or 'nessun errore', scala)
                atteso = '1 modifica non salvata su questo dispositivo. Non chiudere l\'app' if len(ids) == 1 else '2 modifiche non salvate su questo dispositivo. Non chiudere l\'app'
                si = attesa(lambda: q.wait_for_function("t => [...document.querySelectorAll('#avvisi .avviso')].some(x => x.dataset.testo === '⚠ ' + t && x.querySelector('button')?.textContent === 'Riprova')", arg=atteso, timeout=8000)); ok(si, c + 'dice quante modifiche, di non chiudere, e ha «Riprova»', q.evaluate("() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.dataset.testo)"))
                piena = q.locator('#avvisi .avviso', has_text='Memoria del dispositivo piena').count(); ok(piena == (nome == 'QuotaExceededError'), c + '«memoria piena» solo quando è vero', piena)
                q.wait_for_function("() => !document.querySelector('#avvisi').getAnimations({ subtree: true }).some(a => a.playState === 'running')"); r = q.evaluate(LIBERI); ok(bool(q.locator('[class*="rm-"]').count()) == nuovo, c + 'è proprio quello il layout a schermo')
                ok(r['n'] == 1 + piena and r['intero'] and r['dentro'] and r['staccati'] and len(r['tasti']) == r['n'] and all(t[1] for t in r['tasti']) and r['largo'] <= 360, c + 'a 360 px gli avvisi non si coprono e i pulsanti si toccano', r)
                if os.environ.get('FOTO'): q.screenshot(path=os.path.join(os.environ['FOTO'], 'avvisi-%s-%s-%s.png' % ('nuovo' if nuovo else 'prima', nome or 'nullo', scala)))
                if scala > 1: q.evaluate('() => { IDBDatabase.prototype.transaction = __t; }'); q.locator('#avvisi .avviso', has_text='non salvat').get_by_role('button', name='Riprova').click(); ok(attesa(lambda: q.wait_for_function("() => Stato.nonSalvati === 0 && !/Non chiudere/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=8000)), c + '«Riprova» salva e gli avvisi se ne vanno')
                q.close()
    ok(not perr, 'nessun errore in pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('\nFALLITI %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
