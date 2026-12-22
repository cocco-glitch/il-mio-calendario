"""«Studio unico», pezzo 1 (22/12/2026): la lettura unica dei materiali per unità del piano (studio-nuovo.js, Materiali).
- U1 ogni tipo al suo piano e alla sua unità (due piani con le stesse sigle U1, U2), anche dopo «Ricalcola»; il resto senza argomento, mai perso né doppio;
- U2 i quattro stati: manca, da riprendere, a posto, per ogni tipo, e la frase per lo screen reader; carte mai viste = da riprendere; un quiz senza domande non conta;
- U3 lezione senza legame ritrovata dalle pagine; due unità con le stesse pagine: nessuna; U4 sola lettura, risposta memorizzata finché i dati non cambiano;
- U5 tempo: 4 piani da 40 unità, 4.000 carte, 400 appunti, 120 quiz. Quattro materie, IT e EN, dati sintetici, rete chiusa."""
from playwright.sync_api import sync_playwright
from comune import servi, ruolo_url, chiudi_rete
srv, BASE = servi(); err = []
def ok(c, m):
    print(('  ok  ' if c else ' FAIL ') + m)
    if not c: err.append(m)
BANCO = r"""async () => { await Studio.pronto(); await caricaChunk('studio-nuovo.js', () => typeof Materiali !== 'undefined'); const o = oggi();
  const T = window.T = { s: r => Stato.salva({ updatedAt: 0, ...r }, true),
    piano: (pid, cod, unita, rev) => { const liv = (u, L, n) => ({ k: cod + '~' + pid + '~' + u.uid + '~L' + L + '-1' + (rev ? '.r' + rev : ''), t: u.titolo + ' · L' + L, uid: u.uid, livelloCognitivo: L, min: 40, ...(u.fileId ? { sorgenteRef: { fileId: u.fileId, pagine: u.pagine } } : {}) });
      PianiAI.salvaPiano({ formato: 'pacchetto-studio', tipo: 'piano', id: 'ai-' + pid, titolo: pid, giorni: unita.map((u, i) => ({ data: ymd(piuGiorni(o, i)), voci: [liv(u, 1), liv(u, 2)] })), unita,
        vincoliAI: { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ymd(piuGiorni(o, 60)), livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: [], maxOreGiorno: 3 } }); },
    u: (uid, titolo, fileId, pagine) => ({ uid, titolo, prereq: [], densita: 3, minutiBase: 80, concettiChiave: [], ...(fileId ? { fileId, pagine } : {}) }),
    quiz: (id, x, dom, es) => { T.s({ id, type: 'qcreato', titolo: id, argomento: id, materia: 'B', cosa: 'x', fonti: [], creato: '2026-12-20', modelli: [], scartate: 0, domande: Array.from({ length: dom }, (_, i) => ({ id: id + '-' + i, sk: id, q: 'q' + i, tipo: 'Teorica', o: ['a', 'b'], g: 0 })), ...x });
      es.forEach((e, i) => T.s({ id: 'sq-' + id + '-' + i, type: 'statq', sk: id, n: 1, ok: +e, ultima: '2026-12-20', esito: !!e })); },
    mazzo: (id, nome, carte, x = {}) => { T.s({ id, type: 'mazzo', nome, ...x }); carte.forEach((due, i) => { const c = id + '-c' + i; T.s({ id: c, type: 'carta', mazzo: id, f: 'f' + i, r: 'r' + i, tipo: 'base' }); if (due != null) T.mem.push([c, due]); }); }, mem: [],
    lez: (l, pag, pos, x = {}) => T.s({ id: 'lz-' + l + pag.join('-') + (x.titolo || ''), type: 'lezione', v: 1, fileId: l, pagine: pag, titolo: 'lz ' + l, livello: 'media', pos, schermate: [1, 2, 3].map(i => ({ concetto: 'c' + i, pagine: [pag[0]], testo: 't', livello: 'media', domande: [] })), ...x }),
    foto: () => JSON.stringify(Stato.esporta().map(r => [r.id, r.updatedAt]).sort()), st: u => Materiali.stato(u), chi: u => Materiali.dellUnita(u).map(m => m.id).sort() };
  const lib = (id, materia, pdf) => T.s({ id, type: 'libro', nome: id, materia, fonte: 'auto', mappa: null, pdf: [{ nome: pdf, id: pdf, versione: 'v', pagine: 300 }] });
  lib('lib-bio', 'Biologia', 'pdfB'); lib('lib-eco', 'Economics', 'pdfE');
  T.bio = [T.u('U1', 'Membrana', 'pdfB', [1, 3]), T.u('U2', 'Ciclo cellulare', 'pdfB', [10, 12]), T.u('U3', 'Mitosi')]; T.eco = [T.u('U1', 'Market equilibrium', 'pdfE', [1, 3]), T.u('U2', 'Elasticity', 'pdfE', [20, 22]), T.u('U3', 'Elasticity again', 'pdfE', [20, 22])];
  T.piano('bio', 'B', T.bio); T.piano('eco', 'E', T.eco); T.piano('sto', 'S', [T.u('U1', 'La Restaurazione')]); T.piano('phy', 'F', [T.u('U1', 'Kinematics')]); }"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(bypass_csp=True, viewport={'width': 360, 'height': 780}, locale='it-IT', timezone_id='Europe/Rome', service_workers='block'); chiudi_rete(ctx, forza=True)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: err.append('pageerror: ' + str(e))); pg.goto(ruolo_url(BASE + 'index.html', 'ospite')); pg.wait_for_selector('.tabbar'); pg.evaluate(BANCO)
    vuoto = pg.evaluate("() => [T.st('bio~U1'), Materiali.aParole(T.st('bio~U1')), Materiali.tutto().l.length]")
    ok(vuoto == [{'lez': 0, 'quiz': 0, 'carte': 0, 'app': 0}, 'Lezione da creare, quiz da creare, carte da creare, appunti nessuno', 0], 'U2 niente ancora: tutto manca, detto a parole (%s)' % vuoto)
    pg.evaluate("""() => { const o = ymd(oggi()), dopo = ymd(piuGiorni(oggi(), 5));
      T.quiz('qc-b1', { pianoId: 'ai-bio', voceId: 'B~bio~U1~L1-1', uid: 'U1' }, 3, [1, 1, 1]); T.quiz('qc-e1', { pianoId: 'ai-eco', voceId: 'E~eco~U1~L1-1' }, 3, [1, 0, 1]); T.quiz('qc-b2', { pianoId: 'ai-bio', uid: 'U2' }, 4, []);
      T.quiz('qc-libero', {}, 2, [1]); T.quiz('qc-morto', { pianoId: 'ai-via', uid: 'U1' }, 2, []); T.quiz('qc-corso', { pianoId: 'ai-bio', uid: 'U3' }, 0, []);
      T.mazzo(mazzoPiano('ai-bio', 'U1'), 'Membrana', [dopo, dopo], { padre: mazzoPiano('ai-bio') }); T.mazzo(mazzoPiano('ai-bio'), 'bio', []); T.mazzo(mazzoPiano('ai-bio', 'U2'), 'Ciclo', [null, dopo]); T.mazzo(mazzoPiano('ai-eco', 'U1'), 'Market', [dopo, o]); T.mazzo('mz-mio', 'Vocabulary', [null]);
      const V = Carte.voci(); for (const [c, due] of T.mem) { const v = V.find(x => x.c.id === c); T.s({ id: 'm-' + c, type: 'memoria', er: 'x', due, ultimo: '2026-12-10', s: 5, d: 5 }); }
      const vera = Carte.mem; Carte.mem = v => T.mem.find(x => x[0] === v.c.id && x[1]) ? Stato.prendi('m-' + v.c.id) : undefined;
      T.lez('lib-bio', [1, 2, 3], 2, { piano: 'B~bio~U1~L1-1' }); T.lez('lib-eco', [1, 2, 3], 1); T.lez('lib-eco', [20, 21, 22], 0); T.lez('lib-bio', [50, 51], 0); T.lez('lib-bio', [10, 11, 12], 2, { titolo: 'buco', schermate: [{ concetto: 'c', pagine: [10], testo: '', livello: 'media', domande: [] }] });
      T.s({ id: 'ap-b1', type: 'appunto', titolo: 'Pompe', testo: 'x', sub: 'B~bio~U1~L2-1', subMano: 1 }); T.s({ id: 'ap-e-vecchio', type: 'appunto', titolo: 'Market equilibrium · L1 Comprensione', testo: 'x' }); T.s({ id: 'ap-libero', type: 'appunto', titolo: 'Domande per il tutor', testo: 'x' });
      T.s({ id: 'mp-s', type: 'mappa', titolo: 'Vienna', unita: 'S~sto~U1', nodi: [], legami: [] }); T.s({ id: 'mp-f', type: 'mappa', titolo: 'Kinematics', nodi: [], legami: [] }); T.s({ id: 'mp-libera', type: 'mappa', titolo: 'Sogni', nodi: [], legami: [] }); }""")
    chi = pg.evaluate("() => Object.fromEntries(['bio~U1', 'bio~U2', 'bio~U3', 'eco~U1', 'eco~U2', 'eco~U3', 'sto~U1', 'phy~U1', ''].map(u => [u, T.chi(u)]))")
    atteso = {'bio~U1': ['ap-b1', 'lz-lib-bio1-2-3', 'mz-pg-ai-bio-U1', 'qc-b1'], 'bio~U2': ['lz-lib-bio10-11-12buco', 'mz-pg-ai-bio-U2', 'qc-b2'], 'bio~U3': ['qc-corso'], 'eco~U1': ['ap-e-vecchio', 'lz-lib-eco1-2-3', 'mz-pg-ai-eco-U1', 'qc-e1'],
              'eco~U2': [], 'eco~U3': [], 'sto~U1': ['mp-s'], 'phy~U1': ['mp-f'], '': ['ap-libero', 'lz-lib-bio50-51', 'lz-lib-eco20-21-22', 'mp-libera', 'mz-mio', 'qc-libero', 'qc-morto']}
    ok(chi == atteso, 'U1 ogni materiale nella sua unità, il resto senza argomento' + ('' if chi == atteso else ' ' + str({k: (chi[k], v) for k, v in atteso.items() if chi[k] != v})))
    tot = pg.evaluate("() => { const l = Materiali.tutto().l.map(m => m.id); return [l.length, new Set(l).size, ['qcreato', 'lezione', 'appunto', 'mappa'].reduce((n, t) => n + Stato.tutti(t).length, 0) + 4]; }")
    ok(tot[0] == tot[1] == tot[2], 'U1 nessuno perso, nessuno doppio (%s)' % tot)
    st = pg.evaluate("() => ['bio~U1', 'bio~U2', 'bio~U3', 'eco~U1', 'sto~U1'].map(u => Object.values(T.st(u)).join(''))")
    ok(st == ['2222', '1110', '0000', '1112', '0002'], 'U2 stati lezione-quiz-carte-appunti (%s)' % st)
    t = pg.evaluate("() => [Materiali.aParole(T.st('eco~U1')), ...['qc-b1', 'qc-e1', 'qc-b2', 'qc-libero', 'qc-corso', 'lz-lib-eco1-2-3', 'lz-lib-bio1-2-3', 'lz-lib-bio10-11-12buco', 'mz-pg-ai-eco-U1'].map(id => Materiali.tutto().l.find(m => m.id === id).sotto)]")
    ok(t == ['Lezione da riprendere, quiz da riprendere, carte da riprendere, appunti a posto', '3 domande · 3 giuste', '3 domande · 2 giuste', '4 domande · da fare', '2 domande · 1 giusta su 1', 'in preparazione', 'parte 2 di 3', '3 parti viste', 'da completare in Claude', '2 carte · 1 da ripassare'], 'U2 le righe dicono lo stato vero (%s)' % t)
    r = pg.evaluate("""() => { T.quiz('qc-b0', { pianoId: 'ai-bio', uid: 'U1' }, 0, []); const vuoto = T.st('bio~U1').quiz; T.quiz('qc-b3', { pianoId: 'ai-bio', uid: 'U1' }, 2, []); const due = T.st('bio~U1').quiz;
      T.lez('lib-bio', [80, 81], 1, { piano: 'B~bio~U3~L1-1.r4' }); T.s({ id: 'mp-s2', type: 'mappa', titolo: 'Vienna due', unita: 'S~sto~U1', nodi: [], legami: [] }); const x = [T.chi('bio~U3'), T.chi('sto~U1')]; for (const i of ['qc-b0', 'qc-b3', 'lz-lib-bio80-81', 'mp-s2']) Stato.elimina(i); return [vuoto, due, ...x]; }""")
    ok(r == [2, 1, ['lz-lib-bio80-81', 'qc-corso'], ['mp-s', 'mp-s2']], 'U2 due quiz: a posto solo se lo sono tutti, uno in preparazione non conta; lezione per voce su altre pagine, due mappe della stessa unità (%s)' % r)
    f0 = pg.evaluate("() => T.foto()"); r = pg.evaluate("() => { const a = Materiali.tutto(), b = Materiali.tutto(), x = a === b; T.quiz('qc-nuovo', { pianoId: 'ai-sto', uid: 'U1' }, 1, []); const y = Materiali.tutto() !== a && T.chi('sto~U1').includes('qc-nuovo'); Stato.elimina('qc-nuovo'); return [x, y, !T.chi('sto~U1').includes('qc-nuovo')]; }")
    ok(r == [True, True, True], 'U4 memorizzata finché i dati non cambiano, poi aggiornata (%s)' % r)
    pg.evaluate("() => { Materiali.tutto(); ['bio~U1', ''].forEach(T.chi); }"); f1 = pg.evaluate("() => T.foto().replace(/\\[\"[^\"]*qc-nuovo[^\\]]*\\],?/g, '')"); ok(f0.replace(',]', ']') == f1.replace(',]', ']'), 'U4 sola lettura: nessun record cambiato')
    pg.evaluate("() => T.piano('bio', 'B', T.bio, 2)"); r = pg.evaluate("() => T.chi('bio~U1')"); ok(r == atteso['bio~U1'], 'U1 dopo «Ricalcola» tutto resta all’unità (%s)' % r)

    ms = pg.evaluate("""() => { for (let k = 0; k < 4; k++) T.piano('g' + k, 'G', Array.from({ length: 40 }, (_, i) => T.u('U' + i, 'Argomento ' + k + '.' + i, 'pdfB', [i * 3 + 1, i * 3 + 3])));
      for (let i = 0; i < 400; i++) T.s({ id: 'apg' + i, type: 'appunto', titolo: 'Nota ' + i, testo: 'x', ...(i % 2 ? { sub: 'G~g' + i % 4 + '~U' + i % 40 + '~L1-1' } : {}) });
      for (let i = 0; i < 120; i++) T.quiz('qcg' + i, { pianoId: 'ai-g' + i % 4, uid: 'U' + i % 40 }, 10, [1, 0]);
      for (let i = 0; i < 160; i++) T.mazzo(mazzoPiano('ai-g' + i % 4, 'U' + i % 40) + (i > 159 ? i : ''), 'm' + i, Array(25).fill(null));
      const m = []; for (let i = 0; i < 5; i++) { T.s({ id: 'apg0', type: 'appunto', titolo: 'Nota ' + i, testo: 'x' }); const t = performance.now(); Materiali.tutto(); m.push(performance.now() - t); } return m.sort((a, b) => a - b)[2]; }""")
    ok(ms < 150, 'U5 lettura completa con archivio grande: %.0f ms (mediana di 5)' % ms)
    b.close()
print('\n' + ('TUTTO OK' if not err else '%d FALLITI: %s' % (len(err), err)))
raise SystemExit(1 if err else 0)
