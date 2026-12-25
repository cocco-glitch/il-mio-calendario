"""«Studia ora» e «Preparazione» aperti appena avviata l'app (trovato il 09/12 dalla CI: u200_studia_restringi e
u140_preparazione_quieta rossi, in locale 1 volta su 3). I pacchetti di studio del sito arrivano con una fetch dopo l'avvio:
aperti prima, i fogli leggevano zero materie e il selettore «Materia della sessione» restava con «Tutte le materie».
Ora `Studio.pronto()` si risolve a pacchetti caricati (al massimo 1,5 s) e i due fogli lo aspettano.
Qui la fetch dell'indice dei pacchetti risponde con 1 s di ritardo e il foglio si apre subito dopo l'avvio.
"""
import sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi()
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

OPZIONI = "() => [...(document.querySelector('[aria-label=\"Materia della sessione\"]')?.options || [])].map(o => o.value)"

# il ritardo sta nella pagina: un time.sleep nel gestore di ctx.route bloccherebbe anche i comandi del test (API sincrona)
LENTO = """(() => { const f = window.fetch.bind(window);
  window.fetch = (u, o) => String(u).includes('studio/indice.json') ? new Promise(r => setTimeout(r, 1000)).then(() => f(u, o)) : f(u, o); })()"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for cosa in ('Studia ora', 'Preparazione'):
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', locale='it-IT', timezone_id='Europe/Rome')
        chiudi_rete(ctx, forza=True)
        ctx.add_init_script(LENTO)
        pg = ctx.new_page(); pagina_err = []
        pg.on('pageerror', lambda e: pagina_err.append(str(e)))
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar')
        vuoto = pg.evaluate("() => Studio.pkStep().length === 0")
        ok(vuoto, '%s: all\'apertura i pacchetti del sito non sono ancora arrivati' % cosa)
        if cosa == 'Studia ora':
            pg.evaluate("() => { imp().aiutiVisti = ['adesso', 'oggipiega', 'pianoazioni', 'barra', 'modoesame', 'ripianifica', 'claude-legge', 'restringi']; apriStudiaOra(); }")
            pg.get_by_role('dialog', name='Studia ora', exact=True).wait_for()
            pg.wait_for_function("() => !!document.querySelector('[aria-label=\"Materia della sessione\"]')")
            o = pg.evaluate(OPZIONI)
            ok('C' in o and len(o) >= 3, 'Studia ora: il foglio aperto subito ha già le materie (%s)' % o)
        else:
            pg.evaluate("() => apriPreparazione()")
            pg.wait_for_selector('.preparazione [role=status]')
            pg.wait_for_function("() => !/Leggo le domande/.test(document.querySelector('.preparazione [role=status]').textContent)", timeout=90000)
            st = pg.inner_text('.preparazione [role=status]')
            ok('Nessuna scheda' not in st and 'Dati cambiati' not in st, 'Preparazione: il primo riepilogo ha le schede (%r)' % st)
        ok(not pagina_err, '%s: nessun errore di pagina %s' % (cosa, pagina_err[:2]))
        ctx.close()
    b.close()

srv.shutdown()
print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK')
sys.exit(1 if err else 0)
