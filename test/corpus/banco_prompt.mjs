// test/corpus/banco_prompt.mjs — 11/12/2026 variante L, blocco 1: caratteri dei prompt dei revisori (B) e della scrittura (C) ricostruiti a 0 token
// sulle chiamate registrate di un giro vero (coda_vera.py → test/artifacts/coda-<seme>-<etichetta>.json, ignorato da git: contiene testo del libro).
// STRUMENTO, non test della suite. Usa il codice VERO (src/su-richiesta/07-cervelloquiz.ts, transpilato in vm come test/finestra.mjs).
// B: per ogni chiamata del revisore cieco e delle correzioni, FONTI di allora = car − resto del prompt (esatto dal registro); FONTI nuove = perRevisori()
//    sulle frasi citate dalle domande di quella chiamata (numeri ⟨n⟩ della scrittura riportati all'unità con le citazioni testuali delle correzioni),
//    tenute solo se più corte, come perRevisori(). I vicini si prendono dall'unità intera: stima prudente (il lotto ne ha al più altrettanti).
// C: prompt di scrittura di sole multiple con il cervello di `--base` (predefinito ea4a63f) e con quello di oggi, stesse fonti e richiesta, senza lezioni.
// F (11/12 notte, blocco 2): «perché» dei distrattori su richiesta (imc-quiz-perche = 'richiesta'). Uscita della scrittura: gli «ew» delle risposte registrate
//    (tetto: vale se il fornitore segue lo schema); ingresso: regola e chiavi tolte (msgGenera vero, con F e senza) × chiamate di scrittura; correzioni:
//    i «perche» del JSON registrato + le istruzioni tolte (prompt di revisiona() vero, con F e senza, su una domanda finta) × chiamate. Token = car × tok/car del giro.
// Uso: node test/corpus/banco_prompt.mjs [test/artifacts/coda-1-int1.json …] [--base ea4a63f] [--json riepilogo.json]  (riepilogo in token per banco_l.mjs)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url)), RADICE = path.join(QUI, '..', '..'), SRC = path.join(RADICE, 'src');
const ts = createRequire(import.meta.url)('typescript'), leggi = f => fs.readFileSync(path.join(SRC, f), 'utf8');
const argv = process.argv.slice(2), base = argv.includes('--base') ? argv[argv.indexOf('--base') + 1] : 'ea4a63f';
const file = argv.filter((x, i) => !x.startsWith('--') && argv[i - 1] !== '--base' && argv[i - 1] !== '--json');
if (!file.length) file.push(path.join(RADICE, 'test', 'artifacts', 'coda-1-int1.json'));

const K = { k: null, p: 'sempre' };   // 12/12: F è accesa per difetto; 'sempre' = braccio A (perché dei distrattori in anticipo)
function cervello(sorgente) {
  const cq = leggi('07-creaquiz.ts'), riga = re => (cq.match(re) || [''])[0];
  const interni = (leggi('01-util.ts').match(/^function norm\(.*$/m) || [''])[0] + '\nconst CreaQuiz = { interni: (() => { ' + riga(/const n2 = .*;/) + ' ' + riga(/const parole = .*;/) + ' const LV = []; return { n2, parole, LV, limiteTesto: 1e5, leggi: () => \'\', fontiDi: () => [] }; })() };';
  const cv = sorgente.replace('  return { crea, rigeneraTutte, lotto, generaInCoda, daPagine', '  globalThis.__cq = { perRevisori: typeof perRevisori !== "undefined" ? perRevisori : (f, c, p) => p, msgGenera, numera, revisiona, chiama: f => { chiamata = f; } };\n  return { crea, rigeneraTutte, lotto, generaInCoda, daPagine');
  const js = [leggi('01-json.ts'), interni, leggi('07-rimandi.ts'), leggi('07-locale.ts'), leggi('07-categoriaquiz.ts'), leggi('su-richiesta/07-filtroquiz.ts'), leggi('su-richiesta/07-unita.ts'), leggi('su-richiesta/07-problemi.ts'), leggi('su-richiesta/07-giudizioquiz.ts'), cv].map(s => ts.transpileModule(s, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText).join('\n');
  const sb = { console, Math, JSON, LOTTO_DOMANDE: 6, localStorage: { getItem: k => k === 'imc-quiz-finestra' ? K.k : k === 'imc-quiz-perche' ? K.p : null }, MemoriaIA: { linee: () => '', nota: () => undefined }, IA: {}, mescolaU: a => a.slice(), Date, setTimeout };
  vm.createContext(sb); vm.runInContext(js, sb); return sb.__cq;
}
const ora = cervello(leggi('su-richiesta/07-cervelloquiz.ts'));
const prima = cervello(execFileSync('git', ['show', base + ':src/su-richiesta/07-cervelloquiz.ts'], { cwd: RADICE, encoding: 'utf8' }));

// testi fissi dei prompt (uguali in ea4a63f e oggi): servono a ricavare la lunghezza delle FONTI di allora da `car`
const S1 = 'Sei un revisore severo di quiz universitari italiani. Hai SOLO le fonti. Rispondi in JSON.';
const S2 = "Sei un revisore delle correzioni didattiche. Le FONTI sono l'unica verità. Rispondi in JSON.";
const P1 = (() => { const s = leggi('su-richiesta/07-cervelloquiz.ts'), m = /content: '(Risolvi ogni domanda[^]*?)' \+ specifica \+ '([^]*?)DOMANDE:\\n'/.exec(s);
  if (!m) throw new Error('prompt del revisore cieco non trovato'); return (m[1] + m[2] + 'DOMANDE:').replace(/\\n/g, '\n').replace(/\\'/g, "'"); })();

const riepilogo = {};
for (const f of file) {
  const d = JSON.parse(fs.readFileSync(f, 'utf8')), calls = d.chiamateTutte || [];
  const nome = 'cx-' + 'x'.repeat(8);
  const unita = new Map(d.fonti.map(u => [u.argomento, [{ nome, id: 'x', pagine: '', testo: u.pagine.map(p => '[[' + nome + ', p. ' + p.n + ']]\n' + p.testo).join('\n\n') }]]));
  const lotti = calls.map((x, i) => [i, x]).filter(([, x]) => x.fase === 'genera' && x.grezzo).map(([i, x]) => ({ i, arg: x.arg, domande: x.grezzo.domande || [] }));
  const lottoDi = qs => lotti.reduce((b, L) => { const n = qs.filter(q => L.domande.some(g => String(g.q || '').slice(0, 50) === q.slice(0, 50))).length; return n > b[0] ? [n, L] : b; }, [-1, null])[1];
  const gemella = (L, q) => L.domande.find(g => String(g.q || '').slice(0, 50) === q.slice(0, 50));
  const indice = (frasi, t) => frasi.findIndex((x, j) => j && x === String(t).trim());
  // ancore: citazioni testuali delle correzioni ↔ numeri ⟨s⟩ della scrittura → scarto fra la numerazione del lotto e quella dell'unità
  const scarti = new Map(), corr = [];
  for (const [i, x] of calls.entries()) {
    if (x.fase !== 'correzioni' || !x.rev) continue;
    const dom = x.rev.domande, js = dom.slice(dom.indexOf('\n[{') + 1), tronco = dom.length >= 12000;
    let arr; try { arr = JSON.parse(js); } catch { arr = [...js.matchAll(/\{"i":\d+,"domanda".*?"citazioni":\[[^\]]*\]\}/g)].flatMap(m => { try { return [JSON.parse(m[0])]; } catch { return []; } }); }   // registro troncato: si salta l'elemento rotto
    const L = lottoDi(arr.map(a => a.domanda)), F = unita.get(L.arg), { frasi } = ora.numera(F);
    for (const a of arr) { const g = gemella(L, a.domanda);
      for (const c of a.citazioni || []) { const j = indice(frasi, typeof c === 'string' ? c : c.t); if (j > 0 && g) for (const k of g.cit || []) if (Number.isInteger(k?.s)) (scarti.get(L.i) || scarti.set(L.i, []).get(L.i)).push(j - k.s); } }
    corr.push({ i, fase: 'correzioni', car: x.car, vecchie: tronco ? null : x.car - S2.length - dom.length - '\nFONTI:\n'.length, F, cit: arr.flatMap(a => a.citazioni || []) });
  }
  const mediana = a => a && a.length ? a.slice().sort((x, y) => x - y)[a.length >> 1] : 0;
  const rev = [];
  for (const [i, x] of calls.entries()) {
    if (x.fase !== 'revisiona' || !x.rev) continue;
    const el = x.rev.domande, qs = [...el.matchAll(/^\d+\) (?:\[completamento\] )?(.*)$/gm)].map(m => m[1]), L = lottoDi(qs), F = unita.get(L.arg), { frasi } = ora.numera(F), o = mediana(scarti.get(L.i));
    const cit = qs.flatMap(q => ((gemella(L, q) || {}).cit || []).filter(k => Number.isInteger(k?.s) && frasi[k.s + o]).map(k => frasi[k.s + o]));
    rev.push({ i, fase: 'revisiona', car: x.car, vecchie: x.car - S1.length - P1.length - el.length - 'FONTI:'.length - 1, F, cit });
  }
  console.log('\n== ' + path.basename(f) + ' · ' + calls.length + ' chiamate, ' + calls.reduce((t, x) => t + x.car, 0) + ' caratteri d\'ingresso ==');
  for (const fase of ['genera', 'revisiona', 'correzioni']) console.log('  ' + fase.padEnd(11) + String(calls.filter(x => x.fase === fase).length).padStart(3) + ' chiamate ' + String(calls.filter(x => x.fase === fase).reduce((t, x) => t + x.car, 0)).padStart(7) + ' car');
  console.log('  B · finestra delle frasi citate (solo se più corta, come perRevisori):');
  let tolteB = 0;   // finestra predefinita ± 2, per il riepilogo in token (--json)
  for (const k of [0, 1, 2]) for (const [fase, rr] of [['revisiona', rev], ['correzioni', corr]]) {
    const mis = rr.filter(r => r.vecchie != null), v = mis.reduce((t, r) => t + r.vecchie, 0), car = mis.reduce((t, r) => t + r.car, 0);
    K.k = String(k); const n = mis.reduce((t, r) => t + ora.perRevisori(r.F, r.cit, 'x'.repeat(r.vecchie)).length, 0); K.k = null;
    if (k === 2) tolteB += (v - n) * rr.length / Math.max(1, mis.length);   // le non misurabili come la media delle misurabili
    console.log('    ± ' + k + '  ' + fase.padEnd(11) + mis.length + '/' + rr.length + ' misurabili  FONTI ' + String(v).padStart(6) + ' → ' + String(n).padStart(6) + '  tolti ' + String(v - n).padStart(6) + ' = ' + (car ? (100 * (v - n) / car).toFixed(1) : '—').padStart(4) + '% del prompt');
  }
  const gen = calls.filter(x => x.fase === 'genera'), u0 = d.fonti[0], F0 = unita.get(u0.argomento), o0 = { argomento: u0.argomento, materia: 'Biologia', cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: '' };
  const lun = cq => cq.msgGenera(o0, F0, 6, 0, [], [], '').reduce((t, m) => t + m.content.length, 0), c = lun(prima) - lun(ora);
  console.log('  F · perché dei distrattori su richiesta (imc-quiz-perche = richiesta):');
  const conF = (fn, p) => { K.p = p; try { return fn(); } finally { K.p = 'sempre'; } }, tg = gen.filter(x => x.grezzo);
  const gu = tg.reduce((t, x) => t + JSON.stringify(x.grezzo).length, 0), ew = tg.reduce((t, x) => t + (x.grezzo.domande || []).reduce((u, q) => u + (q.ew === undefined ? 0 : JSON.stringify(q.ew).length + 6), 0), 0);
  const tokOutCar = tg.reduce((t, x) => t + (x.tokOut || 0), 0) / gu, tokInCar = tg.reduce((t, x) => t + (x.tokIn || 0), 0) / tg.reduce((t, x) => t + x.car, 0);
  const regola = lun(ora) - conF(() => lun(ora), 'richiesta');
  console.log('    scrittura, uscita:    «ew» ' + ew + ' car su ' + gu + ' (' + (100 * ew / gu).toFixed(1) + '%) ≈ ' + Math.round(ew * tokOutCar) + ' token d\'uscita (' + tokOutCar.toFixed(3) + ' tok/car del giro)');
  console.log('    scrittura, ingresso:  −' + regola + ' car a chiamata × ' + gen.length + ' = −' + regola * gen.length + ' ≈ ' + Math.round(regola * gen.length * tokInCar) + ' token');
  const istruz = async p => { let u = ''; ora.chiama(async (m, fase) => { if (m[0].content.includes('correzioni')) { u = m[1].content; return { j: { correzioni: [] } }; }
      return { modello: 'x', j: { esiti: [{ i: 0, risposta: 'A', ambigua: false, errori_contenuto: '', errori_italiano: '' }] } }; });
    const q = { t: 'mcq', q: 'Domanda di prova abbastanza lunga?', o: ['a', 'b', 'c', 'd', 'e'], ew: ['1', '2', '3', '4'], e: ['x'], cit: [{ t: 'frase' }] };
    K.p = p; try { await ora.revisiona([q], [{ nome: 'x', id: 'x', pagine: '', testo: 'frase' }], '', '', [{}]); } finally { K.p = 'sempre'; ora.chiama(null); }
    return u.split('\n')[0].length; };
  const ist = (await istruz('sempre')) - (await istruz('richiesta')), cc = calls.filter(x => x.fase === 'correzioni' && x.rev);
  const per = cc.reduce((t, x) => t + [...x.rev.domande.matchAll(/,"perche":"(?:[^"\\]|\\.)*"/g)].reduce((u, m) => u + m[0].length, 0), 0), tc = calls.filter(x => x.fase === 'correzioni').length;
  const corrCar = calls.filter(x => x.fase === 'correzioni').reduce((t, x) => t + x.car, 0), totIn = calls.reduce((t, x) => t + x.car, 0);
  console.log('    correzioni, ingresso: «perche» nel JSON ' + per + ' car (' + cc.length + ' registri) + istruzioni −' + ist + ' × ' + tc + ' = −' + (per + ist * tc) + ' car (' + (100 * (per + ist * tc) / corrCar).toFixed(1) + '% delle correzioni)');
  console.log('    F in tutto: ingresso −' + (regola * gen.length + per + ist * tc) + ' car (' + (100 * (regola * gen.length + per + ist * tc) / totIn).toFixed(1) + '% dell\'ingresso del giro), uscita della scrittura −' + ew + ' car (' + (100 * ew / gu).toFixed(1) + '%)');
  console.log('  C · prompt di scrittura di sole multiple: ' + lun(prima) + ' → ' + lun(ora) + ' car (−' + c + ' a chiamata) × ' + gen.length + ' = −' + c * gen.length + ' (' + (100 * c * gen.length / calls.reduce((t, x) => t + x.car, 0)).toFixed(1) + '% dell\'ingresso del giro)');
  // riepilogo in token per banco_l.mjs: A = giro registrato; BCF = A meno B (± 2), C e F (ingresso e uscita della scrittura)
  const tIn = d.tokIn / totIn, bIn = Math.round(tolteB * tIn), cIn = Math.round(c * gen.length * tIn), fIn = Math.round((regola * gen.length + per + ist * tc) * tIn), fOut = Math.round(ew * tokOutCar);
  riepilogo[path.basename(f)] = { libro: d.libro, pronte: d.pronte, candidate: d.candidate, tokIn: d.tokIn, tokOut: d.tokOut, risparmio: { B: bIn, C: cIn, Fin: fIn, Fout: fOut },
    BCF: { tokIn: d.tokIn - bIn - cIn - fIn, tokOut: d.tokOut - fOut } };
  console.log('  in token: A ' + (d.tokIn + d.tokOut) + ' → BCF ' + (d.tokIn + d.tokOut - bIn - cIn - fIn - fOut) + ' (B −' + bIn + ', C −' + cIn + ', F −' + fIn + ' in −' + fOut + ' out); per pronta '
    + Math.round((d.tokIn + d.tokOut) / d.pronte) + ' → ' + Math.round((d.tokIn + d.tokOut - bIn - cIn - fIn - fOut) / d.pronte));
}
if (argv.includes('--json')) fs.writeFileSync(argv[argv.indexOf('--json') + 1], JSON.stringify(riepilogo, null, 1));
