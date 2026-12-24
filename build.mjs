// Build senza dipendenze: `node build.mjs`
// 1) tsc compila src/*.ts in build-tmp/ (controllo dei tipi compreso)
// 2) i .js vengono concatenati in ordine di nome in dist/app.js
// 3) public/ viene copiata in dist/ (il sito da pubblicare)
// 4) dist/anteprima.html = tutto in un solo file (per provarla senza hosting)
import { execSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { readFileSync, writeFileSync, readdirSync, mkdirSync, rmSync, cpSync, statSync } from 'node:fs';

const qui = fileURLToPath(new URL('.', import.meta.url));   // v0.44.2: funziona anche su Windows
process.chdir(qui);
rmSync('build-tmp', { recursive: true, force: true });
rmSync('dist', { recursive: true, force: true });
// v0.44.2: se tsc non è installato globalmente (es. Windows) si usa la versione fissata via npx
// 14/12: prima la versione fissata in node_modules (5.6.3); un tsc globale più nuovo (6.x nel cloud) dà errori di tipo diversi
const tscLocale = qui + 'node_modules/.bin/tsc' + (process.platform === 'win32' ? '.cmd' : '');
let tsc = 'tsc';
try { statSync(tscLocale); tsc = JSON.stringify(tscLocale); } catch (_) {
  try { execSync('tsc -v', { stdio: 'ignore' }); } catch (_) { tsc = 'npx -y -p typescript@5.6.3 tsc'; }
}
execSync(tsc + ' -p tsconfig.json', { stdio: 'inherit' });

// 27/11: fine riga sempre LF (su Windows tsc e i checkout CRLF aggiungevano ~1 KB gzip: il PC misurava un app.js diverso da quello pubblicato)
const lf = s => s.replace(/\r\n?/g, '\n');
const js = readdirSync('build-tmp').filter(f => f.endsWith('.js')).sort()
  .map(f => lf(readFileSync('build-tmp/' + f, 'utf8'))).join('\n');
// P1-7 audit di solidità (17/12, ok dell'utente): app.js minificato da esbuild, SOLO spazi (nomi e struttura invariati: i test e il
// codice usano i nomi globali). Avvisi di licenza /*! */ conservati, testo UTF-8 com'è. −32 KB gzip sul tetto di 300 KB.
// esbuild è l'unica dipendenza di build oltre a typescript, versione fissata in package.json (CONSTRAINTS.md, eccezione del 17/12).
let esbuild;
try { esbuild = await import('esbuild'); } catch (_) { throw new Error('manca esbuild: npm install (versione fissata in package.json)'); }
const minifica = c => esbuild.transformSync(c, { minifyWhitespace: true, legalComments: 'inline', charset: 'utf8' }).code;
const app = minifica('"use strict";\n' + js.replace(/^"use strict";\n/gm, ''));
// v0.59.2: src/su-richiesta/*.ts → chunk caricati al primo uso, stessi controlli di tipo di app.js.
// U-135 (09/12): un chunk si registra solo in chunks.json (file di dist → moduli in ordine); prima servivano 5–6 modifiche qui.
// Il resto di src/su-richiesta va in strumenti-quiz.js; «fuori» = compilati e controllati, mai pubblicati.
const CH = JSON.parse(readFileSync('chunks.json', 'utf8'));
const unisci = fs => '"use strict";\n' + fs.map(f => lf(readFileSync('build-tmp/su-richiesta/' + f, 'utf8'))).join('\n').replace(/^"use strict";\n/gm, '');
const suRichiesta = readdirSync('build-tmp/su-richiesta').filter(f => f.endsWith('.js')).sort();
const posto = new Map();   // modulo → chunk: un modulo sta in un posto solo
for (const [nome, { moduli }] of [...Object.entries(CH.chunk), ['(fuori)', { moduli: CH.fuori }]]) for (const f of moduli) {
  if (!suRichiesta.includes(f)) throw new Error('chunks.json: ' + nome + ' cita un modulo che non esiste: ' + f);
  if (posto.has(f)) throw new Error('chunks.json: ' + f + ' sta sia in ' + posto.get(f) + ' sia in ' + nome);
  posto.set(f, nome);
}
const codice = Object.fromEntries(Object.entries(CH.chunk).map(([nome, { moduli }]) => [nome, unisci(moduli)]));
if (codice['strumenti-quiz.js']) throw new Error('chunks.json: strumenti-quiz.js si forma da solo con i moduli rimasti');
codice['strumenti-quiz.js'] = unisci(suRichiesta.filter(f => !posto.has(f)));
for (const n of CH.anteprima) if (!codice[n]) throw new Error('chunks.json: anteprima cita un chunk che non esiste: ' + n);

mkdirSync('dist');
cpSync('public', 'dist', { recursive: true });
// R21 U-170 (08/12): l'id della build entra anche in app.js (BUILD), così l'app riconosce un worker identico al suo
const versione = Date.now().toString(36);
if (app.split('__BUILD__').length !== 2) throw new Error('app.js: segnaposto __BUILD__ assente o ripetuto');
writeFileSync('dist/app.js', app.replace('__BUILD__', versione));
// 23/12: anche i file su richiesta, come app.js (solo spazi): 103 file da 648 a 589 KB gzip in tutto
for (const [nome, c] of Object.entries(codice)) writeFileSync('dist/' + nome, minifica(c + '\nIB=' + JSON.stringify(versione.slice(-4)) + ';'));   // N34: la firma della build, letta da caricaChunk. In fondo: in un'app uscita prima IB non esiste, e in testa fermerebbe tutto il modulo
// R21 U-049 (08/12): l'elenco dei file del worker si genera da dist/ (prima era scritto a mano in public/sw.js).
// Fuori, dichiarati: il worker stesso, .nojekyll, l'anteprima in un file, la licenza dei font.
const FUORI_DAL_WORKER = new Set(['sw.js', '.nojekyll', 'anteprima.html', 'font/OFL.txt']);
// Audit 17/12 n. 16 (19/12): icone e font non cambiano fra le versioni: vanno nella cache «imc-statici»
// con chiave = percorso + impronta del contenuto, così il worker riscarica solo quelli che cambiano davvero.
// V1 (20/12): tolte le voci eSpeak (public/voci, 2,1 MB a ogni installazione).
const statici = Object.fromEntries(['icone', 'font'].flatMap(d => readdirSync('dist/' + d).map(f => d + '/' + f))
  .filter(f => !FUORI_DAL_WORKER.has(f)).sort().map(f => [f, createHash('sha256').update(readFileSync('dist/' + f)).digest('hex').slice(0, 12)]));
const fileWorker = ['./', ...readdirSync('dist').filter(f => statSync('dist/' + f).isFile())].filter(f => !FUORI_DAL_WORKER.has(f)).sort();
const versioneApp = (readFileSync('src/09-main.ts', 'utf8').match(/const VERSIONE = '([^']+)'/) || [])[1];
if (!versioneApp) throw new Error('VERSIONE non trovata in src/09-main.ts');
writeFileSync('dist/sw.js', readFileSync('public/sw.js', 'utf8').replaceAll('__VERSIONE__', versione).replaceAll('__APP__', versioneApp)
  .replace("['__FILE__']", JSON.stringify(fileWorker)).replace("{ '__STATICI__': '' }", JSON.stringify(statici)));   // v0.56.2: tutte le occorrenze (prima restava il segnaposto)
writeFileSync('dist/.nojekyll', '');
execSync('node studio/genera.mjs', { stdio: 'inherit' });
cpSync('studio/pacchetti', 'dist/studio', { recursive: true });
cpSync('studio/banca', 'dist/studio/banca', { recursive: true }); // v0.22: banca domande (Quiz Studio)
// v0.37: una banca per materia (l'app scarica solo quella della scheda aperta)
const schedeInBanca = [];   // U-140: indice delle schede presenti, così l'app non chiede file che non esistono (404)
for (const f of readdirSync('studio/banca').filter(f => /^banca-step-\d+\.json$/.test(f))) {
  const b = JSON.parse(readFileSync('studio/banca/' + f, 'utf8'));
  schedeInBanca.push(...Object.keys(b.schede));
  for (const m of ['C', 'B', 'F']) {
    const schede = Object.fromEntries(Object.entries(b.schede).filter(([k]) => k.startsWith(m + '-')));
    if (!Object.keys(schede).length) continue;
    const domande = b.domande.filter(d => d.sk.startsWith(m + '-'));
    const usate = new Set(domande.flatMap(d => (d.img || []).map(i => i.i)));
    const immagini = Object.fromEntries(Object.entries(b.immagini || {}).filter(([k]) => usate.has(k)));
    writeFileSync('dist/studio/banca/' + f.replace('.json', '-' + m + '.json'), JSON.stringify({ ...b, schede, domande, immagini }));
  }
  // U-184 (R22): e un file per scheda (mediana 4,7 KB gzip contro 79-170 KB della materia): il primo quiz scarica solo quello
  mkdirSync('dist/studio/banca/scheda', { recursive: true });
  for (const sk of Object.keys(b.schede)) {
    if (!/^[\w.-]+$/.test(sk)) throw new Error('banca: id di scheda non adatto a un nome di file: ' + sk);
    const domande = b.domande.filter(d => d.sk === sk), usate = new Set(domande.flatMap(d => (d.img || []).map(i => i.i)));
    const immagini = Object.fromEntries(Object.entries(b.immagini || {}).filter(([k]) => usate.has(k)));
    writeFileSync('dist/studio/banca/scheda/' + sk + '.json', JSON.stringify({ ...b, schede: { [sk]: b.schede[sk] }, domande, immagini }));
  }
}
writeFileSync('dist/studio/banca/schede.json', JSON.stringify(schedeInBanca.sort()));
// U-030: indice per Cerca › Domande (id, scheda, testo): ~104 KB gzip invece dei 4,6 MB della banca, scaricato alla prima ricerca
writeFileSync('dist/studio/banca/testi.json', JSON.stringify(readdirSync('studio/banca').filter(f => /^banca-step-\d+\.json$/.test(f))
  .flatMap(f => JSON.parse(readFileSync('studio/banca/' + f, 'utf8')).domande.map(d => [d.id, d.sk, d.q]))));

// Anteprima in un solo file: niente manifest/service worker.
const html = readFileSync('public/index.html', 'utf8')
  .replace(/<!--PWA-->[\s\S]*?<!--\/PWA-->\n/, '')
  .replace(/<link rel="preload" href="app\.js"[^\n]*\n/, '')   // n. 18: qui app.js è inline, il preload scaricherebbe un file inutile
  .replace('<link rel="stylesheet" href="style.css">', () => '<style data-quiz-sessione>\n' + readFileSync('public/style.css', 'utf8') + '\n' + readFileSync('public/quiz-sessione.css', 'utf8') + '</style>')
  .replace('<script src="app.js"></script>', () => '<script>\n' + [app, ...CH.anteprima.map(n => codice[n])].join('\n').replace('__BUILD__', versione).replace(/<\/script/g, '<\\/script') + '</script>');
// R6 U-040: l'anteprima ha tutto il codice in un <script> inline, quindi (solo qui, file di prova locale) torna 'unsafe-inline'
writeFileSync('dist/anteprima.html', html.replace("script-src 'self' ", "script-src 'self' 'unsafe-inline' "));
rmSync('build-tmp', { recursive: true, force: true });
console.log('OK: dist/ pronta (cache ' + versione + ', app.js ' + Math.round(app.length / 1024) + ' kB)');
