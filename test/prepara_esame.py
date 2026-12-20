"""05/12 (simulazione studente, intervento 2): «🧩 Prepara i quiz dell'esame» sul piano AI.
Prima: «Quiz del piano» apriva il foglio con al massimo 8 unità spuntate, e per l'esame servivano «Tutte» e altri tocchi;
la barra del piano aveva fino a 7 pulsanti allo stesso livello (regola ⭐: > 5 → menu a tendina).
Ora: un pulsante apre il foglio con TUTTE le unità del piano spuntate, in ordine di calendario; le altre azioni del piano
stanno nel menu «⋯ Altre azioni del piano» (con il suo aiuto). Da altri ingressi (Crea › piano) resta il limite di 8."""
import functools, http.server, os, threading
from playwright.sync_api import sync_playwright
from comune import servi

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# 12 unità (3 capitoli × 4 paragrafi): più del vecchio limite di 8
INDICE = '\\n'.join('%d.%d Argomento %d.%d ..... %d' % (c, s, c, s, 1 + ((c - 1) * 4 + s - 1) * 10) for c in (1, 2, 3) for s in (1, 2, 3, 4))
CREA = """async () => {
  await caricaChunk('piano-mappa.js', () => typeof MappaPiano !== 'undefined'); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
  const g = ymd(piuGiorni(oggi(), 60)), fin = [1,2,3,4,5,6,0].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' }));
  const v = { materiaCodice: 'C', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: g, livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: fin, maxOreGiorno: 3 };
  const r = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, testoIndice: '%s', materia: 'Chimica', titolo: 'Piano esame' }));
  if (!r.piano) return { errore: JSON.stringify(r.fatt || r).slice(0, 300) };
  PianiAI.salvaPiano(r.piano); return { id: r.piano.id, unita: r.piano.unita.length };
}""" % INDICE
APRI = "(id) => { document.querySelectorAll('.aiuto, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioVista = 'piano'; UI.studioPiano = id; vai('studio'); }"
SPUNTE = "() => [...document.querySelectorAll('[data-unita-piano] input[type=checkbox]')].map(c => c.checked)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('**/cdnjs.cloudflare.com/**', lambda r: r.abort())
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => (typeof Stato !== 'undefined' && !!document.querySelector('.tabbar'))")
    r = pg.evaluate(CREA)
    ok('id' in r and r['unita'] == 12, 'piano AI di prova con 12 unità (%s)' % r)
    pg.evaluate(APRI, r['id']); pg.wait_for_timeout(500)

    # --- barra del piano: un'azione principale e il menu ⋯ ---
    # 16/12 (G-1, scelta dell'utente): in vista un solo pulsante principale, «Prepara la giornata»; i quiz di tutto il piano sono la sua voce «Tutto il piano»
    prep = pg.get_by_role('button', name='Prepara la giornata')
    ok(prep.count() == 1 and prep.is_visible() and 'neutro' not in (prep.get_attribute('class') or ''), '«Prepara la giornata» in vista, pulsante principale')
    ok(pg.get_by_role('button', name='Prepara i quiz dell’esame').count() == 0, 'G-1: «Prepara i quiz dell’esame» non è più un secondo pulsante in vista')
    barra = pg.locator('.bottoni', has=prep)
    vis = barra.locator('button').evaluate_all('bs => bs.filter(b => b.offsetParent).map(b => (b.getAttribute("aria-label") || b.textContent).trim())')
    ok(len(vis) <= 5, 'barra del piano: al massimo 5 azioni in vista (%s)' % vis)
    ok(not any(x in ' '.join(vis) for x in ('Pausa', 'Ricalcola', 'Elimina', 'Ore e livello')), 'pausa, ore, ricalcolo ed eliminazione non sono più nella barra')
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'a 360 px la pagina non scorre di lato')
    menu = pg.get_by_role('button', name='Altre azioni del piano')
    ok(menu.count() == 1, 'menu «⋯ Altre azioni del piano»')
    menu.click(); pg.wait_for_selector('.tendina-menu')
    voci = pg.locator('.tendina-menu button').all_inner_texts()
    # voce 4c (20/12, ok utente): «Ore e livello» e «Ricalcola da oggi» sono una voce sola, «↻ Ricalcola…»
    ok(any('Pausa' in v for v in voci) and sum('Ricalcola' in v for v in voci) == 1 and not any('Ore e livello' in v for v in voci) and any('Elimina' in v for v in voci),
       'nel menu: pausa, una sola voce di ricalcolo (con ore e ordine), eliminazione (%s)' % voci)
    pg.locator('.tendina-menu button', has_text='Pausa').click(); pg.wait_for_timeout(300)
    ok(pg.evaluate("(id) => Studio.nascosto(id)", r['id']), 'la voce «Pausa del piano» funziona dal menu')
    ok(pg.get_by_role('button', name='Nascondi').count() == 0 and pg.get_by_role('button', name='Mostra di nuovo').count() == 0,
       'U-097: nessun «Nascondi»/«Mostra di nuovo» accanto alla pausa del piano AI')
    ok('Piano in pausa' in pg.inner_text('main') and 'Piano nascosto' not in pg.inner_text('main'), 'U-097: l’avviso dice «in pausa», come il menu')
    pg.get_by_role('button', name='Altre azioni del piano').click(); pg.wait_for_selector('.tendina-menu')
    pg.locator('.tendina-menu button', has_text='Riprendi').click(); pg.wait_for_timeout(300)
    ok(not pg.evaluate("(id) => Studio.nascosto(id)", r['id']), '«Riprendi il piano» dal menu')

    # --- «Tutto il piano» (tenendo premuto «Prepara la giornata») apre la coda con tutte le unità spuntate ---
    pg.get_by_role('button', name='Prepara la giornata').click(button='right'); pg.wait_for_selector('.lungo-menu .lungo-t')
    pg.wait_for_function("() => performance.now() - lungoAppena >= 500")   # lungo() scarta i clic entro 500 ms dal menu
    pg.locator('.lungo-menu button', has_text='Tutto il piano').click()
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); pg.wait_for_timeout(300)
    s = pg.evaluate(SPUNTE)
    ok(len(s) == 12 and all(s), 'foglio Genera quiz: tutte le 12 unità spuntate (%d/%d)' % (sum(s), len(s)))
    ok(pg.locator('.foglio select[aria-label="Piano AI da cui prendere i microstep"]').input_value() == r['id'], 'il piano giusto è già scelto')
    # U-085 (08/12): col piano scelto Step e Microstep a mano non si vedono (prima `hidden` perdeva contro `.chips { display: flex }`)
    vis = pg.evaluate("() => ['Step', 'Microstep'].map(n => document.querySelector('.foglio input[aria-label=\"' + n + ' di destinazione del quiz\"]').getClientRects().length > 0)")
    ok(vis == [False, False], 'U-085: col piano scelto Step e Microstep a mano sono nascosti (%s)' % vis)
    # e nessun elemento con l'attributo hidden occupa spazio nel foglio (stesso difetto altrove: 5 toppe per classe in style.css)
    n_vis = pg.evaluate("() => [...document.querySelectorAll('.foglio [hidden]')].filter(e => e.getClientRects().length > 0).map(e => e.tagName + '.' + e.className)")
    ok(not n_vis, 'U-085: nessun elemento [hidden] visibile nel foglio della coda (%s)' % n_vis)
    prop = pg.locator('[data-piano-quantita]').inner_text() if pg.locator('[data-piano-quantita]').count() else ''
    ok('12' in prop or prop.count(':') >= 12, 'la proposta di quantità copre tutte le unità (%s)' % prop[:160])
    ok(not pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), 'foglio a 360 px senza scorrimento laterale')

    # --- da altri ingressi resta il limite delle prossime 8 ---
    pg.evaluate("(id) => { document.querySelectorAll('.visore, .foglio-sfondo').forEach(x => x.remove()); CodaQuizUI.apri({ pianoId: id }); }", r['id'])
    pg.get_by_role('button', name='Genera nella coda').wait_for(timeout=20000); pg.wait_for_timeout(300)
    s = pg.evaluate(SPUNTE)
    ok(len(s) == 12 and sum(s) == 8, 'senza «tutte» (Crea › piano): spuntate le prossime 8 come prima (%d/%d)' % (sum(s), len(s)))

    # --- aiuto del menu ---
    pg.evaluate(APRI, r['id']); pg.wait_for_timeout(300)
    a = pg.evaluate("async () => { await caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined'); return Aiuti.ELENCO.find(x => x.id === 'pianoaltro'); }")
    ok(a and pg.locator(a['sel']).count() == 1 and 'Prepara la giornata' in a['testo'], 'aiuto «pianoaltro» in ELENCO, ancorato al menu del piano')
    b.close()
srv.shutdown()
print('TUTTO OK' if not err else 'ERRORI: %d' % len(err))
