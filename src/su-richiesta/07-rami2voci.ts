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
  /** «Bio · L1 Comprensione · Legami chimici 1 (1/2)» → titolo e livello su due righe. */
  function nomi(x: V): [string, string] {
    if (x.v.speciale) return [etichettaProva({ ...x, spostata: false }), ''];
    const n = Studio.nomeVoce(x.v), m = /^[^·]+· (L\d[^·]*) · (.+)$/.exec(n);
    return m ? [m[2], m[1].replace(/^L\d+ /, '')] : ripasso(x.v.t);
  }
  /** «🔁 Ripasso 2 · Legami chimici» → l'argomento, che è ciò che si cerca con gli occhi, e sotto che è un ripasso. */
  function ripasso(t: string): [string, string] { const p = pulito(t), m = /^(Ripasso(?: \d+)?|Prova a freddo) · (.+)$/.exec(p), c = /^(Flashcard) · (.+) \(\d+\)$/.exec(p); return m ? [m[2], m[1]] : c ? [c[2], c[1]] : [p, '']; }
  const minuti = (n?: number) => n ? n + '\u00a0min' : '';
  const unisci = (...l: (string | number | undefined | false | null)[]) => l.filter(Boolean).join(', ');
  const materia = (x: V) => x.v.speciale ? '' : nomeMateria(materiaDi(x.v.k));
  const vediVoce = (x: V) => () => apriVoceGiorno({ ...x, spostata: false });
  /** Le voci con le schede nel pacchetto si segnano da sole, dai loro quiz: come nel Piano, lì la spunta a mano non c'è. */
  const spunta = (x: V, fatto: boolean) => x.v.speciale || Studio.trovaSotto(x.v.k) ? undefined : { fatto, f: () => Studio.segnaStepAMano(x.v.k, x.p, !fatto) };
  function bVoce(x: V & { fatto?: boolean }, o: Partial<Blocco59> = {}): Blocco59 {
    const [t, liv] = nomi(x), fatto = !!x.fatto;
    return { t, k: x.v.ora || minuti(x.v.min), s: fatto ? unisci(materia(x), 'fatto') : unisci(materia(x), liv.toLowerCase(), x.v.ora && minuti(x.v.min)), c: x.v.speciale ? undefined : coloreChiave(x.v.k), spunta: spunta(x, fatto), ok: fatto && !spunta(x, fatto), stile: fatto ? 'fatto' : undefined,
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
  type T = TipoMat | 'map' | 'lib';
  const TIPI: [T, string, string, RegExp][] = [['lez', 'Lezione', 'ai', /ezione/], ['quiz', 'Quiz', 'quiz', /^Quiz|omand|quiz/], ['carte', 'Flashcard', 'carte', /^Flashcard|cart[ae]$/], ['app', 'Appunti', 'appunti', /appunto/i], ['map', 'Mappa', 'mappa', /mappa/i], ['lib', 'Libro', 'libri', /^Studia/]];
  const trova = (id: string) => tutte().find(y => chiave(y) === id);
  const mappaDi = (x: V) => se(() => mappaUnita(x.p, x.v as VocePianoAI), null);
  let guasto = false;
  function materiali(x: V) {
    if (!x.v.uid || !PianiAI.eAI(x.p) || guasto) return null;
    if (typeof StudioNuovo === 'undefined') { caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined').then(disegnaDaDati, () => { guasto = true; disegnaDaDati(); }); return null; }
    return se(() => StudioNuovo.materialiVoce(x.v as VocePianoAI, x.p as PkPianoAI, x.g), null);
  }
  /** Un livello più basso dello stesso argomento rimandato a dopo quest'attività, e a dopo oggi: chi l'ha spostato può averlo dimenticato. Si dice solo qui, non in «Adesso», e non blocca niente. */
  function rimandata(x: V, d: string): Blocco59 | null {
    const k = ymd(oggi()), dopo = d > k ? d : k, manca = (y: V) => y.v.uid && !y.v.isRipassoFSRS && !Studio.stepFatto(y.v.k, y.p);
    const y = manca(x) && tutte().filter(y => y.p.id === x.p.id && y.v.uid === x.v.uid && y.v.livelloCognitivo! < x.v.livelloCognitivo! && data(y) > dopo && manca(y)).sort((a, b) => a.v.livelloCognitivo! - b.v.livelloCognitivo! || prima(a, b))[0]; if (!y) return null;
    const n = nomi(y)[1].toLowerCase(), q = data(y), da = (n: number) => q.slice(0, n) !== k.slice(0, n);
    return { t: (/^[aeiou]/.test(n) ? 'L’' : 'La ') + n + ' è ' + (giorniA(q) === 1 ? 'domani' : fmt(daYmd(q), { weekday: 'long', day: 'numeric', month: da(7) ? 'long' : undefined, year: da(4) ? 'numeric' : undefined })), s: 'Di solito viene prima', stile: 'lieve', f: apri(chiave(y)) };
  }
  const torna = (d: DomB) => Stato.prendi<StatQ>('sq-' + d.id)?.neuro?.due || '';
  /** Tutto di un'attività: il passo da fare, i sei strumenti (quelli che mancano tratteggiati), segna fatto, sposta, il resto del menu. Il livello e il pannello del giorno leggono qui. */
  function dentro(id: string) {
    const x = trova(id); if (!x || x.v.speciale) return null;
    const [t] = nomi(x), fatto = Studio.stepFatto(x.v.k, x.p), d = data(x), ora = Studio.conOra(x.v, x.p.id).ora, m = materiali(x), vedi = vediVoce(x);
    const corto = (s: string) => s.replace(' su ' + x.v.t, '');   // il menu ripete il nome dell'argomento, qui è già in testata
    const az = se(() => MenuLungo.voce(x.v, x.p, x.g), []), sposta = az.find(a => a.t === 'Sposta'), viste = se(() => quizUnita(x.p, x.v as VocePianoAI).flatMap(r => r.domande), []), vuota = (s: string) => s === 'Prova a freddo' && !!x.v.uid && !viste[0],
      fai = az.filter(a => a !== sposta && !/^(Avvia timer|Richiamo)/.test(a.t) && !vuota(a.t));   // senza domande la prova a freddo dà solo un avviso: il primo passo è quello dopo (D, 26/12). Il richiamo si fa a lezione finita
    // un ripasso del piano si può sempre fare: le domande dell'argomento già viste si riaprono, prima quelle che tornano prima (D, 26/12: con tutto giusto restava solo «Segna fatto»)
    const passo = m?.n?.[0] || '', ds = x.v.isRipassoFSRS && /^Segna/.test(passo) && viste.sort((a, b) => torna(a).localeCompare(torna(b))).slice(0, QuizRifare.MAX);
    const [ct, cs, , cf] = ds && ds[0] ? ['Ripassa ' + plurale(ds.length, 'domanda', 'domande'), '', '', () => QuizRifare.apriLista({ domande: ds, immagini: {}, materia: x.p.vincoliAI!.materiaCodice }, 'Ripasso', t)]
      : m && !vuota(passo) && (!/^Richiamo/.test(passo) || m.l.some(y => y.t === 'lez')) ? m.n || ['Tutto a posto', 'I ripassi arrivano da soli in Oggi', '', vedi] : fai[0] ? [corto(fai[0].t), maiuscola(corto(fai[0].sotto || '')), '', fai[0].f] : [t, '', '', vedi];
    const tipo = TIPI.find(y => y[3].test(ct))?.[0], apriT = (k: T) => apri('m|' + k + '|' + id), ha = (k: T) => m && k !== 'lib' ? m.l.filter(y => k === 'map' ? y.mappa : y.t === k && !y.mappa) : [], mu = m ? mappaDi(x) : null;
    // il pulsante dice che cosa succede: «Crea» se lo strumento non c'è ancora
    const verbo = cf === vedi ? 'Vedi nel piano' : /^Lezione/.test(ct) ? ha('lez').length ? 'Apri la lezione' : 'Crea la lezione' : ct === 'Quiz' ? ha('quiz').length ? 'Nuovo quiz' : 'Crea il quiz' : ct === 'Studia' ? 'Studia le pagine' : /^Segna/.test(ct) ? 'Segna fatto' : ct;
    const rami = TIPI.map(([k, n, ic, re]): (Blocco59 & { k0: T }) | null => {
      const l = ha(k), a = az.find(y => re.test(y.t)), manca = { k0: k, t: n, ic, s: 'Da creare', stile: 'tratteggio' as const };
      if (k === 'lib') return m?.libro ? { k0: k, t: n, ic, s: m.libro.nome, f: m.libro.apri } : a ? { k0: k, t: n, ic, s: 'Le pagine da leggere', f: a.f } : { ...manca, s: 'Da collegare', f: () => vai('biblioteca') };
      if (l.length) return { k0: k, t: n, ic, s: l.length > 1 ? l.length + ' da aprire' : maiuscola(l[0].sotto.split(' · ')[0]), f: apriT(k) };
      const crea = k === 'map' ? mu ? () => apriMappa(mu.m?.id, mu.m ? undefined : mu.o) : a?.f : m ? m.manca[k][2] : k === 'carte' && !a ? () => vaiStudio('carte') : a?.f;
      if (k === 'lez' && !crea && m && !m.v1.sorgenteRef) return { ...manca, s: 'Serve il libro', f: () => vai('biblioteca') };
      return !crea ? null : !m && a && !/^(Nuovo|Costruisci)/.test(a.t) ? { k0: k, t: n, ic, s: a.sotto?.includes(t) ? '' : maiuscola(a.sotto || corto(a.t).replace('Appunto: ', '')), f: a.f } : { ...manca, f: crea }; }).filter(Boolean) as (Blocco59 & { k0: T })[];
    // ciò che non è uno dei rami: timer, prova a freddo, mappa a memoria, il giorno nel piano. Il passo da fare non si ripete
    const altre = az.filter(a => a !== sposta && corto(a.t) !== ct && (!!tipo && TIPI.find(y => y[0] === tipo)![3].test(a.t) || !/^(Lezione|Quiz|Flashcard|Appunto|Nuovo appunto|Studia)/.test(a.t)));
    return { x, t, dopo: rimandata(x, d), c: coloreChiave(x.v.k), stato: unisci(materia(x), nomi(x)[1].toLowerCase(), dataRelativa(daYmd(d)).toLowerCase() + (ora ? ' alle ' + ora : '')), ct, cs: cs.includes(t) ? '' : cs.replace(/ · /g, ', '), verbo, f: cf, tipo, apri: tipo && ha(tipo).length ? apriT(tipo) : cf, rami, sp: spunta(x, fatto), sposta: sposta?.f, wi: Rami.wind(t),
      altre: (): VoceTendina[] => [...altre.map(a => ({ testo: corto(a.t), azione: a.f })), { testo: 'Vedi nel piano', azione: vedi }] };
  }
  function livVoce(id: string): Livello59 | null {
    const z = dentro(id); if (!z) return null;
    return { titolo: z.t, c: z.c, stato: z.stato, blocchi: [{ capo: true, t: z.ct, s: z.cs, k: 'Comincia da qui', f: z.apri, sotto: h('button.btn', { type: 'button', onclick: z.f }, icona(/^Crea/.test(z.verbo) ? 'piu' : 'play', 18), z.verbo) }, z.dopo, ...z.rami.filter(b => b.k0 !== z.tipo)],
      piedi: [h('div.rm-piedi', null, z.wi ? h('button.btn.neutro', { type: 'button', onclick: z.wi }, 'Chiedi a Wind') : null, z.sp ? h('button.btn.neutro', { type: 'button', onclick: z.sp.f }, z.sp.fatto ? 'Segna da fare' : 'Segna fatto') : null, z.sposta ? h('button.btn.neutro', { type: 'button', onclick: z.sposta }, 'Sposta') : null),
        tendina('Altre azioni', z.altre, 'Altre azioni: ' + z.t)] };
  }
  /** I materiali di un tipo: quelli che ci sono, poi come farne uno nuovo. */
  function livMat(q: string): Livello59 | null {
    const i = q.indexOf('|'), k = q.slice(0, i) as Exclude<T, 'lib'>, x = trova(q.slice(i + 1)), m = x && materiali(x), n = TIPI.find(y => y[0] === k)!; if (!x || !m || typeof StudioNuovo === 'undefined') return null;
    const l = m.l.filter(y => k === 'map' ? y.mappa : y.t === k && !y.mappa), mu = k === 'map' ? mappaDi(x) : null, crea = k === 'map' ? mu && !mu.m ? () => apriMappa(undefined, mu.o) : null : m.manca[k][2];
    return { titolo: n[1], c: coloreChiave(x.v.k), stato: nomi(x)[0], fila: true, blocchi: [...l.map((y, j): Blocco59 => ({ capo: !j, t: y.tit, s: y.sotto.replace(/ · /g, ', '), ic: j ? n[2] : '', f: () => StudioNuovo.apri(y), menu: () => StudioNuovo.menu(y), sotto: j ? undefined : h('button.btn', { type: 'button', onclick: () => StudioNuovo.apri(y) }, icona('play', 18), 'Apri') })),
      crea ? { t: k === 'map' ? 'Nuova mappa' : k === 'app' ? 'Nuovo appunto' : k === 'lez' ? 'Crea una lezione' : k === 'quiz' ? 'Crea un quiz' : 'Scrivi una carta', ic: 'piu', stile: 'tratteggio', f: crea } : null] };
  }
  /** Il livello di un ramo che comincia da una voce; null se il ramo non è di qui o la voce non c'è più. */
  const livello = (id: string): Livello59 | null => id.startsWith('v|') ? livVoce(id) : id.startsWith('m|') ? livMat(id.slice(2)) : id === 'ripassi' ? livRipassi() : id === 'indietro' ? livIndietro() : null;
  return { pulito, se, rigaT, chiave, tutte, nomi, ripasso, minuti, unisci, materia, bVoce, perOra, cfr, data, indietro, ripassi, dentro, livello };
})();
