// =====================================================================
// 07-copiapdf.ts — intervento A (14/12, utente: «prosegui nell'ordine proposto»): i PDF della Biblioteca scelti dal dispositivo
// erano l'unica copia (Cache Storage 'imc-pdf'): mai sugli altri dispositivi, persi al cambio di account. Qui ne nasce una copia
// in Drive → «Calendario personale/Biblioteca app» (caricamento a riprese di Drive: regge anche i libri da centinaia di MB).
// Il libro tiene l'id «locale-<sha256>»; `drive` = id della copia, da cui PdfCache riscarica i byte dove mancano (07-studio.ts).
// La copia si riconosce dall'impronta (appProperties.imcHash): due dispositivi o un giro interrotto non creano doppioni.
// =====================================================================
const CopiaPdf = (() => {
  let corsa: Promise<number> | null = null;
  /** PDF del dispositivo senza copia su Drive (solo libri non eliminati). */
  function daCopiare(): { l: LibroRec; p: PdfLibro }[] {
    const v: { l: LibroRec; p: PdfLibro }[] = [];
    for (const l of Stato.tutti<LibroRec>('libro')) if (!l.deleted) for (const p of l.pdf || []) if (p.id && p.id.startsWith('locale-') && !p.drive) v.push({ l, p });
    return v;
  }
  async function giaSuDrive(D: typeof Drive, hash: string, cart: string): Promise<string> {
    const r = await D.api('files', { query: { q: "appProperties has { key='imcHash' and value='" + hash + "' } and '" + cart + "' in parents and trashed = false", fields: 'files(id)', spaces: 'drive' } });
    return r.files && r.files[0] ? r.files[0].id : '';
  }
  const rifiuto = async (r: Response) => new Error('Drive ' + r.status + ': ' + (await r.text()).slice(0, 200));
  /** Caricamento a riprese (Drive v3): una richiesta apre la sessione, una PUT manda i byte. */
  async function carica(D: typeof Drive, nome: string, dati: Uint8Array, hash: string, cart: string): Promise<string> {
    const ini = await D.firma('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id', { method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'application/pdf', 'X-Upload-Content-Length': String(dati.length) },
      body: JSON.stringify({ name: nome, parents: [cart], mimeType: 'application/pdf', appProperties: { imcHash: hash } }) });
    const dove = ini.ok ? ini.headers.get('Location') : '';
    if (!dove) throw await rifiuto(ini);
    const r = await D.firma(dove, { method: 'PUT', headers: { 'Content-Type': 'application/pdf' }, body: dati });
    if (!r.ok) throw await rifiuto(r);
    return (await r.json()).id;
  }
  /** Copia un PDF e scrive l'id nel libro. Restituisce la grandezza se la copia è nuova, se no 0. */
  async function copia(D: typeof Drive, l: LibroRec, p: PdfLibro): Promise<number> {
    const dati = await PdfCache.prendi(p.id!, undefined, p.versione, true), hash = p.versione || p.id!.slice(7);   // solo dalla cache: altrove i byte non ci sono
    const cart = await D.sottocartella('Biblioteca app'), id = await giaSuDrive(D, hash, cart) || await carica(D, p.nome, dati, hash, cart);
    const ora = Stato.prendi<LibroRec>(l.id), q = ora && (ora.pdf || []).find(x => x.id === p.id);
    if (!ora || !q || q.drive) return 0;
    q.drive = id; Stato.salva(ora); return dati.length;
  }
  async function giro(): Promise<number> {
    const lista = daCopiare(), D = Drive.per();
    if (!lista.length || IN_ARTEFATTO || !Drive.collegato) return lista.length;   // nell'artefatto Drive è in sola lettura (F3)
    let fatti = 0;
    for (const { l, p } of lista) {
      try {
        // 24/12 (D): la preparazione in sottofondo passa dalla fila di PreparaTutti, un PDF alla volta. Prima 5 PDF appena aggiunti si lavoravano, e stavano in memoria, tutti insieme
        if (await copia(D, l, p) > 9e6) void caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined').then(() => PreparaTutti.libro(l)).catch(e => console.warn('[CopiaPdf] preparazione per Claude', e));
        fatti++;
      } catch (e) { console.warn('CopiaPdf: «' + p.nome + '» resta solo su questo dispositivo', e); }
    }
    if (fatti) avviso(fatti === 1 ? '1 PDF della Biblioteca copiato su Drive.' : fatti + ' PDF della Biblioteca copiati su Drive.');
    return lista.length - fatti;
  }
  /** Copia i PDF che mancano (un giro alla volta); restituisce quanti restano solo su questo dispositivo. */
  function copiaTutti(): Promise<number> { return corsa || (corsa = Schermo.durante(giro()).finally(() => { corsa = null; })); }
  /** Un PDF solo, per chi lo prepara (PreparaTutti): se è già in viaggio con gli altri si aspetta, poi si copia questo. */
  async function copiaUno(l: LibroRec, id: string): Promise<void> {
    await corsa; const x = Stato.prendi<LibroRec>(l.id), p = x?.pdf.find(y => y.id === id); if (x && p && !p.drive) await copia(Drive.per(), x, p);
  }
  return { copiaTutti, copiaUno, daCopiare };
})();
