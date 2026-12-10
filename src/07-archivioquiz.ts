// 07-archivioquiz.ts — U-030 (R8, decisione D5 «(c) subito, (a) obiettivo»): una sola porta per leggere le domande dei quiz.
// Gli archivi restano quelli di prima (quiz creati in app 'qcreato', pacchetti 'bancaimc', domande aggiunte 'modq', banca
// pubblicata, coda di generazione): chi legge domande passa da qui invece di conoscerli uno per uno. La parte sincrona (archivi
// sul dispositivo) sta in app.js; la ricerca, con la banca pubblicata e la coda, nel chunk archivio-quiz.js (07-archivioquizcerca.ts).

type OrigineQ = 'miei' | 'importato' | 'aggiunta' | 'banca' | 'coda' | 'errore' | 'proposta';   // le ultime due solo in Cerca (I2)
interface VoceQ { d: DomB; origine: OrigineQ; sk: string; titolo: string; daRivedere?: boolean; lavoro?: string; }

const ArchivioQuiz = (() => {
  const qcreato = (sk: string) => { const r = /^qc-/.test(sk) ? Stato.prendi<QCreato>(sk) : null; return r && !r.deleted && r.type === 'qcreato' ? r : null; };
  /** Domande di un archivio sul dispositivo: quiz creato in app, o pacchetto importato con le modifiche dell'utente.
   *  null = la scheda non è in un archivio locale (banca pubblicata o quiz su Drive: si leggono con Banca.scheda). */
  function scheda(sk: string): DomB[] | null {
    const qc = qcreato(sk); if (qc) return qc.domande || [];
    const imc = Dominio.domandeDi(sk); return imc ? Banca.applica(imc.map(d => ({ ...d })), sk) : null;
  }
  /** Una domanda di un archivio locale, o null. */
  const domanda = (sk: string, id: string): DomB | null => (scheda(sk) || []).find(d => d.id === id) || null;
  /** Tutte le domande sul dispositivo, con l'origine. `daRivedere`: anche quelle sospese dei quiz creati in app. */
  function locali(daRivedere = false): VoceQ[] {
    const out: VoceQ[] = [];
    for (const r of Stato.tutti<QCreato>('qcreato')) if (!r.deleted) {
      for (const d of r.domande || []) if (d && d.id) out.push({ d, origine: 'miei', sk: r.id, titolo: r.titolo });
      if (daRivedere) for (const x of r.daRivedere || []) if (x && x.domanda) out.push({ d: x.domanda, origine: 'miei', sk: r.id, titolo: r.titolo, daRivedere: true });
    }
    for (const b of Stato.tutti<BancaImcRec>('bancaimc')) if (!b.deleted) for (const d of scheda(b.sk) || []) out.push({ d, origine: d.nuova ? 'aggiunta' : 'importato', sk: b.sk, titolo: trovaScheda(b.sk)?.s.titolo || b.sk });
    // domande aggiunte a mano alle schede della banca pubblicata (quelle dei pacchetti sono già sopra)
    for (const m of Stato.tutti<ModQ>('modq')) if (!m.deleted && m.nuova && !m.nascosta && m.campi && !Dominio.domandeDi(m.sk))
      out.push({ d: { ...(m.campi as DomB), id: m.qid, sk: m.sk, mod: true, nuova: true }, origine: 'aggiunta', sk: m.sk, titolo: trovaScheda(m.sk)?.s.titolo || m.sk });
    return out;
  }
  return { scheda, domanda, locali };
})();
