// test/ricalcola_fatto.mjs — 23/12/2026, «Ricalcola» passo 1 (segnalazione dell'utente: 45 argomenti tolti dal piano). Solo il motore.
// - R1 Personalizzata: niente tetto nascosto di lezioni e quiz (230′) né riempitivo finché c'è studio in coda.
// - R2 stima = calendario: se il piano nasce senza gradino, nessuna lezione resta fuori; lo stesso per il gradino consigliato (sotto il 7).
// - R3 livelli 1–3: il tetto giornaliero di lezioni e quiz impegnativi resta quello di prima.
// - R4 lavoro svolto: lezione → L1, carte → L2, quiz → L3 e L4; il massimo, mai la somma; creato e non svolto, unità incerta o altro piano = 0;
//   «Segna da fare» vince; sessione unita (unità brevi) con la sola lezione fatta: resta da L2 in poi.
// - R6 i ripassi delle unità già studiate: sparsi, dal più dimenticato, e la sequenza riparte da quello saltato.
// - R5 un'unità finita non occupa ore nella stima, nemmeno senza il livello 2, e non compare mai tra quelle «fuori».
// - N37 un quiz (livello 2) già sbloccato non resta fuori calendario se in un giorno c'è il posto, anche in mezzo alla giornata.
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
carica('01-util.ts', 'ymd'); vm.runInContext('this.piuGiorni = piuGiorni; this.daYmd = daYmd;', sb); carica('01-json.ts', 'JsonAI'); carica('01-righecarta.ts'); carica('07-fsrs.ts', 'Fsrs'); carica('07-testopdf.ts', 'TestoPdf'); carica('su-richiesta/07-indicepagine.ts', 'IndicePagine'); carica('07-neuro.ts', 'Neuro');
carica('07-pianificatore.ts', 'Pianificatore'); carica('su-richiesta/07-motorepiano.ts', 'MotorePiano'); carica('su-richiesta/07-mappapiano.ts', 'MappaPiano');
carica('su-richiesta/07-adattapiano.ts', 'AdattaPiano');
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

const PIANO = (pid = 'ai-x', taglio) => ({ id: pid, vincoliAI: { livelloObiettivo: 4, taglio } }), ms = (g = '2026-12-21', h = 10) => new Date(g + 'T' + String(h).padStart(2, '0') + ':00:00').getTime();
// lavoro svolto come lo rende svolti() (07-extra.ts): quando è stata vista ogni parte (tt), su tot
const lz = (u, n, tot = 4, g) => ({ t: 'lez', u: 'x~' + u, tt: Array(n).fill(ms(g)), tot }), cr = (u, n, tot = 4, due) => ({ t: 'carte', u: 'x~' + u, tt: Array(n).fill(ms()), tot, due });
const qz = (u, n, tot = 10, gg = ['2026-12-21']) => ({ t: 'quiz', u: 'x~' + u, tt: Array.from({ length: n }, (_, i) => ms(gg[i % gg.length])), tot, ok: n });
const svolto = (mat, { grup = [], prog = [], piano = PIANO() } = {}) => { const f = {}, v = sb.AdattaPiano.conSvolto(piano, f, new Map(grup), mat, prog, OGGI); return [Object.fromEntries(Object.entries(f).filter(([k]) => !/~C$/.test(k)).map(([k, x]) => [k, x.quota])), [...v]]; };
const gr = (tot, fatto, parti, o = {}) => ({ tot, fatto, data: '', fin: 0, v: parti.map((min, i) => ({ k: 'p' + i, min })), ...o });
await t('R4 ogni materiale al suo livello; mai svolto, mazzo vuoto e altro piano non contano', () => {
  eq(svolto([lz('U1', 4), cr('U1', 2), qz('U2', 10)])[0], { 'U1~L1': 1, 'U1~L2': 0.5, 'U2~L3': 1 });
  eq(svolto([lz('U1', 0), qz('U1', 0), cr('U1', 0, 0), { ...qz('U1', 10), u: 'y~U1' }, { ...qz('U1', 10), u: 'xx~U1' }])[0], {});
});
await t('R4 un quiz chiude L3; L4 solo con risposte in due giorni diversi o 4 giorni dopo la lezione; un quiz da 1 domanda non chiude niente', () => {
  const l4 = (...m) => svolto(m)[0]['U1~L4'] || 0;
  eq([l4(qz('U1', 10)), l4(lz('U1', 4), qz('U1', 10)), l4(lz('U1', 4, 4, '2026-12-18'), qz('U1', 10)), l4(lz('U1', 4, 4, '2026-12-17'), qz('U1', 10))], [0, 0, 0, 1], 'subito, stesso giorno, 3 giorni dopo, 4 giorni dopo');
  eq([l4(qz('U1', 10, 10, ['2026-12-20', '2026-12-21'])), l4(qz('U1', 10, 10, ['2026-12-20']), qz('U1', 10)), l4(qz('U1', 5, 10, ['2026-12-20', '2026-12-21']))], [1, 1, 0.5], 'due giorni, due quiz in giorni diversi, mezzo quiz');
  eq([svolto([qz('U1', 1, 1)])[0]['U1~L3'], svolto([qz('U1', 5, 5)])[0]['U1~L3']], [0.2, 1]);
});
await t('R4 il massimo, mai la somma: timer 60% e lezione 50% → 60%; timer 30% e lezione 50% → 50% e la prima parte su due è riconosciuta', () => {
  eq(svolto([lz('U1', 2)], { grup: [['U1~L1', gr(100, 60, [50, 50])]] })[0], { 'U1~L1': 0.6 });
  const [f, v] = svolto([lz('U1', 2), lz('U1', 1)], { grup: [['U1~L1', gr(100, 30, [50, 50])]] }); eq(f, { 'U1~L1': 0.5 }); eq(v, [[{ k: 'p0', min: 50 }, ms()]]);
});
await t('R4 «Segna da fare» vince sul lavoro di prima, non su quello dopo; vale anche con la chiave di un ricalcolo vecchio e per tutta una sessione unita', () => {
  const m = [lz('U1', 4)], g = () => ({ grup: [['U1~L1', gr(50, 0, [50])]] }), segno = (id, h) => [{ id, fatta: false, updatedAt: ms('2026-12-21', h) }];
  for (const id of ['prog-step-BIO~x~U1~L1', 'prog-step-BIO~x~U1~L1-2.r3']) { eq(svolto(m, { ...g(), prog: segno(id, 12) }), [{}, []], id + ' dopo la lezione'); eq(svolto(m, { ...g(), prog: segno(id, 8) })[0], { 'U1~L1': 1 }, id + ' prima della lezione, stesso giorno'); }
  eq(svolto(m, { prog: segno('prog-step-BIO~x~U1~L1', 12) })[0], {}, 'anche se la voce non è più in calendario');
  eq(svolto([lz('U1', 4), qz('U1', 10)], { grup: [['U1~L1', gr(50, 0, [50], { f: 4 })]], prog: segno('prog-step-BIO~x~U1~L1', 12) })[0], {}, 'sessione unita L1–L4');
  for (const id of ['prog-C2.3-1', 'prog-step-BIO~y~U1~L1', 'prog-step-BIO~x~U11~L1']) eq(svolto(m, { ...g(), prog: segno(id, 12) })[0], { 'U1~L1': 1 }, id);
});
await t('R4 unità breve (L1–L4 insieme): con la sola lezione resta «L2–L4»; con tutto svolto la voce è riconosciuta', async () => {
  const u = [{ uid: 'B1', titolo: 'Breve', prereq: [], densita: 3, minutiBase: 30, concettiChiave: [] }], a = await crea('BIO', u, {}), v = voci(a.piano).find(x => x.uid === 'B1' && !x.isRipassoFSRS); eq([v.livelloCognitivo, v.livelloFino], [1, 4], 'nasce unita');
  const g = () => ({ grup: [['B1~L1', { tot: v.min, fatto: 0, data: '', fin: 0, f: 4, v: [v] }]] }), [f, viste] = svolto([lz('B1', 4)], g()); eq(f, { 'B1~L1': 1 }); eq(viste, []);
  const b = await crea('BIO', u, {}, { 'B1~L1': { data: OGGI, quota: 1 } }), w = voci(b.piano).filter(x => x.uid === 'B1' && !x.isRipassoFSRS); eq(w.map(x => [x.livelloCognitivo, x.livelloFino]), [[2, 4]]); vero(w[0].min < v.min, 'più corta');
  eq(svolto([lz('B1', 4), cr('B1', 4), qz('B1', 10, 10, ['2026-12-20', '2026-12-21'])], g())[1].length, 1, 'tutta svolta');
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
// R6 (rilievo di B): i ripassi di chi ha già studiato. Prima 45 unità finite l'1/12 davano 120 ripassi (600′) il primo giorno.
for (const cod of ['BIO', 'ECO']) await t('R6 ' + cod + ', 45 unità già fatte: niente valanga di ripassi, almeno due per unità anche se mai ripassata, mai due volte la stessa unità in un giorno, nessuna senza ripasso', async () => {
  for (const pers of [true, undefined]) { const tot = []; for (const data of ['2026-12-22', '2026-12-20', '2026-12-01', '2026-10-15']) {
    const u = LIBRI[cod](90), f = Object.fromEntries(u.slice(0, 45).flatMap(x => [1, 2, 3, 4].map(l => [x.uid + '~L' + l, { data, quota: 1 }]))), r = await crea(cod, u, { personalizzata: pers, maxOreGiorno: 7, dataTarget: '2027-01-31', profiloBio: undefined }, f), qui = data + (pers ? ' pers' : '');
    vero(r.piano, qui + ' piano'); const vecchie = new Set(u.slice(0, 45).map(x => x.uid)), n = new Map();
    r.piano.giorni.forEach((g, i) => { const rr = g.voci.filter(v => v.isRipassoFSRS), v = rr.filter(x => vecchie.has(x.uid)); eq(new Set(rr.map(x => x.uid)).size, rr.length, qui + ' ' + g.data + ' stessa unità ripetuta');
      const min = v.reduce((s, x) => s + x.min, 0); vero(min <= 7 * 60 * 0.2 + 15, qui + ' ' + g.data + ': ' + min + '′ di ripassi arretrati'); v.forEach(x => n.set(x.uid, (n.get(x.uid) || 0) + 1)); });
    eq(n.size, 45, qui + ': unità con almeno un ripasso prima dell’esame'); tot.push([...n.values()].reduce((a, b) => a + b, 0)); vero(Math.min(...n.values()) >= 2, qui + ': almeno 2 ripassi per unità, minimo ' + Math.min(...n.values()));
    eq(u.length - 45 - lezioni(r.piano).size + [...lezioni(r.piano)].filter(x => vecchie.has(x)).length, 0, qui + ': lezioni nuove tutte in calendario');
  } vero(tot.every((x, i) => !i || x >= tot[i - 1]), 'chi ha studiato prima non riceve mai meno ripassi: ' + tot); }
});
await t('R6 prima i più dimenticati; con le carte vale la loro scadenza; i ripassi dopo ripartono da quello fatto', async () => {
  const u = LIBRI.ECO(30), f = {}; u.forEach((x, i) => { for (const l of [1, 2, 3, 4]) f[x.uid + '~L' + l] = { data: i < 15 ? '2026-12-18' : '2026-11-01', quota: 1 }; });
  f['C30~C'] = { data: '2027-01-02', quota: 0 }; const r = await crea('ECO', u, { maxOreGiorno: 3, dataTarget: '2027-02-10' }, f), prima = x => r.piano.giorni.find(g => g.voci.some(v => v.uid === x && v.isRipassoFSRS)).data;
  const p = r.piano.giorni[0].voci.filter(v => v.isRipassoFSRS).map(v => +v.uid.slice(1)); vero(p.length > 0 && p.every(x => x > 15), 'il primo giorno solo quelle di novembre: ' + p);
  eq(prima('C30'), '2027-01-02', 'carte in scadenza il 2/1'); const g3 = r.piano.giorni.filter(g => g.voci.some(v => v.uid === 'C3' && v.isRipassoFSRS)).map(g => g.data); vero(g3.length >= 2 && g3.every((d, i) => !i || d > g3[i - 1]), 'C3: ' + g3);
});
await t('R7 quiz andato male (sotto il 60%): almeno 2 ripassi con qualunque taglio; andato bene, decide il taglio', async () => {
  const f = {}; sb.AdattaPiano.conSvolto(PIANO(), f, new Map(), [{ ...qz('U1', 10), ok: 5 }, { ...qz('U2', 10), ok: 6 }, { ...qz('U3', 10), ok: 0 }, lz('U4', 4)], [], OGGI); eq(Object.keys(f).filter(k => /~D$/.test(k)), ['U1~D', 'U3~D']);
  const u = LIBRI.BIO(20), base = { ...fatte(u.slice(0, 4), [1, 3]), 'U1~D': { data: OGGI, quota: 0 } };
  for (const g of [4, 5, 7]) { const r = await crea('BIO', u, { maxOreGiorno: 4, gradino: g, oreFisse: true }, base), n = x => voci(r.piano).filter(v => v.uid === x && v.isRipassoFSRS).length; vero(n('U1') >= 2 && n('U2') === (g === 4 ? 1 : 0), 'gradino ' + g + ': U1 ' + n('U1') + ', U2 ' + n('U2')); }
});
// N37 (rilievo di D): il riempimento andava solo avanti nella giornata; un quiz sbloccato più tardi restava fuori con mezz'ora libera nel giorno. Margini larghi: 30% del giorno, calo di dopo pranzo di ogni cronotipo.
const MISTE = { BIO: 'Argomento ', ECO: 'Chapter ' }, unita37 = (cod, n, k) => Array.from({ length: n }, (_, i) => ({ uid: 'M' + (i + 1), titolo: MISTE[cod] + (i + 1), prereq: i && (i * k) % 3 === 0 ? ['M' + i] : [], densita: 1 + (i * k + 1) % 5, minutiBase: [40, 80, 120, 160, 240][(i * i + k) % 5], concettiChiave: [] }));
for (const cod of ['BIO', 'ECO']) await t('N37 ' + cod + ': nessun quiz sbloccato resta fuori con il posto libero nel giorno', async () => {
  const md = s => +s.slice(0, 2) * 60 + +s.slice(3), liberi = [], fine = P.finestraFinale(ESAME, P.giorniFinaleDi(OGGI, ESAME)).fineNuovi; let provati = 0;
  for (const k of cod === 'BIO' ? [1, 2, 4] : [5, 7, 8]) for (const ore of [1.5, 2, 3, 6]) for (const n of [13, 20]) for (const [oraInizio, oraFine] of [['09:00', '19:00'], ['11:00', '16:00']]) {
    const u = unita37(cod, n, k), fin = (a, b) => [0, 1, 2, 3, 4, 5, 6].map(giornoSettimana => ({ giornoSettimana, oraInizio: a, oraFine: b })), o = { livelloIntensita: 1, personalizzata: undefined, limiteSera: undefined, livelloObiettivo: 3, profiloBio: { cronotipo: 'serotino', oreSonnoMedie: '7-9', bloccoMin: 45 }, gradino: 1 };
    const r = await crea(cod, u, { ...o, maxOreGiorno: ore, finestreSettimanali: fin(oraInizio, oraFine) }), tutto = await crea(cod, u, { ...o, maxOreGiorno: 10, livelloIntensita: 3, personalizzata: true, dataTarget: '2027-06-30', finestreSettimanali: fin('08:00', '21:00') });
    if (!r.piano || !tutto.piano) continue; provati++;
    const quiz = (p, x) => voci(p).filter(v => v.uid === x && v.livelloCognitivo === 2 && !v.isRipassoFSRS), gg = r.piano.giorni.filter(g => g.data <= fine && g.voci.some(v => v.livelloCognitivo));
    for (const x of u) { const serve = quiz(tutto.piano, x.uid)[0], l1 = gg.filter(g => g.voci.some(v => v.uid === x.uid && v.livelloCognitivo === 1 && !v.isRipassoFSRS)).pop(); if (!serve || !l1 || quiz(r.piano, x.uid).length) continue;
      for (const g of gg.filter(y => y.data > l1.data)) { const min = g.voci.filter(v => v.ora && !v.isBuffer).reduce((s, v) => s + v.min, 0); if (min + serve.min > ore * 60 * 0.7) continue;
        const occ = g.voci.filter(v => v.ora && !v.isBuffer && !v.isOffloading).map(v => [md(v.ora) - 15, md(v.ora) + v.min + 15]).concat([[750, 930]]);
        for (let s = md(oraInizio); s + serve.min <= md(oraFine); s += 5) if (!occ.some(([a, b]) => s < b && s + serve.min > a)) { liberi.push([k, ore + ' h', n, oraInizio, x.uid, serve.min + '′', g.data, s].join(' ')); s = 9999; } } } }
  vero(provati >= 20, 'piani provati: ' + provati); eq(liberi.length, 0, 'quiz fuori con il posto libero (' + liberi.slice(0, 3).join('; ') + ')');
});
await t('Tempo: 150 unità che non ci stanno, scala controllata sul calendario, sotto i 5 s su questa macchina', async () => {
  const t0 = Date.now(); await crea('BIO', LIBRI.BIO(150), { livelloIntensita: 2, maxOreGiorno: 4.5, personalizzata: undefined, dataTarget: '2027-01-31' }); vero(Date.now() - t0 < 5000, (Date.now() - t0) + ' ms');
});
console.log('Ricalcola ' + ok + '/' + (ok + ko)); process.exit(ko ? 1 : 0);
