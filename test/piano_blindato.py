"""24/12/2026, revisione del sistema «piano» (1.4): difetti trovati provando i casi che nessun test copriva. 360 px, servizi spenti, IT e EN.
- N1 «Ricalcola» con due piani, uno con l'esame domani: non dà la colpa all'intensità.
- N10 alleggerimento per affaticamento su due piani insieme (percorso vero, controllaFatica): mai oltre le ore scritte, nessuna sovrapposizione,
  «Annulla» rimette tutto.
- N11 «Tutto, compresso» con l'esame a 3 giorni e la fascia lunga quanto le ore: le pause fra tanti blocchi da 5′ non buttano fuori argomenti.
Uso: python3 test/piano_blindato.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete, ricalcolo_pronto, conferma_ricalcolo, attendi_async
from comune_ricalcola import ricalcoli_finiti, CREA

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
GIORNI = """() => { const m = {}, o = []; for (const p of Studio.pkPiani().filter(p => PianiAI.eAI(p))) for (const g of p.giorni) if (g.data >= ymd(oggi())) for (const v of g.voci) if (v.ora && v.min) { m[g.data] = (m[g.data] || 0) + v.min; const a = daDt(g.data + 'T' + v.ora).getTime(); o.push([a, a + v.min * 6e4]); }
  o.sort((a, b) => a[0] - b[0]); return { max: Math.max(...Object.values(m)), sopra: o.filter((x, i) => i && x[0] < o[i - 1][1]).length, m }; }"""
DUE = [('BIO', 'Biologia', 16, 19, 'ai-r1'), ('ECO', 'Economics', 12, 33, 'ai-r2')]

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def pagina():
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block', reduced_motion='reduce'); chiudi_rete(ctx, forza=True); pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-12-23T07:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar')
        pg.evaluate("() => localStorage.setItem('imc-profilo-bio', JSON.stringify({ cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 }))"); return ctx, pg
    def piani(pg, l, opz=None):
        for cod, nome, n, g, pid in l: pg.evaluate("c => Stato.salva({ id: 'mat-' + c[0], type: 'materia', updatedAt: 0, codice: c[0], nome: c[1] }, true)", [cod, nome]); pg.evaluate(CREA, [cod, nome, n, g, {'gradino': 1, **(opz or {})}, pid])
    def cambia(pg, fai): fai(); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
    ctx, pg = pagina(); piani(pg, DUE); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === 'ai-r1')); }"); ricalcolo_pronto(pg); cambia(pg, lambda: pg.locator('.ric-piano input').first.fill('2026-12-24')); r = pg.locator('.ric-esito > section').first.inner_text()
    ok('Non ci sta tutto' in r and 'intensità' not in r and 'non entrano tutte' not in r and 'Biologia: in questi ultimi giorni' in r, 'N1 esame domani e un altro piano: il motivo è quello vero (%s)' % r.replace('\n', ' ')); ctx.close()

    for scritte, quali in (('9', DUE), ('12', DUE), ('9', DUE + [('CHI', 'Chimica', 10, 48, 'ai-r3')])):
        ctx, pg = pagina(); piani(pg, quali); pg.evaluate("() => { document.querySelectorAll('.aiuto').forEach(x => x.remove()); AdattaPiano.modifica(Studio.pkPiani().find(p => p.id === 'ai-r1')); }"); ricalcolo_pronto(pg); cambia(pg, lambda: pg.get_by_label('Ore al giorno').fill(scritte)); conferma_ricalcolo(pg); prima = pg.evaluate(GIORNI)
        # N185 (03/01): con le ore scritte a mano («Personalizzata») il de-load non parte più; i controlli sotto valgono per gli stessi piani senza quel segno
        ricalcoli_finiti(pg); pg.evaluate("() => { const o = Pianificatore.monitoraAffaticamento; Pianificatore.monitoraAffaticamento = () => ({ trigger: true, condA: false }); PianiAI.controllaFatica(); Pianificatore.monitoraAffaticamento = o; }"); ricalcoli_finiti(pg)
        ok(pg.evaluate("() => Studio.pkPiani().every(p => !p.vincoliAI || p.vincoliAI.personalizzata && !p.deload)") and pg.evaluate(GIORNI) == prima, 'N185 %d piani con %s ore scritte a mano: nessun de-load, piani fermi' % (len(quali), scritte))
        pg.evaluate("() => { for (const p of Studio.pkPiani()) if (p.vincoliAI) { const v = { ...p.vincoliAI }; delete v.personalizzata; PianiAI.salvaPiano({ ...p, vincoliAI: v }); } }")
        pg.evaluate("() => { Pianificatore.monitoraAffaticamento = () => ({ trigger: true, condA: true, condB: false, tasso2g: 0.8, mediaStorica: 0.2, risposte2g: 10, iper48: 0, iperPrima: 0 }); window.__annulla = PianiAI.controllaFatica(); }")
        attendi_async(pg, "async () => Studio.pkPiani().filter(p => p.deload && p.deload.attivo).length === %d" % len(quali), timeout=15000); x = pg.evaluate(GIORNI)
        ok(x['max'] <= int(scritte) * 60 and x['sopra'] == 0 and x['m'].get('2026-12-23', 0) < 120, 'N10 %d piani alleggeriti insieme, %s ore: massimo %d′, %d sovrapposizioni, oggi %d′' % (len(quali), scritte, x['max'], x['sopra'], x['m'].get('2026-12-23', 0)))
        pg.evaluate("window.__annulla()"); ok(pg.evaluate(GIORNI) == prima, 'N10 «Annulla» rimette i piani'); ctx.close()
    ctx, pg = pagina(); piani(pg, [('BIO', 'Biologia', 5, 19, 'ai-r1')])
    r = pg.evaluate("""async () => { const out = []; for (const [n, ore, g] of [[13, 3, 3], [15, 4, 3], [19, 4, 3], [11, 2, 3]]) { const data = ymd(piuGiorni(oggi(), g)), U = Array.from({ length: n }, (_, k) => ({ uid: 'U' + k, titolo: 'T' + k, prereq: [], densita: 3, minutiBase: 120, concettiChiave: [] }));
      const v = { ...P().vincoliAI, dataTarget: data, giorniFinale: Pianificatore.giorniFinaleDi(ymd(oggi()), data), gradino: 7, oreFisse: true, finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].map(q => ({ giornoSettimana: q, oraInizio: '17:00', oraFine: (17 + Math.max(3, ore)) + ':00' })), maxOreGiorno: ore, livelloIntensita: 3, personalizzata: true, profiloBio: { cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 } };
      const p = (await Pianificatore.creaPiano(v, { ...PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-z', titolo: 'z' }), occupato: async () => [] })).piano; out.push([n, n - (p.lezioniFuori || []).length]); } return out; }""")
    ok(all(a == b for a, b in r), 'N11 taglio 7, esame a 3 giorni: tutti gli argomenti in calendario (%s)' % r); ctx.close()
    br.close()
srv.shutdown()
print('\n%s' % ('%d ERRORI' % len(err) if err else 'TUTTO OK')); [print(' -', e) for e in err]
raise SystemExit(1 if err else 0)
