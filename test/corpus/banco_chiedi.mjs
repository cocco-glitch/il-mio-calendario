// test/corpus/banco_chiedi.mjs — 23/12: «Chiedi a Wind» nella lezione (07-chiedilezione.ts). Il codice è quello vero dell'app: cerca le pagine, scrive il
// prompt e controlla la risposta; le risposte del modello si passano in file. Banco predefinito: chiedi.json (sviluppo). Un altro con `--banco file.json`:
//   lezioni[{id,titolo,materia,concetto,spiegazione,pagine[{s,testo}],altre?[{s,testo}],verifiche?[{q,giusta}]}], domande[{id,l,q,tipo,attesa,pagina,errore,dopo?}]
//   (`tipo`, `attesa`, `pagina` ed `errore` non entrano mai nel prompt). `dopo` = id della domanda a cui questa fa seguito: la sua risposta controllata
//   entra in `scambi`, come nell'app. Finché quella non c'è, il seguito aspetta: dopo --esito lo dice e ne scrive il prompt; si risponde e si rilancia
//   node test/corpus/banco_chiedi.mjs --prompt <cartella>    un prompt per domanda: <id>.txt
//   node test/corpus/banco_chiedi.mjs --esito <cartella>     legge <id>.json (risposta del modello). Se i controlli la respingono scrive <id>.2.txt, la seconda e
//                                                            ultima richiesta dell'app: la risposta va in <id>.2.json e si rilancia. Conta e scrive risposte.json (per i giudici)
//   node test/corpus/banco_chiedi.mjs --senza-chiave         il passaggio del libro mostrato senza chiave AI (nessuna chiamata)
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
const QUI = dirname(fileURLToPath(import.meta.url)), SRC = join(QUI, '..', '..', 'src');
export function modulo(IA = {}, carattere = 'amichevole') {
  const js = ['01-json.ts', '07-calcolo.ts', 'su-richiesta/07-mappapagine.ts', '07-rimandi.ts', '07-locale.ts', 'su-richiesta/07-numeri.ts', 'su-richiesta/07-indicepagine.ts', 'su-richiesta/07-abbina.ts', 'su-richiesta/07-testowind.ts', 'su-richiesta/07-brani.ts', 'su-richiesta/07-citafonte.ts', 'su-richiesta/07-chiedilezione.ts'].map(f => readFileSync(join(SRC, f), 'utf8'));
  const ia = readFileSync(join(SRC, '07-ia.ts'), 'utf8'), a = ia.indexOf('const CARATTERI_WIND'), z = ia.indexOf('\n}', ia.indexOf('function carattereWind')) + 2;
  if (a < 0 || z < a) throw Error('CARATTERI_WIND non trovato in 07-ia.ts');
  const M = new Function('IA', 'imp', 'avviso', 'Registro', 'IN_ARTEFATTO', ts.transpile(js.concat(ia.slice(a, z)).join('\n'), { target: ts.ScriptTarget.ES2022 }) + '\nreturn { ChiediLezione, Abbina, Locale, IndicePagine };')(IA, () => ({ carattereWind: carattere }), () => {}, { errore() {} }, !IA.senza);
  modulo.parti = M; return M.ChiediLezione;
}
/** Il contesto come lo passa la lezione. */
export function contesto(l, q, scambi = []) {
  const mie = l.pagine.map((p, i) => ({ n: i + 1, s: p.s, testo: p.testo })), libro = mie.concat((l.altre || []).map((p, i) => ({ n: mie.length + i + 1, s: p.s, testo: p.testo })));
  return { titolo: l.titolo, concetto: l.concetto, spiegazione: l.spiegazione, mie, libro, aperte: l.verifiche || [], scambi, domanda: q };
}
const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] || '' : null; };
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const d = JSON.parse(readFileSync(arg('--banco') || join(QUI, 'chiedi.json'), 'utf8')), M = modulo({}, arg('--carattere') || 'amichevole'), lez = new Map(d.lezioni.map(l => [l.id, l]));
  if (arg('--senza-chiave') !== null) {
    let ok = 0, sb = 0, n = 0;
    for (const x of d.domande) { const c = contesto(lez.get(x.l), x.q), r = M.passaggio(x.q, c.libro), giuste = String(x.pagina || '').split(',').filter(Boolean); if (giuste.length) n++; if (r) giuste.includes(r.p.s) ? ok++ : sb++; console.log(x.id, x.tipo, giuste.join() || '-', '→', r ? 'p. ' + r.p.s + ': ' + r.t.slice(0, 110) : 'niente'); }
    console.log('Pagina giusta ' + ok + ' su ' + (ok + sb) + ' mostrate; domande con una pagina attesa ' + n); process.exit(0);
  }
  const dir = arg('--prompt') || arg('--esito'); if (!dir) { console.log('Serve --prompt, --esito <cartella> o --senza-chiave'); process.exit(1); }
  mkdirSync(dir, { recursive: true });
  let car = 0, max = 0, rifare = [], illeggibili = 0; const out = [], conta = {}, data = new Map(), attesa = []; let cit = 0, buone = 0, seconde = 0;
  for (const x of d.domande) {
    const prima = x.dopo && data.get(x.dopo), c = contesto(lez.get(x.l), x.q, prima ? [{ q: prima.domanda, r: prima.risposta }] : []), oltre = M._.altre(c), p = M._.prompt(c, oltre); car += p.length; max = Math.max(max, p.length);
    if (x.dopo && !prima) { attesa.push(x.id + ' (dopo ' + x.dopo + ')'); continue; }
    if (x.dopo && !existsSync(join(dir, x.id + '.json'))) { writeFileSync(join(dir, x.id + '.txt'), p); attesa.push(x.id + ' (prompt scritto)'); continue; }
    if (arg('--prompt')) { writeFileSync(join(dir, x.id + '.txt'), p); continue; }
    const leggi = f => { try { const t = readFileSync(join(dir, f), 'utf8'); return JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); } catch { illeggibili++; return null; } };
    let r = M._.leggi(leggi(x.id + '.json'), c, oltre), resto = r.resto;
    if ('no' in r) {
      if (!existsSync(join(dir, x.id + '.2.json'))) { writeFileSync(join(dir, x.id + '.2.txt'), M._.prompt(c, oltre, r.no)); rifare.push(x.id + ' (' + r.no + ')'); continue; }
      seconde++; const perche = r.no; r = M._.leggi(leggi(x.id + '.2.json'), c, oltre); if ('no' in r) r = r.resto || resto || { esito: 'manca', testo: '[non confermata due volte: ' + perche + ' / ' + r.no + ']' };
    }
    const pp = [...new Set([...r.testo.matchAll(/\[p\. ([^\]]+)\]/g)].map(m => m[1]))], giuste = String(x.pagina || '').split(',').map(y => y.trim()).filter(Boolean);
    if (giuste.length && pp.length && /libro|parte/.test(r.esito)) { cit += pp.length; buone += pp.filter(y => giuste.includes(y)).length; }
    (conta[x.tipo] ||= {})[r.esito] = (conta[x.tipo][r.esito] || 0) + 1; data.set(x.id, { domanda: x.q, risposta: r.testo }); out.push({ id: x.id, l: x.l, domanda: x.q, esito: r.esito, risposta: r.testo, pagine: pp });
    console.log(x.id, x.tipo, '→', r.esito, '| citate', pp.join() || '-', '| attese', giuste.join() || '-');
  }
  console.log('Prompt medio ' + Math.round(car / d.domande.length) + ' caratteri (~' + Math.round(car / d.domande.length / 3.9) + ' token), massimo ' + max);
  if (attesa.length) console.log('Seguiti in attesa: ' + attesa.join('; '));
  if (arg('--esito')) { writeFileSync(join(dir, 'risposte.json'), JSON.stringify(out, null, 1));
    console.log('Esiti per tipo: ' + JSON.stringify(conta) + '\nPagine citate fra quelle attese: ' + buone + '/' + cit + ' · seconde richieste ' + (seconde + rifare.length) + ' · illeggibili ' + illeggibili); if (rifare.length) console.log('Da rifare (scritto <id>.2.txt): ' + rifare.join('; ')); }
}
