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
  const KLOC = 'imc-accLocale', KDEV = 'imc-dispositivo', KVIA = 'imc-svuota';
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
  const TIENI = new Set([KDEV, 'imc-svuotato', 'imc-records', 'pref-mano', 'imc-quiz-modo']);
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
  /** Cancella anche i PDF dei libri in Cache Storage (sono file del Drive dell'account precedente). */
  async function pulisciCache(): Promise<void> {
    try { if (typeof caches !== 'undefined') await caches.delete('imc-pdf'); } catch (e) { console.warn('Privacy: cache PDF non cancellata', e); }
    try { if (typeof caches !== 'undefined') await caches.delete('imc-testo-pdf'); } catch (e) { console.warn('Privacy: cache del testo PDF non cancellata', e); }   // blocco 2 (TestoPdf.tutte)
  }
  /** Tutto ciò che appartiene all'account precedente, su questo dispositivo. `seSi`: ultimo controllo; `poi`: dopo si ricarica la pagina (Stato.svuotaLocale); false = non si è cancellato niente. */
  const svuotaAccount = (seSi?: () => boolean, poi = false): Promise<boolean> => solo(() => svuota(seSi, poi)).catch(e => { if (poi && localStorage.getItem(KVIA)) location.reload(); throw e; });   // errore a dati già cancellati: riaprendo si finisce (qui non si salva più niente)
  /** Una cancellazione alla volta fra tutte le finestre: la seconda si ricarica mentre la prima finisce, vedeva il segno e ricominciava da capo. Se il browser non ha i lucchetti si va avanti senza. */
  async function solo<T>(f: () => Promise<T>): Promise<T> {
    let mio = false; try { return await navigator.locks.request(KVIA, () => { mio = true; return f(); }) as T; } catch (e) { if (mio) throw e; return f(); }
  }
  async function svuota(seSi?: () => boolean, poi = false): Promise<boolean> {
    // 25/12: gli archivi sono cinque e l'app può chiudersi a metà: il segno KVIA, scritto dopo l'ultimo sì, dice che c'è da finire (finisci). Lo toglie l'ultimo passo, con accLocale: prima, l'account dopo trovava registrazioni e PDF
    const segna = () => { try { localStorage.setItem(KVIA, String(Date.now())); } catch (_) { /* pieno: come senza segno */ } return true; };
    if (!seSi) segna();
    try { if (!await Stato.svuotaLocale(seSi && (() => seSi() && segna()), poi)) return false; } catch (e) { localStorage.removeItem(KVIA); throw e; }
    await pulisciCache(); if (typeof Allegati !== 'undefined') await Allegati.svuota();
    // P0-A: la coda quiz è solo locale. Va eliminata al cambio account anche se il chunk
    // strumenti-quiz non è mai stato caricato in questa sessione.
    if (typeof CodaQuiz !== 'undefined') await CodaQuiz.svuotaTutto();
    else await new Promise<void>(ok => {
      try {
        // Non usare deleteDatabase: un'altra scheda aperta lo bloccherebbe lasciando i dati intatti.
        const rq = indexedDB.open('imc-coda-quiz');
        rq.onupgradeneeded = () => {
          if (!rq.result.objectStoreNames.contains('lavori')) rq.result.createObjectStore('lavori', { keyPath: ['account', 'id'] });
          if (!rq.result.objectStoreNames.contains('lease')) rq.result.createObjectStore('lease', { keyPath: 'account' });
        };
        rq.onsuccess = () => {
          const d = rq.result, tx = d.transaction(['lavori', 'lease'], 'readwrite');
          tx.objectStore('lavori').clear(); tx.objectStore('lease').clear();
          const fine = () => { d.close(); ok(); }; tx.oncomplete = fine; tx.onerror = fine; tx.onabort = fine;
        };
        rq.onerror = () => ok(); rq.onblocked = () => ok();
      } catch (_) { ok(); }
    });
    const da = await dbAudio();   // K-02: registrazioni audio dell'account precedente (clear, non deleteDatabase: vedi sopra)
    if (da) await new Promise<void>(ok => { try { const t = da.transaction(['reg', 'pezzi'], 'readwrite'); t.objectStore('reg').clear(); t.objectStore('pezzi').clear(); t.oncomplete = t.onerror = t.onabort = () => { da.close(); ok(); }; } catch (_) { ok(); } });
    pulisciLocalStorage(true); if (typeof Drive !== 'undefined' && Drive.dimenticaCartelle) Drive.dimenticaCartelle();
    return true;
  }
  /** All'avvio, prima di mostrare qualcosa: finisce una cancellazione interrotta. Se dopo il segno qualcuno ha scritto (una finestra con la versione di prima) non si cancella più niente.
   *  Poi si è fuori: Drive ha già in memoria l'account di prima, e la sincronia riporterebbe qui tutto (anche dopo «Esci e cancella» interrotto). */
  async function finisci(): Promise<void> {
    if (localStorage.getItem(KVIA)) await solo(async () => {
      const t = localStorage.getItem(KVIA); if (!t) return;   // l'ha finita l'altra finestra
      if (Stato.esportaTutto().some(r => (r.updatedAt || 0) > +t)) { localStorage.removeItem(KVIA); return; }
      try { await svuota(); Drive.logout(); } catch (_) { localStorage.setItem(KVIA, t); }   // l'ha già detto Stato.svuotaLocale: si riprova alla prossima apertura
    });
  }
  /** Chiamata appena si conosce l'account del login, PRIMA di unire i dati remoti. true = c'era un altro account e si è svuotato: chi chiama ricarica la pagina (25/12: timer, bozze e fogli di prima finivano nel Drive del nuovo). */
  async function primaDiUnire(email: string): Promise<boolean> {
    const e = email.toLowerCase(), prec = accLocale();
    let svuotato = false;
    if (prec && prec !== e) {
      await conProteggi(); document.body.inert = true;
      try {
        for (let i = 0; !svuotato; i++) {   // un no all'ultimo controllo: si riguarda, e `cambio` dice che cosa c'è
          if (Aggiornamento.aperto()) throw Error('Prima di cambiare account salva o chiudi quello che hai aperto.');
          await Proteggi.cambio(prec); if (i > 5) throw Error('I dati su questo dispositivo NON sono stati cancellati. Riprova.');   // ogni volta qualcosa cambia: non si gira per sempre
          svuotato = await svuotaAccount(() => !Drive.nonSpediti(prec) && !Proteggi.registra() && !Aggiornamento.aperto(), true);
        }
      } finally { document.body.inert = false; }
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
