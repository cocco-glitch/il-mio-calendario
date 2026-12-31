// =====================================================================
// 06-privacy.ts — v0.44 I DATI DI UN ACCOUNT NON FINISCONO MAI IN UN ALTRO
// Problema: i dati del proprietario ricomparivano nell'app di un altro account (es. dispositivo usato
// prima da lui, programma del sito, pacchetti trovati nel Drive condiviso) e, una volta uniti, venivano
// risalvati nel Drive dell'altro → ricomparivano a ogni sincronizzazione.
// Rimedio (identità = account Google, già con login: nessuna password nuova da ricordare):
//  1) ogni record porta l'account a cui appartiene («acc»), stampato a ogni salvataggio;
//  2) il dispositivo ricorda di chi sono i dati locali («accLocale»): se accede un ALTRO account, i dati
//     locali si cancellano PRIMA di unirli (quelli del proprietario restano al sicuro nel suo Drive);
//  3) a ogni sincronizzazione di un account non proprietario si eliminano (con lapide, quindi anche dal
//     suo Drive e dagli altri suoi dispositivi) i record di un altro account e quelli derivati dal programma
//     del proprietario (pacchetti del sito, progressi, statistiche e modifiche delle sue schede);
//  4) la ricerca dei pacchetti guarda solo i file DI PROPRIETÀ dell'account (non quelli condivisi con lui);
//  5) «Dispositivi riconosciuti»: ogni dispositivo si registra (nome, ultimo accesso). Da Altro → Dati
//     si può scollegare un dispositivo: alla prossima apertura cancella i dati locali ed esce dall'account.
//     Uscendo dall'account si può anche cancellare subito tutto da questo dispositivo.
// =====================================================================

interface Dispositivo extends Rec { type: 'dispositivo'; nome: string; ua: string; primo: string; ultimo: string; /** true = salva su Drive e scollega; 'subito' = cancella senza spedire (S1) */ revocato?: boolean | 'subito'; /** quando ha cancellato i dati: lo scrive lui, dopo averlo fatto */ vuoto?: string; /** quando è stato chiesto di scollegarlo */ chiesto?: string; }

const Privacy = (() => {
  const KLOC = 'imc-accLocale', KDEV = 'imc-dispositivo', KVIA = 'imc-svuota', KRESTO = 'imc-da-vuotare';
  const accLocale = (): string => { try { return JSON.parse(localStorage.getItem(KLOC) || '""'); } catch (_) { return ''; } };
  const setAcc = (e: string) => { try { localStorage.setItem(KLOC, JSON.stringify(e.toLowerCase())); } catch (_) { /* */ } };
  function idDispositivo(): string {
    let id = ''; try { id = localStorage.getItem(KDEV) || ''; } catch (_) { /* */ }
    if (!id) { id = 'dev-' + uid(); try { localStorage.setItem(KDEV, id); } catch (_) { /* */ } }
    return id;
  }
  function nomeDispositivo(): string {
    const u = navigator.userAgent;
    const tipo = /iPad|Macintosh.*Mobile|Macintosh(?=.*Safari)(?=.*Version)/.test(u) && navigator.maxTouchPoints > 1 ? 'iPad' : /iPhone/.test(u) ? 'iPhone' : /Android/.test(u) ? (/Mobile/.test(u) ? 'Telefono Android' : 'Tablet Android') : /Windows/.test(u) ? 'PC Windows' : /Mac/.test(u) ? 'Mac' : 'Dispositivo';
    const br = /Edg\//.test(u) ? 'Edge' : /CriOS|Chrome/.test(u) ? 'Chrome' : /FxiOS|Firefox/.test(u) ? 'Firefox' : /Safari/.test(u) ? 'Safari' : '';
    return tipo + (br ? ' · ' + br : '');
  }
  // v0.57 (A6): l'isolamento vale anche per localStorage e Cache Storage, non solo per i record.
  // SENSIBILI = segreti e tracce dell'account (via anche con «Esci soltanto»); al cambio account o con
  // «Esci e cancella» va via tutto tranne le preferenze del dispositivo in TIENI.
  const SENSIBILI = ['imc-ai-keys', 'imc-groq-chiave', 'imc-gemini-chiave', 'imc-ai-uso', 'imc-gcal-inviati', 'imc-claude-chiave', 'imc-claude-uso'];
  // 'imc-non-salvati': la svuota già Stato.svuotaLocale; ciò che c'è dopo l'ha appena messo un'altra finestra, e va nel cestino di chi l'ha scritto (27/12)
  const TIENI = new Set([KDEV, KRESTO, 'imc-svuotato', 'imc-records', 'imc-non-salvati', 'pref-mano', 'imc-quiz-modo', 'imc-rami']);
  /** Toglie da localStorage le chiavi dell'account. tutto=false: solo SENSIBILI. Restituisce quante ne ha tolte. */
  function pulisciLocalStorage(tutto: boolean): number {
    const via: string[] = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i) || '';
        if (SENSIBILI.includes(k) || k.startsWith('imc-copia:') || (tutto && !TIENI.has(k) && (/^(imc-|trova-)/.test(k) || k === 'lettore-pagina'))) via.push(k);   // K-18: segnalibri del lettore salvati prima del prefisso
      }
      via.forEach(k => localStorage.removeItem(k));
    } catch (e) { console.warn('Privacy: localStorage non pulito', e); }
    return via.length;
  }
  // 27/12 (6g.1.bn, trovato da E): un archivio che non si svuotava passava per vuoto, e le registrazioni di un account finivano nel Drive di quello dopo. Ora ognuno dice se è vuoto davvero;
  // se no resta il segno KRESTO («ora impronta», di chi usciva): si ritenta alla riapertura, e finché c'è può rientrare solo lui. Ciò che è nato dopo quell'ora non si tocca.
  /** Svuota un archivio IndexedDB, salvo `tieni`, chieste a transazione aperta (una foto può entrare in coda un attimo prima). true = fatto. Non deleteDatabase: un'altra scheda aperta lo bloccherebbe lasciando i dati intatti. */
  const vuota = (nome: string, tieni?: () => string[]): Promise<boolean> => new Promise(ok => {
    if (typeof indexedDB === 'undefined') return ok(true);
    try {
      const rq = indexedDB.open(nome); let nuovo = false; rq.onupgradeneeded = () => { nuovo = true; rq.transaction!.abort(); };   // non c'era: resta com'era
      rq.onerror = () => ok(nuovo); rq.onblocked = () => ok(false);
      rq.onsuccess = () => { const d = rq.result, n = Array.from(d.objectStoreNames), fine = (si: boolean) => { d.close(); ok(si); }; if (!n[0]) return fine(true);
        try { const t = d.transaction(n, 'readwrite'); t.oncomplete = () => fine(true); t.onerror = t.onabort = () => fine(false);
          for (const x of n) { const s = t.objectStore(x); if (!tieni) s.clear(); else { const q = s.getAllKeys(); q.onsuccess = () => { const mie = tieni(); q.result.forEach(k => { if (!mie.includes(String(k).split('|')[0])) s.delete(k); }); }; } } } catch (_) { fine(false); } };
    } catch (_) { ok(false); }
  });
  /** Un archivio che non si apre più si butta intero: senza, dopo un guasto per sempre non si entrerebbe mai. */
  const butta = (nome: string): Promise<boolean> => new Promise(ok => { try { const q = indexedDB.deleteDatabase(nome); q.onsuccess = () => ok(true); q.onerror = q.onblocked = () => ok(false); } catch (_) { ok(false); } });
  /** I PDF dei libri e il loro testo in Cache Storage (sono file del Drive dell'account precedente). */
  async function vuotaCache(dopo: boolean): Promise<boolean> {
    if (typeof caches === 'undefined') return true;
    try {
      await caches.delete('imc-testo-pdf'); if (!dopo) await caches.delete('imc-pdf');   // blocco 2 (TestoPdf.tutte)
      else { const c = await caches.open('imc-pdf'), miei = Stato.tutti<LibroRec>('libro').flatMap(l => elencoDi(l.pdf).map(p => p.id)); for (const r of await c.keys()) if (!miei.includes(decodeURIComponent(r.url.split('/__pdf/')[1] || '').split('@')[0])) await c.delete(r); }
      return !await caches.has('imc-testo-pdf') && (dopo || !await caches.has('imc-pdf'));
    } catch (e) { console.warn('Privacy: PDF non cancellati', e); return false; }
  }
  /** Gli archivi fuori da Stato (imc-chat: le chat con Wind, 07-rami8chat.ts). `da` = si sta ritentando una cancellazione di quell'ora. */
  async function resto(da = 0): Promise<boolean> {
    if (!da) try { localStorage.setItem(KRESTO, Date.now() + ' ' + (accLocale() ? hashEmail(accLocale()) : '')); } catch (_) { /* pieno: come senza segno */ }
    if (!da) await Allegati.svuota();   // anche ciò che ha in memoria
    let si = false; for (let i = 0; i < 2 && !si; i++) {
      const reg: string[] = []; let letto = !da;
      if (da) { await conProteggi(); const l = await Proteggi.negozio<RegAudio[]>('readonly', r => r.getAll()); l?.forEach(m => { if (Date.parse(m.quando) > da) reg.push(m.id); }); letto = !!l; }
      if (!letto) continue;   // forse c'è una lezione nata dopo: non si butta niente alla cieca
      si = (await Promise.all([vuotaCache(!!da), ...([['imc-coda-quiz'], ['imc-chat'], ['imc-allegati', da ? Allegati.attesa : undefined], ['imc-audio', da ? () => reg : undefined]] as [string, (() => string[])?][]).map(async ([n, s]) => await vuota(n, s) || i > 0 && !s?.()[0] && await butta(n))])).every(Boolean);
    }
    if (si) localStorage.removeItem(KRESTO); return si;
  }
  /** Se una cancellazione ha lasciato qualcosa ritenta. true = non resta niente, o è di chi sta entrando (`e`): i residui sono suoi, il segno si toglie. */
  const pulito = async (e = ''): Promise<boolean> => !localStorage.getItem(KRESTO) || solo(async () => {
    const [t, chi] = (localStorage.getItem(KRESTO) || '').split(' '); if (!+t || await resto(+t)) return true;
    if (!e || chi !== hashEmail(e)) return false; localStorage.removeItem(KRESTO); return true;
  });
  /** Tutto ciò che appartiene all'account precedente, su questo dispositivo. `seSi`: ultimo controllo; `poi`: dopo si ricarica la pagina (Stato.svuotaLocale); false = non si è cancellato niente. */
  const svuotaAccount = (seSi?: () => boolean, poi: boolean | 'cambio' = false): Promise<boolean> => solo(async () => seSi && await conProteggi().then(() => Proteggi.aperta()) ? false : svuota(seSi, poi)).catch(e => { if (poi && localStorage.getItem(KVIA)) location.reload(); throw e; });   // errore a dati già cancellati: riaprendo si finisce (qui non si salva più niente)
  /** Una cancellazione alla volta fra tutte le finestre: la seconda si ricarica mentre la prima finisce, vedeva il segno e ricominciava da capo. Se il browser non ha i lucchetti si va avanti senza. */
  async function solo<T>(f: () => Promise<T>): Promise<T> {
    let mio = false; try { return await navigator.locks.request(KVIA, () => { mio = true; return f(); }) as T; } catch (e) { if (mio) throw e; return f(); }
  }
  async function svuota(seSi?: () => boolean, poi: boolean | 'cambio' = false): Promise<boolean> {
    // 25/12: gli archivi sono cinque e l'app può chiudersi a metà: il segno KVIA, scritto dopo l'ultimo sì, dice che c'è da finire (finisci). Lo toglie l'ultimo passo, con accLocale: prima, l'account dopo trovava registrazioni e PDF
    const segna = () => { try { localStorage.setItem(KVIA, String(Date.now())); } catch (_) { /* pieno: come senza segno */ } return true; };
    if (!seSi) segna();
    try { if (!await Stato.svuotaLocale(seSi && (() => seSi() && segna()), poi)) return false; } catch (e) { localStorage.removeItem(KVIA); throw e; }
    const ridotto = DB.modo !== 'idb' && localStorage.getItem(KVIA); await resto();
    pulisciLocalStorage(true); if (typeof Drive !== 'undefined' && Drive.dimenticaCartelle) Drive.dimenticaCartelle(true);
    if (ridotto) localStorage.setItem(KVIA, ridotto);   // «Archivio ridotto»: l'archivio grande non si apre, e potrebbe avere ancora i dati. Si finisce quando si riapre
    return true;
  }
  /** All'avvio, prima di mostrare qualcosa: finisce una cancellazione interrotta. Se dopo il segno qualcuno ha scritto (una finestra con la versione di prima) non si cancella più niente.
   *  Poi si è fuori: Drive ha già in memoria l'account di prima, e la sincronia riporterebbe qui tutto (anche dopo «Esci e cancella» interrotto). */
  async function finisci(): Promise<void> {
    if (localStorage.getItem(KVIA) && DB.modo === 'idb') await solo(async () => {
      const t = localStorage.getItem(KVIA); if (!t) return;   // l'ha finita l'altra finestra
      if (Stato.esportaTutto().some(r => (r.updatedAt || 0) > +t)) { localStorage.removeItem(KVIA); return; }
      try { await svuota(); Drive.logout(); } catch (_) { localStorage.setItem(KVIA, t); }   // l'ha già detto Stato.svuotaLocale: si riprova alla prossima apertura
    });
    await pulito(); if (Drive.altrove()) { location.reload(); await new Promise(() => undefined); }   // R73: aperta mentre un'altra finestra cancellava, qui c'è ancora l'account di prima. L'avvio non prosegue
  }
  /** Chiamata appena si conosce l'account del login, PRIMA di unire i dati remoti. true = c'era un altro account e si è svuotato: chi chiama ricarica la pagina (25/12: timer, bozze e fogli di prima finivano nel Drive del nuovo). */
  async function primaDiUnire(email: string): Promise<boolean> {
    const e = email.toLowerCase(), prec = accLocale();
    if (!await pulito(e)) throw Error('Non riesco a cancellare tutti i dati dell’account di prima da questo dispositivo: per ora può entrare solo quell’account. Chiudi e riapri l’app, poi riprova. Se non basta: Altro › Dati e backup, «Cancella i dati da qui».');
    let svuotato = false;
    if (prec && prec !== e) {
      await conProteggi(); fermaTocchi(true);
      try {
        for (let i = 0; !svuotato; i++) {   // un no all'ultimo controllo: si riguarda, e `cambio` dice che cosa c'è
          if (Aggiornamento.aperto()) throw Error('Prima di cambiare account salva o chiudi quello che hai aperto.');
          await Proteggi.cambio(prec); if (i > 5) throw Error('I dati su questo dispositivo NON sono stati cancellati. Riprova.');   // ogni volta qualcosa cambia: non si gira per sempre
          svuotato = await svuotaAccount(() => !Drive.nonSpediti(prec) && !Proteggi.registra() && !Aggiornamento.aperto(), 'cambio');
        }
      } finally { fermaTocchi(false); }
    }   // D: si ferma se qualcosa del precedente è solo qui
    else if (!prec) {
      // dispositivo di una versione precedente: tolgo i record marcati con un altro account
      const altrui = Stato.esporta().filter(r => (r as any).acc && (r as any).acc !== e).map(r => r.id).concat(Stato.daParteAltrui(e));
      if (altrui.length) await Stato.togliLocale(altrui);
    }
    setAcc(e);
    if (!prec) await CopieLocali.adotta();
    return svuotato;
  }
  /** Registra o aggiorna questo dispositivo. */
  const scheda0 = (): Dispositivo | undefined => { const d = Stato.rec.get(idDispositivo()) as Dispositivo | undefined; return d && !d.deleted ? d : undefined; };
  /** «Scollega questo dispositivo», scelto da un altro: la sync prima manda su Drive ciò che è solo qui (C-6), poi chiama scollega(). */
  const scollegato = (): boolean | 'subito' => scheda0()?.revocato || false;
  function dispositivo(): void {
    const id = idDispositivo(), d = scheda0();
    const oggi = new Date().toISOString();
    if (!d || !d.ultimo || Date.now() - Date.parse(d.ultimo) > 6 * 36e5) Stato.salva({ id, type: 'dispositivo', updatedAt: 0, nome: (d && d.nome) || nomeDispositivo(), ua: navigator.userAgent.slice(0, 160), primo: (d && d.primo) || oggi, ultimo: oggi } as Dispositivo, true);
  }
  /** Uscita sicura: scollega l'account e (se scelto) cancella tutto da questo dispositivo. */
  /** Intervento D (15/12): uscita e cambio di account nel chunk proteggi.js (Proteggi.esci, Proteggi.cambio), con il conteggio di ciò che è solo qui. */
  const conProteggi = () => caricaChunk('proteggi.js', () => typeof Proteggi !== 'undefined');
  const esci = (cancella: boolean) => conProteggi().then(() => Proteggi.esci(cancella));
  /** Ciò che serve di rado (app.js è pieno): dati di altri account, uscita forzata, elenco dei dispositivi (07-altrui.ts). */
  const conAltrui = () => caricaChunk('fonti-indice.js', () => typeof Altrui !== 'undefined');
  /** Per un account NON proprietario: elimina ciò che è del proprietario (Altrui.pulisci). */
  const pulisciAltrui = async (email: string): Promise<number> => { const e = email.toLowerCase(); if (!e || hashEmail(e) === HASH_PROPRIETARIO) return 0; await conAltrui(); return Altrui.pulisci(e); };
  return { primaDiUnire, finisci, dispositivo, scollegato, esci, conProteggi, conAltrui, pulisciAltrui, idDispositivo, accLocale, pulisciLocalStorage, svuotaAccount };
})();
