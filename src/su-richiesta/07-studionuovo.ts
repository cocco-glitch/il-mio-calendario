// 07-studionuovo.ts — «Studio unico» (22/12/2026, progetto diario/progetti/2026-12-22-studio-unico.md, via B). Chunk studio-nuovo.js.
// Le viste della nuova sezione Studio, dietro l'interruttore di Altro › Studio e AI (studioNuovo, 08-viste.ts). Qui: Progressi.
// Ora = il punto più debole e, per materia, ricordo, piano e punti deboli; Memoria = ricordo per argomento, tempo, sonno; Esami = come prima.
const StudioNuovo = (() => {
  /** Carica il modulo di un altro chunk e ridisegna quando arriva; intanto uno scheletro. */
  const arriva = (file: string, c: () => boolean, testo: string): HTMLElement => { caricaChunk(file, c).then(disegnaDaDati, (e: Error) => console.warn(file, e)); return scheletro(testo); };
  const segmenti = <T extends string>(nome: string, voci: [T, string][], ora: T, f: (v: T) => void) => h('div.segmenti', { role: 'tablist', 'aria-label': nome },
    voci.map(([v, t]) => h('button' + (v === ora ? '.attivo' : ''), { type: 'button', role: 'tab', 'aria-selected': String(v === ora), onclick: () => f(v) }, t)));
  const riga = (tit: string, sotto: string, f: () => void, segno?: HTMLElement | null, destra?: string) => h('button.voce-lista', { type: 'button', onclick: f }, segno || null,
    h('span.voce-corpo', null, h('span.voce-titolo', null, tit), h('span.voce-sotto', null, sotto)), destra ? h('span.tenue.piccolo', null, destra) : null, icona('dx', 18));
  /** Il colore ripete la parola scritta accanto, non la sostituisce. */
  const punto = (r: number | null) => h('i.sn-punto', { 'aria-hidden': 'true', style: { background: r == null ? 'var(--linea)' : coloreRicordo(r) } });

  // ---------- Progressi › Ora ----------
  const NOMI_TIPO: Record<string, string> = { Sbarramento: 'Domande di sbarramento', Applicativo: 'Domande applicative', Trabocchetto: 'Domande trabocchetto', Problema: 'Problemi', Completamento: 'Completamenti' };
  const nomeTipo = (t: string) => NOMI_TIPO[t] || t;
  /** Sotto 8 risposte la percentuale balla troppo per dire «debole»; dall'85% in su non lo è (stessa soglia di sezionePuntiDeboli). */
  const MIN_RISPOSTE = 8, DEBOLE = .85;
  interface Debole { m: string; tipo: string; ok: number; tot: number; altri: [number, number] }
  function tipiDeboli(): Debole[] {
    if (typeof puntiDeboli === 'undefined') return [];
    return puntiDeboli().gruppi.filter(g => g.chiave !== 'SIM').flatMap(g => g.righe.filter(r => r.tot >= MIN_RISPOSTE && r.ok / r.tot < DEBOLE).map(r => {
      const a = g.righe.filter(x => x !== r); return { m: g.chiave, tipo: r.tipo, ok: r.ok, tot: r.tot, altri: [a.reduce((n, x) => n + x.ok, 0), a.reduce((n, x) => n + x.tot, 0)] as [number, number] }; }))
      .sort((a, b) => a.ok / a.tot - b.ok / b.tot || b.tot - a.tot);
  }
  /** Le domande di un tipo in una materia: quelle sul dispositivo, poi le schede della banca già fatte. Prima le sbagliate, poi le mai viste, poi le più vecchie. */
  async function allenati(m: string, tipo: string): Promise<void> {
    if (typeof materiaQuiz === 'undefined') return;
    const l = ArchivioQuiz.locali().filter(x => x.d.lv === tipo && stessaMateria(materiaQuiz(x.sk), m)).map(x => x.d), immagini: Record<string, string> = {};
    for (const p of Stato.tutti<Progresso>('progresso')) {
      const sk = p.id.slice(5), t = l.length < 40 && (p.deboli || []).some(x => x[0] === tipo && x[2]) && stessaMateria(materiaQuiz(sk), m) && !ArchivioQuiz.scheda(sk) ? trovaScheda(sk) : null; if (!t) continue;
      try { const b = await Banca.scheda(t.pk, t.m, t.micro, t.s); l.push(...b.domande.filter(d => d.lv === tipo)); Object.assign(immagini, b.immagini); } catch (e) { console.warn('Allenati: scheda', sk, e); }
    }
    const peso = (d: DomB) => { const s = Stato.prendi<StatQ>('sq-' + d.id); return !s || s.deleted || !s.n ? '1' : s.esito ? '2' + s.ultima : '0' + s.ultima; };
    const lista = [...new Map(l.map(d => [d.id, d])).values()].map(d => [peso(d), d] as [string, DomB]).sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0).slice(0, QuizRifare.MAX).map(x => x[1]);
    if (!lista.length) { avviso('Queste domande non sono su questo dispositivo: crea un quiz nuovo da Studio.', 6000); return; }
    QuizRifare.apriLista({ domande: lista, immagini, materia: m }, nomeTipo(tipo), nomeMateria(m) + ' · ' + plurale(lista.length, 'domanda', 'domande') + ', prima quelle sbagliate');
  }
  function puntoDebole(l: Debole[], quiz: number): HTMLElement {
    const d = l[0];
    if (!d) return h('section.card.sn-debole', null, h('h2.card-titolo', null, 'Il punto più debole'),
      h('p.tenue', null, quiz ? 'Nessun tipo di domanda sotto l’85%.' : 'Compare quando hai fatto qualche quiz: servono almeno ' + MIN_RISPOSTE + ' risposte dello stesso tipo.'));
    const [ao, at] = d.altri;
    return h('section.card.sn-debole', null, h('h2.card-titolo', null, 'Il punto più debole'),
      h('p.sn-grande', null, nomeTipo(d.tipo)),
      h('p.tenue', null, nomeMateria(d.m) + ': ne hai sbagliate ' + (d.tot - d.ok) + ' su ' + d.tot + (at >= MIN_RISPOSTE ? ', contro ' + (at - ao) + ' su ' + at + ' degli altri tipi.' : '.')),
      h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => void allenati(d.m, d.tipo) }, 'Allenati su queste')));
  }
  const conConcetti = () => Stato.tutti<Memoria>('memoria').some(m => String(m.er || '').startsWith('con:'));
  /** I concetti verificati e deboli di una materia (solo quiz con concetti: altrove restano i tipi di domanda, decisione b). */
  function concettiDeboli(m: string): { sk: string; et: string; motivo: string; r: number | null }[] {
    if (typeof Concetti === 'undefined') return [];
    return Concetti.riepilogo(Stato.tutti<MemoriaCon>('memoria'), ymd(oggi())).filter(r => stessaMateria(trovaScheda(r.sk)?.m || PianiAI.materiaDiSk(r.sk) || '', m))
      .flatMap(r => r.concetti.filter(c => c.p.stato === 'da_studiare' || c.p.stato === 'da_consolidare').map(c => ({ sk: r.sk, et: c.etichetta, motivo: c.p.motivo, r: c.p.ultimaAcc })))
      .sort((a, b) => (a.r ?? 1) - (b.r ?? 1));
  }
  function materia(m: string, tipi: Debole[]): HTMLElement {
    const g = ymd(oggi()), ric = Ripassi.ricordoMateria(m, g), passi = Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(x => x.voci.filter(v => !v.speciale && materiaDi(v.k) === m).map(v => Studio.stepFatto(v.k, p))));
    const mie = tutteLeSchede().filter(x => x.mat.m === m), fatte = mie.filter(x => Studio.fatta(x.s.id)).length;
    const es = esamiNoti().filter(e => e.data >= g && (e.materie || []).some(x => stessaMateria(x, m))).sort((a, b) => a.data < b.data ? -1 : 1)[0], gg = es ? giorniA(es.data) : 0;
    const con = concettiDeboli(m), miei = tipi.filter(d => stessaMateria(d.m, m)), n = con.length || miei.length;
    return h('section.card', null,
      h('div.card-testa', null, h('h2.card-titolo', { style: { '--c': coloreMateria(m) } }, nomeMateria(m)), es ? h('span.tenue.piccolo', null, gg ? 'esame tra ' + plurale(gg, 'giorno', 'giorni') : 'esame oggi') : null),
      h('div.numeri', null, numeroRicordo(ric),
        passi.length ? numero(Math.round(passi.filter(Boolean).length * 100 / passi.length) + '%', 'del piano') : null,
        mie.length ? numero(fatte + '/' + mie.length, 'schede') : null,
        numero(String(n), n === 1 ? 'punto debole' : 'punti deboli')),
      con.length ? con.slice(0, 3).map(c => riga(c.et, c.motivo, () => void caricaMotoreStudio().then(() => VerificaConcetti.avvia(c.sk, [c.et])), punto(c.r)))
        : miei.slice(0, 3).map(d => riga(nomeTipo(d.tipo), d.ok + ' giuste su ' + d.tot, () => void allenati(d.m, d.tipo), punto(d.ok / d.tot))),
      rigaRicordo(m, ric, g), argomentiMateria(m));
  }
  function ora(): (HTMLElement | null)[] {
    if (typeof puntiDeboli === 'undefined' || typeof sezionePuntiDeboli === 'undefined') return [h('section.card', null, arriva('progressi.js', () => typeof puntiDeboli !== 'undefined', 'Carico i progressi'))];
    if (typeof Concetti === 'undefined' && conConcetti()) void caricaMotoreStudio().then(disegnaDaDati, () => undefined);
    const quiz = puntiDeboli().quiz, tipi = tipiDeboli(), codici: string[] = [];
    for (const m of [...Studio.pianiAttivi().flatMap(p => p.giorni.flatMap(g => g.voci.filter(v => !v.speciale).map(v => materiaDi(v.k)))), ...Studio.pkStep().flatMap(p => p.materie.map(x => x.m)), ...Ripassi.materieConRicordo()])
      if (m && !codici.some(c => c === m || stessaMateria(c, m))) codici.push(m);
    const schede = codici.map(m => materia(m, tipi)); schede[0]?.setAttribute('data-sez', 'schede');
    return [puntoDebole(tipi, quiz), ...schede,
      quiz ? h('details.og-piega', { 'data-chiave': 'sn-tipi' }, h('summary', null, h('span', null, 'Tutti i tipi di domanda'), icona('dx', 18)), sezionePuntiDeboli()) : null,
      vistaErrori()];
  }

  // ---------- Progressi › Memoria ----------
  let tuttiArg = false;
  /** Ricordo di ogni argomento dei piani attivi e dei corsi, dal più debole: stesso calcolo della previsione d'esame (Esito.argomenti), a oggi. */
  function ricordo(): HTMLElement {
    const card = (...x: Figlio[]) => h('section.card', null, h('h2.card-titolo', null, 'Ricordo per argomento'), ...x);
    if (typeof Esito === 'undefined') return card(arriva('esito.js', () => typeof Esito !== 'undefined', 'Carico il ricordo'));
    const g = ymd(oggi()), base = { chiave: '', chiavi: [], data: g, nome: '' }, piani = Studio.pianiAttivi().filter(p => PianiAI.eAI(p)) as PkPianoAI[];
    const l = [...piani.flatMap(p => Esito.argomenti({ ...base, materie: [], pianoId: p.id }).map(a => ({ a, u: Materiali.di(p.id, a[0]), pid: p.id }))),
      ...Esito.argomenti({ ...base, materie: Studio.pkStep().flatMap(k => k.materie.map(m => m.m)) }).map(a => ({ a, u: '', pid: '' }))].filter(x => x.a[2] != null).sort((x, y) => x.a[2]! - y.a[2]!);
    if (!l.length) return card(h('p.tenue', null, 'Compare dopo il primo ripasso di flashcard o domande di un argomento.'));
    const MAX = 6, viste = tuttiArg ? l : l.slice(0, MAX);
    return card(...viste.map(({ a, u, pid }) => { const n = u ? Materiali.dellUnita(u).filter(m => m.t === 'carte').reduce((t, m) => t + m.n, 0) : 0;
      return riga(a[1], Fsrs.parola(a[2]!) + (n ? ' · ' + plurale(n, 'carta', 'carte') + ' da ripassare' : ''), () => n ? void avviaCarte([mazzoPiano(pid, a[0])], a[1], { richiesta: true }) : u ? vaiStudio('piano', { piano: pid }) : vaiStudio('piano', { sub: a[0] }), punto(a[2])); }),
      l.length > MAX && !tuttiArg ? h('button.btn-testo', { type: 'button', onclick: () => { tuttiArg = true; disegna(); } }, 'Mostra tutti · ' + l.length) : null,
      h('p.tenue.piccolo', null, 'Stima a fasce con i pesi medi, non ancora tarata su di te.'));
  }
  const STRUMENTI: [string, RegExp][] = [['Lezioni', /^(lezione|ascolto|aula|riascolto)$/], ['Quiz', /^(quiz|simulazione|pretest|verifica)$/], ['Flashcard', /^carte$/], ['Libro', /^lettore$/], ['Appunti e mappe', /^(mappe|penna)$/], ['Ripassi', /^ripasso$/]];
  /** Tempo per strumento negli ultimi 7 giorni, misurato dall'app. Il timer è un'altra misura (può coprire le stesse ore): sta in una riga sua, mai sommato. */
  function tempo(): HTMLElement {
    const card = (...x: Figlio[]) => h('section.card', null, h('h2.card-titolo', null, 'Tempo di studio, ultimi 7 giorni'), ...x);
    if (typeof Uso === 'undefined') return card(arriva('uso.js', () => typeof Uso !== 'undefined', 'Carico il tempo'));
    const g = oggi(), ev = Uso.leggi(ymd(piuGiorni(g, -6)), ymd(g)), t = STRUMENTI.map(([n, re]) => [n, Math.round(ev.filter(e => re.test(e.s)).reduce((s, e) => s + e.sec, 0) / 60)] as [string, number]).filter(x => x[1]).sort((a, b) => b[1] - a[1]);
    const timer = minutiStudio(piuGiorni(g, -6), g), max = t.length ? t[0][1] : 1;
    return card(t.length ? t.map(([n, m]) => h('div.debole-riga', null, h('span.debole-tipo', null, n), h('span.debole-barra', { 'aria-hidden': 'true' }, h('span', { style: { width: m * 100 / max + '%', background: 'var(--accento)' } })), h('span.debole-n', null, durata(m))))
      : h('p.tenue', null, 'Ancora niente negli ultimi 7 giorni.'),
      h('p.tenue.piccolo', null, timer ? 'Con il timer: ' + durata(timer) + '. È una misura a parte: può comprendere gli stessi minuti.' : 'Lo misura l’app mentre usi gli strumenti; il timer ▶ serve per lo studio fuori dall’app.'));
  }
  function memoria(): (HTMLElement | null)[] {
    return [ricordo(), conConcetti() ? sezionePadronanza() : null, tempo(), sezioneSonno()];
  }

  // ---------- Studio › Materiali ----------
  const ICONE: Record<TipoMat, string> = { lez: 'libro', quiz: 'quiz', carte: 'carte', app: 'appunti' };
  const FILTRI: ['' | TipoMat, string][] = [['', 'Tutto'], ['quiz', 'Quiz'], ['carte', 'Carte'], ['lez', 'Lezioni'], ['app', 'Appunti']];
  const lezione = (id: string, o: { inizio?: boolean; ascolta?: boolean } = {}) => { const z = Stato.prendi<LezioneRec>(id)!; void caricaFontiStudio().then(() => caricaChunk('lezione.js', () => typeof Lezione !== 'undefined'))
    .then(() => Lezione.apri(z.fileId, z.pagine, { titolo: z.titolo, voce: z.voce, piano: z.piano, alChiudi: disegna, ...o })).catch((e: Error) => avviso('Non riesco ad aprire la lezione: ' + e.message)); };
  function apri(m: Materiale): void {
    if (m.t === 'quiz') CreaQuiz.apri(CreaQuiz.tutti().find(r => r.id === m.id)!, disegna);
    else if (m.t === 'carte') { UI.studioVista = 'materiali'; (UI as any).mazzoAperto = m.id; vai('studio'); }
    else if (m.t === 'lez') lezione(m.id);
    else if (m.mappa) apriMappa(m.id); else apriAppunto(Stato.prendi<Appunto>(m.id));
  }
  /** Tocco prolungato: scorciatoie che esistono anche altrove (⋯ del mazzo, «I miei quiz», dentro la lezione e l'appunto). */
  function menu(m: Materiale): (VoceLungo | null)[] {
    if (m.t === 'app') return m.mappa ? menuMappa(Stato.prendi<MappaRec>(m.id)!) : menuAppunto(Stato.prendi<Appunto>(m.id)!);
    if (m.t === 'lez') return [{ t: 'Riprendi', ic: 'play', f: () => lezione(m.id) }, { t: 'Dall’inizio', ic: 'ripeti', f: () => lezione(m.id, { inizio: true }) }, { t: 'Ascolta', ic: 'altoparlante', f: () => lezione(m.id, { ascolta: true }) }];
    if (m.t === 'carte') return [{ t: 'Ripassa', ic: 'play', f: () => void avviaCarte([m.id], m.tit, { richiesta: true }) }, { t: 'Apri il mazzo', ic: 'carte', f: () => apri(m) }, { t: 'Altre azioni', sotto: 'Rinomina, esporta, elimina', ic: 'ingranaggio', f: () => opzioniMazzo(Stato.prendi<Mazzo>(m.id)!) }];
    return [{ t: 'Apri', ic: 'quiz', f: () => apri(m) }, ...(typeof Crea === 'undefined' ? [] : Crea.menuQuiz(CreaQuiz.tutti().find(r => r.id === m.id)!, disegna))];
  }
  const rigaMat = (m: Materiale) => lungo(riga(m.tit, UI.matTipo && m.u ? m.sotto + ' · ' + dove(m) : m.sotto, () => apri(m), icona(m.mappa ? 'mappa' : ICONE[m.t], 20), dataRelativa(new Date(m.quando)).toLowerCase()), () => menu(m), m.tit);
  /** Con un filtro l'elenco è unico: l'argomento (o, se il titolo lo dice già, il piano) sta nella riga. */
  const dove = (m: Materiale) => { const z = Materiali.tutto().u.get(m.u)!; return z.x.titolo === m.tit ? z.p.titolo : z.x.titolo; };
  /** Si cerca nel titolo, nell'argomento e, per appunti e mappe, anche dentro il testo. */
  function trovati(): Materiale[] {
    const { l, u } = Materiali.tutto(), q = norm(UI.matCerca).trim();
    return l.filter(m => (!UI.matTipo || m.t === UI.matTipo) && (!q || norm(m.tit + ' ' + (u.get(m.u)?.x.titolo || '')).includes(q)
      || m.t === 'app' && (m.mappa ? norm(Stato.prendi<MappaRec>(m.id)!.nodi.map(n => n.t).join(' ')).includes(q) : normRec('mat:' + m.id, Stato.prendi<Appunto>(m.id)!.testo || '').includes(q))));
  }
  function elencoMat(): HTMLElement {
    const l = trovati(), { u } = Materiali.tutto(), piu = Studio.pkPiani().length > 1, gruppi = new Map<string, Materiale[]>();
    for (const m of l) { const k = UI.matTipo ? '*' : m.u, g = gruppi.get(k); if (g) g.push(m); else gruppi.set(k, [m]); }
    const voci = [...gruppi].sort((a, b) => +!a[0] - +!b[0]);   // dal più recente (l è già in ordine); «Senza argomento» in fondo
    return h('div.sn-elenco', { 'aria-live': 'polite' }, l.length ? aBlocchi('materiali', UI.matTipo + '|' + UI.matCerca, voci.map(([k, x]) => ({ voci: x, sezione: (): [HTMLElement, HTMLElement] => {
      const z = u.get(k), s = h('section.card', null, k === '*' ? null : h('div.card-testa', null, h('h2.card-titolo', null, z ? z.x.titolo : 'Senza argomento'), h('span.tenue.piccolo', null, (z && piu ? z.p.titolo + ' · ' : '') + x.length))); return [s, s]; } })), rigaMat)
      : h('section.card', null, UI.matCerca ? vuoto('Prova con altre parole.', 'Niente con questo nome', ['Cancella la ricerca', () => { UI.matCerca = ''; disegna(); }])
        : vuoto('Un quiz, un mazzo, un appunto o una mappa: tutto quello che crei arriva qui.', 'Ancora niente', ['Crea', () => apriCrea(UI.matTipo === 'app' ? 'appunti' : UI.matTipo === 'carte' ? 'carte' : UI.matTipo === 'quiz' ? 'quiz' : undefined)])));
  }
  const altroMat = () => tendina('⋯', () => [
    { testo: 'I miei quiz', azione: () => CreaQuiz.elenco(), gruppo: 'Gestisci' },
    { testo: 'Ripasso su misura', azione: () => void caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.apri()), gruppo: 'Gestisci' },
    { testo: 'Seleziona appunti', azione: () => void caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.appunti()), gruppo: 'Gestisci' },
    { testo: 'Flashcard', azione: () => void importaCarte(), gruppo: 'Importa' }, { testo: 'Appunti', azione: () => void importaAppunti(), gruppo: 'Importa' }, { testo: 'Sposta quiz importati', azione: () => ImportaDrive.gestisci(), gruppo: 'Importa' },
    { testo: 'Nuovo mazzo', azione: () => void chiedi('Nome del mazzo', [{ testo: 'Crea', valore: '' }], '', '').then(n => { if (n) editorCarta(Carte.nuovoMazzo(n).id); }), gruppo: 'Crea' },
    { testo: 'Nuovo corso a schede', azione: () => editorCorso(), gruppo: 'Crea' }, { testo: 'Centro di creazione (avanzato)', azione: () => conCrea(() => Crea.avanzati()), gruppo: 'Crea' }], 'Gestisci, importa e crea');
  function materiali(): (HTMLElement | null)[] {
    const mz = (UI as any).mazzoAperto as string | undefined, aperto = mz && Stato.prendi<Mazzo>(mz); if (aperto && !aperto.deleted) return [vistaMazzo(aperto)];
    if (typeof Crea === 'undefined') void caricaChunk('crea.js', () => typeof Crea !== 'undefined').catch(() => undefined);   // le azioni del tocco prolungato sui quiz
    let el = elencoMat(), attesa = 0; const t = UI.matTipo, n = AIGen.proposte().length, carte = t === 'carte' ? Carte.conta() : null, ora = carte ? carte.nuove + carte.ripasso : 0;
    const cerca = h('input.campo', { type: 'search', placeholder: 'Cerca tra i materiali', 'aria-label': 'Cerca tra i materiali', value: UI.matCerca,
      oninput: () => { UI.matCerca = cerca.value; clearTimeout(attesa); attesa = setTimeout(() => { const x = elencoMat(); el.replaceWith(x); el = x; }, 150) as unknown as number; } }) as HTMLInputElement;
    return [h('div.sn-cerca', null, cerca, altroMat()),
      h('div.sn-filtri', { role: 'group', 'aria-label': 'Tipo di materiale' }, FILTRI.map(([v, nome]) => h('button.chip' + (v === t ? '.attivo' : ''), { type: 'button', 'aria-pressed': String(v === t), onclick: () => { UI.matTipo = v; disegna(); } }, nome))),
      t === 'quiz' && AIGen.piuDebole() ? AIGen.sezione() : n && (!t || t === 'quiz') ? h('section.card', null, riga(n === 1 ? '1 domanda da approvare' : n + ' domande da approvare', 'Scritte dall’AI, non ancora usate', () => AIGen.coda(), icona('ai', 20))) : null,
      t === 'carte' ? MazziPiani.sezione(disegna) : null,
      ora ? h('button.btn', { type: 'button', onclick: () => void avviaCarte(undefined, 'Tutti i mazzi') }, icona('play', 18), ' Ripassa ' + plurale(ora, 'carta', 'carte')) : null, el];
  }

  // ---------- Studio ----------
  function studio(): HTMLElement {
    if (UI.studioSub) { const t = Studio.trovaSotto(UI.studioSub); if (t) return vistaSottostep(t.pk, t.mat, t.sub); UI.studioSub = null; }
    const mat = UI.studioVista === 'materiali' || UI.studioVista === 'carte';
    return h('div.pagina.sn', null, segmenti('Sezioni di Studio', [['piano', 'Piano'], ['materiali', 'Materiali']], mat ? 'materiali' : 'piano', v => { UI.studioVista = v as 'piano' | 'materiali'; delete (UI as any).mazzoAperto; UI.pianoScorso = false; disegna(); }),
      ...(mat ? materiali() : corpoPiano()));
  }

  // ---------- Progressi ----------
  function progressi(): HTMLElement {
    if (UI.studioSub) { const t = Studio.trovaSotto(UI.studioSub); if (t) return vistaSottostep(t.pk, t.mat, t.sub); UI.studioSub = null; }
    const v = UI.progVista, el = h('div.pagina.sn', null, segmenti('Pagine di Progressi', [['ora', 'Ora'], ['memoria', 'Memoria'], ['esami', 'Esami']], v, x => { UI.progVista = x; UI.studioScorri = ''; disegna(); document.querySelector('main')!.scrollTop = 0; }),
      ...(v === 'esami' ? [vistaEsami()] : v === 'memoria' ? memoria() : ora()));
    const sez = UI.studioScorri, dove = sez && el.querySelector('[data-sez="' + sez + '"]');
    if (dove) { UI.studioScorri = ''; requestAnimationFrame(() => dove.scrollIntoView({ block: 'start' })); }
    return el;
  }
  return { progressi, studio, tipiDeboli, allenati };
})();
