"""N128 (02/01/2027): due piani con tagli dei ripassi diversi in «Scegli tu gli argomenti». Ogni piano parte col SUO taglio, da qualunque dei due si entri; un altro si sceglie in modo esplicito e vale per tutti.
- 1 i minuti di ogni materia sono quelli col taglio del suo piano e non cambiano col piano da cui si entra; controprova: con un taglio solo per tutti sono diversi;
- 2 «Conferma» senza toccare il menu: ogni piano tiene il suo taglio; 3 scelto un taglio, vale per tutti; chiusa la schermata torna quello di prima;
- 4 stesso taglio nei due piani, o un piano solo: il menu è quello di sempre. 0 token."""
import sys
from playwright.sync_api import sync_playwright
from comune import conferma_ricalcolo, servi, ricalcolo_pronto
from comune_ricalcola import strumenti
srv, base = servi(); err = []
AGGANCIA = "() => caricaChunk('scegli-argomenti.js', () => typeof SceltaUI !== 'undefined').then(() => { if (SceltaUI.vera) return; const f = SceltaUI.apri; SceltaUI.vera = 1; SceltaUI.apri = o => { SceltaUI.ultima = o; f(o); }; })"
# minuti di tutti gli argomenti da fare, per materia: quelli che la schermata riceve
MIN = "() => { const t = {}; for (const a of SceltaUI.ultima.righe) t[a.materia] = (t[a.materia] || 0) + a.minuti; return t; }"
TAGLI = "() => Object.fromEntries(Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => [p.vincoliAI.materiaCodice, p.gradino ? p.gradino.g : 0]))"
with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, base, err)
    def banco(l):   # l: (codice, nome, argomenti, giorni, pid, gradino)
        ctx, pg = pagina()
        for *p, g in l: piani(pg, [tuple(p)], {'gradino': g, 'oreFisse': True})
        pg.evaluate(AGGANCIA); return ctx, pg
    def entra(pg, pid):
        pg.evaluate("() => { document.querySelectorAll('dialog').forEach(d => d.remove()); SceltaUI.ultima = null; }")
        pg.evaluate("id => AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === id), true)", pid)
        pg.wait_for_function("() => SceltaUI.ultima", timeout=60000); return pg.evaluate(MIN)
    B, F = ('BIO', 'Cellula', 14, 12, 'ai-r1'), ('FIS', 'Momentum', 14, 12, 'ai-r2')
    rif = {}
    for g in (1, 4, 5):   # riferimento: gli stessi due piani con lo stesso taglio
        ctx, pg = banco([(*B, g), (*F, g)]); rif[g] = entra(pg, 'ai-r1'); ok(pg.evaluate("() => SceltaUI.ultima.tagli.length") == 4, '4 stesso taglio (%d): il menu di sempre' % g); ctx.close()
    print('  riferimento', rif); ok(rif[1]['BIO'] > rif[4]['BIO'] > rif[5]['BIO'], '1 controprova: il taglio cambia i minuti')
    for gb, gf in ((4, 1), (1, 4), (5, 4)):
        att = {'BIO': rif[gb]['BIO'], 'FIS': rif[gf]['FIS']}
        ctx, pg = banco([(*B, gb), (*F, gf)])
        for da in ('ai-r1', 'ai-r2'):
            v = entra(pg, da); ok(v == att, '1 tagli %d e %d, si entra da %s: ogni piano col suo %s, attesi %s' % (gb, gf, da, v, att))
        ctx.close()
    # 2-3 «Conferma», «Annulla», taglio esplicito, chiusura
    VOCE = "() => { const o = SceltaUI.ultima; return [o.taglio, o.tagli.map(x => x.nome), o.tagli[0].testo]; }"
    GREZZI = "() => Studio.pkPiani().filter(p => PianiAI.eAI(p)).map(p => JSON.stringify({ ...p, aggiornato: 0 })).sort()"
    # dai piani salvati, senza passare dalla schermata: minuti da fare col taglio scritto nel piano, e minuti messi in calendario
    SALVATI = """() => { const da = {}, cal = {}; for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p))) { const m = p.vincoliAI.materiaCodice, uu = p.unita.concat(p.unitaFuori || []);
      da[m] = [...Pianificatore.minutiPer(p.vincoliAI, uu, Pianificatore.calcolaFattibilita(p.vincoliAI, uu, { oggi: ymd(oggi()) }), {}).values()].reduce((a, b) => a + b, 0);
      cal[m] = p.giorni.filter(g => g.data >= ymd(oggi())).flatMap(g => g.voci).filter(v => v.uid && !Studio.stepFatto(v.k, p)).reduce((a, v) => a + (v.min || 0), 0); } return { da, cal }; }"""
    CALCOLA = "async g => { const o = SceltaUI.ultima; let r = o.righe, q = o.quote, s = o.proposta; if (g !== null) { const x = await o.conTaglio(g, q); r = x.righe; q = x.quote; s = x.proposta; } const e = await o.calcola(s, q); const t = {}; for (const a of r) t[a.materia] = (t[a.materia] || 0) + a.minuti; return { t, messi: e.messi }; }"
    def conferma(pg): pg.evaluate("() => document.querySelectorAll('dialog.sa').forEach(d => d.remove())"); return pg.evaluate("() => SceltaUI.ultima.conferma()")
    for da in ('ai-r1', 'ai-r2'):
        ctx, pg = banco([(*B, 4), (*F, 1)]); entra(pg, da); v = pg.evaluate(VOCE); prima = pg.evaluate(GREZZI)
        ok(v[:2] == [-1, ['Com’è in ogni piano', 'Con tutti i ripassi', 'Solo lezione e quiz', 'Un ripasso per argomento', 'Senza ripassi']] and 'Cellula: un ripasso per argomento.' in v[2] and 'Momentum: con tutti i ripassi.' in v[2], '2 la voce e che cosa dice: %s' % v[2])
        x = pg.evaluate(CALCOLA, None); ok(pg.evaluate(GREZZI) == prima, '2 prima di «Conferma» niente è salvato'); si = conferma(pg); g, z = pg.evaluate(TAGLI), pg.evaluate(SALVATI)
        ok(si and g['BIO'] == 4 and g['FIS'] in (0, 1), '2 «Conferma» da %s: ogni piano tiene il suo taglio %s' % (da, g))
        ok(x['t'] == z['da'] and x['messi'] == sum(z['cal'].values()), '2 le ore mostrate sono quelle dei piani salvati: %s e %s, in calendario %d e %s' % (x['t'], z['da'], x['messi'], z['cal']))
        pg.locator('.avviso button', has_text='Annulla').last.click(); pg.wait_for_selector('.avviso:has-text("rimess")'); ok(pg.evaluate(GREZZI) == prima, '2 «Annulla»: i due piani com’erano')
        entra(pg, da); x = pg.evaluate(CALCOLA, 5); si = conferma(pg); g = pg.evaluate(TAGLI); ok(si and g == {'BIO': 5, 'FIS': 5}, '3 taglio scelto: vale per tutti %s' % g)
        ctx.close()
    ctx, pg = banco([(*B, 4), (*F, 1)]); entra(pg, 'ai-r1'); prima = pg.evaluate(GREZZI); pg.evaluate("async () => { const o = SceltaUI.ultima; await o.conTaglio(5, o.quote); await o.conTaglio(-1, o.quote); }")
    m = pg.evaluate("async () => { const o = SceltaUI.ultima, x = await o.conOre(o.ore, o.quote), t = {}; for (const a of x.righe) t[a.materia] = (t[a.materia] || 0) + a.minuti; return t; }"); ok(m == {'BIO': rif[4]['BIO'], 'FIS': rif[1]['FIS']}, '3 si torna a «Com’è in ogni piano» %s' % m)
    pg.evaluate("() => SceltaUI.ultima.chiusa()"); ricalcolo_pronto(pg); ok(pg.evaluate(GREZZI) == prima and pg.evaluate("() => [...document.querySelectorAll('.pai-gradino[aria-pressed=true]')].map(b => b.dataset.g)") == ['-1'], '3 chiusa: niente salvato, in «Ricalcola» ognuno col suo taglio, come all’apertura (N158; fino al 02/01 nessuno era scelto)')
    t = ' '.join(pg.locator('.pai-gradino[aria-pressed=true]').all_inner_texts()).replace('\n', ' '); ok('Cellula: un ripasso per argomento.' in t and 'Momentum: con tutti i ripassi.' in t, '3 la voce scelta nomina il taglio di ogni piano: %s' % t)
    pg.evaluate("() => document.querySelectorAll('dialog.sa').forEach(d => d.remove())"); conferma_ricalcolo(pg); g = pg.evaluate(TAGLI); ok(g['BIO'] == 4 and g['FIS'] in (0, 1), '3 «Conferma» di «Ricalcola»: BIO resta a 4, FIS con tutti i ripassi %s' % g); ctx.close()
    # 2 piani larghi, tutto entra: chi non ha tagli perde il segno come da sempre, l'altro tiene il suo
    ctx, pg = banco([('BIO', 'Cellula', 3, 30, 'ai-r1', 4), ('FIS', 'Momentum', 3, 30, 'ai-r2', 1)]); entra(pg, 'ai-r1'); pg.evaluate(CALCOLA, None); conferma(pg); g = pg.evaluate(TAGLI); ok(g == {'BIO': 4, 'FIS': 0}, '2 piani larghi: il segno si toglie solo a chi non ha tagli %s' % g); ctx.close()
    # 4 un piano solo; 5 tagli 6 e 7
    ctx, pg = banco([(*B, 4)]); entra(pg, 'ai-r1'); v = pg.evaluate(VOCE); ok(v[0] == 4 and len(v[1]) == 4, '4 un piano solo: parte col suo taglio, menu di sempre'); ctx.close()
    for g6 in (6, 7):
        ctx, pg = banco([(*B, g6), (*F, 4)]); t0 = pg.evaluate(TAGLI); entra(pg, 'ai-r1'); v = pg.evaluate(VOCE); x = pg.evaluate(CALCOLA, None); conferma(pg); t1 = pg.evaluate(TAGLI)
        ok(v[2] == 'Cellula: con tutti i ripassi (aveva «%s»). Momentum: un ripasso per argomento.' % ('Solo le unità più importanti' if g6 == 6 else 'Tutto, compresso') and t1['FIS'] == 4 and t1['BIO'] in (0, 1), '5 taglio %d: la riga dice ciò che succederà, %s → %s' % (g6, t0, t1)); ctx.close()
    # 6 il taglio che si perde si dice prima di «Conferma», nella riga sotto il menu
    SOTTO = "() => document.querySelector('.sa-t').nextElementSibling.innerText.trim()"; P7 = ' aveva «Tutto, compresso»: qui parte con tutti i ripassi.'; P6 = P7.replace('Tutto, compresso', 'Solo le unità più importanti')
    for l, att in (([(*B, 7)], 'Il piano' + P7), ([(*B, 6)], 'Il piano' + P6), ([(*B, 7), (*F, 1)], 'Cellula' + P7), ([(*B, 1), (*F, 6)], 'Momentum' + P6), ([(*B, 1)], ''), ([(*B, 1), (*F, 1)], '')):
        ctx, pg = banco(l); entra(pg, 'ai-r1'); v = pg.evaluate(SOTTO); ok(v == att, '6 tagli %s: «%s»' % ([x[-1] for x in l], v)); ctx.close()
    br.close()
print('FALLITI: %d' % len(err) if err else 'TUTTO OK'); srv.shutdown(); sys.exit(1 if err else 0)
