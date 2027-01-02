// ============================================================
// 03-modello.ts — Tipi dei dati, stato in memoria, ricorrenze.
// ============================================================

/** Regola di ricorrenza (sottoinsieme di RRULE). */
interface Ricorrenza {
  freq: 'D' | 'W' | 'M' | 'Y';      // giornaliera, settimanale, mensile, annuale
  interval: number;                  // ogni N
  byday?: number[];                  // solo per W: 0=lun … 6=dom
  until?: string;                    // 'YYYY-MM-DD' compreso
  count?: number;                    // numero di ripetizioni
}
interface VoceChecklist { id: string; testo: string; fatto: boolean; }
interface Allegato { id: string; nome: string; driveId?: string; url?: string; mime?: string; }

interface Evento extends Rec {
  type: 'evento';
  titolo: string;
  inizio: string;                    // 'YYYY-MM-DDTHH:mm'
  fine: string;                      // idem; per "tutto il giorno": 23:59 dell'ultimo giorno
  tuttoIlGiorno: boolean;
  luogo?: string;
  categoriaId?: string;
  colore?: string;                   // se assente usa il colore della categoria
  note?: string;                     // markdown
  checklist?: VoceChecklist[];
  promemoria?: number[];             // minuti prima dell'inizio
  rrule?: Ricorrenza;
  exdate?: string[];                 // giorni ('YYYY-MM-DD') esclusi dalla serie
  allegati?: Allegato[];             // Fase 2
  studioRef?: string;                // Fase 3: id di step/microstep
  serieId?: string;                  // evento staccato da una serie («Solo questo evento», RECURRENCE-ID di un .ics)
  ics?: string;                      // U-013: impronta dei campi arrivati dall'ultimo import .ics (per non sovrascrivere le modifiche fatte qui)
}
interface Task extends Rec {
  type: 'task';
  titolo: string;
  scadenza?: string;                 // 'YYYY-MM-DD' o 'YYYY-MM-DDTHH:mm'; assente = Inbox
  priorita: number;                  // 0 nessuna, 1 bassa, 2 media, 3 alta
  fatto: boolean;
  fattoIl?: string;
  note?: string;
  categoriaId?: string;
  rrule?: Ricorrenza;
}
interface Nota extends Rec {
  type: 'nota';
  titolo: string;
  testo: string;                     // markdown
  tag: string[];
  giorno?: string;                   // se presente è la "nota del giorno" di quella data
}
interface Categoria extends Rec {
  type: 'categoria';
  nome: string;
  colore: string;
  visibile: boolean;
  ordine: number;
}
interface Impostazioni extends Rec {
  type: 'impostazioni';
  aiutiVisti?: string[];   // redesign blocco 5: aiuti contestuali già chiusi (sincronizzati con l'account)
  onboardingSaltato?: boolean;   // voce (1) 20/12: benvenuto saltato, sincronizzato (localStorage nell'app iOS si perde)
  tema: 'auto' | 'chiaro' | 'scuro';
  accento: string;
  vistaIniziale: 'oggi' | 'giorno' | 'settimana' | 'mese' | 'agenda';
  // Fase 4 — aspetto e layout (tutti facoltativi: valori assenti = predefiniti)
  sfondo?: string;                       // colore di sfondo personalizzato ('' = del tema)
  font?: 'sistema' | 'arrotondato' | 'serif' | 'mono';
  scala?: number;                        // dimensione testo: 0.9 … 1.25
  densita?: 'compatta' | 'comoda';
  raggio?: number;                       // angoli arrotondati in px
  widget?: string[];                     // ordine dei riquadri di Oggi
  widgetNascosti?: string[];
  /** v0.60: «Modalità esame» automatica a ≤ 21 giorni da un esame ('no' = spenta). */
  modoEsame?: 'auto' | 'no';
  /** 20/12 voce 3: carattere di Wind nella chat e nelle rispiegazioni (assente = amichevole). Sincronizzato con il record. */
  carattereWind?: 'amichevole' | 'diretto' | 'coach' | 'professore' | 'ironico';
  /** 23/12: l'aspetto di Wind (07-windaspetto.ts); solo le differenze dallo standard, assente = standard. */
  aspettoWind?: AspettoWind;
  tabNascoste?: string[];                // sezioni nascoste dalla barra
  nav?: 'auto' | 'basso';
  preset?: string;                       // nome dell'ultimo preset applicato
  vecchieSchede?: 'archiviate' | 'visibili';   // 22/12: le schede a step (B1.1…) e i due piani del sito; assente = VecchieSchede.attivo
  strutturaNuova?: boolean;              // 22/12 «Studio unico»: la nuova sezione Studio, spenta finché l'utente non la accende
  // Google Calendar (specchio)
  gcal?: boolean;
  gcalId?: string;
  gcalCategorie?: string[];
  gcalStudio?: boolean;                  // copia anche i blocchi del piano di studio
  gcalStudioOra?: string;                // 'HH:mm' dell'avviso dello studio ('' = tutto il giorno)
  gcalLeggiPrimary?: boolean;            // v0.55 (BP4): opt-in, sola lettura degli impegni di `primary` per il pianificatore
  // v0.7 — Notifiche sul telefono tramite ntfy (vedi 06-notifiche.ts). Tutto facoltativo.
  ntfy?: boolean;                        // attive
  ntfyTopic?: string;                    // codice segreto (il "topic" è la password)
  ntfyServer?: string;                   // predefinito https://ntfy.sh
  ntfyTipi?: { promemoria?: boolean; studio?: boolean; sera?: boolean; esami?: boolean };
  ntfyMattino?: string;                  // 'HH:mm' riepilogo dello studio (predef. 08:00)
  ntfySera?: string;                     // 'HH:mm' ripasso serale (predef. 21:30)
  ntfySilenzioDa?: string;               // orari silenziosi (predef. 23:00–07:30)
  ntfySilenzioA?: string;
  ntfyPrivate?: string[];                // id delle categorie con testo generico (valgono quando ntfyTitoli è acceso)
  ntfyTitoli?: boolean;                  // R6 (U-128): titoli e luoghi in chiaro su ntfy; di base no (solo «Promemoria»)
  // v0.7 — Ripassi (F2)
  ripassoMinuti?: number;                // tetto giornaliero dei ripassi (predef. 30)
  audioSuDrive?: boolean;                // intervento D: registrazioni audio caricate su Drive a ogni sincronizzazione (predef. sì)
  ritenzione?: number;                   // ritenzione desiderata FSRS (predef. 0.90)
  /** 23/12 (M4): taratura delle flashcard accettata dallo studente. k = moltiplica la stabilità in lettura (Carte.forza); no = proposta rifiutata a quel numero di ripassi. */
  taratura?: { k?: number; n?: number; dal?: string; no?: number };
  // blocco 4 (N5): metodi che Studia ora può proporre; carte dagli errori dei quiz; appunti suggeriti dopo il quiz
  metodi?: PrefMetodi; carteAuto?: 'mai' | 'proponi' | 'auto'; suggerisciAppunti?: boolean;
}
/**
 * v0.7 — Scheda di memoria di un "elemento da ricordare" (scheda quiz, carta, errore, pagine).
 * id = 'mem-' + idElemento. Usata dal motore di ripasso FSRS (F2).
 */
interface Memoria extends Rec {
  type: 'memoria';
  er: string;                            // es. 'scheda:C-2.2.4-2'
  d: number;                             // difficoltà (1–10)
  s: number;                             // stabilità in giorni
  due: string;                           // prossimo ripasso 'YYYY-MM-DD'
  ultimo?: string;                       // ultimo ripasso 'YYYY-MM-DD'
  n: number;                             // ripassi fatti
  lapsi: number;                         // volte dimenticato
  log?: [string, number, number?, number?, string?][]; // [giorno, voto 1–4, sicurezza 1–3, secondi, modo della carta (4a: gira|scelta|scrivi)], ultimi 50
  tolti?: string[];                      // 24/12: chiavi dei voti annullati, o ereditati da un'altra carta: l'unione non li rimette (UnioneMem)
  sp?: [number, number];                 // 31/12 (N91): passata a un'altra carta senza un voto nuovo: [ripassi di allora, ora vera dell'ultimo voto]. Vale finché `n` è quello (UnioneMem.passa)
}
/** v0.7 — Registro delle notifiche programmate su ntfy (uno per notifica, per non mandarle due volte). */
interface NotificaReg extends Rec { type: 'notifica'; at: number; h: string; titolo: string; /** K-04: chiave originale, per sostituire la stessa notifica (sequence_id) */ k?: string; }
interface Preset extends Rec { type: 'preset'; nome: string; valori: Partial<Impostazioni>; }

/** Una singola occorrenza di un evento (anche non ricorrente). */
interface Occ { ev: Evento; inizio: Date; fine: Date; chiave: string; }

// ---------- Stato ----------
/** Dati di partenza di un dispositivo nuovo (updatedAt = 1: alla prima sincronizzazione vincono quelli su Drive). */
function predefiniti(): Rec[] {
  return [
    { id: 'impostazioni', type: 'impostazioni', updatedAt: 1, tema: 'auto', accento: '#6c8cff', vistaIniziale: 'oggi', widgetNascosti: ['nota', 'chiusura'] } as Rec,   // v0.60: Nota del giorno e Chiusura spenti di default (non rimossi); Tabelle tolte il 18/12 (Fase 1)
    { id: 'cat-studio', type: 'categoria', updatedAt: 1, nome: 'Studio', colore: '#6c8cff', visibile: true, ordine: 0 } as Rec,
    { id: 'cat-personale', type: 'categoria', updatedAt: 1, nome: 'Personale', colore: '#2fbf8f', visibile: true, ordine: 1 } as Rec,
    { id: 'cat-salute', type: 'categoria', updatedAt: 1, nome: 'Salute', colore: '#f0708a', visibile: true, ordine: 2 } as Rec,
    { id: 'cat-uni', type: 'categoria', updatedAt: 1, nome: 'Uni', colore: '#e9a23b', visibile: true, ordine: 3 } as Rec,
  ];
}
/**
 * U-045/U-046 (spedizione 05/12): un record malformato (backup modificato, dati vecchi, sync) bloccava l'avvio con «Errore di avvio».
 * Riparazione minima e prudente: scarta ciò che non è un record, rimette il tipo giusto ai campi che le viste leggono
 * e non lascia vincere per sempre una data nel futuro. Restituisce null se il record va scartato.
 */
const LISTE_IMP = ['aiutiVisti', 'widget', 'widgetNascosti', 'tabNascoste', 'gcalCategorie', 'ntfyPrivate'];
/**
 * R1 (23/12): la forma di ogni tipo di record in un posto solo. La controllano l'apertura, ogni unione (backup, Drive, ponte, nuvola) e ogni salvataggio.
 * Ci sono solo i campi che, rovinati, facevano cadere una schermata: misurati uno per uno (test/forma_dati.py), non immaginati.
 * Valore: espressione = testo che la rispetta (un numero, o una lista di numeri, diventa testo); '' = testo qualunque; 0 = numero; { '0!': … } = lista a posti fissi; [x] = lista di x; [] = lista di liste; {…} = oggetto.
 * Nome: «campo!» = senza, l'elemento non si può usare; «campo+» = se manca o è sbagliato riparte vuoto; «campo» = se è sbagliato si ignora;
 * Un campo che può mancare in un record sano non vuole il «+» (02/01/2027): aggiunto da noi, la copia non è più uguale a quella di Drive e un'eliminazione può tornare indietro. Lo regge chi lo legge (test/campi_assenti.py).
 * «*» = ogni campo dell'oggetto, qualunque nome abbia («*+»: chi è sbagliato riparte vuoto);
 * «lista?» = la sostanza del record: se manca è vuota, se nessun elemento si salva il record va da parte.
 * Un elemento inservibile (una voce senza chiave) si toglie dalla lista e il resto si vede. La pulizia vale per la VISTA: vedi ORIGINE.
 */
type Forma = RegExp | '' | 0 | Forma[] | { [campo: string]: Forma };
const T_ = /^/, GG_ = /^\d{4}-\d{2}-\d{2}/, SUB_: Forma = { 'n+': '', 'microstep+': [{ 'schede+': [{ pagine: T_ }] }] };
const ESITO_: Forma = { 'chiave!': T_, chiavi: [T_] }, NOTA_: Forma = { 'titolo+': '', 'testo+': '', creato: GG_, mano: { 't+': [T_] } };
const DUE_: Forma = { '0!': 0, '1!': 0 }, UNITA_: Forma = { 'uid!': T_, 'titolo+': '', 'prereq+': [T_], 'concettiChiave+': [T_], pagine: DUE_, richieste: [0], dip: [T_], arg: T_, num: T_, sezione: T_ };
const FORMA_REC: Record<string, Forma> = {
  evento: { 'inizio!': GG_, 'fine!': GG_, 'titolo+': '', checklist: [{}], exdate: [T_], rrule: { 'freq!': /^([DWMY]|DAILY|WEEKLY|MONTHLY|YEARLY)$/i, byday: [] } }, task: { 'titolo+': '', scadenza: GG_ },
  appunto: NOTA_, nota: NOTA_, categoria: { 'nome+': '' }, mazzo: { 'nome+': '' }, materia: { 'nome+': '' }, carta: { 'f+': '', 'r+': '', mazzo: '', origine: { scheda: T_ } },
  esame: { 'data!': GG_, materie: [T_] }, memoria: { 'er!': T_, ultimo: T_, tolti: [T_], sp: [0] }, mappa: { 'nodi?': [{ 'id!': T_, padre: T_, 't+': '' }], legami: [{ 'da!': T_, 'a!': T_ }] }, sessione: { m: T_, 'data!': GG_, inizio: '', k: T_, dev: T_, lz: { '0!': T_, '1!': 0, '2!': 0 } }, uso: { 'g!': GG_, 'l+': [[]] }, progresso: { deboli: [[]] },
  statq: { 'sk+': '', confidenceLog: [{}], c: { '*+': { n: 0, ok: 0, xn: 0, xok: 0 } }, vc: { '*': { '0!': 0 } }, tl: 0, neuro: { due: GG_, ultimo: GG_, tag: [T_] } }, domanda: { 'schedaId+': '' }, simulazione: { 'data!': T_, deboli: [[]] }, esitoesame: ESITO_, fotoesame: ESITO_,
  // 02/01/2027 (N136): un quiz, una lezione o un libro rovinati fermavano i materiali di tutti gli argomenti
  qcreato: { 'domande+': [{}] }, lezione: { piano: T_, schermate: [{}], pagine: [0], pos: 0 }, cartella: { 'nome+': '', mat: T_ }, posto: { 'dove+': '' }, legame: { 'piano!': T_, 'fonte!': T_, 'u+': {} }, libropiano: { 'piano!': T_, 'libro+': [T_] }, sceltapiano: { 'fuori+': [T_], ore: 0 }, sessioneora: { 'voci+': [{}] }, memia: { 'voci+': [{}] },
  libro: { 'nome+': '', pdf: [{ id: T_, pagine: 0 }], pdfCestino: [{ id: T_, pagine: 0 }], indice: [{}] }, innesto: { 'k!': T_, 'cod!': T_, 'data!': GG_, 'sub!': SUB_, ripassi: [{}] },
  impostazioni: Object.fromEntries(LISTE_IMP.map(k => [k, []])),
  'pacchetto step': { 'contenuto!': { 'id!': T_, 'titolo+': '', 'materie?': [{ 'm!': T_, 'sottostep+': [SUB_] }] } },
  // 24/12 (D): il piano intelligente ha unità, vincoli e voci sue
  'pacchetto piano ai': { 'contenuto!': { 'id!': T_, 'titolo+': '', 'giorni?': [{ 'data!': T_, 'voci+': [{ 'k!': T_, 't+': '', uid: T_, ora: T_, min: 0, livelloCognitivo: 0, livelloFino: 0, sorgenteRef: { 'fileId+': '', 'nomeFile+': '', 'pagine+': [0] }, intero: DUE_ }] }],
    'unita+': [UNITA_], unitaFuori: [UNITA_], lezioniFuori: [T_], avvisiBio: [T_], avvisiCopertura: [T_], esami: [{}], deload: { da: GG_, 'fino!': GG_ }, gradino: { fuori: [T_], compresse: [T_] }, programma: { 'escluse+': [T_], 'nonTrovati+': [T_], 'tenute+': [T_], voci: [{ 'unita+': [T_] }] },
    'vincoliAI+': { 'materiaCodice+': '', 'dataTarget+': '', maxOreGiorno: 0, 'finestreSettimanali+': [{ 'oraInizio!': T_, 'oraFine!': T_ }], 'sorgentiDriveIds+': [T_], programma: T_, gruppo: [T_], fuori: [T_], libro: [T_], viste: 0, profiloBio: { rmeq: [] }, taglio: {} } } },
  'pacchetto piano': { 'contenuto!': { 'id!': T_, 'titolo+': '', 'giorni?': [{ 'data!': T_, 'voci+': [{ 'k!': T_, min: 0 }] }] } },
};
const NO_ = Symbol(), eOggetto = (x: unknown): x is Record<string, unknown> => !!x && typeof x === 'object' && !Array.isArray(x);
/** Versione ripulita → record com'era arrivato. Disco, Drive, ponte, nuvola, backup e altre schede ricevono sempre l'originale (`intero`): una pulizia non
 *  sovrascrive mai da sola il dato di prima. Finisce quando l'utente modifica quel record (Stato.salva, che mette l'originale nel cestino locale). */
const ORIGINE = new WeakMap<Rec, Rec>(), intero = (r: Rec): Rec => { const o = ORIGINE.get(r); if (o) o.updatedAt = r.updatedAt; return o || r; };
let colpa = '', tocca = false, perso = '', persi = 0;   // il campo che ha mandato da parte l'ultimo record; la forma cambierebbe qualcosa; un campo che non si legge
const copiaRec = (r: Rec): Rec => JSON.parse(JSON.stringify(r));
/** Lista ripulita → posti degli elementi tolti dalla vista: servono a rimetterli dov'erano. */
const SCARTI = new WeakMap<object, number[]>();
/** Come `riporta`, per le liste: ogni elemento si ritrova (uguale, stesso id o chiave; stesso posto solo se nessuno dei due ha un id) e quelli che qui non si leggono tornano dopo il loro vicino. */
function riportaLista(o: unknown[], prima: unknown[], ora: unknown[]): unknown[] {
  const tolti = SCARTI.get(prima) || [], posti = o.map((_, i) => i).filter(i => !tolti.includes(i)), usati = new Set<number>(), testi = prima.map(x => JSON.stringify(x));
  const chi = (x: unknown) => eOggetto(x) ? x.id ?? x.k : undefined;
  const di = ora.map(x => { const t = JSON.stringify(x), j = testi.findIndex((y, i) => y === t && !usati.has(i)); if (j >= 0) usati.add(j); return j; });
  ora.forEach((x, i) => { if (di[i] >= 0) return; const c = chi(x); let j = c === undefined ? -1 : prima.findIndex((y, k) => chi(y) === c && !usati.has(k)); if (j < 0 && c === undefined && ora.length === prima.length && !usati.has(i) && chi(prima[i]) === undefined) j = i; if (j >= 0) usati.add(j); di[i] = j; });
  const r: { da: number; v: unknown }[] = ora.map((x, i) => di[i] < 0 ? { da: -1, v: x } : { da: posti[di[i]], v: riporta(o[posti[di[i]]], prima[di[i]], x) });
  for (const t of tolti) { let i = -1; r.forEach((x, k) => { if (x.da >= 0 && x.da < t && (i < 0 || x.da >= r[i].da)) i = k; }); r.splice(i + 1, 0, { da: t, v: o[t] }); }
  return r.map(x => x.v);
}
/** Com'è `o` ripulito per la vista, anche se è una lapide (che riparaRec non guarda). */
function perLaVista(o: Rec): Rec {
  const x = copiaRec(o), d = x.deleted; delete x.deleted; const y = riparaRec(x) || x; if (d) y.deleted = d; return y;
}
/** Le modifiche dell'utente (da `prima`, ripulito, ad `ora`) sull'originale `o`: ciò che non ha toccato resta com'era arrivato, anche se qui non si legge. */
function riporta(o: unknown, prima: unknown, ora: unknown): unknown {
  if (JSON.stringify(prima) === JSON.stringify(ora)) return o;
  if (Array.isArray(o) && Array.isArray(prima) && Array.isArray(ora)) return riportaLista(o, prima, ora);
  if (!eOggetto(o) || !eOggetto(prima) || !eOggetto(ora)) return ora;
  const r = { ...ora }; for (const k of new Set(Object.keys(o).concat(Object.keys(ora)))) { const v = riporta(o[k], prima[k], ora[k]); if (v === undefined) delete r[k]; else r[k] = v; }
  return r;
}
/** `v` nella forma `f`; NO_ = non si può usare. Senza `scrivi` si guarda soltanto (`tocca` dice se scrivendo cambierebbe qualcosa). */
function inForma(v: unknown, f: Forma, scrivi: boolean, sostanza = false): unknown {
  if (f instanceof RegExp) { const n = (x: unknown) => typeof x === 'number' && isFinite(x), t = n(v) || Array.isArray(v) && v.length && v.every(n) ? String(v) : v; return typeof t === 'string' && f.test(t) ? t : NO_; }
  if (f === '') return typeof v === 'string' ? v : typeof v === 'number' || typeof v === 'boolean' ? String(v) : '';
  if (f === 0) { const n = typeof v === 'string' && v.trim() ? +v.replace(',', '.') : v; return typeof n === 'number' && isFinite(n) ? n : NO_; }   // un testo passa solo se è tutto un numero: «30», « 20 », «1,5»; «1 h 30», «45-60», «3 ore», una data o il vuoto no: meglio un valore assente che uno falso
  if (Array.isArray(f)) {
    if (!Array.isArray(v)) return NO_;
    if (!f.length) return v;
    const l = v.map(x => f[0] instanceof Array && !f[0].length ? Array.isArray(x) ? x : NO_ : inForma(x, f[0], scrivi)), b = l.filter(x => x !== NO_);
    if (b.length < l.length) { perso ||= 'un elemento della lista'; persi += l.length - b.length; SCARTI.set(b, l.flatMap((x, i) => x === NO_ ? [i] : [])); }
    return b.length < l.length ? sostanza && !b.length ? NO_ : b : l.every((x, i) => x === v[i]) ? v : l;
  }
  if (!eOggetto(v) && !(Array.isArray(v) && '0!' in f)) return NO_;
  const o = v as Record<string, unknown>, g = Object.keys(f)[0] || '', h = g[0] === '*' ? Object.fromEntries(Object.keys(o).map(k => [k + g.slice(1), f[g]])) : f;
  for (const k in h) {
    const s = k.slice(-1), c = /[!+?]/.test(s) ? k.slice(0, -1) : k, y = o[c] ?? (s === '?' ? [] : undefined), serve = s === '!' || s === '?', x = y === undefined ? serve || s === '+' ? NO_ : o[c] : inForma(y, h[k], scrivi, s === '?');
    if (x === o[c]) continue;
    if (x === NO_ && serve) { colpa = c; return NO_; }
    tocca = true; if (x === NO_ && y !== undefined) { perso = c; persi++; }
    if (scrivi) if (x !== NO_) o[c] = x; else if (s === '+') o[c] = h[k] === '' ? '' : Array.isArray(h[k]) ? [] : inForma({}, h[k], true); else delete o[c];
  }
  return v;
}
/** N50 (25/12): seconda difesa, per chi legge i piani (Studio.pkPiani, PianiAI.dopoUnione). Un piano intelligente senza vincoli, o a metà, li riceve vuoti con la stessa forma di qui sopra, su una copia:
 *  se no ne bastava uno per bloccare «Ricalcola» di tutti. La materia si rilegge dalle chiavi delle voci («BIO~piano~U1~L1»): vuota, dopo «Ricalcola» le voci nuove finivano in una materia finta, «X».
 *  La data dell'esame non si indovina: la chiede «Ricalcola». */
function conVincoli<P>(p: P): P {
  const c = p as P & { origine?: string; vincoliAI?: unknown }, v = c.vincoliAI; if (c.origine !== 'ai_neuro') return p;
  const f = ((FORMA_REC['pacchetto piano ai'] as Record<string, Record<string, Forma>>)['contenuto!'])['vincoliAI+'] as Record<string, Forma>;
  if (eOggetto(v) && v.materiaCodice && Object.keys(f).every(k => k.slice(-1) !== '+' || v[k.slice(0, -1)] != null)) return p;
  const x = inForma(eOggetto(v) ? { ...v } : {}, f, true) as VincoliPianoAI, k = (p as unknown as PkPiano).giorni.flatMap(g => g.voci).find(y => y.k.includes('~'))?.k;
  if (!x.materiaCodice && k) x.materiaCodice = k.split('~')[0]; return { ...p, vincoliAI: x };
}
const TIPI_TESTO = new Set(['evento', 'task', 'nota', 'appunto', 'categoria', 'mazzo', 'carta', 'mappa', 'lezione', 'qcreato', 'libro', 'pretest', 'materia', 'esame']);   // tipi con questi campi tutti di testo
const TESTI = ['titolo', 'testo', 'nome', 'f', 'r', 'q', 'note', 'colore', 'materia', 'cartella', 'unita', 'sub', 'pianoId', 'k', 'breve'];
/** Mappa: un solo centro, e nessun ramo o legame appeso a un nodo che non c'è. Vero se c'è da riattaccare qualcosa. */
function staccata(r: Record<string, unknown>, scrivi = false): boolean {
  if (!(r.nodi as unknown[] | undefined)?.length) { if (scrivi) { r.nodi = [{ id: 'n1', t: r.titolo, padre: null }]; r.legami = []; } return true; }   // mappa vuota: si vede il centro col suo titolo
  const g = r.legami, l = (Array.isArray(r.nodi) ? r.nodi : []).filter(eOggetto) as { id: unknown; padre?: unknown }[], c = l.find(n => n.padre === null) || l[0], ids = new Set(l.map(n => String(n.id))); let da = false;
  for (const n of l) { const giusto = n === c ? null : n.padre === null || ids.has(String(n.padre)) ? n.padre : c.id; if (n.padre !== giusto) { da = true; if (scrivi) n.padre = giusto; } }
  const b = Array.isArray(g) ? g.filter(y => eOggetto(y) && ids.has(String(y.da)) && ids.has(String(y.a))) : []; if (Array.isArray(g) && b.length < g.length) { da = true; if (scrivi) r.legami = b; }
  return da;
}
/** Il record nella forma giusta, o null se va da parte. Se c'è qualcosa da ripulire torna una COPIA e `x` resta com'era (ORIGINE); `qui` = ripulisce proprio `x` (Stato.salva). */
function riparaRec(x: unknown, limiteFuturo = 0, qui = false): Rec | null {
  if (!eOggetto(x)) return null;
  let r = x as Rec & Record<string, unknown>;
  if (typeof r.id !== 'string' || !r.id || r.id.length > 300 || typeof r.type !== 'string' || !r.type || r.type.length > 60) return null;
  const c = r.contenuto, f = FORMA_REC[r.type === 'pacchetto' && eOggetto(c) ? 'pacchetto ' + c.tipo + (c.tipo === 'piano' && c.origine === 'ai_neuro' ? ' ai' : '') : r.type];
  tocca = false; perso = ''; persi = 0; let q = r.rrule;
  if (!r.deleted) {   // prima si guarda soltanto: ciò che va da parte resta com'era arrivato
    if (r.type === 'evento' && eOggetto(q) && !/^[DWMY]$/.test(String(q.freq))) tocca = true;   // WEEKLY, come lo scrive un .ics, diventa W
    if (f && inForma(r, f, false) === NO_) return null;
    if (TIPI_TESTO.has(r.type) && TESTI.some(k => r[k] !== undefined && r[k] !== null && typeof r[k] !== 'string')) tocca = true;
    if (r.type === 'mappa' && staccata(r)) tocca = true;
    if (tocca && qui) ORIGINE.set(r, copiaRec(r));
    else if (tocca) { const o = { ...r }; r = JSON.parse(JSON.stringify(r)); q = r.rrule; ORIGINE.set(r, ORIGINE.get(x as Rec) || o); }
  }
  if (typeof r.updatedAt !== 'number' || !isFinite(r.updatedAt) || r.updatedAt < 0) r.updatedAt = 0;
  if (r.updatedAt >= 8e15) r.updatedAt = 4e15;   // oltre, +1 non conta più e la data non si legge: sempre la stessa, così ogni lettura dà lo stesso risultato
  if (limiteFuturo && r.updatedAt > limiteFuturo) r.updatedAt = Date.now();
  if (r.deleted !== undefined && typeof r.deleted !== 'boolean') r.deleted = !!r.deleted;
  if (r.deleted) return r;   // P8 (21/12): una lapide non si disegna, quindi non serve la forma del tipo (la magra non ha date né titolo)
  if (TIPI_TESTO.has(r.type)) for (const k of TESTI) if (r[k] !== undefined && r[k] !== null) r[k] = inForma(r[k], '', true);
  if (eOggetto(q) && r.type === 'evento' && typeof q.freq === 'string' && q.freq) q.freq = q.freq[0].toUpperCase();
  if (f) inForma(r, f, true);
  if (r.type === 'mappa') staccata(r, true);
  if (tocca && r.type === 'statq') StatQC.sana(r as StatQ);
  return r;
}
const Stato = (() => {
  const rec = new Map<string, Rec>();
  let gruppo: Map<string, Rec> | null = null, guastoGruppo: Error | null = null;
  const daRitentare = new Map<string, Rec>();
  /** Ripassi con la data sbagliata (Ripassi.letta): chi legge da `prendi` e `tutti` non li vede; sync, backup e unione leggono il record com'è. */
  const datati = (type: string) => (type === 'memoria' || type === 'statq') && typeof Ripassi !== 'undefined', letta = <T extends Rec>(r: T): T => datati(r.type) ? Ripassi.letta(r) : r;
  // P0-4 audit 17/12: un record con id e tipo validi che riparaRec non sa usare (evento senza date, versione più nuova) resta fuori
  // dalle viste ma si CONSERVA e si riscrive su Drive e nel backup (esportaTutto). Prima la sync riscriveva dati.json senza di lui.
  const opachi = new Map<string, Rec>();
  /** R2 (23/12, avvio sicuro): record leggibili ma che facevano cadere una schermata: id → data di quella versione. Restano fuori finché non cambiano o non arriva una versione nuova dell'app. */
  const guasti = new Map<string, number>(); let inProva = false;
  /** Chiave propria sul disco («parte:<id>»): una copia sana dello stesso record non la copre mai (rilievi di D).
   *  Non si toglie confrontando le date: Drive riporta anche ciò che è appena partito da qui. Dopo 30 giorni, se qui c'è una versione più nuova, passa nel cestino locale. */
  const involucro = (o: Rec): Rec => ({ id: 'parte:' + o.id, type: 'parte', updatedAt: o.updatedAt || 0, da: o, dal: Date.now(), ...(o.acc ? { acc: o.acc } : {}) });
  const opaco = (x: unknown, letto = false) => {   // `letto`: viene dal disco, è già lì
    const o = x as Rec;
    if (!o || typeof o !== 'object' || Array.isArray(o) || typeof o.id !== 'string' || !o.id || o.id.length > 300 || typeof o.type !== 'string' || !o.type || o.type.length > 60) return;
    const v = opachi.get(o.id); if (v && (o.updatedAt || 0) <= (v.updatedAt || 0)) return;
    opachi.set(o.id, o); if (!spenta && !letto) void DB.salva([involucro(o)]).catch(() => 0); if (!v) dillo(o);
  };
  // R1 (23/12): ciò che va da parte si dice, una volta sola per record (non a ogni apertura), e il campo sbagliato resta in Problemi tecnici
  const nuovi: string[] = []; let timerDillo = 0;
  /** Una riga in Problemi tecnici, una volta sola per `chiave` (impronte corte: ce ne stanno 5.000 in 35 KB). Falso se era già detto. */
  function annota(o: Rec, chiave: string, testo: string): boolean {
    try {
      const k = 'imc-da-parte', i = impronta(chiave), l = noti ||= new Set((localStorage.getItem(k) || '').split(',')); if (l.has(i)) return false;
      l.add(i); localStorage.setItem(k, Array.from(l).slice(-5000).join());
    } catch (_) { /* privata */ }
    const nome = String(o.titolo || o.nome || '').slice(0, 40); if (typeof Registro !== 'undefined') Registro.errore('dati', o.type + (nome ? ' «' + nome + '»' : '') + testo, 'avviso');
    return true;
  }
  let noti: Set<string> | null = null;
  const ignorato = (r: Rec): void => { if (perso && ORIGINE.has(r)) annota(r, r.id + '|' + perso, ': «' + perso + '» non si legge. Qui non si vede, il dato di partenza è conservato'); };
  function dillo(o: Rec): void {
    if (!annota(o, o.id, ' messo da parte: ' + colpa)) return;
    nuovi.push(o.id);
    clearTimeout(timerDillo); timerDillo = setTimeout(() => { const n = nuovi.splice(0).length;
      if (typeof avviso === 'function') avviso('Ho messo da parte ' + n + (n === 1 ? ' dato illeggibile' : ' dati illeggibili') + ': il resto funziona. Non è perso: resta nel backup e su Drive.', 9000, apriProblemi, [{ testo: 'Dettagli', fn: apriProblemi }]); }, 1200) as unknown as number;
  }
  /** Un salvataggio con dati rotti non entra: resta la versione di prima (dal disco, perché spesso `r` è lo stesso oggetto in memoria). */
  const buone = new Map<string, Rec>();   // ultima versione buona di ciò che si sta scrivendo
  function rifiuta(r: Rec): Promise<void> {
    const c = colpa, b = buone.get(r.id); void CopieLocali.cestino([{ ...copiaRec(r), updatedAt: Date.now() }], true);   // ciò che è stato scritto non si perde
    const errore = new Error('Dati incompleti: manca «' + c + '»'); if (gruppo) guastoGruppo = errore;
    Registro.errore('salvataggio', r.type + ' ' + r.id + ' con dati rotti: ' + c);
    if (rec.get(r.id) === r) { rec.delete(r.id); if (b) rec.set(r.id, riparaRec(copiaRec(b))!); }   // la modifica buona non ancora sul disco torna subito, e il lotto scrive quella
    ver++;
    const p = (rec.has(r.id) ? Promise.resolve(b) : DB.uno(r.id)).then(d => {
      const g = rec.get(r.id) || riparaRec(d);
      if (!g) { opaco(copiaRec(r)); return; }
      if (!rec.has(r.id)) rec.set(r.id, g);
      avviso('Modifica non salvata: mancava «' + c + '». Ho tenuto la versione di prima.', 9000, apriProblemi);
    }).then(() => { ver++; notifica(); throw errore; });
    p.catch(() => 0); return p;   // chi aspetta il salvataggio non deve dire «Salvato»; chi non lo aspetta ha già l'avviso
  }
  // C-18 (22/12): vince la versione più nuova anche se questa app non la sa leggere: prima su Drive tornava quella vecchia
  const tutto = () => { const l = new Map(Array.from(rec, ([id, r]) => [id, intero(r)] as [string, Rec])); for (const [id, o] of opachi) if (!(l.get(id)?.updatedAt! >= (o.updatedAt || 0))) l.set(id, o); return [...l.values()]; };
  const TIPI_SERVIZIO = new Set(['notifica']);       // v0.17: lapidi ripulibili dopo 7 giorni
  const TIPI_INTERI = new Set(['libro']), CAMPI_MAGRA = new Set(['id', 'type', 'updatedAt', 'deleted', 'acc', 'tolto', 'verso']);   // P8: vedi snellisci
  const lapideScaduta = (r: Rec) => TIPI_SERVIZIO.has(r.type) && (r.updatedAt || 0) < Date.now() - 7 * 86400000;
  const inCorso = new Set<Promise<void>>();         // v0.56.1: scritture IndexedDB non ancora confermate
  // U-004 (R1, 06/12): un salvataggio fallito non si ingoia più. Il record resta in daRitentare, ne va una copia d'emergenza in
  // localStorage (riassorbita al riavvio da carica), compare un avviso fisso «N modifiche non salvate» e si ritenta da solo.
  // salva() continua a non rifiutare: 200 chiamate senza await darebbero errori non gestiti ovunque.
  const K_EMERG = 'imc-non-salvati';
  let ritardo = 2000, timerRitenta = 0, tentativo: Promise<boolean> | null = null;
  const ferma = () => { if (typeof clearTimeout === 'function') clearTimeout(timerRitenta); timerRitenta = 0; };   // senza timer (sandbox dei test) niente tentativi automatici
  // v0.80.1: ricaricando a metà scrittura l'appunto spariva. pagehide salvava, ma la transazione IndexedDB partita mentre la pagina
  // si scarica non arriva a oncomplete. Mentre si esce (pagehide o app in background) anche le scritture non ancora confermate
  // vanno nella copia d'emergenza, che è sincrona; carica() la riassorbe solo se più recente di IndexedDB.
  const sospesi = new Map<string, number>();   // id → scritture IndexedDB avviate e non ancora confermate
  let uscendo = false, svuoto = false, spenta = false;   // spenta (C-17): un'altra scheda ha svuotato i dati, qui non si scrive più niente e si ricarica
  let mie = new Map<string, number>();   // 23/12: id → data delle voci che questa scheda ha nella copia (una più recente l'ha messa un'altra). Prima due schede a memoria piena se la cancellavano a vicenda
  const restano = (l: Rec[]): Rec[] => DB.restano ? DB.restano(l) : l;   // 24/12: senza i record tolti di un altro account
  /** R44: ogni voce della copia porta l'epoca e l'account di chi l'ha scritta (`~di`). Una finestra ferma, chiusa appena si sveglia, la lasciava qui dopo l'arrivo di DUE, che alla riapertura la prendeva per sua.
   *  Senza `~di` (l'ha lasciata la versione di prima) decide l'account scritto nella voce: assente o quello di adesso = rientra, come sempre. */
  const firma = () => [DB.epoca || 0, typeof Drive === 'undefined' ? '' : (Drive.stato.email || '').toLowerCase()];
  const inEmergenza = (): Rec[] => { const l = JSON.parse(localStorage.getItem(K_EMERG) || '[]'); return Array.isArray(l) ? l : []; };
  const autore = (r: Rec): string => r?.['~di'] ? r['~di'][1] : r?.acc || '';
  const diAdesso = (r: Rec) => { const io = typeof Privacy === 'undefined' ? '' : Privacy.accLocale(); return r?.['~di'] ? r['~di'][0] === (DB.epoca || 0) : !io || !r?.acc || r.acc === io; };
  const senzaFirma = (x: Rec): Rec => { const { '~di': _, ...r } = x || {}; return r as Rec; };
  /** `via`: dati cancellati qui; escono dalla copia anche se li aveva messi un'altra scheda, se no tornerebbero alla riapertura. */
  const copiaEmergenza = (via: string[] | 'tutti' = []) => {
    const no = () => spenta && via !== 'tutti'; if (no()) return;   // i dati sono stati cancellati (da un'altra scheda, o da qui prima di ricaricare): la copia li rimetterebbe alla riapertura
    DB.guarda?.(); if (no()) return;
    try {
      const l = new Map(daRitentare);
      if (uscendo) for (const id of sospesi.keys()) { const r = rec.get(id); if (r && !l.has(id)) l.set(id, r); }
      const nostre = new Map(Array.from(l.values(), r => [r.id, r.updatedAt || 0] as [string, number]));
      let em: Rec[] = []; const di = firma(); try { em = inEmergenza(); } catch (_) { /* illeggibile: si riscrive */ }
      for (const r of via !== 'tutti' ? em : []) if (r?.id && !via.includes(r.id) && restano([r]).length && !((mie.get(r.id) ?? -1) >= (r.updatedAt || 0)) && !((l.get(r.id)?.updatedAt || 0) >= (r.updatedAt || 0))) l.set(r.id, r);
      if (l.size) localStorage.setItem(K_EMERG, JSON.stringify(Array.from(l.values(), r => em.includes(r) ? r : { ...intero(r), '~di': di }))); else localStorage.removeItem(K_EMERG);
      mie = nostre;   // solo a copia scritta
    } catch (_) { /* anche localStorage pieno: resta l'avviso */ }
  };
  if (typeof addEventListener === 'function' && typeof document !== 'undefined') {
    const esci = (on: boolean) => { uscendo = on; if (on && (sospesi.size || daRitentare.size)) copiaEmergenza(); };   // daRitentare: anche le scritture a blocco (atomico), 26/12
    addEventListener('pagehide', () => esci(true), true); addEventListener('pageshow', () => esci(false), true);
    document.addEventListener('visibilitychange', () => esci(document.visibilityState === 'hidden'), true);
    document.addEventListener('visibilitychange', () => { if (document.hidden) return; DB.guarda?.(); if (daRitentare.size) void ritenta(); });   // 23/12: dietro, il sistema ferma i timer: al ritorno si riprova subito
  }
  /** Via l'avviso «N modifiche non salvate»; 26/12: a tutto salvato va via anche «Libera spazio e torna qui…». Si legge data-testo: a schermo «⚠» è un'icona. Senza DOM (test in Node, worker) non c'è avviso da togliere. */
  const togliAvviso = () => { if (typeof document !== 'undefined') document.querySelectorAll<HTMLElement>('#avvisi .avviso').forEach(x => {
    const t = x.dataset.testo || ''; if (/^⚠ .*non salvat/.test(t) && !x.matches(PERSE) || !daRitentare.size && /torna qui: si salva/.test(t)) x.remove(); }); };
  function segnalaNonSalvati(): void {
    togliAvviso();
    const n = daRitentare.size; if (!n) return;
    if (typeof avviso === 'function') avviso('⚠ ' + n + (n === 1 ? ' modifica non salvata' : ' modifiche non salvate') + ' su questo dispositivo. Non chiudere l\'app · tocca per riprovare', 0, () => void ritenta());
  }
  /** 23/12: un tentativo solo in programma. Le scritture fallite insieme non allungano l'attesa (con 5 si arrivava a 60 s): la allunga solo un tentativo fallito. */
  function programmaRitenta(): void {
    if (timerRitenta || tentativo || typeof setTimeout !== 'function') return;
    timerRitenta = setTimeout(() => void ritenta(), ritardo) as unknown as number;
  }
  /** Niente più in attesa: via il timer, l'avviso e la nostra parte della copia d'emergenza; l'attesa torna a 2 s. */
  function aPosto(): void { if (daRitentare.size) return; ferma(); ritardo = 2000; copiaEmergenza(); segnalaNonSalvati(); }
  /** Mai due tentativi insieme: chi tocca «Riprova» durante uno aspetta quello. */
  function ritenta(): Promise<boolean> {
    return tentativo ||= riprova().finally(() => { tentativo = null; if (daRitentare.size) programmaRitenta(); });
  }
  /** 23/12: prima di riscrivere una voce rimasta in attesa si guarda se un'altra scheda ne ha messa una più recente sul disco o nella copia
   *  (il suo messaggio può mancare, o non essere ancora arrivato se questa era ferma in secondo piano): si uniscono come sempre. */
  async function rileggi(): Promise<void> {
    try {
      const l = (inEmergenza().filter(diAdesso).map(senzaFirma) as unknown[]).concat(await Promise.all(Array.from(daRitentare.keys(), id => DB.uno(id))));
      const piu = l.map(x => riparaRec(x)).filter((r): r is Rec => !!r && (daRitentare.get(r.id)?.updatedAt ?? Infinity) < (r.updatedAt || 0));
      if (piu.length && !spenta) Stato.unisci(piu, 'unisci', true);
    } catch (_) { /* non si legge: si riprova con quello che c'è */ }
  }
  async function riprova(): Promise<boolean> {
    ferma(); DB.guarda?.(); if (daRitentare.size) await rileggi();
    if (spenta) return false;   // dati cancellati da un'altra scheda: non si riscrivono
    const lista = Array.from(daRitentare.values()); if (!lista.length) { aPosto(); return true; }
    try { await DB.salva(lista); } catch (_) { ritardo = Math.min(60000, ritardo * (ritardo < 10000 ? 5 : 2)); segnalaNonSalvati(); return false; }   // 2 s, 10 s, 20 s… fino a 60 s. DB.salva ha già scritto nel registro
    for (const r of lista) if (daRitentare.get(r.id) === r) daRitentare.delete(r.id);
    ritardo = 2000; copiaEmergenza(); segnalaNonSalvati();
    if (!daRitentare.size && typeof avviso === 'function') avviso('Modifiche salvate.');
    return !daRitentare.size;
  }
  const traccia = (p: Promise<void>, recs: Rec[] = []): Promise<void> => {
    for (const r of recs) sospesi.set(r.id, (sospesi.get(r.id) || 0) + 1);
    if (uscendo && (recs.length || daRitentare.size)) copiaEmergenza();   // salvataggio fatto da un pagehide: la copia sincrona prima che la pagina sparisca
    const via = () => { for (const r of recs) { const n = (sospesi.get(r.id) || 1) - 1; if (n) sospesi.set(r.id, n); else sospesi.delete(r.id); } };
    p.then(via, via);
    const q = p.catch(() => {
      for (const r of restano(recs)) daRitentare.set(r.id, JSON.parse(JSON.stringify(rec.get(r.id) || r)));   // l'ultima versione in memoria
      copiaEmergenza(); segnalaNonSalvati(); programmaRitenta();
    });
    inCorso.add(q); q.then(() => inCorso.delete(q)); return q;
  };
  /** 24/12: record di un altro account tolti da un'altra scheda: via anche da qui, dalle modifiche in attesa e dalla copia. Quelli dell'account di adesso restano. */
  function tolti(ids: string[]): void {
    const via = [rec, daRitentare, opachi].map(m => ids.filter(id => { const r = m.get(id); return r && !restano([r as Rec]).length && m.delete(id); }).length);
    copiaEmergenza(); if (via.some(Boolean)) { ver++; gen++; notifica(); }
  }
  let ver = 0, cacheVer = -1, gen = 0;                    // v0.17: versione dei dati e cache per tipo
  const perTipo = new Map<string, Rec[]>();
  const ascoltatori: Array<() => void> = [];
  let inAttesa = false;

  function notifica(): void {
    if (inAttesa) return;
    inAttesa = true;
    Promise.resolve().then(() => { inAttesa = false; [...ascoltatori].forEach(f => f()); });
  }

  // Audit 17/12 n. 10: i salva dello stesso giro vanno in UNA transazione IndexedDB (500 salva in ciclo: 533 → ~60 ms a CPU 4x).
  // Al momento di scrivere si prende la versione in memoria: un'unione o un atomico arrivati nel frattempo non vengono scavalcati,
  // un record tolto (togliLocale, pulisci) non rinasce. Un record non clonabile si riprova da solo: non trascina gli altri.
  let lotto: Set<string> | null = null, esitoLotto: Promise<Map<string, unknown>> = Promise.resolve(new Map());
  function scriviLotto(): Promise<Map<string, unknown>> {
    const l = Array.from(lotto || [], id => rec.get(id)).filter((r): r is Rec => !!r), falliti = new Map<string, unknown>();
    lotto = null;
    if (!l.length) return Promise.resolve(falliti);
    return scrivi(l).then(() => falliti, (e: any) => l.length > 1 && e && e.name === 'DataCloneError'
      ? Promise.all(l.map(r => scrivi([r]).catch(e2 => { falliti.set(r.id, e2); }))).then(() => falliti)
      : (l.forEach(r => falliti.set(r.id, e)), falliti));
  }
  function accoda(id: string): Promise<void> {
    if (!lotto) { lotto = new Set(); esitoLotto = Promise.resolve().then(scriviLotto); }
    lotto.add(id);
    return esitoLotto.then(f => { if (f.has(id)) throw f.get(id); });
  }

  /** 23/12: mette in memoria la copia `nuova` di un appunto diviso e toglie quelle che non servono più (UnioneParti). Restituisce i record cambiati. */
  function altre(resta: Appunto, nuova: Appunto | null): Rec[] {
    const l: Rec[] = [];
    for (const y of Array.from(rec.values())) if (y.type === 'appunto' && UnioneParti.superata(y as Appunto, resta, nuova)) l.push({ ...y, deleted: true, superata: 1, updatedAt: Math.max(Date.now(), y.updatedAt + 1) } as Rec);
    if (nuova && !rec.has(nuova.id)) l.push(nuova);
    for (const r of l) { rec.set(r.id, r); ver++; }
    return l;
  }
  /** Un'altra scheda sta cancellando i dati. 25/12 (7a): prima di dirle «vai» non si tocca più niente qui, si salva ciò che è aperto (come alla chiusura della pagina) e si scrive ciò che è in sospeso: così
   *  chi cancella lo rilegge dal disco e lo spedisce. Ciò che si salva dopo il «vai» (solo lavori in sottofondo) si tiene da parte: se la cancellazione si annulla si scrive, se no alla riapertura si dice.
   *  Subito a svuotamento finito; se quella scheda muore a metà si ricarica dopo 5 s. */
  let ferma0: Promise<void> | null = null, caricata = false, conta = true, /** non salvate di prima della ricarica, ancora da mostrare */ daDire = 0, prima: [string, number][] = []; const scartati = new Map<string, Rec>();
  // subito, non in `carica`: una finestra fermata mentre si apre azzerava il conto senza averlo letto
  try { daDire = Number(sessionStorage.getItem('imc-scartati')) || 0; prima = JSON.parse(sessionStorage.getItem('imc-scartati-id') || '[]'); } catch (_) { /* vietato */ }
  /** Messe nel cestino di chi le ha scritte: l'avviso dice dove ritrovarle (frase dell'utente, 26/12), e solo allora. */
  const K_DOVE = 'imc-scartati-dove', messe = (si: unknown) => { if (si === true) try { sessionStorage.setItem(K_DOVE, '1'); } catch (_) { /* vietato */ } return si; };
  /** Il conto resta per la riapertura (sessionStorage: solo questa scheda), aggiornato a ogni scarto: la ricarica può arrivare subito dopo. */
  const contate = () => !conta ? [] : [...scartati.values()].filter(r => !TIPI_SERVIZIO.has(r.type) && r.type !== 'uso');
  function scarta(l: Rec[]): void {
    for (const r of l) scartati.set(r.id, r);
    const via = contate(), n = daDire + via.length;
    try {   // `-id`: quali, perché alla riapertura si tolgono quelle che sul disco ci sono arrivate
      if (n) { sessionStorage.setItem('imc-scartati', String(n)); sessionStorage.setItem('imc-scartati-id', JSON.stringify([...prima, ...via.map(r => [r.id, r.updatedAt || 0])])); } else ['imc-scartati', 'imc-scartati-id', K_DOVE].forEach(k => sessionStorage.removeItem(k));
    } catch (_) { /* vietato: niente avviso */ }
  }
  /** Come è finita una scrittura a finestra ferma: ciò che non è sul disco resta da parte. Dopo 3 s chi cancella può aver già riletto il disco: scritto o no, si tiene. */
  function esito(lista: Rec[], si: boolean): void {
    if (!ferma0) return; const s = DB.segno?.();
    if (!si || s?.corso && Date.now() - s.t! > 2900) return scarta(lista);
    for (const r of lista) if ((sospesi.get(r.id) || 0) < 2 && scartati.get(r.id) === r) scartati.delete(r.id);
    scarta([]);
  }
  /** Mai senza limite: col disco lento restava ferma e chi cancella andava avanti. Undefined = non in tempo, 0 = caduta. */
  const entro = (p: Promise<any>, ms = 2000) => Promise.race([p.catch(() => 0), new Promise<any>(ok => setTimeout(ok, ms))]);
  let inCopia: (() => void) | undefined;   // 27/12: anche ciò che si scrive mentre la pagina si ricarica (l'appunto aperto salva in `pagehide`): era contato fra quelle che «trovi in Copie automatiche», e non c'era
  function fermati(ms: number, resta?: boolean): void {
    // approvata dall'utente il 25/12: solo se l'attesa si sente (all'apertura se n'è già andato mezzo secondo a cercare le altre finestre). La toglie la ricarica
    if (!ferma0 && ms >= 5000) setTimeout(() => avviso('Un’altra finestra sta cancellando i dati da questo dispositivo: aspetta qualche secondo, questa si ricarica da sola.', 0), caricata ? 800 : 300);
    if (!ferma0) conta = caricata;   // fermata mentre si apriva: di chi studia non c'è ancora niente, solo i pacchetti che l'app carica da sé (D: «7 modifiche non salvate», falso)
    if (!ferma0 && ms < 5000 && !resta) spenta = true;   // già cancellati quando lo si scopre (scheda rimasta indietro): niente da salvare, se no i dati di prima tornerebbero
    ferma0 ||= (async () => {
      const fine = Date.now() + 700, scritte = () => entro(Promise.all(Array.from(inCorso)), 700);
      // 27/12: già cancellati, ma ciò che è partito prima di saperlo può essere ancora in volo, e l'appunto aperto è ancora solo a schermo: ci si ricaricava senza aspettarne il rifiuto, e sparivano senza dirlo
      // (il segno in localStorage arriva prima del messaggio, o lo scopre la prima di due scritture). Dopo `lascia` non si scrive più niente: si mette da parte. `await`: serve `ferma0`
      if (spenta) { DB.lascia(); await 0; salvaAperti(); } else {
      fermaTocchi(true); salvaAperti();   // chi cancella aspetta 3 s: un lavoro che scrive senza sosta non lo tiene fermo
      do await scritte(); while (inCorso.size && Date.now() < fine);
      spenta = true; }
      await scritte();
      // ciò che è ancora in coda si tiene da parte finché non si sa com'è finito: la pagina può ricaricarsi prima
      scarta([...daRitentare.values(), ...Array.from(sospesi.keys(), id => rec.get(id)!).filter(Boolean)]); DB.lascia();   // anche le ultime partite, prima dello svuotamento; quelle ancora in coda dopo `lascia` non scrivono niente
    })();
    // uno alla volta: l'annullamento arriva due volte (canale e localStorage), e il secondo ricaricava mentre il primo scriveva ancora
    setTimeout(() => { ferma0 = ferma0!.then(async () => {
      // 25/12: annullata, ma nel frattempo (qui i timer sono lenti: finestra dietro) si è ricominciato: chi cancella non ci aspetta più. A metà decide il suo messaggio; se ha finito non si riscrive niente
      for (const r of daRitentare.values()) if (!scartati.has(r.id)) scartati.set(r.id, r);
      for (let i = 0; i < 5; i++) {   // anche ciò che è nato mentre si scriveva
        const s = DB.segno?.(); if (resta && s?.corso) { scarta([]); return; }
        const l = [...scartati.values()]; if (!resta || s && !s.resta || !l.length) break;
        DB.inPari?.(); const si = await entro(DB.salva(l), 5000), d = DB.segno?.(); if (si !== !!si) break;   // disco che non risponde: si ricarica lo stesso, e alla riapertura si guarda che cosa c'è
        // tolte solo se scritte davvero, e prima che un altro tentativo rileggesse il disco
        if (si && (!d || d.resta)) for (const r of l) if (scartati.get(r.id) === r) scartati.delete(r.id);
      }
      // R44: entra un altro account. Ciò che non si è salvato resta nel cestino di chi l'ha scritto; con «Cancella i dati» si dice soltanto
      const l = [...scartati.values()], io = firma()[1] as string;
      // 27/12: prima nella copia d'emergenza, subito e firmata: se il cestino non fa in tempo (2 s) o non riesce, ce le mette la riapertura; prima sparivano (WebKit in CI). Si riscrive alla fine: qualcosa può
      // essere arrivato nell'attesa. Se l'archivio non risponde decide la riapertura se tenerle; annullata col disco lento, lì rientrano fra i dati
      if (l.length) {
        const e = resta ? 0 : await entro(DB.uno());
        const sua = (r: Rec) => ({ ...intero(r), ...io && { acc: io } });   // scritta nell'attesa, portava già il nome dell'account che entra: UNO non la poteva ripristinare
        if (!e || e.cambio) {   // solo adesso: con «Cancella i dati» qui non deve restare niente
          inCopia = () => { try { localStorage.setItem(K_EMERG, JSON.stringify([...inEmergenza().filter(r => scartati.get(r.id)?.updatedAt !== r.updatedAt), ...contate().map(r => ({ ...sua(r), '~di': firma() }))])); } catch (_) { /* pieno: resta il cestino */ } };
          inCopia(); if (e && io) await entro(CopieLocali.cestino(l.map(sua), true, io).then(messe)); inCopia();
        }
      }
      scarta([]); location.reload();
    }); }, ms);
  }
  /** Anche una scrittura ordinaria può sostituire una copia in attesa di riprova. */
  function scrivi(lista: Rec[]): Promise<void> {
    if (spenta) { if (ferma0) { scarta(lista); inCopia?.(); } return Promise.resolve(); }   // senza `ferma0` è questa la scheda che ha cancellato
    const sostituiti = lista.filter(r => daRitentare.has(r.id)).map(r => JSON.parse(JSON.stringify(r)) as Rec);
    for (const r of sostituiti) daRitentare.set(r.id, r);
    return DB.salva(lista).then(si => {
      esito(lista, si);
      for (const r of sostituiti) if (daRitentare.get(r.id) === r) daRitentare.delete(r.id);
      if (sostituiti.length) aPosto();
    });
  }

  return {
    rec,
    ascolta(f: () => void) { ascoltatori.push(f);return()=>{const i=ascoltatori.indexOf(f);if(i>=0)ascoltatori.splice(i,1);}; },
    notifica,

    /** Checkpoint e conseguenze sincrone del quiz in un'unica transazione IndexedDB.
     * Le scritture fallite restano da ritentare, senza rieseguire gli effetti in memoria. */
    atomico(fai: () => void): Promise<void> {
      if (gruppo) { fai(); return Promise.resolve(); }
      gruppo = new Map(); guastoGruppo = null;
      try { fai(); } catch (e) { console.warn('Transazione quiz interrotta', e); gruppo = null; return Promise.reject(e); }
      for (const [id, r] of gruppo) daRitentare.set(id, r);
      gruppo = null; const g = guastoGruppo as Error | null;
      const lista = Array.from(daRitentare.values());
      if (DB.modo === 'mem') return Promise.reject(new Error('archivio persistente non disponibile'));
      const p = DB.salva(lista).then(si => {
        esito(lista, si);
        const attesa = timerRitenta; for (const r of lista) if (daRitentare.get(r.id) === r) daRitentare.delete(r.id);
        if (attesa) aPosto();
        notifica();
        if (typeof Drive !== 'undefined') Drive.programma();
      });
      traccia(p);   // i record sono già in daRitentare: traccia li copia, avvisa e ritenta
      return g ? p.then(() => { throw g; }) : p;   // gli altri salvataggi restano, ma chi aspetta non deve dire «Salvato»
    },

    async carica(): Promise<void> {
      DB.ascoltaAltre?.(v => {   // ciò che scrive un'altra scheda di quest'app
        if (v.svuota) fermati(v.svuota, v.resta);
        else if (svuoto || spenta) { /* sono i dati che si stanno cancellando: niente ridisegni a metà */ } else if (v.r) this.unisci(restano(v.r), 'unisci', true);   // true: una data futura non si rifà «adesso», se no la correzione dell'altra scheda sembrava più vecchia (rilievo di D, 24/12)
        else if (v.tolti) tolti(v.via || []); else if (v.via) { for (const id of v.via) rec.delete(id); ver++; gen++; notifica(); }
      });
      const parti: Rec[] = [], disco = await DB.apri();
      for (const x of disco) if (x?.type === 'parte' && x.guasto === VERSIONE) guasti.set(x.da.id, x.updatedAt);
      for (const x of disco) {
        if (x?.type === 'parte') { parti.push(x); continue; }
        if (guasti.get(x?.id) === x?.updatedAt) continue;
        const r = riparaRec(x); if (!r) opaco(x); else { ignorato(r); if (!(rec.get(r.id)?.updatedAt! > r.updatedAt)) rec.set(r.id, r); }
      }
      const scadute: Rec[] = [];
      for (const x of parti) {
        const o = x.da as Rec; if (guasti.has(o.id)) { opachi.set(o.id, o); continue; }
        const r = riparaRec(o), via = () => DB.rimuovi(['parte:' + o.id]);
        const superato = rec.get(o.id)?.updatedAt! >= (o.updatedAt || 0);
        if (superato && (r || Date.now() - (x.dal || 0) > 30 * 86400000)) scadute.push(o);
        else if (!r) opaco(o, true); else { rec.set(r.id, r); void DB.salva([r]).then(via).catch(() => 0); }
      }   // una versione nuova dell'app ha imparato a leggerlo
      // in un gruppo solo: una alla volta, oltre i 4 MB le ultime facevano uscire le prime, già tolte da parte
      if (scadute.length) void CopieLocali.cestino(scadute, true).then(ok => ok ? DB.rimuovi(scadute.map(o => 'parte:' + o.id)) : undefined).catch(() => 0);
      ver++;
      // U-004: modifiche rimaste senza conferma all'ultima chiusura → riassorbite (vince la più recente) e riscritte
      try {
        const em = inEmergenza(), altrui = em.filter(r => !diAdesso(r));
        mie = new Map(em.map(x => [x?.id, x?.updatedAt || 0] as [string, number]));   // riassorbite: ora sono di questa scheda
        const nuove = restano(em.filter(diAdesso).map(senzaFirma)).map(x => riparaRec(x)).filter((r): r is Rec => !!r && (!rec.has(r.id) || (r.updatedAt || 0) > (rec.get(r.id)!.updatedAt || 0)));
        for (const r of nuove) { rec.set(r.id, r); daRitentare.set(r.id, r); }
        // di prima della cancellazione: non si rimettono. Si contano (se non l'ha già fatto chi le ha scritte) e, a cambio di account, vanno nel cestino di chi le ha scritte
        const nate = altrui.filter(r => !prima.some(p => p[0] === r.id)); if (nate.length) { daDire += nate.length; prima.push(...nate.map(r => [r.id, r.updatedAt || 0] as [string, number])); }
        const e = altrui.length && await DB.uno(); for (const di of new Set(altrui.map(autore))) { const l = altrui.filter(r => autore(r) === di && (!r['~di'] || e && e.cambio)); if (di && l.length && !messe(await CopieLocali.cestino(l.map(senzaFirma), true, di))) for (const r of l) mie.delete(r.id); }
        if (nuove.length) { ver++; void ritenta(); } else copiaEmergenza();   // toglie ciò che è a posto; quelle che il cestino non ha preso restano, e si riprova alla prossima apertura
      } catch (_) { /* copia illeggibile: la tengo per l'esportazione dal registro */ }
      try {
        const dove = sessionStorage.getItem(K_DOVE), c = prima.length; prima = prima.filter(([id, t]) => !(rec.get(id)?.updatedAt! >= t)); const n = daDire = Math.max(0, daDire + prima.length - c); scarta([]);   // `prima` resta: chi è ancora nella copia non si conta due volte
        // 25/12: resta a schermo, e il conto si toglie, solo quando chi legge lo chiude: si perdeva se questa finestra si ricaricava di nuovo (più tentativi di cancellare) o se era dietro un'altra
        const letto = () => { daDire = 0; prima = []; scarta([]); }, mostra = () => {
          if (document.hidden) { document.addEventListener('visibilitychange', mostra, { once: true }); return; }
          avviso('⚠ ' + n + (n === 1 ? ' modifica non salvata' : ' modifiche non salvate') + ' su questo dispositivo: i dati si stavano cancellando da un’altra finestra.' + (dove ? ' Rientra con l’account di prima: ' + (n === 1 ? 'la' : 'le') + ' trovi in Altro › Dati e backup › Copie automatiche.' : ''), 0, letto, [{ testo: 'Ho capito', fn: letto }]);
        };
        if (n) setTimeout(mostra, 1500);
      } catch (_) { /* privata */ }
      // Primo avvio: categorie e impostazioni di partenza.
      // updatedAt = 1 così, alla prima sincronizzazione, vincono sempre i dati già su Drive.
      if (!rec.has('impostazioni')) {
        const nuovi: Rec[] = predefiniti();
        for (const r of nuovi) if (!rec.has(r.id)) rec.set(r.id, r);
        ver++;
        await DB.salva(nuovi);
      }
      caricata = true;
    },

    /** Tutti i record non eliminati di un tipo, senza le vecchie schede archiviate (VecchieSchede); `interi` = anche quelle, per chi cerca un
     *  record prima di crearlo o conta i giorni passati. */
    tutti<T extends Rec>(type: string, interi = false): T[] {
      // v0.17: indice per tipo, ricostruito solo dopo una modifica (ver). Restituisce sempre una copia.
      if (cacheVer !== ver) { perTipo.clear(); cacheVer = ver; }
      const k = (interi ? type + '*' : type) + (datati(type) ? ymd(new Date()) : ''); let l = perTipo.get(k);   // il giorno: una data oltre domani, domani non lo è più
      if (!l) { const ok = !interi && typeof VecchieSchede !== 'undefined' ? VecchieSchede.filtro(type) : null; l = []; rec.forEach(r => { if (r.type === type && !r.deleted && (!ok || ok(r))) l!.push(letta(r)); }); perTipo.set(k, l); }
      return l.slice() as T[];
    },
    /**
     * v0.17: rimuove le lapidi scadute dei tipi "di servizio" (registro notifiche): non servono più alla
     * sincronizzazione e ingrandirebbero dati.json. I dati dell'utente (eventi, schede…) non si toccano.
     */
    pulisci(): number {
      const via: string[] = [];
      rec.forEach(r => { if (r.deleted && lapideScaduta(r)) via.push(r.id); });
      for (const id of via) { rec.delete(id); daRitentare.delete(id); }
      if (via.length) { ver++; gen++; DB.rimuovi(via); if (typeof Drive !== 'undefined') Drive.programma(); }
      return via.length;
    },
    /**
     * P8 (21/12, proposta 8): lapidi magre. Una lapide eliminata da oltre 30 giorni tiene solo id, tipo, data, deleted, account
     * (acc, per il filtro di Privacy) e «tolto»: il resto pesava in dati.json per sempre. Il record intero va prima nel cestino locale
     * (CopieLocali.cestino); se la copia non riesce non si tocca niente. Esclusi i libri (li ripristina il Cestino della Biblioteca)
     * e i tipi di servizio (li toglie pulisci). updatedAt + 1 ms: la magra vince nella sincronizzazione e dati.json si alleggerisce
     * anche dove l'app è vecchia; due dispositivi che la snelliscono da soli arrivano allo stesso record.
     */
    async snellisci(ora = Date.now()): Promise<number> {
      const l: Rec[] = [];
      rec.forEach(r => { if (r.deleted && !TIPI_INTERI.has(r.type) && !TIPI_SERVIZIO.has(r.type) && (r.updatedAt || 0) < ora - 30 * 86400000
        && Object.keys(r).some(k => !CAMPI_MAGRA.has(k))) l.push(r); });
      if (!l.length || typeof CopieLocali === 'undefined' || !await CopieLocali.cestino(l.map(intero))) return 0;
      const nuovi: Rec[] = [];
      for (const r of l) {
        if (rec.get(r.id) !== r || !r.deleted) continue;   // cambiato mentre si scriveva la copia (unito, ripristinato anche sul posto): resta com'è
        const m: Rec = { id: r.id, type: r.type, updatedAt: (r.updatedAt || 0) + 1, deleted: true };
        if (r.acc) m.acc = r.acc;
        if ((r as RecAcc).tolto) (m as RecAcc).tolto = (r as RecAcc).tolto;   // «account»: il programma del sito può tornare (Studio.importa)
        if ((r as Carta).verso) (m as Carta).verso = (r as Carta).verso;   // Carte.viva
        rec.set(r.id, m); nuovi.push(m);
      }
      if (nuovi.length) { ver++; traccia(scrivi(nuovi), nuovi); notifica(); if (typeof Drive !== 'undefined') Drive.programma(); }
      return nuovi.length;
    },
    /** U-046: quanti record illeggibili sono stati scartati all'avvio. */
    /** Numero di versione dei dati: cambia a ogni salvataggio/unione (per le cache). */
    get ver(): number { return ver; },
    /** U-182 (R22): cambia solo quando dal dispositivo spariscono record (pulizia, svuotamento, dati di un altro account):
     *  la sync allora riscarica dati.json invece di fidarsi di quello che sapeva. */
    get generazione(): number { return gen; },
    /** v0.60: true anche per le lapidi (serve alle migrazioni una tantum: un record eliminato non va ricreato). */
    esiste(id: string): boolean { return rec.has(id); },
    prendi<T extends Rec>(id: string): T | undefined {
      const r = rec.get(id);
      return r && !r.deleted ? letta(r as T) : undefined;
    },
    /** Salva un record aggiornando updatedAt (serve alla sincronizzazione). */
    /** `prima` = il record com'era: serve a dare un'ora ai soli campi cambiati (UnioneCampi). Per le impostazioni la trova da sé. */
    salva(r: Rec, silenzioso = false, prima?: Rec): Promise<void> {
      if (inProva) return Promise.resolve();
      const intatto = ORIGINE.get(r) || ORIGINE.get(rec.get(r.id)!); ORIGINE.delete(r);
      if (!riparaRec(r, 0, true)) return rifiuta(r);
      const grezzo = ORIGINE.get(r);
      const ora = rec.get(r.id), quando = r.updatedAt || 0, era = prima || (r.type === 'impostazioni' ? UnioneCampi.prima(r, ora) : r.type === 'mappa' && ora !== r ? ora : undefined);
      // C-1 (22/12): mai prima della versione che si sta cambiando. Con un dispositivo avanti di 2 minuti (o l'ora rimessa a posto) la correzione
      // nasceva «più vecchia» del record ricevuto e alla sync tornava il testo di prima, anche dopo un'eliminazione. Test: orologi.mjs
      r.updatedAt = Math.max(Date.now(), Math.max(r.updatedAt || 0, rec.get(r.id)?.updatedAt || 0, era?.updatedAt || 0) + 1);
      if (r.type === 'appunto') UnioneParti.segna(r as Appunto, ora as Appunto, quando, Privacy.idDispositivo() + (DB.sigla || ''));   // 23/12 (C4-3)
      else if (era) r.type === 'mappa' ? UnioneParti.segnaMappa(r as MappaRec, era as MappaRec) : UnioneCampi.segna(r, era);
      // v0.44 privacy: ogni dato porta l'account a cui appartiene (serve a non mescolare mai gli account)
      try { const em = (typeof Drive !== 'undefined' && Drive.stato.email) || JSON.parse(localStorage.getItem('imc-email') || '""'); if (em) (r as any).acc = String(em).toLowerCase(); } catch (_) { /* */ }
      if (intatto || grezzo) {   // il campo che qui non si legge viaggia intatto, anche in una lapide (Elimina, poi Annulla)
        let m: unknown = r; persi = 0; for (const o of [grezzo, intatto]) if (o) m = riporta(o, perLaVista(o), m);
        ORIGINE.set(r, m as Rec); const c = persi; if (c) perLaVista(m as Rec);   // quante parti illeggibili c'erano, e quante ne restano
        if (persi < c && intatto) void CopieLocali.cestino([copiaRec(intatto)], true);   // la modifica ha coperto proprio ciò che non si leggeva: l'originale resta nel cestino locale
      }
      rec.set(r.id, r); ver++;
      const b = copiaRec(intero(r)); if (gruppo) { gruppo.set(r.id, b); return Promise.resolve(); }
      buone.set(r.id, b); const p = traccia(accoda(r.id).finally(() => { if (buone.get(r.id) === b) buone.delete(r.id); }), [r]);   // v0.56.1: promise risolta solo a transazione IndexedDB completata (oncomplete)
      if (!silenzioso) notifica(); // silenzioso: non ridisegna (es. mentre scrivi la nota del giorno)
      if (typeof Drive !== 'undefined') Drive.programma();
      if (typeof GCal !== 'undefined' && (r.type === 'evento' || r.type === 'task')) GCal.programma();
      return p;
    },
    /** U-004: modifiche in attesa di essere salvate e nuovo tentativo a richiesta. */
    get nonSalvati(): number { return daRitentare.size; },
    /** I dati sono stati svuotati da un'altra finestra: questa sta mettendo al sicuro le modifiche, poi si ricarica da sé. */
    get fermo(): boolean { return !!ferma0; },
    inAttesa: (id: string): boolean => daRitentare.has(id),
    ritenta,
    /** v0.56.1: si risolve quando tutte le scritture IndexedDB avviate finora sono confermate (oncomplete). */
    scritto(): Promise<void> { return Promise.all(Array.from(inCorso)).then(() => undefined); },
    /** Eliminazione "morbida": il record resta come lapide per la sync. */
    elimina(id: string): void {
      const r = rec.get(id);
      if (!r) return;
      r.deleted = true;
      this.salva(r);
    },
    /** Il testo di un altro dispositivo che `resta` non contiene: un appunto a parte (C4-1, C4-3). true = creato. */
    altraVersione(resta: Appunto, sua: Appunto): boolean { const l = altre(resta, UnioneParti.tutta(sua, resta) ? null : UnioneParti.copiaDa(sua)); if (l.length) { traccia(scrivi(l), l); notifica(); } return l.some(x => !x.deleted); },
    /** Unisce record esterni (backup/Drive): vince l'updatedAt più recente.
     *  U-007 (D16): `ripristina` riporta il record del backup anche sopra uno più recente; `mancanti` rimette solo ciò che qui
     *  manca o è eliminato. Il record prende updatedAt = ora, così vince anche nella sincronizzazione; con `mancanti` solo se qui era eliminato. */
    unisci(esterni: Rec[], modo: 'unisci' | 'mancanti' | 'ripristina' = 'unisci', sync = false): number {
      let inviato: number | undefined; const cambiati: Rec[] = [], coperte: Rec[] = [], spostate: Memoria[] = [], piani = new Map<string, Rec>();   // piani: com'erano qui prima, per AdattaPiano.dopoUnione
      const ora = Date.now(), limite = sync ? 0 : ora + 86400000;   // U-045: in un file importato una data oltre domani torna adesso. Nella sync no (24/12): rifatta a ogni lettura, la versione vecchia vinceva sempre su chi l'aveva corretta
      const senzaData = (r: Rec) => JSON.stringify({ ...r, updatedAt: 0, acc: 0 });
      const prima = esterni.length >= 20 && modo !== 'ripristina' && typeof CopieLocali !== 'undefined' ? tutto() : null;   // P0-5: fotografia per la copia «prima dell'unione»; quella del ripristino la fa chi lo chiede (07-backup.ts)
      // 02/01/2027 (D): un record che non si riesce a unire non ferma gli altri (prima la sincronizzazione si fermava lì per sempre). Per quello «vince l'ultimo» (`secco`), chi perde va nel cestino locale e il tipo nel Registro
      const uno = (x: Rec, secco = false): void => {
        const y = (x as Rec | null)?.type === 'parte' ? x.da as Rec : x;   // da un'altra scheda, o da un file di backup
        let e = riparaRec(y, limite);
        if (!e) { opaco(y); return; }
        if (guasti.get(e.id) === e.updatedAt) return;   // Drive riporta la versione appena messa da parte
        const g = guasti.has(e.id) && e.updatedAt > guasti.get(e.id)! ? opachi.get(e.id) : null;   // cambiato o eliminato altrove: quella da parte ha finito, passa nel cestino
        if (g) { guasti.delete(g.id); opachi.delete(g.id); void CopieLocali.cestino([g], true).then(ok => ok ? DB.rimuovi(['parte:' + g.id]) : undefined).catch(() => 0); }
        ignorato(e);
        if (e.deleted && lapideScaduta(e) && !rec.has(e.id)) return;   // v0.17: lapidi vecchie già ripulite
        const mio = rec.get(e.id), fondi = modo === 'unisci' && !secco; if (mio && e.type === 'pacchetto') piani.set(e.id, mio);
        if (modo === 'unisci' && mio && mio.updatedAt === e.updatedAt && JSON.stringify(mio) === JSON.stringify(e)) return;   // quasi tutti, a ogni lettura intera
        // v0.48: statistiche per domanda = contatore per dispositivo (si sommano, non vince l'ultimo), in ogni modo
        const um = fondi || e.type === 'statq' && !secco ? fondiRec(mio, e) : null;
        // 22/12: ripassi (UnioneMem), libri (UnioneLibro), impostazioni e schede fatte (UnioneCampi) cambiati su due dispositivi si uniscono; lapidi e account diversi: «vince l'ultimo»
        if (modo === 'unisci' && mio && e.type === 'memoria' && !e.deleted !== !mio.deleted && !(e.acc && mio.acc && e.acc !== mio.acc)) spostate.push(copiaRec(mio.deleted ? e : mio) as Memoria);   // 24/12: forse la carta ha cambiato id (Carte.ricuci)
        if (um && e.type === 'appunto' && !um.deleted) {   // 23/12 (C4-3): lo stesso testo scritto su due dispositivi: quello che non resta diventa un appunto a parte
          const l = altre(um as Appunto, UnioneParti.copia(mio as Appunto, e as Appunto)); cambiati.push(...l);
          if (l.some(x => !x.deleted) && typeof avviso === 'function') avviso('«' + (mio as Appunto).titolo.slice(0, 40) + '» era cambiato su due dispositivi. Ho tenuto tutto: l’altra versione è negli Appunti.', 10000);
        }
        if (um) { if (!StatQC.uguali(um, mio)) { rec.set(e.id, um); cambiati.push(um); ver++; } return; }
        // L-A (21/12): la lezione si unisce schermata per schermata (UnioneLz), non «vince l'ultimo» sul record intero: la PWA che
        // salvava solo la posizione cancellava le schermate scritte in Claude. Come per aiutiVisti, +1 ms rispedisce l'unione.
        if (fondi && mio && e.type === 'lezione' && mio.type === 'lezione') {
          const nuovo = (e.updatedAt === mio.updatedAt ? StatQC.scelta(mio, e) : (e.updatedAt || 0) > (mio.updatedAt || 0) && e) === e, u = UnioneLz.unisci((nuovo ? e : mio) as LezioneRec, (nuovo ? mio : e) as LezioneRec);
          const pari = e.updatedAt === mio.updatedAt && !e.deleted && !mio.deleted && !(e.acc && mio.acc && e.acc !== mio.acc), r = u || pari ? StatQC.riparti((u || (nuovo ? e : mio)) as Rec, e) : mio;
          if (r !== mio) { rec.set(e.id, r); cambiati.push(r); ver++; return; }
        }
        // 23/12: stessa data, contenuto diverso. Capita a due dispositivi indietro con l'orologio (tutti e due scrivono «ricevuta + 1»): ognuno teneva il suo per sempre.
        // Vince la stessa copia ovunque: quella non eliminata, poi un ordine fisso. Se è quella di qui prende +1 (riparti), se no non ripartirebbe
        if (modo === 'unisci' && mio && mio.updatedAt === e.updatedAt && !(e.acc && mio.acc && e.acc !== mio.acc)) {
          const w = StatQC.scelta(mio, e), via = w === mio ? e : mio;
          if (w) {
            const r = StatQC.riparti(w, e), o = ORIGINE.get(w); if (o) ORIGINE.set(r, o); rec.set(e.id, r); cambiati.push(r); ver++;
            if (!via.deleted) coperte.push(copiaRec(intero(via)));   // qui resta una copia intera: la correzione dell'altra si ritrova nel cestino
          }
          return;
        }
        if (secco && mio && senzaData(mio) !== senzaData(e)) { const p = e.updatedAt > mio.updatedAt ? mio : e; if (!p.deleted) coperte.push(copiaRec(intero(p))); }
        const forza = modo === 'ripristina' ? !mio || senzaData(mio) !== senzaData(e) : modo === 'mancanti' ? (!mio || !!mio.deleted) && !e.deleted : false;
        // 22/12: con «mancanti» la data di adesso solo sopra una lapide di qui. Su un dispositivo vuoto, prima della prima sync, un backup vecchio
        // vinceva sui dati più nuovi di Drive e li sovrascriveva anche lì: ciò che qui non c'è mai stato tiene la sua data
        if (forza && (mio || modo === 'ripristina')) { e.updatedAt = Math.max(ora, (mio?.updatedAt || 0) + 1); delete (e as Memoria).sp; }   // +1: un dispositivo con l'orologio avanti non annulla il ripristino
        if (forza && mio && e.type === 'appunto' && mio.type === 'appunto') UnioneParti.segna(e as Appunto, mio as Appunto, 0, Privacy.idDispositivo() + (DB.sigla || ''));   // la versione rimessa vince anche altrove
        if (modo === 'ripristina') e = UnioneCampi.notifiche(e, mio);
        // 24/12: una versione datata oltre domani vince su una con la data giusta, e può coprire una correzione vera (due copie già diverse): quella resta nel cestino. Solo se qui è cambiata dopo l'ultimo invio (D): se no è la versione da cui l'altro è partito, e «Ripristina tutto» la rimetterebbe sopra la nuova. Un piano no: le spunte le riporta PianiAI.dopoUnione
        if (sync && mio && !mio.deleted && (e as Rec & { contenuto?: { tipo?: string } }).contenuto?.tipo !== 'piano' && e.updatedAt > ora + 864e5 && mio.updatedAt <= ora + 864e5 && mio.updatedAt > (inviato ??= typeof Drive === 'undefined' ? 0 : Drive.ultimoInvio()) && senzaData(mio) !== senzaData(e)) coperte.push(copiaRec(intero(mio)));
        if (modo === 'unisci' ? !mio || (e.updatedAt || 0) > (mio.updatedAt || 0) : forza) { rec.set(e.id, e); cambiati.push(e); ver++; }
      };
      for (const x of esterni) try { uno(x); } catch (e) {
        Registro.errore('sync', Object.assign(new Error('unione non riuscita: ' + x?.type), { stack: (e as Error).stack }), 'avviso');
        try { uno(x, true); } catch (_) { opaco(x); }
      }
      if (coperte.length && typeof CopieLocali !== 'undefined') void CopieLocali.cestino(coperte, true);   // tutte insieme: ogni scrittura rilegge e ricomprime l'intero cestino
      if (prima && cambiati.length >= 20) CopieLocali.primaDiUnire(JSON.stringify(prima), prima.filter(r => !r.deleted).length);
      if (cambiati.length) { traccia(scrivi(cambiati), cambiati); notifica(); if (typeof Carte !== 'undefined') Carte.corrette(cambiati); if (typeof PianiAI !== 'undefined') PianiAI.dopoUnione(cambiati, piani, modo); }
      if (modo === 'unisci' && cambiati.length + spostate.length && typeof Carte !== 'undefined') Carte.ricuci([...spostate, ...cambiati]);
      return cambiati.length;
    },
    esporta(): Rec[] { return Array.from(rec.values()); },
    /** P0-4: come esporta più i record messi da parte (opachi), per ciò che riscrive i dati altrove: Drive e backup. */
    esportaTutto: () => tutto(),
    /** Solo per il file di backup: le versioni da parte che un record di qui, più nuovo, terrebbe fuori da esportaTutto. */
    /** R2: esegue `f` come se i record `ids` non ci fossero, senza salvare niente. Serve a trovare quello che fa cadere una schermata. */
    senza(ids: Set<string>, f: () => void): boolean {
      const tutti = Array.from(rec), era = inProva; inProva = true;
      for (const id of ids) rec.delete(id); ver++;
      try { f(); return true; } catch (_) { return false; }
      finally { rec.clear(); for (const [id, r] of tutti) rec.set(id, r); ver++; inProva = era; }
    },
    /** R2: le prove lavorano su copie. Una schermata che cade a metà di una modifica non lascia segni nei record veri. */
    suCopie<T>(f: () => T): T {
      const tutti = Array.from(rec); inProva = true;
      for (const [id, r] of tutti) rec.set(id, copiaRec(r)); ver++;
      try { return f(); } finally { rec.clear(); for (const [id, r] of tutti) rec.set(id, r); ver++; inProva = false; }
    },
    /** R2: mette da parte un record leggibile che fa cadere una schermata. Resta su Drive e nel backup, com'è. */
    async guasta(id: string): Promise<void> {
      const r = rec.get(id); if (!r) return; const o = intero(r);
      rec.delete(id); opachi.set(id, o); guasti.set(id, o.updatedAt); ver++; gen++;
      await DB.salva([{ ...involucro(o), guasto: VERSIONE }]);
    },
    daParte: (): Rec[] => Array.from(guasti.keys()).flatMap(i => rec.has(i) ? [] : opachi.get(i) || []),
    /** «Rimetti»: il record torna, si riprova. */
    async rimetti(id: string): Promise<void> {
      const o = opachi.get(id), r = o && riparaRec(o); if (!r || !guasti.has(id)) return;
      opachi.delete(id); guasti.delete(id); rec.set(id, r); ver++; gen++; await DB.salva([r]); await DB.rimuovi(['parte:' + id]); notifica();
    },
    /** Id dei record da parte di un altro account (Privacy.primaDiUnire): esportaTutto li manderebbe nel Drive sbagliato. */
    daParteAltrui: (e: string): string[] => Array.from(opachi.values()).filter(o => o.acc && o.acc !== e).map(o => o.id),
    superate: (): Rec[] => Array.from(opachi.values()).filter(o => rec.get(o.id)?.updatedAt! >= (o.updatedAt || 0)).map(involucro),
    get opachi(): number { let n = 0; for (const id of opachi.keys()) if (!rec.has(id)) n++; return n; },
    /** v0.44: cancella TUTTI i dati locali di questo dispositivo (quelli su Drive restano dove sono). */
    /** 25/12 (6g.1.ab): `seSi` si chiede all'ultimo, con le altre schede già ferme e il disco riletto (ciò che hanno scritto può non essere arrivato qui): fra il sì e la cancellazione non c'è nessuna attesa.
     *  Con un no non si cancella niente e torna false. `poi`: chi chiama ricarica la pagina; da qui non si salva più niente (un timer, un foglio): sarebbe dell'account di prima. */
    async svuotaLocale(seSi?: () => boolean, poi: boolean | 'cambio' = false): Promise<boolean> {
      if (typeof document !== 'undefined') { fermaTocchi(true); try { if (seSi) salvaAperti(); return await this.svuotaFermi(seSi, poi); } finally { fermaTocchi(false); } }   // 25/12: anche l'appunto aperto conta nell'ultimo controllo
      return this.svuotaFermi(seSi, poi);
    },
    async svuotaFermi(seSi?: () => boolean, poi: boolean | 'cambio' = false): Promise<boolean> {
      const segno = DB.segno?.() || null, epoca = DB.epoca;
      const nonSvuotato = (): never => { const m = 'I dati su questo dispositivo NON sono stati cancellati. Riprova.'; avviso('⚠️ ' + m, 10000); throw new Error(m); };
      svuoto = true; DB.segna?.(undefined, true); DB.annuncia?.({ svuota: 5000 }); await DB.soli?.();   // prima le altre schede smettono di scrivere
      if (seSi) {
        const disco = DB.modo === 'idb' ? await DB.recinta(undefined, poi === 'cambio').then(() => DB.apri()).catch(() => null) : [], nuovi = disco?.filter(r => r.type !== 'parte' && !opachi.has(r.id) && !(rec.get(r.id)?.updatedAt! >= (r.updatedAt || 0)));
        if (nuovi?.length) this.unisci(nuovi, 'unisci', true);
        if (!disco || !seSi()) { await DB.recinta?.(epoca).catch(() => 0); DB.rinuncia?.(segno); svuoto = false; notifica(); if (!disco) nonSvuotato(); return false; }   // un disco che non si legge è un errore, non un «no»: chi riprova girerebbe a vuoto
      }
      if (poi) spenta = true;
      DB.segna?.(undefined, true, true);   // una scheda che non ha finito in tempo da qui in poi non scrive più: lo rilegge dentro ogni sua scrittura
      const era = Array.from(rec), p = predefiniti(); rec.clear(); for (const r of p) rec.set(r.id, r);
      ver++; gen++;
      try { await DB.svuota(p, poi === 'cambio'); daRitentare.clear(); opachi.clear(); copiaEmergenza('tutti'); segnalaNonSalvati(); if (typeof document !== 'undefined') chiudiAperti(); }
      catch (_) { if (poi) spenta = false;   // sul disco non è cambiato niente: nemmeno qui, e si dice (prima «Cancella i dati» falliva in silenzio); il motivo tecnico è nel Registro
        for (const [id, r] of era) rec.set(id, r); ver++; gen++;
        nonSvuotato();
      }
      finally { DB.segna?.(); DB.annuncia?.({ svuota: 1 }); svuoto = false; notifica(); }
      return true;
    },
    /** v0.44: rimuove davvero dal dispositivo (senza lapide) i record indicati. */
    async togliLocale(ids: string[]): Promise<void> { const via = ids.concat(ids.map(i => 'parte:' + i)); DB.segna?.(via); for (const id of ids) { rec.delete(id); daRitentare.delete(id); opachi.delete(id); } copiaEmergenza(ids); ver++; gen++; await DB.rimuovi(via); DB.segna?.(via); notifica(); },   // due segni: una scheda aperta in mezzo li ha riletti
  };
})();

// ---------- v0.48 (BP1 §5.1): StatQ come PN-counter ----------
// c[dispositivo] = { n, ok, xn, xok }: risposte e giuste date su quel dispositivo; xn/xok = quelle annullate.
// Unione: per dispositivo e per campo il massimo (commutativa, associativa, idempotente); n/ok si ricalcolano come somma
// e restano nel record per i client 0.44. Un record senza `c` (scritto da 0.44) si unisce come prima (vince il più recente)
// e al primo tocco riparte da c = { legacy: { n, ok } }.
type ContoQ = { n: number; ok: number; xn: number; xok: number };
const StatQC = {
  /** Risposte date in tutto, anche quelle poi annullate. */
  date(r: any): number { return Object.values<any>(StatQC.conti(r)).reduce((n, y) => n + (y.n || 0), 0); },
  /** Il voto della risposta data all'istante `ts` è cambiato (null = annullata): resta scritto, così vale anche dopo l'unione con una copia che ha ancora quello vecchio. */
  corretta(r: any, ts: string, ok: boolean | null): void { const v = { ...r.vc, [ts]: [(r.vc?.[ts]?.[0] || 0) + 1, ok] }; r.vc = Object.fromEntries(Object.keys(v).sort().slice(-30).map(k => [k, v[k]])); },
  /** 02/01: il conto di un dispositivo è rovinato: vale ciò che manca al totale, così l'unione con una copia sana (il massimo) non conta due volte. Solo se è uno: con due non si sa a chi tocca. */
  sana(r: StatQ): void {
    const c = r.c || {}, g = Object.keys(c).filter(k => c[k].n === undefined), t = { ...r }; if (g.length !== 1) return;
    StatQC.ricalcola(t); c[g[0]] = { n: Math.max(0, (r.n || 0) - t.n), ok: Math.max(0, (r.ok || 0) - t.ok), xn: 0, xok: 0 };
  },
  conti(r: any): Record<string, ContoQ> { if (!r.c) r.c = { legacy: { n: r.n || 0, ok: r.ok || 0, xn: 0, xok: 0 } }; return r.c; },
  mio(r: any, dev: string): ContoQ { const c = StatQC.conti(r); return c[dev] = Object.assign({ n: 0, ok: 0, xn: 0, xok: 0 }, c[dev]); },
  ricalcola(r: any): void {
    let n = 0, ok = 0; for (const k in r.c || {}) { const x = r.c[k]; n += (x.n || 0) - (x.xn || 0); ok += (x.ok || 0) - (x.xok || 0); }
    r.n = Math.max(0, n); r.ok = Math.max(0, Math.min(ok, r.n));
  },
  canon(x: any): any { return x && typeof x === 'object' && !Array.isArray(x) ? Object.keys(x).sort().reduce((o: any, k) => { o[k] = StatQC.canon(x[k]); return o; }, {}) : x; },
  uguali(a: any, b: any): boolean { return a === b || JSON.stringify(StatQC.canon(a)) === JSON.stringify(StatQC.canon(b)); },
  /** Fra due copie con la stessa data, la stessa ovunque: quella non eliminata, poi un ordine fisso che non dipende dall'ordine dei campi né dall'account. null = stesso contenuto. */
  scelta<T extends Rec>(a: T, b: T): T | null { const v = (r: Rec) => (r.deleted ? '0' : '1') + JSON.stringify(StatQC.canon({ ...r, acc: 0 })), x = v(a), y = v(b); return x === y ? null : x > y ? a : b; },
  /** 02/01 (D): com'è un record per chi lo legge: un campo vuoto o nullo vale come uno che manca, perché la porta (riparaRec) e le unioni li aggiungono. Lo zero no: «risposta 0» è la prima opzione, non «nessuna risposta». */
  magro: (r: unknown): string => JSON.stringify(r, (_, x) => x === null || x === '' ? undefined : typeof x !== 'object' ? x : !Object.keys(x).length ? undefined : Array.isArray(x) ? x : Object.fromEntries(Object.entries(x).sort((a, b) => a[0] < b[0] ? -1 : 1))),
  /** Due copie che dicono la stessa cosa: resta la più recente, con la SUA data. Prima l'unione la alzava di 1 ms, e chi eliminava con l'orologio indietro perdeva: il libro tornava. null = sono diverse.
   *  Nelle impostazioni no: lì un campo vuoto non vale come uno che manca. */
  stesse<T extends Rec>(a: T & { acc?: string }, b: T & { acc?: string }): T | null {
    return a.type === 'impostazioni' || a.acc && b.acc && a.acc !== b.acc || StatQC.magro({ ...a, updatedAt: 0, acc: 0 }) !== StatQC.magro({ ...b, updatedAt: 0, acc: 0 }) ? null : b.updatedAt === a.updatedAt ? StatQC.scelta(a, b) || a : b.updatedAt > a.updatedAt ? b : a;
  },
  /** 22/12: r = ciò che esce dall'unione, b = la copia arrivata. Se r è diverso ma non più nuovo di b (due dispositivi sincronizzati nello stesso momento:
   *  il secondo ha coperto il file del primo), +1 ms: se no la modifica restava solo qui finché non si salvava altro. */
  riparti<T extends Rec>(r: T, b: Rec): T { return (r.updatedAt || 0) > (b.updatedAt || 0) || StatQC.uguali(r, b) ? r : { ...r, updatedAt: (b.updatedAt || 0) + 1 }; },
  /** null = unione classica (manca `c` da una parte, o lapide). */
  unisci(a: any, b: any): any {
    if (!a.c || !b.c || a.deleted || b.deleted) return null;
    const chiave = (r: any) => JSON.stringify(StatQC.canon([r.ultima || '', !!r.esito, r.scelte || null, r.sk || '']));
    // 24/12: vale la copia con la risposta più recente (`tl`), non quella salvata per ultima: correggere una chiave non cancella ciò che si è risposto altrove. `vc`: voti corretti dopo.
    // Se una delle due ha risposte date con l'app di prima (`tn` non torna con i conteggi) vale la regola di prima, l'ultima salvata
    const vc: Record<string, [number, boolean | null]> = { ...a.vc }; for (const k in b.vc) if (!(vc[k]?.[0] >= b.vc[k][0])) vc[k] = b.vc[k];
    const tl = (r: any) => r.tu && vc[r.tu]?.[1] !== null ? r.tl || 0 : 0, nuove = [a, b].every(r => r.tn === StatQC.date(r));
    const vince = nuove && tl(a) !== tl(b) ? (tl(a) > tl(b) ? a : b) : (a.updatedAt || 0) !== (b.updatedAt || 0) ? ((a.updatedAt || 0) > (b.updatedAt || 0) ? a : b) : (chiave(a) >= chiave(b) ? a : b);
    const c: Record<string, ContoQ> = {};
    for (const k of Array.from(new Set(Object.keys(a.c).concat(Object.keys(b.c)))).sort()) {
      const x = a.c[k] || {}, y = b.c[k] || {}, m = (f: string) => Math.max(x[f] || 0, y[f] || 0);
      c[k] = { n: m('n'), ok: m('ok'), xn: m('xn'), xok: m('xok') };
    }
    const r = { ...vince, c, updatedAt: Math.max(a.updatedAt || 0, b.updatedAt || 0) }; StatQC.ricalcola(r); if (nuove) r.tn = StatQC.date(r);
    for (const k of Object.keys(vc).sort()) { r.vc = vc; const ok = vc[k][1], t = (r.confidenceLog || []).find((x: any) => x.ts === k); if (t && t.corretto !== ok) Rigioco.rigioca(r, k, ok); if (r.tu === k && ok !== null) r.esito = ok; }
    return r;
  },
};

// ---------- L-A (21/12): lezione unita schermata per schermata ----------
// Nella lezione il contenuto cresce soltanto: testi che si riempiono, livelli in `altri`, domande scritte una volta, varianti, risposte.
// L'unione tiene tutto quello che una copia ha e l'altra no; il vincitore (updatedAt) decide posizione, livello mostrato e, tra due
// versioni della stessa domanda, conta di più quella con più risposte. Domande nate su due dispositivi senza testi in comune = due
// generazioni indipendenti: resta una sola serie (quella con più risposte), niente doppioni, più le domande dell'altra a cui si è GIÀ RISPOSTO (scelta dell'utente, 31/12). Lapidi e account diversi: «vince l'ultimo».
const UnioneLz = {
  ogg: (x: unknown): x is Rec => !!x && typeof x === 'object' && !Array.isArray(x),
  arr: (x: unknown): unknown[] => (Array.isArray(x) ? x : []),
  lista: <T>(x: unknown): T[] => UnioneLz.arr(x).filter(UnioneLz.ogg) as unknown as T[],
  chiave: (s: SchermataLezione) => String(s.concetto || '').trim().toLowerCase() + '|' + UnioneLz.arr(s.pagine).join(','),
  scritte: (l: SchermataLezione[]) => l.filter(s => s.testo).length,
  risposte: (l: DomandaLezione[]) => l.reduce((n, d) => n + UnioneLz.arr(d.esiti).length, 0),
  tm: (s: SchermataLezione) => (s.modello ? { testo: s.testo, modello: s.modello } : { testo: s.testo }),
  domanda(v: DomandaLezione, a: DomandaLezione): DomandaLezione {
    // 23/12: una risposta annullata conta come data, se no la copia che l'ha ancora la riporterebbe; a parità vale chi ha annullato
    const g = (d: DomandaLezione) => d.annulli || 0, n = (d: DomandaLezione) => UnioneLz.arr(d.esiti).length + g(d), b = n(a) > n(v) || n(a) === n(v) && g(a) > g(v) ? a : v, o = b === v ? a : v, r = { ...b, ...o, ...b };   // chiavi nell'ordine di chi vince: se cambia solo l'ordine, i dispositivi si riscrivono senza fine (D, 31/12)
    if (o.ripara && !b.ripara) { r.ripara = o.ripara; if (o.rmod) r.rmod = o.rmod; }
    if ((o.inviati || 0) > (b.inviati || 0)) r.inviati = o.inviati;
    return r;
  },
  /** N89 (31/12, rimedio di D): le domande nate con la copia. Quella di un'altra generazione tenuta perché ci si è risposto (`tenuta`) non dice che le due copie sono parenti: se no un terzo dispositivo
   *  con la copia vecchia faceva rientrare tutte le sue. */
  nate: (l: DomandaLezione[]) => l.filter(d => !d.tenuta),
  /** Le domande della copia che vince più quelle tenute e già risposte dell'altra (una risposta data non si butta mai: scelta dell'utente, 31/12; anche annullata, se no una terza copia riportava la risposta); la stessa in tutte e due si unisce, con la risposta. */
  tieni(b: DomandaLezione[], o: DomandaLezione[]): DomandaLezione[] {
    const l = b.map(d => { const x = o.find(y => y.q === d.q); if (!x) return d; const z = UnioneLz.domanda(d, x); if (!d.tenuta) delete z.tenuta; return z; }).concat(o.filter(d => (d.tenuta || UnioneLz.arr(d.esiti).length || d.annulli) && !b.some(y => y.q === d.q)).map(d => ({ ...d, tenuta: 1 })));
    return UnioneLz.nate(l).concat(l.filter(d => d.tenuta).sort((x, y) => x.q < y.q ? -1 : 1));   // in fondo, in ordine fisso: lo stesso esito in qualunque ordine si sincronizzi
  },
  domande(v: DomandaLezione[], a: DomandaLezione[]): DomandaLezione[] {
    if (!a.length) return v;
    if (!v.length) return a;
    const qa = new Map(a.map(d => [d.q, d] as [string, DomandaLezione]));
    const nv = UnioneLz.nate(v), na = UnioneLz.nate(a); if (nv.length && na.length && !nv.some(d => na.some(x => x.q === d.q))) return UnioneLz.risposte(na) > UnioneLz.risposte(nv) ? UnioneLz.tieni(a, v) : UnioneLz.tieni(v, a);
    const r = v.map(d => (qa.has(d.q) ? UnioneLz.domanda(d, qa.get(d.q)!) : d)), qs = new Set(v.map(d => d.q));
    a.forEach((d, k) => { if (qs.has(d.q)) return; qs.add(d.q); r.splice(k ? r.findIndex(x => x.q === a[k - 1].q) + 1 : 0, 0, d); });   // al suo posto: la variante dopo la sua domanda
    return r;
  },
  /** M1 (23/12): correzioni accettate dallo studente, riapplicate a ogni unione: una copia vecchia che arriva dopo non riporta l'errore.
   *  Le due copie si correggono prima di confrontarle; stesso elenco e stesso ordine ovunque, riapplicarle non cambia niente. */
  correzioni(...l: unknown[]): CorrLezione[] {
    const m = new Map(l.flatMap(x => UnioneLz.lista<CorrLezione>(x)).map(c => [JSON.stringify([c.t, c.via, c.da, c.a, c.d, c.n]), c] as [string, CorrLezione]));
    return [...m].sort((x, y) => x[1].t - y[1].t || (x[0] < y[0] ? -1 : 1)).map(x => x[1]);
  },
  /** Le correzioni che valgono: fuori quelle annullate (`via` = `t` dell'annullata); per la stessa frase o domanda vale la più recente, e chi ha già
   *  il testo di una più vecchia passa a quello. */
  attive(x: unknown): CorrLezione[] {
    const cc = UnioneLz.lista<CorrLezione>(x), via = new Set(cc.map(c => c.via)), l = cc.filter(c => !c.via && !via.has(c.t) && (c.da && c.a || c.d && c.n)), k = (c: CorrLezione) => c.da || '?' + c.d!.q, u = new Map(l.map(c => [k(c), c] as [string, CorrLezione]));
    return l.flatMap(c => { const z = u.get(k(c))!; return z === c ? [c] : c.da ? [{ ...z, da: c.da }, { ...z, da: c.a }] : [{ ...z, d: c.n }]; });
  },
  /** Le correzioni su un testo; riapplicarle non cambia niente. */
  frasi: (x: string, l: CorrLezione[]) => l.reduce((y, c) => c.da && c.a && y.includes(c.da) && !(c.a.includes(c.da) && y.includes(c.a)) ? y.split(c.da).join(c.a) : y, x),
  stessa: (x: DomCor, y: DomCor) => x.q === y.q && x.giusta === y.giusta && (x.spieg || '') === (y.spieg || ''),
  /** Domanda con un altro contenuto. L'ultima risposta si rilegge con la soluzione nuova. */
  volta(x: DomandaLezione, a: DomCor): DomandaLezione {
    const e = UnioneLz.arr(x.esiti) as number[], r = { ...x, ...a, scelta: !a.opts || !x.scelta || a.opts.includes(x.scelta) ? x.scelta : undefined };
    if (a.opts && x.scelta && e.length) r.esiti = [...e.slice(0, -1), +(x.scelta === a.giusta)];
    return r;
  },
  correggi(s: SchermataLezione, tutte: CorrLezione[]): SchermataLezione {
    const cc = UnioneLz.attive(tutte), via = tutte.filter(c => c.via).map(c => ({ c, l: tutte.filter(x => x.t === c.via) }));
    // annullata: torna il testo di prima, conservato (non la sostituzione al contrario, che guasterebbe un livello già giusto)
    const f = (x: string) => UnioneLz.frasi(via.reduce((y, { c, l }) => (UnioneLz.arr(c.testi) as string[]).find(p => UnioneLz.frasi(p, l) === y) ?? y, x), cc);
    const r = { ...s, testo: f(s.testo || '') };
    if (UnioneLz.ogg(s.altri)) r.altri = Object.fromEntries(Object.entries(s.altri!).map(([k, x]) => [k, { ...x!, testo: f(x!.testo) }]));
    r.domande = UnioneLz.lista<DomandaLezione>(s.domande).map(d => {
      let x = d.ripara ? { ...d, ripara: f(d.ripara) } : d;
      for (const { c, l } of via) for (const p of UnioneLz.lista<DomandaLezione>(c.dom)) if (l.some(z => z.n && z.d?.q === p.q && UnioneLz.stessa(x, z.n))) {
        const { q, giusta, opts, spieg } = p, n = UnioneLz.arr(p.esiti).length;
        x = { ...UnioneLz.volta(x, { q, giusta, opts, spieg }), ...(n === UnioneLz.arr(x.esiti).length ? { scelta: p.scelta, esiti: p.esiti } : {}) };   // risposte date dopo: restano
      }
      for (const { d: da, n: a } of cc) if (da && a && da.q === x.q && !UnioneLz.stessa(x, a)) x = UnioneLz.volta(x, a);
      return x;
    });
    return r;
  },
  schermata(v: SchermataLezione, a: SchermataLezione): SchermataLezione {
    const cc = UnioneLz.correzioni(v.corr, a.corr); if (cc.length) { v = { ...UnioneLz.correggi(v, cc), corr: cc }; a = UnioneLz.correggi(a, cc); }
    // N84.a (31/12): due generazioni indipendenti (nessuna domanda né testo in comune; una può non averle ancora, le domande nascono dopo il testo): domande e testi vengono dalla stessa copia, se no si leggeva il testo di una con le domande dell'altra
    const tv = UnioneLz.lista<DomandaLezione>(v.domande), ta = UnioneLz.lista<DomandaLezione>(a.domande), dv = UnioneLz.nate(tv), da = UnioneLz.nate(ta), b = da.length && (!dv.length || UnioneLz.risposte(da) > UnioneLz.risposte(dv)) ? a : v, ja = JSON.stringify({ ...a, domande: da });
    if (v.testo && a.testo && (dv.length || da.length) && ![...dv.map(d => d.q), v.testo, ...Object.values(v.altri || {}).map(x => x?.testo)].some(x => x && ja.includes(JSON.stringify(x))))
      return { ...b, domande: b === v ? UnioneLz.tieni(tv, ta) : UnioneLz.tieni(ta, tv), ...((v.vista ?? a.vista) != null && { vista: Math.max(v.vista || 0, a.vista || 0) }), ...(cc.length && { corr: cc }) };
    const r = { ...v }, alt = { ...(UnioneLz.ogg(a.altri) ? a.altri : {}), ...(UnioneLz.ogg(v.altri) ? v.altri : {}) };
    if (!v.testo && a.testo) { r.testo = a.testo; r.livello = a.livello; if (a.modello) r.modello = a.modello; else delete r.modello; }
    else if (a.testo && a.livello !== v.livello && !alt[a.livello]) alt[a.livello] = UnioneLz.tm(a);
    if (r.testo) delete alt[r.livello];
    if (v.altri || Object.keys(alt).length) r.altri = Object.fromEntries(Object.entries(alt).sort());   // sempre nello stesso ordine: se no due copie uguali sembravano diverse e si riscrivevano a vicenda (D, 31/12)
    if ((v.vista ?? a.vista) != null) r.vista = Math.max(v.vista || 0, a.vista || 0);   // 23/12: le parti viste crescono soltanto
    r.domande = UnioneLz.domande(UnioneLz.lista(v.domande), UnioneLz.lista(a.domande));
    return r;
  },
  /** v = copia vincente (updatedAt più alto), a = l'altra. null = niente da aggiungere a v. */
  unisci(v: LezioneRec, a: LezioneRec): LezioneRec | null {
    if (v.deleted || a.deleted || (v.acc && a.acc && v.acc !== a.acc)) return null;
    const sv = UnioneLz.lista<SchermataLezione>(v.schermate), sa = UnioneLz.lista<SchermataLezione>(a.schermate), k = UnioneLz.chiave;
    if (!sa.length) return null;
    const stessa = sv.length === sa.length && sv.every((s, i) => k(s) === k(sa[i]));
    const base = !stessa && UnioneLz.scritte(sa) > UnioneLz.scritte(sv) ? sa : sv, altra = new Map<string, SchermataLezione>();   // divisione diversa: si tiene quella più scritta
    for (const s of base === sv ? sa : sv) if (!altra.has(k(s))) altra.set(k(s), s);
    const sch = base.map((s, i) => { const o = stessa ? sa[i] : altra.get(k(s)); return !o ? s : base === sv ? UnioneLz.schermata(s, o) : UnioneLz.schermata(o, s); });
    if (StatQC.magro(sch) === StatQC.magro(sv)) return null;
    const r = { ...v, schermate: sch };
    if (!(Number(v.pos) < sch.length) || base !== sv) r.pos = base === sv ? 0 : Math.min(Number(a.pos) || 0, sch.length - 1);
    return r;
  },
  /** 25/12: `l` è la copia che una lezione aperta sta usando, `c` il record com'è adesso. Se intanto la sync l'ha cambiato, ciò che è arrivato entra in `l`: salvarla com'era lo toglieva da qui e da Drive.
   *  Si aggiornano gli stessi oggetti, perché la schermata aperta li tiene in mano. */
  accogli(l: LezioneRec, c: LezioneRec | null): void {
    const u = c && UnioneLz.unisci(l, c); if (!u) return;
    const dentro = <T extends object>(x: T, y: T): T => { if (x !== y) { for (const k of Object.keys(x)) if (!(k in y)) delete (x as Rec & T)[k as keyof T]; Object.assign(x, y); } return x; };
    const mie = l.schermate, sch = u.schermate.map(s => {
      const m = mie.find(x => UnioneLz.chiave(x) === UnioneLz.chiave(s)); if (!m) return s;
      const dd = m.domande, nuove = s.domande.map(d => { const x = dd.find(y => y.q === d.q); return x ? dentro(x, d) : d; });
      return Object.assign(dentro(m, s), { domande: nuove });
    });
    const i = sch.indexOf(mie[l.pos]); dentro(l, { ...u, schermate: sch }); if (i >= 0) l.pos = i;   // divisa in altro modo: si resta sul concetto aperto
  },
};

// ---------- 22/12: impostazioni e schede fatte unite campo per campo ----------
// Le impostazioni sono un record solo: cambiare il tema sull'iPhone annullava i ripassi al giorno appena cambiati sull'iPad, e un tocco su un
// dispositivo nuovo, prima della prima sync, riportava tutto ai predefiniti anche altrove. Lo stesso per nota e voto della stessa scheda.
// - `mt` = quando è cambiato ogni campo; '' = l'ora dei campi non elencati; '*' = l'updatedAt a cui `mt` si riferisce. Se non coincide (versione
//   vecchia dell'app, backup ripristinato, «Annulla») `mt` non vale e tutti i campi hanno l'ora del record: è «vince l'ultimo», come prima.
// - Per ogni campo vince l'ora più alta (a parità l'ordine canonico): non conta chi unisce né l'ordine. aiutiVisti cresce soltanto: unione per insieme.
// - Nota di una scheda: `np` = impronte delle versioni di prima. Se una nota viene dall'altra vince lei, righe tolte comprese; se sono nate
//   separate restano le righe di tutt'e due.
type ConOre = Rec & { mt?: Record<string, number>; np?: string[]; nota?: string; aiutiVisti?: string[]; acc?: string; [k: string]: unknown };
const UnioneCampi = {
  foto: new WeakMap<Rec, string>(),
  fuori: new Set(['id', 'type', 'updatedAt', 'acc', 'mt', 'np', 'deleted', 'aiutiVisti']),
  /** I punti deboli vengono dallo stesso quiz del voto: si spostano insieme. */
  nome: (k: string) => (k === 'deboli' ? 'punteggio' : k),
  campi: (...l: Rec[]) => Array.from(new Set(l.flatMap(r => Object.keys(r)))).filter(k => !UnioneCampi.fuori.has(k)),
  testo: (x: unknown) => JSON.stringify(StatQC.canon(x)) || '',
  scatta(r: Rec): void { UnioneCampi.foto.set(r, JSON.stringify(r)); },
  /** Le impostazioni si modificano sul posto: com'erano lo dice la foto fatta da imp(). Se intanto una sync le ha sostituite, chi salva ha in mano
   *  l'oggetto vecchio: si tengono i suoi cambi e il resto si riprende da quelle di adesso. */
  prima(r: Rec, ora?: Rec): Rec | undefined {
    if (!ora) return undefined;
    const f = UnioneCampi.foto.get(r), io = r as ConOre, adesso = ora as ConOre;
    if (r === ora) return f ? JSON.parse(f) : undefined;
    if (f) {
      const v = JSON.parse(f) as ConOre;
      for (const k of UnioneCampi.campi(r, ora)) if (UnioneCampi.testo(io[k]) === UnioneCampi.testo(v[k])) { if (k in adesso) io[k] = adesso[k]; else delete io[k]; }
      if (adesso.aiutiVisti) io.aiutiVisti = Array.from(new Set(adesso.aiutiVisti.concat(io.aiutiVisti || [])));
    }
    return JSON.parse(UnioneCampi.foto.get(ora) || JSON.stringify(ora));
  },
  ore(r: ConOre): Record<string, number> { return r.mt && r.mt['*'] === r.updatedAt ? r.mt : { '': r.updatedAt || 0 }; },
  /** 23/12 (D-2): il codice delle notifiche è una password. In un backup importato codice, server e riservatezza restano quelli di qui, con la loro ora (0 se mancano);
   *  l'interruttore `ntfy` segue il file, come ogni scelta. Così
   *  né i promemoria di questo dispositivo vanno a chi ha esportato il file, né il vuoto del file cancella il codice che arriva da Drive. */
  notifiche<T extends Rec>(r0: T, mio0?: Rec): T {
    if (r0?.type !== 'impostazioni') return r0;
    if (mio0 && mio0.updatedAt === r0.updatedAt) return { ...mio0 } as T;   // la stessa versione: già presente, non «aggiornata»
    const r = { ...r0 } as ConOre, mio = (mio0 || {}) as ConOre, qui = UnioneCampi.ore(mio), mt: Record<string, number> = { ...UnioneCampi.ore(r), '*': r.updatedAt };
    for (const k of ['ntfyTopic', 'ntfyServer', 'ntfyTitoli', 'ntfyPrivate']) { r[k] = mio[k]; mt[k] = mio[k] === undefined ? 0 : qui[k] ?? qui['']; }
    r.mt = mt; return r as unknown as T;
  },
  segna(r0: Rec, era0: Rec): void {
    const r = r0 as ConOre, era = era0 as ConOre, mt: Record<string, number> = { ...UnioneCampi.ore(era), '*': r.updatedAt };
    for (const k of UnioneCampi.campi(r, era)) if (UnioneCampi.testo(r[k]) !== UnioneCampi.testo(era[k])) mt[UnioneCampi.nome(k)] = r.updatedAt;
    if (r.type === 'progresso' && era.nota && r.nota !== era.nota) r.np = (era.np || []).concat(impronta(era.nota)).slice(-12);
    r.mt = mt;
    if (r.type === 'impostazioni') UnioneCampi.scatta(r);
  },
  /** null = decide «vince l'ultimo» (una è eliminata, o sono di due account). Se non c'è niente da aggiungere torna il vincitore. */
  unisci(a0: Rec, b0: Rec): Rec | null {
    const a = a0 as ConOre, b = b0 as ConOre, U = UnioneCampi, vuoto = (r: ConOre) => ({ ...r, mt: 0, updatedAt: 0 });
    if (a.deleted || b.deleted || (a.acc && b.acc && a.acc !== b.acc)) return null;
    const d = (a.updatedAt || 0) - (b.updatedAt || 0) || (U.testo(a) >= U.testo(b) ? 1 : -1), [v, o] = d > 0 ? [a, b] : [b, a], tv = U.ore(v), to = U.ore(o);
    const r: ConOre = { ...v }, base = Math.max(tv[''], to['']), mt: Record<string, number> = { '': base }, gruppi = new Map<string, string[]>();
    for (const k of U.campi(v, o)) gruppi.set(U.nome(k), (gruppi.get(U.nome(k)) || []).concat(k));
    for (const g of Object.keys({ ...tv, ...to })) if (g && g !== '*' && !gruppi.has(g)) gruppi.set(g, []);   // tolto da tutt'e due: l'ora resta, se no una terza copia lo riporta
    for (const [g, ks] of gruppi) {
      const x = tv[g] ?? tv[''], y = to[g] ?? to[''], t = Math.max(x, y), val = (z: ConOre) => U.testo(ks.map(k => z[k] ?? null));
      if (y > x || (y === x && val(o) > val(v))) for (const k of ks) if (k in o) r[k] = o[k]; else delete r[k];
      if (t !== base) mt[g] = t;   // più vecchio della base solo per `notifiche`: deve restare superabile
    }
    if (v.type === 'progresso' && v.nota && o.nota && v.nota !== o.nota && '*' in tv && '*' in to) {
      const iv = impronta(v.nota), io = impronta(o.nota), pv = v.np || [], po = o.np || [], daV = pv.includes(io), daO = po.includes(iv);
      if (daV !== daO) r.nota = daV ? v.nota : o.nota;   // tutt'e due = riportata a una versione di prima: decide l'ora, già applicata sopra
      else if (!daV) { const n = r.nota!, righe = new Set(n.split('\n')), resto = (n === v.nota ? o.nota : v.nota).split('\n').filter(x => !righe.has(x)); if (resto.length) r.nota = n + '\n' + resto.join('\n'); }
      if (r.nota !== v.nota || !daV) r.np = Array.from(new Set((r.nota === v.nota ? pv : r.nota === o.nota ? po : pv.concat(po)).concat(io, iv))).slice(-12);
    }
    const extra = (o.aiutiVisti || []).filter(x => !(v.aiutiVisti || []).includes(x)); if (extra.length) r.aiutiVisti = (v.aiutiVisti || []).concat(extra);
    if (U.testo(vuoto(r)) === U.testo(vuoto(v)) && Object.keys({ ...mt, ...tv }).every(k => k === '*' || (mt[k] ?? mt['']) === (tv[k] ?? tv['']))) return v;
    r.updatedAt = Math.max(a.updatedAt || 0, b.updatedAt || 0) + (v === b ? 1 : 0); r.mt = { ...mt, '*': r.updatedAt };   // +1 ms: la copia di Drive (b) era più nuova, l'unione deve ripartire
    return r;
  },
};

function imp(): Impostazioni { const i = Stato.rec.get('impostazioni') as Impostazioni; if (i && !UnioneCampi.foto.has(i)) UnioneCampi.scatta(i); return i; }
function categorie(): Categoria[] { return Stato.tutti<Categoria>('categoria').sort((a, b) => a.ordine - b.ordine); }
function coloreEvento(e: { colore?: string; categoriaId?: string }): string {
  if (e.colore) return e.colore;
  const c = e.categoriaId ? Stato.prendi<Categoria>(e.categoriaId) : undefined;
  return c ? c.colore : imp().accento;
}
function categoriaVisibile(id?: string): boolean {
  if (!id) return true;
  const c = Stato.prendi<Categoria>(id);
  return !c || c.visibile;
}

// ---------- Ricorrenze ----------

/** Genera in ordine le date di inizio di una serie (max 3000 passi dal punto di partenza).
 *  R22 U-147 (08/12): con `da` e senza `count` la serie parte qualche passo prima di `da` invece che dal primo giorno
 *  (le date prima di `da` le scarta comunque chi chiama). Con `count` si parte dall'inizio: bisogna contare le emesse.
 *  Prima: una serie giornaliera di 5 anni srotolava ~1800 date per disegnare Oggi, e dopo 3000 passi si fermava. */
function* dateSerie(inizio: Date, rr: Ricorrenza, da?: Date): Generator<Date> {
  const intervallo = Math.max(1, rr.interval || 1);
  const fino = rr.until ? piuGiorni(daYmd(rr.until), 1) : null;
  let emesse = 0;
  const H = inizio.getHours(), M = inizio.getMinutes();
  const emetti = function* (d: Date): Generator<Date> {
    if (fino && d >= fino) return;
    if (rr.count && emesse >= rr.count) return;
    emesse++;
    yield d;
  };
  const finita = (d: Date) => (fino != null && d >= fino) || (rr.count != null && rr.count > 0 && emesse >= rr.count);
  // passi interi da saltare: 2 di margine (ora legale, mesi corti, giorni della settimana prima dell'inizio)
  const giorniPrima = da && !rr.count ? Math.floor((inizioGiorno(da).getTime() - inizioGiorno(inizio).getTime()) / 86400000) : 0;
  const salta = (unita: number) => Math.max(0, Math.floor(giorniPrima / unita) - 2);

  if (rr.freq === 'W' && rr.byday && rr.byday.length) {
    const giorni = rr.byday.slice().sort((a, b) => a - b);
    let sett = piuGiorni(lunedi(inizio), 7 * intervallo * salta(7 * intervallo));
    for (let i = 0; i < 3000; i++) {
      for (const g of giorni) {
        const d = piuGiorni(sett, g); d.setHours(H, M, 0, 0);
        if (d < inizio) continue;
        if (finita(d)) return;
        yield* emetti(d);
      }
      sett = piuGiorni(sett, 7 * intervallo);
    }
    return;
  }
  const mesiPrima = da && !rr.count ? (da.getFullYear() - inizio.getFullYear()) * 12 + da.getMonth() - inizio.getMonth() : 0;
  const i0 = rr.freq === 'D' ? salta(intervallo) : rr.freq === 'W' ? salta(7 * intervallo)
    : Math.max(0, Math.floor(mesiPrima / (rr.freq === 'M' ? intervallo : 12 * intervallo)) - 2);
  for (let i = i0; i < i0 + 3000; i++) {
    let d: Date;
    if (rr.freq === 'D') d = piuGiorni(inizio, i * intervallo);
    else if (rr.freq === 'W') d = piuGiorni(inizio, i * 7 * intervallo);
    else if (rr.freq === 'M') {
      d = new Date(inizio.getFullYear(), inizio.getMonth() + i * intervallo, inizio.getDate(), H, M);
      if (d.getDate() !== inizio.getDate()) continue; // es. il 31 nei mesi corti: si salta
    } else {
      d = new Date(inizio.getFullYear() + i * intervallo, inizio.getMonth(), inizio.getDate(), H, M);
      if (d.getMonth() !== inizio.getMonth()) continue; // 29 febbraio
    }
    if (finita(d)) return;
    yield* emetti(d);
  }
}

/** Occorrenze di un evento che toccano l'intervallo [da, a). */
function occorrenze(ev: Evento, da: Date, a: Date): Occ[] {
  const inizio = daDt(ev.inizio);
  const durata = Math.max(0, daDt(ev.fine).getTime() - inizio.getTime());
  const out: Occ[] = [];
  if (!ev.rrule) {
    const fine = new Date(inizio.getTime() + durata);
    // U-066: [da, a) è aperta a destra; un evento finito esattamente a «da» (22:00 → 00:00) non tocca il giorno dopo.
    // Resta quello di durata zero che comincia a «da».
    if (inizio < a && (fine > da || inizio >= da)) out.push({ ev, inizio, fine, chiave: ymd(inizio) });
    return out;
  }
  const esclusi = new Set(ev.exdate || []);
  for (const d of dateSerie(inizio, ev.rrule, new Date(da.getTime() - durata))) {   // U-147: parte vicino alla finestra
    if (d >= a) break;
    const fine = new Date(d.getTime() + durata);
    if (fine < da || fine.getTime() === da.getTime() && d < da) continue;   // U-066
    const chiave = ymd(d);
    if (esclusi.has(chiave)) continue;
    out.push({ ev, inizio: d, fine, chiave });
  }
  return out;
}

/** U-014 (R14): un solo modulo per le serie ricorrenti (editor, trascinamento in griglia, eliminazione, import .ics). */
const Serie = {
  /** Toglie dalla serie il giorno `chiave` (eccezione). */
  escludi(ev: Evento, chiave: string): void { if ((ev.exdate || []).includes(chiave)) return; ev.exdate = (ev.exdate || []).concat([chiave]); Stato.salva(ev); },
  /** «Solo questo evento»: il giorno esce dalla serie e diventa un evento singolo collegato (`serieId`). */
  stacca(ev: Evento, chiave: string, campi: Partial<Evento>): Evento {
    Serie.escludi(ev, chiave);
    const uno = { ...JSON.parse(JSON.stringify(ev)), ...campi, id: uid(), updatedAt: 0, rrule: undefined, exdate: undefined, serieId: ev.id } as Evento;
    Stato.salva(uno); return uno;
  },
  /** «Tutta la serie»: inizio e fine di dI/dF minuti; i giorni della settimana, le eccezioni e la data di fine seguono lo spostamento
   *  in giorni (prima si spostava solo `inizio` e la serie settimanale restava sugli stessi giorni). */
  sposta(ev: Evento, dI: number, dF: number): void {
    const i0 = daDt(ev.inizio), i1 = piuMinutiOrologio(i0, dI), g = Math.round((inizioGiorno(i1).getTime() - inizioGiorno(i0).getTime()) / 864e5);   // U-015
    ev.inizio = dtStr(i1); ev.fine = dtStr(piuMinutiOrologio(daDt(ev.fine), dF));
    if (g && ev.rrule) {
      if (ev.rrule.byday) ev.rrule.byday = ev.rrule.byday.map(d => ((d + g) % 7 + 7) % 7).sort((a, b) => a - b);
      if (ev.rrule.until) ev.rrule.until = ymd(piuGiorni(daYmd(ev.rrule.until), g));
      if (ev.exdate) ev.exdate = ev.exdate.map(x => ymd(piuGiorni(daYmd(x), g)));
    }
    Stato.salva(ev);
  },
};

/** Tutte le occorrenze visibili in [da, a), ordinate. */
function occorrenzeTra(da: Date, a: Date): Occ[] {
  const out: Occ[] = [];   // audit 17/12 n. 10: push, non concat (concat ricopiava tutto l'elenco a ogni evento)
  for (const ev of Stato.tutti<Evento>('evento')) {
    if (!categoriaVisibile(ev.categoriaId)) continue;
    for (const o of occorrenze(ev, da, a)) out.push(o);
  }
  return out.sort((x, y) => x.inizio.getTime() - y.inizio.getTime() || (x.ev.titolo < y.ev.titolo ? -1 : 1));
}
/** 26/12 (D): gli avvisi di un evento, in minuti prima dell'inizio. Da un file o da Drive può arrivare una forma sbagliata («domani», 30, true): valgono solo i numeri di un vero elenco,
 *  se no un evento solo fermava gli avvisi di tutti, il suo foglio non si apriva e l'esportazione .ics falliva. Chi legge `promemoria` passa da qui. */
const minutiAvvisi = (e: Evento): number[] => Array.isArray(e.promemoria) ? e.promemoria.filter(Number.isFinite) : [];
/** 26/12: quanto avanti guardare per gli avvisi, in ms: `giorni`, o di più se un evento avvisa prima (al più 4 settimane). Con la finestra fissa un avviso a 5 giorni non suonava mai. */
const avantiAvvisi = (giorni: number) => Math.max(giorni * 1440, Math.min(40320, Stato.tutti<Evento>('evento').reduce((m, e) => Math.max(m, ...minutiAvvisi(e)), 0)) + 1) * 60000;
function occorrenzeDelGiorno(g: Date): Occ[] {
  const da = inizioGiorno(g), a = piuGiorni(da, 1);
  return occorrenzeTra(da, a).filter(o => o.fine > da || stessoGiorno(o.inizio, da));
}

/** Testo leggibile di una ricorrenza. */
function testoRicorrenza(rr?: Ricorrenza): string {
  if (!rr) return '';
  const n = rr.interval || 1;
  const unita = { D: ['giorno', 'giorni'], W: ['settimana', 'settimane'], M: ['mese', 'mesi'], Y: ['anno', 'anni'] }[rr.freq];
  let s = n === 1 ? 'Ogni ' + unita[0] : 'Ogni ' + n + ' ' + unita[1];
  if (rr.freq === 'W' && rr.byday && rr.byday.length) s += ' (' + rr.byday.map(g => GIORNI_BREVI[g]).join(', ') + ')';
  if (rr.until) s += ' fino al ' + fmt(daYmd(rr.until), { day: 'numeric', month: 'short', year: 'numeric' });
  if (rr.count) s += ', ' + rr.count + ' volte';
  return s;
}

// ---------- Promemoria/Task ----------
function taskScaduto(t: Task): boolean {
  if (t.fatto || !t.scadenza) return false;
  const d = daDt(t.scadenza);
  return t.scadenza.length > 10 ? d < new Date() : d < oggi();
}
/** 28/12: il promemoria com'è adesso. L'elenco o il menu aperto tengono quello di prima: salvarlo perdeva ciò che era arrivato da un altro dispositivo, e uno eliminato ricompariva.
 *  null = eliminato, o già spuntato altrove (un ricorrente è già alla scadenza dopo): lo si dice e non si tocca. Test: test/promemoria_altrove.py */
function taskAdesso(t: Task): Task | null {
  const c = Stato.prendi<Task>(t.id); if (!c) { if (!Stato.esiste(t.id)) return t; nonCe('promemoria'); return null; }
  if (!c.fatto === !t.fatto && (!c.rrule || c.scadenza === t.scadenza)) return c;
  cambiatoAltrove([[c.titolo, [!c.fatto === !t.fatto ? 'scadenza' : 'fatto']]], false); return null;
}
/** Spunta un promemoria; se è ricorrente lo sposta alla prossima scadenza. */
function spuntaTask(era: Task): void {
  const t = taskAdesso(era); if (!t) return;
  // U-108 (R16): «fatto» e lo spostamento della scadenza di un ricorrente si annullano dall'avviso (prima: nessun ritorno)
  if (!t.fatto && typeof avviso === 'function') { const prima: Task = JSON.parse(JSON.stringify(t));
    setTimeout(() => { const dopo = copiaDi(t); avviso(t.fatto ? 'Fatto: ' + t.titolo : 'Prossima scadenza: ' + etichettaScadenza(t), 6000, undefined, [{ testo: 'Annulla', fn: () => { if (disfaRec(t.id, prima, dopo, true, false)) return; if (Stato.prendi(t.id)) annullatoTranne(); else nonCe('promemoria'); } }]); }); }
  if (!t.fatto && t.rrule && t.scadenza) {
    const base = daDt(t.scadenza);
    let prossima: Date | null = null;
    for (const d of dateSerie(base, t.rrule)) { if (d > base) { prossima = d; break; } }
    if (prossima) {
      t.scadenza = t.scadenza.length > 10 ? dtStr(prossima) : ymd(prossima);
      if (t.rrule.count) t.rrule.count = Math.max(1, t.rrule.count - 1);
      Stato.salva(t);
      return;
    }
  }
  t.fatto = !t.fatto;
  t.fattoIl = t.fatto ? dtStr(new Date()) : undefined;
  Stato.salva(t);
}
function ordinaTask(a: Task, b: Task): number {
  const da = a.scadenza || '9999', db = b.scadenza || '9999';
  if (da !== db) return da < db ? -1 : 1;
  return b.priorita - a.priorita;
}
