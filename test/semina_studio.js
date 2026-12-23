/* Dati sintetici per i test di «Studio unico» (studio_nuovo*.py): due materie, IT e EN, due piani, quiz, carte, lezioni, appunti, mappa, esami. */
async () => { await Studio.pronto(); const o = oggi();
  const s = r => Stato.salva({ updatedAt: 0, ...r }, true), g = n => ymd(piuGiorni(o, n));
  const piano = (pid, cod, mat, unita, esame) => { const gg = []; unita.forEach((u, n) => [1, 2, 3].forEach(L => { const d = n * 2 + L - 3; let x = gg.find(y => y.data === g(d)); if (!x) gg.push(x = { data: g(d), voci: [] }); x.voci.push({ k: cod + '~' + pid + '~' + u.uid + '~L' + L + '-1', t: u.titolo + ' · L' + L + ' ' + ['', 'Comprensione', 'Memoria', 'Applicazione'][L], uid: u.uid, livelloCognitivo: L, min: 40 }); }));
    gg.sort((a, b) => a.data < b.data ? -1 : 1);
    s({ id: 'mat-' + cod, type: 'materia', codice: cod, nome: mat, colore: cod === 'FIS' ? '#0e9f6e' : '#6d5bd0' });
    PianiAI.salvaPiano({ formato: 'pacchetto-studio', tipo: 'piano', id: 'ai-' + pid, titolo: mat, origine: 'ai_neuro', giorni: gg, unita, vincoliAI: { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: g(esame), livelloPartenza: 'da_zero', livelloObiettivo: 4, finestreSettimanali: [], maxOreGiorno: 3 } });
    for (const x of gg) if (x.data < g(0)) for (const v of x.voci) Studio.segnaStepAMano(v.k, { id: 'ai-' + pid }, true); };
  const u = (uid, titolo) => ({ uid, titolo, prereq: [], densita: 3, minutiBase: 80, concettiChiave: [] });
  piano('fis', 'FIS', 'Fisiologia', [u('U1', 'Membrana e trasporto'), u('U2', 'Potenziale d’azione e canali voltaggio-dipendenti'), u('U3', 'Sinapsi e neurotrasmettitori'), u('U4', 'Contrazione muscolare')], 20);
  piano('eco', 'ECO', 'Economics', [u('U1', 'Market equilibrium'), u('U2', 'Elasticity')], 45);
  const quiz = (id, tit, pid, uid, es) => { s({ id, type: 'qcreato', titolo: tit, argomento: tit, materia: pid === 'fis' ? 'FIS' : 'ECO', voceId: (pid === 'fis' ? 'FIS' : 'ECO') + '~' + pid + '~' + uid + '~L1-1', pianoId: 'ai-' + pid, uid, cosa: 'x', fonti: [], creato: g(-3), modelli: [], scartate: 0,
      domande: es.map((e, i) => ({ id: id + '-' + i, sk: id, q: 'Domanda ' + (i + 1) + ' su ' + tit, t: 'mcq', lv: e[0], o: ['Giusta', 'Sbagliata A', 'Sbagliata B', 'Sbagliata C'], g: 0, e: 'Perché sì.' })) });
    es.forEach((e, i) => e[1] == null || s({ id: 'sq-' + id + '-' + i, type: 'statq', sk: id, n: 1, ok: e[1], ultima: g(-2), esito: !!e[1], neuro: { due: g(e[1] ? 4 : 0), s: e[1] ? 6 : 1.2, d: 5, ultimo: g(-2), tag: [] } }));
    const per = {}; es.forEach(e => { if (e[1] == null) return; const p = per[e[0]] = per[e[0]] || [0, 0]; p[0] += e[1]; p[1]++; });
    if (Object.keys(per).length) s({ id: 'prog-' + id, type: 'progresso', fatta: true, data: g(-2), punteggio: 60, deboli: Object.entries(per).map(([t, [a, b]]) => [t, a, b]) }); };
  const S = 'Sbarramento', A = 'Applicativo', T = 'Trabocchetto';
  quiz('qc-f1', 'Membrana e trasporto', 'fis', 'U1', [[S,1],[S,1],[S,1],[S,0],[S,1],[A,0],[A,0],[A,1],[A,0],[A,1],[T,1],[T,0]]);
  quiz('qc-f2', 'Potenziale d’azione', 'fis', 'U2', [[S,1],[S,1],[S,1],[S,1],[S,0],[A,0],[A,1],[A,0],[A,0],[A,0],[T,1],[T,1]]);
  quiz('qc-f3', 'Sinapsi', 'fis', 'U3', [[S,null],[A,null],[S,null]]); quiz('qc-e1', 'Market equilibrium', 'eco', 'U1', [[S,1],[S,1],[A,1],[A,1]]);
  const mazzo = (pid, uid, nome, n, due) => { const id = mazzoPiano('ai-' + pid, uid); s({ id, type: 'mazzo', nome, padre: mazzoPiano('ai-' + pid) }); for (let i = 0; i < n; i++) { const c = id + '-c' + i; s({ id: c, type: 'carta', mazzo: id, f: 'Fronte ' + i, r: 'Retro ' + i, tipo: 'base' }); if (due != null) s({ id: 'mem-cr-' + c, type: 'memoria', er: 'carta:' + c, due: g(i < due ? -1 : 6), ultimo: g(-6), s: i < due ? 2 : 14, d: 5, n: 3 }); } };
  s({ id: mazzoPiano('ai-fis'), type: 'mazzo', nome: 'Fisiologia' }); s({ id: mazzoPiano('ai-eco'), type: 'mazzo', nome: 'Economics' });
  mazzo('fis', 'U1', 'Membrana e trasporto', 14, 6); mazzo('fis', 'U2', 'Potenziale d’azione', 10, 8); mazzo('eco', 'U1', 'Market equilibrium', 8, 0); mazzo('fis', 'U3', 'Sinapsi', 6, null);
  s({ id: 'lib-f', type: 'libro', nome: 'Manuale di fisiologia', materia: 'Fisiologia', fonte: 'auto', mappa: null, pdf: [] });
  const lez = (id, tit, k, n, pos) => s({ id, type: 'lezione', v: 1, fileId: 'lib-f', pagine: [n * 10 + 1, n * 10 + 2], titolo: tit, livello: 'media', pos, piano: k, schermate: [1, 2, 3, 4].map(i => ({ concetto: 'c' + i, pagine: [n * 10 + 1], testo: 't', livello: 'media', domande: [] })) });
  lez('lz-1', 'Membrana e trasporto', 'FIS~fis~U1~L1-1', 1, 3); lez('lz-2', 'Potenziale d’azione', 'FIS~fis~U2~L1-1', 2, 1);
  s({ id: 'ap-1', type: 'appunto', titolo: 'Pompa sodio-potassio', testo: 'Tre fuori, due dentro.', sub: 'FIS~fis~U1~L2-1', subMano: 1 }); s({ id: 'ap-2', type: 'appunto', titolo: 'Domande per il tutor', testo: 'x' });
  s({ id: 'mp-1', type: 'mappa', titolo: 'Canali ionici', unita: 'FIS~fis~U2', nodi: [{ id: 'n0', t: 'Canali', padre: null, x: 0, y: 0 }, { id: 'n1', t: 'Na', padre: 'n0', x: 0, y: 0 }], legami: [] });
  s({ id: 'esame-1', type: 'esame', nome: 'Fisiologia', data: g(20), materie: ['FIS'] }); s({ id: 'esame-0', type: 'esame', nome: 'Biochimica', data: g(-21), materie: [] });
  for (let i = 0; i < 6; i++) s({ id: 'sess-' + i, type: 'sessione', data: g(-i), minuti: 25 + i * 5, m: 'FIS' });
  s({ id: 'uso-' + g(-1) + '-x', type: 'uso', g: g(-1), dev: 'x', soglia: 180, l: [['lz', 'lib-f:11-12', 600, 5400, 2], ['let', 'lib-f', 700, 2700, 1]] });
  s({ id: 'ev-1', type: 'evento', titolo: 'Lezione in aula', inizio: g(0) + 'T15:00', fine: g(0) + 'T17:00' }); s({ id: 'tk-1', type: 'task', titolo: 'Restituire il libro', scadenza: g(0), creato: 0 });
}
