"""U-199 (09/12): il «Richiamo finale» scritto in una sessione si salvava nella sessione ma non si rileggeva da nessuna
parte. Ora «Concludi richiamo» lo salva anche come appunto («Richiamo finale · data»), collegato al primo passo della
sessione, con un avviso che lo apre. Riscriverlo e concluderlo di nuovo aggiorna lo stesso appunto (niente doppioni);
un richiamo vuoto non crea appunti."""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, _ = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', os.path.join(QUI, '..', 'dist'))))
URL = ruolo_url('http://127.0.0.1:%d/index.html' % srv.server_address[1], 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

SESSIONE = """async (id) => { await caricaMotoreStudio(); for (const r of Stato.tutti('sessioneora')) Stato.elimina(r.id);
  Stato.salva({ id, type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 15, obiettivo: 'ordinaria', voci: [
    { tipo: 'scheda', scelta: 'studio', titolo: 'Studio preparatorio', sotto: 'Leggi', min: 10, fatto: true, k: 'B2.2' },
    { tipo: 'richiamo', scelta: 'richiamo', titolo: 'Richiamo finale', sotto: 'Tre idee senza guardare', min: 5, metodo: 'richiamo' }] }, true);
  Timer.avvia({ titolo: 'Studia ora', durata: 15, sessioneOra: id }); StudiaOraUI.sessione(); }"""
RICH = "() => Stato.tutti('appunto').filter(a => a.id.startsWith('ap-rich-') && !a.deleted).map(a => ({ t: a.titolo, x: a.testo, sub: a.sub }))"

def richiamo(pg, testo):
    pg.evaluate("() => { window.__avvisi = []; }")
    pg.get_by_role('button', name='Richiamo finale', exact=True).click()
    pg.get_by_role('textbox', name='Testo del richiamo finale', exact=True).fill(testo)
    pg.get_by_role('button', name='Concludi richiamo', exact=True).click()
    pg.wait_for_function("() => !document.querySelector('[aria-label=\"Testo del richiamo finale\"]')")

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}); pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { const a = window.avviso; window.avviso = (t, ...r) => { (window.__avvisi = window.__avvisi || []).push(String(t)); return a(t, ...r); }; }")
    pg.evaluate(SESSIONE, 'sor-u199')
    richiamo(pg, 'ATP, energia, trasporto. Domanda: perché serve il gradiente?')
    r = pg.evaluate(RICH)
    ok(len(r) == 1 and r[0]['x'].startswith('ATP, energia') and r[0]['t'].startswith('Richiamo finale') and r[0]['sub'] == 'B2.2',
       'concluso, il richiamo diventa un appunto collegato al passo della sessione (%s)' % r)
    ok('Richiamo salvato negli Appunti.' in pg.evaluate("() => window.__avvisi"), 'un avviso dice dove ritrovarlo')
    # a sessione finita il richiamo non si riapre dall'interfaccia: la stessa sessione riscritta passa dalla funzione
    pg.evaluate("() => RichiamoFinale.daRichiamo('sor-u199', 'ATP, energia, trasporto, pompa sodio-potassio.', 'B2.2')")
    r = pg.evaluate(RICH)
    ok(len(r) == 1 and 'pompa sodio-potassio' in r[0]['x'], 'stessa sessione riscritta: stesso appunto aggiornato, niente doppioni (%d)' % len(r))
    pg.evaluate("() => document.querySelectorAll('.foglio-sfondo, .visore').forEach(x => x.remove())")
    pg.evaluate(SESSIONE, 'sor-u199b')
    richiamo(pg, '   ')
    ok(len(pg.evaluate(RICH)) == 1, 'un richiamo vuoto non crea appunti')
    b.close()

print('U-199: %d controlli falliti' % len(err) if err else 'TUTTO OK U-199')
raise SystemExit(1 if err else 0)
