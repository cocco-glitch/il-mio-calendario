// 07-quizpiano.ts — 03/12: «Quiz» su una voce del piano, nel nuovo aspetto (chunk quiz-piano.js, al primo tocco).
// Prima apriva il vecchio «✨ Crea un quiz» (12 campi). Ora: in cima le domande già pronte, poi 5 modi per crearne di nuove
// (automatica, indice del libro, pagine scelte, PDF da aggiungere, quiz pronti su Drive). I primi tre finiscono nello stesso
// passo «Conferma»: libro, pagine, quante domande. I PDF aggiunti qui vanno nella Biblioteca e restano lì.

interface TrattoQuiz { id: string; nome: string; da: number; a: number; }
interface FonteQuizPiano { titolo: string; tratti: TrattoQuiz[]; }
/** Da dove si apre: una voce del piano, un libro della Biblioteca (Crea) o un argomento (Crea, assistente). */
interface CtxQuizPiano { t: string; mat: string; nome?: string; p?: PkPiano; v?: VocePiano; libro?: string; voce?: number; generico?: boolean; /** N75.1: da «Altri modi» si entra già nella schermata scelta */ modo?: 'indice' | 'manuale'; }

const QuizPiano = (() => {
  /** Le etichette di pagina del PDF; in Claude, oltre 10 MB, dai blocchi (PdfPezzi); senza blocchi null. */
  async function etichettePdf(b:Promise<FilePdf>,p:PdfLibro):Promise<Array<string|null>|null>{const et=async(d:Awaited<ReturnType<typeof TestoPdf.apri>>)=>{try{return await d.getPageLabels();}catch{return null;}};return b.then(x=>TestoPdf.con(x,et),async()=>{const pz=await paginaAPezzi(p,1);return pz?et(pz.doc):null;});}
  const MAX_PAGINE = 40, misure = new WeakMap<object, MappaPag | null>();
  const nudo = (t: string) => t.replace(/^\s*[\d.]+\s*/, '');   // titolo senza il numero del capitolo
  const nq = (s: string) => norm(s).replace(/\s+/g, ' ').trim();   // la norm globale + spazi compattati
  // U-052 (R10): l'unica sorgente; la materia si riconosce anche tra codice e nome (prima «FIS» ≠ «Fisica»: tutti i libri)
  const libriDi = (m: string) => { const t = libriScelta({ materia: m }), s = t.filter(l => stessaMateria(l.materia, m)); return s.length ? s : t; };
  /** Pagine PDF del libro intero (più file in fila) → pagine di ciascun file. Puro: testato nella suite. */
  function tratti(l: LibroRec, da: number, a: number): TrattoQuiz[] {
    let fine = 0;
    const seg = inFila(l).pdf.filter(f => f.id).map(f => { const base = f.segmentoDa ? f.segmentoDa - 1 : fine; fine = base + (f.pagine || 1e4); return { f, base, fine }; }).sort((x, y) => x.base - y.base);   // 23/12: inFila può mettere per primo il PDF dell'indice
    return seg.flatMap(({ f, base, fine: ultima }, i) => {
      const d = Math.max(da, base + 1), b = Math.min(a, seg[i + 1] ? seg[i + 1].base : ultima, ultima);
      return d <= b ? [{ id: f.id!, nome: f.nome, da: d - base, a: b - base }] : [];
    });
  }
  /** Una voce dell'indice → tratti, con i confini e la mappa già usati dalle fonti di studio. */
  function daVoceIndice(l: LibroRec, i: number): FonteQuizPiano | null {
    const r = FontiStudio.daIndice(l, i), q = MappaPagine.dallIndice(l.indice!, l.mappa, l.indice![i].capitolo);
    let t = r.intervalli.map(x => ({ id: (l.pdf.find(f => f.nome === x.file) || {} as PdfLibro).id!, nome: x.file, da: x.da, a: x.a })).filter(x => x.id);
    // 04/12: l'ultimo argomento non ha fine nell'indice: le sue prime 20 pagine (si correggono nel passo Conferma)
    // 26/12: solo se l'inizio c'è: con quella parte del libro tolta proponeva le pagine di un'altra
    if (!t.length && q && q.pdfDa && tratti(l, q.pdfDa, q.pdfDa)[0]) t = tratti(l, q.pdfDa, q.pdfDa + 19);
    return t.length ? { titolo: l.indice![i].capitolo, tratti: t } : null;
  }
  /** 04/12 (M1): pagine non trovate → mappa misurata dal PDF o una domanda, mai un vicolo cieco. */
  async function conMappa(l: LibroRec, i: number): Promise<FonteQuizPiano | null> {
    // 09/12: dalla Biblioteca (tasto Quiz di un argomento, tocco lungo) il chunk fonti-studio può non esserci ancora: daVoceIndice lo usa
    await caricaFontiStudio();
    l = Stato.prendi<LibroRec>(l.id) || l; const f = daVoceIndice(l, i); if (f) return f;
    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
    return daVoceIndice(await Biblioteca.assicuraMappa(l, undefined, i), i);
  }
  /** Proposta automatica: le pagine dell'unità del piano AI, se no la voce dell'indice con lo stesso titolo. */
  function automatica(p: PkPiano | undefined, v: VocePiano | undefined, mat: string, tit = v ? v.t : ''): FonteQuizPiano | null {
    const u = p && v && ((p as PkPianoAI).unita || []).find(x => x.uid === (v as VocePianoAI).uid);
    // 17/12: il PDF della Biblioteca anche se il piano lo conosce con un altro id
    // anche dall'indice: pagine stampate → PDF. 26/12: libro o parte che non c'è più = niente proposta (diceva «Indice» e poi si fermava): si sceglie dall'indice dei libri, o a mano
    if (u && u.fileId && u.pagine) { const t = trattoUnita(p, u as Required<UnitaAI>); return t.id === 'indice' ? null : { titolo: u.titolo, tratti: [t] }; }
    // N74.a: titolo identico (senza numero, maiuscole, accenti, punteggiatura), anche corto («DNA»); se ce l'hanno in più d'uno si sceglie dall'indice
    const id = (x: string) => nq(nudo(x)).replace(/[^\p{L}\d]+/gu, ' ').trim(), t = id(tit), ug = t ? libriDi(mat).flatMap(l => (l.indice || []).flatMap((x, i) => id(x.capitolo) === t ? [{ l, i }] : [])) : [];
    if (ug.length === 1) return daVoceIndice(ug[0].l, ug[0].i);
    return null;
  }
  async function testo(t: TrattoQuiz[], passo: (s: string) => void): Promise<string> {
    await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
    const out: string[] = []; let n = 0;
    for (const x of t) {
      if (n >= MAX_PAGINE) break;
      passo('Scarico «' + x.nome + '»…');
      // 17/12 allineamento 3: in Claude un PDF oltre 10 MB non arriva dal connettore: le stesse pagine dal testo salvato della stessa versione
      const b = await pdfOTesto(Biblioteca.file(x.id).then(r => r.blob), Biblioteca.pdfDi(x.id) || x, passo);
      for (const [i, s] of await pagineDi(b, x.da, Math.min(x.a, x.da + MAX_PAGINE - n - 1), passo)) { out.push('[p. ' + i + '] ' + s); n++; }
    }
    return out.join('\n');
  }
  // U-082: statistiche della domanda (record 'statq'), un solo punto per le due scelte qui sotto
  const st = (d: DomB) => { const x = Stato.prendi<StatQ>('sq-' + d.id); return x && !x.deleted && x.n ? x : null; };
  /** U-082 (09/12): ripassi e voci senza livello: prima le domande mai viste, poi le sbagliate l'ultima volta (come ComponiQuiz). */
  function daRifare(r: { domande: DomB[] }): { domande: DomB[]; viste: number } {
    const viste = r.domande.filter(st).length, mai = r.domande.filter(d => !st(d)), errate = r.domande.filter(d => st(d) && !st(d)!.esito);
    return { domande: [...mai, ...errate], viste };
  }
  const BLOOM = ['', 'richiamo', 'comprensione', 'applicazione', 'analisi'];
  /** U-082 resto (13/12, docs/scouting/2026-12-13-quiz-per-livello.md, scelte dell'utente): n domande per la voce di livello L.
   *  Fascia in testa (L1 Bloom 1–2, L2 2–3, L3 3–4, L4 4 poi 3) fino al 70%; il resto da altri livelli, i più vicini prima, alternati
   *  alla fascia (quiz misti, Agarwal 2019); se la fascia ne ha poche, il ripiego riempie. In ogni gruppo: mai viste, sbagliate,
   *  giuste (la più vecchia prima). Livello = Neuro.bloom, lo stesso del record qdom; `stimate` = della fascia senza livello scritto.
   *  Puro: test/quizlivello.mjs. */
  // 157 fase 4: `F` > L = sessione L–F di un'unità breve: la fascia va da Bloom L a F (L4 = 4), i livelli si alternano
  function perLivello(dom: DomB[], L: number, n = 20, F = L) {
    const r = F > L, a = r || L < 4 ? L : 4, b = r ? F : L < 4 ? L + 1 : 3, c = r ? (a + b) / 2 : L < 4 ? L + .5 : 3.75, nl: number[] = [];
    const x = dom.map((d, i) => { const v = Neuro.bloom(d), s = st(d); return { d, i, v, k: Math.abs(v - c), f: (v - a) * (v - b) <= 0, s: s ? s.esito ? 2 : 1 : 0, u: s ? s.ultima : '' }; });
    type X = typeof x[0];
    const ord = (p: X, q: X) => p.s - q.s || (p.u < q.u ? -1 : p.u > q.u ? 1 : 0) || p.i - q.i;
    if (r) x.filter(z => z.f).sort(ord).map(y => y.k = (nl[y.v] = -~nl[y.v]) * 9 + y.v);   // turni: un livello per volta
    const A = x.filter(y => y.f).sort((p, q) => p.s - q.s || p.k - q.k || ord(p, q)), B = x.filter(y => !y.f).sort((p, q) => p.k - q.k || p.v - q.v || ord(p, q));
    const nf = Math.min(A.length, Math.max(Math.ceil(n * .7), n - B.length)), nb = Math.min(B.length, n - nf), t = nf + nb, out: DomB[] = [];
    for (let j = 0, ia = 0, ib = 0; j < t; j++) out.push(ib < nb && Math.floor((j + 1) * nb / t) > ib ? B[ib++].d : A[ia++].d);   // ripiego sparso
    return { domande: out, fascia: nf, stimate: A.slice(0, nf).filter(y => y.v !== Number(y.d.bloomLevel)).length, a, b };
  }
  const voce = (titolo: string, sotto: string, via: () => void, eti?: string) => h('button.voce-lista', { type: 'button', onclick: via, 'aria-label': eti || null },
    h('span.voce-corpo', null, h('span.voce-titolo', null, titolo), h('span.voce-sotto', null, sotto)));

  /** Le domande già pronte di una voce, da fare in più modi. `vai` chiude il foglio e parte, `rifai` lo ridisegna dopo «Elimina». */
  function pronti(p: PkPiano, v: VocePiano, vai: (f: () => void) => () => void, rifai: () => void): HTMLElement[] {
    // U-082 resto: livello della voce (L1–L4); i ripassi (livello 1 per costruzione) restano «nuove o sbagliate»
    const L = !(v as VocePianoAI).isRipassoFSRS && Number((v as VocePianoAI).livelloCognitivo) || 0, LF = L && Math.max(L, Number((v as VocePianoAI).livelloFino) || L), LT = 'L' + L + (LF > L ? '–L' + LF : '');
    return [...CreaQuiz.sessioniDalPiano(p, v).filter(x => x.domande.length).map(x => voce('▶ ' + x.microstep, x.domande.length + '/' + x.richieste + ' pronte · banca ' + x.disponibili, vai(() => CreaQuiz.sessione(p, v, x)),
        'Avvia sessione ' + x.microstep + ' con ' + x.domande.length + ' di ' + x.richieste + ' domande pronte; banca ' + x.disponibili)),
      ...quizUnita(p, v as VocePianoAI).flatMap(r => { const x = daRifare(r), y = L > 0 && L < 5 ? perLivello(r.domande, L, 20, LF) : null, f = y && y.fascia, n = y && y.domande.length, torna = () => { /* U-078: «Chiudi» torna al piano, non a «Quiz creati in app» */ };
        // U-082: voce L1–L4 con più di 20 domande → 20 per livello; se no, dopo il primo giro prima le mai viste, poi le sbagliate; il quiz intero resta
        const rr = ([y && n! < r.domande.length ? ['Livello ' + LT, ' · ' + LT, n + ' domande: ' + f + ' di ' + BLOOM[y.a] + (LF > L ? '–' : ' o ') + BLOOM[y.b] + (f! < n! ? ', ' + (n! - f!) + ' di altri livelli' : '')
            + (y.stimate ? ' · ' + y.stimate + ' a livello stimato' : ''), vai(() => CreaQuiz.tentativo(r, y.domande, 'neuro', torna))]
          : x.viste && x.domande.length ? ['Nuove o sbagliate', ' · nuove o sbagliate', x.domande.length + ' di ' + r.domande.length + ': prima le mai viste, poi le sbagliate', vai(() => CreaQuiz.tentativo(r, x.domande, 'neuro', torna))] : null,
          ['Tutto il quiz', '', 'Domande: ' + r.domande.length, vai(() => CreaQuiz.apri(r, torna))]].filter(Boolean)) as [string, string, string, () => void][];
        // allineamento U-082 (⭐ tasti multifunzione): tieni premuto un quiz → le stesse righe, Esporta (anche in «Quiz creati in app») ed Elimina in fondo
        const m = (): VoceLungo[] => [...rr.map(([t, , , g]) => ({ t, f: g })),
          { t: 'Esporta quiz', ic: 'carica', f: () => QuizApp.esporta(r.domande, 'tutti', r.titolo, Dominio.archetipoMateria(r.materia)) },
          { t: 'Elimina…', ic: 'cestino', pericolo: true, f: () => void chiedi('Eliminare «' + r.titolo + '»?', [{ testo: 'Elimina', valore: '1', pericolo: true }]).then(z => { if (z) { Stato.elimina(r.id); void ArchivioQuiz.migra(); rifai(); } }) }];
        return rr.map(([, e, s, g]) => lungo(voce('▶ ' + r.titolo + e, s, g), m, r.titolo)); })];
  }

  /** N75.1: col layout nuovo una voce del piano apre «Crea» (07-rami11crea.ts); qui restano indice, pagine e conferma. */
  const crea = (p?: PkPiano, v?: VocePiano) => void caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined').then(() => CreaRami.apri(p, v), (e: Error) => avviso(e.message));
  const apri = (p: PkPiano, v: VocePiano) => rami() ? crea(p, v) : diVoce(p, v);
  const diVoce = (p: PkPiano, v: VocePiano, x: Partial<CtxQuizPiano> = {}) => con({ t: v.t, mat: p.vincoliAI?.materiaCodice || materiaDi(v.k), p, v, ...x });
  const modo = (m: 'indice' | 'manuale', p?: PkPiano, v?: VocePiano) => p && v ? diVoce(p, v, { modo: m }) : con({ t: 'Quiz', mat: '', generico: true, modo: m });
  /** Fuori dal piano (Crea, assistente): stesso foglio, senza le domande già pronte del piano. */
  const daLibro = (l: LibroRec, t?: string) => con({ t: t || l.nome, mat: l.materia, libro: l.id, generico: !t });
  const daVoce = (l: LibroRec, i: number, p?: PkPiano, v?: VocePiano) => p && v ? diVoce(p, v, { libro: l.id, voce: i }) : con({ t: l.indice![i].capitolo, mat: l.materia, libro: l.id, voce: i });
  const perArgomento = (t: string, nome?: string) => con({ t, mat: '', nome });
  function con(c: CtxQuizPiano): void {
    if (rami()) { if (typeof CreaRami === 'undefined') { void caricaChunk('crea-rami.js', () => typeof CreaRami !== 'undefined').then(() => con(c), (e: Error) => avviso(e.message)); return; } CreaRami.stili(); }
    const R = rami() && typeof CreaRami !== 'undefined' ? CreaRami : null;
    const PIU: [string, string][] = rami() ? [['+', 'Aggiungi un PDF…']] : [];
    const { p, v, mat } = c, corpo = h('div.modulo.crea.qp');
    const stato = h('div.tenue.piccolo', { role: 'status', 'aria-live': 'polite' });
    const letti = new Set<string>();   // R3: libri di cui si è già provato a estrarre l'indice in questo foglio
    const prova = (f: () => Promise<unknown> | unknown) => Promise.resolve().then(f).catch((e: any) => { stato.textContent = '⚠️ ' + (e && e.message || e); });
    const vai = (f: () => void) => () => { fg.chiudi(); f(); };
    const parti = () => c.modo === 'manuale' ? manuale() : indice(c.generico ? '' : c.t);
    const indietro = (g = vai(() => crea(p, v))) => h('button.btn-testo.crea-indietro', { type: 'button', onclick: rami() ? g : inizio }, rami() ? '‹ Indietro' : '‹ Tutti i modi');
    // U-074: niente materia «Studio» d'ufficio: quella del piano, poi quella del libro delle pagine scelte; vuota = la sceglie lo studente
    const diLibro = (f?: FonteQuizPiano) => { const l = f && Stato.tutti<LibroRec>('libro').find(x => !x.deleted && (x.pdf || []).some(d => d.id && f.tratti.some(t => t.id === d.id))); return l ? nomeMateria(l.materia) || l.materia || l.nome : ''; };
    const base = (f?: FonteQuizPiano) => ({ ...(p && v ? { pianoId: p.id, voceId: v.k } : {}), materia: c.nome || nomeMateria(mat) || diLibro(f) });
    // N75.1: nel layout nuovo si riparte dall'ultimo libro usato su questo dispositivo, e fino a 4 libri si vedono tutti (un tocco invece di due)
    const primo = (ls: LibroRec[]) => (ls.find(l => l.id === c.libro) || R && ls.find(l => l.id === localStorage.getItem('imc-crea-libro')) || ls[0]).id;
    const pagine = (f: FonteQuizPiano) => f.tratti.map(x => x.nome + ' ' + pagTesto(x.da, x.a)).join(' + ');

    function inizio(): void {
      if (rami()) { corpo.append(stato); parti(); return; }   // N75.1: niente elenco dei modi, sta in «Crea»
      svuota(corpo); stato.textContent = '';
      // U-031: i quiz restano legati all'unità del piano AI (uid, o terzo pezzo di «COD~pid~uid~L…»): «Ricalcola» rinumera le voci
      const fatti = p && v ? quizUnita(p, v as VocePianoAI) : [], pr = p && v ? pronti(p, v, vai, inizio) : [], au = c.libro ? null : automatica(p, v, mat, c.t);
      corpo.append(h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, c.t),
        ...(pr.length ? [h('div.tenue.piccolo', null, 'Pronti'), h('div.gruppo', null, pr)] : []),
        h('div.tenue.piccolo', null, 'Crea nuove domande'),
        h('div.gruppo', null,
          // 04/12 (intervento 3): senza pagine note, «Automatica» apre l'indice filtrato sull'argomento (il vecchio modulo solo senza indici)
          // U-074: con un libro senza indice si scelgono le pagine
          // 18/12 (Fase 1, 145.4): senza libri «Automatica» non compare più (apriva il modulo libero «Crea un quiz», tolto): resta «Aggiungi PDF»
          c.libro || (!au && !libriDi(mat).length) ? null : voce('Automatica', au ? pagine(au) : libriDi(mat).some(l => (l.indice || []).length) ? 'Cerco «' + c.t + '» nell’indice dei tuoi libri' : 'Scegli le pagine del libro: il resto lo faccio io',
            au ? () => conferma(au) : libriDi(mat).some(l => (l.indice || []).length) ? () => indice(c.t) : () => manuale()),
          voce('Dall’indice del libro', 'Scegli il capitolo: le pagine le trovo io', () => indice()),
          voce('Scelgo io le pagine', 'Un libro della Biblioteca, da pagina a pagina', () => manuale()),
          voce('Aggiungi PDF', 'Da Drive o dal dispositivo, anche più file', aggiungi),
          // 19/12 (Fase 1, 145.4, scelta dell'utente): «Da un appunto» al posto di «Quiz già pronti su Drive», che resta in Crea › Quiz
          p ? voce('Da un appunto', 'Il testo di un tuo appunto, quiz legato a questa voce', () => appunti()) : null), stato);
      if (fatti.length && (!navigator.webdriver || (window as unknown as { __aiutiAuto?: boolean }).__aiutiAuto)) setTimeout(() => conAiuti(() => Aiuti.uno('lungoquizvoce'), true), 700);
    }
    /** 19/12 (Fase 1, 145.4): quiz da un appunto, legato alla voce del piano (pianoId, voceId). Prima gli appunti della voce;
     *  con l'AI CreaQuiz.daTesto, senza chiave i completamenti locali di CreaQuiz.leggero. */
    function appunti(): void {
      const corto = (t: string) => { const x = t.replace(/^[\s#>*-]+/gm, '').replace(/\s+/g, ' ').trim(); return x.length > 60 ? x.slice(0, 59) + '…' : x; };
      const aps = Appunti.tutti().filter(a => (a.testo || '').trim());
      if (!aps.length) { stato.textContent = 'Nessun appunto con del testo: scrivilo in Appunti, poi torna qui.'; return; }
      // 19/12: «di questa voce» anche dopo «Ricalcola», che rinumera le voci: stesso uid (terzo pezzo di «COD~pid~uid~L…»), come i quiz (U-031)
      const k = v?.k, vu = v && (v as VocePianoAI).uid, sua = (a: Appunto) => !!k && !!a.sub && (a.sub === k || !!vu && a.sub.split('~')[2] === vu);
      const ord = [...aps.filter(sua), ...aps.filter(a => !sua(a))].slice(0, 40);
      svuota(corpo); stato.textContent = '';
      corpo.append(indietro(), h('div.gruppo', null, ord.map(a => voce(a.titolo || 'Appunto senza titolo',
        (sua(a) ? 'Di questa voce · ' : '') + corto(a.testo),
        vai(() => { const b = base();
          if (IA.unaChiave && !Dominio.senzaAI()) CreaQuiz.daTesto({ ...b, materia: b.materia || 'Generale', argomento: a.titolo || c.t, testoIncollato: a.testo });
          else CreaQuiz.leggero({ ...b, titolo: a.titolo || c.t, appunto: a.id }); })))), stato);
    }
    function indice(argomento = ''): void {
      // R3 (20/12): libro appena aggiunto, senza indice (quello da cui si parte, o fino a 3 se nessuno ce l'ha): lo si estrae qui con la
      // regola della Biblioteca, come fa Crea piano (0 token). Una volta per libro: se il PDF non ha indice si sceglie a mano.
      const ls = libriDi(mat).filter(l => (l.indice || []).length), senza = libriDi(mat).filter(l => !(l.indice || []).length && l.pdf.some(f => f.id) && !letti.has(l.id));
      const daLeggere = senza.filter(l => l.id === c.libro).concat(ls.length ? [] : senza.filter(l => l.id !== c.libro)).slice(0, 3);
      if (daLeggere.length) { void prova(async () => { await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
        for (const l of daLeggere) { letti.add(l.id); stato.textContent = 'Leggo l’indice di «' + l.nome + '»…'; await Biblioteca.estraiIndice(l).catch(() => []); }
        stato.textContent = libriDi(mat).some(l => (l.indice || []).length) ? '' : 'Non trovo l’indice nel PDF: scegli tu le pagine.'; if (!stato.textContent) indice(argomento); }); return; }
      if (!ls.length && rami()) { manuale(); return; }
      if (!ls.length) { stato.textContent = 'Nessun libro con l’indice letto: aprilo nella Biblioteca, oppure scegli tu le pagine.'; return; }
      // R-8.3 (SCOUT 8, 20/12): l'intervallo dell'argomento come nella scheda Indice e nel lettore (pagineArgomento), non la sola pagina d'inizio
      if (typeof IndiceArgomenti === 'undefined') { void prova(() => caricaChunk('indice-libro.js', () => typeof IndiceArgomenti !== 'undefined').then(() => indice(argomento))); return; }
      svuota(corpo);
      const lista = h('div.gruppo.qp-indice'), nota = h('div.tenue.piccolo', { role: 'status' });   // U-156: argomento non trovato, detto (sparisce cambiando libro o ricerca)
      const sel = selettore(ls.map(l => [l.id, nomiLibri(ls)(l)] as [string, string]).concat(PIU), primo(ls), () => { sel.value === '+' ? aggiungi() : via(); });
      const cerca = h('input', { type: 'search', placeholder: 'Cerca un capitolo', 'aria-label': 'Cerca nell’indice del libro', oninput: () => via() }) as HTMLInputElement;
      const vicini = h('div'), via = () => { nota.textContent = ''; svuota(vicini); disegna(); };
      const libri = R && ls.length > 1 && ls.length < 5 ? h('div.chips', { role: 'group', 'aria-label': 'Libro' }, [...sel.options].map(o => h('button.chip', { type: 'button', value: o.value, style: { minHeight: '44px' }, onclick: () => { sel.value = o.value; sel.dispatchEvent(new Event('change')); } }, o.text))) : null;
      const riga1 = (l: LibroRec, i: number, nome = '') => { const x = l.indice![i]; return voce(x.capitolo + nome, pagineArgomento(l.indice!, i, IndiceArgomenti.fine(l.indice!, i), l), () => prova(async () => { stato.textContent = ''; if (R) localStorage.setItem('imc-crea-libro', l.id); const f = await conMappa(l, i); if (f) conferma(f);
        // R3: niente più «riprova» che riporta alla stessa domanda: si passa alle pagine scelte a mano, con lo stesso libro
        else { manuale(l.id); stato.textContent = 'Non trovo nel PDF le pagine di «' + x.capitolo + '»: scrivi da quale a quale pagina.'; } })); };
      // N74.a: capitolo sicuro → già cercato, nel suo libro; se no i più vicini in alto e sotto l'indice intero, mai una riga sola che può essere sbagliata
      if (argomento) { const { sicuro, v } = IndiceArgomenti.vicini(argomento, ls), dove = nomiLibri(ls);
        if (v.length) sel.value = v[0].l.id;
        if (sicuro) cerca.value = nudo(v[0].l.indice![v[0].i].capitolo);
        else nota.textContent = v.length ? 'Non sono sicuro di quale capitolo parla di «' + argomento + '»: in alto i più vicini, sotto tutto l’indice.'
          : 'Nessun capitolo di questo libro parla di «' + argomento + '»: scegli dall’indice o cerca un’altra parola.';
        if (!sicuro && v.length) vicini.append(h('div.gruppo.qp-indice.qp-vicini', null, v.slice(0, 4).map(x => riga1(x.l, x.i, ls.length > 1 ? ' · ' + dove(x.l) : '')))); }
      function disegna(): void {
        const l = ls.find(x => x.id === sel.value)!, q = nq(cerca.value); libri?.querySelectorAll('button').forEach(b => { const s = b.value === l.id; b.classList.toggle('attivo', s); b.setAttribute('aria-pressed', String(s)); });
        svuota(lista); if (indiceVecchio(l)) lista.append(h('div.tenue.piccolo', { role: 'status', style: { padding: '10px 14px' } }, AVVISO_VERSIONE));   // U-204
        lista.append(...l.indice!.map((x, i) => ({ x, i })).filter(({ x }) => !q || nq(x.capitolo).includes(q))
          .sort((a, b) => +(nq(nudo(b.x.capitolo)) === q) - +(nq(nudo(a.x.capitolo)) === q)).map(({ i }) => riga1(l, i)));
        // N75.1: un argomento scritto a parole proprie («Crea › Un argomento» di prima) trova i più vicini in tutti i libri
        if (q && rami() && !lista.querySelector('.voce-lista')) lista.append(...IndiceArgomenti.vicini(cerca.value, ls).v.slice(0, 4).map(x => riga1(x.l, x.i, ls.length > 1 ? ' · ' + nomiLibri(ls)(x.l) : '')));
        if (!lista.querySelector('.voce-lista')) lista.append(h('div.tenue.piccolo', { style: { padding: '10px 14px' } }, 'Nessun capitolo con queste parole.'));
      }
      corpo.append(indietro(), libri || h('div.gruppo', null, riga('Libro', sel)), nota, cerca, vicini, lista, stato); disegna();
    }
    function manuale(scelto?: string): void {
      const ls = libriDi(mat); if (!ls.length) { aggiungi(); return; }
      svuota(corpo); stato.textContent = '';   // R1: come alle righe 111 e 155; dopo «Aggiungi PDF» restava «Leggo N PDF…»
      const sel = selettore(ls.map(l => [l.id, nomiLibri(ls)(l)] as [string, string]).concat(PIU), scelto || primo(ls), () => { sel.value === '+' ? aggiungi() : void nota(); });
      const num = (eti: string) => h('input', { type: 'number', min: '1', inputmode: 'numeric', 'aria-label': eti }) as HTMLInputElement, da = num('Dalla pagina'), a = num('Alla pagina');
      const testoNota = h('div.tenue.piccolo'), lib = () => ls.find(l => l.id === sel.value)!;
      // allineamento 2 (11/12): la misura in memoria vale per QUELL'elenco di PDF del record (un salvataggio, quindi una versione nuova,
      // crea un elenco nuovo; prima la chiave era il libro: dopo una versione nuova restava la misura vecchia)
      const mappa = () => { const m = lib().mappa || misure.get(lib().pdf); return m && m.tratti.length ? m : null; };
      // Libro appena aggiunto, senza mappa: le etichette di pagina del primo PDF dicono già i numeri stampati (solo in memoria).
      const nota = () => prova(async () => {
        const l = lib(), f = l.pdf.find(x => x.id), k = l.pdf;
        if (!mappa() && f && !misure.has(k)) { misure.set(k, null); await caricaChunk('biblioteca.js', () => typeof Biblioteca !== 'undefined');
          // 17/12 allineamento 3: in Claude, oltre 10 MB, le etichette dai blocchi del PDF; senza blocchi restano le pagine del PDF
          const e = await etichettePdf(Biblioteca.file(f.id!).then(r => r.blob), f); misure.set(k, e && MappaPagine.daEtichette(e)); }
        if (l === lib()) testoNota.textContent = mappa() ? 'Pagine stampate sul libro.' : 'Pagine del PDF (mappa del libro non pronta).';
      });
      const avanti = () => nota().then(() => {
        const x = da.valueAsNumber, y = a.valueAsNumber || x, m = mappa();
        if (!(x >= 1) || y < x) { stato.textContent = 'Indica da che pagina a che pagina.'; return; }
        const pa = m ? MappaPagine.aPdf(m, x) : x, pb = m ? MappaPagine.aPdf(m, y) : y;
        const t = pa != null && pb != null ? tratti(lib(), pa, pb) : [];
        if (!t.length) { stato.textContent = 'Queste pagine non sono nel libro.'; return; }
        conferma({ titolo: lib().nome + ', ' + pagTesto(x, y), tratti: t });
      });
      corpo.append(indietro(), h('div.gruppo', null, riga('Libro', sel), riga('Dalla pagina', da), riga('Alla pagina', a)), testoNota,
        h('div.bottoni', null, h('button.btn', { type: 'button', onclick: avanti }, 'Avanti')), stato); nota();
    }
    function aggiungi(): void {
      svuota(corpo);
      const ui = caricaBibliotecaUI;
      const fatto = (r: { ids: string[]; note: string[] }) => {
        if (r.note.length) avviso(r.note.join('. ') + '.');
        const ls = libriDi(mat), l = r.ids.map(id => ls.find(x => x.pdf.some(f => f.id === id))).find(Boolean);   // U-052: il primo file aggiunto, non il libro più recente
        if (l) manuale(l.id); else stato.textContent = 'Nessun PDF aggiunto.';
      };
      const file = h('input', { type: 'file', accept: 'application/pdf', multiple: true, hidden: true, onchange: () => prova(async () => {
        const fs = Array.from(file.files || []); file.value = ''; if (!fs.length) return;
        await ui(); const r = await BibliotecaUI.daDispositivo(fs, mat, '', undefined, undefined, stato); if (r.perche) avviso(r.perche, 9000); fatto(r);
      }) }) as HTMLInputElement;
      corpo.append(indietro(), h('div.tenue.piccolo', null, 'Vanno nella Biblioteca' + (mat ? ' (' + (nomeMateria(mat) || mat) + ')' : '') + ' e restano pronti per altri quiz.'),
        h('div.bottoni', null, file, h('button.btn', { type: 'button', onclick: () => file.click() }, 'Dal dispositivo'),
          h('button.btn.neutro', { type: 'button', onclick: () => prova(async () => { await ui(); const r = await BibliotecaUI.daDrive(mat, '', (n, tot) => { stato.textContent = 'Aggiungo ' + (n + 1) + ' di ' + tot + '…'; }); if (r.rimasti) avviso(BibliotecaUI.fuori(r), 9000); fatto(r); }) }, 'Da Drive')), stato);
    }
    function conferma(f: FonteQuizPiano): void {
      svuota(corpo);
      const pag = f.tratti.reduce((s, x) => s + x.a - x.da + 1, 0);
      const n = h('input', { type: 'number', min: '1', max: '60', inputmode: 'numeric', value: String(Math.min(30, Math.max(6, pag * 2))), 'aria-label': 'Quante domande' }) as HTMLInputElement;
      // 22/12 (B, sì dell'utente): fino a 3 domande di collegamento, al posto di altrettante multiple; solo quando il quiz lo scrive l'AI
      const ai = IA.unaChiave && !Dominio.senzaAI(), col = selettore([['0', 'Nessuno'], ['1', '1'], ['2', '2'], ['3', '3']], '0'), prob = selettore([['0', 'Nessuno'], ['1', '1'], ['2', '2'], ['3', '3']], '0');   // M3: anche problemi con calcolo
      // U-086: aperto dal solo libro, il quiz prende il nome del capitolo (o «Libro, pp. …»), non quello del libro
      const tit = c.generico ? f.titolo : c.t;
      const via = (scrivo: boolean) => () => prova(async () => {
        const q = Math.min(60, Math.max(1, Math.round(n.valueAsNumber) || 12)), t = (await testo(f.tratti, s => { stato.textContent = s; })).slice(0, IA.gemini || IA.claude ? 120000 : 22000);   // 17/12: col piano Claude quanto Gemini (BUDGET_CLAUDE)
        if (!t.replace(/\[p\. \d+\]/g, '').trim()) throw new Error('queste pagine non hanno testo leggibile: fai prima l’OCR dalla Biblioteca');
        fg.chiudi();
        if (scrivo || !ai) { CreaQuiz.leggero({ titolo: tit, testo: t, ...base(f) }); return; }
        const mcq = Math.round(q * 2 / 3), nAbb = Math.min(mcq, +col.value), nNum = Math.min(mcq - nAbb, +prob.value), b = base(f);
        void CreaQuiz.avvia({ ...b, materia: b.materia || 'Generale', argomento: tit, cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: f.titolo, fonti: [], testoIncollato: t, nMcq: mcq - nAbb - nNum, nFill: q - mcq, nAbb, nNum, carte: !!R && R.cosa().carte, minuti: v && (v as VocePianoAI).min });
      });
      if (ai && R) corpo.append(R.tasti(() => { /* vale al «Genera» */ }));
      corpo.append(indietro(parti), h('div.gruppo', { style: { padding: '12px 14px' } }, h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, f.titolo),
        h('div.tenue.piccolo', null, pagine(f) + (pag > MAX_PAGINE ? ' · leggo le prime ' + MAX_PAGINE : ''))),
        h('div.gruppo', null, riga('Domande', n), ai ? riga('Di cui Collegamento', col) : null, ai ? riga('Di cui con calcolo', prob) : null),
        h('div.bottoni', null, h('button.btn', { type: 'button', onclick: via(false) }, 'Genera il quiz'), h('button.btn.neutro', { type: 'button', onclick: via(true) }, 'Le scrivo io')), stato);
    }
    const fg = foglio({ titolo: c.modo && c.generico ? c.modo === 'indice' ? 'Un capitolo' : 'Pagine scelte da me' : 'Quiz · ' + (v ? Studio.etichetta(v.k) : c.t), corpo });
    // 04/12 (A2): dalla voce dell'indice della Biblioteca si va diretti alla conferma (pagine dalla mappa del libro)
    const lv = c.voce != null ? Stato.prendi<LibroRec>(c.libro || '') : undefined;
    if (lv) prova(async () => { const f = await conMappa(lv, c.voce!).catch((e: unknown) => { console.warn('Quiz dal capitolo', e); return null; }); if (f) conferma(f); else { inizio(); stato.textContent = 'Non trovo nel PDF le pagine di «' + c.t + '»: scegli un altro modo.'; } }); else inizio();   // mai un foglio vuoto, e il perché (26/12)
  }
  return { tratti, automatica, pronti, modo, apri, daLibro, daVoce, perArgomento, interni: { perLivello, daRifare, testo, daVoceIndice } };
})();
