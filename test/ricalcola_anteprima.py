"""23/12/2026, «Ricalcola» passo 2: l'anteprima (07-ricalcola.ts, schizzo approvato dall'utente, design/ricalcola/). 360 px, servizi spenti, dati inventati.
- A1 i tre numeri e il perché di ogni argomento già fatto; i quiz andati peggio in alto; A2 «Annulla» lascia i piani identici, «Annulla» dopo
  la conferma rimette piani e segni com'erano; A3 «Da fare» resta anche ai ricalcoli dopo, anche con spunta e timer.
- A4 fuori > 0: il primo «Conferma» apre l'elenco; il taglio scelto resta scelto anche se poi si rimette un argomento da fare.
- A5 dice quante ore servono davvero (o che nemmeno 14 bastano), quanto accorcia il taglio più forte, e allarga la fascia solo dicendolo.
- A6 «Consigliato» c'è quando deve: il taglio più leggero che tiene tutto con almeno metà del tempo e nessuna simulazione in meno (28/12).
- C  tocchi impazienti su «Conferma» mentre calcola: niente si salva senza l'elenco dei fuori letto; «Sto calcolando…» (R46).
- B1 con 1, 2 e 3 piani (IT e EN, esami diversi): mai oltre le ore scritte in un giorno, nessuna sovrapposizione, chi ha l'esame prima riceve di
  più, finito un esame le ore passano agli altri; B2 un piano in pausa non si tocca; B3 «Tutti i piani attivi» spento: cambia solo quello aperto.
- C1 due dispositivi senza rete ricalcolano tutti e due: dopo l'unione, in ogni ordine, resta un insieme intero, senza sovrapposizioni; C2 un piano
  cambiato mentre l'anteprima è aperta non si copre. D1 testo a 1,25 e iPad senza tagli; il foglio su iPad è alto quanto il contenuto.
Uso: python3 test/ricalcola_anteprima.py   (RIC_FOTO=<cartella> per le foto)"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, conferma_ricalcolo, ricalcolo_pronto
from comune_ricalcola import CREA, PIANI, GIORNI, APRI, TRE, strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)

    # A — un piano
    ctx, pg = pagina(); piani(pg, TRE[:1])
    pg.evaluate("""() => { lez('U1', 4, 3); quiz('U1', 10, 10); lez('U2', 4, 3); quiz('U2', 10, 10); quiz('U6', 10, 10); for (let i = 0; i < 10; i++) for (const [u, bene] of [['U1', true], ['U2', false]]) { const s = Stato.prendi('sq-qc-' + u + '-' + i); Stato.salva({ ...s, ok: bene ? 1 : 0, esito: bene }, true); }
      lez('U3', 4, 2); V('U4', 1).forEach(v => Studio.segnaStepAMano(v.k, P(), true)); timer(V('U5', 1)[0].k, 40); }""")
    prima = pg.evaluate(PIANI); apri(pg); n = num(pg)
    ok(n == [3, 13, 0], 'A1 già fatti 3, restano 13, fuori 0 (%s)' % n); ok(pg.locator('.riga', has_text='Tutti i piani attivi').count() == 0, 'A1 con un piano solo niente interruttore')
    pg.locator('[data-ric=fatti] summary').click(); t = pg.locator('[data-ric=fatti] .ric-arg').all_inner_texts()
    ok('Biologia 2\nDa ripassare: 0 giuste su 10. Lezione finita' in t[0] and any('Biologia 1\nLezione finita, quiz finito, 10 giuste su 10' in x for x in t) and any('Biologia 4' in x and 'Spuntato da te' in x for x in t), 'A1 il perché di ognuno, il quiz andato peggio in alto (%s)' % t)
    pg.locator('[data-ric=iniziati] summary').click(); t = pg.locator('[data-ric=iniziati]').inner_text(); ok('lezione, 2 parti su 4' in t.lower() and 'Biologia 5' in t and 'Biologia 6\nDa ripassare: 5 giuste su 10' in t, 'A1 gli iniziati contano per la parte fatta')
    foto(pg, 'a1'); pg.locator('.foglio-testa button', has_text='Annulla').click(); pg.wait_for_function("() => !document.querySelector('.ric')")
    ok(pg.evaluate(PIANI) == prima, 'A2 «Annulla»: il piano è identico')
    apri(pg); pg.locator('[data-ric=fatti] summary').click()
    for k in ('Biologia 1', 'Biologia 4'): cambia(pg, lambda: pg.get_by_role('button', name='Rimetti da fare: ' + k, exact=True).click())
    pg.locator('[data-ric=iniziati] summary').click(); cambia(pg, lambda: pg.get_by_role('button', name='Rimetti da fare: Biologia 5', exact=True).click())
    ok(num(pg)[:2] == [1, 15] and pg.evaluate(PIANI) == prima, 'A3 rimessi da fare 2 argomenti: 1 fatto, 15 restano, ancora niente salvato (%s)' % num(pg))
    segni = pg.evaluate("() => Stato.tutti('progresso').map(r => r.id + r.fatta).sort()"); conferma_ricalcolo(pg)
    q = "() => ['U1', 'U4', 'U5', 'U2'].map(u => daFare(u, 1))"; a = pg.evaluate(q); pg.clock.fast_forward(86400000); pg.evaluate("ric"); b = pg.evaluate(q)
    ok(a == b and a[:3] == [64, 64, 64] and a[3] == 0, 'A3 lezione, spunta e timer di prima non contano più, nemmeno al ricalcolo del giorno dopo (%s, %s)' % (a, b)); ctx.close()

    ctx, pg = pagina(); piani(pg, TRE[:2]); pg.evaluate("() => { lez('U1', 4, 3, 'lz-z', V('U1', 1)[0].k); }"); prima = pg.evaluate(PIANI); s0 = pg.evaluate("() => Stato.tutti('progresso').map(r => r.id + r.fatta).sort()")
    apri(pg); pg.locator('[data-ric=fatti] summary').click(); cambia(pg, lambda: pg.locator('[data-ric=fatti] .btn-testo').first.click()); conferma_ricalcolo(pg); dopo = pg.evaluate(PIANI)
    pg.locator('.avviso-azione', has_text='Annulla').click(); pg.locator('.avviso', has_text='rimessi com’erano').wait_for()
    ok(dopo != prima and pg.evaluate(PIANI) == prima and pg.evaluate("() => Stato.tutti('progresso').map(r => r.id + r.fatta).sort()") == s0, 'A2 «Annulla» dopo la conferma: due piani e i segni com’erano')
    pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate(PIANI) == prima, 'A2 e resta così dopo aver riaperto l’app'); ctx.close()

    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 40, 19, 'ai-r1')]); pg.evaluate("() => lez('U1', 4, 3)"); prima = pg.evaluate(PIANI); apri(pg)
    cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('2')); n = num(pg); ok(n[2] > 0 and sum(n) == 40, 'A4 con 2 ore non ci sta tutto (%s)' % n)
    pg.locator('.foglio-testa button.forte').click(); pg.locator('[data-ric=fuori][open]').wait_for(); ok(pg.locator('.ric').count() == 1 and pg.evaluate(PIANI) == prima and pg.locator('.avviso', has_text='Guarda che cosa resta fuori').count() == 1, 'A4 primo «Conferma»: apre l’elenco e non salva')
    # A5 (rilievi di B): quante ore servono davvero, il costo del taglio più forte, i quiz andati male
    t = pg.locator('.ric-serve').inner_text(); h = pg.locator('.ric-serve button').inner_text(); c = pg.locator('.pai-gradino[data-g="7"]'); tc = c.inner_text()
    ok('Con 4 ore e mezza al giorno entrano tutte le lezioni.' in t and h == 'Passa a 4 ore e mezza' and pg.locator('button', has_text='Alza le ore').count() == 0, 'A5 dice quante ore servono (%s)' % t.replace('\n', ' '))
    ok('% del tempo' in tc and 'minuti a lezione invece di' in tc and 'la più corta' in tc and 'consigliato' not in c.get_attribute('class'), 'A5 «Tutto, compresso» dice il costo e sotto la metà del tempo non è consigliato (%s)' % tc.replace('\n', ' '))
    ok(all('tranne 2 brevi per quelli sotto il 60%' in x for x in pg.locator('.pai-gradino:is([data-g="4"],[data-g="5"],[data-g="7"]) .pai-g-tolto').all_inner_texts()), 'A5 i tagli dei ripassi dicono l’eccezione')
    ok(pg.locator('.pai-gradino.consigliato').count() == 0, 'A5 nessun «Consigliato» se tutti lasciano fuori argomenti o dimezzano il tempo')
    ok(pg.locator('.pai-gradino[aria-pressed=true]').count() == 0 and pg.get_by_label('Ore al giorno').input_value() == '2', 'A5 niente è scelto da solo')
    c.click(); pg.locator('[data-ric=fatti] summary').click(); cambia(pg, lambda: pg.locator('[data-ric=fatti] .btn-testo').first.click())
    ok(pg.locator('.pai-gradino[aria-pressed=true]').get_attribute('data-g') == '7', 'A4 il taglio scelto resta dopo «Da fare»'); foto(pg, 'a4'); conferma_ricalcolo(pg)
    x = pg.evaluate(GIORNI); ok(pg.evaluate("() => P().gradino.g") == 7 and x['max'] <= 120, 'A4 salvato quel taglio, mai oltre 2 ore al giorno (%s)' % x['max']); ctx.close()
    ctx, pg = pagina(); piani(pg, [('ECO', 'Economics', 40, 19, 'ai-r1')]); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('2')); foto(pg, 'a5'); cambia(pg, lambda: pg.locator('.ric-serve button').click())
    ok(num(pg)[2] == 0 and pg.get_by_label('Ore al giorno').input_value() == '4,5', 'A5 con quelle ore non resta fuori niente (%s)' % num(pg)); conferma_ricalcolo(pg); ok(pg.evaluate("() => (P().lezioniFuori || []).length") == 0, 'A5 e il piano salvato le ha tutte'); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 90, 6, 'ai-r1')]); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('3')); t = pg.locator('.ric-serve').inner_text(); ok('Nemmeno studiando dalle 8 alle 23 entrano tutte le lezioni' in t and pg.locator('.ric-serve button').count() == 0, 'A5 90 argomenti in 6 giorni: lo dice, senza pulsante'); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 30, 19, 'ai-r1')]); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.vincoliAI.finestreSettimanali.forEach(f => { f.oraInizio = '18:00'; f.oraFine = '20:00'; }); PianiAI.salvaPiano(p); }"); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('2')); t = pg.locator('.ric-serve').inner_text()
    cambia(pg, lambda: pg.locator('.ric-serve button').click()); ok('Nella tua fascia non entrano. Fra le 8 e le 23 sì' in t and num(pg)[2] == 0 and pg.get_by_label('Dalle').input_value() == '08:00', 'A5 fascia troppo corta: dice prima che la allarga (%s)' % t.replace('\n', ' ')); ctx.close()

    for scritte in ('14', '12', '8'):   # rilievo di D: con tante ore scritte e la fascia corta diceva «nemmeno 14 ore bastano», ma ne bastano 3 e mezza fra le 8 e le 23
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 30, 19, 'ai-r1')]); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.vincoliAI.finestreSettimanali.forEach(f => { f.oraInizio = '18:00'; f.oraFine = '20:00'; }); PianiAI.salvaPiano(p); }"); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(scritte)); t = pg.locator('.ric-serve').inner_text().replace('\n', ' ')
        ok('Nella tua fascia non entrano. Fra le 8 e le 23 sì, con 3 ore e mezza al giorno' in t and pg.locator('.ric-serve button').count() == 1, 'A5 fascia 18–20 e %s ore scritte: dice quante ore servono con la fascia larga (%s)' % (scritte, t))
        if pg.locator('.ric-serve button').count(): cambia(pg, lambda: pg.locator('.ric-serve button').click()); ok(num(pg)[2] == 0, 'A5 e con quelle entra tutto (%s)' % num(pg))
        ctx.close()
    # A6 il caso positivo (B): se un taglio tiene tutti gli argomenti con almeno metà del tempo, è l'unico consigliato, il più leggero che ci riesce e in cima
    for n, giorni, ore, atteso, prima in ((20, 8, '4', '4', {'gradino': 7}), (40, 8, '8', '4', {'gradino': 7})):
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', n, giorni, 'ai-r1')], prima); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(ore))
        l = pg.evaluate("() => [...document.querySelectorAll('.pai-gradino')].map(b => [b.dataset.g, b.classList.contains('consigliato'), /argoment[oi] fuori/.test(b.textContent), b.querySelector('.pai-g-stato').textContent])"); c = [x for x in l if x[1]]; d = dict((x[0], x) for x in l)
        ok(len(c) == 1 and c[0][0] == atteso and l[0] == c[0] and not c[0][2] and 'Consigliato' in c[0][3], 'A6 %d argomenti in %d giorni, %s h: un solo consigliato, il gradino %s, in cima, senza argomenti fuori (%s)' % (n, giorni, ore, atteso, l))
        ok(all(d[g][2] for g in d if g < atteso) and not d['7'][2] and not d['7'][1], 'A6 i più leggeri lasciano fuori qualcosa; «Tutto, compresso» ci riesce ma taglia di più: non è lui'); ctx.close()
    # 28/12 (G, deciso da B): un taglio che tiene tutti gli argomenti ma toglie una simulazione non si consiglia, e lo dice. Dal 01/01 (N96) gli stessi due tagli la tengono: allora si possono consigliare e non dicono niente.
    # `cura` False = il secondo conto non può aiutare (le prove non passano mai davanti): vale la pretesa di prima, parola per parola
    for n, giorni, ore, era, prima in ((40, 19, '4', '4', {'gradino': 7}), (30, 12, '4.5', '5', {'gradino': 7, 'personalizzata': True})):
        for cura in (False, True):
            ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', n, giorni, 'ai-r1')], prima)
            if not cura: pg.evaluate("() => { const f = AdattaPiano.prepara; AdattaPiano.prepara = (p, v, ...x) => f(p, v && { ...v, nuovi: undefined }, ...x); }")
            apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(ore)); sopra = pg.locator('.ric-esito > section').first.inner_text()
            l = pg.evaluate("() => [...document.querySelectorAll('.pai-gradino')].map(b => [b.dataset.g, b.classList.contains('consigliato'), /Tutti gli argomenti/.test(b.textContent), /non c’è posto per la simulazione/.test(b.textContent)])"); vecchio = next(x for x in l if x[0] == era); m = 'A6 %d argomenti in %d giorni, %s h: ' % (n, giorni, ore)
            if not cura: ok('simulazione' not in sopra and vecchio[2] and vecchio[3] and not any(x[1] for x in l), m + 'il gradino %s tiene tutti gli argomenti ma toglie la simulazione: lo dice e non è più consigliato (%s)' % (era, l)); ctx.close(); continue
            SIM = "() => Studio.pkPiani().find(p => p.id === 'ai-r1').giorni.filter(g => g.data > ymd(oggi())).flatMap(g => g.voci).filter(v => /^📝/.test(v.t)).length"; primo = next(x for x in l if x[2])
            ok(vecchio[2] and not vecchio[3] and [x[0] for x in l if x[1]] == [primo[0]], m + 'il gradino %s tiene tutti gli argomenti e la simulazione: non dice che manca, e il consigliato è il più leggero che tiene tutto (%s)' % (era, l))
            pg.locator('.pai-gradino[data-g="%s"]' % era).click(); conferma_ricalcolo(pg); ok(pg.evaluate(SIM) == (2 if giorni > 15 else 1), m + 'dopo «Conferma» le simulazioni sono %d' % pg.evaluate(SIM)); ctx.close()

    # C — tocchi impazienti (R46): il conto è rallentato di 120 ms a piano, come su un telefono lento
    LENTO = "() => { const o = AdattaPiano.prepara; AdattaPiano.prepara = async (...a) => { await new Promise(f => setTimeout(f, 120)); return o(...a); }; const s = PianiAI.salvaPiano; window.salvi = []; PianiAI.salvaPiano = (p, ...a) => { salvi.push(p.id); return s(p, ...a); }; }"
    TOCCHI = "n => { for (let i = 0; i < n; i++) document.querySelector('.foglio-testa button.forte')?.click(); }"
    for ore, scala in (('2', 1), ('2', 1.25), (None, 1)):   # con 2 ore resta fuori qualcosa, senza cambiare entra tutto
        ctx, pg = pagina(scala=scala); piani(pg, TRE[:2], {'maxOreGiorno': float(ore)} if ore else None); prima = pg.evaluate(PIANI); pg.evaluate("() => caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined')"); pg.evaluate(LENTO)
        pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(APRI, 'ai-r1'); pg.locator('.ric-num' if ore else '.ric-attesa').wait_for(); q = 'C %s, testo %s' % ('resta fuori qualcosa' if ore else 'ci sta tutto', scala)
        x = pg.evaluate("() => { const s = document.querySelector('.ric-stato'); window.dette = []; if (s) new MutationObserver(() => dette.push(s.textContent)).observe(s, { childList: true, characterData: true, subtree: true }); return [s && s.textContent, s && s.getAttribute('role'), s && s.offsetHeight, document.querySelector('.foglio').scrollWidth <= document.querySelector('.foglio').clientWidth]; }")
        ok(x[:2] == ['Sto calcolando…', 'status'] and x[3] and pg.locator('.ric-attesa').count() == 1, q + ': mentre calcola lo dice, e resta nei 360 px (%s)' % x); foto(pg, 'c%s-%s' % (ore, scala)); ore or ricalcolo_pronto(pg); pg.evaluate(TOCCHI, 4)
        if ore:
            pg.wait_for_function("() => !document.querySelector('.ric') || document.querySelector('[data-ric=fuori][open]')"); pg.locator('.ric').count() and pg.evaluate(TOCCHI, 2); pg.wait_for_function("() => !document.querySelector('.ric-fermo')"); ok(pg.locator('.ric').count() == 1 and pg.evaluate('salvi') == [] and pg.evaluate(PIANI) == prima, q + ': quattro tocchi mentre calcola e due appena aperto l’elenco, niente salvato (%s)' % pg.evaluate('window.salvi'))
            y = pg.evaluate("() => { const s = document.querySelector('.ric-stato'); return s && [s.textContent, s.offsetHeight, dette, getComputedStyle(document.querySelector('.foglio-testa button.forte')).opacity]; }"); ok(y and y[0] == '' and y[1] == x[2] and y[2] == [''] and y[3] == '1', q + ': finito il conto la scritta sparisce, niente si sposta e la voce non la ripete (%s)' % y)
            pg.locator('.ric').count() and pg.evaluate(TOCCHI, 3)
        pg.locator('.avviso', has_text='da oggi').wait_for(); ok(sorted(pg.evaluate('salvi')) == ['ai-r1', 'ai-r2'] and pg.locator('.avviso', has_text='è cambiato intanto').count() == 0, q + ': poi salva una volta sola per piano, senza dire che un piano è cambiato (%s)' % pg.evaluate('salvi')); ctx.close()

    # C2 (R46): ciò che si salva si è visto. Tocchi prima dei numeri, anche dopo aver cambiato le ore (a schermo ci sono ancora quelli di prima)
    ctx, pg = pagina(); piani(pg, TRE[:2]); prima = pg.evaluate(PIANI); pg.evaluate("() => caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined')"); pg.evaluate(LENTO); pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())")
    FERMO = "() => !document.querySelector('.ric') || document.querySelector('.ric-num') && !document.querySelector('.ric-attesa, .ric-fermo')"
    pg.evaluate(APRI, 'ai-r1'); pg.locator('.ric-attesa').wait_for(); n0 = pg.locator('.ric-num').count(); pg.evaluate(TOCCHI, 2); pg.wait_for_function(FERMO); ok(n0 == 0 and pg.locator('.ric').count() == 1 and pg.evaluate('salvi') == [], 'C2 ci sta tutto, due tocchi prima dei numeri: niente salvato (%s)' % pg.evaluate('salvi'))
    aperto = pg.locator('.ric').count() == 1
    if aperto: pg.get_by_label('Ore al giorno').fill('5'); pg.evaluate(TOCCHI, 2); pg.wait_for_function(FERMO); aperto = pg.locator('.ric').count() == 1
    ok(aperto and pg.evaluate(PIANI) == prima, 'C2 cambiate le ore, due tocchi sui numeri vecchi: niente salvato (%s)' % pg.evaluate('salvi'))
    if aperto: pg.evaluate(TOCCHI, 1); pg.locator('.avviso', has_text='da oggi').wait_for()
    ok(aperto and sorted(pg.evaluate('salvi')) == ['ai-r1', 'ai-r2'], 'C2 al tocco dopo salva')
    ctx.close()

    # B — più piani
    for k in (2, 3):
        ctx, pg = pagina(); piani(pg, TRE[:k]); apri(pg); pg.get_by_label('Ore al giorno').fill('5'); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
        righe = pg.locator('.ric-piano').count(); foto(pg, 'b%d' % k); conferma_ricalcolo(pg); x = pg.evaluate(GIORNI)
        ok(righe == k and x['max'] <= 300 and x['sopra'] == 0, 'B1 %d piani: una riga l’uno, mai oltre 5 ore (%s′), nessuna sovrapposizione (%s)' % (k, x['max'], x['sopra']))
        ok(x['per']['ai-r1'] == max(x['per'].values()) and all(v > 0 for v in x['per'].values()), 'B1 %d piani: nei primi 10 giorni di più a chi ha l’esame prima, qualcosa a tutti (%s)' % (k, x['per']))
        ok(pg.evaluate("() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).every(p => p.vincoliAI.giornata && p.vincoliAI.maxOreGiorno === 5)"), 'B1 le ore salvate sono della giornata, in tutti i piani')
        pg.evaluate("id => AdattaPiano.ricalcola(Studio.pkPiani().find(p => p.id === id))", 'ai-r2'); y = pg.evaluate(GIORNI); ok(y['max'] <= 300 and y['sopra'] == 0, 'B1 il ricalcolo di un piano solo, senza anteprima, resta nelle ore della giornata (%s′)' % y['max']); ctx.close()
    ctx, pg = pagina(); d = pg.evaluate("""async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); await caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined');
      const m = Ricalcola.dividi('2027-01-01', [{ fine: '2027-01-11', nuovi: '2027-01-08', min: 1200, tetto: 840, forza: 1 }, { fine: '2027-01-21', nuovi: '2027-01-16', min: 1200, tetto: 840, forza: 1 }], () => 240);
      const giorni = [...new Set(m.flatMap(x => [...x.keys()]))].sort(); return giorni.map(g => [g, m[0].get(g) || 0, m[1].get(g) || 0]); }""")
    ok(all(a + b == 240 for _, a, b in d) and all(a == 0 and b == 240 for g, a, b in d if g >= '2027-01-11') and sum(a for _, a, _ in d) > sum(b for g, _, b in d if g < '2027-01-11') and all(x == 0 or x >= 45 for r in d for x in r[1:]), 'B1 divisione: sempre 240′, dopo il primo esame tutto al secondo, mai parti sotto i 45′ (%s)' % d[:3]); ctx.close()
    ctx, pg = pagina(); piani(pg, TRE); pg.evaluate("() => { Studio.nascondiPiano('ai-r3', true); }"); fermo = "() => JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-r3'))"; f = pg.evaluate(fermo); apri(pg); n = pg.locator('.ric-piano').count(); conferma_ricalcolo(pg)
    ok(n == 2 and pg.evaluate(fermo) == f, 'B2 il piano in pausa non compare e non cambia'); altro = "() => JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-r2'))"; f = pg.evaluate(altro); apri(pg); cambia(pg, lambda: pg.get_by_label('Tutti i piani attivi').uncheck()); n = pg.locator('.ric-piano').count(); conferma_ricalcolo(pg)
    ok(n == 1 and pg.evaluate(altro) == f and pg.evaluate(GIORNI)['sopra'] == 0, 'B3 «Tutti i piani attivi» spento: cambia solo quello aperto, senza sovrapporsi'); ctx.close()

    # C5 (D, soglia e2): dopo «Non riesco a calcolare» non si salva niente finché un conto non riesce. Cade il primo conto dopo le ore cambiate, oppure uno dei successivi (i tagli), coi primi numeri già visti
    for quando in ('subito', 'ai tagli'):
        ctx, pg = pagina(); piani(pg, TRE[:2], {'maxOreGiorno': 2.0}); prima = pg.evaluate(PIANI); pg.evaluate("() => caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined')"); pg.evaluate(LENTO); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); const o = AdattaPiano.prepara; window.cade = false; AdattaPiano.prepara = async (...a) => { if (window.cade) throw Error('di prova'); return o(...a); }; }")
        pg.evaluate(APRI, 'ai-r1'); pg.locator('.ric-num').wait_for()
        if quando == 'subito': ricalcolo_pronto(pg); pg.evaluate('() => { cade = true; }'); pg.get_by_label('Ore al giorno').fill('2,5')
        else: pg.evaluate('() => { cade = true; }')
        pg.locator('.ric', has_text='Non riesco a calcolare').wait_for(); pg.wait_for_function("() => !document.querySelector('.ric-attesa, .ric-fermo')")
        for _ in range(3): pg.evaluate(TOCCHI, 1); pg.wait_for_function("() => !document.querySelector('.ric-fermo')")
        ok(pg.locator('.ric').count() == 1 and pg.evaluate('salvi') == [] and pg.evaluate(PIANI) == prima, 'C5 il conto cade %s: tre «Conferma», niente salvato (%s)' % (quando, pg.evaluate('salvi')))
        aperto = pg.locator('.ric').count() == 1
        if aperto: pg.evaluate('() => { cade = false; }'); pg.get_by_label('Ore al giorno').fill('3'); ricalcolo_pronto(pg); conferma_ricalcolo(pg); pg.locator('.avviso', has_text='da oggi').wait_for()
        ok(aperto and sorted(pg.evaluate('salvi')) == ['ai-r1', 'ai-r2'], 'C5 il conto cade %s: riuscito quello dopo, si salva' % quando); ctx.close()

    # C6 (D, soglia a1): l'elenco dei fuori si vede almeno 400 ms prima che «Conferma» salvi: aperto a mano, o già aperto quando il conto cambia e ne aggiunge di mai visti
    ctx, pg = pagina(); piani(pg, TRE[:2], {'maxOreGiorno': 2.0}); prima = pg.evaluate(PIANI); pg.evaluate("() => caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined')"); pg.evaluate(LENTO); pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(APRI, 'ai-r1'); pg.locator('.ric-num').wait_for(); ricalcolo_pronto(pg)
    ms = pg.evaluate("""async () => { const t = performance.now(); document.querySelector('[data-ric=fuori] summary').click(); await new Promise(f => setTimeout(f, 40)); while (!salvi.length && document.querySelector('.ric') && performance.now() - t < 3000) { document.querySelector('.foglio-testa button.forte')?.click(); await new Promise(f => setTimeout(f, 20)); } return Math.round(performance.now() - t); }""")
    ok(ms >= 400, 'C6 elenco aperto a mano e tocchi di fila: prima di salvare passano %d ms' % ms); ctx.close()
    ctx, pg = pagina(); piani(pg, TRE[:2], {'maxOreGiorno': 2.0}); prima = pg.evaluate(PIANI); pg.evaluate("() => caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined')"); pg.evaluate(LENTO); pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(APRI, 'ai-r1'); pg.locator('.ric-num').wait_for(); ricalcolo_pronto(pg)
    FUORI = "() => [...document.querySelectorAll('[data-ric=fuori] .ric-arg b')].map(x => x.textContent)"; pg.locator('[data-ric=fuori] summary').click(); pg.wait_for_function("() => !document.querySelector('.ric-fermo')"); f0 = pg.evaluate(FUORI); pg.get_by_label('Ore al giorno').fill('1,5'); ricalcolo_pronto(pg); f1 = pg.evaluate(FUORI); pg.evaluate(TOCCHI, 1)
    pg.wait_for_function("() => !document.querySelector('.ric') || !document.querySelector('.ric-fermo')"); ok(set(f1) - set(f0) and pg.locator('.ric [data-ric=fuori][open]').count() == 1 and pg.evaluate('salvi') == [] and pg.locator('.avviso', has_text='Guarda che cosa resta fuori').count() == 1, 'C6 elenco già aperto, e il conto nuovo lascia fuori altro: prima lo fa guardare (%d → %d, salvati %s)' % (len(f0), len(f1), pg.evaluate('salvi')))
    ctx.close()

    # C — due dispositivi
    c1, p1 = pagina(); piani(p1, TRE[:2]); base = p1.evaluate("() => [...Stato.rec.values()].filter(r => /^(pk-ai|mat-)/.test(r.id))"); c2, p2 = pagina(); piani(p2, []); p2.evaluate(CREA, ['X', 'X', 1, 20, {}, 'ai-x']); p2.evaluate("r => { Stato.elimina('pk-ai-x'); Stato.unisci(r); }", base)
    for p, ore in ((p1, '3'), (p2, '6')): apri(p); cambia(p, lambda: p.get_by_label('Ore al giorno').fill(ore)); conferma_ricalcolo(p); p2.clock.fast_forward(60000)
    exp = "() => JSON.stringify([...Stato.rec.values()].filter(r => /^pk-ai-r/.test(r.id)))"; r1, r2 = p1.evaluate(exp), p2.evaluate(exp); p1.evaluate("r => Stato.unisci(JSON.parse(r))", r2); p2.evaluate("r => Stato.unisci(JSON.parse(r))", r1); a, b = p1.evaluate(PIANI), p2.evaluate(PIANI)
    a, b = ([x for x in l if '"id":"ai-r' in x] for l in (a, b)); h = p1.evaluate("() => ['ai-r1', 'ai-r2'].map(i => Studio.pkPiani().find(p => p.id === i).vincoliAI.maxOreGiorno)")
    ok(len(a) == 2 and a == b and h == [6, 6] and p1.evaluate(GIORNI)['sopra'] == 0, 'C1 due dispositivi senza rete: vince un ricalcolo intero su tutti e due, nessuna sovrapposizione (%s)' % h); c2.close()
    apri(p1); p1.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); PianiAI.salvaPiano({ ...JSON.parse(JSON.stringify(p)), titolo: 'Da un altro dispositivo' }); }"); p1.locator('.foglio-testa button.forte').click(); p1.locator('.avviso', has_text='Un piano è cambiato intanto').wait_for(); ricalcolo_pronto(p1)
    conferma_ricalcolo(p1); ok(p1.evaluate("() => Studio.pkPiani().find(p => p.id === 'ai-r1').titolo") == 'Da un altro dispositivo', 'C2 un piano cambiato intanto: il conto si rifà, la modifica resta (e il salvataggio riesce anche se l’altro dispositivo ha l’ora avanti)'); c1.close()

    # C3 (rilievo di D): il segno «da fare» messo su un dispositivo non si perde se l'altro, che non lo sa, ricalcola dopo; nei due versi
    TUTTI = "() => JSON.stringify([...Stato.rec.values()].filter(r => /^(pk-ai-r1|lz-U1|prog-step|mat-)/.test(r.id)))"
    for verso in (0, 1):
        ca, pa = pagina(); piani(pa, TRE[:1]); pa.evaluate("() => lez('U1', 4, 3)"); cb, pb = pagina(); piani(pb, []); pb.evaluate(CREA, ['X', 'X', 1, 20, {}, 'ai-r1']); pb.evaluate("() => { delete Stato.rec.get('pk-ai-r1').contenuto; Stato.rec.delete('pk-ai-r1'); }"); pb.evaluate("r => Stato.unisci(JSON.parse(r))", pa.evaluate(TUTTI))
        pa.clock.fast_forward(60000); pa.evaluate("ric"); f0 = pa.evaluate("() => daFare('U1', 1)"); pa.clock.fast_forward(60000); pa.evaluate("() => V('U1', 1).forEach(v => Studio.segnaStepAMano(v.k, P(), false))"); pb.clock.fast_forward(300000); pb.evaluate("ric")
        ra, rb = pa.evaluate(TUTTI), pb.evaluate(TUTTI)
        for p, r in ((pa, rb), (pb, ra)) if verso else ((pb, ra), (pa, rb)): p.evaluate("r => Stato.unisci(JSON.parse(r))", r)
        x = [p.evaluate("() => daFare('U1', 1)") for p in (pa, pb)]
        for p in (pa, pb): p.evaluate("ric")
        y = [p.evaluate("() => daFare('U1', 1)") for p in (pa, pb)]; ok(f0 == 0 and x == y == [64, 64], 'C3 verso %d: «da fare» resta su tutti e due i dispositivi, anche dopo un altro ricalcolo (%s, %s)' % (verso + 1, x, y)); ca.close(); cb.close()

    # E — N164 (03/01/2027): domani c'è solo la riserva. L'anteprima la sommava allo studio («20 min»), e dopo «Conferma» la giornata era vuota
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 5, 19, 'ai-r1'), ('FIS', 'Fisica', 3, 19, 'ai-r2')]); pg.evaluate("() => { for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p))) for (const v of p.giorni.flatMap(g => g.voci)) if (v.uid) Studio.segna('step-' + v.k, { fatta: true }); }")
    pg.clock.set_fixed_time('2027-01-02T07:00:00+01:00'); pg.clock.resume(); apri(pg); a = [' '.join(x.split()) for x in pg.locator('.ric-ore').all_inner_texts()]; conferma_ricalcolo(pg)
    b = pg.evaluate("() => { const d = ymd(piuGiorni(new Date(), 1)), l = Studio.pkPiani().filter(p => PianiAI.eAI(p)).flatMap(p => (p.giorni.find(g => g.data === d) || { voci: [] }).voci); return [l.filter(v => !v.isBuffer).length, l.filter(v => v.isBuffer && v.min).length]; }")
    ok(b == [0, 2] and a == ['non domani'] * 2, 'E domani solo riserva: l’anteprima dice «non domani», non i minuti della riserva (%s; voci di studio e riserve %s)' % (a, b)); ctx.close()

    # D — testo grande e iPad
    TAGLI = "() => { const f = document.querySelector('.foglio'), r = f.getBoundingClientRect(); return [document.documentElement.scrollWidth - innerWidth, f.scrollWidth - f.clientWidth, [...f.querySelectorAll('.ric *')].filter(x => x.getClientRects().length && x.getBoundingClientRect().right > r.right + 1).length]; }"
    for w, h, s in ((360, 780, 1.25), (320, 640, 1), (820, 1180, 1)):
        ctx, pg = pagina(w, h, s); piani(pg, TRE); pg.evaluate("() => { for (let i = 1; i < 4; i++) lez('U' + i, 4, 3, 'lz-g' + i, V('U' + i, 1)[0].k); }"); apri(pg, 'ai-r3'); foto(pg, 'd%d-%s-ci-sta' % (w, s)); alto = pg.evaluate("() => document.querySelector('.foglio').offsetHeight"); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('1')); pg.evaluate("() => document.querySelectorAll('.ric details').forEach(d => { d.open = true; })")
        x = pg.evaluate(TAGLI); ok(x == [0, 0, 0], 'D1 %d px, testo %s: niente fuori schermo con tutto aperto (%s)' % (w, s, x)); foto(pg, 'd%d-%s-non-ci-sta' % (w, s))
        if w == 820: ok(alto < h - 40, 'D1 iPad: il foglio è alto quanto il contenuto (%d su %d)' % (alto, h))
        ctx.close()
    br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
