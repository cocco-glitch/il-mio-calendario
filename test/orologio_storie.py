"""24/12/2026: orologi sfasati, storie a caso e dati che si sommano (completa orologio_sync.py, che prova i tipi uno per uno).
- A tre dispositivi, 5 tipi, modifiche, eliminazioni, sync e cambi d'ora a caso (semi fissi): alla fine i tre concordano e non vince una versione che qualcuno, vedendola, aveva già cambiato.
- B due dispositivi: voti di una carta (si sommano), eliminazione, «Ripristina», «Solo mancanti», copia vecchia unita sopra una modifica più nuova.
Prima della correzione i dispositivi restavano diversi e i voti erano 3 e 3 invece di 6 e 6. App vera, Drive finto, dati inventati."""
import datetime, random, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
srv, base = servi(); err = []; T = [0]
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ora(pg, ore): T[0] += 60; pg.ore = ore; pg.clock.set_fixed_time(datetime.datetime(2026, 12, 24, 10, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=ore, seconds=T[0]))
def giro(*l):
    for x in l: ora(x, x.ore); sync(x)
def ev(x, js, *a): ora(x, x.ore); return x.evaluate(js, *a)
TIPI = {'evento': ('titolo', dict(inizio='2026-12-23T09:00', fine='2026-12-23T10:00', tuttoIlGiorno=False)), 'task': ('titolo', {}), 'mazzo': ('nome', {}), 'carta': ('r', dict(mazzo='x-mazzo', f='Domanda?', tipo='base')), 'esame': ('nome', dict(data='2027-01-20'))}
SCRIVI = "async ([t, c, extra, v, id]) => { const r = Stato.rec.get(id); await Stato.salva({ ...(r || { ...extra, id, type: t, updatedAt: 0 }), deleted: undefined, [c]: v }); await Stato.scritto(); }"
LEGGI = "ids => ids.map(([id, c]) => { const r = Stato.rec.get(id); return !r ? 'manca' : r.deleted ? 'via:' + r[c] : r[c]; })"; ELIMINA = "async id => { Stato.elimina(id); await Stato.scritto(); }"
IDS = [['x-' + t, c] for t, (c, _) in TIPI.items()]
with sync_playwright() as p:
    b = p.chromium.launch(); tot, male = 0, []
    for seme in range(1, 10):
        R = random.Random(seme); d = Drive(); D = [dispositivo(b, base, d) for _ in range(3)]; n = 0; dopo = {i: set() for i, _ in IDS}
        for x in D: a_mano(x); ora(x, 0)
        for _ in range(22):
            x = R.choice(D); k = R.random()
            if k < .2: ora(x, R.choice((0, 23, -23, 25, -25, 72, -72, 8760, -720)))
            elif k < .55: giro(x)
            else:
                t = R.choice(list(TIPI)); c, extra = TIPI[t]; i = 'x-' + t; vista = dict(zip([z[0] for z in IDS], ev(x, LEGGI, IDS)))[i]; dopo[i].add(vista)   # da qui in poi quella versione è superata
                if k > .9 and vista != 'manca' and not vista.startswith('via:'): ev(x, ELIMINA, i)
                else: n += 1; ev(x, SCRIVI, [t, c, extra, 'v%d' % n, i])
        for _ in range(3): giro(*D)
        for (i, _), v in zip(IDS, zip(*[x.evaluate(LEGGI, IDS) for x in D])):
            if set(v) == {'manca'}: continue
            tot += 1
            if len(set(v)) > 1 or v[0] in dopo[i]: male.append((seme, i, v, [x.ore for x in D]))
        for x in D: x.errori and male.append((seme, x.errori[:1])); x.context.close()
    ok(tot > 25 and not male, 'A tre dispositivi, orologi a caso: %d record, tutti uguali e nessuna versione superata che torna %s' % (tot, male[:4]))
    VOTA = "async () => { Carte.valuta({ c: Stato.prendi('x-c'), rev: false }, 3, 5, 'gira'); await Stato.scritto(); }"; VOTI = "() => { const m = Stato.rec.get('mem-cr-x-c'); return m ? [m.n, m.log.length] : null; }"
    TASK = lambda i, v: ['task', 'titolo', {}, v, i]; COPIA = "ids => JSON.stringify(Stato.esportaTutto().filter(r => ids.includes(r.id)))"; UNISCI = "async ([r, modo]) => { Stato.unisci(JSON.parse(r), modo); await Stato.scritto(); }"
    for nome, oa, oc in (('orologi giusti', 0, 0), ('25 ore avanti', 25, 0), ('un anno avanti', 8760, 0), ('l’altro indietro di 72 ore', 0, -72), ('un anno avanti e l’altro 30 giorni indietro', 8760, -720)):
        d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d)
        for x in (a, c): a_mano(x); ora(x, 0)
        ev(a, "async () => { await Stato.salva({ id: 'x-m', type: 'mazzo', nome: 'M', updatedAt: 0 }); await Stato.salva({ id: 'x-c', type: 'carta', mazzo: 'x-m', f: 'D?', r: 'R', tipo: 'base', updatedAt: 0 }); await Stato.scritto(); }"); giro(a, c); ora(a, oa); ora(c, oc)
        for x in (a, c):
            for _ in range(3): ev(x, VOTA)
            giro(x, c if x is a else a)
        giro(a, c); r = {'voti': [ev(x, VOTI) for x in (a, c)] == [[6, 6]] * 2}
        for i in ('x-1', 'x-2', 'x-3', 'x-4'): ev(a, SCRIVI, TASK(i, 'uno'))
        giro(a, c); copia = ev(c, COPIA, ['x-2', 'x-3', 'x-4']); ev(c, ELIMINA, 'x-1'); ev(a, SCRIVI, TASK('x-2', 'due')); ev(a, ELIMINA, 'x-3'); giro(c, a, c)
        ev(c, UNISCI, [copia, 'mancanti']); giro(c, a, c, a); v = [ev(x, LEGGI, [['x-%d' % k, 'titolo'] for k in (1, 2, 3)]) for x in (a, c)]; r['elimina e «Solo mancanti»'] = v == [['via:uno', 'due', 'uno']] * 2
        ev(c, SCRIVI, TASK('x-4', 'nuovo')); giro(c, a); ev(c, UNISCI, [copia, 'unisci']); giro(c, a, c, a); r['copia vecchia unita'] = [ev(x, LEGGI, [['x-4', 'titolo']]) for x in (a, c)] == [['nuovo']] * 2
        ev(c, UNISCI, [copia, 'ripristina']); giro(c, a, c, a); r['«Ripristina»'] = [ev(x, LEGGI, [['x-2', 'titolo'], ['x-4', 'titolo']]) for x in (a, c)] == [['uno', 'uno']] * 2
        ora(a, 0); ora(c, 0); giro(a, c, a, c); r['uguali a orologi rimessi a posto'] = len({ev(x, "() => JSON.stringify(Stato.esportaTutto().filter(r => r.id.startsWith('x-') || r.id === 'mem-cr-x-c').sort((p, q) => p.id < q.id ? -1 : 1).map(r => [r.id, r.updatedAt, !!r.deleted, r.titolo, r.n]))") for x in (a, c)}) == 1
        ok(all(r.values()) and not a.errori + c.errori, 'B %s: %s %s' % (nome, 'tutto giusto' if all(r.values()) else 'sbagliati %s' % [k for k, z in r.items() if not z], (a.errori + c.errori)[:1])); a.context.close(); c.context.close()
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
