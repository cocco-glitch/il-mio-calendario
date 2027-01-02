"""N185 (03/01/2027): il riposo automatico di 48 ore riscriveva il piano da solo dopo gli errori nei quiz, anche a pochi giorni dall'esame e con le ore scelte a mano («Personalizzata»). In quei due casi adesso avvisa e basta,
una volta al giorno; negli altri resta com'era. Quiz veri, coi tocchi: errori che fanno salire la media (A) o due errori da «Certo» (B).
- P  Personalizzata, esame l'11/01: ogni giorno dal 3 al 9/01, condizioni A e B, nessuna attività tolta, e riaperta l'app è uguale; V  esame vicino e livello 2: lo stesso; L  livello 2 ed esame lontano: il riposo parte come prima;
- M  due piani insieme: un avviso solo al giorno;
- G  due errori da «Certo», «Ricalcola», un altro errore: il piano non cambia; R  un riposo già attivo si chiude da solo, senza altri tagli; D  due dispositivi: gli errori sull'uno non coprono il «Ricalcola» fatto sull'altro.
0 token. Uso: python3 test/riposo_automatico.py [P|V|M|L|G|R|D …]   (RIPOSO_MISURE=1 stampa i numeri)"""
import os, sys
from playwright.sync_api import sync_playwright
from comune import attendi_async, conferma_ricalcolo, servi
from comune_ricalcola import strumenti
GRUPPI = sys.argv[1:] or list('PVMLGRD'); srv, base = servi(); err = []
# 8 risposte giuste di una settimana fa: la media da cui si misura il peggioramento
STORIA = """() => { for (let i = 0; i < 8; i++) Stato.salva({ id: 'sq-v' + i, type: 'statq', updatedAt: 0, sk: 'qc-rip', n: 1, ok: 1, ultima: '2026-12-26', esito: true, c: {}, confidenceLog: [{ ts: '2026-12-26T10:00:00Z', corretto: true, livelloCertezza: 2 }] }, true); }"""
QUIZ = """([n, giro]) => { localStorage.setItem('imc-quiz-modo', 'neuro'); const id = 'qc-rip', qq = Array.from({ length: n }, (_, i) => ({ id: 'q-' + giro + '-' + i, sk: id, t: 'mcq', lv: 'Applicativo', q: 'Domanda ' + giro + ' ' + i + ': quale forma la membrana?', o: ['Il doppio strato', 'Il nucleo', 'La parete', 'Il fuso'], e: 'I fosfolipidi.', ew: ['No.', 'No.', 'No.'] }));
  Stato.salva({ id, type: 'qcreato', updatedAt: 0, titolo: 'Prova', materia: 'BIO', argomento: 'membrana', cosa: 'test', testoIncollato: '', fonti: [], domande: qq, creato: new Date().toISOString(), modelli: [], scartate: 0 }, true);
  QuizApp.apri({ tipo: 'step', id: 'qc', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] }, 'BIO', 'membrana', { id, k: 1, n: 1, titolo: 'Prova', tipo: 'P', problemi: false, pagine: '', quizFile: '' }, () => qq, { occh: 'test', titolo: 'Prova' }); }"""
# il lavoro rimasto: chiave e minuti di ogni attività, senza il giorno (un errore da «Certo» può anticipare un'applicazione, ed è un'altra funzione)
LAVORO = "id => { const p = Studio.pkPiani().find(p => p.id === id); return p.giorni.flatMap(g => g.voci.filter(v => v.min && !v.isBuffer).map(v => v.k + ' ' + v.min)).sort(); }"
INTERO = "id => { const p = Studio.pkPiani().find(p => p.id === id); return JSON.stringify([p.giorni, p.livelloIntensita, p.deload && p.deload.attivo]); }"
RIPOSO = "id => { const p = Studio.pkPiani().find(p => p.id === id); return !!(p.deload && p.deload.attivo); }"
AVVISI = "() => window.__avvisi.filter(t => /forse serve una pausa/.test(t)).length"
with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, *_ = strumenti(br, base, err); giri = [0]
    def di(*a):
        if os.environ.get('RIPOSO_MISURE'): print('   misura', *a, flush=True)
    def spia(pg): pg.evaluate("() => { window.__avvisi = []; new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => n.dataset && n.dataset.testo && window.__avvisi.push(n.dataset.testo)))).observe(document.body, { childList: true, subtree: true }); }")
    def giorno(pg, d): pg.clock.set_fixed_time('2027-01-%02dT09:00:00+01:00' % d); pg.clock.resume()
    def banco(opz, giorni=19, n=10): ctx, pg = pagina(); ctx.set_default_timeout(30000); piani(pg, [('BIO', 'Biologia', n, giorni, 'ai-r1')], opz); pg.evaluate(STORIA); spia(pg); return ctx, pg
    def sbaglia(pg, n, cert):
        giri[0] += 1; pg.evaluate(QUIZ, [n, giri[0]])
        for i in range(n):
            pg.locator('.qz-opz-b').first.wait_for(); pg.locator('[data-cert="%d"]' % cert).click(); pg.locator('.qz-opz-b', has_text='nucleo').click(); pg.locator('[data-az=avanti]').wait_for()
            if i < n - 1: pg.locator('[data-az=avanti]').click(); pg.wait_for_function("i => document.querySelector('.qz-opz-b') && document.body.innerText.includes('Domanda ' + i + ':')", arg='%d %d' % (giri[0], i + 1))
        pg.wait_for_timeout(1500)   # il ricalcolo parte da solo e non lascia un segno quando NON parte: si aspetta il suo tempo
        pg.evaluate("() => document.querySelectorAll('dialog, .visore').forEach(d => d.remove())")
    PERS = {'maxOreGiorno': 9, 'personalizzata': True}
    def prova(nome, opz, d, n, cert):
        ctx, pg = banco(opz); giorno(pg, d); a, i = pg.evaluate(LAVORO, 'ai-r1'), pg.evaluate(INTERO, 'ai-r1'); sbaglia(pg, n, cert); b, j = pg.evaluate(LAVORO, 'ai-r1'), pg.evaluate(INTERO, 'ai-r1'); m = lambda l: sum(int(x.split()[-1]) for x in l)
        di(nome, '%d/01' % d, 'certezza', cert, '| voci', len(a), '→', len(b), 'minuti', m(a), '→', m(b), 'identico', i == j, 'riposo', pg.evaluate(RIPOSO, 'ai-r1'), pg.evaluate('() => window.__avvisi'))
        ok(a == b and not pg.evaluate(RIPOSO, 'ai-r1') and (cert == 3 or i == j), '%s il %d/01, %s: nessuna attività tolta (%d, %d)' % (nome, d, 'due errori da «Certo»' if cert == 3 else 'errori sopra la media', len(a), len(b)))
        v = pg.evaluate(AVVISI); sbaglia(pg, 2, cert); ok(v == 1 and pg.evaluate(AVVISI) == 1, '%s lo dice una volta sola quel giorno (%s)' % (nome, v))
        pg.evaluate('() => Stato.scritto()'); j = pg.evaluate(INTERO, 'ai-r1'); pg.reload(); pg.wait_for_selector('.tabbar'); pg.evaluate('() => Studio.pronto()'); ok(pg.evaluate(INTERO, 'ai-r1') == j, '%s riaperta l’app il piano è lo stesso' % nome); ctx.close()
    if 'P' in GRUPPI:
        for d in range(3, 10): prova('P', PERS, d, 4, 1); prova('P', PERS, d, 2, 3)
    if 'V' in GRUPPI: prova('V', {'livelloIntensita': 2, 'maxOreGiorno': 3}, 3, 4, 1); prova('V', {'livelloIntensita': 2, 'maxOreGiorno': 3}, 3, 2, 3)
    if 'V' in GRUPPI:
        for giorni, atteso in ((25, 1), (26, 0)): ctx, pg = banco({'livelloIntensita': 2, 'maxOreGiorno': 3}, giorni, 3); giorno(pg, 3); t = pg.evaluate("() => Studio.pkPiani().find(p => p.id === 'ai-r1').vincoliAI.dataTarget"); sbaglia(pg, 2, 3); v = pg.evaluate(AVVISI); ok(v == atteso and pg.evaluate(RIPOSO, 'ai-r1') == (not atteso), 'V il confine: esame il %s, %s' % (t, 'a 14 giorni avvisa e basta' if atteso else 'a 15 il riposo parte')); ctx.close()
    if 'M' in GRUPPI:
        ctx, pg = pagina(); ctx.set_default_timeout(30000); piani(pg, [('BIO', 'Biologia', 6, 19, 'ai-r1'), ('BIO', 'Cellula', 5, 20, 'ai-r2')], PERS); pg.evaluate(STORIA); spia(pg); giorno(pg, 3); a = [pg.evaluate(INTERO, i) for i in ('ai-r1', 'ai-r2')]; sbaglia(pg, 4, 1); sbaglia(pg, 2, 1)
        ok([pg.evaluate(INTERO, i) for i in ('ai-r1', 'ai-r2')] == a and pg.evaluate(AVVISI) == 1, 'M due piani: fermi tutti e due, e un avviso solo (%s)' % pg.evaluate(AVVISI)); giorno(pg, 4); sbaglia(pg, 4, 1); ok(pg.evaluate(AVVISI) == 2, 'M il giorno dopo lo ridice, una volta'); ctx.close()
    if 'L' in GRUPPI:
        for n, cert in ((4, 1), (2, 3)): ctx, pg = banco({'livelloIntensita': 2, 'maxOreGiorno': 3}, 60); giorno(pg, 3); sbaglia(pg, n, cert); attendi_async(pg, "async () => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); return !!(p.deload && p.deload.attivo); }", timeout=15000); ok(pg.evaluate(AVVISI) == 0, 'L esame lontano e livello 2: il riposo parte come prima'); ctx.close()
    if 'G' in GRUPPI:   # tre argomenti e tre ore: con un piano più pieno il riposo scattava lo stesso, ma rinunciava perché dopo il piano «non regge»
        ctx, pg = banco({'maxOreGiorno': 3, 'personalizzata': True}, n=3); giorno(pg, 3); sbaglia(pg, 2, 3); apri(pg); conferma_ricalcolo(pg); a = pg.evaluate(LAVORO, 'ai-r1'); sbaglia(pg, 1, 3); b = pg.evaluate(LAVORO, 'ai-r1'); ok(a == b and not pg.evaluate(RIPOSO, 'ai-r1'), 'G due errori da «Certo», «Ricalcola», un altro errore: il piano non cambia (%d, %d)' % (len(a), len(b))); ctx.close()
    ATTIVA = "() => { const o = Pianificatore.monitoraAffaticamento, p = Studio.pkPiani().find(p => p.id === 'ai-r1'), d = Pianificatore.attivaDeload(p, { oggi: ymd(oggi()), motivo: 'prova' }); return AdattaPiano.ricalcola(d, undefined, { vivo: () => true }); }"
    if 'R' in GRUPPI:
        ctx, pg = banco(PERS); giorno(pg, 3); l0 = pg.evaluate("() => Studio.pkPiani().find(p => p.id === 'ai-r1').livelloIntensita"); pg.evaluate(ATTIVA); ok(pg.evaluate(RIPOSO, 'ai-r1'), 'R si parte da un riposo già attivo, messo dalla versione di prima'); a = pg.evaluate(LAVORO, 'ai-r1')
        sbaglia(pg, 4, 1); ok(pg.evaluate(LAVORO, 'ai-r1') == a, 'R altri errori mentre è attivo: nessun altro taglio'); giorno(pg, 6); sbaglia(pg, 2, 3); x = pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); return [p.deload.attivo, p.livelloIntensita]; }")
        ok(x == [False, l0] and pg.evaluate(LAVORO, 'ai-r1') == a, 'R il 6/01 è chiuso, al livello di prima e senza altri tagli (%s)' % x); ctx.close()
    if 'D' in GRUPPI:
        PK = "() => JSON.stringify([...Stato.rec.values()].filter(r => r.id === 'pk-ai-r1'))"; UNISCI = "r => Stato.unisci(JSON.parse(r))"
        for cert, n, ore in ((1, 4, 8), (3, 2, 8), (1, 4, 7), (3, 2, 10), (1, 4, 11)):
            ca, pa = banco(PERS); cb, pb = banco(PERS); pb.evaluate("r => { Stato.rec.delete('pk-ai-r1'); return Stato.unisci(JSON.parse(r)); }", pa.evaluate(PK)); giorno(pa, 3); giorno(pb, 3)
            apri(pa); cambia(pa, lambda: pa.locator('.ric [aria-label="Ore al giorno"]').fill(str(ore))); conferma_ricalcolo(pa); a = pa.evaluate(LAVORO, 'ai-r1'); pb.clock.fast_forward(300000); sbaglia(pb, n, cert); ra, rb = pa.evaluate(PK), pb.evaluate(PK); pa.evaluate(UNISCI, rb); pb.evaluate(UNISCI, ra); x = [p.evaluate(LAVORO, 'ai-r1') == a for p in (pa, pb)]; r = [p.evaluate(RIPOSO, 'ai-r1') for p in (pa, pb)]
            di('D certezza', cert, 'ore', ore, 'uguale ad A', x, 'riposo', r); ok(x == [True, True] and r == [False, False], 'D %s: resta il «Ricalcola» fatto a mano sull’altro dispositivo (%s)' % ('errori da «Certo»' if cert == 3 else 'errori sopra la media', x)); ca.close(); cb.close()
    br.close()
print('FALLITI: %d' % len(err) if err else 'TUTTO OK'); srv.shutdown(); sys.exit(1 if err else 0)
