"""22/12/2026: il lavoro fatto a metà resta contato dopo più «Ricalcola» (piano intelligente).
Difetto: «Ricalcola» rinnova le chiavi delle voci («…~L1-1» → «…~L1-1.r1») e lascia nel piano solo i minuti che mancano; i minuti veri
(timer, lezione con Wind) restano sulla chiave vecchia. Il secondo «Ricalcola» non li vedeva e rimetteva il lavoro intero: 30 min studiati
su 80, da fare 55, poi di nuovo 80. Ora si contano per parte, senza il numero del ricalcolo (AdattaPiano.stato, `intero` sulla voce).
- C1 timer: due ricalcoli di fila danno gli stessi minuti da fare; C2 lo stesso con la lezione.
- C3 dopo un ricalcolo i minuti nuovi della stessa lezione contano; C4 parte finita + parte a metà.
- C5 due parti a metà: una esce dal piano, le quote non cambiano; finita l'altra, il livello è finito e non torna.
- C6 niente doppio conteggio: dopo il ricalcolo, timer sulla voce nuova e lezione nello stesso giorno: gli stessi minuti una volta, quelli diversi si sommano
  (fino al 22/12 valeva solo il timer, e la lezione spariva).
- C7 il ritmo di una parte divisa da un ricalcolo si misura sulla parte intera, non sui soli minuti rimasti.
- F1 prova a freddo: una volta per unità, solo sulla prima parte di L1; F2 fatta, non torna né sulle altre parti né dopo «Ricalcola»;
  F5 (R5) mai se l'unità ha già minuti di timer o una lezione aperta, anche dopo «Ricalcola»; le altre unità restano;
  F3 studiata la prima parte senza farla, non si propone più (non sarebbe «a freddo»); F4 il confronto col quiz guarda il piano giusto.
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
  window.timer = (k, m) => { const d = new Date(); Stato.salva({ id: 'ses-' + uid(), type: 'sessione', updatedAt: 0, data: ymd(d), inizio: dtStr(d), dev: Privacy.idDispositivo(), minuti: m, m: materiaDi(k), k, titolo: 'x' }); };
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
    ok(q == .38, 'C6 stesso giorno, lezione 20 min e poi timer 10 sulla voce nuova: 30 min (quota %s, attesa 0,38)' % q)
    q = pg.evaluate("async () => { const o = structuredClone(Stato.tutti('uso')[0]); o.l[0][5] = 600; o.dev = Privacy.idDispositivo(); await Stato.salva(o, true); return stato().quota; }")
    ok(q == .25, 'C6 dei 20 min di lezione 10 erano già nel timer: 20 min in tutto (quota %s, attesa 0,25)' % q); ctx.close()
    # Prova a freddo
    FREDDO = "() => L1().filter(v => !Studio.stepFatto(v.k, P())).map(v => MenuLungo.voce(v, P(), P().giorni.find(g => g.voci.includes(v))).some(x => x.t === 'Prova a freddo'))"
    PRE = "([k, pct]) => Stato.salva({ id: 'pre-' + k, type: 'pretest', updatedAt: 0, k, schedaId: 'qc-rm', data: ymd(new Date()), pct, giuste: 2, totale: 5 })"
    for cod, titolo in (('FIS', 'Potenziale di membrana'), ('ECO', 'Market equilibrium')):
        ctx, pg = caso(cod, titolo); a = pg.evaluate(FREDDO); k = pg.evaluate("() => aperte()[0].k")
        ok(a == [True, False], 'F1 %s: la prova a freddo è proposta una volta, sulla prima parte (%s)' % (cod, a))
        pg.evaluate(PRE, [k, 40]); b = pg.evaluate(FREDDO); pg.evaluate("() => timer(aperte()[0].k, 30)"); r = pg.evaluate("ric"); c = pg.evaluate(FREDDO); k2 = pg.evaluate("() => aperte()[0].k")
        ok(b == [False, False] and r['rev'] == 1 and k2 != k and c and not any(c), 'F2 %s: fatta, non torna sulle altre parti né dopo «Ricalcola» (%s, %s, chiave nuova %s)' % (cod, b, c, k2 != k)); ctx.close()
    for che, js in (('20 min di timer', "() => timer(aperte()[0].k, 20)"), ('una lezione aperta', "async () => { await lezione(5); const z = Lezione.tutte()[0]; z.schermate = [{ concetto: 'c', pagine: [1], testo: 't', livello: 'media', domande: [] }]; await Lezione.salva(z); }"), ('timer su un altro livello', "() => timer(P().giorni.flatMap(g => g.voci).find(v => v.livelloCognitivo === 2).k, 15)")):
        ctx, pg = caso('ECO', 'Market equilibrium'); a = pg.evaluate(FREDDO); pg.evaluate(js); b = pg.evaluate(FREDDO); pg.evaluate("ric"); c = pg.evaluate(FREDDO)
        ok(a == [True, False] and b and c and not any(b + c), 'F5 %s: l’unità non è più «a freddo», nemmeno dopo «Ricalcola» (%s, %s, %s)' % (che, a, b, c)); ctx.close()
    ctx, pg = caso('FIS', 'Potenziale di membrana'); b = pg.evaluate("""() => { timer(aperte()[0].k.replace('~U1~', '~U9~'), 20); timer(aperte()[0].k.replace('~rm~', '~zz~'), 20); timer(aperte()[0].k, 0); }"""); pg.evaluate("() => lezione(0)"); b = pg.evaluate(FREDDO); ok(b == [True, False], 'F5 minuti di un’altra unità o di un altro piano, e una lezione mai preparata, non contano (%s)' % b); ctx.close()
    ctx, pg = caso('FIS', 'Potenziale di membrana'); pg.evaluate("() => Studio.segnaStepAMano(aperte()[0].k, P(), true)"); a = pg.evaluate(FREDDO); pg.evaluate("ric"); b = pg.evaluate(FREDDO)
    ok(a and b and not any(a + b), 'F3 prima parte studiata senza la prova: non si propone più, nemmeno dopo «Ricalcola» (%s, %s)' % (a, b))
    c = pg.evaluate("""async pre => { const k = L1()[0].k, altra = k.replace('~rm~', '~zz~'); const s = eval(pre); s([altra, 10]);
      Stato.salva({ id: 'qc-rm', type: 'qcreato', updatedAt: 0, titolo: 'x', materia: 'Fisiologia', creato: Date.now(), pianoId: 'ai-rm', voceId: k.replace(/~L1.*$/, '~L3'), domande: [{ id: 'rm-0', sk: 'qc-rm', t: 'fill', lv: 'Completamento', q: 'a', a: ['1'], show: '1', e: 'b' }] }, true);
      const solo = Freddo.confronto('qc-rm', 85); s([k, 40]); return [altra !== k, solo, Freddo.confronto('qc-rm', 85)]; }""", PRE)
    ok(c == [True, '', ' · a freddo era 40% (+45)'], 'F4 il confronto non prende la prova «U1» di un altro piano (%s)' % c); ctx.close()
    br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
