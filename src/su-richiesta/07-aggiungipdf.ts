// 07-aggiungipdf.ts — 24/12/2026 (N35, richiesta dell'utente: aggiunta dei PDF lenta su iPad). I PDF scelti dal dispositivo entrano nella Biblioteca (chunk lettore-file.js).
// Prima ogni file stava in memoria da 3 a 4 volte insieme (byte, copia per la cache, copia per pdf.js e il suo lavoro): 903 MB per un PDF da 240. Ora si legge a pezzi da 8 MB.
// Dove va il PDF (doppioni, versioni, parti) lo decide BibliotecaUI.aggiungi. Test: test/pdf_dispositivo.py
interface AggiuntaPdf { ids: string[]; note: string[]; /** file rimasti fuori: perché, e se ha senso riprovare */ no: [File, string, boolean][]; annullato?: boolean; /** da Drive: i nomi rimasti fuori per un errore a metà */ rimasti?: string[];
  /** in Biblioteca ma non sul dispositivo: memoria piena */ persi?: number; /** note su PDF aggiunti a un libro uscito dal cestino */ tornati?: number; /** i file rimasti fuori, in una frase */ perche?: string }
const AggiungiPdf = (() => {
  const PIENO = 'Spazio del dispositivo esaurito: svuota il Cestino o usa Drive';
  /** N35 (24/12): un PDF alla volta, con l'avanzamento a `dico`. Un file che non va non ferma gli altri (lo spazio finito sì); «Annulla» tiene i finiti. Un libro nasce solo a file salvato e riletto. */
  const AP = 'imc-aggiungo';
  async function giro(files: File[], out: AggiuntaPdf, entra: (pdf: PdfLibro) => Promise<void>, dico: (i: number, testo: string, quota: number) => void): Promise<AggiuntaPdf> {
    await caricaBibliotecaUI(); const { citato, giaPresente, liberaCache } = BibliotecaUI, { libri } = Biblioteca;
    const orfano = async (id: string | null) => { if (id && !citato(libri(), id)) await liberaCache(id); localStorage.removeItem(AP); };
    await orfano(localStorage.getItem(AP));   // app chiusa a metà: i byte senza libro
    for (const [i, f] of files.entries()) {
      const passo = (t: string, q = 1) => { if (out.annullato) throw 0; dico(i, t, q); };
      let nuovo = '';
      try {
        passo('Leggo il file…', 0); if (!f.size) throw Error('Il file è vuoto');
        const pc = (t: string) => (q: number) => passo(t + ' ' + Math.round(q * 100) + '%', q), hash = await improntaPdf(f.stream(), f.size, pc('Leggo il file…')), id = 'locale-' + hash, gia = giaPresente(libri(), id);
        if (!gia || !await PdfCache.presente(id + '@' + hash)) {   // anche un doppione rimette i byte persi dalla cache
          passo('Lo salvo…'); if (!gia) try { localStorage.setItem(AP, nuovo = id); } catch (_) { /* memoria piccola piena: si perde solo la pulizia dopo una chiusura a metà */ }
          if (!await PdfCache.conserva(id, f, hash).catch(() => false)) { await f.slice(-1).arrayBuffer(); throw Error(PIENO); }
          // la copia si rilegge tutta: un file di iCloud può diventare illeggibile mentre si copia
          const c = await PdfCache.blob(id, hash);
          if (await improntaPdf(c?.stream(), f.size, pc('Controllo la copia…')).catch(e => { if (out.annullato) throw e; }) !== hash) { if (gia) await liberaCache(id); throw Error(ILLEGGIBILE); }
        }
        passo('Conto le pagine…'); const conta = async (d: { numPages: number }) => d.numPages, pagine = gia ? undefined : f.size < 1e7 ? await TestoPdf.con(f, conta) : await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined').then(() => PdfPezzi.con(f, conta));
        passo('Conto le pagine…'); await entra({ nome: f.name, id, versione: hash, pagine });
        localStorage.removeItem(AP);
      } catch (e) {
        await orfano(nuovo); if (out.annullato) { out.no.push(...files.slice(i).map(f => [f, 'Annullato', true] as [File, string, boolean])); break; }
        const perso = await f.slice(0, 1).arrayBuffer().then(() => 0, () => 1);   // spostato o cambiato mentre si leggeva: a volte il browser dice solo «network error»
        const t = perso ? ILLEGGIBILE : String((e as Error)?.message || e), n = (e as Error)?.name || '', pieno = t === PIENO;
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
