// ============================================================
// 07-pianificatore.ts — v0.55 (BP4) Pianificatore Neuro-Algoritmico Ibrido + v0.56 (BP5) 5 livelli di intensità,
// questionario biopsicologico 6+3 e Burnout Circuit Breaker (deload_48h).
// Modulo PURO: niente DOM né rete al caricamento. Google Calendar, IA, Drive e IndexedDB arrivano come
// dipendenze iniettate (così la suite 07-SUITE-… lo carica in una vm, come Neuro). Interfaccia: 07-pianiai.ts.
// Invarianti:
//  - opt-in puro: un piano nasce solo dal pulsante «✨ Crea Piano Intelligente»; è un PkPiano isolato
//    (id 'ai-…', origine 'ai_neuro', proprio) e gli altri piani/pacchetti non vengono mai toccati;
//  - mappatura in MappaPiano (piano-mappa.js): l'indice è la mappa, l'AI annota a blocchi ≤8000 caratteri, ≤3 chiamate; se manca o fallisce
//    si usa l'indice locale (TOC) a 0 token;
//  - Google Calendar: si legge solo `primary`; gli eventi dello specchio non contano come occupato (anti-loop);
//  - ipercorrezioni lette sia da statq.neuro (tag/ultimoCaso/daConsolidare + confidenceLog) sia dai campi legacy.
// ============================================================

type LivelloPartenzaAI = 'da_zero' | 'ripasso' | 'raffinamento';
type StatoFattibilita = 'ottimale' | 'serrato' | 'critico';
interface FinestraSettimanale { giornoSettimana: number; oraInizio: string; oraFine: string; }
interface VincoliPianoAI {
  materiaCodice: string; archetipo: string; sorgentiDriveIds: string[]; dataTarget: string;
  livelloPartenza: LivelloPartenzaAI; livelloObiettivo: 1 | 2 | 3 | 4; finestreSettimanali: FinestraSettimanale[]; maxOreGiorno: number;
  /** v0.56 (BP5, facoltativi): intensità 1–5 e profilo biopsicologico. Assenti = comportamento BP4 invariato. */
  livelloIntensita?: IntensitaPiano; profiloBio?: ProfiloBiopsicologico;
  /** blocco 6: giorni della settimana finale (calendario, D−N…D−1): 7 predefinito, 3 = emergenza solo su conferma, 0 = nessuna. */
  giorniFinale?: number;
  /** R43: giorni prima dell'esame senza lezioni nuove, se meno di `giorniFinale`. Lo decide «Ricalcola» ogni volta. */
  nuovi?: number;
  /** A2: livelli dell'indice da usare come unità (1 = capitoli, 2 = paragrafi, 3 = sottoparagrafi); assente = tutte le foglie. */
  profonditaIndice?: 1 | 2 | 3;
  /** A3: programma d'esame o syllabus in qualsiasi forma (testo libero, ≤ 20.000 caratteri): taglia le unità fuori programma. */
  programma?: string;
  /** U-186 (08/12): limite serale scelto dall'utente sotto «Alle» ('HH:MM', 21:30–24:00). Assente = 21:30 come prima. */
  limiteSera?: string;
  /** 14/12: intensità 4 «Personalizzata» (AdattaPiano.configPer): le ore al giorno (maxOreGiorno, 0,5–14) le sceglie l'utente e non si
   *  tagliano mai; livelloIntensita resta il livello più vicino per ore (parametri). I guard-rail avvisano senza abbassare. Assente = 1–3. */
  personalizzata?: boolean;
  /** 156: gradino della scala scelto dall'utente (1 = tutto, 7 = compressione) e tagli che ne derivano (`scala`); assente = 1. */
  gradino?: number; taglio?: TaglioPiano;
  /** 23/12 («Ricalcola»): i gradini tagliano dentro le ore scritte, senza allargare la giornata; `giornata` = le ore sono di tutti i piani attivi insieme. */
  oreFisse?: boolean; giornata?: boolean;
  /** 25/12: piano nato dall'indice di un libro della Biblioteca: id del libro, poi dei suoi PDF (fonteUnita). */
  libro?: string[];
  /** 25/12: ultima volta che le pagine sono state controllate in «Libro e pagine». */
  viste?: number;
  /** Piani-equità (18/12): wizard a più materie, parte (0–1) dei minuti liberi del giorno che spetta a questa materia, in proporzione alle
   *  ore che le servono, e i pid dei piani creati insieme (lei compresa). I minuti liberi si contano senza le sessioni del gruppo, così
   *  l'ordine di creazione non conta. Prima, dal gradino 3, ogni materia aveva tutta la giornata e la prima prendeva quasi tutto. */
  quota?: number; gruppo?: string[];
  /** Voce 4b (20/12): logica dei materiali. argomento = un argomento alla volta (etichette AI), corso = ordine dell'indice (senza AI),
   *  prereq = prima i prerequisiti, misto = argomenti diversi alternati nello stesso capitolo. Assente = corso (piani esistenti invariati). */
  logica?: 'argomento' | 'corso' | 'prereq' | 'misto';
  /** N93 (31/12): gli argomenti (uid) tolti a mano dall'utente. Restano in `unitaFuori`; [] = ha scelto di tenerli tutti. Assente = mai scelto. */
  fuori?: string[];
  /** N93: ore scelte per la materia di questo piano, fino all'esame. Alla riapertura si riportano alle ore rimaste. */
  oreScelte?: number;
}
/** 156 (17/12): tagli della scala, cumulativi. strumenti = via il livello 2 (mappe, flashcard) e le pause con flashcard/Cornell, restano
 *  lezione e quiz; finestraIntera = la giornata del profilo; ripassi = quanti per unità; soloImportanti = G6; comprimi = G7. */
interface TaglioPiano { strumenti?: boolean; finestraIntera?: boolean; ripassi?: 0 | 1 | 4; soloImportanti?: boolean; comprimi?: boolean; }
/** 156: un gradino della scala: ore necessarie, disponibili, stato e cosa toglie; G6 le unità fuori, G7 quelle compresse. */
interface GradinoScala { g: number; nome: string; ore: number; disponibili: number; stato: StatoFattibilita; tolto: string; fuori?: string[]; compresse?: string[]; }
interface ScalaPiano { gradini: GradinoScala[]; primo: number; }
/** A3: esito dell'abbinamento programma → indice. */
/** 157: voce del foglio d'esame → pagina del PDF (da 1) e riga del libro che la prova; 'verificata' = confermata da Claude (fase 3). */
interface VoceProgramma { voce: string; sezione?: number; unita: string[]; pagina?: number; citazione?: string; stato: 'verificata' | 'trovata' | 'assente'; }
interface EsitoProgramma { applicato: boolean; argomenti: number; tenute: string[]; escluse: string[]; nonTrovati: string[]; motivo?: string; voci?: VoceProgramma[]; }
// ---------- v0.56 (BP5): 5 livelli di intensità, profilo di studio (D19: rMEQ, sonno, pausa), Burnout Circuit Breaker ----------
type IntensitaPiano = 1 | 2 | 3;
interface ConfigLivelloIntensita {
  livello: IntensitaPiano; nome: string; oreRealiMin: number; oreRealiMax: number;
  capSforzoAnaliticoMin: number; ritenzioneTargetFSRS: number; itemPerMicroQuiz: number; maxCardAutogenerateGiorno: number;
  abilitaCornellAuto: boolean; abilitaTrabocchetti: boolean; abilitaMiniCasiCatena: boolean;
  pauseWakefulRestMin: number; moltiplicatoreResaEquivalente: number;
}
interface BancaMicroQuiz<T extends { id: string }> { microstep: string; domande: T[]; }
interface SessioneMicroQuiz<T extends { id: string }> { microstep: string; richieste: number; disponibili: number; domande: T[]; }
/** D19 (06/12): solo ciò che ha prove e cambia il piano. Cronotipo dall'rMEQ (5 punteggi; incompleto → intermedio),
 *  sonno (< 6 h → piano leggero), pausa preferita (lunghezza dei blocchi e della pausa). Età, canale e reazione agli errori tolti. */
interface ProfiloBiopsicologico {
  cronotipo: 'mattutino' | 'intermedio' | 'serotino';
  rmeq?: (number | null)[];
  oreSonnoMedie: '<6' | '6-7' | '7-9' | '>9';
  bloccoMin: 30 | 45 | 60;
}
interface GuardRailBio { livello: IntensitaPiano; richiesto: IntensitaPiano; avvisi: string[]; bloccoMin: number; pausaMin: number; }
interface StatoDeload { attivo: boolean; da: string; fino: string; livelloTarget: IntensitaPiano; livelloRidotto: IntensitaPiano; motivo: string; }
interface EsitoFatica { trigger: boolean; condA: boolean; condB: boolean; tasso2g: number; mediaStorica: number; risposte2g: number; iper48: number; iperPrima: number; }
interface SorgenteRef { fileId: string; nomeFile: string; pagine: number[]; chunkIds?: string[]; }
/** 18/12 (scheda 2026-12-18-lezioni-richiamo-attivo, strada A): ogni lezione L1 pura da almeno `da` minuti chiude con `min` minuti di
 *  richiamo libero, presi dai suoi minuti (totale del piano invariato). Recupero attivo [A]; durata estrapolata [?]. */
const RICHIAMO_LEZIONE = { min: 4, da: 20 };
const richiamoLezione = (v: VocePianoAI): boolean => v.livelloCognitivo === 1 && !v.isRipassoFSRS && (v.livelloFino || 1) <= 1 && (v.min || 0) >= RICHIAMO_LEZIONE.da;
interface UnitaAI { uid: string; titolo: string; prereq: string[]; densita: number; minutiBase: number; fileId?: string; nomeFile?: string; pagine?: [number, number]; concettiChiave: string[]; priorita?: boolean;
  /** 157 allineamento 4: pagine dove il libro spiega le voci del programma (verificate o trovate), dentro `pagine`. */
  richieste?: number[];
  /** A2: esempi svolti, esercizi o casi applicativi stimati (titolo dell'unità e annotazione AI); pesano sulla quantità di quiz. */
  applicazioni?: number;
  /** A3 (facoltativi): numero della voce d'indice e titoli dei capitoli che la contengono. */
  num?: string; sezione?: string;
  /** 156 G7: fattori di compressione dei minuti della lezione (L1) e dei livelli di quiz (L3–L4); assenti = 1. */
  zL1?: number; zQ?: number;
  /** Voce 4b: etichette dell'annotazione AI, salvate e mai rigenerate: argomento (nome dalla legenda) e prerequisiti veri (uid). */
  arg?: string; dip?: string[]; }
/** Intervallo occupato in ora locale: 'YYYY-MM-DDTHH:MM'. */
/** pid: sessione di un piano AI (altriAI), per riconoscere i piani dello stesso gruppo (quota). */
interface IntervalloOcc { inizio: string; fine: string; pid?: string; }
interface EventoGCal {
  id?: string; summary?: string; status?: string; transparency?: string; description?: string;
  start?: { dateTime?: string; date?: string }; end?: { dateTime?: string; date?: string };
  organizer?: { email?: string }; extendedProperties?: { private?: Record<string, string> };
}
interface SegnaliIper { illusioni: number; lucky: number; tassoErrore: number; risposte: number; attiva: boolean; topErrori: string[]; }
/** U-186: `piu_minuti` porta i valori nuovi già calcolati sulla capacità vera (ore al giorno e/o finestre); `sera` il limite serale. */
interface RimedioAI { tipo: 'sopravvivenza' | 'piu_minuti' | 'sposta_data' | 'finale_breve' | 'sera'; testo: string; livelloObiettivo?: 1 | 2 | 3 | 4; minutiExtra?: number; nuovaData?: string; giorniFinale?: number;
  maxOreGiorno?: number; finestre?: FinestraSettimanale[]; limiteSera?: string; }
interface GiornoCapacita { data: string; finestre: [number, number][]; minuti: number; leggero: boolean; /** 23/12: minuti degli altri piani della giornata non ancora in calendario: serve posto anche a loro (pause della «Personalizzata»). */ poi?: number; }
interface FattibilitaAI {
  stato: StatoFattibilita; rapporto: number; oreNecessarie: number; oreDisponibili: number; bufferPct: number;
  extraIper: boolean; giorni: GiornoCapacita[]; rimedi: RimedioAI[];
  /** U-186: fine delle finestre oltre il limite serale ('HH:MM'): quella parte non conta. Assente = nessun taglio. */
  taglioSera?: string;
}
/** pagine = prime pagine del PDF (da 1); coda = ultime pagine, la prima è la pagina codaDa (indice in fondo). */
interface FonteTesto { fileId: string; nome: string; pagine: string[]; numPagine?: number; coda?: string[]; codaDa?: number; ocr?: boolean; etichette?: Array<string | null> | null; /** 04/12: fonte sintetica dall'indice della Biblioteca. */ bib?: { voci: number; scarto?: number }; }
interface VocePianoAI extends VocePiano {
  ora?: string; min?: number; uid?: string; livelloCognitivo?: 1 | 2 | 3 | 4; /** 157 fase 4: ultimo livello della sessione (unità brevi: L1–L4 insieme). */ livelloFino?: number; sorgenteRef?: SorgenteRef; isRipassoFSRS?: boolean; isBuffer?: boolean;
  /** 24/12: sessione di più livelli nata con «Senza mappe e carte»: L2 non è fatta. */
  senza2?: true;
  /** 24/12: unico ripasso di un argomento con le carte tutte oltre l'esame: le sue carte tornano anche negli ultimi 3 giorni (Ripassi.finali, 07-memoria.ts). */
  unico?: true;
  /** v0.56: attività di offloading multi-modale / segnaposto del de-load. */
  isOffloading?: boolean; isDeload?: boolean;
  /** 22/12: dopo un «Ricalcola», misura della parte prima di togliere il lavoro già fatto e numero di parti del livello (AdattaPiano.stato). */
  intero?: [number, number, number?];
  /** 23/12: riconosciuta da «Ricalcola» (ora dell'ultimo lavoro svolto, in ms) perché lezione, quiz o carte erano già svolti. Non è una spunta; vale finché non la si
   *  segna «da fare» dopo, anche se il quiz viene eliminato: lo studio c'è stato. */
  mat?: number;
}
/** 23/12: un livello di un'unità nel piano com'è (AdattaPiano.stato): minuti totali e delle parti iniziate (fatto), ultimo livello della sessione (f), minuti
 *  delle parti finite (fin) e parti ancora da fare (v). */
/** Lavoro svolto in un materiale dell'unità `u` («piano~uid»): quando (ms) ogni parte vista, risposta o carta vista, su `tot`; prima scadenza FSRS. */
interface Svolto { t: string; u: string; tt: number[]; tot: number; due?: string; /** quota di carte viste, sotto-mazzi compresi */ q?: number; ok?: number }
interface LivelloSvolto { tot: number; fatto: number; data: string; m?: number; f?: number; s?: true; /** le voci finite */ d?: VocePianoAI[]; fin: number; v: VocePianoAI[] }
interface GiornoPianoAI extends GiornoPiano { voci: VocePianoAI[]; }
interface PkPianoAI extends PkPiano {
  formato: 'pacchetto-studio'; origine: 'ai_neuro'; proprio: true; vincoliAI: VincoliPianoAI; statoFattibilita: StatoFattibilita;
  giorni: GiornoPianoAI[]; capienza: number; unita: UnitaAI[]; fonteMappa: 'ai' | 'toc'; iper?: boolean;
  /** v0.56 (BP5, facoltativi): livello effettivo dopo i guard-rail, avvisi, de-load 48 h. */
  livelloIntensita?: IntensitaPiano; avvisiBio?: string[]; deload?: StatoDeload;
  /** Blocco 7 (facoltativo): avvisi di Copertura (doppioni, argomenti mancanti, ripetizioni) calcolati alla creazione, 0 token. */
  avvisiCopertura?: string[];
  /** 03/12 (facoltativi): numero di ricalcoli (rinnova le chiavi delle parti) e ritmo misurato dal timer (reali ÷ previsti). */
  rev?: number; ritmo?: number; /** ora dell'ultimo «Ricalcola» (dal 24/12) */ ric?: number;
  /** A3 (facoltativo): esito del programma d'esame (unità escluse, argomenti senza voce nell'indice). */
  programma?: EsitoProgramma;
  /** 156: gradino della scala con cui è nato il piano (cosa toglie, unità fuori in G6, compresse in G7) e le unità rimaste fuori. */
  gradino?: { g: number; tolto: string; fuori?: string[]; compresse?: string[] }; unitaFuori?: UnitaAI[];
  /** 23/12: uid con la lezione (o una sua parte) che non entra in calendario. */
  lezioniFuori?: string[];
  /** 23/12: pausa più corta usata nei giorni pieni della «Personalizzata» (minuti), se sotto quella normale. */
  pausa?: number;
}
interface DipPianificatore {
  oggi: string;
  /** B1: ora attuale 'HH:MM': oggi si pianifica solo dopo quest'ora. */
  adesso?: string;
  /** Occupato: eventi dell'app (occupatoDaApp, U-019) + Google Calendar `primary` se consentito (occupatoDaEventi). */
  occupato?: (da: string, a: string) => Promise<IntervalloOcc[]>;
  /** Minuti già impegnati da altri piani in quel giorno. */
  minutiAltriPiani?: (data: string) => number;
  statq?: () => any[];
  /** v0.57 (A16): unica fonte di ritenzione = Ripassi.ritenzione (il minimo è quello del livello d'intensità). */
  ritenzione?: (minimo: number, esame?: string) => number;
  /** v0.57 (A16): curva FSRS di Ripassi (giorni per stabilità s e ritenzione r). */
  intervallo?: (s: number, r: number) => number;
  leggiFonte?: (fileId: string) => Promise<FonteTesto | null>;
  /** 157: testo delle pagine di un PDF (modo 'struttura', pagina 1 = indice 0) per cercarci le voci del programma; null = non disponibile. */
  testoPagine?: (fileId: string) => Promise<string[] | null>;
  /** Router AI (catena «genera»): riceve i messaggi e { maxOut: 1800 }; restituisce testo o JSON. Assente = 0 token. */
  ia?: (msgs: { role: string; content: string }[], o: { maxOut: number; archetipo?: string }) => Promise<any>;
  /** Unità già note (Ricalcola da oggi): niente estrazione né AI. */
  unita?: UnitaAI[];
  testoIndice?: string;
  pid?: string;
  titolo?: string;
  /** Ricalcolo: lavoro già fatto per «uid~Ll» (quota 0–1 dei minuti) e ripassi «uid~Rn» fatti; rev rinnova le chiavi delle parti. */
  fatti?: Record<string, { data: string; quota: number }>;
  rev?: number;
  /** 156 (più materie): solo la stima (fattibilità e scala), senza mappa AI né piano: serve a dividere le ore tra le materie. */
  soloStima?: boolean;
}

/** 157 allineamento 4: pagine su cui lavorano lezione e quiz: quelle richieste dal programma più la successiva; senza, tutta l'unità. */
function pagineStudio(u: UnitaAI): [number, number] | undefined {
  const p = u.pagine, r = u.richieste;
  return !p ? undefined : r && r.length ? [r[0], Math.min(r[r.length - 1] + 1, p[1])] : [p[0], p[1]];
}
const PianificatoreBase = (() => {
  const LIMITE_SERA = 21 * 60 + 30;

  // ---------- date e ore (UTC: niente sorprese con l'ora legale) ----------
  const d0 = (s: string) => { const [a, m, g] = s.slice(0, 10).split('-').map(Number); return new Date(Date.UTC(a, m - 1, g)); };
  const ymdU = (d: Date) => d.toISOString().slice(0, 10);
  // 24/12: il calendario rifà gli stessi conti di date migliaia di volte (200 argomenti: metà del tempo del ricalcolo). Risultato tenuto in memoria
  const memo = <B extends string | number, T>(f: (a: string, b: B) => T) => { const m = new Map<string, T>(); return (a: string, b: B): T => { const k = a + b; let x = m.get(k); if (x === undefined) { if (m.size > 2e4) m.clear(); m.set(k, x = f(a, b)); } return x; }; };
  const piu = memo((s: string, n: number) => { const d = d0(s); d.setUTCDate(d.getUTCDate() + n); return ymdU(d); });
  const diff = memo((a: string, b: string) => Math.round((d0(b).getTime() - d0(a).getTime()) / 864e5));
  const minDi = (hhmm: string) => { const m = /^(\d{1,2}):(\d{2})/.exec(String(hhmm || '')); return m ? Math.min(24 * 60, +m[1] * 60 + +m[2]) : 0; };
  const hhmm = (m: number) => String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
  const clamp = (x: number, a: number, b: number) => Math.max(a, Math.min(b, x));
  const arr1 = (x: number) => Math.round(x * 100) / 100;
  /** U-186: limite serale del piano in minuti (21:30 se non scelto, mai oltre le 24:00). */
  const limite = (v: VincoliPianoAI) => clamp(v.limiteSera ? minDi(v.limiteSera) : LIMITE_SERA, LIMITE_SERA, 24 * 60);

  // ---------- Stadio 1a: ipercorrezioni (neuro + legacy) ----------
  /** Legge i segnali di ipercorrezione da record statq: tag/ultimoCaso/daConsolidare di `neuro` (BP3), confidenceLog
   *  (certo+sbagliata, incerto+giusta) e i campi legacy (`iper`, `illusioni`, `ipercorrezioni`, `lucky`). */
  /** v0.58 (Q4): materia di un record statq. I quiz creati in app (sk «qc-…») portano la materia in `materiaQ`
   *  (la aggiunge PianiAI dal record qcreato); gli altri usano il prefisso della scheda `<materia>-<microstep>-<k>`. */
  const materiaSk = (s: { sk?: unknown; materiaQ?: unknown } | null | undefined): string => s && s.materiaQ ? String(s.materiaQ) : String((s && s.sk) || '').split('-')[0].split('~')[0];

  // ---------- Stadio 1b: occupato da Google Calendar (anti-loop) ----------
  /** Eventi di `primary` → intervalli occupati. Esclusi: annullati, «libero» (transparent), e tutto ciò che viene
   *  dallo specchio dell'app (organizer = calendario specchio, proprietà privata imc, firma nella descrizione). */
  function occupatoDaEventi(eventi: EventoGCal[], mirrorId?: string): IntervalloOcc[] {
    const out: IntervalloOcc[] = [];
    for (const e of eventi || []) {
      if (!e || e.status === 'cancelled' || e.transparency === 'transparent') continue;
      if (mirrorId && e.organizer && e.organizer.email === mirrorId) continue;
      if (e.extendedProperties && e.extendedProperties.private && (e.extendedProperties.private.imc || e.extendedProperties.private.imcPiano)) continue;
      if (/\(da Il mio calendario\)|promemoria da Il mio calendario/.test(e.description || '')) continue;
      const s = e.start || {}, f = e.end || {};
      if (s.dateTime && f.dateTime) out.push({ inizio: s.dateTime.slice(0, 16), fine: f.dateTime.slice(0, 16) });
      else if (s.date) { const fine = f.date || piu(s.date, 1); for (let d = s.date; d < fine; d = piu(d, 1)) out.push({ inizio: d + 'T00:00', fine: d + 'T24:00' }); }
    }
    return out;
  }

  /** U-019 (08/12): occorrenze degli eventi DELL'APP → intervalli occupati (ora locale). Prima il piano AI vedeva solo `primary`
   *  (e solo con il consenso): metteva le sessioni sopra lezioni e turni scritti nell'app. Gli eventi «tutto il giorno» non
   *  occupano ore, come in Google Calendar, dove nascono «disponibile» (compleanni, scadenze, ferie si spostano a mano). */
  function occupatoDaApp(occ: Array<{ inizio: Date; fine: Date; ev: { tuttoIlGiorno?: boolean } }>): IntervalloOcc[] {
    const loc = (d: Date) => new Date(+d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16);   // ora locale
    return occ.filter(o => !o.ev.tuttoIlGiorno).map(o => ({ inizio: loc(o.inizio), fine: loc(o.fine) }));
  }

  /** Finestre libere del giorno: finestre settimanali ∩ (non occupato), tetto = limite serale (21:30 se non scelto, U-186). */
  function finestreLibere(v: VincoliPianoAI, data: string, occ: IntervalloOcc[]): [number, number][] {
    const gs = d0(data).getUTCDay();
    let lib: [number, number][] = (v.finestreSettimanali || []).filter(f => f && +f.giornoSettimana === gs)
      .map(f => [minDi(f.oraInizio), Math.min(minDi(f.oraFine), limite(v))] as [number, number]).filter(x => x[1] - x[0] >= 15).sort((a, b) => a[0] - b[0]);
    for (const o of occ || []) {
      const di = o.inizio.slice(0, 10), df = o.fine.slice(0, 10);
      if (data < di || data > df) continue;
      const a = di === data ? minDi(o.inizio.slice(11)) : 0, b = df === data ? minDi(o.fine.slice(11)) : 24 * 60;
      if (b <= a) continue;
      const n: [number, number][] = [];
      for (const [x, y] of lib) { if (b <= x || a >= y) { n.push([x, y]); continue; } if (a > x) n.push([x, a]); if (b < y) n.push([b, y]); }
      lib = n.filter(x => x[1] - x[0] >= 15);
    }
    return lib;
  }

  /**
   * Blocco 6 (audit S2 §10): settimana finale in GIORNI DI CALENDARIO, D−F…D−1 (giorno d'esame escluso); fineNuovi = ultimo giorno
   * per argomenti nuovi (L1–L2). Nella finestra: ripassi FSRS, L3/L4 di unità già iniziate, cumulativi e simulazioni. Calendario e
   * non giorni di studio: «gli ultimi sette giorni» del brief; con 5 giorni di studio a settimana 7 giorni di studio ne
   * occuperebbero 9–10 e ruberebbero tempo ai nuovi argomenti.
   */
  function finestraFinale(esame: string, giorni = 7): { inizio: string; fineNuovi: string } {
    const inizio = piu(esame, -clamp(Math.round(+giorni || 0), 0, 30));
    return { inizio, fineNuovi: piu(inizio, -1) };
  }

  /** 156: livelli del piano fino all'obiettivo; con il taglio degli strumenti (G2+) senza il 2 (mappe e flashcard): restano lezione e quiz. */
  const livelliDi = (v: VincoliPianoAI, ob: number): number[] => [1, 2, 3, 4].slice(0, ob).filter(l => l !== 2 || !(v.taglio && v.taglio.strumenti));
  /** 24/12 (N27): i livelli che una voce copre. Una sessione L1–L4 fatta con «Senza mappe e carte» non ha fatto L2: tolto il taglio, il secondo «Ricalcola» la dava per fatta e spariva. */
  const livelliVoce = (v: VincoliPianoAI, l: number, x: { f?: number; s?: true }): number[] => livelliDi(v, 4).filter(i => i >= l && i <= (x.f || l) && !(i === 2 && x.s));

  /** Righe d'indice «1.2 Titolo ..... 34», «Capitolo 3 – Titolo 51», «Unit 2 Title p. 12», «Titolo 12»; titolo a capo su più righe. */
  function righeIndice(testo: string, elencoLibero = false, tutte = false): { num: string; titolo: string; pagina?: number }[] {
    const out: { num: string; titolo: string; pagina?: number }[] = [];
    const fine = (t: string) => t.replace(/[\s.·…_-]+$/, '').trim();
    const reNum = /^(?:(?:cap(?:itolo)?|chapter|unit[àa]?|modul[eo]|lezione|lesson|parte?|sezione|section|tema|topic)\.?\s*)?(\d{1,2}(?:\.\d{1,2}){0,3}|[IVXLC]{1,6})[.)]?\s*[-–—:]?\s+(.+?)(?:(?:\s*\.{2,}\s*|\s+)(?:p(?:ag|g)?\.\s*)?(\d{1,4}))?$/i;
    const rePag = /^([A-Za-zÀ-ÿ][^\d]{2,}?)(?:\s*\.{2,}\s*|\s+)(?:p(?:ag|g)?\.\s*)?(\d{1,4})$/, reCoda = /^(.*?)(?:\s*\.{2,}\s*|\s+)(?:p(?:ag|g)?\.\s*)?(\d{1,4})$/;
    let prima = '';   // riga precedente, se era una voce senza pagina (per i titoli che vanno a capo)
    for (const r0 of String(testo || '').split(/\r?\n/)) {
      // 157 D2: i puntini di guida («Titolo ………… 263», anche «. . .» o «···») si accorciano prima del controllo sulla lunghezza
      const r = r0.replace(/\s+/g, ' ').trim().replace(/(?:\s?[.·…_]){4,}\s?(?=\d{1,4}$)/, ' .... ').replace(/^§ ?/, '').replace(/^(\d{1,2}(?:\.\d{1,2}){0,3})\.?(?=[A-ZÀ-Ý][a-zà-ÿ])/, '$1 '); if (r.length < 3 || r.length > 160 || /^(indice|sommario|contents|index)$/i.test(r)) continue;
      const ult = out[out.length - 1];
      // continuazione: comincia in minuscolo dopo una voce senza pagina («1.2 Le reazioni di ossido-» / «riduzione ..... 45»)
      if (prima && ult && ult.pagina == null && /^[a-zà-ÿ(]/.test(r) && (!elencoLibero || /-$/.test(prima) || reCoda.test(r))) {
        const q = reCoda.exec(r), pezzo = q ? q[1] : r;
        ult.titolo = fine(/-$/.test(prima) ? ult.titolo + pezzo : ult.titolo + ' ' + pezzo); if (q) ult.pagina = parseInt(q[2], 10);
        prima = q ? '' : r; continue;
      }
      prima = '';
      const m = reNum.exec(r);
      // 05/12 (simulazione Psichiatria): «vi  Psichiatria e neuroscienze cliniche» è la testatina di una pagina dell'indice (folio romano
      // minuscolo + titolo del libro), non una voce: spezzava il capitolo 4 in due unità spurie. Le parti «I», «Parte ii» restano voci.
      if (m && !m[3] && /^[ivxlc]+$/.test(m[1]) && r.startsWith(m[1] + ' ')) continue;
      if (m && m[2] && /[a-zà-ü]/i.test(m[2])) { out.push({ num: m[1], titolo: fine(m[2]), pagina: m[3] ? parseInt(m[3], 10) : undefined }); if (!m[3]) prima = r; continue; }
      const p = rePag.exec(r);
      if (p) out.push({ num: String(out.length + 1), titolo: fine(p[1]), pagina: parseInt(p[2], 10) });
      else if (elencoLibero && /[\p{L}]/u.test(r)) { out.push({ num: String(out.length + 1), titolo: r.replace(/^[-•*]\s+/, '') }); prima = r; }
    }
    return tutte ? out : out.filter((c, i) => !(out[i + 1] && out[i + 1].num.startsWith(c.num + '.')));   // solo le foglie (tutte: anche i capitoli, per gli intervalli di MappaPiano)
  }
  /** Voce 4b: ordine delle unità secondo la logica. Senza etichette AI o con «corso» è l'ordine di sempre; le altre usano i prerequisiti
   *  dell'AI (`dip`) al posto della catena dell'indice e, a pari condizioni, l'ordine dell'indice («argomento»: prima l'argomento
   *  comparso prima). Le unità salvate nel piano restano quelle di partenza: si può tornare all'ordine del corso. */
  /** Voce 4b: le 4 logiche con il loro nome, uniche per il menu della creazione (piano-crea.js) e del Ricalcola (fase c). */
  const LOGICHE: [string, string][] = [['argomento', 'Per argomento (AI)'], ['corso', 'Ordine del corso'], ['prereq', 'Prima i prerequisiti (AI)'], ['misto', 'Misto (AI)']];

  // ================= v0.56 (BP5): 5 livelli, guard-rail biologici, blocchi e fasce del cronotipo, profilo D19, breaker =================
  const HARD_CAP_ANALITICO = 270;                 // Ericsson: mai più di 4,5 h al giorno di codifica/calcolo profondo
  const DIP_BASE: [number, number] = [13 * 60, 15 * 60];
  /** D19 (D): calo di dopo pranzo per cronotipo. Il calo è circadiano, non solo digestivo (Monk 2005 [C]; modello di Bes 2009 [B]):
   *  segue la fase, che tra mattutini e serotini estremi differisce di 2–3 h [C]. Nessuno studio misura l'orario del calo per
   *  cronotipo [?]: spostamento prudente di 30′ (le classi rMEQ includono i tipi moderati). Intermedio = 13–15 come prima. */
  const DIP_CRONOTIPO: Record<ProfiloBiopsicologico['cronotipo'], [number, number]> = {
    mattutino: [12 * 60 + 30, 14 * 60 + 30], intermedio: DIP_BASE, serotino: [13 * 60 + 30, 15 * 60 + 30] };
  const dipCronotipo = (c?: string): [number, number] => DIP_CRONOTIPO[normalizzaProfilo({ cronotipo: c }).cronotipo];
  const SERA = LIMITE_SERA - 60;                  // fine della fascia serale del serotino (un’ora prima del limite)
  const L = (livello: IntensitaPiano, nome: string, oreRealiMin: number, oreRealiMax: number, capSforzoAnaliticoMin: number, ritenzioneTargetFSRS: number, itemPerMicroQuiz: number,
    maxCardAutogenerateGiorno: number, abilitaCornellAuto: boolean, abilitaTrabocchetti: boolean, abilitaMiniCasiCatena: boolean,
    pauseWakefulRestMin: number, moltiplicatoreResaEquivalente: number): ConfigLivelloIntensita =>
    ({ livello, nome, oreRealiMin, oreRealiMax, capSforzoAnaliticoMin: Math.min(HARD_CAP_ANALITICO, capSforzoAnaliticoMin), ritenzioneTargetFSRS, itemPerMicroQuiz, maxCardAutogenerateGiorno,
      abilitaCornellAuto, abilitaTrabocchetti, abilitaMiniCasiCatena, pauseWakefulRestMin, moltiplicatoreResaEquivalente });
  const MATRICE_LIVELLI: ConfigLivelloIntensita[] = [
    L(1, 'Mantenimento Leggero', 1.5, 2.5, 90, 0.85, 5, 0, false, false, false, 1, 1.05),
    L(2, 'Standard Strutturato', 3.0, 4.5, 150, 0.88, 6, 8, true, false, false, 2, 1.25),
    L(3, 'Intensivo (pre-esame)', 5.0, 7.0, 230, 0.92, 8, 20, true, true, true, 3, 1.6),
  ];
  /** v0.60 «Taglio»: 3 livelli invece di 5. I piani salvati con 4 o 5 vengono portati a 3 (il più vicino) alla lettura. */
  const livelloValido = (x: any): IntensitaPiano => clamp(Math.round(+x) || 2, 1, 3) as IntensitaPiano;
  const configLivello = (l: number) => MATRICE_LIVELLI[livelloValido(l) - 1];
  /** Seleziona una sessione breve dalla banca pronta. Non cambia la copertura totale e conserva il microstep. */
  function sessioniQuiz<T extends { id: string }>(banche: BancaMicroQuiz<T>[], livello: number): SessioneMicroQuiz<T>[] {
    const richieste = configLivello(livello).itemPerMicroQuiz;
    return (banche || []).map(b => {
      const viste = new Set<string>(), pronte = (b.domande || []).filter(d => {
        const id = String(d && d.id || '').trim(); if (!id || viste.has(id)) return false; viste.add(id); return true;
      });
      return { microstep: String(b.microstep || '').trim(), richieste, disponibili: pronte.length, domande: pronte.slice(0, richieste) };
    }).filter(x => !!x.microstep);
  }
  const PROFILO_BASE: ProfiloBiopsicologico = { cronotipo: 'intermedio', oreSonnoMedie: '7-9', bloccoMin: 45 };
  /** rMEQ (Adan & Almirall 1991): 5 punteggi, somma 4–25 → ≤ 11 serotino, 12–17 intermedio, ≥ 18 mattutino. Incompleto → null. */
  function cronotipoDaRmeq(r?: (number | null)[] | null): ProfiloBiopsicologico['cronotipo'] | null {
    const max = [5, 4, 5, 5, 6];
    if (!Array.isArray(r) || r.length !== 5 || r.some((x, i) => typeof x !== 'number' || !isFinite(x) || x < 0 || x > max[i])) return null;
    const t = (r as number[]).reduce((a, x) => a + x, 0);
    return t <= 11 ? 'serotino' : t >= 18 ? 'mattutino' : 'intermedio';
  }
  /** Ripara un profilo parziale o vecchio (v0.56–0.80: 4 cronotipi, BRAC 35–100, sonno 7–8, età, canale, reazione). */
  function normalizzaProfilo(p: any): ProfiloBiopsicologico {
    const x = p || {}, out: ProfiloBiopsicologico = { ...PROFILO_BASE };
    const VECCHI: Record<string, ProfiloBiopsicologico['cronotipo']> = { allodola_mattina: 'mattutino', pomeridiano: 'intermedio', gufo_sera: 'serotino' };
    const c = cronotipoDaRmeq(x.rmeq) || VECCHI[x.cronotipo] || (['mattutino', 'intermedio', 'serotino'].includes(x.cronotipo) ? x.cronotipo : null);
    if (c) out.cronotipo = c;
    if (Array.isArray(x.rmeq) && x.rmeq.length === 5) out.rmeq = x.rmeq.map((v: any) => typeof v === 'number' && isFinite(v) ? v : null);
    const s = ({ '7-8': '7-9', '>8': '>9' } as Record<string, string>)[x.oreSonnoMedie] || x.oreSonnoMedie;
    if (['<6', '6-7', '7-9', '>9'].includes(s)) out.oreSonnoMedie = s;
    const b = +(x.bloccoMin != null ? x.bloccoMin : x.autonomiaBRACMin);
    if (b > 0) out.bloccoMin = b <= 37 ? 30 : b <= 52 ? 45 : 60;
    return out;
  }
  /** Riga breve del profilo per il modulo del piano e per Altro. */
  const descriviProfilo = (p: ProfiloBiopsicologico): string =>
    ({ mattutino: 'Mattutino', intermedio: 'Intermedio', serotino: 'Serotino' })[p.cronotipo] + ' · ' + p.oreSonnoMedie.replace('-', '–').replace('<', 'meno di ').replace('>', 'più di ') + ' h di sonno · pausa ogni ' + (p.bloccoMin === 60 ? '50' : p.bloccoMin) + '′';

  /** §4.1 Guard-rail (0 token). D19: sonno < 6 h → massimo livello 2 (scelta prudente: la restrizione di sonno peggiora la codifica [B],
   *  raccomandazione ≥ 7 h [C]); blocchi della pausa preferita (il piano li tiene comunque ≤ 50′), pausa 5′ dopo 30′, 10′ altrimenti
   *  (micro-pause: più vigore e meno fatica, Albulescu 2022 [A]). Tolto il tetto per età < 16: nessuna prova.
   *  14/12: `pers` = intensità «Personalizzata»: il livello non scende (gli avvisi a parole li aggiunge AdattaPiano.guardia). */
  function applicaGuardRailBiologici(richiesto: number, profilo?: Partial<ProfiloBiopsicologico> | null, pers?: boolean): GuardRailBio {
    const p = normalizzaProfilo(profilo || {}), req = livelloValido(richiesto), avvisi: string[] = [];
    let livello = req;
    if (p.oreSonnoMedie === '<6' && req > 2 && !pers) { livello = 2; avvisi.push('Sotto le 6 ore di sonno la memoria per le cose nuove peggiora: il consiglio è dormirne almeno 7. Intanto il piano resta leggero (livello 2, scelta prudente).'); }
    const bloccoMin = p.bloccoMin, pausaMin = bloccoMin === 30 ? 5 : 10;
    return { livello, richiesto: req, avvisi, bloccoMin, pausaMin };
  }

  /** §1.3 Fasce in cui mettere i blocchi più impegnativi (minuti dalla mezzanotte), per cronotipo. Effetto piccolo (Chauhan 2025 [A]):
   *  il piano sposta i compiti, non toglie ore. */
  const PICCHI: Record<ProfiloBiopsicologico['cronotipo'], [number, number][]> = {
    mattutino: [[8 * 60, 11 * 60 + 30], [15 * 60 + 30, 18 * 60]],
    intermedio: [[9 * 60 + 30, 12 * 60 + 30], [16 * 60, 19 * 60]],
    serotino: [[11 * 60, 12 * 60 + 45], [17 * 60, SERA]],
  };
  const picchiCircadiani = (c?: string) => PICCHI[normalizzaProfilo({ cronotipo: c }).cronotipo];

  /** §4.2 Burnout Circuit Breaker (0 token). A: tasso d'errore degli ultimi 2 giorni ≥ media storica + 0,25.
   *  B: ipercorrezioni (certo → sbagliata) delle ultime 48 h ≥ 2× le 48 h precedenti (minimo 2). Fonti: confidenceLog e
   *  statq.neuro (illusione_competenza) di BP3, più i contatori storici n/ok. */
  function monitoraAffaticamento(stats: any[], o: { oggi: string; materia?: string; mediaStorica?: number }): EsitoFatica {
    const ieri = piu(o.oggi, -1), l2 = piu(o.oggi, -2), l3 = piu(o.oggi, -3);
    let r2 = 0, e2 = 0, rv = 0, ev = 0, n = 0, ok = 0, iper48 = 0, iperPrima = 0;
    for (const s of stats || []) {
      if (!s || s.deleted || typeof s !== 'object') continue;
      const sk = String(s.sk || ''); if (o.materia && sk && materiaSk(s) !== o.materia) continue;
      const nn = Math.max(0, +s.n || 0); n += nn; ok += clamp(+s.ok || 0, 0, nn);
      const log: any[] = Array.isArray(s.confidenceLog) ? s.confidenceLog : [];
      let illLog48 = 0;
      for (const x of log) {
        if (!x || !x.ts) continue; const d = String(x.ts).slice(0, 10), sbagliata = x.corretto === false, iper = sbagliata && x.livelloCertezza === 3;
        if (d >= ieri && d <= o.oggi) { r2++; if (sbagliata) e2++; if (iper) { iper48++; illLog48++; } }
        else if (d < ieri) { rv++; if (sbagliata) ev++; if (iper && d >= l3 && d <= l2) iperPrima++; }
      }
      // statq.neuro: illusione registrata nelle ultime 48 h ma non ancora nel log (es. log troncato agli ultimi 10)
      const ne = s.neuro || {}, ult = String(s.ultima || '');
      if (!illLog48 && ult >= ieri && ult <= o.oggi && (ne.ultimoCaso === 'illusione_competenza' || (Array.isArray(ne.tag) && ne.tag.includes('illusione_competenza')))) iper48++;
      if (!log.length && ult >= ieri && ult <= o.oggi) { r2++; if (s.esito === false) e2++; }
    }
    const nVecchi = n - r2, okVecchi = ok - (r2 - e2);
    const media = o.mediaStorica != null ? +o.mediaStorica : rv >= 5 ? ev / rv : nVecchi >= 5 ? clamp(1 - okVecchi / nVecchi, 0, 1) : n ? 1 - ok / n : 0;
    const tasso = r2 ? e2 / r2 : 0;
    const condA = r2 >= 4 && tasso >= media + 0.25 - 1e-9;
    const condB = iper48 >= 2 && iper48 >= 2 * Math.max(1, iperPrima);
    return { trigger: condA || condB, condA, condB, tasso2g: arr1(tasso), mediaStorica: arr1(media), risposte2g: r2, iper48, iperPrima };
  }
  /** Attiva il de-load di 48 h su un piano ai_neuro (copia): −2 livelli (min L1); i nuovi capitoli (L1–L4) delle 48 h slittano
   *  di 2 giorni (chiavi invariate, mai oltre l'ultimo giorno di lavoro) e al loro posto restano ripasso FSRS leggero + Wakeful Rest. */
  function attivaDeload(piano: any, o: { oggi: string; motivo?: string }): PkPianoAI | null {
    if (!piano || piano.origine !== 'ai_neuro') return null;
    if (piano.deload && piano.deload.attivo && piano.deload.fino > o.oggi) return null;
    const p: PkPianoAI = clona(piano), target = livelloValido(p.livelloIntensita || (p.vincoliAI && p.vincoliAI.livelloIntensita) || 2), fino = piu(o.oggi, 2);
    const ridotto = Math.max(1, target - 1) as IntensitaPiano;
    const cod = String(p.vincoliAI && p.vincoliAI.materiaCodice || 'X').toUpperCase().replace(/[^A-Z]/g, '') || 'X', pidC = String(p.id).replace(/^ai-/, '');
    const lavoro = p.giorni.filter(g => g.voci.some(v => v.livelloCognitivo && !v.isRipassoFSRS)).map(g => g.data).sort();
    const ultimo = lavoro.length ? lavoro[lavoro.length - 1] : fino;
    const sposta: { v: VocePianoAI; a: string }[] = [];
    for (const g of p.giorni) {
      if (g.data < o.oggi || g.data >= fino) continue;
      const tenere: VocePianoAI[] = [];
      for (const v of g.voci) {
        if (v.livelloCognitivo && !v.isRipassoFSRS && !v.isBuffer) { const a = piu(g.data, 2); sposta.push({ v, a: a > ultimo ? ultimo : a }); } else tenere.push(v);
      }
      if (tenere.length !== g.voci.length) tenere.push({ k: cod + '~' + pidC + '~DELOAD~' + g.data.replace(/-/g, ''), t: '🛌 De-load: ripasso FSRS leggero + Wakeful Rest (niente capitoli nuovi)', speciale: true, isDeload: true, d: 'Circuit breaker anti-burnout: intensità ridotta a L' + ridotto + ' fino al ' + fino + '.' });
      g.voci = tenere;
    }
    for (const s of sposta) {
      let g = p.giorni.find(x => x.data === s.a);
      if (!g) { g = { data: s.a, voci: [] }; p.giorni.push(g); p.giorni.sort((a, b) => a.data < b.data ? -1 : 1); }
      const iBuf = g.voci.findIndex(v => v.isBuffer); if (iBuf >= 0) g.voci.splice(iBuf, 0, s.v); else g.voci.push(s.v);
    }
    p.giorni.forEach((g, i) => { g.n = i + 1; });
    p.giorniTeoria = p.giorni.length; p.capienza = Math.max(p.capienza || 0, ...p.giorni.map(g => g.voci.length + 1));
    p.deload = { attivo: true, da: o.oggi, fino, livelloTarget: target, livelloRidotto: ridotto, motivo: o.motivo || 'affaticamento' };
    p.livelloIntensita = ridotto;
    return p;
  }
  /** Livello effettivo oggi: ridotto nelle 48 h, poi un giorno a metà strada (ripristino graduale), poi il target. */
  function livelloEffettivo(piano: any, oggi: string): IntensitaPiano {
    const d: StatoDeload | undefined = piano && piano.deload;
    if (!d || !d.attivo) return livelloValido(piano && piano.livelloIntensita || 2);
    if (oggi < d.fino) return d.livelloRidotto;
    if (oggi < piu(d.fino, 1)) return Math.min(d.livelloTarget, d.livelloRidotto + 1) as IntensitaPiano;
    return d.livelloTarget;
  }
  /** Chiude il de-load scaduto (copia) e ripristina il livello target; null se non c'è nulla da cambiare. */
  function aggiornaDeload(piano: any, oggi: string): PkPianoAI | null {
    if (!piano || piano.origine !== 'ai_neuro' || !piano.deload || !piano.deload.attivo) return null;
    const liv = livelloEffettivo(piano, oggi);
    if (liv === piano.livelloIntensita && oggi < piu(piano.deload.fino, 1)) return null;
    const p: PkPianoAI = clona(piano); p.livelloIntensita = liv;
    if (oggi >= piu(p.deload!.fino, 1)) p.deload = { ...p.deload!, attivo: false };
    return p;
  }

  // ---------- Stadio 5: hook post-quiz e buffer ----------
  const vociDi = (p: PkPianoAI) => p.giorni.flatMap(g => g.voci.map(v => ({ v, g })));
  const clona = <T>(x: T): T => JSON.parse(JSON.stringify(x));
  /** Dopo un'illusione di competenza (o una risposta fortunata) su una materia del piano ai_neuro: anticipa di 24–48 h
   *  la prossima attività L3/L4 scambiandola con un buffer. Zero token; restituisce il piano nuovo (l'originale resta intatto). */
  function hookIpercorrezione(piano: any, ctx: { oggi: string; sk?: string; uid?: string; caso: string; materia?: string }, occ: IntervalloOcc[] = []): { piano: PkPianoAI; k: string; da: string; a: string } | null {
    if (!piano || piano.origine !== 'ai_neuro' || piano.pausa) return null;
    if (ctx.caso !== 'illusione_competenza' && ctx.caso !== 'lucky_guess') return null;
    if ((ctx.materia || ctx.sk) && piano.vincoliAI && (ctx.materia || materiaSk({ sk: ctx.sk })) !== piano.vincoliAI.materiaCodice) return null;
    const p: PkPianoAI = clona(piano), tutte = vociDi(p);
    const cand = tutte.filter(x => (x.v.livelloCognitivo === 3 || x.v.livelloCognitivo === 4) && !x.v.isRipassoFSRS && !x.v.isBuffer && x.g.data > ctx.oggi && (!ctx.uid || x.v.uid === ctx.uid))
      .sort((a, b) => a.g.data < b.g.data ? -1 : a.g.data > b.g.data ? 1 : (a.v.livelloCognitivo || 0) - (b.v.livelloCognitivo || 0));
    for (const c of cand) {
      // allineamento 3 (08/12): l'attività va all'inizio del buffer solo se da lì, per tutta la sua durata, il tempo è libero
      // (finestre di studio, impegni `occ`, altre voci del giorno). Prima un'attività da 45' in un buffer da 20' finiva sopra la
      // sessione o l'impegno successivo.
      const ci = (x: { v: VocePianoAI; g: GiornoPianoAI }) => {
        if (!c.v.ora || !x.v.ora) return true;
        const s = minDi(x.v.ora), e = s + (c.v.min || 0);
        if ((x.v.min || 0) >= (c.v.min || 0)) return true;   // entra nello spazio del buffer, libero per costruzione
        if (!p.vincoliAI) return false;
        const altre = x.g.voci.filter(y => y !== x.v && y.ora).map(y => ({ inizio: x.g.data + 'T' + y.ora, fine: x.g.data + 'T' + hhmm(minDi(y.ora!) + (y.min || 0)) }));
        return finestreLibere(p.vincoliAI, x.g.data, occ.concat(altre)).some(([a, b]) => a <= s && e <= b);
      };
      const buf = tutte.find(x => x.v.isBuffer && x.g.data >= ctx.oggi && x.g.data < c.g.data && diff(x.g.data, c.g.data) <= 2 && ci(x));
      if (!buf) continue;
      // scambio: l'attività va nel posto del buffer, il buffer prende il suo posto
      const iA = c.g.voci.indexOf(c.v), iB = buf.g.voci.indexOf(buf.v), oraA = c.v.ora, oraB = buf.v.ora;
      c.g.voci[iA] = buf.v; buf.g.voci[iB] = c.v; c.v.ora = oraB; buf.v.ora = oraA;
      p.iper = true;
      return { piano: p, k: c.v.k, da: c.g.data, a: buf.g.data };
    }
    return null;
  }
  /** Ripianifica: per le attività in ritardo propone prima i buffer futuri; i ripassi FSRS (ancoraggi) non si spostano. */
  /** U-209 (09/12): un buffer prende lo step solo se lo contiene (minuti dello step ≤ minuti del buffer) e se `entra` accetta il giorno
   *  (ore massime già piene per gli step spostati prima); altrimenti si prova il buffer dopo, non ci si ferma. */
  function riassorbi(piano: any, ritardi: string[], oggi: string, entra?: (data: string, min: number) => boolean): { k: string; a: string; buffer: string }[] {
    if (!piano || piano.origine !== 'ai_neuro') return [];
    const tutte = vociDi(piano), liberi = tutte.filter(x => x.v.isBuffer && x.g.data >= oggi).sort((a, b) => a.g.data < b.g.data ? -1 : 1), out: { k: string; a: string; buffer: string }[] = [];
    for (const k of ritardi) {
      const x = tutte.find(y => y.v.k === k); if (!x || x.v.isRipassoFSRS || x.v.isBuffer) continue;
      const m = x.v.min || 0, i = liberi.findIndex(b => (b.v.min || 0) >= m && (!entra || entra(b.g.data, m))); if (i < 0) continue;
      const b = liberi.splice(i, 1)[0];
      out.push({ k, a: b.g.data, buffer: b.v.k });
    }
    return out;
  }
  /** Toglie dal piano i buffer consumati (nuovo oggetto). */
  function consumaBuffer(piano: any, chiavi: string[]): PkPianoAI {
    const p: PkPianoAI = clona(piano); for (const g of p.giorni) g.voci = g.voci.filter(v => !(v.isBuffer && chiavi.includes(v.k))); return p;
  }

  return {
    livelliDi, livelliVoce, finestraFinale, materiaSk, occupatoDaEventi, occupatoDaApp, finestreLibere, righeIndice, pagineStudio, hookIpercorrezione, riassorbi, consumaBuffer, LIMITE_SERA,
    clamp, LOGICHE, MATRICE_LIVELLI, DIP: DIP_BASE, dipCronotipo, configLivello, sessioniQuiz, normalizzaProfilo, cronotipoDaRmeq, descriviProfilo, applicaGuardRailBiologici,
    picchiCircadiani, monitoraAffaticamento, attivaDeload, livelloEffettivo, aggiornaDeload, piu, diff, minDi, hhmm, arr1, limite, DIP_BASE, L, livelloValido };
})();
/** 24/12 (ok utente): il calcolo dei piani (creaPiano, scala, linea del tempo, unità dall'indice) sta nel chunk motore-piano.js, che quando arriva aggiunge le sue
 *  funzioni a questo stesso oggetto. Qui resta ciò che serve subito e senza attese: fine quiz, de-load, unione fra dispositivi, Ripianifica, profilo.
 *  Lo carica `caricaChunk` prima dei pezzi dei piani; test/motore_piano.py controlla che app.js non chiami le sue funzioni. */
const Pianificatore = PianificatoreBase as typeof PianificatoreBase & typeof MotorePiano;
