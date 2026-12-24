// 07-riparapdf.ts — 24/12/2026 (6g.1.aa, trovato da A): ripara i libri in cui un PDF del dispositivo, sostituito con «È una nuova versione», aveva ereditato la copia su Drive del vecchio
// (chunk fonti-drive.js, chiamato da CopiaPdf nel suo turno). Il file nuovo non era mai salito, e un altro dispositivo apriva il vecchio e lo teneva in cache con l'impronta del nuovo.
// Conta il contenuto, non l'etichetta: un secondo dispositivo poteva caricare il vecchio con l'impronta del nuovo. Drive dà lo SHA-256 di ogni file (sha256Checksum); dove manca si carica una copia in più.
// Su Drive non si cancella e non si sovrascrive niente: una copia in più va bene, una in meno no. Un errore di rete lascia tutto com'era: si riprova al giro dopo. Test: test/ripara_copie.py
const RiparaPdf = (() => {
  const visti = new Set<string>(), KP = 'imc-pdf-provato:', url = (p: PdfLibro) => location.origin + '/__pdf/' + encodeURIComponent(p.id + (p.versione ? '@' + p.versione : ''));
  /** I PDF da guardare su questo dispositivo: copia dubbia, oppure byte in cache mai controllati dopo una sostituzione. */
  const lista = () => Stato.tutti<LibroRec>('libro').filter(l => !l.deleted).flatMap(l => elencoDi(l.pdf).filter(p => delDispositivo(p.id) && elencoDi(p.precedenti).length && !visti.has(p.id!) && (copiaDubbia(p) || !localStorage.getItem(KP + p.id))).map(p => ({ l, p })));
  /** `cerca` e `carica` sono di CopiaPdf (la copia riconosciuta dall'impronta). */
  async function uno(l: LibroRec, p: PdfLibro, D: typeof Drive, cerca: (hash: string) => Promise<string>, carica: (dati: Blob, hash: string) => Promise<string>): Promise<void> {
    const mia = p.id!.slice(7), dubbia = copiaDubbia(p), c = await caches.open('imc-pdf'), dati = await (await c.match(url(p)))?.blob(), vera = dati ? await improntaPdf(dati.stream(), dati.size) : '';
    let sua: string | undefined, cestino = false, ok = !dubbia;
    if (dubbia) {
      // un file che non c'è più o non si può leggere non ha impronta; un altro errore (rete, accesso) ferma qui e si riprova
      const m = await D.api('files/' + p.drive, { query: { fields: 'appProperties,trashed,sha256Checksum' } }).catch((e: Error) => { if (/^[a-z ]+\(?40[34]\b/i.test(e.message)) return {}; throw e; }) as { appProperties?: { imcHash?: string }; trashed?: boolean; sha256Checksum?: string };
      sua = m.sha256Checksum || m.appProperties?.imcHash; cestino = !!m.trashed;
      const id = m.sha256Checksum === mia && !cestino ? p.drive! : await cerca(mia) || (dati && vera === mia ? await carica(dati, mia) : '');
      if (id) { ok = true; await segna(l.id, p, id, sua); }
    }
    // byte di un'altra versione sotto l'impronta nuova: se quella versione non sta su Drive tornano sotto la loro impronta (non si perde niente, «Esci» li conta), poi il nome del nuovo si libera
    if (dati && vera !== mia && (vera === sua && !cestino || await cerca(vera) || await PdfCache.conserva('locale-' + vera, dati, vera))) await c.delete(url(p));
    if (ok) localStorage.setItem(KP + p.id, '1'); else visti.add(p.id!);   // senza i byte giusti non si richiede a ogni sincronizzazione
  }
  /** Scrive la copia giusta; quella di prima va alla versione di cui è davvero (se non si sa, all'unica possibile). `nome` in ogni voce = riparato. */
  async function segna(lid: string, p: PdfLibro, id: string, sua?: string): Promise<void> {
    const l = Stato.prendi<LibroRec>(lid), q = l?.pdf.find(x => x.id === p.id); if (!l || !q || q.drive !== p.drive) return;   // cambiato intanto: al giro dopo
    const senza = elencoDi(q.precedenti).filter(v => delDispositivo(v.id) && !v.drive), sue = id === q.drive ? [] : sua ? senza.filter(v => v.id === 'locale-' + sua) : senza.length === 1 ? senza : [];
    const nuovo: PdfLibro = { ...q, drive: id, precedenti: elencoDi(q.precedenti).map(v => ({ ...v, nome: v.nome || q.nome, drive: v === sue[0] ? q.drive : v.drive === id ? undefined : v.drive })) };
    if (id !== q.drive) { delete nuovo.driveModificato; delete nuovo.byte; delete nuovo.figure; }   // erano della copia vecchia: testo e figure si rifanno
    await Stato.salva({ ...l, pdf: l.pdf.map(x => x === q ? nuovo : x) });
  }
  return { lista, uno };
})();
