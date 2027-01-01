// test/corpus/banco_unita.mjs — 31/12/2026 (N93, fattibilità): titolo di una sezione → unità del programma ufficiale (124 punti, 21 unità). 0 token, nessun codice dell'app
// cambiato. Dati, soglie, risultati e limiti: test/corpus/unita/LEGGIMI.md. La metà «prova» è consumata: non si tara più guardandola.
// Uso: node test/corpus/banco_unita.mjs [dev|prova]   (predefinito: dev)
import { readFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url'; import ts from 'typescript';
const QUI = dirname(fileURLToPath(import.meta.url)), leggi = (...p) => readFileSync(join(QUI, ...p), 'utf8');
const P = JSON.parse(leggi('..', '..', 'studio', 'pacchetti', 'piano.json')).copertura.map(x => ({ ...x, u: x.m + x.ud.slice(2) })), X = JSON.parse(leggi('unita', 'nomi.json'));
const MAT = { bio: 'B', chi: 'C', fis: 'F', psi: '' }, T = JSON.parse(leggi('unita', 'titoli.json')).map(x => ({ ...x, lib: x.id.slice(0, 3), mat: MAT[x.id.slice(0, 3)] }));
/** Limite inferiore dell'intervallo di Wilson al 95%. */
const basso = (k, n) => { if (!n) return 0; const z = 1.96, p = k / n; return (p + z * z / 2 / n - z * Math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)) / (1 + z * z / n); };
function misura(nome, f, cs) {
  let ok = 0, ko = 0, falsi = 0, fuori = 0, certe = 0, trovate = 0; const err = [];
  for (const x of cs) {
    const u = f(x); if (!x.attese.length) fuori++; else if (!x.dubbia) certe++;
    if (!u.length) continue;
    if (x.attese.length && u.every(y => x.attese.includes(y))) { ok++; if (!x.dubbia) trovate++; } else { ko++; if (!x.attese.length) falsi++; err.push(x.id + ' «' + x.tt + '» → ' + u.join('/') + ' (atteso ' + (x.attese.join('/') || 'fuori') + ')'); }
  }
  const n = ok + ko; console.log(nome.padEnd(30) + ' precisione ' + ok + '/' + n + ' (IC95 da ' + Math.round(100 * basso(ok, n)) + '%) | falsi ' + falsi + '/' + fuori + ' | trovati ' + trovate + '/' + certe); return err;
}
// l'abbinatore di oggi (07-programmapiano.ts), un punto del programma alla volta sui titoli
const PP = new Function('TestoPdf', 'MappaPiano', ts.transpile(leggi('..', '..', 'src', 'su-richiesta', '07-programmapiano.ts'), { target: ts.ScriptTarget.ES2022 }) + '\nreturn ProgrammaPiano;')({ chiave: s => s.toLowerCase() }, {});
function oggi(cs) { const un = cs.map(x => ({ uid: x.id, titolo: x.tt, sezione: '', num: '' })), h = {}; for (const p of P) { const e = PP.abbinaProgramma(p.a, un); if (e.applicato) for (const t of e.tenute) (h[t] ??= new Set()).add(p.u); } return x => [...(h[x.id] || [])]; }
// l'abbinatore provato: frasi del punto e altri nomi, coperte per intero dal titolo; peso idf; parola sola valida se è di una sola unità
const NO=/ciclotron|cyclotron|spettrometr|mass spectr|gauss|inerzia|inertia|kirchhoff|ultrason|ultrasuon|ecograf|ultrasound|sonograph/i;
// parole di forma dei titoli (IT/EN): non dicono l'argomento
const GEN=new Set(('legge leggi principio principii teoria teorie processo processi proprieta caratteristiche componente componenti struttura strutture sistema sistemi tipo tipi metodo metodi metodi sviluppo scoperta origine origini evoluzione applicazione applicazioni altre altro altri relazione relazioni connessione connessioni regolazione fattori influenzano comportamento forma formazione produzione variazione variazioni panoramica problemi strategie risolvere prima primo seconda secondo terza terzo basi base ruolo funzione funzioni confronto determinare comprendere misura misure interpretazione equazione equazioni unita semplice semplici '
 +'law laws principle principles theory theories process processes property properties characteristics component components structure structures system systems type types method methods development discovery origin origins evolution application applications other more relation relating relationship connection connections regulation factors affecting behavior form formation production variation variations overview problem problems strategies solving first second third basis role function functions comparison determining understanding measurement measurements interpretation equation equations unit units simple').split(' '));
const VU=new Set('alla alle allo agli dalla dalle dallo degli della delle dello negli nella nelle nello sugli sulla sulle sullo come con per tra fra una uno del dei nel nei sul sui gli che non piu loro sono anche due the and for with from into this that their what which about over under onto between two introduzione cenni generale generali elementi concetti concetto concept principi nozioni introduction basic basics general'.split(' '));
const na=s=>s.normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().replace(/’/g,"'");
const parole=s=>na(s).split(/[^a-z0-9]+/).filter(w=>(w.length>=3||/^p[hk]$/.test(w))&&!/^\d+$/.test(w)&&!VU.has(w));
function fai(L,{gen=true,th,mg,sing}){
 const rad=w=>{let x=w.replace(/[aeiouy]+$/,'');if(x.length>4)x=x.replace(/s$/,'').replace(/[aeiouy]+$/,'');return(x.length<2?w:x).slice(0,L)};
 const R=s=>{const p=parole(s),q=gen?p.filter(w=>!GEN.has(w)):p;return[...new Set((q.length?q:[]).map(rad))]};
 const fr=[];P.forEach((p,i)=>{for(const s of [...p.a.split(/[,;:()/]| e | vs /),...X[i].it,...X[i].en])if(!NO.test(s)){const r=R(s);if(r.length)fr.push({i,u:p.u,m:p.m,r,s:s.trim()})}});
 const df=new Map(),un=new Map();P.forEach((p,i)=>new Set(fr.filter(f=>f.i===i).flatMap(f=>f.r)).forEach(w=>{df.set(w,(df.get(w)||0)+1);(un.get(w)||un.set(w,new Set()).get(w)).add(p.u)}));
 const idf=w=>Math.log(125/((df.get(w)||0)+.5)),peso=a=>[...a].reduce((s,w)=>s+idf(w),0);
 return x=>{const t=R(x.tt),T=peso(t);if(!T)return[];const cop={};
  for(const f of fr){if(!f.r.every(w=>t.includes(w)))continue;if(f.r.length===1&&un.get(f.r[0]).size>sing)continue;const c=cop[f.u]??=new Set();f.r.forEach(w=>c.add(w))}
  const o=Object.entries(cop).map(([u,c])=>[u,peso(c)/T]).sort((a,b)=>b[1]-a[1]);if(!o.length||o[0][1]<th)return[];
  const pari=o.filter(e=>e[1]>o[0][1]-mg);if(pari.length>1){const m=pari.filter(e=>e[0][0]===x.mat);return m.length===1?[m[0][0]]:[]}return[o[0][0]]}}

const parte = process.argv[2] || 'dev', nuovo = fai(9, { th: .5, mg: .05, sing: 1 });
if (!['dev', 'prova'].includes(parte)) { console.log('Uso: node test/corpus/banco_unita.mjs [dev|prova]'); process.exit(1); }
for (const l of ['it', 'en']) {
  const cs = T.filter(x => x.parte === parte).map(x => ({ ...x, tt: x[l] }));
  misura(l + ' abbinatore di oggi', oggi(cs), cs); const err = misura(l + ' nuovo', nuovo, cs); if (err.length) console.log('   ' + err.join('\n   '));
  for (const [k, n] of [['bio', 'Biologia'], ['fis', 'Fisica'], ['chi', 'Chimica']]) misura('   ' + l + ' nuovo, ' + n, nuovo, cs.filter(x => x.lib === k));
}
