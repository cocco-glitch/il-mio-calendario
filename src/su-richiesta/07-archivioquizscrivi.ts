// 07-archivioquizscrivi.ts — D5 passo (a) (13/12, docs/architettura/d5-archivio-unico.md): scrittura per record delle domande dei
// quiz creati in app e migrazione, nel chunk archivio-quiz.js (la lettura sta in app.js, 07-archivioquiz.ts).
// Una scrittura = contenitore con le liste (doppia scrittura per una versione) + soli record cambiati, in una transazione; le
// domande tolte diventano lapidi e non rinascono. L'ordine di una domanda resta quello di prima finché la sequenza resta crescente:
// togliere, aggiungere o sostituire una domanda non riscrive le altre, così due dispositivi che toccano domande diverse dello
// stesso quiz non si cancellano le modifiche (prima vinceva il quiz intero più recente, 03-modello.ts:363).

const ArchivioScrivi = (() => {
  // pigri: il modulo si valuta anche senza app.js (test dei chunk), ArchivioQuiz serve solo quando si scrive
  const indice = () => ArchivioQuiz.interni.indice(), firmaDi = (d: DomB[], r: DaRivedereQ[]) => ArchivioQuiz.interni.firmaDi(d, r);
  /** Più scritture in una transazione; senza archivio persistente (`atomico` lì rifiuta) una per una, come Stato.salva. */
  const insieme = (fai: () => unknown[]): Promise<void> => DB.modo === 'mem' ? Promise.all(fai()).then(() => undefined) : Stato.atomico(() => { fai(); });
  /** Lapide leggera: id, tipo e quiz, senza la domanda (Stato.elimina terrebbe in dati.json ~1,1 KB per domanda tolta, per sempre).
   *  La domanda non si perde: la lapide del quiz (Stato.elimina) tiene le liste intere. */
  const lapide = (id: string, quiz: string) => Stato.salva({ id, type: 'qdom', updatedAt: 0, deleted: true, quiz } as Rec, true);

  function salva(r: QCreato): Promise<void> {
    const prima = new Map((indice().get(r.id) || []).map(x => [x.id, x] as [string, QDom])), visti = new Set<string>(), nuovi: QDom[] = [];
    const uid = r.uid || (r.voceId || '').split('~')[2] || undefined;   // U-031: l'uid dell'unità sta a volte solo in «COD~pid~uid~L…»
    const metti = (lista: DaRivedereQ[], stato: QDom['stato']) => {
      const v = lista.filter(x => x && x.domanda && x.domanda.id).map(x => {   // una voce senza domanda non ferma il salvataggio
        let id = 'qd-' + r.id + '~' + x.domanda.id;
        for (let k = 2; visti.has(id); k++) id = 'qd-' + r.id + '~' + x.domanda.id + '~' + k;   // stesso id due volte nello stesso quiz
        visti.add(id); const p = prima.get(id); return { x, id, p, o: p && p.stato === stato ? p.ordine : NaN };
      });
      let ult = -Infinity; for (const y of v) if (y.o > ult) ult = y.o; else y.o = NaN;   // si tengono gli ordini che restano crescenti
      for (let i = 0; i < v.length;) {   // gli altri tra i vicini tenuti
        if (!isNaN(v[i].o)) { i++; continue; }
        let j = i; while (j < v.length && isNaN(v[j].o)) j++;
        const a = i ? v[i - 1].o : NaN, b = j < v.length ? v[j].o : NaN, n = j - i + 1;
        for (let k = i; k < j; k++) v[k].o = isNaN(b) ? (isNaN(a) ? -1 : a) + k - i + 1 : isNaN(a) ? b - (j - k) : a + (b - a) * (k - i + 1) / n;
        i = j;
      }
      if (v.some((y, k) => k && y.o <= v[k - 1].o)) v.forEach((y, k) => { y.o = k; });   // spazio tra due ordini esaurito: si rinumera
      for (const { x, id, p, o } of v) {
        const d = x.domanda, b = Neuro.bloom(d), q: QDom = { id, type: 'qdom', updatedAt: 0, quiz: r.id, d, stato, ordine: o, bloomLevel: b,
          ...(b === Number(d.bloomLevel) ? {} : { bloomStimato: true as const }), ...(r.pianoId ? { pianoId: r.pianoId } : {}), ...(uid ? { uid } : {}),
          ...(stato === 'pronta' ? {} : { motivo: x.motivo, ...(x.tentativi != null ? { tentativi: x.tentativi } : {}) }) };
        if (!p || p.ordine !== o || p.stato !== stato || p.pianoId !== q.pianoId || p.uid !== q.uid || p.bloomLevel !== b || p.bloomStimato !== q.bloomStimato
          || p.motivo !== q.motivo || p.tentativi !== q.tentativi || JSON.stringify(p.d) !== JSON.stringify(d)) nuovi.push(q);
      }
    };
    const dom = r.domande || [], riv = r.daRivedere || [];
    metti(dom.map(domanda => ({ domanda, motivo: '' })), 'pronta'); metti(riv, 'da_rivedere');
    r.firmaQD = firmaDi(dom, riv);
    const via = Array.from(prima.keys()).filter(id => !visti.has(id));
    // come Stato.salva non rifiuta: una scrittura fallita resta in Stato da ritentare, con l'avviso «modifiche non salvate»
    return insieme(() => [Stato.salva(r), ...nuovi.map(q => Stato.salva(q, true)), ...via.map(id => lapide(id, r.id))]).catch(e => console.warn('ArchivioScrivi: scrittura da ritentare', e));
  }

  /** Liste non coerenti (quiz mai migrato, cambiato da un'app vecchia o salvato senza il chunk): valgono le liste, il contenitore
   *  è l'ultimo scritto. Liste coerenti ma diverse dai record (unione da più dispositivi): valgono i record, si riscrivono le liste. */
  function migra(ids: string[], orfane: string[]): Promise<unknown> {
    const p: Promise<unknown>[] = [];
    for (const id of ids) {
      const r = Stato.prendi<QCreato>(id); if (!r) continue;
      const q = ArchivioQuiz.quiz(id)!;   // ricontrollo: tra il cancello e l'arrivo del chunk il quiz può essersi già riallineato
      if (q !== r && firmaDi(q.domande, q.daRivedere || []) === r.firmaQD) continue;   // (riscriverlo cambierebbe updatedAt: «Il quiz è cambiato»)
      p.push(salva(q === r ? r : q));
    }
    if (orfane.length) p.push(insieme(() => orfane.map(id => lapide(id, (Stato.rec.get(id) as QDom | undefined)?.quiz || ''))));
    return Promise.all(p);
  }
  return { salva, migra };
})();
