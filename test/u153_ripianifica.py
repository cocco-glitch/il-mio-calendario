# U-153 (R9): «Ripianifica» si propone solo se almeno uno step in ritardo trova posto prima della chiusura.
# A) 02/12: chiusura della teoria il 03/12, nessun giorno utile → niente pulsante in Oggi, in Studio › Piano e sul piano scelto;
#    il foglio aperto da altrove (tocco prolungato sull'esame) dice «Chiudi» e non annuncia «Spostati 0 step».
# B) 01/12: un solo giorno utile → il pulsante resta e «Conferma» sposta gli step che ci stanno.
# Orologio fisso: il risultato non dipende dalla data reale.
import os, http.server
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url
RADICE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')
http.server.SimpleHTTPRequestHandler.protocol_version = 'HTTP/1.1'
srv, _ = servi(RADICE)
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# copia del piano principale come piano generato: serve al pulsante «Ripianifica i ritardi di questo piano»
COPIA = """() => { const p = JSON.parse(JSON.stringify(Studio.pkPiano())); p.id = 'gen-u153'; p.titolo = 'Copia U-153';
  p.formato = 'pacchetto-studio'; p.tipo = 'piano'; p.aggiornato = '2026-11-01T00:00:00Z'; Studio.importa(p, false, true); }"""

def apri(pg, quando):
    pg.clock.install(time=quando)
    pg.goto(URL); pg.wait_for_selector('.tabbar'); pg.wait_for_function("!!Studio.pkPiano()")
    pg.evaluate(COPIA)

def vista(pg, dove, piano=None):
    # niente attese fisse: si tolgono indicatore e fogli, poi si aspetta l'indicatore ridisegnato
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, .visore, dialog, .indicatore-riga, .indicatore').forEach(x => x.remove())")
    if dove == 'oggi': pg.evaluate("vai('oggi')")
    else: pg.evaluate("UI.studioPiano = %s; vaiStudio('piano')" % ("'%s'" % piano if piano else 'null'))
    pg.wait_for_function("UI.scheda === '%s' && !!document.querySelector('.indicatore')" % dove)
    if piano: pg.wait_for_selector('.chip.attivo:has-text("Copia U-153")')

def foglio(pg):
    pg.evaluate("apriRipianifica()"); pg.wait_for_selector('.foglio')
    return pg.locator('.foglio-testa button').all_inner_texts()

with sync_playwright() as p:
    br = p.chromium.launch()
    # ---------- A: nessun posto ----------
    ctx = br.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    apri(pg, '2026-12-02T09:00:00+01:00')
    n = pg.evaluate("Ripianifica.inRitardo().length")
    ok(n > 0 and pg.evaluate("Ripianifica.giorniUtili(ymd(new Date())).length") == 0, 'A: %d step in ritardo e 0 giorni utili prima della chiusura' % n)
    ok(pg.evaluate("Ripianifica.proponi('presto').every(x => !x.a) && Ripianifica.proponi('leggeri').every(x => !x.a)"), 'A: nessuno step trova posto, in entrambi i modi')
    tutti = pg.evaluate("Studio.inRitardo().length")   # l'indicatore conta i ritardi di tutti i piani attivi (qui anche la copia)
    for dove in ('oggi', 'studio'):
        vista(pg, dove)
        ok(pg.locator('button.ripianifica').count() == 0, 'A %s: «Ripianifica» non proposto' % dove)
        ind = pg.locator('.indicatore.ritardo').first.inner_text() if pg.locator('.indicatore.ritardo').count() else ''
        ok(('In ritardo di %d step' % tutti) in ind and pg.locator('.ritardo-quali').count() == 1, 'A %s: restano «In ritardo di %d step» e «Quali»' % (dove, tutti))
    ok(pg.evaluate("Ripianifica.inRitardo(ymd(new Date()), Studio.pkPiani().find(p => p.id === 'gen-u153')).length") > 0, 'A: la copia generata ha step in ritardo')
    vista(pg, 'studio', 'gen-u153')
    ok(pg.locator('.chip.attivo', has_text='Copia U-153').count() == 1, 'A: piano scelto = copia generata')
    ok(pg.locator('button', has_text='Ripianifica i ritardi di questo piano').count() == 0, 'A piano scelto: «Ripianifica i ritardi di questo piano» non proposto')
    # il foglio resta raggiungibile dal tocco prolungato sull'esame: deve dire la verità
    vista(pg, 'oggi')
    t = foglio(pg)
    ok('Chiudi' in t and 'Conferma' not in t, 'A foglio: «Chiudi» al posto di «Conferma» (%s)' % t)
    ok('nessun posto' in pg.inner_text('.foglio'), 'A foglio: l\'anteprima spiega «nessun posto»')
    pg.locator('.foglio-testa button').last.click(); pg.wait_for_selector('.foglio', state='detached')   # il pulsante a destra della testata, qualunque sia la scritta
    ok(pg.locator('.foglio').count() == 0, 'A foglio: il pulsante della testata chiude il foglio')
    ok('Spostati' not in pg.locator('#avvisi').inner_text(), 'A foglio: nessun avviso «Spostati 0 step»')
    ok(pg.evaluate("Ripianifica.inRitardo().length") == n, 'A: niente spostato (%d in ritardo)' % n)
    pg.screenshot(path='test/u153-a.png')
    ctx.close()

    # ---------- B: posto per alcuni ----------
    ctx = br.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome')
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    apri(pg, '2026-12-01T09:00:00+01:00')
    n = pg.evaluate("Ripianifica.inRitardo().length")
    posti = pg.evaluate("Ripianifica.proponi('presto').filter(x => x.a).length")
    ok(n > posti > 0, 'B: %d in ritardo, %d trovano posto' % (n, posti))
    for dove in ('oggi', 'studio'):
        vista(pg, dove)
        ok(pg.locator('button.ripianifica').count() == 1, 'B %s: «Ripianifica» proposto' % dove)
    vista(pg, 'studio', 'gen-u153')
    ok(pg.locator('button', has_text='Ripianifica i ritardi di questo piano').count() == 1, 'B piano scelto: «Ripianifica i ritardi di questo piano» proposto')
    vista(pg, 'oggi')
    pg.locator('button.ripianifica').click(); pg.wait_for_selector('.foglio')
    t = pg.locator('.foglio-testa button').all_inner_texts()
    ok('Conferma' in t, 'B foglio: «Conferma» (%s)' % t)
    ok('nessun posto' in pg.inner_text('.foglio') and 'non trovano posto' in pg.inner_text('.foglio'), 'B foglio: segnala gli step senza posto')
    pg.click('.foglio button:has-text("Conferma")'); pg.wait_for_selector('#avvisi >> text=Spostati')
    ok(('Spostati %d step' % posti) in pg.locator('#avvisi').inner_text(), 'B: avviso «Spostati %d step»' % posti)
    ok(pg.evaluate("Ripianifica.inRitardo().length") == n - posti, 'B: restano in ritardo %d step' % (n - posti))
    ctx.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
