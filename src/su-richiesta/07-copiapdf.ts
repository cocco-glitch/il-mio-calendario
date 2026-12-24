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
  function daCopiare(): { l: LibroRec; p: PdfLibro & { /** 6g.1.x: versione sostituita prima di essere copiata */ vecchia?: boolean } }[] {
    return Stato.tutti<LibroRec>('libro').filter(l => !l.deleted).flatMap(l => elencoDi(l.pdf).flatMap(p => [p, ...elencoDi(p.precedenti).map(v => ({ ...v, nome: v.nome || p.nome, vecchia: true }))]).filter(p => delDispositivo(p.id) && !p.drive).map(p => ({ l, p })));
  }
  /** La copia con questa impronta. L'etichetta (imcHash) può mentire (6g.1.aa): vale lo SHA-256 calcolato da Drive; dove manca ci si fida, tranne con `certa`. */
  async function giaSuDrive(D: typeof Drive, hash: string, cart: string, certa?: boolean): Promise<string> {
    const r = await D.api('files', { query: { q: "appProperties has { key='imcHash' and value='" + hash + "' } and '" + cart + "' in parents and trashed = false", fields: 'files(id,sha256Checksum)', spaces: 'drive' } }) as { files?: { id: string; sha256Checksum?: string }[] };
    return r.files?.find(f => f.sha256Checksum ? f.sha256Checksum === hash : !certa)?.id || '';
  }
  const rifiuto = async (r: Response) => new Error('Drive ' + r.status + ': ' + (await r.text()).slice(0, 200));
  let pezzo = 4194304;
  // Un caricamento cominciato e non finito: «imc-copia:» + impronta + cartella → indirizzo dato da Drive, che vale una settimana. 24/12 (6g.1.t): resta sul dispositivo, così un libro
  // grande riprende anche dopo aver chiuso l'app. È un segreto dell'account: mai in Stato o nei log, via con ogni uscita (06-privacy.ts); la cartella tiene separati due account.
  type Avanza = (fatti: number, tot: number) => void;
  /** Caricamento a riprese (Drive v3), a pezzi da 4 MB: caduta la rete, la volta dopo si chiede a Drive dov'era arrivato e si continua (24/12, N35). Il file nasce solo
   *  con l'ultimo pezzo: uno interrotto non lascia niente. Un pezzo ha 2 minuti, il file intero nessun limite; se scadono, dalla volta
   *  dopo i pezzi sono la metà (minimo 256 KB, la misura di Drive): bastano 3 KB/s. */
  async function carica(D: typeof Drive, nome: string, dati: Blob, hash: string, cart: string, avanza?: Avanza): Promise<string> {
    const k = 'imc-copia:' + hash + cart, N = dati.size, via = () => localStorage.removeItem(k); let dove: string | null | void = localStorage.getItem(k);
    const manda = (corpo: Blob | string, da = '*') => D.firma(dove!, { method: 'PUT', headers: { 'Content-Range': 'bytes ' + da + '/' + N }, body: corpo, signal: AbortSignal.timeout?.(12e4) }).catch(e => { if (e?.name === 'TimeoutError') pezzo = Math.max(pezzo / 2, 262144); throw e; });
    // 308 = «continua»: in Range c'è l'ultimo byte arrivato
    const arrivati = (r: Response, se: number) => { const x = /-(\d+)$/.exec(r.headers.get('Range') || ''); return x ? +x[1] + 1 : se; };
    // un guasto di passaggio non butta ciò che è già salito; ogni altro rifiuto sì (dopo una settimana Drive risponde 404)
    const cade = (r: Response) => { if (/^4(?!01|29)/.test(r.status + '')) dove = via(); return rifiuto(r); };
    let da = 0, r: Response | null = null;
    if (dove) { r = await manda(''); if (r.status === 308) da = arrivati(r, 0); else if (!r.ok) { const e = await cade(r); if (dove) throw e; } }
    if (!dove) {
      const ini = await D.firma('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id', { method: 'POST', signal: AbortSignal.timeout?.(6e4),
        headers: { 'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Type': 'application/pdf', 'X-Upload-Content-Length': String(N) },
        body: JSON.stringify({ name: nome, parents: [cart], mimeType: 'application/pdf', appProperties: { imcHash: hash } }) });
      dove = ini.ok ? ini.headers.get('Location') : ''; if (!dove) throw await rifiuto(ini);
      try { localStorage.setItem(k, dove); } catch (_) { /* memoria piena: la volta dopo ricomincia */ }
    }
    while (!r?.ok) {
      const a = Math.min(da + pezzo, N); if (N > pezzo) avanza?.(da, N);
      r = await manda(dati.slice(da, a), da + '-' + (a - 1));
      if (r.status === 308) { const x = arrivati(r, a); if (x <= da) throw new Error('Drive 503: nessun byte arrivato'); da = x; }
      else if (!r.ok) throw await cade(r);
    }
    via(); return (await r.json()).id;
  }
  /** Copia un PDF e scrive l'id nel libro. Restituisce la grandezza se la copia è nuova, se no 0. */
  async function copia(D: typeof Drive, l: LibroRec, p: PdfLibro, avanza?: Avanza): Promise<number> {
    // mentre si aspettava il turno: già copiato, nel cestino o eliminato (una versione appena sostituita sale lo stesso)
    const x = Stato.prendi<LibroRec>(l.id), y = x && !x.deleted && x.pdf.flatMap(z => [z, ...elencoDi(z.precedenti)]).find(z => z.id === p.id); if (!y || y.drive) return 0;
    const hash = p.versione || p.id!.slice(7), dati = await PdfCache.blob(p.id!, p.versione);   // solo dalla cache: altrove i byte non ci sono
    if (!dati) throw new Error('PDF locale non più in cache: seleziona di nuovo il file dal dispositivo.');
    const cart = await D.sottocartella('Biblioteca app'); let id = await giaSuDrive(D, hash, cart);
    // 24/12 (6g.1.aa): l'impronta si ricalcola prima di caricare. Byte di un'altra versione con l'etichetta giusta sarebbero creduti buoni per sempre
    if (!id) { await conImpronta(); if (await improntaPdf(dati.stream(), dati.size) !== hash) throw new Error('PDF locale di un’altra versione: seleziona di nuovo il file dal dispositivo.'); id = await carica(D, p.nome, dati, hash, cart, avanza); }
    const ora = Stato.prendi<LibroRec>(l.id), q = ora && (ora.pdf || []).find(x => x.id === p.id);
    // sostituito mentre saliva: la copia è della versione che ora sta fra i precedenti
    const v = !q && ora?.pdf.flatMap(x => x.precedenti || []).find(x => x.id === p.id && !x.drive); if (v) { v.drive = id; Stato.salva(ora!); }
    if (!ora || !q || q.drive) return 0;
    q.drive = id; Stato.salva(ora); return dati.size;
  }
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
    for (const { l, p } of v) try { if (!subito) await attesa(); await Schermo.durante(Schermo.turno(() => RiparaPdf.uno(l, p, D, h => giaSuDrive(D, h, cart, true), (b, h) => carica(D, p.nome, b, h, cart)))); }
      catch (e) { console.warn('CopiaPdf: «' + p.nome + '» da ricontrollare', e); }
  }
  async function giro(): Promise<number> {
    if (!IN_ARTEFATTO && Drive.collegato && Stato.tutti<LibroRec>('libro').some(l => elencoDi(l.pdf).some(p => p.precedenti?.length))) await ripara(Drive.per()).catch(e => console.warn('[CopiaPdf]', e));
    const lista = daCopiare(), D = Drive.per();
    if (!lista.length || IN_ARTEFATTO || !Drive.collegato) return lista.length;   // nell'artefatto Drive è in sola lettura (F3)
    let fatti = 0; const pill = h('div.audio-pillola.lavora', { role: 'status', 'data-copia-pdf': '' }, h('span.audio-giro'), h('span.audio-stato'));
    const mostra = (i: number, x: number, t: number) => { if (!pill.isConnected) impila(pill); pill.lastElementChild!.textContent = 'Copio su Drive · ' + (i + 1) + ' di ' + lista.length + ' · ' + Math.round(x / t * 100) + '%'; };
    for (const [i, { l, p }] of lista.entries()) {
      try {
        // 24/12 (D): la preparazione in sottofondo passa dalla fila di PreparaTutti, un PDF alla volta. Prima 5 PDF appena aggiunti si lavoravano, e stavano in memoria, tutti insieme
        if (p.vecchia && !await PdfCache.presente(p.id + '@' + p.versione)) { localStorage.setItem('imc-pdf-provato:' + p.id, '1'); continue; }   // i suoi byte sono su un altro dispositivo: salirà da lì, qui non si riprova
        if (!subito) await attesa();
        if (await Schermo.durante(Schermo.turno(() => copia(D, l, p, (x, t) => mostra(i, x, t)))) > 9e6 && !p.vecchia) void caricaChunk('prepara-tutti.js', () => typeof PreparaTutti !== 'undefined').then(() => PreparaTutti.libro(l)).catch(e => console.warn('[CopiaPdf]', e));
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
