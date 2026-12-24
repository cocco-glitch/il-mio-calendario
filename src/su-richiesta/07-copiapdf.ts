// =====================================================================
// 07-copiapdf.ts — intervento A (14/12, utente: «prosegui nell'ordine proposto»): i PDF della Biblioteca scelti dal dispositivo
// erano l'unica copia (Cache Storage 'imc-pdf'): mai sugli altri dispositivi, persi al cambio di account. Qui ne nasce una copia
// in Drive → «Calendario personale/Biblioteca app» (caricamento a riprese di Drive: regge anche i libri da centinaia di MB).
// Il libro tiene l'id «locale-<sha256>»; `drive` = id della copia, da cui PdfCache riscarica i byte dove mancano (07-studio.ts).
// La copia si riconosce dall'impronta (appProperties.imcHash): due dispositivi o un giro interrotto non creano doppioni.
// =====================================================================
const CopiaPdf = (() => {
  let corsa: Promise<number> | null = null, subito = false, sveglia = (): void => undefined, coda: Promise<unknown> = Promise.resolve();
  /** PDF del dispositivo senza copia su Drive (solo libri non eliminati). */
  function daCopiare(): { l: LibroRec; p: PdfLibro }[] {
    const v: { l: LibroRec; p: PdfLibro }[] = [];
    for (const l of Stato.tutti<LibroRec>('libro')) if (!l.deleted) for (const p of l.pdf || []) if (p.id && p.id.startsWith('locale-') && !p.drive) v.push({ l, p });
    return v;
  }
  /** La copia con questa impronta. L'etichetta (imcHash) può mentire (6g.1.aa): vale lo SHA-256 calcolato da Drive; dove manca ci si fida, tranne con `certa`. */
  async function giaSuDrive(D: typeof Drive, hash: string, cart: string, certa?: boolean): Promise<string> {
    const r = await D.api('files', { query: { q: "appProperties has { key='imcHash' and value='" + hash + "' } and '" + cart + "' in parents and trashed = false", fields: 'files(id,sha256Checksum)', spaces: 'drive' } }) as { files?: { id: string; sha256Checksum?: string }[] };
    return r.files?.find(f => f.sha256Checksum ? f.sha256Checksum === hash : !certa)?.id || '';
  }
  const rifiuto = async (r: Response) => new Error('Drive ' + r.status + ': ' + (await r.text()).slice(0, 200));
  /** Caricamento a riprese (Drive v3): una richiesta apre la sessione, una PUT manda i byte. */
  async function carica(D: typeof Drive, nome: string, dati: Blob, hash: string, cart: string): Promise<string> {
    const ini = await D.firma('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id', { method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'application/pdf', 'X-Upload-Content-Length': String(dati.size) },
      body: JSON.stringify({ name: nome, parents: [cart], mimeType: 'application/pdf', appProperties: { imcHash: hash } }) });
    const dove = ini.ok ? ini.headers.get('Location') : '';
    if (!dove) throw await rifiuto(ini);
    const r = await D.firma(dove, { method: 'PUT', headers: { 'Content-Type': 'application/pdf' }, body: dati });
    if (!r.ok) throw await rifiuto(r);
    return (await r.json()).id;
  }
  /** Il PDF del dispositivo come Blob, dalla cache (chiave di PdfCache.conserva): prima passava da un Uint8Array, un doppione intero in memoria. */
  const locale = async (p: PdfLibro): Promise<Blob | undefined> => (await (await caches.open('imc-pdf')).match(location.origin + '/__pdf/' + encodeURIComponent(p.id + (p.versione ? '@' + p.versione : ''))))?.blob();
  /** I byte di un PDF per prepararlo: di uno del dispositivo quelli che ci sono già, se no da PdfCache (Drive). */
  const byte = async (p: PdfLibro, avanza?: (fatti: number, tot: number) => void): Promise<Blob> => p.id!.startsWith('locale-') && await locale(p) || new Blob([await PdfCache.prendi(p.id!, avanza) as unknown as BlobPart]);
  /** Copia un PDF e scrive l'id nel libro. Restituisce la grandezza se la copia è nuova, se no 0. */
  async function copia(D: typeof Drive, l: LibroRec, p: PdfLibro): Promise<number> {
    if (Stato.prendi<LibroRec>(l.id)?.pdf.find(x => x.id === p.id)?.drive) return 0;   // copiato mentre si aspettava il turno
    const hash = p.versione || p.id!.slice(7), dati = await locale(p);   // solo dalla cache: altrove i byte non ci sono
    if (!dati) throw new Error('PDF locale non più in cache: seleziona di nuovo il file dal dispositivo.');
    const cart = await D.sottocartella('Biblioteca app'); let id = await giaSuDrive(D, hash, cart);
    // 24/12 (6g.1.aa): l'impronta si ricalcola prima di caricare. Byte di un'altra versione con l'etichetta giusta sarebbero creduti buoni per sempre
    if (!id) { await conImpronta(); if (await improntaPdf(dati.stream(), dati.size) !== hash) throw new Error('PDF locale di un’altra versione: seleziona di nuovo il file dal dispositivo.'); id = await carica(D, p.nome, dati, hash, cart); }
    const ora = Stato.prendi<LibroRec>(l.id), q = ora && (ora.pdf || []).find(x => x.id === p.id);
    // sostituito mentre saliva: la copia è della versione che ora sta fra i precedenti
    const v = !q && ora?.pdf.flatMap(x => x.precedenti || []).find(x => x.id === p.id && !x.drive); if (v) { v.drive = id; Stato.salva(ora!); }
    if (!ora || !q || q.drive) return 0;
    q.drive = id; Stato.salva(ora); return dati.size;
  }
  /** 24/12 (N40, video dell'utente: iPad, app chiusa 3 s dopo un'aggiunta, con «Prepara tutti» al lavoro e un PDF grande da copiare). Un PDF pesante alla volta in tutta l'app, anche fra
   *  due schede: copia e preparazione prendono lo stesso lucchetto, che si libera anche dopo un errore. Così due copie dello stesso libro non partono mai insieme (online: 2 file su Drive). WebKit, PDF da 160 MB, il caso del video: pagina 916–1.224 → 715–730 MB. */
  const turno = <T>(f: () => Promise<T>): Promise<T> => { if (navigator.locks) return navigator.locks.request('imc-pdf-pesante', f) as Promise<T>; const r = coda.then(f); coda = r.catch(() => undefined); return r; };
  /** La copia dopo la sincronizzazione parte quando l'app non sta lavorando (coda, aggiunte, qui o in un'altra scheda). Chi esce o cancella i dati non aspetta (`subito`). */
  async function libera(): Promise<void> {
    for (;;) { await navigator.locks?.request('imc-prepara-claude', { mode: 'shared' }, () => undefined); if (subito || !Schermo.occupato()) return; await new Promise(k => setTimeout(k, 1000)); if (subito) return; }
  }
  const conImpronta = () => caricaChunk('lettore-file.js', () => typeof improntaPdf !== 'undefined');
  const attesa = () => Promise.race([libera(), new Promise<void>(k => { sveglia = k; })]);
  /** 6g.1.aa: prima di copiare, i PDF sostituiti la cui copia può essere della versione vecchia. */
  async function ripara(D: typeof Drive): Promise<void> {
    await caricaFontiDrive(); const v = RiparaPdf.lista(); if (!v.length) return;
    await conImpronta(); const cart = await D.sottocartella('Biblioteca app');
    for (const { l, p } of v) try { if (!subito) await attesa(); await Schermo.durante(turno(() => RiparaPdf.uno(l, p, D, h => giaSuDrive(D, h, cart, true), (b, h) => carica(D, p.nome, b, h, cart)))); }
      catch (e) { console.warn('CopiaPdf: «' + p.nome + '» da ricontrollare', e); }
  }
  async function giro(): Promise<number> {
    if (!IN_ARTEFATTO && Drive.collegato && Stato.tutti<LibroRec>('libro').some(l => elencoDi(l.pdf).some(p => p.precedenti?.length))) await ripara(Drive.per()).catch(e => console.warn('[CopiaPdf]', e));
    const lista = daCopiare(), D = Drive.per();
    if (!lista.length || IN_ARTEFATTO || !Drive.collegato) return lista.length;   // nell'artefatto Drive è in sola lettura (F3)
    let fatti = 0;
    for (const { l, p } of lista) {
      try {
        // 24/12 (D): la preparazione in sottofondo passa dalla fila di PreparaTutti, un PDF alla volta. Prima 5 PDF appena aggiunti si lavoravano, e stavano in memoria, tutti insieme
        if (!subito) await attesa();
        if (await Schermo.durante(turno(() => copia(D, l, p))) > 9e6) void caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined').then(() => PreparaTutti.libro(l)).catch(e => console.warn('[CopiaPdf] preparazione per Claude', e));
        fatti++;
      } catch (e) { console.warn('CopiaPdf: «' + p.nome + '» resta solo su questo dispositivo', e); }
    }
    if (fatti) avviso(fatti === 1 ? '1 PDF della Biblioteca copiato su Drive.' : fatti + ' PDF della Biblioteca copiati su Drive.');
    return lista.length - fatti;
  }
  /** Copia i PDF che mancano (un giro alla volta); restituisce quanti restano solo su questo dispositivo. */
  function copiaTutti(sfondo?: boolean): Promise<number> { if (!sfondo) { subito = true; sveglia(); } return corsa || (corsa = giro().finally(() => { corsa = null; subito = false; })); }
  /** Un PDF solo, per chi lo prepara (PreparaTutti, che ha già il turno: qui non si aspetta `corsa`, che aspetterebbe noi). */
  async function copiaUno(l: LibroRec, id: string): Promise<void> {
    const x = Stato.prendi<LibroRec>(l.id), p = x?.pdf.find(y => y.id === id); if (x && p && !p.drive) await copia(Drive.per(), x, p);
  }
  return { copiaTutti, copiaUno, daCopiare, turno, byte };
})();
