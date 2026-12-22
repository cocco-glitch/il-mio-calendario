// 07-progressi.ts — Punti deboli (v0.12, F6 ridotta). In Studio → Statistiche. Chunk progressi.js (09/12, peso di app.js).
//
// 1) Per tipo di domanda (Sbarramento, Applicativo, Trabocchetto, Problema, Completamento…), per materia,
//    sommando i risultati letti in automatico dai quiz (Progresso.deboli) e dalle simulazioni.
// 19/12 (Fase 1 punto 7): tolta «Sotto-step più deboli», doppione dei chip «ricordo N%» degli argomenti e di «ricordi oggi» per materia.

/** La materia di un quiz: codice della scheda, se no (quiz creati) la voce del piano o la materia scritta nel quiz. */
const materiaQuiz = (sk: string): string => { const q = Stato.prendi<QCreato>(sk); return materiaDi(sk) || q && (materiaDi(q.voceId || '') || q.materia) || '?'; };
function puntiDeboli(): { gruppi: { chiave: string; nome: string; colore: string; righe: { tipo: string; ok: number; tot: number }[] }[]; quiz: number } {
  const acc: Record<string, Record<string, [number, number]>> = {};
  let quiz = 0;
  const somma = (g: string, l: [string, number, number][]) => {
    acc[g] = acc[g] || {};
    for (const [tipo, ok, tot] of l) { if (!tipo || !tot) continue; const r = acc[g][tipo] || (acc[g][tipo] = [0, 0]); r[0] += ok; r[1] += tot; }
  };
  // U-027 C2: quiz creati («qc-…») nella materia della voce del piano o in quella scritta nel quiz, non in «?»
  for (const p of Stato.tutti<Progresso>('progresso')) if (p.deboli && p.deboli.length) { quiz++; somma(materiaQuiz(p.id.slice(5)), p.deboli); }
  for (const s of Stato.tutti<Simulazione>('simulazione')) if (s.deboli && s.deboli.length) { quiz++; somma('SIM', s.deboli); }
  const gruppi = Object.keys(acc).sort((a, b) => a === 'SIM' ? 1 : b === 'SIM' ? -1 : a.localeCompare(b)).map(g => ({
    chiave: g, nome: g === 'SIM' ? 'Simulazioni' : nomeMateria(g), colore: g === 'SIM' ? 'var(--accento)' : coloreMateria(g),
    righe: Object.entries(acc[g]).map(([tipo, [ok, tot]]) => ({ tipo, ok, tot })).sort((a, b) => a.ok / a.tot - b.ok / b.tot),
  }));
  return { gruppi, quiz };
}

function sezionePuntiDeboli(): HTMLElement {
  const { gruppi, quiz } = puntiDeboli();
  const riga = (r: { tipo: string; ok: number; tot: number }, primo: boolean, colore: string) => {
    const pc = Math.round(r.ok * 100 / r.tot);
    return h('div.debole-riga', null,
      h('span.debole-tipo', null, r.tipo, primo && pc < 85 ? h('span.debole-tag', null, 'più debole') : null),
      h('span.debole-barra', null, h('span', { style: { width: pc + '%', background: pc < 70 ? coloreRicordo(0.6) : pc < 85 ? coloreRicordo(0.8) : colore } })),
      h('span.debole-n', null, pc + '%', h('small', null, ' ' + r.ok + '/' + r.tot)));
  };
  return h('section.card', null, h('h2.card-titolo', null, 'Punti deboli per tipo di domanda'),
    quiz ? h('div.tenue.piccolo', null, 'Da ' + quiz + (quiz === 1 ? ' quiz letto' : ' quiz letti') + ' in automatico. Dove la percentuale è bassa, allenati su quel tipo: rileggi la «Correzione» e la «Spiegazione» delle domande sbagliate.')
      : h('div.tenue.piccolo', null, 'Si riempie da sola man mano che finisci i quiz dentro l\'app (i punteggi scritti a mano non contengono i tipi di domanda).'),
    gruppi.map(g => h('div.debole-gruppo', null, h('div.gruppo-titolo', { style: { color: g.colore } }, g.nome), g.righe.map((r, i) => riga(r, i === 0, g.colore)))));
}
