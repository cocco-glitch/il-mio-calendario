// 07-archivioquiz.ts — U-030 (R8, decisione D5 «(c) subito, (a) obiettivo»): una sola porta per leggere le domande dei quiz.
// Gli archivi restano quelli di prima (quiz creati in app 'qcreato', pacchetti 'bancaimc', domande aggiunte 'modq', banca
// pubblicata, coda di generazione): chi legge domande passa da qui invece di conoscerli uno per uno. La parte sincrona (archivi
// sul dispositivo) sta in app.js; la ricerca, con la banca pubblicata e la coda, nel chunk archivio-quiz.js (07-archivioquizcerca.ts).
// D5 passo (a) (13/12, scelte dell'utente, docs/architettura/d5-archivio-unico.md): ogni domanda di un quiz creato in app è un
// record 'qdom' con quiz, pianoId, uid e bloomLevel. Il contenitore 'qcreato' tiene titolo, fonti, misure e ripresa e, per una
// versione, anche le liste (doppia scrittura: tornare al codice vecchio non perde nulla, un dispositivo non aggiornato vede le
// domande nuove). `firmaQD` = impronta delle liste scritte insieme ai record: se non torna, le liste le ha cambiate un'app vecchia
// (o un salvataggio senza il chunk) e valgono loro finché la migrazione non le riporta nei record. Qui la lettura; la scrittura
// per differenze e la migrazione stanno nel chunk archivio-quiz.js (07-archivioquizscrivi.ts), per il peso di app.js.

type OrigineQ = 'miei' | 'importato' | 'aggiunta' | 'banca' | 'coda' | 'errore' | 'proposta';   // le ultime due solo in Cerca (I2)
interface VoceQ { d: DomB; origine: OrigineQ; sk: string; titolo: string; daRivedere?: boolean; lavoro?: string; }
type DaRivedereQ = { domanda: DomB; motivo: string; tentativi?: number };
interface QDom extends Rec { type: 'qdom'; quiz: string; d: DomB; stato: 'pronta' | 'da_rivedere'; ordine: number; pianoId?: string; uid?: string;
  bloomLevel: BloomN; bloomStimato?: true; motivo?: string; tentativi?: number; }

const ArchivioQuiz = (() => {
  // indice per quiz, ricostruito solo quando cambiano i dati (come Stato.tutti): senza, Quiz da rifare farebbe statq × domande confronti
  let verI = -1, perQuiz = new Map<string, QDom[]>();
  function indice(): Map<string, QDom[]> {
    if (verI !== Stato.ver) {
      perQuiz = new Map();
      for (const x of Stato.tutti<QDom>('qdom')) if (x.d && x.d.id) { const l = perQuiz.get(x.quiz); if (l) l.push(x); else perQuiz.set(x.quiz, [x]); }
      perQuiz.forEach(l => l.sort((a, b) => a.ordine - b.ordine || (a.id < b.id ? -1 : 1)));   // N78: aggiunte insieme da due dispositivi hanno lo stesso ordine: vale l'id, uguale per tutti
      verI = Stato.ver;
    }
    return perQuiz;
  }
  const firmaDi = (dom: DomB[], riv: DaRivedereQ[]) => impronta(JSON.stringify([dom, riv]));
  const firme = new WeakMap<QCreato, [number, string]>();
  /** Le liste del contenitore sono quelle scritte insieme ai record? (una impronta per versione del record) */
  function coerente(r: QCreato): boolean {
    let f = firme.get(r); if (!f || f[0] !== r.updatedAt) firme.set(r, f = [r.updatedAt, firmaDi(r.domande || [], r.daRivedere || [])]);
    return f[1] === r.firmaQD;
  }
  const dalleVoci = (r: QCreato, l: QDom[]): QCreato => ({ ...r, domande: l.filter(x => x.stato === 'pronta').map(x => x.d),
    daRivedere: l.filter(x => x.stato !== 'pronta').map(x => ({ domanda: x.d, motivo: x.motivo!, tentativi: x.tentativi })) });
  /** Il quiz con le domande dai record; le liste del contenitore se non è migrato o se non sono coerenti. Una copia per
   *  versione dei dati: Quiz da rifare (card di Oggi) chiede la stessa scheda una volta per ogni domanda dovuta. */
  const pieni = new WeakMap<QCreato, [number, QCreato]>();
  const riempi = (r: QCreato): QCreato => {
    let p = pieni.get(r);
    if (!p || p[0] !== Stato.ver) { const l = indice().get(r.id); pieni.set(r, p = [Stato.ver, l && coerente(r) ? dalleVoci(r, l) : r]); }
    return p[1];
  };
  const qcreato = (sk: string) => { const r = /^qc-/.test(sk) ? Stato.prendi<QCreato>(sk) : null; return r && r.type === 'qcreato' ? riempi(r) : null; };
  const quizTutti = () => Stato.tutti<QCreato>('qcreato').map(riempi);
  /** U-031: l'uid dell'unità del piano sta nel campo o, nei quiz di prima, nel terzo pezzo di «COD~pid~uid~L…». Un solo punto (U-082). */
  const uidDi = (r: QCreato): string | undefined => r.uid || (r.voceId || '').split('~')[2] || undefined;

  const pronto = (): Promise<void> => caricaChunk('archivio-quiz.js', () => typeof ArchivioScrivi !== 'undefined').catch(e => console.warn('ArchivioQuiz: scrittura per record rimandata', e));
  /** Salva un quiz creato in app. Con il chunk: contenitore e soli record cambiati, in una transazione. Senza (non ancora
   *  arrivato): il contenitore come prima del D5, con le liste che valgono finché la migrazione non le porta nei record. */
  function salvaQuiz(r: QCreato): Promise<void> {
    if (typeof ArchivioScrivi !== 'undefined') return ArchivioScrivi.salva(r);
    delete r.firmaQD; return Stato.salva(r);
  }
  /** In MIGRAZIONI (dopo il primo sync riuscito, poi a ogni sync) e dopo «Elimina quiz»: carica il chunk solo se c'è lavoro.
   *  Lavoro = liste non coerenti, record mancanti, record uniti da più dispositivi (liste da riallineare), domande di quiz eliminati. */
  const visto = new Map<string, string>();
  function migra(): Promise<unknown> {
    const ids = Stato.tutti<QCreato>('qcreato').filter(r => {
      if (!coerente(r)) return true;
      const l = indice().get(r.id); if (!l) return !!((r.domande || []).length || (r.daRivedere || []).length);
      let m = 0; for (const x of l) if (x.updatedAt > m) m = x.updatedAt;
      const k = r.updatedAt + '|' + l.length + '|' + m; if (visto.get(r.id) === k) return false;
      const q = dalleVoci(r, l), diverso = firmaDi(q.domande, q.daRivedere!) !== r.firmaQD; if (!diverso) visto.set(r.id, k); return diverso;
    }).map(r => r.id);
    const orfane = Array.from(indice()).filter(([id]) => Stato.esiste(id) && !Stato.prendi(id)).flatMap(([, l]) => l.map(x => x.id));
    return ids.length || orfane.length ? pronto().then(() => typeof ArchivioScrivi !== 'undefined' && ArchivioScrivi.migra(ids, orfane)) : Promise.resolve();
  }

  /** Domande di un archivio sul dispositivo: quiz creato in app, o pacchetto importato con le modifiche dell'utente.
   *  null = la scheda non è in un archivio locale (banca pubblicata o quiz su Drive: si leggono con Banca.scheda). */
  function scheda(sk: string): DomB[] | null {
    const qc = qcreato(sk); if (qc) return qc.domande || [];
    const imc = Dominio.domandeDi(sk); return imc ? Banca.applica(imc.map(d => ({ ...d })), sk) : null;
  }
  /** Tutte le domande sul dispositivo, con l'origine. `daRivedere`: anche quelle sospese dei quiz creati in app. */
  function locali(daRivedere = false): VoceQ[] {
    const out: VoceQ[] = [];
    for (const r of quizTutti()) {
      for (const d of r.domande || []) if (d && d.id) out.push({ d, origine: 'miei', sk: r.id, titolo: r.titolo });
      if (daRivedere) for (const x of r.daRivedere || []) if (x && x.domanda) out.push({ d: x.domanda, origine: 'miei', sk: r.id, titolo: r.titolo, daRivedere: true });
    }
    for (const b of Stato.tutti<BancaImcRec>('bancaimc')) if (!b.deleted) for (const d of scheda(b.sk) || []) out.push({ d, origine: d.nuova ? 'aggiunta' : 'importato', sk: b.sk, titolo: trovaScheda(b.sk)?.s.titolo || b.sk });
    // domande aggiunte a mano alle schede della banca pubblicata (quelle dei pacchetti sono già sopra)
    for (const m of Stato.tutti<ModQ>('modq')) if (!m.deleted && m.nuova && !m.nascosta && m.campi && !Dominio.domandeDi(m.sk) && !qcreato(m.sk)?.domande.some(d => d.id === m.qid))
      out.push({ d: { ...(m.campi as DomB), id: m.qid, sk: m.sk, mod: true, nuova: true }, origine: 'aggiunta', sk: m.sk, titolo: trovaScheda(m.sk)?.s.titolo || (Stato.rec.get(m.sk) as QCreato | undefined)?.titolo || m.sk });
    return out;
  }
  return { scheda, locali, quiz: qcreato, quizTutti, uidDi, salvaQuiz, migra, pronto, interni: { indice, firmaDi } };
})();
