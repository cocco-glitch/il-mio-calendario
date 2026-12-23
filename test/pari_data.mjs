// 23/12/2026: lo stesso record cambiato su più dispositivi con la stessa identica data. Prima ognuno teneva la sua versione per sempre. Capita davvero: chi è indietro con
// l'orologio scrive «data ricevuta + 1» (orologi.mjs), e se lo fanno in due la data è uguale. Qui: tre copie, ogni tipo di record, ogni ordine di sincronizzazione, e un file
// al posto di Drive che, come Drive.sincronizza, si riscrive SOLO se qui c'è qualcosa di più nuovo. Dati inventati, nessuna rete.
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
  c.window = c; c.globalThis = c; vm.createContext(c); js.runInContext(c); d.S = c.S; d.ctx = c; return d;
}

const BASE = new vm.Script(fs.readFileSync(path.join(SRC, '..', 'test', 'forma_base.js'), 'utf8')).runInThisContext();
const tipi = [...new Map(BASE.map(r => [r.type, r])).values()].filter(r => r.type !== 'statq');   // statq: un contatore per dispositivo, si somma
const T = 1.79e12, ORDINI = [[0, 1, 2], [2, 1, 0], [1, 2, 0], [0, 2, 1]];
/** Come Drive.sincronizza: scarica, unisce, carica solo se qualcosa è più nuovo. */
function sinc(d, f) { d.S.unisci(copia(f.r)); const su = new Map(f.r.map(r => [r.id, r.updatedAt])); if (d.S.esportaTutto().some(r => r.updatedAt > (su.get(r.id) || 0))) { f.r = copia(d.S.esportaTutto()); f.n++; } }
const vista = (d, id) => { const r = copia(d.S.rec.get(id)); delete r.acc; return JSON.stringify(Object.keys(r).sort().map(k => [k, r[k]])); };
let diversi = [], persi = [], scritture = 0;
for (const b of tipi) for (const o of ORDINI) for (const caso of ['campo', 'elimina']) {
  const D = [0, 0, 0].map(dispositivo), f = { r: [], n: 0 }; D[0].S.unisci([{ ...copia(b), updatedAt: T }]); for (const d of D) sinc(d, f); if (!D[2].S.rec.get(b.id)) { diversi.push(b.type + ' non arriva'); continue; }
  D.forEach((d, i) => d.S.unisci([{ ...copia(b), updatedAt: T + 1, ...(caso === 'elimina' && i === 1 ? { deleted: true } : { segno: 'da ' + i }) }]));
  for (let g = 0; g < 3; g++) for (const i of o) sinc(D[i], f); const n = f.n; for (const i of o) sinc(D[i], f); scritture += f.n - n;
  const v = D.map(d => vista(d, b.id)); if (v[0] !== v[1] || v[1] !== v[2]) diversi.push(b.type + ' ' + caso + ' ' + o.join('')); if (caso === 'elimina' && D[0].S.rec.get(b.id).deleted) persi.push(b.type);
}
const quali = [...new Set(diversi.map(x => x.split(' ')[0]))];
ok(!diversi.length, tipi.length + ' tipi, tre copie, quattro ordini: la stessa versione ovunque' + (diversi.length ? ' — NO per ' + quali.length + ': ' + quali.join(', ') : ''));
ok(!persi.length, 'eliminato da una parte e cambiato dall’altra nello stesso istante: resta' + (persi.length ? ' — NO: ' + [...new Set(persi)].join(', ') : ''));
ok(!scritture, 'poi nessuno riscrive più niente (' + scritture + ' riscritture)');
// (D) la revoca di un dispositivo e il suo ultimo accesso, alla stessa data: scollegare non si perde mai, in nessun ordine
{ let perse = [], diverse = 0, rincorse = 0, k = 0; const base = { id: 'dv', type: 'dispositivo', updatedAt: T, nome: 'iPad', ua: 'x', primo: 'p', ultimo: '2026-12-20' };
  for (const segno of [{ revocato: 'subito' }, { revocato: 'dopo' }, { vuoto: true }, { chiesto: '2026-12-23' }]) for (const chi of [0, 1, 2]) for (const o of [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]]) { k++;
    const D = [0, 0, 0].map(dispositivo), f = { r: [], n: 0 }; D[0].S.unisci([copia(base)]); for (const d of D) sinc(d, f); D.forEach((d, i) => d.S.rec.set('dv', { ...copia(base), updatedAt: T + 1, ...(i === chi ? segno : { ultimo: '2026-12-2' + (3 + i) }) }));
    for (let g = 0; g < 3; g++) for (const i of o) sinc(D[i], f); const n = f.n; for (const i of o) sinc(D[i], f); rincorse += f.n - n; const [c, v] = Object.entries(segno)[0]; if (D.some(d => d.S.rec.get('dv')[c] !== v)) perse.push(c); const w = D.map(d => vista(d, 'dv')); if (w[0] !== w[1] || w[1] !== w[2]) diverse++; }
  ok(!perse.length && !diverse && !rincorse, k + ' prove: revoca, svuotato e richiesta restano ovunque, contro un accesso con la stessa data (perse ' + perse.length + ' ' + [...new Set(perse)] + ', copie diverse ' + diverse + ', rincorse ' + rincorse + ')'); }
// (D) tre copie che si scambiano i dati nello stesso istante, ognuna con quelle di prima delle altre: si fermano, non aggiungono 1 per sempre
{ const male = []; for (const b of tipi) { const D = [0, 0, 0].map(dispositivo); D.forEach((d, i) => d.S.rec.set(b.id, { ...copia(b), updatedAt: T, segno: 'da ' + i })); let u = 0;
    for (let g = 0; g < 8; g++) { const foto = D.map(d => copia(d.S.rec.get(b.id))); const v = D.map(d => d.S.ver); D.forEach((d, i) => foto.forEach((x, j) => { if (j !== i) d.S.unisci([copia(x)]); })); if (g >= 5 && D.some((d, i) => d.S.ver !== v[i])) u++; }
    const w = D.map(d => vista(d, b.id)); if (u || w[0] !== w[1] || w[1] !== w[2]) male.push(b.type); }
  ok(!male.length, 'scambio simultaneo fra tre copie: dopo 5 giri nessuno cambia più niente' + (male.length ? ' — NO: ' + male.join(', ') : '')); }
// (D) resta una copia intera: l'altra va nel cestino locale, senza avviso; non se è una lapide, non dove i campi si uniscono
{ const buttate = [], A = dispositivo(0); A.ctx.CopieLocali = { cestino: async l => { buttate.push(...l); return true; }, primaDiUnire() {} }; const metti = (mio, suo) => { buttate.length = 0; A.S.rec.set(mio.id, copia(mio)); A.S.unisci([copia(suo)]); return buttate.map(x => x.r ?? x.titolo ?? x.id); };
  const c = { id: 'c', type: 'carta', mazzo: 'm', updatedAt: T }; const r = metti({ ...c, f: 'Mitocondrio', r: 'vecchio' }, { ...c, f: 'mitocondro', r: 'produce ATP' }), resta = A.S.prendi('c').r;
  ok(r.length === 1 && r[0] !== resta, 'flashcard: fronte corretto di qua e retro di là: una resta (' + resta + '), l’altra è nel cestino (' + r + ')');
  ok(!metti({ ...c, f: 'a', r: 'b' }, { ...c, deleted: true }).length && !metti({ id: 'impostazioni', type: 'impostazioni', updatedAt: T, tema: 'auto' }, { id: 'impostazioni', type: 'impostazioni', updatedAt: T, tema: 'scuro' }).length, 'una lapide e le impostazioni non finiscono nel cestino'); }
// (D) una scrittura del cestino per unione, non una per conflitto: ognuna rilegge e ricomprime tutto (600 conflitti: 110 s a CPU 4×)
{ let volte = 0, n = 0; const A = dispositivo(0); A.ctx.CopieLocali = { cestino: async l => { volte++; n += l.length; return true; }, primaDiUnire() {} }; const l = Array.from({ length: 200 }, (_, i) => ({ id: 't' + i, type: 'task', updatedAt: T, titolo: 'mio ' + i })); l.forEach(r => A.S.rec.set(r.id, copia(r)));
  A.S.unisci(l.map(r => ({ ...copia(r), titolo: 'suo' }))); ok(volte === 1 && n === 200, '200 conflitti in un’unione: ' + volte + ' scrittura del cestino, ' + n + ' copie'); }
{ const [A, B] = [dispositivo(-60e3), dispositivo(-60e3)], f = { r: [], n: 0 }; A.S.unisci([{ id: 'x', type: 'task', updatedAt: ora + 5000, titolo: 'prima' }]); sinc(A, f); sinc(B, f);
  for (const [d, t] of [[A, 'da A'], [B, 'da B']]) { const r = copia(d.S.prendi('x')); r.titolo = t; d.S.salva(r); } const u = [A, B].map(d => d.S.prendi('x').updatedAt); for (let g = 0; g < 3; g++) { sinc(A, f); sinc(B, f); }
  ok(u[0] === u[1] && A.S.prendi('x').titolo === B.S.prendi('x').titolo, 'il caso vero: due dispositivi indietro di un minuto correggono lo stesso promemoria (' + A.S.prendi('x').titolo + ', ' + B.S.prendi('x').titolo + ')'); }
{ const A = dispositivo(0); A.S.unisci([{ id: 'x', type: 'task', updatedAt: T, titolo: 'mio', acc: 'uno@example.com' }]); A.S.unisci([{ id: 'x', type: 'task', updatedAt: T, titolo: 'zzz', acc: 'due@example.com' }]); ok(A.S.prendi('x').titolo === 'mio', 'di un altro account: non si tocca');
  A.S.unisci([{ type: 'task', titolo: 'mio', updatedAt: T, id: 'x' }]); ok(A.S.prendi('x').updatedAt === T, 'stesso contenuto con le chiavi in un altro ordine o senza account: nessuna modifica');
  A.S.unisci([{ id: 'x', type: 'task', updatedAt: T, titolo: 'zzz' }], 'mancanti'); ok(A.S.prendi('x').titolo === 'mio', '«Solo mancanti» non cambia ciò che c’è'); }
console.log(ko ? '✗ ' + ko + ' falliti su ' + n : '✓ Superati ' + n + '/' + n); process.exit(ko ? 1 : 0);
