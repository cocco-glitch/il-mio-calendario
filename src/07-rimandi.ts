// =====================================================================
// 07-rimandi.ts — Rimandi (R1, 23/12/2026): un solo lettore dei rimandi alle pagine nel testo (le figure: FigureLibro.nominate).
// Forma dell'app: [p. N] e [pp. N-M] = il libro della lezione; [S1 p. N] = un'altra fonte, chiave davanti. Mai [[…]] nelle lezioni
// (negli appunti è il collegamento a un appunto). Una fonte che non si conosce non è mai una pagina del libro, né un motivo per
// togliere la frase. ⭐ universalità: regole sulla forma del rimando, IT ed EN, mai su una fonte o una materia.
// =====================================================================
const Rimandi = (() => {
  // il numero: cifre o romani, non seguito da lettere né da decimali («p. 0,03» è un valore, non una pagina)
  const N = '(?:\\d{1,5}|[ivxlcdm]+)(?![\\p{L}\\d]|[.,]\\d)', NN = '(' + N + ')(?:\\s*[-–]\\s*(' + N + '))?\\s*', PAG = '(?:pp?\\.|pagg?\\.?|pagin[ae]|pages?)\\s*';
  /** Il rimando com'è scritto nell'app, con lo spazio prima. */
  const CIT = /\s*\[pp?\.\s*[^\]]*\]/gi;
  const SCRITTO = RegExp('[[(](?:(?:vedi|cfr\\.?|see)\\s+)?' + PAG + NN + '[\\])]', 'giu');
  // con la fonte davanti: una chiave (S1) o un nome senza cifre; un numero nel nome resta nel testo, così si controlla («[circa 90 volte, p. 42]»)
  const FONTE = RegExp('(?:\\[\\[?\\s*(?:[a-z]\\d{0,2},?\\s+|[^\\[\\]\\d=<>%]{1,60}[,\\s]\\s*)?)?(?<!\\p{L})(?:' + PAG + '|(?:slides?|diapositiv[ae])\\s*)' + NN + '\\]{1,2}', 'giu');
  /** «[pag. 42]», «(p. 42)», «(see pages 7-8)» → «[p. 42]», «[pp. 7-8]»: prima riparare. Chi è già scritto bene non cambia. */
  const unifica = (t: string) => t.replace(SCRITTO, (c, a: string, b?: string) => /^\[pp?\./i.test(c) ? c : b ? '[pp. ' + a + '-' + b + ']' : '[p. ' + a + ']');
  /** Il testo senza rimandi: per i numeri, i conteggi, la voce. */
  const togli = (t: string) => unifica(t).replace(/\[pp?\.[^\]]*\]/gi, '').replace(FONTE, '');
  /** C'è almeno un rimando, di qualunque fonte? */
  const cita = (t: string) => { const u = unifica(t); return /\[pp?\.\s*[0-9ivxlcdm]/i.test(u) || u.search(FONTE) >= 0; };
  /** Le pagine del libro citate, come etichette («[pp. 42-43]» → 42 e 43). */
  const etichette = (t: string) => Array.from(unifica(t).matchAll(/\[pp?\.\s*([^\]]+)\]/gi)).flatMap(m => m[1].split(/\s*[-–,]\s*/));
  /** La prima pagina di una fonte scritta a parole («Libro, cap. 3, p. 133» → «133»; «cap. 3» non è una pagina); '' se manca. */
  const num = (f: unknown, romani = false) => (romani ? /\bpp?\.\s*(\d{1,5}|[ivxlcdm]+)\b/i : /\bpp?\.\s*(\d+)/i).exec(String(f || ''))?.[1] || '';
  return { CIT, unifica, togli, cita, etichette, num };
})();
