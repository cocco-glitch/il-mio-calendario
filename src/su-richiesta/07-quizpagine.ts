// 07-quizpagine.ts — «Quiz su più pagine» di Wind: dal testo delle pagine del PDF aperto al generatore dei quiz.
// Dal 27/12 sta nel chunk lettore.js: serve solo a libro aperto, quando il lettore c'è già (mascotte.js era al suo tetto).
async function quizPagine(da: number, a: number, n: number, l: ReturnType<typeof Lettore.ora>, messaggio: (chi: 'lei', t: string) => HTMLElement, umore: (f: 'pensa' | 'confusa' | 'felice') => void): Promise<void> {
  let nota = '', t = '';
  if (!l || !(da >= 1 && a >= da)) { messaggio('lei', l ? '«Da p.» deve venire prima di «A p.».' : 'Apri prima un libro della Biblioteca nel lettore dei PDF.'); return; }
  if (a - da > 19) nota = 'Massimo 20 pagine. ';
  a = Math.min(a, da + 19, l.fine);
  umore('pensa'); const att = messaggio('lei', 'Leggo…');
  try { for (let i = da; i <= a; i++) t += '[[' + l.libro + ', p. ' + i + ']]\n' + await l.testo(i) + '\n\n'; } catch (_) { /* pagina fuori dal PDF */ }
  if (t.length > 6e4) { t = t.slice(0, 6e4);   // tetto di caratteri al generatore: ~20 pagine piene
    nota += 'Testo tagliato a 60.000 caratteri. '; }
  // pagine fuori dal PDF o scansionate (senza testo): lo dice invece di mandare un quiz vuoto
  if (t.replace(/\[\[.*\]\]|\s/g, '').length < 50) { att.textContent = 'Pagine senza testo: prova l’OCR nel ⋯.'; umore('confusa'); return; }
  att.textContent = nota + 'Quiz sulle pagine ' + da + '–' + a + '.'; umore('felice');
  CreaQuiz.daTesto({ argomento: l.libro + (a > da ? ', pp. ' + da + '–' : ', p. ') + a, testoIncollato: t.trim(), nMcq: Math.max(1, Math.min(30, n || 10)), nFill: 0 });
}
