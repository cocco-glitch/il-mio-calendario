// M4 (23/12): la taratura del ricordo (src/su-richiesta/07-taratura.ts) su studenti inventati di cui si conosce la memoria vera.
// Si prova che NON si propone a chi è nella media, che si propone a chi dimentica più in fretta o più piano, e che poi il giorno del ripasso è più giusto.
// Uso: node test/taratura.mjs [quanti studenti per caso, predefinito 24]
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { fileURLToPath } from 'node:url'; import ts from 'typescript';
const QUI = path.dirname(fileURLToPath(import.meta.url)), sb = {}; vm.createContext(sb);
for (const [f, n] of [['07-fsrs.ts', 'Fsrs'], ['su-richiesta/07-taratura.ts', 'Taratura']]) vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(QUI, '..', 'src', f), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.' + n + ' = ' + n + ';', sb);
const { Fsrs, Taratura } = sb, N = +process.argv[2] || 24; let ko = 0, tot = 0;
const ok = (c, m) => { tot++; if (!c) ko++; console.log((c ? '  ✓ ' : '  ✗ ') + m); };
const caso = seme => { let a = seme >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
/** Studente che ripassa col calendario dell'app (mira al 90%), salta il 35% dei giorni, 8 carte nuove al giorno; ricorda con stabilità vera = s × q. */
function studente(n, q, seme, k = 1) {
  const rnd = caso(seme), carte = [], giorno = x => new Date(Date.UTC(2026, 0, 1 + x)).toISOString().slice(0, 10); let utili = 0;
  for (let g = 0; utili < n; g++) {
    if (rnd() < .35) continue;
    for (let j = 0; j < 8; j++) carte.push({ id: 'mem-cr-' + carte.length, st: null, u: 0, due: g, log: [] });
    for (const c of carte) {
      if (c.due > g || utili >= n) continue;
      const t = c.st ? g - c.u : 0, si = rnd() < (c.st ? Fsrs.recuperabilita(t, c.st.s * q) : .8), v = !si ? 1 : [2, 3, 3, 3, 3, 4][Math.floor(rnd() * 6)];
      if (c.st && t > 0) utili++;
      c.log.push([giorno(g), v]); c.st = Fsrs.passo(c.st, v, t); c.u = g; c.due = g + (v === 1 ? 1 : Fsrs.intervallo(c.st.s * k, .9));
    }
  }
  return carte.filter(c => c.st).map(c => ({ id: c.id, type: 'memoria', er: 'carta:' + c.id, s: c.st.s, d: c.st.d, log: c.log }));
}
const giudica = (n, q, seme) => Taratura.valuta(Taratura.osservazioni(studente(n, q, seme)));
const serie = (n, q) => Array.from({ length: N }, (_, i) => giudica(n, q, 1000 * n + i)), quante = l => l.filter(e => e.esito === 'tara').length;
const media = serie(600, 1), veloce = serie(1000, .5), lento = serie(1000, 3);
ok(quante(media) <= Math.ceil(N * .05), 'memoria nella media, 600 ripassi: proposta a ' + quante(media) + ' su ' + N);
ok(quante(veloce) >= N * .75, 'dimentica 2 volte più in fretta, 1000 ripassi: proposta a ' + quante(veloce) + ' su ' + N);
ok(quante(lento) >= N * .9, 'ricorda 3 volte più a lungo: proposta a ' + quante(lento) + ' su ' + N);
ok([...veloce, ...lento].every((e, i) => e.esito !== 'tara' || (i < N ? e.k < .8 && e.k >= .5 : e.k > 1.25 && e.k <= 2)), 'k dalla parte giusta e fra 0,5 e 2: ' + [...new Set([...veloce, ...lento].map(e => e.k))].sort().join(' '));
// serve a qualcosa? ricordo vero nel giorno in cui l'app fa tornare la carta (mira: 90%)
const alGiorno = (l, q, k) => { const r = l.map(m => { const i = Fsrs.intervallo(m.s * k, .9); return Fsrs.recuperabilita(i, m.s * q); }); return r.reduce((a, b) => a + b, 0) / r.length; };
{ const l = studente(1000, .5, 77), e = Taratura.valuta(Taratura.osservazioni(l)), a = alGiorno(l, .5, 1), b = alGiorno(l, .5, e.k); ok(e.esito === 'tara' && Math.abs(b - .9) < Math.abs(a - .9) / 2, 'ricordo vero al ripasso: ' + (100 * a).toFixed(1) + '% → ' + (100 * b).toFixed(1) + '% (mira 90%), k ' + e.k); }
const base = studente(650, .5, 5), oss = Taratura.osservazioni(base), pochi = Taratura.valuta(oss.slice(0, 399));
ok(pochi.esito === 'pochi' && pochi.n === 399 && pochi.k === 1, 'sotto 400 ripassi non si giudica');
ok(JSON.stringify([...Array(3)].map((_, i) => { const e = Taratura.valuta(oss.slice(0, 600 + i * 20)); return [e.su, e.esito, e.k]; }).filter((x, i, a) => i && JSON.stringify(x) !== JSON.stringify(a[0]))) === '[]', 'si decide ogni 100: fra 600 e 640 la risposta non cambia');
ok(Taratura.osservazioni(base.map(m => ({ ...m, log: m.log.map(x => [x[0], x[1], undefined, 5, 'scelta']) }))).length === 0, '«Scelta» non conta: si riconosce, non si ricorda');
ok(Taratura.osservazioni(base.map(m => ({ ...m, log: m.log.slice(1) }))).length < oss.length / 4, 'registro tagliato: la carta resta fuori');
const rotti = [null, 7, 'x', {}, [], ['ieri', 3], ['2026-01-05', '3'], [null, 3]].map(v => { try { return Taratura.osservazioni(base.map(m => ({ ...m, log: [...m.log, v] }))).length; } catch (e) { return e.message; } });
ok(rotti.every(x => x === 0), 'una voce rovinata nel registro: la carta resta fuori, niente errori ' + JSON.stringify(rotti));
ok(Taratura.osservazioni(base.concat({ ...base[0], id: 'rotta', log: [null] })).length === oss.length, 'una carta rovinata non toglie le altre');
ok(Taratura.osservazioni(base.map(m => ({ ...m, er: 'con:x' }))).length === 0, 'concetti, quiz e appunti restano fuori');
{ const l = studente(3000, 1, 9), o = Taratura.osservazioni(l), t = performance.now(); Taratura.valuta(o); const ms = performance.now() - t; ok(ms < 1500, '3000 ripassi giudicati in ' + Math.round(ms) + ' ms'); }
console.log('\nTaratura ' + (tot - ko) + '/' + tot); process.exit(ko ? 1 : 0);
