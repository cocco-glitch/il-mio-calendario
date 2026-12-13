// test/corpus/lab/porting.mjs — 13/12/2026: il codice vero (FiltroQuiz.daTogliere + convergenti, nella sandbox dei test) sulle 445 domande giudicate,
// con lo stesso percorso del cervello (07-cervelloquiz.ts: daTogliere fino a 2 volte, poi la convergenza a quota sul lotto = libro × braccio).
// Confronta le opzioni tolte con il laboratorio Python (leva1c.py + levaD.py) e ristampa i numeri della scheda. 0 token; dati locali (test/artifacts/lab).
// Uso: node test/corpus/lab/porting.mjs [file con le opzioni tolte da Python, {id: [indici]}]
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { sandbox } from '../banco_cantiere.mjs';
const QUI = path.dirname(fileURLToPath(import.meta.url)), F = sandbox().FiltroQuiz;
const R = fs.readFileSync(path.join(QUI, '..', '..', 'artifacts', 'lab', 'giudicate.jsonl'), 'utf8').split('\n').filter(Boolean).map(JSON.parse)
  .filter(r => r.opzioni && r.indicata !== null && r.opzioni.length >= 4);
const arm = r => r.braccio === 'L' ? 'L' : 'AI', lotti = {}, stato = new Map();
for (const r of R) {
  const k = r.indicata, idx = [k, ...r.opzioni.map((_, i) => i).filter(i => i !== k)], o = idx.map(i => r.opzioni[i]), vivi = o.map((_, i) => i), via = [];
  const d = { t: 'mcq', q: r.domanda, o: o.slice() };
  for (let n = 0, j = 0; n < 2 && d.o.length > 3 && (j = F.daTogliere(d)); n++) { via.push(vivi[j]); vivi.splice(j, 1); d.o.splice(j, 1); }
  stato.set(r, { d, vivi, via, o }); (lotti[r.libro + '|' + arm(r)] ??= []).push(r);
}
for (const g of Object.values(lotti)) F.convergenti(g.map(r => stato.get(r).d.o)).forEach((j, i) => { const s = stato.get(g[i]); s.via.push(s.vivi[j]); s.vivi.splice(j, 1); s.d.o.splice(j, 1); });
const py = process.argv[2] ? JSON.parse(fs.readFileSync(process.argv[2], 'utf8')) : null; let uguali = 0, diversi = [];
if (py) for (const r of R) { const a = stato.get(r).via.slice().sort((x, y) => x - y).join(','), b = (py[r.id + r.serie] || []).join(','); if (a === b) uguali++; else diversi.push([r.id, a, b]); }
const centroCorretta = o => { const c = F.convergenza(o); return c.margine >= 0; };
let prima = 0, dopo = 0, attPrima = 0, attDopo = 0, toccate = 0, buone = 0;
for (const r of R) {
  const s = stato.get(r), c0 = F.convergenza(s.o), c1 = F.convergenza(s.d.o);
  prima += c0.margine >= 0; dopo += c1.margine >= 0; attPrima += c0.unico / s.o.length; attDopo += c1.unico / s.d.o.length;
  if (s.via.length) { toccate++; buone += r.giudizio.verdetto === 1; }
}
console.log(`Domande: ${R.length} · toccate ${toccate} (buone ${buone}) · corretta al centro: prima ${prima} (attese ${attPrima.toFixed(1)}), dopo ${dopo} (attese ${attDopo.toFixed(1)})`);
if (py) { console.log(`Uguali al laboratorio Python: ${uguali}/${R.length}`); for (const x of diversi.slice(0, 10)) console.log('  diverso', x.join(' · TS ').replace(' · TS ', ' · TS ') ); }
process.exit(py && diversi.length ? 1 : 0);
