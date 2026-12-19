"""D5.6 pilota di Statistiche e Progressi: spento = pagina com'era; acceso = 3 tessere in alto (giorni di fila, confronto con
i 7 giorni prima, schede fatte), colonna di oggi accesa, approfondimenti piegati che si aprono, materie aperte; stato vuoto
senza il grafico grigio; «?» spiega le sezioni piegate. Errori resta com'era (già sotto soglia)."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('ok  ' if c else 'KO  ') + m)
    if not c: err.append(m)
STAT = "() => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioSub = null; UI.studioVista = 'statistiche'; vai('studio'); }"
# 5 giorni di fila fino a oggi (225 min) e 3 giorni nella settimana prima (255 min): ↓ 12%
SESSIONI = "() => [0,1,2,3,4,8,9,11].forEach((n, i) => Stato.salva({ id: 'ses-pp-' + i, type: 'sessione', updatedAt: 0, data: ymd(piuGiorni(oggi(), -n)), inizio: '09:00', minuti: 25 + 10 * i, m: ['C','B','F'][i % 3] }, true))"
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = classico(b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT'))
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
    url = ruolo_url(url, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
    pronto = "() => typeof Stato !== 'undefined' && !!document.querySelector('.tabbar')"
    pg.goto(url); pg.wait_for_function(pronto)
    pg.evaluate(STAT); pg.wait_for_timeout(600)
    titoli = pg.locator('main h2.card-titolo').all_inner_texts()
    ok(pg.locator('.og-tessera, .pr-piega').count() == 0 and len(titoli) >= 4, 'senza interruttore la pagina resta com\'era (%d riquadri)' % len(titoli))
    ok(pg.locator('.grafico').is_visible(), 'spento: il grafico c\'è anche vuoto, come prima')

    pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ pilota: true }))")
    pg.goto(url); pg.wait_for_function(pronto); pg.wait_for_timeout(300)
    pg.evaluate(STAT); pg.wait_for_selector('.pr-riepilogo'); pg.wait_for_timeout(200)
    t = [x.replace('\n', ' ').strip() for x in pg.locator('.pr-riepilogo .og-tessera').all_inner_texts()]
    ok(len(t) == 2 and t[0] == '0 giorni di fila' and t[1].endswith('schede fatte'), 'vuoto: 2 tessere senza numeri inventati, la serie vera (0) detta a parole; senza i 7 giorni prima niente tessera «—» (19/12, unslop) (%s)' % t)   # 15/12 redesign 15
    ok(pg.locator('.grafico').count() == 1 and not pg.locator('.grafico').is_visible() and pg.locator('.pr-tempo').inner_text().find('timer') > 0, 'vuoto: niente grafico grigio, resta l\'invito al timer')
    pg.evaluate(SESSIONI); pg.evaluate(STAT); pg.wait_for_selector('.pr-riepilogo'); pg.wait_for_timeout(200)
    t = [x.replace('\n', ' ').strip() for x in pg.locator('.pr-riepilogo .og-tessera').all_inner_texts()]
    ok(t[0] == '5 giorni di fila', 'giorni di fila contati fino a oggi (%s)' % t[0])
    ok(t[1] == '↓ 12% sui 7 giorni prima', 'confronto con i 7 giorni prima (%s)' % t[1])
    ok(pg.locator('.grafico').is_visible() and pg.locator('.grafico .colonna').last.get_attribute('class').find('pr-oggi') >= 0, 'la colonna di oggi è segnata nel grafico')
    piegati = [s.strip() for s in pg.locator('.pr-piega > summary').all_inner_texts()]
    ok('Punti deboli per tipo di domanda' in piegati and not any(pg.locator('.pr-piega').evaluate_all('l => l.map(d => d.open)')), 'approfondimenti piegati (%s)' % piegati)
    ok(pg.locator('.pr-materia').count() >= 1 and pg.locator('.pr-materia').first.is_visible(), 'le materie restano aperte (%d)' % pg.locator('.pr-materia').count())
    d = pg.locator('.pr-piega', has_text='Punti deboli'); d.locator('summary').click(); pg.wait_for_timeout(150)
    ok(d.evaluate('d => d.open') and 'Si riempie da sola' in d.inner_text() and d.locator('h2.card-titolo').is_hidden(), 'toccare il titolo apre il riquadro, senza titolo doppio')
    pg.evaluate(STAT); pg.wait_for_selector('.pr-riepilogo'); pg.wait_for_timeout(150)
    ok(pg.locator('.pr-piega', has_text='Punti deboli').evaluate('d => d.open'), 'il riquadro aperto resta aperto ai ridisegni')
    sw = "(() => { const e = document.querySelector('main'); return e.scrollWidth > e.clientWidth + 1; })()"
    ok(not pg.evaluate(sw), 'a 360 px la pagina non scorre di lato')
    pg.locator('.pr-riepilogo .og-tessera').nth(2).click(); pg.wait_for_timeout(600)
    y = pg.locator('.pr-materia').first.bounding_box()['y']
    ok(0 <= y < 300, 'la tessera «schede fatte» porta alle materie (y=%d)' % y)
    pg.evaluate("() => { UI.studioVista = 'errori'; vai('studio'); }"); pg.wait_for_timeout(300)
    ok(pg.locator('.og-tessera, .pr-piega').count() == 0, 'Errori resta com\'era')
    pg.evaluate(STAT); pg.wait_for_selector('.pr-riepilogo'); pg.wait_for_timeout(200)
    pg.locator('.aiuti-btn').click(); pg.wait_for_selector('.aiuto')
    vist = []
    for _ in range(8):
        vist.append(pg.locator('.aiuto').get_attribute('data-aiuto')); bt = pg.locator('.aiuto .btn')
        if bt.inner_text() == 'Ho capito': bt.click(); break
        bt.click(); pg.wait_for_selector('.aiuto')
    ok('progpiega' in vist, '«?» in Statistiche spiega le tessere e i riquadri piegati (%s)' % vist)
    ok(not errors, 'nessun errore di pagina: %s' % (errors or 'nessuno'))
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else '%d FALLITI' % len(err))
