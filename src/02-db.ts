// ============================================================
// 02-db.ts — Salvataggio locale (local-first).
// Un solo "tavolo" di record: ogni record ha id (UUID), type, updatedAt,
// deleted (soft delete / tombstone). È lo stesso formato che la Fase 2
// sincronizza su Drive (merge per record, vince l'ultima modifica).
// Se IndexedDB non è disponibile si ripiega su localStorage, poi memoria.
// ============================================================

interface Rec {
  id: string;
  type: string;
  updatedAt: number;
  deleted?: boolean;
  [k: string]: any;
}

const DB = (() => {
  const NOME = 'il-mio-calendario';
  const CHIAVE_LS = 'imc-records';
  let idb: IDBDatabase | null = null;
  let modo: 'idb' | 'ls' | 'mem' = 'mem';
  let mem: Record<string, Rec> = {};

  function apriIdb(): Promise<IDBDatabase> {
    return new Promise((ok, ko) => {
      const rq = indexedDB.open(NOME, 1);
      rq.onupgradeneeded = () => { rq.result.createObjectStore('records', { keyPath: 'id' }); };
      rq.onsuccess = () => ok(rq.result);
      rq.onerror = () => ko(rq.error);
      rq.onblocked = () => ko(new Error('bloccato'));
    });
  }

  function scriviLs(): void {
    localStorage.setItem(CHIAVE_LS, JSON.stringify(Object.values(mem)));
  }

  return {
    get modo() { return modo; },

    /** Apre il database e restituisce tutti i record. */
    async apri(): Promise<Rec[]> {
      try {
        idb = await apriIdb();
        modo = 'idb';
        return await new Promise<Rec[]>((ok, ko) => {
          const rq = idb!.transaction('records').objectStore('records').getAll();
          rq.onsuccess = () => ok(rq.result as Rec[]);
          rq.onerror = () => ko(rq.error);
        });
      } catch (e) {
        Registro.errore('archivio', e, 'avviso', ['IndexedDB non disponibile: ripiego su localStorage']);   // accorgimento 6
        try {
          const txt = localStorage.getItem(CHIAVE_LS);
          modo = 'ls';
          const arr: Rec[] = txt ? JSON.parse(txt) : [];
          for (const r of arr) mem[r.id] = r;
          return arr;
        } catch (e2) { Registro.errore('archivio', e2, 'errore', ['anche localStorage illeggibile: dati solo in memoria']); modo = 'mem'; return []; }
      }
    },

    /** Salva (inserisce o sovrascrive) uno o più record. */
    salva(recs: Rec[]): Promise<void> {
      if (modo === 'idb' && idb) {
        return new Promise((ok, rifiuta) => {
          // accorgimento 6: il guasto va nel registro una volta sola (dopo onerror IndexedDB chiama anche onabort)
          let detto = false;
          const ko = (e: unknown) => { if (!detto) { detto = true; Registro.errore('salvataggio', e, 'errore', [recs.length + ' record']); } rifiuta(e); };
          const tx = idb!.transaction('records', 'readwrite');
          const st = tx.objectStore('records');
          try { for (const r of recs) st.put(r); } catch (e) { ko(e); try { tx.abort(); } catch (_) { /* già chiusa */ } return; }   // dato non clonabile: niente scrittura a metà
          tx.oncomplete = () => ok();
          tx.onerror = () => ko(tx.error);
          tx.onabort = () => ko(tx.error || new Error('scrittura annullata (spazio esaurito?)'));   // v0.56.2: mai una promessa appesa
        });
      }
      for (const r of recs) mem[r.id] = r;
      if (modo === 'ls') { try { scriviLs(); } catch (e) { Registro.errore('salvataggio', e, 'errore', ['archivio locale (localStorage) non salvato']); return Promise.reject(e); } }
      return Promise.resolve();
    },

    /** v0.17: rimuove definitivamente dei record (solo per lapidi vecchie senza valore). */
    rimuovi(ids: string[]): Promise<void> {
      if (!ids.length) return Promise.resolve();
      if (modo === 'idb' && idb) {
        return new Promise((ok, ko) => {
          const tx = idb!.transaction('records', 'readwrite'), st = tx.objectStore('records');
          for (const id of ids) st.delete(id);
          tx.oncomplete = () => ok(); tx.onerror = () => ko(tx.error); tx.onabort = () => ko(tx.error || new Error('rimozione annullata'));
        });
      }
      for (const id of ids) delete mem[id];
      if (modo === 'ls') scriviLs();
      return Promise.resolve();
    },
  };
})();
