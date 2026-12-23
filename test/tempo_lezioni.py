"""B-4 (23/12/2026, scelta dell'utente): le lezioni con Wind contano nel «Tempo di studio», negli ultimi 7 giorni e nei giorni di fila, senza contare
due volte i minuti in cui andava il timer. Orologio fermo, dati sintetici, 360 px.
- A solo lezioni: 45 + 50 + 40 min in tre giorni = 135 min, 3 giorni di fila, con la materia della lezione (o del libro se la lezione non c'è più);
- B righe di prima (senza i secondi del timer): si toglie la sovrapposizione stimata dagli orari; timer a un'altra ora = si somma tutto;
- C righe nuove: valgono i secondi contati dal registro, anche se gli orari direbbero altro;
- D minuti corretti a mano a fine lezione: in quel giorno valgono quelli; il timer della stessa voce a un'altra ora si somma;
- E due dispositivi si sommano; i riassunti di settimana (dopo 12 mesi) e gli altri strumenti no;
- F il registro vero: con il timer acceso segna i secondi coperti, in pausa e da spento no; il totale non raddoppia;
- G la scheda lo dice, niente fuori dallo schermo.
Uso: python3 test/tempo_lezioni.py (IMC_TEST_DIST = un'altra build)"""
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
G = '2026-12-16'
PONI = """(l) => { for (const t of ['uso', 'sessione', 'lezione', 'libro']) for (const r of Stato.tutti(t)) Stato.elimina(r.id); return Stato.unisci(l.map(r => ({ updatedAt: Date.now() + 1000, ...r }))); }"""
MIN = "([a, b, m]) => minutiStudio(daYmd(a), daYmd(b), m)"
def uso(g, righe, dev='x', **k): return {'id': 'uso-%s-%s' % (g, dev), 'type': 'uso', 'g': g, 'dev': dev, 'soglia': 180, 'l': righe, **k}
def ses(i, g, ora, minuti, **k): return {'id': 'ses-' + i, 'type': 'sessione', 'data': g, 'inizio': g + 'T' + ora, 'minuti': minuti, **k}
LEZ = {'id': 'lz-1', 'type': 'lezione', 'v': 1, 'fileId': 'f1', 'pagine': [1, 2, 5], 'titolo': 'Cuore', 'materia': 'Fisiologia', 'piano': 'Fis-1~L1', 'livello': 'media', 'pos': 0, 'schermate': []}
LIB = {'id': 'f2', 'type': 'libro', 'nome': 'Economics', 'materia': 'Economics', 'pdf': [], 'indice': []}
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time=G + 'T18:00:00+01:00')
    pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
    m = lambda a, z, mat=None: pg.evaluate(MIN, [a, z, mat])
    # A
    pg.evaluate(PONI, [LEZ, LIB, uso('2026-12-14', [['lz', 'f1:1-5', 540, 2700, 1]]), uso('2026-12-15', [['lz', 'f1:1-5', 540, 3000, 1]]), uso(G, [['lz', 'f2:3-9', 540, 2400, 1]])])
    ok(m('2026-12-10', G) == 135, 'A 45 + 50 + 40 min di lezione = 135 (%s)' % m('2026-12-10', G))
    ok([m('2026-12-10', G, x) for x in ('Fisiologia', 'Economics')] == [95, 40], 'A materia dalla lezione, o dal libro (%s)' % [m('2026-12-10', G, x) for x in ('Fisiologia', 'Economics')])
    pg.evaluate("() => vaiStudio('statistiche')"); pg.wait_for_selector('.pr-riepilogo'); t = ' '.join(pg.inner_text('main').split())
    ok(t.find('3 giorni di fila') >= 0 and '2 h 15 min ultimi 7 giorni' in t, 'A tre giorni di fila e 2 h 15 min in Progressi')
    ok('gli stessi minuti contano una volta' in t and pg.evaluate("document.documentElement.scrollWidth") <= 360 and pg.locator('main .grafico .pila > div').count() == 3, 'G la scheda lo dice, 3 colonne piene, niente fuori a 360 px')
    # B
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1]]), ses('a', G, '09:10', 50, m='Fisiologia')])
    ok(m(G, G) == 60, 'B lezione 9:00–9:40 e timer 9:10–10:00: 60 minuti, non 90 (%s)' % m(G, G))
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1]]), ses('a', G, '15:00', 25, m='Fisiologia')])
    ok(m(G, G) == 65, 'B timer a un’altra ora: 40 + 25 (%s)' % m(G, G))
    # C
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 3600, 2, 1200]]), ses('a', G, '09:10', 50, m='Fisiologia')])
    ok(m(G, G) == 90, 'C riga nuova: 60 min di cui 20 col timer + 50 = 90 (%s)' % m(G, G))
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 1200, 1, 1200]]), ses('a', G, '09:00', 25, m='Fisiologia')])
    ok(m(G, G) == 25, 'C lezione tutta col timer acceso: vale il timer (%s)' % m(G, G))
    # D
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]]), ses('c', G, '09:41', 30, k='Fis-1~L1.r2')])
    ok([m(G, G), m(G, G, 'Fisiologia')] == [30, 30], 'D corretti a mano a 30, anche dopo «Ricalcola»: valgono quelli, con la materia della lezione (%s)' % [m(G, G), m(G, G, 'Fisiologia')])
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]]), ses('d', G, '15:00', 25, k='Fis-1~L1', m='Fisiologia')])
    ok(m(G, G) == 65, 'D timer della stessa voce nel pomeriggio: si somma (%s)' % m(G, G))
    # E
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 600, 1, 0], ['let', 'f1', 600, 3000, 1, 0]]), uso(G, [['lz', 'f1:1-5', 700, 900, 1, 0]], 'y'), uso('2026-12-14', [['lz', 'f1:1-5', -1, 9000, 4]], 's', sett=1)])
    ok(m('2026-12-10', G) == 25, 'E due dispositivi 10 + 15; lettore e riassunti di settimana no (%s)' % m('2026-12-10', G))
    # F
    pg.evaluate(PONI, [LEZ]); pg.evaluate("async () => { localStorage.removeItem('imc-timer'); await caricaChunk('uso.js', () => typeof Uso !== 'undefined'); const d = document.createElement('div'); d.id = 'finta'; document.body.append(d); Uso.a('lz', 'f1:1-5', d); }")
    def studia(minuti):
        for _ in range(minuti): pg.evaluate("() => document.dispatchEvent(new Event('pointerdown'))"); pg.clock.run_for(60000)
    studia(4); pg.evaluate("() => Timer.avvia({ titolo: 'x', durata: 50 })"); studia(6); pg.evaluate("() => Timer.impostaPausa(true)"); studia(3)
    pg.evaluate("() => Timer.impostaPausa(false)"); studia(2); pg.evaluate("() => Timer.ferma()"); studia(1); pg.evaluate("() => { document.getElementById('finta').remove(); return Uso.salva(); }")
    r = pg.evaluate("() => { const l = Stato.tutti('uso').flatMap(r => r.l), s = Stato.tutti('sessione').map(s => s.minuti); return [l.map(x => [x[0], Math.round(x[3] / 60), Math.round((x[5] ?? -60) / 60)]), s, minutiStudio(oggi(), oggi())]; }")
    ok(r == [[['lz', 16, 8]], [8], 16], 'F 16 min di lezione, 8 col timer acceso (non in pausa): totale 16, non 24 (%s)' % r)
    b.close()
print('TUTTO OK tempo delle lezioni' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
