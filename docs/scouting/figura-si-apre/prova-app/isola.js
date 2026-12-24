// Prima dell'app: la prova non deve leggere, scrivere né sentire il calendario vero, neanche aperto in un'altra scheda della stessa origine (non è verificato
// che due artefatti dello stesso account abbiano origini diverse). Archivi, canale e lucchetti prendono un nome loro, le impostazioni stanno in memoria, di Claude
// resta solo la voce. La rete la chiude la CSP (prepara.mjs). Controllo: test/prova_isolata.py. Un passaggio nuovo fra schede nell'app va aggiunto qui.
(() => { try {
  const n = x => 'prova-figure:' + x, metti = (o, k, value) => Object.defineProperty(o, k, { configurable: true, writable: true, value });
  // database e copie: nomi loro; gli elenchi e le ricerche senza nome non mostrano niente
  const F = IDBFactory.prototype, apri = F.open, togli = F.deleteDatabase;
  F.open = function (x, ...v) { return apri.call(this, n(x), ...v); }; F.deleteDatabase = function (x) { return togli.call(this, n(x)); }; F.databases = async () => [];
  if (window.CacheStorage) { const C = CacheStorage.prototype, { open, delete: via, has } = C; C.open = function (x) { return open.call(this, n(x)); }; C.delete = function (x) { return via.call(this, n(x)); }; C.has = function (x) { return has.call(this, n(x)); }; C.keys = async () => []; C.match = async () => undefined; }
  // impostazioni in memoria; gli eventi di quelle vere, scritte da un'altra scheda, si fermano qui
  const finto = () => { const m = new Map(), base = { getItem: k => m.has(String(k)) ? m.get(String(k)) : null, setItem: (k, v) => { m.set(String(k), String(v)); }, removeItem: k => { m.delete(String(k)); }, clear: () => m.clear(), key: i => [...m.keys()][i] ?? null };
    return new Proxy(base, { get: (t, k) => k === 'length' ? m.size : k in t ? t[k] : m.get(k), set: (t, k, v) => { m.set(k, String(v)); return true; }, has: (t, k) => m.has(k) || k in t, deleteProperty: (t, k) => { m.delete(k); return true; }, ownKeys: () => [...m.keys()], getOwnPropertyDescriptor: (t, k) => m.has(k) ? { value: m.get(k), enumerable: true, configurable: true, writable: true } : undefined }); };
  for (const k of ['localStorage', 'sessionStorage']) { const v = finto(); Object.defineProperty(window, k, { configurable: true, get: () => v }); }
  addEventListener('storage', e => e.stopImmediatePropagation(), true);
  // canale fra schede e lucchetti (rilievo di D, 24/12: di qui la lezione finta finiva nei dati veri)
  const B = window.BroadcastChannel; if (B) metti(window, 'BroadcastChannel', class extends B { constructor(x) { super(n(x)); } });
  if (window.LockManager) { const L = LockManager.prototype, chiedi = L.request; L.request = function (x, ...v) { return chiedi.call(this, n(x), ...v); }; L.query = async () => ({ held: [], pending: [] }); }
  // niente service worker né processi condivisi
  if (window.ServiceWorkerContainer) { const W = ServiceWorkerContainer.prototype; W.register = async () => { throw Error('prova: niente service worker'); }; W.getRegistration = async () => undefined; W.getRegistrations = async () => []; }
  metti(window, 'SharedWorker', undefined);
  // di Claude solo la voce, che l'host sia già pronto o arrivi dopo; se il nome è bloccato si copre `use` sull'oggetto
  const solo = c => c && { use: async x => x === 'tts' ? c.use(x) : null }, c = window.claude; let claude = solo(c);
  try { Object.defineProperty(window, 'claude', { configurable: false, get: () => claude, set: v => { claude = solo(v); } }); }
  catch { const usa = c.use.bind(c); if (!Reflect.set(c, 'use', async x => x === 'tts' ? usa(x) : null)) throw Error('window.claude bloccato'); }
} catch (e) {   // isolamento a metà: la prova non parte, mai un'app scoperta accanto ai dati veri
  window.stop(); document.documentElement.innerHTML = '<body><p id="ferma">La prova si è fermata prima di partire: qui non può restare separata dal calendario vero. Scrivilo in chat.</p></body>'; throw e;
} })();
