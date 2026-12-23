// 07-mano.ts — Scrittura a mano negli appunti (v0.31; v0.39 penne, forme, stabilizzazione: scouting Freenotes/GoodNotes/Notability).
//
// Scouting 13/11: GoodNotes / Notability (pagine a quadretti o righe, penna sensibile alla pressione,
// evidenziatore, gomma, scrittura → testo → quiz e flashcard con l'AI); web: Pointer Events danno
// pressione e inclinazione della Pencil su Safari iPad; Scribble di iPadOS può «mangiare» tratti sulle
// tele → blocchiamo i touch dello stilo sulla pagina; riconoscimento: modello visivo di Groq (Llama 4 Scout),
// gratuito con la stessa chiave, SOLO quando premi ✨, e il testo si controlla prima di usarlo.
//
// Dati: Appunto.mano = { t: tratti, h: altezza, sf: sfondo }. Coordinate su una larghezza logica di 1000.
// Tratto compatto: "colore|spessore|tipo|x,y,p x,y,p …" (tipo: p = penna, e = evidenziatore).

interface Mano { t: string[]; h: number; sf: 'quadretti' | 'righe' | 'puntini' | 'bianco' | 'cornell' | 'esercizio'; im?: ImgMano[]; tm?: 'contrasto' | 'scuro'; mp?: MappaMano[]; }
/** 14/12 mappe sul foglio a mano: fascia riservata a tutta larghezza da y a y+h (unità del foglio); dentro non si scrive (chunk mappe-mano.js). */
interface MappaMano { id: string; y: number; h: number }

// v0.39 tipi: p = stilografica (pressione), b = biro, m = matita, t = tratteggio, e = evidenziatore; 5° campo facoltativo = riempimento.
type Tratto = { c: string; w: number; k: string; p: number[][]; f?: string };
interface ImgMano { s: string; x: number; y: number; w: number; h: number; r?: 1; }   // r = risultato di un calcolo (senza cornice)
/** Curva da destra di `a` a sinistra di `b` (orizzontale ai due capi, come NotebookLM): i rami delle mappe e i legami di «Collegamento» nel quiz (22/12). */
function curvaRamo(a: PosMappa, b: PosMappa, scarto = 0): string {
  const x1 = a.x + a.w + scarto, y1 = a.y + a.h / 2, x2 = b.x, y2 = b.y + b.h / 2, dx = (x2 - x1) / 2;
  return 'M' + x1 + ' ' + y1 + 'C' + (x1 + dx) + ' ' + y1 + ' ' + (x2 - dx) + ' ' + y2 + ' ' + x2 + ' ' + y2;
}
const manoVuota = (m?: Mano) => !m || (!m.t.length && !(m.im && m.im.length) && !(m.mp && m.mp.length));

// ---------- v0.36: allegati (PDF, slide, foto) ----------
// PDF.js (Mozilla) viene caricato solo la prima volta che inserisci un PDF; le pagine diventano immagini
// JPEG leggere (larghezza 1000 px) da annotare a mano, e il loro testo va nel testo dell'appunto.
let pdfjsPronto: Promise<any> | null = null;
/** Intervento G (09/12): l'editor a penna sta nel chunk mano-editor.js, caricato al primo uso con il disegno: è pronto quando ci sono tutti e due. */
const editorMano = (): Promise<unknown> => Promise.all([disegnoMano(), caricaChunk('mano-editor.js', () => typeof paginaMano < 'u')]);
/** 23/12: tratti, foglio e immagine della pagina (07-manodisegno.ts) arrivano con la prima pagina a mano da mostrare. */
const disegnoMano = (): Promise<void> => caricaChunk('mano-disegno.js', () => typeof disegnaMano < 'u');
function caricaPdfJs(): Promise<any> {
  if ((window as any).pdfjsLib) return Promise.resolve((window as any).pdfjsLib);
  if (!pdfjsPronto) pdfjsPronto = new Promise((ok, ko) => {
    const s = document.createElement('script'); s.src = PDFJS + 'pdf.min.js';
    s.onload = () => { const L = (window as any).pdfjsLib; if (!L) return ko(new Error('PDF.js non disponibile')); L.GlobalWorkerOptions.workerSrc = PDFJS + 'pdf.worker.min.js'; ok(L); };
    s.onerror = () => { pdfjsPronto = null; ko(new Error('il lettore PDF non si è caricato: ricarica l’app (la prima volta serve la connessione)')); };
    document.head.appendChild(s);
  });
  return pdfjsPronto;
}