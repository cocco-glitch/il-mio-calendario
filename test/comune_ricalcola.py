"""Piano finto e materiali finti (lezioni, quiz, carte, timer) per i test di «Ricalcola»: ricalcola_fatto.py, ricalcola_anteprima.py.
Argomenti: [codice materia, nome, unità, giorni all'esame, vincoli in più, id del piano]."""
CREA = """async ([cod, nome, n, giorni, opz, pid = 'ai-rf']) => { await Studio.pronto(); await caricaChunk('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'); await caricaChunk('uso.js', () => typeof Uso !== 'undefined');
  const U = Array.from({ length: n }, (_, i) => ({ uid: 'U' + (i + 1), titolo: nome + ' ' + (i + 1), prereq: [], densita: 3, minutiBase: 160, concettiChiave: [] })), data = ymd(piuGiorni(oggi(), giorni));
  const v = { materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: data, livelloPartenza: 'intermedio', livelloObiettivo: 4, giorniFinale: Pianificatore.giorniFinaleDi(ymd(oggi()), data),
    finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '21:00' })), maxOreGiorno: 6, livelloIntensita: 3, profiloBio: { cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 50 }, ...opz };
  const x = await Pianificatore.creaPiano(v, PianiAI.dipendenze({ usaAI: false, unita: U, pid, titolo: 'Piano ' + nome }));
  if (!x.piano.gradino) x.piano.unita = U; PianiAI.salvaPiano(x.piano);
  window.P = () => Studio.pkPiani().find(p => p.id === pid);
  window.V = (u, l) => P().giorni.flatMap(g => g.voci).filter(v => v.uid === u && (!l || v.livelloCognitivo === l) && !v.isRipassoFSRS);
  window.daFare = (u, l) => V(u, l).filter(v => !Studio.stepFatto(v.k, P())).reduce((a, v) => a + v.min, 0);
  window.fatte = (u, l) => V(u, l).filter(v => Studio.stepFatto(v.k, P())).length;
  const s = r => Stato.salva({ updatedAt: 0, ...r }, true);
  window.lez = (u, n, pos, id = 'lz-' + u, piano) => s({ id, type: 'lezione', v: 1, fileId: 'lib-x', pagine: [1, 2], titolo: 'x', livello: 'media', pos, piano: piano === undefined ? V(u, 1)[0].k : piano, schermate: Array.from({ length: n }, (_, i) => ({ concetto: 'c' + i, pagine: [1], testo: 't', livello: 'media', domande: [] })) });
  window.quiz = (u, n, risposte, id = 'qc-' + u) => { s({ id, type: 'qcreato', titolo: 'q', materia: 'x', creato: new Date().toISOString(), ...(u ? { pianoId: pid, uid: u } : {}), domande: Array.from({ length: n }, (_, i) => ({ id: id + '-' + i, sk: id, t: 'fill', lv: 'Completamento', q: 'a' + i, a: ['1'], show: '1', e: 'b' })) });
    for (let i = 0; i < risposte; i++) s({ id: 'sq-' + id + '-' + i, type: 'statq', sk: id, n: 1, ok: i % 2, esito: !!(i % 2), ultima: ymd(piuGiorni(oggi(), i % 2 ? 0 : -1)) }); };
  window.carte = (u, n, viste) => { const mz = creaMazzoPiano(pid, u, 'm'); for (let i = 0; i < n; i++) { s({ id: 'ca-' + u + i, type: 'carta', mazzo: mz, f: 'f' + i, r: 'r', tipo: 'base' });
    if (i < viste) s({ id: 'mem-cr-ca-' + u + i, type: 'memoria', er: 'carta:ca-' + u + i, d: 5, s: 3, due: ymd(piuGiorni(oggi(), 3)), ultimo: ymd(oggi()), log: [] }); } return Carte.voci().filter(v => v.c.mazzo === mz && Carte.mem(v)).length; };
  window.timer = (k, m) => { const d = new Date(); s({ id: 'ses-' + uid(), type: 'sessione', data: ymd(d), inizio: dtStr(d), dev: Privacy.idDispositivo(), minuti: m, m: materiaDi(k), k, titolo: 'x' }); };
  window.ric = async () => { await AdattaPiano.ricalcola(P()); document.querySelectorAll('dialog[open]').forEach(d => d.close()); return P().rev || 0; };
  return { n: P().giorni.length, l1: V('U1', 1).map(v => v.min), g: P().gradino ? P().gradino.g : 0, fuori: (P().unitaFuori || []).length, chunk: typeof Materiali !== 'undefined' }; }"""
