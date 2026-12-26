"""27/12/2026 (6g.1.bn, difetto ALTO trovato da D; prova G20): prima di cancellare, «non ho potuto leggere» valeva «vuoto»: con una sola lettura fallita dell'archivio audio nel controllo finale,
«Esci e cancella» buttava una registrazione mai copiata, senza domanda. Ora si riprova una volta, poi non si cancella e lo si dice.
Tre strade che cancellano (uscita, cambio di account, «Salva e scollega») × quattro archivi (audio, PDF, immagini, tutti) × la lettura n. 1-8 che fallisce da sola, o tutte.
Su questo dispositivo c'è solo la cosa che non si legge (o tutte e tre), mai arrivata su Drive: se ce ne fossero altre, la domanda uscirebbe per loro. Si guarda che cosa resta davvero, non solo che cosa si dice. Drive finto. Uso: python3 test/letture_fallite.py"""
import os
from playwright.sync_api import sync_playwright
from comune import attesa, servi
from drive_finto import Drive, a_mano, crea, dispositivo, tutto_su
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:500]), flush=True)
    if not c: err.append(m)
FRASE = 'Non riesco a leggere tutto quello che c’è su questo dispositivo: non cancello nulla. Chiudi e riapri l’app, poi riprova.'
PREPARA = """async che => { const ha = x => che === x || che === 'tutti'; await Privacy.conProteggi(); await Privacy.conAltrui(); const d = await dbAudio(); if (!ha('audio')) d.close(); else await new Promise(ok => { const t = d.transaction(['reg', 'pezzi'], 'readwrite'); t.objectStore('pezzi').put(new Blob(['suono'], { type: 'audio/mp4' }), 'reg-1|000000'); t.objectStore('reg').put({ id: 'reg-1', nome: 'Lezione', tipo: 'audio/mp4', n: 1, quando: '2026-12-25T08:00:00Z' }, 'reg-1'); t.oncomplete = () => { d.close(); ok(); }; });
  if (ha('pdf')) { const x = new Uint8Array(3000).fill(7), h = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', x)), y => y.toString(16).padStart(2, '0')).join(''); await PdfCache.conserva('locale-' + h, x, h); await Stato.salva({ id: 'l', type: 'libro', updatedAt: 0, nome: 'L', pdf: [{ nome: 'L.pdf', id: 'locale-' + h, versione: h }] }); }
  window.__apri = dbAudio; window.__cache = caches.open.bind(caches); const get = Storage.prototype.getItem; Storage.prototype.getItem = function (k) { if (k !== 'imc-allegati-attesa') return get.call(this, k); if (guasto('img')) throw new DOMException('no', 'SecurityError'); return ha('img') ? '["imc-img:foto"]' : '[]'; };
  window.__n = {}; window.__rotto = ''; window.__quale = 0; window.guasto = t => { if (__rotto !== t && __rotto !== 'tutti') return false; __n[t] = (__n[t] || 0) + 1; return !__quale || __n[t] === __quale; };
  // tre modi: l'archivio non si apre; si apre ma la lettura è negata; la transazione si annulla
  window.__modo = 0; const rompi = d => { const v = d.transaction.bind(d); d.transaction = (n, m) => { const t = v(n, m); if (__modo === 1) { t.objectStore = () => { throw new DOMException('no', 'UnknownError'); }; } else queueMicrotask(() => t.abort()); return t; }; return d; };
  window.dbAudio = async () => !guasto('audio') ? __apri() : __modo ? rompi(await __apri()) : null;
  caches.open = async n => { const c = await __cache(n); if (n !== 'imc-pdf' || !guasto('pdf')) return c; if (!__modo) throw new DOMException('no', 'UnknownError'); return { keys: async () => { if (__modo === 1) throw new DOMException('no', 'UnknownError'); await 0; throw new DOMException('no', 'AbortError'); } }; }; }"""
RESTA = """async () => { const d = await __apri(), n = await new Promise(ok => { const q = d.transaction('reg').objectStore('reg').count(); q.onsuccess = () => { d.close(); ok(q.result); }; }), c = (await (await __cache('imc-pdf')).keys()).filter(r => r.url.includes('locale-')).length; return [n, c, !!Stato.prendi('mio')]; }"""
NOMI = {'audio': '1 registrazione audio', 'pdf': '1 PDF', 'img': '1 immagine', 'tutti': '1 registrazione audio, 1 immagine, 1 PDF'}
STRADE = {'uscita': "() => Privacy.esci(true)", 'cambio di account': "() => Privacy.primaDiUnire('altra@prova.it')", '«Salva e scollega»': "() => Altrui.scollega('', '')"}
with sync_playwright() as p:
    b = p.chromium.launch(); d = Drive(); scattate = set()
    def nuova(che='tutti'):
        g = dispositivo(b, BASE, d); g.set_viewport_size({'width': 360, 'height': 780}); g.evaluate("() => Drive.sincronizza(true)"); g.wait_for_function("() => Drive.stato.sync === 'ok'"); a_mano(g); crea(g, 'mio', 'mio', 'task'); tutto_su(g); g.evaluate(PREPARA, che)
        # la pagina non si ricarica: una cancellazione si vede da ciò che manca
        g.evaluate("() => { const v = Privacy.svuotaAccount; window.__a = []; new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => n.dataset?.testo && __a.push(n.dataset.testo)))).observe(document.body, { childList: true, subtree: true }); }"); return g
    for strada, js in STRADE.items():
        for che in ('audio', 'pdf', 'img', 'tutti'):
            perse, zitte, casi = [], [], 0
            for modo, quale in [(0, q) for q in range(0, 9)] + [(m, q) for m in (1, 2) for q in ((0, 1, 2, 5) if che != 'img' else ())]:   # 0 = tutte; l'elenco delle immagini sta in localStorage: un modo solo
                g = nuova(che); g.evaluate("([r, q, m]) => { __n = {}; __modo = m; __rotto = r; __quale = q; window.__fine = 0; window.__testo = ''; }", [che, quale, modo])
                g.evaluate("() => { const f = %s; f().then(x => { __testo = String(x || ''); }, e => { __testo = e.message; }).finally(() => { __fine = 1; }); }" % js)
                attesa(lambda: g.wait_for_function("() => window.__fine || document.querySelector('.dialogo')", timeout=20000))   # se la pagina se n'è andata si vede sotto, nella conta
                try: r, detto, dlg, n = g.evaluate(RESTA), g.evaluate("() => __testo + ' ' + __a.join(' ')"), g.evaluate("() => document.querySelector('.dialogo')?.innerText || ''"), g.evaluate('() => __n')
                except Exception: r, detto, dlg, n = 'pagina ricaricata: dati cancellati', '', '', {}
                casi += 1; caso = ('la n. %d' % quale if quale else 'tutte') + ', modo %d' % modo
                if n and max(n.values()) >= max(quale, 1): scattate.add((strada, che, quale))
                if r != [int(che in ('audio', 'tutti')), int(che in ('pdf', 'tutti')), True]: perse.append((caso, r))
                elif not quale and FRASE not in detto: zitte.append((caso, detto, dlg))
                elif quale and not (FRASE in detto or NOMI[che] in dlg + detto): zitte.append((caso, detto, dlg))
                g.context.close()
            ok(not perse, '%s, letture che falliscono (%s): niente cancellato senza domanda in %d casi' % (strada, che, casi), perse); ok(not zitte, '%s (%s): se non legge lo dice, altrimenti elenca ciò che è solo qui' % (strada, che), zitte[:3])
    ok(all((s, c, q) in scattate for s in STRADE for c in ('audio', 'pdf', 'img', 'tutti') for q in (0, 1)), 'i guasti sono scattati davvero in ogni strada e per ogni archivio (%d diversi)' % len(scattate), sorted(scattate)[:20])
    # L3, L5: chi non ha niente da perdere esce come prima, anche se una lettura fallisce una volta; e non ci mette di più
    tempi = {}
    for quale in (None, 1, 2, 3, 4, 5):
        g = nuova('niente'); g.evaluate("q => { __n = {}; __quale = q || 0; __rotto = q ? 'tutti' : ''; sessionStorage.t0 = Date.now(); window.__p = 1; const v = Privacy.svuotaAccount; void Privacy.esci(true); }", quale)
        f = attesa(lambda: g.wait_for_function("() => !window.__p && !!document.querySelector('.tabbar')", timeout=15000)); tempi[quale] = g.evaluate("() => performance.timeOrigin - Number(sessionStorage.t0)") if f else None; r = f and g.evaluate("() => [!!Stato.prendi('mio'), Drive.collegato, !!localStorage.getItem('imc-da-vuotare')]"); ok(r == [False, False, False], 'niente da perdere%s: esce al primo colpo, senza domande né residui' % (', lettura n. %d fallita una volta' % quale if quale else ''), r); g.context.close()
    print('       tempi di uscita in ms:', {k or 'senza guasti': round(v or -1) for k, v in tempi.items()}); ok(all(v is not None and v - tempi[None] < 500 for v in tempi.values()), 'un nuovo tentativo costa meno di mezzo secondo', tempi)
    g = nuova(); g.evaluate("() => { __rotto = 'tutti'; void Privacy.esci(true); }"); g.wait_for_selector('#avvisi .avviso:has-text("Non riesco a leggere")'); r = g.wait_for_function("() => { const a = document.querySelector('#avvisi .avviso'); if (!a || a.getAnimations({ subtree: true }).some(x => x.playState === 'running')) return null; const q = a.getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(); return [q.left >= 0 && q.right <= innerWidth, q.top >= 0 && q.bottom <= t.top + 1]; }").json_value(); ok(r == [True, True], 'avviso intero a 360 px, sopra la barra', r)
    if os.environ.get('IMC_FOTO'): g.screenshot(path=os.path.join(os.environ['IMC_FOTO'], 'non-leggo.png'))
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
