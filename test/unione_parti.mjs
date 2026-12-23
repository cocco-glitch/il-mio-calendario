// 23/12: appunti e mappe cambiati su più dispositivi (07-unioneparti.ts). Storie casuali con 3 dispositivi e un Drive: nessun testo e nessun ramo si perde,
// alla fine tutti hanno le stesse cose. Anche con orologi sfasati. node test/unione_parti.mjs [sorgente]
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const QUI = path.dirname(fileURLToPath(import.meta.url)), SRC = path.join(QUI, '..', 'src'), ts = createRequire(import.meta.url)('typescript');
const leggi = f => fs.readFileSync(path.join(SRC, f), 'utf8');
const m3 = leggi('03-modello.ts'), pezzo = (a, b) => { const i = m3.indexOf(a), j = m3.indexOf(b, i); if (i < 0 || j < 0) throw Error('manca ' + a); return m3.slice(i, j); };
const util = leggi('01-util.ts'), imp = util.slice(util.indexOf('function impronta('), util.indexOf('\n', util.indexOf('function impronta(')));
const cod = [imp, pezzo('const StatQC', '\n};\n') + '\n};', pezzo('type ConOre', '\n};\n') + '\n};', leggi('07-unioneparti.ts'), leggi('07-unionelibro.ts'), leggi('su-richiesta/07-mappe.ts').match(/const MappaModello = [\s\S]*?\n\}\)\(\);/)[0]].join('\n');
const sb = { console, manoVuota: m => !m || !m.t.length && !(m.im || []).length && !(m.mp || []).length, dataBreve: d => 'giorno ' + d.getUTCDate(), uid: () => Math.floor(rnd() * 2 ** 32).toString(16).padStart(8, '0'), ymd: () => '2026-12-23', UnioneMem: {}, Allegati: { rifDi: s => 'imc-img:' + s.length + s.slice(-6) } };
vm.createContext(sb); vm.runInContext(ts.transpileModule(cod, { compilerOptions: { target: 9 } }).outputText + '\n;this.U = UnioneParti; this.unisciRec = unisciRec; this.M = MappaModello; this.C = UnioneCampi; this.S = StatQC;', sb);
const { U, M, C, S } = sb; let seme = 1; const rnd = () => { seme = (seme * 1103515245 + 12345) % 2147483648; return seme / 2147483648; }, caso = n => Math.floor(rnd() * n), copia = x => JSON.parse(JSON.stringify(x));
let ok = 0, ko = 0; const vero = (c, n, x) => { if (c) { ok++; console.log('  ✓ ' + n); } else { ko++; console.log('  ✗ ' + n + (x === undefined ? '' : ' — ' + JSON.stringify(x).slice(0, 500))); } };

/** Un dispositivo: `rec` + le stesse regole di Stato.salva e Stato.unisci per questi due tipi. */
class Disp {
  constructor(n, off = 0) { this.n = n; this.off = off; this.rec = new Map(); }
  salva(r, stesso) {
    const ora = this.rec.get(r.id), q = r.updatedAt || 0; r.updatedAt = Math.max(tempo + this.off, Math.max(q, ora?.updatedAt || 0) + 1);
    if (r.type === 'appunto') U.segna(r, stesso ? r : ora, q, this.n); else if (ora) U.segnaMappa(r, ora); this.rec.set(r.id, r);
  }
  unisci(l) {
    let n = 0; for (const e0 of l) { const e = copia(e0), mio = this.rec.get(e.id), u = sb.unisciRec(mio, e);
      if (u && e.type === 'appunto' && !u.deleted) { const c = U.copia(mio, e); for (const y of [...this.rec.values()]) if (y.type === 'appunto' && U.superata(y, u, c)) this.rec.set(y.id, { ...y, deleted: true, superata: 1, updatedAt: Math.max(tempo + this.off, y.updatedAt + 1) }); if (c && !this.rec.has(c.id)) { this.rec.set(c.id, copia(c)); n++; } }
      if (u) { if (!S.uguali(u, mio)) { this.rec.set(e.id, copia(u)); n++; } } else if (!mio || e.updatedAt > mio.updatedAt) { this.rec.set(e.id, e); n++; } }
    return n;
  }
}
let tempo = 1e12, drive = new Map();
const sync = d => { d.unisci([...drive.values()]); drive = new Map([...d.rec].map(([k, v]) => [k, copia(v)])); };
const vivi = d => [...d.rec.values()].filter(r => !r.deleted);
const pari = ds => { const f = d => C.testo([...d.rec.values()].sort((a, b) => a.id < b.id ? -1 : 1)); return ds.every(d => f(d) === f(ds[0])); };

console.log('A. APPUNTI');
{
  const due = () => { drive = new Map(); const a = new Disp('A'), c = new Disp('C'); a.salva({ id: 'x', type: 'appunto', updatedAt: 0, titolo: 'Ormoni', testo: 'base' }); sync(a); sync(c); return [a, c]; };
  const mod = (d, k, v) => { tempo += 1000; d.salva({ ...copia(d.rec.get('x')), [k]: v }); };
  let [a, c] = due(); mod(a, 'testo', 'base\ninsulina'); mod(c, 'testo', 'base\nglucagone'); sync(a); sync(c); sync(a);
  let t = vivi(a).map(r => r.testo).join('|'); vero(t.includes('insulina') && t.includes('glucagone') && vivi(a).length === 2 && pari([a, c]), 'biologia: stesso testo su due dispositivi già salvati, restano tutti e due', t);
  [a, c] = due(); mod(a, 'titolo', 'Ormoni 2'); mod(c, 'testo', 'base\nglucagone'); sync(a); sync(c); sync(a);
  vero(vivi(a).length === 1 && a.rec.get('x').titolo === 'Ormoni 2' && a.rec.get('x').testo.includes('glucagone') && pari([a, c]), 'campi diversi: uniti, nessuna copia', vivi(a));
  [a, c] = due(); mod(c, 'riassunto', 'breve'); mod(a, 'testo', 'base\nuna riga'); sync(c); sync(a); sync(c);
  vero(vivi(a).length === 1 && a.rec.get('x').riassunto === 'breve' && a.rec.get('x').testo.includes('una riga'), 'riassunto nato di là, testo di qua: nessuna copia', vivi(a));
  [a, c] = due(); mod(a, 'testo', 'base\nuno'); sync(a); c.off = -600000; sync(c); mod(c, 'testo', 'base\nuno\ndue'); sync(c); sync(a);
  vero(vivi(a).length === 1 && a.rec.get('x').testo.endsWith('due'), 'orologio indietro di 10 minuti: chi ha visto la versione di prima vince, nessuna copia', vivi(a));
  [a, c] = due(); mod(a, 'testo', 'base\nalfa'); mod(c, 'testo', 'base\nalfa\nbeta'); sync(a); sync(c); sync(a);
  vero(vivi(a).length === 1 && a.rec.get('x').testo.includes('beta'), 'un testo contiene l\'altro: nessuna copia', vivi(a));
  [a, c] = due(); for (let i = 0, p = 'A', q = 'C'; i < 12; i++) { p += ' a' + i; q += ' c' + i; mod(a, 'testo', p); mod(c, 'testo', q); sync(a); sync(c); } sync(a); sync(c); sync(a);
  t = vivi(a).map(r => r.testo).join('|'); vero(vivi(a).length <= 3 && t.includes('a11') && t.includes('c11') && pari([a, c]), 'scrivono insieme per 12 sync: le copie superate si tolgono (' + vivi(a).length + ' appunti)', t);
  const F = (...s) => ({ t: s }); [a, c] = due(); mod(a, 'mano', F('s1')); sync(a); sync(c); mod(a, 'mano', F('s1', 's2')); mod(c, 'mano', F('s1', 's3')); sync(a); sync(c); sync(a);
  t = JSON.stringify(vivi(a).map(r => r.mano)); vero(t.includes('s2') && t.includes('s3'), 'foglio a penna: i tratti di tutti e due restano', t);
  const im = s => ({ t: [], im: [{ x: 40, y: 40, w: 300, h: 200, s }] }); [a, c] = due(); mod(a, 'mano', im('data:image/png;base64,GATTO1')); mod(c, 'mano', im('data:image/png;base64,CANE22')); sync(a); sync(c); sync(a);
  t = JSON.stringify(vivi(a).map(r => r.mano)); vero(t.includes('GATTO1') && t.includes('CANE22') && pari([a, c]), 'due foto diverse nello stesso punto del foglio: restano tutte e due (U-2)', t);
  [a, c] = due(); mod(a, 'mano', im('data:image/png;base64,GATTO1')); sync(a); sync(c); a.rec.get('x').mano.im[0].s = sb.Allegati.rifDi('data:image/png;base64,GATTO1'); mod(c, 'testo', 'base\nsotto la foto'); sync(a); sync(c); sync(a);
  vero(vivi(a).length === 1 && a.rec.get('x').testo.includes('sotto'), 'la foto passata su Drive (dati → riferimento) non conta come modifica', vivi(a));
  [a, c] = due(); const e3 = new Disp('E'); sync(e3); mod(a, 'testo', 'base\ninsulina'); mod(c, 'testo', 'base\nglucagone'); sync(a); sync(c); sync(a); sync(e3);
  const cp = vivi(c).find(r => r.alt); tempo += 1000; c.salva({ ...copia(cp), testo: cp.testo + '\nNOTE MIE' }); for (const [d, w] of [[a, 'aa'], [e3, 'ee'], [a, 'bb'], [e3, 'ff']]) mod(d, 'testo', d.rec.get('x').testo + '\n' + w); for (let i = 0; i < 3; i++) { sync(a); sync(e3); } sync(c); sync(a); sync(e3); sync(c);
  t = vivi(a).map(r => r.testo).join('|'); vero(t.includes('NOTE MIE') && pari([a, c, e3]), 'copia ritoccata senza rete e tolta altrove perché superata: resta (U-3)', t);
  for (const [p, q, n] of [['litio 0,6', 'litio 0,65 tossico', 2], ['no', 'non dare il farmaco', 2], ['litio 0,6', 'litio 0,6 mEq/L', 1], ['dose 5', 'dose 5 mg al giorno', 1], ['pressione 120', 'pressione 120/80', 2], ['velocità v', 'velocità v₀', 2], ['dose 10', 'dose 10–20 mg', 2], ['dose 10', 'dose 10 000 UI', 2], ['Na 135', 'Na 135 - 145', 2], ['litio 1', 'litio 1·2', 2], ['forza 3', 'forza 3 × 10² N', 2], ['nel 1900', 'nel 1900 Planck', 1], ['non dare litio', 'non dare litio in gravidanza', 1]]) {
    [a, c] = due(); mod(a, 'testo', 'base\n' + p); mod(c, 'testo', 'base\n' + q); sync(a); sync(c); sync(a); vero(vivi(a).length === n && pari([a, c]), '«' + p + '» e «' + q + '»: ' + (n === 2 ? 'due testi' : 'una riga cresciuta') + ' (U-4)', vivi(a).map(r => r.testo)); }
  const v1 = { id: 'x', type: 'appunto', updatedAt: 5, titolo: 't', testo: 'uno' }, v2 = { ...v1, updatedAt: 9, testo: 'due' };
  vero(sb.unisciRec(copia(v1), copia(v2)) === null, 'due versioni di prima, senza conto: «vince l\'ultimo» come oggi');
  [a, c] = due(); const vec = { id: 'x', type: 'appunto', updatedAt: tempo += 5000, titolo: 'Ormoni', testo: 'base\ndall\'app vecchia', vt: copia(c.rec.get('x').vt) }; mod(a, 'testo', 'base\nnuova'); a.unisci([vec]);
  t = vivi(a).map(r => r.testo).join('|'); vero(t.includes('vecchia') && t.includes('nuova'), 'un dispositivo con l\'app di prima cambia il testo: non si perde', t);
  [a, c] = due(); mod(a, 'testo', 'base\nqui'); a.rec.set('x', { ...a.rec.get('x'), deleted: true, updatedAt: tempo += 1000 }); sync(a); sync(c); vero(vivi(c).length === 0, 'eliminato resta eliminato');
}
console.log('B. MAPPE');
const nuova = d => { d.salva({ id: 'm', type: 'mappa', updatedAt: 0, titolo: 'Centro', nodi: [{ id: 'n1', t: 'Centro', padre: null }, { id: 'n2', t: 'uno', padre: 'n1' }], legami: [] }); };
const camb = (d, f) => { tempo += 1000; const m = copia(d.rec.get('m')); f(m); d.salva(m); return m; }, piu = (m, padre, t) => { M.aggiungi(m, padre).t = t; }, nomi = d => d.rec.get('m').nodi.map(n => n.t).sort().join();
{
  const due = () => { drive = new Map(); const a = new Disp('A'), c = new Disp('C'); nuova(a); sync(a); sync(c); return [a, c]; };
  let [a, c] = due(); camb(a, m => piu(m, 'n1', 'dopamina')); camb(c, m => piu(m, 'n1', 'serotonina')); sync(a); sync(c); sync(a);
  vero(nomi(a) === 'Centro,dopamina,serotonina,uno' && pari([a, c]), 'psichiatria: un ramo per dispositivo, restano tutti e due', nomi(a));
  [a, c] = due(); camb(a, m => M.elimina(m, 'n2')); camb(c, m => piu(m, 'n1', 'altro')); sync(a); sync(c); sync(a);
  vero(nomi(a) === 'Centro,altro' && pari([a, c]), 'il ramo tolto non torna', nomi(a));
  [a, c] = due(); camb(a, m => M.elimina(m, 'n2')); camb(c, m => piu(m, 'n2', 'figlio')); sync(a); sync(c); sync(a);
  vero(nomi(a) === 'Centro,figlio' && a.rec.get('m').nodi.find(n => n.t === 'figlio').padre === 'n1' && pari([a, c]), 'ramo nuovo sotto un padre tolto: passa al centro', a.rec.get('m').nodi);
  [a, c] = due(); camb(a, m => piu(m, 'n1', 'due')); sync(a); sync(c); const k = a.rec.get('m').nodi.find(n => n.t === 'due').id;
  camb(a, m => { M.nodo(m, k).padre = 'n2'; }); camb(c, m => { M.nodo(m, 'n2').padre = k; }); sync(a); sync(c); sync(a);
  vero(M.visibili(a.rec.get('m')).length === 3 && pari([a, c]), 'due rami spostati uno sotto l\'altro: nessuno resta staccato', a.rec.get('m').nodi);
  [a, c] = due(); const aperta = copia(a.rec.get('m')), base = copia(aperta); piu(aperta, 'n1', 'mio'); camb(c, m => piu(m, 'n1', 'suo')); sync(c); sync(a); U.riporta(aperta, base, a.rec.get('m')); tempo += 1000; a.salva(copia(aperta)); sync(a); sync(c);
  vero(nomi(c) === 'Centro,mio,suo,uno' && pari([a, c]), 'mappa aperta mentre arriva un ramo: restano tutti e due', nomi(c));
}
console.log('C. STORIE CASUALI');
{
  let persi = 0, diversi = 0, tornati = 0, staccati = 0, giri = 0, copie = 0;
  for (let s = 1; s <= (+process.env.STORIE || 400); s++) {
    seme = s * 7919; drive = new Map(); const off = s % 3 ? [0, 0, 0] : [0, 120000, -90000], ds = ['A', 'C', 'E'].map((n, i) => new Disp(n, off[i]));
    ds[0].salva({ id: 'x', type: 'appunto', updatedAt: 0, titolo: 'T', testo: 'riga zero' }); nuova(ds[0]); ds.forEach(sync); sync(ds[0]);
    const scritte = [], via = new Set(), messi = [];
    for (let p = 0; p < 24; p++) {
      tempo += 1000 + caso(4000); const d = ds[caso(3)], q = caso(10);
      if (q < 3) sync(d);
      else if (q < 6) { const w = 'parola' + s + '_' + p + '.'; const r = copia(d.rec.get('x')); r.testo += '\n' + w; d.salva(r); scritte.push(w); }
      else if (q < 9) { const w = 'ramo' + p; camb(d, m => piu(m, m.nodi[caso(m.nodi.length)].id, w)); messi.push(w); }
      else { const m = d.rec.get('m'), f = m.nodi.filter(n => n.padre !== null && !M.figli(m, n.id).length); if (f.length) { const n = f[caso(f.length)]; camb(d, x => M.elimina(x, n.id)); via.add(n.t); } }
    }
    for (let i = 0; i < 3; i++) ds.forEach(sync);
    giri++; const tutto = vivi(ds[0]).filter(r => r.type === 'appunto').map(r => r.testo).join('\n').split('\n'), m = ds[0].rec.get('m'), n = new Set(m.nodi.map(x => x.t));
    if (process.env.DETT && (scritte.some(w => !tutto.includes(w)) || messi.some(w => !via.has(w) && !n.has(w)) || [...via].some(w => n.has(w)))) console.log(s, off.join(), 'testo', scritte.filter(w => !tutto.includes(w)), 'rami', messi.filter(w => !via.has(w) && !n.has(w)), 'tornati', [...via].filter(w => n.has(w)));
    if (scritte.some(w => !tutto.includes(w))) persi++; if (messi.some(w => !via.has(w) && !n.has(w))) persi++; if ([...via].some(w => n.has(w))) tornati++;
    if (!pari(ds)) diversi++; if (M.visibili(m).length !== m.nodi.length) staccati++; copie += vivi(ds[0]).length - 2;
  }
  vero(!persi && !diversi && !tornati && !staccati, giri + ' storie, 3 dispositivi: persi ' + persi + ', diversi ' + diversi + ', rami tornati ' + tornati + ', staccati ' + staccati + '; copie per storia ' + (copie / giri).toFixed(1));
}
console.log(ko ? 'FALLITI ' + ko : '✓ Superati ' + ok); process.exit(ko ? 1 : 0);
