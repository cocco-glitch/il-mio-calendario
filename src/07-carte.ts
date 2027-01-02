// 07-carte.ts — Flashcard (v0.18, F3).
//
// Ispirazione (ricerca 12/11): Anki (FSRS, 4 tasti con l'intervallo scritto, import da testo con
// intestazioni "#separator:tab"), Quizlet (export "termine TAB definizione", una carta per riga; modalità
// scelta multipla e scrivi), Mochi (Markdown con "---" tra i lati, completamenti {{…}}, una cartella di
// file = un mazzo), Kahoot (opzioni con colore + forma), app moderne (tocca per girare, scorri per giudicare,
// ma sempre anche i pulsanti).
//
// Dati: 'mazzo' (id 'mz-…', nome, padre?, sub? = sotto-step collegato, micro?, fonte Drive?) e 'carta'
// (id 'cr-<hash mazzo+fronte>' così una reimportazione non perde i ripassi). Memoria FSRS per carta (e per
// il verso inverso) in record 'memoria' con id 'mem-cr-<id>' / 'mem-cr-<id>-r'.
//
// Formati importati (file dal telefono, file Drive, cartella Drive = mazzo con sotto-mazzi):
//  - testo / CSV / TSV: "fronte<sep>retro[<sep>tag]" per riga; separatore tab, ";" o "," (rilevato o da
//    "#separator:"); righe che iniziano con "#" ignorate; cloze di Anki {{c1::testo}} → {{testo}};
//  - Markdown: carte separate da una riga "===" (o "***"), lati separati da "---"; oppure righe
//    "domanda :: risposta"; un file .md senza "===" e con un solo "---" = una carta (stile Mochi);
//  - JSON: { "tipo": "carte", "mazzo": "…", "micro": "2.2.4", "carte": [ { "f": "…", "r": "…" } ] } o un array.
// Immagini: "![testo](nome.png)" se nome.png è nella cartella Drive importata → "![testo](drive:ID)".

interface Mazzo extends Rec { type: 'mazzo'; nome: string; padre?: string; sub?: string; micro?: string; fonte?: { id: string; tipo: 'file' | 'cartella'; agg?: string; /** formato del file, dal nome */ est?: string }; /** impronta del file di un compagno (CondividiMazzo): non si importa due volte in silenzio */ condiviso?: string;
  /** mazzo di un piano eliminato che l'utente ha scelto di tenere (MazziPiani, 21/12): non lo si chiede più, su nessun dispositivo */ tenuto?: boolean; }
interface Carta extends Rec { type: 'carta'; mazzo: string; f: string; r: string; tipo: 'base' | 'cloze'; inversa?: boolean; tag?: string; ctx?: string;
  /** blocco 5–6: concetto, domande del quiz da cui è nata e impronta del testo generato (diversa = modificata dall'utente). */
  concetto?: string; origine?: { domande: string[]; scheda?: string }; gen?: string; /** carta di una mappa: mappa/rettangolo */ nodo?: string; /** sulla carta eliminata perché la domanda è stata corretta: l'id di quella che ne ha preso i ripassi */ verso?: string;
  /** 24/12, carte sostituite per errore (ImportaCarte.tolte): quando è stata tolta, e che cosa ha deciso l'utente (r = rimessa, l = lasciata così) */ sost?: number; esito?: 'r' | 'l'; }
type ModoCarte = 'gira' | 'scelta' | 'scrivi';

const Carte = (() => {
  const hash = impronta;   // U-134: stessa funzione (djb2 in base 36) di 01-util, id invariati
  // U-181 (R22): ordinamento per nome rifatto solo quando cambiano i dati (Stato.ver); fuori sempre una copia
  let mazziM: { v: number; l: Mazzo[] } | null = null;
  const mazzi = (): Mazzo[] => {
    if (!mazziM || mazziM.v !== Stato.ver) mazziM = { v: Stato.ver, l: Stato.tutti<Mazzo>('mazzo').sort((a, b) => a.nome.localeCompare(b.nome, 'it', { numeric: true })) };
    return mazziM.l.slice();
  };
  const carte = () => Stato.tutti<Carta>('carta');
  const figli = (id: string) => mazzi().filter(m => m.padre === id);
  /** Il mazzo e tutti i suoi sotto-mazzi. */
  function albero(id: string): string[] { const out = [id]; for (const f of figli(id)) out.push(...albero(f.id)); return out; }
  const carteDi = (idMazzo: string) => { const set = new Set(albero(idMazzo)); return carte().filter(c => set.has(c.mazzo)); };

  // ---------- Lettura dei formati ----------
  const isCloze = (s: string) => /\{\{[^}]+\}\}/.test(s);
  const pulisciCloze = (s: string) => s.replace(/\{\{c\d+::([^}]*?)(?:::[^}]*)?\}\}/g, '{{$1}}');

  type Riga = { f: string; r: string };
  /** Stessa domanda e stessa risposta, o corretta di poco. */
  const stessa = (a: Riga, b: Riga) => norm(a.f) === norm(b.f) && (a.r === b.r || vicino(a.r, b.r));
  /** 24/12: la risposta; in un completamento è la parte nascosta. */
  const rispostaPiena = (c: Riga) => ((c.f.match(/\{\{.+?\}\}/g) || []).map(x => x.slice(2, -2)).join(' ') + ' ' + c.r).replace(/\s+/g, ' ').trim();
  /** La stessa risposta, a parte spazi e maiuscola iniziale. Accenti, segni, numeri e «non» contano: «10 mg» e «100 mg», «afferenti» ed «efferenti» si somigliano e dicono altro. Serve ogni volta che la
   *  domanda cambia o la riga passa a un altro mazzo: un ripasso in più, mai una risposta sbagliata data per saputa. Test: copie_ripassi L, ripassi_spostati F */
  const stessaRisposta = (a: Riga, b: Riga) => { const di = (c: Riga) => rispostaPiena(c).replace(/^./u, x => x.toLowerCase()), x = di(a); return !!x && x === di(b); };
  /** La domanda; in un completamento, la frase col buco. */
  const domandaPiena = (c: Riga) => norm(c.f.replace(/\{\{.+?\}\}/g, '{{}}')).replace(/\s+/g, ' ').trim();
  /** La carta c ha ancora la sua riga in quel testo: le somiglia, o porta il suo id (risposta riscritta altrove, la carta si aggiorna al prossimo salvataggio). */
  const ancora = (c: Carta, righe: Riga[]) => righe.some(y => stessa(c, y)) || idDi(c.mazzo, righe).includes(c.id);
  /** 24/12 (V-3): un appunto diviso in due copie ha due mazzi; la riga passata dall'una all'altra è la stessa carta e porta con sé i ripassi. La memoria resta anche se la carta di là
   *  è già stata tolta: si ritrova così anche la storia di chi è già ripartito da zero (i due pezzi si uniscono, solo se domanda e risposta sono identiche). `altri` = mazzi delle altre copie → righe
   *  che lì ci sono ancora. Vale la stessa risposta (stessaRisposta), con la stessa domanda o una corretta di poco; mai la storia di una carta che qui ha già la sua riga; con più candidate non si indovina. */
  function daCopie(idMazzo: string, lista: Riga[], altri: Map<string, Riga[]>): void {
    const la: Carta[] = [], mai: Carta[] = [], idl = idDi(idMazzo, lista), qui = new Map(lista.map((x, k) => [x.f, k])), sua = (c: Riga, x: Riga) => c.r === x.r && norm(c.f) === norm(x.f);
    Stato.rec.forEach(r => { const c = r as Carta, via = r.type === 'carta' && c.f && altri.get(c.mazzo); if (!via) return; const l = ['', '-r'].some(v => Stato.prendi('mem-cr-' + c.id + v)) ? la : !c.deleted && lista[qui.get(c.f)!]?.r === c.r && mai; if (l && !ancora(c, via)) l.push(c); });
    if (la.length) lista.forEach((x, k) => {
      const a = Stato.prendi<Carta>(idl[k]), l = la.filter(c => sua(c, x) || stessaRisposta(c, x) && (domandaPiena(c) === domandaPiena(x) || riscritta(c.f, x.f)) && !lista.some(y => sua(c, y))), e = l.filter(c => sua(c, x)), c = (e.length ? e : l)[0];
      if (!a || !c || (e.length || l.length) > 1) return;
      eredita(c, a, !!e.length); la.splice(la.indexOf(c), 1);
    });
    // N103 (1/1): mai ripassata qui, ma forse altrove: dice anche lei dov'è andata (`verso`), e il ripasso che arriva dopo la segue. Solo la stessa identica
    for (const c of mai) { const a = Stato.prendi<Carta>(idl[qui.get(c.f)!]); if (a) eredita(c, a); }
  }
  /** Collega un mazzo a un microstep/sotto-step dal nome (es. "2.2.4 Calore" o "Chimica 2.2"). */
  function collega(nome: string, percorso = ''): { sub?: string; micro?: string } {
    const m = /(?:^|\s)(\d+\.\d+(?:\.\d+)?)(?=\s|$|[-_·])/.exec(nome); if (!m) return {};
    const testo = norm(percorso + ' ' + nome);
    const mat = /\bchim|\bchi\b|^c\s/.test(testo) ? 'C' : /\bbio/.test(testo) ? 'B' : /\bfis/.test(testo) ? 'F' : '';
    const cand: { sub: string; micro?: string }[] = [];
    for (const pk of Studio.pkStep()) for (const ma of pk.materie) for (const s of ma.sottostep) {
      if (mat && ma.m !== mat) continue;
      if (s.k === ma.m + m[1]) cand.push({ sub: s.k });
      for (const mi of s.microstep) if (mi.n === m[1]) cand.push({ sub: s.k, micro: mi.n });
    }
    // v0.31.2: se lo step non ha ancora schede ma è nel piano (es. «Chi 5.2»), collega alla voce del piano
    if (!cand.length && mat) { const k = mat + m[1].split('.').slice(0, 2).join('.'); if (Studio.pkPiani().some(p => p.giorni.some(g => g.voci.some(v => v.k === k)))) cand.push({ sub: k, ...(m[1].split('.').length > 2 ? { micro: m[1] } : {}) }); }
    return cand.length === 1 ? cand[0] : {};
  }

  /** U-012: due fronti sono la stessa carta riscritta (refuso corretto) se differiscono al più del 20% (Damerau-Levenshtein). */
  const riscritta = (a: string, b: string) => { const x = norm(a), y = norm(b), n = Math.max(x.length, y.length); return n >= 4 && Locale.damerau(x, y) <= .2 * Math.min(n, 120); };
  /** La memoria m passa alla carta `a` (`v` = '-r' per l'inversa). Se `a` ne ha già una si uniscono, e si scrive solo se c'è un ripasso in più. */
  function sposta(m: Memoria, a: string, v: string): void {
    const k = 'mem-cr-' + a + v, er = 'carta:' + a + (v && ':r'), t = Stato.prendi<Memoria>(k), n = UnioneMem.passa(m, k, er);
    if (t && n.n > t.n) n.sp = [n.n, UnioneMem.vera(t) + 1];   // chi ne ha di più fa da base: con quella che ne ha meno e più recente, UnioneMem li crede annullati
    const u = t ? UnioneMem.unisci(n, t) : n; if (u && (!t || u.n > t.n)) Stato.salva(UnioneMem.passa(u, k, er), true);
    if (Stato.prendi(m.id)) Stato.elimina(m.id);
  }
  /** U-012: la carta nuova eredita dalla vecchia la storia FSRS (dritta e inversa), l'inversa e il contesto; la vecchia va eliminata. `unita` = è la stessa carta: se tutte e due hanno ripassi, si uniscono. */
  function eredita(da: Carta, a: Carta, unita = false): void {
    for (const v of ['', '-r']) { const m = Stato.prendi<Memoria>('mem-cr-' + da.id + v); if (m && (unita || !Stato.prendi('mem-cr-' + a.id + v))) sposta(m, a.id, v); }
    if (da.inversa && a.inversa === undefined) a.inversa = da.inversa;
    if (da.ctx && !a.ctx) a.ctx = da.ctx;
    Stato.salva(a, true); da = Stato.rec.get(da.id) as Carta || da; da.verso = a.id; Stato.elimina(da.id);
  }
  /** 24/12: la carta com'è adesso. Corretta la domanda, l'id cambia: una sessione aperta o un altro dispositivo hanno ancora quello di prima. Test: ripassi_spostati.py */
  function viva(c: Carta): Carta {
    for (let i = 0, x: Carta | undefined = c; x && i < 20; i++) { x = Stato.rec.get(x.id) as Carta | undefined; if (x && !x.deleted) return x; x = x?.verso ? { ...x, id: x.verso } : undefined; }
    return c;
  }
  /** Con l'app di prima la carta eliminata non dice che cosa è diventata (`verso`). Vale solo se è certo: stesso appunto, nata nell'istante in cui l'altra è sparita, stessa risposta, una sola. */
  function erede(id: string): string | undefined {
    const c = Stato.rec.get(id) as Carta | undefined; if (!c?.deleted || !c.f || c.verso || !c.mazzo.startsWith('mz-ap-')) return;
    const l = carte().filter(x => x.mazzo === c.mazzo && Math.abs(x.updatedAt - c.updatedAt) <= 5 && riscritta(c.f, x.f) && stessaRisposta(c, x)); return l.length === 1 ? l[0].id : undefined;
  }
  let cercate = false;
  /** I ripassi arrivati sull'id di prima passano alla carta corretta. `l` = ciò che l'unione ha cambiato, più le copie vive di memorie che altrove, o qui, sono state spostate. La prima volta guarda anche quelle
   *  rimaste indietro. Una carta corretta prima di essere mai ripassata non ha una memoria da spostare: il voto dell'altro dispositivo si trova dalla carta o dalla memoria stessa (D, 24/12). */
  function ricuci(l: Rec[]): void {
    const mem = l.flatMap(r => r.type === 'memoria' ? [r] : r.type === 'carta' && r.deleted ? ['', '-r'].map(v => Stato.prendi('mem-cr-' + r.id + v)) : []).concat(cercate ? [] : Stato.tutti('memoria'));
    cercate = true;
    for (const m of mem as (Memoria | undefined)[]) {
      if (!m || m.deleted) continue; const [, id, rev = ''] = /^carta:(.+?)(:r)?$/.exec(m.er) || [], q = id && viva({ id } as Carta).id, a = q && q === id ? erede(id) : q; if (!a || a === id) continue;
      sposta(m, a, rev && '-r');
    }
  }
  /** Retro corretto o completato: riscritto di poco, oppure uno contiene l'altro. */
  const vicino = (a: string, b: string) => { const x = norm(a), y = norm(b); return riscritta(a, b) || Math.min(x.length, y.length) > 3 && (x.includes(y) || y.includes(x)); };
  /** Gli id delle carte di un elenco. Un fronte ha l'id di sempre (mazzo + fronte: rimportato, tiene i ripassi); se più righe hanno lo stesso fronte e retro diversi
   *  («CO» e «Co») ognuna ha il suo, e quello di sempre resta alla riga con il retro della carta già salvata, o con quello corretto; se nessuna somiglia, a nessuna:
   *  i ripassi di una carta non passano a un'altra mai vista (D, 23/12). '' = identica a una già in elenco. */
  function idDi(idMazzo: string, lista: { f: string; r: string }[]): string[] {
    const chi = (x: { f: string; r: string }) => x.f + '\n' + x.r, suo = (x: { f: string; r: string }) => 'cr-' + hash(idMazzo + '|' + chi(x)) + '-b';
    const basi = lista.map(x => 'cr-' + hash(idMazzo + '|' + norm(x.f))), gruppi = new Map<string, typeof lista>(), prima = new Map<string, string>(), visti = new Set<string>();
    lista.forEach((x, i) => { const g = gruppi.get(basi[i]); if (g) g.push(x); else gruppi.set(basi[i], [x]); });
    for (const [b, g] of gruppi) { const c = Stato.prendi<Carta>(b), liberi = g.filter(x => !Stato.prendi(suo(x)));
      const t = c && g.find(x => chi(x) === chi(c)) || (c && liberi.some(x => chi(x) !== chi(liberi[0])) ? liberi.find(x => vicino(x.r, c.r)) : liberi[0]); if (t) prima.set(b, chi(t)); }
    return lista.map((x, i) => { const id = prima.get(basi[i]) === chi(x) ? basi[i] : suo(x); return visti.has(id) ? '' : (visti.add(id), id); });
  }
  /** Aggiunge a un mazzo senza toccare le carte che ci sono (24/12): stessa domanda e stessa risposta = la carta di prima; risposta diversa = una seconda carta, con la sua storia. Torna le carte, una per riga.
   *  Nei quiz («quiz») la risposta è seguita dalla spiegazione, che l'AI riscrive ogni volta: conta solo la prima, e la spiegazione si aggiorna. Test: carta_aggiunta.py */
  function aggiungi(idMazzo: string, lista: { f: string; r: string; tag?: string }[]): Carta[] {
    const di = (r: string, tag?: string) => (tag === 'quiz' ? r.split('\n\n')[0] : r).replace(/\s+/g, ' ').trim(), qui = new Map<string, Carta[]>(), metti = (c: Carta) => { const k = norm(c.f), l = qui.get(k); if (l) l.push(c); else qui.set(k, [c]); };
    for (const c of Stato.tutti<Carta>('carta', true)) if (c.mazzo === idMazzo) metti(c);
    const out = lista.map(x => {
      const c = (qui.get(norm(x.f)) || []).find(y => di(y.r, x.tag) === di(x.r, x.tag)); if (c) { if (x.tag === 'quiz' && c.r !== x.r) { c.r = x.r; Stato.salva(c, true); } return c; }
      // l'id di sempre (mazzo + fronte) ritrova i ripassi di una carta eliminata: solo se è libero, e se non era di un'altra risposta. Lo può avere anche una carta con la domanda poi corretta
      const libero = (id: string) => { const v = Stato.rec.get(id) as Carta | undefined; return !v || !!v.deleted && (v.r === undefined || norm(v.f) === norm(x.f) && di(v.r, x.tag) === di(x.r, x.tag)); };
      const h = 'cr-' + hash(idMazzo + '|' + norm(x.f)), s = 'cr-' + hash(idMazzo + '|' + x.f + '\n' + x.r) + '-b', id = libero(h) ? h : libero(s) ? s : 'cr-' + uid();
      const n = { id, type: 'carta', updatedAt: 0, mazzo: idMazzo, f: x.f, r: x.r, tipo: isCloze(x.f) ? 'cloze' : 'base', tag: x.tag || undefined } as Carta; Stato.salva(n, true); metti(n); return n;
    });
    Stato.notifica(); return out;
  }
  /** Crea/aggiorna le carte di un mazzo. Stessa domanda = stessa carta (i ripassi restano). `tutte` = la lista è il mazzo intero (appunto, file riletto): solo così una carta che non c'è più è stata
   *  tolta, e una domanda corretta di poco ne prende la storia (U-012). 24/12: chi aggiunge una carta non lo dice; prima «Cos'è l'ipertensione?» cancellava «Cos'è l'ipotensione?» e ne prendeva i ripassi. */
  function riempi(idMazzo: string, lista: { f: string; r: string; tag?: string }[], immagini?: Map<string, string>, tutte = false): number {
    if (!tutte) { const v = Stato.ver; aggiungi(idMazzo, lista); return Stato.ver - v; }
    let n = 0;
    const sost = (s: string) => !immagini ? s : s.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (tutto, alt, src) => immagini.has(src) ? '![' + alt + '](drive:' + immagini.get(src) + ')' : tutto);
    const voci = lista.map(x => ({ f: sost(x.f), r: sost(x.r), tag: x.tag })), idl = idDi(idMazzo, voci), ids = new Set(idl);
    const sole: Carta[] = [], orfane = Stato.tutti<Carta>('carta', true).filter(c => c.mazzo === idMazzo && !ids.has(c.id));   // carte del mazzo che il testo nuovo non contiene più
    const appena: Carta[] = [];   // 24/12: tolte da meno di 10 minuti, con i loro ripassi: la domanda che si sta riscrivendo, salvata a metà
    Stato.rec.forEach(x => { const c = x as Carta; if (c.type === 'carta' && c.deleted && c.mazzo === idMazzo && c.f && !c.verso && !ids.has(c.id) && c.updatedAt > Date.now() - 6e5 && ['', '-r'].some(v => Stato.prendi('mem-cr-' + c.id + v))) appena.push(c); });
    for (const [k, x] of voci.entries()) {
      const { f, r } = x, id = idl[k]; if (!id) continue;
      const prima = Stato.prendi<Carta>(id);
      if (prima && prima.f === f && prima.r === r) continue;
      const nuova = { id, type: 'carta', updatedAt: 0, mazzo: idMazzo, f, r, tipo: isCloze(f) ? 'cloze' : 'base', inversa: prima ? prima.inversa : undefined, tag: x.tag || undefined } as Carta;
      Stato.salva(nuova, true);
      // stesso fronte: solo se il retro è quello corretto; e mai la storia di una carta che nell'elenco c'è ancora, in un'altra riga
      const e = (c: Carta) => (domandaPiena(c) === domandaPiena(x) ? vicino(rispostaPiena(c), rispostaPiena(x)) : riscritta(c.f, f) && stessaRisposta(c, x)) && (c.r === r || !voci.some(y => y.r === c.r && riscritta(c.f, y.f)));
      const da = prima ? undefined : [orfane, appena].find(l => l.some(e)); if (da) eredita(da.splice(da.findIndex(e), 1)[0], nuova); else if (!prima) sole.push(nuova);
      n++;
    }
    // risposta riscritta da capo: se per quel fronte avanzano una carta di prima e una nuova sono la stessa; se sono di più non si indovina, e si dice
    let zero = 0; const pari = (l: Carta[], c: Carta) => l.filter(x => norm(x.f) === norm(c.f));
    for (const c of sole.length ? orfane : []) { const s = pari(sole, c); if (s.length === 1 && pari(orfane, c).length === 1) eredita(c, s[0]); else if (s.length && ['', '-r'].some(v => Stato.prendi<Memoria>('mem-cr-' + c.id + v))) zero++; }
    if (zero) avviso((zero === 1 ? '1 carta riparte' : zero + ' carte ripartono') + ' da zero: hai riscritto la risposta.', 7000);
    Stato.notifica();
    return n;
  }
  function nuovoMazzo(nome: string, padre?: string, extra: Partial<Mazzo> = {}): Mazzo {
    const pa = padre ? Stato.prendi<Mazzo>(padre) : undefined, eredita = pa && pa.sub ? { sub: pa.sub, micro: pa.micro } : {};
    const m: Mazzo = { id: 'mz-' + uid(), type: 'mazzo', updatedAt: 0, nome, padre, ...eredita, ...collega(nome), ...extra };
    if (!m.sub && pa && pa.sub) { m.sub = pa.sub; m.micro = pa.micro; }   // il sotto-mazzo eredita il collegamento
    Stato.salva(m, true); return m;
  }

  // ---------- Ripasso (FSRS, stesso motore dei sotto-step) ----------
  interface Voce { c: Carta; rev: boolean; }
  const idMem = (v: Voce) => 'mem-cr-' + viva(v.c).id + (v.rev ? '-r' : '');
  const giorni = (a: string, b: string) => Math.round((inizioGiorno(daDt(b)).getTime() - inizioGiorno(daDt(a)).getTime()) / 86400000);
  function voci(ids?: string[]): Voce[] {
    const set = ids ? new Set(ids.flatMap(albero)) : null;
    const out: Voce[] = [];
    for (const c of carte()) if (!set || set.has(c.mazzo)) { out.push({ c, rev: false }); if (c.inversa && c.tipo === 'base') out.push({ c, rev: true }); }
    return out;
  }
  /** 23/12 (M4): la stabilità di una carta come la usa l'app: per k se lo studente ha accettato la taratura (07-taratura.ts), se no com'è. Mai da salvare. */
  function forza(s: number): number { const k = imp().taratura?.k; return typeof k === 'number' && k >= .5 && k <= 2 ? s * k : s; }
  function mem(v: Voce): Memoria | undefined { return Stato.prendi<Memoria>(idMem(v)); }
  // v0.60: Modalità esame — negli ultimi 3 giorni niente carte nuove, solo ripasso
  /** Negli ultimi 3 giorni prima di un esame niente carte nuove nella coda automatica; `richiesta` (v0.82.1, decisione utente
   *  07/12): ripasso chiesto a mano, es. «Ripassale ora» sulle carte appena nate dagli errori, che non sono materiale nuovo. */
  const nuovePerGiorno = (richiesta = false) => { const e = modalitaEsame(); return !richiesta && e !== null && e <= 3 ? 0 : (imp() as any).carteNuove || 20; };
  const ripassiPerGiorno = () => (imp() as any).carteRipassi || 150;
  /** Carte nuove ancora concesse oggi: il limite meno quelle già cominciate. Lo stesso numero per la coda e per i conti (24/12: finite le 20, il pulsante ne prometteva altre 20 e non si apriva niente). */
  const nuoveRimaste = (oggiK: string, richiesta = false) => Math.max(0, nuovePerGiorno(richiesta) - Stato.tutti<Memoria>('memoria').filter(m => m.er.startsWith('carta:') && m.log && m.log[0] && m.log[0][0] === oggiK).length);
  /** Coda di oggi: carte scadute (prima le più a rischio) + nuove fino al limite, mescolate tra mazzi. */
  function coda(ids?: string[], oggiK = ymd(new Date()), richiesta = false): Voce[] {
    if (ids || richiesta) return calcola(ids, oggiK, richiesta);
    const k = [Stato.ver, oggiK, ymd(new Date()), nuovePerGiorno()].join('|'); if (pronta.k !== k) pronta = { k, l: calcola(undefined, oggiK, false) };   // un disegno di Oggi la chiede 4 volte: si calcola una volta finché i dati e il giorno non cambiano
    return pronta.l.slice();
  }
  let pronta: { k: string; l: Voce[] } = { k: '', l: [] };
  function calcola(ids: string[] | undefined, oggiK: string, richiesta: boolean): Voce[] {
    const tutte = voci(ids); let posti = ripassiPerGiorno();   // 24/12: il limite vale per le scadute; quelle di turno prima dell'esame entrano tutte, se no qualcuna non tornerebbe più
    const scad = tutte.map(v => ({ v, m: mem(v) })).filter(x => x.m && Ripassi.dovuta(x.m, x.m.due, oggiK) && x.m.ultimo !== oggiK)
      .map(x => ({ v: x.v, turno: x.m!.due > oggiK, r: Ripassi.recuperabilita(Math.max(0, giorni(x.m!.ultimo!, oggiK)), forza(x.m!.s)) })).sort((a, b) => a.r - b.r).filter(x => x.turno || posti-- > 0).map(x => x.v);
    const nuove = tutte.filter(v => !mem(v)).slice(0, nuoveRimaste(oggiK, richiesta));
    // alternanza: una nuova ogni 3 ripassi; mai due carte di fila dello stesso mazzo se evitabile
    const out: Voce[] = []; let i = 0, j = 0;
    while (i < scad.length || j < nuove.length) { for (let k = 0; k < 3 && i < scad.length; k++) out.push(scad[i++]); if (j < nuove.length) out.push(nuove[j++]); }
    for (let k = 1; k < out.length; k++) if (out[k].c.mazzo === out[k - 1].c.mazzo) {   // R15 (U-122): anche in fondo alla coda
      const m = out[k].c.mazzo, s = out.findIndex((x, q) => q > k && x.c.mazzo !== m);
      if (s > 0) [out[k], out[s]] = [out[s], out[k]];
      else { const p = out.findIndex((x, q) => q < k - 1 && x.c.mazzo !== m && (q === 0 || out[q - 1].c.mazzo !== m)); if (p >= 0) out.splice(p, 0, out.splice(k, 1)[0]); }   // niente dopo: la si porta indietro tra due mazzi diversi
    }
    return out;
  }
  /** 24/12 (N32): le carte di un argomento per il suo ripasso, sotto-mazzi compresi e anche non in scadenza: prima le scadute, poi le meno ricordate, in fondo le mai viste.
   *  Un mazzo eliminato non ne ha. I voti contano, uno al giorno se la carta non è in scadenza (avviaCarte). */
  function diArgomento(ids: string[]): Voce[] {
    const g = ymd(new Date()), r = (v: Voce) => { const m = mem(v); return m?.ultimo ? Ripassi.recuperabilita(Math.max(0, giorni(m.ultimo, g)), forza(m.s)) - +(m.due <= g && m.ultimo !== g) : 2; };
    const vivi = ids.filter(id => Stato.prendi(id)); return vivi.length ? voci(vivi).map(v => ({ v, r: r(v) })).sort((a, b) => a.r - b.r).map(x => x.v) : [];
  }
  function conta(ids?: string[]): { nuove: number; ripasso: number; totale: number } {
    const oggiK = ymd(new Date()), tutte = voci(ids);
    let nuove = 0, ripasso = 0, turno = 0;
    for (const v of tutte) { const m = mem(v); if (!m) nuove++; else if (Ripassi.dovuta(m, m.due, oggiK) && m.ultimo !== oggiK) m.due > oggiK ? turno++ : ripasso++; }
    return { nuove: nuove && Math.min(nuove, nuoveRimaste(oggiK)), ripasso: turno + Math.min(ripasso, ripassiPerGiorno()), totale: tutte.length };
  }
  /** Prossimo intervallo (giorni) per ogni voto, da scrivere sui tasti. */
  function anteprima(v: Voce): number[] {
    const m = mem(v), oggiK = ymd(new Date()), t = m && m.ultimo ? giorni(m.ultimo, oggiK) : 0;
    return [1, 2, 3, 4].map(g => g === 1 ? 0 : Ripassi.intervallo(forza(Ripassi.passo(m && m.ultimo ? { d: m.d, s: m.s } : null, g, t).s), Ripassi.ritenzione(oggiK)));
  }
  /** Torna «Annulla» (24/12): la memoria com'era, e il voto fra i `tolti`, così non rientra da un altro dispositivo. Test: carta_annulla.py.
   *  4a (06/12): il modo (gira/scelta/scrivi) è il 5° elemento del log: «Scelta» è riconoscimento, la calibrazione di 4b lo separa dal richiamo. */
  function valuta(v: Voce, g: number, sec?: number, mo?: ModoCarte): { annulla: () => void } {
    const oggiK = ymd(new Date()), m = mem(v), t = m && m.ultimo ? giorni(m.ultimo, oggiK) : 0;
    const st = Ripassi.passo(m && m.ultimo ? { d: m.d, s: m.s } : null, g, t);
    const iv = g === 1 ? 0 : Ripassi.intervallo(forza(st.s), Ripassi.ritenzione(oggiK));
    const d = daDt(oggiK); d.setDate(d.getDate() + iv);
    // 24/12: due voti della stessa carta non hanno mai la stessa chiave (un secondo in più): annullarne uno non toglie l'altro (UnioneMem)
    const l = m?.log || [], tolti = (Stato.rec.get(idMem(v)) as Memoria | undefined)?.tolti, voce = () => mo ? [oggiK, g, undefined, sec, mo] : [oggiK, g, undefined, sec]; while ([...l.map(UnioneMem.chiave), ...tolti || []].includes(UnioneMem.chiave(voce()))) sec = (sec || 0) + 1;
    Stato.salva({ id: idMem(v), type: 'memoria', updatedAt: 0, er: 'carta:' + viva(v.c).id + (v.rev ? ':r' : ''), d: st.d, s: st.s, due: ymd(d), ultimo: oggiK,
      n: (m ? m.n : 0) + 1, lapsi: (m ? m.lapsi : 0) + (m && g === 1 ? 1 : 0), log: l.concat([voce()] as any).slice(-50), ...(tolti ? { tolti } : {}) } as Memoria, true);
    const era = m && { ...m }, k = UnioneMem.chiave(voce());
    return { annulla() { const ora = mem(v); if (!ora) return;   // se nel frattempo è arrivato il voto di un altro dispositivo, quello resta. `era` può avere l'id della carta di prima (mazzo o domanda cambiati altrove): vale quello di adesso. Test: n91_ripasso_spostato.py
      const z = era && ora.n === era.n + 1 ? era : UnioneMem.senza(ora, [k]); Stato.salva({ ...z, id: ora.id, er: ora.er, tolti: UnioneMem.tutti({ tolti: [k] } as Memoria, ora), deleted: !z.n && !era || undefined } as Memoria); } };
  }
  /**
   * v0.20.3: le domande sbagliate dei quiz diventano flashcard in automatico, nel mazzo «⚠️ Errori dei quiz»
   * con un sotto-mazzo per sotto-step (collegato: entra nei ripassi e in «Studia ora»). Stessa domanda =
   * stessa carta. Restituisce gli id delle carte NUOVE (per l'Annulla).
   */
  /** Sotto-mazzo degli errori: per step se la scheda è nel piano; i quiz creati (qcreato) a parte dalle simulazioni. */
  function mazzoErrori(schedaId: string): string {
    const t = schedaId.startsWith('sim:') ? null : trovaScheda(schedaId);
    return 'mz-err-' + (t ? t.k : Stato.prendi<Rec>(schedaId)?.type === 'qcreato' ? 'qc' : 'sim');
  }
  /** Id della carta di un errore: per CONCETTO se c'è la chiave (blocco 6), altrimenti per testo della domanda. */
  const idErrore = (idM: string, q: string, chiave?: string) => 'cr-' + hash(idM + '|' + (chiave ? 'con|' + chiave : norm(q)));
  function daErrori(lista: { schedaId: string; q: string; giusta: string; spieg?: string; f?: string; r?: string; tag?: string; qid?: string; chiave?: string; concetto?: string; qids?: string[] }[], forza = false): string[] {
    const i = imp() as Impostazioni & { carteDaErrori?: boolean };
    if (!forza && (i.carteAuto === 'mai' || (!i.carteAuto && i.carteDaErrori === false))) return [];
    const nuove: string[] = [];
    let radice = Stato.prendi<Mazzo>('mz-errori');
    for (const d of lista) {
      if (!d.q || !d.giusta) continue;
      if (!radice || radice.deleted) { radice = { id: 'mz-errori', type: 'mazzo', updatedAt: 0, nome: '⚠️ Errori dei quiz' } as Mazzo; Stato.salva(radice, true); }
      const t = d.schedaId.startsWith('sim:') ? null : trovaScheda(d.schedaId), idM = mazzoErrori(d.schedaId);
      if (!Stato.prendi<Mazzo>(idM) || Stato.prendi<Mazzo>(idM)!.deleted)
        Stato.salva({ id: idM, type: 'mazzo', updatedAt: 0, nome: t ? Studio.etichetta(t.k) + ' · errori' : idM === 'mz-err-qc' ? 'Quiz creati · errori' : 'Simulazioni · errori', padre: 'mz-errori', ...(t ? { sub: t.k, micro: t.micro } : {}) } as Mazzo, true);
      const id = idErrore(idM, d.q, d.chiave);
      if (Stato.prendi<Carta>(id) && !Stato.prendi<Carta>(id)!.deleted) continue;
      const f = d.f || d.q, r = d.r || d.giusta + (d.spieg ? '\n\n' + d.spieg : ''), dom = d.qids && d.qids.length ? d.qids : d.qid ? [d.qid] : [];
      Stato.salva({ id, type: 'carta', updatedAt: 0, mazzo: idM, f, r, tipo: 'base', tag: d.tag || 'errore', gen: hash(f + '\n' + r),
        ...(d.concetto ? { concetto: d.concetto } : {}), origine: { domande: dom, scheda: d.schedaId } } as Carta, true);
      nuove.push(id);
    }
    if (nuove.length) Stato.notifica();
    return nuove;
  }
  /** M1 (23/12): flashcard, errore o lezione arrivati da un altro dispositivo dopo una correzione («C'è un errore?»): il testo giusto passa anche lì. */
  function corrette(l: Rec[]): void {
    const c = l.filter(r => !r.deleted && (r.type === 'carta' || r.type === 'domanda' || r.type === 'lezione')) as (Rec & { origine?: { domande?: string[] }; schedaId?: string })[]; if (!c.length) return;
    const lz = Stato.tutti<LezioneRec>('lezione').filter(z => !z.deleted && UnioneLz.lista<SchermataLezione>(z.schermate).some(s => UnioneLz.attive(s.corr).length) && c.some(r => r.id === z.id || r.schedaId && r.schedaId === z.voce || UnioneLz.arr(r.origine?.domande).some(q => String(q).startsWith(z.id + '-'))));
    if (lz.length) void caricaMotoreStudio().then(() => caricaChunk('correggi.js', () => typeof Correggi !== 'undefined')).then(() => { Correggi.tardi(lz); Stato.notifica(); }).catch(() => { /* senza rete: alla prossima unione o apertura */ });
  }
  return { diArgomento, idDi, riscritta, stessa, stessaRisposta, ancora, daCopie, viva, ricuci, corrette, daErrori, idErrore, mazzoErrori, mazzi, carte, figli, albero, carteDi, pulisciCloze, collega, riempi, aggiungi, nuovoMazzo, coda, conta, anteprima, valuta, mem, forza, voci, isCloze, hash };
})();

// ---------- Rendering di una faccia (Markdown minimale, completamenti, immagini da Drive) ----------
const immaginiDrive = new Map<string, string>();
/** N82: pedici e apici (07-pedici.ts, studio-verifica.js). Se il file non c'è ancora si chiede, e sistema ciò che è già a schermo; senza rete resta V_{A}. */
function formule(x: string): string {
  const chiedi = () => caricaChunk('studio-verifica.js', () => typeof Pedici !== 'undefined').then(() => Pedici.pagina(), () => 0);
  if (typeof Pedici !== 'undefined') return Pedici.html(x);
  if (/[_^]|pedice|subscript/.test(x)) void chiedi();
  return x.replace(/_\{([^}]*)\}/g, '<sub>$1</sub>').replace(/\^\{([^}]*)\}/g, '<sup>$1</sup>');
}
function htmlCarta(s: string, cloze: 'nascondi' | 'mostra' | 'no' = 'no'): string {
  // U-001: alt e src restano fuori da md() (che ne farebbe HTML, es. un link dentro l'alt) e rientrano solo con esc().
  const imgs: [string, string][] = [];
  let x = md(s.replace(/[\u0001\u0002]/g, '').replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (_t, alt: string, src: string) => '\u0001' + (imgs.push([src, alt]) - 1) + '\u0002'));
  if (cloze !== 'no') x = x.replace(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g, (_t, c) => cloze === 'nascondi' ? '<span class="cloze-buco">[ … ]</span>' : '<span class="cloze-vista">' + c + '</span>');
  x = formule(x);
  return x.replace(/\u0001(\d+)\u0002/g, (_t, n) => {
    if (!imgs[+n]) return '';
    const [src, alt] = imgs[+n];
    const sorg = src.startsWith('drive:') ? (immaginiDrive.get(src.slice(6)) || '') : /^https:\/\//.test(src) ? urlSicuro(src) : '';
    // R6 (U-127): un'immagine esterna non dice al suo server da quale pagina arriva la richiesta (niente Referer)
    return '<img class="carta-img" alt="' + esc(alt) + '"' + (src.startsWith('drive:') ? ' data-drive="' + esc(src.slice(6)) + '"' : '') + (sorg ? ' src="' + esc(sorg) + '"' : '') + (sorg && !src.startsWith('drive:') ? ' referrerpolicy="no-referrer" loading="lazy"' : '') + '>';
  });
}
/** Carica le immagini Drive mancanti dentro un elemento. */
function caricaImmagini(el: HTMLElement): void {
  el.querySelectorAll<HTMLImageElement>('img[data-drive]:not([src])').forEach(async img => {
    const id = img.dataset.drive!;
    try { if (!immaginiDrive.has(id)) immaginiDrive.set(id, URL.createObjectURL(await Drive.scaricaBlob(id))); img.src = immaginiDrive.get(id)!; } catch (_) { img.alt = '🖼 immagine non disponibile offline'; }
  });
}
/** 23/12: le carte nate dagli errori dei quiz hanno «risposta, riga vuota, spiegazione» in un testo solo. Qui si separano: conta la risposta, la spiegazione si apre a richiesta.
 *  Prima la risposta finiva fuori dalla carta, in «Scelta» le opzioni erano spiegazioni intere e in «Scrivi» la risposta giusta sembrava incompleta. */
function partiCarta(c: Carta): [string, string] {
  // solo testo scritto dall'app: carta intatta (impronta uguale) o, nelle carte vecchie, una spiegazione riconoscibile. Una risposta a paragrafi dello studente resta intera
  const x = c.tipo !== 'cloze' && c.mazzo?.startsWith('mz-err') ? /\n\s*\n\s*/.exec(c.r) : null, prima = x ? c.r.slice(0, x.index) : '', poi = x ? c.r.slice(x.index).trim() : '';
  if (!testoPiano(prima) || !(c.gen === Carte.hash(c.f + '\n' + c.r) || /^(?:Cosa chiede|Il concetto|Passaggio \d+|In sintesi):|^Perché «/.test(poi))) return [c.r, ''];
  return [prima, poi.replace(/^Cosa chiede: .*?(?=Il concetto: )/s, '').replace(/\s+(?=(?:Il concetto|Passaggio \d+|In sintesi): )/g, '\n\n')];
}
const buchiDi = (f: string) => (f.match(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g) || []).map(x => x.slice(2, -2));
const rispostaDi = (c: Carta, rev: boolean) => c.tipo === 'cloze' ? buchiDi(c.f).join(' · ') : rev ? c.f : partiCarta(c)[0];
const domandaDi = (c: Carta, rev: boolean) => c.tipo === 'cloze' ? htmlCarta(c.f, 'nascondi') : htmlCarta(rev ? partiCarta(c)[0] : c.f);
const testoPiano = (s: string) => s.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/[*_`#>]/g, '').replace(/\s+/g, ' ').trim();
const normRisp = (s: string) => norm(testoPiano(s)).replace(/[.;:!?]+$/, '').replace(/,/g, '.').replace(/\s+/g, ' ').trim();
/** «Scelta»: tre risposte sbagliate a caso, prima dallo stesso mazzo (stessa materia), poi dalle altre. 23/12: si ferma alla terza; preparava le risposte di tutte
 *  le carte a ogni carta (37 ms con 2.000, CPU 4×). */
function altreRisposte(c: Carta, rev: boolean, giusta: string): string[] {
  const out: string[] = [], viste = new Set([normRisp(giusta)]);
  for (const l of [() => Carte.voci([c.mazzo]), () => Carte.voci()]) for (const y of out.length < 3 ? mescolaU(l()) : []) {
    const r = y.c.id === c.id ? '' : rispostaDi(y.c, rev), n = r && normRisp(r); if (!n || viste.has(n)) continue;
    viste.add(n); if (out.push(r) === 3) break;
  }
  return out;
}

// ---------- Sessione di ripasso ----------
type VoceCarta = ReturnType<typeof Carte.coda>[number];
/** A130–A133: `opz` dal ripasso su misura (carte-ripasso.js): coda pronta, carte libere che non spostano le date, fine a tempo. */
/** `richiesta` (v0.82.1): ripasso chiesto a mano di carte appena nate dai propri errori o appunti, fuori dallo zero della modalità esame. */
/** Id fisso del mazzo di un piano AI o di un suo argomento («Prepara la giornata», 16/12): un solo calcolo per chi crea i mazzi e per chi li apre (G-4). */
const mazzoPiano = (pid: string, uid?: string): string => 'mz-pg-' + (pid + (uid ? '-' + uid : '')).replace(/[^a-z0-9-]/gi, '-').slice(-48);
/** Mazzi dei piani (21/12, brief approvato dall'utente il 20/12, via B). «Elimina il piano» di un piano AI chiede se eliminare anche
 *  i suoi mazzi (mazzoPiano: radice e figli per argomento); i mazzi di piani che non esistono più compaiono in Carte con «Tieni» ed
 *  «Elimina». Sempre lapidi (Stato.elimina) con «Annulla»; «Tieni» è un campo del mazzo, quindi vale anche sull'altro dispositivo. */
const MazziPiani = (() => {
  const pl = (n: number, a: string, b: string) => n + ' ' + (n === 1 ? a : b);
  /** Il mazzo radice del piano, se c'è, con gli id dell'albero e le carte. */
  function di(idMazzo: string): { m: Mazzo; ids: string[]; carte: Carta[] } | null {
    const m = Stato.prendi<Mazzo>(idMazzo); if (!m || m.deleted) return null;
    const ids = Carte.albero(m.id); return { m, ids, carte: Carte.carte().filter(c => ids.includes(c.mazzo)) };
  }
  const via = (x: { ids: string[]; carte: Carta[] }) => [...x.carte.map(c => c.id), ...x.ids];
  /** «Elimina il piano» di un piano AI (prima in 07-adattapiano.ts, al tetto del suo chunk). */
  async function eliminaPiano(p: { id: string; titolo: string }, dopo: () => void): Promise<void> {
    const x = di(mazzoPiano(p.id));
    const r = await chiedi('Eliminare «' + p.titolo + '»?', [{ testo: 'Elimina il piano', valore: 'si', pericolo: true },
      ...(x ? [{ testo: 'Elimina piano e ' + pl(x.ids.length, 'mazzo', 'mazzi') + ' (' + pl(x.carte.length, 'carta', 'carte') + ')', valore: 'tutto', pericolo: true }] : [])],
      'Le schede fatte e i punteggi restano: sparisce solo questo piano intelligente.' + (x ? '\n\nI suoi mazzi di flashcard restano, se non scegli di eliminarli: eliminandoli si perde anche lo storico dei ripassi delle carte.' : ''));
    if (r !== 'si' && r !== 'tutto') return;
    if (r === 'tutto' && x) eliminaConAnnulla(['pk-' + p.id, 'sce-' + p.id, ...via(x)], 'Piano e mazzi eliminati.', () => { dopo(); void CreaQuiz.proseguiPiani(); });   // «Annulla» rimette anche il piano e la sua coda di quiz riparte
    else { Stato.elimina('pk-' + p.id); Stato.elimina('sce-' + p.id); }   // con la sua scelta a mano (N93)
    dopo();
  }
  /** Mazzi radice di piani che non esistono più e che l'utente non ha tenuto. */
  function orfani(): Mazzo[] {
    const vivi = new Set(Stato.tutti<Rec & { contenuto?: { id?: string } }>('pacchetto', true).map(r => mazzoPiano(r.contenuto?.id || r.id.replace(/^pk-/, ''))));
    return Carte.mazzi().filter(m => m.id.startsWith('mz-pg-') && !m.padre && !m.tenuto && !vivi.has(m.id));
  }
  /** In Carte, sopra i mazzi: una riga per ogni mazzo orfano, con «Tieni» ed «Elimina». */
  function sezione(ridisegna: () => void): HTMLElement | null {
    const o = orfani(); if (!o.length) return null;
    return h('section.card', { 'data-mazzi-orfani': '' }, h('h2.card-titolo', null, 'Mazzi di piani eliminati'),
      ...o.map(m => { const x = di(m.id)!;
        return h('div.mazzo-orfano', null, h('p.piccolo', null, '«' + m.nome + '»: il piano non c’è più · ' + pl(x.carte.length, 'carta', 'carte') + '.'),
          h('div.bottoni', null,
            h('button.btn.neutro', { type: 'button', 'aria-label': 'Tieni ' + m.nome, onclick: () => { Stato.salva({ ...m, tenuto: true }); ridisegna(); } }, 'Tieni'),
            h('button.btn.pericolo', { type: 'button', 'aria-label': 'Elimina ' + m.nome, onclick: async () => {
              if (await chiedi('Eliminare «' + m.nome + '»?', [{ testo: 'Elimina mazzo e ' + pl(x.carte.length, 'carta', 'carte'), valore: 'si', pericolo: true }], 'Si perde anche lo storico dei ripassi delle carte. Potrai annullare per qualche secondo.') !== 'si') return;
              eliminaConAnnulla(via(x), 'Mazzo «' + m.nome + '» eliminato.', ridisegna); ridisegna(); } }, 'Elimina'))); }));
  }
  return { eliminaPiano, orfani, sezione };
})();
function avviaCarte(ids?: string[], titolo = 'Flashcard', opz: { coda?: VoceCarta[]; libere?: Set<VoceCarta>; fine?: number; richiesta?: boolean; /** a tempo scaduto si può andare avanti con le altre */ continua?: boolean } = {}): void {
  const coda = opz.coda || Carte.coda(ids, undefined, opz.richiesta);
  if (!coda.length) { avviso('Nessuna carta da ripassare oggi.'); return; }
  // F4 (fusione, intervento 11): «Auto» = il modo segue la memoria della carta: riconoscere (scelta) finché la stabilità FSRS è < 3 giorni,
  // girare fino a 10, scrivere oltre (dal riconoscimento alla produzione, più difficile e più utile quando la traccia c'è già). Predefinito: Gira.
  let modo = ((imp() as any).modoCarte as ModoCarte | 'auto') || 'gira', modoOra: ModoCarte = modo === 'auto' ? 'gira' : modo;
  const modoAuto = (x: VoceCarta): ModoCarte => { const m = Carte.mem(x), s = m && m.ultimo ? Carte.forza(m.s) : 0; return s < 3 ? 'scelta' : s < 10 ? 'gira' : 'scrivi'; };
  let i = 0, giuste = 0, fatte = 0, girata = false, t0 = Date.now(), ripetute = new Map<string, number>();
  rulli.delete('carte');   // un ripasso nuovo parte da 1 senza scorrere
  const v = visore('🃏 ' + titolo, () => { Ascolta.ferma(); disegna(); });
  // NB-3: «🔊 Ascolta» (stessa preferenza del quiz): la voce legge il fronte e, girata la carta, il retro
  let leggi = (): string[] => [];
  const sl = h('span.asc-host', { 'aria-hidden': 'true' });   // L2: lo spazio del tasto audio di Claude accanto al 🔊 (nell'artefatto)
  if (Ascolta.puo()) v.barra.append(Ascolta.tasto(h('button.chip.piccolo' + (Ascolta.on() ? '.on' : ''), { type: 'button', 'data-az': 'ascolta', 'aria-pressed': String(Ascolta.on()), 'aria-label': 'Ascolta', title: 'Leggi ad alta voce',
    onclick: (e: Event) => { const b = e.currentTarget as HTMLElement, on = Ascolta.cambia(); b.setAttribute('aria-pressed', String(on)); b.classList.toggle('on', on); if (on && claudeRuntime()) { b.after(sl); Ascolta.posto(sl); } else sl.remove(); Ascolta.dici(leggi); } }, '🔊')));
  if (Ascolta.on() && claudeRuntime()) { v.barra.append(sl); Ascolta.posto(sl); }
  const contatore = h('span.carte-contatore');
  const sceltaModo = h('div.segmenti.carte-modi', null, ([['auto', 'Auto'], ['gira', 'Gira'], ['scelta', 'Scelta'], ['scrivi', 'Scrivi']] as [ModoCarte | 'auto', string][]).map(([m, t]) =>
    h('button' + (m === modo ? '.attivo' : ''), { onclick: (e: Event) => { modo = m; const i2 = imp() as any; i2.modoCarte = m; Stato.salva(i2, true); sceltaModo.querySelectorAll('button').forEach(b => b.classList.toggle('attivo', b === e.target)); mostra(); } }, t)));
  v.barra.appendChild(contatore);
  const area = h('div.carte-area');
  // D3 (K-21): l'esito esce come evento, così chi decora (pilota) non legge classi, testi o trascinamenti
  const esito = (detail: object) => area.dispatchEvent(new CustomEvent('imc:esito', { detail }));
  v.corpo.classList.add('carte-corpo');   // 15/12 redesign: margini come la testata, la carta non tocca i bordi
  v.corpo.append(h('div.carte-testa', null, sceltaModo), area);

  // 24/12 (ok dell'utente): l'ultimo voto si annulla finché il ripasso è aperto; la carta torna girata, coi quattro voti pronti
  const NOMI = ['Di nuovo', 'Difficile', 'Bene', 'Facile'], piede = h('div'); v.corpo.append(piede);
  // 24/12 (D, N32): una carta non in scadenza prende un voto al giorno. Riaprendo lo stesso ripasso ogni «Bene» la allontanava ancora; un errore invece conta sempre
  const ferma = (x: VoceCarta, g: number) => { const m = Carte.mem(x), o = ymd(new Date()); return g > 1 && m?.ultimo === o && m.due > o; };
  let ferme = 0;
  const avanti = (g: number) => {
    const x = coda[i], era = [i, fatte, giuste, ferme], fila = coda.slice(), rip = ripetute.get(x.c.id) || 0, no = ferma(x, g); let voto: { annulla: () => void } | undefined; if (no) ferme++; esito({ g, gg: no ? 0 : Carte.anteprima(x)[g - 1] }); if (!no && !opz.libere?.has(x)) voto = Carte.valuta(x, g, Math.round((Date.now() - t0) / 1000), modoOra);
    fatte++; if (g >= 3) giuste++;
    if (g === 1) { const n = (ripetute.get(x.c.id) || 0) + 1; ripetute.set(x.c.id, n); if (n <= 2) coda.splice(Math.min(coda.length, i + 4), 0, x); }
    i++; mostra();
    svuota(piede); piede.append(h('button.btn-testo.carte-annulla', { type: 'button', onclick: () => { voto?.annulla(); esito({ annulla: true }); [i, fatte, giuste, ferme] = era; coda.splice(0, coda.length, ...fila); ripetute.set(x.c.id, rip); svuota(piede); mostra(true); } }, icona('ripeti', 16), 'Annulla «' + NOMI[g - 1] + '»'));
  };
  function mostra(rivoto = false): void {
    svuota(area); sceltaModo.hidden = false; girata = false; t0 = Date.now();
    const resto = !rivoto && opz.fine && Date.now() > opz.fine ? coda.splice(i) : [];
    svuota(contatore); contatore.append(rullo('carte', Math.min(i + 1, coda.length) + '/' + coda.length));   // 14/12 allineamento 3
    if (i >= coda.length) {
      sceltaModo.hidden = true;   // a fine sessione il modo non serve più
      area.append(h('div.carte-fine', null, h('div.carte-fine-num', null, giuste + '/' + fatte), h('div', null, 'carte ricordate al primo colpo o dopo il ripasso'),
        h('div.tenue.piccolo', null, 'Le sbagliate torneranno domani: la fatica di ricordare è ciò che le fissa.'),
        opz.libere?.size || ferme ? h('div.tenue.piccolo', null, 'Ripasso libero: le carte fuori scadenza non hanno spostato le date.') : null,
        h('div.bottoni', null, h('button.btn', { onclick: v.chiudi }, 'Fine'),
          opz.continua && resto.length ? h('button.btn.neutro', { onclick: () => { coda.push(...resto); opz.fine = 0; sceltaModo.hidden = false; mostra(); } }, 'Continua: ' + plurale(resto.length, 'carta', 'carte')) : null)));
      return;
    }
    const x = coda[i], c = x.c = Carte.viva(x.c), mz = Stato.prendi<Mazzo>(c.mazzo);
    const fronte = h('div.carta-faccia.fronte'), retro = h('div.carta-faccia.retro', { 'aria-hidden': 'true' });
    fronte.innerHTML = domandaDi(c, x.rev);
    const [secca, perche] = partiCarta(c), risp = h('div.carta-risposta', { innerHTML: c.tipo === 'cloze' ? htmlCarta(c.f, 'mostra') + (c.r ? '<hr>' + htmlCarta(c.r) : '') : htmlCarta(x.rev ? c.f : secca) });
    retro.append(risp); for (const f of [fronte, risp]) if ((f.textContent || '').length > 160) f.classList.add('lunga');
    if (perche) retro.append(h('details.carta-perche', { ontoggle: (e: Event) => { if ((e.target as HTMLDetailsElement).open) Ascolta.dici(() => [testoPiano(perche)]); } }, h('summary', null, 'Spiegazione'), h('div', { innerHTML: htmlCarta(perche) })));
    const carta = h('div.carta', { role: 'button', tabindex: '0', 'aria-label': 'Gira la carta' }, h('div.carta-interno', null, fronte, retro));
    const etich = h('div.tenue.piccolo.carta-mazzo', null, (mz ? mz.nome : '') + (c.ctx ? ' › ' + c.ctx : '') + (x.rev ? ' · inversa' : '') + (Carte.mem(x) ? '' : ' · nuova'));
    // U-163: carte nate da un appunto (mazzo mz-ap-<id>): un tocco riapre l'appunto d'origine, la sessione resta sotto
    const k = c.mazzo?.startsWith('mz-ap-') ? c.mazzo.slice(6) : '', ap = k ? Stato.prendi<Appunto>('ap-' + k) || Stato.prendi<Appunto>(k) : undefined;
    if (ap && !ap.deleted) etich.append(' · ', h('button.btn-testo.carta-appunto', { type: 'button', onclick: () => apriAppunto(ap) }, 'Apri l’appunto'));
    area.append(etich, carta);
    caricaImmagini(carta);
    const gira = () => {
      if (girata) return; girata = true; carta.classList.add('girata');
      carta.removeAttribute('role'); carta.removeAttribute('aria-label'); carta.tabIndex = -1; retro.removeAttribute('aria-hidden'); fronte.setAttribute('aria-hidden', 'true'); if (document.activeElement === document.body || area.contains(document.activeElement)) carta.focus({ preventScroll: true });
      leggi = () => [risp.textContent || '']; Ascolta.dici(leggi); };
    leggi = () => [fronte.textContent || '']; Ascolta.dici(leggi);
    const voti = () => {
      const iv = Carte.anteprima(x);
      const testoIv = (d: number) => d === 0 ? '<10 min' : d < 30 ? d + ' g' : d < 365 ? Math.round(d / 30) + ' mesi' : '1 anno+';
      return h('div.carte-voti', null, [1, 2, 3, 4].map(g => h('button.voto.voto-' + g, { onclick: () => avanti(g), 'aria-label': ferma(x, g) ? NOMI[g - 1] + ', non sposta la data' : undefined }, h('b', null, NOMI[g - 1]), h('small', null, ferma(x, g) ? '=' : testoIv(iv[g - 1])))));
    };
    const giustaS = rispostaDi(c, x.rev), base = rivoto ? 'gira' : modo === 'auto' ? modoAuto(x) : modo;
    const altreS = base === 'scelta' ? altreRisposte(c, x.rev, giustaS) : [];
    const modoQui: ModoCarte = base === 'scelta' && altreS.length < 2 ? 'gira' : base;   // poche carte simili: questa si gira
    modoOra = modoQui;   // 4a: nel log va il modo effettivo di questa carta
    if (modo === 'auto') etich.append(' · ' + modoQui);   // con Auto si vede quale modo tocca a questa carta
    if (modoQui === 'gira') {
      const sotto = h('div.carte-sotto', null, h('button.btn.carte-mostra', { onclick: () => { gira(); svuota(sotto); sotto.appendChild(voti()); } }, 'Mostra risposta'));
      carta.addEventListener('click', () => { if (!girata) { gira(); svuota(sotto); sotto.appendChild(voti()); } });
      carta.addEventListener('keydown', e => { if (e.target === carta && !girata && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); carta.click(); } });
      // scorri: destra = Bene, sinistra = Di nuovo (dopo aver girato); in diagonale si sta leggendo, non votando
      let x0 = 0, y0 = 0, dx = 0, dy = 0, z = 1;
      carta.addEventListener('pointerdown', e => { x0 = e.clientX; y0 = e.clientY; dx = dy = 0; z = zoomDi(carta); });
      carta.addEventListener('pointermove', e => { if (!girata || !x0) return; dx = e.clientX - x0; dy = e.clientY - y0; carta.style.transform = 'translateX(' + dx / z + 'px) rotate(' + dx / 25 + 'deg)'; carta.classList.toggle('verso-ok', dx > 60); carta.classList.toggle('verso-ko', dx < -60); });
      const rilascia = () => { if (!x0) return; x0 = 0; carta.style.transform = ''; carta.classList.remove('verso-ok', 'verso-ko'); if (girata && Math.abs(dx) > 90 && Math.abs(dx) > 2 * Math.abs(dy)) avanti(dx > 0 ? 3 : 1); };
      carta.addEventListener('pointerup', rilascia); carta.addEventListener('pointercancel', rilascia);
      area.appendChild(sotto); if (rivoto) carta.click();
    } else if (modoQui === 'scelta') {
      const giusta = giustaS, opz = mescolaU([...altreS, giusta]);
      const forme = ['▲', '◆', '●', '■'];
      const lista = h('div.carte-opzioni', null, opz.map((o, k) => h('button.opzione.op-' + k, { onclick: (e: Event) => {
        const ok = o === giusta; lista.querySelectorAll('button').forEach((b, q) => { (b as HTMLButtonElement).disabled = true; if (opz[q] === giusta) b.classList.add('giusta'); });
        if (!ok) (e.currentTarget as HTMLElement).classList.add('sbagliata');
        gira(); area.appendChild(h('div.bottoni', null, h('button.btn', { onclick: () => avanti(ok ? 3 : 1) }, ok ? '✓ Avanti' : '✗ Avanti (la rivedrai)')));
        esito({ ok });
      } }, h('span.forma', null, forme[k]), h('span', null, testoPiano(o)))));
      area.appendChild(lista);
    } else {
      const giusta = rispostaDi(c, x.rev);
      const campo = h('input.carte-campo', { type: 'text', placeholder: 'Scrivi la risposta…', autocomplete: 'off', autocapitalize: 'none', spellcheck: 'false' }) as HTMLInputElement;
      // 24/12: giudica lo stesso giudice dei completamenti. Prima bastava il 60% della chiave: «è reversibile» passava per «non è reversibile». Senza il pezzo, solo la risposta identica
      let P: typeof Problemi | undefined; const tasto = h('button.btn', { type: 'submit', disabled: true }, 'Verifica') as HTMLButtonElement, pronto = () => { tasto.disabled = false; };   // il tasto aspetta il giudice, al massimo 4 s: l'esito arriva col tocco, non dopo
      caricaProblemi().then(p => { P = p; }).then(pronto, pronto); setTimeout(pronto, 4000);
      const verifica = () => {
        if (girata) return;
        const buchi = c.tipo === 'cloze' ? buchiDi(c.f) : [giusta];
        // ogni buco ha la sua domanda: gli altri buchi si leggono pieni, così l'unità è quella che segue il suo
        const vale = (v: string, i: number) => { let k = 0; return GiudizioQuiz.giudica(v, { a: [buchi[i].replace(/!\[[^\]]*\]\([^)]*\)|\*\*|__|`/g, '')], q: x.rev ? '' : c.f.replace(/\{\{((?:[^{}]|\{[^{}]*\})+)\}\}/g, (_t, y) => k++ === i ? '……' : y) }, P) === true; };
        // più buchi: tanti pezzi quanti i buchi, nel loro ordine, divisi da · , ; spazio, «e» o «and». Un buco può contenerli già («Na e K», «2,5»): si provano tutti i tagli, ne basta uno giusto
        const tutti = (v: string, i: number): boolean => i === buchi.length - 1 ? vale(v, i) : [...v.matchAll(/\s*[·,;]\s*|\s+/g)].some(m => vale(v.slice(0, m.index), i) && [/^/, /^(e|ed|and|&)\s+/i].some(e => { const r = v.slice(m.index! + m[0].length); return e.test(r) && tutti(r.replace(e, ''), i + 1); }));
        const ok = P && typeof GiudizioQuiz !== 'undefined' ? tutti(campo.value.trim(), 0) : normRisp(campo.value) === normRisp(giusta);
        gira(); campo.disabled = true; campo.classList.add(ok ? 'giusta' : 'sbagliata');
        area.appendChild(h('div.bottoni', null,
          h('button.btn', { onclick: () => avanti(ok ? 3 : 1) }, ok ? '✓ Avanti' : '✗ Avanti'),
          ok ? null : h('button.btn.neutro', { onclick: () => avanti(3) }, 'Era giusta')));
        esito({ ok });
      };
      const form = h('form.carte-scrivi', { onsubmit: (e: Event) => { e.preventDefault(); if (!tasto.disabled) verifica(); } }, campo, tasto);
      area.appendChild(form); setTimeout(() => campo.focus(), 50);
    }
  }
  mostra();
}

// ---------- Viste ----------
/** `prima` = da fare al primo salvataggio (il mazzo che nasce con la carta). */
function editorCarta(idMazzo: string, c?: Carta, prima?: () => void): void {
  const era = c && baseDi(c), f = h('textarea.campo', { rows: 3, placeholder: 'Fronte (domanda). Completamento: scrivi {{parola}} per nasconderla.' }, c ? c.f : '') as HTMLTextAreaElement;
  const r = h('textarea.campo', { rows: 3, placeholder: 'Retro (risposta). Immagini: ![](https://…)' }, c ? c.r : '') as HTMLTextAreaElement;
  const inv = h('input', { type: 'checkbox', checked: !!(c && c.inversa) }) as HTMLInputElement;
  const fg = foglio({ titolo: c ? 'Modifica carta' : 'Nuova carta', corpo: h('div.modulo', null, f, r,
    h('label.widget-riga', null, h('span.nome', null, 'Crea anche la carta inversa', h('div.tenue.piccolo', null, 'Studi anche dal retro al fronte (utile per termini e definizioni).')), h('span.interruttore', null, inv, h('span')))),
    elimina: c ? () => { fg.chiudi(); eliminaConAnnulla([c.id], 'Carta eliminata.'); } : undefined,
    salva: () => {
      if (!f.value.trim()) return;
      if (c) return salvaCampi(era!, { ...era!, f: f.value.trim(), r: r.value.trim(), tipo: Carte.isCloze(f.value) ? 'cloze' : 'base', inversa: inv.checked || undefined }, 'flashcard', x => testoPiano(x.f).slice(0, 60), x => editorCarta(idMazzo, x));
      prima?.(); const v = Stato.ver, [nc] = Carte.aggiungi(idMazzo, [{ f: f.value.trim(), r: r.value.trim() }]);
      if (Stato.ver === v) avviso('Questa carta c’è già nel mazzo.');
      if (inv.checked && !nc.inversa) { nc.inversa = true; Stato.salva(nc); }
      setTimeout(() => editorCarta(idMazzo), 50);   // pronta la prossima (creare deve essere veloce)
    } });
}

/** Il mazzo di un'unità sotto quello del suo piano: id fissi, creati solo se mancano (coda dei quiz, «Flashcard» della voce in Studio). */
function creaMazzoPiano(pid: string, uid: string, titolo: string): string {
  const pa = mazzoPiano(pid), id = mazzoPiano(pid, uid), vivo = (k: string) => { const m = Stato.prendi<Mazzo>(k); return !!m && !m.deleted; };
  if (!vivo(pa)) Carte.nuovoMazzo(Studio.pkPiani().find(x => x.id === pid)?.titolo || 'Piano', undefined, { id: pa });
  if (!vivo(id)) Carte.nuovoMazzo(titolo, pa, { id });
  return id;
}

/** 24/12: importare un mazzo e il suo menu «⋯» stanno in 07-importacarte.ts (studio-verifica.js): si usano di rado, app.js li portava a ogni avvio. */
const conImporta = (fai: () => void) => void caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined').then(fai, (e: Error) => avviso('Non disponibile: ' + e.message));
const importaCarte = (padre?: string) => conImporta(() => ImportaCarte.apri(padre)), opzioniMazzo = (m: Mazzo) => conImporta(() => ImportaCarte.opzioni(m));

function vistaCarte(): HTMLElement {
  const aperto = UI.mazzoAperto;
  if (aperto && Stato.prendi<Mazzo>(aperto)) return vistaMazzo(Stato.prendi<Mazzo>(aperto)!);
  const tot = Carte.conta(), radici = Carte.mazzi().filter(m => !m.padre || !Stato.prendi(m.padre));
  const riga = (m: Mazzo, liv: number): HTMLElement[] => {
    const n = Carte.conta([m.id]);
    return [h('div.voce-lista.mazzo-riga', { style: { paddingLeft: (8 + liv * 16) + 'px' } },
      h('button.voce-corpo', { onclick: () => { UI.mazzoAperto = m.id; disegna(); } },
        h('span.voce-titolo', null, (liv ? '└ ' : '') + m.nome, m.sub ? h('span.chip-mini', null, Studio.etichetta(m.sub) + (m.micro ? ' ' + m.micro : '')) : null),
        h('span.voce-sotto', null, h('b.c-nuove', null, n.nuove + ' nuove'), ' · ', h('b.c-rip', null, n.ripasso + ' da ripassare'), ' · ' + n.totale + ' carte', m.fonte ? ' · ☁︎ Drive' : '')),
      h('button.icona-btn', { 'aria-label': 'Opzioni', onclick: () => opzioniMazzo(m) }, '⋯'))].concat(...Carte.figli(m.id).map(f => riga(f, liv + 1)));
  };
  const nuovoMazzo = async () => { const n = await chiedi('Nome del mazzo', [{ testo: 'Crea', valore: '' }], 'Es. «2.2.4 Calore latente» per collegarlo allo step.', ''); if (n) { const m = Carte.nuovoMazzo(n); disegna(); editorCarta(m.id); } };
  return h('div', { style: { display: 'flex', flexDirection: 'column', gap: '10px' } },
    MazziPiani.sezione(disegna),   // 21/12: mazzi di piani eliminati, «Tieni» o «Elimina»
    [...Stato.rec.values()].some(r => { const c = r as Carta; return c.type === 'carta' && c.deleted && c.f && !c.verso && !c.esito; }) ? rigaDa(caricaChunk('studio-verifica.js', () => typeof ImportaCarte !== 'undefined').then(() => ImportaCarte.rigaTolte())) : null,
    h('section.card', null,
      // U-101 (09/12): niente pulsante pieno disattivato. Senza mazzi l'azione piena è «＋ Nuovo mazzo»; senza carte per oggi una riga che lo dice
      tot.nuove + tot.ripasso ? h('button.btn.studia-ora', { onclick: () => avviaCarte(undefined, 'Tutti i mazzi') }, icona('play', 18), 'Ripassa ' + (tot.nuove + tot.ripasso) + ' carte')
        : radici.length ? h('p.voce-titolo.carte-niente', null, icona('spunta', 18), 'Nessuna carta per oggi') : h('button.btn.studia-ora', { onclick: nuovoMazzo }, icona('piu', 18), 'Nuovo mazzo'),
      h('div.tenue.piccolo', { style: { marginTop: '6px' } }, tot.ripasso + ' da ripassare + ' + tot.nuove + ' nuove · al massimo ' + ((imp() as any).carteNuove || 20) + ' nuove al giorno, alternando i mazzi'),
      // 19/12 (unslop di Ripassa): due azioni su una riga a 360 px; «Nuovo mazzo» sta accanto ai mazzi
      h('div.bottoni.carte-azioni', null, h('button.btn.neutro', { onclick: () => importaCarte() }, icona('carica', 16), 'Importa'),
        h('button.btn.neutro', { 'aria-label': 'Ripasso su misura', onclick: () => caricaChunk('carte-ripasso.js', () => typeof RipassoCarte !== 'undefined').then(() => RipassoCarte.apri(), (e: Error) => avviso('Ripasso su misura non disponibile: ' + e.message)) }, icona('bersaglio', 16), 'Su misura'))),
    h('section.card', null, h('div.card-testa', null, h('h2.card-titolo', null, 'Mazzi'),
        radici.length ? h('button.btn-testo', { onclick: nuovoMazzo }, icona('piu', 16), 'Nuovo mazzo') : null),
      radici.length ? radici.flatMap(m => riga(m, 0)) : vuoto('Creane uno con «＋ Nuovo mazzo» o importa da Drive (file o cartelle), da Anki o da Quizlet.', 'Nessun mazzo')),
    Carte.carte().length ? rigaDa(caricaChunk('taratura.js', () => typeof Taratura !== 'undefined').then(() => Taratura.riga())) : null);
}
/** Il posto di una riga che sta in un altro file: si riempie da solo quando arriva; senza rete non c'è niente da dire. */
function rigaDa(arriva: Promise<HTMLElement | null>): HTMLElement {
  const p = h('div', { hidden: true }); void arriva.then(r => { if (r && p.isConnected) p.replaceWith(r); }, () => undefined); return p;
}

function vistaMazzo(m: Mazzo): HTMLElement {
  const n = Carte.conta([m.id]), cc = Carte.carteDi(m.id);
  const titolo = () => h('section.card', null, h('h2.card-titolo', null, cc.length + ' carte'));
  return h('div', { style: { display: 'flex', flexDirection: 'column', gap: '10px' } },
    h('button.btn-testo', { style: { alignSelf: 'flex-start' }, onclick: () => { UI.mazzoAperto = !studioNuovo() && m.padre && Stato.prendi(m.padre) ? m.padre : undefined; disegna(); } }, studioNuovo() ? '‹ Materiali' : '‹ Mazzi'),
    h('section.card', null, h('h2.card-titolo', null, m.nome),
      m.sub ? h('div.tenue.piccolo', null, 'Collegato a ' + Studio.etichetta(m.sub) + (m.micro ? ' · microstep ' + m.micro : '') + ': compare nei ripassi e in «Studia ora».') : null,
      h('button.btn.studia-ora', { disabled: !(n.nuove + n.ripasso), onclick: () => avviaCarte([m.id], m.nome) }, n.nuove + n.ripasso ? '▶ Ripassa ' + (n.nuove + n.ripasso) + ' carte' : '✓ Niente per oggi'),
      h('div.bottoni', null, h('button.btn.neutro', { onclick: () => editorCarta(m.id) }, '＋ Carta'), h('button.btn.neutro', { onclick: () => importaCarte(m.id) }, '⤓ Importa qui'), h('button.btn.neutro', { 'data-mazzo-altro': '', onclick: () => opzioniMazzo(m) }, '⋯ Altro'))),
    // K-10 (09/12): prima «… e altre N» senza modo di vederle. Allineamento P1-9 (19/12): aBlocchi da 200, sul posto senza ridisegno
    cc.length ? aBlocchi('mazzo', m.id, [{ voci: cc, sezione: () => { const s = titolo(); return [s, s]; } }], c => { const me = Carte.mem({ c, rev: false }); return h('button.voce-lista', { onclick: () => editorCarta(c.mazzo, c) },
        h('span.voce-corpo', null, h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, testoPiano(c.f.replace(/\{\{([^}]+)\}\}/g, '[$1]')).slice(0, 120)),
          h('span.voce-sotto', null, testoPiano(c.r).slice(0, 90) || (c.tipo === 'cloze' ? 'completamento' : ''), me ? ' · 🧠 ' + Fsrs.parola(Ripassi.recuperabilita(Math.max(0, Math.round((inizioGiorno(new Date()).getTime() - inizioGiorno(daDt(me.ultimo!)).getTime()) / 86400000)), Carte.forza(me.s))) : ' · nuova'))); }, { passo: 200, femm: true })
      : titolo());
}

/** Nel sotto-step: carte collegate. */
function rigaCarte(k: string): HTMLElement | null {
  const mz = Carte.mazzi().filter(m => m.sub === k);
  if (!mz.length) return h('div.bottoni', null, h('button.btn.neutro', { onclick: () => {
    const t = Studio.trovaSotto(k); const m = Carte.nuovoMazzo(Studio.etichetta(k) + (t ? ' · ' + t.sub.titolo : ''), undefined, { sub: k }); disegna(); editorCarta(m.id);
  } }, '🃏 Crea flashcard per ' + Studio.etichetta(k)));
  const n = Carte.conta(mz.map(m => m.id));
  return h('div.bottoni', null, h('button.btn.neutro', { onclick: () => avviaCarte(mz.map(m => m.id), Studio.etichetta(k)) }, '🃏 Flashcard di ' + Studio.etichetta(k) + ' (' + (n.nuove + n.ripasso) + ' oggi / ' + n.totale + ')'));
}

