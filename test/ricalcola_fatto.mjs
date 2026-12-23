// test/ricalcola_fatto.mjs — 23/12/2026, «Ricalcola» passo 1 (segnalazione dell'utente: 45 argomenti tolti dal piano). Solo il motore.
// - R1 Personalizzata: niente tetto nascosto di lezioni e quiz (230′) né riempitivo finché c'è studio in coda.
// - R2 stima = calendario: se il piano nasce senza gradino, nessuna lezione resta fuori; lo stesso per il gradino consigliato (sotto il 7).
// - R3 livelli 1–3: il tetto giornaliero di lezioni e quiz impegnativi resta quello di prima.
// - R4 lavoro svolto: lezione → L1, carte → L2, quiz → L3 e L4; il massimo, mai la somma; creato e non svolto, unità incerta o altro piano = 0;
//   «Segna da fare» vince; sessione unita (unità brevi) con la sola lezione fatta: resta da L2 in poi.
// - R5 un'unità finita non occupa ore nella stima, nemmeno senza il livello 2, e non compare mai tra quelle «fuori».
// Biologia in italiano (catena di prerequisiti) ed economia in inglese (capitoli indipendenti). Dati inventati, nessuna rete.
// Uso: node test/ricalcola_fatto.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Ricalcola N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const RAD = process.env.IMC_RAD || path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), ts = createRequire(import.meta.url)('typescript');
let ok = 0, ko = 0;
async function t(nome, fn) { try { await fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function eq(a, b, m) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error((m || 'atteso') + ': ' + y + ', ottenuto ' + x); }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }
const sb = { console, Math, Date, JSON, Promise, Set, Map, fetch: async () => { throw new Error('rete vietata nei test'); } };
vm.createContext(sb);
const carica = (f, nome) => vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(RAD, 'src', f), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + (nome ? '\n;this.' + nome + ' = ' + nome + ';' : ''), sb);
carica('01-json.ts', 'JsonAI'); carica('01-righecarta.ts'); carica('07-fsrs.ts', 'Fsrs'); carica('07-testopdf.ts', 'TestoPdf'); carica('su-richiesta/07-indicepagine.ts', 'IndicePagine'); carica('07-neuro.ts', 'Neuro');
carica('07-pianificatore.ts', 'Pianificatore'); carica('su-richiesta/07-mappapiano.ts', 'MappaPiano');
const P = sb.Pianificatore, OGGI = '2026-12-23', ESAME = '2027-01-11';

const LIBRI = {
  BIO: n => Array.from({ length: n }, (_, i) => ({ uid: 'U' + (i + 1), titolo: 'Argomento ' + (i + 1), prereq: i ? ['U' + i] : [], densita: 3, minutiBase: [40, 56, 64, 80, 96][i % 5], concettiChiave: [] })),
  ECO: n => Array.from({ length: n }, (_, i) => ({ uid: 'C' + (i + 1), titolo: 'Chapter ' + (i + 1), prereq: [], densita: 1 + i % 5, minutiBase: [30, 110, 70][i % 3], concettiChiave: [] })),
};
const V = (cod, o = {}) => ({ materiaCodice: cod, archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: ESAME, livelloPartenza: 'da_zero', livelloObiettivo: 4, giorniFinale: P.giorniFinaleDi(OGGI, o.dataTarget || ESAME),
  finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '23:00' })), limiteSera: '23:00', maxOreGiorno: 12, livelloIntensita: 3, personalizzata: true, profiloBio: {}, ...o });
const crea = (cod, u, o, fatti) => P.creaPiano(V(cod, o), { oggi: OGGI, adesso: '08:00', unita: u, pid: 'ai-x', rev: 1, ...(fatti ? { fatti } : {}) });
const voci = p => p.giorni.flatMap(g => g.voci), lezioni = p => new Set(voci(p).filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS).map(v => v.uid));
const fatte = (u, lv) => Object.fromEntries(u.flatMap(x => lv.map(l => [x.uid + '~L' + l, { data: '2026-12-20', quota: 1 }])));
const intense = g => g.voci.filter(v => (v.livelloCognitivo === 1 || v.livelloCognitivo === 3) && !v.isRipassoFSRS).reduce((s, v) => s + v.min, 0);

for (const cod of ['BIO', 'ECO']) await t('R1 ' + cod + ', Personalizzata 12 h, 90 unità: tutte le lezioni in calendario, oltre 230′ intensi al giorno, nessun riempitivo con lo studio ancora in coda', async () => {
  const u = LIBRI[cod](90), r = await crea(cod, u, cod === 'ECO' ? { maxOreGiorno: 14 } : {}); vero(r.piano, 'piano creato: ' + r.fatt.stato + ' ' + r.fatt.oreNecessarie + '/' + r.fatt.oreDisponibili);
  eq(u.length - lezioni(r.piano).size, 0, 'lezioni fuori'); vero(Math.max(...r.piano.giorni.map(intense)) > 230, 'il tetto di 230′ non c’è più');
  const ultimo = Math.max(...r.piano.giorni.map((g, i) => g.voci.some(v => v.livelloCognitivo && !v.isRipassoFSRS) ? i : -1));
  eq(r.piano.giorni.slice(0, ultimo).flatMap(g => g.voci).filter(v => v.isOffloading).length, 0, 'riempitivo prima dell’ultimo giorno di studio');
});

await t('R2 se la stima dice «ci sta», 0 lezioni fuori (2 materie, 4 intensità, da 20 a 120 unità, 3 date); il gradino consigliato mantiene quello che dice', async () => {
  let nati = 0, scale = 0;
  for (const cod of ['BIO', 'ECO']) for (const [l, ore, pers] of [[1, 2.5], [2, 4.5], [3, 7], [3, 10, true]]) for (const n of [20, 60, 120]) for (const data of ['2027-01-11', '2027-01-31', '2027-03-01']) {
    const u = LIBRI[cod](n), o = { livelloIntensita: l, maxOreGiorno: ore, personalizzata: pers, dataTarget: data }, r = await crea(cod, u, o), qui = [cod, l, pers ? 'pers' : '', n, data].join(' ');
    if (r.piano) { nati++; eq(n - lezioni(r.piano).size, 0, qui + ' (' + r.fatt.stato + '), lezioni fuori'); continue; }
    scale++; const g = r.scala.primo; if (g === 7) continue;
    const x = await crea(cod, u, { ...o, gradino: g }), dentro = n - (x.piano.unitaFuori || []).length;
    eq(dentro - lezioni(x.piano).size, 0, qui + ', gradino ' + g + ' consigliato, lezioni fuori'); eq((x.piano.unitaFuori || []).length, (r.scala.gradini[g - 1].fuori || []).length, qui + ': fuori come dice la scala');
  }
  vero(nati > 10 && scale > 10, 'la prova copre entrambi i casi (' + nati + ' piani, ' + scale + ' scale)');
});

await t('R2 giorni corti (1 e 1,5 h) e parti da 20–30′: anche i ritagli sotto i 30′ contano, nessuna lezione fuori', async () => {
  let nati = 0; const fuori = [];
  for (const cod of ['BIO', 'ECO']) for (const ore of [1, 1.5]) for (let n = 3; n <= 12; n++) for (const data of ['2027-01-04', '2027-01-06', '2027-01-10']) for (const m of [40, 48, 55]) {
    const u = LIBRI[cod](n).map(x => ({ ...x, minutiBase: m })), r = await crea(cod, u, { livelloIntensita: 1, personalizzata: undefined, maxOreGiorno: ore, dataTarget: data });
    if (r.piano) { nati++; const x = n - lezioni(r.piano).size; if (x) fuori.push([cod, ore, n, data, m, r.fatt.stato, x].join(' ')); }
  }
  vero(nati > 60, nati + ' piani nati'); eq(fuori.length, 0, 'piani che dicono «ci sta» con lezioni fuori, su ' + nati + ' (es. ' + fuori[0] + ')');
});

await t('R3 livelli 1–3: lezioni e quiz impegnativi restano entro 90, 150 e 230′ al giorno', async () => {
  for (const [l, ore, cap] of [[1, 2.5, 90], [2, 4.5, 150], [3, 7, 230]]) { const r = await crea('BIO', LIBRI.BIO(30), { livelloIntensita: l, maxOreGiorno: ore, personalizzata: undefined, dataTarget: '2027-01-31' });
    const m = Math.max(...r.piano.giorni.map(intense)); vero(m <= cap && m > cap / 2, 'livello ' + l + ': ' + m + '′ su ' + cap); }
});

const PIANO = (pid = 'ai-x', taglio) => ({ id: pid, vincoliAI: { livelloObiettivo: 4, taglio } }), q = Date.parse('2026-12-21T10:00:00Z');
const svolto = (mat, { grup = [], prog = [], piano = PIANO() } = {}) => { const f = {}, v = P.conSvolto(piano, f, new Map(grup), mat.map(m => ({ quando: q, ...m })), prog, OGGI); return [Object.fromEntries(Object.entries(f).map(([k, x]) => [k, x.quota])), v]; };
const gr = (tot, fatto, parti, o = {}) => ({ tot, fatto, data: '', fin: 0, v: parti.map((min, i) => ({ k: 'p' + i, min })), ...o });
await t('R4 ogni materiale al suo livello; mai svolto, unità incerta e altro piano non contano', () => {
  eq(svolto([{ t: 'lez', u: 'x~U1', q: 1 }, { t: 'carte', u: 'x~U1', q: 0.5 }, { t: 'quiz', u: 'x~U2', q: 1 }, { t: 'app', u: 'x~U3', q: undefined }])[0], { 'U1~L1': 1, 'U1~L2': 0.5, 'U2~L3': 1, 'U2~L4': 1 });
  eq(svolto([{ t: 'lez', u: 'x~U1', q: 0 }, { t: 'quiz', u: '', q: 1 }, { t: 'quiz', u: 'y~U1', q: 1 }, { t: 'quiz', u: 'xx~U1', q: 1 }])[0], {});
});
await t('R4 il massimo, mai la somma: timer 60% e lezione 50% → 60%; timer 30% e lezione 50% → 50% e la prima parte su due è riconosciuta', () => {
  eq(svolto([{ t: 'lez', u: 'x~U1', q: 0.5 }], { grup: [['U1~L1', gr(100, 60, [50, 50])]] })[0], { 'U1~L1': 0.6 });
  const [f, v] = svolto([{ t: 'lez', u: 'x~U1', q: 0.5 }, { t: 'lez', u: 'x~U1', q: 0.2 }], { grup: [['U1~L1', gr(100, 30, [50, 50])]] }); eq(f, { 'U1~L1': 0.5 }); eq(v, [[{ k: 'p0', min: 50 }, '2026-12-21']]);
});
await t('R4 «Segna da fare» vince, anche con la chiave di un ricalcolo di prima; una nota o un altro piano non fermano niente', () => {
  const m = [{ t: 'lez', u: 'x~U1', q: 1 }], g = { grup: [['U1~L1', gr(50, 0, [50])]] };
  for (const id of ['prog-step-BIO~x~U1~L1', 'prog-step-BIO~x~U1~L1-2.r3']) eq(svolto(m, { ...g, prog: [{ id, fatta: false, data: OGGI }] }), [{}, []], id);
  eq(svolto(m, { prog: [{ id: 'prog-step-BIO~x~U1~L1', fatta: false, data: OGGI }] })[0], {}, 'anche se la voce non è più in calendario');
  for (const p of [{ id: 'prog-step-BIO~x~U1~L1', fatta: false }, { id: 'prog-step-BIO~y~U1~L1', fatta: false, data: OGGI }, { id: 'prog-step-BIO~x~U11~L1', fatta: false, data: OGGI }]) eq(svolto(m, { ...g, prog: [p] })[0], { 'U1~L1': 1 }, p.id);
});
await t('R4 unità breve (L1–L4 insieme): con la sola lezione resta «L2–L4»; con tutto svolto la voce è riconosciuta', async () => {
  const u = [{ uid: 'B1', titolo: 'Breve', prereq: [], densita: 3, minutiBase: 30, concettiChiave: [] }], a = await crea('BIO', u, {}), v = voci(a.piano).find(x => x.uid === 'B1' && !x.isRipassoFSRS); eq([v.livelloCognitivo, v.livelloFino], [1, 4], 'nasce unita');
  const g = () => ({ grup: [['B1~L1', { tot: v.min, fatto: 0, data: '', fin: 0, f: 4, v: [v] }]] }), [f, viste] = svolto([{ t: 'lez', u: 'x~B1', q: 1 }], g()); eq(f, { 'B1~L1': 1 }); eq(viste, []);
  const b = await crea('BIO', u, {}, { 'B1~L1': { data: OGGI, quota: 1 } }), w = voci(b.piano).filter(x => x.uid === 'B1' && !x.isRipassoFSRS); eq(w.map(x => [x.livelloCognitivo, x.livelloFino]), [[2, 4]]); vero(w[0].min < v.min, 'più corta');
  eq(svolto([{ t: 'lez', u: 'x~B1', q: 1 }, { t: 'carte', u: 'x~B1', q: 1 }, { t: 'quiz', u: 'x~B1', q: 1 }], g())[1].length, 1, 'tutta svolta');
});
await t('R4 lezione e quiz fatti, carte no: resta il livello 2 e dopo non si blocca niente', async () => {
  const u = LIBRI.ECO(6), r = await crea('ECO', u, {}, fatte(u.slice(0, 3), [1, 3])), l = x => [...new Set(voci(r.piano).filter(v => v.uid === x && !v.isRipassoFSRS).flatMap(v => [v.livelloCognitivo, v.livelloFino || v.livelloCognitivo]))].sort();
  for (const x of u.slice(1, 3)) eq(l(x.uid), [2, 4], x.uid); vero(!r.piano.nota, 'niente fuori calendario: ' + r.piano.nota);
});

await t('R5 45 unità finite: nella stima pesano 0 anche senza il livello 2, e nel gradino 6 non sono mai «fuori»', async () => {
  const u = LIBRI.BIO(90), f = fatte(u.slice(0, 45), [1, 3, 4]), g2 = async x => (await crea('BIO', x, { gradino: 5, maxOreGiorno: 4 }, f)).fatt.oreNecessarie;
  eq(await g2(u), await g2(u.slice(45).map((x, i) => i ? x : { ...x, prereq: [] })), 'ore con le finite = ore senza');
  const r = await crea('BIO', u, { gradino: 6, quota: 0.2, gruppo: ['ai-x', 'ai-y'] }, f), fuori = (r.piano.unitaFuori || []).map(x => +x.uid.slice(1)); vero(fuori.length > 0 && fuori.every(x => x > 45), 'fuori solo unità da fare: ' + fuori.slice(0, 5));
});
await t('Tempo: 150 unità che non ci stanno, scala controllata sul calendario, sotto i 5 s su questa macchina', async () => {
  const t0 = Date.now(); await crea('BIO', LIBRI.BIO(150), { livelloIntensita: 2, maxOreGiorno: 4.5, personalizzata: undefined, dataTarget: '2027-01-31' }); vero(Date.now() - t0 < 5000, (Date.now() - t0) + ' ms');
});
console.log('Ricalcola ' + ok + '/' + (ok + ko)); process.exit(ko ? 1 : 0);
