// =====================================================================
// 07-proteggi.ts — intervento D (15/12, notte in assetto overnight; utente: «prosegui nell'ordine proposto»): niente si perde cambiando
// account o uscendo, e le registrazioni audio non restano solo sul telefono (chunk proteggi.js).
// - soloQui(): che cosa esiste solo su questo dispositivo (registrazioni audio non caricate, immagini in attesa, PDF della Biblioteca
//   senza copia su Drive). Unico conteggio: lo usano Spazio (I miei dati), l'uscita e il cambio di account.
// - cambio(): un altro account entra su un dispositivo con cose solo qui del precedente → si ferma prima di cancellare e dice come salvarle.
// - esci(): «Esci e cancella» chiede conferma esplicita se resterebbe qualcosa da perdere (prima: solo PDF e Drive non raggiungibile).
// - caricaAudio(): a ogni sincronizzazione le registrazioni salvate vanno in «Calendario personale/Lezioni audio» (si spegne in I miei dati);
//   una registrazione cresciuta dopo il caricamento si ricarica sullo stesso file.
// =====================================================================
type RegAudio = { id: string; nome: string; tipo: string; n: number; quando: string; drive?: string; driveN?: number; mis?: number; viva?: number; agg?: boolean };   // mis: byte confermati da Drive; agg: testo già nell'appunto, aspetta solo la copia
const Proteggi = (() => {
  const negozio = async <T>(modo: IDBTransactionMode, f: (r: IDBObjectStore, p: IDBObjectStore) => IDBRequest | void): Promise<T | undefined> => {
    const d = await dbAudio(); if (!d) return undefined;
    return new Promise(ok => {
      try { const t = d.transaction(['reg', 'pezzi'], modo), q = f(t.objectStore('reg'), t.objectStore('pezzi')); t.oncomplete = () => { d.close(); ok((q ? q.result : true) as T); }; t.onerror = t.onabort = () => { d.close(); ok(undefined); }; }
      catch (_) { d.close(); ok(undefined); }
    });
  };
  /** Toglie una registrazione da qui, coi suoi pezzi. true se è riuscito. */
  const togli = async (id: string) => !!await negozio('readwrite', (r, p) => { r.delete(id); p.delete(IDBKeyRange.bound(id + '|', id + '|~')); });
  /** 27/12 (6g.1.bn, D): prima di cancellare «non ho potuto leggere» valeva «vuoto», e una registrazione mai copiata spariva senza domanda. Si riprova una volta, poi ci si ferma e si dice. */
  const NON_LETTO = 'Non riesco a leggere tutto quello che c’è su questo dispositivo: non cancello nulla. Chiudi e riapri l’app, poi riprova.';
  async function leggi<T>(f: () => Promise<T | undefined | null>): Promise<T> {
    for (let i = 0; i < 2; i++) try { const x = await f(); if (x != null) return x; } catch (e) { console.warn('Proteggi: lettura', e); }
    throw Error(NON_LETTO);
  }
  const registrazioni = async () => (await leggi(() => negozio<RegAudio[]>('readonly', r => r.getAll()))).filter(m => m && m.n > 0);
  const daCaricare = (m: RegAudio) => !m.drive || !m.mis || (m.driveN || 0) < m.n;   // 25/12: senza misura (le vecchie) può essere a 0 byte: si controlla
  async function pdfSoloQui(): Promise<number> {
    const dubbi = new Set(Stato.tutti<LibroRec>('libro').flatMap(l => elencoDi(l.pdf).filter(copiaDubbia).map(p => p.id)));   // 6g.1.aa: la copia può essere della versione vecchia
    // intervento A: chi ha già la copia in «Biblioteca app» non è più «solo qui»
    return typeof caches === 'undefined' ? 0 : leggi(async () => (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1] || '').split('@')[0]).filter(id => id.startsWith('locale-') && (!copiaDrive(id) || dubbi.has(id))).length);
  }
  const immagini = () => leggi(() => Allegati.riconta(true));
  async function soloQui(): Promise<{ audio: number; img: number; pdf: number }> {
    const [reg, pdf, img] = await Promise.all([registrazioni(), pdfSoloQui(), immagini()]);
    return { audio: reg.filter(daCaricare).length + document.querySelectorAll('.solo-mem').length, img, pdf };
  }
  const n = (k: number, uno: string, piu: string) => k + ' ' + (k === 1 ? uno : piu);
  /** «2 registrazioni audio, 1 immagine» (vuoto se non c'è niente). */
  const elenco = (s: { audio: number; img: number; pdf: number }) => [s.audio ? n(s.audio, 'registrazione audio', 'registrazioni audio') : '',
    s.img ? n(s.img, 'immagine', 'immagini') : '', s.pdf ? s.pdf + ' PDF della Biblioteca' : ''].filter(Boolean).join(', ');

  /** 24/12: con una registrazione aperta non si cancella e non si cambia account: il resto della lezione andrebbe perso. '' = si può. */
  const registra = () => document.querySelector('.audio-orologio') ? 'Stai registrando una lezione: tocca «Fine» prima.' : '';
  /** 25/12: anche in un'altra finestra, che si ricaricherebbe perdendo la lezione. R54 (27/12, trovato da A): si guardano i lucchetti, che ci sono dal primo istante e cadono con la finestra;
   *  in archivio la lezione arriva col primo blocco, dopo 10 s. Lo richiede anche Privacy.svuotaAccount, a cancellazione prenotata. Test: esci_mentre_registra.py */
  async function aperta(): Promise<string> {
    const l = (await navigator.locks?.query().catch(() => null))?.held?.map(x => x.name!);
    return registra() || ((l ? l.some(x => x.startsWith('imc-reg-')) : (await registrazioni()).some(await audioPreso())) ? 'Una lezione audio è ancora in corso, qui o in un’altra finestra: finiscila prima.'
      : l?.some(x => x.startsWith('imc-mem-') && !document.getElementById(x)) ? 'In un’altra finestra c’è una lezione audio non ancora salvata: salvala o chiudila lì, poi riprova.' : '');   // R71: da questa finestra si chiede, come per tutto ciò che è solo qui
  }
  /** `aperta`, e lo dice. `s`: guarda solo questa finestra. */
  const ferma = async (s?: boolean) => { const m = s ? registra() : await aperta(); if (m) avviso(m, 6000); return m; };
  const modifiche = (e: string) => { const m = Drive.nonSpediti(e); return m ? n(m, 'modifica', 'modifiche') : ''; };
  /** Un account diverso da `prec` sta entrando: se qualcosa del precedente esiste solo qui, si ferma (nessuna cancellazione). */
  async function cambio(prec: string): Promise<void> {
    const a = await aperta(); if (a) throw Error(a);
    // C-2 (22/12): anche le modifiche mai arrivate su Drive (offline, o fatte dopo «Esci soltanto»): prima si cancellavano senza dirlo
    const cosa = [modifiche(prec), elenco(await soloQui())].filter(Boolean).join(', ');
    if (cosa) throw Error('Solo su questo dispositivo ci sono cose di ' + prec + ' (' + cosa + '): cambiando account andrebbero perse. '
      + 'Rientra con ' + prec + ' per salvarle su Drive, poi cambia account; per buttarle, rientra ed esci con «Esci e cancella i dati da qui». Se non puoi più rientrare: Altro › Dati e backup › I miei dati, «Cancella i dati da qui».');
    await Privacy.conAltrui().then(() => CopieVere.diPrima(prec));   // R49
  }

  /** Manda a Drive le ultime modifiche. Se una sincronizzazione è già partita la si aspetta (al massimo 2 minuti): `sincronizza` torna subito, e «in corso» sembrava «non raggiungibile». */
  async function spedisci(): Promise<void> {
    const era = Drive.stato.sync === 'incorso'; for (let i = 480; i-- && Drive.stato.sync === 'incorso';) await new Promise(r => setTimeout(r, 250));
    if (era && Drive.stato.sync === 'offline') return;   // 26/12: appena scaduta: non si ricomincia
    try { await Drive.sincronizza(false); } catch (e) { console.warn(e); }
  }
  /** «Esci»: ultima sincronizzazione; con «cancella» si ferma se Drive non risponde e chiede se resterebbe qualcosa solo qui. */
  const esci = (cancella: boolean) => esci0(cancella).catch(e => { if (e?.message !== NON_LETTO) throw e; avviso(NON_LETTO, 12000); });
  async function esci0(cancella: boolean): Promise<void> {
    if (await ferma(!cancella)) return;
    // U-008: l'ultima sincronizzazione anche con «Esci soltanto» (prima le modifiche in attesa restavano solo qui)
    const manca = () => Drive.collegato ? modifiche(Drive.stato.email) : '';
    /** Tutto ciò che aspetta la rete, con un avviso solo. Torna il motivo se Drive non risponde: allora PDF e audio non si provano. */
    const manda = (i: number) => avvisoFinche((async () => {
      if (!i || manca()) await spedisci();
      const { sync, messaggio } = Drive.stato; if (!cancella || Drive.collegato && sync !== 'ok' && (sync !== 'attesa' || messaggio)) return messaggio || 'Drive non raggiungibile';   // «attesa» senza motivo = appena cambiato qualcosa: si rispedisce
      if (!await Privacy.conAltrui().then(() => CopieVere.sicure(), () => false)) return 'Drive non raggiungibile';   // R49: si guarda se le copie ci sono davvero, poi si copiano quelle che mancano
    })(), 'Aspetto la copia su Drive…');
    let male = await manda(0);
    if (cancella) {
      // 25/12 (6g.1.ab, D): si guardano i dati, non lo stato: finché qualcosa di qui non è su Drive (cambiato durante l'invio, la copia dei PDF o la domanda, anche da un'altra finestra) si rispedisce.
      // L'ultimo sguardo è dentro la cancellazione, con le altre finestre ferme e questa che non si tocca
      const no = (m: string) => avviso('⚠️ ' + m.replace(/\.?$/, '. ') + 'Non cancello nulla.', 9000); let detto = '';
      for (let i = 0; i < 6; i++) {
        if (i) male = await manda(i);
        if (male) { no(male); return; }
        if (await ferma()) return;   // R54: cominciata mentre si aspettava Drive; se comincia dopo la vede svuotaAccount, e qui si torna
        const { titolo, testo: cosa } = await Privacy.conAltrui().then(() => CopieVere.resta());
        if (cosa && cosa !== detto && await chiedi(titolo, [{ testo: 'Esci e cancellale', valore: 'si', pericolo: true }], cosa) !== 'si') return;
        detto = cosa; if (cosa && await Privacy.conAltrui().then(() => CopieVere.cambiato(cosa))) continue;   // R49
        salvaAperti(); if (manca()) continue;
        fermaTocchi(true);
        try { if (await Privacy.svuotaAccount(() => !manca() && !registra(), true)) { Drive.logout(); location.reload(); return; } } finally { fermaTocchi(false); }
      }
      no('Solo su questo dispositivo: ' + (manca() || registra())); return;
    } else { const e = Privacy.accLocale(), m = e && modifiche(e); if (m) avviso('Solo su questo dispositivo: ' + m + '. Rientra con ' + e + ' per salvarle su Drive.', 9000); Privacy.pulisciLocalStorage(false); }
    Drive.logout();
  }

  let inCorso: Promise<number> | null = null;
  /** Carica su Drive le registrazioni salvate (nuove o cresciute). Restituisce quante ne ha caricate; mai nell'artefatto né se spento. */
  /** Le manda su Drive (AudioDrive). `solo`: quella, chiesta dallo studente, anche col caricamento automatico spento. */
  async function caricaAudio(solo?: string): Promise<number> {
    if (IN_ARTEFATTO || !Drive.collegato || !solo && imp()?.audioSuDrive === false) return 0;
    if (solo !== undefined && (await inCorso)! < 0 && !solo) return 0;   // anche '': il giro automatico salta quelle in attesa
    return inCorso ||= (async () => {
      const D = Drive.per(), giro = async () => { const reg = (await registrazioni()).filter(m => solo ? m.id === solo : m.agg || daCaricare(m)); if (!reg.length) return 0;
        await caricaChunk('audio-drive.js', () => typeof AudioDrive !== 'undefined'); return AudioDrive.carica(D, reg, solo); };
      // una finestra alla volta: due insieme caricavano due file. In automatico chi trova occupato lascia fare all'altra
      return navigator.locks ? await navigator.locks.request('imc-audio-drive', { ifAvailable: !solo }, l => l ? giro() : 0) as number : giro();
    })().catch(e => { console.warn(e); return scaduta(e) ? -1 : 0; }).finally(() => { inCorso = null; });   // -1: Drive muto, chi esce non ricomincia
  }
  return { NON_LETTO, get inCorso() { return inCorso; }, negozio, togli, daCaricare, registra, aperta, ferma, modifiche, soloQui, elenco, cambio, esci, caricaAudio };
})();
