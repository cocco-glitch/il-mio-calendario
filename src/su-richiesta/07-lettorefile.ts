// 07-lettorefile.ts — 156 (17/12): l'unico lettore del testo dei file scelti dal dispositivo (chunk lettore-file.js, ≤ 3 KB).
// PDF con pdf.js (TestoPdf; scansione → OCR delle prime pagine), foto con l'OCR sul dispositivo (OcrPdf, ita+eng), .txt/.md e
// Word .docx letto in locale (zip + word/document.xml, DecompressionStream 'deflate-raw'). Lo usano il programma d'esame del
// wizard «Crea piano» (più file per materia) e gli allegati degli Appunti (testo e Word). Niente esce dal dispositivo.

const LettoreFile = (() => {
  const ACCETTA = '.pdf,image/*,.txt,.md,text/plain,text/markdown,.docx';
  type Tipo = 'pdf' | 'foto' | 'testo' | 'docx' | '';
  const tipo = (f: File): Tipo => /\.pdf$/i.test(f.name) || f.type === 'application/pdf' ? 'pdf' : /\.docx$/i.test(f.name) ? 'docx'
    : /\.(txt|md)$/i.test(f.name) || f.type.startsWith('text/') ? 'testo' : f.type.startsWith('image/') || /\.(jpe?g|png|heic|webp)$/i.test(f.name) ? 'foto' : '';
  const ENT: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
  /** Testo di un .docx: paragrafi su righe, tabulazioni e a capo; entità decodificate. Puro sui byte (testato in Node). */
  async function docx(f: Blob): Promise<string> {
    const b = new Uint8Array(await f.arrayBuffer()), dv = new DataView(b.buffer, b.byteOffset, b.byteLength), td = new TextDecoder();
    let e = b.length - 22; while (e >= 0 && dv.getUint32(e, true) !== 0x06054b50) e--;
    if (e < 0) throw new Error('non è un file Word (.docx)');
    for (let i = 0, p = dv.getUint32(e + 16, true); i < dv.getUint16(e + 10, true); i++) {
      const ln = dv.getUint16(p + 28, true), off = dv.getUint32(p + 42, true);
      if (td.decode(b.subarray(p + 46, p + 46 + ln)) === 'word/document.xml') {
        const d = off + 30 + dv.getUint16(off + 26, true) + dv.getUint16(off + 28, true), dati = b.slice(d, d + dv.getUint32(p + 20, true));
        const xml = dv.getUint16(p + 10, true) === 0 ? td.decode(dati) : await new Response(new Blob([dati]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
        return xml.replace(/<w:tab\/>/g, '\t').replace(/<w:br[^>]*\/>/g, '\n').replace(/<\/w:p>/g, '\n').replace(/<[^>]+>/g, '')
          .replace(/&(#x?[0-9a-f]+|\w+);/gi, (m, c: string) => c[0] === '#' ? String.fromCodePoint(parseInt(c.slice(c[1] === 'x' || c[1] === 'X' ? 2 : 1), c[1] === 'x' || c[1] === 'X' ? 16 : 10)) : ENT[c] || m)
          .replace(/\n{3,}/g, '\n\n').trim();
      }
      p += 46 + ln + dv.getUint16(p + 30, true) + dv.getUint16(p + 32, true);
    }
    throw new Error('testo del file Word non trovato');
  }
  const ocr = () => caricaChunk('ocr-pdf.js', () => typeof OcrPdf !== 'undefined');
  /** PDF: testo delle prime `max` pagine; se è una scansione, OCR delle prime 10. */
  const pdf = (f: Blob, max: number) => TestoPdf.con(f, async doc => {
    const n = Math.min(doc.numPages, max), t: string[] = [];
    for (let i = 1; i <= n; i++) t.push((await TestoPdf.pagina(doc, i, 'eol')).replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim());
    if (t.join('').trim().length > 20 * n) return t.join('\n').trim();
    await ocr(); return OcrPdf.con(async leggi => { const o: string[] = []; for (let i = 1; i <= Math.min(n, 10); i++) o.push(await leggi(doc, i)); return o.join('\n').trim(); });
  });
  /** Testo di un file qualsiasi tra quelli accettati; errore leggibile per un formato non letto. */
  async function testo(f: File, max = 60): Promise<string> {
    const k = tipo(f);
    if (k === 'testo') return (await f.text()).trim();
    if (k === 'docx') return docx(f);
    if (k === 'pdf') return pdf(f, max);
    if (k === 'foto') { await ocr(); return (await OcrPdf.foto([f]))[0].trim(); }
    throw new Error('formato non letto: scegli PDF, foto, testo o Word (.docx)');
  }
  return { ACCETTA, tipo, docx, testo };
})();
