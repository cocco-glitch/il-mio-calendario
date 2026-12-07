// Service worker: tiene in cache i file dell'app per aprirla offline.
// __VERSIONE__ viene sostituita da build.mjs: a ogni build la cache si rinnova.
const CACHE = 'imc-__VERSIONE__';
const FILE = ['./', 'index.html', 'quiz-host.html', 'style.css', 'app.js', 'motore-studio.js', 'strumenti-quiz.js', 'quiz-cervello.js', 'aiuti.js', 'suoni.js', 'lezioni-audio.js', 'fonti-studio.js', 'fonti-drive.js', 'fonti-indice.js', 'piano-mappa.js', 'piano-programma.js', 'piano-adatta.js', 'generatore-ui.js', 'assistente.js', 'backup.js', 'ocr-pdf.js', 'biblioteca.js', 'indice-libro.js', 'diagnosi-indice.js', 'lettore.js', 'biblioteca-ui.js', 'biblioteca-pagina.js', 'crea.js', 'profilo-studio.js', 'quiz-piano.js', 'studio-verifica.js', 'sessione-studio.js', 'preparazione.js', 'quiz-sessione.js', 'quiz-configura.js', 'quiz-calcolatrice.js', 'quiz-pilota.js', 'oggi-pilota.js', 'carte-pilota.js', 'cal-pilota.js', 'appunti-pilota.js', 'prog-pilota.js', 'set-pilota.js', 'quiz-sessione.css', 'carte-ripasso.js', 'manifest.webmanifest', 'icone/icona-180.png', 'icone/icona-192.png', 'icone/icona-512.png', 'font/atkinson-hyperlegible-next-latin-400-normal.woff2', 'font/atkinson-hyperlegible-next-latin-700-normal.woff2'];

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
  if (e.data === 'versione?' && e.ports && e.ports[0]) e.ports[0].postMessage(CACHE.slice(4));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(nomi => Promise.all(nomi.filter(n => n !== CACHE && n !== 'imc-pdf' && n !== 'imc-lib').map(n => caches.delete(n)))).then(() => self.clients.claim()));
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
  // v0.37: i dati di studio (banca domande, pacchetti) si aprono subito dalla cache e si aggiornano
  // in sottofondo; il resto è «rete prima» ma con 4 s di pazienza, poi cache (rete lenta = app non bloccata).
  const salva = (r) => { if (r && r.ok) { const copia = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copia)); } return r; };
  const dallaCache = () => caches.match(e.request, { ignoreSearch: true });
  if (url.pathname.includes('/studio/')) {
    const rete = fetch(e.request).then(salva);
    e.respondWith(dallaCache().then(r => r || rete));
    e.waitUntil(rete.catch(() => null));
    return;
  }
  const rete = fetch(e.request).then(salva);
  const attesa = new Promise(ok => setTimeout(ok, 4000)).then(dallaCache).then(r => r || rete);
  e.respondWith(Promise.race([rete, attesa]).catch(() => dallaCache().then(r => r || caches.match('index.html'))));
});
