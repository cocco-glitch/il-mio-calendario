"""24/12/2026: i ripassi fatti con l'orologio avanti, per tutto ciò che non è una flashcard (quelle: orologio_avanti.py): argomenti, concetti, pagine «a memoria»,
sezioni degli appunti, domande dei quiz. Prima: rimesso giusto l'orologio, tornavano fra anni, e per gli argomenti i ripassi nuovi non venivano nemmeno registrati.
Ora i numeri sono quelli di chi l'orologio sbagliato non l'ha avuto. Una regola sola: UnioneMem.vista, letta da Stato.prendi e Stato.tutti. Dati inventati, due materie, IT ed EN."""
import datetime, sys
from playwright.sync_api import sync_playwright
from comune import servi
srv, URL = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
DATI = """async () => { const sub = (k, t) => ({ k, n: '1', titolo: t, posizione: '', microstep: [{ n: '1.1', schede: [{ id: k + '-1-1', tipo: 'P', titolo: t, pag: '1', pagine: '1-3' }] }] });
  salvaPacchetto({ tipo: 'step', id: 'corso-o', step: 1901, titolo: 'Corso', aggiornato: '2026-11-16', proprio: true, risorse: { libri: {}, quiz: {} }, materie: [{ m: 'CIT', nome: 'Citologia', libro: '', sottostep: [sub('CIT1', 'La membrana')] }, { m: 'ECO', nome: 'Economics', libro: '', sottostep: [sub('ECO1', 'Market demand')] }] });
  for (const k of ['CIT1', 'ECO1']) Stato.salva({ id: 'ap-' + k, type: 'appunto', updatedAt: 0, titolo: k, testo: '# Prima\\nuno\\n# Second\\ndue', creato: '2026-12-01' }, true);
  await Stato.scritto(); }"""
# un ripasso di ogni genere con le funzioni dell'app; per concetti e domande le stesse righe di FineQuizUI.padronanza e quizapp.registraStat
FA = """async g => { await caricaChunk('rituali.js', () => typeof Rituali !== 'undefined'); await caricaMotoreStudio(); const R = Rituali, oggi = ymd(new Date()), rit = Ripassi.ritenzione(oggi);
  for (const k of ['CIT1', 'ECO1']) { const sk = k + '-1-1';
    Studio.segna(sk, { fatta: true, data: oggi, punteggio: [0, 40, 65, 85, 98][g] });
    const idM = 'mem-con-' + k, vivo = Stato.prendi(idM); Stato.salva(Concetti.aggiorna(vivo, { id: idM, chiave: k, sk, etichetta: 'Concetto ' + k, ripiego: false }, [{ ok: g > 1 }, { ok: g > 1 }, { ok: g > 2 }], oggi, rit), true);
    R.valuta(sk, g); const a = Stato.prendi('ap-' + k); Appunti.valutaSezione(a, Appunti.sezioni(a)[0].id, g);
    const q = Stato.prendi('sq-' + sk + '-q') || { id: 'sq-' + sk + '-q', type: 'statq', updatedAt: 0, sk, n: 0, ok: 0, ultima: '', esito: false, c: {} }; q.ultima = oggi; q.esito = g > 1;
    q.confidenceLog = Neuro.aggiungiTentativo(q.confidenceLog, { ts: new Date().toISOString(), corretto: g > 1, livelloCertezza: 2, tempoRispostaMs: 9000 });
    const p = Neuro.pianifica(q.neuro, 2, g > 1, oggi, rit); q.neuro = { iv: p.iv, ease: p.ease, due: p.due, reps: p.reps, ultimoCaso: p.ultimoCaso, d: p.d, s: p.s, ultimo: p.ultimo }; Stato.salva(q, true); }
  await Stato.scritto(); }"""
VEDI = """() => { const oggi = ymd(new Date()), t = x => Math.round(x * 100) / 100, o = {}, m = r => r ? [r.due, r.ultimo, t(r.s)] : null, tutte = Stato.tutti('memoria');
  for (const k of ['CIT1', 'ECO1']) { const sk = k + '-1-1', a = Stato.prendi('ap-' + k), er = x => tutte.find(y => y.er === x), q = Stato.tutti('statq').find(x => x.sk === sk);
    o['argomento ' + k] = m(Ripassi.mem(k)); o['concetto ' + k] = m(er('con:' + k)); o['pagine ' + k] = m(er('pag:' + sk)); o['appunto ' + k] = m(er('appunto:ap-' + k + ':' + Appunti.sezioni(a)[0].id)); o['domanda ' + k] = m(q && q.neuro); }
  return [o, ['step', 'concetti', 'pagine', 'appunti'].map(s => CodaRipasso.per(s, oggi).reduce((n, e) => n + e.n, 0)), tutte.reduce((n, r) => n + r.log.length, 0)]; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def nuovo():
        c = b.new_context(viewport={'width': 390, 'height': 844}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); pg = c.new_page(); pg.errori = []; pg.on('pageerror', lambda e: pg.errori.append(str(e)))
        ora(pg, -10); pg.goto(URL + 'index.html'); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => Stato.rec.size > 0'); pg.evaluate(DATI); return pg
    def ora(pg, n): pg.clock.set_fixed_time(datetime.datetime(2026, 12, 24, 10, tzinfo=datetime.timezone.utc) + datetime.timedelta(days=n))
    def storia(prima, falsi, dopo=((0, 3), (7, 2), (21, 3))):
        """`prima`: giorni dei ripassi veri; `falsi`: voti dati con l'orologio avanti di un anno; poi l'orologio torna giusto."""
        pg = nuovo(); out = []
        for g in prima: ora(pg, g); pg.evaluate(FA, 3)
        for v in falsi: ora(pg, 365); pg.evaluate(FA, v)
        ora(pg, 0); out.append(pg.evaluate(VEDI))
        for g, v in dopo: ora(pg, g); pg.evaluate(FA, v); out.append(pg.evaluate(VEDI))
        ora(pg, 22); pg.reload(); pg.wait_for_selector('.tabbar'); pg.wait_for_function('() => Stato.rec.size > 0'); out.append(pg.evaluate(VEDI)); ok(not pg.errori, 'nessun errore di pagina %s' % pg.errori[:2]); pg.context.close(); return out
    diversi = lambda x, y: {k: (x[0][k], y[0][k]) for k in x[0] if x[0][k] != y[0][k]}
    vero = storia((-10, -5), ())
    for falsi in ((3,), (3, 3)):
        f = storia((-10, -5), falsi)
        ok(not diversi(vero[0], f[0]) and vero[0][1] == f[0][1], '%d falsi, orologio rimesso giusto: date, stabilità e coda di chi non li ha avuti; diversi %s, coda %s e %s' % (len(falsi), diversi(vero[0], f[0]), vero[0][1], f[0][1]))
        for i, quando in ((1, 'ripassato oggi'), (2, 'dopo 7 giorni'), (3, 'dopo 21'), (4, 'riaperta l’app')):
            ok(not diversi(vero[i], f[i]), '%d falsi, %s: numeri uguali; diversi %s' % (len(falsi), quando, diversi(vero[i], f[i])))
        ok(f[3][2] - vero[3][2] in (8 * len(falsi), 4 * len(falsi) + 4), '%d falsi: i voti restano nel registro (%d, senza falsi %d)' % (len(falsi), f[3][2], vero[3][2]))
    # «Ripeti» con l'orologio avanti: dimenticato, torna oggi. Mai ripassato prima: torna oggi, e il voto dato oggi vale
    f = storia((-10, -5), (1,), ()); ok(all(x and x[0] <= '2026-12-24' for x in f[0][0].values()), 'sbagliato con l’orologio avanti: tutto torna oggi %s' % {k: x for k, x in f[0][0].items() if not x or x[0] > '2026-12-24'})
    f = storia((), (3,), ((0, 3),)); ok(all(x and x[0] <= '2026-12-24' for x in f[0][0].values()), 'primo ripasso con l’orologio avanti: tutto torna oggi %s' % {k: x for k, x in f[0][0].items() if not x or x[0] > '2026-12-24'})
    ok(all(x and x[1] == '2026-12-24' and '2026-12-24' < x[0] < '2027-02-15' for x in f[1][0].values()), 'e il voto dato oggi vale %s' % {k: x for k, x in f[1][0].items() if not x or x[1] != '2026-12-24' or x[0] > '2027-02-15'})
    b.close()
srv.shutdown(); print('ERRORI: %d' % len(err) if err else 'TUTTO OK'); sys.exit(1 if err else 0)
