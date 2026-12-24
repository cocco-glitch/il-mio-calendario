// Prima dell'app. Non è verificato che due artefatti dello stesso account abbiano archivi separati: qui i nomi sono diversi e le impostazioni
// stanno solo in memoria, quindi la prova non può leggere né scrivere quelli del calendario vero, ovunque giri.
(() => {
  const F = IDBFactory.prototype, apri = F.open, togli = F.deleteDatabase, n = x => 'prova-figure:' + x;
  F.open = function (x, ...v) { return apri.call(this, n(x), ...v); }; F.deleteDatabase = function (x) { return togli.call(this, n(x)); };
  if (window.CacheStorage) { const C = CacheStorage.prototype, { open, delete: via, has } = C; C.open = function (x) { return open.call(this, n(x)); }; C.delete = function (x) { return via.call(this, n(x)); }; C.has = function (x) { return has.call(this, n(x)); }; C.keys = async () => []; C.match = async () => undefined; }
  const finto = () => { const m = new Map(), base = { getItem: k => m.has(String(k)) ? m.get(String(k)) : null, setItem: (k, v) => { m.set(String(k), String(v)); }, removeItem: k => { m.delete(String(k)); }, clear: () => m.clear(), key: i => [...m.keys()][i] ?? null };
    return new Proxy(base, { get: (t, k) => k === 'length' ? m.size : k in t ? t[k] : m.get(k), set: (t, k, v) => { m.set(k, String(v)); return true; }, has: (t, k) => m.has(k) || k in t, deleteProperty: (t, k) => { m.delete(k); return true; }, ownKeys: () => [...m.keys()], getOwnPropertyDescriptor: (t, k) => m.has(k) ? { value: m.get(k), enumerable: true, configurable: true, writable: true } : undefined }); };
  for (const k of ['localStorage', 'sessionStorage']) { const v = finto(); Object.defineProperty(window, k, { configurable: true, get: () => v }); }
})();
