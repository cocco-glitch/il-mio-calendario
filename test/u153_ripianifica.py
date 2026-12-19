# U-153 (R9): «Ripianifica» si propone solo se almeno uno step in ritardo trova posto prima della chiusura.
# A) 02/12: chiusura della teoria il 03/12, nessun giorno utile → niente pulsante in Oggi, in Studio › Piano e sul piano scelto;
#    il foglio aperto da altrove (tocco prolungato sull'esame) dice «Chiudi» e non annuncia «Spostati 0 step».
# B) 01/12: un solo giorno utile → il pulsante resta e «Conferma» sposta gli step che ci stanno.
# Allineamento 1: la voce «Ripianifica i ritardi» del tocco prolungato sull'esame segue la stessa regola.
# Allineamento 2: la chiusura serale promette «potrai ripianificarlo» solo se dopo domani resta un giorno utile (C, 14/11).
# Orologio fisso: il risultato non dipende dalla data reale.
import os, http.server
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, classico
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
    # niente attese fisse: si tolgono indicatore, righello e fogli, poi si aspetta quello ridisegnato
    # (dal passo 3 del redesign il Piano mostra il righello del piano scelto, con i ritardi di quel piano soltanto)
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, .visore, dialog, .indicatore-riga, .indicatore, .piano-righello, .og-riepilogo').forEach(x => x.remove())")
    if dove == 'oggi': pg.evaluate("vai('oggi')")
    else: pg.evaluate("UI.studioPiano = %s; vaiStudio('piano')" % ("'%s'" % piano if piano else 'null'))
    # 19/12 (Oggi a 3 elementi): in Oggi il ritardo è nella tessera degli step («N in ritardo»); «Ripianifica» e «Quali» stanno nel Piano
    pg.wait_for_function("UI.scheda === '%s' && !!document.querySelector('%s')" % (dove, '.og-riepilogo' if dove == 'oggi' else '.piano-righello'))
    if piano: pg.wait_for_selector('.piano-testa .piano-nome:has-text("Copia U-153")')

def voci_esame(pg):
    return pg.evaluate("MenuLungo.esame().filter(Boolean).map(v => v.t)")

def chiusura(pg):
    # serve uno step non fatto oggi: si porta a oggi il primo in ritardo (alla fine dello scenario: cambia i conteggi)
    pg.evaluate("Studio.sposta(Ripianifica.inRitardo()[0].k, ymd(new Date()), Studio.pkPiano().id)")
    pg.evaluate("document.querySelectorAll('.foglio-sfondo, .visore, dialog').forEach(x => x.remove()); apriChiusura()"); pg.wait_for_selector('.foglio')
    t = pg.inner_text('.foglio'); pg.evaluate("document.querySelectorAll('.foglio-sfondo').forEach(x => x.remove())")
    return t

PROMESSA, NIENTE = 'potrai ripianificarlo dopo', 'non restano giorni liberi per ripianificarlo'

def foglio(pg):
    pg.evaluate("apriRipianifica()"); pg.wait_for_selector('.foglio')
    return pg.locator('.foglio-testa button').all_inner_texts()

with sync_playwright() as p:
    br = p.chromium.launch()
    # ---------- A: nessun posto ----------
    ctx = classico(br.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    apri(pg, '2026-12-02T09:00:00+01:00')
    n = pg.evaluate("Ripianifica.inRitardo().length")
    ok(n > 0 and pg.evaluate("Ripianifica.giorniUtili(ymd(new Date())).length") == 0, 'A: %d step in ritardo e 0 giorni utili prima della chiusura' % n)
    ok(pg.evaluate("Ripianifica.proponi('presto').every(x => !x.a) && Ripianifica.proponi('leggeri').every(x => !x.a)"), 'A: nessuno step trova posto, in entrambi i modi')
    tutti = pg.evaluate("Studio.inRitardo().length")   # l'indicatore conta i ritardi di tutti i piani attivi (qui anche la copia)
    for dove in ('oggi', 'studio'):
        vista(pg, dove)
        ok(pg.locator('button.ripianifica').count() == 0, 'A %s: «Ripianifica» non proposto' % dove)
        if dove == 'oggi':
            ind = pg.locator('.og-ritardo').first.inner_text() if pg.locator('.og-ritardo').count() else ''
            ok(('%d in ritardo' % tutti) in ind, 'A oggi: la tessera degli step dice «%d in ritardo» (%s)' % (tutti, ind))
        else:   # il righello del Piano conta i ritardi del piano principale
            ind = pg.locator('.piano-righello .righello-stato').inner_text()
            ok(('In ritardo di %d step' % n) in ind and pg.locator('.piano-righello .ritardo-quali').count() == 1, 'A studio: righello «In ritardo di %d step» e «Quali» (%s)' % (n, ind))
    ok(pg.evaluate("Ripianifica.inRitardo(ymd(new Date()), Studio.pkPiani().find(p => p.id === 'gen-u153')).length") > 0, 'A: la copia generata ha step in ritardo')
    vista(pg, 'studio', 'gen-u153')
    ok(pg.locator('.piano-testa .piano-nome', has_text='Copia U-153').count() == 1, 'A: piano scelto = copia generata')
    ok(pg.locator('.piano-righello button.ripianifica').count() == 0, 'A piano scelto: «Ripianifica» del righello non proposto')
    ok('Ripianifica i ritardi' not in voci_esame(pg), 'A menu esame: niente «Ripianifica i ritardi» (%s)' % voci_esame(pg))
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
    t = chiusura(pg)
    ok(NIENTE in t and PROMESSA not in t, 'A chiusura serale: niente promessa di ripianificare')
    ctx.close()

    # ---------- B: posto per alcuni ----------
    ctx = classico(br.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    apri(pg, '2026-12-01T09:00:00+01:00')
    n = pg.evaluate("Ripianifica.inRitardo().length")
    posti = pg.evaluate("Ripianifica.proponi('presto').filter(x => x.a).length")
    ok(n > posti > 0, 'B: %d in ritardo, %d trovano posto' % (n, posti))
    ok(pg.evaluate("Ripianifica.proponi('leggeri').filter(x => x.a).length") == posti, 'B: «Giorni leggeri» trova posto per gli stessi %d step' % posti)
    ok('Ripianifica i ritardi' in voci_esame(pg), 'B menu esame: «Ripianifica i ritardi» presente')
    for dove in ('oggi', 'studio'):
        vista(pg, dove)
        if dove == 'oggi': ok(pg.locator('button.ripianifica').count() == 0 and pg.locator('.og-ritardo').count() == 1, 'B oggi: il ritardo nella tessera, «Ripianifica» nel Piano')
        else: ok(pg.locator('button.ripianifica').count() == 1, 'B %s: «Ripianifica» proposto' % dove)
    vista(pg, 'studio', 'gen-u153')
    ok(pg.locator('.piano-righello button.ripianifica').count() == 1, 'B piano scelto: «Ripianifica» del righello proposto')
    vista(pg, 'studio')   # 19/12: piano principale, lo stesso foglio che prima si apriva da Oggi
    pg.locator('button.ripianifica').click(); pg.wait_for_selector('.foglio')
    t = pg.locator('.foglio-testa button').all_inner_texts()
    ok('Conferma' in t, 'B foglio: «Conferma» (%s)' % t)
    ok('nessun posto' in pg.inner_text('.foglio') and 'non trovano posto' in pg.inner_text('.foglio'), 'B foglio: segnala gli step senza posto')
    pg.click('.foglio button:has-text("Conferma")'); pg.wait_for_selector('#avvisi >> text=Spostati')
    ok(('Spostati %d step' % posti) in pg.locator('#avvisi').inner_text(), 'B: avviso «Spostati %d step»' % posti)
    ok(pg.evaluate("Ripianifica.inRitardo().length") == n - posti, 'B: restano in ritardo %d step' % (n - posti))
    t = chiusura(pg)   # 01/12: il 02/12 è l'ultimo giorno utile, quindi ripianificando domani non resta posto
    ok(NIENTE in t and PROMESSA not in t, 'B chiusura serale: domani non resterà posto, niente promessa')
    ctx.close()

    # ---------- C: piano aperto, la promessa resta ----------
    ctx = classico(br.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome'))
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    apri(pg, '2026-11-14T21:00:00+01:00')
    t = chiusura(pg)
    ok(PROMESSA in t and NIENTE not in t, 'C chiusura serale (14/11): «potrai ripianificarlo dopo»')
    ok('Ripianifica i ritardi' in voci_esame(pg), 'C menu esame: «Ripianifica i ritardi» presente')
    ctx.close()

print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
