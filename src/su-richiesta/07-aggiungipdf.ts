// 07-aggiungipdf.ts — 24/12/2026 (N35, richiesta dell'utente: aggiunta dei PDF lenta su iPad). I PDF scelti dal dispositivo entrano nella Biblioteca (chunk lettore-file.js).
// Prima ogni file stava in memoria da 3 a 4 volte insieme (byte, copia per la cache, copia per pdf.js e il suo lavoro): 903 MB per un PDF da 240. Ora si legge a pezzi da 8 MB.
// Dove va il PDF (doppioni, versioni, parti) lo decide BibliotecaUI.aggiungi. Test: test/pdf_dispositivo.py
interface AggiuntaPdf { ids: string[]; note: string[]; /** file rimasti fuori: perché, e se ha senso riprovare */ no: [File, string, boolean][]; annullato?: boolean; /** da Drive: i nomi rimasti fuori per un errore a metà */ rimasti?: string[]; /** in Biblioteca ma non sul dispositivo: memoria piena */ persi?: number; /** i file rimasti fuori, in una frase */ perche?: string }
/** SHA-256 a pezzi: sha256Passo aggiunge a `H` i blocchi interi da 64 byte di `b`; sha256Fine l'ultimo pezzo (`tot` = byte di tutto) e dà l'esadecimale. crypto.subtle vuole il
 *  file intero in memoria. L'impronta è la stessa: gli id «locale-…» non cambiano. Scritto per esteso perché con le funzioni d'appoggio andava a un terzo (60 invece di 170 MB/s). */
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
const AggiungiPdf = (() => {
  const ILLEGGIBILE = 'Non riesco a leggerlo: aprilo nell’app File, poi riprova', PIENO = 'Spazio del dispositivo esaurito: svuota il Cestino o usa Drive';
  /** Impronta (la stessa di sempre) letta a pezzi, del file o della sua copia: in memoria sta un pezzo. Se arrivano meno byte di `tot` è un errore. */
  async function impronta(s: ReadableStream<Uint8Array> | null | undefined, tot: number, passo: (q: number) => void): Promise<string> {
    if (s && tot < 1e7) {   // sotto i 10 MB a pezzi non si risparmia memoria e si perde tempo: 50 lezioni da 5 MB in 15 secondi invece di 8
      const b = await new Response(s).arrayBuffer().catch(() => null); if (b?.byteLength !== tot) throw Error(ILLEGGIBILE);
      return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join('');
    }
    const H = [...SHA_H], l = s?.getReader(); let r = new Uint8Array(0), n = 0, u = 0;
    if (l) for (;;) {
      const { done, value } = await l.read(); if (done) break;
      let b = value; if (r.length) { b = new Uint8Array(r.length + value.length); b.set(r); b.set(value, r.length); } sha256Passo(H, b); r = b.slice(b.length - b.length % 64); n += value.length;
      if (n - u > 4e6) { passo((u = n) / tot); await new Promise(k => setTimeout(k)); }   // una pausa: la percentuale si disegna e i pezzi letti si liberano
    }
    if (n !== tot) throw Error(ILLEGGIBILE); return sha256Fine(H, r, n);
  }
  /** N35 (24/12): un PDF alla volta, con l'avanzamento a `dico`. Un file che non va non ferma gli altri (lo spazio finito sì); «Annulla» tiene i finiti. Un libro nasce solo a file salvato e riletto. */
  const AP = 'imc-aggiungo';
  async function giro(files: File[], out: AggiuntaPdf, entra: (pdf: PdfLibro) => Promise<void>, dico: (i: number, testo: string, quota: number) => void): Promise<AggiuntaPdf> {
    const { citato, giaPresente, liberaCache } = BibliotecaUI, { libri } = Biblioteca;
    const orfano = async (id: string | null) => { if (id && !citato(libri(), id)) await liberaCache(id); localStorage.removeItem(AP); };
    await orfano(localStorage.getItem(AP));   // app chiusa a metà: i byte senza libro
    for (const [i, f] of files.entries()) {
      const passo = (t: string, q = 1) => { if (out.annullato) throw 0; dico(i, t, q); };
      let nuovo = '';
      try {
        passo('Leggo il file…', 0); if (!f.size) throw Error('Il file è vuoto');
        const pc = (t: string) => (q: number) => passo(t + ' ' + Math.round(q * 100) + '%', q), hash = await impronta(f.stream(), f.size, pc('Leggo il file…')), id = 'locale-' + hash, gia = giaPresente(libri(), id);
        if (!gia || !await PdfCache.presente(id + '@' + hash)) {   // anche un doppione rimette i byte persi dalla cache
          passo('Lo salvo…'); if (!gia) try { localStorage.setItem(AP, nuovo = id); } catch (_) { /* memoria piccola piena: si perde solo la pulizia dopo una chiusura a metà */ }
          if (!await PdfCache.conserva(id, f, hash).catch(() => false)) { await f.slice(-1).arrayBuffer(); throw Error(PIENO); }
          // la copia si rilegge tutta: un file di iCloud può diventare illeggibile mentre si copia
          const c = await (await caches.open('imc-pdf')).match(location.origin + '/__pdf/' + encodeURIComponent(id + '@' + hash));
          if (await impronta(c?.body, f.size, pc('Controllo la copia…')).catch(e => { if (out.annullato) throw e; }) !== hash) { if (gia) await liberaCache(id); throw Error(ILLEGGIBILE); }
        }
        passo('Conto le pagine…'); const conta = async (d: { numPages: number }) => d.numPages, pagine = gia ? undefined : f.size < 1e7 ? await TestoPdf.con(f, conta) : await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined').then(() => PdfPezzi.con(f, conta));
        passo('Conto le pagine…'); await entra({ nome: f.name, id, versione: hash, pagine });
        localStorage.removeItem(AP);
      } catch (e) {
        await orfano(nuovo); if (out.annullato) { out.no.push(...files.slice(i).map(f => [f, 'Annullato', true] as [File, string, boolean])); break; }
        const t = String((e as Error)?.message || e), n = (e as Error)?.name || '', pieno = t === PIENO;
        out.no.push(...(pieno ? files.slice(i) : [f]).map(f => [f, n === 'PasswordException' ? 'PDF protetto da password' : /^(Invalid|Missing)PDF/.test(n) ? 'Il file non è un PDF leggibile' : /^Not(Readable|Found)/.test(n) ? ILLEGGIBILE : t, !/^(Password|Invalid|Missing)/.test(n) && !!f.size] as [File, string, boolean]));
        if (pieno) break;
      }
    }
    if (!out.annullato) out.perche = out.no.map(([f, t]) => '«' + f.name + '»: ' + t + '.').join(' ');
    return out;
  }
  /** Un'aggiunta alla volta, anche fra due schede: la pulizia iniziale toglierebbe all'altra il file che sta salvando. */
  const conserva = (...a: Parameters<typeof giro>): Promise<AggiuntaPdf> => navigator.locks ? navigator.locks.request(AP, () => giro(...a)) as Promise<AggiuntaPdf> : giro(...a);
  return { conserva };
})();
