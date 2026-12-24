# 24/12 (D, punto 6): un voto dato con l'orologio del dispositivo avanti di un anno spostava la carta di oltre un anno: rimesso l'orologio giusto non tornava più, e niente lo diceva.
# Un ripasso datato oltre domani non può essere vero: la carta si legge senza quel voto (UnioneMem.vista), quindi torna subito. Il voto resta nel registro: se a sbagliare fosse l'orologio di adesso, indietro, la storia
# non va persa. Margine di un giorno per i fusi. Drive finto; app, dati e orologio (page.clock) veri. Due materie, IT ed EN.
import datetime
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
G = lambda n, h=10: datetime.datetime(2026, 12, 24, h, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=n)
OGGI = '2026-12-24'
TESTO = "async t => { Appunti.salva(Appunti.nuovo({ id: 'ap-L', titolo: 'L', testo: t })); await Stato.scritto(); }"
VOTA = "async ([f, g = 3, sec = 5]) => { const c = Carte.carte().find(x => x.f === f); Carte.valuta({ c, rev: false }, g, sec, 'gira'); await Stato.scritto(); }"
VEDI = "f => { const c = Carte.carte().find(x => x.f === f), m = Stato.prendi('mem-cr-' + c.id), k = Carte.coda(), q = Carte.conta(); const w = Carte.mem({ c, rev: false }); return { vede: w ? [w.due, w.ultimo, Math.round(w.s * 10) / 10] : [], log: m ? m.log.map(l => l[0]) : [], n: m ? m.n : 0, due: m ? m.due : '', s: m ? Math.round(m.s * 10) / 10 : 0, inCoda: k.some(v => v.c.id === c.id), conta: q.nuove + q.ripasso }; }"
CARTE = [('Dove si trova il ribosoma?', 'Nel citoplasma'), ('What does a price ceiling cause?', 'A shortage')]
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuovo(d=None, giorno=0):
        pg = dispositivo(b, base, d or Drive()); a_mano(pg); return pg
    SEC = [0]
    def ora(pg, n): SEC[0] += 1; pg.g = n; pg.clock.set_fixed_time(G(n) + datetime.timedelta(seconds=SEC[0]))
    def giro_sync(*pp):
        for x in pp: ora(x, x.g); sync(x)   # l'orologio va avanti: due scritture nello stesso istante non si distinguerebbero
    for f, r in CARTE:
        # la carta aveva una storia; poi un voto con l'orologio avanti di un anno; poi l'orologio giusto
        pg = nuovo(); ora(pg, -10); pg.evaluate(TESTO, f + ' :: ' + r); pg.evaluate(VOTA, [f]); ora(pg, -5); pg.evaluate(VOTA, [f]); giusto = pg.evaluate(VEDI, f)
        ora(pg, 365); pg.evaluate(VOTA, [f]); ora(pg, 0); v = pg.evaluate(VEDI, f); ok(v['vede'] == [giusto['due'], '2026-12-19', giusto['s']] and v['inCoda'] == (giusto['due'] <= OGGI), 'A orologio avanti di un anno, poi giusto: la carta torna alla sua data, come se quel voto non ci fosse %s' % v)
        ok(len(v['log']) == 3 and v['n'] == 3, 'A i voti restano tutti nel registro')
        pg.evaluate(VOTA, [f]); w = pg.evaluate(VEDI, f); ok(not w['inCoda'] and OGGI < w['due'] < '2027-03-01' and len(w['log']) == 4, 'A votata oggi: prossimo ripasso il %s, non fra anni' % w['due'])
        pv = nuovo(); ora(pv, -10); pv.evaluate(TESTO, f + ' :: ' + r); pv.evaluate(VOTA, [f]); ora(pv, -5); pv.evaluate(VOTA, [f]); ora(pv, 0); pv.evaluate(VOTA, [f]); x = pv.evaluate(VEDI, f); ok(w['due'] == x['due'] and w['s'] == x['s'], 'A la stessa data e la stessa stabilità di chi l’orologio sbagliato non l’ha mai avuto (%s %s, %s %s)' % (w['due'], w['s'], x['due'], x['s'])); pv.context.close()
        ora(pg, 1); w2 = pg.evaluate(VEDI, f); ok(not w2['inCoda'], 'A il giorno dopo non torna di nuovo'); ok(not pg.errori, 'A nessun errore di pagina %s' % pg.errori[:2]); pg.context.close()
        # poi tre voti veri in tre settimane: gli stessi numeri di chi il voto falso non l'ha mai dato; e quando il tempo raggiunge la data falsa non succede niente
        def giro(falso):
            g = nuovo(); ora(g, -10); g.evaluate(TESTO, f + ' :: ' + r); g.evaluate(VOTA, [f]); ora(g, -5); g.evaluate(VOTA, [f])
            for k in range(falso): ora(g, 365); g.evaluate(VOTA, [f, 3, 40 + k])
            out = []
            for n in (0, 7, 21): ora(g, n); g.evaluate(VOTA, [f, 2 if n == 7 else 3]); out.append(g.evaluate(VEDI, f))
            for n in (363, 364, 365, 366, 400): ora(g, n); out.append(g.evaluate(VEDI, f))
            g.context.close(); return [[x['due'], x['s'], x['inCoda']] for x in out], out[-1]
        (n0, _), (n1, u1), (n2, u2) = giro(0), giro(1), giro(2); ok(n0 == n1 == n2 and u1['n'] == 6 and u2['n'] == 7, 'A falso, poi tre voti veri, poi il tempo raggiunge la data falsa: numeri uguali a chi non l’ha avuto %s' % (n0 if n0 == n1 == n2 else (n0, n1, n2)))
        # limite noto, accettato (24/12): mai più rivotata per un anno intero, quando il tempo raggiunge la data falsa il voto torna credibile. Prima di quel giorno no
        g = nuovo(); ora(g, -5); g.evaluate(TESTO, f + ' :: ' + r); g.evaluate(VOTA, [f]); ora(g, 365); g.evaluate(VOTA, [f]); q = []
        for n in (0, 200, 363, 365): ora(g, n); q.append(g.evaluate(VEDI, f)['inCoda'])
        ok(q == [True, True, True, False], 'A limite noto: mai rivotata, resta da ripassare fino al giorno della data falsa, poi salta %s' % q); g.context.close()
        # «Ripeti» con l'orologio avanti: l'aveva dimenticata, torna oggi; con «Bene» torna alla sua data
        for g, atteso in ((1, True), (3, False)):
            pg = nuovo(); ora(pg, -2); pg.evaluate(TESTO, f + ' :: ' + r); pg.evaluate(VOTA, [f]); ora(pg, 365); pg.evaluate(VOTA, [f, g]); ora(pg, 0); v = pg.evaluate("() => { const m = Carte.mem({ c: Carte.carte()[0], rev: false }); return [m.due, m.ultimo, Carte.coda().length]; }"); ok(v[1] == '2026-12-22' and (v[2] == 1) == atteso and v[0] < '2027-01-10', 'A voto falso «%s»: %s' % ('Ripeti' if g == 1 else 'Bene', v)); pg.context.close()
        # mai ripassata prima
        pg = nuovo(); ora(pg, 365); pg.evaluate(TESTO, f + ' :: ' + r); pg.evaluate(VOTA, [f]); ora(pg, 0); v = pg.evaluate(VEDI, f); ok(v['inCoda'] and v['conta'] == 1 and len(v['log']) == 1, 'B primo voto con l’orologio avanti: torna oggi %s' % v)
        pg.evaluate("() => avviaCarte(['mz-ap-L'], 'L')"); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click(); w = pg.evaluate(VEDI, f); ok(len(w['log']) == 2 and OGGI < w['due'] < '2027-02-01' and not pg.errori, 'B ripassata dallo schermo: prossima il %s %s' % (w['due'], pg.errori[:2])); pg.context.close()
        # fusi: un voto con la data di domani è vero
        pg = nuovo(); ora(pg, 1); pg.evaluate(TESTO, f + ' :: ' + r); pg.evaluate(VOTA, [f]); ora(pg, 0); v = pg.evaluate(VEDI, f); ok(not v['inCoda'], 'C votata «domani» per il fuso: non torna oggi %s' % v); pg.context.close()
        # orologio di adesso INDIETRO: i voti veri sembrano futuri; niente si perde e rimesso giusto si riparte dal registro
        pg = nuovo(); ora(pg, -10); pg.evaluate(TESTO, f + ' :: ' + r); pg.evaluate(VOTA, [f]); ora(pg, -5); pg.evaluate(VOTA, [f]); ora(pg, -2000); pg.evaluate(VOTA, [f]); ora(pg, 0); v = pg.evaluate(VEDI, f); ok(len(v['log']) == 3 and v['n'] == 3, 'D orologio indietro di anni: i voti di prima ci sono ancora %s' % v); pg.context.close()
        # due dispositivi: quello avanti e quello giusto; non rimbalza e non torna ogni volta
        for primo in 'ac':
            d = Drive(); a, c = nuovo(d), nuovo(d); [ora(x, -5) for x in (a, c)]; a.evaluate(TESTO, f + ' :: ' + r); a.evaluate(VOTA, [f]); giro_sync(a, c); ora(a, 365); a.evaluate(VOTA, [f]); ora(a, 0); ora(c, 0); giro_sync(a, c, a)
            u = a.evaluate(VEDI, f), c.evaluate(VEDI, f); ok(u[0]['inCoda'] and u[1]['inCoda'], 'E due dispositivi: la carta torna su tutti e due %s' % (u,)); x, y = (a, c) if primo == 'a' else (c, a); ora(x, 0); x.evaluate(VOTA, [f, 3, 9])
            giro_sync(x, y, x, y)
            u = a.evaluate(VEDI, f), c.evaluate(VEDI, f); ok(u[0] == u[1] and not u[0]['inCoda'] and OGGI < u[0]['due'] < '2027-03-01', 'E votata oggi su uno: uguale di qua e di là, e non torna %s' % (u,))
            due0 = u[0]['due']; ora(a, 1); ora(c, 1); a.evaluate("() => { const m = Stato.tutti('memoria')[0]; Stato.salva({ ...m }, true); }"); giro_sync(a, c, a, c); u = a.evaluate(VEDI, f), c.evaluate(VEDI, f); ok(u[0]['due'] == u[1]['due'] == due0 and not u[1]['inCoda'], 'E il giorno dopo, dopo altre sincronizzazioni, la data è la stessa %s' % (u,)); a.context.close(); c.context.close()
    # una sessione intera, 50 carte, con l'orologio avanti: nessuna persa, e tornano entro i limiti del giorno
    pg = nuovo(); ora(pg, -10); pg.evaluate(TESTO, '\n'.join('Domanda %d? :: Risposta %d' % (i, i) for i in range(50))); pg.evaluate("async () => { for (const c of Carte.carte()) Carte.valuta({ c, rev: false }, 3, 5, 'gira'); await Stato.scritto(); }"); ora(pg, 365)
    pg.evaluate("async () => { for (const c of Carte.carte()) Carte.valuta({ c, rev: false }, 3, 5, 'gira'); await Stato.scritto(); }"); ora(pg, 0); v = pg.evaluate("() => [Carte.coda().length, Carte.conta().ripasso]"); ok(v == [50, 50], 'F sessione di 50 carte con l’orologio avanti: da ripassare oggi %s' % v); pg.context.close()
    b.close()
print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); raise SystemExit(1 if err else 0)
