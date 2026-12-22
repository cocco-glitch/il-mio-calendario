// test/quizlivello.mjs — U-082 resto (13/12, scouting docs/scouting/2026-12-13-quiz-per-livello.md, scelte dell'utente):
// il foglio Quiz di una voce L1–L4 del piano propone 20 domande del quiz dell'unità: in testa la fascia del livello (L1 Bloom 1–2,
// L2 2–3, L3 3–4, L4 4 poi 3) fino al 70%, il resto da altri livelli, i più vicini prima, alternati (quiz misti, Agarwal 2019);
// se la fascia ne ha poche, il ripiego riempie. Dentro ogni gruppo: mai viste, sbagliate, giuste (la più vecchia prima).
// Più l'intervento 2: l'uid dell'unità di un quiz si legge in un modo solo (ArchivioQuiz.uidDi).
// Carica src/su-richiesta/07-quizpiano.ts transpilato al volo (mai dist/) con il vero Neuro.bloom di 07-neuro.ts.
// Uso: node test/quizlivello.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Quiz per livello N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(QUI, '..', 'src');
const leggi = f => fs.readFileSync(path.join(SRC, f), 'utf8').replace(/\r\n/g, '\n');
const ts = createRequire(import.meta.url)('typescript');
const js = s => ts.transpileModule(s, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText;

let ok = 0, ko = 0;
function t(nome, fn) {
  try { fn(); ok++; console.log('  ✓ ' + nome); }
  catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); }
}
function eq(a, b, m) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error((m || 'atteso') + ': ' + y + ', ottenuto ' + x); }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }

// il vero Neuro.bloom: livello scritto, altrimenti stimato da livello e tipo della domanda
const BLOOM = js(leggi('07-neuro.ts').match(/^ {2}function bloom\(d: any\): BloomN \{[\s\S]*?\n {2}\}/m)[0]);
const stat = new Map();
const sb = { Map, Set, WeakMap, Math, JSON, Number, String, Array, Object, console, Stato: { prendi: id => stat.get(id) || null } };
vm.createContext(sb);
vm.runInContext(BLOOM + '\nvar Neuro = { bloom };', sb);
vm.runInContext(js(leggi('su-richiesta/07-quizpiano.ts')), sb);
const QP = vm.runInContext('QuizPiano', sb);

// due materie (biologia e fisica), livelli scritti e qualcuno stimato (senza bloomLevel: lv e tipo decidono)
const q = (id, b, x = {}) => ({ id, q: 'Domanda ' + id, t: 'mcq', o: ['a', 'b'], a: 0, ...(b ? { bloomLevel: b } : {}), ...x });
function quiz() {
  const l = [];
  for (let i = 0; i < 25; i++) l.push(q((i % 2 ? 'bio' : 'fis') + '-r' + i, 1));
  for (let i = 0; i < 8; i++) l.push(q((i % 2 ? 'bio' : 'fis') + '-c' + i, 2));
  for (let i = 0; i < 5; i++) l.push(q((i % 2 ? 'bio' : 'fis') + '-a' + i, 3));
  for (let i = 0; i < 2; i++) l.push(q((i % 2 ? 'bio' : 'fis') + '-n' + i, 4));
  return l;
}
const livelli = l => l.map(d => vm.runInContext('Neuro.bloom', sb)(d));
const conta = (l, b) => livelli(l).filter(x => b.includes(x)).length;
const vista = (id, esito, ultima = '2026-12-10') => stat.set('sq-' + id, { id: 'sq-' + id, type: 'statq', n: 1, ok: esito ? 1 : 0, esito, ultima });

t('esiste QuizPiano.perLivello', () => vero(typeof (QP.interni || {}).perLivello === 'function', 'QuizPiano.interni.perLivello assente'));
const PL = (...a) => QP.interni.perLivello(...a);

t('L1: 20 domande, 14 di richiamo o comprensione, 6 da altri livelli (prima applicazione, poi analisi)', () => {
  stat.clear(); const x = PL(quiz(), 1);
  eq(x.domande.length, 20, 'domande'); eq(x.fascia, 14, 'fascia'); eq(conta(x.domande, [1, 2]), 14, 'Bloom 1–2');
  eq(conta(x.domande, [3]), 5, 'Bloom 3 (le più vicine)'); eq(conta(x.domande, [4]), 1, 'Bloom 4');
});
t('L3 con poche domande di applicazione: tutte le 7 della fascia, il ripiego riempie con comprensione, poi richiamo', () => {
  stat.clear(); const x = PL(quiz(), 3);
  eq(x.domande.length, 20); eq(x.fascia, 7, 'fascia'); eq(conta(x.domande, [3, 4]), 7, 'Bloom 3–4');
  eq(conta(x.domande, [2]), 8, 'comprensione prima'); eq(conta(x.domande, [1]), 5, 'poi richiamo');
});
t('L4: in testa prima analisi, poi applicazione', () => {
  stat.clear(); const x = PL(quiz(), 4), f = x.domande.filter(d => [3, 4].includes(vm.runInContext('Neuro.bloom', sb)(d)));
  eq(livelli(f), [4, 4, 3, 3, 3, 3, 3]);
});
t('L2: fascia 2–3; il ripiego prende il richiamo prima dell\'analisi (a pari distanza, il livello più basso)', () => {
  stat.clear(); const l = [q('bio-r', 1), q('fis-r', 1), q('bio-n', 4), q('fis-n', 4), q('bio-c', 2)];
  const x = PL(l, 2, 3); eq(x.fascia, 1); eq(livelli(x.domande).sort(), [1, 1, 2]);
});
t('157: sessione L1–L4 di un\'unità breve: la fascia copre Bloom 1–4, livelli alternati (almeno 2 per livello)', () => {
  stat.clear(); const x = PL(quiz(), 1, 20, 4), lv = livelli(x.domande);
  eq(x.domande.length, 20, 'domande'); eq(x.fascia, 20, 'tutte nella fascia'); eq(conta(x.domande, [1, 2, 3, 4]), 20, 'Bloom 1–4');
  for (const b of [1, 2, 3, 4]) vero(lv.filter(y => y === b).length >= 2, 'livello ' + b + ' con almeno 2 domande: ' + lv);
  eq([x.a, x.b], [1, 4], 'fascia dichiarata');
});
t('dentro la fascia: mai viste, poi sbagliate, poi giuste (la più vecchia prima)', () => {
  stat.clear(); const l = [q('bio-1', 3), q('fis-2', 3), q('bio-3', 3), q('fis-4', 3), q('bio-5', 3)];
  vista('bio-1', true, '2026-12-11'); vista('fis-2', false); vista('fis-4', true, '2026-12-09');
  eq(PL(l, 3).domande.map(d => d.id), ['bio-3', 'bio-5', 'fis-2', 'fis-4', 'bio-1']);
});
t('misto: le 6 da altri livelli sono sparse fra le 14 della fascia, non in fondo', () => {
  stat.clear(); const x = PL(quiz(), 1), pos = livelli(x.domande).map((b, i) => b >= 3 ? i : -1).filter(i => i >= 0);
  eq(pos, [3, 6, 9, 13, 16, 19]);
});
t('quiz con poche domande: le prende tutte, senza doppioni', () => {
  stat.clear(); const l = quiz().slice(20, 30), x = PL(l, 3);
  eq(x.domande.length, 10); eq(new Set(x.domande.map(d => d.id)).size, 10);
});
t('fascia piena e pochi altri livelli: la fascia riempie (18 + 2)', () => {
  stat.clear(); const l = [...Array.from({ length: 30 }, (_, i) => q('bio-x' + i, 3)), q('fis-r1', 1), q('fis-r2', 1)];
  const x = PL(l, 3); eq(x.domande.length, 20); eq(x.fascia, 18);
});
t('livello stimato: conta le domande della fascia senza bloomLevel scritto', () => {
  stat.clear(); const l = [q('bio-p', 0, { lv: 'problema' }), q('fis-p', 0, { lv: 'applicativa' }), q('bio-a', 3), q('fis-r', 1)];
  const x = PL(l, 3); eq(x.fascia, 3); eq(x.stimate, 2);
});
t('daRifare (spostato da app.js): prima le mai viste, poi le sbagliate; quante viste', () => {
  stat.clear(); const r = { domande: [q('m1', 1), q('m2', 1), q('m3', 2), q('m4', 3)] };
  vista('m1', true); vista('m2', false);
  const x = QP.interni.daRifare(r); eq(x.domande.map(d => d.id), ['m3', 'm4', 'm2']); eq(x.viste, 2);
});

// intervento 2: l'uid dell'unità («COD~pid~uid~L…») si ricava in un solo punto
const tutti = [];
(function giro(d) { for (const f of fs.readdirSync(d)) { const p = path.join(d, f); if (fs.statSync(p).isDirectory()) giro(p); else if (f.endsWith('.ts')) tutti.push(p); } })(SRC);
t('uid dell\'unità letto in un modo solo: split(\'~\')[2] solo in ArchivioQuiz.uidDi', () => {
  const dove = tutti.filter(p => /voceId[^;\n]{0,20}\.split\('~'\)\[2\]/.test(fs.readFileSync(p, 'utf8'))).map(p => path.relative(SRC, p));
  eq(dove, ['07-archivioquiz.ts']);
  // 22/12 (R1): quizpiano prende i quiz dell'unità da quizUnita (07-freddo.ts), che legge l'uid con uidDi: niente seconda copia del filtro
  vero(/fatti = [^\n]*quizUnita\(/.test(leggi('su-richiesta/07-quizpiano.ts')) && /const quizUnita = [^\n]*ArchivioQuiz\.uidDi\(/.test(leggi('07-freddo.ts')) && /uidDi/.test(leggi('su-richiesta/07-archivioquizscrivi.ts')), 'quizpiano (con quizUnita) e archivioquizscrivi usano uidDi');
});
t('niente secondo selettore delle statistiche: CreaQuiz non esporta più daRifare', () => {
  vero(!/\bdaRifare\b/.test(leggi('07-creaquiz.ts')), '07-creaquiz.ts nomina ancora daRifare');
});

// allineamento 1 (13/12): il livello di Bloom di una domanda si calcola in un modo solo (Neuro.bloom)
t('livello di Bloom calcolato in un modo solo: niente tabella lv → numero fuori da 07-neuro.ts', () => {
  const dove = tutti.filter(p => /\b(Sbarramento|Applicativo|Trabocchetto|Problema)\s*:\s*[1-4]\b/.test(fs.readFileSync(p, 'utf8'))).map(p => path.relative(SRC, p));
  eq(dove, []);
  vero(/livello:\s*d\s*\?\s*Neuro\.bloom\(d\)/.test(leggi('su-richiesta/07-strumentiquiz.ts')), 'il dossier legge il livello con Neuro.bloom');
});

console.log((ko ? 'FALLITI ' + ko + ' — ' : '') + 'Quiz per livello ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
