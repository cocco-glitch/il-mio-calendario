"""R22 U-147 (08/12), seconda parte: all'avvio il controllo dei promemoria (`controllaAvvisi`) e la riprogrammazione
delle notifiche (`Notifiche.programma`) giravano nello stesso compito del primo disegno e lo allungavano.
Ora partono dopo il primo fotogramma. Controlli:
1. un promemoria scattato mentre l'app era chiusa compare ancora all'apertura, con «Apri»;
2. compare dopo il primo fotogramma della schermata, non nello stesso compito del disegno;
3. il controllo periodico (ogni 30 s) resta attivo."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, attendi_async

root = os.environ.get('IMC_TEST_DIST', os.path.abspath('dist'))
srv, _ = servi(root)
url = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# Prima che parta l'app: segno quando la schermata ha il primo contenuto, quando passa il fotogramma dopo,
# e se il primo avviso arriva prima o dopo quel fotogramma. Conto anche gli intervalli da 30 s.
SPIA = r"""
window.__spia = { contenuto: false, fotogramma: false, avvisoPrimaDelFotogramma: null, intervalli30: 0 };
const si = window.setInterval;
window.setInterval = function (fn, ms, ...r) { if (ms === 30000) window.__spia.intervalli30++; return si.call(window, fn, ms, ...r); };
new MutationObserver(() => {
  const s = window.__spia;
  if (!s.contenuto && document.querySelector('.tabbar')) { s.contenuto = true; requestAnimationFrame(() => { s.fotogramma = true; }); }
  if (s.avvisoPrimaDelFotogramma === null && document.querySelector('#avvisi .avviso')) s.avvisoPrimaDelFotogramma = !s.fotogramma;
}).observe(document, { childList: true, subtree: true });
"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    ctx.route('https://**/*', lambda r: r.abort())
    pg = ctx.new_page()
    pg.goto(url); pg.wait_for_selector('.tabbar'); pg.wait_for_timeout(500)
    pg.evaluate("""() => { const n = Date.now();
      Stato.salva({ id: 'avv-ev', type: 'evento', updatedAt: 0, titolo: 'Lezione avvio', inizio: dtStr(new Date(n + 5 * 60000)), fine: dtStr(new Date(n + 65 * 60000)), tuttoIlGiorno: false, promemoria: [10] }); }""")
    pg.wait_for_timeout(800)   # il salvataggio arriva su IndexedDB
    pg.evaluate("() => localStorage.setItem('imc-ultimo-controllo', String(Date.now() - 10 * 60000))")
    pg.add_init_script(SPIA)
    pg.reload()
    try: attendi_async(pg, "async () => Array.from(document.querySelectorAll('#avvisi .avviso')).some(e => /Lezione avvio/.test(e.textContent))"); trovato = True
    except Exception: trovato = False
    ok(trovato, '1: il promemoria scattato ad app chiusa compare all\'apertura')
    ok(pg.locator('#avvisi .avviso', has_text='Lezione avvio').get_by_role('button', name='Apri', exact=True).count() >= 1, '1: con il pulsante «Apri»')
    s = pg.evaluate('() => window.__spia')
    ok(s['avvisoPrimaDelFotogramma'] is False, '2: l\'avviso arriva dopo il primo fotogramma (%s)' % s)
    ok(s['intervalli30'] >= 1, '3: il controllo ogni 30 s è attivo (%s)' % s['intervalli30'])
    b.close()

srv.shutdown()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI' % len(err)))
raise SystemExit(1 if err else 0)
