// 07-copievere.ts — 26/12/2026 (R49, trovato da D): prima di cancellare i dati da questo dispositivo si guarda se le copie dei PDF su Drive ci sono davvero. Il segno `drive` del libro
// (e quello di registrazioni e foto) dice solo che un giorno la copia è salita: se l'utente svuota «Biblioteca app», cestina o elimina i file, l'app non lo sa e toglieva l'ultima copia senza chiedere (12 PDF → 0).
// Su Drive si legge soltanto, e si ricopia ciò che manca: niente si cancella e niente esce dal cestino. Ospite di fonti-indice.js. Test: test/copie_vere.py
const CopieVere = (() => {
  type FileSu = { sha256Checksum?: string; appProperties?: { imcHash?: string } }; const impronta = (f: FileSu) => f.sha256Checksum || f.appProperties?.imcHash;   // dove Drive non la calcola vale l'etichetta; senza nessuna delle due non è una copia
  type Voce = { id?: string; versione?: string; drive?: string };
  /** Le impronte dei PDF scelti dal dispositivo che hanno i byte qui. */
  async function qui(): Promise<Set<string>> {
    return new Set(typeof caches === 'undefined' ? [] : (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1] || '').split('@')[0]).filter(delDispositivo));
  }
  /** Le registrazioni finite su questo dispositivo. Se l'archivio non si legge è un errore, non «nessuna». */
  async function audio(): Promise<RegAudio[]> { const r = await Proteggi.negozio<RegAudio[]>('readonly', x => x.getAll()); if (!r) throw Error(Proteggi.NON_LETTO); return r.filter(m => m && m.n > 0); }
  const CODA = 'imc-allegati-attesa', CONTATE = 'imc-allegati-contate';
  /** Le foto degli appunti che sono qui. Allegati.riconta le mette tutte in coda: si leggono e la coda torna com'era, se no «solo qui» le conterebbe anche con la copia a posto. */
  async function foto(): Promise<string[]> {
    const c = localStorage.getItem(CODA), k = localStorage.getItem(CONTATE); localStorage.removeItem(CONTATE);
    try { if (await Allegati.riconta(true) === null) throw Error(Proteggi.NON_LETTO); return Allegati.attesa(); }
    finally { if (c === null) localStorage.removeItem(CODA); else localStorage.setItem(CODA, c); if (k) localStorage.setItem(CONTATE, k); }
  }
  /** La cartella `nome` dell'app. Quella ricordata può essere nel cestino, e le copie nuove ci finirebbero dentro: allora si ricerca. */
  async function cartella(D: typeof Drive, nome: string): Promise<string> {
    const id = await D.sottocartella(nome), f = await file(D, id, 'trashed'); if (!f?.trashed && f) return id;
    Drive.dimenticaCartelle(); return D.sottocartella(nome);
  }
  const file = (D: typeof Drive, id: string, fields: string) => D.api('files/' + id, { query: { fields } }).catch((e: Error) => { if (/^Drive 404/.test(e.message)) return null; throw e; }) as Promise<FileSu & { trashed?: boolean } | null>;
  /** Tutto l'elenco di una cartella, fuori dal cestino. Un elenco a metà è un errore, non un elenco. */
  async function elenco(D: typeof Drive, nome: string): Promise<(FileSu & { id: string; name?: string; size?: string })[]> {
    const cart = await cartella(D, nome), out: (FileSu & { id: string; name?: string; size?: string })[] = []; let pageToken = '';
    do {
      const r = await D.api('files', { query: { q: "'" + cart + "' in parents and trashed = false", fields: 'nextPageToken,incompleteSearch,files(id,name,size,sha256Checksum,appProperties)', pageSize: '1000', ...(pageToken ? { pageToken } : {}) } }) as { files?: typeof out; nextPageToken?: string; incompleteSearch?: boolean };
      if (!r.files || r.incompleteSearch) throw new Error('Drive: elenco di «' + nome + '» incompleto');
      out.push(...r.files); pageToken = r.nextPageToken || '';
    } while (pageToken);
    return out;
  }
  /** Un file che nell'elenco non c'è (spostato, elenco vuoto per sbaglio) o non torna: si guarda lui. La sua impronta, o niente se è nel cestino (anche solo la sua cartella) o non esiste più. */
  async function uno(D: typeof Drive, id: string): Promise<string | undefined> {
    const f = await file(D, id, 'trashed,sha256Checksum,appProperties'); return !f || f.trashed ? undefined : impronta(f);
  }
  /** Toglie il segno ai PDF di qui la cui copia non c'è, o è di un'altra versione; ritorna quanti. Se Drive non risponde lancia, e i segni restano. */
  async function pdf(D: typeof Drive): Promise<number> {
    const ids = await qui(), voci = (l: LibroRec) => [...elencoDi(l.pdf), ...elencoDi(l.pdfCestino)].flatMap(p => [p, ...elencoDi(p.precedenti)]).filter(x => x.drive && x.id && ids.has(x.id));
    const libri = Stato.tutti<LibroRec>('libro').filter(l => voci(l).length); if (!libri.length) return 0;
    const m = new Map((await elenco(D, 'Biblioteca app')).map(f => [f.id, impronta(f)])), buona = (x: Voce, h?: string) => h === (x.versione || x.id!.slice(7)); let n = 0;
    for (const l of libri) { let via = 0;
      for (const x of voci(l)) if (!buona(x, m.get(x.drive!)) && !buona(x, await uno(D, x.drive!))) { delete x.drive; via++; }
      if (via) { n += via; await Stato.salva(l); } }
    return n;
  }
  /** Tornano in coda le foto che su Drive non ci sono, o sono vuote. */
  async function immagini(D: typeof Drive): Promise<void> {
    const l = await foto(); if (!l[0]) return; const su = new Set((await elenco(D, Allegati.CARTELLA)).filter(f => f.size !== '0').map(f => f.name));
    const manca = l.filter(r => !su.has(r.slice('imc-img:'.length).replace(/[^a-z0-9]/gi, '') + '.img')); if (manca[0]) localStorage.setItem(CODA, JSON.stringify([...new Set([...Allegati.attesa(), ...manca])]));
  }
  async function controlla(D: typeof Drive): Promise<number> {
    const reg = (await audio()).filter(m => !Proteggi.daCaricare(m)); if (reg[0]) { const l = new Map((await elenco(D, 'Lezioni audio')).map(f => [f.id, f])); await caricaChunk('audio-drive.js', () => typeof AudioDrive !== 'undefined'); await AudioDrive.controlla(D, reg, l); }
    await immagini(D); return pdf(D);
  }
  /** Da chiamare prima di cancellare: controlla e, senza `guarda`, ricopia PDF e foto che mancano e ricontrolla (le registrazioni le ricarica Proteggi.caricaAudio, subito dopo).
   *  false = non si è potuto sapere: chi cancella si ferma. Ciò che resta senza copia lo conta Proteggi.soloQui. */
  async function sicure(guarda?: boolean): Promise<boolean> {
    try {
      const D = Drive.per(), n = await controlla(D); if (guarda) return true;
      if (Allegati.attesa().length) { await Allegati.caricaInAttesa(); await immagini(D); }   // un file vuoto con lo stesso nome le toglieva dalla coda: si riguarda
      if (pdfDaCopiare() && await conCopiaPdf() < 0) return false;
      if (n) await pdf(D);
      return true;
    } catch (e) { if ((e as Error).message === Proteggi.NON_LETTO) throw e; console.warn('[CopieVere]', e); return false; }   // è questo dispositivo che non si legge: lo dice Proteggi
  }
  /** «PDF, registrazioni o foto»: solo ciò che c'è qui. */
  const tipi = async (e: string) => [(await qui()).size && 'PDF', (await audio()).length && 'registrazioni', (await foto()).length && 'foto'].filter(Boolean).join(', ').replace(/, ([^,]*)$/, e + '$1');
  /** «Cancella i dati da qui»: non si blocca mai (serve a chi non può più rientrare), ma se non si è potuto controllare si dice. */
  async function dubbio(): Promise<string> {
    const t = await tipi(' e ').catch(() => 'PDF, registrazioni e foto'); return !t || Drive.collegato && await sicure(true).catch(() => false) ? '' : ' Non riesco a controllare se le copie su Drive ci sono ancora: ' + t + ' potrebbero essere solo qui.';
  }
  /** Cambio di account: l'accesso è già quello nuovo, e il Drive di prima non si può guardare. Il segno nel libro non basta: ci si ferma, e uscendo dall'account di prima si controlla davvero. */
  async function diPrima(prec: string): Promise<void> {
    const cosa = await tipi(' o '); if (cosa) throw Error('Su questo dispositivo ci sono ' + cosa + ' di ' + prec + ', e da qui non posso controllare se la copia su Drive c’è ancora. Rientra con ' + prec + ', tocca «Esci e cancella i dati da qui», poi cambia account.');
  }
  return { sicure, diPrima, dubbio };
})();
