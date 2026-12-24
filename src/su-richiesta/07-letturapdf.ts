// 07-letturapdf.ts — 24/12/2026 (N53, rilievo di D; chunk cartelle.js): che cosa si sta leggendo, scritto su disco PRIMA di aprire il PDF.
// Un PDF che fa chiudere l'app la faceva chiudere a ogni apertura della Biblioteca, perché la ripresa ripartiva da lui. Ora chi risulta ancora «in lettura» si salta,
// e si rilegge solo se lo chiede lo studente dalla scheda. IndexedDB e non localStorage: quello il browser lo scrive su disco dopo qualche secondo, e se l'app
// cadeva prima si perdeva anche l'elenco da riprendere. Resta su questo dispositivo: un altro può avere più memoria. Test: legami.py (L9).
type RegLettura = { /** PDF aggiunti e non ancora confrontati */ attesi: string[]; leggo: string; /** saltati */ fermi: string[] };
/** Perché il testo manca. */
type Manca = 'testo' | 'altrove' | 'fermo' | /** il piano non ha un libro */ 'libro' | /** ce l'ha, ma: saltato, o senza testo qui */ 'saltato' | 'muto';
const LetturaPdf = (() => {
  const ST = 'r', VIA = 'imc-lettura-via'; let mem: RegLettura = { attesi: [], leggo: '', fermi: [] }, ora = '';
  let cache: (() => Promise<IDBDatabase | null>) | undefined;
  const db = () => (cache ||= idbCache<IDBDatabase | null>(() => new Promise(ok => { try {
    const r = indexedDB.open('imc-letture', 1); r.onupgradeneeded = () => { r.result.createObjectStore(ST); }; r.onsuccess = () => ok(r.result); r.onerror = r.onblocked = () => ok(null);
  } catch { ok(null); } }), ST))();
  /** Legge, cambia e scrive in una transazione sola; finisce quando è sul disco. Senza IndexedDB vale fino alla chiusura. */
  async function cambia(f: (r: RegLettura) => void): Promise<RegLettura> {
    const d = await db().catch(() => null); if (!d) { f(mem); return mem; }
    return new Promise(ok => { try {
      const t = d.transaction(ST, 'readwrite', { durability: 'strict' }), s = t.objectStore(ST), q = s.get(1);
      q.onsuccess = () => { mem = { ...mem, ...q.result as RegLettura | undefined }; f(mem); s.put(mem, 1); }; t.oncomplete = t.onabort = () => ok(mem);
    } catch { f(mem); ok(mem); } });
  }
  /** App chiusa o messa via mentre leggeva: non è colpa del PDF. Se invece cade, questi eventi non arrivano. */
  const via = (e?: Event) => { if (ora) try { if (document.hidden || e?.type === 'pagehide') localStorage.setItem(VIA, ora); else localStorage.removeItem(VIA); } catch { /* pieno */ } };
  /** Una alla volta (si chiama col turno di CopiaPdf): se un altro risulta ancora in lettura, l'app è caduta lì. null = saltato. */
  async function leggi<T>(id: string, f: () => Promise<T>): Promise<T | null> {
    const r = await cambia(x => { if (x.leggo && x.leggo !== localStorage.getItem(VIA) && !x.fermi.includes(x.leggo)) x.fermi.push(x.leggo); x.leggo = x.fermi.includes(id) ? '' : id; });
    if (!r.leggo) return null;
    document.addEventListener('visibilitychange', via); window.addEventListener('pagehide', via);   // già iscritto = nessun doppione
    ora = id; via(); try { return await f(); } finally { ora = ''; await cambia(x => { x.leggo = ''; }); }
  }
  /** Il testo di un libro se è già qui; con `apri` anche dal testo salvato su Drive e, con `pdf`, dal PDF del dispositivo. Un PDF di Drive non si scarica mai per questo. */
  async function testo(l: LibroRec, apri: boolean, pdf = apri): Promise<PaginaTestoIdx[] | Manca> {
    const out: PaginaTestoIdx[] = [];
    for (const f of inFila(l).pdf) {
      const id = f.id || '', qui = id.startsWith('locale-'), d = qui ? !copiaDubbia(f) && f.drive : id, m = f.driveModificato, k = 'bib:' + id, c = qui && await PdfCache.presente(id + '@' + f.versione);
      let no: Manca | '' = '', t: string[] | null | undefined | false | '' = await TestoPdf.daCache(k, 'eol') || d && m && await TestoPdf.daCache('drv:' + d + '@' + m, 'eol');
      if (!t && pdf && c) try { await caricaChunk('pdf-pezzi.js', () => typeof PdfPezzi !== 'undefined'); await caricaChunk('copia-pdf.js', () => typeof CopiaPdf !== 'undefined'); t = await leggi(id, async () => PdfPezzi.testo(await CopiaPdf.byte(f), k)); no = t ? '' : 'fermo'; } catch { t = null; }
      if (!t && apri && d && m) t = await caricaFontiDrive().then(() => FontiStudioDrive.salvato({ id: d, modificato: m })).catch(() => null);
      if (!t) return no || (d || c ? 'testo' : 'altrove');
      t.forEach((x, i) => out.push({ n: (f.segmentoDa || 1) + i, testo: x }));
    }
    return out.length ? out : 'testo';
  }
  return { cambia, testo };
})();
