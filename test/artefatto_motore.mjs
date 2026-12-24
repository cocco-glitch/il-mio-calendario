// test/artefatto_motore.mjs — 14/12 fusione F2 (docs/scouting/2026-12-14-fusione-artefatti.md, intervento 1): contratto del motore `sample`
// dentro l'artefatto (chunk artefatto.js) con un `sample` finto. 0 token. Prova: composizione dei turni, livelli Automatica/Manuale,
// errori del contratto (upstream_error, rate_limited, usage_limit, permesso), JSON da riparare, cache su «Rigenera», lavori in parallelo.
// Uso: node test/artefatto_motore.mjs   (dopo node build.mjs; codice di uscita 1 se qualcosa fallisce; ultima riga «Motore N/N»)
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

let ok = 0, ko = 0;
async function t(nome, fn) { try { await fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }

/** Una sandbox nuova per ogni prova: localStorage, finto `sample` che risponde con le funzioni in `risposte`, registro delle chiamate. */
function sandbox(risposte = [], memoria = {}) {
  const chiamate = [];
  let inVolo = 0, massimo = 0;
  const sample = async (turni, o) => {
    chiamate.push({ turni: JSON.parse(JSON.stringify(turni)), o: { ...o, images: o.images ? o.images.length : undefined } });
    inVolo++; massimo = Math.max(massimo, inVolo);
    try { await new Promise(r => setTimeout(r, 5)); const f = risposte.length > 1 ? risposte.shift() : risposte[0]; return f ? f(turni, o) : { text: 'ok', modelTierApplied: o.modelTier, modelApplied: null }; }
    finally { inVolo--; }
  };
  const ls = { ...memoria };
  const ctx = {
    console, setTimeout, clearTimeout, Promise, JSON, Date, Math, TextEncoder, Blob, atob, Uint8Array, Error, Object, Array, String, Number,
    localStorage: { getItem: k => (k in ls ? ls[k] : null), setItem: (k, v) => { ls[k] = String(v); }, removeItem: k => { delete ls[k]; } },
    claudeRuntime: () => ({ use: async c => (c === 'sample' ? sample : null) }),
    avviso: () => {}, h: () => ({}), riga: () => ({}),
  };
  vm.createContext(ctx); vm.runInContext('let IB', ctx);   // N34: la firma della build, dichiarata in app.js
 
  // 20/12 voce 3: i nomi dei livelli di Claude stanno in app.js (un posto solo): la riga vera, non una copia
  vm.runInContext(readFileSync('dist/app.js', 'utf8').match(/const LIVELLI_CLAUDE[^;]*;/)[0], ctx);
  vm.runInContext(readFileSync('dist/artefatto.js', 'utf8') + '\n;globalThis.__A = Artefatto;', ctx);
  return { A: ctx.__A, chiamate, massimo: () => massimo, ls };
}
const MSG = [{ role: 'system', content: 'Sei un tutor.' }, { role: 'user', content: 'Spiega la mitosi.' }];

await t('componi: istruzioni di sistema in testa al primo turno dell\'utente, turni uguali uniti, chiusura con l\'utente', () => {
  const { A } = sandbox();
  const c = A.componi([{ role: 'system', content: 'Regola A' }, { role: 'system', content: 'Regola B' }, { role: 'user', content: 'uno' }, { role: 'user', content: 'due' }, { role: 'assistant', content: 'tre' }], false);
  vero(c.turni.length === 3, JSON.stringify(c.turni));
  vero(c.turni[0].role === 'user' && c.turni[0].content === 'ISTRUZIONI:\nRegola A\n\nRegola B\n\nuno\n\ndue', c.turni[0].content);
  vero(c.turni[1].role === 'assistant' && c.turni[2].role === 'user' && c.turni[2].content === 'Continua.');
});
await t('componi: conversazione che inizia dall\'assistente → turno utente davanti; JSON con lo schema chiesto nell\'ultimo turno', () => {
  const { A } = sandbox();
  const c = A.componi([{ role: 'assistant', content: 'ciao' }, { role: 'user', content: 'dammi i dati' }], true, { type: 'object' });
  vero(c.turni[0].role === 'user' && c.turni[1].role === 'assistant');
  vero(/Rispondi solo con JSON valido/.test(c.turni[2].content) && c.turni[2].content.includes('{"type":"object"}'));
});
await t('componi: immagini data: diventano Blob, il testo delle parti resta', () => {
  const { A } = sandbox();
  const c = A.componi([{ role: 'user', content: [{ type: 'text', text: 'Leggi' }, { type: 'image_url', image_url: { url: 'data:image/png;base64,iVBORw0KGgo=' } }] }], false);
  vero(c.immagini.length === 1 && c.immagini[0].type === 'image/png' && c.turni[0].content === 'Leggi');
});
await t('componi: oltre 250.000 byte si accorcia il turno più lungo dalla coda, l\'inizio resta', () => {
  const { A } = sandbox();
  const lungo = 'INIZIO ' + 'parola '.repeat(60000);
  const c = A.componi([{ role: 'system', content: 'Regola' }, { role: 'user', content: lungo }], false);
  const n = new TextEncoder().encode(JSON.stringify(c.turni)).length;
  vero(c.accorciato && n <= 250000, String(n)); vero(c.turni[0].content.startsWith('ISTRUZIONI:\nRegola\n\nINIZIO'));
  vero(!A.componi(MSG, false).accorciato);
});
await t('livelli Automatica: Standard per scrivere e rivedere, Veloce per le risposte brevi, 2 lavori insieme (17/12); revisore cieco = livello della revisione', () => {
  const { A } = sandbox();
  vero(A.scelte().modo === 'auto' && A.scelte().paralleli === 2);
  vero(A.livelloDi('genera', {}) === 'default' && A.livelloDi('lungo', {}) === 'default' && A.livelloDi('visione', {}) === 'default');
  vero(A.livelloDi('veloce', {}) === 'quick' && A.livelloDi('micro', {}) === 'quick');
  vero(A.livelloDi('revisiona', {}) === 'default' && A.livelloDi('genera', { evita: 'claude-default' }) === 'default');
});
await t('livelli Manuale: scelte per gruppo; valori fuori elenco tornano ai predefiniti', () => {
  const { A } = sandbox([], { 'imc-motore-claude': JSON.stringify({ modo: 'manuale', genera: 'complex', revisione: 'quick', rapide: 'boh', paralleli: 9 }) });
  const s = A.scelte();
  vero(s.genera === 'complex' && s.revisione === 'quick' && s.rapide === 'quick' && s.paralleli === 2, JSON.stringify(s));
  vero(A.livelloDi('genera', {}) === 'complex' && A.livelloDi('genera', { evita: 'x' }) === 'quick');
  const { A: B } = sandbox([], { 'imc-motore-claude': '{non json' }); vero(B.scelte().modo === 'auto');
});
await t('invia: risposta normale con cache, livello mostrato al posto del modello (modelApplied null)', async () => {
  const { A, chiamate } = sandbox([() => ({ text: 'La mitosi…', modelTierApplied: 'default', modelApplied: null })]);
  const x = await A.invia(MSG, 'genera', {}, false, JSON.parse);
  vero(x.testo === 'La mitosi…' && x.prov === 'claude' && x.modello === 'Claude · Standard' && x.uso.out > 0);
  vero(chiamate.length === 1 && chiamate[0].o.cache === true && chiamate[0].o.modelTier === 'default');
  vero(chiamate[0].turni[0].content.startsWith('ISTRUZIONI:\nSei un tutor.'));
});
await t('F2b: il livello scelto da chi chiama vince (giudici = complex, senza cache), un valore fuori elenco no', async () => {
  const { A, chiamate } = sandbox();
  vero(A.livelloDi('revisiona', { livello: 'complex' }) === 'complex' && A.livelloDi('revisiona', { livello: 'enorme' }) === 'default');
  await A.invia(MSG, 'revisiona', { evita: 'claude-default', rifatta: true, livello: 'complex' }, false, JSON.parse);
  vero(chiamate[0].o.modelTier === 'complex' && chiamate[0].o.cache === false, JSON.stringify(chiamate[0].o));
});
await t('invia: «Rigenera» (rifatta) chiede senza cache', async () => {
  const { A, chiamate } = sandbox();
  await A.invia(MSG, 'genera', { rifatta: true }, false, JSON.parse); vero(chiamate[0].o.cache === false);
});
await t('upstream_error: un solo nuovo tentativo automatico, poi errore transitorio', async () => {
  const err = () => { throw Object.assign(new Error('x'), { code: 'upstream_error' }); };
  const a = sandbox([err, () => ({ text: 'ok', modelTierApplied: 'quick' })]);
  vero((await a.A.invia(MSG, 'micro', {}, false, JSON.parse)).testo === 'ok' && a.chiamate.length === 2);
  const b = sandbox([err, err, () => ({ text: 'mai' })]);
  let e = null; try { await b.A.invia(MSG, 'micro', {}, false, JSON.parse); } catch (x) { e = x; }
  vero(e && e.transitorio === true && b.chiamate.length === 2, String(e && e.message));
});
await t('rate_limited: errore 429 transitorio con nuovo tentativo tra 20 s; usage_limit: 30 minuti, non transitorio', async () => {
  const a = sandbox([() => { throw { code: 'rate_limited' }; }]);
  let e = null, t0 = Date.now(); try { await a.A.invia(MSG, 'genera', {}, false, JSON.parse); } catch (x) { e = x; }
  vero(e.stato === 429 && e.transitorio === true && e.riprovaIl - t0 >= 19e3 && e.riprovaIl - t0 <= 21e3 && a.chiamate.length === 1);
  const b = sandbox([() => { throw { code: 'rate_limited', reason: 'usage_limit' }; }]);
  e = null; t0 = Date.now(); try { await b.A.invia(MSG, 'genera', {}, false, JSON.parse); } catch (x) { e = x; }
  vero(e.stato === 429 && !e.transitorio && e.riprovaIl - t0 >= 29 * 60e3 && /limite di utilizzo/.test(e.message));
});
await t('permesso negato dal visore: 403 con l\'istruzione «Consenti», nessun nuovo tentativo', async () => {
  const a = sandbox([() => { throw { code: 'not_granted' }; }]);
  let e = null; try { await a.A.invia(MSG, 'genera', {}, false, JSON.parse); } catch (x) { e = x; }
  vero(e.stato === 403 && /Consenti/.test(e.message) && a.chiamate.length === 1);
});
await t('JSON non valido: un solo nuovo tentativo senza cache con la risposta da riparare; se resta illeggibile errore transitorio', async () => {
  const a = sandbox([() => ({ text: '{"a": 1,,}' }), () => ({ text: '```json\n{"a": 1}\n```' })]);
  const x = await a.A.invia(MSG, 'genera', {}, true, JSON.parse);
  vero(x.j && x.j.a === 1 && a.chiamate.length === 2 && a.chiamate[1].o.cache === false);
  vero(a.chiamate[1].turni.at(-2).role === 'assistant' && /non era valido/.test(a.chiamate[1].turni.at(-1).content));
  const b = sandbox([() => ({ text: 'niente json' })]);
  let e = null; try { await b.A.invia(MSG, 'genera', {}, true, JSON.parse); } catch (y) { e = y; }
  vero(e && e.transitorio && b.chiamate.length === 2);
});
await t('lavori in parallelo: mai più di quelli scelti (2 in Automatica, quanti la piattaforma ne fa girare; 3 in Manuale)', async () => {
  const a = sandbox();
  await Promise.all(Array.from({ length: 6 }, () => a.A.invia(MSG, 'micro', {}, false, JSON.parse)));
  vero(a.massimo() === 2 && a.chiamate.length === 6, String(a.massimo()));
  const b = sandbox([], { 'imc-motore-claude': JSON.stringify({ modo: 'manuale', paralleli: 3 }) });
  await Promise.all(Array.from({ length: 6 }, () => b.A.invia(MSG, 'micro', {}, false, JSON.parse)));
  vero(b.massimo() === 3, String(b.massimo()));
});
console.log((ko ? 'FALLITO ' : '') + 'Motore ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
