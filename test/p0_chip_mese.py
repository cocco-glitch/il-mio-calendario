"""P0-6 dell'audit di solidità (17/12/2026): i titoli nei chip di Mese e Settimana non sono più tagliati a metà senza segno.
Prima (style.css .mese-chip, text-overflow: clip): a 360 px 43 chip tagliati di netto («Chi 3.» per «Chi 3.1 …»), senza
puntini e senza il titolo intero da nessuna parte nel Mese. Ora: puntini «…» dove il testo non entra, titolo intero
nell'attributo title (puntatore) e nel nome accessibile della cella; a ≤ 400 px meno spazio interno (un carattere in più).
Il titolo intero resta nel Giorno (tocco sulla cella già scelta).
I1 (23/12/2026, scelta dell'utente): nel Mese niente puntini, che coprivano due lettere. Il difetto di allora («Chi 3.» per
«Chi 3.1») resta vietato in un altro modo: a 360 px i codici degli argomenti devono stare interi. In Settimana i puntini restano."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, giorno_con_piano, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# per ogni chip visibile: tagliato? con i puntini? con il titolo intero in title?
MISURA = """() => [...document.querySelectorAll('.mese-chip')].filter(c => c.getClientRects().length).map(c => ({
  t: c.textContent, taglio: c.scrollWidth > c.clientWidth + 1, puntini: getComputedStyle(c).textOverflow === 'ellipsis', codice: /^\\S+ \\d+\\.\\d+$/.test(c.textContent.trim()),
  titolo: c.getAttribute('title') || '' }))"""
TITOLI = ['Ripasso di fisiologia cardiovascolare', 'Esercitazione di statistica', 'Lab', 'Ricevimento del professore di anatomia']

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True); giorno_con_piano(ctx)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.wait_for_function("() => !!Studio.pkPiano() && Studio.pkStep().length >= 3")   # i codici degli argomenti arrivano col piano di prova
    pg.evaluate("""t => { const g0 = oggi(); t.forEach((x, i) => { const g = ymd(piuGiorni(g0, i % 3));
      Stato.salva({ id: 'ev-p06-' + i, type: 'evento', updatedAt: 0, titolo: x, inizio: g + (i % 2 ? 'T00:00' : 'T09:00'), fine: g + (i % 2 ? 'T23:59' : 'T10:00'), tuttoIlGiorno: !!(i % 2) }, true); }); }""", TITOLI)
    for vista in ('mese', 'settimana'):
        pg.evaluate("v => vai('cal', v, oggi())", vista)
        pg.wait_for_function("() => document.querySelectorAll('.mese-chip').length >= 2")
        m = pg.evaluate(MISURA)
        tagliati = [x for x in m if x['taglio']]
        if vista == 'mese':
            cod = [x for x in m if x['codice']]; rotti = [x['t'] for x in cod if x['taglio']]
            ok(len(cod) >= 10 and not rotti, 'mese: %d codici, tutti interi (%s)' % (len(cod), rotti[:4]))
            ok(not any(x['puntini'] for x in m if not x['codice']), 'mese: puntini solo per un codice che non sta')
        muti = [x['t'] for x in tagliati if not x['puntini']]
        if vista == 'settimana': ok(not muti, '%s: nessun titolo tagliato senza puntini (%d tagliati, %d senza puntini: %s)' % (vista, len(tagliati), len(muti), muti[:4]))
        senza = [x['t'] for x in tagliati if not x['titolo'] or x['t'].rstrip('…').strip() not in x['titolo']]
        ok(tagliati and not senza, '%s: ogni chip tagliato (%d) ha il titolo intero nel title (%s)' % (vista, len(tagliati), senza[:3]))
        if vista == 'mese':
            pg.screenshot(path='test/artifacts/p0-chip-mese-360.png')
    # nel Mese il nome accessibile della cella dice anche i titoli (prima solo «N impegni»)
    pg.evaluate("() => vai('cal', 'mese', oggi())"); pg.wait_for_selector('.mese-cella.oggi')
    et = pg.evaluate("() => document.querySelector('.mese-cella.oggi').getAttribute('aria-label')")
    ok('Ripasso di fisiologia cardiovascolare' in et, 'cella di oggi: il nome accessibile contiene i titoli («%s»)' % et)
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    ctx.close(); b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
