"""U-070: nella settimana a 360 px 6 eventi sovrapposti erano 6 colonne larghe 13 px (titolo illeggibile, bersaglio sotto i 24 px).
Ora la settimana mostra per gruppo di sovrapposti al massimo le colonne che stanno a 24 px l'una (minimo dei bersagli, D5.8):
le voci in più vanno in un «+N» che apre il giorno, dove ci sono tutte. A 360 px la colonna del giorno è circa 38 px, quindi una
colonna sola: il gruppo diventa un riquadro col numero («6»). Scelta di notte (09/12): la scheda proponeva 2 colonne, che a 360
sarebbero 17 px. Su schermo largo e nella vista giorno nulla cambia."""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
err, fallimenti = [], 0
def ok(c, m):
    global fallimenti
    print(('  ok  ' if c else '  FAIL ') + m)
    if not c: fallimenti += 1

EVENTI = """() => { const g = ymd(new Date()), cat = (categorie()[0] || {}).id;
  for (let i = 0; i < 6; i++) Stato.salva({ id: 'u070-' + i, type: 'evento', updatedAt: 0, titolo: 'Lezione ' + (i + 1), inizio: g + 'T10:00', fine: g + 'T11:30',
    tuttoIlGiorno: false, categoriaId: cat, promemoria: [], checklist: [] });
  Stato.salva({ id: 'u070-solo', type: 'evento', updatedAt: 0, titolo: 'Pranzo', inizio: g + 'T13:00', fine: g + 'T14:00', tuttoIlGiorno: false, categoriaId: cat, promemoria: [], checklist: [] });
  Stato.notifica(); }"""
MISURA = """() => [...document.querySelectorAll('.gr-col.oggi .gr-ev')].map(b => ({ t: b.textContent.trim().slice(0, 20), w: Math.round(b.getBoundingClientRect().width), piu: b.classList.contains('gr-piu') }))"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for larg in (360, 1280):
        ctx = b.new_context(viewport={'width': larg, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
        pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate(EVENTI)
        pg.evaluate("() => vai('cal', 'settimana', new Date())"); pg.wait_for_selector('.gr-col.oggi .gr-ev')
        pg.wait_for_function("() => [...document.querySelectorAll('.gr-col.oggi .gr-ev')].some(b => /Pranzo/.test(b.textContent))")
        m = pg.evaluate(MISURA)
        veri = [x for x in m if not x['piu']]; piu = [x for x in m if x['piu']]
        if larg == 360:
            ok(len(veri) == 1 and veri[0]['t'].startswith('Pranzo') and len(piu) == 1, '360: si vedono il pranzo e un riquadro per le lezioni sovrapposte (%s)' % m)
            ok(piu and piu[0]['t'] == '6', '360: il riquadro conta le 6 lezioni (%s)' % (piu[0]['t'] if piu else None))
            ok(min(x['w'] for x in m) >= 24, '360: nessun riquadro sotto i 24 px di larghezza (min %d px; prima 6)' % min(x['w'] for x in m))
            nome = pg.locator('.gr-col.oggi .gr-piu').get_attribute('aria-label') or ''
            ok('6' in nome and '10:00' in nome and 'giorno' in nome, '360: il riquadro ha un nome che dice cosa fa (%r)' % nome)
            pg.locator('.gr-col.oggi .gr-piu').click()
            pg.wait_for_selector('main[data-scheda=calgiorno]')
            n = pg.evaluate("() => [...document.querySelectorAll('.gr-ev')].filter(b => /Lezione/.test(b.textContent)).length")
            ok(n == 6, '360: il riquadro apre il giorno, dove ci sono tutte le 6 lezioni (%d)' % n)
        else:
            ok(len(veri) == 7 and not piu, '1280: tutte le 7 voci, nessun «+N» (%d, %d)' % (len(veri), len(piu)))
        ok(not pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1"), '%d: niente scorrimento orizzontale' % larg)
        ctx.close()
    b.close()
srv.shutdown()
ok(not err, 'nessun errore JS: %s' % err[:3])
print('TUTTO OK' if not fallimenti else 'FALLITI: %d' % fallimenti)
sys.exit(1 if fallimenti else 0)
