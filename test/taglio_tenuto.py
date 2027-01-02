"""N158 (03/01/2027): «Ricalcola» riparte dal taglio dei ripassi che il piano ha già. Prima si apriva senza: con «Conferma» il taglio si perdeva, e tornavano da fare quiz e mappe di chi è già studiato,
davanti agli argomenti nuovi («Scegli tu» ne lasciava fuori 43 su 43). Due piani, 101 argomenti, 58 fatti, esame fra 9 giorni. Tutto coi tocchi veri, 360 px, 0 token.
- R  12 ore e «Senza ripassi» → «Ricalcola» a 7 ore, «Conferma», poi «Scegli tu»: il taglio resta e gli argomenti nuovi entrano; «Annulla» rimette tutto;
- T  toccato, il taglio si toglie, e resta tolto cambiando le ore; con le ore che bastano il taglio resta scelto e si vede;
- D  due piani con tagli diversi: ognuno il suo, anche spegnendo e riaccendendo «Tutti i piani attivi»; un altro si sceglie e vale per tutti; chiusa «Scegli tu» torna quello di prima;
- N  piani senza taglio: nessun taglio scelto da solo, e con «Tutti i piani attivi» non ne prendono uno dall'altro;
- P  lo stesso arrivando da «Ripianifica i ritardi» → «Ricalcola il piano»; V  a tre giorni dall'esame il taglio non si perde;
- S  chi aveva scelto a mano ritrova la scelta, col suo taglio; C  cambiati i «Ripassi», se non resta scelto niente torna la proposta; «Ci sta tutto» dice se vale solo per gli argomenti scelti.
Uso: python3 test/taglio_tenuto.py [R|T|D|N|P|V|S|C …]   (TAGLIO_MISURE=1 stampa i numeri)"""
import os, sys
from playwright.sync_api import sync_playwright
import comune_ricalcola
from comune import conferma_ricalcolo, ricalcolo_pronto, servi
comune_ricalcola.CREA = comune_ricalcola.CREA.replace('minutiBase: 160', 'minutiBase: 60')
GRUPPI = sys.argv[1:] or list('RTDNPVSC'); srv, base = servi(); err = []
SCELTO = "() => [...document.querySelectorAll('.pai-gradino[aria-pressed=true]')].map(b => +b.dataset.g)"
SCALA = "() => [...document.querySelectorAll('.pai-gradino')].map(b => +b.dataset.g)"
# argomenti mai fatti con la lezione in calendario da oggi; taglio di ogni piano
NUOVI = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).reduce((t, p) => t + new Set(p.giorni.filter(g => g.data >= ymd(oggi())).flatMap(g => g.voci).filter(v => v.uid && v.livelloCognitivo === 1 && !v.isRipassoFSRS && !Studio.stepFatto(v.k, p)).map(v => v.uid)).size, 0)"
TAGLI = "() => Object.fromEntries(Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => [p.vincoliAI.materiaCodice, p.gradino ? p.gradino.g : 0]))"
FATTI = "n => { for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p))) for (const v of p.giorni.flatMap(g => g.voci)) if (v.uid && +v.uid.slice(1) <= (n[p.id] || 0)) Studio.segna('step-' + v.k, { fatta: true }); }"
ORE = '.ric [aria-label="Ore al giorno"]'; FASCIA = [{'giornoSettimana': d, 'oraInizio': '09:00', 'oraFine': '18:00'} for d in range(7)]

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, *_ = comune_ricalcola.strumenti(br, base, err)
    def di(*a):
        if os.environ.get('TAGLIO_MISURE'): print('   misura', *a, flush=True)
    def banco(gb, gf, nb=60, nf=41, nato=False, fatti=True):   # nato = come esce da «Crea piano»: 4 ore, 15-19, taglio mai ricalcolato
        ctx, pg = pagina(); ctx.set_default_timeout(30000)
        for cod, nome, n, pid, g in (('BIO', 'Cellula', nb, 'ai-r1', gb), ('FIS', 'Momentum', nf, 'ai-r2', gf)): piani(pg, [(cod, nome, n, 19, pid)], {'gradino': g, 'maxOreGiorno': 4, 'finestreSettimanali': [{**f, 'oraInizio': '15:00', 'oraFine': '19:00'} for f in FASCIA]} if nato else {'gradino': g, 'maxOreGiorno': 12, 'finestreSettimanali': FASCIA, 'personalizzata': True, **({'oreFisse': True} if g > 1 else {})})
        if fatti: pg.evaluate(FATTI, {'ai-r1': 35, 'ai-r2': 23})
        pg.clock.set_fixed_time('2027-01-02T07:00:00+01:00'); pg.clock.resume(); return ctx, pg
    ore = lambda pg, n: cambia(pg, lambda: pg.locator(ORE).fill(n)); tocca = lambda pg, g: pg.locator('.pai-gradino[data-g="%d"]' % g).click()
    def scegli(pg): pg.get_by_role('button', name='Scegli tu gli argomenti', exact=True).last.click(); pg.wait_for_selector('.sa-ore'); return pg.get_by_role('combobox', name='Ripassi').input_value()
    if 'R' in GRUPPI:
        ctx, pg = banco(5, 5, nato=True); apri(pg); ore(pg, '12'); pg.locator('.ric details.pai-indice > summary').click()
        for e, v in (('Dalle', '09:00'), ('Alle', '18:00')): cambia(pg, lambda: pg.locator('.ric [aria-label=%s]' % e).fill(v))
        if pg.evaluate(SCELTO) != [5]: tocca(pg, 5)   # prima della cura andava scelto ogni volta
        conferma_ricalcolo(pg); ok(pg.evaluate(TAGLI) == {'BIO': 5, 'FIS': 5}, 'R si parte da 12 ore e «Senza ripassi» %s' % pg.evaluate(TAGLI)); prima, n0 = pg.evaluate(comune_ricalcola.PIANI), pg.evaluate(NUOVI)
        apri(pg); ok(pg.evaluate(SCELTO) == [5], 'R «Ricalcola» si apre con «Senza ripassi» già scelto %s' % pg.evaluate(SCELTO)); ore(pg, '7'); ok(pg.evaluate(SCELTO) == [5], 'R a 7 ore resta scelto'); n = num(pg); ok(pg.evaluate(comune_ricalcola.PIANI) == prima, 'R prima di «Conferma» niente è salvato')
        conferma_ricalcolo(pg); n1 = pg.evaluate(NUOVI); ok(pg.evaluate(TAGLI) == {'BIO': 5, 'FIS': 5}, 'R dopo «Conferma» il taglio c’è ancora %s' % pg.evaluate(TAGLI)); ok(n1 == n[1] and n1 >= 30, 'R argomenti nuovi in calendario %d, a schermo %s' % (n1, n))
        pg.locator('.avviso button', has_text='Annulla').last.click(); pg.wait_for_selector('.avviso:has-text("rimess")'); ok(pg.evaluate(comune_ricalcola.PIANI) == prima, 'R «Annulla» rimette tutto identico'); apri(pg); ore(pg, '7'); conferma_ricalcolo(pg)
        apri(pg); t = scegli(pg); f = ' '.join(pg.locator('.sa [aria-label="Quali argomenti vedere"]').inner_text().split()); ok(t == '5' and f.startswith('Tutti 43'), 'R «Scegli tu» parte da «Senza ripassi» e mostra solo i 43 da fare: %s, %s' % (t, f))
        pg.locator('.sa .btn', has_text='Avanti').click(); b = pg.locator('.sa .btn', has_text='Conferma'); b.wait_for(); b.click(); pg.wait_for_function("() => !document.querySelector('.sa, .ric')"); n2 = pg.evaluate(NUOVI); ok(n2 >= 25, 'R dopo «Scegli tu» gli argomenti nuovi sono %d su 43' % n2); di('R nuovi: 12 ore', n0, '| Ricalcola 7', n1, '| poi Scegli tu', n2); ctx.close()
    if 'T' in GRUPPI:
        ctx, pg = banco(5, 5); apri(pg); tocca(pg, 5); ok(pg.evaluate(SCELTO) == [], 'T toccato, il taglio si toglie'); ore(pg, '7'); ok(pg.evaluate(SCELTO) == [], 'T e resta tolto cambiando le ore'); conferma_ricalcolo(pg); ok(set(pg.evaluate(TAGLI).values()) <= {0, 1}, 'T con «Conferma» si perde, come chiesto %s' % pg.evaluate(TAGLI)); ctx.close()
        ctx, pg = banco(5, 5, 6, 5, fatti=False); apri(pg); ok(pg.evaluate(SCELTO) == [5] and num(pg)[2] == 0 and pg.evaluate(SCALA) == [5], 'T ci sta tutto anche senza: il taglio resta, scelto e visibile %s' % pg.evaluate(SCALA)); conferma_ricalcolo(pg); ok(pg.evaluate(TAGLI) == {'BIO': 5, 'FIS': 5}, 'T e resta dopo «Conferma»'); ctx.close()
        for g, a in ((3, [2]), (7, []), (6, [])):   # 6 e 7 sono misurati sulle ore di allora: si rifanno, come prima
            ctx, pg = banco(g, g, 14, 10, fatti=False); apri(pg); ok(pg.evaluate(SCELTO) == a, 'T piano col taglio %d: scelto %s' % (g, pg.evaluate(SCELTO))); ctx.close()
    if 'D' in GRUPPI:
        ctx, pg = banco(5, 1); tutti = pg.locator('.ric input[type=checkbox]').first
        apri(pg); t = pg.locator('.pai-gradino[data-g="-1"]').inner_text() if pg.locator('.pai-gradino[data-g="-1"]').count() else ''; ok(pg.evaluate(SCELTO) == [-1] and 'senza ripassi' in t and 'con tutti i ripassi' in t, 'D ognuno il suo, scelto e detto: %s' % ' '.join(t.split())[:200])
        cambia(pg, tutti.click); ok(pg.evaluate(SCELTO) == [5], 'D un piano solo: il suo taglio %s' % pg.evaluate(SCELTO)); cambia(pg, tutti.click); ok(pg.evaluate(SCELTO) == [-1], 'D riaccesi tutti e due: di nuovo ognuno il suo %s' % pg.evaluate(SCELTO))
        v = scegli(pg); pg.locator('.sa [aria-label="Indietro"]').click(); pg.wait_for_function("() => !document.querySelector('.sa')"); ricalcolo_pronto(pg); ok(v == '-1' and pg.evaluate(SCELTO) == [-1], 'D chiusa «Scegli tu» torna com’era: %s, %s' % (v, pg.evaluate(SCELTO)))
        conferma_ricalcolo(pg); v = pg.evaluate(TAGLI); ok(v['BIO'] == 5 and v['FIS'] in (0, 1), 'D dopo «Conferma» ognuno ha ancora il suo %s' % v); apri(pg, 'ai-r2'); ok(pg.evaluate(SCELTO) == [-1], 'D lo stesso entrando dall’altro piano'); tocca(pg, 4); conferma_ricalcolo(pg); ok(pg.evaluate(TAGLI) == {'BIO': 4, 'FIS': 4}, 'D scelto un taglio, vale per tutti %s' % pg.evaluate(TAGLI)); ctx.close()
    if 'N' in GRUPPI:
        ctx, pg = banco(1, 1); apri(pg); ore(pg, '7'); ok(pg.evaluate(SCELTO) == [] and -1 not in pg.evaluate(SCALA), 'N senza tagli: nessuno scelto da solo %s' % pg.evaluate(SCALA)); v = scegli(pg); pg.locator('.sa [aria-label="Indietro"]').click(); pg.wait_for_function("() => !document.querySelector('.sa')"); ricalcolo_pronto(pg)
        ok(v == '0' and pg.evaluate(SCELTO) == [] and -1 not in pg.evaluate(SCALA), 'N e nemmeno chiusa «Scegli tu» %s' % pg.evaluate(SCALA)); ctx.close()
    if 'P' in GRUPPI:
        ctx, pg = pagina(); piani(pg, [('BIO', 'Cellula', 30, 24, 'ai-r1')], {'gradino': 5, 'oreFisse': True, 'maxOreGiorno': 3})
        pg.evaluate("() => { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-r1'))); p.vincoliAI.maxOreGiorno = .5; for (const g of p.giorni) g.voci = g.voci.filter(v => !v.isBuffer); PianiAI.salvaPiano(p); }"); pg.clock.set_fixed_time('2026-12-28T07:00:00+01:00'); pg.clock.resume()
        pg.evaluate("() => apriRipianifica(Studio.pkPiani().find(p => p.id === 'ai-r1'))"); pg.get_by_role('button', name='Ricalcola il piano').click(); pg.locator('.ric').wait_for(); ricalcolo_pronto(pg); v = pg.evaluate(SCELTO); ore(pg, '3'); ok(v == [5] and pg.evaluate(SCELTO) == [5], 'P da «Ripianifica i ritardi» il taglio è già scelto %s' % v)
        conferma_ricalcolo(pg); v = pg.evaluate(TAGLI); ok(v == {'BIO': 5}, 'P e resta dopo «Conferma» %s' % v); ctx.close()
    if 'V' in GRUPPI:
        for g in ('06', '08', '09'):
            ctx, pg = banco(5, 5); pg.clock.set_fixed_time('2027-01-%sT07:00:00+01:00' % g); pg.clock.resume(); apri(pg); ore(pg, '7'); v = (num(pg), pg.evaluate(SCELTO), pg.evaluate(SCALA)); di('V %s/01' % g, v); conferma_ricalcolo(pg); t = pg.evaluate(TAGLI); ok(t == {'BIO': 5, 'FIS': 5}, 'V il %s/01, esame l’11: dopo «Conferma» il taglio c’è ancora %s, a schermo %s' % (g, t, v)); ctx.close()
    VIA = "() => Object.fromEntries(Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => [p.id, [...(p.vincoliAI.fuori || [])].sort()]))"
    def salva(pg): pg.locator('.sa .btn', has_text='Avanti').click(); b = pg.locator('.sa .btn', has_text='Conferma'); b.wait_for(); b.click(); pg.wait_for_function("() => !document.querySelector('.sa, .ric')")
    dentro = lambda pg: pg.evaluate("() => { const t = [...document.querySelectorAll('.sa [aria-label=\"Quali argomenti vedere\"] button')].map(b => b.innerText).join(' '); return +(/Dentro\\s*(\\d+)/.exec(t) || [])[1]; }")
    if 'S' in GRUPPI:
        ctx, pg = banco(5, 5); apri(pg); scegli(pg); salva(pg); via = pg.evaluate(VIA); ok(sum(map(len, via.values())) > 0, 'S scelta a mano: tolti %s' % {k: len(x) for k, x in via.items()}); n0 = pg.evaluate(NUOVI)
        apri(pg); ore(pg, '7'); ok(pg.evaluate(SCELTO) == [5], 'S «Ricalcola» parte dal suo taglio'); conferma_ricalcolo(pg); ok(pg.evaluate(VIA) == via and pg.evaluate(TAGLI) == {'BIO': 5, 'FIS': 5}, 'S dopo «Conferma» la scelta a mano e il taglio sono quelli di prima %s' % pg.evaluate(TAGLI))
        apri(pg); t = scegli(pg); n = dentro(pg); ok(t == '5' and n == 43 - sum(map(len, via.values())), 'S riaperta «Scegli tu»: %s, dentro %d di 43, tolti %d' % (t, n, sum(map(len, via.values())))); di('S nuovi: scelti', n0, '| Ricalcola 7', pg.evaluate(NUOVI)); ctx.close()
    if 'C' in GRUPPI:
        ctx, pg = banco(5, 5); apri(pg); ore(pg, '7')
        if pg.evaluate(SCELTO): tocca(pg, 5)   # chi aveva già perso il taglio
        conferma_ricalcolo(pg); apri(pg); scegli(pg); salva(pg); via = sum(map(len, pg.evaluate(VIA).values())); n0 = pg.evaluate(NUOVI)
        apri(pg); scegli(pg); pg.get_by_role('combobox', name='Ripassi').select_option('5'); pg.wait_for_function("() => /Tutti\\s*43/.test(document.querySelector('.sa [aria-label=\"Quali argomenti vedere\"]').innerText)"); n = dentro(pg); di('C esclusi', via, 'nuovi', n0, '| cambiati i ripassi, dentro', n); ok(n > 0 and pg.locator('.sa .btn', has_text='Avanti').is_enabled(), 'C cambiati i «Ripassi» non resta la scelta vuota: dentro %d di 43' % n)
        if n: salva(pg)
        ok(pg.evaluate(NUOVI) >= 25, 'C e con «Conferma» gli argomenti nuovi sono %d su 43' % pg.evaluate(NUOVI))
        ctx.close(); ctx, pg = banco(5, 5, 6, 5, fatti=False); apri(pg); scegli(pg); frase = lambda: ' '.join(pg.locator('.ric-frase').first.inner_text().split())
        pg.locator('.sa-ap').first.click(); pg.locator('.sa-a').first.click(); salva(pg); apri(pg); ok(frase().startswith('Ci sta tutto quello che hai scelto.'), 'C un argomento tolto a mano: «%s»' % frase()[:70]); ctx.close()
        ctx, pg = banco(1, 1, 6, 5, fatti=False); apri(pg); ok(frase().startswith('Ci sta tutto. '), 'C niente di tolto: «%s»' % frase()[:50]); ctx.close()
    br.close()
print('FALLITI: %d' % len(err) if err else 'TUTTO OK'); srv.shutdown(); sys.exit(1 if err else 0)
