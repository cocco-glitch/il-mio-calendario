"""02/01/2027 (trovato da D): due difetti dell'unione fra dispositivi. 1) Un solo record rovinato fermava la sincronizzazione per sempre, anche dopo la riapertura. 2) Unire due copie uguali
alzava la data di 1 ms: chi eliminava con l'orologio indietro perdeva, e il libro tornava. App vera su due dispositivi, Drive finto, dati inventati.
- R gli 8 guasti di una statistica: si risponde, si sincronizza, tutto il resto passa; A, C e Drive uguali, e a dati fermi non si riscrive niente;
- C un'unione che cade per un tipo qualunque: vince l'ultimo, chi perde è nel cestino locale, il Registro dice il tipo e nient'altro;
- U due copie uguali (campi in un altro ordine, vuoti o mancanti) di ogni tipo, in ogni ordine: la data resta la sua;
- L il libro senza nome e la statistica senza scheda, eliminati con l'orologio indietro di 25 e 72 ore, non tornano;
- O quattro ordini di sincronizzazione, modifica ed eliminazione: stesso risultato ovunque.
Uso: python3 test/unione_rovinati.py [R|C|U|L|O …]"""
import datetime, json, os, sys
from playwright.sync_api import sync_playwright
from comune import servi
from drive_finto import Drive, dispositivo, sync, a_mano
QUI = os.path.dirname(os.path.abspath(__file__)); GR = sys.argv[1:] or list('RCULO'); srv, base = servi(); err = []; T = [0]; TS = '2026-12-20T10:00:00.000Z'
def ok(c, m, d=''):
    print(('  ok  ' if c else ' FAIL ') + m + ('' if c else '  → ' + str(d)[:500]))
    if not c: err.append(m)
def ora(pg, ore): T[0] += 60; pg.clock.set_fixed_time(datetime.datetime(2027, 1, 2, 10, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=ore, seconds=T[0]))
def coppia(b):
    d = Drive(); a, c = dispositivo(b, base, d), dispositivo(b, base, d)
    for x in (a, c): a_mano(x); ora(x, 0); sync(x)
    return d, a, c
def chiudi(*l):
    ok(not sum((x.errori for x in l), []), 'nessun errore di pagina', [x.errori[:2] for x in l]); [x.context.close() for x in l]
SQ = dict(type='statq', sk='S-1', n=3, ok=1, ultima='2026-12-20', esito=False, c={'legacy': dict(n=3, ok=1, xn=0, xok=0)}, tu=TS, tl=1792490400000, tn=3, updatedAt=1798000000000)
GUASTI = {'c.legacy nullo': dict(c={'legacy': None}), 'c lista': dict(c=[None, 7]), 'vc con un nullo': dict(vc={TS: None}), 'vc lista': dict(vc=[None, 7]), 'registro lista': dict(confidenceLog=[None, 7]),
          'registro oggetto': dict(confidenceLog={'x': 1}), 'registro testo': dict(confidenceLog='zz'), 'registro numero': dict(confidenceLog=7), 'tl lista': dict(tl=[None, 7]), 'tl oggetto': dict(tl={'x': 1})}
METTI = "async l => { Stato.unisci(l); await Stato.scritto(); }"
TUTTI = "ids => ids.map(i => { const r = Stato.rec.get(i); return JSON.stringify(StatQC.canon(r && perLaVista(r))); })"
PERLAVISTA = "l => l.map(r => JSON.stringify(StatQC.canon(r && perLaVista(r))))"
def uguali(d, a, c, ids):
    """A, C e Drive dicono la stessa cosa, e a dati fermi dati.json non si riscrive."""
    su = lambda: sum('PATCH /upload/' in x for x in d.log); n = su(); [sync(x) for x in (a, c, a, c)]; fermi = su() == n
    r = d.record(); x, y, z = a.evaluate(TUTTI, ids), c.evaluate(TUTTI, ids), a.evaluate(PERLAVISTA, [r.get(i) for i in ids]); return fermi and x == y == z, [fermi] + [(i, p, q, w) for i, p, q, w in zip(ids, x, y, z) if not p == q == w][:1]
with sync_playwright() as p:
    b = p.chromium.launch()
    if 'R' in GR:
        d, a, c = coppia(b); ids = {'g%d' % i: n for i, n in enumerate(GUASTI)}; sano = dict(id='sano', type='task', titolo='Prima', updatedAt=1)
        a.evaluate(METTI, [{**SQ, **GUASTI[n], 'id': i} for i, n in ids.items()] + [sano]); s = [sync(a), sync(c)]; ora(c, 0)
        r = c.evaluate("""async ids => { const o = {}; for (const i of ids) { const q = Stato.prendi(i); try { Rigioco.segna(q, 'disp-c', { ts: new Date().toISOString(), corretto: true, tempoRispostaMs: 900, livelloCertezza: 'alta' }, ''); q.nuova = 1; await Stato.salva(q); o[i] = [q.n, q.ok]; } catch (e) { o[i] = String(e); } }
          const s = Stato.prendi('sano'); s.titolo = 'Dopo'; await Stato.salva(s); await Stato.scritto(); return o; }""", list(ids))
        ok(all(x == [4, 2] for x in r.values()), 'R si risponde a ogni domanda con la statistica rovinata, e il conto resta (da 3 a 4)', {ids[i]: x for i, x in r.items() if x != [4, 2]})
        s += [sync(c), sync(a), sync(c)]; ok(all(x[0] == 'ok' for x in s), 'R la sincronizzazione non si ferma, in nessuna delle cinque', s)
        ok(a.evaluate("() => Stato.rec.get('sano')?.titolo") == 'Dopo' and d.record()['sano']['titolo'] == 'Dopo', 'R il resto passa: la modifica sana arriva ad A e a Drive')
        m = a.evaluate("ids => ids.filter(i => Stato.rec.get(i)?.nuova !== 1)", list(ids)); ok(not m, 'R la risposta data su C arriva ad A per tutti i guasti', [ids[i] for i in m]); ok(*(lambda x: (x[0], 'R A, C e Drive uguali, a dati fermi nessuna riscrittura', x[1]))(uguali(d, a, c, list(ids))))
        a.evaluate("async () => { const s = Stato.prendi('sano'); s.titolo = 'Da A'; await Stato.salva(s); await Stato.scritto(); }"); a.reload(); a.wait_for_selector('.tabbar'); a_mano(a); s = [sync(a), sync(c)]
        ok(all(x[0] == 'ok' for x in s) and c.evaluate("() => Stato.rec.get('sano').titolo") == 'Da A', 'R anche dopo la riapertura riceve e spedisce', s); chiudi(a, c)
    if 'C' in GR:
        TIPI = {'libro': ('UnioneLibro', dict(nome='Uno', materia='BIO', pdf=[])), 'memoria': ('UnioneMem', dict(er='x:1', n=1, d=5, s=2, due='2027-01-09', ultimo='2027-01-01', lapsi=0, log=[['2027-01-01', 3]])), 'appunto': ('UnioneParti', dict(titolo='Uno', testo='')), 'progresso': ('UnioneCampi', dict(fatta=True)),
                'lezione': ('UnioneLz', dict(pos=0, schermate=[dict(concetto='x', pagine=[1], testo='t', domande=[])])), 'statq': ('StatQC', {k: v for k, v in SQ.items() if k not in ('type', 'updatedAt')})}
        for t, (u, campi) in TIPI.items():
            for vince in ('arrivata', 'di qui'):
                g = dispositivo(b, base, Drive()); a_mano(g); k = 'nota2'
                r = g.evaluate("""async ([t, u, campi, k, dopo]) => { const U = eval(u), L = [], f = CopieLocali.cestino; CopieLocali.cestino = (l, ...a) => { L.push(...l); return f(l, ...a); }; for (const m of ['fondi', 'unisci', 'unione', 'mappa', 'conTolti']) if (typeof U[m] === 'function') U[m] = () => { throw new TypeError('Mario Rossi, segreto'); };
                  Stato.unisci([{ id: 'x', type: t, ...campi, [k]: 'qui', updatedAt: 2000 }], 'unisci', true); let caduta = ''; try { Stato.unisci([{ id: 'x', type: t, ...campi, [k]: 'arrivata', updatedAt: dopo ? 3000 : 1000 }, { id: 'y', type: 'task', titolo: 'passa', updatedAt: 5 }], 'unisci', true); } catch (e) { caduta = String(e); }
                  await Stato.scritto(); return [caduta, Stato.rec.get('x')[k], !!Stato.rec.get('y'), L.map(r => r[k]), JSON.stringify(Registro.errori())]; }""", [t, u, campi, k, vince == 'arrivata'])
                su, giu = ('arrivata', 'qui') if vince == 'arrivata' else ('qui', 'arrivata')
                ok(r[:4] == ['', su, True, [giu]] and 'unione non riuscita: ' + t in r[4] and 'Mario' not in r[4], 'C %s, più recente quella %s: vince, l’altra è nel cestino, il resto passa, il Registro dice solo il tipo' % (t, vince), r); g.context.close()
    if 'U' in GR:
        g = dispositivo(b, base, Drive()); a_mano(g); ora(g, 0)
        r = g.evaluate("""([base]) => { const cp = x => JSON.parse(JSON.stringify(x)), gira = x => x && typeof x === 'object' && !Array.isArray(x) ? Object.fromEntries(Object.keys(x).reverse().map(k => [k, gira(x[k])])) : Array.isArray(x) ? x.map(gira) : x, NO = ['id', 'type', 'updatedAt', 'acc'], male = []; let n = 0, casi = 0;
          const vuoti = r => { const o = cp(r); for (const k of ['pdf', 'pdfCestino', 'domande', 'materie', 'tolti', 'deboli']) if (o[k] === undefined) o[k] = []; for (const k of ['cartella', 'nota', 'riassunto']) if (o[k] === undefined) o[k] = ''; if (o.schermate?.map) o.schermate = o.schermate.map(s => s && s.domande === undefined ? { ...s, domande: [] } : s); return o; };
          for (const r0 of base) { if (['dispositivo', 'parte', 'pacchetto'].includes(r0.type)) continue; const f = Object.keys(r0).filter(k => !NO.includes(k)), var_ = [r0, ...f.map(k => { const x = cp(r0); delete x[k]; return x; })];
            var_.forEach((r, i) => { const che = r0.type + (i ? ' senza ' + f[i - 1] : ''); for (const [come, fa] of [['girata', gira], ['coi vuoti', r0.type === 'impostazioni' ? gira : vuoti]]) for (const scambia of [0, 1]) for (const [da, db] of [[5000, 5000], [5000, 4000], [4000, 5000]]) {
              const id = 'u' + n++, x = { ...cp(r), id, updatedAt: da }, y = { ...fa(r), id, updatedAt: db }, [p, q] = scambia ? [y, x] : [x, y], su = Math.max(da, db); casi++;
              if (r0.type === 'impostazioni') { const u = unisciRec(p, q); if (u && u.updatedAt > su) male.push(che + ' ' + come); continue; }
              Stato.unisci([p], 'unisci', true); Stato.unisci([q], 'unisci', true); Stato.unisci([p], 'unisci', true); Stato.unisci([q], 'unisci', true); const z = Stato.rec.get(id); if (z && z.updatedAt > su) male.push(che + ' ' + come + ' +' + (z.updatedAt - su)); } }); }
          return [casi, [...new Set(male)]]; }""", [g.evaluate(open(os.path.join(QUI, 'forma_base.js'), encoding='utf8').read())])
        ok(r[0] > 2000 and not r[1], 'U due copie uguali, %d casi di tutti i tipi: nessuna alza la data' % r[0], [len(r[1])] + r[1][:12]); chiudi(g)
    if 'L' in GR:
        ROTTI = {'libro senza nome né PDF': dict(type='libro', titolo='Prima'), 'libro con i PDF': dict(type='libro', nome='N', materia='BIO', pdf=[dict(id='f1', nome='a.pdf')]), 'statistica senza scheda': {k: v for k, v in SQ.items() if k != 'sk'}, 'lezione senza domande': dict(type='lezione', k='Z', pos=0, schermate=[dict(concetto='x', pagine=[1], testo='t')])}
        for ore in (0, 25, 72):
            d, a, c = coppia(b); ids = {'l%d' % i: n for i, n in enumerate(ROTTI)}; ora(a, ore); a.evaluate("async l => { for (const r of l) await Stato.salva(r); await Stato.scritto(); }", [{**ROTTI[n], 'id': i, 'updatedAt': 0} for i, n in ids.items()]); sync(a)
            date = {i: d.record()[i]['updatedAt'] for i in ids}; [(ora(x, 0), sync(x)) for x in (c, a, c, a)]; r = d.record(); m = [ids[i] for i in ids if r[i]['updatedAt'] != date[i]]; ok(not m, 'L %d ore avanti: nessuno tocca niente, le date restano' % ore, m)
            ora(c, 0); c.evaluate("async l => { for (const i of l) await Stato.elimina(i); await Stato.scritto(); }", list(ids)); [(ora(x, 0), sync(x)) for x in (c, a, c, a)]; r = d.record()
            vivo = [ids[i] + dove for i in ids for dove, x in (('', r.get(i)), (' (A)', a.evaluate("i => Stato.rec.get(i)", i)), (' (C)', c.evaluate("i => Stato.rec.get(i)", i))) if x and not x.get('deleted')]; ok(not vivo, 'L %d ore avanti: eliminati su C, che è indietro, non tornano da nessuna parte' % ore, vivo); chiudi(a, c)
    if 'O' in GR:
        for ordine in ('CACA', 'ACAC', 'CCAA', 'AACC'):
            for gesto in ('modifica', 'elimina'):
                for ore in (0, 25):
                    d, a, c = coppia(b); l = [{**SQ, **GUASTI[n], 'id': 'o%d' % i} for i, n in enumerate(GUASTI)] + [dict(id='ol', type='libro', titolo='x'), dict(id='ok', type='libro', nome='N', materia='BIO', pdf=[dict(id='f1', nome='a.pdf')])]; ids = [x['id'] for x in l]
                    ora(a, ore); a.evaluate("async l => { Stato.unisci(l.map(r => ({ ...r, updatedAt: Date.now() })), 'unisci', true); await Stato.scritto(); }", l); sync(a); ora(a, 0); ora(c, 0); sync(c)
                    for x, s in ((a, 1), (c, 2)) if gesto == 'modifica' else ((c, 0),):
                        ora(x, 0); x.evaluate("async ([ids, s]) => { for (const i of ids) { const r = Stato.prendi(i); if (!s) { await Stato.elimina(i); continue; } r['segno' + s] = s; await Stato.salva(r); } await Stato.scritto(); }", [ids, s])
                    e = [sync(a if x == 'A' else c) for x in ordine * 2]; u = uguali(d, a, c, ids); v = [i for i in ids if not d.record()[i].get('deleted')] if gesto == 'elimina' else []
                    ok(all(x[0] == 'ok' for x in e) and u[0] and not v, 'O %s, %s, %d ore: A, C e Drive uguali, nessuna riscrittura' % (ordine, gesto, ore), [[x for x in e if x[0] != 'ok'][:1], u[1], v]); a.context.close(); c.context.close()
    b.close()
srv.shutdown(); print('FALLITI: %d' % len(err) if err else 'TUTTO OK unione_rovinati'); sys.exit(1 if err else 0)
