"""N59 (26/12/2026, soglia B9): chi torna al «Layout di prima» deve poter riaccendere il nuovo, sempre: 20 volte su 20.
Quattro giri in ognuno di cinque casi: senza chiave AI, con una chiave, dopo aver chiuso e riaperto l'app, senza rete, con un pezzo che la prima volta non arriva. Dentro Claude lo prova controlla.py (due giri).
Un giro è fatto coi soli tasti: ingranaggio, «Layout», Altro, Aspetto, «Barra e vista iniziale», «Nuovo layout», Chiudi, Home. I dati e le impostazioni restano uguali."""
from playwright.sync_api import sync_playwright
import os, sys
from comune import servi, ruolo_url, chiudi_rete, attesa
srv, BASE = servi(); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else ' -> %s' % (d,)))
    if not c: err.append(m)
VOCI = "() => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent).join()"
NUOVE = 'Home,Calendario,Studio,Biblioteca,Wind'; VECCHIE = 'Oggi,Calendario,Studio,Biblioteca,Appunti,Altro'
DATI = "() => JSON.stringify([imp(), Stato.tutti('evento').length])"
def fuori(g):   # dal nuovo a quello di prima
    g.click('.rm-ing'); g.click('.rm-radici button:has-text("Layout")'); g.wait_for_selector('.tabbar >> text=Altro'); return g.evaluate(VOCI) == VECCHIE
def accendi(g):
    g.locator('.tabbar button', has_text='Altro').click(); g.locator('.riga-gruppo, .tessera-altro', has_text='Aspetto').first.click(); g.locator('[aria-label^="Barra e vista iniziale"][data-layout]').click(timeout=15000); s = g.locator('label, .riga, .campo', has_text='Nuovo layout (in prova)').locator('select').last; s.wait_for(timeout=15000); s.select_option('si'); g.locator('dialog[open] .foglio-testa button').first.click()
def dentro(g):   # il nuovo c'è davvero: barra e Home con «Adesso»
    if not attesa(g.wait_for_selector, '.rm-ing', timeout=20000): return False
    g.locator('.tabbar button', has_text='Home').click(); return attesa(g.wait_for_function, "() => document.querySelector('.rm-b.capo .rm-tx b') && !/Preparo/.test(document.querySelector('.rm-b.capo').innerText)", timeout=20000) and g.evaluate(VOCI) == NUOVE
with sync_playwright() as p:
    b = p.chromium.launch()
    def apri(sw='block', w=360):
        c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers=sw, reduced_motion='reduce'); chiudi_rete(c, forza=True); g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate("async () => { Stato.salva({ id: 'ev-1', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: ymd(oggi()) + 'T10:00', fine: ymd(oggi()) + 'T11:00', tuttoIlGiorno: false, categoriaId: '' }, true); await Stato.scritto(); vai('oggi'); }"); return c, g
    buoni = {}
    def giri(caso, g, prima=lambda g, i: None, dopo=lambda g, i: None):
        d = g.evaluate(DATI); n = 0; note = []
        for i in range(4):
            via = fuori(g); prima(g, i); accendi(g); dopo(g, i); su = dentro(g); n += via and su; note.append([via, su, g.evaluate(VOCI)])
        buoni[caso] = n; ok(n == 4 and g.evaluate(DATI) == d, 'B9 %s: si torna al nuovo %d volte su 4, impostazioni e dati uguali' % (caso, n), note)
    c, g = apri(); accendi(g); ok(dentro(g), 'B9 il nuovo si accende da Altro'); giri('senza chiave', g)
    g.evaluate("() => localStorage.setItem('imc-groq-chiave', 'gsk_finta')"); g.reload(); g.wait_for_selector('.rm-ing'); ok(not g.evaluate('() => Dominio.senzaAI()'), 'B9 la chiave c’è'); giri('con una chiave', g); c.close()
    # chiusa e riaperta: tornati al layout di prima resta quello; riacceso, resta il nuovo
    c, g = apri(w=820); accendi(g); dentro(g); restano = []
    def riapri(g, i): g.reload(); g.wait_for_selector('.tabbar button'); restano.append(attesa(g.wait_for_function, "v => [...document.querySelectorAll('.tabbar .tab-eti')].map(e => e.textContent).join() === v", arg=NUOVE if len(restano) % 2 else VECCHIE, timeout=15000))
    giri('chiusa e riaperta', g, riapri, riapri); ok(len(restano) == 8 and all(restano), 'B9 la scelta regge la riapertura, nei due versi', restano); c.close()
    # un pezzo che la prima volta non arriva: resta l'app di sempre; al secondo tentativo si torna al nuovo
    for f in ('rami.js', 'rami-voci.js', 'home-nuova.js', 'sessione-studio.js'):
        c, g = apri(); chiusi = []; g.route('**/%s*' % f, lambda x: (chiusi.append(1), x.abort())); accendi(g); g.locator('.tabbar button').first.click(); attesa(g.wait_for_event, 'requestfailed', timeout=4000) if not chiusi else None
        usa = attesa(g.wait_for_function, "() => document.querySelector('.tabbar button') && document.querySelector('main').innerText.trim()", timeout=15000); g.unroute('**/%s*' % f); g.reload(); g.wait_for_selector('.tabbar button')
        su = dentro(g); via = su and fuori(g); accendi(g) if via else None; di_nuovo = via and dentro(g); buoni['pezzo'] = buoni.get('pezzo', 0) + bool(di_nuovo); ok(chiusi and usa and di_nuovo, 'B9 %s non arriva (%d richieste chiuse): l’app si usa, poi il nuovo torna' % (f, len(chiusi)), [usa, su, via, di_nuovo]); c.close()
    # senza rete: tutto viene dalla copia del service worker
    c, g = apri(sw='allow'); g.evaluate("async () => { await navigator.serviceWorker.register('sw.js'); await navigator.serviceWorker.ready; }"); g.reload(); g.wait_for_selector('.tabbar'); g.wait_for_function('() => !!navigator.serviceWorker.controller')
    # il service worker comanda solo a installazione finita: i pezzi del layout nuovo devono essere già nella copia, chiesti da nessuno
    nc = g.evaluate("async () => { const k = []; for (const n of await caches.keys()) k.push(...(await (await caches.open(n)).keys()).map(r => r.url)); return ['rami', 'rami-voci', 'home-nuova', 'studio-rami'].filter(x => !k.some(u => u.includes('/' + x + '.js'))); }"); ok(nc == [], 'B9 i quattro pezzi sono nella copia senza rete', nc)
    accendi(g); dentro(g); g.reload(); g.wait_for_selector('.rm-ing'); c.set_offline(True); g.reload(); ok(attesa(g.wait_for_selector, '.rm-ing', timeout=20000) and g.evaluate('() => !navigator.onLine'), 'B9 senza rete l’app si riapre col nuovo'); giri('senza rete', g); c.close()
    # la spiegazione approvata dall'utente (27/12) compare alla prima apertura del foglio, una volta, e ciò che promette si tocca
    for w in (360, 820):
        c = b.new_context(bypass_csp=True, viewport={'width': w, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(c, forza=True); c.add_init_script('window.__aiutiAuto = true'); g = c.new_page(); g.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        g.goto(ruolo_url(BASE + 'index.html', 'ospite')); g.wait_for_selector('.tabbar'); g.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); await Stato.salva({ ...imp(), aiutiVisti: Aiuti.ELENCO.map(a => a.id).filter(x => x !== 'layout') }); Stato.salva({ id: 'ev-1', type: 'evento', updatedAt: 0, titolo: 'Visita', inizio: ymd(oggi()) + 'T10:00', fine: ymd(oggi()) + 'T11:00', tuttoIlGiorno: false, categoriaId: '' }, true); }")
        APRI = lambda: (g.locator('.tabbar button', has_text='Altro').click(), g.locator('.riga-gruppo, .tessera-altro', has_text='Aspetto').first.click(), g.locator('[aria-label^="Barra e vista iniziale"][data-layout]').click()); APRI()
        q = g.locator('.aiuto[data-aiuto="layout"]'); vista = attesa(q.wait_for); r = q.bounding_box() if vista else None; t = q.locator('p').inner_text() if vista else ''; os.environ.get('IMC_FOTO') and g.screenshot(path='%s/layout-%d.png' % (os.environ['IMC_FOTO'], w))
        ok(vista and 'cinque sezioni in basso' in t and 'l’ingranaggio in alto, poi «Layout»' in t and r['x'] >= 0 and r['x'] + r['width'] <= w and r['y'] >= 0 and r['y'] + r['height'] <= 780, 'B9 %d px: accanto all’interruttore la spiegazione, tutta in vista' % w, [t[:80], r])
        q.get_by_role('button', name='Ho capito').click(); q.wait_for(state='detached'); g.locator('dialog[open] .foglio-testa button').first.click(); accendi(g); ok(dentro(g) and fuori(g), 'B9 %d px: acceso di lì, e indietro con l’ingranaggio e «Layout»' % w); c.close()
    b.close()
tot = sum(buoni.values()); ok(tot == 20, 'B9 in tutto %d su 20: %s' % (tot, buoni), buoni)
srv.shutdown(); print('\nTUTTO OK' if not err else '\nFALLITI: %d %s' % (len(err), err)); sys.exit(1 if err else 0)
