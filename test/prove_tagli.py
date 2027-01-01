"""N96 (01/01/2027): un taglio dei ripassi in «Ricalcola» non lascia il piano senza simulazioni, revisione e quiz cumulativi. Dai tasti, 360 px, IT ed EN, due piani appena nati e troppo lavoro.
- 1 per ogni taglio offerto: dopo «Conferma» ogni giorno finale ha la sua prova (prima ne sparivano fino a tutte);
- 2 nessun argomento esce in più rispetto a quelli che l'anteprima nomina, e il massimo del giorno resta quello scritto;
- 3 ogni prova più corta del previsto è detta nell'anteprima, con minuti di adesso e previsti, e niente di più."""
import re, sys
from playwright.sync_api import sync_playwright
from comune import servi, conferma_ricalcolo
from comune_ricalcola import strumenti, GIORNI
srv, base = servi(); err = []
FIN = """() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).flatMap(p => { const v = p.vincoliAI, { inizio } = Pianificatore.finDi(v), o = []; for (let k = 2; k < 40; k++) { const d = ymd(piuGiorni(daYmd(v.dataTarget), -k)); if (d < inizio || d <= ymd(oggi())) break; const y = p.giorni.filter(g => g.data === d).flatMap(g => g.voci).find(y => /~FIN~/.test(y.k)); o.push(y ? y.min : 0); if (!y || y.min < (k % 3 ? 90 : 120)) (window.__corte ||= []).push(y ? [String(y.min), ''] : ['', 'posto']); } return o; })"""
with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, base, err)
    for lin, (a, b) in (('it', ('Cellula', 'Forza')), ('en', ('Cell', 'Momentum'))):
        for g in (2, 4, 5, 7):
            ctx, pg = pagina(); piani(pg, [('BIO', a, 60, 9, 'ai-r1'), ('FIS', b, 60, 10, 'ai-r2')], {'maxOreGiorno': 6, 'personalizzata': True}); apri(pg); t = pg.locator('.pai-gradino[data-g="%d"]' % g)
            ok(t.count() == 1, '0 %s taglio %d: offerto (se manca, il caso va cambiato)' % (lin, g))
            t.click(); n = num(pg)[2]; d = pg.locator('[data-ric=prove]'); detto = sorted(re.findall(r': (?:(\d+) minuti|senza (posto))', d.text_content())) if d.count() else []; conferma_ricalcolo(pg); f = pg.evaluate(FIN); m = pg.evaluate(GIORNI); fuori = pg.evaluate("() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).reduce((t, p) => t + new Set([...(p.lezioniFuori || []), ...(p.unitaFuori || []).map(u => u.uid)]).size, 0)")
            ok(f and all(f), '1 %s taglio %d: tutte le %d prove in calendario, minuti %s' % (lin, g, len(f), f)); c = pg.evaluate('() => (window.__corte || []).sort()'); ok([list(x) for x in detto] == c, '3 %s taglio %d: %d prove più corte, tutte dette %s' % (lin, g, len(c), detto)); ok(fuori <= n and m['max'] <= 360 and not m['sopra'], '2 %s taglio %d: fuori %d, detti %d; giorno più pieno %d min' % (lin, g, fuori, n, m['max'])); ctx.close()
    br.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
