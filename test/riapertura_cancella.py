"""25/12/2026 (rilievo di D su c69811bd; soglie B1 e B2): app chiusa mentre cancellava i dati da qui e riaperta entro 5 s. Prima restava ferma fino a 5 s senza dire niente, poi si ricaricava da sola,
e a volte avvisava «7 modifiche non salvate»: erano i pacchetti che l'app carica da sé.
- U una finestra sola, segno lasciato 0, 1 e 3 s prima: si usa subito, i dati ci sono, ciò che si salva resta, niente ricariche né avvisi; V chiusa davvero durante la cancellazione (bloccata un attimo prima di svuotare);
- D due finestre, l'altra sta cancellando davvero: quella appena aperta aspetta e non scrive, a cancellazione finita si ricarica vuota, senza falsi avvisi.
- F l'attesa si spiega: «Un'altra finestra sta cancellando…» entro 1 s, a chi apre in quel momento e a chi era già aperto, intera a 360 px anche col testo grande; alla ricarica non c'è più; mai se si riparte subito;
- N il conto «modifiche non salvate» si toglie solo dopo averlo mostrato: resta se la finestra si ricarica di nuovo o sta dietro un'altra;
- M una modifica vera non si nasconde mai: scritta in una finestra già aperta dopo che l'altra ha cominciato a svuotare, alla ricarica si dice; rimasta nella copia d'emergenza (disco guasto) e riaperta
  durante una cancellazione che poi muore, torna al suo posto.
Dati inventati, niente rete. Uso: python3 test/riapertura_cancella.py"""
import os
from playwright.sync_api import sync_playwright
from comune import attesa, servi, ruolo_url, MASCOTTE_SPENTA
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
# quanto resta ferma la pagina, sommato fra una ricarica e l'altra, e quante volte si apre
SPIA = "(() => { const S = sessionStorage; S.aperta = +(S.aperta || 0) + 1; let u = 0; const f = t => { if (document.body?.inert) S.ferma = +(S.ferma || 0) + (u ? t - u : 0); u = t; requestAnimationFrame(f); }; requestAnimationFrame(f); })()"
SALVA = "async i => { await Stato.salva({ id: i, type: 'appunto', updatedAt: 0, titolo: i, testo: 'x' }); await Stato.scritto(); }"
DISCO = "async () => (await DB.apri()).map(r => r.id).filter(i => i.startsWith('ap-')).sort()"
VISTO = "() => [Math.round(sessionStorage.ferma || 0), +sessionStorage.aperta, sessionStorage.getItem('imc-scartati'), [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).filter(t => /non salvat|altra finestra/.test(t))]"
BLOCCA = "() => { const v = DB.svuota; DB.svuota = async p => { window.__li = true; await new Promise(r => { window.__via = r; }); await v(p); }; window.__fine = Stato.svuotaLocale(); }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuovo(): k = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2 if os.environ.get('IMC_FOTO') else 1, locale='it-IT', service_workers='block'); k.add_init_script(MASCOTTE_SPENTA + ';' + SPIA); return k
    def apri(k):
        g = k.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); return g
    def pronta(g, m, attesi):
        g.evaluate("() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')"); g.evaluate(SALVA, 'ap-2'); v = g.evaluate(VISTO); r = [g.evaluate(DISCO), g.evaluate("() => document.body.inert"), v[0] < 1000, v[1:]]
        ok(r == [attesi, False, True, [1, None, []]], m, [r, v])
    for eta, come in ((0, 'ricarica'), (0, 'chiusa'), (1000, 'ricarica'), (3000, 'chiusa')):
        k = nuovo(); g = apri(k); g.evaluate(SALVA, 'ap-1'); g.evaluate("e => localStorage.setItem('imc-svuotato', JSON.stringify({ t: Date.now() - e, corso: true }))", eta)
        if come == 'chiusa': g.close(); g = apri(k)
        else: g.evaluate('() => { sessionStorage.clear(); location.reload(); }'); g.wait_for_function("() => sessionStorage.aperta === '1' && typeof Stato !== 'undefined' && Stato.rec.size > 0"); g.wait_for_selector('.tabbar')
        pronta(g, 'U segno di %d ms prima, pagina %s: si usa subito, dati al loro posto, niente altre ricariche né avvisi' % (eta, come), ['ap-1', 'ap-2']); k.close()
    # oltre i 5 s: né blocco né ricarica in ritardo (richiesta di D: letto solo all'inizio, un blocco che scatta dopo passerebbe)
    k = nuovo(); g = apri(k); g.evaluate(SALVA, 'ap-1'); g.evaluate(BLOCCA); g.wait_for_function("() => !!window.__li"); ok(g.evaluate("() => !!DB.segno().corso"), 'V la cancellazione era cominciata'); g.close(); g = apri(k)
    pronta(g, 'V chiusa durante la cancellazione: si usa subito, dati al loro posto', ['ap-1', 'ap-2'])
    g.wait_for_function("() => performance.now() > 5800", timeout=9000); v = g.evaluate(VISTO); r = [g.evaluate("() => document.body.inert"), v[0] < 1000, v[1:]]; ok(r == [False, True, [1, None, []]], 'V e dopo 5,8 s è ancora libera, mai ricaricata', [r, v])
    g.reload(); g.wait_for_selector('.tabbar'); r = g.evaluate(DISCO); ok(r == ['ap-1', 'ap-2'], 'V e ci sono ancora alla riapertura dopo', r); k.close()
    k = nuovo(); g = apri(k); g.evaluate(SALVA, 'ap-1'); g.evaluate(BLOCCA); g.wait_for_function("() => !!window.__li"); h = apri(k); h.wait_for_function("() => document.body.inert")
    h.evaluate("() => { window.__prima = true; void Stato.salva({ id: 'pk-finto', type: 'pacchetto', updatedAt: 0, voci: [] }); void Stato.salva({ id: 'ap-9', type: 'appunto', updatedAt: 0, titolo: 'no', testo: 'x' }); }")
    r = h.evaluate("() => Stato.scritto().catch(() => 0).then(() => sessionStorage.getItem('imc-scartati'))"); ok(r is None, 'D ciò che l’app carica da sé all’apertura non conta come «modifiche non salvate»', r)
    g.evaluate("() => { __via(); return __fine; }"); h.wait_for_function("() => !window.__prima && typeof Stato !== 'undefined' && Stato.rec.size > 0", timeout=9000); h.wait_for_selector('.tabbar')
    r = [h.evaluate(DISCO), h.evaluate("() => document.body.inert"), h.evaluate(VISTO)[1:]]; ok(r == [[], False, [2, None, []]], 'D l’altra finestra cancella davvero: questa aspetta, non scrive, si ricarica vuota e non dà falsi avvisi', r)
    h.evaluate(SALVA, 'ap-3'); r = h.evaluate(DISCO); ok(r == ['ap-3'], 'D e da lì si salva come sempre', r); k.close()
    # F
    FRASE = 'Un’altra finestra sta cancellando i dati da questo dispositivo: aspetta qualche secondo, questa si ricarica da sola.'
    LEGGE = "() => [...document.querySelectorAll('#avvisi .avviso')].filter(x => /altra finestra/.test(x.textContent)).map(x => { const q = x.getBoundingClientRect(); return [x.textContent.includes(%r), q.left >= 0 && q.right <= innerWidth && q.top >= 0 && q.bottom <= innerHeight, x.scrollWidth <= x.clientWidth + 1, Math.round(q.height)]; })" % FRASE
    corpo = {}
    for caso in ('si apre adesso', 'era già aperta'):
        for grande in (1, 1.25):
            k = nuovo(); g = apri(k); g.evaluate("t => { const i = Stato.prendi('impostazioni'); return Stato.salva({ ...i, scala: t }).then(() => Stato.scritto()); }", grande)
            if caso != 'si apre adesso': h = apri(k)
            g.evaluate(BLOCCA); g.wait_for_function("() => !!window.__li")
            if caso == 'si apre adesso': h = apri(k)
            h.wait_for_function("() => document.body.inert"); h.evaluate('() => { window.__prima = true; }')
            h.wait_for_function("() => /altra finestra/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=4000); r = h.evaluate(LEGGE); f = h.evaluate(VISTO)[0]
            corpo[grande] = r[0][3]; ok([x[:3] for x in r] == [[True, True, True]] and f < 1500, 'F %s, testo %s: la frase c’è, una sola, intera a 360 px' % (caso, grande), [r, f])
            if os.environ.get('IMC_FOTO'): h.screenshot(animations='disabled', path=os.path.join(os.environ['IMC_FOTO'], 'attesa-%s-%s.png' % ('apre' if 'adesso' in caso else 'aperta', grande)))
            g.evaluate("() => { __via(); return __fine; }"); h.wait_for_function("() => !window.__prima && typeof Stato !== 'undefined' && Stato.rec.size > 0", timeout=9000); h.wait_for_selector('.tabbar'); ok(h.evaluate(LEGGE) == [], 'F %s, testo %s: alla ricarica non c’è più' % (caso, grande)); k.close()
    ok(corpo[1.25] > corpo[1], 'F col testo grande l’avviso è davvero più alto', corpo)
    k = nuovo(); g = apri(k); h = apri(k); h.evaluate("() => { window.__prima = true; }"); g.evaluate(BLOCCA); g.wait_for_function("() => !!window.__li"); h.wait_for_function("() => document.body.inert")
    r = h.evaluate("async () => { const l = navigator.locks; while ((await l.query()).held.filter(x => /-scheda$/.test(x.name)).length > 1) await new Promise(f => requestAnimationFrame(f)); await Stato.salva({ id: 'ap-7', type: 'appunto', updatedAt: 0, titolo: 'mio', testo: 'scritto da me' }).catch(() => 0); return sessionStorage.getItem('imc-scartati'); }"); ok(r == '1', 'M scritta in una finestra già aperta: contata', r)
    g.evaluate("() => { __via(); return __fine; }"); h.wait_for_function("() => !window.__prima && [...document.querySelectorAll('#avvisi .avviso')].some(x => /1 modifica non salvata/.test(x.textContent))", timeout=9000); ok(True == h.evaluate("() => !Stato.prendi('ap-7')"), 'M e alla ricarica si dice «1 modifica non salvata»'); k.close()
    # N: il conto delle modifiche non salvate non si perde prima di averlo mostrato (rilievo di E, X20 sotto carico)
    NON = "() => [...document.querySelectorAll('#avvisi .avviso')].some(x => /2 modifiche non salvate/.test(x.textContent))"
    k = nuovo(); g = apri(k); h = apri(k); h.evaluate("() => { sessionStorage.setItem('imc-scartati', '2'); window.__prima = true; location.reload(); }"); h.wait_for_function("() => !window.__prima && typeof Stato !== 'undefined' && Stato.rec.size > 0 && !!document.querySelector('.tabbar')")
    h.evaluate("() => { window.__prima = true; }"); g.evaluate("() => Stato.svuotaLocale(() => false)"); h.wait_for_function("() => !window.__prima && !!document.querySelector('.tabbar')", timeout=9000)
    ok(attesa(lambda: h.wait_for_function(NON, timeout=5000)), 'N ricaricata di nuovo prima di mostrarlo: l’avviso c’è lo stesso', h.evaluate(VISTO)); h.wait_for_function("() => performance.now() > 9000", timeout=15000); ok(h.evaluate(NON) and h.evaluate("() => sessionStorage.getItem('imc-scartati')") == '2', 'N dopo 7 s è ancora a schermo, e il conto resta')
    # due perdite di fila: la somma. Poi si chiude da tastiera, col pulsante che un lettore di schermo legge
    h.evaluate("() => { window.__prima = true; }"); g.evaluate("() => { const v = DB.apri; DB.apri = async () => { const r = await v.call(DB); await new Promise(k => { window.__va = k; }); return r; }; window.__esito = null; void Stato.svuotaLocale(() => true).then(x => { window.__esito = x; }); }"); g.wait_for_function('() => !!window.__va')
    h.evaluate("() => { void Stato.salva({ id: 'ap-n', type: 'appunto', updatedAt: 0, titolo: 'n', testo: 'x' }); }"); g.evaluate('() => __va()'); h.wait_for_function("() => !window.__prima && /3 modifiche non salvate/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=12000); b1 = h.locator('#avvisi').get_by_role('button', name='Ho capito', exact=True)
    ok(b1.count() == 1 and h.evaluate("() => !!document.querySelector('#avvisi').closest('[aria-live], [role=status], [role=alert]') || !!document.querySelector('#avvisi[aria-live], #avvisi [aria-live]')"), 'N due perdite di fila: una frase sola con la somma, letta da chi non vede, con un pulsante'); b1.focus(); h.keyboard.press('Enter')
    ok(attesa(lambda: h.wait_for_function("() => !sessionStorage.getItem('imc-scartati') && !/non salvat/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=3000)), 'N chiuso da tastiera: il conto si toglie'); h.reload(); h.wait_for_selector('.tabbar')
    h.wait_for_function("() => performance.now() > 3000"); ok(not h.evaluate("() => /non salvat/.test(document.querySelector('#avvisi')?.textContent || '')"), 'N chiuso una volta, alla riapertura dopo non si ripete'); k.close()
    # intero a 360 px, senza coprire la barra in basso né i comandi della lezione, anche col testo grande
    for grande in (1, 1.25):
        k = nuovo(); h = apri(k); h.evaluate("t => { const i = Stato.prendi('impostazioni'); return Stato.salva({ ...i, scala: t }).then(() => Stato.scritto()).then(() => { sessionStorage.setItem('imc-scartati', '2'); window.__prima = true; setTimeout(() => location.reload()); }); }", grande); h.wait_for_function("() => !window.__prima && !!document.querySelector('.tabbar')"); h.wait_for_function(NON, timeout=5000)
        r = h.wait_for_function("() => { const a = document.querySelector('#avvisi .avviso'); if (!a || a.getAnimations({ subtree: true }).some(x => x.playState === 'running')) return null; const q = a.getBoundingClientRect(), t = document.querySelector('.tabbar').getBoundingClientRect(); return [q.left >= 0 && q.right <= innerWidth && q.top >= 0, q.bottom <= t.top + 1, a.scrollWidth <= a.clientWidth + 1]; }", timeout=5000).json_value(); ok(r == [True, True, True], 'N testo %s: intero a 360 px, sopra la barra in basso' % grande, r)
        if os.environ.get('IMC_FOTO'): h.screenshot(animations='disabled', path=os.path.join(os.environ['IMC_FOTO'], 'non-salvate-%s.png' % grande))
        h.evaluate("() => { window.__v = visore('Prova'); }"); AV = "() => { const a = [...document.querySelectorAll('#avvisi .avviso')].find(x => /2 modifiche non salvate/.test(x.textContent)); return a ? a.getClientRects().length : 'manca'; }"; r = [h.evaluate(AV)]; h.evaluate("() => { document.querySelector('dialog.visore').chiudi(); }"); h.wait_for_function("() => !document.querySelector('dialog.visore')"); r.append(h.evaluate(AV)); ok(r == [0, 1], 'N testo %s: in una schermata piena (lezione, quiz) non copre niente, chiusa quella torna' % grande, [r, h.evaluate("() => [...document.querySelectorAll('.avviso')].map(x => [x.textContent, x.closest('dialog')?.className])")])
        h.evaluate("() => { const p = IDBObjectStore.prototype.put; window.__piena = true; IDBObjectStore.prototype.put = function (...a) { if (window.__piena) throw new DOMException('piena', 'QuotaExceededError'); return p.apply(this, a); }; void Stato.salva({ id: 'ap-q', type: 'appunto', updatedAt: 0, titolo: 'q', testo: 'x' }); }"); h.wait_for_function('() => Stato.nonSalvati > 0', timeout=9000)
        h.evaluate("async () => { window.__piena = false; await Stato.ritenta(); }"); h.wait_for_function('() => Stato.nonSalvati === 0', timeout=9000); ok(h.evaluate(NON), 'N testo %s: una scrittura fallita e poi riuscita non lo toglie' % grande); r = h.evaluate("() => { avviso('Primo', 0); avviso('Secondo', 0); const v = () => [...document.querySelectorAll('#avvisi .avviso')].filter(x => x.getClientRects().length).map(x => x.dataset.testo.slice(0, 9)), a = v(); chiudiAvviso('Secondo'); return [a, v()]; }"); ok([len(x) for x in r] == [2, 2] and r[0][1] == 'Secondo' and r[1][1] == 'Primo', 'N testo %s: con lui un solo altro avviso, il più nuovo; tolto quello, torna quello di prima' % grande, r)
        r = h.evaluate("() => { const v = visore('Prova'), t = ['Un quiz è già aperto in un’altra finestra. Chiudilo prima di riprendere.', 'Una lezione audio è ancora in corso, qui o in un’altra finestra: finiscila prima.']; const l = t.map(x => { avviso(x, 0); const e = [...document.querySelectorAll('.avviso')].find(y => y.dataset.testo === x), si = !!e && e.getClientRects().length; chiudiAvviso(x); return si; }); v.chiudi(); return l; }"); ok(r == [1, 1], 'N testo %s: gli altri avvisi che nominano «un’altra finestra» si vedono anche in una schermata piena' % grande, r)
        h.evaluate("() => { visore('Prova'); window.__prima = true; location.reload(); }"); h.wait_for_function("() => !window.__prima && !!document.querySelector('.tabbar')"); ok(attesa(lambda: h.wait_for_function(NON, timeout=5000)), 'N testo %s: rimandato da una schermata piena, dopo una ricarica c’è di nuovo' % grande); h.wait_for_function("() => { const a = document.querySelector('#avvisi .avviso'); return !!a && !a.getAnimations({ subtree: true }).some(x => x.playState === 'running'); }")
        k.close()
    k = nuovo(); k.add_init_script("Object.defineProperty(document, 'hidden', { get: () => !!sessionStorage.dietro, configurable: true })"); h = apri(k); h.evaluate("() => { sessionStorage.setItem('imc-scartati', '2'); sessionStorage.dietro = 1; window.__prima = true; location.reload(); }")
    h.wait_for_function("() => !window.__prima && performance.now() > 3000 && !!document.querySelector('.tabbar')"); r = [h.evaluate(NON), h.evaluate("() => sessionStorage.getItem('imc-scartati')")]; h.evaluate("() => { delete sessionStorage.dietro; document.dispatchEvent(new Event('visibilitychange')); }")
    ok(r == [False, '2'] and attesa(lambda: h.wait_for_function(NON, timeout=3000)), 'N finestra dietro un’altra: l’avviso aspetta che la si guardi', r); k.close()
    k = nuovo(); g = apri(k); h = apri(k)
    for x in (g, h): x.evaluate("() => { const v = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function (...a) { const t = v.apply(this, a); if (a[1] === 'readwrite') t.abort(); return t; }; }")
    h.evaluate("async () => { await Stato.salva({ id: 'ap-8', type: 'appunto', updatedAt: 0, titolo: 'mio', testo: 'scritto da me' }).catch(() => 0); }"); r = [h.evaluate("() => (localStorage.getItem('imc-non-salvati') || '').includes('ap-8')"), g.evaluate(DISCO)]; ok(r == [True, []], 'M la modifica è solo nella copia d’emergenza', r)
    h.close(); g.evaluate(BLOCCA); g.wait_for_function("() => !!window.__li"); h = apri(k); h.wait_for_function("() => document.body.inert"); h.evaluate("() => { window.__prima = true; }"); g.close()
    h.wait_for_function("() => !window.__prima && typeof Stato !== 'undefined' && !!Stato.prendi('ap-8')", timeout=9000); h.evaluate("() => Stato.scritto()"); r = h.evaluate(DISCO); ok(r == ['ap-8'], 'M chi cancellava muore: la modifica torna, sul disco', r); k.close(); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
