// test/cricchetti.mjs — R15 K-20 (06/12): i cricchetti «non peggiorare» di CONSTRAINTS.md controllati a ogni giro.
// Prima erano solo numeri scritti a mano: `any` era salito da 406 a 462 senza che nessun test lo vedesse.
// Il tetto si legge da CONSTRAINTS.md (unica fonte): per cambiarlo si cambia il documento, nello stesso commit, dicendolo.
// Misure indipendenti dalla piattaforma: le righe lunghe si contano in caratteri (code point), non in byte
// (`awk` di Debian/Ubuntu, mawk, conta i byte e dava 40 invece di 36 per gli accenti e le «»).
// Uso: node test/cricchetti.mjs   (codice di uscita 1 se una metrica supera il suo tetto)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const RADICE = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.join(RADICE, 'src');
const sorgenti = () => ['', 'su-richiesta'].flatMap(d => fs.readdirSync(path.join(SRC, d)).filter(f => f.endsWith('.ts'))
  .map(f => fs.readFileSync(path.join(SRC, d, f), 'utf8').replace(/\r\n/g, '\n')));

const C = fs.readFileSync(path.join(RADICE, 'CONSTRAINTS.md'), 'utf8');
/** Primo numero della seconda colonna della riga della tabella che comincia con `inizio`. */
function tetto(inizio) {
  const riga = C.split('\n').find(r => r.startsWith('| ' + inizio));
  if (!riga) throw new Error('riga non trovata in CONSTRAINTS.md: «| ' + inizio + '…»');
  const m = riga.split('|')[2].match(/\d[\d.]*/);
  if (!m) throw new Error('numero non trovato nella riga «' + inizio + '…»');
  return Number(m[0].replace(/\./g, ''));
}

const testi = sorgenti();
const misure = [
  { nome: '`any` in src/ (`as any` + `: any`)', tetto: tetto('`any` in `src/`'),
    valore: testi.reduce((n, t) => n + (t.match(/as any|: any/g) || []).length, 0) },
  { nome: 'righe > 400 caratteri in src/', tetto: tetto('Righe > 400 caratteri'),
    valore: testi.reduce((n, t) => n + t.split('\n').filter(r => [...r].length > 400).length, 0) },
  { nome: 'soppressioni (@ts-ignore, @ts-expect-error, @ts-nocheck, eslint-disable)', tetto: 0,   // floor di CONSTRAINTS.md
    valore: testi.reduce((n, t) => n + (t.match(/@ts-ignore|@ts-expect-error|@ts-nocheck|eslint-disable/g) || []).length, 0) },
  // U-058 (08/12): a Studio si entra solo da vaiStudio() (src/08-viste.ts), che chiude lo step aperto e riporta il piano su oggi.
  // Un vai('studio') scritto a mano altrove riapre il difetto (29 ingressi copiati a mano, 18 sbagliati). Floor 0, come le soppressioni.
  { nome: "vai('studio') fuori da vaiStudio() (U-058)", tetto: 0, valore: (() => {
    const tutti = testi.reduce((n, t) => n + (t.match(/\bvai\(\s*['"`]studio['"`]/g) || []).length, 0);
    const corpo = testi.join('\n').match(/function vaiStudio\([^)]*\)[^{]*\{[\s\S]*?\n\}/);
    if (!corpo) throw new Error('function vaiStudio non trovata in src/');
    return tutti - (corpo[0].match(/\bvai\(\s*['"`]studio['"`]/g) || []).length;
  })() },
];

let ok = 0;
for (const m of misure) {
  const passa = m.valore <= m.tetto;
  if (passa) ok++;
  console.log((passa ? '  ✓ ' : '  ✗ ') + m.nome + ': ' + m.valore + ' (tetto ' + m.tetto + ')'
    + (!passa ? ' — è salito: togliere il peggioramento o, se voluto, alzare il tetto in CONSTRAINTS.md dicendolo all\'utente'
      : m.valore < m.tetto ? ' — sceso: abbassare il tetto in CONSTRAINTS.md (stringere è silenzioso)' : ''));
}
console.log('\nCricchetti ' + ok + '/' + misure.length);
process.exit(ok === misure.length ? 0 : 1);
