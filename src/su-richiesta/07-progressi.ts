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
  for (const p of Stato.tutti<Progresso>('progresso')) if (p.deboli && p.deboli.length && !ImportaDrive.tolto(p.id.slice(5))) { quiz++; somma(materiaUnica(materiaQuiz(p.id.slice(5))), p.deboli); }
  for (const s of Stato.tutti<Simulazione>('simulazione')) if (s.deboli && s.deboli.length) { quiz++; somma('SIM', s.deboli); }
  const gruppi = Object.keys(acc).sort((a, b) => a === 'SIM' ? 1 : b === 'SIM' ? -1 : a.localeCompare(b)).map(g => ({
    chiave: g, nome: g === 'SIM' ? 'Simulazioni' : nomeMateria(g), colore: g === 'SIM' ? 'var(--accento)' : coloreMateria(g),
    righe: Object.entries(acc[g]).map(([tipo, [ok, tot]]) => ({ tipo, ok, tot })).sort((a, b) => a.ok / a.tot - b.ok / b.tot),
  }));
  return { gruppi, quiz };
}
/** D1 (scelta dell'utente, 22/12): debole solo se anche il limite superiore dell'intervallo di Wilson al 95% sta sotto l'85%, con almeno 8 risposte.
 *  Con pochi dati 8 giuste su 10 possono essere un caso (vero valore fino al 94%); 13 su 20 no (al massimo 82%). */
const MIN_RISPOSTE = 8, DEBOLE = .85, Z95 = 1.96;
const alMassimo = (k: number, n: number): number => { const p = k / n, z = Z95 * Z95 / n; return (p + z / 2 + Math.sqrt(p * (1 - p) * z + z * z / 4)) / (1 + z); };
const tipoDebole = (k: number, n: number): boolean => n >= MIN_RISPOSTE && alMassimo(k, n) < DEBOLE;
interface Debole { m: string; tipo: string; ok: number; tot: number; altri: [number, number] }
function tipiDeboli(): Debole[] {
  return puntiDeboli().gruppi.filter(g => g.chiave !== 'SIM').flatMap(g => g.righe.filter(r => tipoDebole(r.ok, r.tot)).map(r => {
    const a = g.righe.filter(x => x !== r); return { m: g.chiave, tipo: r.tipo, ok: r.ok, tot: r.tot, altri: [a.reduce((n, x) => n + x.ok, 0), a.reduce((n, x) => n + x.tot, 0)] as [number, number] }; }))
    .sort((a, b) => alMassimo(a.ok, a.tot) - alMassimo(b.ok, b.tot));
}

function sezionePuntiDeboli(): HTMLElement {
  const { gruppi, quiz } = puntiDeboli();
  const riga = (r: { tipo: string; ok: number; tot: number }, primo: boolean, colore: string) => {
    const pc = Math.round(r.ok * 100 / r.tot), tag = studioNuovo() ? tipoDebole(r.ok, r.tot) && 'debole' : primo && pc < 85 && 'più debole';   // D1 22/12: nella nuova sezione la stessa regola del «punto più debole»
    return h('div.debole-riga', null,
      h('span.debole-tipo', null, r.tipo, tag ? h('span.debole-tag', null, tag) : null),
      h('span.debole-barra', null, h('span', { style: { width: pc + '%', background: pc < 70 ? coloreRicordo(0.6) : pc < 85 ? coloreRicordo(0.8) : colore } })),
      h('span.debole-n', null, pc + '%', h('small', null, ' ' + r.ok + '/' + r.tot)));
  };
  return h('section.card', null, h('h2.card-titolo', null, 'Punti deboli per tipo di domanda'),
    quiz ? h('div.tenue.piccolo', null, 'Da ' + quiz + (quiz === 1 ? ' quiz letto' : ' quiz letti') + ' in automatico. Dove la percentuale è bassa, allenati su quel tipo: rileggi la «Correzione» e la «Spiegazione» delle domande sbagliate.')
      : h('div.tenue.piccolo', null, 'Si riempie da sola man mano che finisci i quiz dentro l\'app (i punteggi scritti a mano non contengono i tipi di domanda).'),
    gruppi.map(g => h('div.debole-gruppo', null, h('div.gruppo-titolo', { style: { color: g.colore } }, g.nome), g.righe.map((r, i) => riga(r, i === 0, g.colore)))));
}
