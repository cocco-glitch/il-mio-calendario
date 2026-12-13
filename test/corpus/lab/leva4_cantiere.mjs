// test/corpus/lab/leva4_cantiere.mjs — 13/12/2026, leva 4 del laboratorio a 0 token (docs/scouting/2026-12-13-laboratorio-0token.md, piano punto 4).
// Il cantiere vero (CantiereQuiz.genera + FiltroQuiz.controlla, nella sandbox di banco_cantiere.mjs) sulle unità inglesi del banco (test/artifacts/lab/giudicate.jsonl).
//   estrai : unità divise in frasi come nel cervello (numera) → leva4-unita.jsonl; campione di 200 frasi del cantiere → leva4-campione.jsonl
//            (per libro, in ordine: frasi delle domande del cantiere, definizioni L2, elenchi, altre candidate L1; riempimento con seme fisso).
//   misura : legge leva4-tradotte.jsonl (le stesse frasi tradotte EN→IT da leva4.py) e rifà il cantiere sulle frasi italiane, a confronto con l'inglese:
//            domande per tipo, pronte al filtro locale, «parole inglesi» (oggi le traduce il revisore AI L7, a token), altri motivi → leva4-domande-it.jsonl.
// 0 token; dati locali (contengono testo dei libri, mai nel repo). Uso: node test/corpus/lab/leva4_cantiere.mjs estrai|misura
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { sandbox } from '../banco_cantiere.mjs';
const QUI = path.dirname(fileURLToPath(import.meta.url)), A = path.join(QUI, '..', '..', 'artifacts', 'lab'), sb = sandbox(), C = sb.CantiereQuiz;
const jl = f => fs.readFileSync(path.join(A, f), 'utf8').split('\n').filter(Boolean).map(JSON.parse);
const scrivi = (f, righe) => fs.writeFileSync(path.join(A, f), righe.map(r => JSON.stringify(r)).join('\n') + '\n');
const modo = process.argv[2];

/** Chiave della frase: il termine definito (L2) o la risposta della domanda del cantiere nata dalla frase. */
function chiave(s, item) {
  const d = C.definizione(s); if (d) return d.x;
  if (!item) return null;
  return item.t === 'fill' ? item.a[0] : item.tipo === 'T1' ? ((item.q.match(/^Che cos’è (.+)\?$/) || [])[1] || null) : item.o[0];
}
const ELENCO = /(?:,[^,]{2,40}){2,}\s(?:and|or)\s|\b(?:such as|including|for example|e\.g\.)\s/i;

if (modo === 'estrai') {
  const U = new Map();
  for (const r of jl('giudicate.jsonl')) if (r.lingua === 'en' && r.testo) U.set(r.libro + '|' + r.argomento, { libro: r.libro, argomento: r.argomento, testo: r.testo });
  const unita = [], camp = [];
  for (const u of U.values()) {
    const { frasi, pag } = sb.numera([{ testo: u.testo }]), items = C.genera(frasi, pag), perN = new Map(items.map(d => [d.n, d]));
    const id = unita.length; unita.push({ id, libro: u.libro, argomento: u.argomento, frasi, pag });
    frasi.forEach((s, n) => {
      if (!s) return;
      const it = perN.get(n), ruolo = it ? 'domanda-' + it.tipo : !C.candidata(s) ? null : C.definizione(s) ? 'definizione' : ELENCO.test(s) ? 'elenco' : 'candidata';
      if (ruolo) camp.push({ u: id, n, libro: u.libro, ruolo, en: s, chiave: chiave(s, it) });
    });
  }
  // 100 per libro: le frasi delle domande e le definizioni tutte (se ci stanno), poi elenchi e candidate con un mescolamento a seme fisso
  let seme = 20261213; const rnd = () => (seme = (seme * 1103515245 + 12345) % 2147483648) / 2147483648;
  const ORD = ['domanda-T1', 'domanda-T2', 'domanda-T3', 'domanda-T4', 'definizione', 'elenco', 'candidata'], scelte = [];
  for (const libro of ['farmacologia', 'fisica']) {
    let resto = 100;
    for (const ruolo of ORD) {
      const g = camp.filter(c => c.libro === libro && c.ruolo === ruolo).map(c => [rnd(), c]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
      const quota = ruolo === 'elenco' ? Math.min(g.length, Math.ceil(resto / 2)) : Math.min(g.length, resto);
      scelte.push(...g.slice(0, quota)); resto -= Math.min(g.length, quota);
    }
  }
  scrivi('leva4-unita.jsonl', unita); scrivi('leva4-campione.jsonl', scelte.map((c, i) => ({ id: 'f' + i, ...c })));
  const conta = {}; for (const c of scelte) conta[c.libro + ' ' + c.ruolo] = (conta[c.libro + ' ' + c.ruolo] || 0) + 1;
  console.log(`${unita.length} unità, ${unita.reduce((a, u) => a + u.frasi.filter(Boolean).length, 0)} frasi; campione ${scelte.length}:`, conta);
} else if (modo === 'misura') {
  const unita = jl('leva4-unita.jsonl'), it = new Map(jl('leva4-tradotte.jsonl').map(t => [t.u, t.frasi]));
  const tab = {}, uscita = [], riga = (k) => (tab[k] ||= { item: 0, T1: 0, T2: 0, T3: 0, T4: 0, pronte: 0, soloLingua: 0, altri: 0, motivi: {} });
  for (const u of unita) {
    const fr = it.get(u.id); if (!fr) throw new Error('traduzione mancante per l\'unità ' + u.id);
    for (const [lingua, frasi] of [['en', u.frasi], ['it', fr]]) {
      const st = riga(u.libro + ' ' + lingua), testo = frasi.filter(Boolean).join(' '), altre = [];
      for (const d of C.genera(frasi, u.pag)) {
        st.item++; st[d.tipo]++;
        const copia = JSON.parse(JSON.stringify(d)), p = sb.FiltroQuiz.controlla(copia, testo, altre);
        const lin = p.filter(x => /^parole inglesi/.test(x)), alt = p.filter(x => !/^parole inglesi/.test(x));
        if (!p.length) { st.pronte++; altre.push(copia.q); } else if (!alt.length) st.soloLingua++; else st.altri++;
        for (const x of alt) { const k = x.split(/[:(«]/)[0].trim(); st.motivi[k] = (st.motivi[k] || 0) + 1; }
        if (lingua === 'it') uscita.push({ u: u.id, libro: u.libro, n: d.n, tipo: d.tipo, en: u.frasi[d.n], it: frasi[d.n], domanda: copia, problemi: p });
      }
    }
  }
  console.log('libro lingua | domande (T1 T2 T3 T4) | pronte · solo «parole inglesi» · altri difetti | motivi');
  for (const [k, s] of Object.entries(tab)) console.log(`${k.padEnd(16)} | ${String(s.item).padStart(3)} (${s.T1} ${s.T2} ${s.T3} ${s.T4}) | ${s.pronte} · ${s.soloLingua} · ${s.altri} | ${JSON.stringify(s.motivi)}`);
  scrivi('leva4-domande-it.jsonl', uscita); fs.writeFileSync(path.join(A, 'leva4-cantiere.json'), JSON.stringify(tab, null, 1));
} else { console.error('uso: node test/corpus/lab/leva4_cantiere.mjs estrai|misura'); process.exit(2); }
