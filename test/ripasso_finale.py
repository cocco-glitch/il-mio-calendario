"""24/12/2026, ripasso finale (scelta dell'utente): ciò che ha la data di ripasso oltre l'esame torna una volta negli ultimi 7 giorni. Dati inventati, servizi spenti.
- 100, 300 e 1.000 carte: ognuna una volta, parti uguali ogni giorno, le più deboli prima, niente prima dei 7 giorni, il giorno dell'esame e dopo;
- stesso elenco su due dispositivi (record in ordine diverso) e alla riapertura; un giorno saltato si ridistribuisce; già vista in quei giorni non torna;
- si legge soltanto: nessun record cambia; esame spostato o tolto, tutto come prima; esame senza materia vale per tutte, di un'altra materia no, di due conta il primo;
- anche sotto-step della banca, domande dei quiz, concetti, «A memoria» e appunti; le unità che il piano ripassa già in quei giorni non raddoppiano, con «Senza ripassi»,
  «I più importanti» e «Compresso» sì, fra i ripassi e non fra le voci del piano.
Uso: python3 test/ripasso_finale.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url
from comune_ricalcola import CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
GG = ['2027-01-%02d' % d for d in range(1, 14)]; FIN = GG[3:10]   # esame l'11: i giorni finali sono 4–10
MAT = "() => { for (const [c, n] of [['BIO', 'Biologia'], ['CHI', 'Chemistry']]) Stato.rec.set('mat-' + c, { id: 'mat-' + c, type: 'materia', updatedAt: 1, codice: c, nome: n }); }"
ESAME = "([id, d, m]) => { d ? Stato.salva({ id, type: 'esame', updatedAt: 0, nome: id, data: d, ...(m ? { materie: [m] } : {}) }) : Stato.elimina(id); }"
# n carte: stabilità diverse, date oltre l'esame, viste l'ultima volta prima dei giorni finali; `verso` = ordine in cui entrano nell'archivio
CARTE = """([n, verso]) => { const l = [], mz = { id: 'mz-t', type: 'mazzo', updatedAt: 1, nome: 'Biologia' }; Stato.rec.set(mz.id, mz);
  for (let i = 0; i < n; i++) l.push([{ id: 'ca-' + i, type: 'carta', updatedAt: 1, mazzo: 'mz-t', f: 'f' + i, r: 'r', tipo: 'base' }, { id: 'mem-cr-ca-' + i, type: 'memoria', updatedAt: 1, er: 'carta:ca-' + i, d: 5, s: 20 + (i * 37) % 180, due: ymd(piuGiorni(daYmd('2027-01-11'), 1 + (i * 13) % 120)), ultimo: '2026-12-' + pad2(10 + i % 15), n: 2, lapsi: 0, log: [] }]);
  for (const [c, m] of verso < 0 ? l.reverse() : l) { Stato.rec.set(m.id, m); Stato.rec.set(c.id, c); } Stato.salva({ id: 'mat-ZZ', type: 'materia', updatedAt: 0, codice: 'ZZ', nome: 'z' }); }"""
CODA = "() => Carte.coda().filter(v => Carte.mem(v)).map(v => v.c.id).sort()"
FAI = "ids => { for (const v of Carte.voci()) if (ids.includes(v.c.id)) Carte.valuta(v, 3); }"
FOTO = "() => JSON.stringify([...Stato.rec.values()].filter(r => /^(mem-|ca-|sq-|pk-|sp-)/.test(r.id)).sort((a, b) => a.id < b.id ? -1 : 1))"

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(ruolo='ospite', ora='2027-01-01'):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
        pg.clock.install(time=ora + 'T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', ruolo)); pg.wait_for_selector('.tabbar'); pg.evaluate(MAT); return ctx, pg
    def giorno(pg, g): pg.clock.set_fixed_time(g + 'T09:00:00+01:00')

    # ---------- quante al giorno ----------
    for n in (100, 300, 1000):
        ctx, pg = pagina(); pg.evaluate(CARTE, [n, 1]); pg.evaluate(ESAME, ['es', '2027-01-11', '']); c2, p2 = pagina(); p2.evaluate(CARTE, [n, -1]); p2.evaluate(ESAME, ['es', '2027-01-11', '']); conto, viste, uguali, deboli, ferme = {}, [], True, True, True
        for g in GG:
            giorno(pg, g); giorno(p2, g); f0 = pg.evaluate(FOTO); l = pg.evaluate(CODA); uguali &= l == p2.evaluate(CODA) == pg.evaluate(CODA); ferme &= pg.evaluate(FOTO) == f0; conto[g] = len(l)
            if l:
                r = pg.evaluate("ids => { const s = new Set(ids), v = Carte.voci().filter(x => Carte.mem(x).ultimo < '2027-01-04' && Carte.mem(x).due >= '2027-01-11').map(x => [s.has(x.c.id), Fsrs.recuperabilita((daYmd('2027-01-11') - daYmd(Carte.mem(x).ultimo)) / 864e5, Carte.mem(x).s)]); return [Math.max(...v.filter(x => x[0]).map(x => x[1])), Math.min(1, ...v.filter(x => !x[0]).map(x => x[1]))]; }", l); deboli &= r[0] <= r[1] + 1e-9
                pg.evaluate(FAI, l); p2.evaluate(FAI, l); viste += [x for x in l if x not in viste or g not in FIN]
            if g == '2027-01-10': break
        fin = [conto[g] for g in FIN]; ok(sum(conto[g] for g in GG[:3]) == 0 and max(fin) - min(fin) <= 1 + n // 100 and len(set(viste)) == n, '%d carte: %s al giorno, ognuna rivista prima dell’esame (%d), niente prima del 4' % (n, fin, len(set(viste))))
        ok(uguali and ferme and deboli, '%d carte: stesso elenco su due dispositivi e rileggendo; nessun record cambia; le più deboli prima' % n); ctx.close(); c2.close()

    ctx, pg = pagina(); pg.evaluate(CARTE, [70, 1]); pg.evaluate(ESAME, ['es', '2027-01-11', '']); giorno(pg, '2027-01-11'); a = len(pg.evaluate(CODA)); giorno(pg, '2027-01-08'); b = len(pg.evaluate(CODA)); ok(a == 0 and b == 24, 'il giorno dell’esame niente (%d); arrivati a 3 giorni senza averne fatta nessuna, 70 si dividono in 3 (%d)' % (a, b))
    l = pg.evaluate(CODA); pg.evaluate(FAI, l[:10]); ok(pg.evaluate(CODA) == l[10:], 'fatte 10 di 24: restano le altre 14, la quota di oggi non cresce')
    pg.evaluate(ESAME, ['es', '2027-02-20', '']); x = len(pg.evaluate("() => Carte.coda().filter(v => Carte.mem(v).due > ymd(new Date()))")); pg.evaluate(ESAME, ['es', None, '']); y = len(pg.evaluate("() => Carte.coda().filter(v => Carte.mem(v).due > ymd(new Date()))")); ok(x == y == 0, 'esame spostato avanti o tolto: tutto come prima'); ctx.close()

    # ---------- materie: domande di quiz creati, una per materia ----------
    QUIZ = """() => { for (const [m, k] of [['BIO', 'b'], ['CHI', 'c']]) { const id = 'qc-' + k; Stato.rec.set(id, { id, type: 'qcreato', updatedAt: 1, titolo: 'q', materia: m, creato: '2026-12-01T08:00:00Z', domande: [{ id: id + '-1', sk: id, t: 'fill', lv: 'Completamento', q: 'a', a: ['1'], show: '1', e: 'b' }] });
      Stato.salva({ id: 'sq-' + id + '-1', type: 'statq', updatedAt: 0, sk: id, n: 1, ok: 1, esito: true, ultima: '2026-12-20', neuro: { iv: 60, ease: 2.5, reps: 2, d: 5, s: 40, ultimo: '2026-12-20', due: '2027-03-01' } }); } }"""
    DOM = "() => QuizRifare.dovute().map(s => s.sk).sort()"
    ctx, pg = pagina(); pg.evaluate(QUIZ); giorno(pg, '2027-01-10'); v = [pg.evaluate(DOM)]; pg.evaluate(ESAME, ['es', '2027-01-11', 'BIO']); v.append(pg.evaluate(DOM)); pg.evaluate(ESAME, ['es', '2027-01-11', '']); v.append(pg.evaluate(DOM)); ok(v == [[], ['qc-b'], ['qc-b', 'qc-c']], 'domande dei quiz: senza esame niente, con l’esame di Biologia solo quelle, con uno senza materia tutte (%s)' % v)
    pg.evaluate(ESAME, ['es', '2027-01-11', 'BIO']); pg.evaluate(ESAME, ['es2', '2027-01-14', 'BIO']); giorno(pg, '2027-01-10'); a = pg.evaluate(DOM); giorno(pg, '2027-01-11'); b = pg.evaluate(DOM); giorno(pg, '2027-01-13'); c = pg.evaluate(DOM); ok([a, b, c] == [['qc-b'], [], ['qc-b']], 'due esami di Biologia, 11 e 14: prima del primo, non il giorno dell’esame, poi prima del secondo (%s)' % [a, b, c]); ctx.close()

    # ---------- banca: sotto-step, concetti, «A memoria», appunti ----------
    ctx, pg = pagina('owner', '2026-12-28'); pg.wait_for_function("() => Studio.pkStep().length >= 3 && Studio.pkPiani().length >= 2")
    k = pg.evaluate("""() => { for (const e of Stato.tutti('esame')) Stato.elimina(e.id); for (const p of Studio.pkPiani()) Studio.nascondiPiano(p.id, true); const s = tutteLeSchede().find(x => x.s.tipo === 'P'), k = s.sub.k, b = { type: 'memoria', updatedAt: 0, d: 5, s: 60, due: '2027-04-05', ultimo: '2026-12-23', n: 2, lapsi: 0, log: [['2026-12-13', 4], ['2026-12-23', 4]] };
      Stato.salva({ ...b, id: 'mem-sub-' + k, er: 'sub:' + k }); Stato.salva({ ...b, id: 'mem-pag-' + s.s.id, er: 'pag:' + s.s.id }); Stato.salva({ ...b, id: 'mem-con-x', er: 'con:x', sk: s.s.id, etichetta: 'Enzimi', chiave: 'enzimi' });
      Stato.salva({ id: 'ap-1', type: 'appunto', updatedAt: 0, titolo: 'Enzimi', testo: 'Che cosa fa un enzima?', creato: '2026-12-10', sub: k }); const z = Appunti.sezioni(Stato.prendi('ap-1'))[0]; Stato.salva({ ...b, id: 'mem-ap-1-' + z.id, er: 'appunto:ap-1:' + z.id }); return k; }""")
    TIPI = "k => [...new Set(CodaRipasso.dovuti(ymd(new Date()), true).filter(e => e.k === k).map(e => e.sorgente))].sort()"
    giorno(pg, '2027-01-10'); a = pg.evaluate(TIPI, k); pg.evaluate("([k]) => Stato.salva({ id: 'es', type: 'esame', updatedAt: 0, nome: 'x', data: '2027-01-11' })", [k]); b = pg.evaluate(TIPI, k); ok(a == [] and b == ['appunti', 'concetti', 'pagine', 'step'], 'banca: senza esame niente; il 10 tornano sotto-step, concetti, «A memoria» e appunti (%s)' % b); ctx.close()

    # ---------- con un piano ----------
    r = {}
    for tag, nome in ((0, 'nessun taglio'), (5, 'Senza ripassi'), (6, 'I più importanti'), (7, 'Compresso')):
        ctx, pg = pagina(ora='2026-12-14'); pg.evaluate(CREA, ['BIO', 'Biologia', 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 2, 'livelloIntensita': 1}, 'ai-r1']); giorno(pg, '2026-12-23')
        pg.evaluate("""async t => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of P().giorni.flatMap(g => g.voci)) if (['U1', 'U2'].includes(v.uid) && !v.isRipassoFSRS) Studio.segna('step-' + v.k, { fatta: true, data: '2026-12-23' });
          for (const u of ['U1', 'U2']) { const mz = creaMazzoPiano('ai-r1', u, u); Stato.salva({ id: 'ca-' + u, type: 'carta', updatedAt: 0, mazzo: mz, f: 'f' + u, r: 'r', tipo: 'base' }); Stato.salva({ id: 'mem-cr-ca-' + u, type: 'memoria', updatedAt: 0, er: 'carta:ca-' + u, d: 5, s: 80, due: '2027-03-01', ultimo: '2026-12-23', n: 2, lapsi: 0, log: [] }); }
          const p = P(), x = await AdattaPiano.prepara(p, { ...p.vincoliAI, gradino: t || 1, oreFisse: t > 1 || undefined }); PianiAI.salvaPiano(x.n);
          for (const u of ['U1', 'U2']) { const v = P().giorni.flatMap(g => g.voci).filter(v => v.uid === u && v.isRipassoFSRS && !Studio.stepFatto(v.k, P())).pop(); if (v) Studio.sposta(v.k, '2027-01-06', 'ai-r1'); } }""", tag)
        piano = pg.evaluate("() => [...new Set(Studio.pkPiani().find(p => p.id === 'ai-r1').giorni.flatMap(g => g.voci.filter(v => v.isRipassoFSRS && ['U1', 'U2'].includes(v.uid) && Studio.dataVoce(v, g, 'ai-r1') >= '2027-01-04').map(v => v.uid)))].sort()"); f0 = pg.evaluate(FOTO); giorno(pg, '2027-01-10'); r[nome] = [piano, pg.evaluate(CODA)]; ok(pg.evaluate(FOTO) == f0, 'piano con «%s»: resta com’è' % nome); ctx.close()
    ok(r['nessun taglio'] == [['U1', 'U2'], ['ca-U1', 'ca-U2']], 'argomenti col ripasso unico: il 10 tornano anche le loro carte (%s)' % r['nessun taglio'])
    ok(all(r[x] == [[], ['ca-U1', 'ca-U2']] for x in ('Senza ripassi', 'I più importanti', 'Compresso')), 'con i tagli senza ripassi le carte tornano fra i ripassi (%s)' % r)
    # ---------- ripasso unico (scelta dell'utente, 24/12): le carte dell'argomento solo negli ultimi 3 giorni, in parti uguali; con 2 ripassi (sotto il 60%) non raddoppiano ----------
    for cod, nome, tante in (('BIO', 'Biologia', 9), ('HIS', 'Modern History', 9), ('BIO', 'Biologia', 100)):
        ctx, pg = pagina(ora='2026-12-14'); pg.evaluate(CREA, [cod, nome, 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 4, 'livelloIntensita': 2, 'personalizzata': True}, 'ai-r1']); giorno(pg, '2026-12-23')
        pg.evaluate("""async n => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of P().giorni.flatMap(g => g.voci)) if (['U1', 'U2'].includes(v.uid) && !v.isRipassoFSRS) Studio.segna('step-' + v.k, { fatta: true, data: '2026-12-23' });
          for (const u of ['U1', 'U2']) { const mz = creaMazzoPiano('ai-r1', u, u); Stato.salva({ ...Stato.prendi(mz), id: 'mz-s' + u, updatedAt: 0, nome: 's', padre: mz }); for (let i = 0; i < n; i++) { const id = 'ca-' + u + '-' + i; Stato.salva({ id, type: 'carta', updatedAt: 0, mazzo: i % 3 ? mz : 'mz-s' + u, f: id, r: 'r', tipo: 'base' }, true); Stato.salva({ id: 'mem-cr-' + id, type: 'memoria', updatedAt: 0, er: 'carta:' + id, d: 5, s: 60 + i, due: '2027-03-01', ultimo: '2026-12-23', n: 2, lapsi: 0, log: [] }, true); } }
          quiz('U2', 6, 6); await AdattaPiano.ricalcola(P()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); }""", tante)
        rip = pg.evaluate("() => ['U1', 'U2'].map(u => Studio.pkPiani().find(p => p.id === 'ai-r1').giorni.flatMap(g => g.voci.filter(v => v.uid === u && v.isRipassoFSRS && !Studio.stepFatto(v.k)).map(() => g.data)))"); conto, u2 = {}, 0
        for g in GG[3:11]:
            giorno(pg, g)
            if g == '2027-01-05' and tante == 9: pg.evaluate("() => { for (const v of Carte.diArgomento([mazzoPiano('ai-r1', 'U1')]).slice(0, 3)) Carte.valuta(v, 3); }")   # tre viste nel ripasso unico: tornano anche loro
            l = pg.evaluate(CODA); u2 += len([x for x in l if '-U2-' in x]); conto[g[8:]] = len([x for x in l if '-U1-' in x]); pg.evaluate(FAI, l)
        att = [conto[x] for x in ('08', '09', '10')]
        ok(rip == [['2027-01-05'], ['2027-01-05', '2027-01-07']] and sum(att) == tante and max(att) - min(att) <= 1 and sum(conto.values()) == tante, '%s, %d carte: ripasso unico il 5, carte solo l’8, 9 e 10 in parti uguali (%s, piano %s)' % (nome, tante, conto, rip))
        ok(u2 == 0, '%s, %d carte: con due ripassi non raddoppiano, nemmeno nel sotto-mazzo (%d)' % (nome, tante, u2)); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
