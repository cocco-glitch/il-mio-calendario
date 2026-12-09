"""U-152: la striscia di «Sessione in corso» parla in parole e simboli chiari e non taglia i chip.
Prima: lettere S/P/R con legenda «S = studio · P = pausa · R = richiamo finale», frase tecnica «Completare attività resta
distinto dalla preparazione verificata», e la regola CSS `.sessione-segmenti span` (con min-width 0) colpiva anche le icone
annidate e stringeva il chip di una pausa da 5 minuti a 20 px.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SESSIONE = """async (id) => { await caricaMotoreStudio(); for (const r of Stato.tutti('sessioneora')) Stato.elimina(r.id);
  const P = { tipo: 'pausa', titolo: '☕ Pausa', sotto: 'Alzati', min: 5 };
  Stato.salva({ id, type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 90, obiettivo: 'ordinaria', voci: [
    { tipo: 'scheda', scelta: 'a', titolo: 'Studio A', sotto: 'Leggi', min: 25, fatto: true, k: 'B2.2' }, { ...P, fatto: true },
    { tipo: 'scheda', scelta: 'b', titolo: 'Studio B', sotto: 'Leggi', min: 25, k: 'B2.2' }, { ...P },
    { tipo: 'scheda', scelta: 'c', titolo: 'Studio C', sotto: 'Leggi', min: 20, k: 'B2.2' },
    { tipo: 'richiamo', scelta: 'richiamo', titolo: 'Richiamo finale', sotto: 'Tre idee', min: 5, metodo: 'richiamo' }] }, true);
  Timer.avvia({ titolo: 'Studia ora', durata: 90, sessioneOra: id }); StudiaOraUI.sessione(); }"""
CHIP = """() => [...document.querySelectorAll('.sessione-segmenti > span')].map(s => {
  const r = s.getBoundingClientRect(), dentro = [...s.querySelectorAll('*')].map(x => x.getBoundingClientRect());
  return { testo: s.textContent.trim(), larga: Math.round(r.width), taglia: s.scrollWidth > s.clientWidth + 1,
    esce: dentro.some(x => x.left < r.left - 0.5 || x.right > r.right + 0.5),
    bordoFiglio: [...s.querySelectorAll('span')].some(x => getComputedStyle(x).borderTopStyle !== 'none') }; })"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (320, 360):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        pg.evaluate(SESSIONE, 'sor-u152-%d' % larg)
        pg.wait_for_selector('.sessione-segmenti > span')
        testo = pg.evaluate("() => document.querySelector('.sessione-segmenti').closest('dialog, .foglio, main').innerText")
        ok('preparazione verificata' not in testo, '%d: niente più la frase tecnica «preparazione verificata»' % larg)
        ok('quiz' in testo and 'richiamo' in testo, '%d: la frase dice in parole semplici chi verifica (quiz e richiamo)' % larg)
        ok('S = studio' not in testo and 'P = pausa' not in testo, '%d: niente legenda a lettere S/P/R' % larg)
        leg = pg.evaluate("() => document.querySelector('.sessione-segmenti').nextElementSibling.textContent")
        ok(all(x in leg for x in ('studio', 'pausa', 'richiamo finale', 'fatto')), '%d: la legenda spiega tutti e quattro i segni (%s)' % (larg, leg))
        c = pg.evaluate(CHIP)
        ok(len(c) == 6, '%d: 6 chip, uno per attività (%d)' % (larg, len(c)))
        ok(not any(x['testo'] in ('S', 'P', 'R') for x in c), '%d: nei chip simboli e spunte, non lettere (%s)' % (larg, [x['testo'] for x in c]))
        ok(not any(x['taglia'] or x['esce'] for x in c), '%d: nessun chip taglia il suo simbolo (%s)' % (larg, [(x['larga'], x['taglia'], x['esce']) for x in c]))
        ok(min(x['larga'] for x in c) >= 24, '%d: il chip più corto (pausa da 5 min) è largo almeno 24 px (%d)' % (larg, min(x['larga'] for x in c)))
        ok(not any(x['bordoFiglio'] for x in c), '%d: le icone dentro i chip non hanno un bordo proprio (niente riquadro nel riquadro)' % larg)
        ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), '%d: la pagina non scorre in orizzontale' % larg)
        ok(not pagina_err, '%d: nessun errore in pagina (%s)' % (larg, pagina_err[:2]))
        pg.evaluate("() => { Timer.ferma && Timer.ferma(); }")
        ctx.close()
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
