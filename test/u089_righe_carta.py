"""U-089 (parte S): un solo lettore delle righe-carta per appunti, quiz dagli appunti e import Markdown.
- «a::b» senza spazi diventa una carta (prima ignorato, mentre «a :: b» sì);
- i segnaposto dei modelli di appunto («domanda :: risposta», «simbolo :: significato», «{{formula}}», «{{…}}») non diventano carte;
- un appunto nuovo da modello non crea nessuna carta finché non lo si riempie.
Prima i tre lettori erano tre regex diverse (Appunti.estraiCarte, Neuro.cloze, ImportaCarte.daMarkdown)."""
import sys, json
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete

srv, BASE = servi()
err, fallimenti = [], 0
def ok(c, m):
    global fallimenti
    print(('  ok  ' if c else '  FAIL ') + m)
    if not c: fallimenti += 1

TESTO = '\n'.join(['# Mitocondrio', 'Cosa produce il mitocondrio?::ATP', '- Organello :: mitocondrio', 'Il {{nucleo}} contiene il DNA',
                   '- domanda :: risposta', '- domanda-spunto? :: risposta', '- simbolo :: significato', '- {{formula}}',
                   '- Il catalizzatore è {{…}}', '- Errore che ho fatto :: cosa ricordare la prossima volta', 'a ::: b', 'solo testo'])

with sync_playwright() as p:
    ctx = p.chromium.launch().new_context(viewport={'width': 360, 'height': 780}, locale='it-IT')
    chiudi_rete(ctx)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar')
    ap = pg.evaluate("t => Appunti.estraiCarte(t).map(c => [c.f, c.r])", TESTO)
    ok(ap == [['Cosa produce il mitocondrio?', 'ATP'], ['Organello', 'mitocondrio'], ['Il {{nucleo}} contiene il DNA', '']],
       'appunti: 3 carte vere, «a::b» compreso, nessun segnaposto (%s)' % json.dumps(ap, ensure_ascii=False))
    nq = pg.evaluate("t => Neuro.cloze(t, { max: 50 }).map(d => d.q)", TESTO)
    ok(len(nq) == 3 and 'Cosa produce il mitocondrio?' in nq and not any('domanda' == q or 'simbolo' == q for q in nq),
       'quiz dagli appunti: le stesse 3 domande (%s)' % json.dumps(nq, ensure_ascii=False))
    md = pg.evaluate("async () => (await caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined'), ImportaCarte.leggi('x.md', 'Capitale d\\'Italia::Roma\\nH2O :: acqua\\ndomanda :: risposta')).carte.map(c => [c.f, c.r])")
    ok(md == [["Capitale d'Italia", 'Roma'], ['H2O', 'acqua']], 'import .md: «a::b» letto, segnaposto scartato (%s)' % json.dumps(md, ensure_ascii=False))
    # ogni modello di appunto, appena creato, non dà nessuna carta
    vuoti = pg.evaluate("() => MODELLI_APPUNTO.map(m => [m.id, Appunti.estraiCarte(m.testo).length])")
    ok(all(n == 0 for _, n in vuoti), 'i %d modelli di appunto appena creati non danno carte (%s)' % (len(vuoti), vuoti))
    ok(not err, 'nessun errore JS: %s' % err[:3])
srv.shutdown()
print('TUTTO OK' if not fallimenti else 'FALLITI: %d' % fallimenti)
sys.exit(1 if fallimenti else 0)
