// P1 «Biblioteca a cartelle» (23/12/2026, bozza provata dall'utente): dove sta ogni materiale, con Stato e Cartelle veri in più copie e un file unico al posto di Drive.
// Il posto è un record a sé: spostare non riscrive il libro, e leggerlo su un dispositivo non sincronizzato non lo riporta indietro (difetto trovato da D).
// Dati inventati, nessuna rete; storie a caso ripetibili.
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { createRequire } from 'node:module';
const SRC = path.join(path.dirname(new URL(import.meta.url).pathname), '..', 'src'), ts = createRequire(import.meta.url)('typescript');
const js = new vm.Script(ts.transpileModule(['01-util.ts', '07-fsrs.ts', '03-modello.ts', '07-unionememoria.ts', '07-unionelibro.ts', '07-unioneparti.ts', 'su-richiesta/07-cartelle.ts'].map(f => fs.readFileSync(path.join(SRC, f), 'utf8')).join('\n'), { compilerOptions: { target: 7 } }).outputText + ';this.S = Stato; this.CART = Cartelle;');
let ora = 1.8e12, seme = 11, ko = 0, n = 0;
const ok = (c, m) => { n++; if (!c) ko++; console.log((c ? '  ✓ ' : '  ✗ ') + m); };
const caso = k => { seme = (Math.imul(seme, 1103515245) + 12345) >>> 0; return (seme >>> 8) % k; }, copia = x => JSON.parse(JSON.stringify(x));
/** Un dispositivo con l'orologio spostato di `d.off` ms. */
function dispositivo(off) {
  const d = { off }, ls = {};
  class D extends Date { constructor(...a) { a.length ? super(...a) : super(ora + d.off); } static now() { return ora + d.off; } }
  const c = { Privacy: { idDispositivo: (n => () => n)('disp-' + Math.random()) }, manoVuota: m => !m || !(m.t || []).length, dataBreve: x => String(x), console: { warn() {}, log() {} }, Date: D, localStorage: { getItem: k => ls[k] ?? null, setItem: (k, v) => { ls[k] = v; }, removeItem: k => { delete ls[k]; } }, navigator: { userAgent: '', maxTouchPoints: 0, language: 'it' },
    crypto: globalThis.crypto, Intl, TextEncoder, URL, structuredClone, sha256Hex: x => x, DB: { modo: 'idb', salva: async () => {}, apri: async () => [], rimuovi: async () => {} }, Registro: { errore() {} } };
  c.nomeMateria = m => ({ FIS: 'Fisica', BIO: 'Biologia' })[m] || m; c.window = c; c.globalThis = c; vm.createContext(c); js.runInContext(c); d.S = c.S; d.C = c.CART; return d;
}

const giro = l => { let f = []; for (let k = 0; k < 3; k++) for (const d of l) { d.S.unisci(copia(f)); f = copia(d.S.esportaTutto()); } };
const libro = (id, materia, cartella, x) => ({ id, type: 'libro', updatedAt: 0, nome: id, materia, pdf: [{ id: 'f-' + id, nome: id + '.pdf' }], fonte: 'auto', mappa: null, ...(cartella ? { cartella } : {}), ...x });
const di = (d, id) => d.C.nome(d.C.di(id)), via = (d, id) => d.C.percorso(d.C.di(id)).map(c => c.nome).join(' › ') || 'Biblioteca';
const mette = async (d, ...l) => { for (const x of l) await d.S.salva(x); }, tipi = d => d.S.esporta().filter(r => /^(cartella|posto)$/.test(r.type)).length;
const albero = d => { const o = {}; for (const r of d.S.esporta()) if (r.type === 'libro' && !r.deleted) o[r.id] = via(d, r.id); const g = p => d.C.dentro(p).map(c => [c.nome, g(c.id)]); return JSON.stringify([Object.entries(o).sort(), g('')]); };
const due = async (...l) => { const A = dispositivo(0), B = dispositivo(0); await mette(A, ...l); giro([A, B]); ora += 1000; return [A, B]; };

// ---------- 1. passaggio: si ricava, non si scrive niente ----------
{ const A = dispositivo(0); await mette(A, libro('a', 'BIO', 'Esami'), libro('b', 'BIO', 'esami '), libro('c', 'FIS'), libro('d', 'Fisica'), libro('e', 'FIS', 'Fisica'), libro('f', 'INF', 'C++'), libro('g', 'INF', 'C'), libro('h', 'INF', '数学'), libro('i', '', ''));
  const v = A.S.ver, r = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i'].map(x => di(A, x));
  ok(r.join() === 'Esami,Esami,Fisica,Fisica,Fisica,C++,C,数学,Biblioteca' && A.C.di('a') === A.C.di('b') && A.C.di('c') === A.C.di('d') && A.C.di('d') === A.C.di('e') && A.C.di('f') !== A.C.di('g'), 'cartelle di prima e materie: stesse di oggi, senza doppioni («C» e «C++» restano due) ' + r);
  ok(A.S.ver === v && !tipi(A), 'guardare non scrive nessun record'); }

// ---------- 2. il difetto di prima: spostato su A, letto su B prima della sync ----------
for (const c of ['', 'Vecchia']) { const [A, B] = await due(libro('l', 'BIO', c), libro('m', 'BIO', c)), u = A.S.prendi('l').updatedAt;
  await A.C.sposta(['l'], await A.C.crea('Esami')); ok(A.S.prendi('l').updatedAt === u, 'spostare non riscrive il libro (da «' + (c || 'materia') + '»)');
  ora += 5000; await B.S.salva({ ...B.S.prendi('l'), pagineRecenti: [{ file: 'l.pdf', pagina: 9, quando: ora }] }); giro([A, B]);
  ok(di(A, 'l') === 'Esami' && di(B, 'l') === 'Esami' && B.S.prendi('l').pagineRecenti && di(B, 'm') === (c || 'Biologia'), 'poi letto su un dispositivo non sincronizzato: resta nella cartella nuova, e la lettura pure (' + di(B, 'l') + ')'); }

// ---------- 3. rinominare ed eliminare una cartella ricavata ----------
{ const [A, B] = await due(libro('a', 'BIO', 'Esami'), libro('b', 'FIS', 'Esami'), libro('c', 'FIS')), id = A.C.di('a');
  await A.C.rinomina(id, 'Prove'); giro([A, B]); ok(di(B, 'a') === 'Prove' && di(B, 'b') === 'Prove', 'rinominata: i libri che la ricavano la seguono');
  await A.C.rinomina(A.C.di('c'), 'Fisica 1'); giro([A, B]); ok(di(B, 'c') === 'Fisica 1' && B.S.prendi('c').materia === 'FIS', 'anche quella di una materia, e la materia del libro non cambia');
  const su = await A.C.crea('Anno 1'); await A.C.sposta([id], su); ora += 1000; const indietro = await A.C.elimina(id); giro([A, B]);
  ok(di(B, 'a') === 'Anno 1' && di(B, 'b') === 'Anno 1' && !B.C.dentro(su).length, 'eliminata: il contenuto sale nella cartella che la conteneva (' + via(B, 'a') + ')');
  ora += 1000; await mette(B, libro('nuovo', 'BIO', 'Esami')); giro([A, B]); ok(di(A, 'nuovo') === 'Anno 1' && di(B, 'nuovo') === 'Anno 1', 'un libro che arriva dopo da una versione vecchia, con quel nome: non la fa rinascere');
  ora += 1000; const n = await A.C.crea('Esami'); ok(n !== id && A.C.dentro(n).length === 0 && di(A, 'a') === 'Anno 1', 'rifatta apposta con lo stesso nome: è un’altra, vuota');
  ora += 1000; await indietro(); giro([A, B]); ok(di(B, 'a') === 'Prove' && di(B, 'nuovo') === 'Prove' && via(B, 'a') === 'Anno 1 › Prove', '«Annulla» la rimette com’era, col suo contenuto'); }

// ---------- 4. spostata da una parte, eliminata dall'altra; creata uguale su due dispositivi ----------
{ const [A, B] = await due(libro('a', 'BIO'), libro('b', 'BIO')), x = await A.C.crea('Lab'); giro([A, B]); ora += 1000;
  await A.C.elimina(x); await B.C.sposta(['a'], x); giro([A, B]); ok(di(A, 'a') === 'Biblioteca' && albero(A) === albero(B), 'messo in una cartella eliminata intanto sull’altro: sta al primo livello, non sparisce');
  ora += 1000; const p = await A.C.crea('Corso'), q = await B.C.crea('corso'); const sa = await A.C.crea('Slide', p), sb = await B.C.crea('Slide', q); giro([A, B]);
  ok(p === q && sa === sb && B.C.dentro('').filter(c => /corso/i.test(c.nome)).length === 1, 'stessa cartella e sottocartella create su due dispositivi: una sola'); }

// ---------- 5. giri ----------
for (const pari of [0, 1]) { const [A, B] = await due(libro('a', 'BIO')); const [x, y, z] = [await A.C.crea('X'), await A.C.crea('Y'), await A.C.crea('Z')]; await A.C.sposta(['a'], x); await A.C.sposta([z], y); giro([A, B]);
  ora += 1000; await A.C.sposta([x], z); if (!pari) ora += 1000; await B.C.sposta([y], x); giro([A, B]); const tot = A.S.ver;
  ok(albero(A) === albero(B) && B.C.percorso(y).length === 1 && via(A, 'a') === 'Y › Z › X' && A.S.ver === tot, (pari ? 'a pari data' : 'due spostamenti che chiudono un giro') + ': ' + (pari ? 'l’id maggiore' : 'l’ultima spostata') + ' sta al primo livello, uguale ovunque, niente riscritto (' + via(A, 'a') + ')');
  ok(!A.C.puo(y, x) && !A.C.puo(x, x) && await A.C.sposta([y], x) === null, 'una cartella dentro se stessa o un suo discendente: rifiutata'); }

{ const [A, B] = await due(libro('a', 'BIO')), x = await A.C.crea('X'); A.S.prendi(x).updatedAt = ora + 9e5; giro([A, B]); await A.C.rinomina(x, 'Primo'); await B.C.rinomina(x, 'Secondo'); giro([A, B]);
  ok(A.S.prendi(x).updatedAt === ora + 9e5 + 1 && A.C.nome(x) === B.C.nome(x), 'rinominata su due dispositivi con la stessa data: lo stesso nome ovunque (' + A.C.nome(x) + ')'); }

// ---------- 6. annulla ----------
{ const [A] = await due(libro('a', 'BIO', 'Vecchia'), libro('b', 'FIS')), prima = albero(A), n = await A.C.crea('N'), con = albero(A);
  const f = await A.C.sposta(['a', 'b'], n); ora += 1000; await f(); ok(albero(A) === con && prima !== con, '«Annulla» di uno spostamento: ognuno dov’era'); ok(await A.C.sposta(['b'], A.C.di('b')) === null, 'spostare dov’è già non scrive');
  await A.C.sposta(['a'], n); ok(A.C.dentro('').some(c => c.nome === 'Vecchia'), 'la cartella rimasta vuota non sparisce da sola'); }

// ---------- 7. storie a caso su tre copie: stessa vista ovunque, niente perso, libri mai toccati ----------
{ let male = [], mosse = 0, giri = 0;
  for (let s = 1; s <= 600; s++) { seme = s * 7919; const D = [dispositivo(0), dispositivo(90e3), dispositivo(-60e3)]; for (let i = 0; i < 6; i++) await mette(D[0], libro('l' + i, ['BIO', 'FIS', ''][i % 3], ['', 'Esami', 'Lab'][caso(3)])); giro(D); const era = JSON.stringify(D[0].S.esporta().filter(r => r.type === 'libro'));
    for (let k = 0; k < 24; k++) { ora += caso(4000); const d = D[caso(3)], cart = d.S.esporta().filter(r => r.type === 'cartella' && d.C.cartella(r.id)).map(r => r.id), c = () => cart.length ? cart[caso(cart.length)] : '', op = caso(7); mosse++;
      if (op < 2) await d.C.crea(['A', 'B', 'Esami', 'Lab', 'C'][caso(5)], caso(2) ? c() : ''); else if (op < 5) await d.C.sposta([caso(2) ? 'l' + caso(6) : c()].filter(Boolean), caso(4) ? c() : '');
      else if (op === 5 && c()) { const x = c(); await d.C.elimina(x); } else if (c()) await d.C.rinomina(c(), 'R' + caso(9)); if (!caso(6)) giro([d, D[caso(3)]]); }
    const crudo = d => { const p = id => d.S.prendi('posto-' + id)?.dove; for (const r of d.S.esporta()) if (r.type === 'cartella') { const v = new Set(); for (let x = r.id; x; x = p(x)) { if (v.has(x)) return 1; v.add(x); } } return 0; };
    giro(D); giri += crudo(D[0]); const a = D.map(albero); if (a[0] !== a[1] || a[1] !== a[2]) male.push(s + ' viste diverse'); if (JSON.stringify(D[1].S.esporta().filter(r => r.type === 'libro')) !== era) male.push(s + ' libro toccato');
    const viste = new Set(), g = p => D[0].C.dentro(p).forEach(c => { if (viste.has(c.id)) male.push(s + ' doppia'); viste.add(c.id); g(c.id); }); g('');
    for (const r of D[0].S.esporta()) if (r.type === 'cartella' && !r.via && !r.deleted && !viste.has(r.id)) male.push(s + ' cartella irraggiungibile'); for (let i = 0; i < 6; i++) { const x = D[0].C.di('l' + i); if (x && !viste.has(x)) male.push(s + ' libro irraggiungibile'); } }
  ok(!male.length && giri > 5, mosse + ' mosse a caso in 600 storie su tre dispositivi con orologi sfasati, ' + giri + ' con un giro nei dati: stessa vista ovunque, ogni libro e cartella raggiungibile, libri identici ' + male.slice(0, 4)); }

// ---------- 8. tempo ----------
{ const A = dispositivo(0); for (let i = 0; i < 500; i++) await mette(A, libro('l' + i, 'BIO', 'C' + i % 60)); for (let i = 0; i < 60; i++) await A.C.sposta([A.C.di('l' + i)], i ? A.C.di('l' + (i - 1)) : ''); const t = performance.now(); A.C.di('l0'); const ms = performance.now() - t; ok(ms < 60 && A.C.percorso(A.C.di('l59')).length === 60, '500 libri e 60 cartelle una dentro l’altra: ' + ms.toFixed(1) + ' ms'); }
console.log(ko ? '✗ ' + ko + ' falliti su ' + n : '✓ Superati ' + n + '/' + n); process.exit(ko ? 1 : 0);
