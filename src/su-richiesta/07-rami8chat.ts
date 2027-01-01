// 07-rami8chat.ts — N59 (26/12/2026, sì dell'utente): le ultime 30 chat con Wind, solo su questo dispositivo. Chunk wind-rami.js.
// Un archivio a parte ('imc-chat'), non record: così non entrano in Drive, nella sincronizzazione né nel backup, e non tolgono posto alla copia d'emergenza (localStorage).
// Lo svuota Privacy con gli altri archivi («Esci e cancella», «Cancella i dati», cambio di account); a memoria piena lo toglie segnalaPiena: prima vengono le modifiche.
interface MessaggioW { role: 'user' | 'assistant'; content: string }
/** `chi` = impronta dell'account ('' = nessuno); `e` = l'epoca dei dati (DB.epoca, R44) quando la finestra è nata: una rimasta indietro scrive un valore vecchio, e quella chat non si mostra più. */
interface ChatW { id: string; chi: string; e: number; quando: number; t: string; m: MessaggioW[] }
/** La chat aperta: `quando` e `fin` = com'era all'ultimo salvataggio (data, numero di messaggi). */
interface ChatOra { id: string; quando: number; fin: number; m: MessaggioW[]; /** di chi era quando è cominciata */ di?: string | null }
const ChatWind = (() => {
  const NOME = 'imc-chat', QUANTE = 30, MESSAGGI = 40, PER_CHAT = 16000, TUTTE = 200000, CONTESTO = 6000;
  const segno = () => typeof DB === 'undefined' ? 0 : DB.segno()?.t || 0, nata = segno(), ep = typeof DB === 'undefined' ? 0 : DB.epoca;   // si legge al caricamento, mai dopo: una finestra ferma mentre un'altra cancella deve tenere il valore vecchio (chat_wind W5). La guardia serve ai test che caricano il pezzo da solo
  /** null = adesso non si può dire di chi sono: chi è uscito senza cancellare le ritrova quando rientra. */
  const chi = (): string | null => { const a = Privacy.accLocale(); return !a ? '' : (Drive.stato.email || '').toLowerCase() === a ? hashEmail(a) : null; };
  /** Dentro Claude non è dimostrato che i dati restino da un'apertura all'altra: lì niente chat salvate. */
  const attiva = (): boolean => !IN_ARTEFATTO && typeof indexedDB !== 'undefined' && chi() !== null && segno() === nata && (!!chi() || Drive.altrove() === false);   // R73: «di nessuno» solo se è vero. Se di là si è usciti e qui c'è ancora UNO, una chat senza firma la vedeva chi entrava dopo
  /** L'epoca riletta dal disco: chi cancella la cambia prima di svuotare (R44). Appena sbloccata, una finestra vede ancora il localStorage di prima, e scriveva la chat dopo «Esci e cancella». Se non si legge non si scrive. */
  const indietro = async (): Promise<boolean> => typeof DB !== 'undefined' && DB.modo === 'idb' && await DB.uno().then(r => ((r as { n?: number } | undefined)?.n || 0) !== DB.epoca, () => true);
  /** `f` parte solo se i dati sono ancora quelli, e lo si chiede a transazione già aperta: chi cancella cambia prima l'epoca e poi svuota, e per svuotare aspetta questa. Chiesto prima, una finestra
   *  ferma fra la domanda e la scrittura lasciava la chat sul disco dopo «Esci e cancella» (9 su 10, 01/01; chat_wind W22). I `count` tengono viva la transazione mentre si legge l'altro archivio. */
  const ancora = (s: IDBObjectStore, f: () => void): void => { let via: boolean | undefined; void indietro().then(v => { via = v; }); const gira = (): void => { if (via === undefined) s.count().onsuccess = gira; else if (!via) f(); }; gira(); };
  /** Una transazione, con la connessione aperta e richiusa: se restasse aperta, chi cancella tutto dovrebbe aspettarla. */
  const tx = (f: (s: IDBObjectStore) => void): Promise<void> => new Promise((ok, ko) => {
    const rq = indexedDB.open(NOME, 1); rq.onupgradeneeded = () => { rq.result.createObjectStore('chat', { keyPath: 'id' }); }; rq.onerror = () => ko(rq.error);
    rq.onsuccess = () => { const d = rq.result, t = d.transaction('chat', 'readwrite'); d.onversionchange = () => d.close();
      t.oncomplete = () => { d.close(); ok(); }; t.onerror = t.onabort = () => { d.close(); ko(t.error); }; f(t.objectStore('chat')); };
  });
  /** '1' = qui c'erano chat; '2' = non ci sono più e nessuno le ha cancellate: le ha tolte segnalaPiena. Resta '2' finché la persona non lo legge. */
  const K = 'imc-wind-c', stato = () => localStorage.getItem(K), segna = (v: string) => { try { localStorage.setItem(K, v); } catch (_) { /* pieno: come senza segno */ } };
  /** Le chat di chi c'è adesso, dalla più nuova. Le altre sono rimaste indietro (un altro account, dati già cancellati): via. L'epoca è un orario che cresce: se la chat è più nuova
   *  indietro ci sono io, e non la tocco; mentre qualcuno cancella non si toglie niente, perché se rinuncia torna l'epoca di prima (W16). */
  const mie = (s: IDBObjectStore, f: (l: ChatW[]) => void): void => { const di = chi(), q = s.getAll(); if (di !== null) q.onsuccess = () => { const l: ChatW[] = [];
    for (const r of q.result as ChatW[]) if (r.e === ep && (!r.chi || r.chi === di)) l.push(r); else if (r.e <= ep && !DB.segno()?.corso) s.delete(r.id); if (q.result.length) { if (!l.length && stato() === '1') segna(''); } else if (stato() === '1') segna('2'); f(l.sort((a, b) => b.quando - a.quando)); }; };
  const lunga = (m: MessaggioW[]) => m.reduce((n, x) => n + x.content.length, 0);
  /** Gli ultimi messaggi entro un numero e una lunghezza; si comincia sempre da una domanda. */
  function ultimi(m: MessaggioW[], quanti: number, car: number): MessaggioW[] {
    let l = m.slice(-quanti).map(x => ({ role: x.role, content: x.content.slice(0, car / 2) })); while (l.length && (lunga(l) > car || l[0].role !== 'user')) l = l.slice(1); return l;
  }
  async function elenco(): Promise<ChatW[]> { let o: ChatW[] = []; if (attiva()) try { await tx(s => mie(s, l => { o = l; })); } catch (e) { Registro.errore('archivio', e); } return o; }
  /** false = non c'è posto (la conversazione continua lo stesso). Se un'altra finestra l'ha continuata diventa una chat nuova; se l'ha cancellata restano solo i messaggi scritti dopo, se l'ha tolta la memoria piena si risalva intera. */
  async function salva(c: ChatOra): Promise<boolean> {
    const di = chi(); if (!attiva() || c.di && c.di !== di || c.m.length <= c.fin || await indietro()) return true; const n = c.m.length;
    for (const quante of [QUANTE, 5, 1]) try {
      let r: ChatW | undefined;
      await tx(s => ancora(s, () => chi() === di && mie(s, l => {
        const v = l.find(x => x.id === c.id), altra = !!c.quando && v?.quando !== c.quando, m = ultimi(altra && !v && stato() !== '2' ? c.m.slice(c.fin) : c.m, MESSAGGI, PER_CHAT); if (!m.length) return;
        r = { id: altra || !c.id ? 'cw-' + uid() : c.id, chi: di || '', e: ep, quando: Date.now(), t: (!altra && v?.t || m[0].content).slice(0, 80), m };
        let tot = lunga(m); l.filter(x => x.id !== r!.id).forEach((x, i) => { if (i > quante - 2 || (tot += lunga(x.m)) > TUTTE) s.delete(x.id); }); s.put(r);
      })));
      if (r && stato() !== '2') segna('1'); if (r) Object.assign(c, { id: r.id, quando: r.quando, fin: n }); return true;
    } catch (e) { if (!memoriaPiena(e)) { Registro.errore('archivio', e); return false; } }
    return false;
  }
  /** Una chat, o tutte: solo le mie (`mie` guarda l'epoca). Una finestra appena sbloccata legge ancora il localStorage di prima, e con clear() toglieva le chat di chi era entrato di là. */
  const cancella = async (id?: string): Promise<void> => attiva() && !await indietro() ? tx(s => mie(s, l => { for (const x of l) if (!id || x.id === id) s.delete(x.id); const q = s.count(); q.onsuccess = () => segna(q.result ? '1' : ''); })) : undefined;
  return { attiva, chi, elenco, salva, cancella, /** le chat hanno ceduto il posto; `quante` = la persona l'ha letto, e adesso ne ha tante */ persa: (quante?: number): boolean => { if (quante != null) segna(quante ? '1' : ''); return stato() === '2'; }, contesto: (m: MessaggioW[]) => ultimi(m, 12, CONTESTO) };
})();
