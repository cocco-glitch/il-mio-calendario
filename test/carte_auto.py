"""F4 (fusione, intervento 11): modo «Auto» delle flashcard. Il modo segue la memoria FSRS della carta:
stabilità < 3 giorni (o carta nuova) → Scelta, < 10 → Gira, ≥ 10 → Scrivi; l'etichetta dice quale modo tocca.
Il predefinito resta Gira; «Auto» si sceglie nel segmentato (4 voci a 360 px senza scorrimento) e resta ricordato.
Carte di due materie (biologia in italiano, fisica in inglese)."""
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CARTE = [('osmosi', 'passaggio di solvente attraverso una membrana'), ('mitosi', 'divisione del nucleo in due nuclei uguali'),
         ('Newton second law', 'F = m a'), ('kinetic energy', 'one half m v squared')]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 780}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); perr = []
    pg.on('pageerror', lambda e: perr.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("""(carte) => { Stato.salva({ id: 'mz-auto', type: 'mazzo', updatedAt: 0, nome: 'Mazzo misto' }, true);
      carte.forEach(([f, r], k) => Stato.salva({ id: 'cr-auto-' + k, type: 'carta', updatedAt: 0, mazzo: 'mz-auto', f, r }, true));
      const oggi = ymd(new Date());
      for (const [k, s] of [[1, 5], [2, 20], [3, 2]]) Stato.salva({ id: 'mem-cr-cr-auto-' + k, type: 'memoria', updatedAt: 0, er: 'carta', d: 5, s, due: oggi, ultimo: '2026-11-01', n: 3, lapsi: 0 }, true); }""", CARTE)
    apri = "(k) => avviaCarte(undefined, 'Auto', { coda: Carte.voci(['mz-auto']).filter(v => !v.rev && v.c.id === 'cr-auto-' + k) })"
    pg.evaluate(apri, 0); pg.wait_for_selector('.carte-modi')
    ok(pg.locator('.carte-modi button.attivo').last.inner_text() == 'Gira', 'predefinito: Gira')
    ok(pg.locator('.carte-modi').last.locator('button').all_inner_texts() == ['Auto', 'Gira', 'Scelta', 'Scrivi'], '4 voci nel segmentato')
    m = pg.evaluate("() => { const s = [...document.querySelectorAll('.carte-modi')].pop(); return [s.scrollWidth, s.clientWidth, document.documentElement.scrollWidth]; }")
    ok(m[0] <= m[1] and m[2] <= 360, '360 px: segmentato senza scorrimento (%s)' % m)
    pg.locator('.carte-modi').last.locator('button', has_text='Auto').click()
    ok(pg.evaluate("imp().modoCarte") == 'auto', '«Auto» resta ricordato')
    def modo(k):
        pg.evaluate("() => document.querySelectorAll('.carte-area').forEach(a => a.dataset.vecchia = '1')")
        pg.evaluate(apri, k); pg.wait_for_selector('.carte-area:not([data-vecchia]) .carta-mazzo')
        area = pg.locator('.carte-area:not([data-vecchia])').last
        return [area.locator('.carta-mazzo').inner_text(), area.locator('.carte-opzioni').count(), area.locator('.carte-mostra').count(), area.locator('input, textarea').count()]
    e = modo(0); ok(e[0].endswith('· scelta') and e[1] == 1, 'carta nuova (biologia) → Scelta (%s)' % e)
    e = modo(3); ok(e[0].endswith('· scelta') and e[1] == 1, 'stabilità 2 giorni (fisica) → Scelta (%s)' % e)
    e = modo(1); ok(e[0].endswith('· gira') and e[2] == 1, 'stabilità 5 giorni → Gira (%s)' % e)
    e = modo(2); ok(e[0].endswith('· scrivi') and e[3] >= 1, 'stabilità 20 giorni (fisica) → Scrivi (%s)' % e)
    pg.evaluate("() => { const i = imp(); i.modoCarte = 'gira'; Stato.salva(i, true); }")
    e = modo(2); ok(not e[0].endswith('· scrivi') and e[2] == 1, 'con Gira scelto a mano: niente etichetta del modo, si gira (%s)' % e)
    ok(not perr, 'nessun errore in pagina (%s)' % perr[:2])
    b.close()
srv.shutdown()
print('\nFALLITI %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
