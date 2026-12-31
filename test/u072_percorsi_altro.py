"""U-072: i testi che dicono «vai in Altro › …» portano a un posto che esiste.
Legge dal JS spedito (dist/*.js) ogni percorso «Altro › Gruppo [› Scheda]» (anche con →) e lo verifica nell'app:
il gruppo è uno dei gruppi di Altro e la scheda, se c'è, è un titolo di quella pagina. Prima: «Altro → Spiegazioni AI»
(sta in Studio e AI), «Altro → Google Drive» e «Altro → Drive» (stanno in Dati e backup), «Collega Google Drive da Altro.».
"""
import os, re, sys, glob
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
DIST = os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))
srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# dopo «Altro ›» si prende il testo fino a fine stringa; le parti si separano con › o →.
# 'Altro › ' + g[1] (etichette della ricerca, costruite dai nomi veri dei gruppi) non ha testo dopo: non si controlla.
RE = re.compile(r"Altro\s*[→›]\s*([^\s'\"`][^'\"`]{0,89})")
percorsi, vaghi = set(), []
for f in glob.glob(os.path.join(DIST, '*.js')):
    t = open(f, encoding='utf-8').read()
    for m in RE.finditer(t):
        parti = [x.strip() for x in re.split(r'\s*[→›]\s*', m.group(1))]
        percorsi.add((parti[0], parti[1] if len(parti) > 1 else ''))
    vaghi += [os.path.basename(f) for _ in re.finditer(r"Collega Google Drive da Altro\.", t)]
ok(len(percorsi) >= 4, 'trovati i percorsi «Altro › …» nel JS spedito (%d: %s)' % (len(percorsi), sorted(percorsi)))
ok(not vaghi, 'nessun «Collega Google Drive da Altro.» senza dire dove (%s)' % vaghi)

SEZ = {'Aspetto': 'aspetto', 'Studio e AI': 'studio', 'Calendario e notifiche': 'calendario', 'Dati e backup': 'dati'}
# 19/12: il pilota delle Impostazioni (sempre attivo) mette il titolo nella riga della piega con un sottotitolo (<small>): conta il titolo
# 27/12 (N59): vale anche una riga che apre un foglio («Barra e vista iniziale»): il nome è la prima parte dell'etichetta
TITOLI = """() => [...document.querySelectorAll('main section.card button[aria-label]')].map(x => x.ariaLabel.split(':')[0].trim()).concat([...document.querySelectorAll('main section.card > h2, main details > summary')].map(x => ((x.matches('summary') && x.querySelector(':scope > span')?.firstChild?.textContent) || x.textContent).trim()))"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pagina_err = []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    pg.evaluate("vai('altro')"); pg.wait_for_selector('.riga-gruppo')
    gruppi = pg.evaluate("() => [...document.querySelectorAll('.riga-gruppo')].map(b => b.textContent)")
    for g in SEZ: ok(any(x.startswith(g) for x in gruppi), 'Altro ha il gruppo «%s»' % g)
    titoli, pulsanti = {}, {}   # 26/12: l'ultimo passo può essere un pulsante, ma col suo nome esatto e già in vista, senza pieghe da aprire («Copie automatiche»)
    for g, k in SEZ.items():
        pg.evaluate("k => { UI.altroSez = k; vai('altro'); }", k)
        pg.wait_for_function("() => document.querySelectorAll('main section.card').length > 0")
        titoli[g] = pg.evaluate(TITOLI)
        pulsanti[g] = pg.evaluate("() => [...document.querySelectorAll('main button')].filter(b => b.checkVisibility()).map(b => b.textContent.trim())")
    for g0, s in sorted(percorsi):
        g = next((x for x in SEZ if g0.startswith(x)), None)   # il testo può continuare dopo il nome («… per usare gli allegati»)
        ok(g is not None, '«Altro › %s»: è un gruppo di Altro (gruppi: %s)' % (g0, list(SEZ)))
        if g and s: ok(any(s.startswith(t) for t in titoli[g] if t) or s.rstrip('.') in pulsanti[g], '«Altro › %s › %s»: la scheda c\'è (%s)' % (g, s, titoli[g]))
    ok(not pagina_err, 'nessun errore in pagina (%s)' % pagina_err[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
