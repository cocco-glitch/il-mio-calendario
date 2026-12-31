// =====================================================================
// 07-lezione.ts — «A lezione con Wind», blocco L0 (15/12; scheda docs/scouting/2026-12-15-lezione-con-wind.md, voce 114).
// Chunk lezione.js, caricato al primo uso con caricaChunk: in app.js non c'è nulla.
// Una lezione = una fonte (fileId) e un intervallo di pagine, una schermata per concetto. Record `lezione` sullo schema di
// `spiegazione` (07-spiegazioni.ts): si sincronizza su Drive con gli altri dati e resta leggibile offline. Un solo record per le
// stesse pagine (id dall'impronta di fonte + pagine): rifare la lezione la riprende, non la duplica.
// Modello per compito (decisione D4): spiegazione, domande e chat `default`; riparazione dopo gli errori `complex`;
// in Manuale vale la scelta del motore. Il modello che ha risposto si conserva e si mostra (modelApplied, altrimenti il livello).
// =====================================================================
type LivelloLezione = 'breve' | 'media' | 'dettagliata';   // i tre di Spiega
type CompitoLezione = 'spiega' | 'domande' | 'opzioni' | 'ripara' | 'chat';
type LivelloAI = 'quick' | 'default' | 'complex';
/** L2: a scelta (opts, giusta = testo dell'opzione) o «perché…?» libera (giusta = risposta attesa dal libro). esiti: 1 giusta, 0 sbagliata;
 *  inviati = esiti già passati a Cattura.salva; scelta/risposta/giudizio = l'ultima risposta, per ridisegnarla. */
interface DomandaLezione { q: string; opts?: string[]; giusta: string; perche?: boolean; spieg?: string; esiti?: number[]; inviati?: number; scelta?: string; risposta?: string; giudizio?: string;
  /** L3: variante nata da una riparazione (non ne apre un'altra); ripara/rmod = rispiegazione di Wind dopo l'errore e modello. */ variante?: boolean; ripara?: string; rmod?: string;
  /** Risposte tolte con «Annulla» in «Ripresi dai tuoi errori» (UnioneLz.domanda). */ annulli?: number;
  /** N89: di un'altra generazione della lezione, tenuta perché ci si è risposto (UnioneLz.nate). */ tenuta?: number;
  /** L4-a: la giusta si riconosce dalla lunghezza anche dopo le riparazioni → si risponde, ma non va in Cattura.salva. */ nonConta?: boolean;
  /** N79: la frase della spiegazione che dà la risposta ('' = retta dalle parole). Assente = domanda di prima del 31/12. */ prova?: string }
/** M1 (23/12): una correzione accettata dallo studente: frase `da` → `a` nei testi, oppure domanda `d` → `n`. `t` = quando, `p` = pagina che la prova. */
type DomCor = { q: string; giusta: string; opts?: string[]; spieg?: string };
interface CorrLezione { t: number; p?: string; da?: string; a?: string; d?: DomCor; n?: DomCor;
  /** Annullo: `via` = `t` delle correzioni annullate, coi testi e le domande com'erano prima. */ via?: number; testi?: string[]; dom?: DomandaLezione[] }
interface SchermataLezione { corr?: CorrLezione[]; concetto: string; pagine: number[]; testo: string; livello: LivelloLezione; domande: DomandaLezione[]; modello?: string;
  /** N79: domande nate in un concetto prima ma che riguardano questo: entrano quando la sua spiegazione le regge. */ attesa?: DomandaLezione[];
  /** 23/12: quando è stata vista l'ultima volta (ms; 0 = mai; assente = lezione di prima, partiViste in 07-extra.ts). */ vista?: number;
  /** 22/12 notte: pagine citate nei richiami, fuori dalla lezione ma controllate sul libro (linguetta normale, non «?»). */ ric?: string[];
  /** L1: le spiegazioni già scritte negli altri livelli (si torna a un livello senza nuova chiamata). */
  altri?: Partial<Record<LivelloLezione, { testo: string; modello?: string }>> }
interface LezioneRec extends Rec {
  type: 'lezione'; v: 1; fileId: string; pagine: number[]; titolo: string; materia?: string; voce?: string;
  /** R4 (16/12): chiave della voce del piano intelligente da cui è stata aperta (minuti nel ritmo; niente padronanza, D3a). */ piano?: string;
  livello: LivelloLezione; schermate: SchermataLezione[]; pos: number; modello?: string;
  /** 23/12 (inFila): file → pagine prima di lui quando la lezione è nata. Senza = i numeri di prima. */ fila?: Record<string, number>;
}

const Lezione = (() => {
  const LIVELLI: LivelloLezione[] = ['breve', 'media', 'dettagliata'];
  const str = (x: unknown) => (typeof x === 'string' ? x : '');
  const liv = (x: unknown): LivelloLezione => (LIVELLI.includes(x as LivelloLezione) ? x as LivelloLezione : 'media');
  /** Pagine come numeri interi positivi, ordinate e senza doppioni. */
  const pagine = (x: unknown): number[] => Array.from(new Set((Array.isArray(x) ? x : []).map(Number)
    .filter(n => Number.isInteger(n) && n > 0))).sort((a, b) => a - b);
  const idDi = (fileId: string, p: unknown) => 'lz-' + impronta(fileId + '|' + pagine(p).join(','));

  type Grezzo = { [k: string]: unknown };
  const ogg = (x: unknown): Grezzo | null => (x && typeof x === 'object' && !Array.isArray(x) ? x as Grezzo : null);
  const lista = (x: unknown): unknown[] => (Array.isArray(x) ? x : []);
  function schermata(x: unknown): SchermataLezione | null {
    const s = ogg(x); if (!s) return null;
    const d = lista(s.domande).map(ogg).filter(q => q && typeof q.q === 'string')
      .map(q => ({ ...q, giusta: str(q!.giusta), opts: q!.opts ? lista(q!.opts).map(str) : undefined, esiti: lista(q!.esiti).filter(e => e === 0 || e === 1) }) as DomandaLezione);
    return { ...s, concetto: str(s.concetto), pagine: pagine(s.pagine), testo: str(s.testo), livello: liv(s.livello), domande: d };
  }
  /** Record letto da IndexedDB o da Drive → forma attuale (schema retrocompatibile); un altro tipo → null. */
  function pulisci(x: unknown): LezioneRec | null {
    const r = ogg(x); if (!r || r.type !== 'lezione' || typeof r.id !== 'string') return null;
    const sch = lista(r.schermate).map(schermata).filter(Boolean) as SchermataLezione[], p = Number(r.pos);
    const pos = Number.isInteger(p) && p >= 0 && p < sch.length ? p : 0;
    return { ...r, id: r.id, type: 'lezione', updatedAt: Number(r.updatedAt) || 0, v: 1, fileId: str(r.fileId), pagine: pagine(r.pagine), titolo: str(r.titolo), livello: liv(r.livello), schermate: sch, pos };
  }
  const prendi = (id: string) => pulisci(Stato.prendi(id));
  const tutte = () => Stato.tutti<LezioneRec>('lezione').map(pulisci).filter(Boolean)
    .sort((a, b) => b!.updatedAt - a!.updatedAt) as LezioneRec[];
  /** 25/12: `l` è la copia aperta: se la sync ha cambiato il record, ciò che è arrivato entra anche lì. */
  const accogli = (l: LezioneRec) => { if (Stato.prendi(l.id) !== l) UnioneLz.accogli(l, prendi(l.id)); };
  const salva = (l: LezioneRec) => { if (Stato.esiste(l.id) && !Stato.prendi(l.id)) { avviso('Questa lezione non c’è più: è stata eliminata da un altro dispositivo.'); return Promise.resolve(); } accogli(l); return Stato.salva(l); };
  const libro = (lz: LezioneRec) => { const l = Stato.prendi<LibroRec>(lz.fileId); return l && inFila(l, lz.fila || {}); };
  /** Lezione per fonte e pagine: quella esistente se c'è (`id` = quella, qualunque numero abbiano oggi le sue pagine), altrimenti nuova e salvata.
   *  Con più PDF, o se l'id dei numeri è già di un'altra, l'id viene da file e pagina nel file: uguale su ogni dispositivo, diverso per lezioni diverse. */
  function nuova(f: { id?: string; fileId: string; pagine: number[]; titolo?: string; materia?: string; voce?: string; piano?: string; livello?: LivelloLezione }): LezioneRec {
    const lib = Stato.prendi<LibroRec>(f.fileId), x = lib && inFila(lib), z = f.id || (lib ? lezioneSu(lib, pagine(f.pagine), f.voce)?.id : idDi(f.fileId, f.pagine)), c = z ? prendi(z) : null;
    if (c) { if (f.piano && c.piano !== f.piano) { c.piano = f.piano; void salva(c); } return c; }
    let id = idDi(f.fileId, f.pagine);
    if (x && (x !== lib || prendi(id))) id = 'lz-' + impronta(f.fileId + '|' + pagine(f.pagine).map(n => { const y = pdfDiPagina(x, n); return (y ? y.f.nome : '') + '|' + (n - (y ? y.base : 0)); }).join());
    while (prendi(id)) id += 'b';   // mai sopra un'altra lezione
    const l = pulisci({ id, type: 'lezione', updatedAt: 0, fileId: f.fileId, pagine: f.pagine, titolo: f.titolo, livello: f.livello, schermate: [], pos: 0 })!;
    if (x) l.fila = Object.fromEntries(x.pdf.map(p => [p.nome, (p.segmentoDa || 1) - 1]));
    if (f.materia) l.materia = f.materia;
    if (f.voce) l.voce = f.voce;
    if (f.piano) l.piano = f.piano;
    void Stato.salva(l); return l;
  }

  /** D4: in Automatica il livello va col compito (`complex` solo per riparare dopo un errore); in Manuale vale la scelta «Genera»
   *  del motore (Altro › Studio e AI), l'unico selettore del modello: nessuna forzatura a parte. Nella PWA conta il modello scelto. */
  function livelloAI(c: CompitoLezione): LivelloAI {
    const s = typeof Artefatto !== 'undefined' ? Artefatto.scelte() : null;
    return s && s.modo === 'manuale' ? s.genera : c === 'ripara' ? 'complex' : c === 'opzioni' ? 'quick' : 'default';
  }
  /** Una chiamata al gateway unico (IA): nell'artefatto `sample` col livello del compito, nella PWA il modello scelto. */
  async function chiedi(c: CompitoLezione, msgs: { role: string; content: unknown }[], onText?: (t: string) => void): Promise<{ testo: string; modello: string }> {
    const r = await IA.testo(msgs, 'genera', { livello: livelloAI(c), tronca: false, onText: onText && (x => { if (!/^Thinking\.*$/.test(x.text)) onText(x.text); }) });
    return { testo: String(r.testo || '').trim(), modello: String(r.modello || '') };
  }

  // ---------- L1: schermate dalle pagine ----------
  type PagLz = PaginaTestoIdx & { s: string };   // n = pagina PDF assoluta del libro, s = pagina stampata (l'etichetta delle citazioni)
  const NOMI: Record<LivelloLezione, string> = { breve: 'Semplice', media: 'Medio', dettagliata: 'Dettagliato' };
  const CIT = /\[(pp?)\.\s*([0-9ivxlcdm]+)(?:\s*[-–]\s*([0-9ivxlcdm]+))?\]/gi;
  /** 153: il corsivo e il grassetto di Claude (*parola*, **parola**) diventano corsivo, mai asterischi a vista. */
  const fo = (x: string) => typeof Pedici !== 'undefined' ? Pedici.nodi(x) : x;   // N82: pedici e apici veri a schermo, stesso testo per chi lo legge dalla pagina
  const em = (s: string) => s.split(/\*{1,2}([^*\n]+?)\*{1,2}/).map((x, i) => i % 2 ? h('em', null, fo(x)) : fo(x));
  const pagineTesto = (t: PagLz[], max: number) => t.map(p => '[p. ' + p.s + ']\n' + p.testo.replace(/\s+/g, ' ').trim().slice(0, max)).join('\n\n');
  /** testo-wind.js usa il motore di Studio: arriva sempre dopo. Basta per leggere una lezione già scritta. */
  const conTW = () => caricaMotoreStudio().then(() => caricaChunk('testo-wind.js', () => typeof TestoWind !== 'undefined'));
  /** Ogni chiamata di Wind passa di qui: senza i controlli sui numeri (Numeri, ospite di studio-verifica.js) non parte, così niente passa per controllato. Se un file non è arrivato, riprova. */
  const conTesto = () => Promise.all([caricaChunk('studio-verifica.js', () => typeof Numeri !== 'undefined'), conTW()]);
  const paragrafi = (t: string) => t.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
  const etichetta = (l: LibroRec, n: number) => String((l.mappa && l.mappa.tratti.length ? MappaPagine.aStampata(l.mappa, n) : null) ?? n);

  /** Citazioni [p. N] / [pp. N-M] controllate a 0 token: la pagina c'è tra quelle della lezione? Paragrafi senza pagina contati
   *  (non il «Qui lascio fuori» del livello semplice né «Ti serve sapere», che per natura non citano; i «Paragone» contati a parte, `pa`;
   *  «parag» e non «paragone» per 2 B: lezione.js è a 1 B dal tetto; un raro paragrafo «Paragrafo…» senza pagina finirebbe tra i Paragoni). */
  function citazioni(testo: string, etichette: string[]): { totali: number; trovate: number; dubbie: string[]; senza: number; pa: number } {
    const ok = new Set(etichette.map(e => e.toLowerCase())), dubbie: string[] = [];
    let totali = 0, trovate = 0, senza = 0, pa = 0;
    for (const par of paragrafi(testo)) {
      const m = Array.from(par.matchAll(CIT));
      if (!m.length) { if (/^\W*parag/i.test(par)) pa++; else if (!/^\W*(qui lascio fuori|ti serve sapere)/i.test(par)) senza++; continue; }
      for (const x of m) { totali++; if (ok.has(x[2].toLowerCase()) && (!x[3] || ok.has(x[3].toLowerCase()))) trovate++; else dubbie.push(x[2]); }
    }
    return { totali, trovate, dubbie, senza, pa };
  }
  /** 7 (L6): le parole citate stanno sulla pagina? Per ogni [p. N] le parole chiave del testo che la precede (MappaPagine.parole,
   *  la regola dei quiz) che compaiono in qualche pagina della lezione (le altre non distinguono una pagina: frasi di contorno, parole
   *  di un'altra lingua), cercate con MappaPagine.verifica sulla pagina citata e su quelle accanto. Meno di 3 (spiegazione in un'altra
   *  lingua): contano i termini originali tra parentesi; senza: ❓, non si giudica. Esito per citazione, nell'ordine del testo; `a` = pagina giusta se è quella accanto (↔). */
  function controllo(testo: string, t: PagLz[]): { esito: VerificaPagina['esito']; a?: string }[] {
    const m: MappaPag = { fonte: 'mano', affidabilita: 'esatta', tratti: t.map(p => ({ pdfDa: p.n, pdfA: p.n, stampDa: p.s })) },
      tutto = t.map(p => p.testo).join(' ').toLowerCase(), voci = (x: string) => MappaPagine.parole(x, 99).filter(w => tutto.includes(w)), da = new Map(t.map(p => [p.s.toLowerCase(), p.n])), out: { esito: VerificaPagina['esito']; a?: string }[] = [];
    for (const par of paragrafi(testo)) {
      let prima = 0;
      for (const x of Array.from(par.matchAll(CIT))) {
        const pezzo = par.slice(prima, x.index), n = da.get(x[2].toLowerCase()), f = n && x[3] ? da.get(x[3].toLowerCase()) : n;
        prima = (x.index || 0) + x[0].length;
        let pv = voci(pezzo);
        if (pv.length < 3) pv = voci((pezzo.match(/\(([^)]+)\)/g) || []).join(' '));
        // [pp. N-M]: le pagine dell'intervallo contano come una
        const v = n ? MappaPagine.verifica(m, 'p. ' + x[2], k => t.filter(p => p.n === k || k === n && p.n > n && p.n <= f!).map(p => p.testo).join(' '), pv) : { esito: '❓' as const, pagina: null };
        out.push(v.esito === '↔' ? { esito: v.esito, a: String(v.pagina) } : { esito: v.esito });
      }
    }
    return out;
  }
  /** Concetti dell'unità → pagine con IndicePagine (BM25, 0 token): fino a 3 pagine per concetto con almeno 1/5 del punteggio migliore
   *  (la pagina che tratta il concetto con meno parole della domanda resta dentro; le citazioni di passaggio no), nell'ordine del libro. */
  function dividi(pag: PaginaTestoIdx[], concetti: string[]): { concetto: string; pagine: number[] }[] {
    const ind = IndicePagine.costruisci('lezione', pag, { radice: Locale.radice, espandi: Locale.espandi }), tutte = pag.map(p => p.n);
    return concetti.slice(0, 8).map(c => {
      const r = IndicePagine.copertura(ind, [c]).riscontri.filter(x => x.punteggio > 0).sort((a, b) => b.punteggio - a.punteggio), top = r.length ? r[0].punteggio : 0;
      const p = r.filter(x => x.punteggio >= top / 5).slice(0, 3).map(x => x.n).sort((a, b) => a - b);
      return { concetto: c, pagine: p.length ? p : tutte };
    }).sort((a, b) => a.pagine[0] - b.pagine[0]);
  }
  /** Senza concetti dell'unità: una chiamata sola (JSON) divide le pagine; le pagine che Claude inventa si scartano. */
  /** 22 (banco R2: sui libri densi «troppo accorpata» 8/8 col tetto fisso 2-8): quanti concetti dipende dal testo, ~1 ogni 500 parole
   *  o ogni 2,5 pagine (slide e dispense dicono molto in poche parole), tra 2 e 16. Regola sulla quantità di testo, non sul libro. */
  const quanti = (t: PagLz[]) => {
    const n = Math.max(t.length / 2.5, t.reduce((a, p) => a + p.testo.split(/\s+/).filter(Boolean).length, 0) / 500), z = Math.min(16, Math.max(3, Math.ceil(n * 1.2))), a = Math.min(z, Math.max(2, Math.round(n * .8)));
    return a === z ? String(a) : a + '-' + z;
  };
  async function dividiAI(t: PagLz[]): Promise<{ concetto: string; pagine: number[] }[]> {
    const da = new Map(t.map(p => [p.s.toLowerCase(), p.n])), max = Math.max(800, Math.min(5000, Math.floor(100000 / t.length)));   // 22: le pagine dense non si tagliano a 3.000 battute
    const r = await IA.chiedi([{ role: 'user', content: 'Dividi queste pagine in ' + quanti(t) + ' concetti da spiegare uno per schermata, nell\'ordine in cui il libro li tratta. '
      + 'Per ogni concetto: un titolo breve nella lingua delle pagine e le pagine che lo trattano, con le etichette tra [p. …]. '
      + 'Solo JSON: {"concetti":[{"titolo":"…","pagine":["…"]}]}\n\n' + pagineTesto(t, max) }], 'genera', { livello: livelloAI('spiega'), tronca: false });
    const out = lista(ogg(r.j)?.concetti).map(ogg).filter(c => c && str(c.titolo).trim()).slice(0, 16).map(c => {
      // R2: "36", "p. 36", "[p. 36]", "[pp. 36–38]", "36-38" (il prompt chiede le etichette tra [p. …]: senza questo, tutte le pagine)
      const p = lista(c!.pagine).flatMap(x => { const s = String(x).replace(/[[\]]/g, '').trim().replace(/^p+\.\s*/i, '').toLowerCase(), [a, z] = s.split(/\s*[-–]\s*/),
        n = da.get(s) || da.get(a), m = da.get(s) || (z ? da.get(z) : n); return n && m && m >= n ? Array.from({ length: m - n + 1 }, (_, i) => n + i) : []; });
      return { concetto: str(c!.titolo).trim(), pagine: p.length ? pagine(p) : t.map(x => x.n) };
    });
    if (!out.length) throw Error('Claude non ha diviso le pagine in concetti');
    return out;
  }
  // ---------- L5: figure del libro (scheda, «Figure del libro»); la regola della didascalia è Locale.didascalia ----------
  const didascalia = Locale.didascalia;
  /** Pagine della schermata con figura o tabella: al massimo 2, nell'ordine del libro. */
  const figureDi = (sc: SchermataLezione, t: PagLz[]) => pagDi(sc, t).filter(p => didascalia(p.testo)).slice(0, 2);
  /** R5 (16/12): pagine, immagini e ritagli dei libri sono in pagina-libro.js (una sola sorgente per lezione e quiz). */
  const pl = () => caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined');
  const figura = (lib: LibroRec, n: number, soloFigure = false): Promise<string | null> => pl().then(() => PaginaLibro.immagine(lib, n, soloFigure), () => null);
  /** 153 (17/12): le figure ritagliate una per una, il loro posto e il visore sono in figure-libro.js. */
  const fl = caricaFigure;
  function libera(): void {
    if (typeof PaginaLibro !== 'undefined') PaginaLibro.libera();
    if (typeof PdfPezzi !== 'undefined' && !Lettore.ora()) PdfPezzi.chiudi();
  }
  /** 23/12: la spiegazione non dipende dalle figure. In Claude un PDF grande arriva a blocchi da Drive, che può non rispondere: dove c'è una figura si
   *  aspettano 15 s (il criterio per la prima pagina di un PDF a blocchi, docs/scouting/2026-12-15-ponte-pwa-artefatto.md), se no 2 s; poi si scrive senza.
   *  Scaduti una volta, bastano 2 s finché una figura non torna ad arrivare. Pagine scansionate: l'immagine è il testo, 45 s come le richieste a Drive
   *  (06-drive.ts), poi l'errore con «Prova di nuovo». */
  let pazienza = 15e3;
  /** Messaggio di spiegazione e domande (14): nell'artefatto le pagine con figura vanno a Claude come immagini (`images`); senza PDF, o
   *  con un fornitore che non vede le immagini, il prompt dice dove sono le figure che Claude non vede. `fa` scrive il prompt con la nota. */
  async function messaggio(lz: LezioneRec, sc: SchermataLezione, t: PagLz[], fa: (fig: string) => string): Promise<unknown> {
    const fig = figureDi(sc, t), lib = libro(lz);
    if (!lib) return fa('');
    const scansione = t.every(p => p.testo.trim().length < 50), conFig = !!fig.length, fine = new Promise<null>(ok => setTimeout(ok, scansione ? 45e3 : conFig ? pazienza : 2e3, null));
    const entro = <T>(p: Promise<T>): Promise<T | null> => Promise.race([p.then(x => [x]), fine]).then(r => { if (conFig) pazienza = r ? 15e3 : 2e3; return r && r[0]; });
    if (IN_ARTEFATTO) {
      // D3 (153): le figure ritagliate e nominate; senza ritagli, le pagine intere come prima
      const pc = await entro(fl().then(() => FigureLibro.perClaude(lib, pagDi(sc, t))).catch(() => null));
      if (pc) return [{ type: 'text', text: fa(pc.nota) }, ...pc.img.map(u => ({ type: 'image_url', image_url: { url: u } }))];
      const altre = pagDi(sc, t).filter(p => !fig.includes(p));
      fig.push(...altre.slice(0, 2 - fig.length));
    }
    const img = await Promise.all(fig.map(p => IN_ARTEFATTO ? entro(figura(lib, p.n, !didascalia(p.testo))) : null));
    const si = fig.filter((_, k) => img[k]), no = fig.filter((p, k) => !img[k] && didascalia(p.testo));
    if (!si.length && fig.length && scansione) throw Error('Immagine della pagina non disponibile');
    const pp = (x: PagLz[]) => x.map(p => '[p. ' + p.s + ']').join(', ');
    const testo = fa((si.length ? '\nLe immagini allegate sono le pagine ' + pp(si) + ', con figure o tabelle: se servono al concetto, '
      + 'usale (cosa mostrano, come leggerle) citando la pagina; se non servono, ignorale.' : '')
      + (no.length ? '\nNelle pagine ' + pp(no) + ' c\'è una figura o una tabella che non vedi: se serve al concetto, rimanda al libro, senza descriverla né dire che non la vedi.' : ''));
    return si.length ? [{ type: 'text', text: testo }, ...img.filter(Boolean).map(u => ({ type: 'image_url', image_url: { url: u } }))] : testo;
  }
  // ---------- L3: MemoriaIA `spiegazioni` (un solo algoritmo di memoria per tutte le AI dell'app) ----------
  const chiaveMat = (m?: string) => 'livello lezione ' + String(m || '').toLowerCase().trim();
  /** Livello scelto l'ultima volta per la materia (la lezione nuova parte da lì). */
  const preferito = (m?: string) => { const x = MemoriaIA.migliori('spiegazioni', 'livello', 99).find(y => y.k === chiaveMat(m)); return x ? liv(x.v) : undefined; };
  /** 22/12 notte: cosa lo studente sa, dai dati dell'app: concetti verificati (padronanza `con:` e ultime risposte delle lezioni) e punti fragili
   *  (gli stessi dati, più gli errori recenti). Nel prompt entrano solo quelli che c'entrano con le pagine (TestoWind.studente). */
  function conosce(sc: SchermataLezione): { sa: string[]; fragili: string[] } {
    const m = new Map<string, boolean>(), oggi = ymd(new Date());
    for (const z of tutte()) for (const s of z.schermate) { const e = s.domande.filter(d => !d.nonConta && d.esiti?.length).map(d => d.esiti!.slice(-1)[0]); if (e.length > 1) m.set(s.concetto, !e.includes(0)); }
    for (const x of Stato.tutti<MemoriaCon>('memoria')) if (!x.deleted && x.etichetta && !x.ripiego) { const s = Concetti.stato(x, oggi).stato; if (s !== 'non_verificato') m.set(x.etichetta, /onsolida(mento|to)$/.test(s)); }
    for (const x of MemoriaIA.migliori('spiegazioni', 'termine', 99)) m.set(x.k, false);
    const v = [...m];
    return { sa: v.filter(x => x[1] && x[0] !== sc.concetto).map(x => x[0]), fragili: v.filter(x => !x[1]).map(x => x[0]) };
  }
  const memoria = (sc: SchermataLezione, t: PagLz[]) => { const c = conosce(sc); return TestoWind.studente(c.sa, c.fragili, sc.concetto + ' ' + pagDi(sc, t).map(p => p.testo).join(' ')) + MemoriaIA.linee('spiegazioni', 4); };
  /** Le pagine del libro in memoria mentre la lezione è aperta: i richiami citano anche pagine fuori dalla lezione. */
  const libroDi = new Map<string, PagLz[]>(), /** lezioni con il libro letto tutto, non solo le loro pagine */ interi = new Set<string>();
  /** Testo di un livello nella schermata; quello di prima resta negli altri livelli. */
  function metti(sc: SchermataLezione, liv: LivelloLezione, testo: string, modello?: string): void {
    const altri = { ...(sc.altri || {}) };
    if (sc.testo && sc.livello !== liv) altri[sc.livello] = { testo: sc.testo, modello: sc.modello };
    delete altri[liv]; sc.altri = altri; sc.testo = testo; sc.livello = liv; sc.modello = modello;
  }
  const inCorso = new Map<string, Promise<void>>(), ascolta = new Map<string, (t: string) => void>();
  const chiave = (lz: LezioneRec, i: number) => lz.id + '|' + i + '|' + lz.livello;
  /** Spiegazione della schermata i al livello della lezione: già scritta, da un altro livello salvato, o una chiamata (una sola alla volta). */
  /** L-B (21/12, decisione dell'utente): la PWA è la bacheca offline dell'artefatto. Una lezione di Claude vi resta identica, con o
   *  senza chiave: niente spiegazioni, livelli, domande od opzioni scritte qui; quello che manca si completa in Claude. */
  const SENZA = 'Da completare in Claude: questa parte non è ancora scritta';
  /** Più concetti sulla stessa pagina (giudici: p. 57 spiegata due volte): si dice di chi è il resto, già spiegato o che viene dopo. */
  const condivise = (lz: LezioneRec, i: number, mie: PagLz[]) => mie.map(p => {
    const v = lz.schermate.map((a, k) => ({ a, k })).filter(({ a, k }) => k !== i && a.pagine.includes(p.n)).slice(0, 5);
    return v.length ? ' La p. ' + p.s + ' serve anche a ' + v.map(({ a, k }) => '«' + a.concetto + '» (' + (k < i ? 'già spiegato' : 'viene dopo') + ')').join(', ') + ': lascia a loro la loro parte.' : '';
  }).join('');
  function genera(lz: LezioneRec, t: PagLz[], i: number): Promise<void> {
    const sc = lz.schermate[i], liv = lz.livello, k = chiave(lz, i);
    if (!sc || (sc.testo && sc.livello === liv)) return Promise.resolve();
    const alt = sc.altri && sc.altri[liv];
    if (alt) { metti(sc, liv, alt.testo, alt.modello); void salva(lz); return Promise.resolve(); }
    if (!IN_ARTEFATTO || !t.length) return Promise.reject(Error(SENZA));
    let p = inCorso.get(k);
    if (!p) {
      p = conTesto().then(() => {
        const mie = pagDi(sc, t), gia = lz.schermate.slice(0, i), ric = TestoWind.richiami(sc.concetto, mie, libroDi.get(lz.id) || t, gia), pag = t.concat(ric.map(x => x.p as PagLz).filter(x => !t.includes(x) && !t.some(y => y.n === x.n)));
        const ctx = { concetto: sc.concetto, istr: TestoWind.ISTR[liv], pagine: pagineTesto(mie, 6000) + TestoWind.bordi(mie, t), mie, gia, altri: condivise(lz, i, mie), ...conosce(sc), linee: MemoriaIA.linee('spiegazioni', 4), ric, corr: UnioneLz.attive(sc.corr).filter(x => x.a && sc.testo.includes(x.a)) };
        return TestoWind.conCarattere(pag, car => messaggio(lz, sc, t, f => TestoWind.prompt(ctx, f + car)).then(c => chiedi('spiega', [{ role: 'user', content: c }], x => ascolta.get(k)?.(x))))
          .then(r => {
            if (!r.testo) throw Error('risposta vuota');
            const oltre = ric.map(x => x.p.s), x = TestoWind.ripulisci(r.testo, pag, oltre, gia.map(y => y.testo)); metti(sc, liv, x, r.modello);
            const e = oltre.filter(s => Array.from(x.matchAll(CIT)).some(y => y[2] === s || y[3] === s)); if (e.length) sc.ric = [...new Set([...(sc.ric || []), ...e])];
            void salva(lz);
          });
      })
        .finally(() => inCorso.delete(k));
      inCorso.set(k, p);
    }
    return p;
  }
  // ---------- L2: domande e padronanza ----------
  const pagDi = (sc: SchermataLezione, t: PagLz[]) => { const x = t.filter(p => sc.pagine.includes(p.n)); return x.length ? x : t; };
  /** Conta per la padronanza? Il file è già qui: la lezione si apre solo dopo conTW. */
  const conta = (lz: LezioneRec, d: DomandaLezione) => typeof DomandeLezione !== 'undefined' ? DomandeLezione.conta(lz, d) : !d.nonConta;
  /** Domande della schermata i: già scritte o da ScriviDomande, su ciò che la spiegazione ha detto (N79; una volta sola, per tutti i livelli). */
  function generaDomande(lz: LezioneRec, t: PagLz[], i: number): Promise<void> {
    const sc = lz.schermate[i], k = 'd|' + lz.id + '|' + i;
    if (!sc || sc.domande.length) return Promise.resolve();
    if (!IN_ARTEFATTO || !t.length) return Promise.reject(Error(SENZA));
    let p = inCorso.get(k);
    if (!p) {
      p = conTesto().then(() => caricaChunk('scrivi-domande.js', () => typeof ScriviDomande !== 'undefined')).then(() => ScriviDomande.scrivi(lz, i, { pagine: k => pagineTesto(pagDi(lz.schermate[k], t), 6000), manda: f => messaggio(lz, sc, t, f), livello: livelloAI('domande'), opzioni: livelloAI('opzioni') })).then(() => void salva(lz))
        .finally(() => inCorso.delete(k));
      inCorso.set(k, p);
    }
    return p;
  }
  /** 23/12 «Chiedi a Wind»: la domanda dello studente sulla schermata i, con le pagine del concetto e il resto del libro (07-chiedilezione.ts). Non scrive niente nella lezione. */
  const chiediWind = (lz: LezioneRec, t: PagLz[], i: number, domanda: string, scambi: ScambioChiedi[] = []) => conTesto().then(() => caricaChunk('chiedi-lezione.js', () => typeof ChiediLezione !== 'undefined')).then(() => {
    const sc = lz.schermate[i], libro = libroDi.get(lz.id) || t;
    return ChiediLezione.rispondi({ titolo: lz.titolo, concetto: sc.concetto, spiegazione: sc.testo, mie: pagDi(sc, t), libro, intero: interi.has(lz.id), gia: lz.schermate.slice(0, i).filter(s => s.testo), aperte: lz.schermate.flatMap(s => s.domande).filter(d => !d.esiti?.length), scambi, domanda, file: lz.fileId }, livelloAI('domande'));
  });
  /** «Chiedi a Wind», «Negli appunti»: un appunto solo per lezione, le risposte una sotto l'altra. «Flashcard»: nel mazzo dell'unità del piano (lo stesso di «Flashcard» in
   *  Studio) o in quello della lezione. Id fissi: niente doppioni, e un'altra copia dell'app scrive sugli stessi. */
  const nomeLibro = (lz: LezioneRec) => Stato.prendi<LibroRec>(lz.fileId)?.nome || lz.titolo, stepDi = (lz: LezioneRec) => lz.piano || (lz.voce ? trovaScheda(lz.voce)?.k : undefined);
  function inAppunti(lz: LezioneRec, q: string, r: string): void {
    const id = 'ap-lz-' + Carte.hash(lz.id), c = Stato.prendi<Appunto>(id), p = c?.deleted ? undefined : c, sub = stepDi(lz), t = '## ' + q + '\n\n' + r + '\n';
    if (p && (p.testo + '\n').includes(t)) return;   // la stessa risposta è già lì
    Appunti.salva(p ? { ...p, testo: p.testo.trimEnd() + '\n\n' + t } : Appunti.nuovo({ id, titolo: 'Domande a Wind · ' + lz.titolo, testo: 'Risposte di Wind ' + (r.startsWith('**') ? 'durante la lezione su' : 'dalle pagine di') + ' «' + nomeLibro(lz) + '».\n\n' + t, ...(sub ? { sub, subMano: 1 } : {}) }));
  }
  function inCarte(lz: LezioneRec, q: string, r: string): void {
    const [, p, u] = (lz.piano || '').split('~'), vivo = (k: string) => { const m = Stato.prendi<Mazzo>(k); return !!m && !m.deleted; };
    let id = 'mz-lz-' + Carte.hash(lz.id);
    if (u) id = creaMazzoPiano('ai-' + p, u, lz.titolo);
    else if (!vivo(id)) { if (!vivo('mz-lezioni')) Carte.nuovoMazzo('Dalle lezioni', undefined, { id: 'mz-lezioni' }); const sub = stepDi(lz); Carte.nuovoMazzo(lz.titolo, 'mz-lezioni', { id, ...(sub ? { sub } : {}) }); }
    const v = [{ f: q, r: r + (/\[pp?\./.test(r) ? '\n\nDal libro «' + nomeLibro(lz) + '».' : '') }]; const [c] = Carte.aggiungi(id, v);
    c.ctx = lz.schermate[lz.pos]?.concetto; void Stato.salva(c);
  }
  const nome = (c: string) => c.replace(/\s*[,;\n]+\s*/g, ' ').trim();   // etichetta di concetto: la virgola dividerebbe il focus
  // ---------- L3: riparazione degli errori ----------
  /** Una chiamata `complex` per errore: il prompt sta in correggi.js con «C'è un errore?» (M1, 23/12). */
  const conCor = () => conTesto().then(() => caricaChunk('correggi.js', () => typeof Correggi !== 'undefined'));
  const riparando = new Map<DomandaLezione, Promise<void>>(), ascoltaR = new Map<DomandaLezione, (t: string) => void>();
  /** L-B: nella PWA la rispiegazione è effimera: vive qui finché la lezione è aperta, mai nel record (né variante né sync). */
  const effimere = new WeakMap<DomandaLezione, { t: string; m: string }>();
  function ripara(lz: LezioneRec, t: PagLz[], sc: SchermataLezione, d: DomandaLezione): Promise<void> {
    let p = riparando.get(d);
    if (!p) {
      MemoriaIA.nota('spiegazioni', 'termine', sc.concetto, lz.materia || null);   // concetto difficile: le spiegazioni dei simili ne tengono conto
      p = conCor().then(() => chiedi('ripara', [{ role: 'user', content: Correggi.rispiega(sc, d, memoria(sc, t), t.length ? pagineTesto(pagDi(sc, t), 6000) : '') }], x => ascoltaR.get(d)?.(x.split(/\n\s*===/)[0]))).then(r => {
        const [testo, js] = r.testo.split(/\n\s*===+\s*\n?/);
        if (!testo.trim()) throw Error('risposta vuota');
        if (!IN_ARTEFATTO) return void effimere.set(d, { t: testo.trim(), m: r.modello });
        let w: DomandaLezione | undefined;
        try { w = DomandeLezione.da({ domande: [JSON.parse(js.slice(js.indexOf('{'), js.lastIndexOf('}') + 1))] })[0]; } catch (_) { /* senza variante: resta la rispiegazione */ }
        if (w && Locale.lungheDaRiparare([w]).da.length) w.nonConta = true;   // L4-a: la variante non ha una chiamata in più
        d.ripara = Numeri.glosse(Numeri.lettere(testo.trim())); d.rmod = r.modello;
        if (w) sc.domande.splice(sc.domande.indexOf(d) + 1, 0, { ...w, variante: true, ...(d.tenuta && { tenuta: 1 }) });
        void salva(lz);
      }).finally(() => riparando.delete(d));
      riparando.set(d, p);
    }
    return p;
  }
  /** «Fine»: gli esiti non ancora inviati vanno in Cattura.salva sulla scheda (verifica: padronanza `con:` per concetto, FSRS e carte
   *  dagli errori come ogni verifica; il punteggio della scheda non cambia). Senza scheda restano nella lezione. */
  function consegna(lz: LezioneRec): 'inviati' | 'senza' | 'niente' {
    const det: EsitoQ[] = [];
    lz.schermate.forEach((sc, i) => sc.domande.forEach((d, j) => (conta(lz, d) ? d.esiti || [] : []).slice(d.inviati || 0).forEach((e, n) => det.push({ id: lz.id + '-' + i + '-' + j + '-' + ((d.inviati || 0) + n),
      q: d.q, giusta: d.giusta, spieg: d.spieg, ok: e === 1, scelta: d.perche ? d.risposta : d.scelta, concetto: nome(sc.concetto) }))));
    if (!det.length) return 'niente';
    if (!lz.voce || !trovaScheda(lz.voce)) return 'senza';
    const g = det.filter(e => e.ok).length;
    Cattura.salva(lz.voce, { imc: 'quiz-risultato', pct: Math.round(100 * g / det.length), giuste: g, totale: det.length, livelli: [], debole: null, errori: false, verifica: true, origine: 'lezione',
      tentativo: lz.id + '-' + Date.now(), dettagli: det, focus: lz.schermate.map(s => nome(s.concetto)).join(', '), titoloScheda: lz.titolo, domandeSvolte: det.map(e => e.q),
      sbagliate: det.filter(e => !e.ok).map(e => [e.q, e.giusta, e.spieg || ''] as [string, string, string]) });
    for (const sc of lz.schermate) for (const d of sc.domande) d.inviati = (d.esiti || []).length;
    void salva(lz); return 'inviati';
  }
  const errore = (e: unknown) => IA.leggibile(e);
  // 21 (voce 128): l'artefatto scrive già «Claude · Standard»; le lezioni salvate prima hanno «claude-default»

  /** Testo con le linguette: pagina trovata = tasto che apre il libro lì; non trovata = «p. N?» fermo. Mai HTML dalla risposta.
   *  7 (L6): `cv` = controllo delle parole; ↔ apre la pagina accanto (dove stanno le parole), ⚠/✗ resta un tasto ma segnato «?»
   *  (banco L6: falsi allarmi 2 su 112 citazioni giuste, pagine lontane scoperte 63% IT e 38% EN). */
  function righe(testo: string, lib: LibroRec, ok: Set<string>, nuovo: boolean, cv: ReturnType<typeof controllo> = []): HTMLElement[] {
    let k = 0;
    return paragrafi(testo).map(par => {
      const p = h('p' + (nuovo ? '.arrivato' : '')); let da = 0;
      for (const x of Array.from(par.matchAll(CIT))) {
        p.append(...em(par.slice(da, x.index)), ' '); da = (x.index || 0) + x[0].length;
        const c = cv[k++] || { esito: '❓' }, pg = c.a || x[2], et = c.a ? 'p. ' + c.a : (x[3] ? 'pp. ' + x[2] + '-' + x[3] : 'p. ' + x[2]), no = c.esito === '✗' || c.esito === '⚠';
        const l = !ok.size || ok.has(x[2].toLowerCase()) ? h('button.linguetta' + (no ? '.dubbia' : ''), { type: 'button', onclick: () => apriLibroA(lib, pg),
          'aria-label': no ? 'Controlla sul libro: le parole del paragrafo non sono a pagina ' + pg : 'Apri la pagina ' + pg + ' del libro' }, et + (no ? '?' : ''))
          : h('span.linguetta.dubbia', { title: 'Pagina non trovata tra quelle della lezione' }, et + '?');
        p.append(/[.,;:!?)]/.test(par[da]) ? h('span.lz-unito', null, l, par[da++]) : l);   // il punto dopo la linguetta non va a capo da solo
      }
      p.append(...em(par.slice(da))); return p;
    });
  }
  function frase(c: ReturnType<typeof citazioni>, cv: ReturnType<typeof controllo> = []): string {
    if (!c.totali) return 'Nessuna pagina citata: controlla sul libro.';
    const d = c.dubbie.length, sp = cv.filter(x => x.a).length, no = cv.filter(x => x.esito === '✗' || x.esito === '⚠').length;
    // R (21/12): la frase breve sta su una riga a 360 px insieme al modello (fonti e modello in una riga sola)
    return 'Citazioni trovate: ' + c.trovate + ' su ' + c.totali
      + (d ? ' · ' + d + (d === 1 ? ' non trovata' : ' non trovate') + ' (p.\u00a0' + c.dubbie.join(', p.\u00a0') + ')' : '')
      + (sp ? ' · ' + sp + (sp === 1 ? ' spostata alla pagina accanto' : ' spostate alla pagina accanto') : '')
      + (no ? ' · ' + no + ' da controllare sul libro: le parole non sono sulla pagina' : '')
      + (c.senza ? ' · ' + c.senza + (c.senza === 1 ? ' paragrafo senza pagina' : ' paragrafi senza pagina') : '')
      + (c.pa ? ' · Paragoni non dal\u00a0libro:\u00a0' + c.pa : '');
  }

  /** `t` può arrivare vuoto (lezione già scritta, Drive lento o muto): la si legge lo stesso e `arriva` lo riempie. Chi scrive qualcosa di nuovo aspetta le pagine (`conPag`). */
  function mostra(v: Visore, lz: LezioneRec, lib: LibroRec, t: PagLz[], arriva: () => Promise<unknown>): void {
    const ok = new Set<string>(), conPag = <T>(f: () => Promise<T>): Promise<T> => t.length || !IN_ARTEFATTO ? f() : arriva().then(f);
    const pos = h('p.lz-pos', { 'data-nota': typeof dubbioPdf !== 'undefined' && dubbioPdf(lz) }), testo = h('div.lz-testo', { 'aria-live': 'polite' }), fonti = h('p.lz-fonti'), mod = h('p.lz-modello');
    const livelli = h('div.segmenti.lz-livelli', { role: 'group', 'aria-label': 'Livello della spiegazione' }),
      indietro = h('button.btn.neutro', { type: 'button', onclick: () => vai(-1) }, 'Indietro'), avanti = h('button.btn', { type: 'button', onclick: () => vai(1) }, 'Avanti');
    const sez = h('section.lz-dom', { 'aria-label': 'Verifica' }), consiglio = h('p.lz-consiglio', { role: 'status' });
    // voce 2 (20/12): .lz-lato = colonna destra in orizzontale (style.css); in verticale `display: contents`, ordine di sempre
    const lato = h('div.lz-lato', null, h('div.lz-fonti-riga', null, fonti, mod, IN_ARTEFATTO ? h('button.btn-testo.lz-err', { type: 'button', onclick: () => void conPag(() => conCor().then(() => Correggi.apri(lz, lib, t, disegna))).catch(e => avviso(errore(e) + '.')) }, 'C’è un errore?')
      : h('p.lz-nota', null, 'C’è un errore? Si corregge in Claude.')), sez), su = () => [v.corpo, testo, lato].forEach(e => e.scrollTop = 0);
    // 23/12 (disegno confermato dall'utente): la barra in cima, sempre lì: Wind, il campo «Chiedi a Wind…», l'audio e, a voce accesa, i suoi comandi
    const bar = h('div.lz-bar', { role: 'group', 'aria-label': 'Wind' }, h('div.lz-riga')); let viaRisposta = (): void => undefined;
    const radice = h('div.lz', null, bar, pos, livelli, testo, lato, h('div.lz-nav', null, indietro, avanti));
    v.corpo.append(radice);
    v.segnale.addEventListener('abort', libera);
    /** N49: i nomi delle figure diventano tasti appena i ritagli sono pronti. Mai mentre la voce parla (iPad: il ridisegno la interrompe): entrano nel
     *  silenzio prima del paragrafo che ne nomina una (`varco`), in pausa o a fine lettura. Chi legge non perde il segno: il paragrafo in cima resta dov'è. */
    let tFig = 0; const legge = () => typeof LezioneVoce != 'undefined' && LezioneVoce.parla, FV = () => typeof FiguraVoce != 'undefined' ? FiguraVoce : undefined;
    /** Il nome toccato: apre la figura sopra la lezione sfocata; senza posto a tutto schermo. Toccato di nuovo la chiude.
     *  Mentre la voce legge compare in un colpo solo: ogni ridisegno in più può interromperla (FERMA, 07-lezionevoce.ts). */
    const tocca = (rim: Rim): void => {
      const F = FV(); if (F?.aperta === rim) return F.via(); if (!F?.apri(rim, [], !legge(), true)) rim.fig!.grande(rim);
    };
    // un tocco fuori chiude la figura; su un tasto fa il tasto e la figura resta. Sul dialogo e non sul documento: iPhone non manda al documento il clic sul testo
    const D = v.corpo.closest('dialog')!; D.addEventListener('click', e => { if (!(e.target as Element).closest('button, a, input, textarea, .lz-apre')) FV()?.via(); }, { signal: v.segnale });
    window.addEventListener('keydown', e => { if (e.key === 'Escape' && FV()?.aperta && modaleInCima() === D) { e.preventDefault(); e.stopImmediatePropagation(); FV()!.via(); } }, { capture: true, signal: v.segnale });
    const figure = (sc: SchermataLezione) => {
      clearInterval(tFig); FV()?.chiudi();   // il testo cambia: la figura aperta non ha più il suo nome
      caricaChunk('figura-voce.js', () => typeof FiguraVoce != 'undefined').catch(() => 0);   // il riquadro si prepara prima: il tocco non aspetta
      const entra = (metti: () => void): void => {
        const si = () => { clearInterval(tFig); const p = [...radice.querySelectorAll('p')].find(p => p.getBoundingClientRect().bottom > bar.getBoundingClientRect().bottom), a = p?.getBoundingClientRect().top;
          metti(); metti = () => {}; if (p) v.corpo.scrollTop += p.getBoundingClientRect().top - a!; };
        if (!legge()) return si();
        tFig = window.setInterval(() => { if (v.segnale.aborted) clearInterval(tFig); else if (typeof LezioneVoce != 'undefined' && LezioneVoce.parla) LezioneVoce.varco = si; else si(); }, 250);
      };
      void fl().then(() => FigureLibro.metti(testo, lib, pagDi(sc, t), libroDi.get(lz.id) || t, tocca, entra), () => undefined); };
    const vai = (d: number) => {
      viaRisposta();
      if (lz.pos + d >= lz.schermate.length) {
        const c = consegna(lz); v.chiudi(); if (typeof Ripresi !== 'undefined') Ripresi.fine(lz);   // con la scheda l'avviso (annullabile) lo dà Cattura.salva
        if (c !== 'inviati' && !lz.piano) avviso(c === 'senza' ? 'Lezione salvata con le tue risposte. La padronanza si aggiorna solo dalle lezioni aperte da una scheda di Studio.' : 'Lezione salvata: la riprendi da qui quando vuoi.', 6000);
        return;
      }
      lz.pos = Math.max(0, lz.pos + d); void salva(lz); disegna(); su(); entra(radice, [pos, testo, lato]);   // [A-3] anche il doppio tocco: il secondo cadeva su «Fine»
    };
    // D3: Wind consiglia di proseguire quando il concetto ha 1 giusta; «Avanti» resta sempre attivo
    const ultimo = (d: DomandaLezione) => (d.esiti || []).slice(-1)[0];
    // R-9.1 (SCOUT 9, 20/12): solo le domande che contano; un «non conta» risposto da solo non verifica il concetto
    const consiglia = (sc: SchermataLezione) => {
      const r = sc.domande.filter(d => conta(lz, d)).map(ultimo);
      consiglio.textContent = r.includes(1) ? 'Concetto verificato: puoi andare avanti.'
        : r.length && r.every(x => x === 0) ? 'Nessuna giusta: rileggi la spiegazione o prova il livello Semplice, poi vai avanti quando vuoi.'
        : !r.some(x => x != null) && sc.domande.some(d => ultimo(d) != null) ? 'Questa risposta non conta per la verifica: vai avanti quando vuoi.' : '';
    };
    const verdetto = (giusta: boolean, testoNo: string) => h('p.qz-verdetto.' + (giusta ? 'ok' : 'ko'), null, giusta ? 'Giusta' : fo(testoNo));
    /** Prerequisiti deboli: concetti precedenti della lezione da studiare o da consolidare (padronanza `con:` della scheda) o tutti
     *  sbagliati qui; un tocco porta alla loro schermata (ripasso breve). */
    const prereq = (i: number): HTMLElement | null => {
      const oggi = ymd(new Date()), deb = lz.schermate.slice(0, i).map((s, k) => ({ s, k })).filter(({ s }) => {
        const m = lz.voce ? Stato.tutti<MemoriaCon>('memoria').find(x => !x.deleted && x.sk === lz.voce && Concetti.slug(x.etichetta || '') === Concetti.slug(nome(s.concetto))) : undefined;
        const st = m ? Concetti.stato(m, oggi).stato : '';
        return st === 'da_studiare' || st === 'da_consolidare' || s.domande.length > 0 && s.domande.every(d => ultimo(d) === 0);
      });
      return deb.length ? h('p.lz-prereq', null, 'Prima di riprovare, ripassa: ', ...deb.map(x => h('button.btn-testo', { type: 'button',
        onclick: () => { lz.pos = x.k; void salva(lz); disegna(); su(); } }, x.s.concetto))) : null;
    };
    /** Dopo un errore: Wind rispiega subito (alla risposta appena data; riaperta la lezione, solo a richiesta) e aggiunge la variante. */
    function riparo(sc: SchermataLezione, d: DomandaLezione, i: number, avvia: boolean): HTMLElement | null {
      if (d.variante) return null;
      const el = h('div.lz-ripara', { 'aria-live': 'polite' }), et = h('p.qz-etich', null, 'Wind lo rispiega in un altro modo'), pre = prereq(i), e = effimere.get(d);
      const ancora = () => el.replaceWith(riparo(sc, d, i, true)!);
      if (d.ripara || e) { el.append(et, ...righe(d.ripara || e!.t, lib, ok, false), h('p.lz-modello', null, nomeModello(d.ripara ? d.rmod : e!.m))); if (pre) el.append(pre); return el; }
      if (!IA.unaChiave) { if (!pre) return null; el.append(pre); return el; }   // L-B: PWA senza chiave, niente rispiegazione
      if (!avvia && !riparando.has(d)) { el.append(h('button.btn.neutro', { type: 'button', onclick: ancora }, 'Rispiegamelo')); return el; }
      el.append(et, h('span.scheletro'), h('span.scheletro.corto'));
      ascoltaR.set(d, x => el.replaceChildren(et, ...paragrafi(x).map(r => h('p', null, r))));
      conPag(() => ripara(lz, t, sc, d)).then(() => { ascoltaR.delete(d); if (lz.pos === i && !v.segnale.aborted) { verifica(i); if (typeof FigureLibro !== 'undefined') FigureLibro.lega(); } }, e => {
        ascoltaR.delete(d); if (v.segnale.aborted) return;
        el.replaceChildren(h('p', null, 'Wind non è riuscito a rispiegare: ' + errore(e) + '.'), h('button.btn.neutro', { type: 'button', onclick: ancora }, 'Prova di nuovo'));
      });
      return el;
    }
    /** 31/12 (trovato da D): a lezione aperta è arrivata da un altro dispositivo un'altra generazione, con altre domande: quella a cui si risponde qui non era più nella lezione e la risposta spariva. Torna dentro, con la risposta. */
    const segna = (sc: SchermataLezione, d: DomandaLezione): void => { accogli(lz); let i = sc.domande.findIndex(x => x.q === d.q); if (i < 0) { i = sc.domande.length; d.tenuta = 1; } sc.domande[i] = d; void salva(lz); };
    const nota = (d: DomandaLezione) => { const x = typeof DomandeLezione !== 'undefined' && DomandeLezione.nota(lz, d); return x ? [h('p.lz-nota', null, x)] : []; };
    /** A scelta: prima la risposta, poi la soluzione (paletto di Bastani); effetti solo sulla risposta appena data (.qz-appena del quiz). */
    function scelta(sc: SchermataLezione, d: DomandaLezione): HTMLElement {
      const box = h('div.lz-q');
      const ridisegna = (fresca: boolean) => {
        box.className = 'lz-q' + (d.variante ? ' lz-variante' : '') + (fresca ? ' qz-appena' : '');
        const fatta = !!d.scelta && ultimo(d) !== undefined;
        box.replaceChildren(h('p.lz-qt', null, d.variante ? h('span.qz-etich', null, 'Variante · ') : null, fo(d.q)), h('div.qz-opz', { role: 'group', 'aria-label': d.q }, ...(d.opts || []).map((o, k) => {
          const g = o === d.giusta, b = h('button.qz-opz-b' + (fatta ? g ? '.ok' : o === d.scelta ? '.ko' : '.spento' : ''), { type: 'button', disabled: fatta,
            onclick: () => { d.scelta = o; d.esiti = [...(d.esiti || []), g ? 1 : 0]; segna(sc, d); ridisegna(true); consiglia(sc); } }, h('span.qz-lett', null, 'ABCDE'[k]), h('span', null, fo(o)));
          if (fatta && g) { const sp = segnoSpunta(); sp.classList.add('qz-spunta'); b.append(sp); }
          return b;
        })));
        box.append(...nota(d));
        if (fatta) box.append(h('div.qz-box', null, verdetto(d.scelta === d.giusta, 'Sbagliata: la risposta è «' + d.giusta + '»'), d.spieg ? h('div.lz-testo', null, ...righe(d.spieg, lib, ok, false)) : null));
        const r = fatta && d.scelta !== d.giusta ? riparo(sc, d, lz.pos, fresca) : null; if (r) box.append(r);
      };
      ridisegna(false); return box;
    }
    /** «Perché…?» a risposta libera (auto-spiegazione): giudicata da Claude, con la risposta attesa dal libro. */
    function perche(sc: SchermataLezione, d: DomandaLezione): HTMLElement {
      const box = h('div.lz-q.qz-elabora');
      const ridisegna = (fresca: boolean) => {
        box.className = 'lz-q qz-elabora' + (fresca ? ' qz-appena' : '');
        if (d.giudizio != null && ultimo(d) !== undefined) {
          box.replaceChildren(h('p.lz-qt', null, fo(d.q)), h('p.lz-nota', null, 'La tua risposta: ' + (d.risposta || '')), h('div.qz-box', null,
            verdetto(ultimo(d) === 1, 'Da completare'), d.giudizio ? h('p', null, d.giudizio) : null, h('p.qz-etich', null, 'Risposta attesa'), h('div.lz-testo', null, ...righe(d.giusta, lib, ok, false))));
          const r = ultimo(d) === 0 ? riparo(sc, d, lz.pos, fresca) : null; if (r) box.append(r);
          return;
        }
        // 26/12: si salva mentre si scrive: prima, senza la correzione di Wind (rifiuto, attesa, app chiusa), il testo spariva. Già corretta in un'altra finestra: testo e giudizio restano insieme
        const campo = h('textarea', { rows: 3, 'aria-label': 'La tua risposta: ' + d.q, oninput: () => { if (d.giudizio == null) { d.risposta = campo.value; segna(sc, d); } } }, d.risposta || '') as HTMLTextAreaElement;
        // L-B (21/12): nella PWA senza chiave nessuno legge la risposta: la confronti tu con quella del libro (0 token), l'esito è uguale
        const tua = (r: string, si: boolean) => { d.risposta = r; d.giudizio = 'Valutata da te: ' + (si ? 'ci sei.' : 'ti manca qualcosa.'); d.esiti = [...(d.esiti || []), si ? 1 : 0]; segna(sc, d); ridisegna(true); consiglia(sc); };
        const confronta = (r: string) => box.replaceChildren(h('p.lz-qt', null, fo(d.q)), h('p.lz-nota', null, 'La tua risposta: ' + r), h('div.qz-box', null,
          h('p.qz-etich', null, 'Risposta attesa'), h('div.lz-testo', null, ...righe(d.giusta, lib, ok, false)), h('p', null, 'Ci sei?'),
          h('div.bottoni', null, h('button.btn', { type: 'button', onclick: () => tua(r, true) }, 'Ci sono'), h('button.btn.neutro', { type: 'button', onclick: () => tua(r, false) }, 'Mi manca qualcosa'))));
        const btn = h('button.btn', { type: 'button', onclick: async () => {
          const r = campo.value.trim(); if (!r) { campo.focus(); return; }
          if (!IN_ARTEFATTO && !IA.unaChiave) { confronta(r); return; }
          btn.disabled = true; btn.textContent = 'Wind legge…';
          try { const g = await conTesto().then(() => DomandeLezione.giudica(d, r, livelloAI('domande'))); d.risposta = r; d.giudizio = g.commento; d.esiti = [...(d.esiti || []), g.ok ? 1 : 0]; segna(sc, d); ridisegna(true); consiglia(sc); }
          catch (e) { btn.disabled = false; btn.textContent = 'Controlla'; avviso('Wind non è riuscito a leggere la risposta: ' + errore(e) + '.'); }
        } }, !IN_ARTEFATTO && !IA.unaChiave ? 'Confronta' : 'Controlla') as HTMLButtonElement;
        box.replaceChildren(h('p.lz-qt', null, fo(d.q)), campo, btn);
      };
      ridisegna(false); return box;
    }
    const verifica = (i: number): void => {
      const sc = lz.schermate[i];
      if (!sc.domande.length) {
        sez.replaceChildren(h('h3', null, 'Verifica'), h('p.lz-nota', null, 'Wind prepara le domande…'));
        conPag(() => generaDomande(lz, t, i)).then(() => { if (lz.pos === i && !v.segnale.aborted) verifica(i); }, e => {
          if (lz.pos !== i || v.segnale.aborted) return;
          sez.replaceChildren(h('h3', null, 'Verifica'), ...IN_ARTEFATTO ? [h('p', null, 'Domande non pronte: ' + errore(e) + '.'), h('button.btn.neutro', { type: 'button', onclick: () => verifica(i) }, 'Prova di nuovo')] : [h('p', null, SENZA + '.')]);
        });
        return;
      }
      sez.replaceChildren(h('h3', null, 'Verifica'), ...sc.domande.flatMap(d => d.perche ? [perche(sc, d), ...nota(d)] : [scelta(sc, d)]), consiglio); consiglia(sc);
    };
    let letta: ReturnType<typeof setTimeout> | undefined;
    const scrivi = (sc: SchermataLezione, nuovo: boolean): void => {
      t.forEach(p => ok.add(p.s.toLowerCase()));
      const cv = controllo(sc.testo, t), okS = new Set(t.length ? [...ok, ...(sc.ric || []).map(x => x.toLowerCase())] : []); testo.replaceChildren(...righe(sc.testo, lib, okS, nuovo, cv));
      fonti.textContent = t.length ? frase(citazioni(sc.testo, Array.from(okS)), cv) : 'Citazioni non controllate: mancano le pagine del libro.';
    };
    /** Le pagine arrivano a lezione aperta: si controllano le citazioni ed entrano le figure, mai mentre la voce legge o ha un paragrafo in corso. */
    const attendi = (): void => {
      if (t.length || !IN_ARTEFATTO) return;
      arriva().then(() => { const x = window.setInterval(() => {
        const sc = lz.schermate[lz.pos]; if (v.segnale.aborted || ok.size) return clearInterval(x);
        if (typeof LezioneVoce != 'undefined' && LezioneVoce.parla || testo.querySelector('p.ora') || !sc.testo) return;
        clearInterval(x); scrivi(sc, false); figure(sc);
      }, 250); }, () => { if (!v.segnale.aborted) fonti.append(' ', h('button.btn-testo', { type: 'button', onclick: (e: Event) => { (e.target as HTMLElement).remove(); attendi(); } }, 'Prova di nuovo')); });
    };
    const disegna = (nuovo = false): void => {
      const i = lz.pos, sc = lz.schermate[i], k = chiave(lz, i), ultima = i === lz.schermate.length - 1;
      pos.textContent = 'Concetto ' + (i + 1) + ' di ' + lz.schermate.length + ' · ' + sc.concetto;
      livelli.replaceChildren(...(['breve', 'media', 'dettagliata'] as LivelloLezione[]).map(l => h('button' + (l === lz.livello ? '.attivo' : ''),
        { type: 'button', 'aria-pressed': String(l === lz.livello), onclick: () => { if (l !== lz.livello) { lz.livello = l; MemoriaIA.nota('spiegazioni', 'livello', chiaveMat(lz.materia), l); void salva(lz); disegna(); } } }, NOMI[l])));
      (indietro as HTMLButtonElement).disabled = i === 0; avanti.textContent = ultima ? 'Fine' : 'Avanti'; figure(sc);
      if (sc.testo && sc.livello === lz.livello || sc.altri?.[lz.livello]) {
        void genera(lz, t, i);   // dal livello salvato: sincrono
        // 23/12: vista = 10 s sullo schermo. Chi salta con «Avanti» sta 1–2 s, chi legge anche solo un paragrafo di più; con una risposta conta comunque (partiViste)
        clearTimeout(letta); letta = setTimeout(() => { if (lz.pos === i && !v.segnale.aborted) { lz.schermate[i].vista = Date.now(); void salva(lz); } }, 10000);
        scrivi(sc, nuovo);
        mod.textContent = nomeModello(sc.modello); verifica(i); void (ultima ? caricaFontiStudio().then(() => caricaChunk('ripresi.js', () => typeof Ripresi !== 'undefined')).then(() => Ripresi.prepara(lz, v.segnale)) : conPag(() => genera(lz, t, i + 1))).catch(() => { /* la si riprova all'arrivo */ });
        return;
      }
      testo.replaceChildren(h('span.scheletro'), h('span.scheletro'), h('span.scheletro.corto')); fonti.textContent = ''; mod.textContent = 'Wind scrive…'; sez.replaceChildren();
      ascolta.set(k, x => { if (lz.pos === i && chiave(lz, i) === k) testo.replaceChildren(...paragrafi(x).map(r => h('p', null, ...em(r)))); });
      conPag(() => genera(lz, t, i)).then(() => { ascolta.delete(k); if (lz.pos === i && !v.segnale.aborted) disegna(true); }, e => {
        ascolta.delete(k); if (lz.pos !== i || v.segnale.aborted) return;
        mod.textContent = ''; testo.replaceChildren(...IN_ARTEFATTO ? [h('p.lz-no', null, 'Wind non è riuscito a scrivere questa spiegazione: ' + errore(e) + '.'),
          h('button.btn.neutro', { type: 'button', onclick: () => disegna() }, 'Prova di nuovo')] : [h('p.lz-no', null, SENZA + '.')]);
      });
    };
    disegna(); attendi(); Carte.corrette([lz]); const pausa = LezioneVoce.aggancia(v, lz, bar);   // R3: «Ascolta la lezione»
    if (typeof ChiediLezione !== 'undefined') viaRisposta = ChiediLezione.barra({ v, lz, bar, testo, lato, pausa, chiedi: (q, s) => conPag(() => chiediWind(lz, t, lz.pos, q, s)), righe: (x, pp) => righe(x, lib, pp, true), appunta: (q, r) => inAppunti(lz, q, r), carta: (q, r) => inCarte(lz, q, r) });
  }

  /** Apre la lezione su pagine PDF assolute di un libro (riprende quella esistente). `concetti` = quelli dell'unità del piano (0 token). */
  /** L4: `livello` (tieni premuto sul tasto) vale per la lezione e diventa il preferito della materia, come il selettore; `inizio` torna al primo concetto. */
  type OpzApri = { /** la lezione da riaprire, se è già nota */ id?: string; titolo?: string; concetti?: string[]; voce?: string; piano?: string; livello?: LivelloLezione; inizio?: boolean; /** 13: parte da questo concetto */ concetto?: string; /** 12: Studia aggiorna il tasto */ alChiudi?: () => void; /** R3 */ ascolta?: boolean };
  async function apri(libroId: string, pag: number[], o: OpzApri = {}): Promise<void> {
    let lib = Stato.prendi<LibroRec>(libroId);
    if (!lib) { avviso('Libro non trovato nella Biblioteca.'); return; }
    // L-B: la PWA non crea lezioni dal libro: si creano in Claude e qui arrivano con la sync
    if (!IN_ARTEFATTO && !(o.id ? prendi(o.id) : lezioneSu(lib, pagine(pag), o.voce))?.schermate?.length) { avviso(LEZIONE_IN_CLAUDE, 6000); return; }
    const lz = nuova({ id: o.id, fileId: libroId, pagine: pag, titolo: o.titolo || lib.nome, materia: lib.materia, voce: o.voce, piano: o.piano, livello: o.livello || preferito(lib.materia) });
    lib = libro(lz)!;
    if (o.livello) { lz.livello = o.livello; MemoriaIA.nota('spiegazioni', 'livello', chiaveMat(lib.materia), o.livello); }
    const viste = partiViste(lz); lz.schermate.forEach((s, i) => { s.vista = viste[i]; });   // prima di spostarsi: una lezione di prima non perde le parti già viste
    if (o.inizio) lz.pos = 0;
    if (o.ascolta) localStorage.setItem('imc-ascolta', '1');
    if (o.livello || o.inizio) void salva(lz);
    const v = conWind(visore('Lezione · ' + lz.titolo, o.alChiudi)); v.segnale.addEventListener('abort', Stato.ascolta(() => accogli(lz)));   // subito: chi risponde a una domanda già risposta altrove aggiunge, non copre
    const st = h('p', { role: 'status' }, 'Leggo le pagine…');
    setTimeout(() => { if (IN_ARTEFATTO && st.textContent === 'Leggo le pagine…') st.textContent += ' Drive ci mette più del solito.'; }, 10e3);
    v.corpo.append(st); void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.a('lz', chiaveLezione(lz), v.corpo), () => undefined);   // R6a
    try {
      await Promise.all([caricaMotoreStudio(), caricaFontiStudio(), caricaChunk('lettore.js', () => typeof Lettore !== 'undefined'), caricaChunk('lezione-voce.js', () => typeof LezioneVoce !== 'undefined'), conTW(), caricaChunk('studio-verifica.js', () => typeof Pedici !== 'undefined').catch(() => 0),   // N82: senza, i pedici restano «V_A»
        caricaChunk('chiedi-lezione.js', () => typeof ChiediLezione !== 'undefined').catch(() => avviso('«Chiedi a Wind» non si è caricato: con la rete, chiudi e riapri la lezione.', 8000))]);
      const t: PagLz[] = []; let scansione = false, p: Promise<void> | null = null;
      const leggi = async (): Promise<void> => {
        interi.add(lz.id); const lette = await caricaFontiDrive().then(() => testoLibro(lib!)).catch(async e => {
          interi.delete(lz.id);
          if (!IN_ARTEFATTO) return [];   // L7, L-B: la lezione di Claude si legge anche senza il libro
          await caricaFontiDrive();
          return FontiStudioDrive.pagineLezione(lib!, lz.pagine, e);
        });
        const pagine = lz.fila ? [...new Map(lette.map(p => [p.n, p])).values()] : lette;   // un file cresciuto dopo la lezione arriva sui numeri del successivo: vale il successivo (come pdfDiPagina)
        const dentro = new Set(lz.pagine), mie = pagine.filter(p => dentro.has(p.n)).map(p => ({ ...p, s: etichetta(lib!, p.n) }));
        scansione = mie.every(p => p.testo.trim().length < 50);
        if (IN_ARTEFATTO && !mie.length) throw Error('le pagine non hanno testo da leggere (scansione senza OCR?)');
        libroDi.clear(); if (pagine.length > mie.length) libroDi.set(lz.id, pagine.map(p => ({ ...p, s: etichetta(lib!, p.n) })));
        t.push(...mie);
      };
      // chi legge il testo prova più strade e alla fine dice «manca su Drive»: se intanto Drive è rimasto muto, la causa è quella
      const arriva = () => p ||= (da => leggi().catch(e => { p = null; throw typeof Artefatto != 'undefined' && Artefatto.muto > da ? Error(Artefatto.fermo) : e; }))(performance.now());
      const k = o.concetto ? lz.schermate.findIndex(s => Concetti.slug(s.concetto) === Concetti.slug(o.concetto!)) : -1;
      if (k >= 0 && k !== lz.pos) { lz.pos = k; void salva(lz); }
      // già scritta: si apre anche senza le pagine (Drive lento, muto o senza rete), dopo 2 s al massimo
      const sc = lz.schermate[lz.pos], pronta = sc?.testo && sc.livello === lz.livello || sc?.altri?.[lz.livello];
      await (pronta ? Promise.race([arriva().catch(() => undefined), new Promise(ok => setTimeout(ok, 2e3))]) : arriva());
      if (!lz.schermate.length) {
        st.textContent = 'Wind divide le pagine in concetti…';
        const parti = scansione ? t.map(p => ({ concetto: 'Pagina ' + p.s, pagine: [p.n] }))
          : o.concetti?.length ? dividi(t, o.concetti) : await dividiAI(t);
        lz.schermate = parti.map(x => ({ concetto: x.concetto, pagine: x.pagine, testo: '', livello: lz.livello, domande: [], vista: 0 })); lz.pos = 0; void salva(lz);
      }
      st.remove(); mostra(v, lz, lib, t, arriva);
    } catch (e) {
      // chi legge il testo prova più strade e alla fine dice «manca su Drive»: se intanto Drive è rimasto muto, la causa è quella
      st.textContent = 'Non riesco a preparare la lezione: ' + errore(e) + '.';
      v.corpo.append(h('button.btn.neutro', { type: 'button', onclick: () => { v.chiudi(); void apri(libroId, pag, o); } }, 'Prova di nuovo'));
    }
  }

  /** L4 (D5): dalle pagine confermate di «Studia» (file + pagina del file) ai numeri del libro (parti divise: segmentoDa); i concetti
   *  sono il `focus` della scheda nella banca (0 token per dividere), la lezione è legata alla scheda (padronanza). */
  async function daStudia(l: LibroRec, n: number[], s: SchedaS, focus?: string, o: OpzApri = {}): Promise<void> {
    await caricaMotoreStudio();   // Concetti.etichette: la stessa lettura del focus della padronanza («A, B (x, y)» = 2 concetti)
    return apri(l.id, n, { titolo: s.titolo, voce: s.id, concetti: Concetti.etichette(focus || ''), ...o });
  }

  /** Intervento 13 (16/12): dalla padronanza, la lezione della scheda sulle pagine confermate in «Studia», aperta sul concetto debole. */
  async function perConcetto(s: SchedaS, concetto: string, focus?: string): Promise<void> {
    if (!IN_ARTEFATTO) {   // L-B: nella PWA la lezione della scheda arriva da Claude; senza, lo si dice (non «scegli le pagine»)
      const z = tutte().find(q => q.voce === s.id && q.schermate.length);
      if (!z) { avviso(LEZIONE_IN_CLAUDE, 6000); return; }
      return apri(z.fileId, z.pagine, { id: z.id, concetto });
    }
    await caricaFontiStudio();
    const q = { chiave: s.id, titolo: s.titolo }, quando = (l: LibroRec) => l.lettureStudio?.[s.id]?.quando || 0;
    const l = Stato.tutti<LibroRec>('libro').filter(x => !x.deleted && FontiStudio.risolvi(x, q).stato === 'confermato').sort((a, b) => quando(b) - quando(a))[0];
    if (!l) { avviso('Scegli prima le pagine di questa scheda in «Studia»: la lezione usa quelle.', 6000); return; }
    const r = FontiStudio.risolvi(l, q);
    return daStudia(l, numeriLibro(l, r.intervalli), s, focus, { concetto });
  }

  /** R4 (16/12; scheda 2026-12-16-lezione-nel-piano.md, D1–D4 = a): dalla voce L1 di un piano intelligente, la lezione sulle pagine
   *  dell'unità, dopo la lettura. Libro = quello della Biblioteca con il PDF dell'unità; pagine del PDF → numeri del libro (segmentoDa).
   *  Legata alla voce (`piano`), non a una scheda: gli esiti restano qui (la padronanza la fanno i quiz dal libro). Alla chiusura il
   *  «Fine sessione» del timer con i minuti attivi di oggi (registro d'uso). */
  async function dalPiano(p: PkPiano, v: VocePiano): Promise<void> {
    const x = fonteUnita(p, v.sorgenteRef);   // 17/12: anche un piano nato dall'indice (pagine stampate → PDF)
    // 154 (17/12): la lezione già fatta per questa voce del piano (anche in Claude, arrivata col ponte) si riprende, con o senza PDF qui
    // 22/12: dopo «Ricalcola» la chiave cambia; senza il libro qui la si ritrova dalla stessa unità dello stesso piano (col libro bastano le pagine)
    const ns = x ? Array.from({ length: x.a - x.da + 1 }, (_, i) => x.base + x.da + i) : [], tu = tutte(), z = tu.find(q => q.piano === v.k)
      || tu.find(q => !!q.piano && unitaVoce(q.piano) === unitaVoce(v.k) && (!x || q.fileId === x.l.id && numeriOra(x.l, q, x.f.nome).join() === ns.join())) || (x && lezioneSu(x.l, ns)), id = z ? z.fileId : x?.l.id, n = z ? z.pagine : ns;
    if (!id || !n.length) { avviso(IN_ARTEFATTO ? 'Il PDF di questa unità non è nella Biblioteca: aggiungilo lì per fare la lezione.' : LEZIONE_IN_CLAUDE, 6000); return; }
    const fine = () => void caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(async () => { await Uso.salva(); const g = ymd(new Date()), l = z || tutte().find(q => q.piano === v.k), c = l ? chiaveLezione(l) : '';
      const sec = lezioniStudiate(g).get(g)?.get(c)?.[0] || 0;
      if (typeof Ripresi !== 'undefined') await Ripresi.aperto;   // un foglio alla volta
      if (sec >= 60) await PianiAI.adatta(A => void A.dopoTimer(v.k, sec / 60, c));
      if (sec >= 60 && richiamoLezione(v as VocePianoAI)) avviso('🧠 Lezione chiusa: ' + RICHIAMO_LEZIONE.min + ' minuti di richiamo a libro chiuso?', 10000, undefined, [{ testo: 'Richiamo', fn: () => conRichiamo(p as PkPianoAI, v as VocePianoAI) }]); }, () => undefined);
    return apri(id, n, { id: z?.id, titolo: z?.titolo || ((p as PkPianoAI).unita || []).find(u => u.uid === v.uid)?.titolo || v.t, piano: v.k, alChiudi: fine });
  }

  return { messaggio, idDi, pulisci, prendi, tutte, salva, nuova, livelloAI, chiedi, citazioni, controllo, dividi, condivise, chiediWind, apri, daStudia, perConcetto, dalPiano };
})();
