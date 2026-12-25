// test/abbina.mjs — 24/12/2026 (N53): il confronto fra una fonte e gli argomenti di un piano (07-abbina.ts), senza schermo. Biologia in italiano ed economics in inglese,
// testi inventati (gli stessi di legami.py). La misura su libri veri è nel protocollo del pezzo 0. Uso: node test/abbina.mjs
import { execFileSync } from 'node:child_process'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { modulo } from './corpus/banco_chiedi.mjs';
const QUI = dirname(fileURLToPath(import.meta.url)); let n = 0, ko = 0; const t = (c, m) => { n++; if (!c) { ko++; console.log('  ✗ ' + m); } };
const D = JSON.parse(execFileSync('python3', ['-c', `
import sys, json; sys.path.insert(0, sys.argv[1])
from comune_legami import *
print(json.dumps({l: {'libro': libro(a, l), 'fonti': {t: fonte(a, t, l) for t in a}, 'altro': altro(l, 3)} for l, a in (('it', IT), ('en', EN))}))`, QUI], { encoding: 'utf8' }));
modulo(); const { Abbina, IndicePagine, Locale } = modulo.parti, pag = v => v.map((r, i) => ({ n: i + 1, testo: r.join('\n') }));
for (const [l, x] of Object.entries(D)) {
  const [pp, uu] = x.libro, L = pag(pp), I = await Abbina.indice(L), C = IndicePagine.costruisci('', L, Locale);
  t(JSON.stringify([...I.df]) === JSON.stringify([...C.df]) && I.N === C.N && I.avgdl === C.avgdl && I.pagine.every((p, i) => p.dup === C.pagine[i].dup && p.len === C.pagine[i].len), l + ': l’indice a pezzi è identico a quello intero');
  t(Abbina.lingua(I) === l, l + ': lingua del libro');
  const A = uu.map(([titolo, concettiChiave, [da, a]], i) => Abbina.argomento(I, { uid: 'u' + i, titolo, concettiChiave }, Array.from({ length: a - da + 1 }, (_, j) => da + j)));
  for (const [i, [titolo]] of uu.entries()) {
    const B = await Abbina.indice(pag(x.fonti[titolo])), r = []; for (const a of A) r.push(await Abbina.trova(a, B));
    t(r.every((v, j) => JSON.stringify(v) === (i === j ? '[2]' : '[]')), l + ', ' + titolo + ': solo il suo argomento, alla pagina 2: ' + JSON.stringify(r));
  }
  const altra = D[l === 'it' ? 'en' : 'it'];
  for (const [che, f] of [['nessun argomento del piano', x.altro], ['altra materia e lingua', Object.values(altra.fonti)[0]], ['pagine vuote', [[], []]]]) {
    const B = await Abbina.indice(pag(f)); let k = 0; for (const a of A) k += (await Abbina.trova(a, B)).length; t(k === 0, l + ', ' + che + ': nessun legame');
  }
  const B = await Abbina.indice(pag(x.fonti[uu[3][0]])); t(JSON.stringify(await Abbina.trova(A[3], B)) === JSON.stringify(await Abbina.trova(A[3], B)), l + ': stesso risultato la seconda volta');
}
console.log('Abbina ' + (n - ko) + '/' + n + (ko ? ' ROSSO' : ' TUTTO OK')); process.exit(ko ? 1 : 0);
