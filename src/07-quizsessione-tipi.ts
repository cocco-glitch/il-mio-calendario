// Contratti cancellati da tsc: implementazione e pannelli in quiz-sessione.js.
interface StrumentiQ { note: boolean; calcolo: boolean; fonti?: boolean; }
interface ContoRisposta { ts: string; ok: boolean; sc?: string; cert?: Certezza; ms: number; r: Partial<StatQ> }
interface VoceQuiz { d: DomB; ord: number[]; picked: number | string | null; ok: boolean | null; hid: number[]; avv?: string; sel?: number[];
  voto?: { coperti: string[]; mancanti: string[]; dubbi?: [string, string][] }; ai?: { l: string; testo?: string; errore?: string; attesa?: boolean; modello?: string };
  t0?: number; ms?: number; cert?: Certezza | null; caso?: CasoN; srs?: SrsN & { contrastivo: boolean; rimando: boolean };
  /** M3: passaggi del problema già scoperti dopo un errore */ visti?: number;
  /** come erano le statistiche prima di questa risposta: per rigiudicarla se la domanda viene corretta */ conto?: ContoRisposta;
  /** «Era giusta»: `t` = la risposta entrata fra le accettate (assente nei numeri: solo il voto), `nuovo` = prima la domanda non aveva modifiche */ era?: { t?: string; nuovo?: boolean };
  daConf?: boolean; prop?: boolean; auto?: boolean; bozza?: string; /** abbinamento: per ogni voce a sinistra la casella collegata a destra (indice in coppieOk, −1 = nessuna); `abb` = testi delle sessioni di prima del 22/12 */ legami?: number[]; abb?: string[]; segnata?: boolean; nota?: string; notaMano?: Mano; appunto?: string; indice?: number; consultataFonte?: boolean;
  /** 22/12: spiegazione aperta prima di rispondere; `picked` e `ok` restano null: 0 punti, nessun voto alla memoria */ annullata?: boolean; risposta?: number | string; evidenze?: { da: number; a: number }[]; problema?: { tipo: string; testo: string }; causa?: string; svolgimento?: string; }
interface StatoQuiz { P: VoceQuiz[]; cur: number; ripasso: boolean; apertaX: boolean; finito: boolean; registrato: boolean;
  mq: 'neuro' | 'esame'; storia: { ms: number; ok: boolean }[]; faticaOn: boolean; faticaZitta: number; consegnato?: boolean;
  /** 25/12: domande nascoste durante il quiz, con la loro risposta: ripristinate, tornano com'erano */ tolte?: VoceQuiz[]; }
type FormatoEsameQ = 'quiz' | 'orale' | 'scritta';
interface ContestoMistoQ { occh: string; titolo: string; esame: boolean; minuti: number; piano?: string; voce?: string; /** revisione: la simulazione di cui si rivedono gli errori */ rivede?: string; focus?: [string, string][];
  /** già consegnata: rifarla non aggiunge simulazioni allo storico */ consegnato?: boolean; penalita?: number; formato?: FormatoEsameQ; combinazione?: Pick<OpzComposto, 'tipo' | 'materie' | 'n' | 'step' | 'micro'>; }
interface InfoQuiz { occh: string; titolo: string; chiudi?: () => void; immagini?: Record<string, string>; modo?: 'neuro' | 'esame'; diagnostica?:boolean;
  prova?: boolean; verifica?: boolean; focus?: string; fine?: (r: RisultatoQuiz, /** toglie i conteggi delle singole risposte */ ritira: () => void) => void; ferma?: (f: () => void) => void;
  /** U-028: `gen` porta domande già pronte (quiz creati in app), non esercizi a numeri da rigenerare. */ statiche?: boolean;
  sessione?: string; strumenti?: StrumentiQ; misto?: ContestoMistoQ; limite?: number; fontiStudio?: Record<string,{libro:string;chiave:string}>; }
interface SessioneQuizRec extends Rec { type: 'quizsessione'; versione: 1; dispositivo: string; pk: PkStep; m: string; micro: string; scheda: SchedaS;
  dati: { domande: DomB[]; immagini: Record<string, string>; fonte: string; focus?: string }; generato: boolean;
  info?: { occh: string; titolo: string; modo?: 'neuro' | 'esame'; statiche?: boolean; verifica?: boolean; diagnostica?:boolean; focus?: string; misto?: ContestoMistoQ; fontiStudio?: Record<string,{libro:string;chiave:string}> };
  stato: StatoQuiz; strumenti: StrumentiQ; inizio: number; limite?: number; calcolo: string; libroAperto?: boolean;
  citazioneAperta?: { domanda: string; libro: string; fonte: SourceRefN }; pulito?: boolean; timerChiuso?: boolean; }

/** Ingresso leggero: non carica pannelli o creazione finché lo studente non riprende. */
function quizDaRiprendere(): HTMLElement | null {
  const lista = Stato.tutti<SessioneQuizRec>('quizsessione').filter(r => r.versione === 1 && r.dispositivo === Privacy.idDispositivo());
  const via = (id: string) => Stato.esiste(id) && !Stato.prendi(id);   // quiz eliminato: la sessione resta, e torna se lo si ripristina
  const r = lista.filter(r => !r.stato.finito && !via(r.scheda.id)).sort((a, b) => b.updatedAt - a.updatedAt)[0]
    || lista.filter(r => (r.stato.finito || !via(r.scheda.id)) && r.stato.P.some(x => x.nota?.trim() || x.segnata || x.problema || x.causa || x.evidenze?.length)).sort((a, b) => b.updatedAt - a.updatedAt)[0];
  if (!r) return null;
  return h('button.btn-testo.adesso-quiz', { type: 'button', onclick: () => {   // 19/12: una riga dentro «Adesso», non un pulsante sopra la data
    caricaChunk('quiz-sessione.js', () => typeof SessioneQuiz !== 'undefined').then(() => SessioneQuiz.riprendi(r.id), e => avviso('Ripresa non disponibile: ' + e.message));
  } }, icona('quiz', 18), (r.stato.finito ? r.stato.P.some(x => x.nota?.trim()) ? 'Note dell’ultimo quiz · ' : 'Rivedi ultimo quiz · ' : 'Riprendi quiz · ') + (r.info?.titolo || r.scheda.titolo));
}
