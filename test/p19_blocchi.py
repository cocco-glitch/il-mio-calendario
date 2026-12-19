"""P1-9 (audit 17/12): Appunti e Promemoria a blocchi da 50 con un solo «Mostra altri» (aBlocchi in 04-componenti.ts),
usato anche da carte del mazzo, Errori e domande in Cerca (prima 3 copie diverse, due delle quali ridisegnavano la schermata).
Partenza misurata (800 voci, CPU 4x, 360 px): Appunti 86–242 ms e 3.277 nodi, Promemoria 107–121 ms e 3.274 nodi.
- A: Appunti con 800 voci (griglia ed elenco): 50 voci disegnate, nodi della pagina sotto 700.
- B: «Mostra altri» aggiunge le 50 successive senza ridisegnare la pagina e porta il fuoco sulla 51ª.
- C: un ridisegno (dati cambiati) tiene le 100 già viste; una ricerca nuova riparte da 50; si arriva a tutte le 800.
- D: Promemoria (Inbox e Da fare) con 800 voci: 50, poi 100 con «Mostra altri»; i titoli dei gruppi contano tutte le voci.
- E: Cerca › Domande: 8, poi «Mostra altre» porta alle 30 del tetto (prima pulsante testuale a parte)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MISURA = """(s) => { UI.scheda = s; const t = performance.now(); disegna(); const ms = performance.now() - t;
  const pag = document.querySelector('.pagina'); return { ms: Math.round(ms), nodi: pag ? pag.querySelectorAll('*').length : -1 }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_function('typeof Stato !== "undefined" && Stato.ver > 0')
    pg.evaluate("""() => { const l = [], n = Date.now();
      for (let i = 0; i < 800; i++) l.push({ id: 'ap-p19-' + i, type: 'appunto', titolo: 'Appunto P19 ' + i, testo: 'Riga del ' + i + '\\nDomanda ' + i + ' :: risposta', updatedAt: n - i * 1000 });
      for (let i = 0; i < 800; i++) l.push({ id: 'tk-p19-' + i, type: 'task', titolo: 'Promemoria P19 ' + i, priorita: 0, fatto: false, updatedAt: n - i * 1000 });
      for (let i = 0; i < 40; i++) l.push({ id: 'dom-p19-' + i, type: 'domanda', schedaId: 'sim:p19', titolo: 'Prova P19', q: 'Blocchiquiz numero ' + i, giusta: 'R', volte: 1, giuste: 0, ultima: '2026-12-01', esito: 'sbagliata', updatedAt: n });
      Stato.unisci(l); }""")
    VOCI_AP = "() => document.querySelectorAll('.pagina .nota-tessera:not(.mp-tessera), .pagina .voce-lista').length"

    # --- A: Appunti, griglia ed elenco ---
    for vista in ['griglia', 'elenco']:
        pg.evaluate("(v) => { UI.apVista = v; UI.apCerca = ''; }", vista)
        m = pg.evaluate(MISURA, 'appunti'); n = pg.evaluate(VOCI_AP)
        ok(n == 50 and m['nodi'] < 700, 'A: Appunti in %s con 800 voci = 50 disegnate (%d), %d nodi (erano 3.277), %d ms' % (vista, n, m['nodi'], m['ms']))
        bt = pg.locator('.pagina button.mostra-altri')
        ok(bt.count() == 1 and bt.inner_text() == 'Mostra altri 50 di 750', 'A: in %s il pulsante dice «%s»' % (vista, bt.inner_text() if bt.count() else '—'))

    # --- B: Mostra altri senza ridisegno, fuoco sulla 51ª ---
    pg.evaluate("() => { window.__pag = document.querySelector('.pagina'); }")
    if pg.locator('.pagina button.mostra-altri').count(): pg.locator('.pagina button.mostra-altri').click()
    bb = pg.evaluate("""() => { const v = Array.from(document.querySelectorAll('.pagina .voce-lista'));
      return { n: v.length, stessa: document.querySelector('.pagina') === window.__pag, fuoco: document.activeElement === v[50] || v[50]?.contains(document.activeElement),
        testo: document.querySelector('.pagina button.mostra-altri')?.textContent }; }""")
    ok(bb['n'] == 100 and bb['stessa'], 'B: «Mostra altri» aggiunge 50 voci (%d) senza ridisegnare la pagina (%s)' % (bb['n'], bb['stessa']))
    ok(bb['fuoco'], 'B: il fuoco va sulla prima voce nuova (51ª)')
    ok(bb['testo'] == 'Mostra altri 50 di 700', 'B: il pulsante si aggiorna («%s»)' % bb['testo'])

    # --- C: ridisegno, ricerca, fino in fondo ---
    pg.evaluate("() => { window.__pag = document.querySelector('.pagina'); Stato.salva({ id: 'tk-p19-extra', type: 'task', titolo: 'altro dato', priorita: 0, fatto: false, updatedAt: 0 }); }")
    pg.wait_for_function("() => document.querySelector('.pagina') && document.querySelector('.pagina') !== window.__pag")   # ridisegno avvenuto
    c1 = pg.evaluate(VOCI_AP)
    ok(c1 == 100, 'C: dopo un ridisegno restano le 100 già viste (%d)' % c1)
    pg.evaluate("() => { UI.apCerca = 'appunto p19'; disegna(); }")
    c2 = pg.evaluate(VOCI_AP)
    ok(c2 == 50, 'C: una ricerca nuova riparte da 50 (%d)' % c2)
    for _ in range(20):
        bt = pg.locator('.pagina button.mostra-altri')
        if not bt.count(): break
        bt.click()
    c3 = pg.evaluate(VOCI_AP)
    ok(c3 == 800 and pg.locator('.pagina button.mostra-altri').count() == 0, 'C: si arriva a tutte le 800, poi il pulsante sparisce (%d)' % c3)
    pg.evaluate("() => { UI.apCerca = ''; }")

    # --- D: Promemoria ---
    for filtro in ['inbox', 'dafare']:
        pg.evaluate("(f) => { UI.filtroTask = f; }", filtro)
        m = pg.evaluate(MISURA, 'task')
        d = pg.evaluate("""() => ({ n: document.querySelectorAll('.pagina .voce-lista.task').length,
          tit: Array.from(document.querySelectorAll('.pagina h2.card-titolo'), x => x.textContent) })""")
        ok(d['n'] == 50 and m['nodi'] < 700, 'D: Promemoria «%s» con 800 voci = 50 disegnate (%d), %d nodi (erano 3.274), %d ms' % (filtro, d['n'], m['nodi'], m['ms']))
        ok(any(t.endswith('· 801') for t in d['tit']), 'D: il titolo del gruppo conta tutte le voci (%s)' % d['tit'])
    if pg.locator('.pagina button.mostra-altri').count(): pg.locator('.pagina button.mostra-altri').click()
    n2 = pg.evaluate("() => document.querySelectorAll('.pagina .voce-lista.task').length")
    ok(n2 == 100, 'D: «Mostra altri» nei promemoria porta a 100 (%d)' % n2)
    fz = pg.evaluate("() => { const r = document.querySelectorAll('.pagina .voce-lista.task')[50]; return !!r && r.contains(document.activeElement) && document.activeElement !== document.body; }")
    ok(fz, 'D: il fuoco va dentro la 51ª riga (una riga-promemoria non è focalizzabile: va al suo primo pulsante)')

    # --- E: Cerca › Domande ---
    pg.evaluate("() => { UI.q = 'blocchiquiz'; vai('cerca'); }")
    pg.wait_for_selector('[data-cerca-domande]', timeout=15000)
    e1 = pg.evaluate("() => document.querySelectorAll('[data-cerca-domande] .voce-lista').length")
    bt = pg.locator('[data-cerca-domande] button.mostra-altri')
    ok(e1 == 8 and bt.count() == 1, 'E: Cerca › Domande mostra 8 domande (%d) e «%s»' % (e1, bt.inner_text() if bt.count() else '—'))
    if bt.count(): bt.click()
    e2 = pg.evaluate("() => document.querySelectorAll('[data-cerca-domande] .voce-lista').length")
    ok(e2 == 30 and pg.locator('[data-cerca-domande] button.mostra-altri').count() == 0, 'E: «Mostra altre» porta alle 30 del tetto (%d)' % e2)

    ok(not perr, 'nessun errore di pagina %s' % perr[:2])
    b.close()

srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
raise SystemExit(1 if err else 0)
