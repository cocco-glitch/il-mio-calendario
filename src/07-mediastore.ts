// ============================================================
// 07-mediastore.ts — v0.50 (BP1 §7, minimo utile): limite delle immagini prima dell'invio.
// 09/12 (D11, U-133): tolta `comprimiImmagine`, mai chiamata dall'app (le foto degli appunti si riducono in 07-mano.ts).
// - Limite visione: Groq 20 MB, Gemini inline ~20 MB → oltre, errore chiaro e nessun invio.
// ============================================================

const MediaStore = (() => {
  const LIMITE_VISIONE = 20 * 1024 * 1024;

  /** Byte reali di un data URL base64 (o di un URL qualsiasi: lunghezza). */
  function byteDataUrl(u: string): number {
    const i = u.indexOf(';base64,');
    if (i < 0) return u.length;
    const b64 = u.length - i - 8;
    return Math.floor(b64 * 3 / 4) - (u.endsWith('==') ? 2 : u.endsWith('=') ? 1 : 0);
  }

  /** Errore chiaro se l'immagine supera il limite dei modelli visivi: nessun invio. */
  function controllaVisione(u: string): void {
    const n = byteDataUrl(u);
    if (n > LIMITE_VISIONE) throw new Error('Immagine troppo grande per la lettura AI (' + (n / 1048576).toFixed(1) + ' MB, massimo 20 MB): riducila e riprova.');
  }

  return { byteDataUrl, controllaVisione };
})();
