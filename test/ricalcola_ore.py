"""23/12/2026, «Ricalcola», seconda metà di ricalcola_anteprima.py (divisa: in un file solo superava i 120 s del pre-push). 360 px, dati inventati.
- A7 le frasi sulle ore dicono quello che c'è nel calendario; esame alle porte. A8 Personalizzata: ore di studio nette, pause da 10′ a 5′ solo se serve.
- A9 la pausa detta c'è davvero, 5′ almeno fra piani diversi, ore usabili fino ai ripassi finali. A10 salvataggio rifiutato, app chiusa durante la conferma.
Uso: python3 test/ricalcola_ore.py   (RIC_FOTO=<cartella> per le foto)"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, conferma_ricalcolo, ricalcolo_pronto
from comune_ricalcola import PIANI, GIORNI, APRI, TRE, strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []

with sync_playwright() as pw:
    br = pw.chromium.launch()
    ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)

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
    ctx, pg = pagina(); piani(pg, TRE[:2]); pg.evaluate(ROTTO); prima = pg.evaluate(PIANI); apri(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('5')); conferma_ricalcolo(pg); pg.evaluate("window.__rotto = true"); pg.locator('.avviso-azione', has_text='Annulla').click(); pg.locator('.avviso', has_text='non ancora salvato').wait_for(); a = pg.evaluate(AVV)
    ok(pg.evaluate(PIANI) == prima and not any('rimessi com’erano' in x for x in a), 'A10 «Annulla» con la memoria piena: piani di prima, e dice che non è salvato (%s)' % a); pg.reload(); pg.wait_for_selector('.tabbar'); ok(pg.evaluate(PIANI) == prima, 'A10 e dopo aver riaperto l’app sono quelli di prima'); ctx.close()
    for ms in (0, 2, 8, 30):
        ctx, pg = pagina(); piani(pg, TRE); pg.evaluate("() => { window.P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); lez('U1', 4, 3, 'lz-z', V('U1', 1)[0].k); }"); url = pg.url; vecchio = pg.evaluate(VISTO)
        apri(pg); pg.locator('[data-ric=fatti] summary').click(); cambia(pg, lambda: pg.locator('[data-ric=fatti] .btn-testo').first.click()); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('5'))
        pg.evaluate("ms => { document.querySelector('.foglio-testa button.forte').click(); setTimeout(() => location.replace('about:blank'), ms); }", ms); pg.wait_for_url('about:blank'); pg.goto(url); pg.wait_for_selector('.tabbar'); v = pg.evaluate(VISTO)
        ok(v in (vecchio, '5/1 5/1 5/1 true'), 'A10 app chiusa %d ms dopo «Conferma»: tutto o niente (%s)' % (ms, v)); ctx.close()
    br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
