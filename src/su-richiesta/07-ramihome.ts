// 07-ramihome.ts — N59.2 (26/12/2026): la Home come mappa che si scompone. Chunk home-nuova.js, chiesto da rami.js.
// Quattro blocchi (Adesso, Oggi, Esame, Rimaste indietro); toccandone uno si aprono i suoi rami, dal grande al piccolo.
// La logica è quella di sempre: qui si leggono Studio, StudiaOra, CodaRipasso e MenuLungo, niente viene ricalcolato.
const RamiHome = (() => {
  const { apri } = RamiPezzi;
  const pulito = (t: string) => t.replace(/^[^\p{L}\p{N}]+/u, '');

  // ---------- Voci del piano ----------
  type V = { v: VocePiano; g: GiornoPiano; p: PkPiano };
  const chiave = (x: V) => 'v|' + x.p.id + '|' + x.v.k;
  const tutte = (): V[] => [...Studio.pianiAttivi(), ...Studio.pianiVirtuali()].flatMap(p => p.giorni.flatMap(g => g.voci.map(v => ({ v, g, p }))));
  /** «Bio · L1 Comprensione · Legami chimici 1 (1/2)» → titolo e livello su due righe. */
  function nomi(x: V): [string, string] {
    if (x.v.speciale) return [etichettaProva({ ...x, spostata: false }), ''];
    const n = Studio.nomeVoce(x.v), m = /^[^·]+· (L\d[^·]*) · (.+)$/.exec(n);
    return m ? [m[2], m[1].replace(/^L\d+ /, '')] : ripasso(x.v.t);
  }
  /** «🔁 Ripasso 2 · Legami chimici» → l'argomento, che è ciò che si cerca con gli occhi, e sotto che è un ripasso. */
  function ripasso(t: string): [string, string] { const p = pulito(t), m = /^(Ripasso(?: \d+)?|Prova a freddo) · (.+)$/.exec(p), c = /^(Flashcard) · (.+) \(\d+\)$/.exec(p); return m ? [m[2], m[1]] : c ? [c[2], c[1]] : [p, '']; }
  /** Perché il motore la propone, in breve: la prima parte del motivo; il resto («ricordo più basso: alto») serve a lui. */
  const perche = (u: VoceSessione) => { const l = ripasso(u.titolo)[1], m = (u.motivo || '').split(' · ')[0]; return maiuscola(unisci(l === 'Flashcard' || !m ? l : '', m) || pulito(u.sotto)); };
  const minuti = (n?: number) => n ? n + '\u00a0min' : '';
  const unisci = (...l: (string | number | undefined | false | null)[]) => l.filter(Boolean).join(', ');
  const materia = (x: V) => x.v.speciale ? '' : nomeMateria(materiaDi(x.v.k));
  /** Le voci con le schede nel pacchetto si segnano da sole, dai loro quiz: come nel Piano, lì la spunta a mano non c'è. */
  const spunta = (x: V, fatto: boolean) => x.v.speciale || Studio.trovaSotto(x.v.k) ? undefined : { fatto, f: () => Studio.segnaStepAMano(x.v.k, x.p, !fatto) };
  function bVoce(x: V & { fatto?: boolean }, o: Partial<Blocco59> = {}): Blocco59 {
    const [t, liv] = nomi(x), fatto = !!x.fatto;
    return { t, k: x.v.ora || minuti(x.v.min), s: fatto ? unisci(materia(x), 'fatto') : unisci(materia(x), liv.toLowerCase(), x.v.ora && minuti(x.v.min)), c: x.v.speciale ? undefined : coloreChiave(x.v.k), spunta: spunta(x, fatto), ok: fatto && !spunta(x, fatto), stile: fatto ? 'fatto' : undefined,
      f: x.v.speciale ? () => apriVoceGiorno({ ...x, spostata: false }) : apri(chiave(x)), menu: () => x.v.speciale ? voceAvviabile(x.v) ? MenuLungo.esame() : [] : MenuLungo.voce(x.v, x.p, x.g), ...o };
  }
  const perOra = <T extends { v: VocePiano }>(l: T[]) => l.slice().sort((a, b) => (a.v.ora || '99') < (b.v.ora || '99') ? -1 : (a.v.ora || '99') > (b.v.ora || '99') ? 1 : 0);
  /** Le voci in ritardo: quali sono lo decide Studio.inRitardo, qui si ritrovano il piano e il giorno. I piani dei corsi nascono a ogni lettura: per quelli vale la chiave. */
  function indietro(): V[] {
    const l = Studio.inRitardo(); if (!l.length) return [];
    const s = new Set(l), out = tutte().filter(x => s.has(x.v)), gia = new Set(out.map(x => x.v)), k = new Set(l.filter(v => !gia.has(v)).map(v => v.k));
    return k.size ? [...out, ...Studio.pianiVirtuali().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => k.has(v.k)).map(v => ({ v, g, p }))))] : out;
  }

  // ---------- Adesso ----------
  type A = { min: number; titolo: string; sotto: string; voci: VoceSessione[]; prova?: VoceOggi; x?: VoceOggi; poi: string };
  let fatto: { k: string; a: A } | null = null, scelti = 0;
  const lavoro = (l: VoceSessione[]) => l.filter(v => v.tipo !== 'pausa' && v.tipo !== 'richiamo');
  const daFare = () => perOra(studioDiOggi()).filter(x => x.fatto === false), stessa = (a?: V, b?: V) => !!a && !!b && chiave(a) === chiave(b);
  /** Una risposta sola a «che faccio adesso?» (B, 26/12), usata dalla Home e da «Oggi». Decide il motore, perché è ciò che «Inizia» farà davvero: una simulazione del piano, o la prima voce
   *  della sessione (può essere un ripasso fuori orario). Se non propone niente, la prima attività di oggi ancora da fare: le lezioni senza domande pronte il motore non le vede. */
  function calcola(): A {
    const a = StudiaOraUI.adesso(), min = a.minuti && !a.prova ? scelti || a.minuti : a.minuti, voci = a.minuti && !a.prova ? lavoro(StudiaOra.componi(min)) : [], u = voci[0], l = daFare();
    const x = a.prova || (u ? l.find(y => y.v.k === u.k) : l[0]), dopo = voci[1], poi = dopo ? ripasso(dopo.titolo)[0] : l.filter(y => !stessa(y, x)).map(y => nomi(y)[0])[0] || '';
    return a.prova ? { min, titolo: etichettaProva(a.prova), sotto: 'Dal tuo piano', voci, prova: a.prova, x, poi }
      : u ? { min, titolo: ripasso(u.titolo)[0], sotto: unisci(perche(u), voci.length > 1 && 'poi ' + (voci.length === 2 ? 'un’altra attività' : 'altre ' + (voci.length - 1) + ' attività')), voci, x, poi }
      : x ? { min: x.v.min || 0, titolo: nomi(x)[0], sotto: unisci(materia(x), nomi(x)[1]), voci, x, poi }
      : { min: 0, titolo: 'Niente in scadenza', sotto: 'Studia quello che vuoi, o riposa', voci, poi };
  }
  const chiaveA = () => Stato.ver + '|' + ymd(oggi()) + '|' + scelti;
  function adesso(): A | null {
    if (typeof StudiaOraUI === 'undefined') { caricaMotoreStudio().then(() => setTimeout(disegnaDaDati, 0), (e: Error) => avviso('«Adesso» non si carica: ' + e.message)); return null; }
    const k = chiaveA(); if (fatto?.k !== k) fatto = { k, a: calcola() }; return fatto.a;
  }
  /** «Inizia»: la durata proposta passa da StudiaOraUI.studia come sempre; una scelta a mano avvia quella. */
  const inizia = (a: A) => () => { if (scelti && a.voci.length) { StudiaOra.avvia(a.min); scelti = 0; setTimeout(() => StudiaOraUI.sessione(), 50); } else if (a.x && !a.prova && !a.voci.length) bVoce(a.x).f(); else StudiaOraUI.studia(); };
  /** L'attività da mettere in evidenza dentro «Oggi»: la stessa di «Adesso», o quella della sessione aperta. */
  function inEvidenza(): { x?: VoceOggi; u?: VoceSessione } {
    const s = sessioneAperta(), u = s && s.voci[voceDaRiprendere(s)]; if (u) return { u, x: daFare().find(y => y.v.k === u.k) };
    const a = adesso(); return a ? { x: a.x, u: a.voci[0] } : {};
  }
  function bAdesso(): Blocco59 {
    const s = sessioneAperta(), extra = () => [quizDaRiprendere()];
    if (s) {
      const v = s.voci.filter(x => !x.esclusa), u = s.voci[voceDaRiprendere(s)];
      return { capo: true, k: s.pausaDal !== undefined ? 'Sessione in pausa' : 'Sessione in corso', t: u ? ripasso(u.titolo)[0] : 'Sessione finita', s: v.filter(x => x.fatto).length + ' di ' + plurale(v.length, 'attività', 'attività'), pezzi: v.map(x => !!x.fatto), f: apriSessione,
        sotto: [h('button.btn', { type: 'button', onclick: apriSessione }, icona('play', 18), u ? 'Riprendi' : 'Apri'), quizDaRiprendere()] };
    }
    const a = adesso(); if (!a) return { capo: true, k: 'Adesso', t: 'Preparo la sessione', f: apriStudiaOra, sotto: extra() };
    const durate = a.voci.length ? h('div.rm-min', { role: 'group', 'aria-label': 'Quanto tempo hai' }, [25, 50, 90].map(m => h('button', { type: 'button', 'aria-pressed': String(a.min === m), 'aria-label': m + ' minuti', onclick: () => { scelti = m; disegna(); } }, String(m))),
      h('button', { type: 'button', 'aria-label': 'Altra durata', onclick: apriStudiaOra }, 'altro')) : null;
    const u = a.voci[0], k = u ? u.k : a.x && !a.x.v.speciale ? a.x.v.k : '', ora = a.x?.v.ora || '';
    return { capo: true, k: 'Adesso' + (ora ? (ora < hm(new Date()) ? ', era alle ' : ', ') + ora : ''), t: a.titolo, s: u ? maiuscola(unisci(k && nomeMateria(materiaDi(k)), ripasso(u.titolo)[1].toLowerCase() || perche(u), minuti(u.min))) : unisci(a.sotto, minuti(a.min)),
      // il tocco apre l'argomento, come nella bozza; ciò che non è nel piano di oggi apre l'elenco della sessione, che si trova anche tenendo premuto
      f: a.x && !a.x.v.speciale ? apri(chiave(a.x)) : a.voci.length ? apri('adesso') : inizia(a), menu: a.voci.length ? () => [{ t: 'Le attività della sessione', ic: 'play', f: apri('adesso') }] : undefined, c: k ? coloreChiave(k) : undefined,
      sotto: [durate, h('button.btn', { type: 'button', onclick: inizia(a) }, icona('play', 18), a.x || a.min ? 'Inizia' : 'Studio libero'), ...extra()] };
  }
  /** Dentro «Adesso»: le attività della sessione, una per una. */
  function livAdesso(): Livello59 | null {
    const a = adesso(); if (!a || !a.voci.length) return null;
    return { titolo: 'Adesso', stato: 'Adesso, ' + minuti(a.min) + ' in tutto', fila: true, blocchi: a.voci.map((v, i) => ({ capo: !i, t: ripasso(v.titolo)[0], k: minuti(v.min), s: perche(v), c: v.k ? coloreChiave(v.k) : undefined, f: () => eseguiVoce(v),
      sotto: i ? undefined : h('button.btn', { type: 'button', onclick: inizia(a) }, icona('play', 18), 'Inizia tutto') })) };
  }

  // ---------- Oggi ----------
  const ripassi = () => CodaRipasso.dovuti(undefined, true);
  function bOggi(): Blocco59 {
    const l = perOra(studioDiOggi()), [f, tot, , previste] = stepDiOggi(), chiusa = !!tot && f === tot, poi = chiusa ? '' : (sessioneAperta() ? '' : adesso()?.poi || ''), imp0 = impegni().length;
    const pieno = avvisiOggi()[0] && 'Giornata piena';
    return { k: 'Oggi', t: tot ? f + ' su ' + tot : previste ? plurale(previste, 'voce', 'voci') : 'Libero', s: chiusa ? unisci('Tutto fatto', imp0 && plurale(imp0, 'impegno', 'impegni')) : poi ? unisci(pieno, (pieno ? 'poi ' : 'Poi ') + poi) : pieno || (tot ? plurale(tot - f, 'attività da fare', 'attività da fare') : imp0 ? plurale(imp0, 'impegno', 'impegni') : 'Niente in programma'), ok: chiusa, ...(tot > 12 ? { barra: [f, tot] as [number, number] } : { pezzi: l.filter(x => x.fatto !== undefined).map(x => !!x.fatto) }), f: apri('oggi') };
  }
  /** Eventi e promemoria di oggi, scaduti compresi: [ordine, blocco]. */
  function impegni(): [string, Blocco59][] {
    const g = oggi(), k = ymd(g);
    return [...Stato.tutti<Task>('task').filter(t => !t.fatto && t.scadenza && taskScaduto(t) && t.scadenza.slice(0, 10) !== k).sort(ordinaTask).map(t => ['0', { t: t.titolo, k: 'scaduto', ic: 'sveglia', f: () => apriTask(t), spunta: { fatto: false, f: () => spuntaTask(t) }, menu: () => MenuLungo.task(t) }] as [string, Blocco59]),
      ...occorrenzeDelGiorno(g).map(o => { const tutto = o.ev.tuttoIlGiorno || !stessoGiorno(o.inizio, g); return [tutto ? '1' : hm(o.inizio), { t: o.ev.titolo, k: tutto ? 'tutto il giorno' : hm(o.inizio), s: o.ev.luogo || 'Evento', ic: 'cal', f: () => apriEvento(o.ev, o), menu: () => MenuLungo.evento(o.ev, o) }] as [string, Blocco59]; }),
      ...taskDelGiorno(g).map(t => { const ora = t.scadenza!.length > 10 ? hm(daDt(t.scadenza!)) : ''; return [ora || '98', { t: t.titolo, k: ora, s: 'Promemoria', ic: 'sveglia', f: () => apriTask(t), spunta: { fatto: false, f: () => spuntaTask(t) }, menu: () => MenuLungo.task(t) }] as [string, Blocco59]; })];
  }
  const MAX = 7;   // più di così non si legge in un colpo d'occhio: la giornata si divide in mattina, pomeriggio e sera
  const FASCE = ['Mattina', 'Pomeriggio', 'Sera', 'Senza orario'], fascia = (ora: string) => /^\d\d:/.test(ora) ? FASCE[ora < '13' ? 0 : ora < '19' ? 1 : 2] : FASCE[3];
  type Riga = { ora: string; b: Blocco59; x?: VoceOggi };
  const righe = (): Riga[] => [...studioDiOggi().map(x => ({ ora: x.v.ora || '96', b: bVoce(x), x })), ...impegni().map(([ora, b]) => ({ ora, b }))].sort((a, b) => a.ora < b.ora ? -1 : a.ora > b.ora ? 1 : 0);
  const fatti = (l: Riga[]) => l.filter(r => r.x && r.x.fatto !== undefined).map(r => !!r.x!.fatto);
  function livOggi(): Livello59 {
    const l = righe(), { x, u } = inEvidenza(), ad = l.find(r => stessa(r.x, x)), r = ripassi(), [f, tot] = stepDiOggi(), A = bAdesso(), capo = (y: Riga): Blocco59 => ({ ...y.b, capo: true, k: A.k, sotto: A.sotto });
    // la mattina «Inizia la giornata», la sera «Chiudi»: quando e quale lo decide rigaRituali(), qui diventa un ramo
    const g = rigaRituali(), gt = g?.querySelector('button'), sera = /^\s*Chiudi/.test(gt?.textContent || ''), rito: Blocco59 | null = gt ? { t: sera ? 'Chiudi la giornata' : 'Come hai dormito?', s: sera ? 'Com’è andata, 2 minuti' : 'Inizia la giornata', ic: 'luna', stile: 'lieve', f: () => gt.click() } : null;
    // il motore può partire da qualcosa che non è nel piano di oggi (una carta che scade, un errore da rifare): in evidenza va quella
    const fuori = !ad && u ? A : null;
    const parti = FASCE.map(n => [n, l.filter(y => fascia(y.ora) === n)] as [string, Riga[]]).filter(p => p[1].length);
    return { titolo: 'Oggi', stato: maiuscola(fmt(oggi(), { weekday: 'long', day: 'numeric', month: 'long' })) + (tot ? ', ' + f + ' su ' + tot : ''), barra: tot ? [f, tot] : undefined, fila: true,
      blocchi: [sera ? null : rito, fuori, ...(l.length <= MAX ? l.map(y => y === ad ? capo(y) : y.b) : [ad ? capo(ad) : null, ...parti.map(([n, y]): Blocco59 => { const q = fatti(y), fa = q.filter(Boolean).length, i = y.filter(z => !z.x).length;
        return { t: n, ok: !!q.length && fa === q.length, s: unisci(q.length && (fa === q.length ? 'Tutto fatto, ' : '') + fa + ' su ' + q.length, i && plurale(i, 'impegno', 'impegni')), k: /^\d\d:/.test(y[0].ora) ? 'dalle ' + y[0].ora : y.some(z => z.ora === '0') ? plurale(y.filter(z => z.ora === '0').length, 'scaduto', 'scaduti') : '', barra: q.length ? [fa, q.length] : undefined, f: apri('f|' + n) }; })]),
      r.length ? { t: 'Da ripassare', ic: 'carte', k: minuti(Math.round(r.reduce((t, e) => t + (e.tutti || e.min), 0))), s: plurale(CodaRipasso.conta(), 'cosa', 'cose') + ', prima il più a rischio', f: apri('ripassi') } as Blocco59 : null, sera ? rito : null], avviso: avvisiOggi()[0], piedi: [gt ? null : g, Rami.wind('') ? null : campoRapido()] };
  }
  /** Una parte della giornata. Se è ancora piena, i ripassi del piano (5 minuti l'uno) stanno in un blocco solo. */
  function livFascia(n: string, soloRipassi = false): Livello59 | null {
    const l = righe().filter(r => fascia(r.ora) === n), rp = l.filter(r => r.x?.v.isRipassoFSRS); if (!l.length || soloRipassi && !rp.length) return null;
    if (soloRipassi) return { titolo: 'Ripassi', stato: 'Ripassi, ' + n.toLowerCase(), fila: true, blocchi: rp.map(r => r.b) };
    const uno = l.length > MAX && rp.length > 1, q = fatti(l);
    return { titolo: n, stato: n + (q.length ? ', ' + q.filter(Boolean).length + ' su ' + q.length : ''), barra: q.length ? [q.filter(Boolean).length, q.length] : undefined, fila: true,
      blocchi: l.flatMap(r => !uno || !rp.includes(r) ? [r.b] : r === rp[0] ? [{ t: plurale(rp.length, 'ripasso', 'ripassi'), ic: 'ripeti', k: fascia(r.ora) === FASCE[3] ? '' : r.ora, s: minuti(rp.reduce((t, y) => t + (y.x!.v.min || 0), 0)) + ' in tutto', pezzi: fatti(rp), f: apri('r|' + n) } as Blocco59] : []) };
  }
  function livRipassi(): Livello59 | null {
    const r = ripassi(), oltre = CodaRipasso.oltreTetto(undefined, true).length; if (!r.length) return null;
    return { titolo: 'Da ripassare', fila: true, blocchi: r.slice(0, MAX).map((e, i) => ({ capo: !i, t: pulito(e.titolo), k: minuti(Math.max(1, Math.round(e.min))), s: pulito(e.sotto), f: () => e.apri(), sotto: i ? undefined : h('button.btn', { type: 'button', onclick: () => e.apri() }, icona('play', 18), 'Ripassa') })),
      piedi: r.length > MAX || oltre ? h('p.tenue.piccolo', null, unisci(r.length > MAX && 'Altri ' + (r.length - MAX) + ' oggi', oltre && oltre + ' nei prossimi giorni')) : null };
  }

  // ---------- Una voce ----------
  /** Lezione, quiz, flashcard, appunti, libri. Per i piani dal libro li sa StudioNuovo (la stessa funzione del foglio della voce); per i corsi a schede valgono le azioni di MenuLungo.voce. */
  type T = TipoMat | 'lib';
  const TIPI: [T, string, string, RegExp][] = [['lez', 'Lezione', 'ai', /ezione/], ['quiz', 'Quiz', 'quiz', /^Quiz|omand|quiz/], ['carte', 'Flashcard', 'carte', /^Flashcard|cart[ae]$/], ['app', 'Appunti e mappa', 'appunti', /appunto|mappa/i], ['lib', 'Libri', 'libri', /^Studia/]];
  const trova = (id: string) => tutte().find(y => chiave(y) === id);
  let guasto = false;
  function materiali(x: V) {
    if (!x.v.uid || !PianiAI.eAI(x.p) || guasto) return null;
    if (typeof StudioNuovo === 'undefined') { caricaChunk('studio-nuovo.js', () => typeof StudioNuovo !== 'undefined').then(disegnaDaDati, () => { guasto = true; disegnaDaDati(); }); return null; }
    return StudioNuovo.materialiVoce(x.v as VocePianoAI, x.p as PkPianoAI, x.g);
  }
  function livVoce(id: string): Livello59 | null {
    const x = trova(id); if (!x || x.v.speciale) return null;
    const [t] = nomi(x), fatto = Studio.stepFatto(x.v.k, x.p), d = Studio.dataVoce(x.v, x.g, x.p.id), ora = Studio.conOra(x.v, x.p.id).ora, sp = spunta(x, fatto), m = materiali(x);
    const corto = (s: string) => s.replace(' su ' + x.v.t, '');   // il menu ripete il nome dell'argomento, qui è già in testata
    const az = MenuLungo.voce(x.v, x.p, x.g), sposta = az.find(a => a.t === 'Sposta'), fai = az.filter(a => a !== sposta && !/^Avvia timer/.test(a.t));
    const [ct, cs, ce, cf] = m ? m.n || ['Tutto a posto', 'I ripassi arrivano da soli in Oggi', 'Vedi nel piano', () => apriVoceGiorno({ ...x, spostata: false })] : fai[0] ? [corto(fai[0].t), maiuscola(corto(fai[0].sotto || '')), 'Comincia', fai[0].f] : [t, '', 'Apri', () => apriVoceGiorno({ ...x, spostata: false })];
    const tipo = TIPI.find(y => y[3].test(ct))?.[0], dentro = (k: T) => apri('m|' + k + '|' + id), ha = (k: T) => m && k !== 'lib' ? m.l.filter(y => y.t === k) : [];
    const rami = TIPI.filter(y => y[0] !== tipo).map(([k, n, ic, re]): Blocco59 | null => {
      const l = ha(k), a = az.find(y => re.test(y.t)), manca = { t: n, ic, s: 'Da creare', stile: 'tratteggio' as const };
      if (k === 'lib') return m?.libro ? { t: n, ic, s: m.libro.nome, f: m.libro.apri } : a ? { t: n, ic, s: 'Le pagine da leggere', f: a.f } : { ...manca, s: 'Nessuno collegato', f: () => vai('biblioteca') };
      if (l.length) return { t: n, ic, s: l.length > 1 ? l.length + ' da aprire' : maiuscola(l[0].sotto.split(' · ')[0]), f: dentro(k) };
      if (m && k === 'app') return { ...manca, f: dentro(k) };
      const crea = m ? m.manca[k][2] : k === 'carte' && !a ? () => vaiStudio('carte') : a?.f; return !crea ? null : !m && a && !/^Nuovo/.test(a.t) ? { t: n, ic, s: a.sotto?.includes(t) ? '' : maiuscola(a.sotto || corto(a.t).replace('Appunto: ', '')), f: a.f } : { ...manca, f: crea }; });
    // ciò che non è uno dei rami (il capo toglie il suo: «Costruisci la mappa» in alto non deve far sparire «Nuovo appunto»): timer, prova a freddo, mappa a memoria, il giorno nel piano
    const altre = az.filter(a => a !== sposta && corto(a.t) !== ct && (!!tipo && TIPI.find(y => y[0] === tipo)![3].test(a.t) || !/^(Lezione|Quiz|Flashcard|Appunto|Nuovo appunto|Studia)/.test(a.t))), wi = Rami.wind(t);
    return { titolo: t, stato: unisci(materia(x) || nomi(x)[1], dataRelativa(daYmd(d)).toLowerCase() + (ora ? ' alle ' + ora : '')), blocchi: [{ capo: true, t: ct, s: cs.includes(t) ? '' : cs.replace(/ · /g, ', '), k: 'Comincia da qui', f: tipo && ha(tipo).length ? dentro(tipo) : cf, sotto: h('button.btn', { type: 'button', onclick: cf }, icona('play', 18), ce) }, ...rami],
      piedi: [h('div.rm-piedi', null, wi ? h('button.btn.neutro', { type: 'button', onclick: wi }, 'Chiedi a Wind') : null, sp ? h('button.btn.neutro', { type: 'button', onclick: sp.f }, fatto ? 'Segna da fare' : 'Segna fatto') : null, sposta ? h('button.btn.neutro', { type: 'button', onclick: sposta.f }, 'Sposta') : null),
        tendina('Altre azioni', () => [...altre.map(a => ({ testo: corto(a.t), azione: a.f })), { testo: 'Vedi nel piano', azione: () => apriVoceGiorno({ ...x, spostata: false }) }], 'Altre azioni: ' + t)] };
  }
  /** I materiali di un tipo: quelli che ci sono, poi come farne uno nuovo. */
  function livMat(q: string): Livello59 | null {
    const i = q.indexOf('|'), k = q.slice(0, i) as TipoMat, x = trova(q.slice(i + 1)), m = x && materiali(x), n = TIPI.find(y => y[0] === k)!; if (!x || !m) return null;
    const l = m.l.filter(y => y.t === k), crea = m.manca[k][2], mu = k === 'app' && !l.some(y => y.mappa) ? mappaUnita(x.p, x.v as VocePianoAI) : null, nuovo = (t: string, f: () => void): Blocco59 => ({ t, ic: 'piu', stile: 'tratteggio', f });
    return { titolo: n[1], stato: nomi(x)[0], fila: true, blocchi: [...l.map((y, j): Blocco59 => ({ capo: !j, t: y.tit, s: y.sotto.replace(/ · /g, ', '), ic: j ? n[2] : '', f: () => StudioNuovo.apri(y), menu: () => StudioNuovo.menu(y), sotto: j ? undefined : h('button.btn', { type: 'button', onclick: () => StudioNuovo.apri(y) }, icona('play', 18), 'Apri') })),
      crea ? nuovo(k === 'app' ? 'Nuovo appunto' : k === 'lez' ? 'Crea una lezione' : k === 'quiz' ? 'Crea un quiz' : 'Scrivi una carta', crea) : null, mu ? nuovo('Nuova mappa', () => apriMappa(undefined, mu.o)) : null] };
  }

  // ---------- Esame ----------
  /** L'esame appena fatto chiede com'è andato: resta in Home. «Modalità esame» (ultimi 3 giorni) si dice nel blocco Esame, intera dentro. */
  const esito = () => !!avvisiOggi()[1]?.matches('.oggi-esito'), modo = () => esito() ? null : avvisiOggi()[1];
  /** I piani che portano a quell'esame, dalla loro data; il conto è quello degli step fatti. */
  function pianiDi(data: string): PkPiano[] { return Studio.pianiAttivi().filter(p => (p.vincoliAI?.dataTarget || (p as PkPiano & { generato?: { esame?: string } }).generato?.esame) === data); }
  function conto(l: PkPiano[]): [number, number] { const v = l.flatMap(p => p.giorni.flatMap(g => g.voci.filter(x => !x.speciale).map(x => Studio.stepFatto(x.k, p)))); return [v.filter(Boolean).length, v.length]; }
  const fra = (n: number) => n ? plurale(n, 'giorno', 'giorni') : 'Oggi';
  function bEsame(): Blocco59 {
    const e = esameVicino(); if (!e) return { k: 'Esame', t: 'Nessuno', s: 'Aggiungi la data', stile: 'tratteggio', f: () => vaiStudio('esami') };
    const [f, t] = conto(pianiDi(e.data));
    return { k: 'Esame', t: fra(giorniA(e.data)), s: modo() ? 'Solo ripasso, niente carte nuove' : unisci(e.nome, t && f + ' attività su ' + t), f: apri('esame'), menu: () => MenuLungo.esame(Stato.prendi<Esame>(e.id || '')) };
  }
  function livEsame(): Livello59 | null {
    const e = esameVicino(); if (!e) return null;
    const l = pianiDi(e.data), c = conto(l), rec = Stato.prendi<Esame>(e.id || ''), n = giorniA(e.data), altri = esamiNoti().filter(x => giorniA(x.data) >= 0).length - 1;
    return { titolo: 'Esame', stato: e.nome + ', ' + (n ? 'tra ' + plurale(n, 'giorno', 'giorni') : 'oggi'), barra: c[1] ? c : undefined, blocchi: [
      { capo: true, k: maiuscola(fmt(daYmd(e.data), { weekday: 'long', day: 'numeric', month: 'long' })), t: 'Come sei messo', s: 'Argomenti coperti, ricordo, cosa manca', f: () => apriPreparazione(l[0]), sotto: h('button.btn', { type: 'button', onclick: () => apriPreparazione(l[0]) }, 'Guarda la preparazione') },
      { ic: 'cronometro', t: 'Simulazione', s: 'Prova l’esame, col tempo', f: () => nuovaSimulazione() },
      { ic: 'avvertenza', t: 'Errori', s: 'Le domande da rivedere', f: () => vaiStudio('errori') },
      l.length ? { ic: 'cal', t: l.length > 1 ? 'I piani' : 'Il piano', s: c[0] + ' attività su ' + c[1], f: () => vaiStudio('piano', { piano: l[0].id }) } : null,
      rec ? { ic: 'matita', t: 'Modifica', s: 'Data, ora, materie', f: () => editorEsame(rec), menu: () => MenuLungo.esame(rec) } : null,
      altri > 0 ? { ic: 'bersaglio', t: plurale(altri, 'altro esame', 'altri esami'), f: () => vaiStudio('esami') } : null], piedi: modo() };
  }

  // ---------- Rimaste indietro ----------
  function bIndietro(): Blocco59 | null { const l = indietro(); return l.length ? { k: 'Rimaste indietro', t: plurale(l.length, 'attività', 'attività'), va: 'Sposta', stile: 'tratteggio', f: apri('indietro') } : null; }
  function livIndietro(): Livello59 | null {
    const l = indietro(); if (!l.length) return null;
    const data = (x: V) => Studio.dataVoce(x.v, x.g, x.p.id), ord = l.slice().sort((a, b) => data(a) < data(b) ? -1 : data(a) > data(b) ? 1 : 0), pi = [...new Map(l.map(x => [x.p.id, x.p])).values()].filter(p => p.origine || !p.id.startsWith('v-'));
    return { titolo: 'Rimaste indietro', stato: plurale(l.length, 'attività rimasta indietro', 'attività rimaste indietro'), fila: true, blocchi: [...ord.slice(0, MAX).map(x => bVoce(x, { k: 'era ' + dataRelativa(daYmd(data(x))).toLowerCase() })),
      ord.length > MAX ? { t: 'Altri ' + (ord.length - MAX), s: 'Nel piano', ic: 'cal', stile: 'lieve', f: () => vaiStudio('piano', { piano: ord[MAX].p.id }) } : null],
      piedi: pi.map(p => h('button.btn' + (pi.length > 1 ? '.neutro' : ''), { type: 'button', onclick: () => apriRipianifica(p) }, 'Trova un giorno nuovo' + (pi.length > 1 ? ': ' + p.titolo : ''))) };
  }

  const home = (): Livello59 => ({ titolo: 'Home', stato: maiuscola(fmt(oggi(), { weekday: 'long', day: 'numeric', month: 'long' })), blocchi: [bAdesso(), bOggi(), bEsame(), bIndietro()], piedi: esito() ? avvisiOggi()[1] : null });
  const LIVELLI: Record<string, () => Livello59 | null> = { adesso: livAdesso, oggi: livOggi, ripassi: livRipassi, esame: livEsame, indietro: livIndietro };
  const CON: Record<string, (x: string) => Livello59 | null> = { m: livMat, v: x => livVoce('v|' + x), f: x => livFascia(x), r: x => livFascia(x, true) };   // livelli con un nome dentro: voce, parte della giornata, suoi ripassi
  /** Nessun dato: resta «Inizia in 3 passi» (stessa domanda di vistaOggi). */
  const vuota = () => !Studio.pkStep().length && !Studio.pkPiani().length && !CodaRipasso.conta() && !['evento', 'task', 'nota', 'appunto', 'mazzo', 'mappa'].some(t => Stato.tutti<Rec>(t).some(r => !r.deleted));
  return { nome: 'Home', vuota, radice: home, livello: (id: string): Livello59 | null => id[1] === '|' ? CON[id[0]](id.slice(2)) : LIVELLI[id]?.() || null };
})();
