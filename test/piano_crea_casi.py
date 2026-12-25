"""24/12/2026, sistema «piano» (1.4): «Crea piano», righe dell'audit provate solo a mano. 360 px, AI finta in pagina, dati inventati (IT e EN).
- 5 «Togli materia» toglie quel blocco e basta; 7 «Ricomincia» butta la bozza, «Annulla» la rimette, «Riprendi» riporta tutti i campi;
- programma che non corrisponde all'indice: piano completo, e lo dice; con una voce sola: solo la sua unità, e lo dice;
- l'AI che non risponde o risponde male: il piano nasce dall'indice, col motivo; tre tocchi di fila su «Crea»: un piano solo.
Uso: python3 test/piano_crea_casi.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, scegli_materia
from comune_ricalcola import strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
EN = ['Cell membranes', 'Muscle contraction', 'Kidney filtration', 'Gas exchange', 'Hormone signalling', 'Synaptic transmission']
IT = ['Domanda e offerta', 'Elasticità dei prezzi', 'Concorrenza perfetta', 'Monopolio', 'Bilancia dei pagamenti', 'Politica monetaria']
indice = lambda l: '\n'.join('%d %s ..... %d' % (i + 1, t, i * 12 + 1) for i, t in enumerate(l))
AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent).join(' ')"
NATI = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => ({ cod: nomeMateria(p.vincoliAI.materiaCodice), unita: p.unita.map(u => u.titolo), motivo: p.programma ? p.programma.motivo || '' : '', applicato: !!(p.programma && p.programma.applicato), escluse: p.programma ? p.programma.escluse.length : 0, lezioni: p.giorni.flatMap(g => g.voci).filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS).length }))"

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, *_ = strumenti(br, BASE, err)
    def apri(pg):
        pg.evaluate("() => { localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 })); document.querySelectorAll('.aiuto').forEach(x => x.remove()); PianiAI.apri(); }"); pg.wait_for_selector('.pai-base .prof-riga')
    blocco = lambda pg, i: pg.locator('.pai-materia').nth(i)
    ind = lambda pg, i: blocco(pg, i).locator('textarea[aria-label="Indice del libro"]')
    def riempi(pg, materia, l, programma=''):
        scegli_materia(pg, '.pai-base', materia); ind(pg, 0).fill(indice(l)); pg.locator('.pai-base input[type=date]').fill('2027-01-20')
        if programma: blocco(pg, 0).locator('textarea[aria-label="Programma d’esame o syllabus"]').fill(programma)
    crea = lambda pg: pg.locator('.foglio-testa button.forte', has_text='Crea').last
    def nasce(pg): pg.wait_for_function("() => !document.querySelector('.pai-base')", timeout=30000); return pg.evaluate(NATI), pg.evaluate(AVV)

    # 5
    ctx, pg = pagina(); apri(pg); riempi(pg, 'Fisiologia', EN)
    for i, (m, l) in enumerate((('Economia', IT), ('Storia', IT[:3])), 1): pg.get_by_role('button', name='Aggiungi un’altra materia').click(); blocco(pg, i).locator('.campo-materia-nuova').fill(m); ind(pg, i).fill(indice(l))
    ok('tra le 3 materie' in pg.locator('.pai-nota-ore').inner_text(), '5 tre materie: le ore si dicono divise fra 3'); blocco(pg, 1).get_by_role('button', name='Togli materia').click()
    v = [(blocco(pg, i).locator('.campo-materia-nuova').input_value(), ind(pg, i).input_value().count('\n') + 1) for i in range(pg.locator('.pai-materia').count())]; n = pg.locator('.pai-nota-ore').inner_text(); ok(v == [('Fisiologia', 6), ('Storia', 3)] and 'tra le 2 materie' in n, '5 «Togli materia» sulla seconda: restano la prima e la terza coi loro campi (%s)' % v)
    crea(pg).click(); p, _ = nasce(pg); ok(sorted(x['cod'] for x in p) == ['Fisiologia', 'Storia'] and all(x['lezioni'] for x in p), '5 nascono i due piani rimasti (%s)' % [x['cod'] for x in p]); ctx.close()

    # 7: l'app ricaricata col modulo aperto lascia la bozza
    ctx, pg = pagina(); apri(pg); riempi(pg, 'Fisiologia', EN, 'Kidney filtration'); pg.locator('.pai-base input[aria-label="Ore al giorno"]').fill('2,5'); pg.locator('.pai-giorni input[data-g="6"]').uncheck()
    CAMPI = "() => ({ i: document.querySelector('.pai-materia textarea[aria-label=\"Indice del libro\"]').value, p: document.querySelector('.pai-materia textarea[aria-label=\"Programma d’esame o syllabus\"]').value, d: document.querySelector('.pai-base input[type=date]').value, o: document.querySelector('.pai-base input[aria-label=\"Ore al giorno\"]').value, g: [...document.querySelectorAll('.pai-giorni input')].map(x => x.checked).join() })"
    scritti = pg.evaluate(CAMPI); pg.wait_for_function("() => /Kidney/.test(localStorage.getItem('imc-bozza-piano') || '') && JSON.parse(localStorage.getItem('imc-bozza-piano')).giorni.includes(false)"); pg.reload(); pg.wait_for_selector('.tabbar'); apri(pg); barra = pg.locator('.pai-bozza'); ok(barra.count() == 1 and pg.evaluate(CAMPI)['i'] == '', '7 dopo la ricarica il modulo è vuoto e offre la bozza (%s)' % barra.inner_text().replace('\n', ' '))
    barra.get_by_role('button', name='Ricomincia').click(); ok(barra.count() == 0 and pg.evaluate("() => localStorage.getItem('imc-bozza-piano')") is None, '7 «Ricomincia» butta la bozza')
    pg.locator('#avvisi .avviso', has_text='Bozza eliminata').get_by_role('button', name='Annulla').click(); ok(barra.count() == 1, '7 «Annulla» la rimette'); barra.get_by_role('button', name='Riprendi').click(); x = pg.evaluate(CAMPI); ok(x == scritti, '7 «Riprendi» riporta tutti i campi (%s)' % {k: x[k] for k in 'dog'}); ctx.close()

    # programma
    for materia, l, fuori, una in (('Fisiologia', EN, 'Medieval poetry\nRoman aqueducts\nBaroque painting', 'Kidney filtration'), ('Economia', IT, 'Poesia medievale\nAcquedotti romani\nPittura barocca', 'Monopolio')):
        ctx, pg = pagina(); apri(pg); riempi(pg, materia, l, fuori); crea(pg).click(); p, a = nasce(pg); ok(len(p) == 1 and p[0]['unita'] == l and not p[0]['applicato'] and 'piano completo' in a, 'programma di un’altra materia (%s): piano completo di 6 unità, e lo dice (%s)' % (materia, p[0]['motivo'])); ctx.close()
        ctx, pg = pagina(); apri(pg); riempi(pg, materia, l, una); crea(pg).click(); p, a = nasce(pg); ok(len(p) == 1 and p[0]['unita'] == [una] and p[0]['escluse'] == 5 and '5 unità fuori programma' in a, 'programma con una voce sola (%s): resta «%s», e dice 5 fuori' % (materia, una)); ctx.close()

    # AI
    for nome, js in (('non risponde', "async () => { throw new Error('quota esaurita'); }"), ('risponde male', "async () => ({ testo: 'Mi dispiace, non posso { aiutarti' })"), ('risponde vuoto', "async () => ({ testo: '{\"unita\":[]}' })")):
        ctx, pg = pagina(); pg.evaluate("() => { window.__ai = 0; Dominio.senzaAI = () => false; const f = %s; IA.testo = async (...x) => { __ai++; return f(...x); }; }" % js); apri(pg); riempi(pg, 'Fisiologia', EN); c = pg.locator('.pai-indice input[type=checkbox]').last; crea(pg).click(); p, a = nasce(pg)
        ok(pg.evaluate("() => __ai") > 0 and len(p) == 1 and p[0]['unita'] == EN and p[0]['lezioni'] >= 6 and 'AI non usata' in a, 'AI che %s: piano dall’indice, col motivo (%s)' % (nome, a[:150])); ctx.close()
    ctx, pg = pagina(); apri(pg); riempi(pg, 'Economia', IT); crea(pg).evaluate("b => { b.click(); b.click(); b.click(); }"); nasce(pg); pg.clock.run_for(3000); p = pg.evaluate(NATI); ok(len(p) == 1, 'tre tocchi di fila su «Crea»: un piano solo (%d)' % len(p)); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
