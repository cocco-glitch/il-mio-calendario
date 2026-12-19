"""U-092 (09/12), passo S: il ripasso degli appunti non aveva tetto giornaliero. Con 12 appunti di ieri o prima, «Ripassa»
ne proponeva 12 in un giorno (48 min) oltre ai ripassi degli step. Ora vale lo stesso tetto dei ripassi (`ripassoMinuti`,
4 min ad appunto): con 30 min ne entrano 7, prima i più vecchi; gli altri restano dovuti e Oggi dice quanti aspettano."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

G = '2026-11-20'
# 12 appunti di materie diverse, creati dal 1 al 12 novembre (in ordine sparso)
DATI = """(() => {
  const t = [['Cinematica', 'Il moto rettilineo uniforme ha velocità costante.'], ['Equilibrio chimico', 'La costante di equilibrio dipende dalla temperatura.'],
    ['Mitosi', 'La mitosi produce due cellule figlie identiche.'], ['Rivoluzione francese', 'Nel 1789 si riuniscono gli Stati generali.'],
    ['Domanda e offerta', 'Il prezzo di equilibrio eguaglia domanda e offerta.'], ['Farmacocinetica', 'L\\'emivita è il tempo per dimezzare la concentrazione.'],
    ['Memoria di lavoro', 'La memoria di lavoro trattiene poche unità alla volta.'], ['Ottica', 'La luce si rifrange passando da un mezzo all\\'altro.'],
    ['Acidi e basi', 'Un acido di Brønsted cede protoni.'], ['Genetica', 'Gli alleli dominanti si esprimono nell\\'eterozigote.'],
    ['Regressione', 'La retta dei minimi quadrati minimizza i residui.'], ['Termodinamica', 'L\\'energia interna è una funzione di stato.']];
  const giorni = [5, 1, 9, 3, 12, 7, 2, 11, 4, 10, 6, 8];
  t.forEach(([titolo, frase], i) => Stato.salva(Appunti.nuovo({ id: 'ap-u092-' + i, titolo, testo: '# ' + titolo + '\\n' + frase, creato: '2026-11-' + String(giorni[i]).padStart(2, '0') })));
})()"""
APP = "CodaRipasso.dovuti('%s').filter(e => e.sorgente === 'appunti').map(e => e.titolo.replace('🧠 ', ''))" % G

with sync_playwright() as p:
    b = p.chromium.launch()
    for nome, vp in (('telefono', {'width': 360, 'height': 780}), ('desktop', {'width': 1280, 'height': 800})):
        ctx = classico(b.new_context(bypass_csp=True, viewport=vp, locale='it-IT', timezone_id='Europe/Rome'))
        ctx.route('**/cdnjs.cloudflare.com/**', lambda r: r.abort())
        pg = ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.clock.install(time=G + 'T09:00:00+01:00')
        pg.goto(URL); pg.wait_for_selector('.tabbar')
        pg.evaluate(DATI); pg.wait_for_function("Appunti.appuntiDaRipassare().length >= 12")
        tutti = pg.evaluate("Appunti.appuntiDaRipassare().length")
        ok(tutti == 12, '%s: 12 appunti dovuti (%d)' % (nome, tutti))
        a = pg.evaluate(APP)
        ok(len(a) == 7, '%s: con 30 min al giorno entrano 7 appunti, non 12 (%d)' % (nome, len(a)))
        ok(a[:3] == ['Equilibrio chimico', 'Memoria di lavoro', 'Rivoluzione francese'], '%s: prima i più vecchi (%s)' % (nome, a[:3]))
        ok('Domanda e offerta' not in a, '%s: il più recente aspetta' % nome)
        # 19/12 (Oggi a 3 elementi): il riquadro «Ripassa» sta in Studio › Ripassa; in Oggi resta la tessera con il numero
        pg.evaluate("vaiStudio('carte')"); pg.wait_for_selector('.card.ripassa')
        t = pg.locator('.card.ripassa').inner_text()
        ok('+5 appunti nei prossimi giorni' in t, '%s: Studio › Ripassa dice quanti aspettano («+5 appunti nei prossimi giorni»)' % nome)
        ok(pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), '%s: niente scorrimento orizzontale' % nome)
        # tetto più alto → tutti; la riga sparisce
        pg.evaluate("(() => { const i = imp(); i.ripassoMinuti = 60; Stato.salva(i); })()")
        ok(len(pg.evaluate(APP)) == 12, '%s: con 60 min entrano tutti e 12' % nome)
        pg.evaluate("vai('oggi'); vaiStudio('carte')")
        try: pg.wait_for_function("!(document.querySelector('.card.ripassa')?.textContent || 'appunti nei prossimi').includes('appunti nei prossimi')", timeout=4000)
        except Exception: pass
        ok('appunti nei prossimi giorni' not in pg.locator('.card.ripassa').inner_text(), '%s: nessun appunto in attesa' % nome)
        # «Ripassa appunti» della vista Appunti resta sull'elenco intero (scelta esplicita dell'utente)
        ok(pg.evaluate("Appunti.appuntiDaRipassare().length") == 12, '%s: l\'elenco degli appunti da ripassare resta intero' % nome)
        ok(not errors, '%s: nessun errore di pagina (%s)' % (nome, errors[:2]))
        ctx.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
