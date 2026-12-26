"""25/12/2026 (rilievo di D su ad283d53, già online in 53e21a68): due finestre, una cancella i dati, l'altra ha una modifica ancora in volo. La modifica deve arrivare a chi cancella (che la spedisce),
restare sul disco, o essere DETTA alla riapertura: mai sparire in silenzio. Ogni passo è tenuto fermo apposta: niente carico, niente caso.
- P0 l'annullamento arriva due volte (canale e localStorage): il secondo avviso ricarica la pagina mentre il primo sta ancora rimettendo la modifica sul disco;
- P1 cancellazione annullata, la seconda finestra rimette sul disco ciò che aveva da parte e proprio lì parte un altro tentativo, che riesce;
- P2 lo stesso, ma anche il secondo tentativo si annulla dopo più di 2,5 s: il segno torna uguale a prima e la scrittura era stata saltata;
- P3 finestra rallentata: la sua scrittura parte quando l'altra ha smesso di aspettarla (3 s) e ha già cancellato.
- P5 nessun falso allarme: la modifica risultava in sospeso ma sul disco c'è arrivata, quindi alla riapertura non si dice niente;
- P6 fermata di nuovo mentre si apre, prima di aver letto il conto: l'avviso c'è lo stesso;
- P4 disco lento: la pagina si ricarica con la scrittura ancora in coda dietro un'altra.
Dati inventati, niente rete. Uso: python3 test/perdita_muta.py [P0 P1 P2 P3 P4 P5 P6]"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import attesa, servi, ruolo_url, MASCOTTE_SPENTA
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []; SOLO = sys.argv[1:]
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
AP = "{ id: 'mia', type: 'appunto', updatedAt: 0, titolo: 'mia', testo: 'scritta da me' }"
# chi cancella: `__no`/`__si` = un tentativo con quella risposta, fermo dopo aver riletto il disco finché non si chiama `__avanti`; `__sa` = la modifica è arrivata qui prima della risposta
CHI = """() => { const v = DB.apri; DB.apri = async () => { const r = await v.call(DB); if (window.__fermo) { window.__letto = 1; await new Promise(k => { window.__avanti = k; }); } return r; };
  window.__prova = (si, fermo) => { window.__fermo = fermo; window.__letto = 0; window.__esito = null; void Stato.svuotaLocale(() => { window.__sa = !!Stato.prendi('mia'); return si; }).then(x => { window.__esito = x; }); }; }"""
NATA = "() => !window.__prima && typeof Stato !== 'undefined' && Stato.rec.size > 0 && !!document.querySelector('.tabbar')"
with sync_playwright() as p:
    b = p.chromium.launch()
    def coppia(uno=False):
        k = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', service_workers='block'); k.add_init_script(MASCOTTE_SPENTA + ("; addEventListener('storage', e => e.stopImmediatePropagation(), true)" if uno else '')); r = []   # uno: un avviso solo, dal canale
       
        for _ in range(2): g = k.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); g.goto(ruolo_url(BASE + 'index.html', 'owner')); g.wait_for_selector('.tabbar'); r.append(g)
        r[0].evaluate(CHI); r[1].evaluate('() => { window.__prima = true; }'); return k, r[0], r[1]
    def esito(n, m, k, g, h):
        """La modifica è arrivata a chi cancella, è sul disco, o si dice."""
        if not attesa(lambda: h.wait_for_function(NATA, timeout=15000)): ok(False, n + ' ' + m + ': la finestra non si ricarica più'); k.close(); return
        disco = h.evaluate("async () => (await DB.apri()).some(r => r.id === 'mia')"); sa = g.evaluate('() => !!window.__sa')
        detto = attesa(lambda: h.wait_for_function("() => [...document.querySelectorAll('#avvisi .avviso')].some(x => /1 modifica non salvata/.test(x.textContent))", timeout=5000)) if not (disco or sa) else False
        ok(disco or sa or detto, '%s %s (sul disco: %s, a chi cancella: %s, detta: %s)' % (n, m, disco, sa, detto)); k.close()
    def daparte(h, g):
        """Un tentativo annullato con una modifica nata a finestra ferma; la seconda finestra si blocca mentre la rimette sul disco."""
        h.evaluate("() => { const v = DB.salva; DB.salva = async l => { if (!window.__scrive && l.some(r => r.id === 'mia')) { window.__scrive = 1; await new Promise(k => { window.__libera = k; }); } return v.call(DB, l); }; }")
        g.evaluate('() => __prova(false, true)'); g.wait_for_function('() => window.__letto'); h.wait_for_function('() => document.body.inert')
        h.evaluate("() => { void Stato.salva(%s); }" % AP); g.evaluate('() => { __fermo = false; __avanti(); }'); g.wait_for_function('() => window.__esito === false'); h.wait_for_function('() => window.__scrive || !window.__prima')
    for n in ('P0', 'P1', 'P2', 'P3', 'P4', 'P5', 'P6'):
        if SOLO and n not in SOLO: continue
        k, g, h = coppia(n in ('P1', 'P2'))
        if n == 'P3':
            h.evaluate("() => { const v = DB.salva; DB.salva = async l => { if (!window.__scrive && l.some(r => r.id === 'mia')) { window.__scrive = 1; await new Promise(k => { window.__libera = k; }); } return v.call(DB, l); }; void Stato.salva(%s); }" % AP); h.wait_for_function('() => window.__scrive')
            g.evaluate('() => __prova(true, false)'); g.wait_for_function('() => window.__esito === true', timeout=15000); attesa(lambda: h.evaluate('() => { window.__libera?.(); }'))   # con la cura può essersi già ricaricata da sola
            esito(n, 'la scrittura parte quando l’altra finestra non aspetta più (oltre 3 s)', k, g, h); continue
        if n == 'P6':
            # alla prossima apertura la lettura del disco aspetta: intanto l'altra finestra prova a cancellare
            h.add_init_script("{ const v = IDBFactory.prototype.open, E = ['onsuccess', 'onerror', 'onupgradeneeded', 'onblocked']; IDBFactory.prototype.open = function (...a) { if (!sessionStorage.lento) return v.apply(this, a); const q = { r: null, get result() { return this.r?.result; }, get transaction() { return this.r?.transaction; } }; window.__apri = () => { q.r = v.apply(this, a); for (const k of E) q.r[k] = e => q[k]?.(e); }; return q; }; }")
            h.evaluate("() => { sessionStorage.setItem('imc-scartati', '2'); sessionStorage.lento = 1; location.reload(); }"); h.wait_for_function('() => !!window.__apri'); h.evaluate("() => { delete sessionStorage.lento; }")
            g.evaluate('() => __prova(false, false)'); g.wait_for_function('() => window.__esito === false', timeout=15000); attesa(lambda: h.evaluate('() => { window.__apri?.(); }'))
            ok(attesa(lambda: h.wait_for_function("() => /2 modifiche non salvate/.test(document.querySelector('#avvisi')?.textContent || '')", timeout=15000)), 'P6 fermata mentre si apriva: l’avviso c’è lo stesso', h.evaluate("() => sessionStorage.getItem('imc-scartati')")); k.close(); continue
        if n == 'P5':
            # scrive davvero, ma questa finestra non lo saprà mai: la risposta del disco non torna
            h.evaluate("() => { const v = DB.salva; DB.salva = l => { void v.call(DB, l); return new Promise(() => 0); }; void Stato.salva(%s); }" % AP)
            g.evaluate('() => __prova(false, false)'); g.wait_for_function('() => window.__esito === false', timeout=15000); h.wait_for_function(NATA, timeout=15000)
            h.wait_for_function('() => performance.now() > 4000'); r = [h.evaluate("async () => (await DB.apri()).some(r => r.id === 'mia')"), h.evaluate("() => sessionStorage.getItem('imc-scartati')"), h.evaluate("() => /non salvat/.test(document.querySelector('#avvisi')?.textContent || '')")]
            ok(r == [True, None, False], 'P5 arrivata sul disco: nessun falso «non salvata»', r); k.close(); continue
        if n == 'P4':
            # prima la modifica in attesa della connessione al disco (qui: DB.salva che non finisce più), poi l'altra cancella e questa si ricarica
            h.evaluate("() => { DB.salva = () => new Promise(() => 0); void Stato.salva(%s); }" % AP)
            g.evaluate('() => __prova(true, false)'); g.wait_for_function('() => window.__esito === true', timeout=15000); esito(n, 'la pagina si ricarica con la scrittura ancora in coda', k, g, h); continue
        daparte(h, g)
        if n == 'P0':
            h.evaluate("async () => { const n = Date.now() + 600; while (window.__prima && Date.now() < n) await new Promise(r => requestAnimationFrame(r)); window.__libera?.(); }") if h.evaluate('() => !!window.__prima') else None
            esito(n, 'annullamento avvisato due volte, scrittura ancora in volo', k, g, h); continue
        g.evaluate('si => __prova(si, true)', n == 'P1'); g.wait_for_function('() => window.__letto')
        if n == 'P2': g.evaluate("() => new Promise(r => { const f = performance.now() + 2700, q = () => performance.now() > f ? r() : requestAnimationFrame(q); q(); })")
        h.evaluate('() => { __libera(); }'); g.evaluate("async () => { const n = Date.now() + 400; while (Date.now() < n) await new Promise(r => requestAnimationFrame(r)); }"); g.evaluate('() => { __fermo = false; __avanti(); }'); g.wait_for_function('() => window.__esito !== null')
        esito(n, 'il secondo tentativo parte mentre la si rimette sul disco' + (', e si annulla' if n == 'P2' else ''), k, g, h)
    b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
