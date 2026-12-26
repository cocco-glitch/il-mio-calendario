"""26/12/2026: mazzi in due finestre. «Rinomina» e l'importazione di una cartella di Drive salvavano la copia del mazzo presa prima dell'attesa: un mazzo eliminato
altrove tornava, e ciò che era cambiato intanto («Tieni», il nome) andava perso.
- M1 rinomina: il resto cambiato altrove resta, il nome è quello scritto qui; - M2 rinomina di un mazzo eliminato altrove: non torna, e lo dice;
- M3 cartella di Drive in importazione: il nome cambiato altrove resta; - M4 cartella eliminata a metà importazione: non torna e non crea sotto-mazzi orfani, nemmeno se sparisce mentre si scarica un file;
- M5 «Aggiorna da Drive» su un mazzo eliminato mentre scarica: nessuna carta orfana, e lo dice. Drive finto. Uso: python3 test/mazzi_due_finestre.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:300]))
    if not c: err.append(m)
VIVI = "() => ({ mazzi: Stato.tutti('mazzo').filter(m => !m.deleted && !m.id.startsWith('mz-pg-')).map(m => [m.nome, !!m.tenuto]), carte: Stato.tutti('carta').filter(c => !c.deleted && (c.mazzo === 'mz-x' || !Stato.prendi(c.mazzo))).length })"
with sync_playwright() as p:
    b = p.chromium.launch()
    def due(**k):
        c = b.new_context(bypass_csp=True, viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(c); l = []
        for i in range(2):
            pg = c.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(BASE + 'index.html'); pg.wait_for_selector('.tabbar'); l.append(pg)
        l[0].evaluate("m => Stato.salva({ id: 'mz-x', type: 'mazzo', updatedAt: 0, nome: 'Vecchio', ...m })", k); l[1].wait_for_function("() => Stato.prendi('mz-x')")
        l[0].evaluate("""() => { window.serveGoogle = () => false; Drive.elencaCompleti = () => new Promise(k => { window.__via = () => k([{ id: 'f1', name: 'Uno.txt', mimeType: 'text/plain' }, { id: 'f2', name: 'Due.txt', mimeType: 'text/plain' }]); });
          Drive.scaricaTesto = async id => { window.__sc = (window.__sc || 0) + 1; if (window.__ferma) await new Promise(k => { window.__via = k; }); return 'domanda ' + id + '\\trisposta ' + id; }; }"""); return l
    def altrove(z, a, js, arriva): z.evaluate(js); a.wait_for_function(arriva)
    ELIMINA = ("() => Stato.elimina('mz-x')", "() => !Stato.prendi('mz-x')")
    pari = lambda a, z: (a.evaluate('() => Stato.scritto()'), z.wait_for_function("t => JSON.stringify((%s)()) === t" % VIVI, arg=a.evaluate("() => JSON.stringify((%s)())" % VIVI)), a.evaluate(VIVI))[2]
    def rinomina(a, z, cosa):
        a.evaluate("() => { opzioniMazzo(Stato.prendi('mz-x')); }"); a.get_by_text('Rinomina').first.click(); a.wait_for_selector('dialog input'); altrove(z, a, *cosa)
        a.locator('dialog input').last.fill('Nuovo'); a.get_by_role('button', name='Rinomina').last.click(); a.wait_for_selector('dialog input', state='detached'); return pari(a, z)
    a, z = due(); r = rinomina(a, z, ("async () => { await Stato.salva({ ...Stato.prendi('mz-x'), tenuto: true }); }", "() => Stato.prendi('mz-x').tenuto")); ok(r['mazzi'] == [['Nuovo', True]], 'M1 rinominato qui, «Tieni» messo altrove: restano tutti e due', r); a.context.close()
    a, z = due(); r = rinomina(a, z, ELIMINA); ok(r['mazzi'] == [] and 'non c’è più' in a.inner_text('#avvisi'), 'M2 eliminato altrove mentre si rinomina: non torna, e lo dice', [r, a.inner_text('#avvisi')]); a.context.close()
    IMP = "() => { window.__f = caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined').then(() => ImportaCarte.importaCartellaDrive('dr1', 'Vecchio')); }"
    a, z = due(fonte={'id': 'dr1', 'tipo': 'cartella'}); a.evaluate(IMP); a.wait_for_function('() => !!window.__via'); altrove(z, a, "async () => { await Stato.salva({ ...Stato.prendi('mz-x'), nome: 'Rinominato' }); }", "() => Stato.prendi('mz-x').nome === 'Rinominato'")
    a.evaluate('async () => { __via(); await __f; }'); r = [pari(a, z), a.evaluate("() => !!Stato.prendi('mz-x').fonte.agg")]; ok(sorted(m[0] for m in r[0]['mazzi']) == ['Due', 'Rinominato', 'Uno'] and r[1], 'M3 cartella importata: il nome cambiato altrove resta', r); a.context.close()
    a, z = due(fonte={'id': 'dr1', 'tipo': 'cartella'}); a.evaluate(IMP); a.wait_for_function('() => !!window.__via'); altrove(z, a, *ELIMINA); a.evaluate('async () => { __via(); await __f; }'); r = pari(a, z); ok(r == {'mazzi': [], 'carte': 0}, 'M4 cartella eliminata a metà: non torna, nessun sotto-mazzo orfano', r); a.context.close()
    # come M4, ma il mazzo sparisce mentre si scarica un file: nella radice, o in una sottocartella (secondo controllo di A, 26/12)
    for dove, voci in (('nella radice', "[{ id: 'f1', name: 'Uno.txt', mimeType: 'text/plain' }]"), ('in una sottocartella', "id === 'dr1' ? [{ id: 'sub', name: 'Sotto', mimeType: 'application/vnd.google-apps.folder' }] : [{ id: 'f1', name: 'Uno.txt', mimeType: 'text/plain' }]")):
        a, z = due(fonte={'id': 'dr1', 'tipo': 'cartella'}); a.evaluate('() => { window.__ferma = true; Drive.elencaCompleti = async id => %s; }' % voci); a.evaluate(IMP); a.wait_for_function('() => !!window.__via'); z.wait_for_function("n => Stato.tutti('mazzo').length === n", arg=pari(a, z)['mazzi'].__len__())
        z.evaluate("() => { for (const id of Carte.albero('mz-x')) Stato.elimina(id); }"); a.wait_for_function("() => !Stato.tutti('mazzo').length"); a.evaluate('async () => { __via(); await __f; }'); r = pari(a, z); ok(r == {'mazzi': [], 'carte': 0}, 'M4 eliminata mentre si scarica un file ' + dove + ': nessun mazzo senza padre', r); a.context.close()
    a, z = due(fonte={'id': 'f1', 'tipo': 'file', 'est': 'txt'}); a.evaluate("() => { window.__ferma = true; opzioniMazzo(Stato.prendi('mz-x')); }"); a.get_by_text('Aggiorna da Drive').first.click(); a.wait_for_function('() => !!window.__via'); altrove(z, a, *ELIMINA); a.evaluate('() => { __via(); }')
    a.wait_for_function("() => /non c’è più|carte nuove|Già aggiornato/.test(document.getElementById('avvisi').textContent)"); r = [pari(a, z), a.inner_text('#avvisi')]; ok(r[0] == {'mazzi': [], 'carte': 0} and 'non c’è più' in r[1], 'M5 «Aggiorna da Drive» su un mazzo eliminato intanto: nessuna carta orfana, e lo dice', r); b.close()
srv.shutdown(); print('\nFALLITI: %d' % len(err) if err else '\nTUTTO OK'); raise SystemExit(1 if err else 0)
