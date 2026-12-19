# Test: corsi propri (materie qualsiasi), errori, timer, statistiche, esami, trascinamento.
import os, sys, http.server, threading, functools
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'   # Windows: con HTTP/1.0 la chiusura del socket a volte tronca app.js (ERR_CONNECTION_RESET)
srv, _ = servi(RADICE)
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
URL = ruolo_url(URL, 'owner')  # K-12: proprietario locale esplicito (senza ?ruolo=owner la prova locale gira come utente qualunque)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome', color_scheme='dark', has_touch=True)
    classico(ctx)   # D3 parte 2: prova l'aspetto classico (piloti accesi di predefinito)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.clock.install(time='2026-11-12T09:00:00+01:00')
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("Studio.pkStep().length >= 3")
    # --- corso proprio
    pg.click('.tabbar >> text=Studio'); pg.click('.studio-altro'); pg.click('.tendina-menu >> text=+ Nuovo corso')
    pg.wait_for_timeout(150); pg.fill('.foglio .titolo-grande', 'Inglese B2')
    pg.fill('.foglio input[placeholder^="+ Materia"]', 'Grammatica'); pg.press('.foglio input[placeholder^="+ Materia"]', 'Enter')
    pg.fill('.foglio input[placeholder^="+ Materia"]', 'Ascolto'); pg.press('.foglio input[placeholder^="+ Materia"]', 'Enter')
    pg.click('.foglio-testa >> text=Salva'); pg.wait_for_selector('.foglio', state='detached')
    pk = pg.evaluate("Studio.pkStep().find(p => p.proprio)")
    ok(pk and pk['titolo'] == 'Inglese B2' and [m['nome'] for m in pk['materie']] == ['Grammatica', 'Ascolto'], 'corso proprio con 2 materie nuove: %s' % (pk and [(m['m'], m['nome']) for m in pk['materie']]))
    codice = pk['materie'][0]['m']
    pg.click('text=+ Aggiungi argomento'); pg.fill('.foglio .titolo-grande', 'Condizionali'); pg.fill('.foglio input[type=date]', '2026-11-14'); pg.click('.foglio-testa >> text=Salva')
    pg.wait_for_selector('.blocchi'); pg.click('text=+ Aggiungi scheda'); pg.fill('.foglio .titolo-grande', 'Esercizi condizionali'); pg.fill('.foglio input[placeholder^="es. 12"]', '40-45'); pg.click('.foglio-testa >> text=Salva')
    pg.wait_for_selector('.voce-lista.task'); pg.screenshot(path='test/40-corso.png', full_page=True)
    k = codice + '1.1'
    ok(pg.evaluate("Studio.trovaSotto('%s') && Studio.numeri(Studio.schedeDi(Studio.trovaSotto('%s').sub)).pagP.size" % (k, k)) == 6, 'argomento con scheda e 6 pagine')
    v = pg.evaluate("Studio.vociDelGiorno(daYmd('2026-11-14')).map(x => Studio.etichetta(x.v.k))")
    ok(any(x.startswith('Gra 1.1') for x in v), 'argomento del corso nel calendario del 14/11: %s' % v)
    ok(pg.evaluate("coloreMateria('%s') !== coloreMateria('C')" % codice), 'colore proprio per la nuova materia')
    # --- errori
    sid = pg.evaluate("Studio.schedeDi(Studio.trovaSotto('%s').sub)[0].id" % k)
    pg.evaluate("Studio.segna('%s', { fatta: true, punteggio: 55 }); Studio.segna('C-2.2.1-1', { fatta: true, punteggio: 90 }); Studio.segna('B-2.2.2-1', { fatta: true, daRifare: true })" % sid)
    ok(pg.evaluate("tutteLeSchede().filter(x => daRifare(x.s.id)).length") == 2, 'registro errori: punteggio < 70% e segnate a mano')
    pg.evaluate('UI.studioSub = null; disegna()'); pg.click('.segmenti >> text=Ripassa'); pg.wait_for_selector('[data-sez=errori] .card-titolo')   # 19/12: «Da rifare» in fondo a Ripassa; pg.screenshot(path='test/41-errori.png')
    pg.evaluate("Studio.segna('%s', { punteggio: 85 })" % sid)
    ok(pg.evaluate("tutteLeSchede().filter(x => daRifare(x.s.id)).length") == 1, 'rifatta con 85%: esce dal registro')
    # --- timer
    # D19 (allineamento B): blocco e pausa del timer vengono dal profilo di studio (pausa ogni 30′ → 30 + 5), non più da un 25+5 a parte
    pg.evaluate("localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 30 }))")
    pg.evaluate("Timer.avvia({ m: 'C', k: 'C2.3', titolo: 'Chi 2.3' })"); pg.wait_for_selector('#timer-barra')
    ok('30:00' in pg.inner_text('#timer-barra') or '29:5' in pg.inner_text('#timer-barra'), 'barra del timer: ' + pg.inner_text('#timer-barra'))
    pg.clock.run_for(30 * 60 * 1000 + 2000); pg.wait_for_timeout(200)
    ok(pg.evaluate("Stato.tutti('sessione').reduce((t, s) => t + s.minuti, 0)") == 30 and 'Pausa' in pg.inner_text('#timer-barra'), 'sessione di 30 min registrata, poi pausa')
    pg.clock.run_for(5 * 60 * 1000 + 2000); pg.wait_for_timeout(200)
    ok(pg.locator('#timer-barra').count() == 0, 'fine pausa: timer chiuso')
    pg.evaluate("Timer.avvia({ m: 'B', titolo: 'Bio' })"); pg.clock.run_for(10 * 60 * 1000); pg.evaluate("Timer.ferma()")
    ok(pg.evaluate("Stato.tutti('sessione').filter(s => s.m === 'B')[0].minuti") == 10, 'fermato a 10 minuti: registrati 10')
    # --- statistiche
    pg.click('.tabbar >> text=Studio'); pg.click('.segmenti >> text=Progressi'); pg.wait_for_selector('.grafico')   # 19/12: Statistiche è la vista Progressi, senza seconda fila
    ok('40 min' in pg.inner_text('.pagina'), 'statistiche: 40 min di studio (30 + 10)')
    pg.screenshot(path='test/42-statistiche.png', full_page=True)
    # --- esami
    pg.click('[data-sez=esami] >> text=Aggiungi esame o appello');   # 19/12: «Esami e simulazioni» in cima a Progressi
    pg.fill('.foglio .titolo-grande', 'Primo appello'); pg.fill('.foglio input[type=date]', '2026-12-10'); pg.click('.foglio-testa >> text=Salva')
    pg.click('.tabbar >> text=Oggi'); pg.wait_for_timeout(1100); txt = pg.inner_text('.pagina')
    es = pg.locator('.og-tessera').first   # 19/12: l'esame più vicino è la prima tessera; il nome nell'etichetta accessibile
    ok('28 gg' in txt and 'Primo appello' in (es.get_attribute('aria-label') or '') and 'fra 28 giorni' in (es.get_attribute('aria-label') or ''), 'Oggi: conto alla rovescia 28 giorni (%r)' % es.get_attribute('aria-label'))
    ok(any('Primo appello' in x for x in pg.evaluate("Studio.vociDelGiorno(daYmd('2026-12-10')).map(x => x.v.t)")), 'esame nel calendario')
    pg.screenshot(path='test/43-oggi.png', full_page=True)
    # --- trascinamento (mouse) nella vista Giorno
    pg.evaluate("Stato.salva({id:'drag1',type:'evento',updatedAt:0,titolo:'Da spostare',inizio:'2026-11-12T10:00',fine:'2026-11-12T11:00',tuttoIlGiorno:false})")
    pg.evaluate("vai('cal', 'giorno', daYmd('2026-11-12'))"); pg.wait_for_selector('.gr-ev')
    ev = pg.locator('.gr-ev', has_text='Da spostare'); bb = ev.bounding_box()
    pg.mouse.move(bb['x'] + 20, bb['y'] + 10); pg.mouse.down(); pg.mouse.move(bb['x'] + 20, bb['y'] + 10 + 52 * 1.5, steps=6); pg.mouse.up(); pg.wait_for_timeout(200)
    ok(pg.evaluate("[Stato.prendi('drag1').inizio, Stato.prendi('drag1').fine]") == ['2026-11-12T11:30', '2026-11-12T12:30'], 'trascinato di 1h30: %s' % pg.evaluate("[Stato.prendi('drag1').inizio, Stato.prendi('drag1').fine]"))
    ok(pg.locator('.foglio').count() == 0, 'dopo il trascinamento non si apre l\'editor')
    ev = pg.locator('.gr-ev', has_text='Da spostare'); bb = ev.bounding_box()
    pg.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] - 3); pg.mouse.down(); pg.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] - 3 + 26, steps=4); pg.mouse.up(); pg.wait_for_timeout(200)
    ok(pg.evaluate("Stato.prendi('drag1').fine") == '2026-11-12T13:00', 'ridimensionato: fine alle 13:00 (%s)' % pg.evaluate("Stato.prendi('drag1').fine"))
    ev = pg.locator('.gr-ev', has_text='Da spostare'); ev.click(); ok(pg.locator('.foglio').count() == 1, 'un tocco semplice apre ancora l\'editor')
    b.close()
print('ERRORI:' if err else 'TUTTO OK', *err, sep='\n'); sys.exit(1 if err else 0)
