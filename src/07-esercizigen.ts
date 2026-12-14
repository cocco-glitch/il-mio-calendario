// ============================================================
// 07-esercizigen.ts — 14/12: facciata in app.js degli esercizi numerici generati (Q3).
// I 32 modelli e il generatore stanno nel chunk esercizi.js (su-richiesta/07-genesercizi.ts,
// ~10 KB gzip fuori da app.js). Qui solo ciò che serve prima di caricarlo: quali microstep hanno
// esercizi (voce «Esercizi nuovi» del tocco prolungato), l'apertura della serie e il titolo del quiz.
// CHIAVI = «materia:microstep» di ogni modello: test/generatori.py controlla che coincidano.
// ============================================================

const EserciziGen = (() => {
  const CHIAVI = new Set(('C:3.1.5 C:3.1.6 C:3.1.7 C:2.3.3 C:2.3.4 C:2.3.5 C:2.3.6 C:2.3.7 C:3.2.4 C:3.2.7 C:3.2.8 C:3.2.9 '
    + 'F:2.1.1 F:2.1.2 F:2.1.3 F:2.1.4 F:2.2.1 F:2.2.4 F:2.2.6 F:2.3.1 F:2.3.2 F:2.3.3 F:2.3.4 F:2.3.5 F:2.3.6 F:2.3.7 '
    + 'F:3.1.1 F:3.1.3 F:3.1.5 F:3.1.6 F:3.1.7 B:2.2.2 B:2.2.7 B:2.3.3 B:2.3.4 B:2.3.5 B:2.3.6').split(' '));
  const ha = (m: string, micro: string): boolean => CHIAVI.has(m + ':' + micro);
  const carica = (): Promise<void> => caricaChunk('esercizi.js', () => typeof Generatori !== 'undefined');
  /** Serie di esercizi nuovi del microstep nel quiz dell'app («Rifai tutto» = numeri nuovi). */
  function apri(pk: PkStep, m: string, micro: string, s: SchedaS): void {
    carica().then(() => QuizApp.apri(pk, m, micro, s, () => Generatori.serie(m, micro)),
      () => avviso('Esercizi non disponibili: il file non si è caricato. Riprova con la rete.'));
  }
  /** Titolo del quiz di esercizi nuovi (QuizApp, anche prima che esercizi.js sia caricato): la prima scheda del microstep. */
  function titoloMicro(pk: PkStep, m: string, micro: string): string {
    for (const ss of mat0(pk, m).sottostep) for (const mi of ss.microstep) if (mi.n === micro && mi.schede[0]) return mi.schede[0].titolo;
    return '';
  }
  return { ha, carica, apri, titoloMicro, chiavi: () => [...CHIAVI] };
})();
