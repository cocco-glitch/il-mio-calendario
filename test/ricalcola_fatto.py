"""23/12/2026, «Ricalcola» passo 1 nell'app (segnalazione dell'utente: 45 argomenti tolti dal piano). 360 px, servizi AI e Drive spenti.
- F1 lezione finita, quiz risposto e carte viste contano senza spunta né timer: restano nel piano come fatti e non tornano da fare; creati ma mai
  aperti valgono 0; un materiale senza argomento certo non conta; lezione a metà = metà dei minuti, anche al secondo «Ricalcola».
- F2 «Segna da fare» dell'utente vince, anche al ricalcolo dopo.
- F3 le voci riconosciute non entrano nel ritmo; F4 timer e lezione sulla stessa voce: il massimo, non la somma.
- F5 gradino salvato: resta se non cambia niente, si rifà la stima se cambiano ore o data, e gli argomenti fuori tornano nel piano.
- F6 «Ripianificare?» a fine timer e il de-load passano dalla stessa funzione; F7 un piano senza materiali si ricalcola come prima.
- F9 il riconoscimento non è una spunta: se il quiz viene eliminato, il ricalcolo dopo se ne accorge.
- F10 una lezione saltata all'ultima parte non risulta finita.
- F8 studio-nuovo.js si carica solo al ricalcolo.
Biologia in italiano ed economia in inglese, dati inventati. Uso: python3 test/ricalcola_fatto.py"""
import os
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
FOTO = os.environ.get('RIC_FOTO')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)

CREA = """async ([cod, nome, n, giorni, opz]) => { await Studio.pronto(); await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); await caricaChunk('uso.js', () => typeof Uso !== 'undefined');
  const U = Array.from({ length: n }, (_, i) => ({ uid: 'U' + (i + 1), titolo: nome + ' ' + (i + 1), prereq: [], densita: 3, minutiBase: 160, concettiChiave: [] })), data = ymd(piuGiorni(oggi(), giorni));
  const v = { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: data, livelloPartenza: 'intermedio', livelloObiettivo: 4, giorniFinale: Pianificatore.giorniFinaleDi(ymd(oggi()), data),
    finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6, livelloIntensita: 3, profiloBio: { cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 50 }, ...opz };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid: 'ai-rf', titolo: 'Piano ' + nome }));
  if (!x.piano.gradino) x.piano.unita = U; PianiAI.salvaPiano(x.piano);
  window.P = () => Studio.pkPiani().find(p => p.id === 'ai-rf');
  window.V = (u, l) => P().giorni.flatMap(g => g.voci).filter(v => v.uid === u && (!l || v.livelloCognitivo === l) && !v.isRipassoFSRS);
  window.daFare = (u, l) => V(u, l).filter(v => !Studio.stepFatto(v.k, P())).reduce((a, v) => a + v.min, 0);
  window.fatte = (u, l) => V(u, l).filter(v => Studio.stepFatto(v.k, P())).length;
  const s = r => Stato.salva({ updatedAt: 0, ...r }, true);
  window.lez = (u, n, pos, id = 'lz-' + u, piano) => s({ id, type: 'lezione', v: 1, fileId: 'lib-x', pagine: [1, 2], titolo: 'x', livello: 'media', pos, piano: piano === undefined ? V(u, 1)[0].k : piano, schermate: Array.from({ length: n }, (_, i) => ({ concetto: 'c' + i, pagine: [1], testo: 't', livello: 'media', domande: [] })) });
  window.quiz = (u, n, risposte, id = 'qc-' + u) => { s({ id, type: 'qcreato', titolo: 'q', materia: 'x', creato: new Date().toISOString(), ...(u ? { pianoId: 'ai-rf', uid: u } : {}), domande: Array.from({ length: n }, (_, i) => ({ id: id + '-' + i, sk: id, t: 'fill', lv: 'Completamento', q: 'a' + i, a: ['1'], show: '1', e: 'b' })) });
    for (let i = 0; i < risposte; i++) s({ id: 'sq-' + id + '-' + i, type: 'statq', sk: id, n: 1, ok: i % 2, esito: !!(i % 2), ultima: ymd(piuGiorni(oggi(), i % 2 ? 0 : -1)) }); };
  window.carte = (u, n, viste) => { const mz = creaMazzoPiano('ai-rf', u, 'm'); for (let i = 0; i < n; i++) { s({ id: 'ca-' + u + i, type: 'carta', mazzo: mz, f: 'f' + i, r: 'r', tipo: 'base' });
    if (i < viste) s({ id: 'mem-cr-ca-' + u + i, type: 'memoria', er: 'carta:ca-' + u + i, d: 5, s: 3, due: ymd(piuGiorni(oggi(), 3)), ultimo: ymd(oggi()), log: [] }); } return Carte.voci().filter(v => v.c.mazzo === mz && Carte.mem(v)).length; };
  window.timer = (k, m) => { const d = new Date(); s({ id: 'ses-' + uid(), type: 'sessione', data: ymd(d), inizio: dtStr(d), dev: Privacy.idDispositivo(), minuti: m, m: materiaDi(k), k, titolo: 'x' }); };
  window.ric = async () => { await AdattaPiano.ricalcola(P()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); return P().rev || 0; };
  return { n: P().giorni.length, l1: V('U1', 1).map(v => v.min), g: P().gradino ? P().gradino.g : 0, fuori: (P().unitaFuori || []).length, chunk: typeof Materiali !== 'undefined' }; }"""

with sync_playwright() as pw:
    br = pw.chromium.launch()
    def caso(cod='BIO', nome='Biologia', n=8, giorni=40, opz=None):
        ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True); pg = ctx.new_page()
        pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.clock.install(time='2026-12-23T07:00:00+01:00')
        pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); return ctx, pg, pg.evaluate(CREA, [cod, nome, n, giorni, opz or {}])
    MIN = "() => Object.fromEntries(['U1', 'U2', 'U3', 'U4', 'U5', 'U6'].map(u => [u, [1, 2, 3, 4].map(l => daFare(u, l))]))"

    for cod, nome in (('BIO', 'Biologia'), ('ECO', 'Economics')):
        ctx, pg, s = caso(cod, nome); a = pg.evaluate(MIN)
        ok(not s['chunk'], 'F8 %s: prima del ricalcolo studio-nuovo.js non è caricato' % cod)
        viste = pg.evaluate("""() => { lez('U1', 4, 3); quiz('U1', 10, 10); const c = carte('U1', 4, 4); lez('U2', 4, 2); lez('U3', 4, 0); quiz('U3', 10, 0); carte('U3', 4, 0); quiz('U4', 10, 5); quiz('', 10, 10, 'qc-solo'); lez('U5', 4, 3, 'lz-solo', ''); return c; }""")
        r1 = pg.evaluate("ric"); b = pg.evaluate(MIN); r2 = pg.evaluate("ric"); c = pg.evaluate(MIN)
        ok(viste == 4 and [r1, r2] == [1, 2] and all(x > 0 for x in a['U1']), 'F1 %s: si parte con tutto da fare e due ricalcoli riescono (%s, %s)' % (cod, a['U1'], [viste, r1, r2]))
        ok(b['U1'] == c['U1'] == [0, 0, 0, 0] and pg.evaluate("() => [1, 2, 3, 4].every(l => fatte('U1', l) > 0)"), 'F1 %s: lezione, quiz e carte svolti → argomento 1 finito, ancora nel piano come fatto (%s)' % (cod, b['U1']))
        ok(abs(b['U2'][0] - a['U2'][0] / 2) <= 5 and b['U2'] == c['U2'] and b['U2'][1:] == a['U2'][1:], 'F1 %s: lezione a metà → metà dei minuti, uguale al secondo ricalcolo (%s → %s → %s)' % (cod, a['U2'], b['U2'], c['U2']))
        ok(b['U3'] == c['U3'] == a['U3'] and b['U5'] == a['U5'] and b['U6'] == a['U6'], 'F1 %s: creati e mai svolti, o senza argomento certo, non cambiano niente (%s, %s)' % (cod, b['U3'], b['U5']))
        ok(b['U4'][:2] == a['U4'][:2] and b['U4'] == c['U4'] and all(0 < y < x for x, y in zip(a['U4'][2:], b['U4'][2:])), 'F1 %s: 5 domande su 10 → metà di applicazione e transfer (%s → %s)' % (cod, a['U4'], b['U4']))
        ctx.close()

    ctx, pg, s = caso(); a = pg.evaluate("() => daFare('U1', 1)"); pg.evaluate("() => lez('U1', 4, 3)"); pg.evaluate("ric"); f = pg.evaluate("() => daFare('U1', 1)")
    pg.evaluate("() => V('U1', 1).forEach(v => Studio.segnaStepAMano(v.k, P(), false))"); pg.evaluate("ric"); b = pg.evaluate("() => daFare('U1', 1)"); pg.evaluate("ric"); c = pg.evaluate("() => daFare('U1', 1)")
    ok(f == 0 and a == b == c > 0, 'F2 «Segna da fare» vince sulla lezione finita, per due ricalcoli (%s → %s → %s, %s)' % (a, f, b, c)); ctx.close()

    ctx, pg, s = caso(); a = pg.evaluate("() => daFare('U1', 3)"); pg.evaluate("() => quiz('U1', 10, 10)"); pg.evaluate("ric"); f = pg.evaluate("() => daFare('U1', 3)"); pg.evaluate("() => Stato.elimina('qc-U1')"); pg.evaluate("ric"); b = pg.evaluate("() => [daFare('U1', 3), V('U1', 3).some(v => v.mat)]")
    ok(f == 0 and b == [a, False], 'F9 quiz eliminato dopo: al ricalcolo l’argomento torna da fare (%s → %s → %s)' % (a, f, b)); ctx.close()

    # F10 lezione saltata all'ultima parte: contano solo le parti aperte (hanno il testo) o con una risposta
    ctx, pg, s = caso(); r = pg.evaluate("""async () => { await caricaChunk('studio-nuovo.js', () => typeof Materiali !== 'undefined'); const f = (testi, pos, risposte = []) => { lez('U1', 5, pos); const z = structuredClone(Stato.prendi('lz-U1')); z.schermate.forEach((x, i) => { x.testo = testi.includes(i) ? 't' : ''; if (risposte.includes(i)) x.domande = [{ q: 'q', giusta: 'g', esiti: [0] }]; }); Stato.salva(z, true); const m = Materiali.tutto().l.find(x => x.id === 'lz-U1'); return m.f.n; };
      return [f([0, 4], 4), f([0, 1, 2, 3, 4], 4), f([0], 0), f([0, 1, 2], 2), f([0, 1, 2, 3, 4], 0, [0, 1, 2])]; }""")
    ok(r == [1, 5, 0, 2, 3], 'F10 parti viste su 5: saltata alla fine 1, letta tutta 5, appena creata 0, alla terza 2, riportata all’inizio con 3 risposte 3 (%s)' % r); ctx.close()

    ctx, pg, s = caso(); pg.evaluate("() => { ['U1', 'U2', 'U3'].forEach(u => { timer(V(u, 1)[0].k, 10); lez(u, 4, 3); }); }"); pg.evaluate("ric")
    r = pg.evaluate("() => { const x = AdattaPiano.stato(P()); return [x.ritmo, x.misurati, P().ritmo || 1, daFare('U1', 1)]; }"); ok(r == [1, 0, 1, 0] and pg.evaluate("() => Stato.tutti('progresso').length") == 0, 'F3 3 lezioni riconosciute con 10 min di timer: il ritmo resta ×1 e nessuna spunta scritta nei dati (%s)' % r); ctx.close()
    ctx, pg, s = caso(); r = pg.evaluate("() => { const t = V('U1', 1), tot = t.reduce((a, v) => a + v.min, 0); timer(t[0].k, tot * .4); lez('U1', 4, 2); return tot; }"); pg.evaluate("ric"); q = pg.evaluate("() => daFare('U1', 1)")
    ok(abs(q - r / 2) <= 5, 'F4 timer 40%% e lezione 50%%: resta metà, non il 10%% (%s su %s)' % (q, r)); ctx.close()

    # F5 dal foglio vero: 90 argomenti in 20 giorni, gradino 6 con una quota piccola → alcuni fuori
    ctx, pg, s = caso(n=90, giorni=20, opz={'gradino': 6, 'quota': .3, 'gruppo': ['ai-rf', 'ai-altro']})
    ok(s['g'] == 6 and s['fuori'] > 0, 'F5 si parte dal gradino 6 con %s argomenti fuori' % s['fuori'])
    pg.evaluate("ric"); g = pg.evaluate("() => [P().gradino && P().gradino.g, P().vincoliAI.gradino]"); ok(g == [6, 6], 'F5 niente di cambiato: il gradino resta (%s)' % g)
    def foglio(campo, valore):
        pg.evaluate("() => AdattaPiano.modifica(P())"); d = pg.locator('dialog[open]').last; d.locator('input[aria-label="%s"]' % campo).fill(valore)
        if FOTO: pg.screenshot(path=os.path.join(FOTO, 'ricalcola-%s.png' % campo.split()[0].lower()))
        rev = pg.evaluate("() => P().rev || 0"); d.locator('.foglio-testa button.forte').click(); return rev
    pg.evaluate("() => { const p = P(); p.vincoliAI.quota = undefined; p.vincoliAI.gruppo = undefined; PianiAI.salvaPiano(p); }")
    rev = foglio('Data obiettivo', pg.evaluate("() => ymd(piuGiorni(oggi(), 120))")); pg.wait_for_function("r => (P().rev || 0) > r", arg=rev)
    x = pg.evaluate("() => ({ g: P().vincoliAI.gradino || 0, pg: P().gradino ? 1 : 0, u: P().unita.length, fuori: (P().unitaFuori || []).length, l1: new Set(P().giorni.flatMap(g => g.voci).filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS).map(v => v.uid)).size, s: document.documentElement.scrollWidth })")
    ok(x == {'g': 0, 'pg': 0, 'u': 90, 'fuori': 0, 'l1': 90, 's': 360}, 'F5 data spostata: gradino tolto, i 90 argomenti tornano tutti, ognuno con la lezione (%s)' % x); ctx.close()
    ctx, pg, s = caso(n=90, giorni=20, opz={'gradino': 6, 'quota': .3, 'gruppo': ['ai-rf', 'ai-altro']})
    foglio('Ore massime al giorno', '1'); pg.wait_for_selector('.pai-gradini'); ok(pg.evaluate("() => (P().rev || 0) === 0 && document.querySelectorAll('.pai-gradino').length === 7 && document.documentElement.scrollWidth <= 360"), 'F5 ore cambiate e non bastano: si apre la scala, il gradino 6 non si riapplica in silenzio')
    if FOTO: pg.screenshot(path=os.path.join(FOTO, 'ricalcola-scala.png'))
    ctx.close()

    # F6 fine del timer → «Ripianificare?»; de-load
    ctx, pg, s = caso(); pg.evaluate("() => { lez('U1', 4, 3); quiz('U1', 10, 10); carte('U1', 4, 4); void AdattaPiano.dopoTimer(V('U2', 1)[0].k, 10); }")
    pg.get_by_role('button', name='Non ancora').click(); pg.locator('dialog[open] button', has_text='↻ Ricalcola').click(); pg.wait_for_function("() => (P().rev || 0) === 1")
    ok(pg.evaluate("() => daFare('U1') === 0 && fatte('U1') > 0"), 'F6 dal timer: il lavoro svolto è riconosciuto'); ctx.close()
    ctx, pg, s = caso(); pg.evaluate("() => { lez('U1', 4, 3); quiz('U1', 10, 10); carte('U1', 4, 4); }")
    r = pg.evaluate("async () => { const d = Pianificatore.attivaDeload(P(), { oggi: ymd(oggi()), motivo: 'prova' }); const x = await AdattaPiano.ricalcola(d, undefined, { vivo: () => true }); return [x, P().rev, daFare('U1')]; }"); ok(r == [True, 1, 0], 'F6 de-load: il lavoro svolto è riconosciuto (%s)' % r); ctx.close()

    ctx, pg, s = caso('ECO', 'Economics'); a = pg.evaluate(MIN); pg.evaluate("ric"); b = pg.evaluate(MIN); n = pg.evaluate("() => Stato.tutti('progresso').length"); ok(a == b and n == 0, 'F7 senza materiali: stessi minuti da fare e nessuna spunta scritta (%s)' % n); ctx.close()
    br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
