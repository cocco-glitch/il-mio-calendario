// 07-copievere.ts — 26/12/2026 (R49, trovato da D): prima di cancellare i dati da questo dispositivo si guarda se le copie dei PDF su Drive ci sono davvero. Il segno `drive` del libro
// (e quello di registrazioni e foto) dice solo che un giorno la copia è salita: se l'utente svuota «Biblioteca app», cestina o elimina i file, l'app non lo sa e toglieva l'ultima copia senza chiedere (12 PDF → 0).
// Su Drive si legge soltanto, e si ricopia ciò che manca: niente si cancella e niente esce dal cestino. Ospite di fonti-indice.js. Test: test/copie_vere.py
const CopieVere = (() => {
  type FileSu = { id?: string; name?: string; size?: string; trashed?: boolean; sha256Checksum?: string };
  const conAudio = () => caricaChunk('audio-drive.js', () => typeof AudioDrive !== 'undefined');
  /** Drive ha risposto che quel file non c'è più, o che non si può più leggere. Troppe richieste, un guasto o la rete sono «non lo so»: chi cancella si ferma. */
  const sparito = (e: Error): boolean => /^Drive 40[34]/.test(e.message) && !/rate ?limit|limit ?exceeded|usageLimits|quota/i.test(e.message);
  const calcolate = new Map<string, string>();
  /** Drive dà lo SHA-256 «se disponibile»: se manca lo si calcola scaricando il file, fino a 20 MB. Oltre resta senza, e senza impronta non è una copia: nome e misura non bastano. */
  async function conImpronta<T extends FileSu>(D: typeof Drive, f: T): Promise<T> {
    const k = f.id + '|' + f.size;
    if (!f.sha256Checksum && !(+f.size! >= 2e7)) {
      if (!calcolate.has(k)) { await conAudio(); const b = await D.scaricaBlob(f.id!).catch((e: Error) => { if (sparito(e)) return null; throw e; }); if (b) calcolate.set(k, await AudioDrive.impronta('su|' + k, b)); }
      f.sha256Checksum = calcolate.get(k);
    }
    return f;
  }
  type Voce = { id?: string; versione?: string; drive?: string };
  /** Una lettura di qui: due tentativi, poi lo dice così (non è Drive che non risponde). */
  const locale = <T>(f: () => Promise<T>): Promise<T> => f().catch(f).catch(() => { throw Error(Proteggi.NON_LETTO); });
  /** I nomi dei PDF che sono qui: «id», «id@versione», a pezzi «id@versione#n». */
  const nomiPdf = async (): Promise<string[]> => typeof caches === 'undefined' ? [] : (await locale(() => caches.open('imc-pdf').then(c => c.keys()))).map(r => decodeURIComponent(r.url.split('/__pdf/')[1] || ''));
  /** Le impronte dei PDF scelti dal dispositivo che hanno i byte qui. */
  const qui = async (): Promise<Set<string>> => new Set((await nomiPdf()).map(k => k.split('@')[0]).filter(delDispositivo));
  /** Le registrazioni finite su questo dispositivo. Se l'archivio non si legge è un errore, non «nessuna». */
  async function audio(): Promise<RegAudio[]> { return locale(async () => { const r = await Proteggi.negozio<RegAudio[]>('readonly', x => x.getAll()); if (!r) throw 0; return r.filter(m => m && m.n > 0); }); }
  const CODA = 'imc-allegati-attesa';
  /** Tutte le foto che sono qui, nell'archivio o ancora solo in memoria: anche quelle citate da un appunto eliminato o da una versione di prima, che chi ripristina rivuole (E). */
  async function foto(): Promise<string[]> {
    if (localStorage.getItem('imc-da-vuotare')) return Allegati.attesa();   // cancellazione da finire: sono di chi è uscito
    const k = await locale(async () => { const l = await Allegati.leggi(x => x.getAllKeys()); if (!l) throw 0; return l; }); return [...new Set([...k as string[], ...Allegati.mem.keys()])];
  }
  /** La cartella `nome` dell'app. Quella ricordata può essere nel cestino, e le copie nuove ci finirebbero dentro: allora si ricerca. */
  async function cartella(D: typeof Drive, nome: string): Promise<string> {
    const id = await D.sottocartella(nome), f = await file(D, id); if (!f?.trashed && f) return id;
    Drive.dimenticaCartelle(); return D.sottocartella(nome);
  }
  const file = (D: typeof Drive, id: string) => D.api('files/' + id, { query: { fields: 'id,name,size,trashed,sha256Checksum' } }).catch((e: Error) => { if (sparito(e)) return null; throw e; }) as Promise<FileSu | null>;
  /** Tutto l'elenco di una cartella, fuori dal cestino. Un elenco a metà è un errore, non un elenco. */
  async function elenco(D: typeof Drive, nome: string): Promise<(FileSu & { id: string })[]> {
    const cart = await cartella(D, nome), out: (FileSu & { id: string })[] = []; let pageToken = '';
    do {
      const r = await D.api('files', { query: { q: "'" + cart + "' in parents and trashed = false", fields: 'nextPageToken,incompleteSearch,files(id,name,size,sha256Checksum)', pageSize: '1000', ...(pageToken ? { pageToken } : {}) } }) as { files?: typeof out; nextPageToken?: string; incompleteSearch?: boolean };
      if (!r.files || r.incompleteSearch) throw Error('elenco a metà');
      for (const f of r.files) out.push(await conImpronta(D, f)); pageToken = r.nextPageToken || '';
    } while (pageToken);
    return out;
  }
  /** Un file che nell'elenco non c'è (spostato, elenco vuoto per sbaglio) o non torna: si guarda lui. La sua impronta, o niente se è nel cestino (anche solo la sua cartella) o non esiste più. */
  async function uno(D: typeof Drive, id: string): Promise<string | undefined> {
    const f = await file(D, id); return !f || f.trashed ? undefined : (await conImpronta(D, f)).sha256Checksum;
  }
  /** Toglie il segno ai PDF di qui la cui copia non c'è, o è di un'altra versione; ritorna quanti. Se Drive non risponde lancia, e i segni restano. */
  async function pdf(D: typeof Drive): Promise<number> {
    const ids = await qui(), voci = (l: LibroRec) => [...elencoDi(l.pdf), ...elencoDi(l.pdfCestino)].flatMap(p => [p, ...elencoDi(p.precedenti)]).filter(x => x.drive && x.id && ids.has(x.id));
    const libri = Stato.tutti<LibroRec>('libro').filter(l => voci(l).length); if (!libri.length) return 0;
    const m = new Map((await elenco(D, 'Biblioteca app')).map(f => [f.id, f.sha256Checksum])), buona = (x: Voce, h?: string) => h === (x.versione || x.id!.slice(7)); let n = 0;
    for (const l of libri) { let via = 0;
      for (const x of voci(l)) if (!buona(x, m.get(x.drive!)) && !buona(x, await uno(D, x.drive!))) { delete x.drive; via++; }
      if (via) { n += via; await Stato.salva(l); } }
    return n;
  }
  let rotte: string[] = [];   // le foto che su Drive hanno un file col loro nome ma con altri byte
  // il nome del file, come lo fa Allegati: il riferimento «imc-img:…» senza prefisso
  const nome = (r: string) => r.slice(8).replace(/\W|_/g, '') + '.img';
  /** Tornano in coda le foto che su Drive non ci sono, o hanno altri byte (vuote, troncate). */
  async function immagini(D: typeof Drive): Promise<number> {
    rotte = []; const l = await foto(); if (!l[0]) return 0; const f = await elenco(D, Allegati.CARTELLA); await conAudio();
    const manca = await AudioDrive.foto(l, r => { const n = nome(r); return f.filter(x => x.name === n).map(x => x.sha256Checksum); }); rotte = manca.filter(r => f.some(x => x.name === nome(r)));
    if (manca[0]) localStorage.setItem(CODA, JSON.stringify([...new Set([...Allegati.attesa(), ...manca])]));
    return manca.length;
  }
  /** Allegati non ricarica un nome che su Drive c'è già: la foto buona di qui sale come file nuovo, e chi la cerca trova il più recente. Il vecchio non si tocca. Se non riesce lo dice il controllo dopo. */
  async function rifai(D: typeof Drive): Promise<void> {
    for (const r of rotte) { const s = Allegati.subito(r) || await Allegati.leggi<string>(x => x.get(r)); if (s) await D.carica(nome(r), await D.sottocartella(Allegati.CARTELLA), s, 'text/plain').catch(e => console.warn('Copie', e)); }
  }
  /** I tre tipi, un elenco per cartella e solo se qui c'è qualcosa; ritorna quante copie credute buone non lo sono. */
  async function controlla(D: typeof Drive): Promise<number> {
    const tutte = await audio(), reg = tutte.filter(m => !Proteggi.daCaricare(m)); let n = tutte.length - reg.length;   // anche quelle da caricare: la copia partita con la sincronizzazione può segnarle «copiate» intanto, e si accontenta di meno
    if (reg[0]) { const l = new Map((await elenco(D, 'Lezioni audio')).map(f => [f.id, f])); await conAudio(); n += await AudioDrive.controlla(D, reg, l); }
    n += await immagini(D) + await pdf(D); await presi(D); return n;
  }
  let persi: string[] = [];
  /** I PDF presi da Drive («id@versione», a pezzi «…#n») che si aprono da qui e che su Drive non hanno più una copia uguale: nel cestino, eliminati, non più leggibili, cambiati. L'app non li ricarica:
   *  lo dice la domanda. Si guarda il file per id e contenuto: rinominato o spostato va bene. */
  async function presi(D: typeof Drive): Promise<void> {
    const via: string[] = [], per = new Map<string, Set<string>>(), leggi = (k: string) => caches.open('imc-pdf').then(c => c.match(location.origin + '/__pdf/' + encodeURIComponent(k)));
    for (const x of await nomiPdf()) { const k = x.split('#')[0], id = k.split('@')[0]; if (id && !delDispositivo(id)) per.set(id, (per.get(id) || new Set()).add(k)); }
    await conAudio(); const nomi = new Map(Stato.tutti<LibroRec>('libro').flatMap(l => [...elencoDi(l.pdf), ...elencoDi(l.pdfCestino)]).map(p => [p.id, p.nome]));
    for (const [id, kk] of per) {
      const mie: string[] = [];
      for (const k of kk) await locale(async () => {
        const r = await leggi(k), pz: Blob[] = r ? [await r.blob()] : [], tot = r ? 0 : +(await (await leggi(k + '#ok'))?.text() || 0);
        for (let j = 0; j * PEZZO_PDF < tot; j++) { const x = await leggi(k + '#' + j); if (x) pz.push(await x.blob()); }
        const b = new Blob(pz); if (r || tot && b.size === tot) mie.push(await AudioDrive.impronta(k + '|' + b.size, b));   // scaricato a metà: da qui non si apre, non c'è niente da perdere
      });
      if (!mie[0]) continue; const f = await file(D, id); if (!f || f.trashed || !mie.includes((await conImpronta(D, f)).sha256Checksum!)) via.push(nomi.get(id) || f?.name || 'un PDF senza nome');
    }
    persi = via;
  }
  /** Che cosa dice la domanda dei PDF di `presi`; '' se non ce ne sono. */
  function frase(): string {
    const n = persi.length, uno = n === 1; if (!n) return '';
    return 'Su Drive non trovo più una copia uguale di quest' + (uno ? 'o' : 'i') + ' PDF: ' + persi.slice(0, 3).join(', ') + (n > 4 ? ' e altri ' + (n - 3) : n > 3 ? ' e un altro' : '')
      + '. Quella qui può essere l’unica: se continui si perde. Se ' + (uno ? 'l’hai messo nel cestino di Drive, ripristinalo prima.' : 'li hai messi nel cestino di Drive, ripristinali prima.');
  }
  /** Ciò che si perderebbe cancellando adesso: titolo e testo della domanda ('' = niente). */
  async function resta(): Promise<{ titolo: string; testo: string }> {
    const q = await Proteggi.soloQui(), e = Proteggi.elenco(q);
    return { titolo: (q.audio || q.img ? 'Cose' : 'PDF') + ' solo su questo dispositivo', testo: [e && 'Non ancora su Drive: ' + e + '. Uscendo si perdono. Riprova con la rete, oppure cancellale.', frase()].filter(Boolean).join('\n\n') };
  }
  /** Da chiamare prima di cancellare: controlla e, senza `guarda`, ricopia ciò che manca. false = non si è potuto sapere: chi cancella si ferma. Ciò che resta senza copia lo conta Proteggi.soloQui.
   *  L'ultima parola è sempre del controllo: chi copia si accontenta di meno (una registrazione senza impronta di Drive, una foto vuota con lo stesso nome). */
  async function sicure(guarda?: boolean): Promise<boolean> {
    try {
      const D = Drive.per(), n = await controlla(D); if (guarda) return true;
      await rifai(D); if (Allegati.attesa().length) await Allegati.caricaInAttesa();
      if (pdfDaCopiare() && await conCopiaPdf() < 0) return false;
      const c = await Proteggi.caricaAudio('');   // '' = tutte, senza attese: lo chiede chi studia. Con la rete muta sono 2 minuti a registrazione
      if (n || c) await controlla(D);   // `c`: chi era già «da caricare» può essere tornato «copiato» senza una vera conferma
      return true;
    } catch (e) { if ((e as Error).message === Proteggi.NON_LETTO) throw e; console.warn('Copie', e); return false; }   // è questo dispositivo che non si legge: lo dice Proteggi
  }
  /** «PDF, registrazioni o foto»: solo ciò che c'è qui. */
  const tipi = async (e: string) => [(await nomiPdf())[0] && 'PDF', (await audio()).length && 'registrazioni', (await foto()).length && 'foto'].filter(Boolean).join(', ').replace(/, ([^,]*)$/, e + '$1');
  /** «Cancella i dati da qui»: non si blocca mai (serve a chi non può più rientrare), ma se non si è potuto controllare si dice. */
  async function dubbio(): Promise<string> {
    const t = await tipi(' e ').catch(() => 'PDF, registrazioni e foto'); return !t || Drive.collegato && await sicure(true).catch(() => false) ? frase() && '\n\n' + frase() + '\n\n' : ' Non riesco a controllare se le copie su Drive ci sono ancora: ' + t + ' potrebbero essere solo qui.';
  }
  /** Cambio di account: l'accesso è già quello nuovo, e il Drive di prima non si può guardare. Il segno nel libro non basta: ci si ferma, e uscendo dall'account di prima si controlla davvero. */
  async function diPrima(prec: string): Promise<void> {
    const cosa = await tipi(' o '); if (cosa) throw Error('Su questo dispositivo ci sono ' + cosa + ' di ' + prec + ', e da qui non posso controllare se la copia su Drive c’è ancora. Rientra con ' + prec + ', tocca «Esci e cancella i dati da qui», poi cambia account. Se non puoi più rientrare: Altro › Dati e backup › I miei dati, «Cancella i dati da qui».');
  }
  /** Dopo il sì alla domanda: con la domanda aperta può essere sparito altro da Drive, o Drive non risponde più. true = si ricomincia il giro, che richiede col numero nuovo o si ferma. */
  const cambiato = async (testo: string) => !await sicure(true) || (await resta()).testo !== testo;
  return { sicure, diPrima, dubbio, resta, frase, cambiato, get persi() { return persi.length; } };
})();
