// 07-quizesporta.ts — 24/12 (spazio in app.js): «Esporta» di un quiz, uscito identico da 07-quizapp.ts; si apre da QuizApp.esporta.
const statDi = (domande: DomB[]) => { const o: Record<string, StatQ | undefined> = {}; for (const d of domande) { const s = Stato.prendi<StatQ>('sq-' + d.id); o[d.id] = s && !s.deleted ? s : undefined; } return o; };
/** Export 1 click (BP3 §3.1): testo compatto negli appunti + file .imcpack.json. */
async function esportaQuiz(domande: DomB[], f: 'errori' | 'illusione' | 'bloom3' | 'tutti', titolo: string, archetipo: string): Promise<number> {
  const sel = PaccoQuiz.daEsportare(domande, statDi(domande), f);
  if (!sel.length) { avviso(f === 'illusione' ? 'Nessuna illusione di competenza registrata.' : f === 'errori' ? 'Nessun errore da esportare.' : 'Nessuna domanda da esportare.'); return 0; }
  let copiato = true;
  try { await navigator.clipboard.writeText(PaccoQuiz.compatto(sel)); } catch (_) { copiato = false; /* appunti non disponibili: resta il file */ }
  const j = PaccoQuiz.pacchetto(sel, { titolo: titolo + ' · ' + ({ errori: 'errori', illusione: 'illusioni', bloom3: 'Bloom 3-4', tutti: 'tutte' } as any)[f], archetipo, modalita: Dominio.profilo().modalita, oggi: ymd(new Date()) });
  const a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify(j, null, 1)], { type: 'application/json' })), download: (titolo || 'quiz').replace(/[\\/:*?"<>|]+/g, '_') + '-' + f + '.imcpack.json' }) as HTMLAnchorElement;
  document.body.appendChild(a); a.click(); a.remove();
  avviso(sel.length + ' domande: ' + (copiato ? 'testo compatto copiato e ' : '') + 'pacchetto .imcpack scaricato' + (copiato ? '.' : ' (appunti non disponibili: il testo è nel file).'), 5000);
  return sel.length;
}
