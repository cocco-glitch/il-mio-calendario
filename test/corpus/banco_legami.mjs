// test/corpus/banco_legami.mjs — 23/12: «Ripresi dai tuoi errori» (07-ripresi.ts). Banco dei legami fra una lezione e un errore passato: 10 lezioni, 40 errori,
// 60 coppie giudicate (30 collegate, 26 trappole), 7 materie, italiano e inglese; scritto da chi non conosceva il metodo (legami.json).
// Il codice è quello vero dell'app: sceglie i candidati e scrive il prompt; le risposte del modello si passano in un file.
//   node test/corpus/banco_legami.mjs --prompt <cartella>            scrive un prompt per lezione (tutti i 40 errori aperti insieme)
//   node test/corpus/banco_legami.mjs --esito <cartella>             legge <cartella>/<lezione>.json (la risposta del modello) e misura
// `--banco file.json` usa un altro banco con la stessa forma.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import ts from 'typescript';
const QUI = dirname(fileURLToPath(import.meta.url)), SRC = join(QUI, '..', '..', 'src');
export function modulo(stato = { domande: [], lezioni: [] }) {
  const js = ['07-rimandi.ts', 'su-richiesta/07-mappapagine.ts', '07-locale.ts', 'su-richiesta/07-ripresi.ts'].map(f => ts.transpile(readFileSync(join(SRC, f), 'utf8'), { target: ts.ScriptTarget.ES2022 })).join('\n');
  const Stato = { tutti: () => stato.lezioni, prendi: id => stato.lezioni.find(z => z.id === id) }, Domande = { aperte: () => stato.domande.filter(x => x.esito === 'sbagliata'), tutte: () => stato.domande };
  return new Function('Stato', 'Domande', 'trovaScheda', 'nomeMateria', 'gruppoDomanda', 'ymd', 'impronta', 'localStorage', 'IN_ARTEFATTO', js + '\nreturn Ripresi._;')(
    Stato, Domande, id => stato.schede?.[id] || null, m => m, x => x.materia || x.schedaId, d => d.toISOString().slice(0, 10), s => s, { getItem: () => null, setItem() {} }, true);
}
export const lezione = l => ({ id: l.id, type: 'lezione', titolo: l.titolo, materia: l.materia, pagine: [], schermate: l.schermate.map(s => ({ ...s, pagine: [], domande: [] })) });
export const errore = e => ({ id: e.id, type: 'domanda', schedaId: 's-' + e.id, materia: e.materia, titolo: e.titolo, q: e.q, giusta: e.giusta, spieg: e.spieg, volte: 1, giuste: 0, ultima: '2026-12-01', esito: 'sbagliata' });
const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const d = JSON.parse(readFileSync(arg('--banco') || join(QUI, 'legami.json'), 'utf8')), R = modulo(), xs = d.errori.map(errore), giudizio = new Map(d.coppie.map(c => [c.l + c.e, c.collegata]));
  const dir = arg('--prompt') || arg('--esito'); if (!dir) { console.log('Serve --prompt o --esito <cartella>'); process.exit(1); }
  // 01/01/2027: i prompt scritti qui li legge un modello. Le fonti passano dal divieto, uno solo per tutti i banchi
  const div = spawnSync('python3', [join(QUI, 'divieto.py'), arg('--banco') || join(QUI, 'legami.json')], { encoding: 'utf8' });
  if (div.status !== 0) { console.error(div.stderr || String(div.error)); process.exit(3); }
  mkdirSync(dir, { recursive: true });
  let car = 0, dentro = 0, tot = 0; const r = { ok: 0, no: 0, nuovi: [], persi: 0, okAltre: 0, totAltre: 0, illeggibili: 0 };
  for (const l of d.lezioni) {
    const lz = lezione(l), c = R.candidati(lz, xs), p = R.prompt(lz, c); car += p.length;
    for (const x of xs) if (giudizio.get(l.id + x.id)) { tot++; dentro += c.includes(x); if (x.materia !== l.materia) r.totAltre++; }
    if (arg('--prompt')) { writeFileSync(join(dir, l.id + '.txt'), p); continue; }
    const t = readFileSync(join(dir, l.id + '.json'), 'utf8'), v = R.leggi(JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)), lz, c); if (!v) { r.illeggibili++; continue; }
    for (const x of c) if (v[x.id]) { const g = giudizio.get(l.id + x.id); if (g === undefined) r.nuovi.push(l.id + ' ' + x.id + ' «' + v[x.id] + '» ' + l.titolo + ' ← ' + x.q); else { g ? r.ok++ : r.no++; if (g && x.materia !== l.materia) r.okAltre++; } }
  }
  console.log('Candidati: ' + dentro + '/' + tot + ' legami veri entrano nei 12; prompt medio ' + Math.round(car / d.lezioni.length) + ' caratteri');
  if (arg('--esito')) { console.log('Sulle coppie giudicate: precisione ' + r.ok + '/' + (r.ok + r.no) + ', trovati ' + r.ok + '/' + tot + ', fra materie diverse ' + r.okAltre + '/' + r.totAltre + ', illeggibili ' + r.illeggibili);
    console.log('Coppie mai giudicate dal banco, proposte dal modello: ' + r.nuovi.length); r.nuovi.forEach(x => console.log('  ' + x)); }
}
