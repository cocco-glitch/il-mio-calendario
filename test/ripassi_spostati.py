"""24/12: corretta la domanda di una flashcard in un appunto, la carta cambia id e i ripassi si spostano. Chi aveva ancora l'id vecchio li perdeva.
- A due dispositivi: uno corregge la domanda, l'altro la ripassa prima di sincronizzare. In tutti gli ordini restano tutti i ripassi, uguali di qua e di là, e altre sincronizzazioni non cambiano niente.
- B lo stesso se anche chi ha corretto ha già ripassato, con la carta inversa, e con due correzioni di fila.
- C sessione aperta: la domanda corretta a metà ripasso: il voto va alla carta corretta.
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
    def due(f, r, inversa=False):
        d = Drive(); a = dispositivo(b, base, d); c = dispositivo(b, base, d); a_mano(a); a_mano(c)
        a.evaluate(TESTO, f + ' :: ' + r); a.evaluate(VOTA, [f, 3])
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
    # C
    for f, g, r in CASI:
        pg = dispositivo(b, base, Drive()); a_mano(pg); pg.evaluate(TESTO, f + ' :: ' + r); pg.evaluate(VOTA, [f, 3]); pg.evaluate("() => { const m = Stato.tutti('memoria')[0]; Stato.salva({ ...m, due: '2020-01-01', ultimo: '2020-01-01' }, true); avviaCarte(['mz-ap-L'], 'L'); }")
        pg.evaluate(TESTO, g + ' :: ' + r); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click(); v, o = pg.evaluate(VED), pg.evaluate(ORFANE); ok(v == [[g, 4, 0]] and o == 0 and not pg.errori, 'C sessione aperta, domanda corretta, poi il voto: %s, memorie orfane %d' % (v, o)); pg.context.close()
    # D
    f, g, r = CASI[0]; a, c = due(f, r); c.evaluate(VOTA, [f, 3]); a.evaluate("async () => { Stato.elimina(Carte.carte()[0].id); await Stato.scritto(); }")
    for x in (a, c, a, c): sync(x)
    ok(a.evaluate(VED) == c.evaluate(VED) == [], 'D carta eliminata a mano mentre l\'altro la ripassa: resta eliminata'); a.context.close(); c.context.close()
    a, c = due(f, r); a.evaluate(TESTO, g + ' :: ' + r); a.evaluate(TESTO, f + ' :: ' + r); c.evaluate(VOTA, [f, 3]); pari(a, c, [[f, 6, 0]], 'D domanda corretta e rimessa com\'era')
    b.close()
srv.shutdown(); print('TUTTO OK' if not err else '%d ERRORI' % len(err)); raise SystemExit(1 if err else 0)
