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
type RegAudio = { id: string; nome: string; tipo: string; n: number; quando: string; drive?: string; driveN?: number; mis?: number; viva?: number };   // mis: byte confermati da Drive
const Proteggi = (() => {
  const negozio = async <T>(modo: IDBTransactionMode, f: (r: IDBObjectStore, p: IDBObjectStore) => IDBRequest | void): Promise<T | undefined> => {
    const d = await dbAudio(); if (!d) return undefined;
    return new Promise(ok => {
      try { const t = d.transaction(['reg', 'pezzi'], modo), q = f(t.objectStore('reg'), t.objectStore('pezzi')); t.oncomplete = () => { d.close(); ok((q ? q.result : true) as T); }; t.onerror = t.onabort = () => { d.close(); ok(undefined); }; }
      catch (_) { d.close(); ok(undefined); }
    });
  };
  const registrazioni = async () => ((await negozio<RegAudio[]>('readonly', r => r.getAll())) || []).filter(m => m && m.n > 0);
  const daCaricare = (m: RegAudio) => !m.drive || !m.mis || (m.driveN || 0) < m.n;   // 25/12: senza misura (le vecchie) può essere a 0 byte: si controlla
  async function pdfSoloQui(): Promise<number> {
    const dubbi = new Set(Stato.tutti<LibroRec>('libro').flatMap(l => elencoDi(l.pdf).filter(copiaDubbia).map(p => p.id)));   // 6g.1.aa: la copia può essere della versione vecchia
    try {   // intervento A: chi ha già la copia in «Biblioteca app» non è più «solo qui»
      return (await (await caches.open('imc-pdf')).keys()).map(r => decodeURIComponent(r.url.split('/__pdf/')[1] || '').split('@')[0]).filter(id => id.startsWith('locale-') && (!copiaDrive(id) || dubbi.has(id))).length;
    } catch (_) { return 0; }
  }
  function immagini(): number { try { const v = JSON.parse(localStorage.getItem('imc-allegati-attesa') || '[]'); return Array.isArray(v) ? v.length : 0; } catch (_) { return 0; } }
  async function soloQui(): Promise<{ audio: number; img: number; pdf: number }> {
    const [reg, pdf] = await Promise.all([registrazioni(), pdfSoloQui()]);
    return { audio: reg.filter(daCaricare).length + document.querySelectorAll('.solo-mem').length, img: immagini(), pdf };
  }
  const n = (k: number, uno: string, piu: string) => k + ' ' + (k === 1 ? uno : piu);
  /** «2 registrazioni audio, 1 immagine» (vuoto se non c'è niente). */
  const elenco = (s: { audio: number; img: number; pdf: number }) => [s.audio ? n(s.audio, 'registrazione audio', 'registrazioni audio') : '',
    s.img ? n(s.img, 'immagine', 'immagini') : '', s.pdf ? n(s.pdf, 'PDF della Biblioteca', 'PDF della Biblioteca') : ''].filter(Boolean).join(', ');

  /** 24/12: con una registrazione aperta non si cancella e non si cambia account: il resto della lezione andrebbe perso. '' = si può. */
  const registra = () => document.querySelector('.audio-orologio') ? 'Stai registrando una lezione: tocca «Fine» prima.' : '';
  /** 25/12: anche in un'altra finestra, che si ricaricherebbe perdendo la lezione. */
  async function aperta(): Promise<string> {
    const presa = await audioPreso();
    return registra() || ((await registrazioni()).some(presa) ? 'Una lezione audio è ancora in corso, qui o in un’altra finestra: finiscila prima.' : '');
  }
  const modifiche = (e: string) => { const m = Drive.nonSpediti(e); return m ? n(m, 'modifica', 'modifiche') : ''; };
  /** Un account diverso da `prec` sta entrando: se qualcosa del precedente esiste solo qui, si ferma (nessuna cancellazione). */
  async function cambio(prec: string): Promise<void> {
    const a = await aperta(); if (a) throw Error(a);
    // C-2 (22/12): anche le modifiche mai arrivate su Drive (offline, o fatte dopo «Esci soltanto»): prima si cancellavano senza dirlo
    const cosa = [modifiche(prec), elenco(await soloQui())].filter(Boolean).join(', ');
    if (cosa) throw Error('Solo su questo dispositivo ci sono cose di ' + prec + ' (' + cosa + '): cambiando account andrebbero perse. '
      + 'Rientra con ' + prec + ' per salvarle su Drive, poi cambia account; per buttarle, rientra ed esci con «Esci e cancella i dati da qui». Se non puoi più rientrare: Altro › Dati e backup › I miei dati, «Cancella i dati da qui».');
  }

  /** Manda a Drive le ultime modifiche. Se una sincronizzazione è già partita la si aspetta (al massimo 2 minuti): `sincronizza` torna subito, e «in corso» sembrava «non raggiungibile». */
  async function spedisci(): Promise<void> {
    for (let i = 480; i-- && Drive.stato.sync === 'incorso';) await new Promise(r => setTimeout(r, 250));
    try { await Drive.sincronizza(false); } catch (e) { console.warn(e); }
  }
  /** «Esci»: ultima sincronizzazione; con «cancella» si ferma se Drive non risponde e chiede se resterebbe qualcosa solo qui. */
  async function esci(cancella: boolean): Promise<void> {
    const a = cancella ? await aperta() : registra(); if (a) { avviso(a, 6000); return; }
    // U-008: l'ultima sincronizzazione anche con «Esci soltanto» (prima le modifiche in attesa restavano solo qui)
    await spedisci();
    if (cancella) {
      // 25/12 (6g.1.ab, D): si guardano i dati, non lo stato: finché qualcosa di qui non è su Drive (cambiato durante l'invio, la copia dei PDF o la domanda, anche da un'altra finestra) si rispedisce.
      // L'ultimo sguardo è dentro la cancellazione, con le altre finestre ferme e questa che non si tocca
      const manca = () => Drive.collegato ? modifiche(Drive.stato.email) : '', no = (m: string) => avviso('⚠️ ' + m.replace(/\.?$/, '. ') + 'Non cancello nulla.', 9000); let detto = '';
      for (let i = 0; i < 6; i++) {
        if (i && manca()) await spedisci();
        const { sync, messaggio } = Drive.stato; if (Drive.collegato && sync !== 'ok' && (sync !== 'attesa' || messaggio)) { no(messaggio || 'Drive non raggiungibile'); return; }   // «attesa» senza motivo = appena cambiato qualcosa: si rispedisce
        if (pdfDaCopiare()) await conCopiaPdf();   // intervento A: prima si prova a copiarli
        if (Drive.collegato) await caricaAudio();
        const q = await soloQui(), cosa = elenco(q);
        if (cosa && cosa !== detto && await chiedi((q.audio || q.img ? 'Cose' : 'PDF') + ' solo su questo dispositivo', [{ testo: 'Esci e cancellale', valore: 'si', pericolo: true }],
          'Non ancora su Drive: ' + cosa + '. Uscendo si perdono. Riprova con la rete, oppure cancellale.') !== 'si') return;
        detto = cosa; salvaAperti(); if (manca()) continue;
        fermaTocchi(true);
        try { if (await Privacy.svuotaAccount(() => !manca() && !registra(), true)) { Drive.logout(); location.reload(); return; } } finally { fermaTocchi(false); }
      }
      no('Solo su questo dispositivo: ' + (manca() || registra())); return;
    } else { const e = Privacy.accLocale(), m = e && modifiche(e); if (m) avviso('Solo su questo dispositivo: ' + m + '. Rientra con ' + e + ' per salvarle su Drive.', 9000); Privacy.pulisciLocalStorage(false); }
    Drive.logout();
  }

  let inCorso: Promise<number> | null = null;
  /** Carica su Drive le registrazioni salvate (nuove o cresciute). Restituisce quante ne ha caricate; mai nell'artefatto né se spento. */
  function caricaAudio(): Promise<number> {
    if (IN_ARTEFATTO || !Drive.collegato || (imp() && imp().audioSuDrive === false)) return Promise.resolve(0);
    return inCorso || (inCorso = (async () => {
      let fatte = 0, D = Drive.per();
      try {
        const reg = (await registrazioni()).filter(daCaricare); if (!reg.length) return 0;
        const cart = await D.sottocartella('Lezioni audio');
        for (const m of reg) try {   // uno che Drive rifiuta non ferma gli altri
          const z = await negozio<Blob[]>('readonly', (_, p) => p.getAll(IDBKeyRange.bound(m.id + '|', m.id + '|~')));
          if (!z || z.length < m.n) continue;   // 25/12: cancellata nel frattempo, o archivio che non si legge: 0 byte prendevano il posto della copia buona
          const b = new Blob(z, { type: m.tipo });
          // si rimanda solo se su Drive ce n'è meno che qui; un file cestinato o eliminato si rifà. Senza misura si riprova più tardi
          const su = m.drive && await D.api('files/' + m.drive, { query: { fields: 'size,trashed' } }).catch(e => { if (/^Drive 404/.test(e.message)) return { trashed: 1 }; throw e; }), c = su && !su.trashed; if (c && !su.size) continue;
          const est = (m.tipo.split('/')[1] || 'm4a').split(';')[0], nome = (m.nome + ' ' + m.quando.slice(0, 16).replace('T', ' ')).replace(/[\\/:*?"<>|]/g, '-') + '.' + est;
          const id = c && +su.size >= b.size ? m.drive : await D.carica(nome, cart, b, m.tipo, c ? m.drive : undefined);
          // rilegge la scheda: la registrazione può essere cresciuta mentre caricavo (driveN = blocchi effettivamente caricati)
          await negozio('readwrite', r => { const q = r.get(m.id); q.onsuccess = () => { const x = q.result as RegAudio | undefined; if (x) r.put({ ...x, drive: id, driveN: Math.max(x.driveN || 0, m.n), mis: b.size }, m.id); }; });
          fatte++;
        } catch (e) { console.warn(e); }
      } catch (e) { console.warn(e); }
      return fatte;
    })().finally(() => { inCorso = null; }));
  }
  return { get inCorso() { return inCorso; }, daCaricare, registra, aperta, modifiche, soloQui, elenco, cambio, esci, caricaAudio };
})();
