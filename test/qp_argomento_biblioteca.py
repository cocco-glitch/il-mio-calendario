"""09/12 (trovato con U-156): nella Biblioteca «Quiz» su un argomento dell'indice (tasto o tocco lungo) apriva un foglio VUOTO
se il chunk fonti-studio non era ancora caricato: conMappa usava FontiStudio, l'errore restava muto. Ora conMappa carica il
chunk da sé e, se la strada diretta fallisce, il foglio mostra il menu dei modi invece di restare vuoto."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 360, 'height': 800}, bypass_csp=True); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); pg.wait_for_selector('.tabbar')
    pg.evaluate("""() => Stato.salva({ id: 'lb-qpb', type: 'libro', updatedAt: 0, nome: 'Bio QPB', materia: 'Biologia', fonte: 'auto', mappa: null,
      indice: [{ capitolo: '1.1 Membrana', pagina: 2 }, { capitolo: '1.2 Nucleo', pagina: 4 }], pdf: [{ nome: 'bio.pdf', id: 'locale-qpb', versione: 'v1', pagine: 13 }] }, true)""")
    ok(pg.evaluate("typeof FontiStudio === 'undefined'"), 'all’avvio il chunk fonti-studio non c’è (come aprendo la Biblioteca)')
    pg.evaluate("() => MenuLungo.argomento(Stato.prendi('lb-qpb'), 1, () => {}, () => {}).find(v => v.t === 'Quiz').f()")
    try: pg.wait_for_function("() => [...document.querySelectorAll('.qp')].some(x => x.textContent.trim().length > 0)", timeout=8000); pieno = True
    except Exception: pieno = False
    t = pg.locator('.qp').first.inner_text() if pg.locator('.qp').count() else ''
    ok(pieno and '1.2 Nucleo' in t and 'Dall’indice del libro' in t, 'il foglio Quiz non è vuoto: titolo dell’argomento e modi (%s)' % t.replace('\n', ' | ')[:160])
    pg.locator('.qp .voce-lista', has_text='Dall’indice del libro').click()
    pg.locator('.qp-indice .voce-lista', has_text='Nucleo').click()
    try: pg.wait_for_function("() => [...document.querySelectorAll('.qp [role=status]')].some(x => x.textContent.trim())", timeout=15000)
    except Exception: pass
    s = ' '.join(pg.locator('.qp [role=status]').all_inner_texts())
    ok('FontiStudio' not in s and ('PDF' in s or 'pagina' in s), 'scegliendo il capitolo un messaggio leggibile, non un ReferenceError (%s)' % s)
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()

print('Quiz da argomento della Biblioteca: %d controlli falliti' % len(err) if err else 'TUTTO OK quiz da argomento della Biblioteca')
raise SystemExit(1 if err else 0)
