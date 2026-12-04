// test/analizza_indice.mjs — strumento di analisi (non nella suite): applica IndiceArgomenti.scegli alle pagine d'indice
// salvate da un PDF vero (JSON { pagine, coda, N }) e stampa gli argomenti con l'intervallo di pagine, segnando i lunghi.
// Uso: node test/analizza_indice.mjs libro.json [--tutti]
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const SRC = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src');
const ts = createRequire(import.meta.url)('typescript');
const js = ['07-pianificatore.ts', 'su-richiesta/07-indicelibro.ts']
  .map(f => ts.transpileModule(fs.readFileSync(path.join(SRC, f), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText).join('\n');
const sb = { console }; vm.createContext(sb);
vm.runInContext(js + '\n;this.IA = IndiceArgomenti;', sb);
const d = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const v = sb.IA.scegli([d.pagine, d.coda || []]);
const k = sb.IA.controlla(v);
const lun = k.quante, med = lun.filter(Boolean).sort((a, b) => a - b)[lun.filter(Boolean).length >> 1] || 1;   // stesso calcolo della scheda Indice
console.log('voci', v.length, '· mediana', med, 'pagine · dubbie', k.dubbie.size, '· doppie', k.doppie.size, '· mancanti', k.mancanti.join(' '));
v.forEach((x, i) => { const lungo = k.lunghe.has(i);
  if (lungo || k.dubbie.has(i) || process.argv.includes('--tutti')) console.log((lungo ? '⚠ ' : k.dubbie.has(i) ? '? ' : '  ') + x.capitolo.slice(0, 60).padEnd(60) + ' ' + x.pagina + '–' + sb.IA.fine(v, i) + ' (' + lun[i] + ')'); });
