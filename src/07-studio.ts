// ============================================================
// 07-studio.ts — Modulo STUDIO.
// - Pacchetti studio (formato v1, docs/formato-studio.md): arrivano dal sito
//   (studio/*.json, generati da studio/genera.mjs) e dalla cartella Drive
//   "Calendario personale/studio". Salvati come record type 'pacchetto'.
// - I PROGRESSI sono record separati (type 'progresso', id 'prog-<idScheda>'):
//   aggiornare un pacchetto non li tocca mai.
// - Piano → calendario: i giorni del piano compaiono come blocchi "Studio".
//   Uno step spostato è un record type 'spostamento' (id 'sp-<chiave>').
// ============================================================

interface FileS { id?: string; nome: string; mime?: string; url?: string; }
interface SchedaS { id: string; k: number; n: number; titolo: string; tipo: 'P' | 'R'; problemi: boolean; pagine: string; slide?: string; quizFile: string; quizFileId?: string; file?: FileS; /** regola utente 27/11: file collegati oltre al primo */ altri?: FileS[];
  /** v0.55 (BP4): facoltativi, solo nei contenuti del pianificatore neuro-AI. */
  livelloCognitivo?: 1 | 2 | 3 | 4; sorgenteRef?: SorgenteRef; isRipassoFSRS?: boolean; isBuffer?: boolean; }
interface ObiettivoPianoDidattico { obiettivo?: string; prerequisiti?: string[]; }
interface MicroPianoDidattico extends ObiettivoPianoDidattico {
  titolo?: string; descrizione?: string; obiettivi?: string[]; concetti?: string[]; esclusi?: string[];
  difficolta?: 1 | 2 | 3 | 4 | 5; verificaMin?: number; metodi?: MetodoS[]; completamento?: string;
}
interface MicroS { n: string; schede: SchedaS[]; innesto?: boolean; didattica?: MicroPianoDidattico; }
interface SottoS { k: string; n: string; titolo: string; posizione: string; ripasso?: string; svolto?: boolean; data?: string; microstep: MicroS[];
  /** v0.58.2: sotto-step innestato da un pacchetto quiz di Drive (applicato in lettura, mai salvato nel corso). */
  innesto?: boolean; didattica?: ObiettivoPianoDidattico;
  livelloCognitivo?: 1 | 2 | 3 | 4; sorgenteRef?: SorgenteRef; isRipassoFSRS?: boolean; isBuffer?: boolean; }
interface MateriaS { m: string; nome: string; libro: string; sottostep: SottoS[]; }
interface LibroS { nome: string; offset: number; blocco: number; cartella: string; file: Record<string, string>; }
interface PkStep { tipo: 'step'; id: string; step: number; titolo: string; aggiornato: string; proprio?: boolean; descrizione?: string; risorse: { libri: Record<string, LibroS>; quiz: Record<string, string> }; materie: MateriaS[]; }
interface VocePiano { k: string; t: string; d?: string; speciale?: boolean;
  metodi?: { metodo: MetodoS; min: number }[];
  /** v0.55 (BP4, piani 'ai_neuro'): ora d'inizio, durata, unità, livello L1–L4, fonte, ripasso FSRS, buffer. */
  ora?: string; min?: number; uid?: string; livelloCognitivo?: 1 | 2 | 3 | 4; sorgenteRef?: SorgenteRef; isRipassoFSRS?: boolean; isBuffer?: boolean;
  /** v0.58.2: voce aggiunta da un innesto Drive. */
  innesto?: boolean; }
interface GiornoPiano { data: string; n?: number; voci: VocePiano[]; nota?: string; }
interface Copertura { m: string; ud: string; a: string; stato: 'E' | 'I' | 'N'; k: string; quando: string; }
interface PkPiano { tipo: 'piano'; id: string; modo?: 'raffinamento'; titolo: string; aggiornato: string; giorniTeoria: number; nota?: string; giorni: GiornoPiano[]; copertura?: Copertura[];
  /** v0.55 (BP4): piano isolato del pianificatore neuro-AI (opt-in); assenti negli altri piani. */
  origine?: 'ai_neuro'; proprio?: boolean; vincoliAI?: VincoliPianoAI; statoFattibilita?: StatoFattibilita; capienza?: number; }
/** Una voce del piano nel giorno in cui cade (tenendo conto degli spostamenti). */
interface VoceGiorno { v: VocePiano; g: GiornoPiano; spostata: boolean; p: PkPiano; }
interface Progresso extends Rec { type: 'progresso'; fatta: boolean; data?: string; punteggio?: number; nota?: string; daRifare?: boolean;
  deboli?: [string, number, number][];   // v0.9: per tipo di domanda [tipo, giuste, totale], letto dal quiz
}

// ---------- Materie (generiche) ----------
// Una materia ha un CODICE di lettere maiuscole (C, B, F, ANA, STAT…). Le chiavi dei sotto-step sono
// codice + numero ("C2.3", "ANA1.2"). Nome, sigla e colore vengono, in ordine: dal record 'materia'
// (modificabile dall'utente) e dal pacchetto che la contiene.
const PALETTE_MATERIE = ['#e9a23b', '#2fbf8f', '#6c8cff', '#f0708a', '#a78bfa', '#38bdf8', '#f97316', '#14b8a6', '#eab308', '#ec4899'];
interface MateriaRec extends Rec { type: 'materia'; codice: string; nome: string; breve?: string; colore: string; archetipo?: string; }   // v0.52: archetipo disciplinare (facoltativo)
/** 22/12 (SCOUT 20, pezzo 0): il legame che resta di una voce di piano intelligente. La chiave è «materia~piano~unità~livello» e «Ricalcola» ne cambia
 *  solo l'ultimo pezzo: qui i primi tre. '' per i corsi a schede. */
const unitaVoce = (k?: string): string => { const x = String(k || '').split('~'); return x.length > 3 ? x.slice(0, 3).join('~') : ''; };
/** Il piano di quel legame c'è ancora? Se è stato eliminato (e magari rifatto con un altro id) il materiale si cerca come quello salvato senza legame. */
const pianoVivo = (u: string): boolean => Studio.pkPiani().some(p => p.id.replace(/^ai-/, '') === String(u).split('~')[1]);
/** In quante unità di tutti i piani c'è questo titolo: 1 = il titolo basta a riconoscerla, di più = nel dubbio non si sceglie. */
const unitaColTitolo = (t: string): number => Studio.pkPiani().reduce((n, p) => n + ((p as PkPianoAI).unita || []).filter(u => u.titolo === t).length, 0);
/** C8 (22/12): un piano eliminato e rifatto con un altro id. «piano~uid» (come Materiali.di) dell'unità con lo stesso titolo, per un quiz o un mazzo del piano di prima (`radice` = mazzoPiano).
 *  Solo se quel piano non c'è più, il titolo è di una sola unità in tutti i piani e la materia è la stessa: per i mazzi la dice la lapide del piano o un suo quiz; se non si sa, ''.
 *  Il titolo di una voce («… · L3 …») vale come quello dell'unità. */
let pianiPersi = { ver: -1, m: new Map<string, string>() };   // radice → materia; '' = il piano c'è
function unitaRifatta(radice: string, titolo: string, materia?: string): string {
  if (!/^mz-pg-/.test(radice)) return '';
  if (pianiPersi.ver !== Stato.ver) {
    const m = new Map<string, string>(); for (const q of Stato.tutti<QCreato>('qcreato')) if (!q.deleted && q.pianoId) m.set(mazzoPiano(q.pianoId), materiaDi(q.voceId || '') || q.materia);
    for (const r of Stato.rec.values()) if (r.type === 'pacchetto' && r.deleted) { const p = (r as Rec & { contenuto?: PkPianoAI }).contenuto, x = p?.vincoliAI?.materiaCodice; if (x) m.set(mazzoPiano(p.id), x); }
    for (const p of Studio.pkPiani()) m.set(mazzoPiano(p.id), ''); pianiPersi = { ver: Stato.ver, m };
  }
  const di = pianiPersi.m.get(radice), mat = materia || di; if (di === '' || !mat) return '';
  const t = norm(titolo).replace(/ · l\d.*$/, ''), l = (Studio.pkPiani() as PkPianoAI[]).flatMap(p => (p.unita || []).filter(u => norm(u.titolo) === t).map(u => ({ p, u })));
  return l.length === 1 && stessaMateria(mat, l[0].p.vincoliAI?.materiaCodice || '') ? l[0].p.id.replace(/^ai-/, '') + '~' + l[0].u.uid : '';
}
/** «piano~uid» dell'unità rifatta a cui va un quiz del piano di prima; '' se il suo piano c'è o non si sa. */
const quizRifatto = (r: QCreato): string => r.pianoId ? unitaRifatta(mazzoPiano(r.pianoId), r.titolo, materiaDi(r.voceId || '') || r.materia) : '';
/** R1 (22/12): per ogni unità di un piano intelligente, i suoi quiz e i suoi mazzi, compresi quelli del piano di prima (come in Materiali). */
let matPiani = { ver: -1, m: new Map<string, Map<string, { quiz: QCreato[]; mazzi: string[] }>>() };   // una volta per piano finché i dati non cambiano: la leggono i menu
/** 24/12 (N38): i mazzi di un argomento. Con un piano rifatto sono due, e contano insieme per scadenze, ripassi e «Flashcard». */
const mazziArgomento = (p: PkPiano, uid = ''): string[] => materialiPiano(p as PkPianoAI).get(uid)?.mazzi || [mazzoPiano(p.id, uid)];
function materialiPiano(p: PkPianoAI): Map<string, { quiz: QCreato[]; mazzi: string[] }> {
  if (matPiani.ver !== Stato.ver) matPiani = { ver: Stato.ver, m: new Map() };
  const noto = matPiani.m.get(p.id); if (noto) return noto;
  const pid = p.id.replace(/^ai-/, '') + '~', m = new Map((p.unita || []).map(u => [u.uid, { quiz: [] as QCreato[], mazzi: [mazzoPiano(p.id, u.uid)] }])), di = (u: string) => u.startsWith(pid) ? m.get(u.slice(pid.length)) : undefined;
  for (const r of CreaQuiz.tutti()) (r.pianoId === p.id ? m.get(ArchivioQuiz.uidDi(r) || '') : di(quizRifatto(r)))?.quiz.push(r);
  for (const z of Carte.mazzi()) if (z.padre) di(unitaRifatta(z.padre, z.nome))?.mazzi.push(z.id);
  matPiani.m.set(p.id, m); return m;
}
function materiaDi(k: string): string { const m = /^([A-Z]+)/.exec(k || ''); return m ? m[1] : ''; }
function infoMateria(code: string): { nome: string; breve: string; colore: string } {
  code = String(code || '');   // 01/01: la materia rovinata di un libro non ferma chi la confronta con le altre
  const r = Stato.prendi<MateriaRec>('mat-' + code);
  let nome = r ? r.nome : '', colore = r ? r.colore : '';
  if (!nome || !colore) for (const pk of [...Studio.pkStep(), ...VecchieSchede.pacchetti()]) { const m = pk.materie.find(x => x.m === code); if (m) { nome = nome || m.nome; colore = colore || (m as any).colore || ''; break; } }
  if (!colore) { let hsh = 0; for (const ch of code) hsh = (hsh * 31 + ch.charCodeAt(0)) >>> 0; colore = PALETTE_MATERIE[hsh % PALETTE_MATERIE.length]; }
  nome = nome || code;
  return { nome, breve: (r && r.breve) || nome.slice(0, 3), colore };
}
const nomeMateria = (c: string) => infoMateria(c).nome;
const coloreMateria = (c: string) => infoMateria(c).colore;
/** Colore di una chiave di step ("C2.3") o grigio per le voci speciali. */
const coloreChiave = (k: string) => materiaDi(k) ? coloreMateria(materiaDi(k)) : '#7c8597';
/** v0.20: ogni materia ha anche una FORMA (non solo un colore): si riconosce anche senza distinguere i colori. */
const FORME_BASE: Record<string, string> = { C: '◆', B: '●', F: '▲' };
const FORME = ['■', '★', '⬟', '⬢', '✚', '◗'];
function formaMateria(code: string): string { if (FORME_BASE[code]) return FORME_BASE[code]; let x = 0; for (const ch of code) x = (x * 31 + ch.charCodeAt(0)) >>> 0; return FORME[x % FORME.length]; }
const formaChiave = (k: string) => materiaDi(k) ? formaMateria(materiaDi(k)) : '';
function segnoMateria(k: string): HTMLElement | null { const f = formaChiave(k); return f ? h('span.forma-mat', { style: { '--c': coloreChiave(k) }, 'aria-hidden': 'true' }, f) : null; }

/** 04/12: «p. 5» per una pagina sola, «pp. 5–8» per un intervallo (anche testo già scritto come «5–8» o «5»). */
const pagTesto = (a: number | string, b?: number | string) => b === undefined || String(a) === String(b) ? (/[–,-]/.test(String(a)) ? 'pp. ' : 'p. ') + a : 'pp. ' + a + '–' + b;
const Studio = (() => {
  /** v0.64.1: una tantum per l'account proprietario, porta le tre materie storiche nei dati sincronizzati. */
  function migraMaterieBase(): number {
    const email = String(Drive.stato.email || '').trim().toLowerCase();
    if (!email || !Drive.eProprietario()) return 0;
    const idFlag = 'mig-materie-v0641-' + sha256Hex(email).slice(0, 12);
    if (Stato.esiste(idFlag)) return 0;
    const iniziali: Array<Omit<MateriaRec, 'updatedAt'>> = [
      { id: 'mat-C', type: 'materia', codice: 'C', nome: 'Chimica', breve: 'Chi', colore: '#e9a23b', archetipo: 'scienze_sperimentali' },
      { id: 'mat-B', type: 'materia', codice: 'B', nome: 'Biologia', breve: 'Bio', colore: '#2fbf8f', archetipo: 'scienze_sperimentali' },
      { id: 'mat-F', type: 'materia', codice: 'F', nome: 'Fisica', breve: 'Fis', colore: '#6c8cff', archetipo: 'stem_calcolo' },
    ];
    let create = 0;
    for (const m of iniziali) if (!Stato.esiste(m.id)) { Stato.salva({ ...m, updatedAt: 0 } as MateriaRec, true); create++; }
    Stato.salva({ id: idFlag, type: 'migrazione', updatedAt: 0, versione: '0.64.1', ambito: 'materie-base' } as Rec, true);
    Stato.notifica();
    return create;
  }
  /**
   * "Piani" ricavati da altri dati: i corsi creati dall'utente (sotto-step con data) e gli esami.
   * Così compaiono nel calendario, in Oggi e nel ritardo come gli step del piano principale.
   */
  function pianiVirtuali(): PkPiano[] {
    const out: PkPiano[] = [];
    for (const pk of pkStep().filter(p => p.proprio)) {
      const giorni: GiornoPiano[] = [];
      for (const m of pk.materie) for (const s of m.sottostep) if (s.data) giorni.push({ data: s.data, voci: [{ k: s.k, t: s.titolo }] });
      if (giorni.length) out.push({ tipo: 'piano', id: 'v-' + pk.id, titolo: pk.titolo, aggiornato: pk.aggiornato, giorniTeoria: 0, giorni });
    }
    const esami = Stato.tutti<Rec>('esame');
    if (esami.length) out.push({ tipo: 'piano', id: 'v-esami', titolo: 'Esami', aggiornato: '', giorniTeoria: 0,
      giorni: esami.map(e => ({ data: e.data, voci: [{ k: 'ESAME-' + e.id, t: '🎓 ' + e.nome + (e.ora ? ' · ' + e.ora : ''), d: e.nota || 'Esame', speciale: true }] })) });
    return out;
  }
  // v0.17: risultati memorizzati finché i dati non cambiano (Stato.ver)
  const memo = <T>(f: () => T) => { let v = -1, x: T; return () => { if (v !== Stato.ver) { x = f(); v = Stato.ver; } return x; }; };
  const pkStepM = memo(() => ImportaDrive.applicaCorsi(Stato.tutti<Rec>('pacchetto').map(r => r.contenuto).filter(c => c && c.tipo === 'step').sort((a, b) => a.step - b.step) as PkStep[]));   // v0.58.2: + innesti Drive
  function pkStep(): PkStep[] { return pkStepM().slice(); }
  const pkPianiM = memo(() => ImportaDrive.applicaPiani(Stato.tutti<Rec>('pacchetto').map(r => r.contenuto).filter(c => c && c.tipo === 'piano').map(conVincoli).map(conScelta).sort((a, b) => (a.giorni[0] || { data: '' }).data < (b.giorni[0] || { data: '' }).data ? -1 : 1) as PkPiano[]));   // v0.58.2: + innesti Drive
  /** N93: gli argomenti tolti a mano e le ore della materia stanno in un record loro (`sce-<id del piano>`), con la loro ora: fra due dispositivi vince l'ultima scelta, qualunque calendario vinca.
   *  Chi legge il piano li trova nei suoi vincoli; una lapide («Annulla») vale «mai scelto». La copia che il ricalcolo lascia nel piano non si legge mai. */
  function conScelta(p: PkPiano): PkPiano { const r = Stato.prendi<SceltaPiano>('sce-' + p.id), v = p.vincoliAI; return v && (r || v.fuori) ? { ...p, vincoliAI: { ...v, fuori: r?.fuori, oreScelte: r?.ore } } as PkPiano : p; }
  function pkPiani(): PkPiano[] { return pkPianiM().slice(); }
  /** v0.20.1: piani visibili in Oggi, calendario, ritardi e ripassi (quelli nascosti restano solo nella vista Piano). */
  const nascosto = (id: string) => ((imp() as any).pianiNascosti || []).includes(id);
  function pianiAttivi(): PkPiano[] { return pkPianiM().filter(p => !nascosto(p.id)); }
  function nascondiPiano(id: string, si: boolean): void { const i = imp() as any, l: string[] = (i.pianiNascosti || []).filter((x: string) => x !== id); if (si) l.push(id); i.pianiNascosti = l; Stato.salva(i, true); }
  /** Il piano principale (teoria). */
  function pkPiano(): PkPiano | null { return pkPiani().find(p => p.id === 'piano') || pkPiani()[0] || null; }

  /** Inserisce/aggiorna un pacchetto. I progressi stanno altrove: non si perdono. */
  function importa(c: any, daSito = false, scelto = false): boolean {
    if (!c || c.formato !== 'pacchetto-studio' || !c.id || !c.tipo) return false;
    const id = 'pk-' + c.id, mio = Stato.rec.get(id);
    // K-17 (R1, 06/12): un pacchetto eliminato non rinasce da un caricamento automatico (sito, Drive); solo da una scelta dell'utente.
    // Eccezione: le lapidi messe da togliSito (cambio di account, non una scelta) non fermano il programma del sito al proprietario.
    if (mio && mio.deleted && !scelto && !(daSito && (mio as any).tolto === 'account')) return false;
    if (mio && !mio.deleted && JSON.stringify(mio.contenuto) === JSON.stringify(c)) return false;
    // mai sostituire un pacchetto con una versione più vecchia (es. sito vs Drive)
    if (mio && !mio.deleted && mio.contenuto && String(mio.contenuto.aggiornato || '') > String(c.aggiornato || '')) return false;
    Stato.salva({ id, type: 'pacchetto', updatedAt: 0, contenuto: c, daSito: daSito || undefined } as any);
    if (Stato.rec.get(id)?.contenuto !== c) return false;   // R1: rotto, il salvataggio l'ha rifiutato (e detto)
    // esami indicati dal pacchetto: creati una volta sola (poi li gestisce l'utente)
    // R1 (06/12): anche un esame tolto al cambio di account (lapide tolto = 'account') torna al proprietario; uno eliminato dall'utente no
    for (const e of c.esami || []) if (e && e.id && /^\d{4}-\d\d-\d\d/.test(e.data) && (!Stato.rec.has(e.id) || (daSito && (Stato.rec.get(e.id) as any).deleted && (Stato.rec.get(e.id) as any).tolto === 'account'))) Stato.salva({ id: e.id, type: 'esame', updatedAt: 0, nome: e.nome, data: e.data, ora: e.ora, daSito: daSito || undefined } as any);
    return true;
  }
  /** 09/12: «Studia ora» e «Preparazione» aperti appena avviata l'app leggevano le materie prima dei pacchetti del sito e restavano
   *  vuoti (CI: u200, u140). `pronto()` si risolve a pacchetti caricati, o dopo 1,5 s al massimo (rete lenta). */
  let sito: Promise<void> = Promise.resolve();
  const pronto = (): Promise<unknown> => Promise.race([sito, new Promise(ok => setTimeout(ok, 1500))]);
  /** Pacchetti distribuiti col sito (base di partenza). */
  function caricaDalSito(): Promise<void> { return sito = leggiSito(); }
  async function leggiSito(): Promise<void> {
    if (!Drive.eProprietario()) return;   // v0.26: il programma del sito è solo del proprietario
    await Drive.primaSync();   // C2 (20/12): con la memoria vuota (aggiornamento, dispositivo nuovo) un pacchetto eliminato rinasceva sopra la lapide
    try {
      const r = await fetch('studio/indice.json', { cache: 'no-cache' }); if (!r.ok) return;
      // U-183 (R21): si scaricano insieme (prima uno alla volta) e si importano nell'ordine dell'indice;
      // un pacchetto che non arriva non ferma più gli altri
      const nomi = await r.json() as string[];
      const pacchi = await Promise.all(nomi.map(f => fetch('studio/' + f, { cache: 'no-cache' }).then(p => p.ok ? p.json() : null).catch(() => null)));
      for (const p of pacchi) if (p) {
        importa(p, true);
        // 25/12: data corretta nella base (`era`). Il controllo si fa UNA volta per account, qualunque sia l'esito (record `migrazione`, viaggia con la sync): dopo, il giorno
        // lo decide solo l'utente, anche se rimette quello di prima (rilievo di D). Tocca il record com'era in partenza, con la sua ora + 1 ms: una scelta a mano non ancora spedita vince
        for (const e of p.esami || []) {
          const id = 'mig-' + e.id, r = Stato.prendi<Esame>(e.id); if (!e.era || Stato.rec.has(id)) continue;
          if (r && r.data === e.era && r.nome === e.nome && !r.ora && !r.nota && !r.materie) Stato.unisci([{ ...r, data: e.data, ora: e.ora, updatedAt: r.updatedAt + 1 } as Rec]);
          void Stato.salva({ id, type: 'migrazione', updatedAt: 0, ambito: 'data-esame' } as Rec, true);
        }
      }
    } catch (_) { /* offline o anteprima */ }
  }
  /** v0.26: il secondo account non deve ereditare il programma del sito caricato prima dell'accesso. */
  function togliSito(): number {
    let n = 0;
    for (const r of Stato.rec.values()) if ((r as any).daSito && !r.deleted) { (r as any).tolto = 'account'; Stato.elimina(r.id); n++; }   // K-17: lapide di servizio, non dell'utente
    return n;
  }
  /** Pacchetti nella cartella Drive dell'app (quelli creati da Claude in futuro). */
  /** v0.42: cerca i pacchetti in TUTTO il Drive (Trova.pacchetti), non solo nella cartella dell'app.
   *  Legge prima i candidati migliori; accetta file singoli, elenchi o raccolte {pacchetti:[…]}. */
  let ultimiTrovati: { nome: string; cartella: string; tipo: string; titolo: string }[] = [];
  async function caricaDaDrive(avanzamento?: (t: string) => void): Promise<number> {
    const D = Drive.per(); await D.preparaCartelle();   // dell'account di adesso, fino all'ultimo pacchetto importato
    let n = 0; const visti = new Set<string>(); ultimiTrovati = [];
    // K-19 (09/12): fuori dalla cartella dell'app i pacchetti trovati si importano solo dopo la conferma (`dopo`); letture a lotti di 6 in parallelo
    const prova = async (id: string, nome: string, cartella: string, par?: string, mod?: string, dopo?: (() => void)[]): Promise<boolean> => {
      if (visti.has(id)) return false; visti.add(id);
      const noto = MemoriaIA.migliori('ricerca', 'pacchetto', 200).find(x => x.v && x.v.id === id);
      if (noto && mod && noto.v.modifiedTime === mod && noto.v.importato) { ultimiTrovati.push(...(noto.v.titoli || []).map((t: any) => ({ nome, cartella, tipo: t.tipo, titolo: t.titolo }))); return true; }   // invariato: non lo riscarico
      let j: any; try { j = JsonAI.leggiFile(await D.scaricaTesto(id)); } catch (e) { console.warn('Studio: pacchetto non scaricato', e); return false; } if (!j) return false;
      const lista = Array.isArray(j) ? j : j && Array.isArray(j.pacchetti) ? j.pacchetti : [j];
      let buoni = 0;
      const fa = () => { for (const c of lista) if (c && c.formato === 'pacchetto-studio') { buoni++; if (importa(c)) n++; ultimiTrovati.push({ nome, cartella, tipo: c.tipo, titolo: c.titolo || c.id }); }
      if (buoni) { Trova.impara([par]); MemoriaIA.nota('ricerca', 'pacchetto', id, { id, name: nome, mimeType: 'application/json', modifiedTime: mod || '', parents: par ? [par] : [], importato: true, titoli: lista.filter((c: any) => c && c.formato === 'pacchetto-studio').map((c: any) => ({ tipo: c.tipo, titolo: c.titolo || c.id })) }); }
      else if (!noto) MemoriaIA.nota('ricerca', 'nonpacchetto', id, null); };   // JSON che non è un pacchetto: la prossima volta lo salto
      if (dopo && lista.some((c: any) => c && c.formato === 'pacchetto-studio')) { dopo.push(fa); return true; }
      fa(); return buoni > 0;
    };
    // 1) la cartella dell'app (veloce)
    for (const f of await D.elencaTutti(D.idCartella('studio'))) if (/\.json$/i.test(f.name)) await prova(f.id, f.name, 'Calendario personale/studio');
    // 2) tutto il Drive, in ordine di probabilità
    avanzamento && avanzamento('Cerco i pacchetti in tutto il Drive…');
    const scarti = new Set(MemoriaIA.migliori('ricerca', 'nonpacchetto', 300).map(x => x.k));
    const cand = (await Trova.pacchetti()).filter(c => c.punti > 5 && !scarti.has(c.id)).slice(0, 60);
    const dopo: (() => void)[] = [];
    for (let i = 0; i < cand.length; i += 6) { avanzamento && avanzamento('Controllo ' + Math.min(i + 6, cand.length) + '/' + cand.length + '…'); await Promise.all(cand.slice(i, i + 6).map(c => prova(c.id, c.name, c.cartella || '', c.parents && c.parents[0], c.modifiedTime, dopo))); }
    if (dopo.length && await chiedi('Ho trovato ' + dopo.length + ' file con pacchetti di studio nel tuo Drive', [{ testo: 'Importa', valore: '1' }, { testo: 'Non ora', valore: '' }], 'Sono fuori dalla cartella dell\'app: li importo nello Studio?')) { D.per(); dopo.forEach(f => f()); }
    return n;
  }
  const trovati = () => ultimiTrovati;

  function prog(id: string): Progresso | undefined { return Stato.prendi<Progresso>('prog-' + id); }
  function fatta(id: string): boolean { const p = prog(id); return !!(p && p.fatta); }
  function segna(id: string, mod: Partial<Progresso>, registraRipasso = true): void {
    const p: Progresso = prog(id) || { id: 'prog-' + id, type: 'progresso', updatedAt: 0, fatta: false };
    // F5c (intervento 14): l'ultima prioritaria di un sotto-passo è un traguardo vero → coriandoli e il passo dopo detto a parole
    const tS = mod.fatta && !p.fatta && !id.startsWith('step-') ? trovaScheda(id) : null, prima = !tS || stepFatto(tS.k);
    const esito = () => [!!p.fatta, p.data, p.punteggio].join('|'), era = esito();   // 22/12: una nota non è un ripasso (UnioneMem la scambierebbe per un annulla)
    const com = { ...p };
    Object.assign(p, mod);
    if (p.fatta && !p.data) p.data = ymd(new Date());
    Stato.salva(p, false, com);   // com'era: ogni campo cambiato prende la sua ora (UnioneCampi)
    if (registraRipasso && esito() !== era && !id.startsWith('step-') && typeof Ripassi !== 'undefined') Ripassi.registra(id, p); // v0.7: ripasso FSRS
    if (tS && !prima && stepFatto(tS.k)) setTimeout(() => { coriandoli(); avviso(etichetta(tS.k) + ' completo: tutte le prioritarie fatte. Da qui ci pensano i ripassi.', 6000); }, 400);
  }

  /** Pagine del libro: '141-144,146' o appendice 'A1-A4'. Restituisce stringhe ('141', 'A2'). */
  const cachePagine = new Map<string, string[]>();      // v0.17: stessa stringa → stesso risultato
  function pagineSet(s: string): Set<string> {
    const c = cachePagine.get(s || '');
    if (c) return new Set(c);
    const o = new Set<string>();
    for (const p of (s || '').split(',').map(x => x.trim()).filter(Boolean)) {
      const m = p.match(/^([A-Z]?)(\d+)(?:-[A-Z]?(\d+))?$/); if (!m) continue;
      for (let i = +m[2]; i <= +(m[3] || m[2]); i++) o.add(m[1] + i);
    }
    cachePagine.set(s || '', Array.from(o));
    return o;
  }
  function intervalli(set: Set<string>): string {
    const ord = (x: string) => /^\d/.test(x) ? +x : 100000 + +x.slice(1);
    const v = Array.from(set).sort((a, b) => ord(a) - ord(b)), out: string[] = [];
    for (let i = 0; i < v.length; i++) { let j = i; while (j + 1 < v.length && ord(v[j + 1]) === ord(v[j]) + 1) j++; out.push(i === j ? v[i] : v[i] + '–' + v[j]); i = j; }
    return out.join(', ');
  }
  function unione(l: SchedaS[]): Set<string> { const o = new Set<string>(); l.forEach(s => pagineSet(s.pagine).forEach(p => o.add(p))); return o; }
  /** Numeri di un insieme di schede (come nella tabella riepilogo della scheda PDF). */
  function numeri(l: SchedaS[]) {
    const P = l.filter(s => s.tipo === 'P'), R = l.filter(s => s.tipo === 'R');
    return { P: P.length, R: R.length, Pf: P.filter(s => fatta(s.id)).length, Rf: R.filter(s => fatta(s.id)).length,
      pagP: unione(P), pagR: unione(R), pagT: unione(l), pagFatte: unione(l.filter(s => fatta(s.id))) };   // U-083: pagine delle schede fatte (quiz, ✓ o foglio), non lette: la lettura vera è nel visore delle fonti
  }
  function schedeDi(s: SottoS): SchedaS[] { return s.microstep.flatMap(m => m.schede); }
  const indiceSotto = memo(() => { const m = new Map<string, { pk: PkStep; mat: MateriaS; sub: SottoS }>(); for (const pk of pkStepM()) for (const mat of pk.materie) for (const sub of mat.sottostep) if (!m.has(sub.k)) m.set(sub.k, { pk, mat, sub }); return m; });
  function trovaSotto(k: string): { pk: PkStep; mat: MateriaS; sub: SottoS } | null {
    const x = indiceSotto().get(k); if (x) return x;
    return null;
  }
  // U-057 (08/12): chiavi dei piani ai_neuro («COD~piano~uid~L1-2», «COD~piano~FIN~aaaammgg», «COD~piano~RIPOSO») mai mostrate:
  // `sigla` è il prefisso corto (piano classico «Chi 3.2», piano AI «Chi»), `etichetta` il nome da solo, `nomeVoce` il titolo della riga
  const titoliAI = memo(() => { const m = new Map<string, string>(); for (const p of pkPianiM()) if (p.origine === 'ai_neuro') for (const g of p.giorni) for (const v of g.voci) m.set(v.k, v.t); return m; });
  const SPECIALI_AI: Record<string, string> = { BUF: 'buffer', FIN: 'settimana finale', DIP: 'flashcard', OFF: 'offloading', DELOAD: 'de-load', RIPOSO: 'riposo' };
  /** 22/12: con le vecchie schede archiviate, di un appunto o di un piano generato che le nomina si dice la materia, non il numero. */
  const archiviata = (k: string) => VecchieSchede.attivo() && VecchieSchede.chiave(k);
  function sigla(k: string): string {
    const a = /^([A-Z]+)~/.exec(k); if (a) return infoMateria(a[1]).breve;
    const m = /^([A-Z]+)(\d.*)$/.exec(k); return m ? infoMateria(m[1]).breve + (archiviata(k) ? '' : ' ' + m[2]) : k; }
  function etichetta(k: string): string {
    const a = /^[A-Z]+~[^~]+~([^~]+)(?:~(\d{4})(\d\d)(\d\d))?/.exec(k); if (!a) return archiviata(k) ? nomeMateria(materiaDi(k)) : sigla(k);
    const t = titoliAI().get(k), sp = SPECIALI_AI[a[1]];
    return sigla(k) + ' · ' + (t ? livelloAvanti(t) : (sp ? sp + (a[2] ? ' ' + fmt(new Date(+a[2], +a[3] - 1, +a[4]), { day: 'numeric', month: 'short' }) : '') : /~R\d+$/.test(k) ? 'ripasso' : 'sessione')); }
  // U-057 allineamento 1 (08/12): nelle voci AI il livello va davanti («L1 Comprensione · Legami chimici 1 (1/2)»): in Oggi il titolo sta
  // su una riga e con nomi d'unità lunghi il livello finiva nei puntini. Solo vista: i dati salvati restano «unità · L1 Nome (k/n)»
  const livelloAvanti = (t: string): string => t.replace(/^(.+) · (L\d [^·(]+?)( \(\d+\/\d+\))?$/, '$2 · $1$3');
  const nomeVoce = (v: { k: string; t: string; speciale?: boolean }): string => v.speciale ? v.t : sigla(v.k) + ' · ' + (/~/.test(v.k) ? livelloAvanti(v.t) : v.t);

  // ---------- Piano ----------
  // Chiavi degli spostamenti: 'sp-<k>' per il piano principale, 'sp-<idPiano>-<k>' per gli altri.
  const idSp = (k: string, pid = 'piano') => pid === 'piano' ? 'sp-' + k : 'sp-' + pid + '-' + k;
  /** 24/12 (N26): lo spostamento a mano vale per il calendario in cui è nato (`ric` = l'ora dell'ultimo «Ricalcola»): i ripassi tengono la chiave, e quello di prima
   *  portava il ripasso nuovo nel giorno vecchio, sopra ad altro. Con «Annulla» torna il piano di prima, e lo spostamento con lui. Quelli salvati senza `ric`, prima
   *  di oggi, valgono finché non si ricalcola: un salvataggio automatico del piano (dopo un quiz, giorno leggero, titolo) non li tocca (rilievo di D). */
  const ricDi = (pid: string): number => (pkPianiM().find(p => p.id === pid) as PkPianoAI | undefined)?.ric || 0;
  const valeSp = (sp: Rec, pid: string): boolean => sp.ric != null ? sp.ric === ricDi(pid) : sp.updatedAt >= ricDi(pid);
  const spDi = (k: string, pid: string): Rec | undefined => { const sp = Stato.prendi<Rec>(idSp(k, pid)); return sp && valeSp(sp, pid) ? sp : undefined; };
  function dataVoce(v: VocePiano, g: GiornoPiano, pid = 'piano'): string { return spDi(v.k, pid)?.data || g.data; }
  /** 24/12 (1.4.f): l'ora di una voce spostata, se nel giorno nuovo la sua era occupata (la sceglie `sposta`). Chi mostra o conta gli orari passa di qui. */
  const oraVoce = (v: VocePiano, pid = 'piano'): string | undefined => spDi(v.k, pid)?.ora || v.ora;
  const conOra = (v: VocePiano, pid: string): VocePiano => { const ora = oraVoce(v, pid); return ora === v.ora ? v : { ...v, ora }; };
  /**
   * Uno step è completato quando tutte le sue prioritarie sono fatte; nel piano di raffinamento
   * quando sono fatte anche tutte le schede di raffinamento. Senza pacchetto si spunta a mano.
   */
  const svolte = new WeakMap<PkPiano, Map<string, number>>();
  function stepFatto(k: string, p?: PkPiano): boolean {
    const t = trovaSotto(k), raff = !!(p && p.modo === 'raffinamento');
    if (t) { const n = numeri(schedeDi(t.sub)); return raff ? n.R + n.P > 0 && n.Rf === n.R && n.Pf === n.P : n.P > 0 && n.Pf === n.P; }
    const r = prog(raff ? 'step-raff-' + k : 'step-' + k); if (r?.fatta || !p) return !!r;
    // 23/12: riconosciuta da «Ricalcola» (VocePianoAI.mat = quando): vale finché l'utente, dopo, non la rimette da fare
    let s = svolte.get(p); if (!s) svolte.set(p, s = new Map(p.giorni.flatMap(g => g.voci.map(v => [v.k, (v as VocePianoAI).mat || 0] as [string, number])))); return (s.get(k) || 0) > (r?.updatedAt || 0);
  }
  /** Giorno in cui una voce è stata svolta, '' se non lo è. Simulazioni e revisioni non hanno la spunta: vale il record della simulazione, di quel piano. */
  function svolta(v: VocePiano, p: PkPiano): string {
    if (stepFatto(v.k, p)) return prog('step-' + v.k)?.data || ymd(oggi());
    for (const s of simDelPiano(p.id)) { if (s.voce === v.k) return s.data; if (s.rivista?.k === v.k) return s.rivista.g; }
    return '';
  }
  function segnaStepAMano(k: string, p: PkPiano, si: boolean): void { segna(p.modo === 'raffinamento' ? 'step-raff-' + k : 'step-' + k, { fatta: si }); }
  function vociDelGiorno(g: Date): VoceGiorno[] {
    const k = ymd(g), out: VoceGiorno[] = [];
    for (const p of [...pianiAttivi(), ...pianiVirtuali()]) for (const gg of p.giorni) for (const v of gg.voci) if (dataVoce(v, gg, p.id) === k) out.push({ v: conOra(v, p.id), g: gg, spostata: gg.data !== k, p });
    return out;
  }
  /** 24/12 (N23): dal giorno dopo l'esame il lavoro rimasto non è più «in ritardo» né da recuperare; con una data nuova («Ricalcola») torna a esserlo. */
  function esamePassato(p: PkPiano): boolean { const x = p as PkPiano & { generato?: { esame?: string } }, d = x.vincoliAI?.dataTarget || x.generato?.esame; return !!d && d < ymd(oggi()); }
  /** Step (non speciali) con data già passata e non completati, in tutti i piani con l'esame ancora da dare. */
  function inRitardo(): VocePiano[] {
    const oggiK = ymd(oggi()), out: VocePiano[] = [];
    for (const p of [...pianiAttivi(), ...pianiVirtuali()]) if (!esamePassato(p)) for (const g of p.giorni) for (const v of g.voci) if (!v.speciale && dataVoce(v, g, p.id) < oggiK && !stepFatto(v.k, p)) out.push(v);
    return out;
  }
  /** `ora`: assente = la cerca (nei piani intelligenti la prima libera del giorno, se la sua è occupata); con un valore, anche vuoto, si tiene quello («Annulla»). */
  function sposta(k: string, data: string | null, pid = 'piano', ora?: string): void {
    const id = idSp(k, pid);
    if (data) { if (ora == null) ora = PianiAI.oraLibera(k, data, pid); Stato.salva({ id, type: 'spostamento', updatedAt: 0, data, ric: ricDi(pid), ...(ora ? { ora } : {}) }); }
    else {   // rimessa al suo giorno: se intanto la sua ora l'ha presa un'altra voce, la prima libera di quel giorno
      const g = ora == null && Stato.rec.get(id) && pkPiani().find(p => p.id === pid)?.giorni.find(g => g.voci.some(v => v.k === k)), o = g && PianiAI.oraLibera(k, g.data, pid);
      if (o) Stato.salva({ id, type: 'spostamento', updatedAt: 0, data: (g as GiornoPiano).data, ric: ricDi(pid), ora: o }); else if (Stato.rec.get(id)) Stato.elimina(id);
    }
  }

  // ---------- Risorse su Drive ----------
  const cacheElenchi: Record<string, { id: string; name: string }[]> = {};
  async function elenco(cartella: string): Promise<{ id: string; name: string }[]> {
    if (!cacheElenchi[cartella]) cacheElenchi[cartella] = await Drive.elencaTutti(cartella);
    return cacheElenchi[cartella];
  }
  /** Trova il file quiz di una scheda nella cartella "<materia> quiz" (per microstep + "scheda k di n"). */
  async function idQuiz(pk: PkStep, m: string, micro: string, s: SchedaS): Promise<string> {
    if (s.quizFileId) return s.quizFileId;
    const coda = '(scheda ' + s.k + ' di ' + s.n + ').html';
    let f: { id: string; name: string }[] = [];
    try { f = (await elenco(pk.risorse.quiz[m])).filter(x => x.name.startsWith(micro + ' ') && x.name.endsWith(coda)); } catch (_) { /* cartella di un altro Drive: cerco ovunque */ }
    const esatto = f.find(x => x.name === s.quizFile);
    if (esatto || f.length) return (esatto || f[0]).id;
    // v0.42: la cartella del pacchetto non c'è (es. un altro account): cerco la scheda in tutto il Drive
    const t = await Trova.perNome([micro + ' ', '(scheda ' + s.k + ' di ' + s.n + ')'], 'text/html') || await Trova.perNome([s.titolo.slice(0, 40)]);
    if (!t) throw new Error('Quiz non trovato su Drive: ' + s.quizFile + '. Caricalo in qualsiasi cartella del tuo Drive.');
    s.quizFileId = t.id; return t.id;
  }
  /** Pagina del libro → file PDF diviso + pagina dentro al file. */
  async function pdfPagina(pk: PkStep, m: string, pagLibro: number): Promise<{ id: string; pagina: number; nome: string }> {
    const L = pk.risorse.libri[m], ass = pagLibro + L.offset, primo = Math.floor((ass - 1) / L.blocco) * L.blocco + 1;
    let id = L.file[String(primo)];
    const pref = String(primo).padStart(3, '0');
    if (!id) { let f: { id: string; name: string } | undefined; try { f = (await elenco(L.cartella)).find(x => x.name.startsWith(pref) && /\.pdf$/i.test(x.name)); } catch (_) { /* altro Drive */ }
      if (!f) { const t = await Trova.perNome([pref], 'application/pdf'); if (t) f = t; }
      if (!f) throw new Error('PDF del libro non trovato (inizio ' + pref + ').'); id = f.id; }
    return { id, pagina: ass - primo + 1, nome: L.nome + ' p. ' + pagLibro };
  }

  return { pronto, migraMaterieBase, togliSito, pkStep, pkPiano, pkPiani, pianiAttivi, nascosto, nascondiPiano, pianiVirtuali, segnaStepAMano, importa, caricaDalSito, caricaDaDrive, trovati, prog, fatta, segna, pagineSet, intervalli, numeri, schedeDi, trovaSotto, etichetta, sigla, nomeVoce,
    dataVoce, oraVoce, conOra, stepFatto, svolta, vociDelGiorno, inRitardo, esamePassato, sposta, idQuiz, pdfPagina };
})();

// ---------- Visore a tutto schermo (quiz e PDF) ----------
/** R2 (U-021, 06/12): <dialog> modale come foglio e chiedi (04-componenti: modale()). `segnale` si interrompe alla chiusura:
 *  gli ascoltatori globali aperti dal contenuto del visore ({ signal }) se ne vanno con lui (U-157). */
type Visore = { corpo: HTMLElement; barra: HTMLElement; chiudi: () => void; segnale: AbortSignal };
function visore(titolo: string, alChiudi?: () => void): Visore {
  // v0.57.1 (Q6): doppio tocco → un solo visore. Lo stesso titolo aperto da < 1 s sostituisce il precedente (senza alChiudi).
  for (const vecchio of Array.from(document.querySelectorAll<HTMLElement & { via?: () => void }>('.visore')))
    if (vecchio.dataset.titolo === titolo && Date.now() - Number(vecchio.dataset.aperto || 0) < 1000) { if (vecchio.via) vecchio.via(); else vecchio.remove(); }
  const corpo = h('div.visore-corpo'), barra = h('div.visore-strumenti');
  document.querySelectorAll('.aiuto').forEach(x => x.remove());   // 04/12: un fumetto della pagina sotto non resta sopra il visore
  let chiuso = false;
  const chiudi = () => { if (chiuso) return; chiuso = true; m.chiudi(); if (alChiudi) alChiudi(); };
  const tit = titoloModale(titolo, '.visore-titolo');
  const el = h('dialog.visore', { 'aria-labelledby': tit.id }, h('div.visore-dentro', null, h('div.visore-testa', null, h('button.btn-testo', { type: 'button', onclick: chiudi }, 'Chiudi'), tit, barra), corpo)) as HTMLDialogElement & { chiudi?: () => void; via?: () => void };   // .visore-dentro: è lui che va a schermo intero (un <dialog> non può)
  el.chiudi = chiudi;
  // 21/12 (R, risposta al tocco): Safari di iPhone e iPad applica :active solo sotto un ascoltatore touchstart; quello di main non copre i visori
  el.addEventListener('touchstart', () => undefined, { passive: true });
  el.dataset.titolo = titolo; el.dataset.aperto = String(Date.now());
  // Esc chiude il visore se non si sta scrivendo e sopra non c'è un menu o un fumetto (hanno il loro Esc).
  // v0.80.1 (allineamento 1-2): la mano a tutto schermo si chiude prima (lo zoom delle figure, 153, ha il suo Esc).
  const m = modale(el, e => {
    const sopra = el.querySelector<HTMLElement & { esc?: () => void }>('.mano-zona.pieno');
    if (sopra) { if (sopra.esc) sopra.esc(); else sopra.remove(); return; }
    if (e && (e.target as Element).closest?.('input, textarea, select, [contenteditable]')) return;
    if (el.querySelector('.tendina-menu, .lungo-sfondo, .aiuto') || document.querySelector('.aiuto')) return;
    chiudi();
  });
  el.via = () => { chiuso = true; m.chiudi(); };
  primoFuoco(el, tit);
  return { corpo, barra, chiudi, segnale: m.segnale };
}
/** 18/12 (Fase 1): visore dove compare Wind (lettore, quiz, lezione). Il MutationObserver della mascotte lo vede dopo questo codice. */
function conWind<T extends { corpo: HTMLElement }>(v: T): T { v.corpo.closest('dialog')?.classList.add('con-wind'); return v; }
function serveGoogle(): boolean {
  if (Drive.pronto) return false;
  if (navigator.onLine === false) avviso(maiuscola(IA.leggibile('')) + '.');   // 25/12: senza rete l'accesso non serve a niente
  else { Drive.login(); avviso('Accedi a Google, poi tocca di nuovo.'); }
  return true;
}
/** Apre una mini-app quiz HTML dentro l'app, in un iframe isolato (sandbox). Il file su Drive non viene modificato. */
async function apriQuiz(pk: PkStep, m: string, micro: string, s: SchedaS, cb?: (d: RisultatoQuiz) => void): Promise<void> {
  // Schede dei corsi propri: file qualsiasi (PDF → visore, HTML → iframe, altro → link); con più file collegati si sceglie quale
  if (s.file && s.altri && s.altri.length) {
    const tutti = [s.file, ...s.altri], k = await chiedi('Quale file apri?', tutti.map((x, i) => ({ testo: x.nome, valore: String(i) })), s.titolo);
    if (k === null) return; s = { ...s, file: tutti[+k], altri: undefined };
  }
  if (s.file && !(s.file.mime || '').includes('html') && !/\.html?$/i.test(s.file.nome)) {
    if (s.file.id && /pdf/i.test(s.file.mime || s.file.nome)) { if (serveGoogle()) return; apriPdf(s.file.id, 1, s.file.nome); return; }
    if (s.file.url) { const u = urlSicuro(s.file.url); if (u) window.open(u, '_blank', 'noopener'); else avviso('Indirizzo del file non valido.'); return; }   // U-127 (R6): solo http(s)
  }
  if (s.file && s.file.id) s = { ...s, quizFileId: s.file.id };
  if (!s.quizFileId && !s.file && pk.proprio) { avviso('Questa scheda non ha un file collegato.'); return; }
  if (serveGoogle()) return;
  const v = visore((cb ? '🧊 ' : '') + micro + ' · scheda ' + s.k + '/' + s.n, () => { if (!cb) apriScheda(pk, m, micro, s); else disegna(); });
  v.corpo.appendChild(h('div.vuoto.centro', null, 'Scarico il quiz da Drive…'));
  try {
    let html = await Drive.scaricaTesto(await Studio.idQuiz(pk, m, micro, s));
    // Nell'iframe isolato localStorage non esiste: ne fornisco uno in memoria, solo a schermo.
    const toppa = '<script>try{window.localStorage.getItem("x")}catch(e){(function(){var m={};var s={getItem:function(k){return k in m?m[k]:null},setItem:function(k,v){m[k]=String(v)},removeItem:function(k){delete m[k]},clear:function(){m={}}};try{Object.defineProperty(window,"localStorage",{value:s});Object.defineProperty(window,"sessionStorage",{value:s})}catch(_){}})()}<\/script>';
    html = /<head[^>]*>/i.test(html) ? html.replace(/<head[^>]*>/i, x => x + toppa) : html.replace(/<html[^>]*>/i, x => x + toppa);
    html = Cattura.inietta(html); // v0.9: legge il risultato finale (il file su Drive non cambia)
    html = Spiega.inietta(html);  // v0.21: riquadro «✨ Spiegazione AI» sotto la correzione
    svuota(v.corpo);
    const fr = iframeQuiz('iframe.visore-frame', { sandbox: 'allow-scripts allow-popups allow-popups-to-escape-sandbox allow-forms allow-modals', title: s.titolo }, html);   // U-040
    v.corpo.appendChild(fr);
    Cattura.osserva(fr, s.id, s.titolo, cb);
  } catch (e: any) { svuota(v.corpo); v.corpo.appendChild(h('div.vuoto.centro', null, String(e.message || e))); }
}

// 05/12 (intervento 8): pdf.js servito dall'app (public/lib, vedi LEGGIMI.md), non più da cdnjs: funziona offline dal primo PDF.
const PDFJS = 'lib/pdfjs-3.11.174/';
/**
 * Cache dei PDF dei libri sul dispositivo (Cache Storage): il primo apertura scarica il file intero
 * mostrando l'avanzamento, le successive sono istantanee e funzionano anche offline.
 * Tiene al massimo MAX file (i meno usati escono per primi).
 */
/** Intervento A (14/12): id della copia su Drive di un PDF scelto dal dispositivo («locale-…»), '' se non c'è. 24/12: anche di una versione sostituita o nel cestino («Esci e cancella» le contava come «solo qui»). */
function copiaDrive(id: string): string { for (const l of Stato.tutti<LibroRec>('libro')) for (const p of [...elencoDi(l.pdf), ...elencoDi(l.pdfCestino)]) for (const x of [p, ...elencoDi(p.precedenti)]) if (x.id === id && x.drive) return x.drive; return ''; }
/** Intervento A: c'è un PDF del dispositivo ancora senza copia su Drive? (senza caricare copia-pdf.js) */
const pdfMaiVisto = (p: { id?: string }): boolean => !localStorage.getItem('imc-pdf-provato:' + p.id);   // mai controllato su questo dispositivo
type SenzaCopia = { l: LibroRec; p: PdfLibro & { /** 6g.1.x: versione sostituita prima di essere copiata */ vecchia?: boolean } };
/** PDF del dispositivo senza copia su Drive (solo libri non eliminati). Prima quelli di adesso, poi le versioni sostituite: con poco spazio su Drive passa ciò che serve. */
const pdfSenzaCopia = (): SenzaCopia[] => Stato.tutti<LibroRec>('libro').filter(l => !l.deleted).flatMap(l => elencoDi(l.pdf).flatMap((p): SenzaCopia['p'][] => [p, ...elencoDi(p.precedenti).map(v => ({ ...v, nome: v.nome || p.nome, vecchia: true }))])
  .filter(p => delDispositivo(p.id) && !p.drive).map(p => ({ l, p }))).sort((a, b) => +!!a.p.vecchia - +!!b.p.vecchia);
const pdfDaCopiare = (): boolean => pdfSenzaCopia().some(({ p }) => !p.vecchia || pdfMaiVisto(p)) || Stato.tutti<LibroRec>('libro').some(l => !l.deleted && elencoDi(l.pdf).some(p => delDispositivo(p.id) && (copiaDubbia(p) || !!p.precedenti?.length && pdfMaiVisto(p))));
/** 24/12: Drive pieno mentre si copia: true = ci si ferma, gli altri fallirebbero uguale. Lo dice una volta all'ora; niente è segnato come copiato, i PDF restano qui e si riprova alla prossima copia. */
let pienoIl = 0;
function drivePieno(e: unknown, p: SenzaCopia['p']): boolean {
  if (!/storage ?quota/i.test(String((e as Error)?.message))) return false;
  if (Date.now() - pienoIl > 36e5) { pienoIl = Date.now(); avviso((p.vecchia ? 'Una versione vecchia di ' : '') + '«' + p.nome + '» resta solo su questo dispositivo: lo spazio di Google Drive è pieno. Libera spazio e riprova.', 9000); } return true;
}
const conCopiaPdf = (sfondo?: boolean): Promise<number> => caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined').then(() => CopiaPdf.copiaTutti(sfondo), () => -1);
const PdfCache = (() => {
  let fila: Promise<void> = Promise.resolve();
  const NOME = 'imc-pdf', MAX = IN_ARTEFATTO ? 6 : 10, CH = 'imc-pdf-uso';   // 16/12: nell'artefatto 6 (pezzi da 9 MB ≈ 54 MB, scelta dell'utente)
  const chiave = (id: string, versione?: string) => versione ? id + '@' + versione : id;
  const url = (id: string) => location.origin + '/__pdf/' + encodeURIComponent(id);
  const uso = (): Record<string, number> => { try { return JSON.parse(localStorage.getItem(CH) || '{}'); } catch (_) { return {}; } };
  const segna = (u: Record<string, number>) => { try { localStorage.setItem(CH, JSON.stringify(u)); } catch (_) { /* niente */ } };
  /** U-003: i PDF scelti dal dispositivo sono l'unica copia: non escono mai per far posto ad altri (solo le copie di Drive si possono riscaricare). */
  /** Istante d'uso strettamente crescente: due PDF salvati nello stesso millisecondo non hanno più lo stesso posto nell'ordine LRU. */
  const adesso = (u: Record<string, number>) => Math.max(Date.now(), ...Object.values(u).map(x => x + 1));
  // ---------- N54: pezzi. Stessa cache e chiave «id@versione#n», così Privacy, liberaCache ed «Esci» li riconoscono anche nelle versioni vecchie dell'app; «#ok» = finito, con la grandezza ----------
  const opz = { soglia: 20e6, guarda: false }, nomi = async (c: Cache) => new Set((await c.keys()).map(r => r.url));
  /** Toglie un PDF, intero o a pezzi. */
  async function togli(c: Cache, k: string): Promise<void> { await c.delete(url(k)); for (const x of await nomi(c)) if (x.startsWith(url(k) + '%23')) await c.delete(x); }
  /** Grandezza di un PDF a pezzi, 0 se non è finito o se il sistema ne ha buttato via anche uno solo: non si apre monco. */
  async function completo(c: Cache, k: string): Promise<number> {
    const r = await c.match(url(k + '#ok')); if (!r) return 0;
    const N = +await r.text(), q = await nomi(c); for (let j = 0; j * PEZZO_PDF < N; j++) if (!q.has(url(k + '#' + j))) return 0;
    return N;
  }
  const aPezzi = (c: Cache, k: string, N: number) => new PdfAPezzi(N, async j => { const r = await c.match(url(k + '#' + j)); if (!r) throw new Error('PDF non più intero in cache: riaprilo.'); return new Uint8Array(await r.arrayBuffer()); });
  /** 28/12: toglie file e riga. Il registro si legge e si scrive senza attese in mezzo: tenerlo in mano durante un'attesa cancellava la riga di un PDF salvato intanto,
   *  che senza rete non si apriva più (e se era a pezzi, sopra i 20 MB, veniva tolto). Test: test/pdf_registro.py */
  async function via(c: Cache, k: string): Promise<void> { await togli(c, k); const u = uso(); delete u[k]; segna(u); }
  /** `k` è appena entrato: la sua riga, poi via le versioni vecchie dello stesso file (`nuda` = anche quella senza versione) e i PDF di Drive oltre il tetto. */
  async function entrato(c: Cache, id: string, k: string, nuda = false): Promise<void> {
    let u = uso(); u[k] = adesso(u); segna(u);
    for (const v of Object.keys(u)) if (v !== k && (nuda && v === id || v.startsWith(id + '@'))) await via(c, v);
    void sfoltisci(c);
  }
  /** I PDF di Drive oltre il tetto, dal più usato. */
  const oltre = () => { const u = uso(); return Object.keys(u).filter(x => !x.startsWith('locale-')).sort((a, b) => u[b] - u[a]).slice(MAX); };
  /** 27/12 (R55): uscivano senza guardare se l'originale c'è ancora, e chi l'aveva eliminato da Drive perdeva l'ultima copia. Esce solo ciò che Drive dice di avere, scaricabile, fuori dal cestino e uguale a questa copia (stessa data, o impronta per i PDF delle fonti; dentro Claude basta che ci sia, i blocchi dei libri grandi portano la data del libro); con qualunque altra
   *  risposta resta, e si riguarda al prossimo PDF che entra. Un giro alla volta, senza far aspettare chi apre. Nell'artefatto risponde Artefatto.drive. Test: test/pdf_originale.py */
  async function sfoltisci(c: Cache): Promise<void> {
    if (opz.guarda) return; opz.guarda = true;
    const visti = new Set<string>();   // anche chi diventa di troppo durante il giro
    for (let v; v = oltre().find(x => !visti.has(x));) {
      visti.add(v); const [id, versione] = v.split('@'), f = await campi(id, 'trashed,modifiedTime,sha256Checksum,capabilities/canDownload');
      if (f.trashed === false && f.capabilities?.canDownload !== false && (IN_ARTEFATTO || versione && [f.modifiedTime, f.sha256Checksum].includes(versione))) await (fila = fila.then(() => oltre().includes(v!) ? via(c, v!) : undefined).catch(() => undefined));   // riaperto intanto: resta. Una cancellazione che cade non ferma la fila
    }
    opz.guarda = false;
  }
  /** U-003: chiede al browser di non cancellare da solo la cache quando lo spazio scarseggia. */
  function proteggi(): void { try { const sm = navigator.storage as StorageManager | undefined; if (sm && sm.persist) void sm.persisted().then(p => p || sm.persist()); } catch (_) { /* non supportato */ } }
  async function cache(): Promise<Cache | null> { try { return await caches.open(NOME); } catch (_) { return null; } }
  /** undefined = non si riesce a leggere: «non lo so» non è «non c'è» (R10). */
  async function presente(id: string): Promise<boolean | undefined> { try { const c = await caches.open(NOME); return !!await c.match(url(id)) || await completo(c, id) > 0; } catch (_) { return undefined; } }
  /** PDF scelto dal dispositivo: stessa cache versionata dei download, riprendibile senza account Google. */
  async function conserva(id: string, dati: Uint8Array | Blob, versione: string): Promise<boolean> {
    const c = await cache(); if (!c) return false;
    const k = chiave(id, versione);
    await c.put(url(k), new Response(dati instanceof Blob ? dati : dati.slice(0) as BodyInit, { headers: { 'content-type': 'application/pdf' } }));
    await entrato(c, id, k); proteggi(); return true;
  }
  /** U-051: versione di un PDF di Drive = il suo modifiedTime (una chiamata leggera, ricordata per la sessione); senza rete
   *  o senza accesso, l'ultima versione già in cache. Così lettore, Biblioteca, quiz e fonti usano una sola chiave. */
  const versioni = new Map<string, string>();
  /** Un campo del file adesso, chiesto a Drive; '' se non risponde o non lo dice (offline, senza accesso, eliminato). */
  const campi = async (id: string, k: string): Promise<any> => { try { const r = await Drive.firma('https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(id) + '?fields=' + k); return r.ok ? await r.json() : {}; } catch (_) { return {}; } };
  const dataDrive = async (id: string): Promise<string> => (await campi(id, 'modifiedTime')).modifiedTime || '';
  async function versioneDrive(id: string, u: Record<string, number>, rete: boolean): Promise<string | undefined> {
    if (versioni.has(id)) return versioni.get(id);
    const d = rete && await dataDrive(id); if (d) { versioni.set(id, d); return d; }
    let v: string | undefined;   // la più recente che sia intera: quella nuova può essere rimasta a metà, e la vecchia è ancora lì (R55)
    for (const k of Object.keys(u).filter(x => x.startsWith(id + '@')).sort((a, b) => u[b] - u[a])) if (await presente(k)) { v = k.slice(id.length + 1); break; }
    if (rete && v !== undefined) versioni.set(id, v);   // metadati non disponibili: una volta per sessione, non a ogni apertura
    return v;
  }
  type Avanza = (fatti: number, tot: number) => void;
  /** Il PDF con tutti i byte in memoria. Chi lo apre soltanto usa `prendi`. */
  async function intero(id: string, avanz?: Avanza, versione?: string, soloLocale = false): Promise<Uint8Array> { const x = await PdfCache.prendi(id, avanz, versione, soloLocale); return x instanceof PdfAPezzi ? x.byte(0, x.size) : x; }
  const registra = (c: Cache, id: string, k: string, f: () => Promise<unknown>): Promise<void> => fila = fila.then(async () => {   // 16/12: registro e sfratto in fila (pezzo aperto e successivo in anticipo scaricano insieme: prima si sovrascrivevano il registro)
    try {
      await f(); await entrato(c, id, k, true);   // U-051: la versione vecchia non resta accanto alla nuova
    } catch (e) { segnalaPiena(e, 'il PDF scaricato'); /* lo uso senza salvarlo */ }
  });
  /** Il PDF da aprire: intero se è piccolo; oltre 20 MB, da Drive, a pezzi (TestoPdf.apri li legge a intervalli). Lo scarico interrotto riprende dai pezzi che ci sono. */
  async function prendi(id: string, avanz?: Avanza, versione?: string, soloLocale = false, sciolto = false): Promise<Uint8Array | PdfAPezzi> {
    await (pulizia ||= spazza()); let lascia = (): void => undefined;
    if (navigator.locks) await new Promise<void>(ok => { navigator.locks.request(LK, { mode: 'shared' }, () => new Promise<void>(f => { lascia = f; ok(); })).catch(() => ok()); });
    try { return await prendi0(id, avanz, versione, soloLocale, sciolto); } finally { lascia(); }
  }
  const LK = 'imc-pdf-pezzi'; let pulizia: Promise<void> | null = null;
  /** 24/12 (rilievo di D): pezzi che il registro non conosce più (li lascia una versione vecchia dell'app, che sfratta senza saperne). Una volta per sessione, solo se
   *  nessuna scheda sta scaricando (lucchetto): si riscaricano sempre, i byte del dispositivo non sono mai a pezzi. */
  async function spazza(): Promise<void> {
    const c = await cache(); if (!c || !navigator.locks) return;
    await navigator.locks.request(LK, { ifAvailable: true }, async l => {
      const u = uso(); if (!l || !Object.keys(u).length) { pulizia = null; return; }
      for (const x of await nomi(c)) { const n = decodeURIComponent(x.slice(url('').length)), i = n.lastIndexOf('#'); if (i > 0 && !(n.slice(0, i) in u)) await c.delete(x); }
    }).catch(() => undefined);
  }
  async function prendi0(id: string, avanz?: Avanza, versione?: string, soloLocale = false, sciolto = false): Promise<Uint8Array | PdfAPezzi> {
    const D = Drive.per(), c = await cache(), u = uso(), chiesta = versione;
    if (versione === undefined && !id.startsWith('locale-')) versione = await versioneDrive(id, u, !soloLocale && navigator.onLine);
    const k = chiave(id, versione), usato = () => { const v = uso(); v[k] = adesso(v); segna(v); };   // 16/12: registro fresco, letto e scritto senza attese
    const N = c && await completo(c, k); if (N) { usato(); await c.delete(url(k)); return aPezzi(c, k, N); }   // anche intero: l'aveva riscaricato una versione vecchia dell'app
    const vecchia = c && await c.match(url(k));
    if (vecchia) { usato(); return new Uint8Array(await vecchia.arrayBuffer()); }
    const sorg = id.startsWith('locale-') ? copiaDrive(id) : id;   // intervento A: un PDF del dispositivo con la copia in «Biblioteca app» si riscarica da lì
    if (soloLocale || !sorg) throw new Error('PDF locale non più in cache: seleziona di nuovo il file dal dispositivo.');
    // pezzi già arrivati di fila (l'ultimo si rifà: può essere quello corto della fine)
    const puo = c && versione !== undefined && !IN_ARTEFATTO && !sciolto; let j = 0; if (puo) { const q = await nomi(c); while (q.has(url(k + '#' + j))) j++; j = Math.max(0, j - 1); }
    // 24/12 (rilievo di D): il file su Drive può essere cambiato a scarico interrotto: si riprende solo se la data è quella del primo pezzo, se no da capo (mai pezzi di due versioni).
    // Le copie dei PDF del dispositivo le controlla l'impronta
    let data = chiesta === undefined && versione || '';
    if (j && sorg === id) {
      const era = (await c!.match(url(k + '#0')))?.headers.get('x-data'), ora = await dataDrive(id); if (!ora) throw new TypeError('network error');   // senza la data non si sa: i pezzi restano, si riprova
      if (ora !== era) { await togli(c!, k); if (chiesta === undefined) { versioni.set(id, ora); return prendi0(id, avanz, undefined, soloLocale); } j = 0; }
      data = ora;
    }
    const ab = new AbortController(); let t = 0; const vivo = () => { clearTimeout(t); t = setTimeout(() => ab.abort(new DOMException('', 'TimeoutError')), 6e4) as unknown as number; }; vivo();   // N35: 60 s senza un byte = rete ferma; la durata non conta
    const chiedi = (da: number) => D.firma('https://www.googleapis.com/drive/v3/files/' + encodeURIComponent(sorg) + '?alt=media', { signal: ab.signal, ...(da ? { headers: { Range: 'bytes=' + da + '-' } } : {}) });   // R6 (U-042): richiesta firmata dentro Drive, il token non passa di qui
    try {
      let r: Response;
      try { r = await chiedi(j * PEZZO_PDF).catch(e => { if (!j || (e as Error)?.name !== 'TypeError') throw e; return chiedi(j = 0); }); }
      catch (e) { if (String((e as Error)?.message) === 'NOLOGIN') throw new Error('Accedi a Google per scaricare il PDF.'); throw e; }
      if (!r.ok || !r.body) throw new Error('Download non riuscito (' + r.status + ').');
      if (r.status !== 206) j = 0;   // da capo: Drive ha mandato tutto
      let fatti = j * PEZZO_PDF; const tot = fatti + parseInt(r.headers.get('content-length') || '0', 10), pezzi: Uint8Array[] = [], lettore = r.body.getReader(), spezza = !!puo && (j > 0 || tot > opz.soglia);
      const buf = new Uint8Array(spezza ? PEZZO_PDF : 0); let n = 0;
      const metti = async () => { await c!.put(url(k + '#' + j++), new Response(buf.slice(0, n), { headers: { 'x-data': data } })).catch(e => { throw Object.assign(new Error('memoria piena'), { piena: e }); }); n = 0; vivo(); };
      if (spezza && !data && sorg === id) data = await dataDrive(id);
      if (spezza) { usato(); await c!.delete(url(k + '#ok')); }   // nel registro da subito; la versione di prima esce solo a scarico finito
      // l'impronta si calcola mentre i pezzi arrivano (quelli già in cache si rileggono): rileggere tutto alla fine costava 2 s per 160 MB
      let x: ReadableStreamDefaultController<Uint8Array>; const suo = id.startsWith('locale-'), imp = suo && spezza ? impronta(new ReadableStream({ start(y) { x = y; } }), tot) : null; imp?.catch(() => undefined);
      const conta = async (v: Uint8Array) => { if (!imp) return; x.enqueue(v); while (x.desiredSize! < -8) await new Promise(ok => setTimeout(ok, 5)); };   // la rete più veloce del calcolo non riempie la memoria
      if (imp) for (let i = 0; i < j; i++) { const g = await c!.match(url(k + '#' + i)); await conta(new Uint8Array(await g!.arrayBuffer())); vivo(); }
      for (;;) {
        const { done, value } = await lettore.read(); vivo(); if (done) break;
        fatti += value.length; if (avanz) avanz(fatti, tot);
        if (!spezza) { pezzi.push(value); continue; }
        await conta(value);
        for (let o = 0; o < value.length;) { const q = Math.min(PEZZO_PDF - n, value.length - o); buf.set(value.subarray(o, o + q), n); n += q; o += q; if (n === PEZZO_PDF) await metti(); }
      }
      if (spezza && tot && fatti !== tot) throw new TypeError('network error');   // rete caduta senza dirlo: i pezzi restano, si riprende da lì
      if (n) await metti();
      clearTimeout(t); D.per();   // letto a pezzi: firma non vede la fine, e il PDF di UNO non resta qui per DUE
      const pdf = spezza ? aPezzi(c!, k, fatti) : null;
      // 24/12: l'id di un PDF del dispositivo è la sua impronta: una copia che non torna è di un altro file (la versione di prima). Non si apre al suo posto e non entra in cache col suo nome
      if (imp) x!.close();
      if (suo && await (imp || impronta(new ReadableStream({ start(x) { for (const p of pezzi) x.enqueue(p); x.close(); } }), fatti)) !== id.slice(7)) { if (pdf) await togli(c!, k); throw new Error('PDF locale non più in cache: seleziona di nuovo il file dal dispositivo.'); }
      const tutto = new Uint8Array(pdf ? 0 : fatti); let pos = 0; for (const p of pezzi) { tutto.set(p, pos); pos += p.length; }
      // 27/12 (R55, criteri di A): l'originale su Drive è stato svuotato o sovrascritto. Non si salva al posto della copia buona: si apre quella. %PDF può stare nei primi 1.024 byte
      // Non per i blocchi di un libro grande dentro Claude (PdfPezzi: byte grezzi, chiesti con la data del libro)
      if (!suo && (!IN_ARTEFATTO || chiesta === undefined) && !new TextDecoder().decode(pdf ? await pdf.byte(0, 1024) : tutto.subarray(0, 1024)).includes('%PDF')) {
        if (pdf) await via(c!, k);
        versioni.delete(id); const v = chiesta === undefined && await versioneDrive(id, uso(), false), x = v && await prendi0(id, avanz, v, true).catch(() => null);
        if (!x) throw new Error('Il file su Drive non è un PDF leggibile.');
        avviso('Il file su Drive è vuoto o rovinato: apro la copia salvata qui.', 8000); return x;
      }
      if (pdf) { await registra(c!, id, k, () => c!.put(url(k + '#ok'), new Response(String(fatti)))); return pdf; }
      if (c) await registra(c, id, k, () => c.put(url(k), new Response(tutto.slice(0), { headers: { 'content-type': 'application/pdf' } })));
      return tutto;
    } catch (e) {
      const piena = (e as { piena?: unknown })?.piena; if (!piena) { versioni.delete(id); throw e; }   // scarico caduto: la data nuova non vale per la sessione, senza rete si apre la versione che c'è (A)
      ab.abort(); await togli(c!, k); segnalaPiena(piena, 'il PDF scaricato'); return prendi(id, avanz, versione, soloLocale, true);   // senza spazio: intero, senza salvarlo
    } finally { clearTimeout(t); }
  }
  /** N35, N40: un PDF del dispositivo come file, senza il doppione intero di `prendi` (Uint8Array). Con `avanza`, se qui non c'è lo dà `prendi` (Drive), anche a pezzi. */
  async function blob(id: string, versione?: string): Promise<Blob | undefined>;
  async function blob(id: string, versione: string | undefined, avanza: Avanza): Promise<FilePdf>;
  async function blob(id: string, versione?: string, avanza?: Avanza): Promise<FilePdf | undefined> {
    const c = id.startsWith('locale-') && await cache(), r = c && await c.match(url(chiave(id, versione))); if (r) return r.blob();
    if (!avanza) return undefined;
    return filePdf(await PdfCache.prendi(id, avanza, id.startsWith('locale-') ? versione : undefined));
  }
  /** Byte locali di un PDF del dispositivo eliminato per sempre: tutte le versioni in cache. I file su Drive non si toccano mai. */
  async function libera(id: string): Promise<void> {
    if (!id.startsWith('locale-')) return;
    try {
      const c = await caches.open(NOME), suo = (k: string) => k === id || k.startsWith(id + '@');
      for (const x of await nomi(c)) if (suo(decodeURIComponent(x.slice(url('').length)))) await c.delete(x);
      const u = uso(); for (const k of Object.keys(u)) if (suo(k)) delete u[k];
      segna(u);
    } catch (_) { /* cache non disponibile: niente da liberare */ }
  }
  /** SHA-256 letto a pezzi: l'id dei PDF del dispositivo. */
  const impronta = (s: ReadableStream<Uint8Array>, n: number): Promise<string> => caricaChunk('lettore-file.js', () => typeof improntaPdf !== 'undefined').then(() => improntaPdf(s, n));
  /** Un PDF a pezzi già in cache prende il nome di un'altra versione (fonti: da data di Drive a impronta), un pezzo alla volta. */
  async function ribattezza(id: string, da: string, a: string): Promise<boolean> {
    const c = await cache(), v = chiave(id, da), k = chiave(id, a), N = c && await completo(c, v); if (!N) return false;
    let ok = false; await registra(c, id, k, async () => { for (const n of [...Array.from({ length: Math.ceil(N / PEZZO_PDF) }, (_, j) => String(j)), 'ok']) await c.put(url(k + '#' + n), (await c.match(url(v + '#' + n)))!); ok = true; });
    return ok;
  }
  return { prendi, intero, libera, impronta, ribattezza, presente, conserva, blob, opz };
})();

/** 03/12 T7: i PDF (schede, file dello studio, Studia ora) si aprono nel lettore della Biblioteca (chunk lettore.js). */
async function apriPdf(fileId: string, pagina: number, titolo: string): Promise<void> {
  if (!fileId.startsWith('locale-') && serveGoogle()) return;
  const l = Stato.tutti<LibroRec>('libro').find(x => !x.deleted && (x.pdf || []).some(q => q.id === fileId));
  try {
    if (l) await caricaFontiStudio();
    await caricaChunk('lettore.js', () => typeof Lettore !== 'undefined');
    await Lettore.apri(l || null, l && l.pdf.find(q => q.id === fileId) || { nome: titolo, id: fileId }, pagina);
  } catch (e: any) { avviso('Lettore non disponibile: ' + String(e.message || e)); }
}

/** U-073 I4 (R8): il quiz di una scheda con un solo motore. Con le domande già nell'app (banca pubblicata, copia locale,
 *  pacchetto) QuizApp, senza Google; solo una scheda che esiste soltanto come quiz HTML su Drive (o un file di un corso
 *  proprio senza domande) si apre com'è. */
async function avviaQuizScheda(pk: PkStep, m: string, micro: string, s: SchedaS): Promise<void> {
  if (pk.proprio && !Dominio.haDomande(s.id)) { void apriQuiz(pk, m, micro, s); return; }
  let locali = false;
  try { locali = (await Banca.scheda(pk, m, micro, s, true)).domande.length > 0; } catch (_) { /* solo su Drive */ }
  if (locali) void QuizApp.apri(pk, m, micro, s); else void apriQuiz(pk, m, micro, s);
}

/** Foglio di una scheda: fatta, data, punteggio, nota errori, quiz, pagine del libro. */
function apriScheda(pk: PkStep, m: string, micro: string, s: SchedaS, ripasso = false): void {
  const p = Studio.prog(s.id);
  // Ripasso (v0.7): data di oggi e punteggio vuoto; si salva solo se scrivi il nuovo punteggio.
  const fatta = h('input', { type: 'checkbox', checked: !!(p && p.fatta) }) as HTMLInputElement;
  const data = h('input', { type: 'date', value: ripasso ? ymd(new Date()) : p && p.data || '' }) as HTMLInputElement;
  const punti = h('input', { type: 'number', min: '0', max: '100', inputMode: 'numeric', placeholder: ripasso && p && p.punteggio != null ? 'prima ' + p.punteggio + '%' : '%', value: !ripasso && p && p.punteggio != null ? String(p.punteggio) : '' }) as HTMLInputElement;
  const nota = h('textarea', { rows: 3, placeholder: 'Errori, cose da rivedere…', value: p && p.nota || '' }) as HTMLTextAreaElement;
  const rifare = h('input', { type: 'checkbox', checked: !!(p && p.daRifare) }) as HTMLInputElement;
  punti.oninput = () => { if (punti.value !== '') fatta.checked = true; };
  const L = pk.risorse.libri[m] || { nome: mat0(pk, m).libro || 'libro' } as LibroS;
  const blocchi = Studio.intervalli(Studio.pagineSet(s.pagine)).split(', ').filter(Boolean);
  const apribili = pk.risorse.libri[m] ? blocchi.filter(b => /^\d/.test(b)) : [];
  const varianti = MenuLungo.scheda(pk, m, micro, s, () => { salva(); f.chiudi(); });
  const f = foglio({
    titolo: (ripasso ? '🧠 Ripasso · ' : '') + micro + ' · scheda ' + s.k + '/' + s.n,
    corpo: h('div.modulo', null,
      h('div.gruppo', { style: { padding: '12px 14px' } }, h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, s.titolo),
        h('div.chips', { style: { marginTop: '8px' } }, h('span.etichetta.' + (s.tipo === 'P' ? 'prior' : 'raff'), null, s.tipo === 'P' ? 'PRIORITARIA' : 'RAFFINAMENTO'), s.problemi ? h('span.etichetta', null, 'Problemi da risolvere') : null)),
      h('div.bottoni', null,
        h('button.btn', { onclick: () => { salva(); f.chiudi(); conFontiStudio(() => FontiStudioUI.apri(pk, m, micro, s)); } }, 'Inizia a studiare'),
        // U-073 I4 (R8): un solo «Inizia il quiz» (nell'app se le domande sono locali, altrimenti il quiz di Drive); le varianti
        // (app, originale su Drive, esercizi nuovi, domande AI) con il tocco prolungato e nel ⋯ visibile accanto (regola ⭐)
        lungo(h('button.btn.scheda-quiz', { onclick: () => { salva(); f.chiudi(); void avviaQuizScheda(pk, m, micro, s); } },
          pk.proprio && !Dominio.haDomande(s.id) ? (s.file ? 'Apri il file' : 'Nessun file') : 'Inizia il quiz'), () => varianti, 'Quiz della scheda'),
        h('button.btn.neutro', { onclick: () => { salva(); f.chiudi(); Timer.avvia({ m, k: m + micro.split('.').slice(0, 2).join('.'), schedaId: s.id, titolo: s.titolo }); } }, '▶ Timer'),
        varianti.length ? tendina('⋯', () => varianti.map(x => ({ testo: x.t, azione: x.f })), 'Altri modi di fare il quiz') : null),
      pk.proprio && !mat0(pk, m)?.sottostep.some(ss => ss.microstep.some(mm => (ss.innesto || mm.innesto) && mm.schede.some(x => x.id === s.id))) ? h('button.btn-testo', { onclick: () => { f.chiudi(); editorSchedaPropria(pk, mat0(pk, m), mat0(pk, m).sottostep.find(ss => ss.microstep.some(mm => mm.schede.some(x => x.id === s.id)))!, s); } }, 'Modifica scheda') : null,
      h('div.gruppo', null, riga('Fatta', fatta), riga('Data', data), riga('Punteggio %', punti), riga('Da rifare', rifare)),
      ripasso ? h('div.tenue.piccolo', null, 'Rifai il quiz senza guardare gli appunti, poi scrivi il nuovo punteggio: l\'app calcola il prossimo ripasso.') : h('div.tenue.piccolo', null, 'Con un punteggio sotto il ' + sogliaErrori() + '% la scheda va da sola in Studio → Errori.'),
      h('div.gruppo', null, h('div.gruppo-titolo', null, 'Nota errori'), nota),
      h('div.gruppo', null, h('div.gruppo-titolo', null, blocchi.length ? 'Libro (' + L.nome + ') — ' + pagTesto(blocchi.join(', ')) : 'Nessuna pagina del libro'),
        h('div.chips', { style: { margin: '4px 0 10px' } }, apribili.map(b => { const pag = parseInt(b, 10); return h('button.chip', { onclick: async () => {
          if (serveGoogle()) return;
          try { const r = await Studio.pdfPagina(pk, m, pag); apriPdf(r.id, r.pagina, r.nome); } catch (e: any) { avviso(String(e.message || e), 6000); }
        } }, 'Apri p. ' + b); })),
        s.slide ? h('div.tenue.piccolo', { style: { paddingBottom: '10px' } }, 'Slide docenti — ' + s.slide) : null),
    ),
    salva: () => { salva(); },
  });
  function salva(): void {
    if (ripasso && punti.value === '') return; // aprire un ripasso senza punteggio non conta
    const v = punti.value === '' ? undefined : Math.max(0, Math.min(100, parseInt(punti.value, 10) || 0));
    const prima = JSON.stringify([!!(p && p.fatta), p && p.data || '', p && p.punteggio, p && p.nota || '', !!(p && p.daRifare)]);
    if (prima === JSON.stringify([fatta.checked, data.value, v, nota.value, rifare.checked])) return;
    Studio.segna(s.id, { fatta: fatta.checked, data: data.value || undefined, punteggio: v, nota: nota.value || undefined, daRifare: rifare.checked });
  }
}

/** Foglio per spostare uno step del piano su un altro giorno (i progressi restano). */
function apriSposta(v: VocePiano, g: GiornoPiano, p: PkPiano): void {
  const attuale = Studio.dataVoce(v, g, p.id);
  const data = h('input', { type: 'date', value: attuale }) as HTMLInputElement;
  const riserve = p.giorni.filter(x => x.voci.some(y => /^RISERVA/.test(y.k)) || x.nota && /leggero/i.test(x.nota));
  /** Se prende un'altra ora lo dice: nel giorno scelto la sua era occupata. */
  const metti = (d: string | null) => { Studio.sposta(v.k, d, p.id); const v0 = p.giorni.flatMap(x => x.voci).find(x => x.k === v.k) || v, o = Studio.oraVoce(v0, p.id); if (o && o !== v0.ora) avviso('L’ora di prima (' + v0.ora + ') non è libera: spostato alle ' + o + ' del ' + dataBreve(daYmd(d || g.data)) + '.', 6000); };
  const f = foglio({
    titolo: 'Sposta ' + Studio.sigla(v.k),
    corpo: h('div.modulo', null,
      h('div.gruppo', { style: { padding: '12px 14px' } }, h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, v.t), h('div.tenue.piccolo', null, 'Nel piano: ' + dataLunga(daYmd(g.data)))),
      h('div.gruppo', null, riga('Nuovo giorno', data),
        h('div.chips', { style: { margin: '4px 0 10px' } }, riserve.map(r => h('button.chip', { onclick: () => { data.value = r.data; } }, fmt(daYmd(r.data), { day: 'numeric', month: 'short' }) + (r.voci[0].speciale ? ' · ' + r.voci[0].t : ' · leggero'))))),
      attuale !== g.data ? h('button.btn.neutro', { onclick: () => { metti(null); f.chiudi(); } }, 'Rimetti al giorno del piano') : null),
    salva: () => { if (data.value) metti(data.value === g.data ? null : data.value); },
  });
}

function barra(fatte: number, tot: number, colore?: string): HTMLElement {
  return h('div.barra-av', { role: 'progressbar', 'aria-valuenow': String(fatte), 'aria-valuemax': String(tot) }, h('div', { style: { transform: 'scaleX(' + (tot ? fatte / tot : 0).toFixed(3) + ')', background: colore || 'var(--accento)' } }));
}
/** Voce speciale che si avvia al tocco, in Oggi e nel Piano. v0.11: apre la simulazione; fase 12 (27/11): SIM in app (o da Drive),
 *  REV e la revisione del Pianificatore riaprono le sbagliate. U-056 allineamento (08/12): un solo criterio per le due viste. */
function voceAvviabile(v: VocePiano): boolean {
  return !!v.speciale && (/^(SIM|VERIFICA|REV-)/.test(v.k) || /~FIN~/.test(v.k));
}
/** L'unico avvio di simulazioni, verifiche e revisioni. Una revisione senza simulazione (nei piani a 16-18 giorni capita, a D−5) offre di farla: prima era un avviso e basta. */
function avviaProva(p: PkPiano, v: VocePiano): void {
  if (!eRevisione(v) || ultimaSim(p.id)) conMotoreStudio(() => ComponiQuiz.daVoce(p, v));
  else avviso('Per questo piano non hai ancora fatto una simulazione: qui rivedrai i suoi errori.', 8000, undefined, [{ testo: 'Fai la simulazione', fn: () => avviaProva(p, { k: 'SIM', t: '📝 Simulazione d’esame', speciale: true }) }]);
}
/** Il quiz cumulativo della settimana finale. Nei piani AI si avvia al tocco con le domande del piano e si segna da sé; negli altri si vede e basta. */
const eCumulativo = (v: VocePiano): boolean => /^FINALE-|~FIN~/.test(v.k) && !/^(📝|🔍)/.test(v.t);
/** Un quiz del piano finito davvero: la revisione si segna sulla sua simulazione, il quiz cumulativo sulla voce. Restituisce l'annulla. */
function segnaProva(o: ContestoMistoQ): () => void {
  const id = o.rivede || '', s = Stato.prendi<SimulazioneApp>(id);
  if (s && !s.deleted) {
    Stato.salva({ ...s, rivista: { g: ymd(new Date()), k: o.voce } });
    return () => { const x = Stato.prendi<SimulazioneApp>(id); if (x && !x.deleted) Stato.salva({ ...x, rivista: s.rivista }); };
  }
  if (id || o.esame || !o.voce) return () => {};
  const k = 'step-' + o.voce, prima = Studio.prog(k)?.fatta; if (prima) return () => {};
  Studio.segna(k, { fatta: true, data: ymd(new Date()) }); return () => Studio.segna(k, { fatta: false });
}
/** Lavoro da fare? Le voci del piano lo sono tutte, tranne riposo, riserva, buffer, de-load e il giorno dell'esame: un tipo nuovo si vede, non sparisce. */
const eStudio = (v: VocePiano): boolean => !v.speciale || !/^(RISERVA|ESAME-)|~(BUF|DELOAD)~/.test(v.k) && !/^[^\p{L}]*riposo/iu.test(v.t);
const nomeProva = (v: VocePiano): string => eRevisione(v) ? 'Revisione' : /^VER/.test(v.k) ? 'Verifica' : eCumulativo(v) ? 'Quiz cumulativo' : 'Simulazione';
const eRevisione = (v: VocePiano): boolean => /^REV-/.test(v.k) || /^🔍/.test(v.t);
const simDelPiano = (pid: string): SimulazioneApp[] => Simulazioni.tutte().filter(s => !s.deleted && (s as SimulazioneApp).piano === pid) as SimulazioneApp[];
/** L'ultima simulazione in app del piano: è quella che «Revisione» riapre. */
const ultimaSim = (pid: string): SimulazioneApp | undefined => simDelPiano(pid).find(s => s.errate);
/** Materia di una prova; '' se il piano ne ha più d'una. */
function materiaProva(p: PkPiano): string {
  const l = new Set(p.vincoliAI ? [p.vincoliAI.materiaCodice] : p.giorni.flatMap(g => g.voci.filter(v => !v.speciale).map(v => materiaDi(v.k))));
  return l.size === 1 ? nomeMateria([...l][0]) : '';
}
/** Come si chiama in Oggi e al mattino: «Simulazione · Fisiologia»; le altre voci (secondo giro, ripasso importato, argomento scritto a mano…) col loro titolo. */
const etichettaProva = ({ v, p }: VoceGiorno): string => voceAvviabile(v) || eCumulativo(v) ? nomeProva(v) + ' · ' + (materiaProva(p) || p.titolo) : v.t.replace(/^[^\p{L}\p{N}]+/u, '');
type VoceOggi = VoceGiorno & { prova: boolean; fatto?: boolean };
/** 26/12 (6g.1.bt): lo studio di oggi per tessera, Agenda e «Adesso»: gli step più le voci speciali che sono studio (`eStudio`). Dip e offloading no: carte a richiesta.
 *  `fatto` di una prova = il record della sua simulazione; di una revisione = gli errori rivisti oggi, `undefined` se non c'è niente da rivedere; le speciali che non si avviano sono sempre `undefined`: si vedono, non si contano. */
function studioDiOggi(): VoceOggi[] {
  return Studio.vociDelGiorno(oggi()).filter(x => eStudio(x.v) && !DIP.test(x.v.k)).map(x => {
    const { p, v } = x, u = v.speciale && eRevisione(v) ? ultimaSim(p.id) : undefined;
    return { ...x, prova: !!v.speciale, fatto: !!Studio.svolta(v, p) || u?.rivista?.g === ymd(oggi()) || (v.speciale && (!voceAvviabile(v) || eRevisione(v) && (u?.rivista || !u?.errate!.length)) ? undefined : false) };
  });
}
/** G-4 (16/12, scelta dell'utente): «🃏 Dip» e «🃏 Offloading» del piano AI aprono le flashcard degli argomenti di quel giorno
 *  (mazzi di «Prepara la giornata»), se no quelle di tutto il piano. Il ripasso è «a richiesta»: anche le carte non ancora scadute. */
const DIP = /~(DIP|OFF)~/;
function carteDelGiorno(pid: string, g?: { voci: VocePiano[] }): void {
  const ci = (ids: string[]) => [...new Set(ids)].filter(k => Carte.carteDi(k).some(c => !c.deleted)), p = Studio.pkPiani().find(x => x.id === pid) as PkPianoAI | undefined, di = (l: { uid?: string }[]) => l.flatMap(v => p && v.uid ? mazziArgomento(p, v.uid) : []);
  const u = ci(di(g?.voci || [])), ids = u.length ? u : ci([mazzoPiano(pid), ...di(p?.unita || [])]);   // 25/12 (N38): anche il mazzo del piano di prima
  if (ids.length) avviaCarte(ids, u.length ? 'Argomenti del giorno' : 'Flashcard del piano', { richiesta: true }); else avviso('Nessuna flashcard del piano: creale con «Prepara la giornata».', 5000);
}
function apriVoceGiorno(x: VoceGiorno): void {
  const t = Studio.trovaSotto(x.v.k.replace(/^G2-/, ''));
  if (voceAvviabile(x.v)) avviaProva(x.p, x.v); else if (DIP.test(x.v.k)) carteDelGiorno(x.p.id, x.g); else if (t) vaiStudio('schede', { sub: t.sub.k, step: t.pk.id }); else vaiStudio('piano', { piano: x.p.id });
}
/** Riga "blocco studio" per Oggi / calendario. */
function rigaStudio(x: VoceGiorno): HTMLElement {
  const raff = x.p.modo === 'raffinamento', fatto = !x.v.speciale && Studio.stepFatto(x.v.k, x.p);
  const sim = voceAvviabile(x.v), pag = x.v.speciale ? '' : pagineStep(x.v.k);   // allineamento al Piano (14/12): le pagine in linguetta
  const riga = lungo(h('button.voce-lista', { onclick: () => apriVoceGiorno(x) },
    h('span.barra', { style: { background: x.v.speciale ? 'var(--tenue)' : coloreChiave(x.v.k) } }),
    h('span.voce-corpo', null, h('span.voce-titolo', null, x.v.speciale ? null : segnoMateria(x.v.k), (fatto ? '✓ ' : '') + (raff && !x.v.speciale ? 'Raffina ' : '') + Studio.nomeVoce(x.v)),
      h('span.voce-sotto', null, sottoVoce(x.v, x.v.speciale ? (x.v.d || '') + (/^G2-/.test(x.v.k) ? testoCarte(x.v.k.slice(3)) : '') : testoAvanzamento(x.v.k, x.p)), x.spostata ? ' · spostato' : '', sim ? ' · ▶ tocca per iniziare' : ''),
      pag ? h('span.voce-pagine', null, h('span.linguetta', { title: 'Pagine del libro' }, pag)) : null)), () => sim ? MenuLungo.esame() : MenuLungo.voce(x.v, x.p, x.g), x.v.speciale ? x.v.t : Studio.etichetta(x.v.k));
  // U-056 (08/12): le azioni stanno nel ⋯ accanto alla riga (le stesse del tocco prolungato), non più in fila sotto: nell'Agenda erano 142 «Quiz»
  return x.v.speciale ? riga : h('div.riga-azioni', { onclick: (e: Event) => { if (e.target === e.currentTarget) riga.click(); } }, riga, MenuLungo.tendinaVoce(x.v, x.p, x.g));
}
/** "3/9 prioritarie · 19 pag." (teoria) oppure "rifai le sbagliate · rileggi 13 pag. · raffina 0/5" (raffinamento, dal 14/12). */
/** v0.20.2: flashcard collegate al sotto-step, da aggiungere al sottotitolo delle voci del piano. */
function testoCarte(k: string): string {
  const mz = Carte.mazzi().filter(m => m.sub === k); if (!mz.length) return '';
  const n = Carte.conta(mz.map(m => m.id));
  return ' · 🃏 ' + (n.nuove + n.ripasso ? (n.nuove + n.ripasso) + ' carte oggi' : n.totale + ' carte');
}
/** U-057 (08/12): ora e durata della voce (piani AI) una volta sola, davanti al resto: «09:00–09:48 · 48 min · …». Prima in Oggi e
 *  nell'Agenda il prefisso di `rigaStudio` si sommava a quello di `testoAvanzamento0`; nel Piano le voci speciali (Buffer) non l'avevano. */
function sottoVoce(v: VocePiano, resto: string): string {
  const o = v.ora ? v.ora + (v.min ? '–' + hm2(v.ora, v.min) + ' · ' + v.min + ' min' : '') : '', r = resto.replace(/^ · /, '');
  return o && r ? o + ' · ' + r : o || r;
}
function hm2(ora: string, min: number): string { const [a, b] = ora.split(':').map(Number), t = a * 60 + b + min; return String(Math.floor(t / 60)).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0'); }
function testoAvanzamento(k: string, p: PkPiano): string { return testoAvanzamento0(k, p) + testoCarte(k); }
function testoAvanzamento0(k: string, p: PkPiano): string {
  if (p.origine === 'ai_neuro') {   // v0.55 (BP4): fonte e ancoraggio; ora e durata le mette `sottoVoce` (U-057)
    const v = p.giorni.reduce<VocePiano | undefined>((r, g) => r || g.voci.find(x => x.k === k), undefined);
    const r = v && v.sorgenteRef, lib = r && r.fileId === 'indice' ? fonteUnita(p, r)?.l.nome : '';   // 17/12: piano dall'indice → il libro, pagine stampate
    if (v) return [r && r.pagine.length ? (lib || r.nomeFile || 'fonte') + ' ' + pagTesto(r.pagine[0], r.pagine[r.pagine.length - 1]) : '', r && pdfCambiato(p, r) ? 'da controllare' : '', v.isRipassoFSRS ? 'ancoraggio FSRS' : ''].filter(Boolean).join(' · ');
  }
  const t = Studio.trovaSotto(k);
  if (!t) return p.modo === 'raffinamento' ? 'schede in preparazione' : 'schede da creare';
  const n = Studio.numeri(Studio.schedeDi(t.sub));
  if (p.modo !== 'raffinamento') return n.Pf + '/' + n.P + ' prioritarie · ' + n.pagP.size + ' pag. · ' + n.R + ' raff.';
  const piu = Array.from(n.pagR).filter(x => !n.pagP.has(x)).length;
  const err = Studio.schedeDi(t.sub).filter(s => daRifare(s.id)).length;
  // redesign Piano (14/12): la fase («1 · priorità», «2 · raffina») era ripetuta in ogni riga e la riga veniva tagliata; resta nella nota del piano
  return (err ? 'rifai ' + err + (err === 1 ? ' scheda' : ' schede') : 'rifai le sbagliate') + ' · rileggi ' + n.pagP.size + ' pag. · raffina ' + n.Rf + '/' + n.R + (piu ? ' (+' + piu + ' pag.)' : '');
}
function indicatoreStudio(): HTMLElement | null {
  if (!Studio.pkPiani().length) return null;
  const r = Studio.inRitardo(), attivi = Studio.pianiAttivi();
  // 24/12 (rilievo di D): solo piani con l'esame passato e lavoro rimasto: non si è «in pari». La stessa frase del Piano
  const persi = !r.length && attivi.some(Studio.esamePassato) ? attivi.reduce((n, p) => n + (Studio.esamePassato(p) ? 1 : 0) * p.giorni.reduce((m, g) => m + g.voci.filter(v => !v.speciale && !Studio.stepFatto(v.k, p)).length, 0), 0) : 0;
  const misto = persi && !attivi.every(Studio.esamePassato);   // un piano passato con lavoro rimasto e altri in regola: si parla solo di questi
  const ind = h('button.indicatore' + (r.length ? '.ritardo' : persi && !misto ? '' : '.pari'), { onclick: () => vaiStudio('piano') },
    h('span.pallino-stato'), r.length ? 'In ritardo di ' + r.length + ' step' : misto ? 'In pari con i piani in corso' : persi ? 'Esame passato, ' + persi + ' step non fatti' : 'In pari con il piano');
  // v0.10: ripianificazione in un tocco (solo piano principale) — v0.34: compatta, sulla stessa riga
  // redesign blocco 4: l'elenco degli step in ritardo si apre a richiesta («Quali»)
  const quali = r.length ? h('details.ritardo-quali', null, h('summary', null, 'Quali'), h('p.piccolo', null, r.map(v => Studio.etichetta(v.k)).join(', '))) : null;
  const rip = Ripianifica.fattibile() ? h('button.btn-testo.ripianifica', { onclick: () => apriRipianifica() }, icona('ripeti', 16), 'Ripianifica') : null;
  return rip || quali ? h('div.indicatore-riga', null, ind, quali, rip) : ind;
}

/** Fase C (03/12): il foglio unico «＋ Crea» e gli «Strumenti avanzati» stanno nel chunk crea.js (al primo tocco). */
function conCrea(f: () => void, no?: () => void): void { caricaChunk('crea.js', () => typeof Crea !== 'undefined').then(f, () => { no?.(); avviso('Crea non disponibile: controlla la connessione.'); }); }
function apriCrea(cosa?: CosaCrea): void { conCrea(() => Crea.apri(cosa)); }

// ---------- Vista STUDIO ----------
/** v0.42: primo avvio di un nuovo account: cerca da solo i pacchetti nel Drive. */
function cercaPacchetti(): void {
  if (!Studio.pkStep().length && !VecchieSchede.ci() && Drive.collegato && !(window as any)._pkAuto) {
    (window as any)._pkAuto = true;
    Studio.caricaDaDrive().then(n => { if (n) { avviso('Trovati nel tuo Drive ' + n + ' pacchetti di studio.'); disegna(); } }).catch(() => { /* senza accesso */ });
  }
}
/** Il piano mostrato in Studio: quello scelto, se no il primo in corso. */
function pianoScelto(): PkPiano | null {
  const piano = Studio.pkPiano(); if (!piano) return null;
  const fineP = (p: PkPiano) => p.giorni.length ? p.giorni[p.giorni.length - 1].data : '';
  return Studio.pkPiani().find(p => p.id === UI.studioPiano) || Studio.pianiAttivi().find(p => { const g = p.giorni; return g.length && ymd(oggi()) <= g[g.length - 1].data; })
    || Studio.pianiAttivi().slice().sort((a, b) => fineP(b) < fineP(a) ? -1 : 1)[0] || piano;   // 22/12: finiti tutti, l'ultimo finito (prima il primo)
}
/** Studio › Piano sotto la barra delle viste. */
function corpoPiano(): (HTMLElement | null)[] {
  const scelto = pianoScelto(), piani = Studio.pkPiani();
  // v0.56.2 (U8): senza pacchetto-piano la vista Piano resta raggiungibile, con i due pulsanti del generatore
  if (!scelto) return [vuoto('Nessun piano di studio ancora. Generane uno dalle tue schede o crea un piano intelligente su misura.'), bottoniGeneratore(), avvisoDatiLocali()];
  // Redesign Piano (14/12, direzione confermata): sopra la lista solo il piano (nome o selettore, ⋯ unico delle azioni) e il righello
  // 156 (redesign unslop): su una riga, nome in chiaro e «entro …» in secondo piano; l'emoji del titolo salvato non si mostra
  const tit = scelto.titolo.replace(/^\p{Extended_Pictographic}\uFE0F?\s*/u, ''), ie = tit.lastIndexOf(' entro ');
  const nomeP = [h('span.piano-nome-t', null, ie > 0 ? tit.slice(0, ie) : tit), ie > 0 ? h('span.piano-nome-quando', null, tit.slice(ie + 1)) : null];
  const nuova = studioNuovo(), titoloP = nuova ? tendina('', () => [...piani.map(p => ({ testo: p.titolo, gruppo: 'I tuoi piani', attiva: p.id === scelto.id, azione: () => { UI.studioPiano = p.id; UI.pianoScorso = false; disegna(); } })),
    Studio.pkStep().length ? { testo: 'Corsi a schede', gruppo: 'I tuoi piani', azione: () => vaiStudio('schede') } : null, ...vociPiano(scelto).map(v => v && { ...v, gruppo: /Crea piano/.test(v.testo) ? 'I tuoi piani' : tit })], 'Piano: ' + scelto.titolo + '. Cambia o gestisci')
    : piani.length > 1 ? tendina('', () => piani.map(p => ({ testo: p.titolo, attiva: p.id === scelto.id, azione: () => { UI.studioPiano = p.id; UI.pianoScorso = false; disegna(); } })), 'Cambia piano, ora ' + scelto.titolo)
    : h('h2.piano-nome', null, ...nomeP);
  if (nuova || piani.length > 1) { titoloP.classList.add('chip', 'piano-nome'); titoloP.append(...nomeP.filter(Boolean) as HTMLElement[], icona('giu', 16)); }
  return [h('div.piano-testa', null, titoloP, nuova ? null : menuPiano(scelto)), bottoniGeneratore(scelto), righelloPiano(scelto),
    scelto.nota ? h('div.tenue.piccolo', null, scelto.nota) : null, vistaPiano(scelto)];
}
/** 19/12 (Fase 1 punto 4): Studio ha 3 viste e nessuna seconda fila. Ripassa = flashcard + «Da rifare» (ex Errori);
 *  Piano; Progressi = esami e simulazioni + statistiche + argomenti per materia (ex Schede). Il Syllabus è nella Preparazione. */
function vistaStudio(): HTMLElement {
  if (studioNuovo()) { cercaPacchetti(); return vistaNuova(() => StudioNuovo.studio()); }
  const piano = Studio.pkPiano();
  if (UI.studioSub) { const t = Studio.trovaSotto(UI.studioSub); if (t) return vistaSottostep(t.pk, t.mat, t.sub); UI.studioSub = null; }
  if (UI.studioVista === 'syllabus') UI.studioVista = 'piano';
  const base = vistaStudioBase();
  const viste: [string, 'carte' | 'piano' | 'statistiche'][] = [['Ripassa', 'carte'], ['Piano', 'piano'], ['Progressi', 'statistiche']];
  const vai = (v: typeof UI.studioVista) => { UI.studioVista = v; UI.studioScorri = ''; UI.pianoScorso = false; disegna(); };
  const altro = tendina('Altro ▾', () => [
    { testo: 'I miei quiz', azione: () => CreaQuiz.elenco() },
    { testo: 'Sposta quiz importati', azione: () => conImportaQuiz(() => ImportaQuiz.gestisci()) },
    { testo: 'Centro di creazione (avanzato)', azione: () => conCrea(() => Crea.avanzati()) },
    { testo: '+ Nuovo corso', azione: () => editorCorso() }
  ], 'Altro in Studio');
  altro.classList.add('studio-altro');
  const seg = h('div', null, h('div.segmenti.scorre', { role: 'tablist', 'aria-label': 'Sezioni di Studio' }, viste.map(([t, v]) => h('button' + (v === base ? '.attivo' : ''), { role: 'tab', 'aria-selected': String(v === base), onclick: () => vai(v) }, t)),
    h('div.seg-azioni', null, h('button.cq-studio.crea-btn', { onclick: () => apriCrea(), 'aria-label': 'Crea', title: 'Crea quiz, flashcard o appunti da un piano, un libro o un argomento' }, icona('piu', 16), h('span.seg-testo', null, 'Crea')),   // fase C (03/12): un solo percorso
    altro)));
  cercaPacchetti();
  const pagina = (...corpo: (HTMLElement | null)[]) => {
    const el = h('div.pagina', null, seg, ...corpo), sez = UI.studioScorri;
    if (sez) { UI.studioScorri = ''; requestAnimationFrame(() => el.querySelector('[data-sez="' + sez + '"]')?.scrollIntoView({ block: 'start' })); }
    return el;
  };
  if (base === 'carte') return pagina(widgetRipassa(), vistaCarte(), vistaErrori());   // U-055: in cima la stessa coda di «Ripassa (N)»
  if (base === 'statistiche') return pagina(vistaEsami(), vistaStatistiche());
  if (piano) return pagina(...corpoPiano());
  const vuota = pagina(...corpoPiano()); vuota.classList.add('piano-vuoto');
  return vuota;
}
/** v0.58.6 (U3) → 19/12: l'avviso sui dati locali stava nella vista Schede (primiPassi), ora nello stato vuoto del Piano,
 *  dove arriva chi apre Studio senza dati. Nell'artefatto non c'è: Drive passa dal connettore. */
function avvisoDatiLocali(): HTMLElement | null {
  return Drive.collegato || IN_ARTEFATTO ? null : h('div.primi-passi', null, h('div.tenue.piccolo', null, 'Senza accesso i dati restano solo su questo dispositivo. Collega Drive per il backup.'),
    h('div.bottoni', null, h('button.btn.neutro', { onclick: () => Drive.login() }, 'Collega Google Drive')));
}
/** Redesign 15/12: «pag. 21 / 19 / 24» con la legenda in fondo → «24 pagine» (unione, senza doppioni); la divisione prioritarie/raffinamento resta nel dettaglio dell'argomento. */
const pagine = (n: { pagT: Set<string> }) => n.pagT.size + (n.pagT.size === 1 ? ' pagina' : ' pagine');
function numero(v: string, eti: string): HTMLElement { return h('div.numero', null, h('strong', null, v), h('span', null, eti)); }


function vistaSottostep(pk: PkStep, mat: MateriaS, sub: SottoS): HTMLElement {
  const sch = Studio.schedeDi(sub), n = Studio.numeri(sch), col = coloreMateria(mat.m);
  const blocco = (eti: string, cls: string, k: number, f: number, pag: Set<string>) => h('div.blocco.' + cls, null, h('strong', null, eti), h('span', null, f + '/' + k + ' schede · ' + pag.size + ' pag.'), h('span.tenue.piccolo', null, pag.size ? (mat.libro ? mat.libro + ': ' : '') + pagTesto(Studio.intervalli(pag)) : '—'));
  return h('div.pagina', null,
    h('button.btn-testo.indietro', { onclick: () => { UI.studioSub = null; disegna(); } }, '‹ ' + pk.titolo),
    h('section.card', null, h('h2.sub-titolo', { style: { '--c': col } }, mat.nome + ' ' + sub.n, chipRicordo(sub.k)), h('div.voce-titolo', { style: { whiteSpace: 'normal' } }, sub.titolo),
      h('div.tenue.piccolo', null, sub.posizione), sub.ripasso ? h('div.tenue.piccolo', null, 'Ripasso: ' + sub.ripasso) : null,
      barra(n.Pf, n.P, col),
      h('div.blocchi', null, blocco('PRIORITARIE', 'prior', n.P, n.Pf, n.pagP), blocco('RAFFINAMENTO', 'raff', n.R, n.Rf, n.pagR), blocco('TOTALE', 'tot', n.P + n.R, n.Pf + n.Rf, n.pagT)),
      h('div.tenue.piccolo', null, 'Pagine delle schede fatte: ' + n.pagFatte.size + ' di ' + n.pagT.size), rigaFreddo(sub.k), rigaCarte(sub.k), rigaAppunti(sub.k)),
    h('div.bottoni', null,
      h('button.btn', { onclick: () => Timer.avvia({ m: mat.m, k: sub.k, titolo: mat.nome + ' ' + sub.n + ' · ' + sub.titolo }) }, '▶ Avvia timer di studio'),
      pk.proprio ? h('button.btn.neutro', { onclick: () => editorSottostep(pk, mat, sub) }, 'Modifica') : null),
    pk.proprio && !sub.innesto ? h('button.btn.neutro', { onclick: () => editorSchedaPropria(pk, mat, sub) }, '+ Aggiungi scheda') : null,   // 22/12: in un argomento importato non si salverebbe
    !pk.risorse.libri[mat.m] ? null : (h('button.btn.neutro', { onclick: async (e: Event) => {
      if (serveGoogle()) return;
      const b = e.currentTarget as HTMLButtonElement, ids = new Map<string, string>();
      try {
        for (const p of Array.from(n.pagT).filter(x => /^\d/.test(x))) { const r = await Studio.pdfPagina(pk, mat.m, +p); ids.set(r.id, r.nome); }
        await caricaFontiDrive();
        await FontiStudioDrive.scaricaLibro(ids, b);
        // 17/12 (allineamento del tasto «Prepara per Claude»): nella PWA i libri della Biblioteca passano dallo stesso percorso del tasto
        const libri = IN_ARTEFATTO || !Drive.collegato ? [] : Stato.tutti<LibroRec>('libro').filter(l => !l.deleted && l.pdf.some(p => ids.has(p.id || '') || ids.has(p.drive || '')));
        try {
          if (libri.length) await caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined');
          for (const l of libri) await PreparaTutti.libro(l, s => { b.textContent = s; });
          b.textContent = 'PDF del libro pronti anche offline' + (libri.length ? ' e in Claude' : '') + ' ✓';
          if (libri.length) avviso(b.textContent);   // il tasto può essere ridisegnato (versione salvata nel libro): l'esito resta a vista
        } catch (e) { b.textContent = 'PDF pronti offline; per Claude no: ' + (e instanceof Error ? e.message : e); avviso(b.textContent, 9000); }
      } catch (err) { b.textContent = 'Scarica i PDF del libro'; Drive.avvisa(err, undefined, 'PDF non scaricati. '); }
    } }, 'Scarica i PDF del libro (apertura immediata)')),
    h('label.riga.filtro', null, h('span.riga-eti', null, 'Solo prioritarie'), h('span.interruttore', null, h('input', { type: 'checkbox', checked: UI.soloPrior, onchange: (e: Event) => { UI.soloPrior = (e.target as HTMLInputElement).checked; disegna(); } }), h('span'))),
    sub.microstep.map(mi => {
      const lista = mi.schede.filter(s => !UI.soloPrior || s.tipo === 'P').sort((a, b) => a.k - b.k); if (!lista.length) return null;
      const mn = Studio.numeri(mi.schede);
      return h('section.card', null, h('h2.card-titolo.riga-tra', null, h('span', null, 'Microstep ' + mi.n), h('span.tenue.piccolo', null, (mn.Pf + mn.Rf) + '/' + mi.schede.length + ' · ' + mn.pagT.size + ' pag.')),
        barra(mn.Pf + mn.Rf, mi.schede.length, col),
        lista.map(s => { const p = Studio.prog(s.id), ok = !!(p && p.fatta); return h('div.voce-lista.task' + (ok ? '.fatto' : ''), null,
          h('button.spunta' + (ok ? '.on' : ''), { 'aria-label': ok ? 'Segna da fare' : 'Segna fatta', style: { '--c': col }, onclick: () => Studio.segna(s.id, { fatta: !ok }) }, ok ? segnoSpunta() : ''),
          h('button.voce-corpo', { onclick: () => apriScheda(pk, mat.m, mi.n, s) },
            h('span.voce-titolo', { style: { whiteSpace: 'normal' } }, s.titolo, h('span.tenue', null, ' (' + s.k + '/' + s.n + ')')),
            h('span.voce-sotto', null, h('span.etichetta.' + (s.tipo === 'P' ? 'prior' : 'raff'), null, s.tipo === 'P' ? 'PRIOR.' : 'RAFF.'), s.problemi ? ' problemi ·' : '', ' ', h('span.linguetta', { title: 'Pagine del libro' }, pagTesto(Studio.intervalli(Studio.pagineSet(s.pagine)))),   // R13 A: le pagine come linguetta, come nel quiz
              p && p.punteggio != null ? ' · ' + p.punteggio + '%' : '', p && p.nota ? ' · 📝' : ''))); }));
    }));
}

interface SceltaPiano extends Rec { fuori: string[]; ore?: number }
/** N93 (01/01): un argomento tolto a mano è di nuovo in calendario: un altro dispositivo ha ricalcolato senza la scelta, o non la conosce. Si dice, non si ricalcola da soli; chiuso, tace fino a domani. */
function avvisoTolti(): HTMLElement | null {
  const g = ymd(oggi()), p = localStorage.getItem('imc-tolti') === g ? undefined : Studio.pianiAttivi().find(p => { const v = (p as PkPianoAI).vincoliAI; return v?.fuori && p.giorni.some(x => x.data >= g && x.voci.some(y => y.uid && !y.isRipassoFSRS && (v.oreScelte === 0 || v.fuori!.includes(y.uid)) && !Studio.stepFatto(y.k, p))); });
  return p ? h('div.oggi-modo.avviso-tolti', { role: 'status' }, h('span', null, 'Il piano è stato ricalcolato su un altro dispositivo: ci sono di nuovo argomenti che avevi tolto.'),
    h('button.btn-testo', { onclick: () => PianiAI.adatta(A => A.modifica(p as PkPianoAI, true)) }, 'Scegli tu gli argomenti'), h('button.btn-testo', { onclick: () => { localStorage.setItem('imc-tolti', g); disegna(); } }, 'Chiudi')) : null;
}
/** N93: «N fuori», gli argomenti tolti dai piani; '' = nessuno. Senza, togliere lavoro faceva sembrare più avanti. */
const fuoriPiano = (...l: PkPiano[]): string => { const n = l.flatMap(p => (p as PkPianoAI).unitaFuori || []).length; return n ? n + ' fuori' : ''; };
/** R13 A (Oggi) e redesign Piano (14/12): barra unica «piano + giorni» a righello, un solo disegno per le due schermate.
 *  Celle = gli step del piano raggruppati in al massimo 7, riempite d'evidenziatore per la parte fatta; tacche = i giorni
 *  (al massimo 29, lunga ogni 7); segno = oggi nel tempo del piano. Solo lettura. */
function barraRighello(p: PkPiano): HTMLElement | null {
  const date = p.giorni.map(g => g.data).filter(Boolean).sort(); if (!date.length) return null;
  const passi = p.giorni.flatMap(g => g.voci.filter(v => !v.speciale)); if (!passi.length) return null;
  const n = Math.min(7, passi.length), fatti = passi.map(v => Studio.stepFatto(v.k, p));
  const celle = Array.from({ length: n }, (_, i) => { const a = Math.floor(i * passi.length / n), b = Math.floor((i + 1) * passi.length / n);
    const f = fatti.slice(a, b); return f.filter(Boolean).length / Math.max(1, f.length); });
  const t0 = new Date(date[0]).getTime(), t1 = new Date(date[date.length - 1]).getTime(), gg = Math.round((t1 - t0) / 864e5) + 1;
  const fr = Math.max(0, Math.min(1, (oggi().getTime() - t0) / Math.max(1, t1 - t0)));
  const tacche = Math.min(29, gg), tot = fatti.filter(Boolean).length;
  return h('div.righello', { role: 'img', 'aria-label': 'Piano «' + (p.titolo || 'di studio') + '»: ' + tot + ' step fatti su ' + [passi.length, fuoriPiano(p)].filter(Boolean).join(' · ') + '; oggi al ' + Math.round(fr * 100) + '% del tempo del piano' },
    h('div.righello-passi', null, ...celle.map(c => h('i', { style: { '--p': c.toFixed(3) } }))),
    h('div.righello-tacche', null, ...Array.from({ length: tacche }, (_, i) => h(i % 7 === 0 ? 's.lunga' : 's'))),
    h('span.righello-oggi', { style: { '--oggi': (fr * 100).toFixed(1) + '%' } }));
}
/** Redesign Piano (14/12): il momento della schermata. Sopra il giorno del piano, al centro la barra di Oggi (barraRighello),
 *  sotto il ritardo detto a parole con «Quali» e «Ripianifica». Prende il posto della pillola del ritardo e di «g. n/N». */
function righelloPiano(p: PkPiano): HTMLElement {
  const oggiK = ymd(oggi()), giorni = new Map<string, { n: number; f: number }>(), tardi: VocePiano[] = [];
  for (const g of p.giorni) {
    if (!giorni.has(g.data)) giorni.set(g.data, { n: 0, f: 0 });
    for (const v of g.voci) {
      if (v.speciale) continue;
      const d = Studio.dataVoce(v, g, p.id), x = giorni.get(d) || { n: 0, f: 0 }, f = Studio.stepFatto(v.k, p);
      x.n++; if (f) x.f++; giorni.set(d, x);
      if (!f && d < oggiK) tardi.push(v);
    }
  }
  const date = Array.from(giorni.keys()).sort(), N = date.length, i = date.filter(d => d <= oggiK).length;
  const breve = (d: string) => fmt(daYmd(d), { day: 'numeric', month: 'short' });
  const dove = !N ? 'Piano senza giorni' : oggiK < date[0] ? 'Inizia il ' + breve(date[0]) : oggiK > date[N - 1] ? 'Finito il ' + breve(date[N - 1]) : 'Giorno ' + i + ' di ' + N;
  const dato = Studio.esamePassato(p), stato = dato ? 'Esame passato' + (tardi.length ? ', ' + tardi.length + ' step non fatti' : '') : tardi.length ? 'In ritardo di ' + tardi.length + ' step' : oggiK < (date[0] || '') ? 'Non ancora iniziato' : 'In pari con il piano';
  const principale = p.id === (Studio.pkPiano() || { id: '' }).id;
  const rip = !dato && tardi.length && Ripianifica.fattibile(oggiK, p) ? h('button.btn-testo.ripianifica', { type: 'button', onclick: () => apriRipianifica(principale ? undefined : p) }, icona('ripeti', 16), 'Ripianifica') : null;
  return h('section.piano-righello', { 'aria-label': 'Andamento del piano' },
    h('div.righello-testa', null, h('strong', null, dove), N ? h('span.tenue', null, breve(date[0]) + ' → ' + breve(date[N - 1])) : null),
    barraRighello(p),
    h('div.righello-stato', null, h('span.' + (dato ? 'tenue' : tardi.length ? 'in-ritardo' : 'in-pari'), null, stato), h('span.tenue', null, fuoriPiano(p)),
      tardi.length ? h('details.ritardo-quali', null, h('summary', null, 'Quali'), h('p.piccolo', null, tardi.map(v => Studio.etichetta(v.k)).join(', '))) : null, rip),
    !dato && PianiAI.eAI(p) ? h('button.btn' + (tardi.length && giorniA(p.vincoliAI.dataTarget) < 15 ? '' : '.neutro'), { type: 'button', onclick: () => PianiAI.adatta(A => A.modifica(p, true)) }, 'Scegli tu gli argomenti') : null);
}
/** Pagine del libro dello step per la linguetta della riga (firma «p. 42»): i primi due blocchi di pagine consecutive,
 *  «…» se ce ne sono altri (la prima e l'ultima pagina da sole dicevano «pp. 47–282» per pagine sparse). */
function pagineStep(k: string): string {
  const t = Studio.trovaSotto(k); if (!t) return '';
  const pag = new Set(Array.from(Studio.numeri(Studio.schedeDi(t.sub)).pagT).filter(x => /^\d/.test(x)));
  const b = pag.size ? Studio.intervalli(pag).split(', ') : [];
  return b.length ? pagTesto(b.slice(0, 2).join(', ')) + (b.length > 2 ? ' …' : '') : '';
}

function vistaPiano(piano: PkPiano): HTMLElement {
  const oggiK = ymd(oggi()), lista = h('div.agenda.piano-lista');
  // raggruppo per data effettiva (tenendo conto degli spostamenti)
  const perData = new Map<string, { v: VocePiano; g: GiornoPiano }[]>();
  for (const g of piano.giorni) { if (!perData.has(g.data)) perData.set(g.data, []); for (const v of g.voci) { const d = Studio.dataVoce(v, g, piano.id); if (!perData.has(d)) perData.set(d, []); perData.get(d)!.push({ v: Studio.conOra(v, piano.id), g }); } }
  const date = Array.from(perData.keys()).sort();
  // Redesign Piano (14/12, scelta dell'utente): i giorni passati stanno in una riga che si apre; la lista parte da oggi.
  // Se il piano è tutto passato restano aperti (non c'è un «da oggi»).
  const passate = date.some(d => d >= oggiK) ? date.filter(d => d < oggiK) : [];
  let nonFatti = 0;
  const giorno = (d: string): HTMLElement => {
    const g = daYmd(d), voci = perData.get(d)!;
    return h('div.agenda-giorno' + (d === oggiK ? '.oggi' : ''), { id: d === oggiK ? 'piano-oggi' : null, 'data-data': d },
      h('div.agenda-data', null, h('span.agenda-num', null, String(g.getDate())), h('span.agenda-sett', null, d === oggiK ? 'oggi' : fmt(g, { weekday: 'short' })), g.getDate() === 1 || d === date[0] || d === date[passate.length] ? h('span.agenda-mese', null, fmt(g, { month: 'short' })) : null),
      h('div.agenda-voci', null,
        voci.map(({ v, g: go }) => {
          const fatto = !v.speciale && Studio.stepFatto(v.k, piano), t = Studio.trovaSotto(v.k), tardi = !v.speciale && !fatto && d < oggiK && !Studio.esamePassato(piano);
          if (tardi) nonFatti++;
          const menu = v.speciale ? null : MenuLungo.tendinaVoce(v, piano, go);   // U-056: le azioni nel ⋯, come il tocco prolungato
          const sim = voceAvviabile(v);   // U-056 allineamento: simulazioni, verifiche e revisioni si avviano al tocco, come in Oggi
          const pag = v.speciale ? '' : pagineStep(v.k), nu = !v.speciale && v.uid && studioNuovo() && typeof StudioNuovo !== 'undefined' ? StudioNuovo.voce(v as VocePianoAI, piano as PkPianoAI, go) : null;   // «Studio unico»: pallini e foglio della voce
          return h('div.voce-lista.task' + (fatto ? '.fatto' : '') + (nu?.scelta ? '.scelta' : ''), null,
            v.speciale ? h('span.barra', { style: { background: 'var(--tenue)' } })
              : h('button.spunta' + (fatto ? '.on' : ''), { style: { '--c': coloreChiave(v.k) }, 'aria-label': t ? 'Apri lo step' : fatto ? 'Segna da fare' : 'Segna fatto', onclick: () => { if (t) { UI.studioSub = v.k; disegna(); } else Studio.segnaStepAMano(v.k, piano, !fatto); } }, fatto ? segnoSpunta() : ''),
            lungo(h('button.voce-corpo', { onclick: () => { if (sim) avviaProva(piano, v); else if (DIP.test(v.k)) carteDelGiorno(piano.id, go); else if (t) { UI.studioSub = v.k; disegna(); } else if (nu) nu.apri(); else menu?.click(); } },
              h('span.voce-titolo', null, nu ? nu.tit : Studio.nomeVoce(v)),
              // redesign: l'urgenza in testa, a parole (prima «in ritardo» stava in fondo e la riga lo tagliava); le pagine in linguetta
              h('span.voce-sotto', null, tardi ? h('span.in-ritardo', null, 'In ritardo') : null, tardi ? ' · ' : '', [nu?.liv, sottoVoce(v, v.speciale ? (v.d || '') + (/^G2-/.test(v.k) ? testoCarte(v.k.slice(3)) : '') : testoAvanzamento(v.k, piano))].filter(Boolean).join(' · '),
                !v.speciale && v.metodi?.length ? ' · ' + v.d : '', go.data !== d ? ' · spostato dal ' + fmt(daYmd(go.data), { day: 'numeric', month: 'short' }) : '', sim ? ' · ▶ tocca per iniziare' : ''),
              pag ? h('span.voce-pagine', null, h('span.linguetta', { title: 'Pagine del libro' }, pag)) : null),
              () => sim ? MenuLungo.esame() : MenuLungo.voce(v, piano, go), v.t),
            nu ? nu.segno : menu);
        }),
        !voci.length ? h('div.tenue.piccolo', { style: { padding: '8px 0' } }, 'Step spostati altrove.') : null,
        (() => { const gp = piano.giorni.find(x => x.data === d); return gp && gp.nota ? h('div.tenue.piccolo', { style: { padding: '4px 0' } }, gp.nota) : null; })()));
  };
  if (passate.length) {
    const corpi = passate.map(giorno), da = fmt(daYmd(passate[0]), { day: 'numeric', month: 'short' }), a = fmt(daYmd(passate[passate.length - 1]), { day: 'numeric', month: 'short' });
    lista.appendChild(h('details.piano-passati', null,
      // 156: il numero degli step in ritardo sta solo nel righello («In ritardo di N step · Quali»); qui niente doppione
      h('summary', null, h('span', null, (passate.length === 1 ? da : da + ' – ' + a) + ' · ' + (nonFatti ? 'da recuperare' : 'tutto fatto'))),
      h('div.agenda.piano-lista', null, corpi)));
  }
  for (const d of date.slice(passate.length)) lista.appendChild(giorno(d));
  // con i giorni passati chiusi la lista parte da oggi: si scorre solo se oggi resta sotto lo schermo, così il righello resta in vista
  setTimeout(() => { const el = document.getElementById('piano-oggi'); if (el && !UI.pianoScorso) { UI.pianoScorso = true; if (!passate.length || el.getBoundingClientRect().top > innerHeight - 160) el.scrollIntoView({ block: 'start' }); } }, 30);
  return lista;
}

// ---------- Copertura del syllabus ----------

function mat0(pk: PkStep, m: string): MateriaS { return pk.materie.find(x => x.m === m) || { m, nome: nomeMateria(m), libro: '', sottostep: [] }; }
