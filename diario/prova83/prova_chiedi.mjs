// prova_chiedi.mjs — «Chiedi a Wind» con l'AI vera, una domanda alla volta, col codice vero dell'app (banco_chiedi.mjs). SPENDE TOKEN solo con --vero.
//   node prova_chiedi.mjs --repo <repo> --banco <file.json> --dir <cartella> --tetto 200000 --domande 18 [--fino 3] [--misura] [--max 15000] [--ripeti <file>] (--vero | --finto <comando>)
// Si ferma PRIMA della chiamata che potrebbe superare il tetto; al primo errore (canale, risposta illeggibile, giudizio «errore»); dopo --fino domande nuove, finché giudizi.json non le ha tutte.
// Ogni risposta è su disco prima di essere letta e non si riscrive mai. Una chiamata partita e non tornata conta come spesa e non si rifà da sola: serve --ripeti.
// --misura: una chiamata sola, poi si ferma. --max: si ferma se una chiamata ha usato più token di così.
import { readFileSync, writeFileSync, existsSync, mkdirSync, openSync, writeSync, fsyncSync, closeSync, renameSync, unlinkSync } from 'node:fs';
import { join } from 'node:path'; import { spawnSync } from 'node:child_process'; import { createHash } from 'node:crypto';
const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] || '' : null; }, ha = k => process.argv.includes(k), sha = x => createHash('sha256').update(x).digest('hex');
const REPO = arg('--repo'), D = arg('--dir'), TETTO = +arg('--tetto'), N = +arg('--domande'), FINO = +(arg('--fino') || N), finto = arg('--finto');
if (!REPO || !D || !(TETTO > 0) || !(N > 0) || ha('--vero') === !!finto) { console.log('Servono --repo --banco --dir --tetto --domande e uno solo fra --vero e --finto'); process.exit(2); }
const { modulo, contesto } = await import(join(REPO, 'test/corpus/banco_chiedi.mjs')), grezzo = readFileSync(arg('--banco'), 'utf8'), d = JSON.parse(grezzo), lez = new Map(d.lezioni.map(l => [l.id, l])), M = modulo();
mkdirSync(D, { recursive: true }); const F = f => join(D, f), CONTO = F('conto.jsonl');
const scrivi = (f, x) => { const t = F(f + '.tmp'), h = openSync(t, 'w'); writeSync(h, x); fsyncSync(h); closeSync(h); renameSync(t, F(f)); }, segna = o => { const h = openSync(CONTO, 'a'); writeSync(h, JSON.stringify(o) + '\n'); fsyncSync(h); closeSync(h); };
const LOCK = F('in-corso'); try { closeSync(openSync(LOCK, 'wx')); } catch { if (!ha('--sblocca')) { console.log('FERMO: un altro giro è aperto, o è stato interrotto. Se nessuno gira, rilancia con --sblocca'); process.exit(3); } }
const fine = (c, x) => { try { unlinkSync(LOCK); } catch { /* già tolto */ } console.log(x + '\nToken ' + spesi() + ' su ' + TETTO + ' · chiamate ' + righe().filter(r => r.stato === 'partita').length); process.exit(c); };
const righe = () => existsSync(CONTO) ? readFileSync(CONTO, 'utf8').split('\n').filter(Boolean).map(x => JSON.parse(x)) : [];
/** Le chiamate tornate coi token veri; quelle partite e mai tornate, o fallite senza conto, con la loro riserva. */
const spesi = () => righe().reduce((a, r) => a + (r.stato === 'partita' ? r.riserva : r.stato === 'arrivata' ? r.token - r.riserva : 0), 0);
// stesse domande e stesso codice per tutto il giro: se cambia qualcosa non si mescola
const codice = sha(d.domande.slice(0, N).map(x => { const c = contesto(lez.get(x.l), x.q, x.scambi); return M._.prompt(c, M._.altre(c)); }).join('\n')), timbro = { stato: 'timbro', banco: sha(grezzo), prompt: codice, canale: finto ? 'finto' : 'vero' }, t0 = righe()[0];
if (!t0) segna(timbro); else if (['banco', 'prompt', 'canale'].some(k => t0[k] !== timbro[k])) fine(3, 'FERMO: banco, codice o canale diversi da quelli con cui è partito il giro');
// 2,54 battute per token, misurati il 25/12 su 5 richieste vere a Sonnet; 2,2 e 2.500 token di risposta e contorno per stare larghi; poi vale il rapporto peggiore visto
const riserva = p => { const r = righe(), a = r.filter(x => x.stato === 'arrivata').map(x => (x.token) / x.riserva); return Math.ceil((p.length / 2.2 + 2500) * Math.max(1, ...a)); };
const canale = p => {
  const [c, ...a] = finto ? finto.split(' ') : ['claude', '-p', '--model', 'sonnet', '--system-prompt', 'Rispondi solo con il JSON richiesto.', '--tools', '', '--output-format', 'json', '--no-session-persistence', '--safe-mode'];
  const r = spawnSync(c, a, { input: p, encoding: 'utf8', timeout: 180000, maxBuffer: 1e8, cwd: D }); if (r.status !== 0) throw Error('canale: esito ' + r.status + ' ' + String(r.stderr || r.error || r.stdout).slice(0, 200));
  return r.stdout;
};
const giudizi = existsSync(F('giudizi.json')) ? JSON.parse(readFileSync(F('giudizi.json'), 'utf8')) : {}, pronte = existsSync(F('risposte.json')) ? JSON.parse(readFileSync(F('risposte.json'), 'utf8')) : [];
const male = Object.entries(giudizi).find(x => x[1] !== 'ok'); if (male) fine(4, 'FERMO al primo errore: ' + male.join(' = '));
const senza = pronte.filter(x => !giudizi[x.id]); if (senza.length && senza.length >= FINO) fine(5, 'FERMO: mancano i giudizi di ' + senza.map(x => x.id).join(' '));
const out = []; let nuove = senza.length; const data = new Map();
for (const x of d.domande.slice(0, N)) {
  const fatta = pronte.find(p => p.id === x.id); if (!fatta && nuove >= FINO) { scrivi('risposte.json', JSON.stringify(out, null, 1)); fine(5, 'PAUSA: ' + nuove + ' risposte da giudicare in giudizi.json'); }
  const prima = x.dopo && data.get(x.dopo), c = contesto(lez.get(x.l), x.q, prima ? [{ q: prima.domanda, r: prima.risposta, ...(prima.fuori ? { fuori: prima.fuori } : {}) }] : x.scambi); let k = 0, usati = 0;
  const X = modulo({ chiedi: async m => {
    const f = x.id + (++k > 1 ? '.' + k : ''), p = m[0].content; let g;
    if (existsSync(F(f + '.grezza.json'))) { if (readFileSync(F(f + '.txt'), 'utf8') !== p) fine(3, 'FERMO: ' + f + ' ha una risposta a una richiesta diversa'); g = readFileSync(F(f + '.grezza.json'), 'utf8'); }
    else {
      const r = righe().filter(y => y.f === f), ap = r.length && r.at(-1).stato !== 'arrivata'; if (ap && arg('--ripeti') !== f) fine(6, 'FERMO: ' + f + ' è partita e non è tornata. Conta come spesa; per rifarla --ripeti ' + f);
      const q = riserva(p); if (spesi() + q > TETTO) { scrivi('risposte.json', JSON.stringify(out, null, 1)); fine(7, 'FERMO: ' + f + ' può costare fino a ' + q + ' token e passerebbe il tetto'); }
      scrivi(f + '.txt', p); segna({ stato: 'partita', f, riserva: q });
      try { g = canale(p); } catch (e) { segna({ stato: 'fallita', f, perche: e.message }); scrivi('risposte.json', JSON.stringify(out, null, 1)); fine(8, 'FERMO al primo errore: ' + f + ', ' + e.message); }
      scrivi(f + '.grezza.json', g); let u; try { u = JSON.parse(g).usage; } catch { /* sotto */ }
      const tk = u ? ['input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens', 'output_tokens'].reduce((a, y) => a + (u[y] || 0), 0) : 0; if (tk) segna({ stato: 'arrivata', f, token: tk, riserva: q });
      if (tk > +(arg('--max') || Infinity)) fine(9, 'FERMO: ' + f + ' ha usato ' + tk + ' token, più del massimo di ' + arg('--max'));
      if (tk && ha('--misura')) fine(0, 'MISURA: ' + f + ', ' + p.length + ' battute, ' + tk + ' token');
      if (!tk) fine(8, 'FERMO: ' + f + ' non dice quanti token ha usato; vale la riserva');
    }
    const t = String(JSON.parse(g).result || ''); try { const j = JSON.parse(t.slice(t.indexOf('{'), t.lastIndexOf('}') + 1)); usati = k; return { j }; } catch { scrivi('risposte.json', JSON.stringify(out, null, 1)); fine(8, 'FERMO al primo errore: ' + f + ' non è JSON'); }
  } });
  const r = await X.rispondi(c, 'default'); data.set(x.id, { domanda: x.q, risposta: r.testo, fuori: r.fuori });
  out.push({ id: x.id, l: x.l, domanda: x.q, esito: r.esito, risposta: r.testo, ...(r.fuori ? { fuori: r.fuori } : {}), chiamate: usati }); if (!fatta) { nuove++; scrivi('risposte.json', JSON.stringify([...out, ...pronte.filter(p => !out.some(o => o.id === p.id))], null, 1)); }
}
fine(0, 'FINITO: ' + out.length + ' domande, seconde richieste ' + out.filter(x => x.chiamate > 1).length);
