// 07-rami2voci.ts — N59.10 (26/12/2026): le voci del piano nel layout nuovo. Chunk rami-voci.js, chiesto da rami.js prima dell'area che lo usa.
// Come si chiama un'attività, il suo blocco, e il livello di un argomento coi suoi materiali: uguali da dovunque ci si arrivi (Home, Studio, Calendario).
// Solo lettura: decidono Studio, MenuLungo e StudioNuovo.
const RamiVoci = (() => {
  const { apri } = RamiPezzi;
  /** Il titolo può mancare o non essere un testo, in un record rovinato (D, 27/12: cadeva la schermata intera). */
  const pulito = (t: unknown) => (t && /^[sn]/.test(typeof t) ? '' + t : 'Senza titolo').replace(/^[^\p{L}\p{N}]+/u, '');
  /** Ciò che leggono tutti (Materiali, il menu della voce) scorre ogni quiz, libro e appunto: se ce n'è uno rovinato si perde quel pezzo, non la schermata. Resta scritto in Problemi tecnici; nessun record si corregge. */
  const se = <R>(f: () => R, no: R): R => { try { return f(); } catch (e) { Registro.errore('materiali', e); return no; } };
  const rigaT = (t: Task) => se(() => rigaTask(t), h('p', null, pulito(t.titolo)));

  // ---------- Voci del piano ----------
  type V = { v: VocePiano; g: GiornoPiano; p: PkPiano };
  const chiave = (x: V) => 'v|' + x.p.id + '|' + x.v.k;
  /** Il giorno in cui sta davvero, anche se è stata spostata. */
  const data = (y: V) => Studio.dataVoce(y.v, y.g, y.p.id), cfr = (a: string, b: string) => a < b ? -1 : +(a > b), prima = (a: V, b: V) => cfr(data(a), data(b));
  const tutte = (): V[] => [...Studio.pianiAttivi(), ...Studio.pianiVirtuali()].flatMap(p => p.giorni.flatMap(g => g.voci.map(v => ({ v, g, p })))).filter(x => GG_.test(data(x)));
  /** «Bio · L1 Comprensione · Legami chimici 1 (1/2)» → titolo e livello su due righe. 31/12 (N92.c): «Bio · Glicolisi · L1–L4 Comprensione → Transfer (1/2)» → «Glicolisi (1/2)» e «L1–L4»:
   *  prima il titolo portava tutti i nomi, su tre righe. `Studio.nomeVoce` resta com'è: da lì vengono i titoli su Google Calendar. */
  function nomi(x: V): [string, string] {
    if (x.v.speciale) return [etichettaProva({ ...x, spostata: false }), ''];
    const n = Studio.nomeVoce(x.v), m = /^[^·]+· (L\d[^·]*) · (.+)$/.exec(n), piu = /^[^·]+· (.+) · (L\d–L\d) [^·(]+?( \(\d+\/\d+\))?$/.exec(n);
    return piu ? [piu[1] + (piu[3] || ''), piu[2]] : m ? [m[2], m[1].replace(/^L\d+ /, '')] : ripasso(x.v.t);
  }
  /** «🔁 Ripasso 2 · Legami chimici» → l'argomento, che è ciò che si cerca con gli occhi, e sotto che è un ripasso. */
  function ripasso(t: string): [string, string] { const p = pulito(t), m = /^(Ripasso(?: \d+)?|Prova a freddo) · (.+)$/.exec(p), c = /^(Flashcard) · (.+) \(\d+\)$/.exec(p); return m ? [m[2], m[1]] : c ? [c[2], c[1]] : [p, '']; }
  /** Il livello dentro una frase: «comprensione», ma «L1–L4». */
  const basso = (s: string) => /^L\d/.test(s) ? s : s.toLowerCase();
  const minuti = (n?: number) => n ? n + '\u00a0min' : '';
  const unisci = (...l: (string | number | undefined | false | null)[]) => l.filter(Boolean).join(', ');
  const materia = (x: V) => x.v.speciale ? '' : nomeMateria(materiaDi(x.v.k));
  const vediVoce = (x: V) => () => apriVoceGiorno({ ...x, spostata: false });
  /** Le voci con le schede nel pacchetto si segnano da sole, dai loro quiz: come nel Piano, lì la spunta a mano non c'è. */
  const spunta = (x: V, fatto: boolean) => x.v.speciale || Studio.trovaSotto(x.v.k) ? undefined : { fatto, f: () => Studio.segnaStepAMano(x.v.k, x.p, !fatto) };
  function bVoce(x: V & { fatto?: boolean }, o: Partial<Blocco59> = {}): Blocco59 {
    const [t, liv] = nomi(x), fatto = !!x.fatto;
    return { t, k: x.v.ora || minuti(x.v.min), s: fatto ? unisci(materia(x), 'fatto') : unisci(materia(x), basso(liv), x.v.ora && minuti(x.v.min)), c: x.v.speciale ? undefined : coloreChiave(x.v.k), spunta: spunta(x, fatto), ok: fatto && !spunta(x, fatto), stile: fatto ? 'fatto' : undefined,
      f: x.v.speciale ? vediVoce(x) : apri(chiave(x)), menu: () => x.v.speciale ? voceAvviabile(x.v) ? MenuLungo.esame() : [] : MenuLungo.voce(x.v, x.p, x.g), ...o };
  }

  // ---------- Elenchi che servono a Home e a Studio ----------
  const MAX = 7;   // più di così non si legge in un colpo d'occhio: la giornata si divide in mattina, pomeriggio e sera
  const perOra = <T extends { v: VocePiano }>(l: T[]) => l.slice().sort((a, b) => cfr(a.v.ora || '99', b.v.ora || '99'));
  /** Le voci in ritardo: quali sono lo decide Studio.inRitardo, qui si ritrovano il piano e il giorno. I piani dei corsi nascono a ogni lettura: per quelli vale la chiave. */
  function indietro(): V[] {
    const l = Studio.inRitardo(); if (!l.length) return [];
    const s = new Set(l), out = tutte().filter(x => s.has(x.v)), gia = new Set(out.map(x => x.v)), k = new Set(l.filter(v => !gia.has(v)).map(v => v.k));
    return k.size ? [...out, ...Studio.pianiVirtuali().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => k.has(v.k)).map(v => ({ v, g, p }))))] : out;
  }
  const ripassi = () => CodaRipasso.dovuti(undefined, true);
  function livRipassi(): Livello59 | null {
    const r = ripassi(), oltre = CodaRipasso.oltreTetto(undefined, true).length; if (!r.length) return null;
    return { titolo: 'Da ripassare', fila: true, blocchi: r.slice(0, MAX).map((e, i) => ({ capo: !i, t: pulito(e.titolo), k: minuti(Math.max(1, Math.round(e.min))), s: pulito(e.sotto), f: () => e.apri(), sotto: i ? undefined : h('button.btn', { type: 'button', onclick: () => e.apri() }, icona('play', 18), 'Ripassa') })),
      piedi: r.length > MAX || oltre ? h('p.tenue.piccolo', null, unisci(r.length > MAX && 'Altri ' + (r.length - MAX) + ' oggi', oltre && oltre + ' nei prossimi giorni')) : null };
  }
  function livIndietro(): Livello59 | null {
    const l = indietro(); if (!l.length) return null;
    const ord = l.slice().sort(prima), pi = [...new Map(l.map(x => [x.p.id, x.p])).values()].filter(p => p.origine || !p.id.startsWith('v-'));
    return { titolo: 'Rimaste indietro', stato: plurale(l.length, 'attività rimasta indietro', 'attività rimaste indietro'), fila: true, blocchi: [...ord.slice(0, MAX).map(x => bVoce(x, { k: 'era ' + dataRelativa(daYmd(data(x))).toLowerCase() })),
      ord.length > MAX ? { t: 'Altri ' + (ord.length - MAX), s: 'Nel piano', ic: 'cal', stile: 'lieve', f: () => vaiStudio('piano', { piano: ord[MAX].p.id }) } : null],
      piedi: pi.map(p => h('button.btn' + (pi.length > 1 ? '.neutro' : ''), { type: 'button', onclick: () => apriRipianifica(p) }, 'Trova un giorno nuovo' + (pi.length > 1 ? ': ' + p.titolo : ''))) };
  }

  // ---------- L'argomento ----------
  /** Lezione, quiz, flashcard, appunti, libri. Per i piani dal libro li sa StudioNuovo (la stessa funzione del foglio della voce); per i corsi a schede valgono le azioni di MenuLungo.voce. */
  type T = TipoMat | 'map';
  const TIPI: [T, string, string][] = [['lez', 'Lezione', 'ai'], ['quiz', 'Quiz', 'quiz'], ['carte', 'Flashcard', 'carte'], ['app', 'Appunti', 'appunti'], ['map', 'Mappa', 'mappa']];
  const trova = (id: string) => tutte().find(y => chiave(y) === id);
  const mappaDi = (x: V) => se(() => mappaUnita(x.p, x.v as VocePianoAI), null);
  let guasto = false;
  function materiali(x: V) {
    if (!x.v.uid || !PianiAI.eAI(x.p) || guasto) return null;
    if (typeof StudioNuovo === 'undefined') { caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined').then(disegnaDaDati, () => { guasto = true; disegnaDaDati(); }); return null; }
    return se(() => StudioNuovo.materialiVoce(x.v as VocePianoAI, x.p as PkPianoAI, x.g), null);
  }
  const torna = (d: DomB) => Stato.prendi<StatQ>('sq-' + d.id)?.neuro?.due || '';
  /** Il passo da fare di un'attività, coi suoi materiali: ciò che apre «Inizia», e la scala dell'argomento dove i livelli non ci sono (ripassi, corsi a schede). */
  function dentro(id: string) {
    const x = trova(id); if (!x || x.v.speciale) return null;
    const [t] = nomi(x), m = materiali(x), vedi = vediVoce(x);
    const corto = (s: string) => s.replace(' su ' + x.v.t, '');   // il menu ripete il nome dell'argomento, qui è già in testata
    const az = se(() => MenuLungo.voce(x.v, x.p, x.g), []), viste = se(() => quizUnita(x.p, x.v as VocePianoAI).flatMap(r => r.domande), []), vuota = (s: string) => s === 'Prova a freddo' && !!x.v.uid && !viste[0],
      fai = az.filter(a => !/^(Sposta|Avvia timer|Richiamo)/.test(a.t) && !vuota(a.t));   // senza domande la prova a freddo dà solo un avviso: il primo passo è quello dopo (D, 26/12). Il richiamo si fa a lezione finita
    // un ripasso del piano si può sempre fare: le domande dell'argomento già viste si riaprono, prima quelle che tornano prima (D, 26/12: con tutto giusto restava solo «Segna fatto»)
    const passo = m?.n?.[0] || '', ds = x.v.isRipassoFSRS && /^Segna/.test(passo) && viste.sort((a, b) => torna(a).localeCompare(torna(b))).slice(0, QuizRifare.MAX);
    const [ct, cs, , f] = ds && ds[0] ? ['Ripassa ' + plurale(ds.length, 'domanda', 'domande'), '', '', () => QuizRifare.apriLista({ domande: ds, immagini: {}, materia: x.p.vincoliAI!.materiaCodice }, 'Ripasso', t)]
      : m && !vuota(passo) && (!/^Richiamo/.test(passo) || m.l.some(y => y.t === 'lez')) ? m.n || ['Tutto a posto', 'I ripassi arrivano da soli in Oggi', '', vedi] : fai[0] ? [corto(fai[0].t), maiuscola(corto(fai[0].sotto || '')), '', fai[0].f] : [t, '', '', vedi];
    const ha = (k: TipoMat) => m?.l.some(y => y.t === k && !y.mappa);
    // il pulsante dice che cosa succede: «Crea» se lo strumento non c'è ancora
    const verbo = f === vedi ? 'Vedi nel piano' : /^Lezione/.test(ct) ? ha('lez') ? 'Apri la lezione' : 'Crea la lezione' : ct === 'Quiz' ? ha('quiz') ? 'Nuovo quiz' : 'Crea il quiz' : ct === 'Studia' ? 'Studia le pagine' : /^Segna/.test(ct) ? 'Segna fatto' : ct;
    return { x, t, m, az, corto, vedi, fatto: Studio.stepFatto(x.v.k, x.p), freddo: fai.find(a => a.t === 'Prova a freddo'), mu: m && mappaDi(x), ct, cs: cs.includes(t) ? '' : cs.replace(/ · /g, ', '), verbo, f, sp: spunta(x, Studio.stepFatto(x.v.k, x.p)) };
  }
  /** I materiali di un tipo: quelli che ci sono, poi come farne uno nuovo. */
  function livMat(q: string): Livello59 | null {
    const i = q.indexOf('|'), k = q.slice(0, i) as T, x = trova(q.slice(i + 1)), m = x && materiali(x), n = TIPI.find(y => y[0] === k)!; if (!x || !m || typeof StudioNuovo === 'undefined') return null;
    const l = m.l.filter(y => k === 'map' ? y.mappa : y.t === k && !y.mappa), mu = k === 'map' ? mappaDi(x) : null, crea = k === 'map' ? mu && !mu.m ? () => apriMappa(undefined, mu.o) : null : m.manca[k][2];
    return { titolo: n[1], c: coloreChiave(x.v.k), stato: nomi(x)[0], fila: true, blocchi: [...l.map((y, j): Blocco59 => ({ capo: !j, t: y.tit, s: y.sotto.replace(/ · /g, ', '), ic: j ? n[2] : '', f: () => StudioNuovo.apri(y), menu: () => StudioNuovo.menu(y), sotto: j ? undefined : h('button.btn', { type: 'button', onclick: () => StudioNuovo.apri(y) }, icona('play', 18), 'Apri') })),
      crea ? { t: k === 'map' ? 'Nuova mappa' : k === 'app' ? 'Nuovo appunto' : k === 'lez' ? 'Crea una lezione' : k === 'quiz' ? 'Crea un quiz' : 'Scrivi una carta', ic: 'piu', stile: 'tratteggio', f: crea } : null] };
  }
  /** 31/12 (N92): la schermata di un argomento è la scala da L1 a L4, in un pezzo suo (07-ramiargomento.ts). Con lei arrivano i materiali e i conti di «Ricalcola», che dicono che cosa è fatto: se quelli mancano la scala si vede lo stesso. */
  let ferma = '', presa: Promise<void> | null = null;
  function pronta(): boolean {
    if (typeof RamiArgomento !== 'undefined' || ferma) return !ferma; void arriva(); return false;
  }
  /** Chiede il pezzo della scala, una volta sola; finisce sempre, arrivato o no. La usa anche «Inizia», che ne legge il primo passo. */
  function arriva(): Promise<void> {
    if (typeof RamiArgomento !== 'undefined' || presa) return presa || Promise.resolve();
    const c = (f: string, q: () => boolean) => caricaChunk(f, q).catch(e => { Registro.errore('vista', e); });
    return presa = Promise.all([c('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined'), c('piano-adatta.js', () => typeof AdattaPiano !== 'undefined'), c('piano-crea.js', () => typeof ContiRicalcolo !== 'undefined')])
      .then(() => caricaChunk('argomento-rami.js', () => typeof RamiArgomento !== 'undefined')).then(() => { ferma = ''; }, (e: Error) => { ferma = e.message; }).then(() => { presa = null; disegnaDaDati(); });
  }
  /** La scala, o ciò che si vede mentre arriva. `lato`: accanto alla giornata, col titolo dentro. */
  const scala = (id: string, lato = false): Figlio => pronta() && typeof RamiArgomento !== 'undefined' ? RamiArgomento.scala(id, lato) : h('section.card', null, ferma ? vuoto('Controlla la connessione.', 'Non si è caricato', ['Riprova', () => { ferma = ''; disegna(); }]) : scheletro('Carico'));
  function livArgomento(id: string): Livello59 | null { const x = trova(id); return x && !x.v.speciale ? { titolo: nomi(x)[0], c: coloreChiave(x.v.k), blocchi: [], corpo: scala(id) } : null; }
  /** Il livello di un ramo che comincia da una voce; null se il ramo non è di qui o la voce non c'è più. */
  const livello = (id: string): Livello59 | null => id.startsWith('v|') ? livArgomento(id) : id.startsWith('m|') ? livMat(id.slice(2)) : id === 'ripassi' ? livRipassi() : id === 'indietro' ? livIndietro() : null;
  return { pulito, se, rigaT, chiave, tutte, nomi, ripasso, basso, minuti, unisci, materia, trova, scala, arriva, bVoce, perOra, cfr, data, indietro, ripassi, dentro, livello };
})();
