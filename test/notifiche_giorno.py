"""26/12/2026 (rilievo di D, conta per gli esami): la notifica si prepara fino a 3 giorni prima e «oggi/domani» si contava da quel momento, non da quando suona: preparata la sera,
la mattina dell'esame il telefono diceva «domani alle 09:00». E a ogni cambio di giorno il testo cambiava, quindi la stessa notifica ripartiva. Ora il giorno si conta da quando suona.
Il server finto fa come ntfy (documentazione 2.39: un messaggio in coda con la stessa sigla si cancella e si sostituisce), l'orologio va avanti e si legge ciò che il telefono riceve.
- preavvisi da 0 minuti a 7 giorni, evento di tutto il giorno, mezzanotte, silenzio, i due cambi d'ora; app aperta a ogni ora diversa: un testo solo, giusto, un invio solo;
- in coda c'è già il testo sbagliato della versione di prima: si corregge, una notifica sola; evento spostato: arriva solo quella nuova;
- esami e simulazioni del piano, promemoria: stesso testo da qualunque giorno.
IT ed EN, con e senza titoli. Uso: python3 test/notifiche_giorno.py"""
import datetime as dt, json, os
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url

srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dist')); err = []; ROMA = ZoneInfo('Europe/Rome')
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
def ist(s): return dt.datetime.fromisoformat(s).replace(tzinfo=ROMA).timestamp()
# inizio, minuti prima, quando deve suonare, che cosa deve dire (senza titoli, senza luogo); None = tutto il giorno
CASI = [('2027-02-22T09:00', 60, '2027-02-22T08:00', 'oggi alle 09:00'), ('2027-02-22T09:00', 1440, '2027-02-21T09:00', 'domani alle 09:00'), ('2027-02-22T09:00', 2880, '2027-02-20T09:00', 'lun 22 feb alle 09:00'),
        ('2027-02-22T09:00', 10080, '2027-02-15T09:00', 'lun 22 feb alle 09:00'), ('2027-02-22T09:00', 30, '2027-02-22T08:30', 'tra 30 min'), ('2027-02-22T09:00', 0, '2027-02-22T09:00', 'adesso'),
        ('2027-02-22T00:30', 60, '2027-02-21T23:30', 'domani alle 00:30'), ('2027-02-22T00:30', 1440, '2027-02-21T00:30', 'domani alle 00:30'), ('2027-02-22T23:50', 120, '2027-02-22T21:50', 'oggi alle 23:50'),
        ('2027-03-28T10:00', 1440, '2027-03-27T09:00', 'domani alle 10:00'), ('2027-03-28T10:00', 60, '2027-03-28T09:00', 'oggi alle 10:00'), ('2027-10-31T00:30', 1440, '2027-10-30T00:30', 'domani alle 00:30'),
        ('2027-10-31T10:00', 1440, '2027-10-30T11:00', 'domani alle 10:00'), ('2027-02-22', 0, '2027-02-22T00:00', 'Oggi'), ('2027-02-22', 720, '2027-02-21T12:00', 'Domani'), ('2027-02-22', 1440, '2027-02-21T00:00', 'Domani')]
METTI = """async ([lista, titoli, sil]) => { for (const e of Stato.tutti('evento')) Stato.elimina(e.id); for (const r of Stato.tutti('notifica')) Stato.elimina(r.id);
  Stato.salva({ ...imp(), ntfy: true, ntfyTopic: 'imc-prova', ntfyTitoli: titoli, ntfySilenzioDa: sil[0], ntfySilenzioA: sil[1], ntfyTipi: { studio: false, sera: false } }, true);
  for (const [id, titolo, inizio, min] of lista) Stato.salva({ id, type: 'evento', updatedAt: 0, titolo, inizio, fine: inizio.length > 10 ? dtStr(piuMinuti(daDt(inizio), 60)) : inizio, tuttoIlGiorno: inizio.length <= 10, categoriaId: '', promemoria: [min] }, true); await Stato.scritto(); }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for L, TIT in (('it', 'Esame di chimica'), ('en', 'Contract law exam')):
        ctx = b.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx)
        coda = {}; inviati = []; ora = [0.0]   # la coda del server: sigla -> (quando, titolo, testo)
        def ntfy(r):
            m = json.loads(r.request.post_data); q = float(m.get('delay') or ora[0]); inviati.append(m); coda[m['sequence_id']] = (q, m['title'], m['message']); r.fulfill(status=200, body='{}', headers={'Access-Control-Allow-Origin': '*'})
        ctx.route('https://ntfy.sh/**', ntfy)
        pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.set_fixed_time('2027-01-04T12:00:00+01:00')
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate("() => { Notifiche.programma = () => undefined; }")   # l'invio parte solo quando lo dice il test
        def apre(t):
            """L'app aperta all'istante t: quante notifiche manda; prima il server consegna quelle scadute."""
            fuori = [coda.pop(k)[1:] for k in [k for k, v in coda.items() if v[0] <= t]]; ora[0] = t; pg.clock.set_fixed_time(dt.datetime.fromtimestamp(t, dt.timezone.utc)); n = len(inviati); pg.evaluate("() => Notifiche.allinea()"); return len(inviati) - n, fuori
        def vuota(lista, titoli=True, sil=('00:00', '00:00')): coda.clear(); inviati.clear(); pg.evaluate(METTI, [lista, titoli, list(sil)])
        for inizio, minuti, suona, dice in CASI:
            q = ist(suona if len(suona) > 10 else suona + 'T00:00'); n = '%s, %s, %d min prima: ' % (L, inizio, minuti)
            una = []
            for ore in (71, 30, 13, 1):   # l'app aperta una volta sola, poi mai più fino all'avviso
                vuota([['e1', TIT, inizio, minuti]]); apre(q - ore * 3600); una += [x[1].split(' · ')[0] for x in apre(q + 30)[1]]
            ok(una == [dice] * 4, n + 'app aperta una volta sola, da 71 ore a 1 ora prima: «%s» (%s)' % (dice, una))
            vuota([['e1', TIT, inizio, minuti]]); mandati = []; arrivate = []
            for ore in (100, 71, 49, 30, 25, 13, 9, 1, .05): a, f = apre(q - ore * 3600); mandati.append(a); arrivate += f
            a, f = apre(q + 30); arrivate += f
            ok(len(arrivate) == 1 and arrivate[0][0] == TIT and arrivate[0][1].split(' · ')[0] == dice, n + 'dice «%s» (%s)' % (dice, [x[1] for x in arrivate]))
            ok(sum(mandati) == 1 and mandati[1] == 1, n + 'aperta l’app in otto momenti, un invio solo (%s)' % mandati)
        # il silenzio sposta la notifica al mattino: vale il giorno in cui suona
        vuota([['e1', TIT, '2027-02-22T09:00', 600]], sil=('22:00', '07:30')); m = [apre(ist('2027-02-%sT12:00' % g))[0] for g in ('20', '21')]; f = apre(ist('2027-02-22T07:31'))[1]
        ok(m == [1, 0] and [x[1].split(' · ')[0] for x in f] == ['oggi alle 09:00'], '%s, silenzio: suona alle 07:30 e dice «oggi alle 09:00» (%s, %s)' % (L, m, f))
        # senza titoli: stesso giorno giusto, e il titolo non esce
        vuota([['e1', TIT, '2027-02-22T09:00', 60]], titoli=False); apre(ist('2027-02-21T20:00')); f = apre(ist('2027-02-22T08:01'))[1]; ok(f == [('Promemoria', 'Hai un impegno oggi alle 09:00')], '%s, senza titoli: «Hai un impegno oggi alle 09:00» (%s)' % (L, f))
        # la versione di prima ha già messo in coda il testo sbagliato
        vuota([['e1', TIT, '2027-02-22T09:00', 60], ['e2', TIT + ' 2', '2027-02-22T15:00', 30]]); apre(ist('2027-02-21T20:00')); k = next(k for k, v in coda.items() if v[1] == TIT); coda[k] = (coda[k][0], TIT, 'domani alle 09:00 · ore 09:00')
        pg.evaluate("t => { const r = Stato.tutti('notifica').find(r => r.titolo === t); Stato.salva({ ...r, h: 'testo-di-prima' }, true); }", TIT); m = [apre(ist('2027-02-21T21:00'))[0], apre(ist('2027-02-22T07:00'))[0]]; f = apre(ist('2027-02-22T08:01'))[1]
        ok(m == [1, 0] and len(f) == 1 and f[0][1].startswith('oggi alle 09:00'), '%s, testo sbagliato già in coda: si corregge con un invio e arriva una volta sola (%s, %s)' % (L, m, f))
        # evento spostato nello stesso giorno: anche «Spostato» conta i giorni da quando arriva (ore 23:00 del 21, non dal 20 che lo prepara)
        vuota([['e1', TIT, '2027-02-22T09:00', 600]]); apre(ist('2027-02-20T20:00')); inviati.clear(); pg.evaluate("() => { const e = Stato.prendi('e1'); Stato.salva({ ...e, inizio: '2027-02-22T15:00', fine: '2027-02-22T16:00' }, true); }"); apre(ist('2027-02-20T20:05'))
        sp = [m['message'] for m in inviati if m['title'].startswith('↪')]; f = apre(ist('2027-02-21T23:01'))[1] + apre(ist('2027-02-22T05:01'))[1]
        ok(sp == ['Spostato: domani alle 05:00'] and len(f) == 1 and f[0][1].startswith('oggi alle 15:00'), '%s, evento spostato: «domani» contato da quando arriva, sul telefono solo la notifica nuova (%s, %s)' % (L, sp, f))
        # esami e simulazioni del piano, promemoria: il testo non dipende dal giorno in cui si prepara
        r = pg.evaluate("""async tit => { Studio.vociDelGiorno = g => ymd(g) === '2027-02-22' ? [{ p: {}, g: {}, v: { k: 'ESAME-x', t: '🎓 ' + tit, speciale: true } }] : [];
          Stato.salva({ ...imp(), ntfyTipi: { studio: false, sera: false, esami: true } }, true); Stato.salva({ id: 't1', type: 'task', updatedAt: 0, titolo: tit, scadenza: '2027-02-21T18:00' }, true); }""", TIT); visti = {}
        for g in ('13', '14', '15', '16', '17', '18', '19', '20', '21'):
            pg.clock.set_fixed_time('2027-02-%sT07:00:00+01:00' % g)
            for k, at, t, s in pg.evaluate("() => Notifiche.calcola().filter(n => /^(esame|task):/.test(n.chiave)).map(n => [n.chiave.split(':')[0] + n.chiave.split(':').pop().slice(-2), dtStr(new Date(n.at)), n.titolo, n.testo])"): visti.setdefault(k, set()).add((at, t, s))
        ok(sorted(visti) == ['esame1', 'esame3', 'esame7', 'task00'] and all(len(x) == 1 for x in visti.values()), '%s, esami e promemoria: un testo solo da qualunque giorno (%s)' % (L, {k: len(x) for k, x in visti.items()}))
        ok({(a, t) for k in ('esame1', 'esame7') for a, t, _ in visti.get(k, ())} == {('2027-02-21T08:01', '⏰ Domani: ' + TIT), ('2027-02-15T08:01', '🎯 Tra 7 giorni: ' + TIT)}, L + ', esami: «Domani» suona il giorno prima')
        ctx.close()
    b.close()
srv.shutdown()
print('\nTUTTO OK' if not err else '\nFALLITI: %d' % len(err)); raise SystemExit(1 if err else 0)
