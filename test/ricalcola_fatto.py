"""23/12/2026, «Ricalcola» passo 1 nell'app (segnalazione dell'utente: 45 argomenti tolti dal piano). 360 px, servizi AI e Drive spenti.
- F1 lezione finita, quiz risposto e carte viste contano senza spunta né timer: restano nel piano come fatti e non tornano da fare; creati ma mai
  aperti valgono 0; un materiale senza argomento certo non conta; lezione a metà = metà dei minuti, anche al secondo «Ricalcola».
- F2 «Segna da fare» dell'utente vince sul lavoro di prima, anche al ricalcolo dopo; il lavoro svolto dopo il segno conta.
- F3 le voci riconosciute non entrano nel ritmo; F4 timer e lezione sulla stessa voce: il massimo, non la somma.
- F5 gradino salvato: resta se non cambia niente, si rifà la stima se cambiano ore o data, e gli argomenti fuori tornano nel piano.
- F6 «Ripianificare?» a fine timer e il de-load passano dalla stessa funzione; F7 un piano senza materiali si ricalcola come prima.
- F9 quiz eliminato dopo: l'argomento resta riconosciuto; F11 le parti viste si salvano (10 s o una risposta), la lezione vera.
- F10 una lezione saltata all'ultima parte non risulta finita.
- F8 studio-nuovo.js si carica solo al ricalcolo.
Biologia in italiano ed economia in inglese, dati inventati. Uso: python3 test/ricalcola_fatto.py"""
import os
from playwright.sync_api import sync_playwright
from comune_ricalcola import CREA
from comune import conferma_ricalcolo, ricalcolo_pronto, servi, ruolo_url, chiudi_rete

QUI = os.path.dirname(os.path.abspath(__file__))
srv, BASE = servi(os.environ.get('IMC_TEST_DIST') or os.path.join(QUI, '..', 'dist'))
FOTO = os.environ.get('RIC_FOTO')
err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)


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

    ctx, pg, s = caso(); pg.evaluate("() => quiz('U1', 10, 10)"); pg.evaluate("ric"); pg.evaluate("() => Stato.elimina('qc-U1')"); pg.evaluate("ric"); b = pg.evaluate("() => [daFare('U1', 3), V('U1', 3).some(v => v.mat)]")
    ok(b == [0, True], 'F9 quiz eliminato dopo: lo studio c’è stato, l’argomento resta riconosciuto (%s)' % b)
    pg.clock.fast_forward(60000); pg.evaluate("() => V('U1', 3).forEach(v => Studio.segnaStepAMano(v.k, P(), false))"); pg.evaluate("ric"); c = pg.evaluate("() => daFare('U1', 3)"); pg.clock.fast_forward(60000); pg.evaluate("() => { quiz('U1', 10, 10, 'qc-nuovo'); for (let i = 0; i < 10; i++) { const q = Stato.prendi('sq-qc-nuovo-' + i); Stato.salva({ ...q, ultima: ymd(oggi()) }, true); } }"); pg.evaluate("ric"); d = pg.evaluate("() => daFare('U1', 3)")
    ok(c == 32 and d == 0, 'F2 rimesso da fare resta da fare; un quiz nuovo fatto dopo torna a contare (%s → %s)' % (c, d)); ctx.close()

    # F10 parti viste: un insieme salvato che cresce soltanto; lezioni di prima senza il campo
    ctx, pg, s = caso(); r = pg.evaluate("""() => { const f = (testi, pos, risposte = [], vista = []) => { lez('U1', 5, pos); const z = structuredClone(Stato.prendi('lz-U1')); z.schermate.forEach((x, i) => { x.testo = testi.includes(i) ? 't' : ''; if (risposte.includes(i)) x.domande = [{ q: 'q', giusta: 'g', esiti: [0] }]; if (vista.length) x.vista = vista[i]; }); return partiViste(z).filter(Boolean).length; };
      const T = [0, 1, 2, 3, 4]; return [f([0, 4], 4), f(T, 4), f([0], 0), f([0, 1, 2], 2), f(T, 0, [0, 1, 2]), f(T, 4, [], [0, 0, 0, 0, 0]), f(T, 0, [], [9, 9, 9, 9, 9]), f(T, 0, [2], [9, 0, 0, 0, 0])]; }""")
    ok(r == [1, 5, 0, 2, 3, 0, 5, 2], 'F10 su 5 parti: di prima saltata 1, letta tutta 5, appena creata 0, alla terza 2, con 3 risposte 3; nuova saltata alla fine 0, letta e riportata all’inizio 5, una vista e una risposta 2 (%s)' % r)
    r = pg.evaluate("""() => { const z = v => ({ id: 'lz-a', type: 'lezione', v: 1, updatedAt: 10, fileId: 'l', pagine: [1], titolo: 't', livello: 'media', pos: 0, schermate: v.map((x, i) => ({ concetto: 'c' + i, pagine: [1], testo: 't', livello: 'media', domande: [], ...(x == null ? {} : { vista: x }) })) }), u = (a, b) => (UnioneLz.unisci(z(a), z(b)) || z(a)).schermate.map(s => s.vista);
      return [u([5, 0, 0], [0, 7, 0]), u([0, 7, 0], [5, 0, 0]), u([null, 3], [4, null]), u([9, 9], [2, 2])]; }""")
    ok(r == [[5, 7, 0], [5, 7, 0], [4, 3], [9, 9]], 'F10 due dispositivi: si tengono le parti viste di tutti e due, in qualunque ordine (%s)' % r); ctx.close()

    # F11 dal foglio della lezione vero: 10 s = vista, saltata no; riaperta «Dall'inizio» resta finita
    ctx, pg, s = caso(); pg.evaluate("() => { lez('U1', 3, 0, 'lz-' + impronta('lib-x|1,2')); const z = structuredClone(Stato.prendi('lz-' + impronta('lib-x|1,2'))); z.schermate.forEach(x => { x.vista = 0; }); Stato.salva(z, true); Stato.salva({ id: 'lib-x', type: 'libro', updatedAt: 0, nome: 'Libro', materia: 'BIO', pdf: [] }, true); }")
    APRI = "o => caricaFontiStudio().then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined')).then(() => { const z = Stato.prendi('lz-' + impronta('lib-x|1,2')); return Lezione.apri(z.fileId, z.pagine, { titolo: 'x', piano: z.piano, ...o }); })"
    viste = "() => partiViste(Stato.prendi('lz-' + impronta('lib-x|1,2'))).map(x => x ? 1 : 0)"
    pg.evaluate(APRI, {}); pg.wait_for_selector('.lz-nav'); av = pg.locator('.lz-nav .btn', has_text='Avanti'); pg.clock.run_for(11000); av.click(); pg.clock.run_for(2000); av.click(); pg.clock.run_for(11000); a = pg.evaluate(viste)
    pg.locator('.lz-nav .btn', has_text='Indietro').click(); pg.clock.run_for(11000); b = pg.evaluate(viste); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())")
    pg.evaluate("ric"); f = pg.evaluate("() => daFare('U1', 1)"); pg.evaluate(APRI, {'inizio': True}); pg.wait_for_selector('.lz-nav'); pg.clock.run_for(1000); pg.evaluate("() => document.querySelectorAll('dialog[open]').forEach(d => d.close())"); c = pg.evaluate(viste); pg.evaluate("ric"); g = pg.evaluate("() => daFare('U1', 1)")
    ok(a == [1, 0, 1] and b == [1, 1, 1] and c == [1, 1, 1] and f == g == 0, 'F11 la parte saltata in 2 s non conta (%s), riletta sì (%s); «Dall’inizio» non toglie niente (%s, da fare %s → %s)' % (a, b, c, f, g)); ctx.close()

    ctx, pg, s = caso(); pg.evaluate("() => { ['U1', 'U2', 'U3'].forEach(u => { timer(V(u, 1)[0].k, 10); lez(u, 4, 3); }); }"); pg.evaluate("ric")
    r = pg.evaluate("() => { const x = AdattaPiano.stato(P()); return [x.ritmo, x.misurati, P().ritmo || 1, daFare('U1', 1)]; }"); ok(r == [1, 0, 1, 0] and pg.evaluate("() => Stato.tutti('progresso').length") == 0, 'F3 3 lezioni riconosciute con 10 min di timer: il ritmo resta ×1 e nessuna spunta scritta nei dati (%s)' % r); ctx.close()
    ctx, pg, s = caso(); r = pg.evaluate("() => { const t = V('U1', 1), tot = t.reduce((a, v) => a + v.min, 0); timer(t[0].k, tot * .4); lez('U1', 4, 2); return tot; }"); pg.evaluate("ric"); q = pg.evaluate("() => daFare('U1', 1)")
    ok(abs(q - r / 2) <= 5, 'F4 timer 40%% e lezione 50%%: resta metà, non il 10%% (%s su %s)' % (q, r)); ctx.close()

    # F5 dal foglio vero: 90 argomenti in 20 giorni, gradino 6 con una quota piccola → alcuni fuori
    ctx, pg, s = caso(n=90, giorni=20, opz={'gradino': 6, 'quota': .3, 'gruppo': ['ai-rf', 'ai-altro']})
    ok(s['g'] == 6 and s['fuori'] > 0, 'F5 si parte dal gradino 6 con %s argomenti fuori' % s['fuori'])
    pg.evaluate("ric"); g = pg.evaluate("() => [P().gradino && P().gradino.g, P().vincoliAI.gradino]"); ok(g == [6, 6], 'F5 niente di cambiato: il gradino resta (%s)' % g)
    def foglio(css, valore):
        pg.evaluate("() => AdattaPiano.modifica(P())"); ricalcolo_pronto(pg); pg.locator('.ric ' + css).first.fill(valore); pg.locator('.ric ' + css).first.dispatch_event('change'); pg.wait_for_selector('.ric-attesa'); ricalcolo_pronto(pg)
    pg.evaluate("() => { const p = P(); p.vincoliAI.quota = undefined; p.vincoliAI.gruppo = undefined; PianiAI.salvaPiano(p); }")
    foglio('input[type=date]', pg.evaluate("() => ymd(piuGiorni(oggi(), 120))")); conferma_ricalcolo(pg)
    x = pg.evaluate("() => ({ g: P().vincoliAI.gradino || 0, pg: P().gradino ? 1 : 0, u: P().unita.length, fuori: (P().unitaFuori || []).length, l1: new Set(P().giorni.flatMap(g => g.voci).filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS).map(v => v.uid)).size, s: document.documentElement.scrollWidth })")
    ok(x == {'g': 0, 'pg': 0, 'u': 90, 'fuori': 0, 'l1': 90, 's': 360}, 'F5 data spostata: gradino tolto, i 90 argomenti tornano tutti, ognuno con la lezione (%s)' % x); ctx.close()
    ctx, pg, s = caso(n=90, giorni=20, opz={'gradino': 6, 'quota': .3, 'gruppo': ['ai-rf', 'ai-altro']})
    foglio('input[aria-label="Ore al giorno"]', '1'); x = pg.evaluate("() => [P().rev || 0, document.querySelector('.pai-gradino[data-g=\"6\"] .pai-g-stato').textContent, document.querySelectorAll('.pai-gradino[aria-pressed=true]').length, document.documentElement.scrollWidth]")
    ok(x[0] == 0 and 'scelto l’altra volta' in x[1] and x[2:] == [0, 360], 'F5 ore cambiate e non bastano: la scala si apre, il gradino 6 di prima è segnato ma non scelto da solo (%s)' % x); ctx.close()

    # F6 fine del timer → «Ripianificare?»; de-load
    ctx, pg, s = caso(); pg.evaluate("() => { lez('U1', 4, 3); quiz('U1', 10, 10); carte('U1', 4, 4); void AdattaPiano.dopoTimer(V('U2', 1)[0].k, 10); }")
    pg.get_by_role('button', name='Non ancora').click(); pg.locator('dialog[open] button', has_text='↻ Ricalcola').click(); conferma_ricalcolo(pg); pg.wait_for_function("() => (P().rev || 0) === 1")
    ok(pg.evaluate("() => daFare('U1') === 0 && fatte('U1') > 0"), 'F6 dal timer: il lavoro svolto è riconosciuto'); ctx.close()
    ctx, pg, s = caso(); pg.evaluate("() => { lez('U1', 4, 3); quiz('U1', 10, 10); carte('U1', 4, 4); }")
    r = pg.evaluate("async () => { const d = Pianificatore.attivaDeload(P(), { oggi: ymd(oggi()), motivo: 'prova' }); const x = await AdattaPiano.ricalcola(d, undefined, { vivo: () => true }); const gg = P().giorni.map(g => g.data); return [x, P().rev, daFare('U1'), gg.length - new Set(gg).size]; }"); ok(r == [True, 1, 0, 0], 'F6 de-load: il lavoro svolto è riconosciuto e nessun giorno compare due volte (%s)' % r); ctx.close()

    # F13 (28/12, trovato da G): con tutto fatto diceva «Ci sta tutto. Servono 2 h…» o «non entra nessun ripasso»; con le sole lezioni fatte i quiz restano, e non deve dire che è finita
    FRASI = "() => [document.querySelector('.ric-frase').innerText.replace(/\\s+/g, ' ').trim(), document.querySelector('.ric-esito > section').innerText, document.documentElement.scrollWidth]"
    for cod, nome in [('BIO', 'Biologia'), ('ECO', 'Economics')]:
        for livelli, togli, atteso in [([1, 2, 3, 4], False, 'Hai già fatto tutto: fino all’esame restano solo i ripassi.'), ([1, 2, 3, 4], True, 'Hai già fatto tutto.'), ([1], False, 'Ci sta tutto. Servono'), ([], False, 'Ci sta tutto. Servono')]:
            ctx, pg, s = caso(cod, nome, 5, 20); pg.evaluate("([l, togli]) => { for (const g of P().giorni) for (const v of g.voci) if (v.uid && (v.isRipassoFSRS ? togli : l.includes(v.livelloCognitivo))) Studio.segnaStepAMano(v.k, P(), true); if (togli) { const f = AdattaPiano.prepara; AdattaPiano.prepara = async (...a) => { const x = await f(...a); x.n?.giorni.forEach(g => { g.voci = g.voci.filter(v => !v.isRipassoFSRS || Studio.stepFatto(v.k, x.n)); }); return x; }; } }", [livelli, togli])
            pg.evaluate("() => AdattaPiano.modifica(P())"); ricalcolo_pronto(pg); f = pg.evaluate(FRASI)
            ok((f[0] == atteso if livelli == [1, 2, 3, 4] else f[0].startswith(atteso)) and ('non entra nessun ripasso' not in f[1]) and f[2] == 360, 'F13 %s, fatti i livelli %s%s: «%s»' % (cod, livelli, ', nessun ripasso rimasto' if togli else '', f[0][:70])); ctx.close()

    # F14 (28/12, trovato da G): una simulazione svolta nell'app non ha la spunta, ha il suo record (e lì sta anche la revisione dei suoi errori): resta nel piano al giorno in cui è stata fatta; quella mai svolta no
    for cod, nome in [('BIO', 'Biologia'), ('ECO', 'Economics')]:
        ctx, pg, s = caso(cod, nome)
        r = pg.evaluate("""() => { const p = structuredClone(P()), i = ymd(piuGiorni(oggi(), -1)), d = ymd(piuGiorni(oggi(), 3)), v = k => ({ k: 'X~rf~FIN~' + k, t: '📝 Simulazione d\\'esame', min: 120, speciale: true });
          p.giorni.unshift({ data: i, voci: [v('ieri'), v('saltata'), v('altrui')] }); p.giorni.find(g => g.data === ymd(oggi())).voci.push(v('rivista')); p.giorni.find(g => g.data === d).voci.push(v('anticipo')); PianiAI.salvaPiano(p);
          for (const [k, data, piano] of [['ieri', i, p.id], ['anticipo', ymd(oggi()), p.id], ['altrui', i, 'ai-altro']]) Stato.salva({ id: 'sim-' + k, type: 'simulazione', updatedAt: 0, data, ora: '10:00', fileId: 'app', nome: 'x', totale: 10, giuste: 7, pct: 70, piano, voce: 'X~rf~FIN~' + k, ...(k === 'ieri' ? { rivista: { g: ymd(oggi()), k: 'X~rf~FIN~rivista' } } : {}) }, true); return [i, ymd(oggi())]; }""")
        for giro in (1, 2):
            pg.evaluate("ric"); x = pg.evaluate("() => P().giorni.flatMap(g => g.voci.filter(v => v.k.startsWith('X~rf~')).map(v => [g.data, v.k.slice(9)]))")
            ok(sorted(x) == sorted([[r[0], 'ieri'], [r[1], 'anticipo'], [r[1], 'rivista']]), 'F14 %s, ricalcolo %d: le simulazioni svolte restano al giorno in cui le hai fatte (%s)' % (cod, giro, x))
        ctx.close()
    # F15 (28/12): un piano come quello di chi ha l'esame l'11/01, creato a 17 o 18 giorni e ricalcolato il 28/12 con lezioni e un quiz già fatti: niente di fatto si perde o si sposta, e la settimana finale torna
    PIANO15 = "() => ({ fatte: P().giorni.flatMap(g => g.voci.filter(v => Studio.stepFatto(v.k, P())).map(v => [g.data, v.k, v.min])), fin: Object.fromEntries(P().giorni.flatMap(g => g.voci.filter(v => /~FIN~/.test(v.k)).map(v => [g.data, v.t.slice(0, 2)]))), n: P().giorni.length })"
    for cod, nome in [('BIO', 'Biologia'), ('ECO', 'Economics')]:
        for creato in ('2026-12-24', '2026-12-25'):
            ctx = br.new_context(viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True); pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e)))
            pg.clock.install(time=creato + 'T07:00:00+01:00'); pg.goto(ruolo_url(BASE + 'index.html', 'owner')); pg.wait_for_selector('.tabbar'); pg.evaluate(CREA, [cod, nome, 6, 18 if creato.endswith('24') else 17, {}])
            pg.evaluate("() => { const v = P().giorni.flatMap(g => g.data < '2026-12-28' ? g.voci.filter(v => v.uid && !v.isRipassoFSRS) : []), l = v.filter(x => x.livelloCognitivo === 1).slice(0, 3), q = v.filter(x => x.livelloCognitivo === 3 && l.some(y => y.uid === x.uid)).slice(0, 1); window.__q = q.length; [...l, ...q].forEach(x => Studio.segnaStepAMano(x.k, P(), true)); }")
            q = pg.evaluate('() => window.__q'); prima = pg.evaluate(PIANO15); pg.clock.set_system_time('2026-12-28T08:00:00+01:00'); pg.evaluate("ric"); dopo = pg.evaluate(PIANO15)
            ok(len(prima['fatte']) >= 3 and q == 1 and prima['fatte'] == dopo['fatte'], 'F15 %s creato il %s, ricalcolato il 28/12: le %d voci fatte (quiz compreso) restano al loro giorno' % (cod, creato, len(prima['fatte'])))
            ok({k: dopo['fin'].get(k) for k in ('2027-01-06', '2027-01-07', '2027-01-08', '2027-01-09')} == {'2027-01-06': '📚', '2027-01-07': '📚', '2027-01-08': '📝', '2027-01-09': '🔍'}, 'F15 %s: 6 e 7/01 quiz cumulativo, 8/01 simulazione, 9/01 revisione (%s)' % (cod, dopo['fin']))
            visto = []   # «Oggi» (6g.1.bt) dice le stesse cose del Piano
            for g in ('06', '08', '09'):
                pg.clock.set_system_time('2027-01-%sT09:00:00+01:00' % g); pg.evaluate("() => { document.querySelectorAll('dialog[open]').forEach(d => d.close()); UI.data = new Date(); vai('oggi'); }"); pg.wait_for_function("() => { const r = document.querySelector('.card.adesso'); return !!r && !/…/.test(r.innerText) && !!document.querySelector('.agenda-oggi'); }")
                visto.append(pg.evaluate("() => [[...document.querySelectorAll('.agenda-oggi .voce-titolo')].map(x => x.textContent.trim()).filter(t => /^(Quiz cumulativo|Simulazione|Revisione) · /.test(t)).map(t => t.split(' · ')[0]).join(), !/niente oggi/.test(document.querySelector('.og-riepilogo').innerText)]"))
            ok(visto == [['Quiz cumulativo', True], ['Simulazione', True], ['Revisione', True]], 'F15 %s: Oggi li nomina il 6, l’8 e il 9/01 (%s)' % (cod, visto)); ctx.close()

    # F16 (28/12, trovato da G): il giorno della simulazione è tutto occupato: prima spariva e basta, ora l'anteprima lo dice; liberato, torna e la frase no
    for cod, nome in [('BIO', 'Biologia'), ('ECO', 'Economics')]:
        ctx, pg, s = caso(cod, nome, 4, 19); g = pg.evaluate("() => { const d = ymd(piuGiorni(oggi(), 16)); Stato.salva({ id: 'imp-x', type: 'evento', updatedAt: 0, titolo: 'Viaggio', inizio: d + 'T07:00', fine: d + 'T23:30', tuttoIlGiorno: false }); return d; }")
        def anteprima(): pg.evaluate("() => AdattaPiano.modifica(P())"); ricalcolo_pronto(pg); t = pg.locator('.ric-esito').inner_text(); w = pg.evaluate('() => document.documentElement.scrollWidth'); conferma_ricalcolo(pg); return t, w, pg.evaluate("g => P().giorni.flatMap(x => x.data >= g ? x.voci.filter(v => /~FIN~/.test(v.k)).map(v => v.t.slice(0, 2)) : []).slice(0, 2)", g)
        a = anteprima(); pg.evaluate("() => { Stato.elimina('imp-x'); }"); b = anteprima(); F = 'L’8 gennaio non c’è posto per la simulazione da 120 minuti. Libera un po’ di tempo quel giorno, poi ricalcola.'
        ok(g == '2027-01-08' and F in a[0] and a[1] == 360 and '📝' not in a[2] and '🔍' not in a[2] and F not in b[0] and b[2] == ['📝', '🔍'], 'F16 %s: la simulazione senza posto si dice, e liberando il giorno torna (%s → %s)' % (cod, a[2], b[2])); ctx.close()

    # F12 (6g.1.bq, trovato da D): le voci senza argomento (offloading, ripasso cumulativo, dip) già spuntate sparivano dal piano al primo ricalcolo; quelle non fatte se ne vanno come prima
    for cod, nome in [('BIO', 'Biologia'), ('ECO', 'Economics')]:
        ctx, pg, s = caso(cod, nome)
        r = pg.evaluate("""() => { const p = structuredClone(P()), o = ymd(oggi()), i = ymd(piuGiorni(oggi(), -1)), v = (k, x) => ({ k: 'X~rf~' + k, t: k, min: 30, speciale: true, ...x });
          p.giorni.unshift({ data: i, voci: [v('OFF~ieri', { isOffloading: true }), v('OFF~no', { isOffloading: true }), v('FIN~ieri')] }); const g = p.giorni.find(x => x.data === o); g.voci.push(v('OFF~oggi', { isOffloading: true })); PianiAI.salvaPiano(p);
          const k = P().giorni.flatMap(x => x.voci).filter(x => x.speciale && x.data !== o).map(x => x.k); ['OFF~ieri', 'FIN~ieri', 'OFF~oggi'].forEach(x => Studio.segnaStepAMano('X~rf~' + x, P(), true)); return [i, o, k.length]; }""")
        for giro in (1, 2):
            pg.evaluate("ric"); x = pg.evaluate("() => { const l = P().giorni.flatMap(g => g.voci.map(v => [g.data, v.k])); return { rev: P().rev, l: l.filter(y => y[1].startsWith('X~rf~')), doppie: l.length - new Set(l.map(y => y[1])).size }; }")
            ok(sorted(x['l']) == sorted([[r[0], 'X~rf~OFF~ieri'], [r[0], 'X~rf~FIN~ieri'], [r[1], 'X~rf~OFF~oggi']]) and x['doppie'] == 0, 'F12 %s, ricalcolo %d: restano al loro giorno le voci speciali spuntate, una volta sola; quella non fatta no (%s)' % (cod, giro, x))
        ctx.close()
    ctx, pg, s = caso('ECO', 'Economics'); a = pg.evaluate(MIN); pg.evaluate("ric"); b = pg.evaluate(MIN); n = pg.evaluate("() => Stato.tutti('progresso').length"); ok(a == b and n == 0, 'F7 senza materiali: stessi minuti da fare e nessuna spunta scritta (%s)' % n); ctx.close()
    br.close()
print('\n' + ('TUTTO OK' if not err else '%d ERRORI' % len(err)))
raise SystemExit(1 if err else 0)
