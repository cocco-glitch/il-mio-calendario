// test/calibrazione.mjs — M4, prima parte (23/12/2026): il ripasso prevede bene? Strumento, non parte dell'app: legge e basta.
// Per ogni ripasso passato: probabilità di ricordo prevista un attimo prima (FSRS dell'app, src/07-fsrs.ts, rigiocando il registro) contro esito vero.
// Uso:  node test/calibrazione.mjs                    prova su dati inventati di cui si conosce la verità (codice 1 se sbaglia)
//       node test/calibrazione.mjs --soglia           quanti ripassi servono (simulazione, qualche minuto)
//       node test/calibrazione.mjs copia.json         un backup dell'app; stampa solo numeri, mai titoli o testi
// Cosa conta: dal secondo ripasso in poi, almeno 1 giorno dopo il precedente (nello stesso giorno il modello prevede 100% per forza).
// Esito: voto 1 = dimenticato, 2-4 = ricordato. Gruppi separati, perché «ricordato» non vuol dire la stessa cosa:
//   carte (richiamo, voto tuo) · scelta (carte a scelta: riconoscimento) · quiz (con 5 opzioni si indovina 1 volta su 5) · appunti e pagine (voto tuo) ·
//   sottostep e concetti (voto da un punteggio, su domande ogni volta diverse: qui il confronto è solo indicativo).
// Un elemento entra solo se rigiocare il suo registro ridà la stabilità salvata (±5%): se no il registro è tagliato o incompleto e la previsione di allora non si sa.
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
process.env.TZ ||= 'Europe/Rome';   // le risposte dei quiz hanno l'ora UTC, l'app conta i giorni locali

const QUI = path.dirname(fileURLToPath(import.meta.url)), ts = createRequire(import.meta.url)('typescript'), sb = { console };
vm.createContext(sb);
for (const [f, n] of [['07-fsrs.ts', 'Fsrs'], ['07-neuro.ts', 'Neuro']])
  vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(QUI, '..', 'src', f), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.' + n + ' = ' + n + ';', sb);
const { Fsrs, Neuro } = sb;

export const MARGINE = 0.05;    // 5 punti: sotto, lo scarto non cambia le scelte di studio
export const MINIMO = 400;      // sotto: «ancora pochi dati». Da qui uno scarto di 8-9 punti si vede 99 volte su 100 (--soglia)
export const BASTANO = 1000;    // solo da qui si può dire «prevede bene»: a 600 una curva storta passava per buona 1 volta su 4
const ALTO = .85, POCHI = 100, FASCE = [0, .7, .8, .85, .9, .95, 1.0001];
const gg = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const locale = iso => { const d = new Date(iso); return isNaN(d) ? '' : d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
export function caso(seme) { let a = seme >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

/** Registro [[giorno, voto, modo?], …] → osservazioni { p, y, t } e stato finale. Voto 0 = solo esposto. */
export function rigioca(log) {
  let st = null, u = ''; const oss = [];
  for (const [g, v, modo] of log) {
    if (!(v > 0)) continue;
    const t = u ? Math.max(0, gg(u, g)) : 0;
    if (st && t > 0) oss.push({ p: Fsrs.recuperabilita(t, st.s), y: v > 1 ? 1 : 0, t, modo });
    st = Fsrs.passo(st, v, t); u = g;
  }
  return { oss, s: st && st.s };
}
const GRUPPI = { carta: 'carte', appunto: 'appunti e pagine', pag: 'appunti e pagine', sub: 'sottostep e concetti', con: 'sottostep e concetti' };
/** Record dell'app → osservazioni per gruppo, più quanti elementi sono rimasti fuori e perché. */
export function leggi(recs) {
  const gruppi = {}, fuori = { 'un solo ripasso': 0, 'registro incompleto': 0 };
  const metti = (gruppo, id, log, s) => {
    const r = rigioca(log); if (!r.s) return;
    if (!(s > 0) || Math.abs(Math.log(r.s / s)) > .05) { fuori['registro incompleto']++; return; }
    if (!r.oss.length) { fuori['un solo ripasso']++; return; }
    for (const o of r.oss) (gruppi[gruppo === 'carte' && o.modo === 'scelta' ? 'scelta' : gruppo] ||= []).push({ ...o, id });
  };
  for (const r of recs) {
    if (!r || r.deleted) continue;
    if (r.type === 'memoria' && Array.isArray(r.log)) metti(GRUPPI[String(r.er).split(':')[0]] || 'altro', r.id, r.log.map(x => [x[0], x[1], x[4]]), r.s);
    else if (r.type === 'statq' && r.neuro && Array.isArray(r.confidenceLog))
      metti('quiz', r.id, r.confidenceLog.filter(x => locale(x.ts)).map(x => [locale(x.ts), Neuro.votoCaso(Neuro.caso(x.livelloCertezza, x.corretto), x.corretto)]), r.neuro.s);
  }
  return { gruppi, fuori };
}

/** storto = almeno uno scarto è per certo diverso da 0 e può superare il margine; calibrato = in tutto e da 85% in su lo scarto sta per certo entro
 *  il margine (sotto 85% i ripassi sono pochi, circa 1 su 7: lì basta che non ci sia la prova del contrario, e la stampa dice quanto è incerto); se no incerto. */
const entro = s => s.ic[0] > -MARGINE && s.ic[1] < MARGINE;
const giudica = sc => sc.some(s => (s.ic[0] > 0 || s.ic[1] < 0) && !entro(s)) ? 'storto' : entro(sc[0]) && entro(sc[2]) ? 'calibrato' : 'incerto';
/** Intervallo di Wilson al 95%. */
function wilson(k, n) { const z = 1.96, q = k / n, d = 1 + z * z / n, c = (q + z * z / 2 / n) / d, e = z * Math.sqrt(q * (1 - q) / n + z * z / 4 / n / n) / d; return [Math.max(0, c - e), Math.min(1, c + e)]; }
/** Scarto = esito vero − previsto: in tutto, dove l'app prevede meno di 85% (la soglia di «ricordo alto», Fsrs.fascia) e dove prevede di più. Servono i due
 *  pezzi perché una curva storta può avere media 0; divisi a metà non bastava: il calendario mira a 0,90 e quasi tutte le previsioni stanno lì.
 *  Incertezza: si ricampionano gli ELEMENTI, non i ripassi, perché i ripassi della stessa carta si somigliano. Tre confronti insieme → 98,33% l'uno. */
export function analizza(oss, { B = 1000, seme = 7 } = {}) {
  const n = oss.length, rnd = caso(seme), alta = oss.map(o => o.p >= ALTO ? 1 : 0);
  const per = new Map(); oss.forEach((o, i) => { let c = per.get(o.id); if (!c) per.set(o.id, c = [0, 0, 0, 0]); c[alta[i]] += o.y - o.p; c[2 + alta[i]]++; });
  const cl = [...per.values()], m = cl.length, stime = c => [(c[0] + c[1]) / (c[2] + c[3]), c[0] / c[2], c[1] / c[3]];
  const somma = f => { const s = [0, 0, 0, 0]; for (let k = 0; k < m; k++) { const c = cl[f(k)]; s[0] += c[0]; s[1] += c[1]; s[2] += c[2]; s[3] += c[3]; } return s; };
  const vere = stime(somma(k => k)), boot = [[], [], []];
  for (let b = 0; b < B; b++) stime(somma(() => Math.floor(rnd() * m))).forEach((x, j) => { if (Number.isFinite(x)) boot[j].push(x); });
  const q = (v, a) => v[Math.min(v.length - 1, Math.max(0, Math.round(a * (v.length - 1))))];
  const nAlte = alta.reduce((a, b) => a + b, 0), quanti = [n, n - nAlte, nAlte];
  const scarti = ['in tutto', 'dove prevede meno di 85%', 'dove prevede 85% o più'].map((nome, j) => { boot[j].sort((a, b) => a - b); return { nome, n: quanti[j], d: vere[j], ic: quanti[j] < POCHI ? [-1, 1] : [q(boot[j], .00833), q(boot[j], .99167)] }; });
  const fasce = []; for (let k = 0; k + 1 < FASCE.length; k++) { const f = oss.filter(o => o.p >= FASCE[k] && o.p < FASCE[k + 1]); if (f.length) { const s = f.reduce((a, o) => a + o.y, 0); fasce.push({ da: FASCE[k], a: Math.min(1, FASCE[k + 1]), n: f.length, previsto: f.reduce((a, o) => a + o.p, 0) / f.length, vero: s / f.length, ic: wilson(s, f.length) }); } }
  const media = oss.reduce((a, o) => a + o.y, 0) / n, ll = f => -oss.reduce((a, o) => { const p = Math.min(.999, Math.max(.001, f(o))); return a + Math.log(o.y ? p : 1 - p); }, 0) / n;
  const giudizio = n < MINIMO ? 'pochi dati' : (g => g === 'calibrato' && n < BASTANO ? 'incerto' : g)(giudica(scarti));
  return { n, elementi: m, giudizio, scarti, fasce, erroreFasce: fasce.reduce((a, f) => a + f.n * Math.abs(f.vero - f.previsto), 0) / n, perdita: ll(o => o.p), perditaMedia: ll(() => media) };
}

// ---------- dati inventati ----------
const logit = p => Math.log(p / (1 - p)), sig = x => 1 / (1 + Math.exp(-x));
/** Chi ricorda davvero così: dal ricordo previsto (t giorni, stabilità s) alla probabilità vera. */
export const VERITA = {
  'calibrato': (t, s) => Fsrs.recuperabilita(t, s),
  'dimentica 2 volte più in fretta': (t, s) => Fsrs.recuperabilita(t, s / 2),
  'dimentica 3 volte più in fretta': (t, s) => Fsrs.recuperabilita(t, s / 3),
  'ricorda 3 volte più a lungo': (t, s) => Fsrs.recuperabilita(t, s * 3),
  'curva troppo piatta': (t, s) => { const p = Fsrs.recuperabilita(t, s); return sig(logit(.88) + .2 * (logit(Math.min(.995, p)) - logit(.88))); },   // giusta in media, sbagliata agli estremi
};
/** Carte ripassate con il calendario dell'app (ritenzione 0,90) da chi salta dei giorni: si ferma a n ripassi utili. Record come li salva l'app. */
export function inventa(n, vero, seme, { nuove = 8, salta = .35 } = {}) {
  const rnd = caso(seme), carte = []; let utili = 0;
  const giorno = k => new Date(Date.UTC(2026, 0, 1 + k)).toISOString().slice(0, 10);
  for (let k = 0; utili < n; k++) {
    if (rnd() < salta) continue;
    for (let j = 0; j < nuove; j++) carte.push({ id: 'mem-car-' + carte.length, st: null, u: 0, due: k, log: [] });
    for (const c of carte) {
      if (c.due > k || utili >= n) continue;
      const t = c.st ? k - c.u : 0, ricorda = rnd() < (c.st ? vero(t, c.st.s) : .8), g = !ricorda ? 1 : [2, 3, 3, 3, 3, 4][Math.floor(rnd() * 6)];
      if (c.st && t > 0) utili++;
      c.log.push([giorno(k), g]); c.st = Fsrs.passo(c.st, g, t); c.u = k; c.due = k + (g === 1 ? 1 : Fsrs.intervallo(c.st.s, .9));
    }
  }
  return carte.filter(c => c.st).map(c => ({ id: c.id, type: 'memoria', er: 'carta:' + c.id, s: c.st.s, d: c.st.d, n: c.log.length, log: c.log }));
}

// ---------- stampa ----------
const pct = x => (100 * x).toFixed(1).replace('.', ',') + '%', pt = x => (x > 0 ? '+' : x < 0 ? '−' : '') + (100 * Math.abs(x)).toFixed(1).replace('.', ',');
export function stampa(nome, a) {
  console.log('\n' + nome + ': ' + a.n + ' ripassi utili su ' + a.elementi + ' elementi → ' + a.giudizio.toUpperCase() + (a.n < MINIMO ? ' (servono almeno ' + MINIMO + ')' : ''));
  for (const f of a.fasce) console.log('  previsto ' + pct(f.da) + '–' + pct(f.a) + ' | n ' + String(f.n).padStart(5) + ' | previsto ' + pct(f.previsto) + ' | vero ' + pct(f.vero) + ' [' + pct(f.ic[0]) + '; ' + pct(f.ic[1]) + ']' + (f.n < 30 ? ' pochi' : ''));
  for (const s of a.scarti) console.log('  scarto ' + s.nome + ' (n ' + s.n + '): ' + (s.n < POCHI ? 'troppo pochi per dirlo' : pt(s.d) + ' punti [' + pt(s.ic[0]) + '; ' + pt(s.ic[1]) + ']'));
  console.log('  errore medio delle fasce ' + pct(a.erroreFasce) + ' · perdita logaritmica ' + a.perdita.toFixed(4) + ' (dire sempre la media: ' + a.perditaMedia.toFixed(4) + ')');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const arg = process.argv[2];
  if (arg === '--soglia') {
    const giri = +process.argv[3] || 300; console.log('Quota di giudizi su ' + giri + ' studenti inventati (calibrato / storto / incerto), soglia minima ignorata');
    for (const [nome, v] of Object.entries(VERITA)) for (const n of [100, 200, 300, 400, 500, 600, 800, 1000, 2000]) {
      const c = { calibrato: 0, storto: 0, incerto: 0 }; let larg = 0, d = 0;
      for (let k = 0; k < giri; k++) { const a = analizza(leggi(inventa(n, v, 1000 * n + k)).gruppi.carte, { B: 400, seme: k + 1 }), g = giudica(a.scarti); c[g]++; larg += (a.scarti[0].ic[1] - a.scarti[0].ic[0]) / 2; d += a.scarti[0].d; }
      console.log(nome.padEnd(32) + ' n ' + String(n).padStart(4) + ' | ' + Object.values(c).map(x => pct(x / giri).padStart(6)).join(' / ') + ' | scarto ' + pt(d / giri) + ' ± ' + (100 * larg / giri).toFixed(1));
    }
  } else if (arg) {
    const j = JSON.parse(fs.readFileSync(arg, 'utf8')), recs = Array.isArray(j) ? j : j.records || j.record || j.rec || Object.values(j).find(Array.isArray) || [];
    const { gruppi, fuori } = leggi(recs); console.log('Elementi fuori: ' + JSON.stringify(fuori)); for (const [g, o] of Object.entries(gruppi)) stampa(g, analizza(o));
  } else {
    let ko = 0; const ok = (c, m) => { console.log((c ? '  ✓ ' : '  ✗ ') + m); if (!c) ko++; };
    // conto a mano: FSRS-5, primo voto 3 → S 3,173; dopo 3 giorni R = (1 + 19/81·3/3,173)^-0,5
    const r = rigioca([['2026-03-27', 3], ['2026-03-30', 1], ['2026-03-30', 3], ['2026-03-31', 3]]);
    ok(r.oss.length === 2 && Math.abs(r.oss[0].p - 1 / Math.sqrt(1 + 19 / 81 * 3 / 3.173)) < 1e-9 && r.oss[0].y === 0 && r.oss[0].t === 3, 'previsione rifatta a mano, cambio dell’ora compreso; il secondo ripasso dello stesso giorno non conta');
    ok(rigioca([['2026-01-01', 0], ['2026-01-05', 3]]).oss.length === 0, '«esposto» (voto 0) non è una previsione');
    const uno = inventa(600, VERITA.calibrato, 3), tagl = uno.map(x => x.log.length > 3 ? { ...x, log: x.log.slice(1) } : x), x = leggi(tagl);
    ok(x.fuori['registro incompleto'] > 0 && leggi(uno).fuori['registro incompleto'] === 0, 'registro tagliato: l’elemento resta fuori e si conta (' + x.fuori['registro incompleto'] + ')');
    ok(analizza(leggi(inventa(MINIMO - 1, VERITA['dimentica 3 volte più in fretta'], 5)).gruppi.carte).giudizio === 'pochi dati', 'sotto ' + MINIMO + ' ripassi: «pochi dati», anche se è storto');
    const attesi = { 'calibrato': 'calibrato', 'dimentica 2 volte più in fretta': 'storto', 'dimentica 3 volte più in fretta': 'storto', 'ricorda 3 volte più a lungo': 'storto', 'curva troppo piatta': 'storto' };
    for (const [nome, v] of Object.entries(VERITA)) { const a = analizza(leggi(inventa(3000, v, 11)).gruppi.carte); stampa(nome, a); ok(a.giudizio === attesi[nome], nome + ' → ' + a.giudizio); }
    console.log(ko ? '\n' + ko + ' FALLITI' : '\nCalibrazione: tutto a posto'); process.exit(ko ? 1 : 0);
  }
}
