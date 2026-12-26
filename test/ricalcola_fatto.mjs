// test/ricalcola_fatto.mjs — 23/12/2026, «Ricalcola» passo 1 (segnalazione dell'utente: 45 argomenti tolti dal piano). Solo il motore.
// - R1 Personalizzata: niente tetto nascosto di lezioni e quiz (230′) né riempitivo finché c'è studio in coda.
// - R2 stima = calendario: se il piano nasce senza gradino, nessuna lezione resta fuori; lo stesso per il gradino consigliato (sotto il 7).
// - R3 livelli 1–3: il tetto giornaliero di lezioni e quiz impegnativi resta quello di prima.
// - R4 lavoro svolto: lezione → L1, carte → L2, quiz → L3 e L4; il massimo, mai la somma; creato e non svolto, unità incerta o altro piano = 0;
//   «Segna da fare» vince; sessione unita (unità brevi) con la sola lezione fatta: resta da L2 in poi.
// - R6 i ripassi delle unità già studiate: sparsi, dal più dimenticato, e la sequenza riparte da quello saltato.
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
await t('R8 settimana finale: mai una revisione degli errori senza la simulazione il giorno prima, da 7 a 40 giorni; se la simulazione è di ieri, ieri è già passato e la revisione resta', async () => {
  const male = []; let rev = 0, sim = 0, piani = 0;
  const fins = r => r.piano.giorni.flatMap(g => g.voci.filter(v => /~FIN~/.test(v.k)).map(v => [g.data, v])), giorno = n => sb.ymd(sb.piuGiorni(sb.daYmd(OGGI), n));
  for (const cod of ['BIO', 'ECO']) for (const n of [3, 12]) for (const ore of [1.5, 4, 8]) for (const libero of [[], [0], [2, 5]]) for (let g = 7; g <= 40; g++) {
    const data = giorno(g), r = await crea(cod, LIBRI[cod](n), { maxOreGiorno: ore, dataTarget: data, giorniFinale: P.giorniFinaleDi(OGGI, data), finestreSettimanali: [1, 2, 3, 4, 5, 6, 0].filter(x => !libero.includes(x)).map(x => ({ giornoSettimana: x, oraInizio: '08:00', oraFine: '23:00' })) }); if (!r.piano) continue;
    piani++; const l = fins(r), s = new Set(l.filter(([, v]) => /^📝/.test(v.t)).map(([d]) => d)); sim += s.size;
    for (const [d, v] of l) if (/^🔍/.test(v.t)) { rev++; if (!s.has(sb.ymd(sb.piuGiorni(sb.daYmd(d), -1)))) male.push([cod, n, ore, 'liberi ' + libero, g + ' giorni', d].join(' ')); }
  }
  vero(piani > 600 && rev > 300 && sim > 300, 'la prova copre abbastanza: ' + [piani, rev, sim]); eq(male.length, 0, 'revisioni senza simulazione su ' + piani + ' piani (es. ' + male.slice(0, 3) + ')');
  // ricalcolo a D−5: la simulazione era ieri (settimana finale di 6) o non c'era (di 5)
  const tipo = async f => fins(await crea('BIO', LIBRI.BIO(3), { maxOreGiorno: 8, dataTarget: giorno(5), giorniFinale: f, gradino: 1 }, fatte(LIBRI.BIO(3), [1, 2, 3, 4])))[0][1].t.slice(0, 2);
  eq([await tipo(6), await tipo(5)], ['🔍', '📚'], 'oggi a D−5');
  // il giorno in più prende la sua parte di argomenti: niente lo stesso set due volte
  const x = fins(await crea('ECO', LIBRI.ECO(6), { maxOreGiorno: 8, dataTarget: giorno(16), giorniFinale: 5 })).filter(([, v]) => /Set finale di/.test(v.d)).map(([, v]) => (v.d.match(/Chapter \d+/g) || []).sort());
  vero(x.length >= 2 && x[0].length > 0 && !x[0].some(y => x[1].includes(y)), 'D−5 e D−4 su argomenti diversi: ' + JSON.stringify(x));
});
await t('R9 simulazione senza posto (28/12, trovato da G): la nota dice il giorno, non resta una revisione orfana; chi ha posto non legge niente', async () => {
  const occ = (g, da, a) => ({ inizio: g + 'T' + da, fine: g + 'T' + a }), fa = (cod, o, occupato = []) => P.creaPiano(V(cod, { maxOreGiorno: 6, giorniFinale: 6, ...o }), { oggi: OGGI, adesso: '08:00', unita: LIBRI[cod](4), pid: 'ai-x', rev: 1, occupato: async () => occupato });
  const tipo = (p, d) => (p.giorni.find(g => g.data === d)?.voci || []).filter(v => /~FIN~/.test(v.k)).map(v => v.t.slice(0, 2)).join(), frase = d => 'Non c’è posto per la simulazione ' + d + ': libera un po’ di tempo quel giorno, poi ricalcola.';
  for (const cod of ['BIO', 'ECO']) {
    const base = (await fa(cod, {})).piano; eq([tipo(base, '2027-01-08'), tipo(base, '2027-01-09'), base.nota], ['📝', '🔍', undefined], cod + ' col posto');
    // due buchi da 40′ (80 liberi, ma nessun blocco intero), 20′, niente
    for (const x of [[occ('2027-01-08', '08:40', '16:00'), occ('2027-01-08', '16:40', '23:00')], [occ('2027-01-08', '08:20', '23:00')], [occ('2027-01-08', '08:00', '23:00')]]) { const p = (await fa(cod, {}, x)).piano; vero(tipo(p, '2027-01-08') !== '📝', cod + ' l’8 non c’è'); eq(tipo(p, '2027-01-09'), '📚', cod + ' il 9 niente revisione orfana'); vero((p.nota || '').startsWith(frase('dell’8 gennaio')), cod + ': ' + p.nota); }
    const due = (await fa(cod, {}, [occ('2027-01-08', '08:00', '23:00'), occ('2027-01-05', '08:00', '23:00')])).piano.nota; vero(due.startsWith('Non c’è posto per la simulazione del 5 gennaio e dell’8 gennaio: libera un po’ di tempo in quei giorni, poi ricalcola.'), 'due giorni: ' + due);
    const altri = (await fa(cod, { finestreSettimanali: [1, 2, 3, 4, 6, 0].map(g => ({ giornoSettimana: g, oraInizio: '08:00', oraFine: '23:00' })) })).piano; vero((altri.nota || '').startsWith(frase('dell’8 gennaio')), 'venerdì non si studia: la simulazione manca lo stesso, e si dice');
    const g2 = (await fa(cod, { gradino: 2, oreFisse: true }, [occ('2027-01-08', '08:00', '23:00')])).piano.nota; vero(g2.startsWith('Con questa scelta non c’è posto per la simulazione dell’8 gennaio.'), 'con un taglio: ' + g2);
  }
  const uno = (await fa('ECO', { dataTarget: '2027-01-04' }, [occ('2027-01-01', '08:00', '23:00')])).piano; vero((uno.nota || '').startsWith(frase('del 1° gennaio')), 'primo del mese: ' + uno.nota);
});
// R43 (28/12, trovato da D): «Ricalcola» negli ultimi giorni. `nuovi` = giorni senza lezioni nuove contati da oggi.
await t('R10 ultimi giorni: con `nuovi` le lezioni entrano finché le ore bastano; simulazioni, revisioni e cumulativi stesso giorno e tipo; senza `nuovi` il piano è quello di prima', async () => {
  const g0 = n => sb.ymd(sb.piuGiorni(sb.daYmd(ESAME), -n)), fins = p => p.giorni.flatMap(g => g.voci.filter(v => /~FIN~/.test(v.k)).map(v => g.data + v.t.slice(0, 2))), male = []; let casi = 0, fuori0 = 0, spiegati = 0;
  for (const gf of [3, 4, 5, 6, 7]) for (const cod of ['BIO', 'ECO']) for (const [pers, liv, ore] of [[true, 3, 12], [true, 3, 6], [undefined, 3, 7], [undefined, 2, 4]]) for (const n of [2, 6, 14]) for (const d of [9, 7, 5, 3]) {
    const oggi = g0(d), u = LIBRI[cod](n), v = { ...V(cod), maxOreGiorno: ore, livelloIntensita: liv, personalizzata: pers, giorniFinale: gf, gradino: 1 }, fa = async o => (await P.creaPiano({ ...v, ...o }, { oggi, adesso: '08:00', unita: u, pid: 'ai-x', rev: 1, fatti: {} })).piano, qui = [cod, 'finale', gf, ore + 'h', n, 'arg', d, 'giorni'].join(' ');
    const a = await fa({}), b = await fa({ nuovi: P.giorniFinaleDi(oggi, ESAME) }), f = (b.lezioniFuori || []).length; casi++; fuori0 += (a.lezioniFuori || []).length;
    if (!fins(a).every(x => fins(b).includes(x))) male.push(qui + ': prove ' + fins(a) + ' → ' + fins(b)); if (b.giorni.some(g => g.data >= ESAME)) male.push(qui + ': dopo l’esame');
    const prove = b.giorni.flatMap(g => g.voci).filter(x => /~FIN~/.test(x.k)).reduce((t, x) => t + x.min, 0) / 60; if (f && ((d - 1) * ore - prove) * .85 >= P.daFare(v, u, {}) / 60) { if (pers || f > 1) male.push(qui + ': ' + f + ' fuori con ore sufficienti'); else spiegati++; }   // 1–3: il limite di lezioni al giorno, che l'anteprima dice
  }
  vero(casi === 480 && fuori0 > 500, 'la prova copre il difetto: ' + [casi, fuori0]); eq(male, [], 'casi storti'); vero(spiegati < 10, 'spiegati dal limite dell’intensità: ' + spiegati);
});
await t('R11 quota delle parti finite quando le altre sono uscite dal piano: titoli, taglio cambiato, timer, «(1/2)» nel nome', () => {
  const v = (k, t, intero, min = 32) => ({ k: 'BIO~x~U1~L1' + k, t: 'Cellula · L1 Comprensione' + t, min, ...(intero ? { intero } : {}) }), q = (...l) => Math.round(P.quotaParti(l) * 1000) / 1000;
  eq([q(v('-1', ' (1/2)')), q(v('-1', ' (1/2)'), v('-2', ' (2/2)')), q(v('-1', ' (1/3)'), v('-2', ' (2/3)')), q(v('-1', ' (1/3)'), v('-2', ' (2/3)', 0, 20), v('-3', ' (3/3)', 0, 50))], [.5, 1, .667, 1], 'due e tre parti, minuti diversi');
  eq(q(v('', '')), 1, 'una parte sola'); eq(q({ ...v('', ''), t: 'Cellula (1/2)' }), 1, '«(1/2)» nel titolo del libro, voce intera'); eq(q({ ...v('.r2', ''), t: 'Il cuore (1/2) · L1 Comprensione' }), 1, 'nel titolo e ricalcolata');
  eq([q(v('-1', ' (1/2)'), v('-2.r1', ' (2/3)', [21, 3, .5], 10)), q(v('-1', ' (1/2)'), v('-2.r1', ' (2/3)', [21, 3], 10)), q(v('-1', ' (1/2)'), v('-2.r1', ' (2/3)', [21, 3, .5], 10), v('-3.r1', ' (3/3)', [21, 3, .5]))], [.667, .667, 1], 'da 2 a 3 parti: il pezzo accorciato vale un sesto, anche nei piani vecchi');
  eq([q(v('-1', ' (1/2)'), v('-3.r1', ' (3/4)', [16, 4, .5]), v('-4.r1', ' (4/4)', [16, 4, .5])), q(v('-1', ' (1/2)'), v('-3.r1', ' (3/4)', [16, 4, .5]))], [1, .75], 'da 2 a 4');
  eq([q(v('-1.r1', ' (1/2)', [32, 2, .25], 16)), q(v('-2.r3', ' (2/2)', [40, 2, .5], 40))], [.5, 1], 'il resto l’aveva fatto il timer'); eq(q(v('-2', ' (2/2)'), v('-2.r2', ' (2/2)', [32, 2, .5])), 1, 'finita prima la seconda: la chiave si ripete');
  const f = (d, x) => { const o = {}; sb.AdattaPiano.conSvolto(PIANO(), o, new Map([['U1~L1', { tot: 32, fatto: 0, data: OGGI, fin: 32, v: [], d }]]), x || [], [], OGGI); return o['U1~L1'].quota; };
  eq([f([v('-1', ' (1/2)')]), f([v('-1', ' (1/2)')], [lz('U1', 4)]), f([v('-1', ' (1/2)'), v('-2', ' (2/2)')])], [.5, 1, 1], 'a metà; finita nei materiali; finita a mano');
});
const casi12 = new Set();
await t('R12 (R45) una parte finita su N, con la quota arrotondata al centesimo (0,33 per 1 su 3): non torna in calendario, le altre restano intere', async () => {
  for (const cod of ['BIO', 'ECO']) for (const base of [60, 90, 120, 150, 180, 240]) for (let k = 1; k < 6; k++) {
    const u = LIBRI[cod](2).map(x => ({ ...x, minutiBase: base })), fa = async fatti => (await P.creaPiano(V(cod, { personalizzata: undefined, livelloIntensita: 2, maxOreGiorno: 4, dataTarget: '2027-02-20', gradino: 1 }), { oggi: OGGI, adesso: '08:00', unita: u, pid: 'ai-x', rev: 1, fatti })).piano.giorni.flatMap(g => g.voci).filter(v => v.uid === u[0].uid && v.livelloCognitivo === 1 && !v.isRipassoFSRS);
    const a = await fa({}), n = a.length;
    const q = Math.round(k / n * 100) / 100, b = await fa(Object.fromEntries([1, 2, 3, 4].map(l => [u[0].uid + '~L' + l, { quota: q, data: OGGI }]))); casi12.add(n); eq(b.map(v => v.min), a.slice(k).map(v => v.min), cod + ' ' + k + ' su ' + n + ' (quota ' + q + ')');
  }
  vero(casi12.has(3), 'la prova copre le tre parti: ' + [...casi12]);
});
await t('R13 (C5f) taglio cambiato: ciò che è finito resta finito con qualunque taglio salvato nel piano; una sessione «senza mappe e carte» non dà per fatto L2', () => {
  const f = (taglio, c, x) => { const o = {}, p = PIANO(); p.vincoliAI = { ...p.vincoliAI, taglio, gradino: taglio ? 5 : 1 }; sb.AdattaPiano.conSvolto(p, o, new Map([[c, { tot: 40, fatto: 0, data: OGGI, fin: 40, v: [], d: [{ k: 'BIO~x~' + c, t: 'Cellula', min: 40 }], ...x }]]), [], [], OGGI); return Object.keys(o).filter(k => o[k].quota === 1).sort(); };
  for (const taglio of [undefined, { strumenti: true, finestraIntera: true, ripassi: 0 }]) {
    eq(f(taglio, 'U1~L2', {}), ['U1~L2'], 'mappe e carte già fatte'); eq(f(taglio, 'U1~L1', { f: 4 }), ['U1~L1', 'U1~L2', 'U1~L3', 'U1~L4'], 'sessione intera'); eq(f(taglio, 'U1~L1', { f: 4, s: true }), ['U1~L1', 'U1~L3', 'U1~L4'], 'sessione senza mappe e carte');
  }
});
await t('Tempo: 150 unità che non ci stanno, scala controllata sul calendario, sotto i 5 s su questa macchina', async () => {
  const t0 = Date.now(); await crea('BIO', LIBRI.BIO(150), { livelloIntensita: 2, maxOreGiorno: 4.5, personalizzata: undefined, dataTarget: '2027-01-31' }); vero(Date.now() - t0 < 5000, (Date.now() - t0) + ' ms');
});
console.log('Ricalcola ' + ok + '/' + (ok + ko)); process.exit(ko ? 1 : 0);
