// test/scarichi_lenti.mjs — 24/12 (D): un blocco di PDF che arriva piano, o non arriva mai, nell'app in Claude. Le vere funzioni di artefatto.js (firma → strumento →
// scarica), orologio finto, banda divisa in parti uguali fra gli scarichi vivi, un tocco su «Prova di nuovo» 5 s dopo ogni errore.
// Regola: uno scarico sano deve sempre poter finire. Criterio: si apre sempre, e mai oltre 2,2 volte lo scarico da solo.
// Mondi: «annulla» = l'annullamento libera la rete; «sordo» = no (contratto: «best effort»); «limite» = la piattaforma rifiuta una chiamata senza risposta dopo 130 s.
// Uso: node test/scarichi_lenti.mjs (dopo node build.mjs; TABELLA=1 stampa tutti i numeri)
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
let ok = 0, ko = 0; const vero = (c, m) => { if (c) ok++; else { ko++; console.log('  ✗ ' + m); } if (process.env.TABELLA) console.log((c ? '  ✓ ' : '    ') + m); };
const app = readFileSync('dist/app.js', 'utf8'), chunk = readFileSync('dist/artefatto.js', 'utf8'), pausa = () => new Promise(r => setImmediate(r));

/** `dura` = secondi del blocco da solo; `perse` = quante delle prime richieste non arrivano mai. */
async function gira(dura, perse, mondo, tocco = 5) {
  let ora = 0, id = 0, n = 0, max = 0, annullate = 0; const timer = new Map(), vivi = new Set(), opzioni = [];
  const callTool = (s, tool, input, o = {}) => new Promise((si, no) => {
    const x = { manca: ++n <= perse ? Infinity : dura, si: () => si({ payload: { content: 'QQ==' } }), no, da: ora }; vivi.add(x); max = Math.max(max, vivi.size); opzioni.push(o);
    o.signal?.addEventListener('abort', () => { annullate++; if (mondo !== 'sordo') vivi.delete(x); no({ code: 'cancelled' }); });
  });
  const ctx = { console, performance: { now: () => ora * 1e3 }, setTimeout: (f, ms = 0, ...a) => { timer.set(++id, { f: () => f(...a), t: ora + ms / 1e3 }); return id; }, clearTimeout: i => timer.delete(i), AbortController, Promise, JSON, Date, Math, TextEncoder, Blob, atob, Uint8Array,
    Error, Object, Array, String, Number, URL, Response, localStorage: { getItem: () => null, setItem() {}, removeItem() {} }, claudeRuntime: () => ({ use: async c => c === 'mcp' ? { callTool } : null }), avviso() {}, h: () => ({}), riga: () => ({}), Drive: { stato: {}, cambia() {} }, Privacy: { idDispositivo: () => 'd' }, caricaChunk: async () => 0 };
  vm.createContext(ctx); vm.runInContext('let IB', ctx);   // N34: la firma della build, dichiarata in app.js
  vm.runInContext(app.slice(app.indexOf('const LISTE_IMP'), app.search(/const Stato\s*=/)), ctx); vm.runInContext(chunk + '\n;this.A = Artefatto;', ctx);
  let fatto = 0, tocchi = 0; const errori = [];
  const prova = () => ctx.A.drive('https://www.googleapis.com/drive/v3/files/x?alt=media').then(() => { fatto = ora; }, e => { errori.push([Math.round(ora), String(e.message)]); ctx.setTimeout(() => { tocchi++; prova(); }, tocco * 1e3); });
  prova();
  for (let k = 0; k < 4000 && !fatto && ora < 7200; k++) {
    for (let j = 0; j < 6; j++) await pausa();
    if (fatto) break;
    // le perse non occupano la banda
    const sani = [...vivi].filter(x => x.manca < Infinity), v = sani.length || 1, t1 = Math.min(...[...timer.values()].map(x => x.t), Infinity), t2 = ora + Math.min(...sani.map(x => x.manca), Infinity) * v, t3 = mondo === 'limite' ? Math.min(...[...vivi].map(x => x.da + 130)) : Infinity, t = Math.max(ora, Math.min(t1, t2, t3));
    if (t === Infinity) break;
    for (const x of sani) x.manca -= (t - ora) / v;
    ora = t;
    for (const x of [...vivi]) if (x.manca <= 1e-6) { vivi.delete(x); x.si(); } else if (mondo === 'limite' && ora - x.da >= 130 - 1e-6) { vivi.delete(x); x.no({ code: 'upstream_error' }); }
    for (const [i, x] of [...timer]) if (x.t <= ora + 1e-9) { timer.delete(i); x.f(); }
  }
  for (let j = 0; j < 6; j++) await pausa();
  return { t: Math.round(fatto), n, max, tocchi, errori, restano: [...vivi].filter(x => x.manca < Infinity).length, annullate, opzioni };
}
export { gira };
const DURATE = [30, 96, 190, 200, 240, 280, 400, 600];
for (const mondo of ['annulla', 'sordo']) {
  for (const d of DURATE) { const r = await gira(d, 0, mondo); vero(r.t && r.t <= 2.2 * d, mondo + ', blocco da ' + d + ' s: aperto a ' + (r.t || 'MAI') + ' s (' + (r.t / d).toFixed(2) + ' volte), tocchi ' + r.tocchi + ', scarichi ' + r.n + ', insieme ' + r.max); }
  for (const [p, entro] of [[1, 170], [2, 760]]) { const r = await gira(30, p, mondo); vero(r.t && r.t <= entro, mondo + ', ' + p + ' perse poi un blocco da 30 s: aperto a ' + (r.t || 'MAI') + ' s, tocchi ' + r.tocchi + ', scarichi ' + r.n); }
}
for (const [d, p, entro] of [[30, 0, 30], [96, 0, 110], [120, 0, 160], [30, 1, 165], [30, 2, 295]]) { const r = await gira(d, p, 'limite'); vero(r.t && r.t <= entro, 'limite di 130 s, blocco da ' + d + ' s, perse ' + p + ': aperto a ' + (r.t || 'MAI') + ' s, tocchi ' + r.tocchi + ', scarichi ' + r.n); }
// ogni durata, e chi tocca dopo 1, 5, 20 o 60 s: un blocco arrivato fra l'errore e il tocco non va buttato (lo era: 200 s → 590). Conta l'attesa oltre l'arrivo: al più un tocco
{ let peggio = [0], mai = [], n = 0; for (const mondo of ['annulla', 'sordo', 'limite']) for (const tocco of [1, 5, 20, 60]) for (let d = 11; d <= (mondo === 'limite' ? 129 : 611); d += mondo === 'limite' ? 6 : 24) {
    const r = await gira(d, 0, mondo, tocco), x = (r.t - tocco) / d; n++; if (!r.t || r.max > 3 || r.restano && mondo === 'annulla') mai.push([mondo, tocco, d, r.t, r.max, r.restano]); if (x > peggio[0]) peggio = [x, mondo, tocco, d, r.t]; }
  vero(!mai.length && peggio[0] <= 2.2, n + ' casi: si apre sempre, il peggiore ' + peggio[0].toFixed(2) + ' volte ' + JSON.stringify(peggio.slice(1)) + (mai.length ? ' MAI: ' + JSON.stringify(mai.slice(0, 6)) : '')); }
{ const r = await gira(30, 3, 'sordo'), m = r.errori.map(x => x[1]); vero(!r.t && r.n === 3 && /^Drive non ha risposto in tempo/.test(m[0]) && m.some(x => /^Drive non risponde da \d+ minuti\. Se la rete è buona, chiudi l’app e riaprila; se è lenta, aspetta/.test(x)), 'tre perse: mai un quarto scarico, e la frase dice come uscirne, da ' + (r.errori.find(x => /minuti/.test(x[1])) || [])[0] + ' s'); }
{ const r = await gira(300, 0, 'annulla'); vero(r.annullate === 1 && r.restano === 0 && r.opzioni.every(o => o.cache === false && o.signal), 'arrivato uno, l’altro si annulla e libera la rete; due richieste uguali restano due'); }
console.log((ko ? '' : '✓ ') + 'Scarichi lenti ' + ok + '/' + (ok + ko)); process.exit(ko ? 1 : 0);
