"""156 (17/12), riscritto il 23/12 con l'anteprima di «Ricalcola» (schizzo approvato, design/ricalcola/): se le ore non bastano i tagli stanno
nello stesso foglio, dentro le ore scritte; quello che tiene più argomenti è consigliato; niente si salva prima di «Conferma».
Il taglio scelto resta nei vincoli: il ricalcolo senza anteprima (de-load) lo riapplica, l'anteprima dopo no, lo segna soltanto.
Gli argomenti fuori restano nel piano con i minuti originali e tornano se c'è tempo. «Gradino N» e «Cambia gradino» non sono più voci a sé.
25/12: le ore che servono dipendono dall'ora (oggi conta solo per ciò che ne resta): lo stesso piano dava «13 ore» fino alle 15:00 UTC e «nemmeno 14» dalle 15:30, e il test
era rosso solo di sera. Ora l'orologio è fissato: mattino (tutto il giro) e sera (che cosa dice l'app)."""
import os, re, sys
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, conferma_ricalcolo, ricalcolo_pronto

srv, BASE = servi(os.path.abspath(os.environ.get('IMC_TEST_DIST', 'dist')))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

INDICE = lambda n: '\n'.join('%d Argomento %d ..... %d' % (i + 1, i + 1, 1 + i * 12) for i in range(n))
P = "Studio.pkPiani().find(p => p.id === UI.studioPiano)"

OROLOGIO = "{const D=Date,k=D.parse('%s')-D.now();window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+k)}static now(){return D.now()+k}};}"
def fino_ai_tagli(b, quando, caso=''):
    """Crea il piano e lo ricalcola con 10 giorni e 2 ore al giorno, all'ora scritta (UTC): il foglio coi tagli resta aperto."""
    ctx = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block', timezone_id='UTC'); ctx.add_init_script(OROLOGIO % quando)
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
    ok(p0['g'] is None and p0['n'] == 30, caso + 'piano che ci sta, senza gradino (%s unità)' % p0['n'])

    # l'esame si avvicina (tra 10 giorni) e le ore sono poche: il ricalcolo apre l'anteprima coi tagli, non un vicolo cieco
    r1 = pg.evaluate("""async () => { const p = %s; p.vincoliAI = { ...p.vincoliAI, maxOreGiorno: 2, dataTarget: ymd(piuGiorni(new Date(), 10)) }; Stato.salva(p);
      document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove());
      await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); return AdattaPiano.ricalcola(p); }""" % P)
    ricalcolo_pronto(pg)
    ok(r1 is False and pg.locator('.foglio').count() == 1 and pg.locator('.pai-gradino').count() >= 2, caso + 'non ci sta: un foglio solo, con i tagli (%d)' % pg.locator('.pai-gradino').count())
    return ctx, pg, errors

with sync_playwright() as p:
    b = p.chromium.launch()
    # la sera: di oggi non resta abbastanza, e nelle ore scritte non entra tutto. L'app dice che cosa basta (R43); i tagli restano quelli delle 2 ore
    ctx, pg, errors = fino_ai_tagli(b, '2026-12-25T17:00:00Z', 'sera: ')
    ok('2 ore al giorno che hai scritto' in pg.locator('.pai-scala').inner_text() and pg.locator('.pai-gradino', has_text='Giornata intera').count() == 0, 'sera: i tagli restano nelle 2 ore scritte')
    # R43 (26/12): qui si pretendeva «Non basta il tempo per le lezioni nuove: finiscono il 27 dicembre, poi 7 giorni sono per il ripasso finale. Sposta l'esame…», senza pulsante. I giorni finali non chiudono più le lezioni nuove: c'è un rimedio, e premuto le fa entrare tutte
    t = pg.locator('.ric-serve').inner_text().replace('\n', ' '); ok('Fra le 8 e le 23 sì' in t and pg.locator('.ric-serve button').count() == 1, 'sera: i giorni del ripasso finale non sono più un muro, il foglio dice con quante ore entra tutto (%s)' % t)
    pg.locator('.ric-serve button').click(); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg); ok(pg.locator('.ric-num strong').nth(2).inner_text() == '0', 'sera: il pulsante risolve davvero, 0 argomenti fuori')
    ok(not errors, 'sera: nessun errore di pagina (%s)' % errors[:2]); ctx.close()
    ctx, pg, errors = fino_ai_tagli(b, '2026-12-25T09:00:00Z')
    ok('2 ore al giorno che hai scritto' in pg.locator('.pai-scala').inner_text() and pg.locator('.pai-gradino', has_text='Giornata intera').count() == 0 and pg.locator('.ric-serve button', has_text='Passa a').count() == 1,
       'i tagli restano nelle 2 ore scritte; alzare le ore è una scelta a parte (%s)' % pg.locator('.ric-serve').inner_text().replace('\n', ' '))
    n = [int((re.match(r'(\d+)', t) or [0, 0])[1]) if 'fuori' in t else 0 for t in pg.locator('.pai-gradino .pai-g-ore').all_inner_texts()]
    ok(pg.locator('.pai-gradino.consigliato').count() <= 1 and not any('% del tempo' in t for t in pg.locator('.pai-gradino.consigliato').all_inner_texts()), 'al più un consigliato, mai sotto la metà del tempo (fuori: %s)' % n)
    ok(not pg.evaluate("() => !!(%s).gradino" % P), 'il piano non cambia finché non si conferma')
    k = n.index(min(n)); cons = pg.locator('.pai-gradino').nth(k); g = int(cons.get_attribute('data-g')); cons.click()
    ok(pg.locator('.pai-gradino[aria-pressed=true]').get_attribute('data-g') == str(g) and int(pg.locator('.ric-num strong').nth(2).inner_text()) == n[k], 'scelto il taglio, i numeri in alto lo seguono')
    conferma_ricalcolo(pg)
    p1 = pg.evaluate("""() => { const p = %s; return { g: p.gradino.g, vg: p.vincoliAI.gradino, ore: p.vincoliAI.maxOreGiorno, n: p.unita.length, fuori: (p.unitaFuori || []).length,
      giorni: p.giorni.filter(d => d.voci.length).length, max: Math.max(...p.giorni.map(d => d.voci.reduce((t, v) => t + (v.min || 0), 0))), ok: (p.unita || []).concat(p.unitaFuori || []).every(u => u.minutiBase > 0) }; }""" % P)
    ok(p1['g'] == g and p1['vg'] == g and p1['giorni'] > 0 and p1['ore'] == 2 and p1['max'] <= 120, 'confermato G%s: taglio salvato, nessun giorno oltre le 2 ore (%s)' % (g, p1))
    ok(p1['n'] + p1['fuori'] == 30, 'unità tenute + fuori = tutte le 30 (%d + %d)' % (p1['n'], p1['fuori']))
    tutte = pg.evaluate("() => { const p = %s; return Object.fromEntries((p.unita || []).concat(p.unitaFuori || []).map(u => [u.uid, u.minutiBase])); }" % P)

    # secondo ricalcolo: il gradino resta, nessuna scala; i minuti delle unità non si moltiplicano
    r2 = pg.evaluate("async () => { document.querySelectorAll('dialog, .visore, .foglio-sfondo').forEach(x => x.remove()); return AdattaPiano.ricalcola(%s); }" % P)
    ok(r2 is True and not pg.locator('.foglio').count(), 'ricalcolo senza anteprima: il taglio si riapplica senza chiedere')
    lv = pg.evaluate("""async () => { const p = %s, l = p.vincoliAI.livelloIntensita; p.livelloIntensita = l;
      p.deload = { attivo: true, fino: ymd(piuGiorni(new Date(), 1)), livelloRidotto: 1, livelloTarget: l, motivo: 'prova' }; Stato.salva(p);
      await AdattaPiano.ricalcola(p); const n = %s; return { prima: l, dopo: n.vincoliAI.livelloIntensita, taglio: !!n.vincoliAI.taglio, g: n.vincoliAI.gradino }; }""" % (P, P))
    ok(lv['dopo'] == lv['prima'] and lv['g'] == g and (g < 2 or lv['taglio']), 'il ricalcolo tiene il livello scelto, il gradino e il suo taglio nei vincoli (%s)' % lv)
    pg.evaluate("() => { const p = %s; delete p.deload; Stato.salva(p); }" % P)
    dopo = pg.evaluate("() => { const p = %s; return Object.fromEntries((p.unita || []).concat(p.unitaFuori || []).map(u => [u.uid, u.minutiBase])); }" % P)
    ok(dopo == tutte, 'minuti delle unità invariati tra un ricalcolo e l’altro')
    # tempo di nuovo largo, dall'anteprima: il taglio di prima non si riapplica, il piano torna intero
    pg.evaluate("() => { const p = %s; p.vincoliAI = { ...p.vincoliAI, maxOreGiorno: 4, dataTarget: ymd(piuGiorni(new Date(), 90)) }; Stato.salva(p); AdattaPiano.modifica(p); }" % P)
    ricalcolo_pronto(pg); ok(pg.locator('.pai-gradini').count() == 0 and 'Ci sta tutto' in pg.locator('.ric-frase').inner_text(), 'con 90 giorni ci sta tutto: nessuna scala')
    conferma_ricalcolo(pg)
    ok(pg.evaluate("() => { const p = %s; return [!!p.gradino, p.vincoliAI.gradino || 0, p.unita.length, (p.unitaFuori || []).length]; }" % P) == [False, 0, 30, 0], 'piano intero: 30 unità, nessun taglio')
    pg.evaluate("() => { UI.studioVista = 'piano'; vai('studio'); }")
    pg.get_by_role('button', name='Altre azioni del piano').first.click(position={'x': 6, 'y': 10}); pg.wait_for_selector('.tendina-menu')
    ok(pg.locator('.tendina-menu button', has_text='Gradino').count() == 0, '«Gradino N» non è più una voce del menu')
    pg.keyboard.press('Escape')
    ok(not errors, 'nessun errore di pagina (%s)' % errors[:2])
    b.close()
srv.shutdown()
print('156 Ricalcola: %d controlli falliti' % len(err) if err else 'TUTTO OK 156 Ricalcola')
sys.exit(1 if err else 0)
