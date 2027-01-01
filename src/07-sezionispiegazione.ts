// =====================================================================
// 07-sezionispiegazione.ts — v0.59.2: divide la spiegazione lunga dei quiz (master prompt per Gemini) nelle sue sezioni
// COSA CHIEDE / CONCETTO E MECCANISMO / FORMULA / RISPOSTA ESATTA / PERCHÉ GLI ALTRI NO / IN SINTESI.
// Sta nel pacchetto principale perché la usa la correzione del quiz in app; la diagnostica (su richiesta) la riusa.
// =====================================================================
const RE_SEZ_SPIEGAZIONE = /(COSA CHIEDE|CONCETTO(?: E MECCANISMO|\/MECCANISMO)?|FORMULA|RISPOSTA ESATTA|PERCH[ÉE] GLI ALTRI NO|IN SINTESI)\s*:/;
/** Sezioni della spiegazione; il testo prima della prima etichetta ha etichetta ''. */
function sezioniSpiegazione(sp: string): Array<{ etichetta: string; testo: string }> {
  const parti = String(sp || '').split(new RegExp(RE_SEZ_SPIEGAZIONE.source, 'g'));
  const out: Array<{ etichetta: string; testo: string }> = [];
  if (parti[0].trim()) out.push({ etichetta: '', testo: parti[0].trim() });
  for (let i = 1; i < parti.length; i += 2) out.push({ etichetta: parti[i], testo: (parti[i + 1] || '').trim() });
  return out;
}

/** v0.59.2: gli strumenti dei quiz si caricano solo al primo uso (budget peso di CONSTRAINTS.md); il service worker li tiene in cache.
 *  Divisione del chunk (motore unificato): motore-studio.js = percorso di studio (Studia ora, fine quiz, concetti, padronanza,
 *  IndicePagine, Copertura), ≈ 20 KB gzip; strumenti-quiz.js = creazione (Centro, coda, prompt, validatore) e richiede il motore. */
/** 22/12: un tocco che chiede un file dell'app non arrivato lo dice, se chi lo carica non gestisce l'errore (01-registro.ts; prima non faceva niente):
 *  più file insieme = stesso testo = un avviso. I caricamenti in secondo piano gestiscono l'errore da sé e restano muti. */
const mancante = (m: string) => Object.assign(new Error(m), { modulo: 1 });
const chunkInArrivo: { [file: string]: Promise<void> | undefined } = {};
let reteLenta = false;
/** N34 (24/12, foto dell'utente: «Can't find variable: Cartelle»): una pagina rimasta in memoria riceveva i moduli della versione uscita dopo.
 *  Ogni modulo porta la firma della sua build (build.mjs la scrive in IB); se non è la nostra non si usa, e da lì in poi nessun altro si chiede. */
let IB = '', altra = '', occupataDal = 0;
/** La frase, con «Ricarica». Durante un lavoro (Schermo) niente pulsante; se dopo 2 minuti è ancora occupata, «Ricarica comunque» con conferma: un lavoro bloccato non chiude la strada. */
function avvisaBuild(): void {
  const lavoro = Schermo.occupato(), ora = Date.now(), t = 'L’app si è aggiornata: ' + (IN_ARTEFATTO ? 'chiudila e riaprila' : 'ricaricala') + (lavoro ? ' appena finisce il lavoro in corso.' : ' per aprire questa parte.');
  occupataDal = lavoro ? occupataDal || ora : 0;
  const testo = lavoro ? 'Ricarica comunque' : 'Ricarica', az = IN_ARTEFATTO || lavoro && ora - occupataDal < 12e4 ? [] : [{ testo, fn: () => lavoro
    ? void chiedi(testo + '?', [{ testo, valore: 'si', pericolo: true }], 'Il lavoro in corso si interrompe.').then(s => s && ricaricaBuild()) : ricaricaBuild() }];
  // dopo chi ha chiesto il modulo: il suo «serve la connessione» qui sarebbe falso, resta questa frase
  setTimeout(() => { document.querySelectorAll('.avviso').forEach(x => x.querySelector('button') || x.matches('.fisso') || x.remove()); avviso(t, 12000, undefined, az); });
}
/** Senza service worker app.js può restare 10 minuti nella cache del browser: si riprende dalla rete, se no si tornerebbe alla pagina vecchia. Senza rete non si ricarica: resterebbe bianca. */
function ricaricaBuild(): void {
  fermaTocchi(true);
  Promise.all([Stato.scritto(), ...['app.js', 'style.css'].map(f => fetch(f, { cache: 'reload' }))]).then(() => location.reload(), () => { fermaTocchi(false); avviso('Serve la connessione per ricaricare.', 8000); });
}
/** Da sola al più ogni 10 minuti, qualunque sia la versione arrivata: mai a ciclo (D). Senza sessionStorage non si può contare: solo la frase. */
function altraBuild(): Promise<never> {
  try {
    const K = 'imc-ricaricata', ora = Date.now();
    if (!IN_ARTEFATTO && Aggiornamento.libero() && Math.abs(ora - +sessionStorage[K] || ora) > 6e5) { sessionStorage[K] = ora; ricaricaBuild(); }
    else avvisaBuild();
  } catch (_) { avvisaBuild(); /* memoria della scheda vietata */ }
  return Promise.reject(new Error('L’app si è aggiornata: ricaricala.'));
}
/** 24/12: i pezzi dei piani (piano-adatta, piano-crea, piano-mappa) usano il calcolo di motore-piano.js: arriva sempre prima di loro. */
function caricaChunk(file: string, pronto: () => boolean): Promise<void> {
  return /^piano-[acm]/.test(file) ? scaricaChunk('motore-piano.js', () => typeof MotorePiano !== 'undefined').then(() => scaricaChunk(file, pronto)) : scaricaChunk(file, pronto);
}
/** N60 (25/12): se la rete accetta la richiesta e non risponde mai, né onload né onerror arrivano, e lo scheletro restava per sempre. La richiesta NON si abbandona:
 *  una rete lenta ma viva riempie da sé ciò che aspettava (rilievo di D). Dopo 20 s di app in primo piano, se il pezzo l'ha chiesto un tocco, un avviso con «Riprova»
 *  (di nuovo a un altro tocco); una seconda copia parte solo da lì, mai da un ridisegno. 20 s sono un calcolo: il pezzo più pesante (99 KB) a 50 kbit/s ne chiede circa 16. */
const SCADENZA = 20, RETE_MUTA = 'La rete non risponde, riprova tra poco.', ritocco: { [file: string]: () => void } = {};
/** I pezzi fermi di cui si è detto. L'avviso è uno solo: resta finché ne manca uno (prima spariva dopo 8 s, o all'arrivo del primo), e «Riprova» li richiede tutti. */
const muti = new Map<string, () => void>();
/** La fila: chi aspettava un pezzo toccato (biblioteca.js) e appena arriva ne chiede un altro (la sua pagina) lo fa prima del prossimo timer: quello conta come toccato, ma solo
 *  per l'avviso dei 20 s. Un precaricamento parte da un timer e non ci entra; con un tempo (500 ms) ci entrava, e diceva «Rete lenta» senza un tocco (D-8). */
let filaToccata = false;
function scaricaChunk(file: string, pronto: () => boolean): Promise<void> {
  const toccato = !!navigator.userActivation?.isActive; let tocco = toccato || filaToccata;
  if (chunkInArrivo[file]) { if (tocco) ritocco[file]?.(); return chunkInArrivo[file]!; }
  if (altra) return altraBuild();
  if (pronto()) return Promise.resolve();
  return chunkInArrivo[file] = new Promise<void>((ok, ko) => {
    const copie = new Set<HTMLScriptElement>(); let n = 0, giro = 0, muta = false;
    const chiudi = () => { clearInterval(giro); delete ritocco[file]; if (muti.delete(file) && !muti.size) chiudiAvviso(RETE_MUTA); };
    const riprova = () => { if (muta) { muti.delete(file); muta = false; chiedi(); } };   // `ritocco` resta: se tace ancora e l'avviso si chiude, un altro tocco lo rimostra
    const cade = (s: HTMLScriptElement, perche: string, detto: string, liv: 'avviso' | 'errore') => { copie.delete(s); s.remove(); Registro.errore('modulo', file + ' ' + perche, liv); if (copie.size) return; chiudi(); delete chunkInArrivo[file]; ko(mancante(detto)); };
    /** Conta solo il tempo di app sveglia e visibile: dopo il blocco schermo si riparte da capo. */
    const conta = () => { let s = 0, prima = performance.now(); giro = window.setInterval(() => {
      const ora = performance.now(); s = document.hidden || ora - prima > 3000 ? 0 : s + 1; prima = ora;
      if (s < SCADENZA) return;
      clearInterval(giro); muta = true; if (tocco) dillo();
    }, 1000); };
    const dillo = () => { Registro.errore('modulo', file + ' senza risposta', 'avviso'); muti.set(file, riprova); avviso(RETE_MUTA, 0, undefined, [{ testo: 'Riprova', fn: () => muti.forEach(f => f()) }]); };
    const chiedi = () => {
      const s = document.createElement('script'); s.src = file + '?v=' + encodeURIComponent(VERSIONE) + '&b=' + BUILD + (n ? '&t=' + n : ''); n++; copie.add(s);   // con lo stesso indirizzo il browser aspetta la richiesta ferma, senza mandarne un'altra
      // R21 K-09 (08/12): un file arrivato ma senza il modulo atteso (es. una pagina HTML al posto del .js) non conta come caricato
      s.onload = () => {
        const b = IB; IB = ''; if (b && b !== BUILD.slice(-4)) { altra = b; chiudi(); delete chunkInArrivo[file]; altraBuild().catch(ko); return; }
        if (!pronto()) { cade(s, 'arrivato senza il modulo atteso', 'modulo non valido: ' + file, 'errore'); return; }
        copie.delete(s); const via = document.implementation.createHTMLDocument(''); copie.forEach(x => via.adoptNode(x));   // le altre copie, se arrivano, non si eseguono: uno script passato a un altro documento resta fermo
        if (tocco) { filaToccata = true; setTimeout(() => { filaToccata = false; }); }
        chiudi(); ok();
      };
      s.onerror = () => cade(s, 'non caricato', 'serve la connessione la prima volta', navigator.onLine === false ? 'avviso' : 'errore');
      document.head.appendChild(s); conta();
    };
    ritocco[file] = () => { tocco = true; if (muta) dillo(); };
    // 23/12 (D-8): con la rete lenta il tocco sembrava caduto nel vuoto. Una volta sola, e solo dopo un tocco recente (non per i precaricamenti)
    setTimeout(() => { if (toccato && !reteLenta && !pronto() && copie.size) { reteLenta = true; avviso('Rete lenta: sto ancora caricando questa parte dell’app.', 6000); } }, 4000);
    chiedi();
  });
}
function caricaMotoreStudio(): Promise<void> { return caricaChunk('motore-studio.js', () => typeof StudiaOraUI !== 'undefined'); }
/** NB-3 (10/12): «🔊 Ascolta» per quiz e flashcard, voce del sistema (chunk voce-studio.js). Preferenza del dispositivo, non sincronizzata. */
const RITMI_VOCE = [1, 1.25, 1.5, 0.8], ritmoVoce = (): number => Number(localStorage.getItem('imc-voce-ritmo')) || 1;
/** (2b) 20/12: restituisce all'app Claude lo spazio del suo tasto audio e lo fa sparire. Per il contratto tts (0.2.111) soundButton(null)
 *  nasconde il tasto solo a suono spento: col suono acceso restava a galleggiare in un angolo dopo la chiusura di lezione, quiz o carte
 *  (iPad, segnalazione dell'utente). Prima mute() (non rifiuta mai), poi null. Alla prossima apertura il suono riparte spento, come a ogni carico. */
/** 23/12: chi chiede lo spazio dopo vince. Con mute() lento il «togli» di chi aveva chiuso arrivava dopo e nascondeva il tasto a chi aveva appena riaperto. */
let turnoPosto = 0;
const chiediPosto = (t: { soundButton?(e: Element | null): Promise<boolean> }, el: Element) => (turnoPosto++, t.soundButton?.(el));
function restituisci(t: { mute?(): Promise<void>; soundButton?(e: Element | null): Promise<boolean> } | null | undefined): Promise<unknown> {
  const mio = ++turnoPosto;
  return t ? Promise.resolve(t.mute?.()).then(() => mio === turnoPosto && t.soundButton?.(null)).catch(() => false) : Promise.resolve();
}
const ACCENDI_AUDIO = 'Accendi l’audio: tocca l’icona in alto.';
const Ascolta = {
  puo: (): boolean => !!claudeRuntime() || typeof speechSynthesis !== 'undefined' && typeof SpeechSynthesisUtterance !== 'undefined',   // 16/12: nell'artefatto la voce di Claude
  on: (): boolean => localStorage.getItem('imc-ascolta') === '1',
  cambia(): boolean { const s = !Ascolta.on(); localStorage.setItem('imc-ascolta', s ? '1' : ''); if (s) Ascolta.muta = 0; else Ascolta.ferma(); Ascolta.tutti(); return s; },
  dici(f: () => Parameters<typeof VoceStudio.dici>[0]): void { if (Ascolta.on() && Ascolta.puo()) caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined').then(() => Ascolta.zitta() ? undefined : (Ascolta.ult = f, VoceStudio.dici(f()))).then(async r => {
    // 23/12 (3.3): rifiutata perché l'audio dell'app Claude è spento: si dice, una volta per apertura (la lezione lo scrive nella barra)
    if (r === false && (await Ascolta.pronto, Ascolta.suono === false) && Ascolta.ult === f && Ascolta.el?.isConnected && Ascolta.avvisato !== Ascolta.el) { Ascolta.avvisato = Ascolta.el; avviso(ACCENDI_AUDIO, 6000); }
  }).catch(() => undefined); },
  /** 24/12: chi apre il microfono (dettatura, registrazione in aula) o riascolta l'audio fa tacere chi legge; la lezione resta in pausa («Riprendi»). */
  taci(): void { if (typeof LezioneVoce !== 'undefined') LezioneVoce.sospendi(true); if (Ascolta.ult && typeof VoceStudio !== 'undefined') VoceStudio.ferma(); },
  /** 24/12: mentre si registra in aula niente parte a voce da sé (1; 2 = già detto con l'avviso). Torna 0 a registrazione finita o se la voce la chiede lo studente. */
  muta: 0,
  zitta(): boolean { if (Ascolta.muta === 1) { Ascolta.muta = 2; avviso('Sto registrando: la voce resta spenta.', 5000); } return !!Ascolta.muta; },
  ferma(): void { Ascolta.ult = null; if (typeof VoceStudio !== 'undefined') { VoceStudio.ferma(); if (Ascolta.el) Ascolta.posto(null); } },   // 23/12: solo lo spazio di quiz e flashcard, non quello della lezione
  /** 20/12: l'ultima lettura di quiz e flashcard e il suono dell'host (undefined finché non si sa). Il tasto audio dell'app Claude parte
   *  spento su tablet e telefono: la lettura è rifiutata; acceso il suono (onSound) si rilegge la sola ultima, una volta, come la lezione. */
  ult: null as null | (() => Parameters<typeof VoceStudio.dici>[0]), suono: undefined as boolean | undefined, ascolta: false, el: null as Element | null, avvisato: null as Element | null, pronto: undefined as Promise<unknown> | undefined,
  /** L2 (20/12): nell'artefatto lo spazio `el` accanto al 🔊 acceso di quiz e flashcard per il tasto audio dell'app Claude
   *  (tts.soundButton), invece che sopra i tasti in un angolo; null lo restituisce (ascolto spento, visore chiuso). */
  posto(el: Element | null): void {
    Ascolta.el = el;   // spazio del tasto audio: c'è finché il visore di quiz o flashcard è aperto con l'ascolto acceso
    if (claudeRuntime() && (el || typeof VoceStudio !== 'undefined')) Ascolta.pronto = Ascolta.tts().then(t => {
      if (t?.onSound && !Ascolta.ascolta) Ascolta.ascolta = !!t.onSound(e => {
        const s = !e.drawn || e.on, f = Ascolta.ult;
        if (s && Ascolta.suono === false && f && Ascolta.el?.isConnected) Ascolta.dici(f);
        Ascolta.suono = s; if (s) chiudiAvviso(ACCENDI_AUDIO);
      });
      return el ? t && chiediPosto(t, el)?.then(d => { if (d && Ascolta.suono === undefined) Ascolta.suono = false; }) : restituisci(t);
    }).catch(() => undefined);
  },
  tts: () => caricaChunk('voce-studio.js', () => typeof VoceStudio !== 'undefined').then(() => VoceStudio.claude() as Promise<{ soundButton?(e: Element | null): Promise<boolean>; mute?(): Promise<void>; setRate?(r: number): Promise<void>;
    onSound?(f: (e: { drawn: boolean; on: boolean }) => void): () => void } | null>),
  /** 22/12: come si dice un testo (chunk pronuncia.js); se il chunk non arriva si legge com'è scritto. */
  pronuncia: (): Promise<void> => caricaChunk('pronuncia.js', () => typeof Pronuncia !== 'undefined').catch(() => undefined),
  /** La prima riga della lezione letta (qui e non in lezione-voce.js, che è al tetto). */
  titolo: (l: 'it' | 'en', k: number, n: number, t: string): string => (l === 'en' ? 'Concept ' + k + ' of ' : 'Concetto ' + k + ' di ') + n + ': ' + t + '.',
  detto: (t: string, l: 'it' | 'en'): string => typeof Pronuncia === 'undefined' ? t : Pronuncia.detto(t, l),
  /** 17/12 (154): la tendina «Voce» con «Prova» (chunk voci-locali.js), da Altro › Aspetto e dal 🔊 tenuto premuto. */
  scegli(): void { caricaChunk('voci-locali.js', () => typeof VociLocali !== 'undefined').then(() => VociLocali.apri(), () => avviso('Serve la rete la prima volta.')); },
  /** 18/12 (allineamento 2 di R3): una sola velocità per quiz, flashcard e lezione (`imc-voce-ritmo`, letta anche da VoceStudio). */
  RITMI: RITMI_VOCE, ritmo: ritmoVoce,
  nomeRitmo: (r: number = ritmoVoce()): string => r.toLocaleString('it-IT') + '×',
  /** Cambia la velocità (senza valore: la successiva) e lo dice ai tasti 🔊 e alla barra della lezione (evento `imc:ritmo`). */
  metti(r: number = RITMI_VOCE[(RITMI_VOCE.indexOf(ritmoVoce()) + 1) % RITMI_VOCE.length]): void {
    localStorage.setItem('imc-voce-ritmo', String(r)); document.dispatchEvent(new Event('imc:ritmo')); Ascolta.tutti();
    if (typeof VoceStudio !== 'undefined') void Ascolta.tts().then(t => t?.setRate?.(r)).catch(() => undefined);   // L2: la voce di Claude cambia passo mentre legge
  },
  /** 22/12 (in prova, ok utente): su iPhone e iPad la lezione si evidenzia «Per frase» o «Per paragrafo» (spento all'inizio). */
  puoFrasi: (): boolean => CSS.supports('-webkit-touch-callout', 'none') && typeof Highlight != 'undefined',
  frasi: (): boolean => Ascolta.puoFrasi() && localStorage.getItem('imc-voce-frasi') === '1',
  mettiFrasi(si: boolean): void { localStorage.setItem('imc-voce-frasi', si ? '1' : '0'); document.dispatchEvent(new Event('imc:ritmo')); },
  tutti: (): void => document.querySelectorAll<HTMLElement>('[data-az="ascolta"]').forEach(Ascolta.segna),
  /** Il 🔊 acceso mostra la velocità quando non è 1×: in quiz e flashcard è l'unico posto dove si vede. */
  segna(el: HTMLElement): void {   // l'icona resta (il 🔊 diventa un'icona del set): accanto, la velocità in un suo span
    const r = ritmoVoce(), t = Ascolta.on() && r !== 1 && !el.dataset.ritmoAltrove ? Ascolta.nomeRitmo(r) : '', s = el.querySelector('.asc-ritmo');
    if (s) s.textContent = t; else if (t) el.append(h('span.asc-ritmo', null, t));
  },
  /** ⭐ tasti multifunzione: 🔊 accende e spegne; tenuto premuto, voce e velocità (raggiungibili anche da Altro › Aspetto). */
  tasto: <T extends HTMLElement>(el: T): T => (Ascolta.segna(el), lungo(el, () => [{ t: 'Scegli la voce', sotto: 'e provala', ic: 'altoparlante', f: Ascolta.scegli },
    ...(Ascolta.puoFrasi() ? [{ t: 'Evidenzia per ' + (Ascolta.frasi() ? 'paragrafo' : 'frase'), sotto: 'nella lezione', f: () => Ascolta.mettiFrasi(!Ascolta.frasi()) }] : []),
    ...[...RITMI_VOCE].sort((a, b) => a - b).map((r): VoceLungo => ({ t: 'Velocità ' + Ascolta.nomeRitmo(r), sotto: r === ritmoVoce() ? 'in uso' : undefined, f: () => Ascolta.metti(r) }))], 'Ascolta')),
};
/** U-052 I3: con le fonti arriva anche l'unica regola della mappa delle pagine (MappaLibro, chunk mappa-libro.js). */
/** 153 (17/12): figure dei libri ritagliate e visore unico (lezione, quiz, foto nei quiz, Wind nel lettore): pagina-libro.js e figure-libro.js. */
const fileFigure = () => caricaChunk('pagina-libro.js', () => typeof PaginaLibro !== 'undefined').then(() => caricaChunk('figure-libro.js', () => typeof FigureLibro !== 'undefined'));
/** 24/12: se un file cade a metà si richiede una volta. Prima quella schermata della lezione restava senza figure, e niente lo diceva. */
const caricaFigure = () => fileFigure().then(null, e => { if (!navigator.onLine) throw e; return new Promise(ok => setTimeout(ok, 2e3)).then(fileFigure); });
function caricaFontiStudio(): Promise<void> {
  return Promise.all([caricaChunk('fonti-studio.js', () => typeof FontiStudioUI !== 'undefined'), caricaChunk('mappa-libro.js', () => typeof MappaLibro !== 'undefined')]).then(() => undefined);
}
function caricaFontiDrive():Promise<void>{return caricaChunk('fonti-drive.js',()=>typeof FontiStudioDrive!=='undefined');}
/** 17/12: pagine ('eol') di un PDF di Drive che non arriva (in Claude il connettore si ferma a 10 MB) dal testo salvato della stessa versione;
 *  senza testo spiega cosa fare (FontiStudioDrive.alPosto). Un solo punto per coda, Crea quiz e strumenti. */
async function testoAlPosto(id:string,nome:string,e:unknown):Promise<string[]>{return testoPdfAlPosto({id,nome},e);}
/** Lo stesso col PdfLibro della Biblioteca: un PDF del dispositivo trova il testo della sua copia su Drive (p.drive). */
async function testoPdfAlPosto(p:PdfLibro,e:unknown):Promise<string[]>{await caricaFontiDrive();return FontiStudioDrive.alPosto(p,e);}
/** 17/12: il PDF o, se in Claude non arriva dal connettore (oltre 10 MB), le pagine ('eol') del testo salvato della stessa versione. */
function pdfOTesto<T>(b:Promise<T>,p:PdfLibro,passo?:(s:string)=>void):Promise<T|string[]>{return b.catch(e=>{passo?.('Leggo «'+p.nome+'» dal testo salvato…');return testoPdfAlPosto(p,e);});}
/** Testo ('spazi', come pdf.js) delle pagine da..a di un PDF o del suo testo salvato ('eol'). */
function pagineDi(b:FilePdf|string[],da:number,a:number,passo?:(s:string)=>void):Promise<Array<[number,string]>>{
  const out:Array<[number,string]>=[];
  if(Array.isArray(b)){for(let i=da;i<=Math.min(a,b.length);i++)out.push([i,TestoPdf.spaziDaEol(b[i-1]||'')]);return Promise.resolve(out);}
  return TestoPdf.con(b,async d=>{for(let i=da;i<=Math.min(a,d.numPages);i++){passo?.('Leggo pagina '+i+'…');out.push([i,await TestoPdf.pagina(d,i)]);}return out;});
}
/** 17/12: pagina n di un PDF di Drive dai blocchi da 9 MB che la PWA prepara (PdfPezzi): il documento vero di pdf.js, aperto a intervalli,
 *  con etichette e immagine. Solo in Claude; null se il libro non ha i blocchi. Il documento resta di PdfPezzi: chi lo usa non lo chiude. */
function paginaAPezzi(p:PdfLibro,n:number):Promise<{doc:Awaited<ReturnType<typeof TestoPdf.apri>>;n:number}|null>{return IN_ARTEFATTO?caricaChunk('pdf-pezzi.js',()=>typeof PdfPezzi!=='undefined').then(()=>PdfPezzi.pagina(p,n),()=>null):Promise.resolve(null);}
/** 16/12 intervento 13: la padronanza (motore-studio.js) apre la lezione sul concetto debole senza nominare il chunk della lezione. */
/** Un solo caricatore della lezione per gli ingressi fuori dal suo chunk (padronanza nel motore, voce del piano): per nome, così il motore non nomina Lezione. */
/** 16/12 notte: «Prepara la giornata» (chunk giornata.js). */
function conGiornata(id: string | string[] | Map<string, string[]>, q?: 'oggi' | 'domani'): void { caricaChunk('giornata.js', () => typeof PreparaGiornata !== 'undefined').then(() => PreparaGiornata.apri(id, q)).catch((e: Error) => avviso(e.message)); }
/** Un solo tasto «Prepara la giornata» (piano AI in Studio e scheda del libro, G-2): tocco = scelta di giornate e argomenti; tieni premuto = oggi, domani, tutto il piano. */
function tastoGiornata(id: string, a: Record<string, string> = {}): HTMLElement {
  return lungo(h('button.btn', { type: 'button', 'aria-label': 'Prepara la giornata', ...a, onclick: () => conGiornata(id) }, '🃏 Prepara la giornata'), () => [
    { t: 'Oggi', ic: 'oggi', f: () => conGiornata(id, 'oggi') }, { t: 'Domani', ic: 'cal', f: () => conGiornata(id, 'domani') },
    { t: 'Tutto il piano', sotto: 'solo quiz', ic: 'quiz', f: () => conStrumentiQuiz(() => CodaQuizUI.apri({ pianoId: id, tutte: true })) }], 'Prepara');
}
/** 18/12: il richiamo a fine lezione del piano usa lo stesso foglio del richiamo finale della sessione (chunk richiamo.js), non un secondo. */
function conRichiamo(p:PkPianoAI,v:VocePianoAI):void{caricaChunk('richiamo.js',()=>typeof RichiamoFinale!=='undefined').then(()=>RichiamoFinale.lezione(p,v),(e:Error)=>avviso('⚠️ Richiamo non disponibile: '+e.message));}
/** Il richiamo di una voce del piano dalla sua chiave (avviso del timer). */
function apriRichiamo(k?:string):void{for(const p of Studio.pianiAttivi())for(const g of p.giorni)for(const v of g.voci)if(v.k===k){conRichiamo(p as PkPianoAI,v as VocePianoAI);return;}}
/** L-B (21/12): nella PWA la lezione si crea solo in Claude; gli ingressi fuori da «Studia» (lettore, Wind) ci sono se una lezione di Claude
 *  copre le pagine da-a del libro: la più recente. Il motivo, detto uguale ovunque, è LEZIONE_IN_CLAUDE. */
const LEZIONE_IN_CLAUDE='Da completare in Claude: crea lì la lezione su queste pagine, qui arriva da sola.';
/** Apre la lezione sulle pagine del libro: una sola scrittura per lettore e Wind (L-B). */
function apriLezione(id:string,pp:number[],lz?:string):void{caricaChunk('lezione.js',()=>typeof Lezione!=='undefined').then(()=>Lezione.apri(id,pp,{id:lz})).catch((e:Error)=>avviso('Non riesco ad aprire la lezione: '+IA.leggibile(e)+'.'));}
/** Azione «lezione» nel prompt di Wind (chunk mascotte.js): in Claude crea, nella PWA riprende. */
const AZIONE_LEZIONE=():string=>'- lezione {da,a} = '+(IN_ARTEFATTO?'lezione con Wind (spiegazione passo passo e domande) sulle pagine da-a del libro aperto; proponila se chiede di spiegargli quelle pagine\n'
  :'riprende la lezione già creata in Claude sulle pagine da-a del libro aperto\n');
function lezioneDi(libroId:string,da:number,a=da):LezioneRec|undefined{const l=Stato.prendi<LibroRec>(libroId);return l&& Stato.tutti<LezioneRec>('lezione').filter(x=>!x.deleted&&x.fileId===libroId&&x.schermate?.length&&numeriOra(l,x).some(n=>n>=da&&n<=a)).sort((x,y)=>(y.updatedAt||0)-(x.updatedAt||0))[0];}
/** 25/12 (caso 7): una lezione nuova su pagine da controllare passa prima da «Libro e pagine» (conPagine). */
function conLezione<K extends 'perConcetto'|'dalPiano'>(k:K,...a:Parameters<(typeof Lezione)[K]>):void{
  if(k==='dalPiano'){const [p,v]=a as Parameters<(typeof Lezione)['dalPiano']>;if(!Stato.tutti<LezioneRec>('lezione').some(q=>q.piano===v.k))return conPagine(p,v,(x,y)=>versoLezione('dalPiano',x,y));}
  versoLezione(k,...a);}
function versoLezione<K extends 'perConcetto'|'dalPiano'>(k:K,...a:Parameters<(typeof Lezione)[K]>):void{caricaChunk('lezione.js',()=>typeof Lezione!=='undefined').then(()=>(Lezione[k] as (...x:unknown[])=>unknown)(...a)).catch((e:Error)=>avviso(e.message));}
/** 24/12: la verifica dello studio sta in strumenti-quiz.js (studio-verifica.js era al suo tetto). */
function caricaStudioVerifica():Promise<void>{return caricaStrumentiQuiz();}
function caricaControlliSessione(): Promise<void> { return caricaChunk('sessione-studio.js', () => typeof SessioneStudioUI !== 'undefined'); }
function conFontiStudio(fn: () => void): void { caricaFontiStudio().then(fn, (e: Error) => avviso('Fonti non disponibili: ' + e.message, 6000)); }
/** v0.61: attendibile (ImportaQuiz.apri usa il Validatore unico che sta lì). Carica prima il motore (IndicePagine). */
function caricaStrumentiQuiz(): Promise<void> {
  return Promise.all([caricaMotoreStudio(), caricaFontiStudio(), caricaImportaQuiz()]).then(() => caricaChunk('strumenti-quiz.js', () => typeof StrumentiQuiz !== 'undefined'));
}
/** R3 (23/12): lettura dei pacchetti quiz e «Quiz già pronti» fuori da app.js; il cuore (innesti nei corsi e nei piani) resta in ImportaDrive. */
function caricaImportaQuiz(): Promise<void> { return caricaChunk('importa-quiz.js', () => typeof ImportaQuiz !== 'undefined'); }
function conImportaQuiz(fn: () => void): void { caricaImportaQuiz().then(fn, (e: Error) => avviso('⚠️ Quiz già pronti non disponibili: ' + e.message, 6000)); }
function conStrumentiQuiz(fn: () => void): void {
  caricaStrumentiQuiz().then(fn, (e: Error) => avviso('⚠️ Strumenti quiz non disponibili: ' + e.message, 6000));
}
/** Redesign blocco 5: aiuti contestuali nel chunk aiuti.js; `zitto` = senza avviso se manca la rete (caricamento automatico). */
function conAiuti(fn: () => void, zitto = false): void {
  caricaChunk('aiuti.js', () => typeof Aiuti !== 'undefined').then(fn, (e: Error) => { if (zitto) console.warn('aiuti non caricati:', e.message); else avviso('⚠️ Suggerimenti non disponibili: ' + e.message); });
}
/** «Problemi tecnici» (registro locale) e registro d'uso (R6a): nel chunk uso.js. */
function apriProblemi(): void {
  caricaChunk('uso.js', () => typeof Uso !== 'undefined').then(() => Uso.problemi(), (e: Error) => avviso('⚠️ Registro non disponibile: ' + e.message));
}
/** K-02 (09/12): archivio delle registrazioni audio ('imc-audio': 'reg' = schede, 'pezzi' = audio a blocchi di 10 s). Unico punto che ne crea lo schema
 *  (lo usano il chunk della lezione audio, l'avviso all'avvio e lo svuotamento al cambio di account). */
function dbAudio(): Promise<IDBDatabase | null> {
  return new Promise(ok => {
    try {
      const rq = indexedDB.open('imc-audio', 1);
      rq.onupgradeneeded = () => { for (const n of ['reg', 'pezzi']) if (!rq.result.objectStoreNames.contains(n)) rq.result.createObjectStore(n); };
      rq.onsuccess = () => ok(rq.result); rq.onerror = () => ok(null); rq.onblocked = () => ok(null);
    } catch (_) { ok(null); }
  });
}
/** 24/12: quali registrazioni si stanno facendo o trascrivendo, anche in un'altra scheda: il segno è un lucchetto del browser, che cade da solo se la scheda muore.
 *  Senza lucchetti vale l'ora dell'ultimo blocco. */
async function audioPreso(): Promise<(m: { id: string; viva?: number }) => boolean> {
  const q = await navigator.locks?.query().catch(() => null);
  return m => q ? q.held!.some(x => x.name === 'imc-' + m.id) : Date.now() - (m.viva || 0) < 60000;
}
/** Mette il testo nell'appunto. false = non c'è riuscita, e lo ha già detto: l'audio (`salvo`: è nell'archivio) non si cancella. */
type Aggiungi = (md: string, salvo: boolean) => void | Promise<boolean>;
/** 27/11: la lezione audio sta nel chunk lezioni-audio.js (~6 KB fuori da app.js), caricato al primo uso. */
function lezioneAudio(contesto: { titolo: string; step: string; testo: string }, aggiungi: Aggiungi): void {
  caricaChunk('lezioni-audio.js', () => typeof Lezioni !== 'undefined').then(() => lezioneAudioUI(contesto, aggiungi), (e: Error) => avviso('⚠️ Lezione audio non disponibile: ' + e.message));
}
function conMotoreStudio(fn: () => void): void {
  caricaMotoreStudio().then(fn, (e: Error) => avviso('⚠️ Strumenti di studio non disponibili: ' + e.message, 6000));
}
