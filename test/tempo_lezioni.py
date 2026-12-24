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
    ok('contati una volta' in t and pg.evaluate("document.documentElement.scrollWidth") <= 360 and pg.locator('main .grafico .pila > div').count() == 3, 'G la scheda lo dice, 3 colonne piene, niente fuori a 360 px')
    # B
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1]]), ses('a', G, '09:10', 50, m='Fisiologia')])
    ok(m(G, G) == 60, 'B lezione 9:00–9:40 e timer 9:10–10:00: 60 minuti, non 90 (%s)' % m(G, G))
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1]]), ses('a', G, '15:00', 25, m='Fisiologia')])
    ok(m(G, G) == 65, 'B timer a un’altra ora: 40 + 25 (%s)' % m(G, G))
    # C
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 3600, 2, 1200]]), ses('a', G, '09:10', 50, m='Fisiologia', dev='x')])
    ok(m(G, G) == 90, 'C riga nuova: 60 min di cui 20 col timer + 50 = 90 (%s)' % m(G, G))
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 1200, 1, 1200]]), ses('a', G, '09:00', 25, m='Fisiologia', dev='x')])
    ok(m(G, G) == 25, 'C lezione tutta col timer acceso: vale il timer (%s)' % m(G, G))
    # D
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]]), ses('c', G, '09:41', 30, k='Fis-1~L1.r2')])
    ok([m(G, G), m(G, G, 'Fisiologia')] == [30, 30], 'D corretti a mano a 30, anche dopo «Ricalcola»: valgono quelli, con la materia della lezione (%s)' % [m(G, G), m(G, G, 'Fisiologia')])
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]]), ses('d', G, '15:00', 25, k='Fis-1~L1', m='Fisiologia')])
    ok(m(G, G) == 65, 'D timer della stessa voce nel pomeriggio: si somma (%s)' % m(G, G))
    # D bis (23/12, verifica di D): correzione con la chiave della lezione, i secondi del registro e quelli col timer in quel momento
    def corr(minuti, sec, tim, ora='09:41', **k): return ses(G + '-f1:1-5', G, ora, minuti, k='Fis-1~L1', lz=['f1:1-5', sec, tim], **k)
    for nome, righe, attesi in [
        ('40 min col timer, corretti a 30: vale il timer', [uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 2400]]), ses('a', G, '09:00', 40, m='Fisiologia', k='Fis-1~L1', dev='x'), corr(30, 2400, 2400)], 40),
        ('corretti a 30, poi altri 20', [uso(G, [['lz', 'f1:1-5', 540, 3600, 2, 0]]), corr(30, 2400, 0)], 50),
        ('corretti a 30, poi altri 20 col timer', [uso(G, [['lz', 'f1:1-5', 540, 3600, 2, 1200]]), corr(30, 2400, 0), ses('a', G, '15:00', 20, m='Fisiologia', dev='x')], 50),
        ('col timer 40 corretti a 30, poi altri 20 senza', [uso(G, [['lz', 'f1:1-5', 540, 3600, 2, 2400]]), corr(30, 2400, 2400), ses('a', G, '09:00', 40, m='Fisiologia', dev='x')], 60),
        ('corretti a 30, poi la lezione passa a un’altra voce', [{**LEZ, 'piano': 'Fis-9~L1'}, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]]), corr(30, 2400, 0)], 30),
        ('corretti a 30, registro svuotato', [corr(30, 2400, 0)], 30),
        ('due correzioni di prima (30, poi 50): l’ultima', [uso(G, [['lz', 'f1:1-5', 540, 3000, 2]]), ses('c', G, '09:41', 30, k='Fis-1~L1'), ses('d', G, '10:41', 50, k='Fis-1~L1')], 50),
        ('timer sul telefono, lezione su iPad', [uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]]), ses('a', G, '09:00', 40, m='Fisiologia', dev='tel')], 40),
        ('timer su un dispositivo non aggiornato', [uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]]), ses('a', G, '09:00', 40, m='Fisiologia')], 40),
    ]:
        pg.evaluate(PONI, [LEZ] + righe); v = [m(G, G), m(G, G, 'Fisiologia')]; ok(v == [attesi, attesi], 'D bis %s: %d (%s)' % (nome, attesi, v))
    # I (23/12, verifica di D): i minuti che la voce porta nel ritmo del piano
    L40, tv, tl = uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 2400]]), ses('a', G, '09:00', 40, m='Fisiologia', k='Fis-1~L1', dev='x'), ses('a', G, '09:00', 40, dev='x')
    for nome, righe, attesi in [
        ('lezione tutta col timer della voce', [L40, tv], 40), ('…corretta a 30', [L40, tv, corr(30, 2400, 2400)], 40),
        ('col timer libero, corretta a 30', [L40, tl, corr(30, 2400, 2400)], 30), ('col timer libero, non corretta', [L40, tl], 40),
        ('col timer di un’altra voce, corretta a 30', [L40, {**tv, 'k': 'Fis-2~L1'}, corr(30, 2400, 2400)], 30),
        ('corretta a 30, poi altri 20', [uso(G, [['lz', 'f1:1-5', 540, 3600, 2, 0]]), corr(30, 2400, 0)], 50),
        ('timer della voce 10 min la mattina, lezione 40 senza timer', [uso(G, [['lz', 'f1:1-5', 900, 2400, 1, 0]]), ses('a', G, '09:00', 10, m='Fisiologia', k='Fis-1~L1', dev='x')], 50),
        ('corretta a 30, registro svuotato', [corr(30, 2400, 0)], 30),
    ]:
        pg.evaluate(PONI, [LEZ] + righe); v = pg.evaluate("async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); return (await AdattaPiano.minuti()).get('Fis-1~L1') || 0; }")
        ok(v == attesi, 'I ritmo, %s: %d (%s)' % (nome, attesi, v))
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2700, 1, 0]]), corr(30, 2400, 0, '09:41'), ses('v', G, '10:30', 45, k='Fis-1~L1')])
    ok(m(G, G) == 45, 'D bis correzione più recente da un dispositivo non aggiornato: vale quella (%s)' % m(G, G))
    # L (24/12, 5.7): due lezioni sulle stesse pagine; le righe nuove hanno l'id, quelle di prima si riportano alla lezione solo se è una sola
    L1, L2 = {**LEZ, 'materia': 'Fisiologia'}, {**LEZ, 'id': 'lz-2', 'materia': 'Economics', 'titolo': 'Markets', 'piano': 'Eco-1~L1'}
    RITMO = "async () => { await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); const m = await AdattaPiano.minuti(); return ['Fis-1~L1', 'Eco-1~L1'].map(k => m.get(k) || 0); }"
    vedi = lambda: [m(G, G), m(G, G, 'Fisiologia'), m(G, G, 'Economics'), *pg.evaluate(RITMO)]
    pg.evaluate(PONI, [L1, L2, uso(G, [['lz', 'f1:lz-1', 540, 2400, 1, 0], ['lz', 'f1:lz-2', 600, 1200, 1, 0]])]); v = vedi()
    ok(v == [60, 40, 20, 40, 20], 'L due lezioni con la stessa prima e ultima pagina: 40 e 20 minuti, ognuna alla sua materia e alla sua voce (%s)' % v)
    pg.evaluate(PONI, [L1, uso(G, [['lz', 'f1:1-5', 540, 1200, 1, 0]], 'vecchio'), uso(G, [['lz', 'f1:lz-1', 700, 900, 1, 0]])]); v = vedi()
    ok(v == [35, 35, 0, 35, 0], 'L il giorno dell’aggiornamento, 20 minuti con la chiave di prima + 15 con la nuova: una lezione sola (%s)' % v)
    pg.evaluate(PONI, [L1, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0], ['lz', 'f1:lz-1', 700, 1200, 1, 0]]), corr(30, 2400, 0)]); v = vedi()
    ok(v == [50, 50, 0, 50, 0], 'L corretti a 30 con la chiave di prima, poi altri 20 con la nuova: 50 (%s)' % v)
    pg.evaluate(PONI, [L1, L2, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]])]); v = vedi()
    ok(v[0] == 40 and v[1] + v[2] == 40 and v[3] + v[4] == 40, 'L riga di prima con due lezioni possibili: non si indovina, i 40 minuti restano 40 (%s)' % v)
    lungo = 'x' * 70; pg.evaluate("async f => { localStorage.removeItem('imc-timer'); for (const r of Stato.tutti('uso')) Stato.elimina(r.id); const l = ['a', 'b'].map(i => ({ id: 'lz-1234567' + i, fileId: f, pagine: [1, 2] })); await caricaChunk('uso.js', () => typeof Uso !== 'undefined'); for (const x of l) { const d = document.createElement('div'); document.body.append(d); Uso.a('lz', chiaveLezione(x), d); d.remove(); } await Uso.salva(); }", lungo)
    v = pg.evaluate("() => Stato.tutti('uso').flatMap(r => r.l).filter(x => x[0] === 'lz').map(x => x[1].slice(-11))"); ok(v == ['lz-1234567a', 'lz-1234567b'], 'L un id di libro lunghissimo non taglia l’id della lezione (%s)' % v)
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
    # F bis: giorno dell'aggiornamento, la riga di prima resta senza il sesto campo (non si sa quanto era col timer: si stima)
    dev = pg.evaluate("() => Privacy.idDispositivo()")
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 3600, 1]], dev), ses('a', G, '09:00', 60, m='Fisiologia')])
    pg.evaluate("() => { const d = document.createElement('div'); d.id = 'finta'; document.body.append(d); Uso.a('lz', 'f1:1-5', d); }"); studia(10); pg.evaluate("() => { document.getElementById('finta').remove(); return Uso.salva(); }")
    r = pg.evaluate("() => [Stato.tutti('uso')[0].l[0].length, minutiStudio(oggi(), oggi())]"); ok(r[0] == 5 and 70 <= r[1] <= 71, 'F bis 60 min col timer prima dell’aggiornamento + 10 dopo: 70, non 130 (%s)' % r)
    # H: il foglio «Fine sessione» toccato davvero: 40 min corretti a 30, poi altri 20 (propone 50), poi corretti a 45; una correzione sola
    pg.evaluate(PONI, [LEZ, uso(G, [['lz', 'f1:1-5', 540, 2400, 1, 0]])])
    pg.evaluate("""g => PianiAI.salvaPiano({ formato: 'pacchetto-studio', tipo: 'piano', id: 'ai-pv', titolo: 'Prova', origine: 'ai_neuro', unita: [], giorni: [{ data: g, voci: [{ k: 'Fis-1~L1', t: 'Cuore', min: 40, livelloCognitivo: 1 }] }],
      vincoliAI: { materiaCodice: 'Fis', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: '2027-01-20', livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: [], maxOreGiorno: 3 } })""", G)
    def chiudi_lezione(scrivi):
        pg.evaluate("() => PianiAI.adatta(A => void A.dopoTimer('Fis-1~L1', Stato.tutti('uso')[0].l[0][3] / 60, 'f1:1-5'))"); c = pg.locator('[aria-label="Minuti studiati"]'); c.wait_for(); v = c.input_value()
        if scrivi: c.fill(scrivi)
        pg.get_by_role('button', name='Non ancora', exact=True).click(); pg.clock.run_for(1000)
        x = pg.locator('.dialogo', has_text='Ripianificare').get_by_role('button', name='Annulla'); x.click(); x.wait_for(state='detached')
        return v
    v1 = chiudi_lezione('30'); t1 = m(G, G); pg.evaluate("() => { const r = structuredClone(Stato.tutti('uso')[0]); r.l[0][3] = 3600; return Stato.salva(r, true); }"); t2 = m(G, G)
    v2 = chiudi_lezione(''); t3 = m(G, G); v3 = chiudi_lezione('45'); t4 = m(G, G); n = pg.evaluate("() => Stato.tutti('sessione').map(s => s.minuti)")
    ok([v1, t1, t2, v2, t3, v3, t4, n] == ['40', 30, 50, '50', 50, '50', 45, [45]], 'H foglio vero: propone 40 → 30; altri 20 → propone 50; corretti a 45; una sola correzione (%s)' % [v1, t1, t2, v2, t3, v3, t4, n])
    b.close()
print('TUTTO OK tempo delle lezioni' if not err else 'ERRORI: %d' % len(err)); raise SystemExit(1 if err else 0)
