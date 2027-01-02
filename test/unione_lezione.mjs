// test/unione_lezione.mjs — N89 (31/12): storie a caso sull'unione delle lezioni (UnioneLz, codice vero di 03-modello.ts), con due o tre dispositivi e una copia centrale come Drive.
// Ogni dispositivo genera la sua versione della stessa pagina, o parte da una comune; poi risponde e sincronizza in ordine sparso. Alla fine: nessuna risposta persa, nessuna domanda scartata senza
// risposta, nessun doppione, nessuna risposta annullata che torna, ogni esito mandato alla scheda una volta sola («Fine» su più dispositivi, in rete), testo e domande proprie della stessa versione, copie uguali e ferme. Semi fissi: una storia rossa si ripete uguale. Uso: node test/unione_lezione.mjs [storie]
import { readFileSync } from 'node:fs'; import { join, dirname } from 'node:path'; import { fileURLToPath } from 'node:url'; import ts from 'typescript';
const SRC = join(dirname(fileURLToPath(import.meta.url)), '..', 'src'), m3 = readFileSync(join(SRC, '03-modello.ts'), 'utf8'), i = m3.indexOf('const UnioneLz = {');
const q = m3.indexOf('const StatQC = {');   // 02/01: l'unione confronta con StatQC.magro, codice vero anche quello
const UnioneLz = new Function(ts.transpile(m3.slice(q, m3.indexOf('\n};', q) + 3) + '\n' + m3.slice(i, m3.indexOf('\n};', i) + 3), { target: ts.ScriptTarget.ES2022 }) + '\nreturn UnioneLz;')();
const N = Number(process.argv[2]) || 400, cp = x => JSON.parse(JSON.stringify(x)); let rossi = 0;
const ok = (c, m) => { console.log((c ? '  ok  ' : ' FAIL ') + m); if (!c) rossi++; };
const caso = seme => () => { seme = (seme * 1664525 + 1013904223) >>> 0; return seme / 4294967296; };
function gen(k, en) { return { concetto: en ? 'Osmosis' : 'Osmosi', pagine: [6], livello: 'media', testo: (en ? 'Text ' : 'Testo ') + k + ' [p. 6].', altri: { breve: { testo: 'Breve ' + k } }, domande: [1, 2, 3].map(n => ({ q: k + ' ' + n + '?', opts: ['a', 'b'], giusta: 'a', esiti: [] })) }; }
function storia(seme, disp, comune) {
  const r = caso(seme), D = Array.from({ length: disp }, (_, d) => ({ id: 'lz', type: 'lezione', updatedAt: 1 + d, schermate: [gen(comune ? 'X' : 'ABC'[d], seme % 2)] })); let drive = null, t = 10; const date = new Set(), sola = new Map(), via = new Set(), reg = new Map(), fatti = new Map();
  // come Stato.unisci: a parità di data vince la stessa copia ovunque (StatQC.scelta); l'unione riparte con +1 solo se è diversa da ciò che è arrivato e non più nuova (StatQC.riparti)
  const canon = x => JSON.stringify(x, (_, y) => y && typeof y === 'object' && !Array.isArray(y) ? Object.fromEntries(Object.entries(y).sort(([a], [b]) => a < b ? -1 : 1)) : y), senza = x => canon({ ...x, updatedAt: 0 });
  const unisci = (mia, altra) => { const pari = mia.updatedAt === altra.updatedAt, nuovo = pari ? canon(altra) > canon(mia) : altra.updatedAt > mia.updatedAt, [v, a] = nuovo ? [altra, mia] : [mia, altra], u = cp(UnioneLz.unisci(cp(v), cp(a)) || v);
    return u.updatedAt > altra.updatedAt || JSON.stringify({ ...u, updatedAt: 0 }) === JSON.stringify({ ...altra, updatedAt: 0 }) ? u : { ...u, updatedAt: altra.updatedAt + 1 }; };
  const sync = d => { if (drive) D[d] = unisci(D[d], drive); const era = drive && drive.updatedAt; drive = cp(D[d]); return era !== drive.updatedAt; };   // la data: come nell'app, una riscrittura che cambia solo l'ordine delle chiavi conta
  // «Fine» (Lezioni.consegna): manda alla scheda gli esiti oltre `inviati`. Qui con la rete: sincronizza prima e dopo
  const fine = d => { sync(d); for (const q of D[d].schermate[0].domande) { const k = (q.esiti || []).slice(q.inviati || 0).length; if (k) reg.set(q.q, (reg.get(q.q) || 0) + k); q.inviati = (q.esiti || []).length; } D[d].updatedAt = ++t; sync(d); };
  const passi = 4 + Math.floor(r() * 12);
  for (let p = 0; p < passi; p++) { const d = Math.floor(r() * disp); const z = r(); if (z < .4) { sync(d); continue; } if (z < .5) { fine(d); continue; }
    const l = D[d].schermate[0].domande, q = l[Math.floor(r() * l.length)]; q.esiti = [...(q.esiti || []), r() < .5 ? 1 : 0]; D[d].updatedAt = ++t; date.add(q.q); fatti.set(q.q, (fatti.get(q.q) || 0) + 1); sola.set(q.q, (sola.get(q.q) ?? d) === d ? d : -1);
    // annullata subito, come da «Ripresi»: a volte dopo che è già partita per gli altri dispositivi
    if (r() < .2 && q.esiti.length === 1 && !q.inviati && sola.get(q.q) === d) { if (r() < .5) sync(d); const y = D[d].schermate[0].domande.find(x => x.q === q.q); if (!y) continue; y.esiti = []; y.annulli = (y.annulli || 0) + 1; D[d].updatedAt = ++t; via.add(q.q); fatti.set(q.q, 0); date.delete(q.q); } }
  for (let g = 0; g < 4; g++) for (let d = 0; d < disp; d++) sync(d);
  for (let d = 0; d < disp; d++) fine(d);
  for (let g = 0; g < 4; g++) for (let d = 0; d < disp; d++) sync(d);
  let mosse = 0; for (let d = 0; d < disp; d++) mosse += sync(d) ? 1 : 0;
  const s = D[0].schermate[0], di = x => x.split(' ')[0], k = s.testo.split(' ')[1], l = s.domande;
  return { perse: [...date].filter(q => !via.has(q) && !l.some(d => d.q === q && d.esiti.length)).length, estranee: l.filter(d => di(d.q) !== k && !(d.esiti || []).length && !d.annulli).length, doppie: l.length - new Set(l.map(d => d.q)).size, proprie: l.filter(d => di(d.q) === k).length !== 3,
    misti: s.altri.breve.testo !== 'Breve ' + k, tornate: [...via].filter(q => !date.has(q) && sola.get(q) >= 0 && l.some(d => d.q === q && (d.esiti || []).length)).length,
    due: [...reg].filter(([q, n]) => sola.get(q) >= 0 && !via.has(q) && n > fatti.get(q)).length, maiInviate: [...date].filter(q => sola.get(q) >= 0 && (reg.get(q) || 0) < fatti.get(q)).length, diversi: D.some(x => senza(x) !== senza(D[0])), mosse };
}
for (const [nome, disp, comune] of [['due versioni, due dispositivi', 2, false], ['tre versioni, tre dispositivi', 3, false], ['versione comune, tre dispositivi', 3, true]]) {
  const T = { perse: 0, estranee: 0, doppie: 0, proprie: 0, misti: 0, tornate: 0, due: 0, maiInviate: 0, diversi: 0, mosse: 0 }; let prima = 0;
  for (let n = 1; n <= N; n++) { const x = storia(n * 7919, disp, comune); for (const c in T) if (x[c]) { T[c]++; prima ||= n; } }
  ok(Object.values(T).every(x => !x), nome + ', ' + N + ' storie: 0 risposte perse, 0 estranee, 0 doppie, 0 annullate che tornano, ogni esito alla scheda una volta, copie intere, uguali e ferme ' + (prima ? JSON.stringify(T) + ' dalla storia ' + prima : ''));
}
console.log(rossi ? '\nERRORI: ' + rossi : '\nTUTTO OK'); process.exit(rossi ? 1 : 0);
