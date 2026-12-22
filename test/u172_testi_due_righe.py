"""U-172: titoli e sottotitoli delle voci (.voce-titolo, .voce-sotto) vanno a capo fino a 2 righe invece di tagliarsi
su una riga coi puntini. Prima a 320 px: Altro «Tema, colori, carattere, suoni e animazioni, layou…», Studio 12 righe tagliate,
Agenda 61. Ora: le descrizioni dei gruppi di Altro si leggono intere a 320 e 360; ciò che resta più lungo di 2 righe
mostra 2 righe piene (mai una sola riga tagliata).
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

TAGLIATI = """() => [...document.querySelectorAll('main .voce-titolo, main .voce-sotto')].filter(e => e.getClientRects().length)
  .map(e => { const lh = parseFloat(getComputedStyle(e).lineHeight) || 18;
    return { t: e.textContent.trim().slice(0, 40), taglia: e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1, righe: Math.round(e.clientHeight / lh) }; })
  .filter(x => x.taglia)"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (320, 360):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        # 22/12: un impegno di prova con titolo e luogo lunghi; dal 12/01/2027 nei dati veri l'agenda è vuota e non ci sarebbe niente da misurare
        pg.evaluate("() => { const d = new Date(); d.setDate(d.getDate() + 2); const g = ymd(d); Stato.salva({ id: 'ev-prova-u172', type: 'evento', updatedAt: 1, tuttoIlGiorno: false, inizio: g + 'T10:00', fine: g + 'T11:00', titolo: 'Ricevimento con il docente di anatomia per la revisione della prova scritta e la scelta del tirocinio', luogo: 'Aula magna del dipartimento di scienze biomediche, secondo piano, scala C' }); }")
        pg.evaluate("() => { UI.altroSez = ''; vai('altro'); }"); pg.wait_for_selector('main .riga-gruppo')
        t = pg.evaluate(TAGLIATI)
        ok(not t, '%d · Altro: le descrizioni dei gruppi si leggono intere (%s)' % (larg, [x['t'] for x in t]))
        # Studio (19/12): l'elenco delle schede vive in Progressi › argomenti di ogni materia (aperti tutti per misurarli)
        for n, js in (('Studio', "vaiStudio('schede'); document.querySelectorAll('details.st-argomenti').forEach(d => d.open = true)"), ('Agenda', "vai('cal', 'agenda')")):
            pg.evaluate("() => { " + js + "; }"); pg.wait_for_selector('main .voce-titolo:visible')   # visibile: il primo può stare in «Esami passati», chiuso
            t = pg.evaluate(TAGLIATI)
            una = [x['t'] for x in t if x['righe'] < 2]
            ok(not una, '%d · %s: ogni testo che non ci sta mostra 2 righe, nessuno tagliato su una riga (%d lunghi, %s)' % (larg, n, len(t), una[:3]))
        cs = pg.evaluate("() => { const e = document.querySelector('main .voce-titolo'), s = getComputedStyle(e); return [s.webkitLineClamp, s.whiteSpace]; }")
        ok(cs == ['2', 'normal'], '%d: le voci vanno a capo fino a 2 righe (%s)' % (larg, cs))
        ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), '%d: nessuno scorrimento orizzontale' % larg)
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
