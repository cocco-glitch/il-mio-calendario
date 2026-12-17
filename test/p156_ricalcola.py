"""156 (17/12): Ricalcola che non ci sta più offre la stessa scala dei gradini del wizard (allineamento: prima «⛔ Da oggi il piano
è critico» e i rimedi in un avviso). Il gradino scelto si riapplica e resta nei vincoli: il ricalcolo seguente non chiede di nuovo.
Le unità rimaste fuori (G6) restano nel piano con i minuti originali (il ritmo non si moltiplica a ogni ricalcolo) e tornano se c'è tempo.
Rosso prima: nessun foglio «Ricalcola il piano», nessun .pai-gradino.
B (17/12, allineamento confermato): in «⋯ Altre azioni del piano» la voce «Gradino N: cosa è tolto» dice cosa toglie il gradino e quali
unità sono fuori, con «Cambia gradino» → la stessa scala; con le ore che bastano, il gradino 1 torna al piano intero (gradino tolto)."""
import os, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, azione_piano

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n: '\n'.join('%d Argomento %d ..... %d' % (i + 1, i + 1, 1 + i * 12) for i in range(n))
P = "Studio.pkPiani().find(p => p.id === UI.studioPiano)"

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block')
    chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(BASE + 'index.html'); pg.wait_for_function("() => typeof PianiAI !== 'undefined'")
    pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))")
    # un piano che ci sta: 30 argomenti, 4 h al giorno, esame tra 60 giorni
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); PianiAI.apri(false); }")
    pg.wait_for_selector('.pai-base .prof-riga')
    sel = pg.locator('.pai-materia .campo-materia select')
    if sel.count(): sel.select_option('__nuova__')
    pg.locator('.pai-materia input.campo-materia-nuova').fill('Fisiologia P156')
    pg.locator('.pai-materia textarea[aria-label="Indice del libro"]').fill(INDICE(30))
    pg.locator('.pai-base input[type=date]').fill(pg.evaluate("() => ymd(piuGiorni(new Date(), 60))"))
    pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill('4')
    pg.locator('details.pai-avanzate > summary').click(); pg.locator('details.pai-indice > summary').click()
    ai = pg.locator('details.pai-avanzate label:has-text("Mappa gli argomenti") input[type=checkbox]')
    if ai.count() and ai.is_enabled() and ai.is_checked(): ai.uncheck()
    pg.locator('.foglio-testa button.forte', has_text='Crea').last.click()
    pg.wait_for_function("() => !document.querySelector('.pai-base') && UI.studioPiano", timeout=60000)
    p0 = pg.evaluate("() => { const p = %s; return { g: p.gradino || null, n: p.unita.length, m: p.unita.map(u => u.minutiBase) }; }" % P)
    ok(p0['g'] is None and p0['n'] == 30, 'piano che ci sta, senza gradino (%s unità)' % p0['n'])

    # l'esame si avvicina (tra 10 giorni): Ricalcola → la scala, non il vicolo cieco (a 10 giorni di solito G6: parte delle unità fuori)
    pg.evaluate("""async () => { const p = %s; p.vincoliAI = { ...p.vincoliAI, dataTarget: ymd(piuGiorni(new Date(), 10)) }; Stato.salva(p);
      document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove());
      await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); window.__r1 = 'attesa'; void AdattaPiano.ricalcola(p).then(r => { window.__r1 = r; }); }""" % P)
    pg.wait_for_selector('.foglio .pai-scala', timeout=20000)
    ok(pg.locator('.foglio .foglio-testa', has_text='Ricalcola il piano').count() == 1 and pg.locator('.foglio .pai-gradino').count() == 7, 'Ricalcola: foglio con la scala dei 7 gradini')
    ok(pg.locator('.foglio button', has_text='Cambia ore e livello').count() == 1, 'Ricalcola: «Cambia ore e livello» resta come via')
    ok(pg.evaluate("() => window.__r1") == 'attesa' and not pg.evaluate("() => !!(%s).gradino" % P), 'il piano non cambia finché non si sceglie')
    cons = pg.locator('.foglio .pai-gradino.consigliato'); g = int(cons.locator('.pai-g-num').inner_text())
    cons.click()
    pg.wait_for_function("() => window.__r1 === true", timeout=20000)
    ok(pg.evaluate("() => { const p = %s; return !!(p && p.gradino); }" % P), 'Ricalcola si risolve a scelta fatta (true)')
    p1 = pg.evaluate("""() => { const p = %s; return { g: p.gradino.g, vg: p.vincoliAI.gradino, n: p.unita.length, fuori: (p.unitaFuori || []).length,
      giorni: p.giorni.filter(d => d.voci.length).length, ok: (p.unita || []).concat(p.unitaFuori || []).every(u => u.minutiBase > 0) }; }""" % P)
    ok(p1['g'] == g and p1['vg'] == g and p1['giorni'] > 0, 'scelto G%s: piano ricalcolato col gradino, salvato nei vincoli (%s)' % (g, p1))
    ok(p1['n'] + p1['fuori'] == 30, 'unità tenute + fuori = tutte le 30 (%d + %d)' % (p1['n'], p1['fuori']))
    tutte = pg.evaluate("() => { const p = %s; return Object.fromEntries((p.unita || []).concat(p.unitaFuori || []).map(u => [u.uid, u.minutiBase])); }" % P)

    # secondo ricalcolo: il gradino resta, nessuna scala; i minuti delle unità non si moltiplicano
    r2 = pg.evaluate("async () => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); return AdattaPiano.ricalcola(%s); }" % P)
    ok(r2 is True and not pg.locator('.foglio .pai-scala').count(), 'secondo ricalcolo: il gradino si riapplica senza chiedere')
    lv = pg.evaluate("""async () => { const p = %s, l = p.vincoliAI.livelloIntensita; p.livelloIntensita = l;
      p.deload = { attivo: true, fino: ymd(piuGiorni(new Date(), 1)), livelloRidotto: 1, livelloTarget: l, motivo: 'prova' }; Stato.salva(p);
      await AdattaPiano.ricalcola(p); const n = %s; return { prima: l, dopo: n.vincoliAI.livelloIntensita, taglio: !!n.vincoliAI.taglio, g: n.vincoliAI.gradino }; }""" % (P, P))
    ok(lv['dopo'] == lv['prima'] and lv['g'] == g and (g < 2 or lv['taglio']), 'il ricalcolo tiene il livello scelto, il gradino e il suo taglio nei vincoli (%s)' % lv)
    pg.evaluate("() => { const p = %s; delete p.deload; Stato.salva(p); }" % P)
    dopo = pg.evaluate("() => { const p = %s; return Object.fromEntries((p.unita || []).concat(p.unitaFuori || []).map(u => [u.uid, u.minutiBase])); }" % P)
    ok(dopo == tutte, 'minuti delle unità invariati tra un ricalcolo e l’altro')
    # tempo di nuovo largo: le unità fuori tornano
    pg.evaluate("async () => { const p = %s; p.vincoliAI = { ...p.vincoliAI, dataTarget: ymd(piuGiorni(new Date(), 90)) }; Stato.salva(p); await AdattaPiano.ricalcola(p); }" % P)
    p3 = pg.evaluate("() => { const p = %s; return { n: p.unita.length, fuori: (p.unitaFuori || []).length }; }" % P)
    ok(p3['n'] + p3['fuori'] == 30 and (p1['fuori'] == 0 or p3['n'] > p1['n']), 'con più tempo le unità fuori tornano (%s → %s)' % (p1, p3))
    # B: Gestisci › «Gradino N: cosa è tolto» (esame di nuovo a 10 giorni: il piano torna a un gradino con unità fuori)
    pg.evaluate("async () => { const p = %s; p.vincoliAI = { ...p.vincoliAI, dataTarget: ymd(piuGiorni(new Date(), 10)) }; Stato.salva(p); await AdattaPiano.ricalcola(p); }" % P)
    gb = pg.evaluate("() => { const p = %s; return { g: p.gradino && p.gradino.g, fuori: (p.unitaFuori || []).length }; }" % P)
    pg.evaluate("() => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); UI.studioVista = 'piano'; vai('studio'); }")
    azione_piano(pg, 'Gradino %s: cosa è tolto' % gb['g'])
    pg.wait_for_selector('.foglio .pai-gr-tolto', timeout=10000)
    testo = pg.locator('.foglio').last.inner_text()
    ok(('Fuori' in testo) == (gb['fuori'] > 0) and pg.locator('.foglio button', has_text='Cambia gradino').count() == 1,
       'B: il foglio del gradino dice cosa toglie, le unità fuori (%d) e ha «Cambia gradino»' % gb['fuori'])
    pg.locator('.foglio button', has_text='Cambia gradino').click()
    pg.wait_for_selector('.foglio .pai-scala', timeout=20000)
    ok(pg.locator('.foglio .pai-gradino').count() == 7 and pg.locator('.foglio').count() == 1, 'B: «Cambia gradino» apre la scala dei 7 gradini')
    pg.locator('.foglio .pai-gradino .pai-g-num', has_text='7').click()
    pg.wait_for_function("() => { const p = %s; return p.gradino && p.gradino.g === 7 && !document.querySelector('.foglio'); }" % P, timeout=20000)
    ok(pg.evaluate("() => (%s).unita.length" % P) == 30, 'B: scelto G7 il piano tiene tutte le 30 unità, compresse')
    # con 90 giorni il gradino 1 ci sta: sceglierlo toglie il gradino (piano intero, la voce sparisce)
    pg.evaluate("() => { const p = %s; p.vincoliAI = { ...p.vincoliAI, dataTarget: ymd(piuGiorni(new Date(), 90)) }; Stato.salva(p); disegna(); }" % P)
    azione_piano(pg, 'Gradino 7: cosa è tolto'); pg.locator('.foglio button', has_text='Cambia gradino').click()
    pg.wait_for_selector('.foglio .pai-gradino.consigliato', timeout=20000)
    ok(pg.locator('.foglio .pai-gradino.consigliato .pai-g-num').inner_text() == '1', 'B: con le ore che bastano il consigliato è il gradino 1')
    pg.locator('.foglio .pai-gradino.consigliato').click()
    pg.wait_for_function("() => { const p = %s; return !p.gradino && !p.vincoliAI.gradino && p.unita.length === 30; }" % P, timeout=20000)
    pg.get_by_role('button', name='Altre azioni del piano').first.click(); pg.wait_for_selector('.tendina-menu')
    ok(pg.locator('.tendina-menu button', has_text='Gradino').count() == 0, 'B: gradino 1 = piano intero, la voce del gradino sparisce')
    pg.keyboard.press('Escape')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('156 Ricalcola: %d controlli falliti' % len(err) if err else 'TUTTO OK 156 Ricalcola')
sys.exit(1 if err else 0)
