// Service worker: tiene in cache i file dell'app per aprirla offline.
// myemwuom viene sostituita da build.mjs: a ogni build la cache si rinnova.
const CACHE = 'imc-myemwuom';
// R21 U-170 (08/12): 0.90.0 = versione dell'app (VERSIONE in src/09-main.ts), per l'etichetta «v0.83.0 → v0.84.0».
const APP = '0.90.0';
// R21 U-049 (08/12): l'elenco è generato da build.mjs (tutti i file di dist/ meno le esclusioni dichiarate lì), non più a mano.
const FILE = ["./","ai-claude.js","aiuti.js","app.js","appunti-pilota.js","archivio-quiz.js","argomento-rami.js","artefatto.js","assistente.js","audio-dividi.js","audio-drive.js","backup.js","biblioteca-appunti.js","biblioteca-pagina.js","biblioteca-rami.js","biblioteca-ui.js","biblioteca-viste.js","biblioteca.js","cal-pilota.js","calendario-rami.js","carte-pilota.js","carte-ripasso.js","cartelle-viste.js","cartelle.js","chiedi-lezione.js","coda-rami.js","copia-pdf.js","correggi.js","crea-rami.js","crea.js","diagnosi-indice.js","domande-ai.js","drive-pwa.js","editor-scheda.js","esito.js","figura-voce.js","figure-libro.js","finequiz-rami.js","fonti-drive.js","fonti-indice.js","fonti-studio.js","giornata.js","home-nuova.js","ics-piano.js","ics.js","importa-quiz.js","impostazioni-rami.js","index.html","indice-libro.js","indice-segnalibri.js","legami.js","leggio.js","lettore-file.js","lettore.js","lezione-voce.js","lezione.js","lezioni-audio.js","libro-piano.js","manifest.webmanifest","mano-disegno.js","mano-editor.js","mappa-concetti.js","mappa-libro.js","mappe-editor.js","mappe-mano.js","mappe-revisione.js","mappe.js","mascotte.js","motore-piano.js","motore-studio.js","ocr-pdf.js","oggi-pilota.js","pagina-libro.js","pdf-pezzi.js","piano-adatta.js","piano-crea.js","piano-mappa.js","piano-programma.js","piano-schede.js","posto.js","prepara-tutti.js","preparazione.js","profilo-studio.js","prog-pilota.js","progressi.js","pronuncia.js","proteggi.js","quiz-calcolatrice.js","quiz-cantiere.js","quiz-cervello.js","quiz-collega.js","quiz-configura.js","quiz-creato.js","quiz-estrai.js","quiz-fatti.js","quiz-foto.js","quiz-host.html","quiz-perche.js","quiz-piano.js","quiz-pilota.js","quiz-problemi.js","quiz-scrivi.js","quiz-sessione.css","quiz-sessione.js","rami-voci.js","rami.js","registrazioni.js","ricalcola.js","richiamo.js","rimbalzo.js","ripresi.js","rituali.js","scegli-argomenti.js","sessione-studio.js","set-pilota.js","simula-piano.js","spazio.js","strumenti-quiz.js","studio-nuovo.js","studio-rami.js","studio-verifica.js","style.css","suoni.js","taratura.js","testi-rami.js","testo-wind.js","tour.js","trascina.js","unione.js","uso.js","vento.js","voce-studio.js","voci-locali.js","wind-anello.png","wind-aspetto.js","wind-rami.js","wind.png"];
// Audit 17/12 n. 16 (19/12): icone e font (V1, 20/12: senza le voci eSpeak) → impronta del contenuto (generato da build.mjs). Stanno nella cache «imc-statici»,
// che sopravvive alle versioni: a ogni versione si scaricano solo i file con un'impronta nuova (prima: 3,0 MB ogni volta).
const STATICI = {"font/atkinson-hyperlegible-next-latin-400-normal.woff2":"5cb240a4d99a","font/atkinson-hyperlegible-next-latin-500-normal.woff2":"f5243b80fbca","font/atkinson-hyperlegible-next-latin-600-normal.woff2":"828f4525c741","font/newsreader-latin-500-normal.woff2":"5613e2fc8377","icone/icona-180.png":"6414a54a3d44","icone/icona-192.png":"19cecd2ef896","icone/icona-512.png":"8a2386dde786","icone/icona-maskable.png":"45784360091c"};
const chiaveStatico = p => new URL(p + '?h=' + STATICI[p], self.location).href;
// v0.37 → 19/12: la banca quiz (/studio/) in una cache sua, conservata fra le versioni (prima si riscaricava dopo ogni «Aggiorna»).
const STUDIO = 'imc-studio';

// 05/12 (intervento 8): pdf.js è nell'app (lib/pdfjs-<versione>/, file che non cambiano mai): cache «imc-lib» separata,
// così non si riscarica (1,4 MB) a ogni nuova versione dell'app.
const PDFJS = ['pdf.min.js', 'pdf.worker.min.js'].map(f => new URL('lib/pdfjs-3.11.174/' + f, self.location).href);
self.addEventListener('install', e => {
  // v0.50: niente skipWaiting qui: la nuova versione aspetta il tocco su «Aggiorna» (messaggio 'salta').
  // v0.57: cache 'reload' = mai dalla cache HTTP del browser (eviterebbe file vecchi nella nuova versione)
  // Gli statici: solo quelli che mancano con questa impronta. Se uno non si scarica l'installazione fallisce, come per FILE.
  const statici = caches.open('imc-statici').then(c => Promise.all(Object.keys(STATICI).map(p => c.match(chiaveStatico(p)).then(r => r ||
    fetch(new Request(p, { cache: 'reload' })).then(n => { if (!n.ok) throw new Error(p + ': ' + n.status); return c.put(chiaveStatico(p), n); })))));
  e.waitUntil(Promise.all([caches.open(CACHE).then(c => c.addAll(FILE.map(f => new Request(f, { cache: 'reload' })))), statici]));
  // pdf.js: se il download non riesce l'install non deve fallire (si riprova al primo uso).
  caches.open('imc-lib').then(c => Promise.all(PDFJS.map(u => c.match(u).then(r => r || c.add(u)).catch(() => {})))).catch(() => {});
});
self.addEventListener('message', e => {
  if (e.data === 'salta') self.skipWaiting();
  // 23/12: aggiornamento automatico solo se questa è l'unica finestra dell'app; altrimenti si ricaricherebbe anche l'altra, magari a metà di un testo
  if (e.data === 'salta-se-solo') e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(l => l.length < 2 ? self.skipWaiting() : e.ports[0] && e.ports[0].postMessage('no')));
  // v0.58.5 (B1): l'app chiede la versione del worker in attesa per non proporre un aggiornamento identico
  // R21 U-170: «app+build» (es. 0.84.0+mxdzg00m): l'app mostra la prima parte e confronta la seconda con la sua build
  if (e.data === 'versione?' && e.ports && e.ports[0]) e.ports[0].postMessage(APP + '+' + CACHE.slice(4));
});
self.addEventListener('activate', e => {
  // R21 U-049 (08/12): si cancellano solo le cache delle versioni vecchie dell'app («imc-» + id della build, 8+ caratteri senza trattini).
  // Prima si cancellava tutto tranne imc-pdf e imc-lib: anche il testo estratto dai PDF (imc-testo-pdf) a ogni aggiornamento.
  // «imc-statici» (7 lettere) e «imc-studio» (6) non rientrano nel filtro: restano. Degli statici si tolgono solo le impronte vecchie.
  const valide = new Set(Object.keys(STATICI).map(chiaveStatico));
  const pota = caches.open('imc-statici').then(c => c.keys().then(k => Promise.all(k.filter(r => !valide.has(r.url)).map(r => c.delete(r)))));
  e.waitUntil(Promise.all([caches.keys().then(nomi => Promise.all(nomi.filter(n => n !== CACHE && /^imc-[a-z0-9]{8,}$/.test(n)).map(n => caches.delete(n)))), pota]).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  // Solo i file dell'app (stessa origine, GET). Le chiamate a Google non passano dalla cache.
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  // lib/ (pdf.js e, da R6 U-043, Tesseract 5.1.1): cartelle con la versione nel nome, file immutabili → prima dalla cache «imc-lib».
  // Tesseract (12,7 MB) non è nella lista dell'installazione: entra in cache al primo OCR.
  // Statici (icone, font): dalla cache «imc-statici» con l'impronta di questa versione; se manca, dalla rete.
  const rel = decodeURIComponent(url.pathname.slice(new URL(self.registration.scope).pathname.length));
  if (Object.prototype.hasOwnProperty.call(STATICI, rel)) {
    e.respondWith(caches.open('imc-statici').then(c => c.match(chiaveStatico(rel))).then(r => r || fetch(e.request)));
    return;
  }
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
    const rete = fetch(e.request).then(r => { if (r && r.ok) { const copia = r.clone(); caches.open(STUDIO).then(c => c.put(e.request, copia)); } return r; });
    e.respondWith(caches.open(STUDIO).then(c => c.match(e.request, { ignoreSearch: true })).then(r => r || rete));
    e.waitUntil(rete.catch(() => null));
    return;
  }
  // N34 (24/12): un modulo si dà solo alla pagina della stessa build (?v=…&b=build). A una pagina più vecchia di questo worker si risponde con la
  // firma di qui (caricaChunk propone di ricaricare); alle app uscite prima, che non mandano b, con l'avviso già pronto. Pagina più nuova → rete.
  const qui = CACHE.slice(4), b = url.searchParams.get('b') || '';
  if (url.searchParams.has('v') && b < qui) {
    e.respondWith(new Response(b ? 'IB="' + qui.slice(-4) + '"' : 'avviso("L’app si è aggiornata: ricaricala per aprire questa parte.",12000,void 0,[{testo:"Ricarica",fn:()=>location.reload()}])', { headers: { 'content-type': 'text/javascript; charset=utf-8' } }));
    return;
  }
  if (b > qui) return;
  // K-09: il ripiego su index.html solo per una navigazione: un .js che manca, offline, riceve un errore di rete, non una pagina HTML
  if (e.request.mode === 'navigate') {
    e.respondWith(dallaCache().then(r => r || fetch(e.request).catch(() => caches.open(CACHE).then(c => c.match('index.html')))));
    return;
  }
  e.respondWith(dallaCache().then(r => r || fetch(e.request)));
});
