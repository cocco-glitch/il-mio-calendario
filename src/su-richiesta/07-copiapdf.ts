// =====================================================================
// 07-copiapdf.ts — intervento A (14/12, utente: «prosegui nell'ordine proposto»): i PDF della Biblioteca scelti dal dispositivo
// erano l'unica copia (Cache Storage 'imc-pdf'): mai sugli altri dispositivi, persi al cambio di account. Qui ne nasce una copia
// in Drive → «Calendario personale/Biblioteca app» (caricamento a riprese di Drive: regge anche i libri da centinaia di MB).
// Il libro tiene l'id «locale-<sha256>»; `drive` = id della copia, da cui PdfCache riscarica i byte dove mancano (07-studio.ts).
// La copia si riconosce dall'impronta (appProperties.imcHash): due dispositivi o un giro interrotto non creano doppioni.
// =====================================================================
const CopiaPdf = (() => {
  let corsa: Promise<number> | null = null, subito = false, sveglia = (): void => undefined;
  /** PDF del dispositivo senza copia su Drive (solo libri non eliminati). */
  function daCopiare(): { l: LibroRec; p: PdfLibro }[] {
    return Stato.tutti<LibroRec>('libro').filter(l => !l.deleted).flatMap(l => (l.pdf || []).filter(p => p.id?.startsWith('locale-') && !p.drive).map(p => ({ l, p })));
  }
  async function giaSuDrive(D: typeof Drive, hash: string, cart: string): Promise<string> {
    const r = await D.api('files', { query: { q: "appProperties has { key='imcHash' and value='" + hash + "' } and '" + cart + "' in parents and trashed = false", fields: 'files(id)', spaces: 'drive' } });
    return r.files && r.files[0] ? r.files[0].id : '';
  }
  const rifiuto = async (r: Response) => new Error('Drive ' + r.status + ': ' + (await r.text()).slice(0, 200));
  const PEZZO = 4194304, aperte = new Map<string, string>();   // caricamenti cominciati e non finiti (impronta + cartella → indirizzo dato da Drive), finché l'app è aperta
  type Avanza = (fatti: number, tot: number) => void;
  /** Caricamento a riprese (Drive v3), a pezzi da 4 MB: caduta la rete, la volta dopo si chiede a Drive dov'era arrivato e si continua (24/12, N35). Il file nasce solo
   *  con l'ultimo pezzo: uno interrotto non lascia niente. Un pezzo ha 2 minuti; il file intero nessun limite. */
  async function carica(D: typeof Drive, nome: string, dati: Blob, hash: string, cart: string, avanza?: Avanza): Promise<string> {
    const k = hash + cart, N = dati.size, manda = (corpo: Blob | string, da = '*') => D.firma(aperte.get(k)!, { method: 'PUT', headers: { 'Content-Range': 'bytes ' + da + '/' + N }, body: corpo, signal: AbortSignal.timeout?.(12e4) });
    // 308 = «continua»: in Range c'è l'ultimo byte arrivato
    const arrivati = (r: Response, se: number) => { const x = /-(\d+)$/.exec(r.headers.get('Range') || ''); return x ? +x[1] + 1 : se; };
    let da = 0, r: Response | null = null;
    if (aperte.has(k)) { r = await manda(''); if (r.status === 308) da = arrivati(r, 0); else if (!r.ok) aperte.delete(k); }   // scaduta: da capo
    if (!aperte.has(k)) {
      const ini = await D.firma('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id', { method: 'POST', signal: AbortSignal.timeout?.(6e4),
        headers: { 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'application/pdf', 'X-Upload-Content-Length': String(N) },
        body: JSON.stringify({ name: nome, parents: [cart], mimeType: 'application/pdf', appProperties: { imcHash: hash } }) });
      const dove = ini.ok ? ini.headers.get('Location') : ''; if (!dove) throw await rifiuto(ini);
      aperte.set(k, dove); r = null;
    }
    while (!r?.ok) {
      const a = Math.min(da + PEZZO, N); if (N > PEZZO) avanza?.(da, N);
      r = await manda(dati.slice(da, a), da + '-' + (a - 1));
      if (r.status === 308) { const x = arrivati(r, a); if (x <= da) throw new Error('Drive 503: nessun byte arrivato'); da = x; }
      else if (!r.ok) { if (r.status < 500 && r.status !== 429 && r.status !== 401) aperte.delete(k); throw await rifiuto(r); }
    }
    aperte.delete(k); return (await r.json()).id;
  }
  /** Copia un PDF e scrive l'id nel libro. Restituisce la grandezza se la copia è nuova, se no 0. */
  async function copia(D: typeof Drive, l: LibroRec, p: PdfLibro, avanza?: Avanza): Promise<number> {
    if (Stato.prendi<LibroRec>(l.id)?.pdf.find(x => x.id === p.id)?.drive) return 0;   // copiato mentre si aspettava il turno
    const hash = p.versione || p.id!.slice(7), dati = await PdfCache.blob(p.id!, p.versione);   // solo dalla cache: altrove i byte non ci sono
    if (!dati) throw new Error('PDF locale non più in cache: seleziona di nuovo il file dal dispositivo.');
    const cart = await D.sottocartella('Biblioteca app'), id = await giaSuDrive(D, hash, cart) || await carica(D, p.nome, dati, hash, cart, avanza);
    const ora = Stato.prendi<LibroRec>(l.id), q = ora && (ora.pdf || []).find(x => x.id === p.id);
    if (!ora || !q || q.drive) return 0;
    q.drive = id; Stato.salva(ora); return dati.size;
  }
  /** La copia dopo la sincronizzazione parte quando l'app non sta lavorando (coda, aggiunte, qui o in un'altra scheda). Chi esce o cancella i dati non aspetta (`subito`). */
  async function libera(): Promise<void> {
    for (;;) { await navigator.locks?.request('imc-prepara-claude', { mode: 'shared' }, () => undefined); if (subito || !Schermo.occupato()) return; await new Promise(k => setTimeout(k, 1000)); if (subito) return; }
  }
  async function giro(): Promise<number> {
    const lista = daCopiare(), D = Drive.per();
    if (!lista.length || IN_ARTEFATTO || !Drive.collegato) return lista.length;   // nell'artefatto Drive è in sola lettura (F3)
    let fatti = 0; const pill = h('div.audio-pillola.lavora', { role: 'status', 'data-copia-pdf': '' }, h('span.audio-giro'), h('span.audio-stato'));
    const mostra = (i: number, x: number, t: number) => { if (!pill.isConnected) impila(pill); pill.lastElementChild!.textContent = 'Copio su Drive · ' + (i + 1) + ' di ' + lista.length + ' · ' + Math.round(x / t * 100) + '%'; };
    for (const [i, { l, p }] of lista.entries()) {
      try {
        // 24/12 (D): la preparazione in sottofondo passa dalla fila di PreparaTutti, un PDF alla volta. Prima 5 PDF appena aggiunti si lavoravano, e stavano in memoria, tutti insieme
        if (!subito) await Promise.race([libera(), new Promise<void>(k => { sveglia = k; })]);
        if (await Schermo.durante(Schermo.turno(() => copia(D, l, p, (x, t) => mostra(i, x, t)))) > 9e6) void caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined').then(() => PreparaTutti.libro(l)).catch(e => console.warn('[CopiaPdf]', e));
        fatti++;
      } catch (e) { console.warn('CopiaPdf: «' + p.nome + '» resta solo su questo dispositivo', e); }
    }
    pill.remove(); if (fatti) avviso(fatti + ' PDF della Biblioteca ' + (fatti === 1 ? 'copiato' : 'copiati') + ' su Drive.');
    return lista.length - fatti;
  }
  /** Copia i PDF che mancano (un giro alla volta); restituisce quanti restano solo su questo dispositivo. */
  function copiaTutti(sfondo?: boolean): Promise<number> { if (!sfondo) { subito = true; sveglia(); } return corsa || (corsa = giro().finally(() => { corsa = null; subito = false; })); }
  /** Un PDF solo, per chi lo prepara (PreparaTutti, che ha già il turno: qui non si aspetta `corsa`, che aspetterebbe noi). */
  async function copiaUno(l: LibroRec, id: string, avanza?: Avanza): Promise<void> {
    const x = Stato.prendi<LibroRec>(l.id), p = x?.pdf.find(y => y.id === id); if (x && p && !p.drive) await copia(Drive.per(), x, p, avanza);
  }
  return { copiaTutti, copiaUno };
})();
