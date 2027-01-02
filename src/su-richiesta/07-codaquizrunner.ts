// ============================================================
// 07-codaquizrunner.ts - P0-B: percorso verticale testo/PDF testuale -> router AI -> checkpoint.
// Il runner e' strettamente sequenziale. Quote, 429, cooldown e failover appartengono solo a IA.chiedi.
// Nessun OCR: un PDF senza testo viene dichiarato e resta fuori dalla generazione.
// ============================================================

interface SpecificaGenerazioneQuiz {
  quantita: number;
  materia?: string;
  argomento?: string;
  step?: string;
  microstep?: string;
  codiceMateria?: string;
  /** Fusione F4: entrambi / essenziali / raffinamento (CategoriaQuiz); senza, la preferenza ricordata. */
  categoria?: CategoriaQ;
  archetipo?: string;
  maxPerBatch?: number;
  maxCaratteriFonte?: number;
  /** A1 (facoltativi): pagine dell'unità del piano (numerazione del file) e file d'origine; le scrive CodaQuiz.lavoriDaPiano. */
  pagineDa?: number; pagineA?: number; fileId?: string; fileNome?: string;
  /** 05/12: piano AI d'origine; a lavoro completato le domande diventano il quiz dell'unità (microstep = uid). */
  pianoId?: string;
  /** Allineamento U-082 (13/12): livello più alto che il piano chiede all'unità (3–4); lo scrive CodaQuiz.lavoriDaPiano. */
  livello?: number;
  /** 16/12 notte («Prepara la giornata»): a lavoro innestato le domande pronte diventano flashcard (CodaQuizQualita.innestaUnita). */
  carte?: boolean;
}
interface DocumentoPdfQuiz { id: string; nome?: string; versione: string; pagine: PaginaSorgenteQuiz[]; }
/** Una fonte del piano per la coda: id stabile, il PDF del libro (nome, versione, copia su Drive) e come scaricarlo (17/12). */
interface FonteQuiz { id: string; pdf: PdfLibro; scarica: () => Promise<FilePdf>; }
interface EsitoPassoCodaQuiz { esito: 'occupato' | 'vuoto' | 'checkpoint' | 'completato' | 'rimandato'; lavoro?: LavoroQuiz; prossimoTentativoIl?: number; errore?: string; transitorio?: boolean;
  /** 14/12 fusione F2: con più passi in parallelo (avanzaN), l'esito di ognuno. */ tutti?: EsitoPassoCodaQuiz[]; }
interface DipendenzeRunnerQuiz {
  soloLavori?:string[];
  /** 14/12 F2: passi insieme in avanzaN (i test lo fissano; altrimenti IA.paralleli, o 1 con `chiama` iniettato). */ paralleli?: number;
  chiama?: (messaggi: Array<{ role: string; content: string }>, opzioni: { maxOut: number; tronca: false; archetipo?: string }) => Promise<{ j: unknown; prov: string; modello: string }>;
  ora?: () => number;
  /** testo di avanzamento per i lavori «Crea quiz» */
  passo?: (t: string) => void;
}

const CodaQuizRunner = (() => {
  const parole = (s: string): string[] => (String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]{3,}/g) || []);
  const compatta = (s: string) => String(s || '').replace(/\s+/g, ' ').trim();
  const intero = (v: unknown, min: number, max: number, ripiego: number) => Math.max(min, Math.min(max, Math.floor(Number(v)) || ripiego));
  /** Indicazioni al generatore: step e microstep; con un'unità che il piano porta a L3–L4, anche la forma delle domande.
   *  Allineamento U-082 (13/12): le domande pronte erano 77% richiamo e 8% applicazione (piano-spedizione.md, criterio 5): le voci L3/L4
   *  vivevano di ripiego. Regola sulla forma della domanda, mai su una fonte o una materia (⭐ universalità). */
  function indicazioni(sp: SpecificaGenerazioneQuiz): string {
    const L = Number(sp.livello);
    return [sp.step, sp.microstep].filter(Boolean).join(' · ') + (L >= 3 ? (sp.step || sp.microstep ? '\n' : '') + 'Il piano porta questa unità al livello L' + Math.min(4, Math.floor(L))
      + ' (applicazione): almeno un terzo delle domande di tipo Applicativo o Problema, cioè un caso, un esempio o un calcolo nuovo da risolvere con le pagine fornite.' : '');
  }
  function specifica(o: SpecificaGenerazioneQuiz): SpecificaGenerazioneQuiz {
    return { quantita: intero(o && o.quantita, 1, 200, 30), materia: compatta(o && o.materia || '') || undefined,
      argomento: compatta(o && o.argomento || '') || undefined, step: compatta(o && o.step || '') || undefined,
      microstep: compatta(o && o.microstep || '') || undefined, codiceMateria: compatta(o && o.codiceMateria || '').toUpperCase() || undefined,
      archetipo: compatta(o && o.archetipo || '') || undefined, maxPerBatch: intero(o && o.maxPerBatch, 1, 8, LOTTO_DOMANDE),
      maxCaratteriFonte: intero(o && o.maxCaratteriFonte, 2000, 24000, 12000), categoria: CategoriaQuiz.valida(o && o.categoria || CategoriaQuiz.attuale()), ...(o && o.pianoId ? { pianoId: compatta(o.pianoId).slice(0, 80) } : {}), ...(o && o.carte ? { carte: true } : {}) };
  }
  function pagineTesto(testo: string, max = 5000): PaginaSorgenteQuiz[] {
    const ps = String(testo || '').replace(/\r/g, '').split(/\n\s*\n/).map(compatta).filter(Boolean), out: PaginaSorgenteQuiz[] = [];
    let blocco = '';
    const salva = () => { if (blocco) { out.push({ n: out.length + 1, testo: blocco }); blocco = ''; } };
    for (const p of ps.length ? ps : [compatta(testo)]) {
      if (p.length > max) {
        salva(); for (let i = 0; i < p.length; i += max) out.push({ n: out.length + 1, testo: p.slice(i, i + max) });
      } else if (!blocco || blocco.length + p.length + 2 <= max) blocco += (blocco ? '\n\n' : '') + p;
      else { salva(); blocco = p; }
    }
    salva(); return out;
  }
  async function creaDaTesto(account: string, testo: string, o: SpecificaGenerazioneQuiz, id?: string): Promise<LavoroQuiz> {
    const pulito = String(testo || '').trim(); if (!pulito) throw new Error('incolla del testo prima di creare la coda');
    const sp = specifica(o), versione = 'sha256:' + sha256Hex(pulito), pagine = pagineTesto(pulito);
    return CodaQuiz.aggiungi(account, { tipo: 'testo', id: id || 'testo-' + versione.slice(7, 19), versione }, sp as unknown as Record<string, unknown>, Date.now(), { pagine, pagineVuote: 0 });
  }
  async function creaPianoDaTesto(account: string, testo: string, o: SpecificaGenerazioneQuiz, piano: PianoQuantitaQuiz, id?: string): Promise<LavoroQuiz[]> {
    const pulito = String(testo || '').trim(); if (!pulito) throw new Error('incolla del testo prima di creare la coda');
    const sp = specifica(o), versione = 'sha256:' + sha256Hex(pulito), pagine = pagineTesto(pulito);
    return CodaQuiz.aggiungiPiano(account, { tipo: 'testo', id: id || 'testo-' + versione.slice(7, 19), versione },
      sp as unknown as Record<string, unknown>, piano, Date.now(), { pagine, pagineVuote: 0 });
  }
  async function creaDaPaginePdf(account: string, id: string, versione: string, pagine: PaginaSorgenteQuiz[], o: SpecificaGenerazioneQuiz): Promise<LavoroQuiz> {
    const tutte = (pagine || []).map(p => ({ n: Math.max(1, Math.floor(Number(p.n)) || 1), testo: compatta(p.testo) })), leggibili = tutte.filter(p => p.testo);
    if (!leggibili.length) throw new Error('Il PDF non contiene testo leggibile. L’OCR non fa parte di questa versione.');
    return CodaQuiz.aggiungi(account, { tipo: 'pdf', id: compatta(id) || 'pdf', versione: compatta(versione) || 'sha256:' + sha256Hex(leggibili.map(p => p.testo).join('\n')) },
      specifica(o) as unknown as Record<string, unknown>, Date.now(), { pagine: leggibili, pagineVuote: tutte.length - leggibili.length });
  }
  async function creaPianoDaPaginePdf(account: string, id: string, versione: string, pagine: PaginaSorgenteQuiz[], o: SpecificaGenerazioneQuiz, piano: PianoQuantitaQuiz): Promise<LavoroQuiz[]> {
    const tutte = (pagine || []).map(p => ({ n: Math.max(1, Math.floor(Number(p.n)) || 1), testo: compatta(p.testo) })), leggibili = tutte.filter(p => p.testo);
    if (!leggibili.length) throw new Error('Il PDF non contiene testo leggibile. L’OCR non fa parte di questa versione.');
    return CodaQuiz.aggiungiPiano(account, { tipo: 'pdf', id: compatta(id) || 'pdf', versione: compatta(versione) || 'sha256:' + sha256Hex(leggibili.map(p => p.testo).join('\n')) },
      specifica(o) as unknown as Record<string, unknown>, piano, Date.now(), { pagine: leggibili, pagineVuote: tutte.length - leggibili.length });
  }
  /** Unisce piu' PDF in un solo libro virtuale. I numeri virtuali sono stabili e conservano il rimando a file e pagina originali. */
  async function creaDaLibroPdf(account: string, documenti: DocumentoPdfQuiz[], o: SpecificaGenerazioneQuiz): Promise<LavoroQuiz> {
    const pronto = preparaLibroPdf(documenti);
    return CodaQuiz.aggiungi(account, pronto.sorgente, specifica(o) as unknown as Record<string, unknown>, Date.now(), pronto.input);
  }
  function preparaLibroPdf(documenti: DocumentoPdfQuiz[]): { sorgente: SorgenteLavoroQuiz; input: InputLavoroQuiz } {
    if (!documenti || documenti.length < 2) throw new Error('scegli almeno due PDF per creare un libro virtuale');
    const pagine: PaginaSorgenteQuiz[] = [], fonti: FonteLibroQuiz[] = []; let vuote = 0;
    documenti.forEach((d, indice) => {
      const nome = compatta(d.nome || d.id) || 'PDF ' + (indice + 1), id = compatta(d.id) || 'pdf-' + (indice + 1);
      const versione = compatta(d.versione) || 'sha256:' + sha256Hex((d.pagine || []).map(p => p.testo).join('\n'));
      const prima = pagine.length + 1, tutte = d.pagine || [], leggibili = tutte.filter(p => compatta(p.testo));
      leggibili.forEach(p => pagine.push({ n: pagine.length + 1, testo: compatta(p.testo), fileId: id, fileNome: nome,
        paginaFile: Math.max(1, Math.floor(Number(p.n)) || 1) }));
      const nVuote = tutte.length - leggibili.length; vuote += nVuote;
      fonti.push({ id, nome, versione, pagine: leggibili.length, pagineVuote: nVuote,
        primaPagina: leggibili.length ? prima : 0, ultimaPagina: leggibili.length ? pagine.length : 0 });
    });
    if (!pagine.length) throw new Error('I PDF non contengono testo leggibile. L’OCR non fa parte di questa versione.');
    const impronta = JSON.stringify(fonti.map(f => [f.id, f.versione, f.pagine, f.pagineVuote]));
    const versione = 'sha256:' + sha256Hex(impronta), id = 'libro-' + versione.slice(7, 19);
    return { sorgente: { tipo: 'libro_pdf', id, versione }, input: { pagine, pagineVuote: vuote, fonti } };
  }
  async function creaPianoDaLibroPdf(account: string, documenti: DocumentoPdfQuiz[], o: SpecificaGenerazioneQuiz, piano: PianoQuantitaQuiz): Promise<LavoroQuiz[]> {
    const pronto = preparaLibroPdf(documenti);
    return CodaQuiz.aggiungiPiano(account, pronto.sorgente, specifica(o) as unknown as Record<string, unknown>, piano, Date.now(), pronto.input);
  }
  async function estraiPdf(file: File, id?: string): Promise<DocumentoPdfQuiz> {
    if (!file || !/\.pdf$/i.test(file.name || '')) throw new Error('scegli un PDF');
    return documento(file, file.name, id);
  }
  async function documento(b: FilePdf, nome: string, id?: string): Promise<DocumentoPdfQuiz> {
    const pagine: PaginaSorgenteQuiz[] = [];
    await TestoPdf.con(b, async doc => {
      for (let n = 1; n <= doc.numPages; n++) pagine.push({ n, testo: await TestoPdf.pagina(doc, n, 'spazi') });   // formato invariato: entra nell'hash `versione`
    });
    return { id: id || nome, nome, versione: 'sha256:' + sha256Hex(pagine.map(p => p.testo).join('\n')), pagine };
  }
  async function creaPianoDaPdf(account: string, file: File, o: SpecificaGenerazioneQuiz, piano: PianoQuantitaQuiz): Promise<LavoroQuiz[]> {
    const d = await estraiPdf(file);
    return creaPianoDaPaginePdf(account, d.id, d.versione, d.pagine, o, piano);
  }
  async function creaPianoDaPdfs(account: string, files: File[], o: SpecificaGenerazioneQuiz, piano: PianoQuantitaQuiz): Promise<LavoroQuiz[]> {
    if (!files || files.length < 2) throw new Error('scegli almeno due PDF per creare un libro virtuale');
    const documenti: DocumentoPdfQuiz[] = [];
    for (const file of files) documenti.push(await estraiPdf(file));
    return creaPianoDaLibroPdf(account, documenti, o, piano);
  }

  /** 17/12 (segnalazione dell'utente, «Prepara la giornata» in Claude: «File too large for download, over limit of 10 MB»): un PDF che
   *  non arriva (nell'artefatto il connettore di Drive rifiuta i file oltre 10 MB) passa dal testo salvato della stessa versione, come
   *  lettore e pagine scelte (FontiStudioDrive.alPosto; senza testo spiega cosa fare). Il testo salvato è 'eol': a capo → spazio e via
   *  l'ultimo separatore dà esattamente 'spazi' (TestoPdf.formatta), quindi la stessa `versione` della PWA. */
  async function documentoDaFonte(v: FonteQuiz): Promise<DocumentoPdfQuiz> {
    const nome = v.pdf.nome.replace(/\.pdf$/i, '') + '.pdf';
    let b: FilePdf;
    try { b = await v.scarica(); }
    catch (e) {
      await caricaFontiDrive();
      // N121: `scarico` = il PDF non è arrivato: chi prepara più piani lo distingue da un PDF che c'è e non si legge
      const pagine = (await FontiStudioDrive.alPosto(v.pdf, e).catch(x => { throw Object.assign(x instanceof Error ? x : new Error(String(x)), { scarico: true }); })).map((t, i) => ({ n: i + 1, testo: TestoPdf.spaziDaEol(t) }));
      return { id: v.id, nome, versione: 'sha256:' + sha256Hex(pagine.map(x => x.testo).join('\n')), pagine };
    }
    return documento(b, nome, v.id);
  }
  /** A1: PDF già noti (es. le fonti Drive di un piano AI) con il loro id stabile: le unità li ritrovano per fileId. */
  async function creaPianoDaFileConId(account: string, voci: FonteQuiz[], o: SpecificaGenerazioneQuiz, piano: PianoQuantitaQuiz): Promise<LavoroQuiz[]> {
    if (!voci || !voci.length) throw new Error('nessun PDF delle fonti del piano');
    const documenti: DocumentoPdfQuiz[] = [];
    for (const v of voci) documenti.push(await documentoDaFonte(v));
    return documenti.length > 1 ? creaPianoDaLibroPdf(account, documenti, o, piano)
      : creaPianoDaPaginePdf(account, documenti[0].id, documenti[0].versione, documenti[0].pagine, o, piano);
  }

  /** B3: le regole del cervello (5 opzioni, passo-passo, citazioni) pesano ~3.000 caratteri più del prompt quiz-v4;
   *  05/12: l'elenco delle domande già presenti non è qui: il cervello lo adatta allo spazio che resta nel budget (budgetPrompt). */
  const REGOLE_CERVELLO = 3000;
  /** 09/12: il cervello numera le frasi delle fonti («⟨123⟩ », ~6-8% in più, come finestraLotto): le pagine scelte devono reggerlo (v0642: 8.288 su 8.225). */
  const NUMERI_FRASI = 1.08;
  const maxOutPer = (n: number) => Math.min(4096, Math.max(900, n * IA.TOK_DOMANDA));
  function limiteDaMessaggi(l: LavoroQuiz, messaggi: Array<{ content: string }>, budgetCaratteri?: number): number {
    const configurato = intero(l.specifica.maxCaratteriFonte, 2000, 24000, FONTE_LOTTO);
    const istruzioni = messaggi.reduce((tot, m) => tot + m.content.length, 0) + 80;
    const budget = budgetCaratteri == null ? configurato + istruzioni : budgetCaratteri;
    return Math.max(0, Math.min(configurato, budget - istruzioni));
  }
  const limiteFonte = (l: LavoroQuiz, n: number, budgetCaratteri?: number) => limiteDaMessaggi(l, prompt(l, n, []), budgetCaratteri);
  const limiteCorrezione = (l: LavoroQuiz, revisioni: RevisioneDomandaQuiz[], budgetCaratteri?: number) =>
    limiteDaMessaggi(l, CodaQuizQualita.promptCorrezione(revisioni, []), budgetCaratteri);
  function ritagliaPagine(pagine: PaginaSorgenteQuiz[], batch: number, max: number): PaginaSorgenteQuiz[] {
    if (max <= 0) return [];
    const finestra = (p: PaginaSorgenteQuiz): PaginaSorgenteQuiz => {
      if (p.testo.length <= max) return p;
      const blocchi = Math.ceil(p.testo.length / max), da = (batch % blocchi) * max;
      return { ...p, testo: p.testo.slice(da, da + max).trim() };
    };
    const out: PaginaSorgenteQuiz[] = []; let caratteri = 0;
    for (const originale of pagine) { const p = finestra(originale); if (out.length && caratteri + p.testo.length > max) continue; out.push(p); caratteri += p.testo.length; if (caratteri >= max) break; }
    return out;
  }
  /** 09/12 (giudici v4: 5 domande su 6 di «16.2 Refraction» sugli specchi, quelle di «30.7» tutte da 30.6): le pagine di un'unità
   *  iniziano dove inizia la sua pagina, non il suo titolo, e finiscono col riepilogo del capitolo o il titolo della sezione dopo.
   *  Taglia la prima pagina al titolo dell'unità (numero di sezione + prima parola del titolo; non nell'elenco a inizio capitolo, cioè
   *  con un'altra sezione entro 120 caratteri) e tutto dal primo titolo di un'altra sezione dello stesso capitolo o del seguente.
   *  Universale: solo la struttura «N.M Titolo» di un libro; esclusi didascalie e rimandi (figura, tabella, esempio, vedi…), misure
   *  etichette di riquadri («QR 6.2»), misure («3.0 L») e valori («1.52 Glass»: sezione > 30 o con lo zero davanti). Senza numero nel titolo, o se resterebbe troppo poco, nulla cambia. */
  function confini(pagine: PaginaSorgenteQuiz[], argomento: string): PaginaSorgenteQuiz[] {
    const tit = String(argomento || '').split(' · ')[0], m = /^\s*(\d{1,3})((?:\.\d{1,2})+)\s+(\S+)/.exec(tit);
    if (!m || !pagine.length) return pagine;
    const proprio = m[1] + m[2], cap = +m[1], prof = m[2].split('.').length - 1, prima = m[3].replace(/[^\p{L}\p{N}]/gu, '');
    const RIMANDO = /(?:^|[^\p{L}])(?:fig(?:ure|ura)?|tab(?:le|ella)?|eq(?:uation|uazione)?|esempio|example|problema?|exercise|esercizio|capitolo|chapter|sezione|section|par(?:agrafo)?|vedi|see|cfr|box|riquadro|scheda|approfondimento|focus)\.?[\s*_]*$/iu, SIGLA = /(?:^|[^\p{L}])\p{Lu}{1,4}[\s*_]*$/u;   // «QR 6.2», «BOX 3.1»: etichette di riquadri
    const sezioni = (t: string) => [...t.matchAll(new RegExp('(?<![\\d.,])(\\d{1,3})((?:\\.(?:[1-9]|[12]\\d|30)){' + prof + '})(?![\\d.,])\\.?[\\s*_#]+(\\p{Lu}\\p{L}+)', 'gu'))]
      .filter(x => (y => !RIMANDO.test(y) && !SIGLA.test(y))(t.slice(Math.max(0, x.index! - 16), x.index!)) && (+x[1] === cap || +x[1] === cap + 1));
    const dopo = (x: RegExpMatchArray) => { const u = (x[1] + x[2]).split('.').map(Number), v = proprio.split('.').map(Number); const i = u.findIndex((n, k) => n !== v[k]); return i >= 0 && u[i] > v[i]; };
    // altra sezione da `da`; finché il titolo dell'unità non è stato visto, solo una sezione che viene dopo (mai la coda della precedente)
    const altra = (t: string, da: number, visto: boolean) => sezioni(t.slice(da)).find(x => x[1] + x[2] !== proprio && (visto || dopo(x)));
    const t0 = pagine[0].testo, inizio = sezioni(t0).find(x => x[1] + x[2] === proprio && x[3].toLowerCase() === prima.toLowerCase()
      && !((y => y && y.index! < 120)(altra(t0, x.index! + x[0].length, true))));
    const out: PaginaSorgenteQuiz[] = [];
    for (const [i, p] of pagine.entries()) {
      const da = i === 0 && inizio ? inizio.index! : 0, cerca = i === 0 && inizio ? da + inizio[0].length : 0;
      const fine = altra(p.testo, cerca, !!inizio), testo = p.testo.slice(da, fine ? cerca + fine.index! : p.testo.length).trim();
      if (testo) out.push(testo === p.testo ? p : { ...p, testo });
      if (fine) break;
    }
    return out.reduce((n, p) => n + p.testo.length, 0) >= 400 ? out : pagine;
  }
  /** 09/12 (giudici v4: citazioni «presenti nella pagina ma illeggibili», biologia IT): i PDF a più colonne con figure a volte escono
   *  rimescolati («l'orientamento in la piano consente biente no, del si acqua coda doppio»). Sono tolti prima di generare: l'AI non ne
   *  ricava domande da buttare né citazioni illeggibili. Regole della lingua, IT e EN: due parole funzione che non stanno vicine
   *  («in la», «del si», «the of»: articolo + articolo, preposizione o pronome atono; preposizione semplice + articolo), una lettera incollata a una parola funzione («bdi», «vdello») o a una parola della stessa unità
   *  («efosfolipidi»). Finestre di 30 parole: ≥ 3 segni = rimescolata; le vicine con ≥ 2 si aggiungono. Sui collaudi v3-v4
   *  (6 libri, 6123 finestre) segnate solo le due pagine rimescolate. */
  const ART = new Set('il lo la i gli le un uno una del dello della dei degli delle al allo alla ai agli alle dal dalla dai dalle nel nello nella nei negli nelle sul sulla sui sulle the an'.split(' '));
  const PREP = new Set('di da in con su per tra fra of to on at by for with from into'.split(' ')), CONG = new Set('e ed o che ma and or but that'.split(' '));
  const ATTACCO = new Set('di da del dello della dei degli delle la le lo gli per con the of'.split(' ')), PREP_EN = new Set('in to on by for from with into at'.split(' '));
  const COPPIE_OK = new Set(['il che', 'al di', 'del di', 'of in', 'per di', 'i e', 'i o']);
  // in italiano «di/da/in/su + il/lo/la/gli/le» si scrive sempre articolata («nella», non «in la»); dopo un articolo non viene un pronome atono
  const SEMPLICE = new Set('di da in su'.split(' ')), DET = new Set('il lo la gli le'.split(' ')), ATONO = new Set('si ci vi ne mi ti'.split(' '));
  const funz = (w: string) => ART.has(w) || PREP.has(w) || CONG.has(w);
  function rimescolato(pagine: PaginaSorgenteQuiz[]): PaginaSorgenteQuiz[] {
    const voc = new Map<string, number>();
    for (const p of pagine) for (const w of p.testo.match(/[\p{L}’']+/gu) || []) voc.set(w, (voc.get(w) || 0) + 1);
    // segni: [prima, ultima] parola di una coppia impossibile o di una lettera incollata
    const segni = (tok: string[]): [number, number][] => {
      const out: [number, number][] = [];
      for (let k = 1; k < tok.length; k++) {
        const a = tok[k - 1].toLowerCase(), b = tok[k].toLowerCase();
        if (COPPIE_OK.has(a + ' ' + b)) continue;
        if ((ART.has(a) && (ART.has(b) || PREP.has(b) || CONG.has(b) || ATONO.has(b))) || (SEMPLICE.has(a) && DET.has(b)) || (PREP.has(a) && PREP.has(b) && !(PREP_EN.has(b) && (PREP_EN.has(a) || a === 'of')))) out.push([k - 1, k]);
      }
      // lettera incollata (anche maiuscola: «Vdello», «Vacquoso») davanti a una parola funzione o a una parola della stessa unità
      tok.forEach((t, k) => { const g = t.slice(1); if (/^\p{L}/u.test(t) && g === g.toLowerCase() && !funz(t.toLowerCase())
        && ((t.length >= 3 && /^[bcdfghjklmnpqrstvwxz]/i.test(t) && ATTACCO.has(g)) || (t.length >= 5 && voc.get(t) === 1 && (voc.get(g) || 0) >= 1))) out.push([k, k]); });
      return out;
    };
    return pagine.map(p => {
      const m = [...p.testo.matchAll(/[\p{L}’']+|[^\s\p{L}’']+/gu)], sig = segni(m.map(x => x[0])), W = 30, P = 15;
      const nella = (i: number) => sig.filter(([a]) => a >= i * P && a < i * P + W), fin: number[] = [];
      for (let k = 0; k + W <= Math.max(W, m.length); k += P) fin.push(nella(fin.length).length);
      const via = fin.map(s => s >= 3);
      for (let cambia = true; cambia;) { cambia = false; fin.forEach((s, i) => { if (!via[i] && s >= 2 && (via[i - 1] || via[i + 1])) { via[i] = true; cambia = true; } }); }
      if (!via.some(Boolean)) return p;
      // dal primo all'ultimo segno di ogni tratto di finestre segnate: il testo buono ai bordi resta
      const tagli: [number, number][] = [];
      via.forEach((v, i) => { const d = v ? nella(i) : []; if (!d.length) return;
        const a = Math.min(...d.map(x => x[0])), b = Math.max(...d.map(x => x[1])), u = tagli[tagli.length - 1];
        if (u && a <= u[1] + 1) u[1] = Math.max(u[1], b); else tagli.push([a, b]); });
      // i segni a meno di 15 parole dal tratto ne fanno parte (nel testo vero quasi non ce ne sono: 0 su 360 pagine)
      for (const t of tagli) for (let cambia = true; cambia;) { cambia = false;
        for (const [a, b] of sig) { if (a < t[0] && b >= t[0] - 15) { t[0] = a; cambia = true; } if (b > t[1] && a <= t[1] + 15) { t[1] = b; cambia = true; } } }
      let testo = '', da = 0;
      for (const [a, b] of tagli) { testo += p.testo.slice(da, m[a].index!) + ' '; da = m[b].index! + m[b][0].length; }
      testo = (testo + p.testo.slice(da)).replace(/\s+/g, ' ').trim();
      return { ...p, testo };
    }).filter(p => p.testo);
  }
  /** A1: pagine dell'unità quando il lavoro ne ha l'intervallo; nel libro virtuale contano file e pagina originale.
   *  Intervallo fuori dalla fonte (altro file, PDF diverso) = tutte le pagine, come prima: la coda non resta mai senza fonte. */
  function pagineDelLavoro(l: LavoroQuiz): PaginaSorgenteQuiz[] {
    const tutte = (l.input && l.input.pagine) || [], s = l.specifica as unknown as SpecificaGenerazioneQuiz;
    const da = Math.floor(Number(s.pagineDa)) || 0, a = Math.floor(Number(s.pagineA)) || 0;
    if (da < 1 || a < da) return tutte;
    const f = String(s.fileId || ''), nome = String(s.fileNome || ''), libro = !!(l.input && (l.input.fonti || []).length);
    if (!libro && f && l.sorgente.id !== f && l.sorgente.id !== nome) return tutte;
    const dentro = tutte.filter(p => {
      const num = libro ? (p.paginaFile || p.n) : p.n;
      const stesso = !libro || (!f && !nome) || p.fileId === f || (!!nome && p.fileNome === nome);
      return stesso && num >= da && num <= a;
    });
    return dentro.length ? confini(dentro, String(s.argomento || '')) : tutte;
  }
  /** 09/12 notte (giudici v5: citazioni «li, la pressione…», «and government borrowing.»: il taglio a caratteri fissi spezzava parole e frasi, e il
   *  pezzo diventava una «frase» numerata da citare): pezzi lunghi al massimo m, tagliati all'ultima fine di frase della seconda metà, altrimenti
   *  all'ultimo spazio. Universale: solo la punteggiatura della frase. */
  function pezzi(t: string, m: number): string[] {
    const out: string[] = []; let i = 0;
    while (i < t.length) {
      if (t.length - i <= m) { out.push(t.slice(i).trim()); break; }
      const w = t.slice(i, i + m); let k = -1;
      for (const x of w.matchAll(/[.!?…](?=["»”’)]?\s)/g)) if (x.index! >= m / 2) k = x.index! + 1;
      if (k < 0) { const s = w.lastIndexOf(' '); k = s >= m / 2 ? s : m; }
      out.push(t.slice(i, i + k).trim()); i += k;
    }
    return out.filter(Boolean);
  }
  /** Minimo di testo per lotto quando l'unità si divide fra i lotti (≈ 30 frasi: abbastanza fatti per 6 domande). */
  const QUOTA_LOTTO = 4000;
  function selezionaPagine(l: LavoroQuiz, batch: number, n = grandezzaBatch(l), budgetCaratteri?: number): PaginaSorgenteQuiz[] {
    const input = l.input, max = limiteFonte(l, n, budgetCaratteri); if (!input) return [];
    const chiavi = [...new Set<string>(parole(String(l.specifica.materia || '') + ' ' + String(l.specifica.argomento || '')))];
    const righe = rimescolato(pagineDelLavoro(l)).map(p => ({ p, punti: chiavi.reduce((n, k) => n + (parole(p.testo).includes(k) ? 1 : 0), 0) }))
      .sort((a, b) => b.punti - a.punti || a.p.n - b.p.n);
    if (!righe.length) return [];
    // 07/12: finestre consecutive con lo stesso meccanismo di Crea quiz (prima: rotazione di 1 pagina per lotto, finestre quasi uguali).
    // Le pagine più lunghe di max vanno in pezzi; il cursore del lotto `batch` si ricostruisce dai lotti precedenti (nessuno stato nuovo nel lavoro).
    if (max <= 0) return [];
    // 09/12 (⭐ copertura; giri v4: 111 citazioni su 154 nel primo quinto del testo dell'unità, sulla membrana nessuna oltre il 19%): un'unità che sta
    // in una finestra la vedeva intera a ogni lotto e il modello scriveva sempre sulle prime frasi. Ora ogni lotto ne vede una parte: il testo diviso
    // per i lotti del lavoro, mai sotto QUOTA_LOTTO caratteri; i lotti seguenti ruotano sulle parti. Universale: solo la lunghezza del testo
    const tot = righe.reduce((t, r) => t + r.p.testo.length, 0), parti = Math.max(1, Math.ceil(Number(l.specifica.quantita || 0) / Math.max(1, n)));
    const m = Math.min(max, Math.max(QUOTA_LOTTO, Math.ceil(tot / parti)));
    const blocchi = righe.flatMap(r => r.p.testo.length <= m ? [r.p] : pezzi(r.p.testo, m).map(testo => ({ ...r.p, testo })));
    let da = 0; for (let k = 0; k < batch; k++) da = finestra(blocchi, da, m).cursore;
    return finestra(blocchi, da, m).scelti.sort((a, b) => a.n - b.n);
  }
  /** 07/12: finestra di un lotto, unica per la coda dei piani e Crea quiz. Dal blocco `da` prende blocchi consecutivi (dopo l'ultimo si torna al primo)
   *  finché il testo sta in `max` (almeno uno); `cursore` = blocco da cui parte il lotto seguente. `extra`: caratteri in più per blocco (intestazioni). */
  function finestra<T extends { testo: string }>(blocchi: T[], da: number, max: number, extra: (b: T) => number = () => 0): { scelti: T[]; cursore: number } {
    const scelti: T[] = []; let tot = 0, i = blocchi.length ? da % blocchi.length : 0;
    while (scelti.length < blocchi.length) { const b = blocchi[i], l = b.testo.length + extra(b); if (scelti.length && tot + l > max) break; scelti.push(b); tot += l; i = (i + 1) % blocchi.length; }
    return { scelti, cursore: i };
  }
  /** 05/12 (simulazione studente, intervento 4): lotto adattivo AIMD, come il controllo di congestione di TCP, ma sul solo guasto.
   *  Taratura [I] (14 semi per n): corrette per richiesta 0,28 (n=2) · 0,40 (3) · 0,42 (4) · 0,47 (5) · 0,39 (6) · 0,45 (8), e un lotto
   *  da 5 rende in media il 30% (1,5 pronte): una soglia di qualità sul lotto (es. 90%) lo terrebbe quasi sempre a 2, il valore peggiore.
   *  Quindi: si parte da `maxPerBatch` (predefinito LOTTO_DOMANDE = 6; 06/12: la differenza 5/6 della taratura è rumore) e si dimezza (fino a 2) solo dopo un lotto VUOTO (0 pronte: risposta troncata, JSON rotto,
   *  tutto bocciato), dove una risposta più corta aiuta; dopo 2 lotti utili di fila si risale di 1, mai oltre il valore di partenza.
   *  Funzione della sola cronologia dei lotti (checkpoint, dal giro corrente): dopo una ripresa dà lo stesso valore.
   *  Il registro per lotto (n chiesto, pronte, fornitore) è nei checkpoint: con l'AI reale si ritara da lì. */
  const LOTTO = { min: 2, utiliPerSalire: 2, coda: 3 } as const;
  function lottoAdattivo(l: LavoroQuiz): number {
    const base = intero(l.specifica.maxPerBatch, 1, 8, LOTTO_DOMANDE); let n = base, utili = 0;
    for (const c of (l.checkpoint || []).slice(l.giroDa || 0)) {
      if (!(c.richieste > 0)) continue;   // lotti segnaposto (es. ripresa senza domande chieste)
      if (!c.ottenute) { n = Math.max(Math.min(n, LOTTO.min), Math.floor(n / 2)); utili = 0; }
      else if (++utili >= LOTTO.utiliPerSalire) { n = Math.min(base, n + 1); utili = 0; }
    }
    return n;
  }
  function grandezzaBatch(l: LavoroQuiz): number {
    // B3: le sospese del cervello non occupano posti (contano le pronte e quelle «da verificare» nello studio)
    const fatti = (l.risultati || []).length + (l.revisioni || []).filter(r => r.domanda.motore !== 'cervello' || r.domanda.daVerificare).length, totale = intero(l.specifica.quantita, 1, 200, 30);
    // G (06/12): l'ultimo lotto non chiede meno di LOTTO.coda domande (entro il lotto adattivo). Con 1 sola richiesta un lotto esce vuoto
    // circa una volta su 2 e 3 vuoti di fila mettono l'unità in pausa (~0,49³ ≈ 12%); le pronte in più le taglia salvaCervello (risultati.slice(0, totale)).
    const manca = totale - fatti, lotto = lottoAdattivo(l);
    return manca <= 0 ? 0 : Math.min(lotto, Math.max(manca, LOTTO.coda));
  }
  function prompt(l: LavoroQuiz, n: number, pagine: PaginaSorgenteQuiz[]): Array<{ role: string; content: string }> {
    const fonte = pagine.map(p => '\n--- PAGINA ' + p.n + (p.fileNome ? ' · ' + p.fileNome + ' · pagina originale ' + p.paginaFile : '') + ' ---\n' + p.testo).join('');
    const target = [l.specifica.materia, l.specifica.argomento].filter(Boolean).join(' · ') || 'contenuto fornito';
    const regole = 'Genera quiz usando solo la fonte. ' + REGOLA_ARGOMENTO + ' Rispondi con un solo oggetto JSON {"formato":"quiz-v4","quiz":[...]}. ' +
      'Ogni domanda deve avere tipo "mcq", livello 1..4, domanda, 4 opzioni con la corretta in posizione 0, spiegazione con citazione [[Fonte, p. N]], ' +
      '3 spiegazioneDistrattori di almeno 30 caratteri, 3 distractorTypes, erroreTipico e fonte "Pagina N". Non scrivere id, esatta, markdown o testo fuori dal JSON.';
    return [
      { role: 'system', content: regole },
      { role: 'user', content: 'TARGET: ' + target + '\nCrea esattamente ' + n + ' domande nuove, autonome e non ripetitive.'
        + (l.specifica.studioVerifica?'\nNon ripetere queste domande già presenti: '+JSON.stringify(l.specifica.domandeEsistenti || []):'') + fonte },
    ];
  }
  /** Rifila sul prompt realmente inviato: oltre al testo conta intestazioni di pagina, file e citazioni. */
  function adattaPagineAlBudget(pagine: PaginaSorgenteQuiz[], budgetCaratteri: number | undefined,
    creaMessaggi: (pagine: PaginaSorgenteQuiz[]) => Array<{ content: string }>): PaginaSorgenteQuiz[] {
    if (budgetCaratteri == null) return pagine;
    const out = pagine.map(p => ({ ...p }));
    const lunghezza = () => creaMessaggi(out).reduce((tot, m) => tot + m.content.length, 0);
    while (out.length) {
      const eccedenza = lunghezza() - budgetCaratteri;
      if (eccedenza <= 0) break;
      const ultima = out[out.length - 1];
      if (ultima.testo.length <= eccedenza + 80) out.pop();
      else ultima.testo = ultima.testo.slice(0, Math.max(0, ultima.testo.length - eccedenza - 16)).trim();
    }
    return out;
  }
  function domandeDa(risposta: unknown, l: LavoroQuiz, n: number): DomAI[] {
    const lettura = Contratto.leggi(JSON.stringify(risposta)), fatti = (l.risultati || []).length + (l.revisioni || []).length;
    const qs = Contratto.aQuiz(lettura, { step: String(l.specifica.step || l.id.slice(3, 11)), scheda: 1, da: fatti + 1,
      sottoStep: l.specifica.microstep ? String(l.specifica.microstep) : undefined });
    if (!qs.length) throw new Error(lettura.errori[0] || 'la risposta AI non contiene domande leggibili');
    return qs.slice(0, n);
  }
  const ritardo = (errore: string, tentativi: number) => /429|limite|quota|pausa/i.test(errore) ? 65e3 : Math.min(15 * 60e3, 30e3 * Math.pow(2, Math.min(5, tentativi)));
  /** 10/12 (collaudo notturno): candidate scritte ma non revisionate perché il revisore è caduto, per lavoro. Valgono solo per le stesse pagine
   *  e per 6 ore; in memoria (app chiusa: si riscrive come prima). */
  const daRivedere = new Map<string, { chiave: string; t: number; candidate: any[]; modelli: string[] }>();
  /** N84 (31/12): l'id di una domanda viene da ciò che chiede (testo, risposte e opzioni: le scelte si contano per opzione) e dall'argomento, non dalla posizione nel lavoro: due dispositivi
   *  davano «gruppo 1, domanda 3» a domande diverse, una spariva e le sue risposte finivano sull'altra. Si calcola quando nasce: una correzione a mano
   *  non lo cambia. La stessa domanda nata su due dispositivi ha lo stesso id, e le risposte si sommano. Gli id già salvati non cambiano. */
  function idDomanda(l: LavoroQuiz, x: { q: unknown; t?: string; o?: unknown[]; a?: unknown[] }): string {
    const sp = l.specifica, p = (v: unknown) => compatta(String(v ?? '')).normalize('NFC');
    return 'cv-' + sha256Hex(JSON.stringify([sp.pianoId || l.sorgente.id, sp.microstep || '', sp.concettoStudio || '', p(x.q), ...((x.t === 'fill' ? x.a : x.o) || []).map(p)])).slice(0, 20);
  }
  /** 14/12 fusione F2 (intervento 3): passi in volo per scheda. Il lease è uno per account e scheda (rientrante per lo stesso proprietario):
   *  con più passi in parallelo lo rilascia solo l'ultimo che finisce. */
  const passiInVolo = new Map<string, number>();
  async function avanza(account: string, proprietario = CodaQuiz.proprietarioTab(), d: DipendenzeRunnerQuiz = {}): Promise<EsitoPassoCodaQuiz> {
    let chiaveLotto = '';
    const ora = d.ora || (() => Date.now()), t0 = ora(), chiaveVolo = account + '|' + proprietario;
    if (!await CodaQuiz.acquisisciLease(account, proprietario, t0, 120000)) return { esito: 'occupato' };
    passiInVolo.set(chiaveVolo, (passiInVolo.get(chiaveVolo) || 0) + 1);
    let l: LavoroQuiz | null = null; CodaQuiz.sveglia('lotto');   // 11/12: schermo acceso durante il lotto (anche Crea quiz e verifica)
    try {
      l = await CodaQuiz.prossimo(account, proprietario, t0,d.soloLavori);
      if (!l) return { esito: 'vuoto' };
      if (l.sorgente.tipo === 'qcreato') {   // 04/12 motore unico B2: un lotto del cervello di Crea quiz
        const r = ArchivioQuiz.quiz(l.sorgente.id);
        if (!r || r.deleted) { await CodaQuiz.annulla(account, l.id, ora()); return { esito: 'vuoto' }; }
        if (r.ripresa) { await CodaQuiz.segnaRichiesta(account, l.id); await CreaQuiz.lotto(r, d.passo || (() => undefined)); }
        const fatto = !Stato.prendi<QCreato>(r.id)?.ripresa, salvato = await CodaQuiz.passoEsterno(account, l.id, fatto, ora());
        return { esito: fatto ? 'completato' : 'checkpoint', lavoro: salvato };
      }
      // N78: un altro dispositivo ha già aggiunto le mancanti (arrivano con la sincronizzazione): non si paga un altro lotto
      // prima si aspetta che il gruppo appena salvato sia partito e che siano arrivate le domande degli altri; se non riesce si continua, e lo schermo lo dice
      // si riconta anche dopo la risposta dell'AI: durante la chiamata l'altro può aver finito l'argomento (6 domande in più per argomento)
      const serve = Number(l.specifica.serve), sue = CodaQuiz.valideDi(l.risultati || [], l.revisioni || []), conta = async (dal: number) => {
        if (!serve) return Infinity;
        if (typeof CodaQuizUI !== 'undefined') await CodaQuizUI.sincronizzata(dal, 8000);
        return serve - CodaQuizQualita.daAltri(l!) - sue;
      }, chiudi = async (): Promise<EsitoPassoCodaQuiz> => ({ esito: 'completato', lavoro: await CodaQuizQualita.innestaUnita(await CodaQuiz.basta(account, l!.id, ora())) });
      let mancano = await conta((l.checkpoint || []).slice(-1)[0]?.salvatoIl || 0);
      if (mancano <= 0) return await chiudi();
      // ne mancano meno di quante ne aveva chieste (l'altro è andato avanti): questo gruppo chiede solo quelle (misura di D: 10 in più invece di 6)
      if (mancano + sue < Number(l.specifica.quantita)) l = { ...l, specifica: { ...l.specifica, quantita: mancano + sue } };
      let n = Math.max(1, grandezzaBatch(l) >> CodaQuiz.guasti(l)); const totale = intero(l.specifica.quantita, 1, 200, 30), batch = (l.checkpoint || []).length;
      const pendenti = (l.revisioni || []).filter(x => x.stato === 'da_correggere').slice(0, 1);
      // I test/iniettori non dichiarano un provider: per loro resta il profilo Groq conservativo; il percorso reale pianifica sul candidato effettivo.
      let maxOut = maxOutPer(pendenti.length || n), piano: { caratteri: number } | null = null;
      if (d.chiama) piano = { caratteri: IA.budgetCaratteriPrudente(maxOut, 'groq') };
      else {
        const archetipo = l.specifica.archetipo ? String(l.specifica.archetipo) : undefined, minimo = pendenti.length ? 1 : n;
        for (let candidato = minimo; candidato >= 1; candidato--) {
          const uscita = maxOutPer(pendenti.length || candidato), p = await IA.pianificaBudgetCaratteri('genera', uscita, { archetipo });
          if (p) { n = pendenti.length ? n : candidato; maxOut = uscita; piano = p; break; }
        }
        if (!piano) throw IA.soloBloccati() ? IA.erroreBlocco() : new Error('Nessun provider disponibile ha budget sufficiente per una domanda: controlla chiavi e quota oppure aggiungi Gemini.');   // U-210
        // 07/12: le pagine stanno anche nel modello più piccolo che regge un lotto minimo (IA.budgetComune), non solo nel primo candidato:
        // con tronca:false un ripiego su un modello più piccolo altrimenti salterebbe il testo «troppo lungo»
        if (!pendenti.length) { const istruzioni = prompt(l, n, []).reduce((t, m) => t + m.content.length, 0) + 80 + REGOLE_CERVELLO,
          comune = await IA.budgetComune('genera', maxOut, istruzioni + 2000); if (comune !== null) piano = { ...piano, caratteri: Math.min(piano.caratteri, comune) }; }
      }
      const numeri = new Set(pendenti.flatMap(x => x.pagine)); let pagine = pendenti.length && l.input
        ? ritagliaPagine(l.input.pagine.filter(p => numeri.has(p.n)), batch, limiteCorrezione(l, pendenti, piano?.caratteri)) : selezionaPagine(l, batch, n, piano ? Math.max(2000, Math.floor((piano.caratteri - REGOLE_CERVELLO) / NUMERI_FRASI)) : undefined);
      pagine = adattaPagineAlBudget(pagine, piano?.caratteri, ps => pendenti.length
        ? CodaQuizQualita.promptCorrezione(pendenti, ps) : [...prompt(l as LavoroQuiz, n, ps), { role: 'system', content: ' '.repeat(REGOLE_CERVELLO) }]);
      if (!pendenti.length && (!n || !pagine.length)) throw new Error('la sorgente non contiene testo utilizzabile');
      const pronto = await CodaQuiz.segnaRichiesta(account,l.id);
      if (!pronto.richiestaInCorso) return { esito: 'vuoto', lavoro: pronto };
      if (pendenti.length) {
        await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');   // 11/12: la finestra delle frasi citate (CervelloQuiz.finestra)
        const chiama = d.chiama || ((m, o) => IA.chiedi(m as any, 'genera', o)), opzioni = { maxOut, tronca: false as const, prudente: true,
          archetipo: l.specifica.archetipo ? String(l.specifica.archetipo) : undefined };
        const battito = setInterval(() => { CodaQuiz.rinnovaLease(account, proprietario, Date.now(), 120000).catch(e => console.warn('CodaQuizRunner: rinnovo lease fallito', e)); }, 30000);
        let r: { j: unknown; prov: string; modello: string };
        try { r = await chiama(CodaQuizQualita.promptCorrezione(pendenti, pagine), opzioni); } finally { clearInterval(battito); }
        const esiti = CodaQuizQualita.perStudio(CodaQuizQualita.applicaCorrezioni(pendenti, r.j, pagine, l.risultati || [], !l.specifica.studioVerifica),!!l.specifica.studioVerifica);
        const tentativo = Math.max(...esiti.map(e => e.tentativi));
        const salvato = await CodaQuiz.salvaCorrezioni(account, l.id, { id: 'fix-' + pendenti.map(x => x.id).join('-') + '-' + tentativo,
          da: 0, richieste: pendenti.length, ottenute: esiti.filter(e => e.stato === 'pronta').length, provider: r.prov, modello: r.modello, salvatoIl: ora() }, esiti, totale, ora());
        return { esito: salvato.stato === 'completato' ? 'completato' : 'checkpoint', lavoro: salvato };
      }
      // 04/12 motore unico B3: la generazione dei piani usa il cervello di Crea quiz (5 opzioni, passo-passo, revisore cieco)
      await caricaChunk('quiz-cervello.js', () => typeof CervelloQuiz !== 'undefined');
      const sp = l.specifica as unknown as SpecificaGenerazioneQuiz, archetipo = sp.archetipo ? String(sp.archetipo) : undefined, lid = l.id;
      // 12/12 (passo 2b): anche le domande del cantiere già provate nei lotti di prima (scartate dopo i revisori non sono né pronte né sospese):
      // senza, il blocco dopo le riproponeva e i revisori le pagavano di nuovo (fisica EN: 32 passaggi al cieco per 8 domande)
      const gia = [...(l.risultati || []), ...(l.revisioni || []).map(x => x.domanda), ...(l.revisioniStoriche || []).map(x => x.domanda)].map(q => String(q.domanda || '')).concat((l.checkpoint || []).flatMap(x => x.cantiere || [])).filter(Boolean);
      // N78: anche le domande degli altri quiz della materia, da qualunque argomento o dispositivo. Nel prompt solo le più vicine all'argomento
      // (prima di quelle dell'argomento stesso, che hanno la precedenza sullo spazio): l'elenco resta entro GIA_MAX, i token non crescono
      const altre = CervelloQuiz.dellaMateria(l), vicine = CervelloQuiz.piuVicine(altre, String(sp.argomento || ''));
      chiaveLotto = n + '|' + pagine.map(p => p.n + ':' + p.testo.length).join(',');
      const tenute = daRivedere.get(lid); daRivedere.delete(lid);
      const riprendi = tenute && tenute.chiave === chiaveLotto && ora() - tenute.t < 6 * 36e5 ? { candidate: tenute.candidate, modelli: tenute.modelli } : undefined;
      const battito = setInterval(() => { CodaQuiz.rinnovaLease(account, proprietario, Date.now(), 120000).catch(e => console.warn('CodaQuizRunner: rinnovo lease fallito', e)); }, 30000);
      const fatti = (l.risultati || []).length, micro = sp.microstep ? String(sp.microstep) : undefined;
      const aRisultato = (x: any): DomAI => ({ id: idDomanda(l!, x), motore: 'cervello', tipo: x.t === 'fill' ? 'completamento' : 'mcq', livello: x.lv,
        domanda: String(x.q).trim(), opzioni: x.t === 'mcq' ? x.o.map((v: unknown) => String(v).trim()) : undefined, esatta: x.t === 'mcq' ? 0 : undefined,
        risposte: x.t === 'fill' ? (x.a || []).map(String) : undefined, show: x.show, passi: (x.e || []).map(String), spiegazione: (x.e || []).map(String).join('\n'),
        spiegazioneDistrattori: (x.ew || []).map(String), citazioni: x.cit, fonte: String(x.cit?.[0]?.f || x.r || ''), applicazione: x.applicazione, sottoStep: micro, categoria: x.cat === 'R' ? 'raffinamento' : 'prioritaria', prov: x._da });   // fornitore:modello che l'ha scritta (resa per modello)
      let tolte = 0; const giaFatta = (q: DomAI) => CodaQuizQualita.doppia(q, CervelloQuiz.confrontabili(q, altre)) || CervelloQuiz.tolta(String(q.id)) && !!++tolte;
      let g: Awaited<ReturnType<typeof CervelloQuiz.daPagine>>;
      try {
        g = await CervelloQuiz.daPagine({ materia: String(sp.materia || 'Studio'), argomento: String(sp.argomento || sp.materia || 'contenuto fornito'), extra: indicazioni(sp), categoria: sp.categoria,
          nome: String(sp.fileNome || l.sorgente.id), id: String(sp.fileId || l.sorgente.id), n, gia, vicine, giaFatta: x => giaFatta(aRisultato(x)), pagine, unita: pagineDelLavoro(l), maxOut, budgetPrompt: piano?.caratteri, riprendi,
          chiama: d.chiama ? (m, fase, o) => d.chiama!(m as Array<{ role: string; content: string }>, { ...(o as any), archetipo, fase }) : undefined }, d.passo || (() => undefined));
      } finally { clearInterval(battito); }
      // 09/12: le gemelle (stessa frase citata e stessa risposta) di una domanda già presente o del lotto si scartano; contano come «doppione»
      const nuove: DomAI[] = [], mot = g.misure.filter(m => m.fase === 'esito').pop()?.motivi;
      for (const q of g.pronte.map(x => aRisultato(x))) if ((l.risultati || []).concat(nuove).some(y => CodaQuizQualita.gemella(q, y)) || giaFatta(q)) { if (mot) mot.doppione = (mot.doppione || 0) + 1; } else nuove.push(q);
      mancano = await conta(Date.now()); if (mancano <= 0) return await chiudi();   // già pieno: non è un gruppo a vuoto
      nuove.splice(mancano);   // un gruppo ne chiede almeno LOTTO.coda: quelle in più si tolgono qui, prima di salvarle, quando nessuno può averci risposto
      const salvato = await CodaQuiz.salvaCervello(account, l.id, { id: 'cv-' + (batch + 1) + '-' + n + '-r' + (l.rigenerazioni || 0), da: fatti + 1, richieste: n, ottenute: nuove.length,
        provider: g.provider.join(' + '), modello: g.modelli.join(' + '), salvatoIl: ora(), misure: g.misure, cantiere: g.cantiere, ...(tolte ? { tolte } : {}) }, nuove, g.sospese.map(([x, m], i) => ({ domanda: aRisultato(x), motivo: m })), totale, ora());
      // 06/12 (scelta dell'utente): un'unità ferma a 8/11 mette già nel quiz le 8 buone e resta «da completare»
      if (salvato.stato === 'in_pausa' || salvato.stato === 'annullato') {
        // N151: mentre si salvava il quiz, «Annulla», «Riprendi» o una nuova scelta l'hanno rimesso «in esecuzione», contando su questo passo che però ha già finito: torna in coda, se no restava lì per sempre
        const x = await CodaQuizQualita.innestaUnita(salvato), y = await CodaQuiz.finePasso(account, l.id).catch(() => x);
        return { esito: y.stato === 'in_coda' ? 'checkpoint' : 'vuoto', lavoro: y };
      }
      if (salvato.stato === 'completato') return { esito: 'completato', lavoro: await CodaQuizQualita.innestaUnita(salvato) };   // 05/12: quiz dell'unità, 0 tocchi
      return { esito: 'checkpoint', lavoro: salvato.specifica.serve ? await CodaQuizQualita.innestaUnita(salvato, true) : salvato };
    } catch (e) {
      // 07/12 (D4, D5): il router dice se l'errore passa aspettando e fino a quando (corpo del 429, pausa del sovraccarico): si riprova a quell'ora
      const x = e as { transitorio?: boolean; riprovaIl?: number }, riprovaIl = Number(x && x.riprovaIl) || 0;
      const msg = String(e instanceof Error ? e.message : e), quando = riprovaIl > ora() ? riprovaIl : ora() + ritardo(msg, l ? l.tentativi : 0);
      if (!l) throw e;
      { const dr = (e as { daRivedere?: { candidate: any[]; modelli: string[] } })?.daRivedere; if (dr && chiaveLotto && dr.candidate.length) daRivedere.set(l.id, { chiave: chiaveLotto, t: ora(), ...dr }); }
      // E1 (05/12/2026): un esito incerto non ferma più la coda in attesa dell'utente. Il router ha già provato gli altri fornitori;
      // se arriva qui, il pool è esaurito: si rimanda con la ripresa automatica. I doppioni li ferma il cervello («già presenti» + banca).
      // 05/12: «testo troppo lungo» non passa aspettando: niente riprova automatica con «limite del provider», il lavoro va in pausa col motivo vero.
      // 07/12 (D1): idem «Il testo supera il limite per queste fonti» (prima conteneva «limite» → ripresa ogni 65 s per sempre, 0 richieste)
      // U-210 (09/12): neanche il blocco del browser (CORS o chiave rifiutata) passa aspettando
      if (/troppo lungo|supera il limite/i.test(msg) || (e as { bloccoRete?: boolean })?.bloccoRete) { const salvato = await CodaQuiz.fermaIncerto(account, l.id, msg, ora()); return { esito: 'vuoto', lavoro: salvato, errore: msg }; }
      const salvato = await CodaQuiz.rimanda(account, l.id, msg, quando, ora(), /illeggibil|troncat|vuota|malformat/i.test(msg));
      return salvato.stato === 'in_coda' ? { esito: 'rimandato', lavoro: salvato, prossimoTentativoIl: quando, errore: msg, transitorio: !!(x && x.transitorio) }
        : { esito: 'vuoto', lavoro: salvato };
    } finally {
      if (l) CodaQuiz.inVolo.delete(l.id);
      const resta = (passiInVolo.get(chiaveVolo) || 1) - 1;
      if (resta) passiInVolo.set(chiaveVolo, resta);
      else { passiInVolo.delete(chiaveVolo); CodaQuiz.sveglia('lotto', false); await CodaQuiz.rilasciaLease(account, proprietario).catch(e => console.warn('CodaQuizRunner: rilascio lease fallito', e)); }
    }
  }
  /** 14/12 fusione F2 (intervento 3, D3 = a): fino a `IA.paralleli` passi insieme, ognuno su un lavoro diverso: prossimo() lo marca
   *  in_esecuzione nella stessa transazione IndexedDB, quindi due passi non prendono mai lo stesso lavoro. Partenze sfalsate di 400 ms.
   *  Con un solo lavoro dovuto, o con `chiama` iniettato (test), è avanza(). Esito scelto: completato > checkpoint > il rimandato che
   *  riprova prima > vuoto con lavoro > occupato; in `tutti` ci sono gli esiti di ogni passo. */
  async function avanzaN(account: string, proprietario = CodaQuiz.proprietarioTab(), d: DipendenzeRunnerQuiz = {}): Promise<EsitoPassoCodaQuiz> {
    const p = d.paralleli ?? (d.chiama ? 1 : IA.paralleli), ora = (d.ora || (() => Date.now()))();
    const dovuti = p > 1 ? CodaQuiz.inOrdine(await CodaQuiz.lista(account), ora).filter(x => !d.soloLavori || d.soloLavori.includes(x.id)).length : 1;
    const k = Math.max(1, Math.min(p, dovuti));
    // ogni passo passa dall'avanza pubblico: chi lo osserva o lo sostituisce (test U-034, diagnostica) vede tutti i passi
    if (k === 1) return CodaQuizRunner.avanza(account, proprietario, d);
    const tutti = await Promise.all(Array.from({ length: k }, (_, i) => new Promise(r => setTimeout(r, i * 400)).then(() => CodaQuizRunner.avanza(account, proprietario, d))
      .catch((e): EsitoPassoCodaQuiz => ({ esito: 'rimandato', errore: String(e instanceof Error ? e.message : e), transitorio: true }))));
    return { ...sceltoTra(tutti), tutti };
  }
  function sceltoTra(tutti: EsitoPassoCodaQuiz[]): EsitoPassoCodaQuiz {
    const primo = (es: EsitoPassoCodaQuiz['esito']) => tutti.find(x => x.esito === es);
    return primo('completato') || primo('checkpoint') || tutti.filter(x => x.esito === 'rimandato').sort((a, b) => (a.prossimoTentativoIl || 0) - (b.prossimoTentativoIl || 0))[0]
      || tutti.find(x => x.esito === 'vuoto' && x.lavoro) || primo('vuoto') || primo('occupato') || tutti[0];
  }

  return { idDomanda, specifica, indicazioni, confini, rimescolato, pagineTesto, creaDaTesto, creaPianoDaTesto, creaDaPaginePdf, creaPianoDaPaginePdf, creaDaLibroPdf, creaPianoDaLibroPdf,
    creaPianoDaPdf, creaPianoDaPdfs, creaPianoDaFileConId, documentoDaFonte, selezionaPagine, pagineDelLavoro, grandezzaBatch, lottoAdattivo, LOTTO, finestra, prompt, domandeDa, avanza, avanzaN, sceltoTra };
})();
