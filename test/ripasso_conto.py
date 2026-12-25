"""24/12/2026 (N38 e N33): il ripasso conta tutte le carte dell'argomento e dice i minuti veri. Dati inventati, servizi spenti.
- N38, piano eliminato tenendo le carte e rifatto: i mazzi dell'argomento sono due. Scadenza più vicina dei due, viste e totali sommati, stesso piano qualunque sia l'ordine;
  «Flashcard» apre le carte di tutti e due; le carte del mazzo di prima non raddoppiano nei 7 giorni finali se il piano le ripassa già due volte;
  25/12: anche la voce «Dip» del piano e «Argomenti andati male» dopo l'esame, col piano di prima eliminato dal suo dialogo; carte e mazzi restano identici;
- N33, riquadro «Ripassa» di Oggi (struttura nuova): minuti di tutte le carte, non i 15 di una sessione, e quanti sono in più delle ore del piano; due righe a 360 px; senza piani, o a esame passato, come prima;
- limite di 150 ripassi al giorno: vale per le scadute; quelle di turno prima dell'esame entrano tutte.
Uso: python3 test/ripasso_conto.py"""
import os
from playwright.sync_api import sync_playwright
from comune import attesa, servi, chiudi_rete, ruolo_url
from comune_ricalcola import CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist')); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
OPZ = {'dataTarget': '2027-01-11', 'gradino': 1, 'maxOreGiorno': 4, 'livelloIntensita': 2, 'personalizzata': True}
# U1 studiato il 23/12; 5 carte nel mazzo del piano di prima e 5 in quello nuovo, con la loro scadenza (null = mai viste); poi il piano di prima si elimina e si ricalcola
DUE = """async ([prima, dopo]) => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of P().giorni.flatMap(g => g.voci)) if (v.uid === 'U1' && !v.isRipassoFSRS) Studio.segna('step-' + v.k, { fatta: true, data: '2026-12-23' });
  const metti = (pid, k, due) => { const mz = creaMazzoPiano(pid, 'U1', P().unita[0].titolo); for (let i = 0; i < 5; i++) { const id = 'ca-' + k + i; Stato.salva({ id, type: 'carta', updatedAt: 0, mazzo: mz, f: id, r: 'r', tipo: 'base' }, true);
    if (due) Stato.salva({ id: 'mem-cr-' + id, type: 'memoria', updatedAt: 0, er: 'carta:' + id, d: 5, s: 80, due, ultimo: '2026-12-22', n: 2, lapsi: 0, log: [] }, true); } };
  metti('ai-old', 'v', prima); metti('ai-r1', 'n', dopo); Stato.elimina('pk-ai-old'); const m = (await AdattaPiano.svolto(P())).mat.filter(x => x.t === 'carte' && x.due).map(x => [x.due, x.q]); await AdattaPiano.ricalcola(P()); document.querySelectorAll('dialog[open]').forEach(d => d.close());
  const rip = P().giorni.flatMap(g => g.voci.filter(v => v.uid === 'U1' && v.isRipassoFSRS && !Studio.stepFatto(v.k)).map(v => [g, v])); const [g, v] = rip[0]; window.__f = () => MenuLungo.voce(v, P(), g).find(x => x.t === 'Flashcard').f(); return { m, rip: rip.map(x => x[0].data) }; }"""
SPARSE = """([n, due, ultimo, pre]) => { const mz = { id: 'mz-' + pre, type: 'mazzo', updatedAt: 1, nome: 'Carte ' + pre }; Stato.rec.set(mz.id, mz); for (let i = 0; i < n; i++) { const id = 'ca-' + pre + i; Stato.rec.set(id, { id, type: 'carta', updatedAt: 1, mazzo: mz.id, f: id, r: 'r', tipo: 'base' });
  Stato.rec.set('mem-cr-' + id, { id: 'mem-cr-' + id, type: 'memoria', updatedAt: 1, er: 'carta:' + id, d: 5, s: 30 + i % 50, due, ultimo, n: 2, lapsi: 0, log: [] }); } Stato.salva({ id: 'mat-ZZ', type: 'materia', updatedAt: 0, codice: 'ZZ', nome: 'z' }); }"""
RIGA = """() => { vai('oggi'); const s = document.querySelector('.ripassa'); if (!s) return null; const d = s.querySelector('.tenue'), r = document.createRange(); r.selectNodeContents(d); return [d.textContent, new Set([...r.getClientRects()].map(x => Math.round(x.top))).size, document.documentElement.scrollWidth <= innerWidth]; }"""
with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina(ora, cod='', nome='', piani=(), scala=1):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror ' + str(e)))
        pg.clock.install(time='2026-12-14T09:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate("s => { Stato.salva({ ...imp(), modoCarte: 'gira', scala: s, strutturaNuova: true }); applicaTema(); }", scala)
        if cod: pg.evaluate("([c, n]) => Stato.salva({ id: 'mat-' + c, type: 'materia', updatedAt: 0, codice: c, nome: n }, true)", [cod, nome])
        for p in piani: pg.evaluate(CREA, [cod, nome, 16, 28, OPZ, p])
        pg.clock.set_fixed_time(ora + 'T09:00:00+01:00'); return ctx, pg

    # ---------- N38: due mazzi dello stesso argomento ----------
    for cod, nome in (('BIO', 'Biologia'), ('HIS', 'Modern History')):
        r = {}
        for k, date in {'vicina prima': ['2026-12-29', '2027-03-01'], 'vicina dopo': ['2027-03-01', '2026-12-29'], 'prima mai viste': [None, '2027-03-01'], 'dopo mai viste': ['2027-03-01', None], 'tutte lontane': ['2027-03-01', '2027-03-01']}.items():
            ctx, pg = pagina('2026-12-23', cod, nome, ('ai-old', 'ai-r1')); r[k] = pg.evaluate(DUE, date); pg.evaluate("() => __f()"); pg.locator('.carta .fronte').wait_for(timeout=5000); viste = set()
            while len(viste) < 12 and pg.locator('.carta .fronte').count():
                viste.add(pg.locator('.carta .fronte').inner_text().strip()); pg.locator('.carte-mostra').click(); pg.locator('.voto-3').click()
            r[k]['viste'] = len(viste); ctx.close()
        ok(all(x['viste'] == 10 for x in r.values()), '%s: «Flashcard» apre le 10 carte dei due mazzi (%s)' % (nome, [x['viste'] for x in r.values()]))
        ok(r['vicina prima']['m'] == r['vicina dopo']['m'] == [['2026-12-29', 1]] and r['vicina prima']['rip'] == r['vicina dopo']['rip'], '%s: vale la scadenza più vicina, in qualunque mazzo sia (%s, ripassi %s)' % (nome, r['vicina prima']['m'], r['vicina prima']['rip']))
        ok(r['prima mai viste']['m'] == r['dopo mai viste']['m'] == [['2027-03-01', .5]] and r['prima mai viste']['rip'] == r['dopo mai viste']['rip'], '%s: metà delle carte mai viste, quota 0,5 (%s, ripassi %s)' % (nome, r['prima mai viste']['m'], r['prima mai viste']['rip']))
        ok(r['tutte lontane']['m'] == [['2027-03-01', 1]] and len(r['tutte lontane']['rip']) == 1 and len(r['prima mai viste']['rip']) > 1, '%s: un solo ripasso solo se tutte le carte dei due mazzi sono viste e lontane (%s)' % (nome, r['tutte lontane']['rip']))
    ctx, pg = pagina('2026-12-23', 'BIO', 'Biologia', ('ai-old', 'ai-r1')); pg.evaluate("() => { const f = window.quiz; for (const u of ['U1']) f(u, 6, 6); }"); r = pg.evaluate(DUE, ['2027-03-01', '2027-03-01']); n = {}
    for g in range(4, 11): pg.clock.set_fixed_time('2027-01-%02dT09:00:00+01:00' % g); n[g] = pg.evaluate("() => Carte.coda().filter(v => /^ca-[vn]/.test(v.c.id) && Carte.mem(v)).length")
    ok(len(r['rip']) == 2 and not any(n.values()), 'due ripassi nel piano: le carte dei due mazzi non raddoppiano nei giorni finali (%s, %s)' % (r['rip'], n)); ctx.close()

    # ---------- N38 (25/12): anche «Dip» e «Argomenti andati male». Il piano di prima si elimina dal suo dialogo, tenendo le carte ----------
    for cod, nome in (('BIO', 'Biologia'), ('HIS', 'Modern History')):
        ctx, pg = pagina('2026-12-23', cod, nome)
        for q in ('ai-old', 'ai-r1'): pg.evaluate(CREA, [cod, nome, 16, 19, {'gradino': 1}, q])   # 6 ore al giorno: ha le voci «Dip»
        pg.evaluate("""() => { const T = Studio.pkPiani().find(p => p.id === 'ai-r1').unita; for (const pid of ['ai-old', 'ai-r1']) for (const u of T) { const mz = creaMazzoPiano(pid, u.uid, u.titolo); for (let i = 0; i < 2; i++) Stato.salva({ id: ['ca', pid, u.uid, i].join('_'), type: 'carta', updatedAt: 0, mazzo: mz, f: [pid, u.uid, i].join(' '), r: 'r', tipo: 'base' }, true); } }""")
        carte0 = pg.evaluate("() => JSON.stringify([...Stato.rec.values()].filter(r => r.type === 'carta' || r.type === 'mazzo').sort((a, b) => a.id < b.id ? -1 : 1))")
        pg.evaluate("() => { vai('oggi'); vaiStudio('piano'); PianiAI.voci(Studio.pkPiani().find(p => p.id === 'ai-old')).find(x => x && /Elimina il piano/.test(x.testo)).azione(); }"); pg.get_by_role('button', name='Elimina il piano', exact=True).last.click(); pg.wait_for_function("() => !Studio.pkPiani().some(p => p.id === 'ai-old')")
        # «Dip»: un tocco sulla voce del giorno, in Studio › Piano
        d = pg.evaluate("""() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'), g = p.giorni.find(g => g.voci.some(v => /~DIP~/.test(v.k)) && g.voci.some(v => v.uid)); window.__coda = []; const a = avviaCarte; avviaCarte = (ids, t, o = {}) => { __coda.push([t, (o.coda || Carte.coda(ids, undefined, o.richiesta)).map(v => v.c.id), ids ? Carte.voci(ids).map(v => v.c.id) : []]); return a(ids, t, o); };
          return { data: g.data, uid: [...new Set(g.voci.map(v => v.uid).filter(Boolean))], k: g.voci.find(v => /~DIP~/.test(v.k)).t }; }""")
        pg.clock.set_fixed_time(d['data'] + 'T09:00:00+01:00'); pg.evaluate("() => { vai('altro'); vaiStudio('piano'); }"); b = pg.locator('button.voce-lista, button.voce-corpo', has_text='Dip post-prandiale').first
        b.click(); pg.locator('.carta .fronte').wait_for(timeout=5000); t, l, _ = pg.evaluate("() => __coda.pop()"); atteso = sorted('ca_%s_%s_%d' % (q, u, i) for q in ('ai-old', 'ai-r1') for u in d['uid'] for i in (0, 1))
        ok(t == 'Argomenti del giorno' and sorted(l) == atteso, '%s: «Dip» apre le carte dei due mazzi di ogni argomento del giorno (%d su %d)' % (nome, len(l), len(atteso))); pg.evaluate("() => document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove())")
        pg.evaluate("() => { carteDelGiorno('ai-r1', { voci: [] }); document.querySelectorAll('.visore, .foglio-sfondo, dialog').forEach(x => x.remove()); }"); t, _, l = pg.evaluate("() => __coda.pop()"); ok(t == 'Flashcard del piano' and len(l) == len(set(l)) == 64, '%s: senza argomenti quel giorno, le carte di tutto il piano, dei due mazzi, una volta sola (%d)' % (nome, len(l)))
        # «Argomenti andati male»: dal questionario del dopo esame
        pg.clock.set_fixed_time('2027-01-11T20:00:00+01:00'); pg.evaluate("async () => { await caricaChunk('esito.js', () => typeof Esito !== 'undefined'); Esito.apri(esamiTutti().find(e => e.pianoId === 'ai-r1')); }"); f = pg.locator('.foglio').last
        f.get_by_role('group', name='Quali argomenti sono usciti?').get_by_role('button', name=nome + ' 1', exact=True).click(); f.get_by_role('button', name='Male', exact=True).click(); pg.locator('.foglio-testa button.forte').last.click()
        x = pg.locator('dialog, .foglio').last; x.get_by_text('Vuoi riprendere l’argomento andato male?').wait_for(timeout=5000); detto = x.inner_text(); x.get_by_role('button', name='Ripassa adesso').click(); pg.locator('.carta .fronte').wait_for(timeout=5000); t, l, _ = pg.evaluate("() => __coda.pop()")
        ok(sorted(l) == sorted('ca_%s_U1_%d' % (q, i) for q in ('ai-old', 'ai-r1') for i in (0, 1)) and '4 flashcard' in detto, '%s: «Argomenti andati male» conta e apre le carte dei due mazzi (%s)' % (nome, l))
        ok(carte0 == pg.evaluate("() => JSON.stringify([...Stato.rec.values()].filter(r => r.type === 'carta' || r.type === 'mazzo').sort((a, b) => a.id < b.id ? -1 : 1))"), nome + ': carte e mazzi identici a prima'); ctx.close()

    # ---------- N33: la frase di Oggi ----------
    ctx, pg = pagina('2026-12-23'); pg.evaluate(SPARSE, [100, '2026-12-22', '2026-12-10', 'a']); a = pg.evaluate(RIGA); ok(a[0] == '100 carte · circa 20 min, prima il più a rischio', 'senza piani: minuti veri, nient’altro (%s)' % a); ctx.close()
    ctx, pg = pagina('2026-12-14', 'BIO', 'Biologia', ('ai-r1',)); pg.evaluate(SPARSE, [34, '2026-12-12', '2026-12-10', 'a']); a = pg.evaluate(RIGA); ok(a[0] == '34 carte · circa 7 min in più delle ore del piano, prima il più a rischio' and a[1] <= 2 and a[2], 'piano attivo senza ripassi oggi (%s)' % a)
    if os.environ.get('FOTO'): pg.locator('.ripassa').scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n33-solo.png'))
    pg.clock.set_fixed_time('2026-12-23T09:00:00+01:00')
    pg.evaluate("""async () => { const P = () => Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of P().giorni.flatMap(g => g.voci)) if (['U1', 'U2'].includes(v.uid) && !v.isRipassoFSRS) Studio.segna('step-' + v.k, { fatta: true, data: '2026-12-22' });
      await AdattaPiano.ricalcola(P()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); for (const u of ['U1', 'U2']) { const v = P().giorni.flatMap(g => g.voci).find(v => v.uid === u && v.isRipassoFSRS && !Studio.stepFatto(v.k)); Studio.sposta(v.k, '2026-12-23', 'ai-r1'); } }""")
    m = pg.evaluate("() => CodaRipasso.dovuti(undefined, true).filter(e => e.sorgente === 'piano').reduce((t, e) => t + e.min, 0)"); a = pg.evaluate(RIGA)
    ok(m and a[0] == '34 carte · 2 dal piano · circa %d min (7 in più delle ore del piano), prima il più a rischio' % (m + 7) and a[2], 'piano con 2 ripassi oggi (%s)' % a); ok(a[1] <= 2, 'la frase sta in due righe a 360 px (%d)' % a[1])
    if os.environ.get('FOTO'): pg.locator('.ripassa').scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(os.environ['FOTO'], 'n33-piano.png'))
    for g in ('11', '20'): pg.clock.set_fixed_time('2027-01-%sT09:00:00+01:00' % g); a = pg.evaluate(RIGA); ok('ore del piano' not in a[0], 'il %s gennaio (esame l’11) la frase non parla del piano (%s)' % (g, a[0]))
    ctx.close()

    # un piano senza «vincoliAI» (dati di prima, o da un'altra app): la schermata resta intera, in Oggi e in Studio › Ripassa. Si toglie dalla memoria: il salvataggio lo rimetterebbe
    for nome, nuova, vista in (('Oggi', True, "vai('oggi')"), ('Studio › Ripassa', False, "vaiStudio('carte')")):   # il riquadro sta in Oggi nella struttura nuova, in Studio nella classica
        ctx, pg = pagina('2026-12-14', 'HIS', 'Modern History', ('ai-r1',)); pg.evaluate(SPARSE, [34, '2026-12-12', '2026-12-10', 'a']); pg.evaluate("n => Stato.salva({ ...imp(), strutturaNuova: n })", nuova); pg.evaluate("v => { for (const r of Stato.rec.values()) if (r.contenuto?.origine === 'ai_neuro') delete r.contenuto.vincoliAI; (0, eval)(v); }", vista)
        ok(attesa(lambda: pg.locator('.ripassa', has_text='34 carte').first.wait_for(timeout=4000)), 'piano senza vincoli: %s mostra lo stesso il riquadro con le carte' % nome); ctx.close()

    # ---------- limite di 150 ----------
    ctx, pg = pagina('2027-01-10'); pg.evaluate(SPARSE, [200, '2027-01-09', '2026-12-10', 'a']); a = pg.evaluate("() => [Carte.coda().length, Carte.conta().ripasso]")
    pg.evaluate("() => Stato.salva({ id: 'es', type: 'esame', updatedAt: 0, nome: 'x', data: '2027-01-11' })"); pg.evaluate(SPARSE, [300, '2027-03-01', '2026-12-10', 'b']); b = pg.evaluate("() => { const l = Carte.coda().map(v => v.c.id); return [l.length, l.filter(x => /^ca-b/.test(x)).length, Carte.conta().ripasso]; }"); t = pg.evaluate(RIGA)
    ok(a == [150, 150] and b == [450, 300, 450], '200 scadute: 150 al giorno; il giorno prima dell’esame le 300 di turno entrano tutte (%s, %s)' % (a, b)); ok(t[0].startswith('450 carte · circa 90 min'), 'e la frase dice il carico vero (%s)' % t[0]); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
