// 00-cornice.ts — R6 (U-040): difesa dal clickjacking. Primo file di app.js, gira prima di tutto il resto.
// GitHub Pages non permette intestazioni HTTP e `frame-ancestors` dentro un <meta> CSP è ignorato dal browser:
// la sola difesa possibile è qui. Se la pagina è dentro una cornice (iframe) di un altro sito, l'app non parte
// (nessun pulsante da far toccare «al buio») e resta solo un link che la apre in una finestra sua.
// L'eccezione finale ferma l'intero app.js (un solo script): niente avvio, niente service worker, niente dati letti.
/** 14/12 fusione F1: vero solo nella build per claude.ai (build-artefatto.mjs sostituisce il segnaposto). Lì l'app vive sempre in un
 *  iframe del visore di Claude, che è la cornice attesa; nella PWA il segnaposto resta tale e la guardia è quella di sempre. */
// P1-7 (17/12): String(…) perché esbuild, minificando app.js, calcolerebbe '__ARTEFATTO__' === 'si' in anticipo (false) e il segnaposto sparirebbe
const IN_ARTEFATTO = String('__ARTEFATTO__') === 'si';
/** Voce 98: frase unica per ciò che dentro Claude non si può fare (il connettore legge soltanto, niente accesso Google). */
const SOLO_APP = 'Dentro Claude Google è in sola lettura: si fa dall\'app installata.';
/** Il runtime che claude.ai mette in window.claude (contratto degli artefatti): si usa solo se IN_ARTEFATTO. */
interface ClaudeRuntime { use(capacita: string): Promise<unknown> }
function claudeRuntime(): ClaudeRuntime | null {
  const c = (window as unknown as { claude?: ClaudeRuntime }).claude;
  return IN_ARTEFATTO && c && typeof c.use === 'function' ? c : null;
}
if (window.top !== window.self && !IN_ARTEFATTO) {
  const b = document.body || document.documentElement;
  b.textContent = '';
  const a = document.createElement('a');
  a.href = location.href; a.target = '_blank'; a.rel = 'noopener noreferrer';
  a.textContent = 'Apri Il mio calendario';
  a.style.cssText = 'display:block;margin:24px;font:16px system-ui,sans-serif';
  b.appendChild(a);
  throw new Error('Il mio calendario non si apre dentro la pagina di un altro sito.');
}
