// test/archiviounico.mjs — D5 passo (a) (13/12, docs/architettura/d5-archivio-unico.md): un record 'qdom' per ogni domanda dei
// quiz creati in app, con quiz, pianoId, uid e bloomLevel; contenitore 'qcreato' con le liste per una versione (doppia scrittura).
// Carica lo Stato vero (03-modello.ts) con un disco finto, ArchivioQuiz (app.js) e ArchivioScrivi (chunk archivio-quiz.js),
// transpilati al volo (mai dist/). Due «dispositivi» = due sandbox che si scambiano i record come fa la sync (esporta/unisci).
// Uso: node test/archiviounico.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Archivio unico N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(QUI, '..', 'src');
const leggi = f => fs.readFileSync(path.join(SRC, f), 'utf8').replace(/\r\n/g, '\n');
const ts = createRequire(import.meta.url)('typescript');
const js = f => ts.transpileModule(leggi(f), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText;
const IMPRONTA = ts.transpileModule(leggi('01-util.ts').match(/^function impronta\(.*$/m)[0], { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText;
const pausa = ms => new Promise(ok => setTimeout(ok, ms));

let ok = 0, ko = 0;
async function t(nome, fn) {
  try { await fn(); ok++; console.log('  ✓ ' + nome); }
  catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); }
}
function eq(a, b, m) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error((m || 'atteso') + ': ' + y + ', ottenuto ' + x); }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }

/** Un dispositivo: Stato vero su disco finto, ArchivioQuiz; `chunk()` carica ArchivioScrivi come farebbe caricaChunk. */
function dispositivo({ conChunk = true } = {}) {
  const disco = new Map(), scritture = [], avvisi = [];
  const sb = {
    console: { ...console, warn: (...a) => avvisi.push(a.map(String).join(' ')) }, Date, Map, Set, Promise, JSON, Math, WeakMap, Array, Object, Number, String,
    localStorage: { getItem: () => null },
    DB: { modo: 'idb', apri: async () => Array.from(disco.values()), rimuovi: async ids => { for (const id of ids) disco.delete(id); },
      salva: async rs => { const c = JSON.parse(JSON.stringify(rs)); scritture.push(c); for (const r of c) disco.set(r.id, r); } },
    // stima di Bloom: il contratto del modulo è «bloomLevel = Neuro.bloom(d)», qui una stima qualsiasi ma deterministica
    Neuro: { bloom: d => [1, 2, 3, 4].includes(Number(d.bloomLevel)) ? Number(d.bloomLevel) : d.t === 'fill' ? 1 : 2 },
    Dominio: { domandeDi: () => null }, Banca: { applica: l => l }, trovaScheda: () => null,
  };
  vm.createContext(sb);
  vm.runInContext(js('03-modello.ts') + '\n' + js('07-unionelibro.ts') + '\n' + js('07-unioneparti.ts') + '\n' + IMPRONTA + '\n;this.Stato = Stato;', sb);
  let caricato = false;
  const chunk = () => { if (!caricato) { vm.runInContext(js('su-richiesta/07-archivioquizscrivi.ts') + '\n;this.ArchivioScrivi = ArchivioScrivi;', sb); caricato = true; } };
  sb.caricaChunk = (f, pronto) => { if (f === 'archivio-quiz.js' && sb.conChunk) chunk(); return pronto() ? Promise.resolve() : Promise.reject(new Error('offline')); };
  sb.conChunk = conChunk;
  vm.runInContext(js('07-archivioquiz.ts') + '\n;this.ArchivioQuiz = ArchivioQuiz;', sb);
  const S = sb.Stato, A = sb.ArchivioQuiz;
  const qdom = (quiz, tutte = false) => Array.from(S.rec.values()).filter(r => r.type === 'qdom' && (!quiz || r.quiz === quiz) && (tutte || !r.deleted));
  return { sb, S, A, disco, scritture, avvisi, qdom, chunk, scritti: () => scritture.flat().length };
}
const dom = (id, extra = {}) => ({ id, t: 'mcq', q: 'Domanda ' + id + ': quale enunciato descrive meglio il fenomeno?', o: ['uno', 'due', 'tre', 'quattro'], c: 0, spieg: 'Perché sì.', ...extra });
const quiz = (id, domande, riv = [], extra = {}) => ({ id, type: 'qcreato', updatedAt: 0, titolo: 'Quiz ' + id, materia: 'Biologia', argomento: 'Cellula', cosa: 'quiz',
  creato: '2026-12-13T08:00:00Z', fonti: [], domande, daRivedere: riv, scartate: 0, modelli: [], ...extra });
/** Quiz scritto dal codice di prima del D5 (nessuna firma, nessun record). */
const vecchio = (D, q) => D.S.salva(JSON.parse(JSON.stringify(q)));
/** Sync: B riceve da A (come Drive: unisci dei record dell'altro). */
const sincronizza = (da, a) => a.S.unisci(JSON.parse(JSON.stringify(da.S.esporta())));

// ---------- migrazione ----------
await t('migrazione: un quiz di prima diventa un record per domanda (quiz, pianoId, uid dall\'unità, bloomLevel, stato, ordine)', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-a', [dom('a1', { bloomLevel: 3 }), dom('a2'), dom('a3', { t: 'fill' })], [{ domanda: dom('a4'), motivo: 'citazione assente', tentativi: 1 }],
    { pianoId: 'pk-ai-1', voceId: 'BIO~pk-ai-1~u-cell~L2' }));
  await D.A.migra();
  const l = D.qdom('qc-a').sort((x, y) => (x.stato === y.stato ? 0 : x.stato === 'pronta' ? -1 : 1) || x.ordine - y.ordine);
  eq(l.map(x => [x.d.id, x.stato, x.pianoId, x.uid, x.bloomLevel, !!x.bloomStimato]), [
    ['a1', 'pronta', 'pk-ai-1', 'u-cell', 3, false], ['a2', 'pronta', 'pk-ai-1', 'u-cell', 2, true], ['a3', 'pronta', 'pk-ai-1', 'u-cell', 1, true], ['a4', 'da_rivedere', 'pk-ai-1', 'u-cell', 2, true]]);
  eq([l[3].motivo, l[3].tentativi], ['citazione assente', 1]);
  vero(l.slice(0, 3).every((x, i) => !i || x.ordine > l[i - 1].ordine), 'ordine crescente');
  eq(l.map(x => x.id), ['qd-qc-a~a1', 'qd-qc-a~a2', 'qd-qc-a~a3', 'qd-qc-a~a4']);
});
await t('doppia scrittura: dopo la migrazione il contenitore tiene ancora le liste intere (il codice di prima legge tutto) e la firma', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-b', [dom('b1'), dom('b2')], [{ domanda: dom('b3'), motivo: 'x' }]));
  await D.A.migra();
  const r = D.S.prendi('qc-b');
  eq(r.domande.map(d => d.id), ['b1', 'b2']); eq(r.daRivedere.map(x => x.domanda.id), ['b3']);
  vero(typeof r.firmaQD === 'string' && r.firmaQD.length > 2, 'firmaQD');
  eq(D.A.quiz('qc-b').domande.map(d => d.id), ['b1', 'b2']);
});
await t('lettura: domande dai record; nessuna domanda si perde né si duplica (stesso id due volte nello stesso quiz)', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-c', [dom('c1'), dom('c1', { q: 'gemella con lo stesso id' }), dom('c2')]));
  await D.A.migra();
  eq(D.qdom('qc-c').length, 3); eq(D.A.quiz('qc-c').domande.map(d => d.q.slice(0, 11)), ['Domanda c1:', 'gemella con', 'Domanda c2:']);
  eq(D.A.scheda('qc-c').length, 3); eq(D.A.locali().filter(v => v.sk === 'qc-c').length, 3);
});
await t('idempotenza: la seconda migrazione (anche a ogni sync) non scrive nulla', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-d', Array.from({ length: 20 }, (_, i) => dom('d' + i))));
  await D.A.migra(); const n = D.scritti();
  await D.A.migra(); await D.A.migra();
  eq(D.scritti(), n, 'scritture dopo le migrazioni ripetute');
});

// ---------- scrittura per differenze ----------
await t('modifica di una domanda: si scrivono solo quel record e il contenitore (prima: il quiz intero)', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-e', Array.from({ length: 30 }, (_, i) => dom('e' + i))));
  await D.A.migra(); await D.S.scritto();
  const prima = D.scritture.length, q = D.A.quiz('qc-e');
  await D.A.pronto();
  await D.A.salvaQuiz({ ...q, domande: q.domande.map(d => d.id === 'e7' ? { ...d, spieg: 'Spiegazione corretta.' } : d) });
  const nuove = D.scritture.slice(prima).flat();
  eq(nuove.map(r => r.id).sort(), ['qc-e', 'qd-qc-e~e7']);
  eq(D.A.quiz('qc-e').domande[7].spieg, 'Spiegazione corretta.');
});
await t('domanda tolta: lapide leggera (senza la domanda) che non rinasce alla migrazione; inserita in mezzo: le altre non si riscrivono', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-f', [dom('f1'), dom('f2'), dom('f3')]));
  await D.A.migra(); await D.A.pronto();
  let q = D.A.quiz('qc-f');
  await D.A.salvaQuiz({ ...q, domande: q.domande.filter(d => d.id !== 'f2') });
  const lap = D.S.rec.get('qd-qc-f~f2');
  vero(lap.deleted && !lap.d && lap.quiz === 'qc-f', JSON.stringify(lap));
  await D.A.migra();
  vero(D.S.rec.get('qd-qc-f~f2').deleted, 'la lapide resta');
  q = D.A.quiz('qc-f'); const prima = D.scritture.length;
  await D.A.salvaQuiz({ ...q, domande: [q.domande[0], dom('f9'), q.domande[1]] });
  eq(D.scritture.slice(prima).flat().map(r => r.id).sort(), ['qc-f', 'qd-qc-f~f9']);
  eq(D.A.quiz('qc-f').domande.map(d => d.id), ['f1', 'f9', 'f3']);
});
await t('da rivedere → pronta: lo stesso record cambia stato (niente lapide, niente doppione)', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-g', [dom('g1')], [{ domanda: dom('g2'), motivo: 'fatto assente' }]));
  await D.A.migra(); await D.A.pronto();
  const q = D.A.quiz('qc-g');
  await D.A.salvaQuiz({ ...q, domande: [...q.domande, q.daRivedere[0].domanda], daRivedere: [] });
  eq(D.qdom('qc-g', true).map(x => [x.d && x.d.id, x.stato, !!x.deleted]).sort(), [['g1', 'pronta', false], ['g2', 'pronta', false]]);
});

await t('migrazione rimandata: un quiz già riallineato nel frattempo non si riscrive (updatedAt invariato)', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-r', [dom('r1'), dom('r2')]));
  await D.A.migra(); D.chunk();
  const prima = D.S.prendi('qc-r').updatedAt;
  await D.sb.ArchivioScrivi.migra(['qc-r'], []);
  eq(D.S.prendi('qc-r').updatedAt, prima);
});
await t('una voce senza domanda in una lista non ferma il salvataggio delle altre', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-s', [dom('s1'), null, dom('s2')], [{ motivo: 'senza domanda' }]));
  await D.A.migra();
  eq(D.qdom('qc-s').map(x => x.d.id).sort(), ['s1', 's2']); eq(D.A.quiz('qc-s').domande.map(d => d.id), ['s1', 's2']);
});
// ---------- compatibilità ----------
await t('app vecchia (o salvataggio senza chunk) cambia le liste: valgono le liste finché la migrazione non le riporta nei record', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-h', [dom('h1'), dom('h2')]));
  await D.A.migra();
  const raw = D.S.prendi('qc-h');
  await D.S.salva({ ...raw, domande: [...raw.domande, dom('h3')] });   // il codice di prima: spread del record (firmaQD compresa)
  eq(D.A.quiz('qc-h').domande.map(d => d.id), ['h1', 'h2', 'h3'], 'lettura prima della migrazione');
  await D.A.migra();
  eq(D.qdom('qc-h').map(x => x.d.id).sort(), ['h1', 'h2', 'h3']);
  eq(D.A.quiz('qc-h').domande.map(d => d.id), ['h1', 'h2', 'h3']);
});
await t('chunk non arrivato (offline): salvaQuiz salva il contenitore come prima e nessuna domanda si perde', async () => {
  const D = dispositivo({ conChunk: false });
  await D.A.pronto();   // non rifiuta: avvisa e va avanti
  vero(D.avvisi.some(a => /scrittura per record rimandata/.test(a)), 'avviso in console');
  await D.A.salvaQuiz(quiz('qc-i', [dom('i1'), dom('i2')]));
  eq(D.qdom('qc-i').length, 0); eq(D.A.quiz('qc-i').domande.map(d => d.id), ['i1', 'i2']);
  await D.A.migra();    // ancora offline: nessun errore
  D.sb.conChunk = true; await D.A.migra();
  eq(D.qdom('qc-i').map(x => x.d.id).sort(), ['i1', 'i2']);
});

// ---------- due dispositivi ----------
await t('controllo (com\'era prima): salvando il quiz intero, la sync tiene solo il più recente e la modifica di A si perde', async () => {
  const A = dispositivo(), B = dispositivo();
  await vecchio(A, quiz('qc-k', [dom('k1'), dom('k2')])); sincronizza(A, B);
  let r = A.S.prendi('qc-k'); await A.S.salva({ ...r, domande: r.domande.map(d => d.id === 'k1' ? { ...d, spieg: 'modifica su A' } : d) });
  await pausa(5);
  r = B.S.prendi('qc-k'); await B.S.salva({ ...r, domande: r.domande.map(d => d.id === 'k2' ? { ...d, spieg: 'modifica su B' } : d) });
  sincronizza(B, A); sincronizza(A, B);
  eq(A.S.prendi('qc-k').domande.map(d => d.spieg), ['Perché sì.', 'modifica su B'], 'il difetto che il D5 (a) toglie');
});
await t('due dispositivi cambiano domande diverse dello stesso quiz: dopo la sync restano entrambe le modifiche (prima vinceva il quiz intero più recente)', async () => {
  const A = dispositivo(), B = dispositivo();
  await vecchio(A, quiz('qc-l', [dom('l1'), dom('l2'), dom('l3')]));
  await A.A.migra(); sincronizza(A, B); await B.A.migra();
  await A.A.pronto(); await B.A.pronto();
  let q = A.A.quiz('qc-l'); await A.A.salvaQuiz({ ...q, domande: q.domande.map(d => d.id === 'l1' ? { ...d, spieg: 'modifica su A' } : d) });
  await pausa(5);
  q = B.A.quiz('qc-l'); await B.A.salvaQuiz({ ...q, domande: q.domande.map(d => d.id === 'l3' ? { ...d, spieg: 'modifica su B' } : d) });
  sincronizza(B, A); sincronizza(A, B); await A.A.migra(); await B.A.migra(); sincronizza(A, B); sincronizza(B, A);
  for (const [nome, D] of [['A', A], ['B', B]]) {
    eq(D.A.quiz('qc-l').domande.map(d => d.spieg), ['modifica su A', 'Perché sì.', 'modifica su B'], 'dispositivo ' + nome);
    eq(D.S.prendi('qc-l').domande.map(d => d.spieg), ['modifica su A', 'Perché sì.', 'modifica su B'], 'liste del contenitore su ' + nome);
  }
});
await t('quiz eliminato su un dispositivo: le sue domande diventano lapidi leggere anche sull\'altro', async () => {
  const A = dispositivo(), B = dispositivo();
  await vecchio(A, quiz('qc-m', [dom('m1'), dom('m2')]));
  await A.A.migra(); sincronizza(A, B); await B.A.migra();
  await pausa(5); A.S.elimina('qc-m'); await A.A.migra();
  eq(A.qdom('qc-m').length, 0); vero(A.qdom('qc-m', true).every(x => x.deleted && !x.d), 'lapidi leggere su A');
  vero(A.S.rec.get('qc-m').domande.length === 2, 'la lapide del quiz tiene le liste: niente si perde davvero');
  sincronizza(A, B);
  eq(B.qdom('qc-m').length, 0); eq(B.A.quiz('qc-m'), null);
});
await t('record illeggibili (senza domanda) non rompono la lettura', async () => {
  const D = dispositivo();
  await vecchio(D, quiz('qc-n', [dom('n1')]));
  await D.A.migra();
  D.S.unisci([{ id: 'qd-qc-n~rotto', type: 'qdom', updatedAt: Date.now(), quiz: 'qc-n', stato: 'pronta', ordine: 5 }]);
  eq(D.A.locali().filter(v => v.sk === 'qc-n').map(v => v.d.id), ['n1']);
});

// ---------- prestazioni (CONSTRAINTS: unione < 500 ms e salvataggio < 80 ms a CPU 4× nel browser; qui Node senza rallentamento → un quarto) ----------
await t('prestazioni con 2.000 domande (10 quiz × 200): migrazione, modifica di una domanda, lettura e unione', async () => {
  const D = dispositivo();
  for (let k = 0; k < 10; k++) await vecchio(D, quiz('qc-p' + k, Array.from({ length: 200 }, (_, i) => dom('p' + k + '-' + i, { spieg: 'x'.repeat(600) }))));
  let t0 = performance.now(); await D.A.migra(); const tMig = performance.now() - t0;
  eq(D.qdom().filter(x => /^qc-p/.test(x.quiz)).length, 2000);
  const q = D.A.quiz('qc-p3');
  t0 = performance.now(); const p = D.A.salvaQuiz({ ...q, domande: q.domande.map((d, i) => i === 50 ? { ...d, spieg: 'cambiata' } : d) }); const tSalva = performance.now() - t0; await p;
  t0 = performance.now(); const tutte = D.A.quizTutti().reduce((n, r) => n + r.domande.length, 0); const tLegge = performance.now() - t0;
  eq(tutte >= 2000, true);
  // Quiz da rifare (card di Oggi): una scheda per ogni domanda dovuta, 2.000 richieste
  t0 = performance.now(); let n = 0; for (let k = 0; k < 2000; k++) n += D.A.scheda('qc-p' + (k % 10)).length; const tDovute = performance.now() - t0;
  eq(n, 400000);
  const E = dispositivo(), dati = JSON.parse(JSON.stringify(D.S.esporta()));
  t0 = performance.now(); E.S.unisci(dati); E.A.quizTutti(); const tUnisci = performance.now() - t0;
  console.log('      migrazione ' + tMig.toFixed(0) + ' ms · modifica ' + tSalva.toFixed(1) + ' ms · lettura ' + tLegge.toFixed(1) + ' ms · unione+lettura ' + tUnisci.toFixed(0) + ' ms · 2.000 schede ' + tDovute.toFixed(1) + ' ms');
  vero(tDovute < 8, 'Quiz da rifare, 2.000 schede ' + tDovute.toFixed(1) + ' ms ≥ 8: senza la copia per versione erano 19 ms (Oggi < 130 ms a CPU 4×)');
  vero(tSalva < 20, 'modifica di una domanda ' + tSalva.toFixed(1) + ' ms ≥ 20');
  vero(tLegge < 60, 'lettura di tutti i quiz ' + tLegge.toFixed(1) + ' ms ≥ 60');
  vero(tUnisci < 125, 'unione ' + tUnisci.toFixed(0) + ' ms ≥ 125');
  vero(tMig < 1000, 'migrazione una tantum ' + tMig.toFixed(0) + ' ms ≥ 1000');
});

// ---------- guardie statiche ----------
await t('ogni scrittura di un quiz creato in app passa da ArchivioQuiz.salvaQuiz (niente Stato.salva di qcreato con domande)', () => {
  const file = ['07-creaquiz.ts', 'su-richiesta/07-quizcreato.ts', 'su-richiesta/07-cervelloquiz.ts', 'su-richiesta/07-codaquizqualita.ts'];
  const n = file.reduce((s, f) => s + (leggi(f).match(/ArchivioQuiz\.salvaQuiz\(/g) || []).length, 0);
  vero(n >= 8, 'salvaQuiz chiamato ' + n + ' volte');
  for (const f of file) vero(!/Stato\.salva\((aggiornato|rec|y|r\))\b/.test(leggi(f)), f + ': Stato.salva diretto di un quiz');
  vero(/archivioquizscrivi/.test(fs.readFileSync(path.join(QUI, '..', 'chunks.json'), 'utf8')), 'ArchivioScrivi nel chunk archivio-quiz.js');
  vero(/ArchivioQuiz\.migra\(\)/.test(leggi('09-main.ts')), 'migrazione in MIGRAZIONI');
});

console.log((ko ? '✗ ' : '') + 'Archivio unico ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
