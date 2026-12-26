// 07-simulapiano.ts — la simulazione e il quiz cumulativo di un piano AI con le domande di quel piano, e la revisione delle sbagliate (chunk simula-piano.js, chiamato solo da ComponiQuiz).
// 26/12/2026: prima leggeva solo le schede dei corsi, anche di altre materie. Ordine (deciso da B): 1) i quiz del piano, alternati per argomento; 2) per completare, gli altri
// quiz creati in app della stessa materia, senza un piano; 3) le schede studiate della stessa materia; mai altre materie. Nessun archivio nuovo: le domande restano nei loro quiz e i risultati passano da ComponiQuiz.apriMisto.
const SimulaPiano = (() => {
  /** Stessa domanda = stesso testo e stessa risposta: due argomenti possono averla tutti e due. */
  const chiave = (d: DomB) => norm(testoPiano(d.q) + '|' + (d.o ? d.o[0] : d.show || (d.a || [])[0] || ''));
  const diQuiz = (r: QCreato): DomB[] => Banca.applica((r.domande || []).map(d => ({ ...d, ...(d.id.startsWith('q-drv-') ? { gen: undefined } : {}), sk: r.id })), r.id);   // gen: come in CreaQuiz.tentativo
  const doppie = () => { const viste = new Set<string>(); return (d: DomB) => { const k = chiave(d); return !viste.has(k) && !!viste.add(k); }; };

  /** Le domande pronte del piano, un gruppo per argomento; un quiz del piano senza argomento riconoscibile fa gruppo da sé. */
  function argomenti(p: PkPianoAI, formato: FormatoEsameQ, nuova: (d: DomB) => boolean): DomB[][] {
    const l = [...materialiPiano(p).values()].map(x => x.quiz), dentro = new Set(l.flat().map(r => r.id));
    for (const r of CreaQuiz.tutti()) if (r.pianoId === p.id && !dentro.has(r.id)) l.push([r]);
    return pulisci(l, formato, nuova);
  }
  const pulisci = (l: QCreato[][], formato: FormatoEsameQ, nuova: (d: DomB) => boolean) => l.map(q => q.flatMap(diQuiz).filter(d => ComponiQuiz.adatta(d, formato) && nuova(d))).filter(g => g.length);
  /** I quiz della stessa materia (nome o codice) che non sono di nessun piano, o di un piano eliminato. Materia vuota o sconosciuta: fuori. */
  function altri(p: PkPianoAI, formato: FormatoEsameQ, nuova: (d: DomB) => boolean): DomB[][] {
    const vivi = new Set(Studio.pkPiani().map(x => x.id));
    return pulisci(CreaQuiz.tutti().filter(r => !vivi.has(r.pianoId || '') && !quizRifatto(r) && stessaMateria(r.materia, p.vincoliAI.materiaCodice)).map(r => [r]), formato, nuova);
  }
  const schede = (p: PkPianoAI) => ComponiQuiz.studiate().filter(c => stessaMateria(c.materia, p.vincoliAI.materiaCodice));
  /** Che cosa c'è per questa prova, per il foglio; '' = niente. */
  function pronte(p: PkPianoAI): string {
    const nuova = doppie(), a = argomenti(p, 'quiz', nuova).flat().length, b = altri(p, 'quiz', nuova).flat().length, s = schede(p).length, m = nomeMateria(p.vincoliAI.materiaCodice);
    return a + b ? plurale(a + b, 'domanda pronta', 'domande pronte') + ' nei ' + (!b ? 'quiz di questo piano' : 'tuoi quiz' + (a ? ': prima quelli di questo piano, poi gli altri' : '') + ' di ' + m) + (s ? '; se non bastano, le schede studiate' + (b ? '' : ' di ' + m) : '') : s ? 'Domande dalle schede studiate di ' + m : '';
  }
  const vuoto = (p: PkPianoAI) => avviso('Questo piano non ha ancora domande: creale con «Prepara la giornata».', 8000, undefined, [{ testo: 'Prepara la giornata', fn: () => conGiornata(p.id) }]);

  /** Il foglio della simulazione; senza nessuna domanda non si apre: si va a prepararle. */
  async function apri(p: PkPianoAI, pre: Partial<OpzComposto>): Promise<void> {
    const t = pronte(p); if (!t) { vuoto(p); return; }
    await caricaChunk('quiz-configura.js', () => typeof configuraQuizComposto !== 'undefined').then(() => configuraQuizComposto(pre, [], t), () => avviso('Configurazione del quiz non disponibile.'));
  }
  async function avvia(p: PkPianoAI, o: OpzComposto, precedenti: ReadonlySet<string>): Promise<void> {
    avviso('Preparo le domande…', 2500);
    const formato = o.formato || 'quiz', nuova = doppie(), ordine = ComponiQuiz.ordine(precedenti), gia = (d: DomB) => precedenti.has(d.id);
    const fonti = [argomenti, altri].map(f => f(p, formato, nuova).map(g => g.sort((a, b) => ordine(a.id).localeCompare(ordine(b.id)))));
    const lista: DomB[] = []; let immagini: Record<string, string> = {}, focus = new Map<string, string>();
    for (const g of fonti) lista.push(...ComponiQuiz.intreccia(g.map(x => x.filter(d => !gia(d))), o.n - lista.length));
    if (lista.length < o.n && schede(p).length) {
      const s = await ComponiQuiz.domande(schede(p), o.n - lista.length, ComponiQuiz.perScheda('cumulativo'), formato, precedenti, false);
      immagini = s.immagini; focus = s.focus; lista.push(...ComponiQuiz.intreccia(s.gruppi.map(g => g.filter(d => !gia(d) && nuova(d))), o.n - lista.length));
    }
    if (!lista.length && precedenti.size) { avviso('Per una nuova combinazione servono altre domande.'); return; }
    for (const g of fonti) lista.push(...ComponiQuiz.intreccia(g.map(x => x.filter(gia)), o.n - lista.length));
    if (!lista.length) { if (formato === 'quiz') vuoto(p); else avviso('Nessuna domanda è adatta alla prova ' + formato + '.', 8000, undefined, [{ testo: 'Fai il quiz', fn: () => void avvia(p, { ...o, formato: 'quiz' }, precedenti) }]); return; }
    if (o.esame && lista.length < o.n) avviso((lista.length === 1 ? 'C’è 1 domanda' : 'Ci sono ' + lista.length + ' domande') + ' su ' + o.n + ' chieste. Ne aggiungi altre con «Prepara la giornata».', 8000);
    const n = new Set(lista.map(d => d.sk)).size;
    await ComponiQuiz.apriMisto(lista, immagini, focus, { occh: (o.esame ? '📝 Simulazione d\'esame · ' : '📚 Quiz cumulativo · ') + plurale(lista.length, 'domanda', 'domande') + ' · ' + plurale(n, 'argomento', 'argomenti') + (o.esame ? ' · correzione alla fine' : '') + (o.minuti ? ' · ' + o.minuti + ' min' : ''),
      titolo: o.titolo || p.titolo, esame: o.esame, minuti: o.minuti, piano: p.id, voce: o.voce, penalita: o.penalita, formato, combinazione: o.esame ? { tipo: 'cumulativo', materie: [], n: o.n } : undefined }, undefined, o.strumenti);
  }

  /** Le sole sbagliate di una simulazione, in Allenamento: dalle schede dei corsi e dai quiz creati in app. */
  async function rivedi(s: SimulazioneApp, voce?: string): Promise<void> {
    const del = s.data.slice(8) + '/' + s.data.slice(5, 7);
    if (!s.errate?.length) { avviso('🎉 Nessun errore nella simulazione del ' + del + ': ripassa le carte di oggi.', 6000); return; }
    const per = new Map<string, string[]>(); for (const [sk, id] of s.errate) { const l = per.get(sk) || []; l.push(id); per.set(sk, l); }
    const gruppi: DomB[][] = [], immagini: Record<string, string> = {}, focus = new Map<string, string>(); let via = 0;
    for (const [sk, ids] of per) {
      const q = ArchivioQuiz.quiz(sk), t = trovaScheda(sk);
      if (q || /^qc-/.test(sk)) { const g = q ? diQuiz(q).filter(d => ids.includes(d.id)) : []; via += ids.length - g.length; if (g.length) gruppi.push(g); continue; }
      if (!t) continue;
      try { const b = await Banca.scheda(t.pk, t.m, t.micro, t.s); const g = b.domande.filter(d => ids.includes(d.id)).map(d => ({ ...d, sk })); if (g.length) { gruppi.push(g); Object.assign(immagini, b.immagini); if (b.focus) focus.set(sk, b.focus); } }
      catch (e) { console.warn('SimulaPiano: revisione ' + sk, e); }
    }
    const lista = ComponiQuiz.intreccia(gruppi, Infinity);
    if (!lista.length) { avviso(via ? 'Le domande sbagliate in quella simulazione non ci sono più.' : '⚠️ Domande della simulazione non disponibili (serve la connessione la prima volta).', 6000); return; }
    if (via) avviso(plurale(via, 'domanda sbagliata non c’è', 'domande sbagliate non ci sono') + ' più: rivedi le altre.', 6000);
    void ComponiQuiz.apriMisto(lista, immagini, focus, { occh: '🔍 Revisione degli errori · simulazione del ' + del + ' · ' + lista.length + ' domande', titolo: s.nome, esame: false, minuti: 0, rivede: s.id, voce });
  }
  return { apri, avvia, rivedi };
})();
