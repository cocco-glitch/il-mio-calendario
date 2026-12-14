"""F4 della fusione (14/12, intervento 12): nel «Richiamo finale» la domanda d'esame scritta con la sua risposta diventa una
flashcard del sotto-step (riga «domanda :: risposta» nell'appunto del richiamo, U-199). Solo la domanda, senza risposta: niente carta.
Il foglio sta nel chunk richiamo.js, caricato al primo uso. Esempi di due materie (fisiologia in italiano, fisica in inglese), 360 px."""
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
  document.querySelectorAll('.foglio-sfondo, .visore').forEach(x => x.remove());
  Stato.salva({ id, type: 'sessioneora', updatedAt: 0, inizio: Date.now(), minuti: 15, obiettivo: 'ordinaria', voci: [
    { tipo: 'scheda', scelta: 'studio', titolo: 'Studio preparatorio', sotto: 'Leggi', min: 10, fatto: true, k: 'B2.2' },
    { tipo: 'richiamo', scelta: 'richiamo', titolo: 'Richiamo finale', sotto: 'Tre idee senza guardare', min: 5, metodo: 'richiamo' }] }, true);
  Timer.avvia({ titolo: 'Studia ora', durata: 15, sessioneOra: id }); StudiaOraUI.sessione(); }"""
CARTE = "(id) => { const a = Stato.prendi('ap-rich-' + Carte.hash(id)); const m = a && 'mz-ap-' + a.id.replace(/^ap-/, ''); return a ? { testo: a.testo, carte: Carte.carte().filter(c => c.mazzo === m).map(c => [c.f, c.r]) } : null; }"

def richiamo(pg, testo, q, r):
    pg.get_by_role('button', name='Richiamo finale', exact=True).click()
    pg.get_by_role('textbox', name='Testo del richiamo finale', exact=True).fill(testo)
    pg.get_by_role('textbox', name='La tua domanda d’esame', exact=True).fill(q)
    pg.get_by_role('textbox', name='Risposta alla tua domanda', exact=True).fill(r)
    larga = pg.evaluate("() => document.documentElement.scrollWidth")
    pg.get_by_role('button', name='Concludi richiamo', exact=True).click()
    pg.wait_for_function("() => !document.querySelector('[aria-label=\"Testo del richiamo finale\"]')")
    return larga

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 800}); pg = ctx.new_page()
    pg.on('pageerror', lambda e: err.append(str(e)))
    chunk = []; pg.on('request', lambda r: chunk.append(r.url) if 'richiamo.js' in r.url else None)
    pg.goto(URL); pg.wait_for_selector('.tabbar')
    pg.evaluate("() => { const a = window.avviso; window.avviso = (t, ...r) => { (window.__avvisi = window.__avvisi || []).push(String(t)); return a(t, ...r); }; }")
    ok(not chunk, 'richiamo.js non si carica all\'avvio')
    pg.evaluate(SESSIONE, 'sor-f4a')
    larga = richiamo(pg, 'Pompa sodio-potassio, gradiente, potenziale di riposo.', 'Quanti ioni sodio porta fuori la pompa?', '3 ioni sodio fuori, 2 potassio dentro')
    ok(len(chunk) == 1, 'richiamo.js caricato al primo uso')
    ok(larga <= 360, '360 px: foglio senza scorrimento orizzontale (%d)' % larga)
    r = pg.evaluate(CARTE, 'sor-f4a')
    ok(r and r['testo'].startswith('Pompa sodio-potassio') and '## La mia domanda d’esame' in r['testo'], 'l\'appunto tiene il richiamo e la domanda (%r)' % (r and r['testo'][-90:]))
    ok(r and r['carte'] == [['Quanti ioni sodio porta fuori la pompa?', '3 ioni sodio fuori, 2 potassio dentro']], 'la domanda diventa una flashcard (%s)' % (r and r['carte']))
    ok('Richiamo salvato negli Appunti, con la tua domanda come flashcard.' in pg.evaluate("() => window.__avvisi || []"), 'l\'avviso lo dice')
    # «::» nella domanda non spezza la carta; inglese
    pg.evaluate(SESSIONE, 'sor-f4b')
    richiamo(pg, 'Newton laws, momentum.', 'What does F :: m a mean?', 'force equals mass times acceleration')
    r = pg.evaluate(CARTE, 'sor-f4b')
    ok(r and r['carte'] == [['What does F : m a mean?', 'force equals mass times acceleration']], '«::» nella domanda ripulito: una sola carta (%s)' % (r and r['carte']))
    # solo la domanda: niente carta
    pg.evaluate(SESSIONE, 'sor-f4c')
    richiamo(pg, 'Entropia e secondo principio.', 'Perché l\'entropia cresce?', '')
    r = pg.evaluate(CARTE, 'sor-f4c')
    ok(r and r['carte'] == [] and '## La mia domanda' not in r['testo'], 'senza risposta: niente carta, appunto normale (%s)' % (r and r['carte']))
    b.close()

print('\nFALLITI %d' % len(err) if err else '\nTUTTO OK')
raise SystemExit(1 if err else 0)
