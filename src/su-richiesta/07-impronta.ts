// 07-impronta.ts — 24/12/2026: SHA-256 di un PDF letto a pezzi (chunk lettore-file.js). La usano la copia su Drive e la riparazione delle versioni sostituite (6g.1.aa), poi «Aggiungi» (N35).
/** SHA-256 a pezzi: sha256Passo aggiunge a `H` i blocchi interi da 64 byte di `b`; sha256Fine l'ultimo pezzo (`tot` = byte di tutto) e dà l'esadecimale. crypto.subtle vuole il
 *  file intero in memoria. L'impronta è la stessa: gli id «locale-…» non cambiano. Scritto per esteso perché con le funzioni d'appoggio andava a un terzo (60 invece di 170 MB/s). */
const ILLEGGIBILE = 'Non riesco a leggerlo: aprilo nell’app File, poi riprova';   // anche per «Aggiungi»
const SHA_W = new Int32Array(64); let shaKI: Int32Array | undefined;   // al primo uso: i test Node caricano il chunk senza app.js
function sha256Passo(H: number[], p: Uint8Array): void {
  const w = SHA_W, k = shaKI ||= Int32Array.from(SHA_K);
  for (let o = 0; o + 64 <= p.length; o += 64) {
    for (let i = 0; i < 16; i++) w[i] = (p[o + i * 4] << 24) | (p[o + i * 4 + 1] << 16) | (p[o + i * 4 + 2] << 8) | p[o + i * 4 + 3];
    for (let i = 16; i < 64; i++) {
      const x = w[i - 15], y = w[i - 2];
      w[i] = w[i - 16] + w[i - 7] + ((x >>> 7 | x << 25) ^ (x >>> 18 | x << 14) ^ (x >>> 3)) + ((y >>> 17 | y << 15) ^ (y >>> 19 | y << 13) ^ (y >>> 10));
    }
    let a = H[0] | 0, b = H[1] | 0, c = H[2] | 0, d = H[3] | 0, e = H[4] | 0, f = H[5] | 0, g = H[6] | 0, h = H[7] | 0;
    for (let i = 0; i < 64; i++) {
      const t = (h + ((e >>> 6 | e << 26) ^ (e >>> 11 | e << 21) ^ (e >>> 25 | e << 7)) + ((e & f) ^ (~e & g)) + k[i] + w[i]) | 0;
      const u = (((a >>> 2 | a << 30) ^ (a >>> 13 | a << 19) ^ (a >>> 22 | a << 10)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      h = g; g = f; f = e; e = (d + t) | 0; d = c; c = b; b = a; a = (t + u) | 0;
    }
    H[0] += a; H[1] += b; H[2] += c; H[3] += d; H[4] += e; H[5] += f; H[6] += g; H[7] += h;
    for (let i = 0; i < 8; i++) H[i] |= 0;
  }
}
function sha256Fine(H: number[], b: Uint8Array, tot = b.length): string {
  sha256Passo(H, b); const r = b.subarray(b.length - b.length % 64), u = new Uint8Array(r.length < 56 ? 64 : 128), v = new DataView(u.buffer);
  u.set(r); u[r.length] = 0x80; v.setUint32(u.length - 8, tot / 2 ** 29); v.setUint32(u.length - 4, tot << 3); sha256Passo(H, u);
  return H.map(x => (x >>> 0).toString(16).padStart(8, '0')).join('');
}
/** Impronta (la stessa di sempre) letta a pezzi, del file o della sua copia: in memoria sta un pezzo. Se arrivano meno byte di `tot` è un errore. */
async function improntaPdf(s: ReadableStream<Uint8Array> | null | undefined, tot: number, passo?: (q: number) => void): Promise<string> {
  if (s && tot < 1e7) {   // sotto i 10 MB a pezzi non si risparmia memoria e si perde tempo: 50 lezioni da 5 MB in 15 secondi invece di 8
    const b = await new Response(s).arrayBuffer().catch(() => null); if (b?.byteLength !== tot) throw Error(ILLEGGIBILE);
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join('');
  }
  const H = [...SHA_H], l = s?.getReader(); let r = new Uint8Array(0), n = 0, u = 0;
  if (l) for (;;) {
    const { done, value } = await l.read(); if (done) break;
    let b = value; if (r.length) { b = new Uint8Array(r.length + value.length); b.set(r); b.set(value, r.length); } sha256Passo(H, b); r = b.slice(b.length - b.length % 64); n += value.length;
    if (n - u > 4e6) { u = n; passo?.(n / tot); await new Promise(k => setTimeout(k)); }   // una pausa: la percentuale si disegna e i pezzi letti si liberano
  }
  if (n !== tot) throw Error(ILLEGGIBILE); return sha256Fine(H, r, n);
}
