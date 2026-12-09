"""U-139 (09/12): l'avviso di fine sessione del timer diceva sempre «25 minuti». Già corretto da D19/v0.15 (durata vera);
restava un difetto: dopo «Riduci il tempo» la durata è frazionaria e l'avviso scriveva «1.5 minuti». Ora minuti interi.
Orologio controllato (niente attese fisse)."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
AVVISI = "() => [...document.querySelectorAll('.avviso')].map(x => x.textContent).join(' | ')"
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 360, 'height': 800}); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.clock.install(time='2026-12-09T10:00:00')
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_function("() => typeof vai === 'function'")
    # 1) durata scelta: l'avviso dice quella, non 25
    pg.evaluate("() => Timer.avvia({ titolo: 'Prova', durata: 7 })")
    pg.clock.run_for(7 * 60 * 1000 + 2000)
    pg.wait_for_function("() => [...document.querySelectorAll('.avviso')].some(x => x.textContent.includes('Fine sessione'))")
    a = pg.evaluate(AVVISI)
    ok('Fine sessione: 7 minuti' in a and '25 minuti' not in a, 'durata 7: l\'avviso dice 7 minuti (%s)' % a[:120])
    pg.evaluate("() => { Timer.ferma && Timer.ferma(); localStorage.removeItem('imc-timer'); document.querySelectorAll('.avviso').forEach(x => x.remove()); }")
    # 2) dopo la riduzione la durata è frazionaria: l'avviso usa minuti interi
    pg.evaluate("() => Timer.avvia({ titolo: 'Prova 2', durata: 10, sessioneOra: 'sor-u139' })")
    pg.clock.run_for(30 * 1000)
    pg.evaluate("() => Timer.riduciSessione('sor-u139', 1)")   # 0,5 min trascorsi + 1 = 1,5 min
    pg.clock.run_for(70 * 1000)
    pg.wait_for_function("() => [...document.querySelectorAll('.avviso')].some(x => x.textContent.includes('Fine sessione'))")
    a = pg.evaluate(AVVISI)
    ok('Fine sessione: 2 minuti' in a and '1.5' not in a, 'durata ridotta a 1,5: l\'avviso dice 2 minuti, non 1.5 (%s)' % a[:120])
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('U-139: %d controlli falliti' % len(err) if err else 'TUTTO OK U-139')
raise SystemExit(1 if err else 0)
