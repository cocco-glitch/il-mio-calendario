// Confine pubblico: checkpoint ed effetti devono arrivare insieme alla persistenza.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
import ts from '../node_modules/typescript/lib/typescript.js';
const scritture = [];
const disco = new Map();
let guasto = false;
const ctx = vm.createContext({ console, Date, Map, Set, Promise,
  localStorage: { getItem: () => null },
  DB: { apri: async () => Array.from(disco.values()), rimuovi: async ids => { for (const id of ids) disco.delete(id); }, salva: async rs => {
    if (guasto) throw Error('disco pieno');
    const copia = JSON.parse(JSON.stringify(rs)); scritture.push(copia);
    for (const r of copia) disco.set(r.id, r);
  } }
});
const sorgente = fs.readFileSync(new URL('../src/03-modello.ts', import.meta.url), 'utf8') + fs.readFileSync(new URL('../src/07-unionelibro.ts', import.meta.url), 'utf8') + fs.readFileSync(new URL('../src/07-unioneparti.ts', import.meta.url), 'utf8');   // unisciRec: usata da Stato.unisci (22/12)
vm.runInContext(ts.transpileModule(sorgente, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\nthis.Stato = Stato;', ctx);
const S = ctx.Stato;
await S.atomico(() => {
  S.salva({ id: 'sq-a', type: 'statq', n: 1 }, true);
  S.salva({ id: 'qs-a', type: 'quizsessione', corrente: 1 }, true);
});
assert.equal(scritture.length, 1);
assert.deepEqual(scritture[0].map(r => r.id).sort(), ['qs-a', 'sq-a']);
guasto = true;
await assert.rejects(S.atomico(() => S.salva({ id: 'sq-a', type: 'statq', n: 2 }, true)), /disco pieno/);
guasto = false;
await S.atomico(() => S.salva({ id: 'qs-a', type: 'quizsessione', corrente: 2 }, true));
assert.equal(scritture.at(-1).find(r => r.id === 'sq-a').n, 2, 'la riprova conserva gli effetti non ancora scritti');
// Un annullo riuscito dopo un guasto deve restare annullato anche dopo riprova e reload.
guasto = true;
await assert.rejects(S.atomico(() => S.salva({ id: 'prog-a', type: 'progresso', punteggio: 100 }, true)), /disco pieno/);
guasto = false;
S.elimina('prog-a'); await S.scritto();
await S.atomico(() => S.salva({ id: 'qs-a', type: 'quizsessione', corrente: 3 }, true));
ctx.R = vm.runInContext('(function(){' + ts.transpileModule(sorgente, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\nreturn Stato;})()', ctx);
await ctx.R.carica();
assert.equal(ctx.R.prendi('prog-a'), undefined, 'la riprova non deve ripristinare un progresso annullato');
// Anche se l'annullo fallisce, la riprova deve conservare il valore nuovo.
guasto = true;
await assert.rejects(S.atomico(() => S.salva({ id: 'prog-b', type: 'progresso', punteggio: 100 }, true)), /disco pieno/);
await S.salva({ id: 'prog-b', type: 'progresso', punteggio: 20 }, true);
guasto = false;
await S.atomico(() => {});
assert.equal(disco.get('prog-b').punteggio, 20);
// Una versione più recente arrivata dalla sincronizzazione prevale sulla copia da ritentare.
guasto = true;
await assert.rejects(S.atomico(() => S.salva({ id: 'prog-c', type: 'progresso', punteggio: 100 }, true)), /disco pieno/);
guasto = false;
S.unisci([{ id: 'prog-c', type: 'progresso', punteggio: 30, updatedAt: Date.now() + 1000 }]);
await S.scritto(); await S.atomico(() => {});
assert.equal(disco.get('prog-c').punteggio, 30);
// La rimozione fisica deve togliere anche la scrittura pendente.
guasto = true;
await assert.rejects(S.atomico(() => S.salva({ id: 'prog-d', type: 'progresso', punteggio: 100 }, true)), /disco pieno/);
guasto = false;
await S.togliLocale(['prog-d']); await S.atomico(() => {});
assert.equal(disco.has('prog-d'), false);
// I pannelli possono smettere di ascoltare senza lasciare callback o saltare gli altri ascoltatori.
let chiamate=0;
const smetti=S.ascolta(()=>{chiamate++;});
assert.equal(typeof smetti,'function');smetti();S.notifica();await Promise.resolve();assert.equal(chiamate,0);
const visti=[];let smettiA;
smettiA=S.ascolta(()=>{visti.push('a');smettiA();});
const smettiB=S.ascolta(()=>visti.push('b'));
S.notifica();await Promise.resolve();assert.deepEqual(visti,['a','b']);
S.notifica();await Promise.resolve();assert.deepEqual(visti,['a','b','b']);smettiB();
console.log('QuizSessione 8/8');
