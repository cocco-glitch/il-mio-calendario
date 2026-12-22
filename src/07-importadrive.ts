// ============================================================
// v0.58.1 — «📥 Importa quiz da Drive»: elenca i .json delle cartelle «<materia> quiz».
// v0.58.2 — INNESTI: un pacchetto quiz non crea più un percorso a parte «a caso». Si riconosce dove va
//   (riconosci: corso con lo stesso sotto-step o la stessa UD, piano che lo prevede già o con lo step che lo
//   precede) e si INNESTA lì: record 'innesto' (id 'inn-<chiave>') con il sotto-step, il corso e il piano
//   di destinazione e il giorno. Studio applica gli innesti in lettura (applicaCorsi / applicaPiani):
//   i pacchetti originali non vengono toccati, quindi un aggiornamento dal sito non li cancella e il
//   percorso si può CAMBIARE quando si vuole (sposta) senza duplicare nulla. Id scheda invariati.
//   Schemi letti: «schemaVersion 2» (meta.sottoStep, pianoStrutturato.sottoSchede) e «versioneSchema 0.58»
//   (meta.stepId, sottoSchede[].rangeId, quiz[].categoria).
// v0.58.3 — formato AMPLIATO (per domanda: scheda «biologia-3.3-S05», sottoStep, categoria, livello «L1».."L4",
//   spiegazioneDistrattori[3], distractorTypes[3], sourceRef) e import A PARTI (07-importadrive-parti.ts).
//   Una SCHEDA Gemini (18 domande) = una scheda dell'app: id «<cod>-<sottoStep>-<n>» con n = numero della
//   scheda nello step (S05 → 5), stabile qualunque parte arrivi prima. Opzioni ≠ 4 o esatta fuori 0..3: scartata.
// ============================================================

/** Una domanda nello schema dei pacchetti Drive (campi in italiano). */
interface QuizDrive { id?: string; livelloCognitivo?: number | string; livello?: number | string; tipoItem?: string; domanda?: string; opzioni?: string[]; esatta?: number; spiegazione?: string; fonte?: string; erroreTipico?: string; concetto?: string;
  sottoStep?: string; categoria?: string; stepId?: string; scheda?: string | number; coppiaGemellaId?: string;
  spiegazioneDistrattori?: string[] | Record<string, string>; distractorTypes?: string[] | Record<string, string>; sourceRef?: string | SourceRefN;
  // v0.64 quiz-v4 (solo tipi: nessun peso in app.js)
  tipo?: string; risposte?: string[]; elementi?: string[]; rubrica?: string[]; rispostaModello?: string; linguaggio?: string; }
interface SottoSchedaDrive { codice?: string; sottoStep?: string; titolo?: string; durataMin?: number; durataBracMin?: number;
  schedePrioritarie?: string[]; schedeRaffinamento?: string[]; rangeId?: string[]; fonte?: string; didattica?: MicroPianoDidattico; }
interface PacchettoDrive {
  meta?: { materia?: string; codiceMateria?: string; unitaDidattica?: string; unita?: string; sottoStep?: string; stepId?: string; titolo?: string; domandeTotali?: number; ripartizioneSchede?: { totale?: number } };
  programmaCalendario?: { formatoGeneraMjs?: string[]; pianoStrutturato?: { durataTotaleMin?: number; sottoSchede?: SottoSchedaDrive[];
    didattica?: ObiettivoPianoDidattico; ancoraggiRipassoFSRS?: { intervallo?: string; target?: string[] }[] } };
  sottoSchede?: SottoSchedaDrive[];
  quiz?: QuizDrive[];
  parte?: string;
}
/** Il pacchetto letto e tradotto, indipendente dalla destinazione. */
interface TraduzioneDrive { k: string; cod: string; nome: string; sotto: string; ud: string; titolo: string; min: number; dataPacchetto: string;
  sub: SottoS; banche: { sk: string; domande: DomB[] }[]; ripassi: RipassoDrive[]; domande: number; scartate: number; }
/** Un innesto: il sotto-step importato e il posto dove sta (corso, piano, giorno). '' = corso/piano «da Drive». */
interface InnestoRec extends Rec { type: 'innesto'; k: string; cod: string; nome: string; ud: string; titolo: string; min: number; sub: SottoS; corso: string; piano: string; data: string;
  ripassi: RipassoDrive[]; banche: string[]; file: string; aggiornato: string; spostato?: string; rapporto?: RapportoQuiz;
  /** 22/12: importato con le vecchie schede archiviate: è una scheda nuova e si vede (VecchieSchede) */ nuovo?: boolean; }
interface RipassoDrive { giorni: number; etichetta: string; target?: string[]; }
interface DestinazioneDrive { id: string; titolo: string; punti: number; motivo: string; data?: string; }
interface SceltaDrive { corso: string; piano: string; data: string; }

const ImportaDrive = (() => {
  const s = (x: unknown) => typeof x === 'string' ? x.trim() : x == null ? '' : String(x).trim();
  const hash = (t: string) => { let x = 5381; for (let i = 0; i < t.length; i++) x = ((x << 5) + x + t.charCodeAt(i)) | 0; return (x >>> 0).toString(36); };
  const LV: Record<number, string> = { 1: 'Sbarramento', 2: 'Applicativo', 3: 'Applicativo', 4: 'Problema' };
  const TIPI_D: TipoDistr[] = ['misconception', 'inversione_causa', 'confusione_termine', 'caso_limite', 'plausibile_generico'];
  const CORSO_DRV = 'drv-ud-', PIANO_DRV = 'drv-piano';
  const nomeDi = (cod: string) => typeof nomeMateria === 'function' ? nomeMateria(cod) : cod;   // nei test Node la funzione può mancare

  /** È un pacchetto quiz+calendario? (per nome: anche «…_quiz_e_calendario_v058.json») */
  const eNomeQuiz = (nome: string) => /_quiz_e_calendario(_v[\w.-]+)?\.json$/i.test(nome);
  /** «3.3» < «3.10» < «4.1»: confronto per numeri. */
  function cmpNum(a: string, b: string): number {
    const x = a.split('.').map(Number), y = b.split('.').map(Number);
    for (let i = 0; i < Math.max(x.length, y.length); i++) { const d = (x[i] || 0) - (y[i] || 0); if (d) return d; }
    return 0;
  }
  const numeroK = (k: string) => k.replace(/^[A-Z]+/, '');
  const udDi = (sotto: string) => Number(sotto.split('.')[0]) || 0;
  const piuGiorni = (data: string, n: number) => { const d = new Date(data + 'T12:00:00'); d.setDate(d.getDate() + n); return ymd(d); };
  const breve = (d: string) => d ? d.slice(8, 10) + '/' + d.slice(5, 7) : '';
  /** «+1g», «+3 g», «+2s» (settimane) → giorni. */
  function giorniIntervallo(t: string): number { const m = /\+?\s*(\d+)\s*([gs])/i.exec(t); return m ? Number(m[1]) * (m[2].toLowerCase() === 's' ? 7 : 1) : 0; }
  /** «Mer 18/11» → la data più vicina a oggi con quel giorno/mese. */
  function dataDa(t: string, oggiK: string): string {
    const m = /(\d{1,2})\/(\d{1,2})(?:\/(\d{2,4}))?/.exec(t); if (!m) return '';
    const dd = m[1].padStart(2, '0'), mm = m[2].padStart(2, '0');
    if (m[3]) return (m[3].length === 2 ? '20' + m[3] : m[3]) + '-' + mm + '-' + dd;
    const a = Number(oggiK.slice(0, 4)), cand = [a - 1, a, a + 1].map(y => y + '-' + mm + '-' + dd);
    const dist = (d: string) => Math.abs(new Date(d + 'T12:00:00').getTime() - new Date(oggiK + 'T12:00:00').getTime());
    return cand.sort((x, y) => dist(x) - dist(y))[0];
  }

  /** 3, "3", "L3" → 3 (0 se non è 1–4). */
  const livello = (x: unknown) => { const n = Number(s(x).replace(/^L/i, '')); return n >= 1 && n <= 4 ? n : 0; };
  /** «Campbell, cap. 5, p. 112» → { libro, capitolo, pagina }. */
  function rifFonte(x: unknown, k: string): SourceRefN | undefined {
    if (x && typeof x === 'object') {
      const o = x as Record<string, unknown>, r: SourceRefN = {};
      for (const c of ['libro', 'capitolo', 'pagina', 'file', 'versione'] as const) if (s(o[c])) r[c] = s(o[c]);
      if (!Object.keys(r).length) return undefined;
      if (o.numerazione === 'pdf' || o.numerazione === 'stampata') r.numerazione = o.numerazione;
      return { ...r, stepId: s(o.stepId) || k };
    }
    const t = s(x); if (!t) return undefined;
    const cap = /cap(?:itolo)?\.?\s*([\w.]+)/i.exec(t), pag = /(?:^|[^a-z])pp?\.\s*(\d+(?:\s*[-–]\s*\d+)?)/i.exec(t);
    const libro = s(t.split(/[,;]|\bcap/i)[0]);
    return { ...(libro ? { libro } : {}), ...(cap ? { capitolo: cap[1] } : {}), ...(pag ? { pagina: pag[1].replace(/\s/g, '') } : {}), stepId: k };
  }
  /** I 3 valori «per distrattore» (array nell'ordine delle opzioni sbagliate, o oggetto per indice ORIGINALE) → indici in o (1..3). */
  function perDistrattore(v: unknown, es: number): Record<number, string> | null {
    const out: Record<number, string> = {};
    if (Array.isArray(v)) v.map(s).forEach((x, i) => { if (x) out[i + 1] = x; });
    else if (v && typeof v === 'object') for (const [kk, x] of Object.entries(v as Record<string, unknown>)) { const j = Number(kk); if (Number.isInteger(j) && j >= 0 && j <= 3 && j !== es && s(x)) out[j < es ? j + 1 : j] = s(x); }
    return Object.keys(out).length ? out : null;
  }
  /** domanda → q, opzioni → o (la corretta per prima), esatta → o[0], spiegazione → e, fonte → r; campi neuro (07-neuro). */
  /** Fusione F4: «categoria» del file (prioritaria/raffinamento) → cat P/R della domanda, come in Crea quiz. */
  const cat = (x: { categoria?: string }, d: DomB): DomB => { const c = s(x.categoria); if (c) d.cat = /raffin/i.test(c) ? 'R' : 'P'; return d; };
  function domanda(x: QuizDrive, sk: string, k: string): DomB | null {
    if ((x as any).motore === 'cervello') { const d = daCervello(x as any, sk, k); return d && cat(x, d); }
    if (s(x.tipo) && s(x.tipo) !== 'mcq') return altroTipo(x, sk, k);
    const opz = Array.isArray(x.opzioni) ? x.opzioni.map(s) : [];
    const es = Number(x.esatta);
    if (!s(x.domanda) || opz.length !== 4 || opz.some(o => !o) || !Number.isInteger(es) || es < 0 || es > 3) return null;
    const bl = livello(x.livelloCognitivo) || livello(x.livello);
    const d: DomB = { id: 'q-drv-' + (s(x.id) || hash(sk + '|' + s(x.domanda))), sk, t: 'mcq', lv: LV[bl] || 'Applicativo', q: s(x.domanda),
      o: [opz[es], ...opz.filter((_, i) => i !== es)], e: s(x.spiegazione), stepId: k };
    if (s(x.fonte)) d.r = s(x.fonte);
    if (bl) d.bloomLevel = bl as BloomN;
    if (s(x.spiegazione)) d.spiegazione = s(x.spiegazione);
    const sd = perDistrattore(x.spiegazioneDistrattori, es);
    if (sd) d.spiegazioneDistrattori = sd;
    const dt = perDistrattore(x.distractorTypes, es);
    if (dt) { const m: Record<number, TipoDistr> = {}; for (const [i, v] of Object.entries(dt)) { const tv = v.toLowerCase().replace(/[\s-]+/g, '_'); if (TIPI_D.includes(tv as TipoDistr)) m[Number(i)] = tv as TipoDistr; } if (Object.keys(m).length) d.distractorTypes = m; }
    const sr = rifFonte(x.sourceRef, k) || (s(x.fonte) ? rifFonte(x.fonte, k) : undefined);
    if (sr) d.sourceRef = sr;
    if (s(x.sottoStep)) d.subtopic = s(x.sottoStep);
    if (s(x.erroreTipico)) d.erroreTipico = s(x.erroreTipico);   // v0.59.2: mostrato nella correzione quando sbagli
    if (s(x.concetto)) d.concetto = s(x.concetto).slice(0, 60);  // blocco 6: padronanza per concetto
    return cat(x, d);
  }
  /** 04/12 motore unico B3: domanda del cervello (coda dei piani) → DomB come in Crea quiz: 5 opzioni (corretta prima), passi, ew, citazioni. */
  function daCervello(x: any, sk: string, k: string): DomB | null {
    const fill = x.tipo === 'completamento', o: string[] = Array.isArray(x.opzioni) ? x.opzioni.map(s) : [], a: string[] = Array.isArray(x.risposte) ? x.risposte.map(s).filter(Boolean) : [];
    if (!s(x.domanda) || (fill ? !a.length : o.length < 4 || o.some(v => !v))) return null;
    const passi: string[] = Array.isArray(x.passi) ? x.passi.map(s).filter(Boolean) : [];
    const d: DomB = { id: 'q-drv-' + (s(x.id) || hash(sk + '|' + s(x.domanda))), sk, t: fill ? 'fill' : 'mcq', lv: s(x.livello) || (fill ? 'Completamento' : 'Applicativo'), q: s(x.domanda),
      e: passi.length ? passi : s(x.spiegazione), stepId: k };   // U-028: niente gen (non sono esercizi a numeri): contano per padronanza e Consolida
    if (fill) { d.a = a; d.show = s(x.show) || a[0]; } else d.o = o;
    if (Array.isArray(x.spiegazioneDistrattori)) d.ew = x.spiegazioneDistrattori.map(s);
    if (Array.isArray(x.citazioni)) d.cit = x.citazioni.filter((c: any) => c && s(c.t)).map((c: any) => ({ t: s(c.t), f: s(c.f) }));
    if (s(x.fonte)) { d.r = s(x.fonte); const sr = rifFonte(x.fonte, k); if (sr) d.sourceRef = sr; }
    if (s(x.applicazione)) d.applicazione = s(x.applicazione);
    if (s(x.sottoStep)) d.subtopic = s(x.sottoStep);
    return d;
  }
  /** v0.64 quiz-v4: completamento → fill, ordinamento → sequenza (ordine giusto; mescola il runner), aperta/codice → rubrica. */
  function altroTipo(x: QuizDrive, sk: string, k: string): DomB | null {
    const l = (v: unknown) => Array.isArray(v) ? v.map(s).filter(Boolean) : [], tipo = s(x.tipo);
    if (!s(x.domanda)) return null;
    const bl = livello(x.livelloCognitivo) || livello(x.livello);
    const d: DomB = { id: 'q-drv-' + (s(x.id) || hash(sk + '|' + s(x.domanda))), sk, t: 'fill', lv: LV[bl] || 'Applicativo', q: s(x.domanda), e: s(x.spiegazione), stepId: k };
    if (tipo === 'completamento') {
      const a = l(x.risposte); if (!a.length || !s(x.domanda).includes('___')) return null;
      d.a = a; d.show = a[0];
    } else if (tipo === 'ordinamento') {
      const el = l(x.elementi); if (el.length < 3 || el.length > 7) return null;
      d.t = 'sequenza'; d.sequenzaOk = el; d.show = el.join(' → ');
    } else if (tipo === 'aperta' || tipo === 'codice') {
      const rb = l(x.rubrica); if (rb.length < 2 || rb.length > 5 || !s(x.rispostaModello) || (tipo === 'codice' && !s(x.linguaggio))) return null;
      d.t = 'risposta_aperta_rubrica'; d.rubricaPunti = rb; d.show = s(x.rispostaModello);
      if (tipo === 'codice') d.linguaCodice = s(x.linguaggio);
    } else return null;
    if (s(x.fonte)) d.r = s(x.fonte);
    if (bl) d.bloomLevel = bl as BloomN;
    if (s(x.spiegazione)) d.spiegazione = s(x.spiegazione);
    const sr = rifFonte(x.sourceRef, k) || (s(x.fonte) ? rifFonte(x.fonte, k) : undefined);
    if (sr) d.sourceRef = sr;
    if (s(x.sottoStep)) d.subtopic = s(x.sottoStep);
    if (s(x.erroreTipico)) d.erroreTipico = s(x.erroreTipico);
    if (s(x.concetto)) d.concetto = s(x.concetto).slice(0, 60);
    return d;
  }
  function falla(msg: string): never { throw new Error(msg); }

  /** Traduzione pura (nessun salvataggio, nessuna destinazione): testata nella suite Node. */
  /** 22/12 (voce 5): un quiz con il numero di una vecchia scheda archiviata prende un codice suo, se no le ridà vita (ricordo, «fatto», flashcard).
   *  La chiamano gli ingressi che salvano (file, Centro, coda), non traduci(): il Centro la usa anche solo per contare. Test: test/quiz_rinumerati.py. */
  function rinumera(j: PacchettoDrive): PacchettoDrive {
    const t = traduci(j), cod = VecchieSchede.nuovo(t.cod);
    return Stato.prendi('inn-' + cod + t.sotto) || VecchieSchede.attivo() && VecchieSchede.chiave(t.k) ? { ...j, meta: { ...j.meta, materia: t.nome, codiceMateria: cod } } : j;
  }
  function traduci(j: PacchettoDrive, oggiK = ymd(oggi())): TraduzioneDrive {
    if (!j || typeof j !== 'object') return falla('Il file non è un oggetto JSON.');
    const meta = j.meta || {}, pc = j.programmaCalendario || {}, ps = pc.pianoStrutturato || {};
    const g0 = (Array.isArray(pc.formatoGeneraMjs) ? pc.formatoGeneraMjs : []).map(s).filter(Boolean)[0] || '';
    const gc = g0 ? g0.split('|').map(s) : [];
    const sez0 = (Array.isArray(j.sottoSchede) ? j.sottoSchede : Array.isArray(ps.sottoSchede) ? ps.sottoSchede : []).filter(x => x && typeof x === 'object');
    const sotto = s(meta.sottoStep) || ((/(\d+(?:\.\d+)+)\s*$/.exec(s(meta.stepId)) || [])[1] || '') || gc[4] || '';
    if (!sotto) return falla('Manca il sotto-step (meta.sottoStep o meta.stepId).');
    if (!/^\d+(\.\d+)*$/.test(sotto)) return falla('Sotto-step non valido: ' + sotto);
    if (!Array.isArray(j.quiz) || !j.quiz.length) return falla('Il pacchetto non contiene quiz.');
    const mat = s(meta.materia), codGrezzo = s(meta.codiceMateria) || (/^[A-Za-z]{1,4}$/.test(mat) ? mat : '') || gc[0] || mat.slice(0, 1);
    const cod = codGrezzo.toUpperCase().replace(/[^A-Z]/g, '') || 'X', k = cod + sotto;
    const nome = (mat.length > 4 ? mat.charAt(0).toUpperCase() + mat.slice(1) : '') || nomeDi(cod);
    const titolo = s(meta.titolo) || gc[2] || sotto;
    const programma = (micro: MicroS[]): SottoS => {
      for (const m of micro) {
        const d = sez0.find(x => s(x.codice || x.sottoStep) === m.n)?.didattica;
        if (d && typeof d === 'object' && !Array.isArray(d)) m.didattica = d;
      }
      const didattica = ps.didattica;
      return { k, n: sotto, titolo, posizione: '', microstep: micro, innesto: true,
        ...(didattica && typeof didattica === 'object' && !Array.isArray(didattica) && { didattica }) };
    };
    const quiz = j.quiz.filter(q => q && typeof q === 'object');
    if (quiz.some(q => ImportaParti.numScheda(q.scheda))) {   // v0.58.3: formato ampliato, una scheda Gemini = una scheda dell'app
      const r = perSchede(quiz, sez0, cod, k, sotto, titolo, Number(meta.ripartizioneSchede && meta.ripartizioneSchede.totale) || 0);
      return { k, cod, nome, sotto, ud: s(meta.unitaDidattica || meta.unita) || gc[1] || '', titolo, min: Number(ps.durataTotaleMin) || r.min, dataPacchetto: gc.length ? dataDa(gc[gc.length - 1], oggiK) : '',
        sub: programma(r.micro), banche: r.banche, ripassi: ripassiDi(ps, r.mappa), domande: r.banche.reduce((a, b) => a + b.domande.length, 0), scartate: r.scartate };
    }
    const perId = new Map(quiz.map((q, i) => [s(q.id) || '#' + i, q] as [string, QuizDrive]));
    const usate = new Set<string>(), banche: { sk: string; domande: DomB[] }[] = [];
    let scart = 0;
    const raccogli = (ids: string[], sk: string): DomB[] => {
      const out: DomB[] = [];
      for (const id of ids) { const q = perId.get(id); if (!q || usate.has(id)) continue; usate.add(id); const d = domanda(q, sk, k); if (d) out.push(d); else scart++; }
      return out;
    };
    const raff = (id: string) => /raffin/i.test(s((perId.get(id) || {}).categoria));
    const micro: MicroS[] = [];
    let min = 0;
    // prima passata: gli elenchi espliciti (rangeId / schedePrioritarie) vincono sul campo sottoStep della domanda
    const elenchi = sez0.map(x => {
      const range = (x.rangeId || []).map(s);
      return { x, n: s(x.codice || x.sottoStep), idsP: [...(x.schedePrioritarie || []).map(s), ...range.filter(id => !raff(id))], idsR: [...(x.schedeRaffinamento || []).map(s), ...range.filter(raff)] };
    }).filter(e => e.n);
    const elencate = new Set(elenchi.flatMap(e => [...e.idsP, ...e.idsR]));
    for (const e of elenchi) for (const [id, q] of perId) if (!elencate.has(id) && s(q.sottoStep) === e.n) { (raff(id) ? e.idsR : e.idsP).push(id); elencate.add(id); }
    for (const { x, n, idsP, idsR } of elenchi) {
      const p = raccogli(idsP, cod + '-' + n + '-1'), r = raccogli(idsR, cod + '-' + n + '-2');
      const tit = s(x.titolo) || n, schede: SchedaS[] = [{ id: cod + '-' + n + '-1', k: 1, n: r.length ? 2 : 1, titolo: tit, tipo: 'P', problemi: false, pagine: '', quizFile: '' }];
      if (r.length) schede.push({ id: cod + '-' + n + '-2', k: 2, n: 2, titolo: tit + ' · raffinamento', tipo: 'R', problemi: false, pagine: '', quizFile: '' });
      banche.push({ sk: cod + '-' + n + '-1', domande: p });
      if (r.length) banche.push({ sk: cod + '-' + n + '-2', domande: r });
      micro.push({ n, schede });
      min += Number(x.durataMin || x.durataBracMin) || 0;
    }
    // domande non assegnate a nessuna sotto-scheda: nella prima scheda P (o in una scheda unica)
    const resto = [...perId.keys()].filter(id => !usate.has(id));
    if (resto.length) {
      if (!micro.length) { const n = sotto + '.1'; micro.push({ n, schede: [{ id: cod + '-' + n + '-1', k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' }] }); banche.push({ sk: cod + '-' + n + '-1', domande: [] }); }
      const b = banche[0]; b.domande.push(...raccogli(resto, b.sk));
    }
    const piene = banche.filter(b => b.domande.length);
    const ripassi = ripassiDi(ps, new Map());
    const sub = programma(micro);
    return { k, cod, nome, sotto, ud: s(meta.unitaDidattica || meta.unita) || gc[1] || '', titolo, min: Number(ps.durataTotaleMin) || min, dataPacchetto: gc.length ? dataDa(gc[gc.length - 1], oggiK) : '',
      sub, banche: piene, ripassi, domande: piene.reduce((a, b) => a + b.domande.length, 0), scartate: scart };
  }

  type PianoStr = NonNullable<NonNullable<PacchettoDrive['programmaCalendario']>['pianoStrutturato']>;
  /** Ripassi FSRS dagli ancoraggi (+1g/+3g/+7g); target = schede (id Gemini «…-S05» → id app «B-3.3.1-5»). */
  function ripassiDi(ps: PianoStr, mappa: Map<number, string>): RipassoDrive[] {
    const out: RipassoDrive[] = [];
    for (const a of Array.isArray(ps.ancoraggiRipassoFSRS) ? ps.ancoraggiRipassoFSRS : []) {
      const n = giorniIntervallo(s(a && a.intervallo)); if (!n) continue;
      const target = (Array.isArray(a.target) ? a.target : []).map(x => mappa.get(ImportaParti.numScheda(x)) || '').filter(Boolean);
      const gia = out.find(r => r.giorni === n);
      if (gia) { if (target.length) gia.target = [...new Set([...(gia.target || []), ...target])]; continue; }
      out.push(target.length ? { giorni: n, etichetta: s(a.intervallo), target } : { giorni: n, etichetta: s(a.intervallo) });
    }
    return out.sort((x, y) => x.giorni - y.giorni);
  }
  /**
   * Formato ampliato: ogni domanda dice la sua scheda («biologia-3.3-S05»). Il microstep viene dagli elenchi della
   * chiusura (schedePrioritarie/schedeRaffinamento con id di SCHEDE), altrimenti dal sottoStep della domanda;
   * P/R dagli elenchi, altrimenti dalla categoria. id app = <cod>-<microstep>-<n>: non dipende dall'ordine delle parti.
   */
  function perSchede(quiz: QuizDrive[], sez: SottoSchedaDrive[], cod: string, k: string, sotto: string, titolo: string, totale: number) {
    const daElenco = new Map<number, { n: string; tipo: 'P' | 'R'; tit: string }>(), titoloMicro = new Map<string, string>();
    let min = 0;
    for (const x of sez) {
      const n = s(x.codice || x.sottoStep); if (!n) continue;
      titoloMicro.set(n, s(x.titolo) || n); min += Number(x.durataBracMin || x.durataMin) || 0;
      for (const [l, tipo] of [[x.schedePrioritarie, 'P'], [x.schedeRaffinamento, 'R']] as [string[] | undefined, 'P' | 'R'][])
        for (const id of l || []) { const m = ImportaParti.numScheda(id); if (m && !daElenco.has(m)) daElenco.set(m, { n, tipo, tit: s(x.titolo) || n }); }
    }
    const ok = (n: string) => /^\d+(\.\d+)*$/.test(n) && (n === sotto || n.startsWith(sotto + '.'));
    const schede = new Map<number, { micro: string; tipo: 'P' | 'R'; qs: QuizDrive[] }>();
    let primo = 0;
    for (const q of quiz) {
      const n = ImportaParti.numScheda(q.scheda) || primo; if (!n) continue;
      if (!primo) primo = n;
      let c = schede.get(n);
      if (!c) { const e = daElenco.get(n), ms = s(q.sottoStep); c = { micro: e ? e.n : ok(ms) ? ms : sotto + '.1', tipo: e ? e.tipo : /raffin/i.test(s(q.categoria)) ? 'R' : 'P', qs: [] }; schede.set(n, c); }
      c.qs.push(q);
    }
    const nTot = Math.max(totale, ...schede.keys()), usate = new Set<string>(), perMicro = new Map<string, SchedaS[]>(), banche: { sk: string; domande: DomB[] }[] = [], mappa = new Map<number, string>();
    let scartate = 0;
    for (const n of [...schede.keys()].sort((a, b) => a - b)) {
      const c = schede.get(n)!, sk = cod + '-' + c.micro + '-' + n, dom: DomB[] = [];
      for (const q of c.qs) { const d = domanda(q, sk, k); if (!d) { scartate++; continue; } if (usate.has(d.id)) continue; usate.add(d.id); dom.push(d); }
      if (!dom.length) continue;
      mappa.set(n, sk); banche.push({ sk, domande: dom });
      const l = perMicro.get(c.micro) || []; perMicro.set(c.micro, l);
      l.push({ id: sk, k: n, n: nTot, titolo: (titoloMicro.get(c.micro) || titolo) + ' · scheda ' + n + (c.tipo === 'R' ? ' (raffinamento)' : ''), tipo: c.tipo, problemi: false, pagine: '', quizFile: '' });
    }
    const micro: MicroS[] = [...perMicro.keys()].sort(cmpNum).map(n => ({ n, schede: perMicro.get(n)! }));
    return { micro, banche, mappa, scartate, min };
  }

  // ---------- Riconoscimento: dove va? ----------
  const vociDi = (p: PkPiano) => p.giorni.flatMap(g => g.voci.filter(v => !v.speciale).map(v => ({ v, data: g.data })));
  /**
   * Corsi e piani candidati, il migliore per primo, ciascuno con il perché. Puro: riceve i corsi e i piani
   * (già con gli innesti applicati) e il giorno di oggi. id '' = «da Drive» (corso della UD / piano a parte).
   */
  function riconosci(t: { k: string; cod: string; nome: string; sotto: string; ud: string; dataPacchetto: string }, corsi: PkStep[], piani: PkPiano[], oggiK = ymd(oggi())): { corsi: DestinazioneDrive[]; piani: DestinazioneDrive[] } {
    const ud = udDi(t.sotto), idDrv = CORSO_DRV + ud, c: DestinazioneDrive[] = [];
    let drv: DestinazioneDrive | null = null;
    for (const pk of corsi) {
      if (pk.id.startsWith(CORSO_DRV) && pk.id !== idDrv) continue;
      const m = pk.materie.find(x => x.m === t.cod);
      const nativo = !!(m && m.sottostep.some(x => x.k === t.k && !x.innesto));
      const prima = m ? m.sottostep.filter(x => cmpNum(x.n, t.sotto) < 0 && udDi(x.n) === ud).sort((a, b) => cmpNum(a.n, b.n)).pop() : undefined;
      let punti = 10, motivo = 'Corso senza ' + t.nome + ': la aggiunge';
      if (nativo) { punti = 100; motivo = 'Contiene già ' + t.k + ': le domande vanno sulle sue schede'; }
      else if (m && pk.step === ud) { punti = 90; motivo = prima ? t.k + ' va dopo ' + prima.k + ' (stessa UD ' + ud + ')' : 'Stessa UD ' + ud + ' e stessa materia'; }
      else if (pk.step === ud) { punti = 75; motivo = 'Stessa UD ' + ud + ': aggiunge ' + t.nome; }
      else if (m) { punti = Math.max(20, 60 - Math.abs(pk.step - ud) * 5); motivo = 'Stessa materia, ma è lo step ' + pk.step; }
      else if (pk.proprio) punti = 15;
      if (pk.id === idDrv) { drv = { id: '', titolo: pk.titolo, punti: 0, motivo: '' }; continue; }
      c.push({ id: pk.id, titolo: pk.titolo, punti, motivo });
    }
    const alto = c.some(x => x.punti >= 75);
    // U-191: corso e piano a parte sono gli stessi per i quiz da Drive e per quelli scritti nel Centro: nome neutro, «importati»
    c.push({ id: '', titolo: drv ? drv.titolo : 'Nuovo corso «Step ' + ud + (t.ud ? ' (' + t.ud + ')' : '') + ' · importati»', punti: alto ? 30 : 70,
      motivo: alto ? 'Un corso a parte per la UD ' + ud : 'Nessun tuo corso ha la UD ' + ud + ': ' + (drv ? 'va con gli altri ' + t.nome + ' ' + ud + '.x importati' : 'ne crea uno (ci andranno anche gli altri ' + ud + '.x)') });
    const pacchettoOk = t.dataPacchetto && t.dataPacchetto >= oggiK ? t.dataPacchetto : '';
    const p: DestinazioneDrive[] = [];
    for (const pi of piani) {
      if (pi.id === PIANO_DRV) continue;
      // U-191: un piano già finito (ultimo giorno passato) non prende la stella: allungarlo a oggi non è la scelta migliore
      const fine = pi.giorni.reduce((m, g) => g.data > m ? g.data : m, ''), finito = !!fine && fine < oggiK, giu = finito ? 70 : 0, cosa = finito ? ' · piano finito il ' + breve(fine) : '';
      const voci = vociDi(pi).filter(x => !x.v.innesto), gia = voci.find(x => x.v.k === t.k), raff = pi.modo === 'raffinamento' ? 25 : 0;
      if (gia) { p.push({ id: pi.id, titolo: pi.titolo, punti: 100 - raff - giu, data: gia.data >= oggiK ? gia.data : oggiK, motivo: (gia.data >= oggiK ? 'Già previsto il ' + breve(gia.data) : 'Era previsto il ' + breve(gia.data) + ' (in ritardo): lo porto a oggi') + cosa }); continue; }
      const stessa = voci.filter(x => materiaDi(x.v.k) === t.cod && /^[A-Z]+\d/.test(x.v.k));
      const prec = stessa.filter(x => cmpNum(numeroK(x.v.k), t.sotto) < 0).sort((a, b) => cmpNum(numeroK(a.v.k), numeroK(b.v.k))).pop();
      if (prec) { const d = pacchettoOk || [piuGiorni(prec.data, 1), oggiK].sort().pop()!; p.push({ id: pi.id, titolo: pi.titolo, punti: 80 - raff - giu, data: d, motivo: 'Dopo ' + prec.v.k + ' (' + breve(prec.data) + ')' + cosa }); continue; }
      p.push({ id: pi.id, titolo: pi.titolo, punti: (stessa.length ? 60 : 40) - raff - giu, data: pacchettoOk || oggiK, motivo: (stessa.length ? 'Piano con ' + t.nome : 'Piano senza ' + t.nome) + cosa });
    }
    p.push({ id: '', titolo: '📥 Piano «Quiz importati»', punti: 35, data: pacchettoOk || oggiK, motivo: 'Un piano a parte solo per i quiz importati' });
    const ord = (a: DestinazioneDrive, b: DestinazioneDrive) => b.punti - a.punti;
    return { corsi: c.sort(ord), piani: p.sort(ord) };
  }

  // ---------- Innesti: applicati in lettura da Studio ----------
  const innesti = () => Stato.tutti<InnestoRec>('innesto').filter(x => x && x.sub && x.k).sort((a, b) => cmpNum(numeroK(a.k), numeroK(b.k)));
  /** I corsi con dentro i sotto-step innestati (copie: i pacchetti salvati non cambiano). */
  function applicaCorsi(base: PkStep[]): PkStep[] {
    const inn = innesti(); if (!inn.length) return base;
    const out = base.slice(), copiati = new Set<PkStep>();
    for (const x of inn) {
      let i = x.corso ? out.findIndex(p => p.id === x.corso) : -1;
      if (i < 0) {
        const ud = udDi(numeroK(x.k)), id = CORSO_DRV + ud; i = out.findIndex(p => p.id === id);
        if (i < 0) { out.push({ tipo: 'step', id, step: ud, titolo: 'Step ' + ud + (x.ud ? ' (' + x.ud + ')' : '') + ' · importati', aggiornato: x.aggiornato, proprio: true, descrizione: 'Quiz importati (Drive o Centro)', risorse: { libri: {}, quiz: {} }, materie: [] }); i = out.length - 1; copiati.add(out[i]); }
      }
      if (!copiati.has(out[i])) { out[i] = { ...out[i], materie: out[i].materie.slice() }; copiati.add(out[i]); }
      const pk = out[i];
      let mi = pk.materie.findIndex(m => m.m === x.cod);
      if (mi < 0) { pk.materie.push({ m: x.cod, nome: x.nome, libro: '', sottostep: [] }); mi = pk.materie.length - 1; }
      const mat = pk.materie[mi] = { ...pk.materie[mi], sottostep: pk.materie[mi].sottostep.slice() };
      const j = mat.sottostep.findIndex(z => z.k === x.k);
      if (j >= 0) {   // le domande vanno sulle schede per id; si aggiungono microstep o dettagli didattici mancanti
        const es = mat.sottostep[j], nuovi = x.sub.microstep.filter(m => !es.microstep.some(e => e.n === m.n));
        const microstep = es.microstep.map(m => {
          const didattica = x.sub.microstep.find(d => d.n === m.n)?.didattica;
          return didattica && !m.didattica ? { ...m, didattica } : m;
        });
        const didattica = es.didattica || x.sub.didattica;
        if (nuovi.length || didattica !== es.didattica || microstep.some((m, i) => m !== es.microstep[i])) {
          mat.sottostep[j] = { ...es, ...(didattica && { didattica }), microstep: [...microstep, ...nuovi.map(m => ({ ...m, innesto: true }))] };
        }
      } else {
        const dopo = mat.sottostep.findIndex(z => cmpNum(z.n, x.sub.n) > 0);
        mat.sottostep.splice(dopo < 0 ? mat.sottostep.length : dopo, 0, { ...x.sub, innesto: true });
      }
    }
    return out.sort((a, b) => a.step - b.step);
  }
  /** I piani con le voci innestate (lo step il giorno scelto + i ripassi del pacchetto). */
  function applicaPiani(base: PkPiano[]): PkPiano[] {
    const inn = innesti(); if (!inn.length) return base;
    const out = base.slice(), copiati = new Set<PkPiano>();
    const metti = (pid: string, data: string, v: VocePiano) => {
      let i = out.findIndex(p => p.id === pid);
      if (i < 0) { out.push({ tipo: 'piano', id: PIANO_DRV, titolo: '📥 Quiz importati', aggiornato: '', giorniTeoria: 0, proprio: true, nota: 'Quiz importati (Drive o Centro)', giorni: [] }); i = out.length - 1; copiati.add(out[i]); }
      if (!copiati.has(out[i])) { out[i] = { ...out[i], giorni: out[i].giorni.slice() }; copiati.add(out[i]); }
      const p = out[i], gi = p.giorni.findIndex(g => g.data === data);
      if (gi >= 0) p.giorni[gi] = { ...p.giorni[gi], voci: [...p.giorni[gi].voci, v] };
      else { p.giorni.push({ data, voci: [v] }); p.giorni.sort((a, b) => a.data < b.data ? -1 : a.data > b.data ? 1 : 0); }
    };
    for (const x of inn) {
      const pid = x.piano && base.some(p => p.id === x.piano) ? x.piano : PIANO_DRV;
      const dest = base.find(p => p.id === pid);
      if (!(dest && dest.giorni.some(g => g.voci.some(v => v.k === x.k && !v.speciale)))) metti(pid, x.data, { k: x.k, t: x.titolo, min: x.min || undefined, innesto: true });
      for (const r of x.ripassi || []) metti(pid, piuGiorni(x.data, r.giorni), { k: 'RIP-' + x.k + '-' + r.giorni, t: '🔁 Ripasso ' + x.nome + ' ' + numeroK(x.k) + ' (' + r.etichetta + (r.target && r.target.length ? ' · ' + r.target.length + (r.target.length === 1 ? ' scheda' : ' schede') : '') + ')', speciale: true, isRipassoFSRS: true, innesto: true });
    }
    return out;
  }

  // ---------- Salvataggio e spostamento ----------
  const pianoSalvato = (pid: string): PkPiano | null => { const r = pid ? Stato.rec.get('pk-' + pid) : undefined; return r && !r.deleted && r.contenuto && r.contenuto.tipo === 'piano' ? r.contenuto as PkPiano : null; };
  const giaNelPiano = (p: PkPiano | null, k: string) => { if (!p) return ''; for (const g of p.giorni) if (g.voci.some(v => v.k === k && !v.speciale)) return g.data; return ''; };
  /** Mette (o rimette) l'innesto nel corso/piano/giorno scelti. Se il piano prevedeva già lo step in un altro
   *  giorno lo SPOSTA (record 'spostamento', come a mano) invece di duplicarlo. */
  function applicaScelta(x: InnestoRec, sc: SceltaDrive): void {
    const corsoReale = sc.corso && !sc.corso.startsWith(CORSO_DRV) && Stato.rec.get('pk-' + sc.corso) ? sc.corso : '';
    const pianoReale = sc.piano && pianoSalvato(sc.piano) ? sc.piano : '';
    if (x.spostato) Studio.sposta(x.k, null, x.spostato);
    x.spostato = undefined;
    const gia = giaNelPiano(pianoSalvato(pianoReale), x.k);
    if (gia && gia !== sc.data) { Studio.sposta(x.k, sc.data, pianoReale); x.spostato = pianoReale; }
    x.corso = corsoReale; x.piano = pianoReale; x.data = sc.data; x.aggiornato = ymd(new Date());
    Stato.salva(x);
  }
  /** Banca: una scheda già con domande di un altro pacchetto le tiene, e riceve anche le nostre. */
  function salvaBanche(idInn: string, banche: { sk: string; domande: DomB[] }[], vecchie: string[]): string[] {
    const nuove = new Set(banche.map(b => b.sk));
    for (const b of banche) {
      const r = Stato.prendi<BancaImcRec>('bq-' + b.sk);
      if (r && r.pk !== idInn) { r.domande = (r.domande || []).filter(d => !String(d.id).startsWith('q-drv-')).concat(b.domande); Stato.salva(r, true); }
      else Stato.salva({ id: 'bq-' + b.sk, type: 'bancaimc', updatedAt: 0, sk: b.sk, pk: idInn, domande: b.domande } as BancaImcRec, true);
    }
    for (const sk of vecchie) if (!nuove.has(sk)) togliBanca(idInn, sk);
    return [...nuove];
  }
  function togliBanca(idInn: string, sk: string): void {
    const r = Stato.prendi<BancaImcRec>('bq-' + sk); if (!r) return;
    if (r.pk === idInn) { Stato.elimina(r.id); return; }
    r.domande = (r.domande || []).filter(d => !String(d.id).startsWith('q-drv-')); Stato.salva(r, true);
  }
  /** v0.58.1 → v0.58.2: il corso 'drv-<m>-<n>' e il piano 'drv-piano-<m>-<n>' a parte spariscono (le banche passano all'innesto). */
  function togliVecchio(cod: string, sotto: string, idInn: string): void {
    const c = 'drv-' + cod.toLowerCase() + '-' + sotto;
    for (const r of Stato.tutti<BancaImcRec>('bancaimc', true)) if (r.pk === c) { r.pk = idInn; Stato.salva(r, true); }
    if (Stato.prendi('pk-' + c)) Stato.elimina('pk-' + c);
    if (Stato.prendi('pk-drv-piano-' + cod.toLowerCase() + '-' + sotto)) Stato.elimina('pk-drv-piano-' + cod.toLowerCase() + '-' + sotto);
  }
  /** Importa: salva l'innesto (stesso id a ogni reimportazione: aggiorna, non duplica) e lo mette nel posto scelto. */
  /** v0.58.3 (a parti): tiene le schede già importate che questa volta mancano (parte spostata/non ancora rilevata). */
  function accumula(t: TraduzioneDrive, prima: InnestoRec): TraduzioneDrive {
    const nuove = new Set(t.banche.map(b => b.sk)), tenute = (prima.banche || []).filter(sk => !nuove.has(sk) && Stato.prendi<BancaImcRec>('bq-' + sk));
    if (!tenute.length) return t;
    const micro = t.sub.microstep.map(m => ({ ...m, schede: m.schede.slice() }));
    for (const m of prima.sub.microstep) for (const sc of m.schede) {
      if (!tenute.includes(sc.id)) continue;
      let dm = micro.find(x => x.n === m.n); if (!dm) { dm = { n: m.n, schede: [] }; micro.push(dm); }
      if (!dm.schede.some(x => x.id === sc.id)) dm.schede.push(sc);
    }
    for (const m of micro) m.schede.sort((a, b) => a.k - b.k);
    micro.sort((a, b) => cmpNum(a.n, b.n));
    const tenuteB = tenute.map(sk => ({ sk, domande: (Stato.prendi<BancaImcRec>('bq-' + sk)!.domande || []).filter(d => String(d.id).startsWith('q-drv-')) }));
    const banche = [...t.banche, ...tenuteB];
    return { ...t, sub: { ...t.sub, microstep: micro }, banche, domande: banche.reduce((a, b) => a + b.domande.length, 0) };
  }
  function salva(t: TraduzioneDrive, sc: SceltaDrive, file = '', opz: { accumula?: boolean; rapporto?: RapportoQuiz } = {}): InnestoRec {
    const id = 'inn-' + t.k, prima = Stato.prendi<InnestoRec>(id);
    togliVecchio(t.cod, t.sotto, id);
    if (prima && prima.sub && opz.accumula) t = accumula(t, prima);
    if (prima && prima.sub) t.sub.svolto = prima.sub.svolto;
    const x: InnestoRec = { ...(prima || { id, type: 'innesto', updatedAt: 0 } as InnestoRec), k: t.k, cod: t.cod, nome: t.nome, ud: t.ud, titolo: t.titolo, min: t.min, sub: t.sub,
      ripassi: t.ripassi, file: file || (prima && prima.file) || '', banche: [], corso: '', piano: '', data: sc.data, aggiornato: '' };
    if (opz.rapporto) x.rapporto = opz.rapporto; else delete x.rapporto;
    if (VecchieSchede.attivo()) x.nuovo = true;
    x.banche = salvaBanche(id, t.banche, prima ? prima.banche || [] : []);
    applicaScelta(x, sc);
    Stato.notifica();
    return x;
  }
  /** Cambia percorso a un innesto già importato. */
  function sposta(k: string, sc: SceltaDrive): boolean { const x = Stato.prendi<InnestoRec>('inn-' + k); if (!x) return false; applicaScelta(x, sc); Stato.notifica(); return true; }
  /** Toglie un innesto (le sue domande spariscono; i progressi restano, come sempre). */
  function rimuovi(k: string): void {
    const x = Stato.prendi<InnestoRec>('inn-' + k); if (!x) return;
    if (x.spostato) Studio.sposta(x.k, null, x.spostato);
    for (const sk of x.banche || []) togliBanca(x.id, sk);
    Stato.elimina(x.id); Stato.notifica();
  }
  /** 22/12 (utente: «provo a levare gli argomenti e non me lo fa fare»): un corso «importati» o un argomento innestato esiste solo in lettura, quindi
   *  «Elimina» e «Modifica» devono toccare l'innesto, non la copia del corso. */
  const importati = (pk: { id: string }) => pk.id.startsWith(CORSO_DRV);
  /** Gli innesti che si vedono in quel corso, o quello dell'argomento `k`. */
  const nelCorso = (pk: PkStep, k = ''): InnestoRec[] => innesti().filter(x => (!k || x.k === k) && pk.materie.some(m => m.m === x.cod && m.sottostep.some(s => s.k === x.k)));
  const quante = (l: InnestoRec[]) => { const n = l.reduce((s, x) => s + (x.banche || []).reduce((t, sk) => { const r = Stato.prendi<BancaImcRec>('bq-' + sk); return t + (r?.domande || []).filter(d => r!.pk === x.id || String(d.id).startsWith('q-drv-')).length; }, 0), 0); return n ? plurale(n, 'domanda', 'domande') : ''; };
  /** Che cosa sparisce, per la conferma. */
  const perdita = (l: InnestoRec[]): string => { const q = quante(l); return (q ? 'Con ' + (l.length > 1 ? 'loro' : 'lui') + (q[0] === '1' && q[1] === ' ' ? ' sparisce ' : ' spariscono ') + q + '. ' : '') + 'Punteggi e statistiche restano. Puoi annullare subito dopo.'; };
  /** Toglie gli innesti (e il corso `pid`, se c'è) con «Annulla», che rimette argomenti, domande e giorno com'erano. */
  function eliminaImportati(l: InnestoRec[], testo: string, pid = '', cambia?: () => void): void {
    const ids = l.flatMap(x => [x.id, ...(x.banche || []).map(sk => 'bq-' + sk), ...(x.spostato ? [x.spostato === 'piano' ? 'sp-' + x.k : 'sp-' + x.spostato + '-' + x.k] : [])]).concat(pid ? 'pk-' + pid : []);
    const copie = ids.map(id => Stato.prendi(id)).filter((r): r is Rec => !!r).map(r => JSON.parse(JSON.stringify(r)) as Rec);
    for (const x of l) rimuovi(x.k);
    cambia?.(); if (pid && !cambia) Stato.elimina('pk-' + pid);
    avviso(testo, 10000, undefined, [{ testo: 'Annulla', fn: () => { for (const c of copie) Stato.salva(c, true); Stato.notifica(); avviso('Ripristinato.'); } }]);
  }
  /** L'argomento («B3.3») o la scheda («B-3.3.1-2») era in un quiz importato che è stato eliminato e non sta in nessun corso: i suoi punteggi
   *  restano salvati ma non contano più in ricordo, punti deboli ed errori. Reimportandolo tornano. */
  function tolto(k: string): boolean {
    const m = /^([A-Z]+)-?(\d+(?:\.\d+)+)/.exec(k || ''); if (!m) return false;
    for (let n = m[2]; n.includes('.'); n = n.slice(0, n.lastIndexOf('.'))) { const r = Stato.rec.get('inn-' + m[1] + n); if (r) return !!r.deleted && !Studio.trovaSotto(m[1] + n); }
    return false;
  }
  /** Titolo e giorno di un argomento innestato: stanno nell'innesto. */
  function ritocca(x: InnestoRec, titolo: string, data: string): void {
    x.titolo = titolo; x.sub = { ...x.sub, titolo };
    applicaScelta(x, { corso: x.corso || '', piano: x.piano || '', data });
  }
  /** I pacchetti a parte della v0.58.1 diventano innesti (corso/piano «da Drive», giorno di prima). */
  /** R1 allineamento (06/12): gira anche all'avvio dal registro MIGRAZIONI (09-main.ts), con la stessa attesa del sync se c'è un account.
   *  Idempotente: salta se l'innesto esiste e mette la lapide al vecchio pacchetto. Le chiamate all'apertura dei fogli restano
   *  (pacchetti arrivati dopo l'avvio, es. da un backup ripristinato). */
  function migraVecchi(): number {
    if (!migrazioniPronte()) return 0;
    let n = 0;
    for (const r of Stato.tutti<Rec>('pacchetto', true)) {
      const c = r.contenuto as PkStep, m = /^pk-drv-([a-z]+)-(\d+(?:\.\d+)*)$/.exec(r.id);
      if (!m || r.deleted || !c || c.tipo !== 'step' || Stato.prendi('inn-' + m[1].toUpperCase() + m[2])) continue;
      const mat = c.materie[0], sub = mat && mat.sottostep[0]; if (!sub) continue;
      const vp = Stato.prendi<Rec>('pk-drv-piano-' + m[1] + '-' + m[2]), data = giaNelPiano(vp ? vp.contenuto as PkPiano : null, sub.k) || ymd(oggi());
      const banche = Stato.tutti<BancaImcRec>('bancaimc', true).filter(b => b.pk === c.id).map(b => b.sk);
      Stato.salva({ id: 'inn-' + sub.k, type: 'innesto', updatedAt: 0, k: sub.k, cod: mat.m, nome: mat.nome, ud: (c.descrizione || '').replace(/^[^·]*·?\s*/, ''), titolo: sub.titolo, min: 0, sub: { ...sub, innesto: true },
        corso: '', piano: '', data, ripassi: [], banche, file: '', aggiornato: ymd(new Date()) } as InnestoRec);
      togliVecchio(mat.m, m[2], 'inn-' + sub.k); n++;
    }
    if (n) Stato.notifica();
    return n;
  }

  interface FileDrive { id: string; name: string; cartella: string; modificato?: string; }
  /** I .json nelle cartelle «… quiz» (biologia quiz, fisica quiz, chimica quiz…), con la data di modifica. */
  async function elenca(): Promise<FileDrive[]> {
    const cartelle = (await Drive.cercaCartelle('quiz')).filter(c => /(^|\s)quiz$/i.test(c.name.trim()));
    const out: FileDrive[] = [];
    for (const c of cartelle) for (const f of await Drive.elencaCompleti(c.id)) if (/\.json$/i.test(f.name)) out.push({ id: f.id, name: f.name, cartella: c.name, modificato: f.modifiedTime || '' });
    return out.sort((a, b) => (Number(eNomeQuiz(b.name)) - Number(eNomeQuiz(a.name))) || a.name.localeCompare(b.name, 'it', { numeric: true }));
  }
  /** Scarica e riconosce dal CONTENUTO (intero / parte / chiusura). Un JSON illeggibile resta in elenco con l'errore. */
  /** v0.61: un testo (file di Drive, incollato o scelto) → voci lette, una per blocco quiz (Contratto: ID, esatta e meta dall'app).
   *  Serve strumenti-quiz.js già caricato. */
  function daTesto(testo: string, b: { id: string; name: string; cartella: string; modificato: string }): { voci: FileQuizLetto[]; lettura: LetturaAI } {
    const r = Contratto.pacchetti(testo), ps = r.pacchetti.map(p => p as unknown as PacchettoDrive).filter(p => ImportaParti.classifica(p) !== 'ignoto');
    if (!ps.length) {
      // U-075: un .imcpack (export dell'app, corso intero senza step) non è un quiz da inserire in uno step: si offre «Importa come corso»
      const j = JsonAI.parseTollerante(testo).dati;
      if (j && typeof j === 'object' && j.formato === 'imcpack-v1' && !Dominio.valida(j)) return { voci: [{ ...b, tipo: 'ignoto', step: '', json: null, imcpack: j, errore: 'È un corso .imcpack, senza step' }], lettura: r.lettura };
      return { voci: [{ ...b, tipo: 'ignoto', step: '', json: null, errore: r.lettura.errori[0] || r.lettura.avvisi[0] || 'Non è un pacchetto quiz' }], lettura: r.lettura };
    }
    return { voci: ps.map((j, k) => ({ ...b, id: ps.length > 1 ? b.id + '#' + (k + 1) : b.id, tipo: ImportaParti.classifica(j), step: ImportaParti.stepDi(j), json: j })), lettura: r.lettura };
  }
  async function leggiTutti(files: FileDrive[]): Promise<FileQuizLetto[]> {
    const out: FileQuizLetto[][] = new Array(files.length);
    let i = 0;
    const lavora = async () => { while (i < files.length) { const n = i++, f = files[n], b = { id: f.id, name: f.name, cartella: f.cartella, modificato: f.modificato || '' };
      try { out[n] = daTesto(await Drive.scaricaTesto(f.id), b).voci; }
      catch (e: unknown) { if (String(e instanceof Error ? e.message : e) === 'NOLOGIN') throw e; out[n] = [{ ...b, tipo: 'ignoto', step: '', json: null, errore: 'JSON non valido' }]; }
    } };
    await Promise.all([lavora(), lavora(), lavora(), lavora()]);
    return out.flat();
  }
  async function leggiFile(f: FileDrive): Promise<TraduzioneDrive> { return traduci(JsonAI.leggiFile(await Drive.scaricaTesto(f.id)) as PacchettoDrive); }
  /** Una voce dell'elenco → traduzione + rapporto di qualità (puro, testato in Node). */
  function preparaGruppo(g: GruppoQuiz, oggiK = ymd(oggi()), prima = (j: PacchettoDrive) => j): { t: TraduzioneDrive; rapporto: RapportoQuiz } {
    const u = ImportaParti.unisci(g);
    const rapporto = ImportaParti.valida(u.pacchetto, { bloccanti: u.bloccanti, duplicati: u.duplicati, completo: g.tipo === 'intero' || g.stato === 'completo' });
    if (g.tipo === 'parti' && !g.chiusura) rapporto.avvisi.unshift('Manca il file di chiusura: importo domande e schede, il piano dei ripassi arriverà con la chiusura');
    if (g.tipo === 'parti' && g.mancanti.length) rapporto.avvisi.unshift('Mancano le schede ' + g.mancanti.map(n => 'S' + String(n).padStart(2, '0')).join(', '));
    const t = traduci(prima(u.pacchetto), oggiK);
    if (t.scartate) rapporto.avvisi.push(t.scartate + ' domande scartate (opzioni ≠ 4 o «esatta» fuori 0..3)');
    return { t, rapporto };
  }
  /** Destinazioni proposte per un pacchetto, sui corsi e piani attuali. */
  const proponi = (t: { k: string; cod: string; nome: string; sotto: string; ud: string; dataPacchetto: string }) => riconosci(t, Studio.pkStep(), Studio.pianiAttivi());

  // ---------- Interfaccia ----------
  const nomeCorso = (x: InnestoRec) => { const p = x.corso && Studio.pkStep().find(c => c.id === x.corso); return p ? p.titolo : 'Step ' + udDi(numeroK(x.k)) + ' · importati'; };
  const nomePiano = (x: InnestoRec) => { const p = x.piano && Studio.pkPiani().find(c => c.id === x.piano); return p ? p.titolo : '📥 Quiz importati'; };
  const dove = (x: InnestoRec) => nomeCorso(x) + ' · ' + nomePiano(x) + ', ' + (x.data === ymd(oggi()) ? 'oggi' : breve(x.data));
  /** Il pannello «Dove lo metto?»: corso e piano riconosciuti (cambiabili), giorno, conferma. */
  function pannelloScelta(k: string, titolo: string, d: { corsi: DestinazioneDrive[]; piani: DestinazioneDrive[] }, iniziale: SceltaDrive | null, etichetta: string, ok: (sc: SceltaDrive) => void): HTMLElement {
    k = titolo.split(' · ')[0];   // le etichette per i lettori di schermo dicono «Biologia 1.1», non il codice (prima dell'import la sigla non c'è ancora)
    const opz = (l: DestinazioneDrive[]) => l.map((x, i) => [x.id, (i === 0 ? '★ ' : '') + x.titolo] as [string, string]);
    const motivoC = h('div.tenue.piccolo'), motivoP = h('div.tenue.piccolo');
    const giorno = h('input', { type: 'date', 'aria-label': 'Giorno nel piano per ' + k, value: (iniziale && iniziale.data) || d.piani[0].data || ymd(oggi()) }) as HTMLInputElement;
    const sc = selettore(opz(d.corsi), iniziale && d.corsi.some(x => x.id === iniziale.corso) ? iniziale.corso : d.corsi[0].id, () => aggiorna(false));
    const sp = selettore(opz(d.piani), iniziale && d.piani.some(x => x.id === iniziale.piano) ? iniziale.piano : d.piani[0].id, () => aggiorna(true));
    sc.setAttribute('aria-label', 'Corso di destinazione per ' + k); sp.setAttribute('aria-label', 'Piano di destinazione per ' + k);
    function aggiorna(nuovaData: boolean) {
      const c = d.corsi.find(x => x.id === sc.value), p = d.piani.find(x => x.id === sp.value);
      motivoC.textContent = c ? '🧭 ' + c.motivo : ''; motivoP.textContent = p ? '🗓 ' + p.motivo : '';
      if (nuovaData && p && p.data) giorno.value = p.data;
    }
    aggiorna(false);
    return h('div.innesto-scelta', { style: { margin: '8px 0', padding: '8px', border: '1px solid var(--bordo, #8884)', borderRadius: '10px' } },
      h('div.forte.piccolo', null, 'Dove lo metto? ' + titolo),
      riga('Corso', sc), motivoC, riga('Piano', sp), motivoP, riga('Giorno', giorno),
      h('div.bottoni', null, h('button.btn', { 'aria-label': etichetta + ' ' + k, onclick: () => ok({ corso: sc.value, piano: sp.value, data: giorno.value || ymd(oggi()) }) }, '✓ ' + etichetta)));
  }
  /** Gli innesti già fatti, con «Cambia percorso» e «Togli». */
  function listaInnesti(cont: HTMLElement): void {
    svuota(cont);
    const l = innesti(); if (!l.length) return;
    cont.appendChild(h('div.gruppo-titolo', null, 'Già nei tuoi programmi'));
    for (const x of l) {
      const zona = h('div'), info = h('div.tenue.piccolo', null, '→ ' + dove(x));
      const cambia = h('button.btn.neutro', { 'aria-label': 'Cambia percorso ' + Studio.sigla(x.k) }, 'Cambia percorso') as HTMLButtonElement;
      cambia.onclick = () => {
        if (zona.firstChild) { svuota(zona); return; }
        const t = { k: x.k, cod: x.cod, nome: x.nome, sotto: numeroK(x.k), ud: x.ud, dataPacchetto: '' };
        zona.appendChild(pannelloScelta(x.k, x.nome + ' ' + numeroK(x.k), proponi(t), { corso: x.corso, piano: x.piano, data: x.data }, 'Sposta qui', scelta => {
          sposta(x.k, scelta); avviso('🧭 ' + Studio.sigla(x.k) + ' → ' + dove(Stato.prendi<InnestoRec>(x.id)!), 5000); listaInnesti(cont);
        }));
      };
      const togli = h('button.btn-testo', { 'aria-label': 'Togli ' + Studio.sigla(x.k), onclick: () => { chiedi('Togliere ' + Studio.sigla(x.k) + ' dai programmi?', [{ testo: 'Togli', valore: 'si', pericolo: true }], perdita([x])).then(r => { if (r) { eliminaImportati([x], Studio.sigla(x.k) + ' tolto dai programmi.'); listaInnesti(cont); } }); } }, 'Togli');
      cont.appendChild(h('div.cat-riga', null, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', null, Studio.etichetta(x.k) + ' · ' + x.titolo), info, zona), h('div.bottoni', null, cambia, togli)));
    }
  }
  /** Foglio senza Drive: solo i percorsi dei quiz già importati. */
  function gestisci(): void {
    migraVecchi();
    const cont = h('div');
    foglio({ titolo: 'Percorsi dei quiz importati', corpo: cont });
    listaInnesti(cont);
    if (!cont.firstChild) cont.appendChild(h('p.tenue', null, 'Nessun quiz importato da Drive. Usa «📥 Importa quiz da Drive».'));
  }
  const pad2 = (n: number) => String(n).padStart(2, '0');
  const nomeStep = (step: string) => { const m = /^(.+?)-(\d+(?:\.\d+)*)$/.exec(step); return m ? m[1].charAt(0).toUpperCase() + m[1].slice(1) + ' ' + m[2] : step; };
  /** Riga di testo di una voce a parti: «Biologia 3.3 · 19 schede · 342 domande · 8/10 parti». */
  function rigaGruppo(g: GruppoQuiz): { titolo: string; stato: string } {
    const titolo = nomeStep(g.step) + ' · ' + g.totaleSchede + ' schede · ' + g.domande + ' domande · ' + g.parti.length + '/' + (g.partiAttese || '?') + ' parti';
    const stato = g.stato === 'completo' ? '✅ Completo'
      : g.stato === 'senza-chiusura' ? '⏳ Manca il file di chiusura (piano e ripassi)'
      : '🧩 Mancano parti' + (g.mancanti.length ? ': schede ' + g.mancanti.map(n => 'S' + pad2(n)).join(', ') : g.domandeAttese ? ' (' + g.domande + '/' + g.domandeAttese + ' domande)' : '');
    return { titolo, stato };
  }
  /** Il riepilogo di qualità (zero token): bloccanti in rosso, avvisi, misure. */
  function riepilogo(r: RapportoQuiz): HTMLElement {
    const n = r.bloccanti.length, a = r.avvisi.length;
    return h('details.drv-qualita', null, h('summary.piccolo', null, n ? '⛔ ' + n + ' bloccanti (saltati) · ' + a + ' avvisi' : a ? '⚠️ ' + a + ' avvisi di qualità' : '✓ Controllo qualità superato'),
      h('ul.piccolo', { style: { margin: '4px 0', paddingLeft: '18px' } }, ...r.bloccanti.slice(0, 12).map(x => h('li', { style: { color: 'var(--rosso, #c0392b)' } }, x)), ...r.avvisi.map(x => h('li', null, x)), ...r.righe.map(x => h('li.tenue', null, x))));
  }
  /** Voci lette → righe dell'elenco con «Importa» (riconosce il posto e lo propone). Torna il testo di stato. */
  function mostraGruppi(letti: FileQuizLetto[], lista: HTMLElement, gia: HTMLElement, f: { chiudi(): void }): string {
    const gruppi = ImportaParti.raggruppa(letti.filter(x => x.tipo !== 'ignoto')), ignoti = letti.filter(x => x.tipo === 'ignoto');
    for (const g of gruppi) {
      const esito = h('div.tenue.piccolo'), zona = h('div');
      let prep: { t: TraduzioneDrive; rapporto: RapportoQuiz } | null = null, errore = '';
      try { prep = preparaGruppo(g, undefined, rinumera); } catch (e: unknown) { errore = String(e instanceof Error ? e.message : e); }
      const man = g.files[0].id.startsWith('man-'), etichetta = g.tipo === 'intero' && !(man && g.step) ? g.files[0].name : nomeStep(g.step);   // v0.61: import manuale → nome dello step
      const btn = h('button.btn', { 'aria-label': 'Importa ' + etichetta }, Stato.prendi('inn-' + (prep ? prep.t.k : '')) ? 'Reimporta' : 'Importa') as HTMLButtonElement;
      if (!prep) { btn.disabled = true; esito.textContent = '✗ ' + errore; }
      btn.onclick = () => {
        if (!prep) return;
        const { t, rapporto } = prep, d = proponi(t), prima = Stato.prendi<InnestoRec>('inn-' + t.k);
        svuota(zona);
        esito.textContent = 'Riconosciuto: ' + t.nome + ' ' + t.sotto + (t.ud ? ' · ' + t.ud : '') + ' · ' + t.domande + ' domande' + (t.scartate ? ' (' + t.scartate + ' scartate)' : '') + (t.dataPacchetto ? ' · pacchetto del ' + breve(t.dataPacchetto) : '');
        zona.appendChild(pannelloScelta(t.k, t.nome + ' ' + t.sotto + ' · ' + t.titolo, d, prima ? { corso: prima.corso, piano: prima.piano, data: prima.data } : null, 'Inserisci', sc => {
          const t0 = performance.now(), inn = salva(t, sc, etichetta, { accumula: g.tipo === 'parti', rapporto });
          console.info('ImportaDrive.salva', t.k, t.domande, 'domande', Math.round(performance.now() - t0), 'ms');
          svuota(zona); btn.textContent = 'Reimporta';
          esito.textContent = '✓ ' + t.domande + ' domande in Banca · ' + dove(inn) + (g.tipo === 'parti' && !g.chiusura ? ' · il piano arriverà con il file di chiusura' : '');
          listaInnesti(gia);
          avviso('📥 ' + Studio.sigla(t.k) + ' → ' + dove(inn), 5000, () => { f.chiudi(); vai('oggi'); });
        }));
      };
      let titolo: string, sotto: string;
      if (g.tipo === 'intero') { titolo = etichetta; sotto = '📁 ' + g.files[0].cartella + (man || eNomeQuiz(g.files[0].name) ? '' : ' · schema da verificare'); }
      else { const r = rigaGruppo(g); titolo = r.titolo; sotto = '📁 ' + g.files[0].cartella + ' · ' + r.stato; }
      lista.appendChild(h('div.cat-riga', { 'data-step': g.step }, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', { style: { overflowWrap: 'anywhere' } }, titolo), h('div.tenue.piccolo.drv-stato', null, sotto), prep ? riepilogo(prep.rapporto) : null, esito, zona), btn));
    }
    for (const x of ignoti) {
      if (x.imcpack) {   // U-075: l'export dell'app rientra da qui come corso (Dominio.importa, lo stesso di «Importa .imcpack»)
        const esito = h('div.tenue.piccolo');
        const btn = h('button.btn', { type: 'button', 'aria-label': 'Importa come corso ' + x.name, onclick: () => {
          try { const r = Dominio.importa(x.imcpack); btn.disabled = true; esito.textContent = '✓ «' + r.pk.titolo + '»: ' + r.domande + ' domande' + (r.scartate ? ' (' + r.scartate + ' scartate perché incomplete)' : '') + '. Lo trovi in Studio.'; }
          catch (e: unknown) { esito.textContent = '✗ ' + String(e instanceof Error ? e.message : e); }
        } }, 'Importa come corso') as HTMLButtonElement;
        lista.appendChild(h('div.cat-riga', null, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', { style: { overflowWrap: 'anywhere' } }, x.name),
          h('div.tenue.piccolo', null, '📁 ' + x.cartella + ' · ' + x.errore + ': si importa a sé, con il suo programma.'), esito), btn));
        continue;
      }
      lista.appendChild(h('div.cat-riga', null, h('div', { style: { flex: '1', minWidth: '0' } }, h('div.forte', { style: { overflowWrap: 'anywhere' } }, x.name), h('div.tenue.piccolo', null, '📁 ' + x.cartella + ' · ✗ ' + (x.errore || 'non riconosciuto') + ' (saltato)'))));
    }
    const corsi = ignoti.filter(x => x.imcpack).length, non = ignoti.length - corsi;
    return gruppi.length + (gruppi.length === 1 ? ' pacchetto trovato' : ' pacchetti trovati') + (corsi ? ', ' + corsi + (corsi === 1 ? ' corso .imcpack' : ' corsi .imcpack') : '') + (non ? ' (' + non + ' non riconosciuti)' : '') + (gruppi.length ? '. «Importa» riconosce dove va nei tuoi programmi: puoi cambiarlo prima di confermare.' : '.');
  }
  /** v0.61: import manuale (anche ospite) — «📋 Incolla testo» o «📁 Scegli file»; una risposta interrotta offre «continua da qui». */
  function manuale(pronti: Promise<void>, gia: HTMLElement, f: { chiudi(): void }): HTMLElement {
    const stato = h('p.tenue.piccolo', { role: 'status' }), lista = h('div.lista-drv');
    let n = 0;
    const leggiTesti = (testi: Array<{ testo: string; name: string; cartella: string }>) => pronti.then(() => {
      svuota(lista);
      const voci: FileQuizLetto[] = [], tronche: LetturaAI[] = [];
      for (const x of testi) { const r = daTesto(x.testo, { id: 'man-' + (++n), name: x.name, cartella: x.cartella, modificato: '' }); voci.push(...r.voci); if (r.lettura.troncato) tronche.push(r.lettura); }
      stato.textContent = mostraGruppi(voci, lista, gia, f);
      for (const l of tronche) {
        const copia = async () => { const p = Contratto.continua(l); try { await navigator.clipboard.writeText(p); avviso('Prompt copiato: incollalo in Gemini.'); } catch (_) { area.value = p; avviso('Appunti non disponibili: il prompt è nel riquadro, copialo da lì.', 6000); } };
        lista.appendChild(h('div.cat-riga', null, h('div.tenue.piccolo', { style: { flex: '1', minWidth: '0' } }, '✂️ La risposta si è interrotta a metà' + (l.ultimoCompleto ? ' dopo «' + l.ultimoCompleto.slice(0, 60) + '…»' : '') + ': le domande complete si importano, per le altre chiedi a Gemini di continuare.'),
          h('button.btn.neutro', { type: 'button', 'aria-label': 'Copia prompt continua da qui', onclick: copia }, '📋 Copia «continua da qui»')));
      }
    }).catch((e: unknown) => { stato.textContent = '⚠️ ' + String(e instanceof Error ? e.message : e); });
    const area = h('textarea', { rows: 5, 'aria-label': 'Testo da importare', placeholder: 'Incolla qui la risposta di Gemini (anche più blocchi di codice)…', style: { width: '100%', boxSizing: 'border-box' } }) as HTMLTextAreaElement;
    const zonaTesto = h('div', { hidden: true }, area, h('button.btn', { type: 'button', onclick: () => leggiTesti([{ testo: area.value, name: 'Testo incollato', cartella: 'incollato' }]) }, 'Leggi'));
    const scegli = h('input', { type: 'file', accept: '.json,.txt,application/json,text/plain', multiple: true, 'aria-label': 'File da importare', style: { display: 'none' },
      onchange: async () => { const fs = Array.from(scegli.files || []); scegli.value = ''; leggiTesti(await Promise.all(fs.map(async x => ({ testo: await x.text(), name: x.name, cartella: 'file' })))); } }) as HTMLInputElement;
    return h('div.drv-manuale', null,
      h('div', { style: { display: 'flex', gap: '8px', flexWrap: 'wrap' } },
        h('button.btn.neutro', { type: 'button', 'aria-label': 'Incolla testo', onclick: () => { zonaTesto.hidden = !zonaTesto.hidden; if (!zonaTesto.hidden) area.focus(); } }, 'Incolla testo'),
        h('button.btn.neutro', { type: 'button', 'aria-label': 'Scegli file', onclick: () => scegli.click() }, 'Scegli file'), scegli),
      zonaTesto, stato, lista);
  }
  /** Il foglio: import manuale sempre; con Drive collegato, anche le voci delle cartelle «… quiz». */
  function apri(): void {
    migraVecchi();
    const stato = h('p.tenue', { role: 'status' }, 'Cerco le cartelle «… quiz» su Drive…');
    const gia = h('div'), lista = h('div.lista-drv');
    const pronti = caricaStrumentiQuiz().catch((e: Error) => { throw new Error('Strumenti quiz non disponibili: ' + e.message); });   // v0.61: lettore e controllo qualità stanno in strumenti-quiz.js
    const corpo = h('div', null, stato, lista, gia);
    const f = foglio({ titolo: 'Quiz già pronti su Drive', corpo });   // 03/12 T9: stesso nome della voce in «Crea»
    corpo.insertBefore(manuale(pronti, gia, f), stato);
    listaInnesti(gia);
    if (!Drive.pronto) { svuota(stato); stato.append('Senza Drive collegato: incolla la risposta di Gemini o scegli i file .json. ', h('button.btn.neutro', { type: 'button', onclick: () => { f.chiudi(); serveGoogle(); } }, 'Collega Drive')); return; }
    Promise.all([elenca(), pronti]).then(async ([files]) => {
      if (!files.length) { stato.textContent = 'Nessun .json nelle cartelle «… quiz» del tuo Drive.'; return; }
      stato.textContent = 'Leggo ' + files.length + ' file…';
      stato.textContent = mostraGruppi(await leggiTutti(files), lista, gia, f);
    }).catch((e: unknown) => {
      console.warn('ImportaDrive.elenca', e); const m = String(e instanceof Error ? e.message : e);
      stato.textContent = /^Strumenti quiz/.test(m) ? '⚠️ ' + m : Drive.leggibile(e);
    });
  }

  return { traduci, rinumera, domanda, riconosci, applicaCorsi, applicaPiani, salva, sposta, rimuovi, importati, nelCorso, perdita, eliminaImportati, tolto, ritocca, migraVecchi, elenca, daTesto, leggiFile, preparaGruppo, proponi, pannelloScelta, apri, gestisci, eNomeQuiz, cmpNum };
})();
