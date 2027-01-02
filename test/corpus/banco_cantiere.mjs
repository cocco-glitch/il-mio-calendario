// test/corpus/banco_cantiere.mjs — 12/12/2026, variante L blocco 4, passo 1 del collaudo coordinato (docs/architettura/quiz-variante-L.md §4): 0 token.
// L1–L5 (CantiereQuiz, src/su-richiesta/07-cantierequiz.ts) girano sulle unità dei 6 libri del banco, prese dai registri dei giri veri
// (test/artifacts/coda-*.json, ignorati da git: contengono testo del libro), e ogni domanda passa dal filtro locale vero (FiltroQuiz.controlla, con F).
// Misura per libro: frasi, candidate (L1), definizioni (L2), domande per tipo, quante passano il filtro, i motivi (la lingua a parte: sui libri
// inglesi le domande del cantiere hanno i termini del libro, che il revisore L7 dovrà tradurre), domande per pagina e la proiezione sul libro.
// Uso: node test/corpus/banco_cantiere.mjs [--esempi N] [--json uscita.json]
// Non è un test di CI (servono i registri locali): è uno strumento di misura.
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url)), SRC = path.join(QUI, '..', '..', 'src'), ART = path.join(QUI, '..', 'artifacts');
const leggi = f => fs.readFileSync(path.join(SRC, f), 'utf8').replace(/\r\n/g, '\n');
const ts = createRequire(import.meta.url)('typescript');
const argv = process.argv.slice(2), opz = k => argv.includes(k) ? argv[argv.indexOf(k) + 1] : null;
const ESEMPI = +(opz('--esempi') || 0);

/** Sandbox: filtro, cervello (per numera, esposta solo qui) e cantiere veri, transpilati al volo; F acceso. */
export function sandbox(ls = { 'imc-quiz-perche': 'richiesta' }) {
  const cq = leggi('07-creaquiz.ts'), riga = re => (cq.match(re) || [''])[0];
  const interni = (leggi('01-util.ts').match(/^function norm\(.*$/m) || [''])[0] + '\nconst CreaQuiz = { interni: (() => { ' + riga(/const n2 = .*;/) + ' ' + riga(/const parole = .*;/) + " const LV = ['Sbarramento','Applicativo','Trabocchetto','Problema','Completamento']; return { n2, parole, LV, limiteTesto: 1e5, leggi: () => '', fontiDi: () => [] }; })() };";
  const cv = leggi('su-richiesta/07-cervelloquiz.ts').replace('  return { crea, rigeneraTutte, lotto, generaInCoda, daPagine', '  globalThis.__cq = { numera, scrivi, revisiona };\n  return { crea, rigeneraTutte, lotto, generaInCoda, daPagine');
  if (!cv.includes('globalThis.__cq')) throw new Error('aggancio di numera non riuscito');
  const js = [leggi('01-json.ts'), interni, leggi('07-rimandi.ts'), leggi('07-locale.ts'), leggi('07-categoriaquiz.ts'), leggi('su-richiesta/07-filtroquiz.ts'), leggi('su-richiesta/07-unita.ts'), leggi('su-richiesta/07-problemi.ts'), leggi('su-richiesta/07-giudizioquiz.ts'), cv, leggi('su-richiesta/07-cantierequiz.ts')]
    .map(s => ts.transpileModule(s, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText).join('\n');
  const sb = { console, setTimeout, clearTimeout, Promise, Date, Math, JSON, LOTTO_DOMANDE: 6, localStorage: { getItem: k => ls[k] ?? null, setItem: (k, v) => { ls[k] = String(v); } },
    mescolaU: a => a.slice(), caricaChunk: async () => undefined, caricaProblemi: async () => vm.runInContext('Problemi', sb), MemoriaIA: { linee: () => '', nota: () => undefined },
    IA: { segnalaQualita: () => undefined, snapshotQuote: () => ({ provider: {} }), chiedi: async () => { throw new Error('rete vietata'); } } };
  vm.createContext(sb);
  vm.runInContext(js + '\n;this.FiltroQuiz = FiltroQuiz; this.CantiereQuiz = CantiereQuiz; this.numera = globalThis.__cq.numera; this.scrivi = globalThis.__cq.scrivi; this.revisiona = globalThis.__cq.revisiona;', sb);
  return sb;
}

export const LIBRI = [['biologia-it', 'it', 'coda-25-v6e-biologia-it.json'], ['chimica-it', 'it', 'coda-23-v6e-chimica-it.json'], ['fisica-it', 'it', 'coda-21-v6e-fisica-it.json'],
  ['fisica', 'en', 'coda-26-v6e-fisica.json'], ['economia', 'en', 'coda-24-v6e-economia.json'], ['farmacologia', 'en', 'coda-22-v6e-farmacologia.json']];

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const sb = sandbox(), corpus = JSON.parse(fs.readFileSync(path.join(QUI, 'libri.json'), 'utf8')).libri, righe = [], esempi = [];
  console.log('libro          lingua pag frasi L1   L2  item  T1  T2  T3  T4 | pronte  %   senza lingua  per pag  proiezione');
  for (const [id, lingua, file] of LIBRI) {
    const f = path.join(ART, file); if (!fs.existsSync(f)) { console.log(id.padEnd(14) + ' registro assente: ' + file); continue; }
    const reg = JSON.parse(fs.readFileSync(f, 'utf8')), st = { pag: 0, frasi: 0, L1: 0, L2: 0, item: 0, T1: 0, T2: 0, T3: 0, T4: 0, pronte: 0, soloLingua: 0, motivi: {} }, altre = [];
    for (const u of reg.fonti || []) {
      const testo = (u.pagine || []).map(p => '[[p. ' + p.n + ']]\n' + (p.testo || '')).join('\n\n'); st.pag += (u.pagine || []).length;
      const { frasi, pag } = sb.numera([{ testo }]), F = frasi.filter(Boolean);
      st.frasi += F.length; st.L1 += F.filter(s => sb.CantiereQuiz.candidata(s)).length; st.L2 += F.filter(s => sb.CantiereQuiz.candidata(s) && sb.CantiereQuiz.definizione(s)).length;
      for (const d of sb.CantiereQuiz.genera(frasi, pag)) {
        st.item++; st[d.tipo]++;
        const copia = JSON.parse(JSON.stringify(d)), p = sb.FiltroQuiz.controlla(copia, testo, altre);
        const lingua_ = p.filter(x => /^parole inglesi/.test(x)), altri = p.filter(x => !/^parole inglesi/.test(x));
        if (!p.length) { st.pronte++; altre.push(copia.q); } else if (!altri.length) { st.soloLingua++; altre.push(copia.q); }
        for (const x of altri) { const k = x.split(/[:(«]/)[0].trim(); st.motivi[k] = (st.motivi[k] || 0) + 1; }
        if (esempi.filter(e => e.libro === id).length < ESEMPI) esempi.push({ libro: id, tipo: d.tipo, q: copia.q, o: copia.o || copia.a, problemi: p });
      }
    }
    const buone = st.pronte + (lingua === 'en' ? st.soloLingua : 0), libroPag = (corpus.find(l => l.id === id) || {}).pagine;
    const proiez = libroPag ? Math.round(buone / st.pag * libroPag) + ' su ' + libroPag + ' p.' : Math.round(buone / st.pag * 300) + ' su 300 p. (ipotesi)';
    righe.push({ id, lingua, ...st, buone, perPagina: +(buone / st.pag).toFixed(2), proiezione: proiez });
    console.log(id.padEnd(14) + ' ' + lingua.padEnd(6) + String(st.pag).padStart(3) + String(st.frasi).padStart(6) + String(st.L1).padStart(5) + String(st.L2).padStart(5) + String(st.item).padStart(6)
      + ['T1', 'T2', 'T3', 'T4'].map(k => String(st[k]).padStart(4)).join('') + ' | ' + String(st.pronte).padStart(6) + String(Math.round(100 * st.pronte / Math.max(1, st.item))).padStart(4)
      + String(st.soloLingua).padStart(13) + String((buone / st.pag).toFixed(2)).padStart(9) + '  ' + proiez);
  }
  console.log('\nmotivi di scarto (lingua esclusa):');
  for (const r of righe) console.log('  ' + r.id.padEnd(14) + Object.entries(r.motivi).sort((a, b) => b[1] - a[1]).map(([k, v]) => v + ' ' + k).join(' · '));
  for (const e of esempi) console.log('\n[' + e.libro + ' ' + e.tipo + '] ' + e.q + '\n   ' + JSON.stringify(e.o) + (e.problemi.length ? '\n   ✗ ' + e.problemi.join(' | ') : ' ✓'));
  if (opz('--json')) fs.writeFileSync(opz('--json'), JSON.stringify({ righe, esempi }, null, 1));
}
