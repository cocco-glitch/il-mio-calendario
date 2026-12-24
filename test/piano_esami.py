"""24/12/2026, sistema «piano» (1.4, voci mai provate): esami passati e nello stesso giorno. 360 px, servizi spenti, dati inventati (IT e EN).
- «Personalizzata» (12 ore scritte) con più piani: due o tre esami lo stesso giorno, o uno già passato. Mai oltre le ore, nessuna voce sovrapposta né dopo
  l'esame, ogni piano ha le sue voci, e chi ha l'esame passato non toglie ore agli altri;
- N24: Progressi elenca anche gli esami in arrivo dei soli piani, con gli stessi giorni di Oggi; il tocco apre il piano. Un esame scritto a mano per la stessa
  materia e lo stesso giorno non si ripete;
- N23: dal giorno dopo l'esame le voci non fatte non sono più «in ritardo» in Oggi, Progressi e Piano, e «Studia ora» non le ripropone. Il giorno dell'esame
  e con una data nuova sì. Le spunte non si toccano, e i ritardi degli altri piani restano.
Uso: python3 test/piano_esami.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, conferma_ricalcolo
from comune_ricalcola import GIORNI, strumenti

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
BIO, CHI, ECO = [lambda n, g, x=x: (*x[:2], n, g, x[2]) for x in (('BIO', 'Biologia', 'ai-r1'), ('CHI', 'Chimica', 'ai-r2'), ('ECO', 'Economics', 'ai-r3'))]
PIANO = """id => { const p = Studio.pkPiani().find(x => x.id === id), l = p.giorni.filter(g => g.data >= ymd(oggi())).flatMap(g => g.voci.filter(v => v.uid).map(v => g.data));
  return { voci: l.length, tardi: l.filter(d => d >= p.vincoliAI.dataTarget).length, fuori: (p.unitaFuori || []).length }; }"""
RIT = "() => { const m = {}; for (const v of Studio.inRitardo()) { const c = materiaDi(v.k); m[c] = (m[c] || 0) + 1; } return m; }"
SPUNTE = "() => [...Stato.rec.values()].filter(r => r.id.startsWith('prog-step-') && r.fatta).length"

with sync_playwright() as pw:
    br = pw.chromium.launch(); ok, pagina, piani, apri, num, cambia, fascia, foto = strumenti(br, BASE, err)
    def dodici(pg, pid='ai-r1'): apri(pg, pid); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill('12')); conferma_ricalcolo(pg)
    def testo(pg, js, sel): pg.evaluate("() => document.querySelectorAll('.aiuto').forEach(x => x.remove())"); pg.evaluate(js); pg.clock.run_for(2000); pg.locator(sel).first.wait_for(); return pg.locator('main').inner_text()

    for nome, l in (('due esami lo stesso giorno', [BIO(12, 20), CHI(12, 20)]), ('tre esami lo stesso giorno', [BIO(12, 20), CHI(12, 20), ECO(10, 20)])):
        ctx, pg = pagina(); piani(pg, l); fascia(pg, '08:00', '23:00', '23:00'); dodici(pg); g = pg.evaluate(GIORNI); p = [pg.evaluate(PIANO, x[4]) for x in l]
        ok(g['max'] <= 720 and g['sopra'] == 0 and all(x['voci'] and not x['tardi'] and not x['fuori'] for x in p), 'Personalizzata, %s: al massimo %d′ su 720, %d sovrapposte, %s' % (nome, g['max'], g['sopra'], p)); ctx.close()

    ctx, pg = pagina(); l = [BIO(8, 9), CHI(12, 33), ECO(10, 48)]; piani(pg, l); fascia(pg, '08:00', '23:00', '23:00'); dodici(pg); pg.clock.set_fixed_time('2027-01-02T07:00:00+01:00'); pg.clock.resume(); pg.evaluate('() => window.disegna()')
    dodici(pg, 'ai-r2'); g = pg.evaluate(GIORNI); p = [pg.evaluate(PIANO, x[4]) for x in l]; primo = g['m'].get('2027-01-03', 0)
    ok(600 <= primo <= 720 and g['max'] <= 720 and g['sopra'] == 0 and p[0]['voci'] == 0 and all(x['voci'] and not x['fuori'] for x in p[1:]), 'Personalizzata, un esame passato: gli altri due usano tutta la giornata (%d′ il primo giorno, massimo %d′)' % (primo, g['max'])); ctx.close()

    # ---------- N23 e N24 ----------
    ctx, pg = pagina(); piani(pg, [BIO(12, 9), CHI(12, 33)], {'maxOreGiorno': 4}); pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of p.giorni[0].voci.slice(0, 2)) Studio.segna('step-' + v.k, { fatta: true }); }"); sp = pg.evaluate(SPUNTE)
    pg.evaluate("() => { for (const [pid, m] of [['ai-r1', 'BIO'], ['ai-r2', 'CHI']]) Stato.salva({ id: 'qc-' + pid, type: 'qcreato', updatedAt: 0, titolo: 'q', materia: m, creato: new Date().toISOString(), pianoId: pid, uid: 'U8', domande: [1, 2, 3, 4, 5].map(i => ({ id: pid + '-' + i, sk: 'qc-' + pid, t: 'fill', lv: 'Completamento', q: 'a' + i, a: ['1'], show: '1', e: 'b' })) }, true); }")
    ORA = "async () => { await caricaMotoreStudio(); return [...new Set(StudiaOra.istantanea(new Date()).filter(c => c.id.startsWith('freddo:')).map(c => materiaDi(c.id.slice(7))))].sort(); }"
    pg.clock.set_fixed_time('2027-01-01T09:00:00+01:00'); r = pg.evaluate(RIT); a = pg.evaluate(ORA); ok(r.get('BIO', 0) > 0 and r.get('CHI', 0) > 0 and a == ['BIO', 'CHI'], 'il giorno dell’esame le voci non fatte sono ancora in ritardo (%s), e «Studia ora» le propone (%s)' % (r, a))
    pg.clock.set_fixed_time('2027-01-02T09:00:00+01:00'); r2 = pg.evaluate(RIT); ok('BIO' not in r2 and r2.get('CHI', 0) >= r['CHI'], 'dal giorno dopo quelle dell’esame dato no, quelle dell’altro piano sì (%s)' % r2); a = pg.evaluate(ORA); ok(a == ['CHI'], '«Studia ora» propone solo il piano con l’esame da dare (%s)' % a)
    t = testo(pg, "() => vai('oggi')", '.og-tessera, .og-stato'); ok('%d in ritardo' % r2['CHI'] in t, 'Oggi conta solo Chimica'); foto(pg, 'esame-passato-oggi')
    t = testo(pg, "() => { UI.progVista = 'ora'; vai('progressi'); }", '.indicatore'); ok('In ritardo di %d step' % r2['CHI'] in t, 'Progressi anche')
    t = testo(pg, "() => vaiStudio('piano', { piano: 'ai-r1' })", '.righello-stato'); ok('Esame passato' in t and 'step non fatti' in t and 'In ritardo' not in t, 'Piano: «Esame passato, N step non fatti», nessuna riga «In ritardo»'); foto(pg, 'esame-passato-piano')
    ok(pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), 'a 360 px niente esce dallo schermo')
    E = "() => [...document.querySelectorAll('[data-sez=esami] .voce-lista:not(.passato)')].map(x => x.innerText.replace(/\\s+/g, ' ').trim())"
    testo(pg, "() => { UI.progVista = 'esami'; vai('progressi'); }", '[data-sez=esami]'); v = pg.evaluate(E); ok(len(v) == 1 and v[0].startswith('23 giorni Chimica') and 'Nessun esame in arrivo' not in pg.locator('[data-sez=esami]').inner_text(), 'N24 Progressi: l’esame in arrivo del piano c’è (%s)' % v); foto(pg, 'esami-in-arrivo')
    pg.locator('[data-sez=esami] .voce-lista:not(.passato)').first.click(); pg.clock.run_for(2000); pg.locator('.righello-stato').wait_for(); ok('Chimica' in pg.locator('main').inner_text(), 'N24 il tocco apre il suo piano')
    pg.evaluate("() => Stato.salva({ id: 'es-1', type: 'esame', updatedAt: 0, nome: 'Appello di Chimica', data: '2027-01-25', materie: ['CHI'] })"); testo(pg, "() => { UI.progVista = 'esami'; vai('progressi'); }", '[data-sez=esami]'); v = pg.evaluate(E); ok(len(v) == 1 and 'Appello di Chimica' in v[0], 'N24 scritto anche a mano: una riga sola (%s)' % v)
    PROG = "() => { UI.progVista = 'ora'; vai('progressi'); }"
    pg.evaluate("() => Studio.nascondiPiano('ai-r2', true)"); t = testo(pg, PROG, '.indicatore'); u = testo(pg, "() => vaiStudio('piano', { piano: 'ai-r1' })", '.righello-stato'); n = pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); return p.giorni.flatMap(g => g.voci).filter(v => !v.speciale && !Studio.stepFatto(v.k, p)).length; }"); f = 'Esame passato, %d step non fatti' % n
    ok(n > 0 and f in t and f in u and 'In pari' not in t, 'resta solo il piano con l’esame passato: Progressi non dice «In pari», ma la stessa frase del Piano (%d)' % n)
    pg.evaluate("() => { Studio.nascondiPiano('ai-r2', false); const p = Studio.pkPiani().find(p => p.id === 'ai-r2'); window.__chi = []; for (const g of p.giorni) if (g.data < ymd(oggi())) for (const v of g.voci) if (!v.speciale && !Studio.stepFatto(v.k, p)) { Studio.segna('step-' + v.k, { fatta: true }); __chi.push(v.k); } }"); t = testo(pg, PROG, '.indicatore'); ok('In pari con i piani in corso' in t and 'Esame passato' not in t, 'un piano passato con lavoro rimasto e uno in regola: «In pari con i piani in corso»'); pg.evaluate("() => { for (const k of __chi) Studio.segna('step-' + k, { fatta: false }); Studio.nascondiPiano('ai-r2', true); }")
    pg.evaluate("() => { const p = Studio.pkPiani().find(p => p.id === 'ai-r1'); for (const v of p.giorni.flatMap(g => g.voci)) if (!v.speciale && !Studio.stepFatto(v.k, p)) { Studio.segna('step-' + v.k, { fatta: true }); (window.__sue ||= []).push(v.k); } }"); t = testo(pg, PROG, '.indicatore'); ok('In pari con il piano' in t, 'tutto fatto ed esame passato: in pari'); pg.evaluate("() => { for (const k of __sue) Studio.segna('step-' + k, { fatta: false }); }")
    pg.evaluate("() => { Stato.elimina('es-1'); Studio.nascondiPiano('ai-r2', true); }"); testo(pg, "() => { UI.progVista = 'esami'; vai('progressi'); }", '[data-sez=esami]'); ok(pg.evaluate(E) == [], 'N24 un piano in pausa non porta il suo esame'); pg.evaluate("() => Studio.nascondiPiano('ai-r2', false)")
    ok(pg.evaluate(SPUNTE) == sp and sp > 0, 'le spunte restano (%d)' % sp)
    pg.evaluate("() => { const p = JSON.parse(JSON.stringify(Studio.pkPiani().find(p => p.id === 'ai-r1'))); p.vincoliAI.dataTarget = '2027-02-10'; PianiAI.salvaPiano(p); }"); ok(pg.evaluate(RIT).get('BIO', 0) >= r['BIO'], 'esame rimandato: tornano da recuperare'); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
