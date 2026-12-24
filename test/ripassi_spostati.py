"""24/12: corretta la domanda di una flashcard in un appunto, la carta cambia id e i ripassi si spostano. Chi aveva ancora l'id vecchio li perdeva.
- A due dispositivi: uno corregge la domanda, l'altro la ripassa prima di sincronizzare. In tutti gli ordini restano tutti i ripassi, uguali di qua e di là, e altre sincronizzazioni non cambiano niente.
- B lo stesso se anche chi ha corretto ha già ripassato, con la carta inversa, e con due correzioni di fila.
- C sessione aperta: la domanda corretta a metà ripasso: il voto va alla carta corretta.
- E la domanda riscritta nell'appunto mentre il salvataggio automatico passa a metà: i ripassi restano; la carta di mezzo sparisce.
- F una riga sostituita da un'altra simile con un'altra risposta è una carta nuova: parte da zero. Vale anche per i completamenti.
- G «difficili» e «5 minuti»: una carta scaduta oltre il tetto del giorno si ripassa davvero, il voto si registra; una fuori scadenza no.
- D ciò che non si tocca: carta eliminata a mano, domanda rimessa com'era.
Build vera in Chromium, dati inventati, IT ed EN. Simulati: Google e Drive (drive_finto).
Uso: python3 test/ripassi_spostati.py"""
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
VED = "() => Carte.carte().map(x => [x.f, ...['', '-r'].map(v => (Stato.prendi('mem-cr-' + x.id + v) || { n: 0 }).n)])"
ORFANE = "() => Stato.tutti('memoria').filter(m => m.er.startsWith('carta:') && !Stato.prendi(m.er.split(':')[1])).length"
STATO = "() => JSON.stringify([...Stato.rec.values()].filter(r => ['carta', 'memoria'].includes(r.type)).map(r => [r.id, r.updatedAt, !!r.deleted, r.n || 0, r.due || '']).sort())"
VOTA = "async ([f, n, rev, sec = 5]) => { const c = Carte.carte().find(x => x.f === f); for (let i = 0; i < n; i++) Carte.valuta({ c, rev: !!rev }, 3, sec + i, 'gira'); await Stato.scritto(); }"
TESTO = "async t => { Appunti.salva({ ...(Stato.prendi('ap-L') || Appunti.nuovo({ id: 'ap-L', titolo: 'L' })), testo: t }); await Stato.scritto(); }"
CASI = [('Dove si trova il ribosmoa?', 'Dove si trova il ribosoma?', 'Nel citoplasma'), ('What does a price celing cause?', 'What does a price ceiling cause?', 'A shortage')]
with sync_playwright() as p:
    b = p.chromium.launch()
    def due(f, r, inversa=False, voti=3):
        d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c)
        a.evaluate(TESTO, f + ' :: ' + r); a.evaluate(VOTA, [f, voti])
        if inversa: a.evaluate("async () => { const c = Carte.carte()[0]; c.inversa = true; Stato.salva(c); await Stato.scritto(); }"); a.evaluate(VOTA, [f, 2, True])
        sync(a); sync(c); return a, c
    def pari(a, c, atteso, m, primo='a'):
        for x in ([a, c] if primo == 'a' else [c, a]) * 2: sync(x)
        va, vc, s = a.evaluate(VED), c.evaluate(VED), (a.evaluate(STATO), c.evaluate(STATO))
        for x in (a, c, a, c): sync(x)
        o = a.evaluate(ORFANE) + c.evaluate(ORFANE); ok(va == vc == atteso and o == 0, '%s: %s e %s, memorie orfane %d' % (m, va, vc, o))
        ok(s[0] == s[1] and (a.evaluate(STATO), c.evaluate(STATO)) == s, '%s: uguali di qua e di là, e ferme alla sincronizzazione dopo' % m); ok(not a.errori + c.errori, '%s: nessun errore di pagina %s' % (m, (a.errori + c.errori)[:2])); a.context.close(); c.context.close()
    for f, g, r in CASI:
        for ordine in ('ripasso, correzione', 'correzione, ripasso'):
            for primo in 'ac':
                a, c = due(f, r); passi = [lambda: c.evaluate(VOTA, [f, 3]), lambda: a.evaluate(TESTO, g + ' :: ' + r)]
                for x in passi if ordine[0] == 'r' else passi[::-1]: x()
                pari(a, c, [[g, 6, 0]], 'A %s, sincronizza prima %s' % (ordine, 'chi ha corretto' if primo == 'a' else 'chi ha ripassato'), primo)
    f, g, r = CASI[0]; a, c = due(f, r); a.evaluate(TESTO, g + ' :: ' + r); a.evaluate(VOTA, [g, 2]); c.evaluate(VOTA, [f, 2, False, 20]); pari(a, c, [[g, 7, 0]], 'B ripassata di qua e di là')
    a, c = due(f, r, True); c.evaluate(VOTA, [f, 1]); c.evaluate(VOTA, [f, 1, True]); a.evaluate(TESTO, g + ' :: ' + r); pari(a, c, [[g, 4, 3]], 'B con la carta inversa')
    a, c = due(f, r); a.evaluate(TESTO, g + ' :: ' + r); a.evaluate(TESTO, 'Dove si trovano i ribosomi? :: ' + r); c.evaluate(VOTA, [f, 2]); pari(a, c, [['Dove si trovano i ribosomi?', 5, 0]], 'B corretta più volte')
    # chi torna dopo più di 30 giorni: la carta eliminata è già snellita, ma sa ancora che cosa è diventata
    a, c = due(f, r); a.evaluate(TESTO, g + ' :: ' + r); n = a.evaluate("async () => { const n = await Stato.snellisci(Date.now() + 31 * 864e5); await Stato.scritto(); return n; }"); c.evaluate(VOTA, [f, 2, False, 20]); ok(n >= 2, 'B carta e memoria di prima snellite (%d)' % n); pari(a, c, [[g, 5, 0]], 'B snellita dopo 30 giorni')
    # H: la carta corretta non era mai stata ripassata; il primo voto arriva dall'altro dispositivo
    for f, g, r in CASI:
        for ordine in ('voto, correzione', 'correzione, voto'):
            for primo in 'ac':
                for poi in (0, 1):
                    a, c = due(f, r, voti=0); passi = [lambda: c.evaluate(VOTA, [f, 1]), lambda: a.evaluate(TESTO, g + ' :: ' + r)]
                    for x in passi if ordine[0] == 'v' else passi[::-1]: x()
                    if poi: a.evaluate(VOTA, [g, 1, False, 20])
                    pari(a, c, [[g, 1 + poi, 0]], 'H mai ripassata, %s, sincronizza prima %s%s' % (ordine, primo, ', votata anche di qua' if poi else ''), primo)
    f, g, r = CASI[1]; a, c = due(f, r, voti=0); a.evaluate("() => { const x = Carte.carte()[0]; x.inversa = true; Stato.salva(x, true); return Stato.scritto(); }"); sync(a); sync(c); a.evaluate(TESTO, g + ' :: ' + r); sync(a); c.evaluate(VOTA, [f, 1]); c.evaluate(VOTA, [f, 1, True, 9]); pari(a, c, [[g, 1, 1]], 'H anche la carta inversa')
    # H già successo con l'app di prima: la carta eliminata non dice che cosa è diventata; vale solo se è certo (stesso appunto, stesso istante, stessa risposta, una candidata sola)
    ORFANA = """async ([g, r, certo]) => { const m = [...Stato.rec.values()].find(x => x.type === 'memoria' && x.n), o = Stato.rec.get(m.er.slice(6)), id = o.id; Stato.elimina(id); const v = Stato.rec.get(id); Stato.salva({ id: 'cr-nuova', type: 'carta', updatedAt: 0, mazzo: o.mazzo, f: g, r, tipo: 'base' }, true);
      Stato.rec.get('cr-nuova').updatedAt = v.updatedAt + (certo ? 0 : 60000); Carte.ricuci([]); await Stato.scritto(); return Carte.carte().map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || { n: 0 }).n]); }"""
    for certo in (True, False):
        for r2 in ('Nel citoplasma', 'Nel nucleo'):
            pg = dispositivo(b, base, Drive()); a_mano(pg); pg.evaluate(TESTO, 'Dove si trova il ribosmoa? :: Nel citoplasma'); pg.evaluate(VOTA, ['Dove si trova il ribosmoa?', 1]); v = pg.evaluate(ORFANA, ['Dove si trova il ribosoma?', r2, certo]); n = 1 if certo and r2 == 'Nel citoplasma' else 0; ok(v == [['Dove si trova il ribosoma?', n]], 'H voto rimasto indietro con l’app di prima, %s: %d %s' % ('stesso istante' if certo else 'un minuto dopo', n, v)); pg.context.close()
    # C
    for f, g, r in CASI:
        pg = dispositivo(b, base, Drive()); a_mano(pg); pg.evaluate(TESTO, f + ' :: ' + r); pg.evaluate(VOTA, [f, 3]); pg.evaluate("() => { const m = Stato.tutti('memoria')[0]; Stato.salva({ ...m, due: '2020-01-01', ultimo: '2020-01-01' }, true); avviaCarte(['mz-ap-L'], 'L'); }")
        pg.evaluate(TESTO, g + ' :: ' + r); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click(); v, o = pg.evaluate(VED), pg.evaluate(ORFANE); ok(v == [[g, 4, 0]] and o == 0 and not pg.errori, 'C sessione aperta, domanda corretta, poi il voto: %s, memorie orfane %d' % (v, o)); pg.context.close()
    # D
    f, g, r = CASI[0]; a, c = due(f, r); c.evaluate(VOTA, [f, 3]); a.evaluate("async () => { Stato.elimina(Carte.carte()[0].id); await Stato.scritto(); }")
    for x in (a, c, a, c): sync(x)
    ok(a.evaluate(VED) == c.evaluate(VED) == [], 'D carta eliminata a mano mentre l\'altro la ripassa: resta eliminata'); a.context.close(); c.context.close()
    a, c = due(f, r); a.evaluate(TESTO, g + ' :: ' + r); a.evaluate(TESTO, f + ' :: ' + r); c.evaluate(VOTA, [f, 3]); pari(a, c, [[f, 6, 0]], 'D domanda corretta e rimessa com\'era')
    # E, F
    pg = dispositivo(b, base, Drive()); a_mano(pg); N = [0]
    def appunto(*testi, voti=3):
        N[0] += 1; k = 'ap-T%d' % N[0]
        for i, x in enumerate(testi):
            pg.evaluate("async ([k, t]) => { Appunti.salva({ ...(Stato.prendi(k) || Appunti.nuovo({ id: k, titolo: k })), testo: t }); await Stato.scritto(); }", [k, x])
            if not i: pg.evaluate("async ([m, n]) => { for (const c of Carte.carte().filter(c => c.mazzo === m)) for (let i = 0; i < n; i++) Carte.valuta({ c, rev: false }, 3, 5, 'gira'); await Stato.scritto(); }", ['mz-' + k, voti])
        return pg.evaluate("m => Carte.carte().filter(c => c.mazzo === m).map(c => [c.f, (Stato.prendi('mem-cr-' + c.id) || { n: 0 }).n]).sort()", 'mz-' + k)
    for f, g, r in CASI:
        v = appunto(f + ' :: ' + r, g[:7] + ' :: ' + r, g + ' :: ' + r); ok(v == [[g, 3]], 'E riscritta con un salvataggio a metà: %s' % v)
    v = appunto('Il {{ribosmoa}} traduce l’mRNA', 'Il {{ribo}}', 'Il {{ribosoma}} traduce l’mRNA'); ok(v == [['Il {{ribosoma}} traduce l’mRNA', 3]], 'E completamento, lo stesso: %s' % v)
    for prima, dopo in (('Che cosa innerva il nervo III? :: Muscoli dell’occhio', 'Che cosa innerva il nervo IV? :: Obliquo superiore'), ('What happens in mitosis? :: Two identical cells', 'What happens in meiosis? :: Four gametes'),
                        ('Il tipo 1 di diabete è {{autoimmune}}', 'Il tipo 2 di diabete è {{metabolico}}'), ('In a recession output {{falls}}', 'In an expansion output {{rises}}')):
        a = dopo.split(' :: ')[0]
        v = appunto(prima, dopo); ok(v == [[a, 0]], 'F riga sostituita da una simile con altra risposta: da zero %s' % v)
        v = appunto(prima, 'solo testo', dopo); ok(v == [[a, 0]], 'F lo stesso con un salvataggio in mezzo %s' % v)
    for q1, r1, q2, r2 in (('Quale movimento allontana l’arto?', 'abduzione', 'Quale movimento avvicina l’arto?', 'adduzione'), ('Quale molecola abbassa la glicemia?', 'insulina', 'Quale molecola misura la filtrazione?', 'inulina'), ('Che cosa entra nella cellula?', 'Na+', 'Che cosa esce dalla cellula?', 'K+'),
                           ('Il neurone a riposo?', '−70 mV', 'Il neurone a riposo oggi?', '70 mV'), ('Is demand elastic here?', 'It is elastic', 'Is demand elastic there?', 'It is inelastic'), ('Dose iniziale adulto?', '10 mg', 'Dose iniziale adulti?', '100 mg'), ('Che cosa manca nel tipo 1?', 'insulina', 'Che cosa manca nel tipo 2?', 'inulina'),
                           ('Dove si trova il ribosmoa?', 'Nel citoplasma', 'Dove si trova il ribosoma?', 'Nel citoplasma e sul reticolo')):
        v = appunto(q1 + ' :: ' + r1, q2 + ' :: ' + r2); ok(v == [[q2, 0]], 'F domanda e risposta cambiate insieme, «%s» → «%s»: da zero %s' % (r1, r2, v))
    v = appunto('Dove si trova il ribosmoa? :: Nel citoplasma', 'Dove si trova il ribosoma? :: nel  citoplasma'); ok(v == [['Dove si trova il ribosoma?', 3]], 'F domanda corretta, risposta identica salvo spazi e maiuscola iniziale: i ripassi restano %s' % v)
    # G
    r = pg.evaluate("""async () => { for (const c of Carte.carte()) Stato.elimina(c.id); Carte.nuovoMazzo('M', undefined, { id: 'mz-m' }); Carte.riempi('mz-m', ['Aorta', 'Vena cava', 'Supply', 'Demand', 'Fegato'].map(f => ({ f, r: f + '!' }))); Stato.salva({ ...imp(), carteRipassi: 2 }, true);
      const k = ymd(new Date()); for (const [i, c] of Carte.carte().entries()) await Stato.salva({ id: 'mem-cr-' + c.id, type: 'memoria', updatedAt: 0, er: 'carta:' + c.id, d: 9, s: 1, due: i < 4 ? '2026-01-02' : '2099-01-01', ultimo: '2026-01-01', n: 1, lapsi: 3, log: [['2026-01-01', 1]] }, true);
      await caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined'); return ['difficili', 'cinque'].map(modo => { const s = RipassoCarte.scegli({ modo }); return [s.coda.length, [...s.libere].map(v => Carte.mem(v).due)]; }); }""")
    ok(all(n == 5 and l == ['2099-01-01'] for n, l in r), 'G tetto di 2, quattro scadute e una no: solo quella non scaduta è libera %s' % r); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2])
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(1 if err else 0)
