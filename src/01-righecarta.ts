// Righe-carta (U-089, 09/12): un solo lettore di «domanda :: risposta» per appunti (Appunti.estraiCarte),
// quiz dagli appunti (Neuro.cloze) e import Markdown (ImportaCarte.daMarkdown). Modulo puro: lo carica anche la suite.
/** Righe dei modelli di appunto che non sono carte finché non si riempiono. */
const SEGNAPOSTO_CARTA = new Set(['domanda :: risposta', 'domanda-spunto? :: risposta', 'simbolo :: significato', 'errore che ho fatto :: cosa ricordare la prossima volta', '{{formula}}', '{{parola}}']);
/** Vero se la riga (senza punto elenco) è un segnaposto di modello o ha un completamento vuoto («{{…}}»). */
function segnapostoCarta(x: string): boolean { return SEGNAPOSTO_CARTA.has(x.toLowerCase().replace(/\s*::\s*/, ' :: ').replace(/\s+/g, ' ').trim()) || /\{\{\s*(?:…|\.\.\.)?\s*\}\}/.test(x); }
/** Il separatore «::» con gli spazi attorno (solo per replace: è globale). */
const SEP_CARTA = /\s*(?<!:)::(?!:)\s*/g;
/** «domanda :: risposta», anche senza spazi («a::b»); «:::» non conta. Un solo lettore per appunti, quiz dagli appunti e import .md. */
function rigaCarta(x: string): { f: string; r: string } | null {
  const m = /^(.+?)\s*(?<!:)::(?!:)\s*(.+)$/.exec(x.trim());
  return m && !segnapostoCarta(x) ? { f: m[1].trim(), r: m[2].trim() } : null;
}
