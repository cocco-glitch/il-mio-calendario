// test/rimandi.mjs — Rimandi (07-rimandi.ts), 23/12/2026 (R1, sessione E): un solo lettore dei rimandi a pagine e figure.
// Difetto: «[pag. 42]», «(p. 42)» e «[S1 p. 42]» passavano per numeri inventati: seconda chiamata a Claude e frase tolta.
// Regole sulla forma del rimando (IT ed EN, qualsiasi materia). I numeri inventati devono restare bocciati.
// Transpila al volo (mai dist/). Uso: node test/rimandi.mjs (uscita 1 se qualcosa fallisce; ultima riga «Rimandi N/N»).
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const SRC = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src');
const ts = createRequire(import.meta.url)('typescript');
const sb = { console }; vm.createContext(sb);
for (const [f, n] of [['07-rimandi.ts', 'Rimandi'], ['07-locale.ts', 'Locale'], ['su-richiesta/07-indicepagine.ts', 'IndicePagine'], ['su-richiesta/07-testowind.ts', 'TestoWind']])
  if (fs.existsSync(path.join(SRC, f))) vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(SRC, f), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText + '\n;this.' + n + ' = ' + n + ';', sb);
const { Locale, TestoWind } = sb, R = sb.Rimandi || {};

let ok = 0, ko = 0;
const t = (nome, f, atteso) => {
  let r; try { r = f(); } catch (e) { r = 'ECCEZIONE ' + e.message; }
  if (JSON.stringify(r) === JSON.stringify(atteso)) { ok++; console.log('  ✓ ' + nome); } else { ko++; console.log('  ✗ ' + nome + ' — ottenuto ' + JSON.stringify(r) + ', atteso ' + JSON.stringify(atteso)); }
};
const IT = [{ n: 42, s: '42', testo: 'Il cuore batte 70 volte al minuto a riposo.' }], EN = [{ n: 7, s: '7', testo: 'GDP grew by 25% that year.' }];
const fed = (x, p) => Locale.fedele(x, p.map(y => y.testo).join('\n'), p);

console.log('FEDELE: un rimando non è un numero del testo, in qualunque forma');
for (const c of ['[p. 42]', '[pp. 42-43]', '[pp. 42, 43]', '[pag. 42]', '[pagg. 42-43]', '[pagina 42]', '(p. 42)', '(pag. 42)', '(pp. 42–43)', '(vedi p. 42)', '[S1 p. 42]', '[S1, p. 42]', '[S9 pp. 42-43]', '[A p. 42]', '[slide 12]', '[S1 slide 12]', '[Slide p. 12]', '[Dispensa, p. 42]', '[[Dispensa, p. 42]]', '[[S1, p. 12]]', '[p. xii]', '(p. xii)'])
  t('IT ' + c, () => fed('Il cuore batte 70 volte al minuto ' + c + '.', IT), '');
for (const c of ['[page 7]', '[pages 7-8]', '(page 7)', '(see p. 7)', '[S2 p. 7]', '[[Handout, page 7]]'])
  t('EN ' + c, () => fed('GDP grew by 25% ' + c + '.', EN), '');

console.log('FEDELE: i numeri inventati restano bocciati');
const no = n => 'numeri non nelle pagine: ' + n;
t('«[p. 42] 42 mitocondri»', () => fed('[p. 42] 42 mitocondri a riposo.', IT), no('42'));
t('«42 mitocondri [pag. 42]»', () => fed('Ci sono 42 mitocondri [pag. 42].', IT), no('42'));
t('«42 mitocondri (p. 42)»', () => fed('Ci sono 42 mitocondri (p. 42).', IT), no('42'));
t('«90 volte [S1 p. 42]»', () => fed('Il cuore batte 90 volte [S1 p. 42].', IT), no('90'));
t('EN «12 firms [S1 p. 12]»', () => fed('There are 12 firms [S1 p. 12].', EN), no('12'));
t('numero infilato nel rimando', () => fed('Il cuore batte forte [circa 90 volte, p. 42].', IT), no('90'));
t('tra parentesi ma non è una pagina', () => fed('Il cuore batte forte (circa 90 volte) [p. 42].', IT), no('90'));
t('valore p della statistica', () => fed('La differenza è significativa (p. 0,03) [p. 42].', IT), no('0,03'));
t('valore p con il minore', () => fed('La differenza è significativa (p < 0,03) [p. 42].', IT), no('0,03'));
t('misura tra quadre', () => fed('La lunghezza è nota [42 cm] [p. 42].', IT), no('42'));
t('paragrafo senza nessun rimando', () => fed('Il cuore batte 70 volte al minuto.', IT), '1 paragrafi senza pagina');

console.log('LEZIONE: la frase resta e il rimando del libro torna nella forma che l’app riconosce');
const pul = (x, p) => TestoWind.ripulisci(x, p);
t('[pag. 42] → [p. 42]', () => pul('Il cuore batte 70 volte al minuto a riposo [pag. 42].', IT), 'Il cuore batte 70 volte al minuto a riposo [p. 42].');
t('(p. 42) → [p. 42]', () => pul('Il cuore batte 70 volte al minuto a riposo (p. 42).', IT), 'Il cuore batte 70 volte al minuto a riposo [p. 42].');
t('(pages 7-8) → [pp. 7-8]', () => pul('The domestic product grew by 25% (pages 7-8).', EN), 'The domestic product grew by 25% [pp. 7-8].');
for (const x of ['Il cuore batte 70 volte al minuto a riposo [p. 42].', 'Il cuore batte 70 volte al minuto a riposo [pp. 42-43].', 'Il cuore batte 70 volte al minuto a riposo [p. 42-43].', 'Il cuore batte 70 volte al minuto a riposo [S1 p. 42].', 'Il cuore batte 70 volte al minuto a riposo [[S1, p. 12]].'])
  t('com’è: ' + x.slice(43), () => pul(x, IT), x);
const giri = async (testo, p) => { let n = 0; const r = await TestoWind.conCarattere(p, async () => { n++; return { testo }; }); return [n, r.testo]; };
Object.assign(sb, { carattereWind: () => '', avviso() {}, Registro: { errore() {} } });
for (const c of ['[pag. 42]', '(p. 42)', '[S1 p. 42]']) { const x = 'Il cuore batte 70 volte al minuto a riposo ' + c + '.', r = await giri(x, IT); t('una sola chiamata, testo intero: ' + c, () => r, [1, x]); }
{ const r = await giri('Il cuore batte 70 volte al minuto a riposo [p. 42]. Ci sono 42 mitocondri in ogni cellula [p. 42].', IT); t('numero inventato: seconda chiamata e frase tolta', () => r, [2, 'Il cuore batte 70 volte al minuto a riposo [p. 42].']); }

console.log('NUM: la pagina in una fonte scritta a parole');
for (const [f, rom, a] of [['Fasano, cap. 3, Glicolisi, p. 133', 0, '133'], ['Mankiw, ch. 5, pp. 42-43', 0, '42'], ['Dispensa, cap. 3', 0, ''], ['step. 4', 0, ''], ['Libro, p. xii', 0, ''], ['Libro, p. xii', 1, 'xii'], ['Libro, p. 12', 1, '12'], ['', 0, '']])
  t('«' + f + '»' + (rom ? ' (anche romani)' : ''), () => R.num(f, !!rom), a);

console.log('FIGURE: tipo e numero insieme');
t('Figura 2.1 e Tabella 2.1', () => R.figure('La Figura 2.1 e la Tabella 2.1; see Fig. 3–2, table 4.').map(x => x.tipo + ' ' + x.num), ['fig 2.1', 'tab 2.1', 'fig 3.2', 'tab 4']);
t('dove stanno nel testo', () => { const x = 'Come mostra la Figura 7.34, il flusso cala.'; return R.figure(x).map(y => x.slice(y.i, y.i + y.testo.length)); }, ['Figura 7.34']);
t('non sono figure', () => R.figure('Una configurazione 3, un tabù 4 e la figura storica.'), []);

console.log('\nRimandi ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
