// C-1 (22/12/2026, caccia ai difetti): con gli orologi dei dispositivi sfasati una modifica o un'eliminazione tornava indietro alla sync.
// Stato vero (03-modello.ts e unioni) in tre copie, un file unico al posto di Drive, storie a caso ripetibili. Dati inventati, nessuna rete.
// La proprietà: chi modifica un record che ha appena ricevuto vince sempre, qualunque ora segni il suo dispositivo; e le copie convergono.
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { createRequire } from 'node:module';
const SRC = path.join(path.dirname(new URL(import.meta.url).pathname), '..', 'src'), ts = createRequire(import.meta.url)('typescript');
const js = new vm.Script(ts.transpileModule(['01-util.ts', '07-fsrs.ts', '03-modello.ts', '07-unionememoria.ts', '07-unionelibro.ts', '07-unioneparti.ts'].map(f => fs.readFileSync(path.join(SRC, f), 'utf8')).join('\n'), { compilerOptions: { target: 7 } }).outputText + ';this.S = Stato;');
let ora = 1.8e12, seme = 11, ko = 0, n = 0;
const ok = (c, m) => { n++; if (!c) ko++; console.log((c ? '  ✓ ' : '  ✗ ') + m); };
const caso = k => { seme = (Math.imul(seme, 1103515245) + 12345) >>> 0; return (seme >>> 8) % k; }, copia = x => JSON.parse(JSON.stringify(x));
/** Un dispositivo con l'orologio spostato di `d.off` ms. */
function dispositivo(off) {
  const d = { off }, ls = {};
  class D extends Date { constructor(...a) { a.length ? super(...a) : super(ora + d.off); } static now() { return ora + d.off; } }
  const c = { Privacy: { idDispositivo: (n => () => n)('disp-' + Math.random()) }, manoVuota: m => !m || !(m.t || []).length, dataBreve: x => String(x), console: { warn() {}, log() {} }, Date: D, localStorage: { getItem: k => ls[k] ?? null, setItem: (k, v) => { ls[k] = v; }, removeItem: k => { delete ls[k]; } }, navigator: { userAgent: '', maxTouchPoints: 0, language: 'it' },
    crypto: globalThis.crypto, Intl, TextEncoder, URL, structuredClone, sha256Hex: x => x, DB: { modo: 'idb', salva: async () => {}, apri: async () => [], rimuovi: async () => {} }, Registro: { errore() {} } };
  c.window = c; c.globalThis = c; vm.createContext(c); js.runInContext(c); d.S = c.S; return d;
}
const vede = (s, id) => { const r = s.rec.get(id); return r ? (r.deleted ? '(eliminato)' : r.titolo) : null; };
const giro = l => { let f = []; for (let k = 0; k < 3; k++) for (const d of l) { d.S.unisci(copia(f)); f = copia(d.S.esportaTutto()); } };
for (const off of [120e3, 1800e3]) {
  const A = dispositivo(off), B = dispositivo(0); A.S.salva({ id: 'x', type: 'evento', updatedAt: 0, titolo: 'di A', inizio: '2026-12-23T09:00', fine: '2026-12-23T10:00' }); A.S.salva({ id: 'y', type: 'appunto', updatedAt: 0, titolo: 'da togliere', testo: '' });
  B.S.unisci(copia(A.S.esportaTutto())); ora += 5000; const r = B.S.prendi('x'); r.titolo = 'corretto su B'; B.S.salva(r); B.S.elimina('y'); giro([A, B]);
  ok(vede(A.S, 'x') === 'corretto su B' && vede(B.S, 'x') === 'corretto su B' && vede(A.S, 'y') === '(eliminato)', 'A avanti di ' + off / 6e4 + ' min: correzione ed eliminazione di B restano (' + vede(A.S, 'x') + ', ' + vede(A.S, 'y') + ')');
}
{ // chi riscrive il record con un oggetto nuovo e updatedAt 0 (carte, mazzi, memorie), e «Annulla» che rimette la fotografia di prima
  const A = dispositivo(600e3), B = dispositivo(0); A.S.salva({ id: 'x', type: 'mazzo', updatedAt: 0, nome: 'uno', titolo: 'uno' }); B.S.unisci(copia(A.S.esportaTutto())); ora += 1000;
  const foto = copia(B.S.prendi('x')); B.S.salva({ id: 'x', type: 'mazzo', updatedAt: 0, nome: 'due', titolo: 'due' }); giro([A, B]); ok(vede(A.S, 'x') === 'due', 'oggetto nuovo con updatedAt 0: vince (' + vede(A.S, 'x') + ')');
  B.S.salva(foto); giro([A, B]); ok(vede(A.S, 'x') === 'uno', '«Annulla» rimette la versione di prima ovunque (' + vede(A.S, 'x') + ')');
  B.S.elimina('x'); const l = B.S.rec.get('x'); delete l.deleted; B.S.salva(l); giro([A, B]); ok(vede(A.S, 'x') === 'uno', 'eliminato e ripristinato nello stesso istante: resta (' + vede(A.S, 'x') + ')');
}
{ const A = dispositivo(6 * 36e5); A.S.salva({ id: 'x', type: 'appunto', updatedAt: 0, titolo: 'vecchio', testo: '' }); let f = copia(A.S.esportaTutto()); A.off = 0; const r = A.S.prendi('x'); r.titolo = 'corretto'; A.S.salva(r); A.S.unisci(f);
  ok(vede(A.S, 'x') === 'corretto', 'un solo dispositivo, ora rimessa a posto dopo 6 ore avanti: la correzione resta (' + vede(A.S, 'x') + ')'); }
for (const sfas of [0, 120e3, 600e3]) {
  let diverse = 0, perse = 0, tot = 0;
  for (let g = 0; g < 80; g++) {
    const A = [0, 1, 2].map(i => dispositivo(i ? caso(2 * sfas + 1) - sfas : 0)), vero = new Map(); let file = [];
    const sync = i => { A[i].S.unisci(copia(file)); file = copia(A[i].S.esportaTutto()); };
    for (let k = 0; k < 40; k++) {
      ora += 1000 * (1 + caso(90)); const i = caso(3), op = caso(10);
      if (op < 6) { sync(i); const id = 'r' + caso(6), r = A[i].S.prendi(id), t = 'v' + k; ora += 1000 * (1 + caso(20));
        if (r && caso(5) === 0) { A[i].S.elimina(id); vero.set(id, '(eliminato)'); } else { A[i].S.salva(r ? Object.assign(r, { titolo: t }) : { id, type: 'appunto', updatedAt: 0, titolo: t, testo: '' }); vero.set(id, t); } sync(i); }
      else if (op < 8) sync(i);
      else { const j = (i + 1) % 3, a = copia(file), b = copia(file); A[i].S.unisci(a); A[j].S.unisci(b); file = copia(A[i].S.esportaTutto()); file = copia(A[j].S.esportaTutto()); }   // due sync sovrapposte: il secondo copre il file del primo
    }
    for (let k = 0; k < 3; k++) for (let i = 0; i < 3; i++) sync(i);
    if (new Set(A.map(d => JSON.stringify([...vero.keys()].map(id => vede(d.S, id))))).size > 1) diverse++;
    for (const [id, x] of vero) { tot++; if (vede(A[0].S, id) !== x) perse++; }
  }
  ok(!diverse && !perse, '80 storie, orologi a ±' + sfas / 6e4 + ' min: copie diverse ' + diverse + ', ultima modifica persa ' + perse + ' su ' + tot);
}
console.log(ko ? 'FALLITI ' + ko + '/' + n : '✓ Superati ' + n + '/' + n); process.exit(ko ? 1 : 0);
