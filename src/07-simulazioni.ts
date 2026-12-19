// 07-simulazioni.ts — Modalità simulazione d'esame (v0.11, tattica T14).
//
// 18/12/2026 (Fase 1, voce 145.3): la simulazione si fa solo nell'app (ComponiQuiz, domande locali, minuti a scelta).
// Le simulazioni da file HTML su Drive sono tolte; i record 'simulazione' già salvati restano nello storico.

interface Simulazione extends Rec {
  type: 'simulazione';
  data: string; ora: string; fileId: string; nome: string;
  pct?: number; giuste?: number | null; totale?: number | null;
  deboli?: [string, number, number][]; debole?: string | null;
  minuti: number;          // minuti effettivi
  limite: number;          // minuti concessi
}

const Simulazioni = (() => {
  const tutte = () => Stato.tutti<Simulazione>('simulazione').sort((a, b) => (a.data + a.ora) < (b.data + b.ora) ? 1 : -1);
  const minutiPredefiniti = () => (imp() as any).minutiSimulazione || 50;
  return { tutte, minutiPredefiniti };
})();

/** U-073 (R8): ingresso unico alla simulazione d'esame (Oggi, Studio › Esami, menu dell'esame). Si fa nell'app con le domande
 *  locali delle schede studiate, senza Google. 18/12 (Fase 1): tolte le simulazioni da file HTML su Drive (record vecchi conservati). */
function nuovaSimulazione(): void {
  void caricaMotoreStudio().then(() => ComponiQuiz.apri({ tipo: 'cumulativo', esame: true, n: 27, sim: true }))
    .catch(e => { console.warn('Simulazione', e); avviso('Simulazione non disponibile: serve la connessione la prima volta.'); });
}

/** U-026: la prossima simulazione del piano (entro 90 giorni), letta dal piano vero e non scritta fissa. */
function prossimaSim(): string {
  try {
    for (let i = 0; i < 90; i++) {
      const g = new Date(); g.setDate(g.getDate() + i);
      const x = Studio.vociDelGiorno(g).find(v => v.v.speciale && /^SIM/.test(v.v.k));
      if (x) return ' La prossima del piano: ' + x.v.t.replace(/^[^\p{L}\d]+/u, '') + ', ' + g.toLocaleDateString('it-IT', { weekday: 'long', day: '2-digit', month: '2-digit' }) + '.';
    }
  } catch (_) { /* senza piano */ }
  return '';
}

/** Riquadro in Studio → Esami: storico e pulsante. */
/** 19/12 (Studio a 3 viste): parte della card «Esami e simulazioni» di Progressi; le ultime 3, le altre nell'andamento. */
function sezioneSimulazioni(): HTMLElement {
  const s = Simulazioni.tutte();
  const storico = () => void caricaChunk('quiz-configura.js', () => typeof apriStoricoSimulazioni !== 'undefined').then(() => apriStoricoSimulazioni())
    .catch(e => { console.warn('Storico delle simulazioni', e); avviso('Storico delle simulazioni non disponibile.'); });
  return h('div.simulazioni', null,
    h('button.btn.sim-nuova', { onclick: () => nuovaSimulazione() }, icona('play', 16), 'Nuova simulazione (' + Simulazioni.minutiPredefiniti() + ' min)'),
    s.length ? s.slice(0, 3).map(x => h('div.widget-riga', null,
      h('span.nome', null, x.nome, h('div.tenue.piccolo', null, x.data.slice(8) + '/' + x.data.slice(5, 7) + ' · ' + x.minuti + '/' + x.limite + ' min' + (x.debole ? ' · debole: ' + x.debole : ''))),
      h('b', { style: { fontVariantNumeric: 'tabular-nums' } }, x.pct != null ? x.pct + '%' : '—'))) : h('div.tenue.piccolo', null, 'Nessuna simulazione ancora.' + prossimaSim()),
    s.length ? h('button.btn-testo', { onclick: storico }, s.length > 3 ? 'Andamento e tutte le ' + s.length + ' simulazioni' : 'Andamento e domande da rifare') : null);
}
