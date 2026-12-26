"""P0-5 dell'audit di solidità (17/12/2026): copie automatiche dei dati su questo dispositivo, anche senza Google Drive.
Prima, senza Drive, se il browser svuotava l'archivio o un'unione sbagliata sovrascriveva tutto non c'era ritorno.
Ora (src/03-copielocali.ts): una copia al giorno (le ultime 7) e una prima di ogni unione che cambia ≥ 20 elementi
(le ultime 3), in un IndexedDB a parte, compresse; ripristino da Altro › I miei dati › «Copie automatiche» con la
stessa scelta del backup. Percorso provato a 360 px: dati → copia → eliminazione di tutto → ripristino dei mancanti."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, FERMO

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

EVENTI = """n => { const g0 = oggi(); for (let i = 0; i < n; i++) { const g = ymd(piuGiorni(g0, i));
  Stato.salva({ id: 'ev-p05-' + i, type: 'evento', updatedAt: Date.now(), titolo: 'Ripasso ' + i, inizio: g + 'T09:00', fine: g + 'T10:00' }, true); } }"""
def finche(pg, cond, arg=None, volte=100):
    """Aspetta una condizione che restituisce una Promise (wait_for_function la prenderebbe per vera subito)."""
    for _ in range(volte):
        if pg.evaluate(cond, arg): return True
        pg.evaluate("() => new Promise(r => setTimeout(r, 50))")
    return False
VIVI = "() => Stato.tutti('evento').filter(e => e.id.startsWith('ev-p05-')).length"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate(EVENTI, 12)
    # 1. copia del giorno: una sola
    ok(pg.evaluate("CopieLocali.giornaliera()") is True, 'la prima copia del giorno si scrive')
    ok(pg.evaluate("CopieLocali.giornaliera()") is False, 'una seconda nello stesso giorno no')
    l = pg.evaluate("CopieLocali.elenco()")
    ok(len(l) == 1 and l[0]['tipo'] == 'giorno' and l[0]['n'] >= 12, 'elenco: una copia del giorno con gli elementi (%s)' % l)
    ok(pg.evaluate("CopieLocali.elenco().then(l => CopieLocali.leggi(l[0].k)).then(r => r.filter(x => x.id.startsWith('ev-p05-')).length)") == 12, 'la copia si rilegge (12 eventi)')
    ok(pg.evaluate("indexedDB.databases().then(l => l.some(d => d.name === 'imc-copie'))"), 'le copie stanno in un archivio a parte («imc-copie»)')
    # 2. unione grande: prima si fotografa lo stato di prima
    pg.evaluate("""() => Stato.unisci(Array.from({ length: 25 }, (_, i) => ({ id: 'ev-p05-u' + i, type: 'evento', updatedAt: Date.now(), titolo: 'Da fuori ' + i, inizio: '2026-12-30T09:00', fine: '2026-12-30T10:00' })))""")
    finche(pg, "() => CopieLocali.elenco().then(l => l.some(c => c.tipo === 'unione'))")
    u = pg.evaluate("CopieLocali.elenco().then(l => l.filter(c => c.tipo === 'unione'))")
    ok(len(u) == 1, 'unione di 25 elementi: una copia «prima dell\'unione» (%d)' % len(u))
    ok(pg.evaluate("k => CopieLocali.leggi(k).then(r => !r.some(x => x.id.startsWith('ev-p05-u')) && r.some(x => x.id === 'ev-p05-0'))", u[0]['k']), 'la copia contiene lo stato di prima, senza gli elementi arrivati')
    # unioni piccole non fanno copie; delle unioni grandi restano le ultime 3
    pg.evaluate("() => Stato.unisci([{ id: 'ev-p05-piccola', type: 'evento', updatedAt: Date.now(), titolo: 'x', inizio: '2026-12-30T09:00', fine: '2026-12-30T10:00' }])")
    for j in range(4):
        ultima = pg.evaluate("CopieLocali.elenco().then(l => Math.max(0, ...l.filter(c => c.tipo === 'unione').map(c => c.quando)))")
        pg.evaluate("j => Stato.unisci(Array.from({ length: 21 }, (_, i) => ({ id: 'ev-p05-g' + j + '-' + i, type: 'evento', updatedAt: Date.now(), titolo: 'Giro ' + j, inizio: '2026-12-31T09:00', fine: '2026-12-31T10:00' })))", j)
        # la copia nuova è scritta e lo sfoltimento è finito (al più 3)
        finche(pg, "t => CopieLocali.elenco().then(l => { const u = l.filter(c => c.tipo === 'unione'); return u.some(c => c.quando > t) && u.length <= 3; })", ultima)
    n = pg.evaluate("CopieLocali.elenco().then(l => l.filter(c => c.tipo === 'unione').length)")
    ok(n == 3, 'delle copie «prima dell\'unione» restano le ultime 3 (%d) %s' % (n, '' if n == 3 else pg.evaluate("CopieLocali.elenco().then(l => l.map(c => [c.k, c.quando, c.n]))")))
    ok(pg.evaluate("CopieLocali.elenco().then(l => l.filter(c => c.tipo === 'giorno').length)") == 1, 'la copia del giorno resta')
    # 3. perdita: elimino i 12 eventi, poi ripristino dall'interfaccia
    pg.evaluate("() => Stato.tutti('evento').filter(e => /^ev-p05-\\d+$/.test(e.id)).forEach(e => Stato.elimina(e.id))")
    ok(pg.evaluate(VIVI) == 25 + 1 + 84, 'eliminati i 12 eventi di partenza (restano gli altri: %d)' % pg.evaluate(VIVI))
    pg.evaluate("() => { UI.altroSez = 'dati'; vai('altro'); }")
    pg.get_by_role('button', name='Copie automatiche').click()
    pg.wait_for_selector('.riga-copia')
    righe = pg.locator('.riga-copia').count()
    ok(righe == 4, 'il foglio elenca 4 copie (1 del giorno + 3 prima di un\'unione): %d' % righe)
    largo = pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    ok(largo <= 1, '360 px: niente scorrimento orizzontale nel foglio (+%d px)' % largo)
    pg.wait_for_function(FERMO)
    fuori = pg.evaluate("() => [...document.querySelectorAll('.riga-copia button')].filter(x => { const r = x.getBoundingClientRect(); return r.right > innerWidth || r.left < 0; }).length")
    ok(fuori == 0, '360 px: i pulsanti «Ripristina…» stanno dentro lo schermo (%d fuori)' % fuori)
    pg.screenshot(path='test/artifacts/p0-copie-360.png')
    pg.locator('.riga-copia').filter(has_not_text='unione').get_by_role('button', name='Ripristina…').click()
    pg.get_by_role('button', name='Solo mancanti o eliminati').click()
    pg.wait_for_function("n => (" + VIVI + ")() === n", arg=12 + 25 + 1 + 84, timeout=5000)
    ok(pg.evaluate(VIVI) == 122, 'ripristinati i 12 eventi eliminati, il resto invariato (%d)' % pg.evaluate(VIVI))
    # 26/12 (6g.1.bp): una lettura fallita non è «Nessuna copia», né un backup vuoto da ripristinare
    pg.evaluate("() => { window.__ko = ''; for (const f of ['get', 'getAll']) { const v = IDBObjectStore.prototype[f]; IDBObjectStore.prototype[f] = function (...a) { const r = v.apply(this, a), t = this.transaction; if (this.name === 'copie' && __ko === f) { __ko = ''; queueMicrotask(() => t.abort()); } return r; }; } }")
    pg.evaluate("() => { __ko = 'getAll'; }"); pg.get_by_role('button', name='Copie automatiche').click(); f = pg.locator('.foglio').last; f.locator('.vuoto').wait_for(); t = f.inner_text()
    ok('Non riesco a leggere le copie. Riprova.' in t and 'Nessuna copia' not in t, 'lettura fallita: lo dice, non «Nessuna copia» (%s)' % t[-60:].replace('\n', ' ')); f.get_by_role('button', name='Chiudi').last.click()
    pg.get_by_role('button', name='Copie automatiche').click(); pg.wait_for_selector('.riga-copia'); pg.evaluate("() => { __ko = 'get'; }"); pg.locator('.riga-copia').first.get_by_role('button', name='Ripristina…').click()
    pg.wait_for_function("() => document.querySelector('#avvisi').textContent.includes('Non riesco a leggere le copie. Riprova.')"); ok(pg.get_by_role('button', name='Ripristina tutto').count() == 0, '«Ripristina…» che non legge la copia: lo dice, non offre un backup vuoto')
    pg.locator('.riga-copia').first.get_by_role('button', name='Ripristina…').click(); pg.get_by_role('button', name='Ripristina tutto').wait_for(); ok(pg.get_by_role('button', name='Ripristina tutto').count() == 1, 'e la volta dopo la copia si apre')
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
