// test/artefatto_build.mjs — 14/12 fusione F1 (docs/scouting/2026-12-14-fusione-artefatti.md): la build per claude.ai rispetta le regole
// del visore misurate nel blocco 0, e la PWA resta com'era (guardia anti-cornice accesa, service worker, manifest).
// Uso: node test/artefatto_build.mjs   (dopo node build.mjs; codice di uscita 1 se qualcosa fallisce; ultima riga «Artefatto N/N»)
import { execFileSync } from 'node:child_process';
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';

let ok = 0, ko = 0;
function t(nome, fn) { try { fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }
const elenca = d => readdirSync(d).flatMap(f => statSync(d + '/' + f).isDirectory() ? elenca(d + '/' + f) : [d + '/' + f]);

execFileSync(process.execPath, ['build-artefatto.mjs'], { stdio: 'pipe' });
const file = elenca('dist-artefatto').map(f => f.slice('dist-artefatto/'.length));
const html = readFileSync('dist-artefatto/index.html', 'utf8'), app = readFileSync('dist-artefatto/app.js', 'utf8');
const TIPI = /\.(html|css|js|cjs|jsx|mjs|wasm|csv|json|md|txt|xml|webmanifest|map|ts|png|jpe?g|gif|webp|svg|ico|woff2?|ttf|otf|mp3|mp4|ogg|wav|webm|pdf)$/i;

t('solo tipi serviti dal visore (niente .gz, .traineddata, file senza estensione)', () => {
  const no = file.filter(f => !TIPI.test(f.split('/').pop())); vero(!no.length, no.join(', '));
});
t('nessun nome riservato («_» all\'inizio di un file o di una cartella)', () => {
  const no = file.filter(f => f.split('/').some(p => p.startsWith('_'))); vero(!no.length, no.join(', '));
});
t('<meta name="claude:search"> subito dopo <title>, una volta sola', () => {
  vero(/<\/title>\n<meta name="claude:search" content="[^"]{40,}">/.test(html)); vero(html.split('claude:search').length === 2);
});
t('claude:search senza nomi di persone: solo parole dell\'app (nessuna parola con l\'iniziale maiuscola oltre a «Il», «Versione», «PWA»)', () => {
  const c = html.match(/claude:search" content="([^"]+)"/)[1];
  const maiuscole = (c.match(/\b[A-ZÀ-Ý][\wà-ý]*/g) || []).filter(p => !['Il', 'Versione', 'PWA'].includes(p));
  vero(!maiuscole.length, maiuscole.join(', '));
});
t('niente service worker né manifest (il visore non li usa)', () => {
  vero(!file.includes('sw.js') && !file.includes('manifest.webmanifest')); vero(!/rel="manifest"/.test(html));
});
t('guardia anti-cornice spenta solo qui: IN_ARTEFATTO vero, segnaposto sostituito una volta', () => {
  vero(/IN_ARTEFATTO\s*=\s*String\('si'\)\s*===\s*(['"])si\1/.test(app)); vero(!app.includes('__ARTEFATTO__'));
});
t('CSP della PWA conservata e chunk artefatto.js presente', () => {
  vero(/http-equiv="Content-Security-Policy"/.test(html)); vero(file.includes('artefatto.js'));
});
t('al massimo 2 chiamate di pubblicazione (≤ 512 file)', () => vero(file.length <= 512, String(file.length)));
t('la PWA resta com\'era: guardia accesa, manifest e worker in dist/', () => {
  const pwa = readFileSync('dist/app.js', 'utf8'), ih = readFileSync('dist/index.html', 'utf8');
  vero(/IN_ARTEFATTO\s*=\s*String\((['"])__ARTEFATTO__\1\)\s*===\s*(['"])si\2/.test(pwa)); vero(/rel="manifest"/.test(ih)); vero(existsSync('dist/sw.js'));
});
t('il download passa dal visore solo per <a download> con blob:/data: (gli altri link restano del browser)', () => {
  const ch = readFileSync('dist/artefatto.js', 'utf8');
  vero(/nome\s*===\s*null\s*\|\|\s*!\/\^\(blob\|data\):\/\.test\(href\)/.test(ch)); vero(/use\((['"])downloads\1\)/.test(ch));   // 23/12: il file non ha più gli spazi, come app.js
});
console.log((ko ? 'FALLITO ' : '') + 'Artefatto ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
