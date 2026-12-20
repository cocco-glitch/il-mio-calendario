// test/chunk_guardie_casi.mjs — rilievi 3–9 della revisione di b6f90df (19/12) su chunk_guardie.mjs: un progetto minimo
// (test/chunk_guardie_casi/: src/, chunks.json, tsconfig.json) con un caso per rilievo. G* = uso che NON è protetto e deve
// risultare senza guardia; OK* = uso protetto davvero, che deve restare guardato (la correzione non deve diventare cieca).
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url));
const out = execFileSync(process.execPath, [path.join(QUI, 'chunk_guardie.mjs'), '--json'], { env: { ...process.env, CG_RADICE: path.join(QUI, 'chunk_guardie_casi') }, encoding: 'utf8' });
const { usi } = JSON.parse(out.trim().split('\n').pop());
const senza = new Set(usi.map(u => u.nome));
const CASI = [
  ['G3f', 3, '.finally(cb): cb gira anche sul rifiuto'], ['G3t', 3, 'then(a, b): la promessa che ne esce si risolve anche dal ramo d’errore'],
  ['OK3a', 3, '.finally(…).then(cb): il rifiuto passa, cb gira solo col chunk'], ['OK3b', 3, '.then(cb) di caricaChunk'],
  ['G4', 4, 'un return senza caricamento annulla la garanzia della funzione'], ['OK4', 4, 'funzione con un solo return che carica'],
  ['G5', 5, 'await dentro un if non garantisce il resto del blocco'], ['OK5', 5, 'await senza condizioni'],
  ['G6', 6, 'ricorsione mutua: niente cache dei risultati parziali'], ['H6', 6, 'ricorsione mutua: chiamante senza guardia'],
  ['G7', 7, 'caricaChunk(n, …) con n non letterale: b.js si carica anche senza a.js'],
  ['G8', 8, 'funzione passata in un oggetto abbreviato ({ f8 }) e chiamata senza chunk'],
  ['G8b', 8, 'funzione chiamata con un indice (T8[\'g8\']()) senza chunk'],
  ['OK8', 8, 'stessa funzione chiamata solo col chunk'],
  ['G9', 9, 'try con un catch che rilancia'], ['OK9', 9, 'try con un catch che esce'],
];
let ko = 0;
for (const [nome, ril, perche] of CASI) {
  const atteso = nome.startsWith('OK') ? 'guardato' : 'senza guardia', visto = senza.has(nome) ? 'senza guardia' : 'guardato';
  if (atteso !== visto) ko++;
  console.log((atteso === visto ? '  ok  ' : ' FAIL ') + 'rilievo ' + ril + ' · ' + nome + ' ' + visto + ' (atteso ' + atteso + '): ' + perche);
}
const ignoti = [...senza].filter(n => !CASI.some(c => c[0] === n));
if (ignoti.length) { ko++; console.log(' FAIL usi senza guardia fuori dai casi: ' + ignoti.join(', ')); }
if (ko) { console.log('\n' + ko + ' casi sbagliati'); process.exit(1); }
console.log('TUTTO OK');
