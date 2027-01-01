// test/corpus/banco_chiedi.mjs — 23/12: «Chiedi a Wind» nella lezione (07-chiedilezione.ts). Il codice è quello vero dell'app: cerca le pagine, scrive il
// prompt e controlla la risposta; le risposte del modello si passano in file. Banco predefinito: chiedi.json (sviluppo). Un altro con `--banco file.json`:
//   fonte, lezioni[{id,titolo,materia,concetto,spiegazione,pagine[{s,testo}],altre?[{s,testo}],verifiche?[{q,giusta}]}], domande[{id,l,q,tipo,attesa,pagina,errore,dopo?}]
//   (`tipo`, `attesa`, `pagina` ed `errore` non entrano mai nel prompt). `dopo` = id della domanda a cui questa fa seguito: la sua risposta controllata
//   entra in `scambi`, come nell'app. Finché quella non c'è, il seguito aspetta: dopo --esito lo dice e ne scrive il prompt; si risponde e si rilancia
//   node test/corpus/banco_chiedi.mjs --prompt <cartella>    un prompt per domanda: <id>.txt
//   node test/corpus/banco_chiedi.mjs --esito <cartella>     legge <id>.json (risposta del modello). Se i controlli la respingono, o se con altre parole escono pagine
//                                                            nuove, scrive <id>.2.txt, la seconda e ultima richiesta dell'app: la risposta va in <id>.2.json e si rilancia. Conta e scrive risposte.json (per i giudici)
//                                                            e passate.json (pagine, tratti e lunghezza di ogni giro)
//   31/12 (N83), facoltativi: lezioni[].gia[{concetto,spiegazione,pagine[s]}] i concetti già spiegati · `n` in ogni pagina = il suo posto nel libro · `intero: false` = il libro non è
//   in memoria · domande[].scambi[{q,r}] = domande e risposte di prima, già pronte.
//   node test/corpus/banco_chiedi.mjs --passate <file.json>  0 token: per ogni domanda le pagine e i tratti che arrivano al modello, letti dal prompt vero. Con `--src <cartella src>` lo stesso
//                                                            su un'altra versione dell'app (prima e dopo); con --solo <id> una domanda sola
//   node test/corpus/banco_chiedi.mjs --senza-chiave         il passaggio del libro mostrato senza chiave AI (nessuna chiamata)
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import ts from 'typescript';
const QUI = dirname(fileURLToPath(import.meta.url)), arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] || '' : null; }, SRC = arg('--src') || join(QUI, '..', '..', 'src');
export function modulo(IA = {}, carattere = 'amichevole') {
  const js = ['01-json.ts', '07-calcolo.ts', 'su-richiesta/07-mappapagine.ts', '07-rimandi.ts', '07-locale.ts', 'su-richiesta/07-numeri.ts', 'su-richiesta/07-indicepagine.ts', 'su-richiesta/07-abbina.ts', 'su-richiesta/07-testowind.ts', 'su-richiesta/07-brani.ts', 'su-richiesta/07-citafonte.ts', 'su-richiesta/07-chiedilezione.ts'].map(f => readFileSync(join(SRC, f), 'utf8'));
  const ia = readFileSync(join(SRC, '07-ia.ts'), 'utf8'), a = ia.indexOf('const CARATTERI_WIND'), z = ia.indexOf('\n}', ia.indexOf('function carattereWind')) + 2;
  if (a < 0 || z < a) throw Error('CARATTERI_WIND non trovato in 07-ia.ts');
  const M = new Function('IA', 'imp', 'avviso', 'Registro', 'IN_ARTEFATTO', ts.transpile(js.concat(ia.slice(a, z)).join('\n'), { target: ts.ScriptTarget.ES2022 }) + '\nreturn { ChiediLezione, Abbina, Locale, IndicePagine };')(IA, () => ({ carattereWind: carattere }), () => {}, { errore() {} }, !IA.senza);
  modulo.parti = M; return M.ChiediLezione;
}
/** Il contesto come lo passa la lezione. */
export function contesto(l, q, scambi = []) {
  const pag = (x, da = 0) => (x || []).map((p, i) => ({ n: p.n ?? da + i + 1, s: p.s, testo: p.testo })), mie = pag(l.pagine), libro = mie.concat(pag(l.altre, mie.length)).sort((a, b) => a.n - b.n);
  return { titolo: l.titolo, concetto: l.concetto, spiegazione: l.spiegazione, mie, libro, aperte: l.verifiche || [], scambi, domanda: q,
    gia: (l.gia || []).map(g => ({ concetto: g.concetto, testo: g.spiegazione, pagine: libro.filter(p => g.pagine.includes(p.s)).map(p => p.n) })), intero: l.intero !== false };
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const d = JSON.parse(readFileSync(arg('--banco') || join(QUI, 'chiedi.json'), 'utf8')), M = modulo({}, arg('--carattere') || 'amichevole'), lez = new Map(d.lezioni.map(l => [l.id, l]));
  if (arg('--senza-chiave') !== null) {
    let ok = 0, sb = 0, n = 0;
    for (const x of d.domande) { const c = contesto(lez.get(x.l), x.q), r = M.passaggio(x.q, c.libro), giuste = String(x.pagina || '').split(',').filter(Boolean); if (giuste.length) n++; if (r) giuste.includes(r.p.s) ? ok++ : sb++; console.log(x.id, x.tipo, giuste.join() || '-', '→', r ? 'p. ' + r.p.s + ': ' + r.t.slice(0, 110) : 'niente'); }
    console.log('Pagina giusta ' + ok + ' su ' + (ok + sb) + ' mostrate; domande con una pagina attesa ' + n); process.exit(0);
  }
  if (arg('--passate')) {
    const out = d.domande.filter(x => !arg('--solo') || x.id === arg('--solo')).map(x => {
      const c = contesto(lez.get(x.l), x.q, x.scambi), p = M._.prompt(c, M._.altre(c)), y = JSON.parse(p.split('\n=== DATI')[1]);
      return { id: x.id, tipo: x.tipo, attesa: String(x.pagina || ''), caratteri: p.length, pagine: [...y.pagine.map(z => ({ da: 'concetto', p: z.p, testo: z.testo })), ...y.altre_pagine.map(z => ({ da: 'libro', p: z.p, testo: z.testo }))], prompt: p };
    });
    writeFileSync(arg('--passate'), JSON.stringify(out, null, 1));
    const con = out.filter(x => x.attesa), si = con.filter(x => x.attesa.split(',').some(s => x.pagine.some(y => y.p === s.trim())));
    console.log('Pagina attesa fra quelle passate: ' + si.length + ' su ' + con.length + ' · mancano: ' + (con.filter(x => !si.includes(x)).map(x => x.id).join(' ') || '-') + '\nPrompt medio ' + Math.round(out.reduce((a, x) => a + x.caratteri, 0) / out.length) + ' caratteri, massimo ' + Math.max(...out.map(x => x.caratteri)));
    process.exit(0);
  }
  const dir = arg('--prompt') || arg('--esito'); if (!dir) { console.log('Serve --prompt, --esito <cartella> o --senza-chiave'); process.exit(1); }
  // 01/01/2027: i prompt scritti qui li legge un modello. Le fonti passano dal divieto, uno solo per tutti i banchi
  const div = spawnSync('python3', [join(QUI, 'divieto.py'), arg('--banco') || join(QUI, 'chiedi.json')], { encoding: 'utf8' });
  if (div.status !== 0) { console.error(div.stderr || String(div.error)); process.exit(3); }
  mkdirSync(dir, { recursive: true });
  let car = 0, max = 0, rifare = [], illeggibili = 0; const out = [], conta = {}, data = new Map(), attesa = []; let cit = 0, buone = 0; const passate = [], seconde = { respinta: 0, parole: 0 };
  for (const x of d.domande) {
    const prima = x.dopo && data.get(x.dopo), c = contesto(lez.get(x.l), x.q, prima ? [{ q: prima.domanda, r: prima.risposta, ...(prima.fuori ? { fuori: prima.fuori } : {}) }] : x.scambi), oltre = M._.altre(c), p = M._.prompt(c, oltre); car += p.length; max = Math.max(max, p.length);
    if (x.dopo && !prima) { attesa.push(x.id + ' (dopo ' + x.dopo + ')'); continue; }
    if (x.dopo && !existsSync(join(dir, x.id + '.json'))) { writeFileSync(join(dir, x.id + '.txt'), p); attesa.push(x.id + ' (prompt scritto)'); continue; }
    if (arg('--prompt')) { writeFileSync(join(dir, x.id + '.txt'), p); continue; }
    const leggi = f => { try { const t = readFileSync(join(dir, f), 'utf8'); return JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch { illeggibili++; return null; } };
    // il giro è quello vero (rispondi): qui le risposte del modello vengono dai file e l'ultima richiesta senza risposta si ferma e scrive il suo prompt
    const chieste = [], X = modulo({ chiedi: async m => { const k = chieste.push(m[0].content), f = x.id + (k > 1 ? '.' + k : ''); if (k > 1 && !existsSync(join(dir, f + '.json'))) { writeFileSync(join(dir, f + '.txt'), m[0].content); throw Error('manca ' + f); } return { j: leggi(f + '.json') }; } }, arg('--carattere') || 'amichevole');
    let r; try { r = await X.rispondi(c, 'default'); } catch (e) { if (!/^manca /.test(e.message)) throw e; }
    const via = chieste[1] && (/non andava: ([^\n]*)/.exec(chieste[1])?.[1] || 'altre parole');
    passate.push({ id: x.id, tipo: x.tipo, attesa: String(x.pagina || ''), giri: chieste.map(q => { const y = JSON.parse(q.split('\n=== DATI')[1]); return { caratteri: q.length, pagine: [...y.pagine, ...y.altre_pagine].map(z => ({ p: z.p, testo: z.testo })) }; }) });
    if (via) seconde[via === 'altre parole' ? 'parole' : 'respinta']++;
    if (!r) { rifare.push(x.id + ' (' + via + ')'); continue; }
    const pp = [...new Set([...r.testo.matchAll(/\[p\. ([^\]]+)\]/g)].map(m => m[1]))], giuste = String(x.pagina || '').split(',').map(y => y.trim()).filter(Boolean);
    if (giuste.length && pp.length && /libro|parte/.test(r.esito)) { cit += pp.length; buone += pp.filter(y => giuste.includes(y)).length; }
    (conta[x.tipo] ||= {})[r.esito] = (conta[x.tipo][r.esito] || 0) + 1; data.set(x.id, { domanda: x.q, risposta: r.testo, fuori: r.fuori }); out.push({ id: x.id, l: x.l, domanda: x.q, esito: r.esito, risposta: r.testo, ...(r.fuori ? { fuori: r.fuori } : {}), pagine: pp, chiamate: chieste.length });
    console.log(x.id, x.tipo, '→', r.esito + (r.fuori ? ' + fuori dal libro' : ''), '| chiamate', chieste.length, '| citate', pp.join() || '-', '| attese', giuste.join() || '-');
  }
  console.log('Prompt medio ' + Math.round(car / d.domande.length) + ' caratteri (~' + Math.round(car / d.domande.length / 3.9) + ' token), massimo ' + max);
  if (attesa.length) console.log('Seguiti in attesa: ' + attesa.join('; '));
  if (arg('--esito')) { writeFileSync(join(dir, 'risposte.json'), JSON.stringify(out, null, 1)); writeFileSync(join(dir, 'passate.json'), JSON.stringify(passate, null, 1));
    console.log('Esiti per tipo: ' + JSON.stringify(conta) + '\nPagine citate fra quelle attese: ' + buone + '/' + cit + ' · seconde richieste ' + (seconde.respinta + seconde.parole) + ' (risposta respinta ' + seconde.respinta + ', altre parole ' + seconde.parole + ') · fuori dal libro ' + out.filter(x => x.fuori).length + ' · illeggibili ' + illeggibili); if (rifare.length) console.log('Da rifare (scritto <id>.2.txt): ' + rifare.join('; ')); }
}
