"""U-140: aprire «Preparazione» non riempie più la console né la rete di errori.
Prima: un console.warn per ogni scheda senza banca (238) e 10 risposte 404 (file della scheda, poi banca della materia
e banca dello step, per ogni step/materia che non ha domande pubblicate). Ora il build scrive studio/banca/schede.json,
l'app chiede solo le schede che ci sono e la Preparazione lascia un solo avviso riassuntivo.
Controllo di ripiego: senza l'indice (file irraggiungibile) il riepilogo resta uguale, come prima.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

# riepilogo finale: con schede e concetti (un primo disegno può dire «0 di 0» prima che i dati del piano siano pronti)
RIEPILOGO = "() => /Programma: \\d+ di [1-9]\\d* schede[\\s\\S]*Padronanza verificata: \\d+ di [1-9]\\d* concetti/.test(document.querySelector('.preparazione')?.innerText || '')"
CIFRE = "() => document.querySelector('.preparazione').innerText.match(/Programma: .*|Padronanza verificata: .*/g).join(' | ')"

def apri(b, senza_indice=False):
    ctx = b.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
    chiudi_rete(ctx, forza=True)
    if senza_indice: ctx.route('**/studio/banca/schede.json', lambda r: r.abort())
    pg = ctx.new_page(); cons, http, chieste, pagina_err = [], [], [], []
    pg.on('pageerror', lambda e: pagina_err.append(str(e)))
    esito = lambda r: 'gsi/client' in r.url and google.append(1); google = []; pg.on('requestfinished', esito); pg.on('requestfailed', esito)
    pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
    for _ in range(200):   # 26/12: senza rete la libreria di Google lascia un errore in console, che non è della Preparazione: prima di ascoltare si aspetta il suo esito
        if google: break
        pg.wait_for_timeout(50)
    pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    pg.on('console', lambda m: m.type in ('warning', 'error') and cons.append(m.text[:200]))
    pg.on('response', lambda r: r.status >= 400 and http.append('%d %s' % (r.status, r.url.replace(BASE, ''))))
    pg.on('request', lambda r: '/studio/banca/' in r.url and chieste.append(r.url.replace(BASE, '')))
    pg.evaluate("() => apriPreparazione()")
    pg.wait_for_function(RIEPILOGO, timeout=90000)
    cifre = pg.evaluate(CIFRE)
    ctx.close()
    return cons, http, chieste, cifre, pagina_err

with sync_playwright() as p:
    b = p.chromium.launch()
    cons, http, chieste, cifre, pe = apri(b)
    ok(not http, 'nessuna risposta di errore dal server (%d: %s)' % (len(http), http[:4]))
    ok(len(cons) <= 1, 'al massimo un avviso in console, non uno per scheda (%d)' % len(cons))
    ok(not cons or 'schede senza domande' in cons[0], 'l\'avviso rimasto è il riassunto con il numero di schede (%s)' % cons[:1])
    ok(not any('banca-step-1' in u or '/scheda/C-1.' in u for u in chieste), 'nessuna richiesta per lo step 1, che non ha domande pubblicate')
    ok(any(u.endswith('studio/banca/schede.json') for u in chieste), 'l\'app legge l\'indice delle schede pubblicate')
    ok(not pe, 'nessun errore in pagina (%s)' % pe[:2])
    cons2, http2, chieste2, cifre2, pe2 = apri(b, senza_indice=True)
    ok(cifre2 == cifre, 'senza indice il riepilogo è identico (%s)' % cifre)
    ok(any('banca-step' in u or '/scheda/' in u for u in chieste2), 'senza indice l\'app prova a scaricare come prima')
    propri = [c for c in cons2 if not c.startswith('Failed to load resource')]   # i 404 qui sono attesi: è il comportamento di prima
    ok(len(propri) <= 1, 'anche senza indice un solo avviso dell\'app, non uno per scheda (%d)' % len(propri))
    ok(not pe2, 'senza indice nessun errore in pagina (%s)' % pe2[:2])
    b.close()

srv.shutdown()
if err:
    print('\nFALLITI %d' % len(err)); sys.exit(1)
print('\nTUTTO OK')
