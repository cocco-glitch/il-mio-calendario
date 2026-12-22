"""22/12/2026: il lavoro fatto a metà resta contato dopo più «Ricalcola» (piano intelligente).
Difetto: «Ricalcola» rinnova le chiavi delle voci («…~L1-1» → «…~L1-1.r1») e lascia nel piano solo i minuti che mancano; i minuti veri
(timer, lezione con Wind) restano sulla chiave vecchia. Il secondo «Ricalcola» non li vedeva e rimetteva il lavoro intero: 30 min studiati
su 80, da fare 55, poi di nuovo 80. Ora si contano per parte, senza il numero del ricalcolo (AdattaPiano.stato, `intero` sulla voce).
- C1 timer: due ricalcoli di fila danno gli stessi minuti da fare; C2 lo stesso con la lezione.
- C3 dopo un ricalcolo i minuti nuovi della stessa lezione contano; C4 parte finita + parte a metà.
- C5 due parti a metà: una esce dal piano, le quote non cambiano; finita l'altra, il livello è finito e non torna.
- C6 niente doppio conteggio: dopo il ricalcolo, timer sulla voce nuova e lezione nello stesso giorno → vale il timer.
- C7 il ritmo di una parte divisa da un ricalcolo si misura sulla parte intera, non sui soli minuti rimasti.
Fisiologia in italiano ed economia in inglese. Dati sintetici, nessuna AI, nessuna rete. Uso: python3 test/ricalcola_minuti.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url

QUI = os.path.dirname(os.path.abspath(__file__))
srv, base = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
URL = ruolo_url(base + 'index.html', 'owner')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CREA = """async ([cod, titolo]) => { await Studio.pronto(); await PianiAI.adatta(() => undefined);
  await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); await caricaChunk('uso.js', () => typeof Uso !== 'undefined'); await caricaChunk('lezione.js', () => typeof Lezione !== 'undefined');
  const U = [{ uid: 'U1', titolo, prereq: [], densita: 3, minutiBase: 200, concettiChiave: [], fileId: 'pdfX', nomeFile: 'x.pdf', pagine: [1, 3] }];
  const v = { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(oggi(), 21)), livelloPartenza: 'da_zero', livelloObiettivo: 4,
    finestreSettimanali: [0, 1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6 };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-rm', titolo: 'Piano ' + titolo }));
  x.piano.unita = U; x.piano.vincoliAI = v; PianiAI.salvaPiano(x.piano);
  window.P = () => Studio.pkPiani().find(p => p.id === 'ai-rm');
  window.L1 = () => P().giorni.flatMap(g => g.voci).filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS);
  window.aperte = () => L1().filter(v => !Studio.stepFatto(v.k, P()));
  window.timer = (k, m) => { const d = new Date(); Stato.salva({ id: 'ses-' + uid(), type: 'sessione', updatedAt: 0, data: ymd(d), inizio: dtStr(d), minuti: m, k, titolo: 'x' }); };
  window.lezione = async m => { if (!Lezione.tutte().length) { const n = Lezione.nuova({ fileId: 'lib-x', pagine: [1, 2, 3], titolo, materia: cod }); n.piano = aperte()[0].k; await Lezione.salva(n); }
    const g = ymd(new Date()), id = 'uso-' + g + '-x', o = Stato.prendi(id), s = (o ? o.l[0][2] : 0) + m * 60; await Stato.salva({ id, type: 'uso', updatedAt: 0, g, dev: 'x', soglia: 180, l: [['lz', 'lib-x:1-3', s, s, 1]] }, true); };
  window.ric = async () => { await AdattaPiano.ricalcola(P()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); return stato(); };
  window.stato = () => ({ rev: P().rev || 0, daFare: aperte().reduce((a, v) => a + v.min, 0), quota: (AdattaPiano.stato(P()).fatti['U1~L1'] || {}).quota || 0, parti: aperte().map(v => v.k.split('~').pop()) });
  return stato(); }"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def caso(cod, titolo):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-12-14T08:00:00+01:00')
        pg.goto(URL); pg.wait_for_selector('.tabbar'); s = pg.evaluate(CREA, [cod, titolo])
        ok(s['daFare'] == 80 and len(s['parti']) == 2, '%s: si parte da 80 min di L1 in due parti (%s)' % (cod, s))
        return ctx, pg
    for cod, titolo in (('FIS', 'Potenziale di membrana'), ('ECO', 'Market equilibrium')):
        ctx, pg = caso(cod, titolo); pg.evaluate("() => timer(aperte()[0].k, 30)"); a, b = pg.evaluate("ric"), pg.evaluate("ric")
        ok(a['rev'] == 1 and b['rev'] == 2 and a['daFare'] == b['daFare'] == 55 and a['quota'] == b['quota'] == .38, 'C1 %s, 30 min di timer: 55 min da fare al primo e al secondo «Ricalcola» (%s, %s)' % (cod, a, b)); ctx.close()
        ctx, pg = caso(cod, titolo); pg.evaluate("() => lezione(20)"); a, b = pg.evaluate("ric"), pg.evaluate("ric")
        ok(a['daFare'] == b['daFare'] == 60 and b['quota'] == .25, 'C2 %s, 20 min di lezione: 60 min da fare anche al secondo (%s, %s)' % (cod, a, b))
        pg.clock.fast_forward(86400000); pg.evaluate("() => lezione(10)"); c = pg.evaluate("stato")
        ok(c['quota'] == .38, 'C3 %s: il giorno dopo altri 10 min della stessa lezione contano (quota %s, attesa 0,38)' % (cod, c['quota'])); ctx.close()
    ctx, pg = caso('FIS', 'Potenziale di membrana')
    pg.evaluate("() => { const k = aperte()[0].k; timer(k, 60); Studio.segnaStepAMano(k, P(), true); timer(aperte()[0].k, 20); }"); a, b = pg.evaluate("ric"), pg.evaluate("ric")
    ok(a['daFare'] == b['daFare'] == 20 and b['quota'] == .75, 'C4 una parte finita e mezza dell’altra: 20 min da fare, sempre (%s, %s)' % (a, b))
    pg.evaluate("() => { const k = aperte()[0].k; timer(k, 40); Studio.segnaStepAMano(k, P(), true); }"); r = pg.evaluate("() => { const s = AdattaPiano.stato(P()); return [s.ritmo, s.misurati]; }")
    ok(r == [1.5, 80], 'C7 ritmo: 120 min veri su 80 previsti, la seconda parte vale 40 e non i 20 rimasti (%s)' % r); ctx.close()
    ctx, pg = caso('ECO', 'Market equilibrium')
    pg.evaluate("() => aperte().forEach(v => timer(v.k, 20))"); a, b, c = pg.evaluate("ric"), pg.evaluate("ric"), pg.evaluate("ric")
    ok(a['daFare'] == b['daFare'] == c['daFare'] == 40 and len(a['parti']) == 1 and c['quota'] == .5, 'C5 due parti a metà: ne resta una da 40 min, dopo tre ricalcoli (%s, %s)' % (a, c))
    pg.evaluate("() => Studio.segnaStepAMano(aperte()[0].k, P(), true)"); d = pg.evaluate("ric")
    ok(d['daFare'] == 0 and d['quota'] == 1, 'C5 finita quella, il livello è finito e non torna nel piano (%s)' % d); ctx.close()
    ctx, pg = caso('FIS', 'Potenziale di membrana')
    pg.evaluate("() => lezione(20)"); pg.evaluate("ric"); q = pg.evaluate("() => { timer(aperte()[0].k, 10); return stato().quota; }")
    ok(q == .13, 'C6 stesso giorno, lezione 20 min e timer 10 sulla voce nuova: vale il timer (quota %s, attesa 0,13)' % q); ctx.close()
    br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
