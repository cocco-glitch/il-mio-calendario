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
  /** Caricamento a riprese (Drive v3): una richiesta apre la sessione, una PUT manda i byte. */
  async function carica(D: typeof Drive, nome: string, dati: Uint8Array, hash: string, cart: string): Promise<string> {
    const ini = await D.firma('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id', { method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'application/pdf', 'X-Upload-Content-Length': String(dati.length) },
      body: JSON.stringify({ name: nome, parents: [cart], mimeType: 'application/pdf', appProperties: { imcHash: hash } }) });
    const dove = ini.ok ? ini.headers.get('Location') : '';
    if (!dove) throw new Error('Drive ' + ini.status + ': caricamento non avviato');
    const r = await D.firma(dove, { method: 'PUT', headers: { 'Content-Type': 'application/pdf' }, body: dati });
    if (!r.ok) throw new Error('Drive ' + r.status + ': caricamento non riuscito');
    return (await r.json()).id;
  }
  /** Copia un PDF e scrive l'id nel libro. Restituisce i byte solo se la copia è nuova. */
  async function copia(D: typeof Drive, l: LibroRec, p: PdfLibro): Promise<[LibroRec, PdfLibro, Uint8Array] | undefined> {
    const dati = await PdfCache.prendi(p.id!, undefined, p.versione, true), hash = p.versione || p.id!.slice(7);   // solo dalla cache: altrove i byte non ci sono
    const cart = await D.sottocartella('Biblioteca app'), id = await giaSuDrive(D, hash, cart) || await carica(D, p.nome, dati, hash, cart);
    const ora = Stato.prendi<LibroRec>(l.id), q = ora && (ora.pdf || []).find(x => x.id === p.id);
    if (!ora || !q || q.drive) return;
    q.drive = id; Stato.salva(ora); return [ora, q, dati];
  }
  async function giro(): Promise<number> {
    const lista = daCopiare(), D = Drive.per();
    if (!lista.length || IN_ARTEFATTO || !Drive.collegato) return lista.length;   // nell'artefatto Drive è in sola lettura (F3)
    let fatti = 0;
    for (const { l, p } of lista) {
      try {
        const r = await copia(D, l, p);
        if (r && r[2].length > 9e6) {
          const blob = new Blob([r[2] as unknown as BlobPart]);
          void caricaFontiDrive().then(() => FontiStudioDrive.dalLettore(r[0], r[1], blob, false))
            .catch(e => console.warn('[CopiaPdf] preparazione per Claude', e));
        }
        fatti++;
      } catch (e) { console.warn('CopiaPdf: «' + p.nome + '» resta solo su questo dispositivo', e); }
    }
    if (fatti) avviso(fatti === 1 ? '1 PDF della Biblioteca copiato su Drive.' : fatti + ' PDF della Biblioteca copiati su Drive.');
    return lista.length - fatti;
  }
  /** Copia i PDF che mancano (un giro alla volta); restituisce quanti restano solo su questo dispositivo. */
  function copiaTutti(): Promise<number> { return corsa || (corsa = giro().finally(() => { corsa = null; })); }
  /** 17/12 (richiesta dell'utente): «Prepara per Claude» della Biblioteca, in chiaro e con gli errori a vista. Ogni PDF: copia su Drive
   *  se è solo sul dispositivo, testo salvato (quello che leggono giornata, quiz e lettore in Claude), oltre 9 MB i blocchi delle figure. */
  async function preparaLibro(l: LibroRec, passo: (s: string) => void): Promise<void> {
    await caricaFontiDrive();
    const ps = l.pdf.filter(p => p.id);
    for (const [i, p0] of ps.entries()) {
      const nome = '«' + p0.nome + '»' + (ps.length > 1 ? ' (' + (i + 1) + '/' + ps.length + ')' : '');
      if (p0.id!.startsWith('locale-') && !p0.drive) { // 24/12 (N36): solo questo, e con l'errore a vista; prima li copiava tutti e ne preparava più d'uno insieme, in memoria
        passo('Copio ' + nome + ' su Drive…'); await corsa; const l1 = Stato.prendi<LibroRec>(l.id), p1 = l1?.pdf.find(x => x.id === p0.id); if (l1 && p1 && !p1.drive) await copia(Drive.per(), l1, p1).catch(e => { if (!/non più in cache/.test(String(e?.message))) throw e; }); }
      const p = Stato.prendi<LibroRec>(l.id)?.pdf.find(x => x.id === p0.id) || p0, id = p.id!.startsWith('locale-') ? p.drive : p.id;
      if (!id) throw new Error(nome + ' è solo su un altro dispositivo: preparalo da lì.');
      const m = await Drive.api('files/' + id, { query: { fields: 'modifiedTime,size' } }) as { modifiedTime?: string; size?: string };
      if (!m.modifiedTime) throw new Error('Drive non dà la versione di ' + nome + '.');
      const f = { id, modificato: m.modifiedTime };
      // 17/12: testo di questa versione già su Drive → niente seconda lettura (minuti per un libro grande); i blocchi servono solo oltre i 9 MB
      const gia = (await FontiStudioDrive.leggibili([{ ...l, pdf: [{ ...p, id: p.id, drive: id, driveModificato: f.modificato }] }])).n === 1;
      if (gia && +(m.size || 0) <= 9e6) { await segna(l, p.id!, f.modificato); continue; }
      const b = new Blob([await PdfCache.prendi(p.id!, (x, t) => passo('Scarico ' + nome + '… ' + (t ? Math.round(x / t * 100) + '%' : ''))) as unknown as BlobPart]);
      if (!gia) { passo('Leggo il testo di ' + nome + '…'); await FontiStudioDrive.salvaTesto(f, await TestoPdf.tutte(async () => b, 'drv:' + id + '@' + f.modificato, 'eol')); }
      await segna(l, p.id!, f.modificato);
      if (b.size > 9e6) { passo('Preparo le figure di ' + nome + '…'); await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined'); await PdfPezzi.prepara(f, b, '', true); }
    }
  }
  async function segna(l: LibroRec, id: string, mod: string) {
    const r = Stato.prendi<LibroRec>(l.id);
    if (r && r.pdf.some(q => q.id === id && q.driveModificato !== mod)) await Stato.salva({ ...r, pdf: r.pdf.map(q => q.id === id ? { ...q, driveModificato: mod } : q) });   // salva (e ridisegna) solo se cambia
  }
  /** Tutti i PDF del libro hanno su Drive il testo della loro versione (una ricerca sola). */
  const pronto = (l: LibroRec) => caricaFontiDrive().then(() => FontiStudioDrive.leggibili([l])).then(r => r.di > 0 && r.n === r.di);
  return { copiaTutti, daCopiare, preparaLibro, pronto };
})();
