"""U-104 (09/12), parte S: nel quiz con certezza (modo neuro) toccare una risposta prima della certezza mostra
«Prima dimmi quanto sei sicuro (1, 2 o 3).». L'avviso restava 4 s anche dopo aver scelto la certezza e risposto,
sopra la spiegazione (a 360 px copre il fondo dello schermo). Ora sparisce appena la certezza arriva."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, attendi_async, attesa

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].some(a => (a.dataset.testo || '').startsWith('Prima dimmi'))"

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 360, 'height': 800}); pg = ctx.new_page()
    for host in ['api.groq.com', 'generativelanguage.googleapis.com', 'api.xkiro.com', 'api.cohere.com', 'router.requesty.ai']:
        pg.route('https://' + host + '/**', lambda route: route.abort())
    pg.on('pageerror', lambda e: js.append(str(e)))
    pg.add_init_script("try { localStorage.setItem('imc-quiz-modo','neuro') } catch (e) {}")
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    # le schede del piano arrivano dopo la tabbar: si aspetta che trovaScheda le conosca (prima: rosso casuale 2/3)
    # 10/12: con attendi_async (wait_for_function con una funzione async non aspetta: la promessa conta come vera → CI 48639497501 rosso con 0)
    attendi_async(pg, """async () => { const B = await Banca.carica(3); return ['C', 'B', 'F'].every(m => Object.keys(B.schede).some(k => k[0] === m && trovaScheda(k))); }""", timeout=15000)
    n = pg.evaluate("""async () => { const B = await Banca.carica(3); let n = 0;
        for (const m of ['C', 'B', 'F']) { const id = Object.keys(B.schede).find(k => k[0] === m && trovaScheda(k) && B.domande.filter(d => d.sk === k).length >= 6); if (id) { Studio.segna(id, { fatta: true, data: '2026-11-20', punteggio: 70 }); n++; } }
        await caricaMotoreStudio(); return n; }""")
    ok(n == 3, 'tre schede segnate come studiate (%d)' % n)
    pg.evaluate("() => { window.__avv = []; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => n.dataset && window.__avv.push(n.dataset.testo)))).observe(document.getElementById('avvisi') || document.body, { childList: true, subtree: true }); }")
    pg.evaluate("ComponiQuiz.avvia({ tipo: 'cumulativo', materie: [], n: 3 })")
    try: pg.wait_for_selector('.qz-cert [data-cert]', timeout=15000)
    except Exception:
        print('AVVISI', pg.evaluate("() => window.__avv"), pg.evaluate("() => [typeof ComponiQuiz, location.hash]")); raise
    # 1) risposta prima della certezza → avviso
    pg.locator('.qz-opz-b').first.click()
    ok(attesa(lambda: pg.wait_for_function(AVV, timeout=3000)), 'risposta senza certezza: compare «Prima dimmi quanto sei sicuro»')
    # 2) certezza scelta → l'avviso sparisce subito (prima restava fino a 4 s)
    pg.click('.qz-cert [data-cert="2"]')
    pg.wait_for_function("() => document.querySelector('.qz-cert [data-cert=\"2\"]')?.getAttribute('aria-pressed') === 'true'")
    ok(not pg.evaluate(AVV), 'scelta la certezza, l\'avviso «Prima dimmi…» non resta sullo schermo')
    # 3) risposta data: la domanda si chiude (sparisce il passo di certezza) e l'avviso non torna
    pg.locator('.qz-opz-b').first.click()
    pg.wait_for_function("() => !document.querySelector('.qz-cert')", timeout=5000)
    ok(not pg.evaluate(AVV), 'risposta con certezza: nessun avviso «Prima dimmi…»')
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
