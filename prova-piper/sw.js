// P0 (20/12/2026) — service worker della sola pagina di prova (ambito /prova-piper/). Non è il worker dell'app (public/sw.js).
// Tiene solo la pagina e worker.js (dalla rete se c'è, altrimenti dalla cache). Voce e motore li conserva worker.js nella sua cache.
const CACHE = 'prova-piper-file-1';
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(CACHE).then(c => c.addAll(['./', 'worker.js']))); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  const nostro = u.origin === location.origin && u.pathname.startsWith(new URL(self.registration.scope).pathname);
  if (!nostro) return;
  e.respondWith(caches.open(CACHE).then(async c => {
    const r = await c.match(e.request, { ignoreSearch: true });
    try { const n = await fetch(e.request); if (n.ok) c.put(e.request, n.clone()); return n; }
    catch (err) { if (r) return r; throw err; }
  }));
});
