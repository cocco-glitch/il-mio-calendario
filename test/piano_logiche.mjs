// test/piano_logiche.mjs — voce 4b (20/12/2026, ok dell'utente): logiche dei materiali nel piano AI.
// VincoliPianoAI.logica 'argomento' | 'corso' | 'prereq' | 'misto'; assente = 'corso' (piani esistenti invariati); i piani nuovi nascono 'argomento'.
// Le etichette vengono dall'annotazione AI dell'indice (colonne «argomento» con legenda e «prerequisiti» nelle righe compatte di
// 07-mappapiano.ts), si salvano in UnitaAI (arg, dip) e non si rigenerano: i ricalcoli usano le unità e la logica salvate.
// Libri di prova: biologia (IT) ed economia (EN), argomenti che tornano in capitoli diversi (caso comune nei manuali).
// L'AI finta risponde come un modello: argomento = parola prima dei «:» del titolo, prerequisito = unità precedente dello stesso argomento.
// Uso: node test/piano_logiche.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Logiche N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url)), RAD = path.join(QUI, '..');
const leggi = f => fs.readFileSync(path.join(RAD, 'src', f), 'utf8').replace(/\r\n/g, '\n');
const ts = createRequire(import.meta.url)('typescript');

let ok = 0, ko = 0;
async function t(nome, fn) {
  try { await fn(); ok++; console.log('  ✓ ' + nome); }
  catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); }
}
function eq(a, b, m) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error((m || 'atteso') + ': ' + y + ', ottenuto ' + x); }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }

const sb = { console, Math, Date, JSON, Promise, Set, Map, fetch: async () => { throw new Error('rete vietata nei test'); } };
vm.createContext(sb);
const carica = (f, nome) => vm.runInContext(ts.transpileModule(leggi(f), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.' + nome + ' = ' + nome + ';', sb);
carica('01-json.ts', 'JsonAI'); vm.runInContext(ts.transpileModule(leggi('01-righecarta.ts'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText, sb);
carica('07-fsrs.ts', 'Fsrs'); carica('07-testopdf.ts', 'TestoPdf'); carica('su-richiesta/07-indicepagine.ts', 'IndicePagine'); carica('07-neuro.ts', 'Neuro');
carica('07-pianificatore.ts', 'Pianificatore'); carica('su-richiesta/07-motorepiano.ts', 'MotorePiano'); carica('su-richiesta/07-mappapiano.ts', 'MappaPiano');
const P = sb.Pianificatore, M = sb.MappaPiano;

// ---------- libri di prova: 6 capitoli × 4 sezioni, ogni capitolo torna sugli stessi 4 argomenti ----------
const LIBRI = {
  IT: { arg: ['Membrana', 'Metabolismo', 'Genetica', 'Divisione'], cap: ['Cellula', 'Energia', 'Ereditarietà', 'Regolazione', 'Tessuti', 'Evoluzione'],
    sotto: ['struttura e funzioni', 'trasporto e segnali', 'enzimi e regolazione', 'mutazioni e riparazione', 'controllo del ciclo', 'variazione e selezione'] },
  EN: { arg: ['Demand', 'Supply', 'Markets', 'Labour'], cap: ['Foundations', 'Elasticity', 'Welfare', 'Costs', 'Competition', 'Policy'],
    sotto: ['basic model', 'elasticity and revenue', 'surplus and efficiency', 'costs and margins', 'entry and exit', 'taxes and subsidies'] },
};
function indice(L) {
  const r = []; let p = 1;
  L.cap.forEach((c, i) => { r.push((i + 1) + ' ' + c + ' ' + p); L.arg.forEach((a, j) => { r.push((i + 1) + '.' + (j + 1) + ' ' + a + ': ' + L.sotto[i] + ' ' + p); p += 3; }); });
  return r.join('\n');
}
// AI finta nel formato chiesto dal prompt: legenda «A1=nome», poi «UID|densità|applicazioni|priorità|argomento|prerequisiti|concetti», «FINE»
const finta = (uso = []) => async (msgs, o) => {
  const sys = msgs[0].content, righe = [...msgs[1].content.matchAll(/^(U\d+) \| [^|]* \| (.+)$/gm)].map(m => ({ uid: m[1], tit: m[2] }));
  uso.push({ sys, n: righe.length, maxOut: o.maxOut });
  const nomi = [...new Set(righe.map(r => r.tit.split(':')[0].trim()))], id = n => 'A' + (nomi.indexOf(n) + 1), ultimo = {};
  const out = nomi.map(n => id(n) + '=' + n);
  for (const r of righe) { const a = r.tit.split(':')[0].trim(); out.push(r.uid + '|3|0|0|' + id(a) + '|' + (ultimo[a] || '-') + '|' + a.toLowerCase() + ' base; ' + a.toLowerCase() + ' avanzato'); ultimo[a] = r.uid; }
  return (out.join('\n') + '\nFINE').slice(0, Math.floor(o.maxOut * 3.5));
};
const OGGI = '2027-01-04';
const V = (o = {}) => ({ materiaCodice: 'BIO', archetipo: 'scienze_sperimentali', sorgentiDriveIds: [], dataTarget: '2027-03-29', livelloPartenza: 'da_zero', livelloObiettivo: 4,
  finestreSettimanali: [1, 2, 3, 4, 5, 6].map(g => ({ giornoSettimana: g, oraInizio: '15:00', oraFine: '19:00' })), maxOreGiorno: 3, ...o });
const crea = (lingua, o = {}, ia = finta()) => P.creaPiano(V(o), { oggi: OGGI, testoIndice: indice(LIBRI[lingua]), pid: 'ai-log-' + lingua, ia });
/** Voci di studio (L1–L4, non i ripassi): per giorno, gli argomenti delle loro unità. */
const giorniArg = (piano) => { const arg = new Map(piano.unita.map(u => [u.uid, u.arg])); return piano.giorni.map(g => g.voci.filter(v => v.uid && v.livelloCognitivo && !v.isRipassoFSRS).map(v => arg.get(v.uid))).filter(a => a.length); };
const mediana = a => { const s = a.slice().sort((x, y) => x - y); return s[(s.length - 1) >> 1]; };
const distinti = (piano) => mediana(giorniArg(piano).map(a => new Set(a).size));
const cambi = (piano) => giorniArg(piano).reduce((n, a) => n + a.filter((x, i) => i && x !== a[i - 1]).length, 0);
const firma = (piano) => JSON.stringify(piano.giorni.map(g => [g.data, g.voci.map(v => v.k + '@' + v.ora + '+' + v.min)]));
const ordineL1 = (piano) => piano.giorni.flatMap(g => g.voci.filter(v => v.livelloCognitivo === 1 && !v.isRipassoFSRS && /~L1(-1)?$/.test(v.k)).map(v => v.uid));

for (const lingua of ['IT', 'EN']) {
  const L = LIBRI[lingua];
  await t(lingua + ': l\'annotazione salva argomento (nome dalla legenda) e prerequisiti in ogni unità', async () => {
    const uso = [], r = await crea(lingua, { logica: 'argomento' }, finta(uso));
    eq(r.fonte, 'ai', 'fonte'); const u = r.piano.unita;
    eq(u.length, 24, 'unità'); vero(u.every(x => L.arg.includes(x.arg)), 'argomento = nome della legenda: ' + u.map(x => x.arg).join(','));
    eq(u.filter(x => x.arg === L.arg[1]).map(x => x.dip), [[], ['U2'], ['U6'], ['U10'], ['U14'], ['U18']], 'prerequisiti dello stesso argomento');
    vero(/argomento/i.test(uso[0].sys) && /prerequisit/i.test(uso[0].sys), 'il prompt chiede argomento e prerequisiti');
    eq(r.piano.vincoliAI.logica, 'argomento', 'logica salvata nel piano');
    eq(u.map(x => x.prereq.length), [0].concat(Array(23).fill(1)), 'prerequisiti dell\'indice conservati (Ordine del corso resta possibile)');
  });
  await t(lingua + ': «Per argomento» — argomenti distinti per giorno (mediana) < «Ordine del corso»', async () => {
    const a = (await crea(lingua, { logica: 'argomento' })).piano, c = (await crea(lingua, { logica: 'corso' })).piano;
    const da = distinti(a), dc = distinti(c);
    console.log("    " + lingua + ": argomenti distinti per giorno, mediana: argomento " + da + " · corso " + dc);
    vero(da < dc, 'argomento ' + da + ' < corso ' + dc);
    eq(a.unita.length, c.unita.length, 'stesse unità'); vero(!a.nota === !c.nota, 'stessa copertura (piano intero o parziale per entrambi)');
  });
  await t(lingua + ': logica assente = voci identiche a «Ordine del corso» e a un piano senza etichette (piani esistenti invariati)', async () => {
    const x = (await crea(lingua, {})).piano, c = (await crea(lingua, { logica: 'corso' })).piano;
    eq(firma(x), firma(c), 'assente = corso');
    const nude = x.unita.map(({ arg, dip, ...u }) => u);
    const y = P.compilaTimelineNeuro(nude, x.vincoliAI, P.calcolaFattibilita(x.vincoliAI, nude, { oggi: OGGI, occupato: [] }), null, { oggi: OGGI, pid: x.id });
    const z = P.compilaTimelineNeuro(x.unita, x.vincoliAI, P.calcolaFattibilita(x.vincoliAI, x.unita, { oggi: OGGI, occupato: [] }), null, { oggi: OGGI, pid: x.id });
    eq(firma(z), firma(y), 'le etichette non cambiano un piano senza logica');
  });
  await t(lingua + ': «Prerequisiti prima» — ogni L1 dopo i suoi prerequisiti, a pari condizioni l\'ordine dell\'indice (non la densità)', async () => {
    const r = await crea(lingua, { logica: 'prereq' }), o = ordineL1(r.piano), pos = new Map(o.map((u, i) => [u, i]));
    eq(o.length, 24, 'tutte le lezioni in calendario');
    vero(r.piano.unita.every(u => (u.dip || []).every(d => pos.get(d) < pos.get(u.uid))), 'prerequisiti rispettati');
    // densità al contrario dell'indice: con «prereq» non conta
    const u2 = r.piano.unita.map((u, i) => ({ ...u, densita: 1 + (i % 5) })), v = r.piano.vincoliAI;
    const p2 = P.compilaTimelineNeuro(u2, v, P.calcolaFattibilita(v, u2, { oggi: OGGI, occupato: [] }), null, { oggi: OGGI, pid: 'x' });
    const ord = P.ordineLogica(u2, 'prereq').map(u => u.uid);
    eq(ord, u2.map(u => u.uid), 'senza vincoli in più resta l\'ordine dell\'indice'); vero(ordineL1(p2).length === 24, 'piano completo');
  });
  await t(lingua + ': «Misto» — più cambi di argomento nello stesso giorno, dentro lo stesso capitolo, che «Per argomento»', async () => {
    const m = (await crea(lingua, { logica: 'misto' })).piano, a = (await crea(lingua, { logica: 'argomento' })).piano;
    console.log('    ' + lingua + ': cambi di argomento nei giorni, misto ' + cambi(m) + ' · argomento ' + cambi(a));
    vero(cambi(m) > cambi(a), 'misto ' + cambi(m) + ' > argomento ' + cambi(a));
  });
}
await t('Senza etichette (AI assente o fallita) ogni logica ripiega su «Ordine del corso»: stesse voci, 0 token', async () => {
  const sen = await P.creaPiano(V({ logica: 'argomento' }), { oggi: OGGI, testoIndice: indice(LIBRI.IT), pid: 'ai-log-IT' });
  const cor = await P.creaPiano(V({ logica: 'corso' }), { oggi: OGGI, testoIndice: indice(LIBRI.IT), pid: 'ai-log-IT' });
  eq(sen.fonte, 'toc'); eq(sen.tokenStimati, 0); eq(firma(sen.piano), firma(cor.piano), 'stesse voci');
});
await t('Ricalcolo: unità ed etichette salvate, nessuna nuova chiamata AI, stessa logica', async () => {
  const r = (await crea('EN', { logica: 'argomento' })).piano;
  let chiamate = 0;
  const r2 = await P.creaPiano(r.vincoliAI, { oggi: OGGI, unita: r.unita, pid: r.id, ia: async () => { chiamate++; return ''; } });
  eq(chiamate, 0, 'nessuna chiamata'); eq(firma(r2.piano), firma(r), 'stesso piano'); eq(r2.piano.vincoliAI.logica, 'argomento');
});
// ---------- voce 4c (20/12, ok utente): Ricalcola con l'«Ordine» su un piano già esistente ----------
for (const lingua of ['IT', 'EN']) {
  await t(lingua + ': piano vecchio senza etichette → etichette una volta (solo argomento e prerequisiti), «Per argomento» migliora, «corso» identico', async () => {
    const vecchio = (await P.creaPiano(V({}), { oggi: OGGI, testoIndice: indice(LIBRI[lingua]), pid: 'ai-old-' + lingua })).piano;
    vero(!vecchio.vincoliAI.logica && vecchio.unita.every(u => !u.arg), 'piano vecchio: nessuna logica, nessuna etichetta');
    const prima = JSON.stringify(vecchio.unita.map(u => [u.uid, u.densita, u.minutiBase, u.concettiChiave, u.prereq]));
    const uso = [], stima = M.stima(vecchio.unita), r = await M.annotaIndice(vecchio.unita, vecchio.vincoliAI, null, finta(uso));
    eq(uso.length, 1, 'una chiamata per 24 unità'); eq(r.tokenStimati, stima, 'la stima mostrata sotto la tendina = token dell\'annotazione');
    vero(vecchio.unita.every(u => LIBRI[lingua].arg.includes(u.arg)), 'etichette scritte sulle unità salvate');
    eq(JSON.stringify(vecchio.unita.map(u => [u.uid, u.densita, u.minutiBase, u.concettiChiave, u.prereq])), prima, 'densità, minuti, concetti e prerequisiti dell\'indice invariati');
    const ric = async (logica, ia) => (await P.creaPiano({ ...vecchio.vincoliAI, logica }, { oggi: OGGI, unita: vecchio.unita, pid: vecchio.id, ia })).piano;
    eq(firma(await ric('corso')), firma(vecchio), '«Ordine del corso» = voci identiche al piano vecchio');
    let chiamate = 0; const a = await ric('argomento', async () => { chiamate++; return ''; }), c = await ric('corso');
    eq(chiamate, 0, '2° ricalcolo: etichette riusate, 0 chiamate'); eq(a.vincoliAI.logica, 'argomento', 'la scelta diventa la logica salvata');
    console.log('    ' + lingua + ': piano vecchio ricalcolato, argomenti distinti per giorno (mediana): argomento ' + distinti(a) + ' · corso ' + distinti(c));
    vero(distinti(a) < distinti(c), 'argomento ' + distinti(a) + ' < corso ' + distinti(c));
  });
}
await t('Stima dei token dell\'annotazione: ~7k a 150 unità, ~13-15k a 300, tetto a 3 blocchi', async () => {
  const u = n => Array.from({ length: n }, (_, i) => ({ uid: 'U' + (i + 1), titolo: 'Sezione ' + (i + 1) + ' del capitolo ' + (1 + (i >> 3)), pagine: [i * 3 + 1, i * 3 + 3] }));
  const s150 = M.stima(u(150)), s300 = M.stima(u(300)), s600 = M.stima(u(600));
  console.log('    stima: 150 unità ' + s150 + ' · 300 unità ' + s300 + ' · 600 unità ' + s600);
  vero(s150 > 6000 && s150 < 8500, '150: ' + s150); vero(s300 > 12000 && s300 < 16000, '300: ' + s300); eq(s600, s300, 'oltre 300 unità non si annota (3 blocchi)');
});
await t('Righe con colonne mancanti o legenda assente: concetti salvi, argomento solo se valido', async () => {
  const x = M.leggiRighe('A1=Termodinamica\nU1|3|0|0|A1|-|entalpia; entropia\nU2|2|1|0|A9|U1 U7|lavoro\nU3|4|0|0|calore specifico\nFINE', 400);
  eq(x.map(r => [r.uid, r.arg || '', (r.dip || []).join(' '), r.concettiChiave.length]), [['U1', 'Termodinamica', '', 2], ['U2', '', 'U1 U7', 1], ['U3', '', '', 1]], 'A9 senza legenda: nessun argomento');
});
await t('Tendina «Ordine» unica: wizard e Ricalcola usano PianiAI.sceltaOrdine (LOGICHE); salvata nella bozza e nei vincoli', async () => {
  const s = leggi('su-richiesta/07-pianocrea.ts'), a = leggi('su-richiesta/07-adattapiano.ts'), pa = leggi('07-pianiai.ts');
  eq(P.LOGICHE.map(x => x[0]), ['argomento', 'corso', 'prereq', 'misto'], 'le 4 logiche, una sola definizione');
  vero(/PianiAI\.sceltaOrdine\('argomento', usaAI\)/.test(s), 'wizard: predefinita «Per argomento», spenta con «Mappa con l\'AI» spenta');
  vero(/selettore\(Pianificatore\.LOGICHE/.test(pa) && (pa.match(/selettore\(Pianificatore\.LOGICHE/g) || []).length === 1 && !/LOGICHE/.test(s + a), 'un solo selettore delle logiche');
  vero(/sceltaOrdine\(p\.vincoliAI\.logica \|\| 'argomento'\)/.test(pa), 'Ricalcola: predefinita la logica salvata, «Per argomento» per i piani vecchi');
  const ric = leggi('su-richiesta/07-ricalcola.ts');   // 23/12: il foglio è l'anteprima
  vero(!/LOGICHE/.test(ric) && /PianiAI\.ordine\(p0\)/.test(ric) && /logica: r\.p === p0 \? ord\.s\.value/.test(ric) && /await ord\.prima\(\)/.test(ric), 'Ricalcola: tendina nel foglio, logica nei vincoli, etichette prima del ricalcolo');
  vero(/logica: logica\.value/.test(s), 'logica nei vincoli'); vero(/lg: logica\.value/.test(s) && /logica\.value = a\.lg/.test(s), 'bozza');
});

console.log('\nLogiche ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
