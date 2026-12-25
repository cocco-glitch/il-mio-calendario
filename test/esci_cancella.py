"""25/12/2026 (6g.1.ab): «Esci e cancella» non butta via ciò che cambia mentre esce, e aspetta la sincronizzazione già partita. 360 px, Drive finto, dati inventati.
- X1 una sincronizzazione è già in corso: si aspetta che finisca, poi si esce; prima diceva «Drive non raggiungibile» con Drive che rispondeva;
- X2 una modifica fatta mentre la domanda è aperta (o durante la copia dei PDF) arriva su Drive prima di cancellare; X3 se in quel momento la rete cade non si cancella niente;
- X5 lo stesso mentre i PDF si copiano, e il libro sa della sua copia;
- X4 senza rete «Da Drive» dice che manca la connessione, non «Accedi a Google»; con la rete e senza accesso resta la richiesta di accedere.
Uso: python3 test/esci_cancella.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, dato=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → %s' % (dato,)))
    if not c: err.append(m)
SALVA = "async id => { await Stato.salva({ id, type: 'task', updatedAt: 0, titolo: id }); await Stato.scritto(); }"
# l'uscita ricarica la pagina: la si ferma per leggere com'è finita
SPIA = "() => { window.__via = 0; window.__avvisi = []; const v = Privacy.svuotaAccount; Privacy.svuotaAccount = async (...a) => { window.__via++; return 0; }; Drive.logout = () => { throw new Error('fine'); }; const a = window.avviso; new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => __avvisi.push(n.textContent || '')))).observe(document.body, { childList: true, subtree: true }); }"
ESCI = "() => { window.__fine = 0; Privacy.esci(true).catch(() => 0).finally(() => { window.__fine = 1; }); }"

with sync_playwright() as p:
    b = p.chromium.launch()
    def app():
        d = Drive(); pg = dispositivo(b, BASE, d); pg.set_viewport_size({'width': 360, 'height': 780}); pg.evaluate("() => Drive.sincronizza(true)"); pg.wait_for_function("() => Drive.stato.sync === 'ok'"); pg.evaluate("async () => { await caricaChunk('proteggi.js', () => typeof Proteggi !== 'undefined'); }"); pg.evaluate(SPIA); return d, pg
    male = lambda pg: [x for x in pg.evaluate('() => __avvisi') if 'Drive non raggiungibile' in x]

    # X1
    d, pg = app(); pg.evaluate("() => { const v = window.fetch; window.__lento = 700; window.fetch = async (...a) => { if (String(a[0]).includes('googleapis')) await new Promise(r => setTimeout(r, __lento)); return v(...a); }; }")
    pg.evaluate(SALVA, 'prima'); pg.evaluate("() => { void Drive.sincronizza(false); }"); pg.wait_for_function("() => Drive.stato.sync === 'incorso'"); pg.evaluate(SALVA, 'durante'); pg.evaluate(ESCI); pg.wait_for_function('() => __fine === 1', timeout=60000)
    ok(pg.evaluate('() => __via') == 1 and not male(pg), 'X1 sincronizzazione già partita: si aspetta e poi si esce', [pg.evaluate('() => __via'), male(pg)]); ok({'prima', 'durante'} <= set(d.record()), 'X1 le modifiche fatte prima e durante sono su Drive', sorted(d.record())); pg.context.close()

    # X2, X3
    for rete in (True, False):
        d, pg = app(); pg.evaluate("() => localStorage.setItem('imc-allegati-attesa', '[{}]')"); pg.evaluate(ESCI); t = pg.locator('.dialogo button', has_text='Esci e cancellale'); t.wait_for(); pg.evaluate(SALVA, 'tardi')
        if not rete: pg.evaluate("() => { window.__senzaRete = true; }")
        t.click(); pg.wait_for_function('() => __fine === 1', timeout=60000); v = pg.evaluate('() => __via')
        if rete: ok(v == 1 and 'tardi' in d.record(), 'X2 modifica fatta con la domanda aperta: su Drive prima di cancellare', [v, sorted(d.record())])
        else: ok(v == 0 and male(pg) and pg.evaluate("() => !!Stato.prendi('tardi')"), 'X3 la rete cade in quel momento: non si cancella niente, e si dice', [v, male(pg)])
        pg.context.close()

    # X5: la modifica arriva mentre i PDF si copiano su Drive (la copia finta aspetta e poi scrive il suo id nel libro, come quella vera)
    d, pg = app(); pg.evaluate("""async () => { const h = 'a'.repeat(64); await Stato.salva({ id: 'lib-x', type: 'libro', updatedAt: 0, nome: 'Dispensa', materia: 'Storia', fonte: 'auto', mappa: null, pdf: [{ nome: 'Dispensa.pdf', id: 'locale-' + h, versione: h, pagine: 3 }] }); await Stato.scritto();
      await Drive.sincronizza(false); await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); CopiaPdf.copiaTutti = async () => { window.__copia = 1; await new Promise(r => { window.__via2 = r; }); const l = Stato.prendi('lib-x'); l.pdf[0].drive = 'copia-1'; await Stato.salva(l); return 0; }; }""")
    pg.evaluate(ESCI); pg.wait_for_function('() => window.__copia'); pg.evaluate(SALVA, 'tardi-copia'); pg.evaluate('() => __via2()'); pg.wait_for_function('() => __fine === 1', timeout=60000); r = d.record()
    ok(pg.evaluate('() => __via') == 1 and 'tardi-copia' in r, 'X5 modifica fatta mentre i PDF si copiano: su Drive prima di cancellare', sorted(r)); ok((r.get('lib-x') or {}).get('pdf', [{}])[0].get('drive') == 'copia-1', 'X5 anche il libro sa della sua copia su Drive', r.get('lib-x')); pg.context.close()

    # X4
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT'); ctx.route('**/*google*/**', lambda r: r.abort()); pg = ctx.new_page(); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { Drive.login = () => { window.__login = (window.__login || 0) + 1; }; }")
    ok(pg.evaluate('() => serveGoogle()') is True, 'X4 con la rete e senza accesso si chiede l’accesso'); pg.get_by_text('Accedi a Google, poi tocca di nuovo.').first.wait_for(); ctx.set_offline(True)
    r = pg.evaluate('() => [serveGoogle(), window.__login]'); t = pg.get_by_text('Connessione assente o instabile: riprova quando sei online.'); pg.wait_for_function("() => /Connessione assente|poi tocca di nuovo/.test(document.body.innerText)"); ok(r == [True, 1] and t.count() > 0, 'X4 senza rete: lo dice, e non apre l’accesso', r); ctx.close()
    b.close()
srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
