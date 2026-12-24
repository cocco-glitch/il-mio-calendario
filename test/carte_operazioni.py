"""24/12/2026 (notte): le operazioni sulle flashcard che nessun test copriva (elenco in docs/scouting/2026-12-24-flashcard-ripassi.md). Erano già giuste: qui restano controllate.
- V doppio tocco sul voto: un voto solo, la carta dopo non si vota da sé · T mezzanotte e cambio dell'ora a sessione aperta: due giorni diversi, prossimo ripasso avanti
- R carta in ritardo di mesi: torna oggi, l'intervallo cresce · S due schede: i due voti restano · M mazzo con un sotto-mazzo eliminato, «Annulla» rimette tutto · A riga dell'appunto tolta e rimessa: i ripassi tornano
- E carta eliminata mentre la si ripassa: il voto non la fa rinascere. Dati inventati, IT ed EN; Google simulato."""
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, a_mano
srv, base = servi(); KO = []
def ok(c, t): print(('  ok  ' if c else ' FAIL ') + t); c or KO.append(t)
VED = "() => Carte.carte().map(c => { const m = Stato.prendi('mem-cr-' + c.id); return [c.f, m ? m.n : 0, m ? m.due : '']; }).sort()"
MAZZO = "([m, l]) => { Carte.nuovoMazzo(m, undefined, { id: m }); Carte.riempi(m, l.map(f => ({ f, r: f + '!' }))); return Stato.scritto(); }"
VOTA = "async ([f, sec]) => { Carte.valuta({ c: Carte.carte().find(c => c.f === f), rev: false }, 3, sec, 'gira'); await Stato.scritto(); }"
with sync_playwright() as p:
    b = p.chromium.launch()
    def uno(ctx=None): pg = dispositivo(b, base, Drive(), ctx=ctx); a_mano(pg); return pg
    # V, E
    pg = uno(); pg.evaluate(MAZZO, ['mz-a', ['Aorta', 'Supply', 'Fegato']]); pg.evaluate("() => { void avviaCarte(['mz-a'], 'A'); }"); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').dblclick(); v = pg.evaluate(VED); ok(sum(x[1] for x in v) == 1, 'V doppio tocco: un voto solo %s' % v)
    pg.context.close(); pg = uno(); pg.evaluate(MAZZO, ['mz-a', ['Aorta', 'Supply', 'Fegato']]); pg.evaluate("() => { void avviaCarte(['mz-a'], 'A'); }"); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click()
    f = pg.locator('.carta-faccia.fronte').first.inner_text().strip(); pg.evaluate("f => Stato.elimina(Carte.carte().find(c => c.f === f).id)", f); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click(); v = pg.evaluate(VED); ok(len(v) == 2 and f not in [x[0] for x in v], 'E votata dopo l’eliminazione: resta eliminata %s' % v); ok(not pg.errori, 'V, E nessun errore %s' % pg.errori[:1]); pg.context.close()
    # T
    for nome, a, dopo, giorni in (('mezzanotte', '2026-12-24T23:58:00+01:00', '2026-12-25T00:03:00+01:00', ['2026-12-24', '2026-12-25']), ('ora legale', '2027-03-27T23:50:00+01:00', '2027-03-28T08:00:00+02:00', ['2027-03-27', '2027-03-28']), ('ora solare', '2026-10-24T23:50:00+02:00', '2026-10-25T08:00:00+01:00', ['2026-10-24', '2026-10-25'])):
        ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); pg = ctx.new_page(); pg.clock.install(time=a); pg.goto(base + 'index.html'); pg.wait_for_selector('.tabbar')
        pg.evaluate(MAZZO, ['mz-a', ['Aorta']]); pg.evaluate("() => Carte.valuta({ c: Carte.carte()[0], rev: false }, 1, 5, 'gira')"); pg.clock.set_system_time(dopo)
        r = pg.evaluate("() => { const n = Carte.coda().length, c = Carte.carte()[0]; Carte.valuta({ c, rev: false }, 3, 5, 'gira'); const m = Stato.prendi('mem-cr-' + c.id); return [n, m.log.map(l => l[0]), m.due]; }"); ok(r[0] == 1 and r[1] == giorni and r[2] > giorni[1], 'T %s: %s' % (nome, r)); ctx.close()
    # R
    pg = uno(); pg.evaluate(MAZZO, ['mz-a', ['Demand']]); r = pg.evaluate("""async () => { const c = Carte.carte()[0], g = n => ymd(new Date(Date.now() + n * 864e5)); await Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: 5, s: 10, due: g(-200), ultimo: g(-210), n: 2, lapsi: 0, log: [[g(-230), 3], [g(-210), 3]] }, true);
      const n = Carte.coda().length, a = Carte.anteprima({ c, rev: false }); Carte.valuta({ c, rev: false }, 3, 5, 'gira'); const m = Stato.prendi('mem-cr-' + c.id); return [n, a, m.due > g(10), m.n]; }"""); ok(r[0] == 1 and r[1] == sorted(r[1]) and r[1][0] == 0 and r[2] and r[3] == 3, 'R in ritardo di 200 giorni %s' % r)
    # S
    pg.evaluate("() => { for (const c of Carte.carte()) Stato.elimina(c.id); }"); pg.evaluate(MAZZO, ['mz-s', ['Aorta']]); c = uno(ctx=pg.context); pg.evaluate(VOTA, ['Aorta', 5]); c.wait_for_function("() => Carte.carte().some(x => (Carte.mem({ c: x, rev: false }) || {}).n === 1)"); c.evaluate(VOTA, ['Aorta', 9]); pg.wait_for_function("() => Carte.carte().some(x => (Carte.mem({ c: x, rev: false }) || {}).n === 2)"); v = pg.evaluate(VED); ok(v == c.evaluate(VED) and v[0][1] == 2, 'S due schede: due voti, uguali di qua e di là %s' % v); pg.context.close()
    # M
    pg = uno(); pg.evaluate("async () => { Carte.nuovoMazzo('A', undefined, { id: 'mz-a' }); Carte.nuovoMazzo('B', 'mz-a', { id: 'mz-b' }); Carte.riempi('mz-a', [{ f: 'Aorta', r: 'x' }]); Carte.riempi('mz-b', [{ f: 'Supply', r: 'y' }]); for (const c of Carte.carte()) Carte.valuta({ c, rev: false }, 3, 5, 'gira'); opzioniMazzo(Stato.prendi('mz-a')); }"); prima = pg.evaluate(VED), pg.evaluate("() => Carte.mazzi().map(m => [m.nome, m.padre])")
    pg.locator('dialog[open]').get_by_role('button', name='Elimina mazzo e carte').click(); pg.locator('dialog[open]').get_by_role('button', name='Elimina mazzo e 2 carte').click(); a = pg.locator('.avviso button', has_text='Annulla'); a.wait_for(); ok(pg.evaluate(VED) == [] and pg.evaluate("() => Carte.mazzi().length") == 0, 'M eliminati mazzo e sotto-mazzo'); a.click(); pg.wait_for_function("() => Carte.carte().length === 2")
    ok((pg.evaluate(VED), pg.evaluate("() => Carte.mazzi().map(m => [m.nome, m.padre])")) == prima, 'M «Annulla» rimette mazzi, carte e ripassi')
    # A
    T = "async t => { Appunti.salva({ ...(Stato.prendi('ap-x') || Appunti.nuovo({ id: 'ap-x', titolo: 'x' })), testo: t }); await Stato.scritto(); return Carte.carte().filter(c => c.mazzo === 'mz-ap-x').map(c => c.f).sort(); }"
    tutto = 'Che cosa filtra il rene? :: Il sangue\nWhat is supply? :: Quantity offered'; pg.evaluate(T, tutto); [pg.evaluate(VOTA, [x, 5]) for x in ('Che cosa filtra il rene?', 'What is supply?')]; prima = pg.evaluate(VED); ok(pg.evaluate(T, tutto.split('\n')[1]) == ['What is supply?'], 'A riga tolta: la carta va via'); pg.evaluate(T, tutto); ok(pg.evaluate(VED) == prima, 'A riga rimessa: carta e ripassi tornano'); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:1])
    # L 24/12: il limite di 20 carte nuove al giorno. Finite quelle di oggi il pulsante prometteva «Ripassa 20 carte» e il tocco rispondeva «Nessuna carta da ripassare oggi»: il conto non toglieva quelle già fatte
    CONTI = "() => { const c = Carte.conta(), u = Carte.conta(['mz-u']), d = Carte.conta(['mz-d']); return [c.nuove, Carte.coda().length, u.nuove, Carte.coda(['mz-u']).length, d.nuove, Carte.coda(['mz-d']).length]; }"
    pg = uno(); pg.evaluate(MAZZO, ['mz-u', ['Vaso %d' % i for i in range(30)]]); pg.evaluate(MAZZO, ['mz-d', ['Term %d' % i for i in range(12)]]); r = [pg.evaluate(CONTI)]
    for n in (15, 5): pg.evaluate("async n => { for (const x of Carte.coda().slice(0, n)) Carte.valuta(x, 3, 5, 'gira'); await Stato.scritto(); }", n); r.append(pg.evaluate(CONTI))
    ok(r[0] == [20, 20, 20, 20, 12, 12] and r[1] == [5] * 6 and r[2] == [0] * 6, 'L carte nuove di oggi: conto e coda uguali, in tutto e per mazzo, prima, a metà e alla fine %s' % r)
    # la coda del giorno resta in memoria finché niente cambia: limite, esame vicino, carta eliminata e chi ne prende un pezzo non la trovano vecchia
    r = pg.evaluate("""async () => { const n = () => Carte.coda().length, i = { ...imp() }, out = [n()]; await Stato.salva({ ...i, carteNuove: 30 }); out.push(n()); Carte.coda().splice(0, 5); out.push(n());
      await Stato.salva({ id: 'es-l', type: 'esame', updatedAt: 0, nome: 'Fisiologia', data: ymd(new Date(Date.now() + 864e5)), materie: [] }); out.push(n()); await Stato.elimina('es-l'); out.push(n()); for (const x of Carte.coda()) await Stato.elimina(x.c.id); out.push(n()); await Stato.salva(i); out.push(n()); return out; }""")
    ok(r == [0, 10, 10, 0, 10, 10, 0], 'L la coda segue subito limite, esame domani, carte eliminate %s' % r)
    pg.evaluate("() => vaiStudio('carte')"); pg.get_by_text('Nessuna carta per oggi').first.wait_for(); ok(not pg.get_by_role('button', name='Ripassa 20 carte').count(), 'L finite le nuove, niente pulsante che non apre niente'); ok(not pg.errori, 'L nessun errore di pagina %s' % pg.errori[:2]); pg.context.close()
    b.close()
srv.shutdown()
print('TUTTO OK' if not KO else '%d ERRORI' % len(KO)); raise SystemExit(1 if KO else 0)
