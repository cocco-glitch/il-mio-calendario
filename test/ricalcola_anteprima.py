"""23/12/2026, «Ricalcola» passo 2: l'anteprima (07-ricalcola.ts, schizzo approvato dall'utente, design/ricalcola/). 360 px, servizi spenti, dati inventati.
- A1 i tre numeri e il perché di ogni argomento già fatto; i quiz andati peggio in alto; A2 «Annulla» lascia i piani identici, «Annulla» dopo
  la conferma rimette piani e segni com'erano; A3 «Da fare» resta anche ai ricalcoli dopo, anche con spunta e timer.
- A4 fuori > 0: il primo «Conferma» apre l'elenco; il taglio scelto resta scelto anche se poi si rimette un argomento da fare.
- A5 dice quante ore servono davvero (o che nemmeno 14 bastano), quanto accorcia il taglio più forte, e allarga la fascia solo dicendolo.
- A7–A9 le frasi su ore e pause dicono quello che c'è nel calendario.
- A10 salvataggio rifiutato o app chiusa durante la conferma.
- A6 «Consigliato» c'è quando deve: il taglio più leggero che tiene tutto con almeno metà del tempo.
- B1 con 1, 2 e 3 piani (IT e EN, esami diversi): mai oltre le ore scritte in un giorno, nessuna sovrapposizione, chi ha l'esame prima riceve di
  più, finito un esame le ore passano agli altri; B2 un piano in pausa non si tocca; B3 «Tutti i piani attivi» spento: cambia solo quello aperto.
- C1 due dispositivi senza rete ricalcolano tutti e due: dopo l'unione, in ogni ordine, resta un insieme intero, senza sovrapposizioni; C2 un piano
  cambiato mentre l'anteprima è aperta non si copre. D1 testo a 1,25 e iPad senza tagli; il foglio su iPad è alto quanto il contenuto.
Uso: python3 test/ricalcola_anteprima.py   (RIC_FOTO=<cartella> per le foto)"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, conferma_ricalcolo, ricalcolo_pronto
from comune_ricalcola import CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
FOTO = os.environ.get('RIC_FOTO')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

PIANI = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => JSON.stringify({ ...p, aggiornato: 0 })).sort()"
# per giorno: minuti di studio da fare di tutti i piani AI, sovrapposizioni; per piano i minuti dei primi 10 giorni
GIORNI = """() => { const m = {}, o = [], per = {}; for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p) && !Studio.nascosto(p.id))) for (const g of p.giorni) if (g.data >= ymd(oggi())) for (const v of g.voci) { if (!v.ora || !v.min || Studio.stepFatto(v.k, p)) continue;
    m[g.data] = (m[g.data] || 0) + v.min; if (g.data <= ymd(piuGiorni(oggi(), 10))) per[p.id] = (per[p.id] || 0) + v.min; const a = daDt(g.data + 'T' + v.ora).getTime(); o.push([a, a + v.min * 6e4]); }
  o.sort((a, b) => a[0] - b[0]); return { max: Math.max(...Object.values(m)), sopra: o.filter((x, i) => i && x[0] < o[i - 1][1]).length, per, m }; }"""
APRI = "id => AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === id))"
TRE = [('BIO', 'Biologia', 16, 19, 'ai-r1'), ('CHI', 'Chimica', 12, 33, 'ai-r2'), ('ECO', 'Economics', 10, 48, 'ai-r3')]

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(w=360, h=780, scala=1):
        ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-12-23T07:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        if scala != 1: pg.evaluate("s => { Stato.salva({ ...imp(), scala: s }); applicaTema(); }", scala)
        return ctx, pg
    def piani(pg, l, opz=None):
        for cod, nome, n, g, pid in l: pg.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); pg.evaluate(CREA, [cod, nome, n, g, {'gradino': 1, **(opz or {})}, pid])
    def apri(pg, pid='ai-r1'): pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(APRI, pid); ricalcolo_pronto(pg)
    num = lambda pg: [int(x) for x in pg.locator('.ric-num strong').all_inner_texts()]
    def cambia(pg, fai): fai(); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
    def fascia(pg, da, a, sera=None): pg.evaluate("([da, a, s]) => { for (const x of Studio.pkPiani().filter(p => PianiAI.eAI(p))) { const p = JSON.parse(JSON.stringify(x)); p.vincoliAI.finestreSettimanali.forEach(f => { f.oraInizio = da; f.oraFine = a; }); if (s) p.vincoliAI.limiteSera = s; PianiAI.salvaPiano(p); } }", [da, a, sera])
    def foto(pg, nome):
        if FOTO: pg.wait_for_function("() => document.getAnimations().every(a => a.playState !== 'running')"); pg.screenshot(path=os.path.join(FOTO, nome + '.png'))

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
    ok('entrano tutte le lezioni' in t and 'anche tutti i quiz' in t and h == 'Passa a 4 ore e mezza' and pg.locator('button', has_text='Alza le ore').count() == 0, 'A5 dice quante ore servono (%s)' % t.replace('\n', ' '))
    ok('% del tempo' in tc and 'minuti a lezione invece di' in tc and 'la più corta' in tc and 'consigliato' not in c.get_attribute('class'), 'A5 «Tutto, compresso» dice il costo e sotto la metà del tempo non è consigliato (%s)' % tc.replace('\n', ' '))
    ok(all('tranne 2 brevi per quelli sotto il 60%' in x for x in pg.locator('.pai-gradino:is([data-g="4"],[data-g="5"],[data-g="7"]) .pai-g-tolto').all_inner_texts()), 'A5 i tagli dei ripassi dicono l’eccezione')
    ok(pg.locator('.pai-gradino.consigliato').count() == 0, 'A5 nessun «Consigliato» se tutti lasciano fuori argomenti o dimezzano il tempo')
    ok(pg.locator('.pai-gradino[aria-pressed=true]').count() == 0 and pg.get_by_label('Ore al giorno').input_value() == '2', 'A5 niente è scelto da solo')
    c.click(); pg.locator('[data-ric=fatti] summary').click(); cambia(pg, lambda: pg.locator('[data-ric=fatti] .btn-testo').first.click())
    ok(pg.locator('.pai-gradino[aria-pressed=true]').get_attribute('data-g') == '7', 'A4 il taglio scelto resta dopo «Da fare»'); foto(pg, 'a4'); conferma_ricalcolo(pg)
    x = pg.evaluate(GIORNI); ok(pg.evaluate("() => P().gradino.g") == 7 and x['max'] <= 120, 'A4 salvato quel taglio, mai oltre 2 ore al giorno (%s)' % x['max']); ctx.close()
    ctx, pg = pagina(); piani(pg, [('ECO', 'Economics', 40, 19, 'ai-r1')]); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('2')); foto(pg, 'a5'); cambia(pg, lambda: pg.locator('.ric-serve button').click())
    ok(num(pg)[2] == 0 and pg.get_by_label('Ore al giorno').input_value() == '4.5', 'A5 con quelle ore non resta fuori niente (%s)' % num(pg)); conferma_ricalcolo(pg); ok(pg.evaluate("() => (P().lezioniFuori || []).length") == 0, 'A5 e il piano salvato le ha tutte'); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 90, 6, 'ai-r1')]); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('3')); t = pg.locator('.ric-serve').inner_text(); ok('Nemmeno 14 ore al giorno bastano' in t and pg.locator('.ric-serve button').count() == 0, 'A5 90 argomenti in 6 giorni: lo dice, senza pulsante'); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 30, 19, 'ai-r1')]); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.vincoliAI.finestreSettimanali.forEach(f => { f.oraInizio = '18:00'; f.oraFine = '20:00'; }); PianiAI.salvaPiano(p); }"); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('2')); t = pg.locator('.ric-serve').inner_text()
    cambia(pg, lambda: pg.locator('.ric-serve button').click()); ok('studiando fra le 8 e le 23' in t and num(pg)[2] == 0 and pg.get_by_label('Dalle').input_value() == '08:00', 'A5 fascia troppo corta: dice prima che la allarga (%s)' % t.replace('\n', ' ')); ctx.close()

    for scritte in ('14', '12', '8'):   # rilievo di D: con tante ore scritte e la fascia corta diceva «nemmeno 14 ore bastano», ma ne bastano 3 e mezza fra le 8 e le 23
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 30, 19, 'ai-r1')]); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.vincoliAI.finestreSettimanali.forEach(f => { f.oraInizio = '18:00'; f.oraFine = '20:00'; }); PianiAI.salvaPiano(p); }"); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(scritte)); t = pg.locator('.ric-serve').inner_text().replace('\n', ' ')
        ok('Con 3 ore e mezza al giorno, studiando fra le 8 e le 23' in t and pg.locator('.ric-serve button').count() == 1, 'A5 fascia 18–20 e %s ore scritte: dice quante ore servono con la fascia larga (%s)' % (scritte, t))
        if pg.locator('.ric-serve button').count(): cambia(pg, lambda: pg.locator('.ric-serve button').click()); ok(num(pg)[2] == 0, 'A5 e con quelle entra tutto (%s)' % num(pg))
        ctx.close()
    # A7 (rilievo di D) le frasi sulle ore dicono quello che c'è nel calendario
    for n, scritte, pieno in ((60, '14', False), (60, '12', True), (60, '8', True)):
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', n, 19, 'ai-r1')]); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.vincoliAI.finestreSettimanali.forEach(f => { f.oraInizio = '08:00'; f.oraFine = '23:00'; }); PianiAI.salvaPiano(p); }"); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(scritte)); t = pg.locator('.ric-esito > section').first.inner_text()
        conferma_ricalcolo(pg); m = pg.evaluate(GIORNI)['max']; dice = 'arriva a %d h %s' % (m // 60, '%02d min' % (m % 60) if m % 60 else 'di studio')
        ok(('usa comunque le tue ore' in t) == pieno and (m > int(scritte) * 60 - 30) == pieno and (pieno or dice in t), 'A7 %s ore scritte, giorno più pieno %d′: la frase dice il vero (%s)' % (scritte, m, t.replace('\n', ' '))); ctx.close()
    for g in (1, 2):
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 10, g, 'ai-r1')]); apri(pg); t = pg.locator('.ric-esito').inner_text(); print('     ', g, t[:300].replace('\n', ' '))
        ok('in questi ultimi giorni il piano non mette argomenti nuovi' in t and pg.locator('.pai-gradino').count() == 0 and pg.locator('.ric-serve').count() == 0, 'A7 esame fra %d giorni: dice il motivo, niente tagli né ore inutili' % g); ctx.close()

    # A8 (utente, «scelgo la B»): nella Personalizzata le ore scritte sono di studio, le pause si aggiungono. Se con 10′ non ci stanno scendono fino a 5′, solo nei giorni che servono; la frase lo dice
    PAUSE = """() => { const m = {}; for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p))) for (const g of p.giorni) for (const v of g.voci) if (v.ora && v.min) (m[g.data] = m[g.data] || []).push([daDt(g.data + 'T' + v.ora).getTime() / 6e4, v.min, v.isRipassoFSRS, p.id]);
      return Object.values(m).flatMap(l => l.sort((a, b) => a[0] - b[0]).slice(1).map((x, i) => l[i][2] || l[i][3] !== x[3] ? null : x[0] - l[i][0] - l[i][1])).filter(x => x != null); }"""
    for k, scritte, pieno, corte in ((1, 8, True, False), (1, 12, True, True), (1, 14, False, True), (2, 8, True, False), (2, 12, True, True)):
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 90, 19, 'ai-r1'), ('ECO', 'Economics', 60, 33, 'ai-r2')][:k]); fascia(pg, '08:00', '23:00', '23:00'); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(str(scritte))); t = pg.locator('.ric-esito > section').first.inner_text()
        if (k, scritte) == (1, 12): foto(pg, 'a8')
        conferma_ricalcolo(pg); g = pg.evaluate(GIORNI); pz = pg.evaluate(PAUSE); m = g['max']; dice = 'arriva a %d h %s' % (m // 60, '%02d min' % (m % 60) if m % 60 else 'di studio')
        ok((m > scritte * 60 - 30) == pieno and m <= scritte * 60 and g['sopra'] == 0, 'A8 %d piani, %d ore scritte: giorno più pieno %d′, mai oltre, nessuna sovrapposizione' % (k, scritte, m))
        ok((5 <= min(pz) < 10 if corte else min(pz) == 10) and ('pause più corte, anche di %d minuti' % min(pz) in t) == corte and ('pause' in t) == corte and ('usa comunque le tue ore' in t) == pieno and (pieno or dice in t), 'A8 pausa più corta %d′, e la frase lo dice (%s)' % (min(pz), t.replace('\n', ' '))); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 90, 19, 'ai-r1')], {'maxOreGiorno': 7}); fascia(pg, '08:00', '23:00'); pg.evaluate("ric"); ok(min(pg.evaluate(PAUSE)) == 10, 'A8 con l’Intensivo le pause restano da 10′'); ctx.close()

    # A9 (rilievi di D e B): pause corte solo se manca il posto, la frase nomina una pausa che c'è, 5′ almeno fra piani diversi, ore usabili fino ai ripassi finali
    CASI = """async () => { await caricaChunk('ricalcola.js', () => typeof Ricalcola !== 'undefined'); let seme = 11; const r = n => (seme = (seme * 48271) % 2147483647) % n, out = [];
      for (let i = 0; i < 60; i++) { const n = 5 + r(60), ore = 6 + r(9), g = 6 + r(25), da = 8 + r(5), a = Math.min(23, da + 6 + r(10)), U = Array.from({ length: n }, (_, k) => ({ uid: 'U' + k, titolo: 'T' + k, prereq: [], densita: 3, minutiBase: 60 + r(150), concettiChiave: [] })), data = ymd(piuGiorni(oggi(), g));
        const v = { ...P().vincoliAI, dataTarget: data, giorniFinale: Pianificatore.giorniFinaleDi(ymd(oggi()), data), gradino: 1, finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].map(q => ({ giornoSettimana: q, oraInizio: pad2(da) + ':00', oraFine: a + ':00' })), limiteSera: '23:00', maxOreGiorno: ore, livelloIntensita: 3, personalizzata: true, profiloBio: { cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 } };
        const p = (await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-z', titolo: 'z' }), occupato: async () => [] })).piano, gap = []; let inutili = 0;
        for (const x of p.giorni) { const l = x.voci.filter(q => q.ora).map(q => [daDt(x.data + 'T' + q.ora).getTime() / 6e4, q.min, q.isRipassoFSRS]).sort((b, c) => b[0] - c[0]); const q = l.slice(1).map((y, k) => l[k][2] ? 99 : y[0] - l[k][0] - l[k][1]); gap.push(...q);
          const u = l[l.length - 1], fine = daDt(x.data + 'T' + a + ':00').getTime() / 6e4; if (u && q.some(z => z < 10) && fine - u[0] - u[1] > 90) inutili++; }
        const m = Math.min(99, ...gap); out.push([p.pausa || 10, m, inutili]); } return out; }"""
    ctx, pg = pagina(); piani(pg, TRE[:1]); c = pg.evaluate(CASI); ok(all(d == min(10, m) for d, m, _ in c) and any(d < 10 for d, _, _ in c), 'A9 60 piani a caso: la pausa detta è la più corta che c’è (%s)' % [x for x in c if x[0] != min(10, x[1])][:4])
    ok(sum(x[2] for x in c) == 0, 'A9 nessun giorno con pause corte e più di 90′ liberi (%d)' % sum(x[2] for x in c)); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 5, 19, 'ai-r1')]); fascia(pg, '08:00', '23:00', '23:00'); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('14')); t = pg.locator('.ric-esito > section').first.inner_text(); conferma_ricalcolo(pg); ok(min(pg.evaluate(PAUSE)) == 10 and 'pause' not in t, 'A9 5 argomenti e 14 ore: pause da 10′, nessuna frase sulle pause'); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 40, 19, 'ai-r1')]); fascia(pg, '17:00', '20:00'); pg.evaluate("() => { const p = JSON.parse(JSON.stringify(P())); p.giorni.unshift({ data: ymd(piuGiorni(oggi(), -1)), n: 0, voci: [0, 1, 2, 3].map(i => ({ k: 'BIO~r1~U1~L1-9' + i, t: 'ieri', uid: 'U1', livelloCognitivo: 1, ora: pad2(8 + 3 * i) + ':00', min: 144 })) }); PianiAI.salvaPiano(p); p.giorni[0].voci.forEach(v => Studio.segnaStepAMano(v.k, P(), true)); }")
    apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('9')); t = pg.locator('.ric-esito > section').first.inner_text(); ok('usa comunque' not in t and 'Il giorno più pieno arriva a 2 h' in t, 'A9 ieri 9 h 36, oggi fascia 17–20: conta solo da oggi (%s)' % t.replace('\n', ' ')); ctx.close()
    import re
    ORE = "([f, ore]) => { const s = {}; let usate = 0; for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p))) { const fine = Pianificatore.finestraFinale(p.vincoliAI.dataTarget, p.vincoliAI.giorniFinale).fineNuovi; for (const g of p.giorni) if (g.data >= ymd(oggi()) && g.data <= fine) usate += g.voci.reduce((t, v) => t + (v.min || 0), 0) / 60; } return usate; }"
    for k, scritte in ((1, 12), (1, 8), (2, 12), (2, 8)):
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 90, 19, 'ai-r1'), ('ECO', 'Economics', 90, 33, 'ai-r2')][:k]); fascia(pg, '08:00', '23:00', '23:00'); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(str(scritte))); t = pg.locator('.ric-frase').first.inner_text(); hai = int((re.search(r'ne hai (\d+)\sh prima dei ripassi finali', t) or [0, 0])[1]); conferma_ricalcolo(pg); u = pg.evaluate(ORE, [0, 0]); g = pg.evaluate(GIORNI)
        ok((k > 1 or abs(hai - 13 * scritte) <= 1) and hai * .93 <= u <= hai + 1, 'A9 %d piani, %d ore: «ne hai %d h», il calendario ne riempie %.0f fino all’ultimo giorno di argomenti nuovi' % (k, scritte, hai, u))
        pz = pg.evaluate(PAUSE.replace(' || l[i][3] !== x[3]', '')); ok(min(pz) >= 5 and g['sopra'] == 0, 'A9 mai meno di 5′ dopo un blocco, anche fra piani diversi (%d′)' % min(pz)); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 10, 2, 'ai-r1'), ('ECO', 'Economics', 90, 19, 'ai-r2')]); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('4')); t = pg.locator('.ric-esito').inner_text(); ok('Biologia: in questi ultimi giorni' in t and 'Economics: in questi' not in t and pg.locator('.pai-gradino').count() > 0 and pg.locator('.ric-serve').count() == 0, 'A9 due piani, uno alle porte: il motivo per quello, i tagli per l’altro'); ctx.close()

    # A10 (B, 23/12): salvataggio rifiutato (memoria piena) → niente «Piano ricalcolato»; app chiusa durante la conferma → piani e segni tutti nuovi o tutti vecchi
    ROTTO = "() => { const p = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { if (window.__rotto && this.name === 'records') throw new DOMException('spazio di prova esaurito', 'QuotaExceededError'); return p.apply(this, a); }; }"
    AVV = "() => [...document.querySelectorAll('#avvisi .avviso')].map(x => x.textContent)"; VISTO = "() => { const n = Stato.tutti('progresso').filter(r => r.fatta === false).length; return Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => p.vincoliAI.maxOreGiorno + '/' + (p.rev || 0)).sort().join(' ') + ' ' + (n > 0); }"
    ctx, pg = pagina(); piani(pg, TRE[:2]); pg.evaluate(ROTTO); prima = pg.evaluate(PIANI); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('5')); pg.evaluate("window.__rotto = true"); conferma_ricalcolo(pg); a = pg.evaluate(AVV)
    ok(any('non ancora salvato' in x for x in a) and any('modifiche non salvate' in x and 'Riprova' in x for x in a) and not any('ricalcolati da oggi' in x for x in a), 'A10 memoria piena: dice che non è salvato, e resta l’avviso con «Riprova» (%s)' % a)
    pg.evaluate("window.__rotto = false"); pg.locator('#avvisi .avviso', has_text='modifiche non salvate').locator('button.avviso-azione').click(); pg.locator('.avviso', has_text='Modifiche salvate').wait_for(); dopo = pg.evaluate(PIANI); pg.reload(); pg.wait_for_selector('.tabbar'); ok(dopo != prima and pg.evaluate(PIANI) == dopo, 'A10 con «Riprova» il ricalcolo è salvato e resta dopo aver riaperto'); ctx.close()
    for ms in (0, 2, 8, 30):
        ctx, pg = pagina(); piani(pg, TRE); pg.evaluate("() => { window.P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); lez('U1', 4, 3, 'lz-z', V('U1', 1)[0].k); }"); url = pg.url; vecchio = pg.evaluate(VISTO)
        apri(pg); pg.locator('[data-ric=fatti] summary').click(); cambia(pg, lambda: pg.locator('[data-ric=fatti] .btn-testo').first.click()); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('5'))
        pg.evaluate("ms => { document.querySelector('.foglio-testa button.forte').click(); setTimeout(() => location.replace('about:blank'), ms); }", ms); pg.wait_for_url('about:blank'); pg.goto(url); pg.wait_for_selector('.tabbar'); v = pg.evaluate(VISTO)
        ok(v in (vecchio, '5/1 5/1 5/1 true'), 'A10 app chiusa %d ms dopo «Conferma»: tutto o niente (%s)' % (ms, v)); ctx.close()

    # A6 il caso positivo (B): se un taglio tiene tutti gli argomenti con almeno metà del tempo, è l'unico consigliato, il più leggero che ci riesce e in cima
    for n, giorni, ore, atteso, prima in ((40, 19, '4', '4', {'gradino': 7}), (30, 12, '4.5', '5', {'gradino': 7, 'personalizzata': True})):
        ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', n, giorni, 'ai-r1')], prima); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(ore))
        l = pg.evaluate("() => [...document.querySelectorAll('.pai-gradino')].map(b => [b.dataset.g, b.classList.contains('consigliato'), /argoment[oi] fuori/.test(b.textContent), b.querySelector('.pai-g-stato').textContent])"); c = [x for x in l if x[1]]; d = dict((x[0], x) for x in l)
        ok(len(c) == 1 and c[0][0] == atteso and l[0] == c[0] and not c[0][2] and 'Consigliato' in c[0][3], 'A6 %d argomenti in %d giorni, %s h: un solo consigliato, il gradino %s, in cima, senza argomenti fuori (%s)' % (n, giorni, ore, atteso, l))
        ok(all(d[g][2] for g in d if g < atteso) and not d['7'][2] and not d['7'][1], 'A6 i più leggeri lasciano fuori qualcosa; «Tutto, compresso» ci riesce ma taglia di più: non è lui'); ctx.close()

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
