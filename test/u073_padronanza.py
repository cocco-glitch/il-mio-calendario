"""U-073 A1 (allineamento): in Padronanza «Rifai il quiz» e «Inizia dalla più debole» passano dall'ingresso unico delle schede
(avviaQuizScheda): con le domande locali il quiz dell'app senza Google; con una scheda che esiste solo come quiz HTML su Drive
il quiz di Drive (prima QuizApp provava a estrarla e, senza Google, si fermava su un errore).
"""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, classico

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

DATI = """async () => {
  await caricaMotoreStudio();
  window.__login = 0; Drive.login = () => { window.__login++; };
  const mc = (id, sk, et) => Stato.salva({ id, type: 'memoria', updatedAt: 0, er: 'con:' + et.toLowerCase(), sk, etichetta: et, d: 5, s: 2, due: '2026-11-20', ultimo: '2026-11-10', n: 1, lapsi: 0,
    ver: [['2026-11-10', 1, 3, 0]] }, true);
  mc('mc-u073-drive', 'C-1.1.1-1', 'Isotopi'); mc('mc-u073-banca', 'C-3.1.1-1', 'Coefficienti');
  const el = document.createElement('section'); el.id = 'pad-u073'; document.querySelector('.pagina').prepend(el); PadronanzaUI.riempi(el);
}"""
DIAG = "() => [...document.querySelectorAll('dialog[open]')].map(d => (d.className || '') + ':' + d.textContent.slice(0, 90))"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome'))
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.set_default_timeout(8000); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("!!trovaScheda('C-3.1.1-1') && !!trovaScheda('C-1.1.1-1')")
    pg.evaluate(DATI)
    pad = pg.locator('#pad-u073')
    ok(pad.locator('details.pad-scheda').count() == 2, 'due schede in Padronanza')

    # 1. scheda solo su Drive: «Rifai il quiz» → quiz HTML di Drive (si chiede Google), niente errore nel quiz dell'app
    d = pad.locator('details.pad-scheda', has_text='1.1.1'); d.locator('summary').click()
    d.get_by_role('button', name='Rifai il quiz').click()
    try: pg.wait_for_function('window.__login > 0', timeout=5000)
    except Exception: print('  DIAG', pg.evaluate(DIAG))
    ok(pg.evaluate('window.__login') == 1, 'scheda solo su Drive: si passa al quiz di Drive (accesso a Google)')
    ok(pg.locator('dialog.visore[open]').count() == 0, 'nessun quiz dell\'app fermo su «accedi a Google per estrarla»')

    # 2. scheda nella banca: quiz dell'app, nessuna richiesta in più
    d = pad.locator('details.pad-scheda', has_text='3.1.1'); d.locator('summary').click()
    d.get_by_role('button', name='Rifai il quiz').click()
    try: pg.wait_for_selector('dialog.visore[open] .qz-app button', timeout=8000)
    except Exception: pass
    ok(pg.locator('dialog.visore[open] .qz-app button').count() >= 1, 'scheda in banca: quiz dell\'app')
    ok(pg.evaluate('window.__login') == 1 and pg.locator('dialog.visore[open] iframe').count() == 0, 'senza Google (nessuna richiesta in più) e senza quiz HTML')

    ok(not pagina_err, 'nessun errore di pagina %s' % pagina_err[:2])
    b.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
