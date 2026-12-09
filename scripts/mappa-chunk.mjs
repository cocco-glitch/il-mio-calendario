// U-137 (09/12): la mappa dei chunk in docs/MANUTENZIONE.md si genera da chunks.json (U-135), così non resta indietro.
// `node scripts/mappa-chunk.mjs` riscrive il blocco tra i segnaposti; la suite controlla che sia uguale a quello generato.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const RADICE = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
export const INIZIO = '<!-- mappa-chunk: generata da chunks.json con `node scripts/mappa-chunk.mjs`; la suite la controlla -->', FINE = '<!-- /mappa-chunk -->';

/** Il blocco Markdown (segnaposti compresi) per i chunk di `ch`; `moduli` = i .ts di src/su-richiesta. */
export function mappaChunk(ch, moduli) {
  const js = moduli.map(f => f.replace(/\.ts$/, '.js'));
  const presi = new Set([...Object.values(ch.chunk).flatMap(c => c.moduli), ...ch.fuori]);
  const resto = js.filter(f => !presi.has(f));
  const nomi = l => l.map(f => f.replace(/^07-|\.js$/g, '')).join(', ');
  const righe = Object.entries(ch.chunk).map(([n, c]) => '| `' + n + '` | ' + nomi(c.moduli) + ' | ' + (c.nota || '').replace(/\|/g, '/') + ' |');
  return [INIZIO, '| File in `dist/` | Moduli (`src/su-richiesta/07-…`) | Nota |', '|---|---|---|', ...righe,
    '| `strumenti-quiz.js` | gli altri ' + resto.length + ': ' + nomi(resto) + ' | si forma da solo con i moduli non assegnati |',
    '| (non pubblicati) | ' + nomi(ch.fuori) + ' | controllati da tsc, fuori da dist/ |', FINE].join('\n');
}

export function leggi() {
  const ch = JSON.parse(fs.readFileSync(path.join(RADICE, 'chunks.json'), 'utf8'));
  const moduli = fs.readdirSync(path.join(RADICE, 'src', 'su-richiesta')).filter(f => f.endsWith('.ts')).sort();
  const doc = fs.readFileSync(path.join(RADICE, 'docs', 'MANUTENZIONE.md'), 'utf8');
  return { ch, moduli, doc, atteso: mappaChunk(ch, moduli) };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { doc, atteso } = leggi(), i = doc.indexOf(INIZIO), j = doc.indexOf(FINE);
  if (i < 0 || j < i) throw new Error('docs/MANUTENZIONE.md: segnaposti della mappa dei chunk assenti');
  fs.writeFileSync(path.join(RADICE, 'docs', 'MANUTENZIONE.md'), doc.slice(0, i) + atteso + doc.slice(j + FINE.length));
  console.log('mappa dei chunk aggiornata in docs/MANUTENZIONE.md');
}
