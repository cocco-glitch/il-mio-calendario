"""U-175 (09/12, scelta dell'utente): nessun testo visibile sotto 12 px a 360 px, e le viste del calendario restano senza
scorrimento orizzontale. Misura in Chromium la dimensione calcolata di ogni elemento con testo proprio, nelle schede principali
(Oggi, Calendario in Mese/Settimana/Giorno/Agenda, Studio, Appunti, Altro), con l'aspetto normale e con il pilota acceso."""
import os
from playwright.sync_api import sync_playwright
from comune import servi

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = 'http://127.0.0.1:%d/index.html' % srv.server_address[1]
err, js = [], []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

MINIMI = r"""() => {
  const piccoli = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!el.childNodes.length || ['SCRIPT', 'STYLE', 'SVG', 'svg', 'TEXT', 'text'].includes(el.tagName)) continue;
    if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || el.closest('[hidden], details:not([open]) > :not(summary)')) continue;
    const z = parseFloat(getComputedStyle(document.getElementById('app') || document.body).zoom) || 1;
    const px = parseFloat(cs.fontSize);
    if (px < 12) piccoli.push(px + 'px «' + el.textContent.trim().slice(0, 18) + '» .' + [...el.classList].join('.'));
  }
  return [...new Set(piccoli)].slice(0, 8);
}"""
LARGO = "() => document.documentElement.scrollWidth - innerWidth"

with sync_playwright() as p:
    b = p.chromium.launch()
    for pilota in (False, True):
        pg = b.new_page(viewport={'width': 360, 'height': 800}); pg.on('pageerror', lambda e: js.append(str(e)))
        pg.goto(URL); pg.wait_for_selector('.tabbar')
        if pilota:
            pg.evaluate("localStorage.setItem('imc-quiz-preferenze', JSON.stringify({ pilota: true }))"); pg.reload(); pg.wait_for_selector('.tabbar')
        nome = 'pilota' if pilota else 'normale'
        for scheda, vista in [('oggi', None), ('cal', 'mese'), ('cal', 'settimana'), ('cal', 'giorno'), ('cal', 'agenda'), ('studio', None), ('appunti', None), ('altro', None)]:
            pg.evaluate("([s, v]) => vai(s, v || undefined)", [scheda, vista])
            pg.wait_for_function("([s, v]) => UI.scheda === s && (!v || UI.vista === v) && document.querySelector('main > *')", arg=[scheda, vista])
            dove = scheda + ('/' + vista if vista else '')
            ok(not pg.evaluate(MINIMI) , '%s · %s: nessun testo sotto 12 px (%s)' % (nome, dove, pg.evaluate(MINIMI)))
            ok(pg.evaluate(LARGO) <= 1, '%s · %s: niente scorrimento orizzontale a 360 px (+%d px)' % (nome, dove, pg.evaluate(LARGO)))
        pg.close()
    ok(not js, 'nessun errore JS: %s' % js[:2])
    b.close()
print('TUTTO OK' if not err else 'FALLITI: %d' % len(err))
raise SystemExit(1 if err else 0)
