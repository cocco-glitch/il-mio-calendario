// 07-bibliotecaappunti.ts — U-052 (11/12, R10): il 📎 degli Appunti e di Crea quiz sceglie poche pagine di un libro della
// Biblioteca. Chunk biblioteca-appunti.js (spostato da biblioteca.js per il suo tetto di 4 KB); si chiama da Biblioteca.perAppunti.

/** 03/12 T12: 📎 degli Appunti. Dispositivo o poche pagine di un libro: 'dev', il PDF con le pagine, o null se annullato. */
async function PdfPerAppunti(): Promise<'dev' | { f: File; da: number; max: number } | null> {
  // U-052 (R10): l'unica sorgente; al massimo 5 scelte, poi «Un altro libro…» con tutta la Biblioteca (prima i 6 PDF più recenti e basta)
  const tutti = libriScelta().flatMap(l => l.pdf.filter(x => x.id).map(x => ({ l, x }))), pdf = tutti.slice(0, tutti.length > 5 ? 4 : 5);
  if (!pdf.length) return 'dev';
  const nome = (c: { l: LibroRec; x: PdfLibro }) => c.l.nome + (c.l.pdf.length > 1 ? ' · ' + c.x.nome.replace(/\.pdf$/i, '') : '');
  const v = await chiedi('Cosa inserisco?', [{ testo: 'Un file dal dispositivo', valore: 'dev' }, ...pdf.map((c, i) => ({ testo: nome(c), valore: String(i) })),
    ...(tutti.length > pdf.length ? [{ testo: 'Un altro libro della Biblioteca…', valore: 'altro' }] : [])],
    'PDF, slide, foto o testo dal dispositivo, oppure alcune pagine di un libro della Biblioteca.');
  let c = v == null ? null : pdf[+v];
  if (v === 'altro') {
    const l = await scegliLibro('Da quale libro?'), suoi = l ? tutti.filter(t => t.l.id === l.id) : [];
    const k = suoi.length > 1 ? await chiedi('Quale file di «' + l!.nome + '»?', suoi.map((t, i) => ({ testo: t.x.nome, valore: String(i) }))) : '0';
    c = k == null ? null : suoi[+k] || null; if (!c) return null;
  }
  if (v !== 'dev' && !c) return null; if (!c) return 'dev';
  const r = await chiedi('Quali pagine del PDF?', [{ testo: 'Inserisci', valore: '' }], 'Numeri del PDF, non quelli stampati. Al massimo 20 pagine, es. 12-18.', '1-5');
  const m = r && r.match(/(\d+)\s*(?:[-–]\s*(\d+))?/); if (!m) return null;
  const da = Math.max(1, +m[1]), a = Math.max(da, m[2] ? +m[2] : da);
  avviso('📎 Prendo «' + c.l.nome + '» dalla Biblioteca…', 20000);
  const { blob } = await Biblioteca.file(c.x.id!);
  return { f: new File([blob], c.l.nome + ' p. ' + da + (a > da ? '-' + a : '') + '.pdf', { type: 'application/pdf' }), da, max: Math.min(20, a - da + 1) };
}
