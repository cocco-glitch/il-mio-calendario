// build-artefatto.mjs — 14/12 fusione F1 (docs/scouting/2026-12-14-fusione-artefatti.md): da dist/ (node build.mjs) a dist-artefatto/,
// la stessa app pronta per un artefatto di claude.ai. Uso: node build.mjs && node build-artefatto.mjs
// Regole del visore misurate nel blocco 0 (docs/scouting/2026-12-14-pwa-artefatto-claude.md):
// - servono solo i tipi in TIPI; .gz, .bin, .traineddata e i file senza estensione sono rifiutati («renaming it does not convert it»);
// - i nomi che iniziano con «_» sono riservati; al massimo 256 file a chiamata di pubblicazione;
// - <meta name="claude:search"> subito dopo <title>, senza nomi di persone;
// - l'app vive sempre nell'iframe del visore: la guardia anti-cornice (src/00-cornice.ts) si spegne solo qui, con IN_ARTEFATTO.
// Niente service worker né manifest (il visore non li usa); la CSP della PWA resta.
import { cpSync, existsSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs';

const TIPI = /\.(html|css|js|cjs|jsx|mjs|wasm|csv|json|md|txt|xml|webmanifest|map|ts|png|jpe?g|gif|webp|svg|ico|woff2?|ttf|otf|mp3|mp4|ogg|wav|webm|pdf)$/i;
// Fuori: file solo della PWA o del sito. Le lingue di Tesseract (.gz) tornano col blocco dell'intervento 22 (base64 in un .js).
const FUORI = new Set(['sw.js', '.nojekyll', 'anteprima.html', 'manifest.webmanifest']);
const RICERCA = 'Il mio calendario: calendario personale e studio (agenda, piani dal libro, biblioteca, quiz e flashcard, appunti, ripassi). Versione artefatto della PWA.';

if (!existsSync('dist/app.js')) { console.error('manca dist/: prima node build.mjs'); process.exit(1); }
// 25/12: ogni test scrive nella sua cartella (test/comune.py), col numero del suo processo nel nome. Se quel processo non c'è più, o il nome è un altro, la variabile non vale:
// la build da pubblicare finisce sempre in dist-artefatto/, e qui sotto non si cancella mai una cartella di qualcun altro
const sua = process.env.IMC_ARTEFATTO_QUI || '', chi = /[\\/]imc-artefatto-(\d+)-\w+$/.exec(sua);
const vivo = () => { try { return process.kill(+chi[1], 0); } catch { return false; } };
const QUI = chi && vivo() ? sua : 'dist-artefatto';
rmSync(QUI, { recursive: true, force: true });
cpSync('dist', QUI, { recursive: true });
const elenca = d => readdirSync(d).flatMap(f => statSync(d + '/' + f).isDirectory() ? elenca(d + '/' + f) : [d + '/' + f]);
const tolti = [], rinominati = [];
for (const f of elenca(QUI)) {
  const rel = f.slice(QUI.length + 1), nome = rel.split('/').pop();
  if (FUORI.has(rel) || rel.startsWith('lib/pdf-lib-') || rel.startsWith('prova-piper/')) { rmSync(f); tolti.push(rel); continue; }   // prova-piper: pagina di prova della sola PWA (P0, 20/12)   // pdf-lib: solo per i PDF di prova dei test (figura_vera), l'app non lo usa più (16/12)
  if (rel.split('/').some(p => p.startsWith('_'))) { rmSync(f); tolti.push(rel + ' (nome riservato)'); continue; }
  if (TIPI.test(nome)) continue;
  if (!nome.includes('.')) { renameSync(f, f + '.txt'); rinominati.push(rel + ' → ' + rel + '.txt'); continue; } // LICENSE e simili: testo
  rmSync(f); tolti.push(rel + ' (tipo non servito)');
}

const app = readFileSync(QUI + '/app.js', 'utf8');
// P1-7 (17/12): app.js è minificato da esbuild, che scrive le stringhe tra virgolette doppie: il segnaposto si accetta con entrambe
const segnaposto = /(['"])__ARTEFATTO__\1/g;
if ((app.match(segnaposto) || []).length !== 1) { console.error('in app.js il segnaposto __ARTEFATTO__ deve comparire una volta sola'); process.exit(1); }
writeFileSync(QUI + '/app.js', app.replace(segnaposto, "'si'"));

let html = readFileSync(QUI + '/index.html', 'utf8').replace(/<!--PWA-->[\s\S]*?<!--\/PWA-->\n/, '');
html = html.replace(/(<title>[^<]*<\/title>)\n/, (_, t) => t + '\n<meta name="claude:search" content="' + RICERCA + '">\n');
if (!/<\/title>\n<meta name="claude:search"/.test(html)) { console.error('index.html: <title> non trovato'); process.exit(1); }
writeFileSync(QUI + '/index.html', html);

const n = elenca(QUI).length;
console.log('OK: ' + QUI + '/ pronta (' + n + ' file, ' + Math.ceil(n / 256) + ' chiamate di pubblicazione)');
if (tolti.length) console.log('  tolti: ' + tolti.join(', '));
if (rinominati.length) console.log('  rinominati: ' + rinominati.join(', '));
