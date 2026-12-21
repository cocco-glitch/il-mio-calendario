"""Pillola della generazione (21/12/2026, ruolo C, voce assegnata da B). «Prepara la giornata» → «Genera»: il foglio mostra l'anello
(caricatore a passi). Se lo si chiude a generazione avviata, la coda continua da sola e compare la pillola «Coda in corso». Toccarla
deve riaprire lo stesso foglio con l'anello, non la schermata della coda («Genera nella coda», scelta di piano e libro): prima
pillolaCoda chiamava apri() senza le opzioni dell'apertura (07-codaquizui.ts). Senza un'apertura precedente la pillola apre la coda
come prima (allineamento_0751).
Servizi simulati: gli stessi di genera_giornata.py (IA.chiedi → mockCervello, Drive.scaricaBlob, creaPianoDaFileConId), con 700 ms
di latenza per chiamata: la generazione è ancora in corso quando si chiude il foglio. Rete esterna bloccata. Chromium 360 px."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attesa, FERMO
from mock_cervello import MOCK_CERVELLO

QUI = os.path.dirname(os.path.abspath(__file__))
# stesse costanti di genera_giornata.py (piano di 12 argomenti, apertura, lettura dell'HUD): solo le definizioni, senza eseguire il test
src = open(os.path.join(QUI, 'genera_giornata.py'), encoding='utf-8').read()
exec(src[src.index('INDICE = '):src.index('SEL = ')])
exec(src[src.index('HUD = '):src.index('FUORI = ')])
root = os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
LENTO = "() => { const c = IA.chiedi; IA.chiedi = async (...a) => { await new Promise(z => setTimeout(z, 700)); return c(...a); }; }"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.add_init_script(MOCK_CERVELLO)
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))")
    r = pg.evaluate(CREA)
    ok('id' in r, 'piano AI di prova (%s)' % r)
    pg.evaluate(LENTO)
    pg.evaluate(APRI, r['id']); pg.wait_for_selector('.piano-testa', timeout=20000)
    pg.evaluate("document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    pg.get_by_role('button', name='Prepara la giornata').click()
    pg.wait_for_selector('[data-giornata-piede] button:has-text("Genera")', timeout=20000)
    pg.locator('[data-giornata-piede] button', has_text='Genera').click()
    pg.wait_for_selector('[data-avanzamento]:not([hidden]) svg.anello', timeout=30000)
    ok(pg.evaluate(HUD) and not pg.evaluate(HUD)['fatto'], 'Genera: l\'anello, generazione in corso')

    # «Chiudi» a generazione avviata: la coda continua da sola e lo dice la pillola
    pg.locator('.foglio-testa button', has_text='Chiudi').click()
    pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    pill = pg.locator('[data-coda-sottofondo]')
    ok(attesa(lambda: pill.wait_for(timeout=15000)), 'chiuso il foglio, la pillola «Coda in corso» (%s)' % (pill.inner_text() if pill.count() else ''))
    pg.wait_for_function(FERMO)
    pg.evaluate("() => { window.__pill = document.querySelector('[data-coda-sottofondo]'); }")   # per il tocco «a fine corsa» qui sotto
    pill.click()
    ok(attesa(lambda: pg.wait_for_selector('[data-avanzamento]:not([hidden]) svg.anello', timeout=15000)), 'tocco sulla pillola: torna l\'anello')
    h = pg.evaluate(HUD)
    ok(h and len(h['fasi']) >= 4 and h['anello'], 'stesso caricatore a passi: fasi e conteggio (%s)' % (h and {k: h[k] for k in ('anello', 'fasi')}))
    ok(pg.get_by_role('button', name='Genera nella coda').count() == 0 and pg.locator('.foglio [data-unita-piano]:visible').count() == 0,
       'non la schermata della coda: niente «Genera nella coda» né scelta delle unità')
    ok(pg.locator('.foglio-testa').filter(has_text='Prepara la giornata').count() == 1, 'stesso titolo, «Prepara la giornata»')
    ok(pg.locator('[data-coda-sottofondo]').count() == 0, 'la pillola sparisce mentre il foglio è aperto')
    ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), 'a 360 px niente scorrimento laterale')
    pg.wait_for_function(FERMO); pg.screenshot(path=os.path.join(QUI, 'pillola-anello-360.png'))
    fine = attesa(lambda: pg.wait_for_function("() => document.querySelector('[data-avanzamento]')?.classList.contains('fatto')", timeout=180000))
    ok(fine, 'la corsa arriva in fondo nel foglio riaperto (%s)' % ((pg.evaluate(HUD) or {}).get('msg')))
    # B (21/12): a generazione finita il tocco sulla pillola apre il risultato, non l'anello in corsa. A coda finita la pillola sparisce
    # (allineamento_0751): qui un tocco arrivato proprio alla fine, sulla stessa pillola, con il foglio chiuso
    pg.locator('.foglio-testa button', has_text='Chiudi').click(); pg.wait_for_selector('[data-coda-aperta]', state='detached', timeout=10000)
    ok(pg.locator('[data-coda-sottofondo]').count() == 0, 'a corsa finita nessuna pillola a schermo')
    pg.evaluate("() => window.__pill.click()")
    ok(attesa(lambda: pg.wait_for_selector('[data-avanzamento].fatto:not([hidden])', timeout=15000)), 'tocco a fine corsa: si apre il risultato')
    h = pg.evaluate(HUD)
    ok(h and h['fatto'] and h['msg'].startswith('Pronti') and h['stati'][-1] == 'ora', 'il risultato, non l\'anello in corsa: «Pronti», fase finale (%s)' % (h and h['msg']))
    ok(pg.locator('[data-coda-sottofondo]').count() == 0, 'nessuna pillola nuova')
    b.close()
srv.shutdown()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK')
raise SystemExit(1 if err else 0)
