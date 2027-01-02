"""24/12/2026 (N29): le flashcard di un argomento finito scadono oltre l'esame. Dopo «Ricalcola» l'argomento restava senza nessun ripasso; ora ne ha almeno uno prima dell'esame. Lo stesso per il de-load, che ricalcola da solo. Dati inventati, servizi spenti.
Uso: python3 test/piano_carte_lontane.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, chiudi_rete, ruolo_url, attendi_async
from comune_ricalcola import ricalcoli_finiti, CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
PROVA = """async due => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1');
  for (const v of P().giorni.flatMap(g => g.voci)) if (v.uid === 'U1' && !v.isRipassoFSRS) Studio.segna('step-' + v.k, { fatta: true, data: '2026-12-23' });
  if (due) { const mz = creaMazzoPiano('ai-r1', 'U1', 'U1'); Stato.salva({ id: 'ca-1', type: 'carta', updatedAt: 0, mazzo: mz, f: 'f', r: 'r', tipo: 'base' });
    Stato.salva({ id: 'mem-cr-ca-1', type: 'memoria', updatedAt: 0, er: 'carta:ca-1', d: 5, s: 80, due, ultimo: '2026-12-23', n: 2, lapsi: 0, log: [] }); }
  await AdattaPiano.ricalcola(P()); return P().giorni.flatMap(g => g.voci.filter(v => v.uid === 'U1' && v.isRipassoFSRS && !Studio.stepFatto(v.k, P())).map(() => g.data)); }"""
with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina():
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
        pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        return ctx, pg
    for cod, nome in (('BIO', 'Biologia'), ('HIS', 'Modern History')):
        for liv, ore, pers in ((1, 2, 0), (2, 4, 0), (3, 6, 0), (2, 4, 1), (3, 10, 1)):
            r = {}; tit = '%s, %s' % (nome, 'Personalizzata %d h' % ore if pers else 'livello %d' % liv)
            for due in (None, '2027-01-05', '2027-01-10', '2027-01-11', '2027-01-12', '2027-03-01'):
                ctx, pg = pagina()
                pg.evaluate(CREA, [cod, nome, 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': ore, 'livelloIntensita': liv, **({'personalizzata': True} if pers else {})}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-23T09:00:00+01:00')
                r[due] = pg.evaluate(PROVA, due); ctx.close()
            ok(all(r.values()) and all(d < '2027-01-11' for l in r.values() for d in l), '%s: ripassi prima dell’esame con ogni scadenza %s' % (tit, [len(l) for l in r.values()]))
            ok(all(r[d] and r[d][0] >= '2027-01-05' for d in ('2027-01-11', '2027-01-12', '2027-03-01')), '%s: carte oltre l’esame, il ripasso cade nell’ultima settimana' % tit)
    # sotto-mazzi (anche di secondo grado): il piano legge la scadenza più vicina, ovunque sia la carta
    SOTTO = """([liv, due]) => { let padre = creaMazzoPiano('ai-r1', 'U1', 'U1'); const z = Stato.prendi(padre); for (let i = 0; i < liv; i++) { Stato.salva({ ...z, id: 'mz-s' + i, updatedAt: 0, nome: 's' + i, padre }); padre = 'mz-s' + i; }
      Stato.salva({ id: 'ca-s', type: 'carta', updatedAt: 0, mazzo: padre, f: 'f', r: 'r', tipo: 'base' }); Stato.salva({ id: 'mem-cr-ca-s', type: 'memoria', updatedAt: 0, er: 'carta:ca-s', d: 5, s: 5, due, ultimo: '2026-12-23', n: 2, lapsi: 0, log: [] }); }"""
    for giu, principale, sotto, atteso in ((1, '2027-03-01', '2026-12-29', '2026-12-29'), (2, '2027-03-01', '2026-12-29', '2026-12-29'), (1, '2026-12-29', '2027-03-01', '2026-12-29'), (1, '2027-03-01', '2027-04-01', '2027-01-05')):
        ctx, pg = pagina(); pg.evaluate(CREA, ['BIO', 'Biologia', 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 4, 'livelloIntensita': 2, 'personalizzata': True}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-23T09:00:00+01:00')
        pg.evaluate(SOTTO, [giu, sotto]); l = pg.evaluate(PROVA, principale); ctx.close()
        ok(l and l[0] == atteso, 'mazzo al %s, sotto-mazzo di grado %d al %s: il primo ripasso è il %s %s' % (principale, giu, sotto, atteso, l))
    # scelta dell'utente (24/12): carte tutte oltre l'esame = un solo ripasso; sotto il 60% di risposte giuste due, con ogni taglio; mai in un giorno senza ore; con più piani uguale
    BASE_P = {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 4, 'livelloIntensita': 2, 'personalizzata': True}; LAV = [{'giornoSettimana': g, 'oraInizio': '08:00', 'oraFine': '21:00'} for g in (1, 2, 3, 4, 5)]
    LEGGI = "id => { const p = Studio.pkPiani().find(p => p.id === id); return p.giorni.flatMap(g => g.voci.filter(v => v.uid === 'U1' && v.isRipassoFSRS && !Studio.stepFatto(v.k, p)).map(() => g.data)); }"
    for tit, opz, due, debole, altri, atteso in (
            ('nessun taglio', {}, '2027-03-01', 0, 0, 1), ('sotto il 60%', {}, '2027-03-01', 1, 0, 2), ('sotto il 60%, senza ripassi', {'gradino': 5, 'oreFisse': True}, '2027-03-01', 1, 0, 2),
            ('sotto il 60%, compresso', {'gradino': 7, 'oreFisse': True}, '2027-03-01', 1, 0, 2), ('niente ore nel fine settimana, carta alla domenica prima', {'finestreSettimanali': LAV}, '2027-01-10', 0, 0, 1),
            ('niente ore nel fine settimana, carta al sabato', {'finestreSettimanali': LAV}, '2027-01-09', 0, 0, 1), ('niente ore nel fine settimana, carte oltre l’esame', {'finestreSettimanali': LAV}, '2027-03-01', 0, 0, 1),
            ('due piani', {}, '2027-03-01', 0, 1, 1), ('carta prima dell’esame: strada normale', {}, '2027-01-04', 0, 0, 2)):
        ctx, pg = pagina(); pg.evaluate(CREA, ['BIO', 'Biologia', 16, 28, {**BASE_P, **opz, 'gradino': 1, 'oreFisse': None}, 'ai-r1'])
        if altri: pg.evaluate(CREA, ['HIS', 'Modern History', 8, 40, {**BASE_P, 'dataTarget': '2027-01-23'}, 'ai-r2'])
        pg.clock.set_fixed_time('2026-12-23T09:00:00+01:00')
        if debole: pg.evaluate("() => quiz('U1', 6, 6)")   # 3 giuste su 6
        l = pg.evaluate(PROVA, due)
        if opz.get('oreFisse'): pg.evaluate("async o => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), x = await AdattaPiano.prepara(p, { ...p.vincoliAI, ...o }); PianiAI.salvaPiano(x.n); }", opz); l = pg.evaluate(LEGGI, 'ai-r1')
        ctx.close(); ok(len(l) == atteso and l[-1] < '2027-01-11' and ('finestreSettimanali' not in opz or l[0] <= '2027-01-08'), '%s: %d ripassi %s' % (tit, atteso, l))
    # «ricordato bene» (scelta dell'utente): carte viste tutte oltre l'esame E almeno l'80% delle carte dell'argomento viste, sotto-mazzi compresi. Sotto, la strada di prima: 2 o più ripassi
    MISTE = """async l => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of P().giorni.flatMap(g => g.voci)) if (v.uid === 'U1' && !v.isRipassoFSRS) Studio.segna('step-' + v.k, { fatta: true, data: '2026-12-23' });
      const mz = creaMazzoPiano('ai-r1', 'U1', 'U1'), z = Stato.prendi(mz); for (const [n, g] of [['s1', mz], ['s2', 'mz-s1']]) if (l.some(x => x[0] >= +n[1])) Stato.salva({ ...z, id: 'mz-' + n, updatedAt: 0, nome: n, padre: g }); let i = 0;
      for (const [grado, quante, due, via] of l) for (let q = 0; q < quante; q++) { const id = 'ca-m' + i++; Stato.salva({ id, type: 'carta', updatedAt: 0, mazzo: grado ? 'mz-s' + grado : mz, f: id, r: 'r', tipo: 'base' }); if (due) Stato.salva({ id: 'mem-cr-' + id, type: 'memoria', updatedAt: 0, er: 'carta:' + id, d: 5, s: 80, due, ultimo: '2026-12-23', n: 2, lapsi: 0, log: [] }); if (via) Stato.elimina(id); }
      await AdattaPiano.ricalcola(P()); return P().giorni.flatMap(g => g.voci.filter(v => v.uid === 'U1' && v.isRipassoFSRS && !Studio.stepFatto(v.k, P())).map(() => g.data)); }"""
    L_, NO = '2027-03-01', None   # [grado del sotto-mazzo, quante, scadenza o mai viste, eliminate]
    for tit, carte, atteso in (
            ('1 vista su 10 (caso di D)', [[0, 1, L_], [0, 9, NO]], 2), ('7 su 10', [[0, 7, L_], [0, 3, NO]], 2), ('8 su 10', [[0, 8, L_], [0, 2, NO]], 1), ('10 su 10', [[0, 10, L_]], 1),
            ('una carta sola, vista', [[0, 1, L_]], 1), ('1 vista su 2', [[0, 1, L_], [0, 1, NO]], 2), ('2 su 2', [[0, 2, L_]], 1), ('8 viste, 5 mai viste ma eliminate', [[0, 8, L_], [0, 5, NO, 1]], 1),
            ('4 viste nel mazzo, 6 mai viste nel sotto-mazzo', [[0, 4, L_], [1, 6, NO]], 2), ('4 nel mazzo e 5 nel sotto-mazzo viste, 1 no', [[0, 4, L_], [1, 5, L_], [1, 1, NO]], 1),
            ('carte solo nel sotto-mazzo, oltre l’esame', [[1, 5, L_]], 1), ('carte solo nel sotto-mazzo di secondo grado, oltre l’esame', [[2, 5, L_]], 1), ('carte solo nel sotto-mazzo, al 4/01', [[1, 5, '2027-01-04']], ['2027-01-04', '2027-01-06']),
            ('carte solo nel sotto-mazzo, mai viste', [[1, 5, NO]], 4)):
        for cod, nome in (('BIO', 'Biologia'), ('HIS', 'Modern History')):
            ctx, pg = pagina(); pg.evaluate(CREA, [cod, nome, 16, 28, {**BASE_P}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-23T09:00:00+01:00'); l = pg.evaluate(MISTE, carte); ctx.close()
            ok(l == atteso if isinstance(atteso, list) else len(l) == atteso and l[-1] < '2027-01-11', '%s, %s: ripassi %s %s' % (nome, tit, atteso, l))
    # il de-load parte da solo dopo gli errori (rilevatore vero, nessun tasto premuto) e ricalcola: anche lì i ripassi restano
    ERRORI = """() => { Drive.primaFatta = true; const id = 'qc-er'; Stato.salva({ id, type: 'qcreato', updatedAt: 0, titolo: 'q', materia: 'BIO', creato: '2026-12-01T08:00:00Z', domande: [1, 2, 3, 4, 5, 6].map(i => ({ id: id + '-' + i, sk: id, t: 'fill', lv: 'Completamento', q: 'a' + i, a: ['1'], show: '1', e: 'b' })) });
      for (let i = 1; i <= 6; i++) Stato.salva({ id: 'sq-' + id + '-' + i, type: 'statq', updatedAt: 0, sk: id, n: 6, ok: 5, esito: false, ultima: '2026-12-23', confidenceLog: [1, 2, 3, 4, 5].map(() => ({ ts: '2026-12-10T10:00:00Z', corretto: true, livelloCertezza: 2 })).concat([{ ts: '2026-12-23T07:00:00Z', corretto: false, livelloCertezza: 2 }]) });
      PianiAI.controllaFatica(); }"""
    for liv, ore, pers in ((2, 4, 0), (3, 6, 0), (2, 4, 1), (3, 6, 1)):
        ctx, pg = pagina(); pg.evaluate(CREA, ['BIO', 'Biologia', 16, 28, {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': ore, 'livelloIntensita': liv, **({'personalizzata': True} if pers else {})}, 'ai-r1']); pg.clock.set_fixed_time('2026-12-23T09:00:00+01:00')
        pg.evaluate(PROVA.replace('await AdattaPiano.ricalcola(P());', ''), '2027-03-01'); TUTTO = "() => JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-r1'))"; ricalcoli_finiti(pg); prima = pg.evaluate(TUTTO); pg.evaluate(ERRORI)
        if pers:   # N185 (03/01): con le ore scelte a mano il de-load non parte più, quindi i ripassi restano tutti
            pg.wait_for_selector('.avviso:has-text("forse serve una pausa")'); ricalcoli_finiti(pg); ok(pg.evaluate(TUTTO) == prima, 'molti errori, Personalizzata %d h: avvisa e il piano, ripassi compresi, resta identico' % ore); ctx.close(); continue
        attendi_async(pg, "async () => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); return !!(p.deload && p.deload.attivo); }", timeout=15000)
        l = pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); return p.giorni.flatMap(g => g.voci.filter(v => v.uid === 'U1' && v.isRipassoFSRS && g.data >= p.deload.fino).map(() => g.data)); }"); ctx.close()
        ok(len(l) == 1 and '2027-01-05' <= l[0] < '2027-01-11', 'de-load da solo, livello %d, %d h: dopo le 48 h resta un ripasso %s' % (liv, ore, l))
    br.close()
srv.shutdown()
print('ERRORI: ' + '; '.join(err) if err else '\nTUTTO OK'); raise SystemExit(bool(err))
