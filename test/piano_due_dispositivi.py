"""24/12/2026, sistema «piano» (1.4, N28): due dispositivi che lavorano senza rete sullo stesso piano, poi si sincronizzano. 360 px, servizi spenti, dati inventati.
Prima, se uno ricalcolava mentre l'altro spuntava gli argomenti, le spunte sparivano da tutti e due.
- il caso semplice, e una parte sola di un argomento: né persa né gonfiata;
- sequenze a caso col seme fisso (spunte, ricalcoli, giorni che passano da una parte o dall'altra, sincronizzazioni): un argomento finito su un dispositivo resta
  finito, e dopo la sincronizzazione i due dispositivi hanno lo stesso piano e le stesse spunte;
- una voce nuova rimessa «da fare» non si rispunta; un backup unito, «solo mancanti» o ripristinato: il piano atteso, e il ripristino non porta spunte più nuove.
Uso: python3 test/piano_due_dispositivi.py [semi]"""
import os, random, sys
from playwright.sync_api import sync_playwright
from comune import servi
from comune_ricalcola import strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []; SEMI = int(sys.argv[1]) if len(sys.argv) > 1 else 12
TUTTI = "() => [...Stato.rec.values()].filter(r => /^(pk-ai|mat-|prog-|sp-)/.test(r.id)).map(r => JSON.parse(JSON.stringify(r)))"
METTI = "l => { l.forEach(r => Stato.rec.set(r.id, r)); Stato.salva({ id: 'mat-ZZ', type: 'materia', updatedAt: 0, codice: 'ZZ', nome: 'z' }, true); Stato.notifica(); }"
AIUTI = """() => { window.P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); window.L1 = u => P().giorni.flatMap(g => g.voci).filter(v => v.uid === u && v.livelloCognitivo === 1 && !v.isRipassoFSRS);
  window.finiti = () => [...new Set(P().giorni.flatMap(g => g.voci).filter(v => v.uid).map(v => v.uid))].filter(u => L1(u).length && L1(u).every(v => Studio.stepFatto(v.k, P()))).sort();
  window.minuti = u => [L1(u).filter(v => Studio.stepFatto(v.k, P())).reduce((t, v) => t + v.min, 0), L1(u).reduce((t, v) => t + v.min, 0)]; }"""
SPUNTA = "([u, n]) => { for (const v of L1(u).slice(0, n || 99)) if (!Studio.stepFatto(v.k, P())) Studio.segnaStepAMano(v.k, P(), true); }"
RIC = "async () => { await AdattaPiano.ricalcola(P()); }"
STATO = "() => JSON.stringify([P().rev || 0, P().giorni.flatMap(g => g.voci).filter(v => v.uid).map(v => [v.k, Studio.stepFatto(v.k, P())]).sort((a, b) => a[0] < b[0] ? -1 : 1)])"

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, *_ = strumenti(br, BASE, err)
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 10, 24, 'ai-r1')]); base = pg.evaluate(TUTTI); ctx.close(); ctx, pg = pagina(); piani(pg, [('ECO', 'Economics', 9, 30, 'ai-r1')]); base_en = pg.evaluate(TUTTI); ctx.close()
    def dispositivo(da=None):
        ctx, pg = pagina(); piani(pg, [('ZZZ', 'z', 2, 9, 'ai-zz')]); pg.evaluate("() => Stato.rec.delete('pk-ai-zz')"); pg.evaluate(METTI, da or base); pg.evaluate(AIUTI); return ctx, pg
    def scambia(a, b):
        """Come la nuvola: ognuno unisce ciò che ha l'altro, finché non cambia più niente."""
        for _ in range(4): b.evaluate('d => Stato.unisci(d)', a.evaluate(TUTTI)); a.evaluate('d => Stato.unisci(d)', b.evaluate(TUTTI))
    def pausa(pg): pg.evaluate("() => new Promise(f => setTimeout(f, 3))")   # due scritture non hanno mai la stessa data

    (c1, tab), (c2, tel) = dispositivo(), dispositivo(); tab.evaluate(RIC); pausa(tel); [tel.evaluate(SPUNTA, [u, 0]) for u in ('U1', 'U2', 'U3')]; tel.evaluate(SPUNTA, ['U4', 1]); m = tel.evaluate("() => minuti('U4')"); scambia(tel, tab); f = [x.evaluate('() => finiti()') for x in (tab, tel)]; n = tab.evaluate("() => minuti('U4')")
    ok(f[0] == f[1] == ['U1', 'U2', 'U3'], 'il tablet ricalcola, il telefono finisce 3 argomenti: restano finiti su tutti e due (%s)' % f)
    ok(0 < m[0] < m[1] and n[0] / n[1] <= m[0] / m[1] + .02, 'un argomento a metà non diventa finito (%s prima, %s dopo)' % (m, n))
    k = tab.evaluate("() => { const v = L1('U2')[0]; Studio.segnaStepAMano(v.k, P(), false); return v.k; }"); pausa(tab); scambia(tab, tel); scambia(tab, tel); ok(not tel.evaluate('k => Studio.stepFatto(k, P())', k) and not tab.evaluate('k => Studio.stepFatto(k, P())', k), 'rimessa «da fare» a mano: la sincronizzazione non la rispunta'); c1.close(); c2.close()

    for seme in range(1, SEMI + 1):
        rnd = random.Random(seme); da = base if seme % 2 else base_en; (c1, a), (c2, b) = dispositivo(da), dispositivo(da); storia, no, fatti = [], [], set()
        for i in range(12):
            pg, chi = rnd.choice([(a, 'A'), (b, 'B')]); c = rnd.random(); pausa(a); pausa(b)
            if c < .45: u = 'U%d' % rnd.randint(1, 9); pg.evaluate(SPUNTA, [u, 0]); fatti.add(u); storia.append(chi + ' finito ' + u)
            elif c < .75: pg.evaluate(RIC); storia.append(chi + ' ricalcola')
            else:
                scambia(a, b); storia.append('sync'); x, y = a.evaluate('() => finiti()'), b.evaluate('() => finiti()')
                if a.evaluate(STATO) != b.evaluate(STATO): no.append('dopo %d passi i due dispositivi sono diversi' % len(storia))
                if not fatti <= set(x) & set(y): no.append('dopo %d passi persi %s' % (len(storia), sorted(fatti - (set(x) & set(y)))))
        scambia(a, b); x, y = a.evaluate('() => finiti()'), b.evaluate('() => finiti()')
        if not fatti <= set(x) & set(y): no.append('alla fine persi %s' % sorted(fatti - (set(x) & set(y))))
        if (set(x) | set(y)) - fatti: no.append('finiti senza essere stati studiati: %s' % sorted((set(x) | set(y)) - fatti))
        if a.evaluate(STATO) != b.evaluate(STATO): no.append('alla fine i due dispositivi sono diversi')
        ok(not no, 'seme %d (%s)%s' % (seme, ' · '.join(storia), ''.join('\n      ' + z for z in no))); c1.close(); c2.close()

    c1, a = dispositivo(); a.evaluate(SPUNTA, ['U1', 0]); copia = a.evaluate(TUTTI); pausa(a); a.evaluate(RIC); a.evaluate(SPUNTA, ['U2', 0]); ora = a.evaluate(TUTTI); c1.close()
    for modo, atteso, rev in (('unisci', ['U1', 'U2'], 1), ('mancanti', ['U1', 'U2'], 1), ('ripristina', ['U1'], 0)):
        c1, a = dispositivo(ora); a.evaluate('([d, m]) => Stato.unisci(d, m)', [copia, modo]); r = a.evaluate('() => [finiti(), P().rev || 0]'); ok(r == [atteso, rev], 'backup di prima del ricalcolo, «%s»: %s' % (modo, r)); c1.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK'))
raise SystemExit(1 if err else 0)
