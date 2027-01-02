// test/finestra.mjs — 11/12/2026 variante L, blocco 1 (docs/architettura/quiz-variante-L.md).
// B: ai due revisori (cieco e correzioni) vanno le sole frasi citate ± k, non le pagine intere del lotto.
// C: nel prompt di scrittura di un lotto di sole multiple non entrano regole e lezioni dei completamenti, né i doppioni di REGOLA_ARGOMENTO.
// Cervello VERO (src/su-richiesta/07-cervelloquiz.ts + 07-filtroquiz.ts + 01-json.ts) transpilato al volo in una sandbox vm, con il fornitore finto
// che registra i prompt. ⭐ Universalità: fonti di tre materie (biologia e fisica in italiano, economia in inglese), solo frasi e pagine.
// La sandbox espone (solo qui, 0 byte nel chunk) le funzioni interne perRevisori e msgGenera.
// Uso: node test/finestra.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Finestra N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url)), SRC = path.join(QUI, '..', 'src');
const leggi = f => fs.readFileSync(path.join(SRC, f), 'utf8').replace(/\r\n/g, '\n');
const ts = createRequire(import.meta.url)('typescript');
let ok = 0, ko = 0;
async function t(nome, fn) { try { await fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }

/** Sandbox con il cervello vero; `ls` = localStorage finto (imc-quiz-finestra), `lezioni` = righe di MemoriaIA. */
function cervello(ls = {}, lezioni = []) {
  const cq = leggi('07-creaquiz.ts'), riga = re => (cq.match(re) || [''])[0];
  const interni = (leggi('01-util.ts').match(/^function norm\(.*$/m) || [''])[0] + '\nconst CreaQuiz = { interni: (() => { ' + riga(/const n2 = .*;/) + ' ' + riga(/const parole = .*;/) + ' const LV = []; return { n2, parole, LV, limiteTesto: 1e5, leggi: () => \'\', fontiDi: () => [] }; })() };';
  const cv = leggi('su-richiesta/07-cervelloquiz.ts').replace('  return { crea, rigeneraTutte, lotto, generaInCoda, daPagine', '  globalThis.__cq = { perRevisori: typeof perRevisori !== "undefined" ? perRevisori : (f, c, p) => p, msgGenera };\n  return { crea, rigeneraTutte, lotto, generaInCoda, daPagine');
  vero(cv.includes('globalThis.__cq'), 'aggancio delle funzioni interne');
  const js = [leggi('01-json.ts'), interni, leggi('07-rimandi.ts'), leggi('07-locale.ts'), leggi('07-categoriaquiz.ts'), leggi('su-richiesta/07-filtroquiz.ts'), leggi('su-richiesta/07-unita.ts'), leggi('su-richiesta/07-problemi.ts'), leggi('su-richiesta/07-giudizioquiz.ts'), cv].map(s => ts.transpileModule(s, { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText).join('\n');
  const sb = { console, setTimeout, clearTimeout, Promise, Date, Math, JSON, LOTTO_DOMANDE: 6,
    localStorage: { getItem: k => ls[k] ?? null, setItem: (k, v) => { ls[k] = String(v); } },
    mescolaU: a => a.slice().reverse(), caricaChunk: async () => undefined, caricaProblemi: async () => vm.runInContext('Problemi', sb),
    MemoriaIA: { linee: () => lezioni.length ? '\nLEZIONI DALLE VOLTE PRECEDENTI (rispettale):\n- ' + lezioni.join('\n- ') : '', nota: () => undefined },
    IA: { segnalaQualita: () => undefined, snapshotQuote: () => ({ provider: {} }), chiedi: async () => { throw new Error('rete vera vietata nel test'); } } };
  vm.createContext(sb);
  vm.runInContext(js + '\n;this.CervelloQuiz = CervelloQuiz; this.FiltroQuiz = FiltroQuiz;', sb);
  return sb;
}

// ---------- fonti di tre materie, 3 pagine ciascuna (frasi > 20 caratteri, numerate dal cervello) ----------
const pagina = (tema, n, k) => Array.from({ length: k }, (_, i) => tema + ' frase ' + n + '.' + (i + 1) + ' con abbastanza parole per essere numerata dal cervello.').join(' ');
const LIBRI = [
  { materia: 'Biologia', lingua: 'it', pagine: [
    { n: 10, testo: 'La membrana plasmatica è formata da un doppio strato di fosfolipidi. ' + pagina('Membrana', 10, 8) },
    { n: 11, testo: pagina('Trasporto', 11, 4) + ' Il trasporto attivo primario usa ATP per spostare ioni contro gradiente. ' + pagina('Trasporto', 11.5, 5) },
    { n: 12, testo: pagina('Segnali', 12, 9) + ' La diffusione facilitata usa proteine canale senza consumo diretto di energia.' }],
    cit: ['La membrana plasmatica è formata da un doppio strato di fosfolipidi.', 'Il trasporto attivo primario usa ATP per spostare ioni contro gradiente.', 'La diffusione facilitata usa proteine canale senza consumo diretto di energia.'] },
  { materia: 'Economics', lingua: 'en', pagine: [
    { n: 201, testo: pagina('Demand', 201, 6) + ' The law of demand states that quantity demanded falls when price rises. ' + pagina('Demand', 201.5, 4) },
    { n: 202, testo: 'Elasticity measures how strongly quantity responds to a change in price. ' + pagina('Elasticity', 202, 9) },
    { n: 203, testo: pagina('Supply', 203, 8) + ' A price ceiling below equilibrium creates a persistent shortage in the market.' }],
    cit: ['The law of demand states that quantity demanded falls when price rises.', 'Elasticity measures how strongly quantity responds to a change in price.', 'A price ceiling below equilibrium creates a persistent shortage in the market.'] },
  { materia: 'Fisica', lingua: 'it', pagine: [
    { n: 31, testo: pagina('Ottica', 31, 5) + ' La legge di Snell lega gli angoli di incidenza e di rifrazione agli indici dei due mezzi. ' + pagina('Ottica', 31.5, 5) },
    { n: 32, testo: pagina('Specchi', 32, 10) },
    { n: 33, testo: 'La riflessione totale avviene solo passando da un mezzo più denso a uno meno denso. ' + pagina('Fibre', 33, 9) }],
    cit: ['La legge di Snell lega gli angoli di incidenza e di rifrazione agli indici dei due mezzi.', 'La riflessione totale avviene solo passando da un mezzo più denso a uno meno denso.'] },
];

/** Fornitore finto: scrive una multipla per citazione (citata per numero ⟨n⟩ dal prompt), il cieco sceglie la giusta, le correzioni approvano. */
function finto(libro, registro, opz = {}) {
  return async (m, fase, op) => {
    const sys = m[0].content, us = m[1].content;
    if (sys.includes('revisore delle correzioni')) { registro.correzioni = us; const v = JSON.parse(us.split('\n')[1]);
      return { prov: 'finto2', modello: 'f2', j: { correzioni: v.map(d => ({ i: d.i, corretta_ok: true, distrattori_errati: [true, true, true, true], distrattori_deboli: [false, false, false, false], perche_ok: [true, true, true, true], passaggi_ok: true, problema: '', ...(opz.giudizio ? opz.giudizio(d) : {}) })) } }; }
    if (sys.includes('revisore')) { registro.cieco = us;
      const bl = us.split('DOMANDE:')[1].split('\n\nFONTI:')[0].trim().split(/\n\n(?=\d+\))/);
      return { prov: 'finto2', modello: 'f2', j: { esiti: bl.map(b => ({ i: +b.match(/^(\d+)\)/)[1], risposta: (b.match(/\n\s+([A-E])\) Vero /) || [0, 'A'])[1], ambigua: false, errori_contenuto: '', errori_italiano: '', applicazione_verificata: true })) } }; }
    registro.genera = m.map(x => x.content).join('\n'); registro.schema = op && op.schema;
    // F: un fornitore che rispetta lo schema non scrive «ew» se lo schema non lo chiede; opz.ew = 'sempre' lo scrive comunque (fornitore senza schema)
    const conEw = opz.ew === 'sempre' || !op || !op.schema || !!JSON.stringify(op.schema).includes('"ew"');
    const num = s => +((registro.genera.split('\n').find(l => l.includes(s) && /^⟨\d+⟩/.test(l)) || '').match(/^⟨(\d+)⟩/) || [0, 0])[1];
        return { prov: 'finto', modello: 'f1', j: { applicazioni: [], domande: libro.cit.map((c, i) => ({ lv: 'Sbarramento', t: 'mcq',
      q: 'Che cosa sai dire su «' + c.split(' ').slice(0, 6).join(' ') + '» in ' + libro.materia.toLowerCase() + '?',
      o: ['Vero ' + i + ' corto', 'Distrattore primo ' + i + ' più lungo', 'Distrattore secondo ' + i + ' più lungo', 'Distrattore terzo ' + i + ' più lungo', 'Distrattore quarto ' + i + ' più lungo'],
      e: ['Cosa chiede: il concetto ' + i, 'Il concetto: quello citato (p. 1)', 'Passaggio 1: confronto delle opzioni', 'In sintesi: vale la frase citata'],
      ...(conEw ? { ew: ['«Distrattore primo ' + i + ' più lungo» è sbagliato', '«Distrattore secondo ' + i + ' più lungo» è sbagliato', '«Distrattore terzo ' + i + ' più lungo» è sbagliato', '«Distrattore quarto ' + i + ' più lungo» è sbagliato'] } : {}),
      r: 'libro', cit: [{ s: num(c) }] })) } };
  };
}
async function giro(libro, ls = {}, lezioni = [], opz = {}) {
  const sb = cervello(ls, lezioni), registro = {};
  const g = await sb.CervelloQuiz.daPagine({ materia: libro.materia, argomento: 'Unità di prova', extra: '', nome: 'Libro ' + libro.materia, id: 'x', n: libro.cit.length, gia: [],
    pagine: libro.pagine, chiama: finto(libro, registro, opz) }, () => undefined);
  const fonti = s => (s || '').split('\nFONTI:\n')[1] || '';
  return { g, registro, cieco: fonti(registro.cieco), corr: fonti(registro.correzioni), sb };
}
const frasiDi = testo => testo.split(/(?<=[.!?])\s+/).map(s => s.trim()).filter(s => s.length > 20);
/** Indici (nell'ordine del libro) delle frasi citate ± k: quello che la finestra deve contenere, e nient'altro. */
function attese(libro, k) {
  const tutte = libro.pagine.flatMap(p => frasiDi(p.testo)), sel = new Set();
  for (const c of libro.cit) { const n = tutte.indexOf(c); for (let j = Math.max(0, n - k); j <= Math.min(tutte.length - 1, n + k); j++) sel.add(j); }
  return { tutte, dentro: tutte.filter((_, j) => sel.has(j)), fuori: tutte.filter((_, j) => !sel.has(j)) };
}

console.log('\n== B: finestra delle frasi citate ai due revisori ==');
for (const libro of LIBRI) {
  const r = await giro(libro), a = attese(libro, 2), intero = libro.pagine.map(p => p.testo).join(' ').length;
  await t(libro.materia + ' (' + libro.lingua + '): ' + libro.cit.length + ' pronte, nessuna sospesa', () => vero(r.g.pronte.length === libro.cit.length && !r.g.sospese.length, JSON.stringify([r.g.pronte.length, r.g.sospese, r.g.difetti])));
  for (const [nome, f] of [['cieco', r.cieco], ['correzioni', r.corr]]) {
    await t(libro.materia + ' · ' + nome + ': frasi citate ± 2 tutte presenti', () => { const via = a.dentro.filter(x => !f.includes(x)); vero(!via.length, 'mancano ' + via.length + ': ' + via[0]); });
    await t(libro.materia + ' · ' + nome + ': nessuna frase oltre ± 2 (niente pagine intere)', () => { const in_ = a.fuori.filter(x => f.includes(x)); vero(!in_.length, in_.length + ' frasi lontane, es. «' + (in_[0] || '').slice(0, 50) + '»'); });
    await t(libro.materia + ' · ' + nome + ': intestazioni [[file, p. N]] delle sole pagine con frasi nella finestra', () => {
      for (const p of libro.pagine) vero(f.includes('[[Libro ' + libro.materia + ', p. ' + p.n + ']]') === a.dentro.some(x => p.testo.includes(x)), 'intestazione sbagliata di p. ' + p.n); });
    await t(libro.materia + ' · ' + nome + ': caratteri delle FONTI ' + f.length + ' su ' + intero + ' (−' + Math.round(100 - 100 * f.length / intero) + '%)', () => vero(f.length < intero * 0.6, 'finestra troppo lunga'));
  }
}

console.log('\n== B: interruttore imc-quiz-finestra (bracci del collaudo) e ripiego ==');
{
  const libro = LIBRI[1], tutto = libro.pagine.map(p => '[[Libro ' + libro.materia + ', p. ' + p.n + ']]\n' + p.testo).join('\n\n');
  const no = await giro(libro, { 'imc-quiz-finestra': 'no' });
  await t("'no' (braccio A): il cieco legge il testo del lotto di prima, intero", () => vero(no.cieco === tutto, no.cieco.length + ' ≠ ' + tutto.length));
  const zero = await giro(libro, { 'imc-quiz-finestra': '0' }), a0 = attese(libro, 0);
  await t("'0': solo le frasi citate, " + zero.cieco.length + ' caratteri', () => { vero(a0.dentro.every(x => zero.cieco.includes(x)), 'citata assente'); vero(!a0.fuori.some(x => zero.cieco.includes(x)), 'frase non citata presente'); });
  const uno = await giro(libro, { 'imc-quiz-finestra': '1' }), a1 = attese(libro, 1);
  await t("'1': frasi citate ± 1 (" + uno.cieco.length + ' caratteri, ± 2 = ' + (await giro(libro)).cieco.length + ')', () => vero(a1.dentro.every(x => uno.cieco.includes(x)) && !a1.fuori.some(x => uno.cieco.includes(x)), 'finestra ± 1 sbagliata'));
  const ls = {}, { perRevisori } = cervello(ls).__cq, F = [{ nome: 'Libro', id: 'x', pagine: '1', testo: tutto }], P = 'PRIMA'.repeat(1000);
  const vicine = (cit, k) => { ls['imc-quiz-finestra'] = String(k); return perRevisori(F, cit, P); };
  await t('citazione che non si ritrova nelle fonti → il revisore legge il testo di prima', () => vero(vicine([libro.cit[0], 'Una frase inventata che il libro non contiene affatto da nessuna parte.'], 2) === P, 'doveva ripiegare'));
  await t('finestra più lunga del testo di prima → il testo di prima', () => { ls['imc-quiz-finestra'] = '2'; vero(perRevisori(F, [libro.cit[0]], 'corto') === 'corto'); });
  await t('citazione di due frasi unite → entrambe con i loro vicini', () => { const due = libro.cit[1] + ' ' + frasiDi(libro.pagine[1].testo)[1], v = vicine([due], 0);
    vero(v.includes(libro.cit[1]) && v.includes(frasiDi(libro.pagine[1].testo)[1]) && !v.includes(frasiDi(libro.pagine[1].testo)[2]), v); });
  await t('due citazioni lontane nella stessa pagina → «…» fra le due finestre', () => { const fr = frasiDi(libro.pagine[0].testo), v = vicine([fr[0], fr[8]], 1);
    vero(v === '[[Libro Economics, p. 201]]\n' + [fr[0], fr[1], '…', fr[7], fr[8], fr[9]].join('\n'), JSON.stringify(v)); });
  await t('citazione come testo semplice (non oggetto) e corte ignorate', () => vero(vicine([libro.cit[2], 'corta'], 0) === '[[Libro Economics, p. 203]]\n' + libro.cit[2], JSON.stringify(vicine([libro.cit[2], 'corta'], 0))));
}

console.log('\n== C: regole della scrittura accorciate ==');
// 12/12: F è accesa per difetto; 'sempre' rimette il «perché» dei distrattori scritto in anticipo (braccio A del collaudo)
const SEMPRE = { 'imc-quiz-perche': 'sempre' };
{
  const lez = ['Nei completamenti scrivi «……» nel punto dove va la risposta.', 'Scrivi l\'opzione corretta breve quanto i distrattori: mai la più lunga né la più dettagliata.'];
  const r = await giro(LIBRI[0], SEMPRE, lez), g = r.registro.genera, { msgGenera } = r.sb.__cq;
  await t('lotto di sole multiple: niente regola, «ew» e chiavi dei completamenti', () => vero(!/Completamenti \(t:"fill"/.test(g) && !/Per i completamenti/.test(g) && !g.includes('"a","show"'), 'regole dei completamenti nel prompt'));
  await t('lotto di sole multiple: niente lezioni dei completamenti, le altre restano', () => vero(!g.includes('- Nei completamenti') && g.includes('- Scrivi l\'opzione corretta breve'), 'lezioni sbagliate'));
  await t('restano le regole che lo schema non impone (corretta prima, 5 opzioni, 4 «ew», ≥ 4 passaggi, citazioni per numero)', () => {
    for (const x of ['CORRETTA È SEMPRE LA PRIMA', '5 opzioni in "o"', '"ew" (solo mcq) = 4 testi', 'Minimo 4 elementi', '{"s":12}', 'Distribuisci le domande', 'Fatti veri in sé: mai «secondo l\'introduzione»', 'MAI «secondo il testo»']) vero(g.includes(x), 'manca: ' + x); });
  await t('«secondo il testo» una volta sola (era anche nella regola 1, doppione di REGOLA_ARGOMENTO)', () => vero(g.split('«secondo il testo»').length === 2, String(g.split('«secondo il testo»').length - 1)));
  const o = { argomento: 'Membrane', materia: 'Biologia', cosa: 'mix', extra: '' }, F = [{ nome: 'L', id: 'x', pagine: '1', testo: LIBRI[0].pagine[0].testo }];
  const con = msgGenera(o, F, 0, 3, [], [], '').map(x => x.content).join('\n'), senza = msgGenera(o, F, 3, 0, [], [], '').map(x => x.content).join('\n');
  await t('lotto con completamenti: regole, «ew» e chiavi dei completamenti restano', () => vero(/Completamenti \(t:"fill"/.test(con) && /Per i completamenti/.test(con) && con.includes('"a","show"'), 'regole tolte anche ai completamenti'));
  await t('caratteri tolti a un prompt di sole multiple: ' + (con.length - senza.length + ('Scrivi 3 domande a risposta multipla'.length - 'Scrivi 3 completamenti'.length)) + ' (oltre ai doppioni della regola 1)', () => vero(con.length - senza.length > 300, String(con.length - senza.length)));
}

console.log('\n== F: scrittura e revisione senza «ew» (perché del distrattore su richiesta, blocco 2) ==');
{
  const F = { 'imc-quiz-perche': 'richiesta' }, senzaEw = s => !/"ew"|«ew»|"perche|«perche»|perche_/.test(s);
  const proprieta = s => ((((s || {}).properties || {}).domande || {}).items || {});
  for (const libro of LIBRI) {
    const r = await giro(libro, F), a = await giro(libro, SEMPRE), d = await giro(libro);
    await t(libro.materia + ' (' + libro.lingua + '): ' + libro.cit.length + ' pronte senza «perché», nessuna sospesa né scartata (scarto minimo)', () =>
      vero(r.g.pronte.length === libro.cit.length && !r.g.sospese.length && !r.g.difetti.length && r.g.pronte.every(d => !(d.ew || []).length), JSON.stringify([r.g.pronte.length, r.g.sospese, r.g.difetti, r.g.pronte.map(d => d.ew)])));
    await t(libro.materia + ' · senza chiave (per difetto, 12/12): come F, stesso prompt di scrittura e di correzione', () =>
      vero(d.registro.genera === r.registro.genera && d.registro.correzioni === r.registro.correzioni && d.g.pronte.every(x => !(x.ew || []).length), 'per difetto diverso da F'));
    await t(libro.materia + ' · scrittura: né regola né chiave «ew» nel prompt (' + (a.registro.genera.length - r.registro.genera.length) + ' car in meno)', () => vero(senzaEw(r.registro.genera) && r.registro.genera.includes('CORRETTA È SEMPRE LA PRIMA'), r.registro.genera.match(/.{0,60}"ew".{0,60}/)?.[0]));
    await t(libro.materia + ' · schema: niente «ew» fra le proprietà né fra gli obbligatori; o = 5 resta', () => { const it = proprieta(r.registro.schema);
      vero(!('ew' in (it.properties || {})) && !(it.required || []).includes('ew') && it.properties.o.minItems === 5, JSON.stringify(it.required)); });
    await t(libro.materia + ' · correzioni: nessun «perche» da controllare (' + (a.registro.correzioni.split('\nFONTI:\n')[0].length - r.registro.correzioni.split('\nFONTI:\n')[0].length) + ' car in meno)', () => {
      const c = r.registro.correzioni.split('\nFONTI:\n')[0], v = JSON.parse(c.split('\n')[1]);
      vero(senzaEw(c) && v.every(d => d.distrattori.length === 4 && d.distrattori.every(x => x.n && x.opzione && !('perche' in x))) && c.includes('distrattori_nuovi'), c.match(/.{0,60}perche.{0,60}/)?.[0]); });
  }
  const libro = LIBRI[1], a = await giro(libro, SEMPRE);
  await t("imc-quiz-perche = 'sempre' (braccio A): regola, schema e «perche» delle correzioni come prima", () =>
    vero(a.registro.genera.includes('"ew" (solo mcq) = 4 testi') && 'ew' in proprieta(a.registro.schema).properties && a.registro.correzioni.includes('"perche_ok"') && a.g.pronte.every(d => d.ew.length === 4), 'braccio A cambiato'));
  const L = await giro(libro, { 'imc-quiz-variante': 'L', ...SEMPRE });
  await t("variante 'L' (blocco 5): senza «ew» anche con imc-quiz-perche = 'sempre'", () => vero(senzaEw(L.registro.genera) && !('ew' in proprieta(L.registro.schema).properties) && L.g.pronte.length === libro.cit.length, 'variante L con ew'));
  const ost = await giro(libro, F, [], { ew: 'sempre' });
  await t('fornitore senza schema che scrive «ew» lo stesso: pronte, «ew» tolti (nessun revisore li ha controllati)', () =>
    vero(ost.g.pronte.length === libro.cit.length && ost.g.pronte.every(d => !(d.ew || []).length), JSON.stringify(ost.g.pronte.map(d => d.ew))));
  // ⭐ scarto minimo: il distrattore nuovo del revisore senza il suo «perché» ripara la domanda; nel braccio A il «perché» resta obbligatorio
  const anche = { giudizio: d => ({ distrattori_errati: [true, false, true, true], distrattori_nuovi: { 2: { opzione: 'Distrattore rifatto ' + d.i + ' più lungo' } } }) };
  const ra = await giro(LIBRI[0], F, [], anche), rA = await giro(LIBRI[0], SEMPRE, [], anche);
  await t('distrattore anch\'esso corretto, nuovo senza «perché» → riparata (' + ra.g.pronte.length + ' pronte; braccio A: ' + rA.g.sospese.length + ' sospese)', () =>
    vero(ra.g.pronte.length === LIBRI[0].cit.length && ra.g.pronte.every(d => /Distrattore rifatto/.test(d.o.join(' '))) && rA.g.sospese.length === LIBRI[0].cit.length, JSON.stringify([ra.g.sospese, rA.g.sospese.length])));
  const deb = { giudizio: d => ({ distrattori_deboli: [false, false, true, false], distrattori_nuovi: { 3: { opzione: 'Distrattore plausibile ' + d.i + ' più lungo' } } }) };
  const rd = await giro(LIBRI[2], F, [], deb);
  await t('distrattore debole, nuovo senza «perché» → sostituito', () => vero(rd.g.pronte.length === LIBRI[2].cit.length && rd.g.pronte.every(d => /Distrattore plausibile/.test(d.o.join(' '))), JSON.stringify(rd.g.pronte.map(d => d.o))));
  // 12/12 (passo 3, giudici ciechi: 7 sospese buone su 13 in BCF): il revisore scrive il distrattore nuovo come {"n":4,"opzione":…} o come elenco,
  // oppure segna «non sbagliato» senza motivo né sostituto su una domanda che il cieco ha risolto con la corretta (⭐ scarto minimo; IT+EN, 3 materie)
  const n4 = d => ({ distrattori_errati: [true, true, true, false], distrattori_nuovi: { n: 4, opzione: 'Distrattore numerato ' + d.i + ' più lungo' } });
  const el = d => ({ distrattori_errati: [true, true, true, false], distrattori_nuovi: [{ n: 4, opzione: 'Distrattore in elenco ' + d.i + ' più lungo' }] });
  const muta = () => ({ distrattori_errati: [true, true, true, false], problema: '', distrattori_nuovi: {} });
  const vera = () => ({ distrattori_errati: [true, true, true, false], problema: 'Il distrattore 4 è anch\'esso corretto secondo le fonti.', distrattori_nuovi: {} });
  for (const [k, giud, re, nome] of [[1, n4, /Distrattore numerato/, '{"n":4,"opzione"} (Economics EN)'], [0, n4, /Distrattore numerato/, '{"n":4,"opzione"} (Biologia IT)'],
    [2, el, /Distrattore in elenco/, 'elenco [{n,opzione}] (Fisica IT)'], [1, el, /Distrattore in elenco/, 'elenco [{n,opzione}] (Economics EN)']]) {
    const r = await giro(LIBRI[k], F, [], { giudizio: giud });
    await t('distrattore nuovo scritto come ' + nome + ' → riparata', () => vero(r.g.pronte.length === LIBRI[k].cit.length && r.g.pronte.every(d => re.test(d.o[4])), JSON.stringify([r.g.sospese.map(s => s.motivi), r.g.pronte.map(d => d.o[4])])));
  }
  for (const k of [0, 1]) {
    const base = await giro(LIBRI[k], F), r = await giro(LIBRI[k], F, [], { giudizio: muta }), c = await giro(LIBRI[k], F, [], { giudizio: vera });
    await t(LIBRI[k].materia + ' (' + LIBRI[k].lingua + '): distrattore segnato senza motivo né sostituto, cieco d\'accordo → pronta e invariata', () =>
      vero(r.g.pronte.length === LIBRI[k].cit.length && JSON.stringify(r.g.pronte.map(d => d.o)) === JSON.stringify(base.g.pronte.map(d => d.o)), JSON.stringify(r.g.sospese.map(s => s.motivi))));
    await t(LIBRI[k].materia + ' · controllo: stesso segno CON il motivo e senza sostituto → resta sospesa', () =>
      vero(c.g.sospese.length === LIBRI[k].cit.length && c.g.sospese.every(s => /anch'esso corretto/.test(JSON.stringify(s))), JSON.stringify([c.g.pronte.length, c.g.sospese[0]])));
  }
  const sb = cervello(F), { msgGenera } = sb.__cq, o = { argomento: 'Membrane', materia: 'Biologia', cosa: 'mix', extra: '' }, FF = [{ nome: 'L', id: 'x', pagine: '1', testo: LIBRI[0].pagine[0].testo }];
  const misto = msgGenera(o, FF, 2, 2, [], [], '').map(x => x.content).join('\n');
  await t('lotto con completamenti: il loro «ew» (errori più probabili) resta, le multiple no', () => vero(/[Cc]ompletamenti[^\n]*"ew" = 1 testo/.test(misto) && !misto.includes('"ew" (solo mcq)') && misto.includes('"ew"'), misto.match(/.{0,80}"ew".{0,80}/g)?.join(' | ')));
  await t('filtro: multipla senza «ew» → nessun «servono 4 perché»', () => { const d = { t: 'mcq', lv: 'Sbarramento', q: 'Da che cosa è formata la membrana plasmatica delle cellule?', o: ['Doppio strato lipidico', 'Strato di cellulosa rigido', 'Rete di fibre di collagene', 'Strato singolo di zuccheri', 'Guscio di proteine fibrose'],
    e: ['Cosa chiede: la membrana', 'Il concetto: fosfolipidi (p. 10)', 'Passaggio 1: confronto', 'In sintesi: doppio strato'], cit: [{ t: LIBRI[0].cit[0] }] };
    const p = sb.FiltroQuiz.controlla(d, LIBRI[0].pagine[0].testo, []); vero(!p.some(x => /perché/.test(x)), p.join(' · ')); });
}

console.log('\nFinestra ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
