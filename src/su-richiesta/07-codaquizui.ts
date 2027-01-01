// ============================================================
// 07-codaquizui.ts - P0-C: generazione, qualita, correzione chirurgica e innesto.
// ============================================================

const CodaQuizUI = (() => {
  const etichettaStato: Record<StatoLavoroQuiz, string> = { in_coda: 'In coda', in_esecuzione: 'In esecuzione', in_pausa: 'In pausa', completato: 'Completato', annullato: 'Annullato' };
  /** U-087 (08/12): i lavori del foglio della coda. Restano fuori quelli di «Crea quiz» (qcreato) e di «Verifica lettura» (studioVerifica): hanno il loro foglio e la loro corsa. */
  const diCoda = (l: LavoroQuiz) => l.sorgente.tipo !== 'qcreato' && !l.specifica.studioVerifica;
  /** 21/12 (controllo del blocco): il piano è stato eliminato. I suoi lavori restano fermi in coda, senza spendere AI: con «Annulla» ripartono. */
  const pianoVia = (id: unknown): boolean => !!id && !!Stato.rec.get('pk-' + id)?.deleted;
  const daFare = (l: LavoroQuiz) => diCoda(l) && !pianoVia(l.specifica.pianoId);
  const dataOra = (n: number | null) => n ? new Date(n).toLocaleString('it-IT', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' }) : '';
  function scarica(l: LavoroQuiz): void {
    // U-075: lo stesso pacchetto dell'innesto ({meta, quiz}), che l'import rilegge; senza step numerico resta il solo elenco di domande
    let j: unknown;
    try { j = CodaQuizQualita.pacchetto(l); }
    catch (_) { j = { formato: 'quiz-v2', quiz: l.risultati || [] }; avviso('Scaricato senza step: per reimportarlo indica lo step del lavoro (per esempio 3.3).', 7000); }
    const a = document.createElement('a'), blob = new Blob([JSON.stringify(j, null, 2)], { type: 'application/json' });
    a.href = URL.createObjectURL(blob); a.download = 'quiz-generato-' + l.id + '.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  /** `tutte`: da «Prepara i quiz dell'esame» del piano, tutte le unità già spuntate (05/12, intervento 2).
   *  `unita` (16/12 notte, «Prepara la giornata», 07-giornata.ts): solo il caricatore a passi sugli argomenti scelti, le mancanti partono da sole;
   *  `carte`: le domande pronte diventano flashcard (fase «Flashcard»); `intensita`: 1–4 della quantità automatica. */
  type Apertura = { pianoId?: string; tutte?: boolean; unita?: string[]; /** N121: più piani insieme, ognuno coi suoi argomenti */ piani?: { pianoId: string; unita: string[] }[]; carte?: boolean; intensita?: string; /** dalla pillola: si guarda la corsa com'è, senza ricalcolare quante ne servono */ riapri?: boolean };
  /** Pillola (21/12, voce assegnata da B): le opzioni dell'ultima apertura. Toccando la pillola dopo «Chiudi» torna lo stesso foglio
   *  (con «Prepara la giornata» o «Tutto il piano», l'anello), non la schermata della coda. */
  let ultima: Apertura = {};
  // A1: le unità di un piano AI diventano i microstep, con pagine, concetti, densità, livelli e minuti del calendario
  const pianiAI = (): PkPianoAI[] => Studio.pkPiani().filter(p => (p as PkPiano).origine === 'ai_neuro') as unknown as PkPianoAI[];
  const unitaDi = (p: PkPianoAI) => PianificazioneQuiz.daPianoAI(p, (v, g) => Studio.dataVoce(v, g, p.id));
  const materiaDi = (p: PkPianoAI) => nomeMateria(p.vincoliAI.materiaCodice) || p.vincoliAI.materiaCodice;
  const libroDi = (p: PkPianoAI) => { const f = new Set(p.vincoliAI.sorgentiDriveIds || []); return libriScelta().find(l => l.pdf.some(x => x.id && f.has(x.id))); };
  /** N121: un piano della giornata con gli argomenti scelti e i conti suoi. Ogni piano numera i propri argomenti da U1: la chiave è sempre piano + argomento.
   *  Il tipo GruppoCoda sta in 07-rami12coda.ts, che lo usa anche lei. */
  const chiaveU = (pid: unknown, id: unknown) => pid + '|' + id;
  function gruppo(p: PkPianoAI, ids: string[]): GruppoCoda { return { p, ids: new Set(ids), unita: new Map(unitaDi(p).map(x => [x.micro.id, x])), cop: new Map(), quote: new Map() }; }
  async function conta(account: string, g: GruppoCoda, intensita: number): Promise<void> {
    g.cop = await CodaQuiz.coperti(account, g.p.id);
    g.quote = new Map(PianificazioneQuiz.calcola({ modalita: 'auto', intensita: intensita as IntensitaQuiz, microstep: [...g.unita.values()].filter(u => g.ids.has(u.micro.id)).map(u => u.micro), gia: g.cop }).perMicrostep.map(x => [x.id, x]));
  }
  /** I PDF di un libro della Biblioteca, col loro id (le unità del piano li ritrovano per fileId). */
  async function vociLibro(l: LibroRec): Promise<FonteQuiz[]> {
    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
    return l.pdf.map(x => { const id = x.id || x.nome; return { id, pdf: x, scarica: async () => (await Biblioteca.file(id)).blob }; });
  }
  /** A1: le fonti Drive del piano, con il loro id. 17/12: i PDF delle unità scelte (un piano nato dall'indice li ha dal libro del piano); senza, le fonti del piano. */
  async function vociPiano(p: PkPianoAI, unita: Map<string, UnitaPianoCoda>, scelte: string[], dice: (t: string) => void): Promise<FonteQuiz[]> {
    const loro = scelte.map(id => unita.get(id)?.micro.fileId).filter((x): x is string => !!x && x !== 'indice'), ids = Array.from(new Set(loro.length ? loro : p.vincoliAI.sorgentiDriveIds || []));
    if (!ids.length) throw new Error('il piano non ha fonti Drive: scegli i PDF o incolla il testo');
    dice('Scarico da Drive i PDF del piano (' + ids.length + ')…');
    // 17/12 (foto dell'utente): la fonte del piano ritrova il PDF del libro anche se nel frattempo è stato sostituito, copiato su Drive,
    // messo nel cestino o se il piano conosce solo il nome del file; l'id resta quello del piano (le unità lo cercano per fileId)
    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
    return ids.map(id => {
      const nome = [...unita.values()].find(u => u.micro.fileId === id)?.micro.nomeFile || p.unita.find(u => u.fileId === id)?.nomeFile, f = pdfDelLibro(id, nome, p.vincoliAI.materiaCodice)?.f || (nome ? { nome } as PdfLibro : undefined);   // 17/12: stesso helper della lezione dal piano
      return { id, pdf: f || { id, nome: 'PDF del piano caricato solo su un dispositivo (' + id.slice(0, 14) + '…)' }, scarica: async () => f && f.id ? (await Biblioteca.file(f.id)).blob : Drive.scaricaBlob(id) }; });
  }
  /** N121: i lavori che mancano ai gruppi, ognuno dal suo libro e con la sua materia, in una fila sola. Un piano che non riesce tiene il suo errore e non ferma gli altri. */
  async function creaGruppi(account: string, G: GruppoCoda[], carte: boolean, riapri: boolean, dice: (t: string) => void): Promise<LavoroQuiz | null> {
    const ora = Date.now(), manc = G.map(g => [...g.quote.values()].filter(q => { const c = g.cop.get(q.id); return c?.l ? !riapri && CodaQuiz.quantitaPer(c.l, c.pronte, q.quantita) > Number(c.l.specifica.quantita) : (c?.pronte || 0) < q.quantita; }));
    const posto = new Map(PianificazioneQuiz.intreccia(G.map((g, i) => manc[i].map(q => ({ k: chiaveU(g.p.id, q.id), data: g.unita.get(q.id)!.primaData })))).map((x, i) => [x.k, ora + i])); let primo: LavoroQuiz | null = null;
    for (const [i, g] of G.entries()) {
      g.errore = undefined; const Q = manc[i].map(q => ({ ...q, creatoIl: posto.get(chiaveU(g.p.id, q.id))! })), L: LavoroQuiz[] = []; if (!Q.length) continue;
      try {
        if (Q.every(q => g.cop.get(q.id)?.l)) for (const q of Q) { const c = g.cop.get(q.id)!; L.push(await CodaQuiz.amplia(account, c.l!.id, c.pronte, q.quantita, q.creatoIl)); }   // N78 «Completa»: i lavori hanno già le loro pagine, niente da riscaricare
        else {
          const l = libroDi(g.p), ids = Q.map(q => q.id); if (l) dice('Leggo «' + l.nome + '» dalla Biblioteca…');
          L.push(...await CodaQuizRunner.creaPianoDaFileConId(account, l ? await vociLibro(l) : await vociPiano(g.p, g.unita, ids, dice),
            { quantita: 30, materia: materiaDi(g.p), argomento: '', step: '', microstep: ids[0], categoria: CategoriaQuiz.attuale(), pianoId: g.p.id, ...(carte ? { carte } : {}) }, { totale: Q.reduce((n, q) => n + q.quantita, 0), perMicrostep: Q, avvisi: [] }));
        }
        for (const l of L) if (l.stato !== 'completato' && (!primo || l.creatoIl < primo.creatoIl)) primo = l;
      } catch (e) { g.errore = String(e instanceof Error ? e.message : e); g.scarico = !!(e as { scarico?: boolean } | null)?.scarico; }
    }
    return primo;
  }
  function apri(o: Apertura = {}): void {
    const giornate = (o.piani || (o.unita?.length ? [{ pianoId: o.pianoId || '', unita: o.unita }] : [])).flatMap(x => { const p = pianoVia(x.pianoId) ? undefined : pianiAI().find(y => y.id === x.pianoId); return p && x.unita.length ? [gruppo(p, x.unita)] : []; });
    if (pianoVia(o.pianoId) || (o.piani || o.unita?.length) && !giornate.length) o = { riapri: o.riapri };   // la pillola di un piano eliminato: prima si ripiegava sul primo piano rimasto e partivano da soli i suoi quiz
    ultima = o;
    const account = CodaQuiz.accountAttuale(), materia = campoMateria(materieScelta().map(([, n]) => [n, n] as [string, string]), '', n => { materiaPerNome(n); return n.trim(); }, true);   // U-035 M: selettore unico (prima testo libero)
    const argomento = h('input', { type: 'text', placeholder: 'Argomento', 'aria-label': 'Argomento del quiz' }) as HTMLInputElement;
    const step = h('input', { type: 'text', placeholder: 'Step (es. 3.3)', 'aria-label': 'Step di destinazione del quiz' }) as HTMLInputElement;
    const microstep = h('input', { type: 'text', placeholder: 'Microstep, anche più di uno (es. 3.3.1, 3.3.2)', 'aria-label': 'Microstep di destinazione del quiz' }) as HTMLInputElement;
    const quantita = h('input', { type: 'number', min: '1', value: '30', inputmode: 'numeric', 'aria-label': 'Numero di domande' }) as HTMLInputElement;
    const modalita = h('select', { 'aria-label': 'Modalità quantità quiz' }, h('option', { value: 'auto' }, 'Automatica'), h('option', { value: 'manuale' }, 'Totale manuale')) as HTMLSelectElement;
    const intensita = h('select', { 'aria-label': 'Intensità quantità quiz' }, h('option', { value: '1' }, 'Leggera'), h('option', { value: '2' }, 'Normale'), h('option', { value: '3' }, 'Intensa'), h('option', { value: '4' }, 'In base al tempo')) as HTMLSelectElement;
    intensita.value = o.intensita || '2';
    const proposta = h('div.centro-nota', { role: 'status', 'aria-live': 'polite', 'data-piano-quantita': '' }, 'Indica uno o più microstep e calcola la proposta.') as HTMLElement;
    const testo = h('textarea', { rows: '8', placeholder: 'Incolla appunti o testo del libro…', 'aria-label': 'Testo da cui generare il quiz' }) as HTMLTextAreaElement;
    const pdf = h('input', { type: 'file', accept: 'application/pdf,.pdf', multiple: true, 'aria-label': 'Uno o più PDF testuali da cui generare il quiz' }) as HTMLInputElement;
    const stato = h('p.piccolo', { role: 'status', 'aria-live': 'polite' }, 'La coda continua anche a foglio chiuso, finché l’app è aperta, e riprende da sola quando la riapri. Non lavora a browser o dispositivo chiusi.');
    const elenco = h('div', { 'data-coda-aperta': '1' }), acFoglio = new AbortController(), quote = QuoteUI.pannello(acFoglio.signal); let occupato = false, ripresa = 0, guida = false;
    // 04/12: una riga sola sullo stato dell'AI; provider, chiavi e quote restano in «Dettagli tecnici» in fondo
    const aiRiga = h('p.piccolo', { 'data-ai-riga': '' });
    // 05/12 (simulazione studente, intervento 7): un utente nuovo non ha chiavi e qui si fermava («aggiungila nelle impostazioni»,
    // senza dire dove né come). Guida in 3 passi con gli STESSI campi di Altro › Spiegazioni AI (Groq con copia su Drive, Gemini):
    // regola di allineamento, una sola interfaccia per le chiavi (U-113: IA.campoChiave, un fornitore aperto alla volta).
    const guidaChiavi = h('details.cq-chiavi', { 'data-guida-chiavi': '', hidden: true },
      h('summary', null, '🔑 Serve una chiave AI: come averla in 2 minuti'),
      h('ol.piccolo', null,   // notte 13→14/12 (utente): la chiave Claude in primo piano, le gratuite nascoste per ora
        h('li', null, 'Apri platform.claude.com e accedi (in «Billing» si ricarica qualche euro: Claude è a pagamento).'),
        h('li', null, '«API Keys» → «Create Key». Copia la chiave intera (inizia con sk-ant-).'),
        h('li', null, 'Incollala qui sotto, tocca «Salva» e poi «Prova».')),
      Spiega.campoClaude(),
      h('details.chiavi-gratuite', null, h('summary', null, 'Chiavi gratuite (Groq, Gemini) · nascoste per ora'), IA.campoChiave('groq', true), IA.campoChiave('gemini')),
      h('p.tenue.piccolo', null, 'Le chiavi restano su questo dispositivo. Stato, quote e privacy: Altro › Studio e AI › Spiegazioni AI.')) as HTMLDetailsElement;
    guidaChiavi.addEventListener('click', () => { setTimeout(statoAI, 400); setTimeout(statoAI, 4000); });   // dopo Salva/Prova la riga AI si aggiorna
    // U-113 (regola menu): un fornitore aperto alla volta; alla prima apertura della guida il tutorial dice come si usano le righe
    guidaChiavi.addEventListener('toggle', () => { if (guidaChiavi.open && (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('chiaviai'), true), 500); });
    // 05/12 (simulazione studente, intervento 3): schermata di avanzamento per «Prepara i quiz dell'esame» (o.tutte).
    // Un anello (pronte su richieste delle unità del piano), quattro fasi (Leggo, Scrivo, Controllo, Pronti) dai messaggi del cervello,
    // un messaggio e una stima del tempo dai lotti già fatti in questa visita; dettagli tecnici, coda e quote in «Avanzate».
    // A foglio chiuso la coda prosegue in sottofondo (U-034): ciò che serve è l'app aperta, e si dice quello.
    // N122: a layout nuovo la corsa si guarda in coda-rami.js, con tutti gli argomenti; dalla pillola anche senza sapere quali (app riaperta: tutta la coda)
    const nuova = vuoleRami() && !o.tutte && (!!giornate.length || !!o.riapri), giorno = !!giornate.length || nuova, esame = !!o.tutte || giorno;
    const hud = h('section.cq-hud', { 'data-avanzamento': '', hidden: true }) as HTMLElement;
    const avanzate = h('details.cq-avanzate', { 'data-avanzate': '' }, h('summary', null, 'Avanzate: stato dell’AI, coda ed errori')) as HTMLDetailsElement;
    let fase = 0, faseUnita = '', attesaFino = 0, hudVisto = false, fermata = false, guarda = 0, fermati: LavoroQuiz[] = [], cop = new Map<string, CopertoQuiz>();
    // 17/12 (foto dell'utente: «12 minuti», dopo 20 ancora 31 su 83): la stima viene dal ritmo vero di domande pronte, non da «5 per lotto»
    let ritmo: { t: number; p: number } | null = null;
    const quanto = (fermo: boolean, pronte: number, restano: number): number => { const ora = Date.now(); if (fermo) ritmo = null; else if (!ritmo || pronte < ritmo.p) ritmo = { t: ora, p: pronte }; return CodaQuizUI.stima(ritmo, pronte, restano, ora); };
    const FASI = ['Leggo il libro', 'Scrivo', 'Controllo', ...(o.carte ? ['Flashcard'] : []), 'Pronti'];
    const segnaFase = (txt: string) => { fase = /Scrivo|Rigenero/.test(txt) ? 1 : /Controll|Revision/.test(txt) ? 2 : fase; };
    let creando = false, schermo: { el: HTMLElement; mostra(l: LavoroQuiz[]): void } | null = null;
    /** I piani che il foglio segue: quelli della giornata, o quello scelto qui con le unità spuntate. */
    const gruppi = (): GruppoCoda[] => giorno ? giornate : pianoScelto ? [{ p: pianoScelto, ids: new Set(idsMicrostep()), unita: unitaPiano, cop, quote: new Map((pianoQuantita?.perMicrostep || []).map(x => [x.id, x])) }] : [];
    const titoloLavoro = (l: LavoroQuiz) => { const id = String(l.specifica.microstep || ''); return gruppi().find(g => g.p.id === l.specifica.pianoId)?.unita.get(id)?.titolo || String(l.specifica.argomento || id || 'unità'); };
    function disegnaHud(lavori: LavoroQuiz[]): void {
      if (!esame) return;
      if (schermo) { schermo.mostra(lavori); return; }
      // N124: fermato con una chiamata ancora in volo = sta finendo, non «In pausa»; si riguarda finché non è tornata
      const inVolo = (l: LavoroQuiz) => l.stato === 'in_pausa' && CodaQuiz.inVolo.has(l.id), chiude = lavori.some(inVolo) || fermata && occupato;
      clearTimeout(guarda); if (chiude && !occupato) guarda = window.setTimeout(() => { if (elenco.isConnected) void disegna(); }, 1000);
      fermati = lavori.filter(l => daFare(l) && CodaQuiz.fermato(l)); lavori = lavori.map(l => inVolo(l) ? { ...l, stato: 'in_esecuzione' } : l);
      const G = gruppi(), ls = lavori.filter(l => G.some(g => l.specifica.pianoId === g.p.id && (!giorno || g.ids.has(String(l.specifica.microstep || '')))));
      const ko = erroriPiani(); hud.hidden = !ls.length && !ko.length; if (giorno) stato.hidden = !hud.hidden && !/^Generazione interrotta/.test(stato.textContent || '');   // «Prepara la giornata»: a corsa avviata parla l'HUD
      if (hud.hidden) return;
      if (!hudVisto) { hudVisto = true; avanzate.open = false; setTimeout(() => hud.scrollIntoView({ block: 'start' }), 50); }
      const q = (l: LavoroQuiz) => Number(l.specifica.quantita) || 0, p = (l: LavoroQuiz) => Math.min(CodaQuiz.valideDi(l.risultati || [], l.revisioni || []), q(l));
      // U-076 (08/12): contano anche le unità spuntate che non hanno ancora un lavoro (prima l'HUD diceva «Pronti» con unità mai generate)
      const conLavoro = new Set(ls.map(l => chiaveU(l.specifica.pianoId, l.specifica.microstep))), senza = G.flatMap(g => [...g.ids].filter(id => !conLavoro.has(chiaveU(g.p.id, id))).map(id => ({ id, titolo: g.unita.get(id)?.titolo, n: g.cop.get(id)?.pronte || 0, quota: g.quote.get(id)?.quantita || 0, ko: !!g.errore })));
      const mancanti = senza.filter(x => x.titolo !== undefined && !x.n), daFuori = giorno ? senza.filter(x => x.n) : [], ferme = daFuori.filter(x => x.ko && x.n < x.quota);   // ferme: a metà, e il loro libro non è arrivato
      const nFuori = daFuori.reduce((s, x) => s + x.n, 0), tot = nFuori + ls.reduce((s, l) => s + q(l), 0) + mancanti.reduce((s, x) => s + x.quota, 0) + ferme.reduce((s, x) => s + x.quota - x.n, 0), pronte = nFuori + ls.reduce((s, l) => s + p(l), 0);
      // 06/12 (regola dell'utente): un'unità sotto il numero richiesto è «da completare», anche se salvata «completata» da una versione vecchia
      const attivi = ls.filter(l => l.stato === 'in_coda' || l.stato === 'in_esecuzione'), pausa = ls.filter(l => l.stato === 'in_pausa' || l.stato === 'completato' && CodaQuiz.incompleta(l));
      const finito = !attivi.length && !chiude, ora = Date.now(), inAttesa = !finito && attesaFino > ora;
      const corrente = ls.find(l => l.stato === 'in_esecuzione') || attivi[0];
      const nomeUnita = faseUnita || (corrente ? titoloLavoro(corrente) : '');
      const fa = finito ? FASI.length - 1 : fase, C = 540.4, quota = tot ? pronte / tot : 0;
      hud.className = 'cq-hud' + (finito && !pausa.length && !mancanti.length && !ferme.length ? ' fatto' : '');
      const svg = '<svg class="anello" width="180" height="180" viewBox="0 0 200 200" role="img" aria-label="' + pronte + ' di ' + tot + ' domande pronte">' +
        '<circle class="fondo" cx="100" cy="100" r="86" fill="none" stroke-width="14"/>' +
        '<circle class="pieno" cx="100" cy="100" r="86" fill="none" stroke-width="14" stroke-linecap="round" stroke-dasharray="' + C + '" stroke-dashoffset="' + (C * (1 - quota)).toFixed(1) + '" transform="rotate(-90 100 100)"/>' +
        '<text x="100" y="98" text-anchor="middle" font-size="38" font-weight="700">' + pronte + '</text>' +
        '<text class="sotto" x="100" y="124" text-anchor="middle" font-size="14">di ' + tot + ' pronte</text></svg>';
      const restano = tot - pronte;
      const minuti = quanto(finito || inAttesa, pronte, restano);
      const fermi = finito && !!pausa.length && pausa.every(l => l.stato === 'in_pausa' && !l.ultimoErrore);   // N78: fermata dall'utente, non dall'AI
      const msg = fermi ? 'In pausa: ' + pronte + ' di ' + tot + ' domande' : finito && mancanti.length ? mancanti.length + ' unità ancora senza quiz · ' + pronte + (pronte === 1 ? ' domanda pronta' : ' domande pronte')
        : finito ? (pausa.length + ferme.length ? 'Fatto: ' + pronte + ' domande pronte · ' + (pausa.length + ferme.length) + ' unità da completare' : giorno ? 'Pronti: ' + pronte + ' domande' + (o.carte ? ' e ' + nCarte(ls) + ' flashcard' : '') + ' su ' + ls.length + (ls.length === 1 ? ' argomento' : ' argomenti') : 'Pronti: ' + pronte + ' domande su ' + ls.length + ' unità')
        : inAttesa ? 'In pausa breve' : !nomeUnita ? 'Finisco le domande iniziate' : quota >= 0.85 ? 'Quasi fatto: controllo le ultime ' + restano
        : (fa === 1 ? 'Sto scrivendo le domande su «' : fa === 2 ? 'Controllo le domande su «' : 'Leggo le pagine di «') + nomeUnita + '»';
      const msg2 = fermi ? (pronte === 1 ? 'Resta 1 domanda già pronta' : 'Restano ' + pronte + ' domande già pronte') + ': «Riprendi» continua da qui.' : finito && mancanti.length ? 'Le unità con i quiz si studiano già; quelle mancanti usano solo le loro pagine.'
        : finito && pausa.length && giorno ? (restano === 1 ? 'Ne manca 1: ' : 'Ne mancano ' + restano + ': ') + (pausa.every(l => /lotti di fila/.test(l.ultimoErrore || '')) ? 'da queste pagine non sono uscite altre domande valide.' : pausa.find(l => l.ultimoErrore)?.ultimoErrore || 'puoi riprovare.')
        : finito ? (pausa.length ? 'Le unità da completare hanno «Rigenera» qui sotto; le buone si studiano già.' : 'Ogni domanda pronta ha superato il controllo del revisore sulle pagine ' + (ls.some(l => (l.input?.fonti || []).length) ? 'del libro.' : 'della fonte.'))
        : inAttesa ? 'L’AI gratuita si ricarica alle ' + dataOra(attesaFino) + ': riprendo da solo.'
        : (minuti ? 'Circa ' + minuti + (minuti === 1 ? ' minuto' : ' minuti') + ' al ritmo attuale. ' : 'Calcolo il tempo dalle prime domande pronte. ') + 'Tieni aperta l’app.'
          + (syncFerma() ? ' Non riesco a sincronizzare: se generi anche su un altro dispositivo, le stesse domande mancanti si aggiungono due volte.' : '');
      const stUnita = (l: LavoroQuiz) => l.stato === 'completato' && !CodaQuiz.incompleta(l) ? p(l) + '/' + q(l) : l.stato === 'in_pausa' || l.stato === 'completato' ? p(l) + '/' + q(l) + ' · da completare' : l.stato === 'in_esecuzione' ? p(l) + '/' + q(l) : l.stato === 'annullato' ? 'annullata' : 'in attesa';
      const ordine = (l: LavoroQuiz) => ({ in_esecuzione: 0, in_pausa: 1, in_coda: 2, completato: 3, annullato: 4 } as Record<string, number>)[l.stato] ?? 5;
      const righe = [...ls.slice().sort((a, b) => ordine(a) - ordine(b)).map(l => [titoloLavoro(l), stUnita(l)]), ...daFuori.filter(x => !ferme.includes(x)).map(x => [x.titolo || x.id, x.n + '/' + x.n]), ...(ko.length ? [] : mancanti).map(x => [x.titolo || x.id, 'senza quiz'])];
      const vista = [...righe.slice(0, 5), ...ferme.map(x => [x.titolo || x.id, x.n + '/' + x.quota + ' · da completare']), ...(ko.length ? mancanti : []).map(x => [x.titolo || x.id, 'senza quiz'])];   // N121: chi è fermo per il suo libro si legge sempre, tutti
      hud.textContent = '';
      hud.insertAdjacentHTML('afterbegin', svg);
      hud.append(...([h('p.msg', { role: 'status' }, msg),
        h('p.msg2', null, inAttesa ? h('span.pill', null, 'Pausa breve') : null, msg2),
        ...ko.map(t => h('p.msg2', { 'data-errore-piano': '' }, t)),
        h('ol.fasi', { 'aria-label': 'Fasi' }, ...FASI.map((x, i) => h('li' + (i < fa ? '.fatta' : i === fa ? '.ora' : ''), i === fa ? { 'aria-current': 'step' } : null, x))),
        h('ul.unita', null, ...vista.map(([t, n]) => h('li', null, h('span.t', null, t), h('span.n', null, n))),
          righe.length > 5 ? h('li.tenue', null, 'e altre ' + (righe.length - 5) + ' unità') : null),
        !occupato && !creando && finito && mancanti.length + ferme.length ? h('button.btn', { type: 'button', onclick: () => giorno ? void preparaGiornata() : generaMancanti(mancanti.map(x => x.id)) }, mancanti.length + ferme.length === 1 ? 'Genera quello che manca' : 'Genera le ' + (mancanti.length + ferme.length) + ' mancanti') : null,
        !occupato && !inAttesa && !chiude && attivi.length ? h('button.btn', { type: 'button', onclick: () => esegui(attivi[0]) }, 'Riprendi') : null,
        // 09/12: tutte le unità in pausa, nell'ordine del piano (prima solo la prima). N124: dopo «Ferma» quelle fermate, di ogni piano
        !occupato && finito && (pausa.length || fermati.length) ? h('button.btn.neutro', { type: 'button', onclick: async () => { const ora = Date.now(), x: LavoroQuiz[] = []; for (const l of fermati.length ? fermati : pausa) x.push(await CodaQuiz.riprendi(account, l.id, ora)); void esegui(x[0]); } }, fermi || fermati.length ? 'Riprendi' : 'Riprova le unità in pausa') : null,
        chiude || attivi.length && (occupato || inAttesa) ? h('button.btn.neutro', { type: 'button', disabled: chiude, onclick: () => void fermaCoda() }, chiude ? 'Finisco le domande iniziate' : 'Ferma') : null,
        finito ? h('button.btn' + (pausa.length || mancanti.length || ferme.length ? '.neutro' : ''), { type: 'button', onclick: () => chiudiFoglio() }, 'Torna al piano') : null].filter(Boolean) as HTMLElement[]));
    }
    const nCarte = (ls: LavoroQuiz[]) => { const m = new Set(ls.map(l => CodaQuizQualita.mazzoUnita(String(l.specifica.pianoId), String(l.specifica.microstep || '')))); return Carte.carte().filter(c => !c.deleted && m.has(c.mazzo)).length; };
    /** N121: il libro che ferma un piano, e perché (due piani della stessa materia: il titolo). */
    const erroreDi = (g: GruppoCoda) => { const m = materiaDi(g.p);
      return 'Il libro di ' + (giornate.some(x => x !== g && materiaDi(x.p) === m) ? g.p.titolo : m) + (g.scarico ? ' non si scarica. ' : ' non si legge. ') + (giornate.some(x => !x.errore) ? 'Il resto va avanti. ' : '') + maiuscola(g.errore!) + (/[.!?…]$/.test(g.errore!) ? '' : '.'); }, erroriPiani = () => giornate.filter(g => g.errore).map(erroreDi);
    /** I lavori che mancano a questi piani. Mentre crea non ne parte un altro: «Riprova» toccato due volte vale una. */
    async function creaLavori(G: GruppoCoda[], riapri: boolean): Promise<LavoroQuiz | null> {
      creando = true;
      try { for (const g of G) { await conta(account, g, g.quanto || Number(intensita.value)); const m = giornate.find(x => x.p.id === g.p.id); if (m && m !== g) g.quote.forEach((q, id) => m.quote.set(id, q)); }
        if (schermo) { stato.textContent = ''; await disegna(); } return await creaGruppi(account, G, !!o.carte, riapri, t => { stato.textContent = t; if (schermo) void disegna(); }); } finally { creando = false; }
    }
    /** «Prepara la giornata», uno o più piani: i lavori che mancano, poi una corsa sola per tutti; se non manca niente riprende quelli in coda. */
    async function preparaGiornata(): Promise<void> {
      if (occupato || creando) return; fermata = false; const primo = await creaLavori(giornate, !!o.riapri);
      if (!elenco.isConnected) { void CreaQuiz.proseguiPiani(); return; }   // foglio chiuso mentre si leggeva il libro: la coda va avanti da sola
      if (schermo && fermata) { await fermaCoda(); return; }   // «Ferma tutto» toccato mentre si leggeva il libro
      const L = (await CodaQuiz.lista(account)).filter(l => daFare(l) && (schermo || giornate.some(g => g.p.id === l.specifica.pianoId && g.ids.has(String(l.specifica.microstep || '')))));
      await disegna(); const a = primo || L.find(l => /^in_(coda|esecuzione)$/.test(l.stato));
      if (a) { await esegui(a); return; }
      if (!schermo && !L.length && !giornate.some(g => g.errore)) stato.textContent = 'Questi argomenti hanno già tutte le domande.';
    }
    /** U-076: restano spuntate solo le unità senza lavoro, così la coda non duplica quelle fatte; poi la stessa «Genera nella coda». */
    function generaMancanti(ids: string[]): void {
      elencoUnita.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(c => { c.checked = ids.includes(c.value); });
      sincronizzaUnita(); void avvia();
    }
    const statoAI = () => { const ps = Object.values(IA.snapshotQuote().provider) as any[];
      const pronti = IA.claude || ps.some(x => ['configurato', 'disponibile', 'guardia_85'].includes(x.stato)), quando = ps.map(x => x.ripristinoIl).filter(Boolean);
      const riga = IA.rigaDiagnostica();   // E1: «Gemini 4 · Groq 3 · 1 errore → ripresa su Gemini»
      const s = IA.sli();   // E3: allarme se la qualità scende sotto l'obiettivo (SLO 90%)
      guidaChiavi.hidden = pronti || !!quando.length;   // U-210: col blocco del browser la riga dice cosa fare (niente «riprende da sola»)
      aiRiga.textContent = pronti ? (s.sottoSlo ? '🟡 AI pronta, qualità sotto l’obiettivo del ' + Math.round(100 * IA.SLO_QUALITA) + '%: i fornitori che sbagliano di più passano in riserva' : '🟢 AI pronta') + (riga ? ' · ' + riga : '') : IA.soloBloccati() ? '⛔ ' + IA.erroreBlocco().message : quando.length ? '⏸️ AI in pausa fino alle ' + dataOra(Math.min(...quando)) + ': la coda riprende da sola' : '⚪ Nessuna chiave AI: senza, la coda non parte. Guida qui sotto.'; };
    statoAI();
    const ascoltaAI = () => { if (aiRiga.isConnected) statoAI(); else if (!occupato) window.removeEventListener('imc-ai-diagnostica', ascoltaAI); };
    window.addEventListener('imc-ai-diagnostica', ascoltaAI, { signal: acFoglio.signal });
    let chiudiFoglio = () => { /* assegnata dopo la costruzione del foglio */ };
    let pianoQuantita: PianoQuantitaQuiz | null = null;
    const idsMicrostep = () => [...new Set(microstep.value.split(/[\s,;]+/).map(x => x.trim()).filter(Boolean))];
    let unitaPiano = new Map<string, UnitaPianoCoda>(), pianoScelto: PkPianoAI | null = null;
    const sceltaPiano = h('select', { 'aria-label': 'Piano AI da cui prendere i microstep' }, h('option', { value: '' }, 'Microstep scritti a mano'),
      ...pianiAI().map(p => h('option', { value: p.id }, p.titolo))) as HTMLSelectElement;
    // 03/12 (allineamento T5): la fonte è un libro della Biblioteca; step e microstep arrivano dal piano, a mano solo senza piano
    // U-052 (R10): libri dall'unica sorgente e dall'unico selettore (prima anche i PDF «non salvati», senza id)
    const libri = libriScelta(), senzaLibro = () => pianoScelto ? 'Le fonti del piano' : 'Nessun libro: testo o PDF qui sotto';
    const libro = campoLibro(libriScelta, '', { vuota: senzaLibro(), etichetta: 'Libro della Biblioteca da cui generare il quiz' });
    libro.hidden = !libri.length;   // regola ≤ 7 impostazioni: il libro solo se c'è da scegliere, testo e PDF piegati quando c'è
    const senza = h('details.cq-senza', { open: !libri.length }, h('summary', null, 'Senza libro: incolla il testo o scegli un PDF'), testo, chipFile(pdf, 'Scegli i PDF')) as HTMLDetailsElement;
    libro.addEventListener('change', () => { if (!libro.value && !pianoScelto) senza.open = true; });
    const aMano = h('div.chips', null, step, microstep), dalPiano = h('p.piccolo.tenue', { hidden: true }, 'Step e microstep vengono dal piano: scegli le unità qui sopra.');
    const elencoUnita = h('div.coda-unita', { 'data-unita-piano': '' }) as HTMLElement;
    const LIMITE_UNITA = 8;
    function sincronizzaUnita(): void {
      const scelte = Array.from(elencoUnita.querySelectorAll<HTMLInputElement>('input[type=checkbox]:checked')).map(c => c.value);
      microstep.value = scelte.join(', '); calcolaProposta();
      if (esame && !hud.hidden) void CodaQuiz.lista(account).then(l => disegnaHud(l.filter(diCoda)));   // U-076: l'HUD segue le spunte
    }
    function mostraPiano(id: string, tutte = false): void {
      pianoScelto = pianiAI().find(p => p.id === id) || null; elencoUnita.textContent = ''; unitaPiano = new Map();
      aMano.hidden = !!pianoScelto; dalPiano.hidden = !pianoScelto; libro.options[0].textContent = senzaLibro();
      if (!pianoScelto) { microstep.value = ''; calcolaProposta(); return; }
      libro.value = libroDi(pianoScelto)?.id || ''; const lista = unitaDi(pianoScelto);
      unitaPiano = new Map(lista.map(x => [x.micro.id, x]));
      if (!materia.value) materia.value = materiaDi(pianoScelto);
      // preselezione: le prossime unità in calendario da oggi (≤ 8), così i quiz arrivano prima delle sessioni che li usano
      const oggi = ymd(new Date()), prossime = lista.filter(x => !x.primaData || x.primaData >= oggi).slice(0, LIMITE_UNITA).map(x => x.micro.id);
      const pre = new Set(tutte ? lista.map(x => x.micro.id) : prossime.length ? prossime : lista.slice(0, LIMITE_UNITA).map(x => x.micro.id));
      const data = (d: string) => d ? d.slice(8, 10) + '/' + d.slice(5, 7) : 'non in calendario';
      elencoUnita.append(h('p.piccolo.tenue', null, lista.length + ' unità nel piano, in ordine di calendario. Ogni unità diventa un lavoro che usa solo le sue pagine.'),
        h('div.chips', null,
          h('button.chip', { type: 'button', onclick: () => { elencoUnita.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(c => { c.checked = true; }); sincronizzaUnita(); } }, 'Tutte'),
          h('button.chip', { type: 'button', onclick: () => { elencoUnita.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(c => { c.checked = false; }); sincronizzaUnita(); } }, 'Nessuna')),
        h('div', { style: 'max-height:14em;overflow:auto' }, ...lista.map(x => h('label.piccolo', { style: 'display:block' },
          h('input', { type: 'checkbox', value: x.micro.id, checked: pre.has(x.micro.id), onchange: sincronizzaUnita }),
          ' ' + x.titolo + (x.micro.pagine0 ? ' · ' + pagTesto(x.micro.pagine0[0], x.micro.pagine0[1]) : '') + ' · ' + data(x.primaData)))));
      sincronizzaUnita();
    }
    sceltaPiano.addEventListener('change', () => mostraPiano(sceltaPiano.value));
    function calcolaProposta(): PianoQuantitaQuiz | null {
      const ids = idsMicrostep();
      if (!ids.length) { pianoQuantita = null; proposta.textContent = 'Indica uno o più microstep per calcolare la copertura.'; return null; }
      pianoQuantita = PianificazioneQuiz.calcola({ modalita: modalita.value === 'manuale' ? 'manuale' : 'auto', totaleManuale: Number(quantita.value),
        intensita: Number(intensita.value) as IntensitaQuiz, microstep: ids.map(id => unitaPiano.get(id)?.micro || { id }), gia: cop });
      const nome = (id: string) => unitaPiano.get(id)?.titolo || id;
      proposta.textContent = 'Proposta: ' + pianoQuantita.totale + ' domande totali · ' + pianoQuantita.perMicrostep.map(x => nome(x.id) + ': ' + x.quantita).join(' · ') +
        (pianoQuantita.avvisi.length ? ' · ' + pianoQuantita.avvisi.join(' ') : '');
      return pianoQuantita;
    }
    const calcolaBtn = h('button.chip', { type: 'button', 'aria-label': 'Calcola proposta quantità', onclick: calcolaProposta }, 'Calcola proposta') as HTMLButtonElement;
    const opzioni = (): SpecificaGenerazioneQuiz => ({ quantita: Number(quantita.value), materia: materia.value, argomento: argomento.value, step: step.value, microstep: idsMicrostep()[0] || microstep.value, categoria: CategoriaQuiz.attuale(), ...(pianoScelto ? { pianoId: pianoScelto.id } : {}), ...(o.carte ? { carte: true } : {}) });

    // B4: domande del cervello bocciate dal revisore cieco, come la coda di Crea quiz: un pulsante per tutte, dopo 3 giri a mano
    const sospesa = (r: RevisioneDomandaQuiz) => r.domanda.motore === 'cervello' && !r.domanda.daVerificare;
    const GIRI = 3;
    function codaRivedere(l: LavoroQuiz): HTMLElement | null {
      const coda = (l.revisioni || []).filter(CodaQuiz.bocciata);   // 06/12: tutte le bocciate, non solo quelle del cervello
      if (!coda.length) return null;
      const giri = l.rigenerazioni || 0, sk = 'coda-' + l.id, step = String(l.specifica.step || sk);
      const fatto = (p: Promise<LavoroQuiz>, msg: string) => p.then(async x => { await CodaQuizQualita.innestaUnita(x); stato.textContent = msg; await disegna(); }, e => { stato.textContent = String(e instanceof Error ? e.message : e); });
      const aMano = (d: DomB): DomAI => ({ id: 'mano-' + l.id.slice(-8) + '-' + Date.now().toString(36), motore: 'cervello', manuale: true, tipo: d.t === 'fill' ? 'completamento' : 'mcq', livello: d.lv,
        domanda: d.q, opzioni: d.o, esatta: d.o ? 0 : undefined, risposte: d.a, show: d.show, passi: Array.isArray(d.e) ? d.e : [d.e], spiegazione: Array.isArray(d.e) ? d.e.join('\n') : d.e,
        spiegazioneDistrattori: d.ew, citazioni: d.cit, fonte: d.r, sottoStep: l.specifica.microstep });
      if (giri >= GIRI && (!navigator.webdriver || (window as any).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('codarivedere'), true), 600);
      return h('div.gruppo', { 'data-coda-rivedere': '' },
        h('p.piccolo', null, h('b', null, CodaQuiz.valideDi(l.risultati || [], l.revisioni || []) + '/' + (Number(l.specifica.quantita) || 0) + ' fatte bene · ' + coda.length + ' da rigenerare'), giri ? ' · giro ' + giri + (giri >= GIRI ? ': se restano bocciate, la fonte potrebbe non bastare' : '') : ''),
        h('details', null, h('summary.piccolo', null, 'Perché sono in coda'), ...coda.map(r => h('p.piccolo', null, String(r.domanda.domanda || r.id).slice(0, 140) + ' — ' + r.motivi.join(' · ')))),
        // 06/12 (scelta dell'utente): «Rigenera» c'è sempre finché l'unità non è completa; dopo 3 giri si aggiungono «Elimina» e «Scrivila tu»
        h('button.btn', { type: 'button', onclick: () => fatto(CodaQuiz.rigeneraCoda(account, l.id).then(x => { void esegui(x); return x; }), 'Rigenero le ' + coda.length + ' domande in coda…') }, 'Rigenera tutte (' + coda.length + ')'),
        giri < GIRI ? null : h('div', null,
            // 05/12 (regola ≤ 5 azioni): un tocco per tutte, le singole «Scrivila tu / Elimina» piegate
            h('button.btn', { type: 'button', onclick: async () => { if (await chiedi('Eliminare le ' + coda.length + ' domande in coda?', [{ testo: 'Elimina tutte', valore: 's', pericolo: true }], 'Restano in archivio; il quiz tiene le ' + (l.risultati || []).length + ' pronte.') !== 's') return;
              let x = l; for (const r of coda) x = await CodaQuiz.chiudiSospesa(account, l.id, r.id); void fatto(Promise.resolve(x), 'Domande in coda eliminate (restano in archivio).'); } }, 'Elimina tutte (' + coda.length + ')'),
            h('details.coda-scritte', null, h('summary.piccolo', null, 'Una per una: scrivila tu o eliminala'), ...coda.map(r => h('div.gruppo', null, h('p.piccolo', null, String(r.domanda.domanda || r.id)), h('p.piccolo.tenue', null, 'Dopo ' + GIRI + ' giri: ' + r.motivi.join(' · ')),
            h('div.chips', null,
              h('button.chip', { type: 'button', onclick: () => { const d = ImportaQuiz.domanda(r.domanda as QuizDrive, sk, step); if (!d) { stato.textContent = 'Domanda non leggibile: eliminala.'; return; }
                Editor.apri(d, sk, nuova => { if (nuova) void fatto(CodaQuiz.chiudiSospesa(account, l.id, r.id, aMano(nuova)), 'Domanda scritta a mano: ora è tra le pronte.'); }, true); } }, 'Scrivila tu'),
              h('button.chip', { type: 'button', onclick: () => fatto(CodaQuiz.chiudiSospesa(account, l.id, r.id), 'Domanda eliminata dalla coda (resta in archivio).') }, 'Elimina')))))));
    }

    function dettagliQualita(l: LavoroQuiz): HTMLElement | null {
      const q = l.rapportoQualita, revisioni = (l.revisioni || []).filter(r => !sospesa(r));
      if (!q && !revisioni.length) return null;
      const problemi = q?.problemiPacchetto || [];
      return h('details', null,
        h('summary.piccolo', null, 'Dettagli qualità · ' + (q ? q.pronte + ' pronte · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : revisioni.length + ' da controllare')),
        problemi.length ? h('div', null, h('p.piccolo', null, h('b', null, 'Controlli del pacchetto')), h('ul.piccolo', null, ...problemi.map(x => h('li', null, x))))
          : h('p.piccolo.tenue', null, 'Nessun problema complessivo rilevato.'),
        revisioni.length ? h('div', null, h('p.piccolo', null, h('b', null, 'Domande non pronte')),
          ...revisioni.map(r => h('details', null, h('summary.piccolo', null, (r.stato === 'da_rivedere' ? 'Da rivedere' : 'Da correggere') + ' · ' + String(r.domanda.domanda || r.id).slice(0, 120)),
            h('p.piccolo.tenue', null, 'Tentativi: ' + r.tentativi + (r.pagine.length ? ' · pagine: ' + r.pagine.join(', ') : '')),
            h('ul.piccolo', null, ...r.motivi.map(x => h('li', null, x))), r.cronologia?.length ? h('details', null, h('summary.piccolo', null, 'Cronologia'), h('ul.piccolo', null, ...r.cronologia.map(x => h('li', null, 'Tentativo ' + x.tentativo + ' · ' + x.esito + ' · ' + x.campi.join(', '))))) : null,
            r.stato === 'da_rivedere' ? h('div.chips', null,
              h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.riprovaCorrezione(account, l.id, r.id); stato.textContent = 'Correzione riaperta senza rigenerare la domanda; cronologia conservata.'; await disegna(); } }, 'Riprova correzione'),
              h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.rigeneraDomanda(account, l.id, r.id); stato.textContent = 'Rigenerazione individuale accodata: la domanda precedente resta nella cronologia e non conta nella copertura.'; await disegna(); } }, 'Rigenera questa domanda')) : null))) : null);
    }

    function prova(l: LavoroQuiz): void {
      const lista = CodaQuizQualita.domandeProva(l);
      if (!lista.length) { stato.textContent = 'Nessuna domanda pronta da provare.'; return; }
      const materiaQ = String(l.specifica.materia || 'Quiz generato'), micro = String(l.specifica.microstep || l.specifica.step || 'Quiz generato');
      const titolo = String(l.specifica.argomento || materiaQ), sk = 'prova-coda-' + l.id;
      const pk = { tipo: 'step', id: 'prova-coda', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] } as unknown as PkStep;
      const s = { id: sk, k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' } as SchedaS;
      chiudiFoglio();
      void QuizApp.apri(pk, materiaQ, micro, s, () => lista, { occh: 'Prova · coda quiz · senza statistiche', titolo, prova: true, chiudi: () => apri() });
    }

    /** 11/12 (iPad): la prossima ripresa la decide l'ora salvata nei lavori in coda, non un timer che iPadOS ferma a schermo spento.
     *  Si chiama a fine giro e al ritorno nell'app: lavoro scaduto → si riparte subito; altrimenti alla sua ora. Solo dopo il primo avvio. */
    async function pianifica(): Promise<void> {
      if (occupato || !guida || !elenco.isConnected) return;
      const L = (await CodaQuiz.lista(account)).filter(x => daFare(x) && x.stato === 'in_coda'); clearTimeout(ripresa);
      CodaQuiz.sveglia('foglio', L.length > 0); if (!L.length) return;
      const l = L.reduce((a, b) => (a.prossimoTentativoIl || 0) <= (b.prossimoTentativoIl || 0) ? a : b);
      ripresa = window.setTimeout(() => { void esegui(l); }, Math.max(300, (l.prossimoTentativoIl || 0) - Date.now() + 250));
    }
    // 17/12: a schermo spento iPadOS ferma la coda: al ritorno la misura del ritmo riparte, se no la stima conterebbe la pausa
    document.addEventListener('visibilitychange', () => { if (!document.hidden) { ritmo = null; void pianifica(); } }, { signal: acFoglio.signal });
    async function esegui(l: LavoroQuiz): Promise<void> {
      if (occupato || !l) return; occupato = guida = true; fermata = false; CodaQuiz.sveglia('foglio'); let altrove = false;
      try {
        QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]') as HTMLElement);
        // 05/12: un lavoro già completo non ferma la coda se altre unità aspettano (la ripresa dopo un limite riparte da qui)
        if (l.stato === 'completato' && !(await CodaQuiz.lista(account)).some(x => daFare(x) && /^in_(coda|esecuzione)$/.test(x.stato))) { stato.textContent = 'Questo lavoro è già completo: puoi scaricare il JSON dalla coda.'; return; }
        if (l.stato === 'annullato') { stato.textContent = 'Questo lavoro è annullato: eliminalo dalla coda prima di ricrearlo con le stesse opzioni.'; return; }
        if (l.stato === 'in_pausa') { l = await CodaQuiz.riprendi(account, l.id); QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]') as HTMLElement); }
        stato.textContent = IA.paralleli > 1 ? 'Generazione in corso con Claude: ' + IA.paralleli + ' lavori insieme al massimo.' : 'Generazione in corso: il router AI gestisce la quota.';
        const finiti = new Set<string>();   // guardia: mai due prosecuzioni dopo lo stesso lavoro completato
        while (elenco.isConnected) {
          fase = 0; faseUnita = ''; attesaFino = 0;
          const soloLavori = (await CodaQuiz.lista(account)).filter(x => daFare(x) || x.id === l.id).map(x => x.id);   // U-087: la corsa del foglio non prende i lavori di altri fogli
          const r = await CodaQuizRunner.avanzaN(account, undefined, { soloLavori, ...(esame ? { passo: (x: string) => { segnaFase(x); void CodaQuiz.lista(account).then(disegnaHud); } } : {}) });
          if (fermata) { await fermaCoda(); break; }
          await disegna();
          if (r.esito === 'checkpoint') { const q = r.lavoro?.rapportoQualita; stato.textContent = 'Checkpoint salvato: ' + (q ? q.pronte + ' pronte · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : (r.lavoro?.risultati || []).length + ' domande') + '. Continuo…'; continue; }
          if (r.esito === 'completato') { const q = r.lavoro?.rapportoQualita, n = (r.lavoro?.risultati || []).length;
            // 13/12 (allineamento di FINALE.md, come la pillola di Crea quiz): un'unità finita senza pronte non è «Completato: 0 pronte»
            stato.textContent = n ? 'Completato: ' + n + ' pronte' + (q && q.daRivedere ? ' · ' + q.daRivedere + ' da rivedere' : '') + '. Solo le pronte contano nella copertura.'
              : 'Nessuna domanda pronta da quest’unità' + (q && q.daRivedere ? ': ' + q.daRivedere + ' da rivedere in «Dettagli qualità» qui sotto.' : ': prova con più pagine o un’altra unità.');
            // 05/12 (simulazione): si passa da solo all'unità successiva, se ce n'è una in coda
            if (r.lavoro?.stato === 'completato' && !finiti.has(r.lavoro.id) && finiti.add(r.lavoro.id) && (await CodaQuiz.lista(account)).some(x => daFare(x) && x.id !== r.lavoro?.id && x.stato === 'in_coda')) continue; }
          // 05/12 (simulazione studente, intervento 6): un'unità in pausa (3 lotti vuoti, testo troppo lungo, tetto di tentativi) o annullata
          // non ferma le altre. Prima il ciclo usciva qui e le unità «in coda» restavano ferme finché non si toccava «Continua»
          // (la corsa che «non terminava»). Termina: ogni giro così mette fuori coda un lavoro diverso.
          else if (r.esito === 'vuoto' && r.lavoro && (r.lavoro.stato === 'in_pausa' || r.lavoro.stato === 'annullato')) {
            const resta = (await CodaQuiz.lista(account)).filter(x => daFare(x) && x.id !== r.lavoro!.id && x.stato === 'in_coda').length;
            stato.textContent = 'Un’unità è in pausa' + (r.lavoro.ultimoErrore ? ' (' + r.lavoro.ultimoErrore + ')' : '') + (resta ? '. Continuo con le altre ' + resta + '…' : '.');
            if (resta) continue;
          }
          else if (r.esito === 'rimandato') {
            // 04/12: niente «Continua» da toccare: alla scadenza del limite la coda riparte da sola finché il foglio è aperto
            const attesa = Math.max(1000, (r.prossimoTentativoIl || Date.now() + 65000) - Date.now());
            attesaFino = Date.now() + attesa;
            stato.textContent = 'Limite del provider raggiunto. Riprendo da solo alle ' + dataOra(Date.now() + attesa) + '.';
            clearTimeout(ripresa);
            const fermo = r.lavoro?.id || l.id;   // 05/12: si riprende il lavoro rimandato, non quello da cui era partita la coda
            ripresa = window.setTimeout(async () => { if (!elenco.isConnected) return; const x = (await CodaQuiz.lista(account)).find(y => y.id === fermo); if (x) void esegui(x); }, attesa);
          }
          // 22/12: foglio riaperto dalla pillola con le ultime unità già in lavorazione in sottofondo: niente da avviare, ma si continua a guardarle
          // (prima l'anello restava su «Leggo le pagine» a domande pronte, e un'unità tornata in coda restava ferma)
          else if (r.esito === 'occupato' || !r.lavoro && (await CodaQuiz.lista(account)).some(x => daFare(x) && x.stato === 'in_esecuzione')) {   // 05/12: Crea quiz e coda dei piani si alternano lotto per lotto: si riprova da soli
            stato.textContent = r.esito === 'occupato' ? 'Un’altra generazione sta usando la coda: riprendo tra pochi secondi.' : 'Finisco le domande già iniziate.'; clearTimeout(ripresa); altrove = true;
            ripresa = window.setTimeout(async () => { if (!elenco.isConnected) return; const x = (await CodaQuiz.lista(account)).find(y => y.id === l.id); if (x) void esegui(x); }, r.esito === 'occupato' ? 5000 : 1500);
          }
          break;
        }
      } catch (e) { stato.textContent = 'Generazione interrotta: ' + String(e instanceof Error ? e.message : e); }
      finally { occupato = false; await disegna(); if (!altrove) await pianifica(); }
    }
    /** N78 «Ferma»: il lotto in volo finisce e si salva (non si butta una chiamata già pagata), tutto il resto va in pausa. N124: di ogni piano, se no la coda ripartiva da un'altra materia. */
    async function fermaCoda(): Promise<void> {
      fermata = true; clearTimeout(ripresa); attesaFino = 0;
      for (const x of await CodaQuiz.lista(account)) if (daFare(x)) await CodaQuiz.ferma(account, x.id);
      await disegna();
    }
    async function disegna(): Promise<void> {
      const lavori = (await CodaQuiz.lista(account)).filter(diCoda); elenco.textContent = '';
      for (const g of giornate) g.cop = await CodaQuiz.coperti(account, g.p.id);
      if (pianoScelto) cop = await CodaQuiz.coperti(account, pianoScelto.id);
      disegnaHud(lavori);
      if (!lavori.length) { elenco.appendChild(h('p.piccolo.tenue', null, 'Nessun lavoro in coda su questo account.')); return; }
      // 05/12 (scelta utente): un tocco rigenera le domande in coda di tutte le unità, poi la coda prosegue da sola
      const daRigenerare = lavori.filter(l => (l.stato === 'completato' || l.stato === 'in_pausa') && (l.revisioni || []).some(CodaQuiz.bocciata));
      if (daRigenerare.length > 1) {
        const quante = daRigenerare.reduce((t, l) => t + (l.revisioni || []).filter(CodaQuiz.bocciata).length, 0);
        elenco.appendChild(h('div.gruppo', { 'data-rigenera-unita': '' }, h('button.btn', { type: 'button', onclick: async () => {
          let primo: LavoroQuiz | null = null;
          try { const ora = Date.now(); for (const l of daRigenerare) { const x = await CodaQuiz.rigeneraCoda(account, l.id, ora); primo = primo || x; } }   /* 09/12: stessa priorità → nell'ordine del piano, prima delle unità nuove */ catch (e) { stato.textContent = String(e instanceof Error ? e.message : e); }
          stato.textContent = 'Rigenero ' + quante + ' domande in coda di ' + daRigenerare.length + ' unità…'; await disegna(); if (primo) void esegui(primo);
        } }, 'Rigenera tutte le unità (' + quante + ' domande)')));
      }
      for (const l of lavori.slice().reverse()) {
        const n = (l.risultati || []).length, tot = Number(l.specifica.quantita) || 0, q = l.rapportoQualita;
        const fonti = l.input?.fonti || [], origine = fonti.length ? ' · libro virtuale: ' + fonti.length + ' file, ' + l.input!.pagine.length + ' pagine' : '';
        const azioni: HTMLElement[] = [];
        // 06/12 regola «pronta»: in pausa perché restano solo bocciate → l'azione è «Rigenera tutte» (qui sotto), «Riprendi» non farebbe nulla
        const daRigenerareSolo = l.stato === 'in_pausa' && / fatte bene: \d+ da rigenerare$/.test(l.ultimoErrore || '') && (l.revisioni || []).some(CodaQuiz.bocciata);
        if (l.stato === 'in_coda' || l.stato === 'in_pausa' && !daRigenerareSolo) azioni.push(h('button.chip', { type: 'button', onclick: () => esegui(l) }, l.stato === 'in_pausa' ? 'Riprendi' : 'Continua'));
        if (l.stato === 'in_coda' || l.stato === 'in_esecuzione') azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.pausa(account, l.id); stato.textContent = 'Coda in pausa.'; QuoteUI.aggiorna(quote.querySelector('[data-quote-ai]') as HTMLElement); await disegna(); } }, 'Pausa'));
        if (!['completato', 'annullato'].includes(l.stato)) azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuizQualita.innestaUnita(await CodaQuiz.annulla(account, l.id)); stato.textContent = 'Lavoro annullato' + (n ? ': le domande pronte restano nel quiz.' : '.'); await disegna(); } }, 'Annulla'));
        if (n) azioni.push(h('button.chip', { type: 'button', onclick: () => prova(l), 'aria-label': 'Prova ' + n + (n === 1 ? ' domanda pronta' : ' domande pronte') }, '▶ Prova le pronte'));
        if ((l.revisioni || []).some(r => r.domanda.motore !== 'cervello')) azioni.push(h('button.chip', { type: 'button', onclick: async () => {
          const r = await CodaQuiz.rivalidaLocale(account, l.id); const q = r.rapportoQualita;
          stato.textContent = 'Rivalidazione locale completata senza usare crediti: ' + (r.risultati || []).length + ' pronte' + (q ? ' · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere.' : '.');
          await disegna();
        } }, 'Rivalida gratis'));
        if (l.stato === 'completato') azioni.push(h('button.chip', { type: 'button', onclick: () => scarica(l) }, 'Scarica JSON'));
        if (l.stato === 'completato' && !l.innestoId && n && !l.specifica.pianoId) azioni.push(h('button.chip', { type: 'button', onclick: async () => {
          try {
            const inn = CodaQuizQualita.innesta(l); await CodaQuiz.segnaInnesto(account, l.id, inn.id);
            stato.textContent = 'Quiz innestato in modo idempotente nel corso e nel piano: ' + Studio.sigla(inn.k) + '.'; await disegna();
          } catch (e) { stato.textContent = String(e instanceof Error ? e.message : e); }
        } }, 'Innestalo nel piano'));
        if (l.stato === 'completato' || l.stato === 'annullato') azioni.push(h('button.chip', { type: 'button', onclick: async () => { await CodaQuiz.elimina(account, l.id); await disegna(); } }, 'Elimina'));
        elenco.appendChild(h('section.card', { 'data-coda-id': l.id }, h('p', null, h('b', null, etichettaStato[l.stato]), ' · ', String(l.specifica.materia || l.specifica.argomento || l.sorgente.id), giorno ? ' · ' + titoloLavoro(l) : ''),
          h('p.piccolo.tenue', null, CodaQuiz.valideDi(l.risultati || [], l.revisioni || []) + '/' + tot + ' pronte' + origine + (q ? ' · ' + q.daCorreggere + ' da correggere · ' + q.daRivedere + ' da rivedere' : '') + ' · ' + (l.checkpoint || []).length + ' checkpoint' + (l.innestoId ? ' · innestato' : '') + (l.ultimoErrore && !daRigenerareSolo ? ' · ' + l.ultimoErrore : '') +
            (l.prossimoTentativoIl ? ' · non prima delle ' + dataOra(l.prossimoTentativoIl) : '')), codaRivedere(l), dettagliQualita(l), h('div.chips', null, ...azioni)));
      }
    }
    const avvia = async () => {
      if (occupato) return;
      try {
        if (pianoScelto) { stato.textContent = 'Sincronizzo…'; const si = await puoPartire(); stato.textContent = ''; if (!si) return; }
        const c = pianoScelto ? cop = await CodaQuiz.coperti(account, pianoScelto.id) : null, tutti = calcolaProposta();
        if (tutti && c && tutti.perMicrostep.every(x => c.get(x.id)?.l)) {   // N78 «Completa»: i lavori hanno già le loro pagine, niente da riscaricare
          let primo: LavoroQuiz | null = null, i = 0; const ora = Date.now();
          for (const x of tutti.perMicrostep) { const y = c.get(x.id)!, z = await CodaQuiz.amplia(account, y.l!.id, y.pronte, x.quantita, ora + i++); if (!primo && z.stato !== 'completato') primo = z; }
          await disegna(); await esegui(primo || c.get(tutti.perMicrostep[0].id)!.l!); return;
        }
        const l = libriScelta().find(x => x.id === libro.value);
        if (l) {   // T5: i PDF del libro della Biblioteca, con il loro id (le unità del piano li ritrovano per fileId)
          const piano = calcolaProposta(); if (!piano) throw new Error('indica almeno un microstep prima di creare la coda');
          stato.textContent = 'Leggo «' + l.nome + '» dalla Biblioteca…';   // 17/12: il PDF oltre 10 MB in Claude passa dal testo salvato (CodaQuizRunner.documentoDaFonte)
          const lavoriB = await CodaQuizRunner.creaPianoDaFileConId(account, await vociLibro(l), { ...opzioni(), materia: opzioni().materia || nomeMateria(l.materia) }, piano);
          await disegna(); await esegui(lavoriB[0]); return;
        }
        const files = Array.from(pdf.files || []);
        stato.textContent = files.length > 1 ? 'Costruisco il libro virtuale dai PDF (senza OCR)…' : files.length ? 'Estraggo il testo del PDF (senza OCR)…' : 'Preparo il testo…';
        const piano = calcolaProposta();
        if (!piano) throw new Error('indica almeno un microstep prima di creare la coda');
        if (!files.length && !testo.value.trim() && pianoScelto) {
          const lavoriD = await CodaQuizRunner.creaPianoDaFileConId(account, await vociPiano(pianoScelto, unitaPiano, idsMicrostep(), t => { stato.textContent = t; }), opzioni(), piano);
          await disegna(); await esegui(lavoriD[0]); return;
        }
        const lavori = files.length > 1 ? await CodaQuizRunner.creaPianoDaPdfs(account, files, opzioni(), piano)
          : files.length ? await CodaQuizRunner.creaPianoDaPdf(account, files[0], opzioni(), piano) : await CodaQuizRunner.creaPianoDaTesto(account, testo.value, opzioni(), piano);
        await disegna(); await esegui(lavori[0]);
      } catch (e) { stato.textContent = String(e instanceof Error ? e.message : e); }
    };
    // D5.5 (pilota): 10 impostazioni visibili → quantità (modalità, numero, intensità) in una sezione piegata, la proposta resta in vista
    const catSel = CategoriaQuiz.selettore();   // fusione F4: stessa preferenza di Crea quiz
    const qta = [h('div.chips', null, modalita, quantita, intensita, calcolaBtn), h('div.chips', null, catSel),
      h('p.piccolo.tenue', null, 'La proposta copre tutto: ogni microstep ha il suo lavoro.')];
    const riassunto = h('summary'), testoQta = () => { riassunto.textContent = 'Quantità: ' + (modalita.value === 'manuale' ? quantita.value + ' domande' : 'automatica') + ', ' + intensita.selectedOptions[0].text.toLowerCase(); };
    [modalita, quantita, intensita].forEach(x => x.addEventListener('change', testoQta)); testoQta();
    // 16/12 notte (utente): da «Prepara la giornata» solo il caricatore; la coda resta collegata ma nascosta (il ciclo di esegui la richiede)
    const corpo = giorno ? h('div', null, ...(nuova ? [guidaChiavi, hud] : [hud, guidaChiavi]), stato, h('div', { hidden: true }, elenco)) : h('div', null, h('p.piccolo.tenue', null, 'Genera con l’AI già configurata, a piccoli lotti.'),
      h('div.chips', null, sceltaPiano, libro), elencoUnita, dalPiano,
      h('div.chips', null, materia.el, argomento), aMano,
      h('details.cq-quantita', null, riassunto, ...qta), proposta,
      senza,
      h('button.btn', { type: 'button', onclick: avvia }, 'Genera nella coda'),
      ...(esame ? [guidaChiavi, avanzate] : [aiRiga, guidaChiavi, stato, h('h3', null, 'Coda locale'), elenco]), quote);
    if (esame && !giorno) { avanzate.open = true; avanzate.append(aiRiga, stato, h('h3', null, 'Coda locale'), elenco); corpo.prepend(hud); }   // aperta finché non parte la generazione
    const fg = foglio({ titolo: nuova ? 'Coda dei quiz' : giorno ? 'Prepara la giornata' : 'Genera quiz in app', corpo, allaChiusura: () => { clearTimeout(ripresa); CodaQuiz.sveglia('foglio', false); setTimeout(() => { void CreaQuiz.proseguiPiani(); }, 300); } }); chiudiFoglio = fg.chiudi; fg.segnale.addEventListener('abort', () => acFoglio.abort());   // U-157 (R2): gli ascoltatori della diagnostica AI se ne vanno con il foglio. U-034: chiuso il foglio, la coda prosegue in sottofondo
    if (!giorno && (!navigator.webdriver || (window as any).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('altreopzioni'), true), 700);
    const pre = giorno ? '' : o.pianoId && pianiAI().some(p => p.id === o.pianoId) ? o.pianoId : (pianiAI()[0] || { id: '' }).id;
    if (pre) { sceltaPiano.value = pre; mostraPiano(pre, !!o.tutte && pre === o.pianoId); }   // U-052: senza piano nessun libro scelto in silenzio (prima il più recente)
    // se il pezzo non si scarica resta l'anello di prima
    const pronta = !nuova ? Promise.resolve() : caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined').then(() => caricaChunk('coda-rami.js', () => typeof CodaRami !== 'undefined')).then(() => {
      schermo = CodaRami.aggancia({ account, giornate, stato, guida: guidaChiavi, disegna, esegui, creaLavori, ferma: fermaCoda, chiudi: () => chiudiFoglio(), daFare, pianiAI, gruppo, materiaDi, erroreDi, nCarte, quanto, viva: () => elenco.isConnected,
        ora: () => ({ occupato, creando, fermata, fase }), riparti: () => { fermata = false; }, carte: si => { o = { ...o, carte: si || o.carte }; return !!o.carte; },
        ricorda: () => { ultima = { carte: o.carte, intensita: o.intensita, piani: giornate.filter(g => g.ids.size).map(g => ({ pianoId: g.p.id, unita: [...g.ids] })) }; } });
      hud.replaceWith(schermo.el); stato.hidden = true;
    }).catch(e => { console.warn('CodaQuiz: schermata nuova non caricata', e); });
    pronta.then(() => CodaQuiz.recuperaInterrotti(account)).then(disegna).then(() => giorno ? preparaGiornata() : undefined).catch(e => { stato.textContent = String(e); });
  }
  /** U-034 (spostato da 07-creaquiz.ts il 06/12 per il tetto di app.js): la coda dei piani prosegue da sola (all'avvio, al ritorno sull'app, alla chiusura del foglio della coda).
   *  Si ferma se il foglio della coda è aperto (lo guida lui), se manca una chiave AI o se non resta nulla in coda. */
  let sottofondo = false, ripresaPiani = 0;
  async function prosegui(): Promise<void> {
    if (sottofondo || document.querySelector('[data-coda-aperta]')) return;
    sottofondo = true; clearTimeout(ripresaPiani); CodaQuiz.sveglia('sottofondo');
    let tieni = false;   // la pillola resta (in attesa del limite o di un'altra generazione) solo se è già programmata la ripresa
    const acc = CodaQuiz.accountAttuale();
    /** 11/12: in attesa di un limite: pillola, ripresa all'ora del lavoro e schermo acceso (prima, un ritorno nell'app prima della scadenza
     *  cancellava il timer e non lo rimetteva: la coda restava ferma fino al ritorno successivo). */
    const aspetta = async (q?: number | null) => { const quando = q || Math.min(...(await CodaQuiz.lista(acc)).filter(l => daFare(l) && l.stato === 'in_coda').map(l => l.prossimoTentativoIl || 0));
      if (!isFinite(quando)) return; tieni = true; clearTimeout(ripresaPiani);
      pillolaCoda('Coda in attesa del limite AI · riprende alle ' + new Date(Math.max(quando, Date.now())).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' }), false);
      ripresaPiani = window.setTimeout(() => { void CreaQuiz.proseguiPiani(); }, Math.max(quando > Date.now() ? 1000 : 5000, quando - Date.now())); };   // già scaduto e non preso: niente giro a vuoto ogni secondo
    try {
      await CodaQuiz.recuperaInterrotti(acc); await CodaQuizQualita.ferme(await CodaQuiz.lista(acc)); CodaQuizQualita.carteMancanti(await CodaQuiz.lista(acc));
      const fatti = new Set<string>();
      for (let giri = 0; giri < 500; giri++) {
        if (document.querySelector('[data-coda-aperta]')) return;
        const L = (await CodaQuiz.lista(acc)).filter(daFare), ids = L.filter(l => l.stato === 'in_coda').map(l => l.id);
        if (!ids.length) { if (fatti.size) avviso('Coda dei piani completata: ' + fatti.size + (fatti.size === 1 ? ' unità pronta.' : ' unità pronte.')); return; }
        const tot = L.filter(l => l.stato !== 'annullato').length, pronte = L.filter(l => l.stato === 'completato').length;
        pillolaCoda('Coda in corso · ' + pronte + '/' + tot + ' unità' + (syncFerma() ? ' · non sincronizzata' : ''), true);
        const r = await CodaQuizRunner.avanzaN(acc, undefined, { soloLavori: ids });
        for (const x of r.tutti || []) if (x.esito === 'completato' && x.lavoro) fatti.add(x.lavoro.id);   // 14/12 F2: più unità finite nello stesso giro
        if (r.esito === 'checkpoint') continue;
        if (r.esito === 'completato') { if (r.lavoro) fatti.add(r.lavoro.id); continue; }
        if (r.esito === 'vuoto' && r.lavoro && (r.lavoro.stato === 'in_pausa' || r.lavoro.stato === 'annullato')) continue;
        if (r.esito === 'rimandato') { await aspetta(r.prossimoTentativoIl || Date.now() + 65000); return; }
        if (r.esito === 'occupato') { tieni = true; ripresaPiani = window.setTimeout(() => { void CreaQuiz.proseguiPiani(); }, 5000); return; }
        await aspetta(); return;   // 11/12: niente di scaduto ora (giro «vuoto»): si riparte all'ora del primo lavoro in coda
      }
    } catch (e) { console.warn('Coda dei piani: ripresa rimandata', e); }
    finally { sottofondo = false; CodaQuiz.sveglia('sottofondo', tieni); if (!tieni) pillolaCoda(null); }
  }
  /** Allineamento 06/12: la coda che lavora da sola si vede. Toccandola si apre il foglio della coda (che la guida al suo posto). */
  function pillolaCoda(testo: string | null, lavora = true): void {
    let p = document.querySelector('[data-coda-sottofondo]') as HTMLElement | null;
    if (testo === null) { p?.remove(); return; }
    if (!p) {
      p = h('button.audio-pillola.coda-sottofondo', { type: 'button', 'data-coda-sottofondo': '', 'aria-live': 'polite',
        onclick: () => { pillolaCoda(null); apri({ ...ultima, riapri: true }); } }, h('span.audio-giro'), h('span.audio-stato'));
      impila(p);
    }
    p.classList.toggle('lavora', lavora);
    (p.querySelector('.audio-stato') as HTMLElement).textContent = testo;
    p.setAttribute('aria-label', testo + '. Tocca per aprire la coda.');
  }
  /** 17/12: minuti che restano al ritmo misurato da `r` (ora e pronte all'inizio della misura); 0 = non ancora misurabile
   *  (servono almeno 2 domande nuove e 1 minuto, se no la prima domanda veloce promette troppo). Pura: la prova il test. */
  function stima(r: { t: number; p: number } | null, pronte: number, restano: number, ora: number): number {
    const fatte = r ? pronte - r.p : 0, dt = r ? ora - r.t : 0;
    return restano > 0 && fatte >= 2 && dt >= 60000 ? Math.max(1, Math.ceil(restano * dt / fatte / 60000)) : 0;
  }
  /** N78: i quiz degli altri dispositivi arrivano con la sincronizzazione (Drive, o la Nuvola dentro Claude: stessa funzione, stesso stato).
   *  Prima di spendere: allineati da meno di 10 minuti, o si sincronizza (al massimo 20 s), o decide l'utente. */
  const collegato = () => !!Drive.stato.email || IN_ARTEFATTO && Drive.stato.sync !== 'spento';
  /** Ferma davvero: errore, senza rete, o serve un accesso («attesa» con un messaggio). «attesa» senza messaggio = una modifica parte fra 3 secondi: normale. */
  const bloccata = () => /errore|offline/.test(Drive.stato.sync) || Drive.stato.sync === 'attesa' && !!Drive.stato.messaggio;
  async function puoPartire(): Promise<boolean> {
    const ora = Date.now(); if (!collegato() || Drive.stato.ultimoSync > ora - 6e5 && !bloccata()) return true;
    return await sincronizzata(ora, 2e4) || await chiedi('Non riesco a sincronizzare: se hai già generato quiz su un altro dispositivo, qui non li vedo e li rifarei.', [{ testo: 'Genera lo stesso', valore: 'si' }]) === 'si';
  }
  /** Una sincronizzazione RIUSCITA da `dal` in poi; se non c'è la chiede e aspetta al massimo `ms`. 31/12 (difetti trovati da D): lo stato di adesso non basta, una sync
   *  già in corso al tocco finisce e torna subito «attesa». Serve anche fra un gruppo e l'altro di «Completa», se no si guardano dati vecchi di un gruppo. */
  async function sincronizzata(dal: number, ms: number): Promise<boolean> {
    const fine = Date.now() + ms, fatta = () => !collegato() || Drive.stato.ultimoSync >= dal; if (fatta()) return true;
    void Drive.sincronizza(false).catch(() => undefined);
    do await new Promise(k => setTimeout(k, 200)); while (!fatta() && !bloccata() && Date.now() < fine);
    return fatta();
  }
  /** La sincronizzazione si è fermata mentre si genera: un errore subito, un'attesa solo se dura (dopo ogni lotto è normale per qualche secondo). */
  let dalFermo = 0;
  function syncFerma(): boolean {
    if (!collegato() || Drive.stato.sync === 'ok') { dalFermo = 0; return false; }
    dalFermo = Math.max(dalFermo || Date.now(), Drive.stato.ultimoSync);   // i 30 s dall'ultima riuscita: con Drive lento l'attimo in cui lo stato è «ok» non si vede mai
    return /errore|offline/.test(Drive.stato.sync) || Date.now() - dalFermo > 3e4;
  }
  /** N78: minuti e token per `n` domande pronte, dai lavori veri di questo account (le misure stanno nei quiz della coda, gli ultimi 20); null se
   *  le domande misurate sono meno di 10. Token: solo se il fornitore li dichiara per tutte le chiamate contate. */
  function stimaLavoro(n: number): { minuti: number; token: number; richieste: number } | null {
    let ms = 0, d = 0, tok = 0, dt = 0, c = 0;
    for (const r of ArchivioQuiz.quizTutti().filter(r => r.codaId && !r.deleted && (r.misure || []).some(m => m.ms)).sort((a, b) => b.updatedAt - a.updatedAt).slice(0, 20)) {
      const m = r.misure!.filter(x => x.ms), k = r.domande.length; if (!k) continue;
      d += k; c += m.length; ms += m.reduce((s, x) => s + x.ms!, 0);
      if (m.every(x => x.tokIn != null)) { dt += k; tok += m.reduce((s, x) => s + x.tokIn! + (x.tokOut || 0), 0); }
    }
    return n > 0 && d >= 10 ? { richieste: Math.max(1, Math.round(n * c / d)), minuti: Math.max(1, Math.ceil(n * ms / d / 60000 / Math.max(1, IA.paralleli || 1))), token: dt >= 10 ? Math.round(n * tok / dt) : 0 } : null;
  }
  return { apri, prosegui, stima, stimaLavoro, puoPartire, sincronizzata, syncFerma };
})();
