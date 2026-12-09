// Build senza dipendenze: `node build.mjs`
// 1) tsc compila src/*.ts in build-tmp/ (controllo dei tipi compreso)
// 2) i .js vengono concatenati in ordine di nome in dist/app.js
// 3) public/ viene copiata in dist/ (il sito da pubblicare)
// 4) dist/anteprima.html = tutto in un solo file (per provarla senza hosting)
import { execSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { readFileSync, writeFileSync, readdirSync, mkdirSync, rmSync, cpSync, statSync } from 'node:fs';

const qui = fileURLToPath(new URL('.', import.meta.url));   // v0.44.2: funziona anche su Windows
process.chdir(qui);
rmSync('build-tmp', { recursive: true, force: true });
rmSync('dist', { recursive: true, force: true });
// v0.44.2: se tsc non è installato globalmente (es. Windows) si usa la versione fissata via npx
let tsc = 'tsc';
try { execSync('tsc -v', { stdio: 'ignore' }); } catch (_) { tsc = 'npx -y -p typescript@5.6.3 tsc'; }
execSync(tsc + ' -p tsconfig.json', { stdio: 'inherit' });

// 27/11: fine riga sempre LF (su Windows tsc e i checkout CRLF aggiungevano ~1 KB gzip: il PC misurava un app.js diverso da quello pubblicato)
const lf = s => s.replace(/\r\n?/g, '\n');
const js = readdirSync('build-tmp').filter(f => f.endsWith('.js')).sort()
  .map(f => lf(readFileSync('build-tmp/' + f, 'utf8'))).join('\n');
const app = '"use strict";\n' + js.replace(/^"use strict";\n/gm, '');
// v0.59.2: src/su-richiesta/*.ts → strumenti-quiz.js, caricato solo al primo uso (conStrumentiQuiz); stessi controlli di tipo
// Motore unificato (divisione del chunk): il percorso di studio (Studia ora, fine quiz, concetti, padronanza, IndicePagine, Copertura)
// va in motore-studio.js e non usa nulla della creazione; strumenti-quiz.js (Centro, coda, prompt, validatore) lo richiede caricato prima.
const MOTORE = ['07-componiquiz.js', '07-concetti.js', '07-copertura.js', '07-finequiz.js', '07-finequizui.js', '07-indicepagine.js', '07-motorestudio.js', '07-padronanzaui.js', '07-sessionestudio.js', '07-studiaoraui.js', '07-verificaconcetti.js'];
const unisci = fs => '"use strict";\n' + fs.map(f => lf(readFileSync('build-tmp/su-richiesta/' + f, 'utf8'))).join('\n').replace(/^"use strict";\n/gm, '');
const suRichiesta = readdirSync('build-tmp/su-richiesta').filter(f => f.endsWith('.js')).sort();
for (const f of MOTORE) if (!suRichiesta.includes(f)) throw new Error('build: modulo del motore mancante ' + f);
const motore = unisci(suRichiesta.filter(f => MOTORE.includes(f)));
const AIUTI = ['07-aiuti.js'];
const SUONI = ['07-suoni.js'];   // D2 (03/12): suoni di pannelli, quiz e traguardi, al primo suono
const CONSERVATI = ['07-conservati.js'];
const PREPARAZIONE = ['07-preparazione.js'];
const preparazione = unisci(PREPARAZIONE);
const PILOTA = ['07-quizpilota.js'];   // D3 (03/12): pilota del quiz, dietro «Nuovo aspetto (prova)»
const OGGIPILOTA = ['07-oggipilota.js'];   // D4 (03/12): pilota di Oggi, stesso interruttore
const CARTEPILOTA = ['07-cartepilota.js'];   // D5.1 (03/12): pilota delle Flashcard, caricato da oggi-pilota al primo ripasso
const CALPILOTA = ['07-calpilota.js'];   // D5.2 (03/12): pilota di Piani e Calendario, caricato da oggi-pilota
const APPUNTIPILOTA = ['07-appuntipilota.js'];   // D5.4 (03/12): pilota degli Appunti, caricato da oggi-pilota all'apertura di un appunto
const PROGPILOTA = ['07-progpilota.js'];   // D5.6 (03/12): pilota di Statistiche, caricato da oggi-pilota
const SETPILOTA = ['07-setpilota.js'];   // D5.7 (03/12): pilota delle Impostazioni, caricato da oggi-pilota
const SESSIONE = ['07-quizsessione.js', '07-risultatoquiz.js', '07-unita.js'];
const CONFIGURAQUIZ = ['07-configuraquiz.js'];
const CALCOLATRICE = ['07-calcolatrice.js'];   // v0.72: calcolatrice a tasti del quiz, al primo «Calcolo»
const configuraQuiz = unisci(CONFIGURAQUIZ);
const RIPASSOCARTE = ['07-ripassocarte.js'];   // 28/11: ripasso su misura delle flashcard (A129–A133, A140), al primo uso
const FONTI = ['07-mappapagine.js', '07-fontistudio.js', '07-fontistudioui.js'];
const fonti = unisci(FONTI);
const FONTIINDICE=['07-fontiindiceui.js'];
const PROFILOSTUDIO=['07-profilostudio.js'];   // D19 (06/12): profilo di studio a schede, al primo piano o a «Modifica»
const CREA=['07-crea.js'], QUIZPIANO=['07-quizpiano.js'], CERVELLO=['07-cervelloquiz.js'];   // 04/12 motore unico: scrittura e revisione dei quiz, al primo «Genera»   // 03/12: «Quiz» del piano nel nuovo aspetto, al primo tocco
const _CREA_NOTA=0;   // 03/12 (fase C): foglio unico «＋ Crea» (quiz, flashcard, appunti), al primo tocco
const MAPPAPIANO=['07-mappapiano.js'];
const PROGRAMMAPIANO=['07-programmapiano.js'], PIANOCLASSICO=['07-pianoclassico.js'];   // 04/12: vecchio corso dall'indice, fuori da app.js
const ADATTAPIANO=['07-adattapiano.js'];
const PIANOCREA=['07-pianocrea.js'];   // 08/12 (peso di app.js): wizard «✨ Crea Piano Intelligente», al primo tocco
const GENERATOREUI=['07-generatoreui.js'];
const ASSISTENTE=['07-assistenteai.js'];   // 06/12 (peso di app.js): assistente AI della home, al primo invio dal campo di Oggi
const PROGRESSI=['07-progressi.js'];   // 09/12 (peso di app.js): «Punti deboli» di Statistiche, all'apertura della vista
const TABELLE=['07-tabelleui.js'];   // 09/12 (peso di app.js): editor delle tabelle, all'apertura di Studio › Tabelle
const ICS=['07-ics.js'];   // 08/12 (U-013, peso di app.js): import ed export .ics, al primo uso
const BACKUP=['07-backup.js'];   // 06/12 (U-007): esportazione con immagini e importazione con scelta, al primo tocco   // 06/12: procedura guidata del generatore di piani, al primo «Uso le schede»
const OCRPDF=['07-ocrpdf.js'], INDICELIBRO=['07-indicelibro.js'], DIAGNOSIINDICE=['07-diagnosiindice.js'], BIBLIOTECA=['07-biblioteca.js'], BIBLIOTECAUI=['07-bibliotecaui.js'], BIBLIOTECAPAGINA=['07-bibliotecapagina.js'], LETTORE=['07-lettore.js'];   // 03/12 tappa 2: lettore dei PDF della Biblioteca   // v0.73: foglio e gestione file della Biblioteca, all'apertura del foglio   // 03/12 (C1): Biblioteca local-first, da «Crea piano»   // 03/12 (B3): OCR ita+eng dei PDF scansionati, solo se un PDF non ha testo   // 03/12: ore e livello del piano, ricalcolo e timer → piano, al primo uso   // A3 (02/12): programma d'esame → indice, solo se il campo è compilato   // 02/12: struttura e mappatura del piano AI (indice come mappa), al primo «Crea Piano»
const fontiIndice=unisci(FONTIINDICE);
const FONTIDRIVE=['07-fontistudiodrive.js'];
const fontiDrive=unisci(FONTIDRIVE);
const VERIFICASTUDIO=['07-qualitafontestudio.js','07-studioverificaui.js'];
const verificaStudio=unisci(VERIFICASTUDIO);
const SESSIONESTUDIOUI = ['07-sessionestudioui.js'];
const sessioneStudioUI = unisci(SESSIONESTUDIOUI);
const sessione = unisci(suRichiesta.filter(f => SESSIONE.includes(f)));
const AUDIO = ['07-audio.js'];   // 27/11: lezione audio, caricata al primo uso (lezioneAudio)
const audio = unisci(suRichiesta.filter(f => AUDIO.includes(f)));   // codice tolto dall'interfaccia: controllato da tsc, mai pubblicato   // redesign blocco 5: aiuti contestuali, caricati dopo il disegno di Oggi e Studio
const aiuti = unisci(suRichiesta.filter(f => AIUTI.includes(f)));
const extra = unisci(suRichiesta.filter(f => !MOTORE.includes(f) && !AIUTI.includes(f) && !SUONI.includes(f) && !CONSERVATI.includes(f) && !PREPARAZIONE.includes(f) && !AUDIO.includes(f) && !SESSIONE.includes(f) && !RIPASSOCARTE.includes(f) && !FONTI.includes(f) && !FONTIINDICE.includes(f) && !MAPPAPIANO.includes(f) && !PROGRAMMAPIANO.includes(f) && !PIANOCLASSICO.includes(f) && !ADATTAPIANO.includes(f) && !PIANOCREA.includes(f) && !TABELLE.includes(f) && !GENERATOREUI.includes(f) && !ASSISTENTE.includes(f) && !BACKUP.includes(f) && !ICS.includes(f) && !PROGRESSI.includes(f) && !OCRPDF.includes(f) && !BIBLIOTECA.includes(f) && !INDICELIBRO.includes(f) && !DIAGNOSIINDICE.includes(f) && !BIBLIOTECAUI.includes(f) && !BIBLIOTECAPAGINA.includes(f) && !LETTORE.includes(f) && !FONTIDRIVE.includes(f) && !VERIFICASTUDIO.includes(f) && !SESSIONESTUDIOUI.includes(f) && !CONFIGURAQUIZ.includes(f) && !CALCOLATRICE.includes(f) && !CREA.includes(f) && !PROFILOSTUDIO.includes(f) && !CERVELLO.includes(f) && !QUIZPIANO.includes(f) && !PILOTA.includes(f) && !OGGIPILOTA.includes(f) && !CARTEPILOTA.includes(f) && !CALPILOTA.includes(f) && !APPUNTIPILOTA.includes(f) && !PROGPILOTA.includes(f) && !SETPILOTA.includes(f)));

mkdirSync('dist');
cpSync('public', 'dist', { recursive: true });
// R21 U-170 (08/12): l'id della build entra anche in app.js (BUILD), così l'app riconosce un worker identico al suo
const versione = Date.now().toString(36);
if (app.split('__BUILD__').length !== 2) throw new Error('app.js: segnaposto __BUILD__ assente o ripetuto');
writeFileSync('dist/app.js', app.replace('__BUILD__', versione));
writeFileSync('dist/motore-studio.js', motore);
writeFileSync('dist/strumenti-quiz.js', extra);
writeFileSync('dist/aiuti.js', aiuti);
writeFileSync('dist/suoni.js', unisci(SUONI));
writeFileSync('dist/lezioni-audio.js', audio);
writeFileSync('dist/quiz-sessione.js', sessione);
writeFileSync('dist/quiz-configura.js', configuraQuiz);
writeFileSync('dist/quiz-calcolatrice.js', unisci(CALCOLATRICE));
writeFileSync('dist/quiz-pilota.js', unisci(PILOTA));
writeFileSync('dist/oggi-pilota.js', unisci(OGGIPILOTA));
writeFileSync('dist/carte-pilota.js', unisci(CARTEPILOTA));
writeFileSync('dist/cal-pilota.js', unisci(CALPILOTA));
writeFileSync('dist/appunti-pilota.js', unisci(APPUNTIPILOTA));
writeFileSync('dist/prog-pilota.js', unisci(PROGPILOTA));
writeFileSync('dist/set-pilota.js', unisci(SETPILOTA));
writeFileSync('dist/carte-ripasso.js', unisci(suRichiesta.filter(f => RIPASSOCARTE.includes(f))));
writeFileSync('dist/fonti-studio.js', fonti);
writeFileSync('dist/fonti-drive.js', fontiDrive);
writeFileSync('dist/fonti-indice.js', fontiIndice);
writeFileSync('dist/piano-mappa.js', unisci(MAPPAPIANO));
writeFileSync('dist/piano-programma.js', unisci(PROGRAMMAPIANO));
writeFileSync('dist/piano-classico.js', unisci(PIANOCLASSICO));
writeFileSync('dist/piano-adatta.js', unisci(ADATTAPIANO));
writeFileSync('dist/piano-crea.js', unisci(PIANOCREA));
writeFileSync('dist/generatore-ui.js', unisci(GENERATOREUI));
writeFileSync('dist/assistente.js', unisci(ASSISTENTE));
writeFileSync('dist/backup.js', unisci(BACKUP));
writeFileSync('dist/ics.js', unisci(ICS));
writeFileSync('dist/progressi.js', unisci(PROGRESSI));
writeFileSync('dist/tabelle.js', unisci(TABELLE));
writeFileSync('dist/ocr-pdf.js', unisci(OCRPDF));
writeFileSync('dist/biblioteca.js', unisci(BIBLIOTECA));
writeFileSync('dist/indice-libro.js', unisci(INDICELIBRO));   // 04/12: indice ad argomenti (Biblioteca, Strumenti quiz)
writeFileSync('dist/diagnosi-indice.js', unisci(DIAGNOSIINDICE));   // 04/12: «Ripara errori» dell'indice, al primo uso
writeFileSync('dist/biblioteca-ui.js', unisci(BIBLIOTECAUI));
writeFileSync('dist/biblioteca-pagina.js', unisci(BIBLIOTECAPAGINA));
writeFileSync('dist/lettore.js', unisci(LETTORE));
writeFileSync('dist/crea.js', unisci(CREA));
writeFileSync('dist/profilo-studio.js', unisci(PROFILOSTUDIO));
writeFileSync('dist/quiz-piano.js', unisci(QUIZPIANO));
writeFileSync('dist/quiz-cervello.js', unisci(CERVELLO));
writeFileSync('dist/studio-verifica.js', verificaStudio);
writeFileSync('dist/sessione-studio.js', sessioneStudioUI);
writeFileSync('dist/preparazione.js', preparazione);
// R21 U-049 (08/12): l'elenco dei file del worker si genera da dist/ (prima era scritto a mano in public/sw.js).
// Fuori, dichiarati: il worker stesso, .nojekyll, l'anteprima in un file, piano-classico.js (mai caricato dall'app), la licenza dei font.
const FUORI_DAL_WORKER = new Set(['sw.js', '.nojekyll', 'anteprima.html', 'piano-classico.js', 'font/OFL.txt']);
const fileWorker = ['./', ...readdirSync('dist').filter(f => statSync('dist/' + f).isFile()),
  ...['icone', 'font'].flatMap(d => readdirSync('dist/' + d).map(f => d + '/' + f))].filter(f => !FUORI_DAL_WORKER.has(f)).sort();
const versioneApp = (readFileSync('src/09-main.ts', 'utf8').match(/const VERSIONE = '([^']+)'/) || [])[1];
if (!versioneApp) throw new Error('VERSIONE non trovata in src/09-main.ts');
writeFileSync('dist/sw.js', readFileSync('public/sw.js', 'utf8').replaceAll('__VERSIONE__', versione).replaceAll('__APP__', versioneApp)
  .replace("['__FILE__']", JSON.stringify(fileWorker)));   // v0.56.2: tutte le occorrenze (prima restava il segnaposto)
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

// Anteprima in un solo file: niente manifest/service worker.
const html = readFileSync('public/index.html', 'utf8')
  .replace(/<!--PWA-->[\s\S]*?<!--\/PWA-->\n/, '')
  .replace('<link rel="stylesheet" href="style.css">', () => '<style data-quiz-sessione>\n' + readFileSync('public/style.css', 'utf8') + '\n' + readFileSync('public/quiz-sessione.css', 'utf8') + '</style>')
  .replace('<script src="app.js"></script>', () => '<script>\n' + (app + '\n' + motore + '\n' + extra + '\n' + aiuti + '\n' + unisci(SUONI) + '\n' + audio + '\n' + sessione + '\n' + configuraQuiz + '\n' + fonti + '\n' + fontiDrive + '\n' + sessioneStudioUI + '\n' + verificaStudio + '\n' + preparazione + '\n' + fontiIndice + '\n' + unisci(ASSISTENTE)).replace(/<\/script/g, '<\\/script') + '</script>');
// R6 U-040: l'anteprima ha tutto il codice in un <script> inline, quindi (solo qui, file di prova locale) torna 'unsafe-inline'
writeFileSync('dist/anteprima.html', html.replace("script-src 'self' ", "script-src 'self' 'unsafe-inline' "));
rmSync('build-tmp', { recursive: true, force: true });
console.log('OK: dist/ pronta (cache ' + versione + ', app.js ' + Math.round(app.length / 1024) + ' kB)');
