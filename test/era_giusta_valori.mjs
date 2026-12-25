// test/era_giusta_valori.mjs — 25/12/2026 (6h.20): «Era giusta» ricorda la risposta solo se non c'è un valore. La regola vera (EditorDomanda.valore, dal sorgente,
// mai dist/) su tutte le coppie «chiave|risposta» di era_giusta_valori.json. Prima giravano sullo schermo in era_giusta.py; lì ne resta una per ramo.
// Uso: node test/era_giusta_valori.mjs   (codice di uscita 1 se qualcosa fallisce)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url)), ts = createRequire(import.meta.url)('typescript');
const { valori, parole } = JSON.parse(fs.readFileSync(path.join(QUI, 'era_giusta_valori.json'), 'utf8'));
const src = fs.readFileSync(path.join(QUI, '..', 'src/su-richiesta/07-editordomanda.ts'), 'utf8');
const regola = vm.runInNewContext(ts.transpileModule(src, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;EditorDomanda.valore');
let ko = 0;
const ok = (c, m) => { console.log((c ? '  ok  ' : ' FAIL ') + m); if (!c) ko++; };
ok(valori.length >= 107 && parole.length >= 51 && new Set([...valori, ...parole]).size === valori.length + parole.length, `elenco intero, senza doppioni (${valori.length} valori, ${parole.length} parole)`);
for (const [l, atteso, m] of [[valori, true, 'valori imparati per sbaglio'], [parole, false, 'parole non ricordate']]) {
  const male = l.filter(x => { const [a, t] = x.split('|'); return regola(t, { a: [a] }) !== atteso; });
  ok(!male.length, `${m}: ${male.length} su ${l.length}${male.length ? ' ' + JSON.stringify(male) : ''}`);
}
// la risposta si confronta con tutte quelle accettate, non solo con la prima
ok(regola('ipotensione', { a: ['pressione alta', 'ipertensione'] }) === true && regola('pressione elevata', { a: ['pressione alta', 'ipertensione'] }) === false, 'conta ogni risposta accettata');
console.log(ko ? `${ko} FALLITI` : 'TUTTO OK era_giusta_valori'); process.exit(ko ? 1 : 0);
