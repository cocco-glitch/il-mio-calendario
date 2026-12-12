// test/corpus/banco_l.mjs — 12/12/2026, variante L blocco 6, passo 1 del collaudo coordinato (docs/architettura/quiz-variante-L.md §4): 0 token.
// Stima dei token per pronta del braccio L prima di spendere un token, sui 6 libri dei registri v6e (test/artifacts/coda-*.json, ignorati da git).
// Per ogni unità la coda chiede blocchi di 6 (LOTTO_DOMANDE): il cantiere vero (CantiereQuiz.genera) dà prima le multiple e poi i completamenti
// fino al 30% del blocco (quotaT3, come scrivi()); il filtro locale vero scarta o manda «parole inglesi» alle correzioni (_correggi), come gruppo().
// Le domande del cantiere passano dal revisiona() vero (finestra B, F acceso) con un fornitore finto che registra i prompt: token d'ingresso =
// caratteri × tok/car delle stesse fasi del registro del libro; uscita = token d'uscita per domanda delle stesse fasi del registro, più la
// traduzione (domanda, corretta e 4 opzioni) per le domande inglesi. Le domande che il cantiere non copre le scrive il ripiego (BCF): costo =
// token per pronta di BCF (banco_prompt.mjs --json). Ipotesi ottimista dichiarata: ogni domanda del cantiere che entra diventa pronta (i revisori
// veri ne bocceranno qualcuna: lo misura il passo 2).
// 12/12 (passo 2b): la scelta per blocco è CantiereQuiz.scegli, la stessa di scrivi(). Nel passo 1 il banco contava completamenti inglesi
// traducibili e l'unità intera quando il codice non lo faceva ancora (il giro vero del passo 2 l'ha smentito: 5 pronte dal cantiere su 72);
// ora il codice fa entrambe le cose (gruppo() manda alle correzioni anche i completamenti con sole «parole inglesi», c.unita in daPagine).
// Uso: node test/corpus/banco_l.mjs [--bcf riepilogo.json] [--domande 12]   (riepilogo: node test/corpus/banco_prompt.mjs <v6e…> --json riepilogo.json)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { sandbox, LIBRI } from './banco_cantiere.mjs';

const QUI = path.dirname(fileURLToPath(import.meta.url)), ART = path.join(QUI, '..', 'artifacts');
const argv = process.argv.slice(2), opz = k => argv.includes(k) ? argv[argv.indexOf(k) + 1] : null;
const DOMANDE = +(opz('--domande') || 12), LOTTO = 6, QUOTA = 0.3;
const bcf = opz('--bcf') ? JSON.parse(fs.readFileSync(opz('--bcf'), 'utf8')) : {};
const corpus = JSON.parse(fs.readFileSync(path.join(QUI, 'libri.json'), 'utf8')).libri;

/** Token per carattere d'ingresso e token d'uscita per domanda delle fasi di revisione del registro. */
function tariffe(reg) {
  const c = reg.chiamateTutte || [], dom = x => x.fase === 'revisiona' ? (x.rev?.domande.match(/^\d+\) /gm) || []).length : (x.rev?.domande.match(/"i":\d+/g) || []).length;
  const fase = f => { const xs = c.filter(x => x.fase === f && x.rev && x.tokIn), car = xs.reduce((t, x) => t + x.car, 0), q = xs.reduce((t, x) => t + dom(x), 0);
    return { inCar: car ? xs.reduce((t, x) => t + x.tokIn, 0) / car : 0.28, outQ: q ? xs.reduce((t, x) => t + (x.tokOut || 0), 0) / q : 0, chiamate: xs.length, q }; };
  const g = c.filter(x => x.fase === 'genera' && x.grezzo && x.tokOut), outCar = g.reduce((t, x) => t + x.tokOut, 0) / Math.max(1, g.reduce((t, x) => t + JSON.stringify(x.grezzo).length, 0));
  return { rev: fase('revisiona'), corr: fase('correzioni'), outCar: outCar || 0.33 };
}

const righe = [];
console.log('libro          lingua unità chiesta | cantiere  mult compl  ripiego | ingresso L  uscita L | tok/pronta  A     BCF    L   (L/BCF) | proiezione in coda');
for (const [id, lingua, file] of LIBRI) {
  const f = path.join(ART, file); if (!fs.existsSync(f)) { console.log(id.padEnd(14) + ' registro assente: ' + file); continue; }
  const reg = JSON.parse(fs.readFileSync(f, 'utf8')), tar = tariffe(reg), sb = sandbox({ 'imc-quiz-perche': 'richiesta', 'imc-quiz-variante': 'L' });
  const car = { revisiona: 0, correzioni: 0 }, nq = { revisiona: 0, correzioni: 0 }, st = { unita: 0, chiesta: 0, mult: 0, compl: 0, ripiego: 0, scartate: 0, inglesi: 0, trad: 0, pag: 0, mPag: 0, cPag: 0 };
  let risposte = new Map();
  sb.IA.chiedi = async (m, fase) => {
    const s = m[0].content, u = m[1].content, k = /correzioni/.test(s) ? 'correzioni' : 'revisiona';
    car[k] += m.reduce((t, x) => t + x.content.length, 0);
    if (k === 'correzioni') { nq.correzioni += (u.match(/"i":\d+/g) || []).length; return { prov: 'finto', modello: 'finto', j: { correzioni: [] } }; }
    const el = u.slice(u.indexOf('DOMANDE:')), qs = [...el.matchAll(/^(\d+)\) (?:\[completamento\] )?(.*)$/gm)]; nq.revisiona += qs.length;
    return { prov: 'finto', modello: 'finto', j: { esiti: qs.map(([, i, q]) => ({ i: +i, risposta: risposte.get(q.trim()) || 'A', ambigua: false, errori_contenuto: '', errori_italiano: '', applicazione_verificata: true })) } };
  };
  for (const u of reg.fonti || []) {
    const testo = (u.pagine || []).map(p => '[[' + 'Libro, p. ' + p.n + ']]\n' + (p.testo || '')).join('\n\n'), fonti = [{ nome: 'Libro', id: 'x', pagine: '', testo }];
    const { frasi, pag } = sb.numera(fonti), altre = [], buone = [];
    st.unita++; st.pag += (u.pagine || []).length;
    for (const { tipo, n, ...d } of sb.CantiereQuiz.genera(frasi, pag)) {   // filtro locale vero, come gruppo(): pulite, da tradurre (_correggi) o scartate
      const p = sb.FiltroQuiz.controlla(d, testo, altre);
      if (p.length && !p.every(x => /^parole inglesi/.test(x))) { st.scartate++; continue; }
      if (p.length) { d._correggi = p; st.inglesi++; } altre.push(d.q); buone.push(d);
    }
    st.mPag += buone.filter(d => d.t === 'mcq').length; st.cPag += buone.filter(d => d.t !== 'mcq').length;
    const usate = new Set();
    for (let fatte = 0; fatte < DOMANDE; fatte += LOTTO) {   // blocchi della coda: prima le multiple, poi i completamenti fino al 30% del blocco (scegli di scrivi)
      const n = Math.min(LOTTO, DOMANDE - fatte), lotto = sb.CantiereQuiz.scegli(buone, testo, undefined, q => !usate.has(q) && !!usate.add(q), n, 0, Math.floor(QUOTA * n)).out;
      st.chiesta += n; st.mult += lotto.filter(d => d.t === 'mcq').length; st.compl += lotto.filter(d => d.t !== 'mcq').length; st.ripiego += n - lotto.length;
      if (!lotto.length) continue;
      risposte = new Map(lotto.map(d => [d.q.trim(), d.t === 'mcq' ? 'A' : d.a[0]]));
      for (const d of lotto) if (d._correggi) st.trad += JSON.stringify({ domanda: d.q, corretta: d.t === 'mcq' ? d.o[0] : d.a[0], opzioni: d.t === 'mcq' ? d.o.slice(1) : [] }).length;
      await sb.revisiona(lotto.map(d => ({ ...d, cit: d.cit })), fonti, '', '', []);
    }
  }
  const tokIn = Math.round(car.revisiona * tar.rev.inCar + car.correzioni * tar.corr.inCar);
  const tokOut = Math.round(nq.revisiona * tar.rev.outQ + nq.correzioni * tar.corr.outQ + st.trad * tar.outCar);
  const b = bcf[file], A = reg.pronte ? Math.round((reg.tokIn + reg.tokOut) / reg.pronte) : null, B = b && b.pronte ? Math.round((b.BCF.tokIn + b.BCF.tokOut) / b.pronte) : null;
  const L = B != null ? Math.round((tokIn + tokOut + st.ripiego * B) / st.chiesta) : null, cantiere = st.mult + st.compl;
  const libroPag = (corpus.find(l => l.id === id) || {}).pagine || 300;
  // proiezione in coda per il tetto di 200 domande del libro: 34 blocchi da 6, in ognuno al massimo 1 completamento (30% di 6, per difetto)
  const multLibro = Math.round(st.mPag / st.pag * libroPag), complLibro = Math.round(st.cPag / st.pag * libroPag), blocchi = Math.ceil(200 / LOTTO);
  const inCoda = Math.min(200, multLibro + Math.min(complLibro, blocchi * Math.floor(QUOTA * LOTTO)));
  righe.push({ id, lingua, ...st, cantiere, car, nq, tokIn, tokOut, tar, A, BCF: B, L, multLibro, complLibro, inCoda, libroPag });
  console.log(id.padEnd(14) + ' ' + lingua.padEnd(6) + String(st.unita).padStart(5) + String(st.chiesta).padStart(8) + ' |' + String(cantiere).padStart(9) + String(st.mult).padStart(6) + String(st.compl).padStart(6)
    + String(st.ripiego).padStart(9) + ' |' + String(tokIn).padStart(11) + String(tokOut).padStart(10) + ' |' + String(A ?? '—').padStart(16) + String(B ?? '—').padStart(7) + String(L ?? '—').padStart(6)
    + (L && B ? ('  ' + (100 * (L / B - 1)).toFixed(0) + '%').padStart(9) : ''.padStart(9)) + ' | ' + multLibro + ' mult + ' + complLibro + ' compl su ' + libroPag + ' p. → dal cantiere ' + inCoda + '/200');
}
console.log('\nper libro: chiamate finte (revisiona / correzioni), domande, caratteri; tariffe del registro (tok/car d\'ingresso, token d\'uscita per domanda)');
for (const r of righe) console.log('  ' + r.id.padEnd(14) + 'cieco ' + r.nq.revisiona + ' dom ' + r.car.revisiona + ' car · correzioni ' + r.nq.correzioni + ' dom ' + r.car.correzioni + ' car · da tradurre '
  + r.inglesi + ' (' + r.trad + ' car) · scartate dal filtro ' + r.scartate + ' · tariffe in ' + r.tar.rev.inCar.toFixed(3) + '/' + r.tar.corr.inCar.toFixed(3) + ' out ' + r.tar.rev.outQ.toFixed(0) + '/' + r.tar.corr.outQ.toFixed(0) + ' per domanda');
if (opz('--json')) fs.writeFileSync(opz('--json'), JSON.stringify(righe, null, 1));
