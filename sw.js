// Service worker: tiene in cache i file dell'app per aprirla offline.
// mxu5a7yn viene sostituita da build.mjs: a ogni build la cache si rinnova.
const CACHE = 'imc-mxu5a7yn';
// R21 U-170 (08/12): 0.90.0 = versione dell'app (VERSIONE in src/09-main.ts), per l'etichetta «v0.83.0 → v0.84.0».
const APP = '0.90.0';
// R21 U-049 (08/12): l'elenco è generato da build.mjs (tutti i file di dist/ meno le esclusioni dichiarate lì), non più a mano.
const FILE = ["./","ai-claude.js","aiuti.js","app.js","appunti-pilota.js","archivio-quiz.js","artefatto.js","assistente.js","backup.js","biblioteca-appunti.js","biblioteca-pagina.js","biblioteca-ui.js","biblioteca.js","cal-pilota.js","carte-pilota.js","carte-ripasso.js","copia-pdf.js","crea.js","diagnosi-indice.js","drive-pwa.js","editor-scheda.js","esercizi.js","figure-libro.js","font/atkinson-hyperlegible-next-latin-400-normal.woff2","font/atkinson-hyperlegible-next-latin-500-normal.woff2","font/atkinson-hyperlegible-next-latin-600-normal.woff2","font/newsreader-latin-500-normal.woff2","fonti-drive.js","fonti-indice.js","fonti-studio.js","generatore-ui.js","giornata.js","icone/icona-180.png","icone/icona-192.png","icone/icona-512.png","icone/icona-maskable.png","ics-piano.js","ics.js","index.html","indice-libro.js","indice-segnalibri.js","lettore-file.js","lettore.js","lezione-voce.js","lezione.js","lezioni-audio.js","manifest.webmanifest","mano-editor.js","mappa-concetti.js","mappa-libro.js","mappe-editor.js","mappe-mano.js","mappe-revisione.js","mappe.js","mascotte.js","motore-studio.js","ocr-pdf.js","oggi-pilota.js","pagina-libro.js","pdf-pezzi.js","piano-adatta.js","piano-crea.js","piano-mappa.js","piano-programma.js","preparazione.js","profilo-studio.js","prog-pilota.js","progressi.js","proteggi.js","quiz-calcolatrice.js","quiz-cantiere.js","quiz-cervello.js","quiz-configura.js","quiz-estrai.js","quiz-fatti.js","quiz-foto.js","quiz-host.html","quiz-perche.js","quiz-piano.js","quiz-pilota.js","quiz-sessione.css","quiz-sessione.js","richiamo.js","rimbalzo.js","rituali.js","sessione-studio.js","set-pilota.js","spazio.js","strumenti-quiz.js","studio-verifica.js","style.css","suoni.js","tabelle.js","tour.js","unione.js","uso.js","vento.js","voce-studio.js","voci-locali.js","voci/COPYING.txt","voci/README.md","voci/espeak-worker.js","wind-anello.png","wind.png"];

// 05/12 (intervento 8): pdf.js è nell'app (lib/pdfjs-<versione>/, file che non cambiano mai): cache «imc-lib» separata,
// così non si riscarica (1,4 MB) a ogni nuova versione dell'app.
const PDFJS = ['pdf.min.js', 'pdf.worker.min.js'].map(f => new URL('lib/pdfjs-3.11.174/' + f, self.location).href);
self.addEventListener('install', e => {
  // v0.50: niente skipWaiting qui: la nuova versione aspetta il tocco su «Aggiorna» (messaggio 'salta').
  // v0.57: cache 'reload' = mai dalla cache HTTP del browser (eviterebbe file vecchi nella nuova versione)
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILE.map(f => new Request(f, { cache: 'reload' })))));
  // pdf.js: se il download non riesce l'install non deve fallire (si riprova al primo uso).
  caches.open('imc-lib').then(c => Promise.all(PDFJS.map(u => c.match(u).then(r => r || c.add(u)).catch(() => {})))).catch(() => {});
});
self.addEventListener('message', e => {
  if (e.data === 'salta') self.skipWaiting();
  // v0.58.5 (B1): l'app chiede la versione del worker in attesa per non proporre un aggiornamento identico
  // R21 U-170: «app+build» (es. 0.84.0+mxdzg00m): l'app mostra la prima parte e confronta la seconda con la sua build
  if (e.data === 'versione?' && e.ports && e.ports[0]) e.ports[0].postMessage(APP + '+' + CACHE.slice(4));
});
self.addEventListener('activate', e => {
  // R21 U-049 (08/12): si cancellano solo le cache delle versioni vecchie dell'app («imc-» + id della build, 8+ caratteri senza trattini).
  // Prima si cancellava tutto tranne imc-pdf e imc-lib: anche il testo estratto dai PDF (imc-testo-pdf) a ogni aggiornamento.
  e.waitUntil(caches.keys().then(nomi => Promise.all(nomi.filter(n => n !== CACHE && /^imc-[a-z0-9]{8,}$/.test(n)).map(n => caches.delete(n)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  // Solo i file dell'app (stessa origine, GET). Le chiamate a Google non passano dalla cache.
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  // lib/ (pdf.js e, da R6 U-043, Tesseract 5.1.1): cartelle con la versione nel nome, file immutabili → prima dalla cache «imc-lib».
  // Tesseract (12,7 MB) non è nella lista dell'installazione: entra in cache al primo OCR.
  if (url.pathname.includes('/lib/')) {
    e.respondWith(caches.open('imc-lib').then(c => c.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request).then(n => { if (n.ok) c.put(e.request, n.clone()); return n; }))));
    return;
  }
  // R21 K-09 + U-180 (08/12): una sola versione dell'app per volta. I file della versione arrivano dalla SUA cache (riempita
  // solo all'installazione), anche a caldo e su rete lenta; la versione nuova entra con «Aggiorna». Prima: «rete prima» con 4 s di
  // pazienza, che mescolava file nuovi e vecchi e salvava i nuovi nella cache della versione vecchia.
  const dallaCache = () => caches.open(CACHE).then(c => c.match(e.request, { ignoreSearch: true }));
  // v0.37: i dati di studio (banca domande, pacchetti) si aprono subito dalla cache e si aggiornano in sottofondo: l'unico posto che scrive.
  if (url.pathname.includes('/studio/')) {
    const rete = fetch(e.request).then(r => { if (r && r.ok) { const copia = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copia)); } return r; });
    e.respondWith(dallaCache().then(r => r || rete));
    e.waitUntil(rete.catch(() => null));
    return;
  }
  // K-09: il ripiego su index.html solo per una navigazione: un .js che manca, offline, riceve un errore di rete, non una pagina HTML
  if (e.request.mode === 'navigate') {
    e.respondWith(dallaCache().then(r => r || fetch(e.request).catch(() => caches.open(CACHE).then(c => c.match('index.html')))));
    return;
  }
  e.respondWith(dallaCache().then(r => r || fetch(e.request)));
});
