// 07-copievere.ts — 26/12/2026 (R49, trovato da D): prima di cancellare i dati da questo dispositivo si guarda se le copie dei PDF su Drive ci sono davvero. Il segno `drive` del libro
// dice solo che un giorno la copia è salita: se l'utente svuota «Biblioteca app», cestina o elimina i file, l'app non lo sa e toglieva l'ultima copia senza chiedere (12 PDF → 0).
// Su Drive si legge soltanto, e si ricopia ciò che manca: niente si cancella e niente esce dal cestino. Ospite di fonti-indice.js. Test: test/copie_vere.py
const CopieVere = (() => {
  type FileSu = { sha256Checksum?: string; appProperties?: { imcHash?: string } }; type Voce = { id?: string; versione?: string; drive?: string };
  /** Le impronte dei PDF scelti dal dispositivo che hanno i byte qui. */
  async function qui(): Promise<Set<string>> {
    return new Set(typeof caches === 'undefined' ? [] : (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1] || '').split('@')[0]).filter(delDispositivo));
  }
  /** Tutto l'elenco di «Biblioteca app» fuori dal cestino: id → impronta calcolata da Drive (dove manca, l'etichetta). Un elenco a metà è un errore, non un elenco. */
  async function elenco(D: typeof Drive): Promise<Map<string, string | undefined>> {
    const cart = await D.sottocartella('Biblioteca app'), m = new Map<string, string | undefined>(); let pageToken = '';
    do {
      const r = await D.api('files', { query: { q: "'" + cart + "' in parents and trashed = false", fields: 'nextPageToken,incompleteSearch,files(id,sha256Checksum,appProperties)', pageSize: '1000', ...(pageToken ? { pageToken } : {}) } }) as { files?: (FileSu & { id: string })[]; nextPageToken?: string; incompleteSearch?: boolean };
      if (!r.files || r.incompleteSearch) throw new Error('Drive: elenco di «Biblioteca app» incompleto');
      for (const f of r.files) m.set(f.id, f.sha256Checksum || f.appProperties?.imcHash);
      pageToken = r.nextPageToken || '';
    } while (pageToken);
    return m;
  }
  /** Un file che nell'elenco non c'è (spostato, elenco vuoto per sbaglio) o non torna: si guarda lui. La sua impronta, o niente se è nel cestino (anche solo la sua cartella) o non esiste più. */
  async function uno(D: typeof Drive, id: string): Promise<string | undefined> {
    const f = await D.api('files/' + id, { query: { fields: 'trashed,sha256Checksum,appProperties' } }).catch((e: Error) => { if (/^Drive 404/.test(e.message)) return { trashed: true }; throw e; }) as FileSu & { trashed?: boolean };
    return f.trashed ? undefined : f.sha256Checksum || f.appProperties?.imcHash;
  }
  /** Toglie il segno ai PDF di qui la cui copia non c'è, o è di un'altra versione; ritorna quanti. Se Drive non risponde lancia, e i segni restano. */
  async function controlla(D: typeof Drive): Promise<number> {
    const ids = await qui(), voci = (l: LibroRec) => [...elencoDi(l.pdf), ...elencoDi(l.pdfCestino)].flatMap(p => [p, ...elencoDi(p.precedenti)]).filter(x => x.drive && x.id && ids.has(x.id));
    const libri = Stato.tutti<LibroRec>('libro').filter(l => voci(l).length); if (!libri.length) return 0;
    const m = await elenco(D), buona = (x: Voce, h?: string) => h === (x.versione || x.id!.slice(7)); let n = 0;
    for (const l of libri) { let via = 0;
      for (const x of voci(l)) if (!buona(x, m.get(x.drive!)) && !buona(x, await uno(D, x.drive!))) { delete x.drive; via++; }
      if (via) { n += via; await Stato.salva(l); } }
    if (n) Drive.dimenticaCartelle();   // la cartella ricordata può essere nel cestino: le copie nuove ci finirebbero dentro. Si ricerca
    return n;
  }
  /** Da chiamare prima di cancellare: controlla, ricopia ciò che manca e ricontrolla. false = non si è potuto sapere: chi cancella si ferma. Ciò che resta senza copia lo conta Proteggi.soloQui. */
  async function sicure(): Promise<boolean> {
    try {
      const D = Drive.per(), n = await controlla(D);
      if (pdfDaCopiare() && await conCopiaPdf() < 0) return false;
      if (n) await controlla(D);
      return true;
    } catch (e) { console.warn('[CopieVere]', e); return false; }
  }
  /** Cambio di account: l'accesso è già quello nuovo, e il Drive di prima non si può guardare. Il segno nel libro non basta: ci si ferma, e uscendo dall'account di prima si controlla davvero. */
  async function diPrima(prec: string): Promise<void> {
    if ((await qui()).size) throw Error('Su questo dispositivo ci sono PDF di ' + prec + ', e da qui non posso controllare se la copia su Drive c’è ancora. Rientra con ' + prec + ', tocca «Esci e cancella i dati da qui», poi cambia account.');
  }
  return { sicure, diPrima };
})();
