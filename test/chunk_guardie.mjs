// test/chunk_guardie.mjs — audit di solidità 17/12 n. 15 (P2-15): ogni nome globale di un chunk usato da un altro posto
// (app.js o un altro chunk) deve avere la guardia. Prima le guardie erano scritte a mano (~250 `typeof X !== 'undefined'`,
// ~170 caricaChunk) e nessun test vedeva quella dimenticata: un ReferenceError solo sul telefono, solo al primo uso.
//
// Come misura: il compilatore TypeScript (stessa versione della build) risolve ogni identificatore al suo simbolo, quindi
// niente falsi allarmi da nomi locali uguali, da tipi (`typeof X.apri` in un tipo sparisce in JS) o da proprietà omonime.
// Un uso fuori dal chunk che lo definisce è GUARDATO se vale almeno una di queste:
//   1. è dentro `typeof X` (la guardia stessa);
//   2. sta nel ramo che un test `typeof X !== 'undefined'` (o `=== 'function'`, con && || ! e ritorno anticipato) rende sicuro;
//      vale anche dentro funzioni create in quel ramo: un globale definito non sparisce più;
//   3. sta in una callback di `.then()` (o dopo un `await`) di una promessa che carica il chunk di X: caricaChunk('c.js', …),
//      Promise.all([...]) o una funzione dell'app che restituisce/aspetta quel caricamento (caricaMotoreStudio, conCrea(f) …);
//   4. sta dentro `try { … }` nella stessa funzione;
//   5. il chunk che lo usa è caricato SOLO dopo il chunk di X (DIPENDENZE qui sotto, ognuna con il perché).
// Gli usi non guardati che c'erano al 19/12 sono congelati in test/chunk_guardie_noti.json (cricchetto: possono solo
// diminuire; uno nuovo fa fallire il test). Per toglierne uno: aggiungere la guardia in src/ e rilanciare con --aggiorna.
// Uso: node test/chunk_guardie.mjs [--aggiorna] [--elenco] [--json]   (--json: solo l'elenco degli usi senza guardia)   (uscita 1 se c'è un uso nuovo senza guardia)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const REPO = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
// CG_RADICE: un altro progetto con src/, chunks.json e tsconfig.json (i casi di test/chunk_guardie_casi.mjs)
const RADICE = process.env.CG_RADICE ? path.resolve(process.env.CG_RADICE) : REPO;
const ts = createRequire(import.meta.url)(path.join(REPO, 'node_modules', 'typescript'));
const NOTI = path.join(RADICE, 'test', 'chunk_guardie_noti.json');
const args = new Set(process.argv.slice(2));

// 5. Chunk caricati solo dopo un altro: chi li carica aspetta prima il chunk elencato. Ogni voce dice dove si vede.
const DIPENDENZE = {
  'testo-wind.js': ['motore-studio.js', 'studio-verifica.js'],   // conTesto (src/su-richiesta/07-lezione.ts): Promise.all([motore, studio-verifica]).then(testo-wind)
  'legami.js': ['cartelle.js'],   // Biblioteca: caricaBibliotecaUI carica cartelle prima della pagina, che carica legami; lezione: Brani.vicine li aspetta tutti e due
  'chiedi-lezione.js': ['motore-studio.js', 'testo-wind.js', 'studio-verifica.js'],   // caricati insieme da lezione.js al primo uso del campo
  'argomento-rami.js': ['studio-nuovo.js', 'piano-adatta.js', 'piano-crea.js'],   // pronta (src/su-richiesta/07-rami2voci.ts): Promise.all([studio-nuovo, piano-adatta, piano-crea]).then(argomento-rami)
  'ripresi.js': ['fonti-studio.js'],   // ultima schermata della lezione (07-lezione.ts): caricaFontiStudio().then(ripresi)
  'quiz-problemi.js': ['quiz-sessione.js'],   // caricaProblemi (07-creaquiz.ts) carica prima Unita
  'correggi.js': ['testo-wind.js', 'motore-studio.js', 'studio-verifica.js'],   // conCor (07-lezione.ts) parte solo dalla lezione aperta, che prima aspetta conTesto (motore, poi testo-wind)
  // editorMano (07-mano.ts) apre l'editor solo quando sono arrivati tutti e due; lettore e pagina-libro caricano l'editor da solo, ma per le sole
  // funzioni PDF → immagine (paginaInImmagine, immagineLettore), che non disegnano a mano. Le mappe sul foglio nascono dall'editor aperto
  'mano-editor.js': ['mano-disegno.js'], 'mappe-mano.js': ['mano-disegno.js'],
  'strumenti-quiz.js': ['motore-studio.js', 'fonti-studio.js'],   // caricaStrumentiQuiz (src/07-sezionispiegazione.ts): Promise.all([motore, fonti]).then(strumenti)
};

// --- posto di ogni file: 'app' o il nome del chunk (stessa regola di build.mjs) ---
const CH = JSON.parse(fs.readFileSync(path.join(RADICE, 'chunks.json'), 'utf8'));
const SR = path.join(RADICE, 'src', 'su-richiesta');
const moduli = fs.readdirSync(SR).filter(f => f.endsWith('.ts')).sort();
const posto = new Map();   // percorso assoluto .ts → posto
for (const f of fs.readdirSync(path.join(RADICE, 'src')).filter(f => f.endsWith('.ts'))) posto.set(path.join(RADICE, 'src', f), 'app');
const delModulo = new Map();
for (const [nome, { moduli: m }] of Object.entries(CH.chunk)) for (const js of m) delModulo.set(js, nome);
for (const js of CH.fuori) delModulo.set(js, '(fuori)');
for (const f of moduli) posto.set(path.join(SR, f), delModulo.get(f.replace(/\.ts$/, '.js')) || 'strumenti-quiz.js');

const tsconfig = ts.parseJsonConfigFileContent(ts.readConfigFile(path.join(RADICE, 'tsconfig.json'), ts.sys.readFile).config, ts.sys, RADICE);
const prog = ts.createProgram([...posto.keys()], tsconfig.options);
const tc = prog.getTypeChecker();
const rel = f => path.relative(RADICE, f).split(path.sep).join('/');
const K = ts.SyntaxKind;

// --- globali di ogni chunk: dichiarazioni di primo livello con un valore ---
/** simbolo → posto, solo per i globali dichiarati in un chunk */
const postoGlobale = new Map();
for (const sf of prog.getSourceFiles()) {
  const p = posto.get(path.resolve(sf.fileName));
  if (!p || p === 'app') continue;
  for (const st of sf.statements) {
    const nomi = ts.isVariableStatement(st) ? st.declarationList.declarations.flatMap(d => nomiLegati(d.name))
      : (ts.isFunctionDeclaration(st) || ts.isClassDeclaration(st) || ts.isEnumDeclaration(st) || ts.isModuleDeclaration(st)) && st.name ? [st.name] : [];
    for (const n of nomi) { const s = tc.getSymbolAtLocation(n); if (s) postoGlobale.set(s, p); }
  }
}
function nomiLegati(n) { return ts.isIdentifier(n) ? [n] : n.elements.flatMap(e => ts.isOmittedExpression(e) ? [] : nomiLegati(e.name)); }

// --- 3. che cosa garantisce una promessa: insieme di chunk caricati quando si risolve ---
const memo = new Map();
const tuttiIChunk = new Set(postoGlobale.values());
function chunkDaPredicato(fn) {   // () => typeof X !== 'undefined' → chunk di X
  const out = new Set(); if (!fn) return out;
  (function giro(n) { if (ts.isTypeOfExpression(n) && ts.isIdentifier(n.expression)) { const p = postoDi(n.expression); if (p) out.add(p); } ts.forEachChild(n, giro); })(fn);
  return out;
}
function postoDi(id) { const s = simbolo(id); return s && postoGlobale.get(s); }
function simbolo(id) {
  let s = ts.isShorthandPropertyAssignment(id.parent) && id.parent.name === id ? tc.getShorthandAssignmentValueSymbol(id.parent) : tc.getSymbolAtLocation(id);
  if (s && s.flags & ts.SymbolFlags.Alias) s = tc.getAliasedSymbol(s);
  return s;
}
const togliParentesi = e => { while (e && (ts.isParenthesizedExpression(e) || ts.isAsExpression(e) || ts.isNonNullExpression(e) || ts.isVoidExpression(e) || ts.isAwaitExpression(e))) e = e.expression; return e; };
/** chunk garantiti quando l'espressione-promessa si risolve */
function garantisce(e) {
  e = togliParentesi(e);
  if (!e || !ts.isCallExpression(e)) return new Set();
  const f = togliParentesi(e.expression);
  if (ts.isIdentifier(f) && f.text === 'caricaChunk') {
    const out = chunkDaPredicato(e.arguments[1]);
    const a = e.arguments[0]; if (a && ts.isStringLiteralLike(a)) out.add(a.text);
    return chiudi(out);
  }
  if (ts.isPropertyAccessExpression(f)) {
    // Promise.all([...]) / Promise.allSettled non garantisce (fallimenti), all sì
    if (ts.isIdentifier(f.expression) && f.expression.text === 'Promise' && f.name.text === 'all' && e.arguments[0] && ts.isArrayLiteralExpression(e.arguments[0]))
      return chiudi(new Set(e.arguments[0].elements.flatMap(x => [...garantisce(x)])));
    // p.then(a) → ciò che garantisce p, più ciò che garantisce la promessa restituita da a
    // p.finally(f) → ciò che garantisce p (un rifiuto passa oltre); p.then(a, b) → si risolve anche dal ramo d'errore b:
    // solo ciò che garantiscono entrambi i rami (rilievo 3 della revisione di b6f90df)
    if (f.name.text === 'then' || f.name.text === 'finally') {
      const base = garantisce(f.expression), cbDi = x => { x = x && togliParentesi(x); return x ? restituisce(ts.isFunctionLike(x) ? x : funzioneDi(x)) : new Set(); };
      if (f.name.text === 'then' && e.arguments[0]) for (const c of cbDi(e.arguments[0])) base.add(c);   // .then(caricaFontiDrive)
      if (f.name.text === 'then' && e.arguments[1]) { const errore = cbDi(e.arguments[1]); return chiudi(new Set([...base].filter(x => errore.has(x)))); }
      return chiudi(base);
    }
  }
  // funzione che restituisce un caricamento: caricaMotoreStudio(), Privacy.conProteggi() …
  const d = funzioneDi(f);
  return d ? new Set(restituisce(d)) : new Set();
}
/** la funzione chiamata da un'espressione: nome, proprietà di un oggetto (anche abbreviata) o metodo */
function funzioneDi(f) {
  f = togliParentesi(f);
  let s = ts.isIdentifier(f) ? simbolo(f) : ts.isPropertyAccessExpression(f) ? tc.getSymbolAtLocation(f.name) : null;
  for (let giri = 0; s && giri < 3; giri++) {
    let d = s.valueDeclaration;
    if (!d) return null;
    if (ts.isShorthandPropertyAssignment(d)) { s = tc.getShorthandAssignmentValueSymbol(d); continue; }
    const v = ts.isVariableDeclaration(d) || ts.isPropertyAssignment(d) || ts.isPropertyDeclaration(d) ? d.initializer && togliParentesi(d.initializer) : d;
    if (v && ts.isIdentifier(v)) { s = simbolo(v); continue; }
    return v && ts.isFunctionLike(v) ? v : null;
  }
  return null;
}
/** chunk garantiti dalla promessa che una funzione restituisce (o dall'await che ne precede il ritorno) */
function restituisce(fn) {
  fn = fn && togliParentesi(fn);
  if (!fn || !(ts.isFunctionDeclaration(fn) || ts.isArrowFunction(fn) || ts.isFunctionExpression(fn) || ts.isMethodDeclaration(fn)) || !fn.body) return new Set();
  if (memo.has(fn)) return memo.get(fn);
  memo.set(fn, new Set());
  let out = new Set();
  if (!ts.isBlock(fn.body)) for (const c of garantisce(fn.body)) out.add(c);
  else {   // vale ciò che garantiscono TUTTI i return: uno senza caricamento annulla la garanzia (rilievo 4)
    let tutti = null;
    (function giro(n) {
      if (n !== fn && ts.isFunctionLike(n)) return;
      if (ts.isReturnStatement(n)) { const g = n.expression ? garantisce(n.expression) : new Set(); tutti = tutti === null ? g : new Set([...tutti].filter(x => g.has(x))); }
      ts.forEachChild(n, giro);
    })(fn.body);
    out = tutti || new Set();
  }
  memo.set(fn, out); return out;
}
/** chunk che una funzione con callback (conCrea(f), conMotoreStudio(f)…) garantisce quando chiama il parametro i */
const memoCb = new Map();
function garantiscePerCallback(fn, i) {
  if (!fn || !ts.isFunctionLike(fn) || !fn.body || !fn.parameters[i] || !ts.isIdentifier(fn.parameters[i].name)) return new Set();
  const chiave = fn.pos + ':' + i + ':' + fn.getSourceFile().fileName;
  if (memoCb.has(chiave)) return memoCb.get(chiave);
  memoCb.set(chiave, new Set());
  const ps = tc.getSymbolAtLocation(fn.parameters[i].name);
  let out = null;
  (function giro(n) {
    if (ts.isIdentifier(n) && n !== fn.parameters[i].name && tc.getSymbolAtLocation(n) === ps) {
      const g = garanziaDi(n, fn);
      out = out === null ? g : new Set([...out].filter(c => g.has(c)));   // vale ciò che garantiscono TUTTI gli usi del parametro
    }
    ts.forEachChild(n, giro);
  })(fn.body);
  memoCb.set(chiave, out || new Set()); return out || new Set();
}

// --- 2. test typeof: che cosa implica la condizione sul chunk (vero: se vera il chunk c'è; falso: se falsa c'è) ---
// Un chunk arriva tutto insieme: `typeof puntiDeboli` garantisce anche sezionePuntiDeboli dello stesso chunk.
function implica(c, ch) {
  c = togliParentesi(c);
  if (!c) return null;
  if (ts.isPrefixUnaryExpression(c) && c.operator === K.ExclamationToken) { const r = implica(c.operand, ch); return r === 'vero' ? 'falso' : r === 'falso' ? 'vero' : null; }
  if (ts.isBinaryExpression(c)) {
    const op = c.operatorToken.kind;
    if (op === K.AmpersandAmpersandToken) return implica(c.left, ch) === 'vero' || implica(c.right, ch) === 'vero' ? 'vero' : null;
    if (op === K.BarBarToken) return implica(c.left, ch) === 'falso' || implica(c.right, ch) === 'falso' ? 'falso' : null;
    const [t, l] = ts.isTypeOfExpression(togliParentesi(c.left)) ? [togliParentesi(c.left), c.right] : ts.isTypeOfExpression(togliParentesi(c.right)) ? [togliParentesi(c.right), c.left] : [];
    if (t && ts.isIdentifier(t.expression) && postoDi(t.expression) === ch && ts.isStringLiteralLike(l)) {
      const uguale = op === K.EqualsEqualsEqualsToken || op === K.EqualsEqualsToken;
      const diverso = op === K.ExclamationEqualsEqualsToken || op === K.ExclamationEqualsToken;
      if (!uguale && !diverso) return null;
      const indefinito = l.text === 'undefined';
      return (uguale !== indefinito) ? 'vero' : 'falso';
    }
  }
  return null;
}
const esce = s => !!s && (ts.isReturnStatement(s) || ts.isThrowStatement(s) || ts.isContinueStatement(s) || ts.isBreakStatement(s)
  || ts.isBlock(s) && s.statements.length > 0 && esce(s.statements[s.statements.length - 1]));

// --- decisione per un uso ---
/** chunk garantiti caricati nel punto n (regola 3), salendo fino a `fino` */
function garanziaDi(n, fino) {
  const out = new Set();
  for (let c = n, a = n.parent; a && a !== fino; c = a, a = a.parent) {
    if ((ts.isFunctionLike(c) || ts.isIdentifier(c)) && ts.isCallExpression(a) && a.arguments.includes(c)) {
      const f = togliParentesi(a.expression);
      const i = a.arguments.indexOf(c);
      // la callback di .finally gira anche sul rifiuto: non garantisce niente (rilievo 3)
      if (ts.isPropertyAccessExpression(f) && f.name.text === 'then' && i === 0) for (const x of garantisce(f.expression)) out.add(x);
      else if (ts.isPropertyAccessExpression(f) && f.name.text === 'finally') { /* nessuna garanzia */ }
      else { const d = funzioneDi(f); if (d) for (const x of garantiscePerCallback(d, i)) out.add(x); }
    }
    for (const x of tuttiIChunk) if (protettoDaIf(c, a, x)) out.add(x);
    // await prima, nello stesso blocco: `await caricaChunk(...)`, `const m = await caricaX()`
    if ((ts.isBlock(a) || ts.isSourceFile(a)) && ts.isStatement(c)) {
      for (const st of a.statements) {
        if (st === c) break;
        (function giro(x) {
          if (ts.isFunctionLike(x)) return;
          // try { await caricaChunk(…) } catch { … }: vale solo se il catch esce (altrimenti si prosegue anche senza chunk)
          if (ts.isTryStatement(x) && x.catchClause && !esce(x.catchClause.block)) { if (x.finallyBlock) giro(x.finallyBlock); return; }
          // un await in un ramo (if, ?:, && || ??, ciclo, switch, catch, ?.) può non avvenire: non garantisce il resto (rilievo 5)
          if (ts.isIfStatement(x) || ts.isConditionalExpression(x) || ts.isIterationStatement(x, false) || ts.isSwitchStatement(x) || ts.isCatchClause(x)
            || ts.isBinaryExpression(x) && [K.AmpersandAmpersandToken, K.BarBarToken, K.QuestionQuestionToken].includes(x.operatorToken.kind)
            || (ts.isCallExpression(x) || ts.isPropertyAccessExpression(x)) && x.questionDotToken) return;
          if (ts.isAwaitExpression(x)) for (const g of garantisce(x.expression)) out.add(g);
          ts.forEachChild(x, giro);
        })(st);
      }
    }
  }
  return chiudi(out);
}
/** c figlio di a: a è un if / ?: / && / || / blocco con ritorno anticipato che rende sicuro il chunk ch in c? */
function protettoDaIf(c, a, ch) {
  if (ts.isIfStatement(a)) { const r = implica(a.expression, ch); return c === a.thenStatement && r === 'vero' || c === a.elseStatement && r === 'falso'; }
  if (ts.isConditionalExpression(a)) { const r = implica(a.condition, ch); return c === a.whenTrue && r === 'vero' || c === a.whenFalse && r === 'falso'; }
  if (ts.isBinaryExpression(a) && c === a.right) {
    const op = a.operatorToken.kind, r = implica(a.left, ch);
    return op === K.AmpersandAmpersandToken && r === 'vero' || op === K.BarBarToken && r === 'falso';
  }
  if ((ts.isBlock(a) || ts.isSourceFile(a) || ts.isCaseClause(a)) && ts.isStatement(c))
    for (const st of a.statements) { if (st === c) break; if (ts.isIfStatement(st) && !st.elseStatement && implica(st.expression, ch) === 'falso' && esce(st.thenStatement)) return true; }
  return false;
}
function chiudi(s) { for (const c of [...s]) for (const d of dipendenze[c] || []) s.add(d); return s; }

// --- 6. chi chiama la funzione: se TUTTE le chiamate avvengono con il chunk caricato, dentro la funzione è sicuro ---
/** indice simbolo → identificatori che lo nominano (tutti i file pubblicati). Una proprietà vale per la sua dichiarazione:
 *  `X.f` dopo `const X = { f }` (o `return { f }`) ha un simbolo nuovo (tipo allargato), con la stessa dichiarazione. */
const indice = new Map();
const canone = s => s && s.flags & ts.SymbolFlags.Property && s.declarations && s.declarations.length ? s.declarations[0] : s;
for (const sf of prog.getSourceFiles()) {
  const p = posto.get(path.resolve(sf.fileName));
  if (!p || p === '(fuori)') continue;
  const metti = (s, n) => { const k = canone(s); if (k) { if (!indice.has(k)) indice.set(k, []); indice.get(k).push(n); } };
  (function giro(n) {
    if (ts.isIdentifier(n)) metti(tc.getSymbolAtLocation(n), n);
    // rilievo 8: { f } nomina anche la funzione f (getSymbolAtLocation dà solo la proprietà); O['f'] nomina la proprietà f
    if (ts.isShorthandPropertyAssignment(n)) metti(tc.getShorthandAssignmentValueSymbol(n), n.name);
    if (ts.isElementAccessExpression(n) && ts.isStringLiteralLike(n.argumentExpression)) metti(tc.getSymbolAtLocation(n.argumentExpression), n.argumentExpression);
    ts.forEachChild(n, giro);
  })(sf);
}
/** punti in cui si chiama la funzione o se ne prende il valore */
function chiamateDi(s, visti = new Set()) {
  if (!s || visti.has(canone(s))) return [];
  visti.add(canone(s));
  const out = [];
  for (const id of indice.get(canone(s)) || []) {
    const pa = id.parent;
    if ((s.declarations || []).some(d => d.name === id)) continue;
    if (ts.isShorthandPropertyAssignment(pa) && pa.name === id && canone(tc.getSymbolAtLocation(id)) !== canone(s)) { const r = chiamateDi(tc.getSymbolAtLocation(id), visti); if (!r) return null; out.push(...r); continue; }
    if (ts.isTypeOfExpression(pa) || inTipo(id)) continue;
    // chiamata o valore preso (`.then(f)`, `onclick: f`, setTimeout(f)): la funzione gira solo dopo che il riferimento è stato
    // valutato, e un globale caricato non sparisce più; quindi ciò che è garantito qui vale anche dentro la funzione.
    out.push(id);
  }
  return out;
}
/** simbolo con cui si chiama una funzione (dichiarazione, const f = () =>, proprietà o metodo di un oggetto) */
function nomeDi(fn) {
  const pa = fn.parent;
  if ((ts.isFunctionDeclaration(fn) || ts.isMethodDeclaration(fn)) && fn.name) return tc.getSymbolAtLocation(fn.name);
  if ((ts.isArrowFunction(fn) || ts.isFunctionExpression(fn)) && pa && (ts.isVariableDeclaration(pa) || ts.isPropertyAssignment(pa) || ts.isPropertyDeclaration(pa)) && pa.initializer === fn) return tc.getSymbolAtLocation(pa.name);
  return null;
}
const memoChiamanti = new Map();
const IN_CORSO = Symbol('in corso');
function garantitoDaiChiamanti(fn, prof) {
  if (memoChiamanti.has(fn)) return memoChiamanti.get(fn);
  if (prof > 8) return new Set();
  memoChiamanti.set(fn, IN_CORSO);
  const chiamate = chiamateDi(nomeDi(fn));
  let out = null, parziale = false;
  for (const c of chiamate || []) {
    const g = garanziaCompleta(c, prof + 1);
    if (g === IN_CORSO) { parziale = true; continue; }   // ricorsione: la prima chiamata da fuori decide
    out = out === null ? new Set(g) : new Set([...out].filter(x => g.has(x)));
  }
  out = chiamate && out ? out : new Set();
  // un risultato che ha saltato un chiamante in corso vale solo dentro questo giro: in cache resterebbe troppo ottimista (rilievo 6)
  if (parziale && prof > 0) memoChiamanti.delete(fn); else memoChiamanti.set(fn, out);
  return out;
}
/** chunk sicuramente caricati nel punto n: regola 3 + il chunk del file stesso + ciò che garantiscono i chiamanti */
function garanziaCompleta(n, prof = 0) {
  const out = garanziaDi(n, undefined);
  const p = posto.get(path.resolve(n.getSourceFile().fileName));
  if (p && p !== 'app') out.add(p);
  for (let a = n.parent; a; a = a.parent) {
    if (!ts.isFunctionLike(a)) continue;
    if (!nomeDi(a)) continue;   // callback anonima: la regola 3 l'ha già vista, si sale alla funzione che la crea
    const g = garantitoDaiChiamanti(a, prof);
    if (g === IN_CORSO) return prof ? IN_CORSO : out;
    for (const x of g) out.add(x);
    break;
  }
  return chiudi(out);
}

// --- 5 automatico: un chunk caricato solo in punti dove un altro è già caricato dipende da quello ---
let dipendenze = { ...DIPENDENZE };
const caricamenti = {}, ignoti = [];   // chunk → chiamate caricaChunk('chunk', …); ignoti: chunk non riconoscibile
for (const sf of prog.getSourceFiles()) {
  const p = posto.get(path.resolve(sf.fileName));
  if (!p || p === '(fuori)') continue;
  (function giro(n) {
    if (ts.isCallExpression(n) && ts.isIdentifier(n.expression) && n.expression.text === 'caricaChunk' && n.arguments[0] && ts.isStringLiteralLike(n.arguments[0]))
      (caricamenti[n.arguments[0].text] ||= []).push(n);
    else if (ts.isCallExpression(n) && ts.isIdentifier(n.expression) && n.expression.text === 'caricaChunk') {
      // rilievo 7: caricaChunk(n, …) con n parametro di una funzione con nome → i chunk sono i letterali che le passano i chiamanti;
      // un sito che resta ignoto vale per tutti i chunk (può caricarne uno qualsiasi, senza ciò che gli altri siti garantiscono)
      const a = togliParentesi(n.arguments[0]); let fn = n.parent; while (fn && !ts.isFunctionLike(fn)) fn = fn.parent;
      const i = fn && a && ts.isIdentifier(a) ? fn.parameters.findIndex(p => ts.isIdentifier(p.name) && p.name.text === a.text) : -1, ch = i >= 0 ? chiamateDi(nomeDi(fn)) : null;
      if (!ch) ignoti.push(n);
      else for (const id of ch) { const call = id.parent; const x = ts.isCallExpression(call) && call.expression === id ? call.arguments[i] : null;
        if (x && ts.isStringLiteralLike(x)) (caricamenti[x.text] ||= []).push(call); else ignoti.push(call); }
    }
    ts.forEachChild(n, giro);
  })(sf);
}
for (let giro = 0; giro < 4; giro++) {
  memo.clear(); memoCb.clear(); memoChiamanti.clear();
  const nuove = {};
  for (const [ch, siti] of Object.entries(caricamenti)) {
    let comuni = null;
    for (const s of siti.concat(ignoti)) { const g = garanziaCompleta(s); comuni = comuni === null ? new Set(g) : new Set([...comuni].filter(x => g.has(x))); }
    comuni.delete(ch);
    const tutte = new Set([...(DIPENDENZE[ch] || []), ...comuni]);
    if (tutte.size) nuove[ch] = [...tutte].sort();
  }
  const prima = JSON.stringify(dipendenze); dipendenze = nuove;
  if (JSON.stringify(nuove) === prima) break;
}
memo.clear(); memoCb.clear(); memoChiamanti.clear();

function guardato(id, sym, pDef, pUso) {
  if ((dipendenze[pUso] || []).includes(pDef)) return 'dipendenza';
  let funzione = null;
  for (let c = id, a = id.parent; a; c = a, a = a.parent) {
    if (ts.isTypeOfExpression(a) && a.expression === c) return 'typeof';
    if (protettoDaIf(c, a, pDef)) return 'if';
    if (!funzione && ts.isTryStatement(a) && c === a.tryBlock && a.catchClause && !rilancia(a.catchClause.block)) return 'try';   // rilievo 9
    if (ts.isFunctionLike(a)) funzione = a;
  }
  if (garanziaDi(id, undefined).has(pDef)) return 'caricato';
  const g = garanziaCompleta(id);
  if (g !== IN_CORSO && g.has(pDef)) return 'chiamanti';
  return null;
}

/** un throw nel catch (fuori da funzioni annidate): l'errore esce lo stesso, il try non protegge */
function rilancia(b) { let r = false; (function giro(x) { if (ts.isFunctionLike(x)) return; if (ts.isThrowStatement(x)) r = true; ts.forEachChild(x, giro); })(b); return r; }
function inTipo(n) {
  for (let a = n.parent, c = n; a; c = a, a = a.parent) {
    if (ts.isTypeNode(a) && !ts.isExpressionWithTypeArguments(a)) return true;
    if (ts.isExpressionWithTypeArguments(a) && a.parent && ts.isHeritageClause(a.parent) && a.parent.token === K.ImplementsKeyword) return true;
    if (ts.isInterfaceDeclaration(a) || ts.isTypeAliasDeclaration(a)) return true;
    if (ts.isExpression(a) || ts.isStatement(a)) return false;
  }
  return false;
}

// --- giro su tutti i file ---
const usi = [];
const conti = { typeof: 0, if: 0, try: 0, caricato: 0, chiamanti: 0, dipendenza: 0 };
for (const sf of prog.getSourceFiles()) {
  const file = path.resolve(sf.fileName), pUso = posto.get(file);
  if (!pUso || pUso === '(fuori)') continue;
  (function giro(n) {
    if (ts.isIdentifier(n)) {
      const s = simbolo(n), pDef = s && postoGlobale.get(s);
      if (pDef && pDef !== pUso && pDef !== '(fuori)' && !inTipo(n) && !(s.declarations || []).some(d => d.name === n)) {
        const g = guardato(n, s, pDef, pUso);
        if (g) conti[g]++;
        else { const { line } = sf.getLineAndCharacterOfPosition(n.getStart()); usi.push({ file: rel(file), riga: line + 1, nome: n.text, chunk: pDef, da: pUso }); }
      }
    }
    ts.forEachChild(n, giro);
  })(sf);
}

// cricchetto: chiave senza numero di riga (le righe si spostano a ogni modifica), con il conteggio per file e nome
const chiave = u => u.file + ' › ' + u.nome;
const ora = {};
for (const u of usi) ora[chiave(u)] = (ora[chiave(u)] || 0) + 1;
const tot = Object.values(conti).reduce((a, b) => a + b, 0);
if (args.has('--json')) { console.log(JSON.stringify({ usi, conti })); process.exit(0); }
console.log('Usi di globali di un chunk fuori dal loro chunk: ' + (tot + usi.length) + ' (guardati ' + tot + ': ' +
  Object.entries(conti).map(([k, v]) => k + ' ' + v).join(', ') + '; senza guardia ' + usi.length + ')');
if (args.has("--elenco")) console.log("Dipendenze:", JSON.stringify(dipendenze));
if (args.has("--elenco")) for (const u of usi) console.log('  ' + u.file + ':' + u.riga + ' ' + u.nome + ' (di ' + u.chunk + ', usato da ' + u.da + ')');
if (args.has('--aggiorna')) {
  const ord = Object.fromEntries(Object.entries(ora).sort(([a], [b]) => a < b ? -1 : 1));
  fs.writeFileSync(NOTI, JSON.stringify({ _leggimi: 'Usi senza guardia congelati da test/chunk_guardie.mjs (audit 17/12 n. 15). Possono solo diminuire: rigenerare con node test/chunk_guardie.mjs --aggiorna dopo aver aggiunto guardie in src/.', noti: ord }, null, 1) + '\n');
  console.log('scritto ' + rel(NOTI) + ': ' + usi.length + ' usi in ' + Object.keys(ord).length + ' coppie file › nome');
  process.exit(0);
}
const noti = fs.existsSync(NOTI) ? JSON.parse(fs.readFileSync(NOTI, 'utf8')).noti : {};
let errori = 0, scesi = 0;
for (const [k, n] of Object.entries(ora)) if (n > (noti[k] || 0)) {
  errori++;
  console.log('  ✗ uso senza guardia: ' + k + ' (' + n + ', prima ' + (noti[k] || 0) + ')');
  for (const u of usi.filter(u => chiave(u) === k)) console.log('      ' + u.file + ':' + u.riga + ' ' + u.nome + ' è di ' + u.chunk + ': aggiungere typeof ' + u.nome + " !== 'undefined' o caricaChunk('" + u.chunk + "', …).then(…)");
}
for (const [k, n] of Object.entries(noti)) if ((ora[k] || 0) < n) scesi++;
if (scesi) console.log('  ↓ ' + scesi + ' coppie noti scese: rigenerare con --aggiorna (stringere è silenzioso)');
if (errori) { console.log('\n✗ ' + errori + ' usi nuovi senza guardia'); process.exit(1); }
console.log('  ✓ nessun uso nuovo senza guardia (noti: ' + Object.values(noti).reduce((a, b) => a + b, 0) + ')');
console.log('TUTTO OK');
