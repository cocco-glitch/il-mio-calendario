// test/mappe_revisione.mjs — Mappe blocco 4 (14/12/2026): contratto della revisione della mascotte (modulo src/su-richiesta/07-mapperevisione.ts).
// Voto in trentesimi calcolato in locale dai giudizi (griglia di Novak, pesi confermati dall'utente), riparazioni a 0 token prima di scartare,
// attinenza alle sole fonti (citazioni ritrovate nei brani), brani BM25 di IndicePagine. Esempi di più materie e in due lingue (regola
// dell'universalità): fisiologia in italiano, economia in inglese.
// Uso: node test/mappe_revisione.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Revisione N/N»)
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(QUI, '..', 'src');
const leggi = f => fs.readFileSync(path.join(SRC, f), 'utf8').replace(/\r\n/g, '\n');
const ts = createRequire(import.meta.url)('typescript');

let ok = 0, ko = 0;
function t(nome, fn) {
  try { fn(); ok++; console.log('  ✓ ' + nome); }
  catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); }
}
function eq(a, b, m) { const x = JSON.stringify(a), y = JSON.stringify(b); if (x !== y) throw new Error((m || 'atteso') + ': ' + y + ', ottenuto ' + x); }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }

const sb = { console, uid: () => Math.random().toString(36).slice(2, 10) };
vm.createContext(sb);
const carica = (f, nome) => vm.runInContext(ts.transpileModule(leggi(f), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.' + nome + ' = ' + nome + ';', sb);
vm.runInContext(ts.transpileModule(leggi('01-util.ts').match(/^function norm\(.*$/m)[0], {}).outputText + '\n;this.norm = norm;', sb);   // norm() vero di app.js
carica('07-locale.ts', 'Locale'); carica('su-richiesta/07-indicepagine.ts', 'IndicePagine'); carica('su-richiesta/07-mappe.ts', 'MappaModello');
carica('su-richiesta/07-mapperevisione.ts', 'MappaRevisione');
// carattereWind() vero di app.js (07-ia.ts), con imp() finto: il prompt della revisione chiude con il carattere scelto (voce 3b, 20/12)
const IA = leggi('07-ia.ts'), CAR = IA.match(/^const CARATTERI_WIND[\s\S]*?^};$/m)[0] + '\n' + IA.match(/^function carattereWind[\s\S]*?^}$/m)[0];
sb.__imp = {}; vm.runInContext('var imp = () => this.__imp;\n' + ts.transpileModule(CAR, {}).outputText + '\n;this.carattereWind = carattereWind;', sb);
const R = sb.MappaRevisione, L = { radice: sb.Locale.radice, espandi: sb.Locale.espandi };
const clona = x => JSON.parse(JSON.stringify(x));

// ---------- due mappe di materie e lingue diverse ----------
const N = (id, t, padre, rel) => ({ id, t, padre, ...(rel ? { rel } : {}) });
const FISIO = { id: 'mp-f', type: 'mappa', titolo: 'Membrana', legami: [{ da: 'n2', a: 'n5' }], nodi: [N('n1', 'Potenziale di membrana', null),
  N('n2', 'Potenziale di riposo', 'n1', 'a riposo vale'), N('n3', 'Pompa sodio-potassio', 'n2', 'è mantenuto da'), N('n4', 'Canali del potassio', 'n2', 'dipende da'),
  N('n5', 'Potenziale d\'azione', 'n1', 'si inverte nel'), N('n6', 'Depolarizzazione', 'n5', 'inizia con')] };
const ECON = { id: 'mp-e', type: 'mappa', titolo: 'Market', legami: [], nodi: [N('n1', 'Market equilibrium', null), N('n2', 'Demand curve', 'n1', 'is set by'),
  N('n3', 'Supply curve', 'n1', 'is set by'), N('n4', 'Price elasticity', 'n2', 'measures'), N('n5', 'Consumer surplus', 'n2', 'creates'), N('n6', 'Marginal cost', 'n3', 'reflects')] };
const BR_F = [{ p: '42', t: 'Il potenziale di riposo della membrana è di circa -70 mV. La pompa sodio-potassio porta tre ioni sodio fuori e due ioni potassio dentro la cellula.' },
  { p: '45', t: 'Durante il potenziale d\'azione la depolarizzazione inizia con l\'apertura dei canali del sodio voltaggio-dipendenti.' }];
const BR_E = [{ p: '118', t: 'Market equilibrium occurs where the demand curve intersects the supply curve. Price elasticity of demand measures how quantity demanded responds to price.' },
  { p: '121', t: 'The supply curve reflects the marginal cost of firms. Consumer surplus is the area below the demand curve and above the price.' }];
const tutti = (m, v = 'giusto') => m.nodi.filter(n => n.padre).map(n => ({ id: n.id, v }));
const legami = (m, vero = 1) => m.nodi.filter(n => n.padre).map(n => ({ id: n.id, vero }));

// ---------- A. voto calcolato in locale ----------
t('A1 tutto giusto, legami veri, il collegamento atteso valido → 30/30 (fisiologia IT)', () => {
  const g = R.normalizza({ nodi: tutti(FISIO), legami: legami(FISIO), trasversali: [{ da: 'n2', a: 'n5', valido: true }] }, FISIO, BR_F);
  eq(R.voto(FISIO, g).voto, 30);
});
t('A2 pesi 35/30/15/20: 2 concetti imprecisi su 5, nessun trasversale → 30 × (.35×.8 + .30 + .15) = 22 (economia EN)', () => {
  const nodi = tutti(ECON).map((x, i) => ({ ...x, v: i % 2 ? 'imprecise' : 'correct', nota: i % 2 ? 'Too vague' : '' }));
  const g = R.normalizza({ nodi, legami: legami(ECON) }, ECON, BR_E), v = R.voto(ECON, g);
  eq(v.criteri.concetti, .8); eq(v.criteri.trasversali, 0); eq(v.voto, 22);
});
t('A3 un legame al contrario abbassa la gerarchia; legame a metà vale ½', () => {
  const lg = legami(ECON); lg[0] = { id: 'n2', vero: 0.5 }; lg[2] = { id: 'n4', vero: 1, inverso: true };
  const v = R.voto(ECON, R.normalizza({ nodi: tutti(ECON), legami: lg }, ECON, BR_E));
  eq(v.criteri.legami, 4.5 / 5); eq(v.criteri.gerarchia, 4 / 5); eq(v.conti.inversi, 1);
});
t('A4 revisione di un ramo: il criterio dei trasversali esce e i pesi si ridistribuiscono', () => {
  const g = R.normalizza({ nodi: tutti(FISIO), legami: legami(FISIO), trasversali: [{ da: 'n2', a: 'n5', valido: true }] }, FISIO, BR_F, 'n5');
  const v = R.voto(FISIO, g, 'n5');
  eq(v.criteri.trasversali, null); eq(v.conti.pezzi, 2); eq(v.voto, 30); eq(R.pezzi(FISIO, 'n5').map(n => n.id), ['n5', 'n6']);
});
t('A5 obiettivo dei trasversali: max(1, ⌈rettangoli/10⌉), mai sopra 1', () => {
  const m = clona(FISIO); m.legami.push({ da: 'n3', a: 'n6' });
  const v = R.voto(m, R.normalizza({ nodi: tutti(m), legami: legami(m), trasversali: [{ da: 'n2', a: 'n5', valido: true }, { da: 'n3', a: 'n6', valido: 'sì' }] }, m, BR_F));
  eq(v.criteri.trasversali, 1); eq(v.conti.trasversali, 2); eq(v.conti.obiettivo, 1);
});
t('A6 almeno 5 concetti scritti per la mappa intera; un ramo basta da solo', () => {
  const m = clona(ECON); m.nodi = m.nodi.slice(0, 5);
  vero(!R.pronta(m), '4 concetti: non pronta'); vero(R.pronta(ECON), '5 concetti: pronta'); vero(R.pronta(m, 'n2'), 'un ramo');
});
t('A7 i pesi distinguono concetti e legami: tutti i concetti sbagliati (con citazione), legami veri → 30 × .45 = 14', () => {
  const c = 'Il potenziale di riposo della membrana è di circa -70 mV.';
  const g = R.normalizza({ nodi: tutti(FISIO, 'sbagliato').map(x => ({ ...x, cit: c })), legami: legami(FISIO) }, FISIO, BR_F);
  eq(R.voto({ ...FISIO, legami: [] }, g).voto, 14); eq(R.PESI, { concetti: .35, legami: .30, gerarchia: .15, trasversali: .20 });
});
t('A8 11 concetti: si attendono 2 collegamenti trasversali, uno solo vale ½', () => {
  const m = { nodi: [N('n0', 'Cellula', null), ...Array.from({ length: 11 }, (_, i) => N('c' + i, 'Organulo ' + i, 'n0'))], legami: [{ da: 'c1', a: 'c2' }] };
  const v = R.voto(m, R.normalizza({ nodi: tutti(m), legami: legami(m), trasversali: [{ da: 'c1', a: 'c2', valido: true }] }, m, BR_F));
  eq(v.criteri.trasversali, .5); eq(v.conti.obiettivo, 2);
});

// ---------- B. attinenza e riparazioni (scarto minimo) ----------
t('B1 «sbagliato» con citazione ritrovata resta sbagliato, la pagina viene dal brano (IT)', () => {
  const g = R.normalizza({ nodi: [{ id: 'n4', v: 'sbagliato', nota: 'È la pompa a mantenerlo', proposta: 'Pompa', p: '99', cit: 'La pompa sodio-potassio porta tre ioni sodio fuori' }] }, FISIO, BR_F);
  eq(g.nodi.get('n4'), 'sbagliato'); const n = g.note[0]; eq([n.tipo, n.p, n.a], ['sbagliato', '42', 'Canali del potassio']);
});
t('B2 «wrong» senza citazione → «da verificare», non pesa sul voto (EN)', () => {
  const g = R.normalizza({ nodi: [...tutti(ECON).slice(1), { id: 'n2', v: 'wrong', nota: 'Demand does not set equilibrium alone' }], legami: legami(ECON) }, ECON, BR_E);
  eq(g.nodi.get('n2'), 'dubbio'); eq(g.note[0].tipo, 'dubbio'); vero(/^Non trovo la pagina/.test(g.note[0].testo), g.note[0].testo);
  eq(R.voto(ECON, g).criteri.concetti, 1, 'dubbio escluso dal conto');
});
t('B3 citazione non alla lettera → riparata col tratto vero del libro', () => {
  const g = R.normalizza({ nodi: [{ id: 'n6', v: 'impreciso', nota: 'x', cit: 'the supply curve reflects marginal cost of the firms' }] }, ECON, BR_E);
  const n = g.note[0]; vero(n.cit && /reflects the marginal cost of firms/.test(n.cit), n.cit); eq(n.p, '121'); vero(g.riparate >= 1);
});
t('B4 citazione inventata → tolta, e con lei la pagina non verificata', () => {
  const g = R.normalizza({ nodi: [{ id: 'n6', v: 'impreciso', nota: 'x', p: '7', cit: 'Marginal cost is always equal to average revenue in monopoly markets' }] }, ECON, BR_E);
  eq(g.note[0].cit, undefined); eq(g.note[0].p, undefined);
});
t('B5 id sbagliato ma testo del rettangolo giusto → riparato; id e testo ignoti → scartato', () => {
  const g = R.normalizza({ nodi: [{ id: 'x9', t: 'pompa sodio potassio', v: 'giusto' }, { id: 'zz', t: 'Mitocondrio', v: 'giusto' }] }, FISIO, BR_F);
  eq(g.nodi.get('n3'), 'giusto'); eq(g.riparate, 1); eq(g.scartate, 1);
});
t('B6 «mancano»: senza citazione o già nella mappa → scartati; al massimo 3', () => {
  const c = 'La pompa sodio-potassio porta tre ioni sodio fuori e due ioni potassio dentro la cellula.';
  const g = R.normalizza({ nodi: [], mancano: [{ padre: 'n2', t: 'Ioni sodio', cit: c }, { padre: 'n2', t: 'Senza fonte' }, { padre: 'n1', t: 'Depolarizzazione', cit: c },
    { padre: 'n2', t: 'A', cit: c }, { padre: 'n2', t: 'B', cit: c }, { padre: 'n2', t: 'C', cit: c }] }, FISIO, BR_F);
  const m = g.note.filter(n => n.tipo === 'manca'); eq(m.length, 3); vero(!m.some(n => n.proposta === 'Senza fonte'), 'senza citazione: fuori'); eq(m[0].proposta, 'Ioni sodio'); eq(m[0].p, '42'); eq(g.scartate, 3);
});
t('B7 trasversale che non c\'è nella mappa → scartato; non valido → nota', () => {
  const g = R.normalizza({ nodi: [], trasversali: [{ da: 'n3', a: 'n4', valido: true }, { da: 'n2', a: 'n5', valido: false, nota: 'Non c\'è legame diretto' }] }, FISIO, BR_F);
  eq(g.trasversali.size, 1); eq(g.note[0].tipo, 'trasversale'); eq(g.scartate, 1);
});
t('B8 proposta uguale al testo attuale → niente proposta; giudizio illeggibile → scartato', () => {
  const g = R.normalizza({ nodi: [{ id: 'n2', v: 'imprecise', nota: 'add the slope', proposta: 'demand curve' }, { id: 'n3', v: '???' }] }, ECON, BR_E);
  eq(g.note[0].proposta, undefined); eq(g.scartate, 1);
});
t('B9 senza «v» il giudizio viene dalla prima parola della nota (IT ed EN), ed è una riparazione', () => {
  const g = R.normalizza({ nodi: [{ id: 'n2', nota: 'Correct: the law of demand is the inverse relationship.' }, { id: 'n3', nota: 'Impreciso: manca il segno.' }, { id: 'n4', nota: 'Vedi sopra' }] }, ECON, BR_E);
  eq(g.nodi.get('n2'), 'giusto'); eq(g.nodi.get('n3'), 'impreciso'); eq(g.nodi.has('n4'), false); eq(g.riparate, 2); eq(g.scartate, 1);
});
t('B10 citazione reale del banco: «[p. 1]» davanti e due frasi unite da «...» → il pezzo più lungo ritrovato, pagina dal brano', () => {
  const br = [{ p: '1', t: 'Capitolo 4. Il potenziale di membrana è la differenza di potenziale elettrico tra l\'interno e l\'esterno della cellula. A riposo il neurone presenta un potenziale di riposo di circa -70 mV: l\'interno è negativo.' }];
  const cit = '[p. 1] Il potenziale di membrana è... A riposo il neurone presenta un potenziale di riposo di circa -70 mV';
  const g = R.normalizza({ nodi: [{ id: 'n3', v: 'sbagliato', nota: 'Vale circa -70 mV', cit }] }, FISIO, br);
  eq(g.nodi.get('n3'), 'sbagliato'); eq(g.note[0].cit, 'A riposo il neurone presenta un potenziale di riposo di circa -70 mV'); eq(g.note[0].p, '1');
  const h = R.normalizza({ nodi: [{ id: 'n3', v: 'sbagliato', nota: 'x', cit: '[p. 1] A riposo il neurone presenta un potenziale' }] }, FISIO, br);
  eq(h.note[0].cit, 'A riposo il neurone presenta un potenziale', 'citazione breve: solo togliendo il tag');
});

// ---------- C. note accettate: la mappa resta dello studente ----------
t('B11 risposta a oggetto per id (forma vista sul banco EN): giudizi e legami ricostruiti, la proposta del concetto non va sul legame (IT ed EN)', () => {
  const ge = R.normalizza({ n2: { status: 'right', legame: 1 }, n3: { v: 'wrong', legame: 0, nota: 'Supply is not set by demand.', proposta: 'Supply curve', cit: 'The supply curve reflects the marginal cost of firms.' }, zz: { v: 'giusto' }, n9: 'x' }, ECON, BR_E);
  eq(ge.nodi.get('n2'), 'giusto'); eq(ge.nodi.get('n3'), 'sbagliato'); eq(ge.legami.get('n3'), { vero: 0, inverso: false }); eq(ge.legami.get('n2'), { vero: 1, inverso: false });
  eq(ge.nodi.size, 2); eq(ge.riparate, 1);
  const lg = ge.note.find(x => x.tipo === 'legame'); vero(lg && !lg.proposta, 'il legame non eredita la proposta del concetto');
  const gi = R.normalizza({ n6: { v: 'impreciso', legame: '0.5', inverso: 'sì', nota: 'Al contrario.' } }, FISIO, BR_F);
  eq(gi.nodi.get('n6'), 'impreciso'); eq(gi.legami.get('n6'), { vero: .5, inverso: true });
  eq(R.normalizza({ nodi: [{ id: 'n2', v: 'giusto' }], n3: { v: 'sbagliato' } }, ECON, BR_E).nodi.size, 1, 'con gli array la forma a oggetto non si usa');
});
t('B12 citazione parafrasata ma proposta vera → la citazione si rimette dal libro e «sbagliato» resta (IT ed EN); proposta inventata → «da verificare»', () => {
  const ge = R.normalizza({ nodi: [{ id: 'n6', v: 'sbagliato', proposta: 'The supply curve reflects the marginal cost of firms', cit: 'supply is about costs of the producers' }] }, ECON, BR_E);
  eq(ge.nodi.get('n6'), 'sbagliato'); eq(ge.note[0].cit, 'The supply curve reflects the marginal cost of firms'); eq(ge.note[0].p, '121'); eq(ge.riparate, 1);
  const gi = R.normalizza({ nodi: [{ id: 'n4', v: 'sbagliato', nota: 'Non sono i canali del potassio.', proposta: 'La pompa sodio-potassio porta tre ioni sodio fuori e due ioni potassio dentro la cellula', cit: 'la pompa scambia gli ioni' }] }, FISIO, BR_F);
  eq(gi.nodi.get('n4'), 'sbagliato'); eq(gi.note[0].p, '42');
  eq(R.normalizza({ nodi: [{ id: 'n4', v: 'sbagliato', proposta: 'I mitocondri producono ATP con la fosforilazione ossidativa', cit: 'i mitocondri sono la centrale' }] }, FISIO, BR_F).nodi.get('n4'), 'dubbio');
});
t('B13 trasversale bocciato: senza frase del libro conta valido (non smentito) con nota da verificare; con la frase del libro no (IT ed EN)', () => {
  const gi = R.normalizza({ nodi: [], trasversali: [{ da: 'n2', a: 'n5', valido: false, nota: 'Il libro non ne parla' }] }, FISIO, BR_F);
  eq(gi.trasversali.get('n2>n5'), true); vero(/^Non trovo la pagina/.test(gi.note[0].testo) && gi.note[0].tipo === 'trasversale');
  eq(R.voto(FISIO, gi).criteri.trasversali, 1);
  const ge = R.normalizza({ nodi: [], trasversali: [{ da: 'n2', a: 'n5', valido: false, nota: 'Elasticity is a property of demand.', cit: 'Price elasticity of demand measures how quantity demanded responds to price.' }] },
    { ...ECON, legami: [{ da: 'n2', a: 'n5' }] }, BR_E);
  eq(ge.trasversali.get('n2>n5'), false); eq(ge.note[0].p, '118'); vero(!/^Non trovo/.test(ge.note[0].testo));
});
t('C1 Accetta: concetto corretto, legame riscritto, trasversale tolto, concetto mancante aggiunto sotto il padre', () => {
  const m = clona(FISIO);
  R.applica(m, { id: 'r1', nodo: 'n4', tipo: 'sbagliato', testo: '', proposta: 'Canali di perdita del potassio' });
  R.applica(m, { id: 'r2', nodo: 'n3', tipo: 'legame', testo: '', proposta: 'lo mantiene' });
  R.applica(m, { id: 'r3', nodo: 'n2', tipo: 'trasversale', testo: '', a: 'n5' });
  const x = { id: 'r4', nodo: 'n2', tipo: 'manca', testo: '', proposta: 'Ioni sodio', p: '42' }; R.applica(m, x);
  eq(m.nodi.find(n => n.id === 'n4').t, 'Canali di perdita del potassio'); eq(m.nodi.find(n => n.id === 'n3').rel, 'lo mantiene');
  eq(m.legami.length, 0); const nuovo = m.nodi[m.nodi.length - 1]; eq([nuovo.t, nuovo.padre, nuovo.p], ['Ioni sodio', 'n2', 42]); eq(x.stato, 'si');
});
t('C2 le note aperte segnano i rettangoli; accettate o scartate no', () => {
  const m = clona(ECON); m.revisione = { note: [{ nodo: 'n2' }, { nodo: 'n3', stato: 'si' }, { nodo: 'n4', stato: 'no' }] };
  eq([...R.aperte(m)], ['n2']);
});

// ---------- D. prompt e brani ----------
t('D1 il prompt chiede solo giudizi sui pezzi e SOLO i brani; nessun voto all\'AI', () => {
  const [s, u] = R.prompt(FISIO, BR_F);
  vero(/SOLO i BRANI/.test(s.content) && /parola per parola/.test(s.content));
  vero(s.content.includes('{"nodi":[{"id":"n2"') && !u.content.includes('"nodi"') && u.content.endsWith(BR_F[1].t), 'schema nel sistema, i brani in coda (il gateway accorcia la coda del messaggio più lungo)');
  for (const n of FISIO.nodi) vero(u.content.includes(n.id + ' | ' + n.t), n.id);
  vero(u.content.includes("n6 | Depolarizzazione | n5: «Potenziale d'azione inizia con Depolarizzazione»"), 'frase del legame già composta');
  vero(u.content.includes('[p. 42]') && u.content.includes('n2 -> n5')); vero(!/voto|trentesim|score/i.test(s.content + u.content), 'nessun voto chiesto');
});
t('D2 il prompt di un ramo contiene solo quel ramo (più il centro) e non chiede trasversali', () => {
  const [s, x] = R.prompt(FISIO, BR_F, 'n5'), u = x.content;
  vero(u.includes('n6 | Depolarizzazione') && !u.includes('n3 | Pompa') && !/trasversali/i.test(s.content + u));
  vero(/trasversali/.test(R.prompt(FISIO, BR_F)[0].content), 'la mappa intera li chiede');
});
t('D4 il sistema chiude con il carattere di Wind scelto (Amichevole se nessuno), lo schema JSON resta intero; niente «gentili» fisso', () => {
  sb.__imp = {}; const s0 = R.prompt(FISIO, BR_F)[0].content;
  vero(s0.endsWith(sb.carattereWind()) && /punto in cui ci si confonde/.test(s0) && s0.includes('"mancano":[{"padre":"n2"'), 'Amichevole in coda, schema intero');
  sb.__imp = { carattereWind: 'diretto' }; const s1 = R.prompt(ECON, BR_E, 'n2')[0].content;
  vero(s1.endsWith(sb.carattereWind()) && /criterio per decidere/.test(s1) && !/ci si confonde/.test(s1) && /fatti, numeri e citazioni restano/.test(s1), 'Diretto sul ramo inglese');
  vero(!/gentili/.test(s0 + s1), 'il tono non è più fisso'); sb.__imp = {};
});
t('D3 brani BM25: pagine dei concetti della mappa, ognuna col suo numero, in due lingue', () => {
  const pagF = ['Introduzione alla cellula e al nucleo.', 'Il potenziale di riposo dipende dalla pompa sodio-potassio e dai canali del potassio.', 'La digestione nello stomaco.',
    'Il potenziale d\'azione: la depolarizzazione apre i canali del sodio.', 'Il rene filtra il sangue.'].map((testo, i) => ({ n: i + 1, testo: testo + ' '.repeat(10) }));
  const bF = R.brani(sb.IndicePagine.costruisci('Fisio', pagF, L), FISIO, { mappa: null }).map(b => b.p);
  vero(bF.includes('2') && bF.includes('4') && !bF.includes('3') && !bF.includes('5'), bF.join());
  const pagE = ['Preface and acknowledgements.', 'The demand curve and price elasticity of demand.', 'Supply curve and marginal cost of production.', 'Monetary policy and central banks.']
    .map((testo, i) => ({ n: i + 10, testo }));
  const bE = R.brani(sb.IndicePagine.costruisci('Econ', pagE, L), ECON, { mappa: null }).map(b => b.p);
  vero(bE.includes('11') && bE.includes('12') && !bE.includes('13'), bE.join());
});
t('D4 al massimo 6 pagine, ciascuna tagliata attorno al tratto più denso', () => {
  const temi = ['glicolisi', 'ciclo di Krebs', 'fosforilazione ossidativa', 'gluconeogenesi', 'beta ossidazione', 'chetogenesi', 'ureagenesi', 'lipogenesi', 'glicogenolisi', 'pentoso fosfati'];
  const pag = temi.map((x, i) => ({ n: i + 1, testo: Array.from({ length: 80 }, (_, k) => 'Riempitivo ' + (i * 100 + k) + ' senza termini.').join(' ') + ' La ' + x + ' è descritta qui.' }));
  const m = { nodi: [N('n0', 'Metabolismo', null), ...temi.map((x, i) => N('t' + i, x, 'n0'))], legami: [] };
  const b = R.brani(sb.IndicePagine.costruisci('X', pag, L), m, { mappa: null });
  vero(b.length === 6 && b.every(x => x.t.length <= 1700), b.length + ' brani'); vero(b.every(x => / è descritta qui\./.test(x.t)), 'il tratto denso c\'è');
});

// ---------- E. guardie statiche sugli agganci ----------
const ED = leggi('su-richiesta/07-mappeeditor.ts'), CR = leggi('su-richiesta/07-crea.ts');   // 18/12: il modulo «Crea un quiz» è tolto, le mappe stanno in Crea › Quiz
t('E1 editor: ⋯ «Revisione», tenuto premuto «Chiedi alla mascotte» (max 6 voci), segno a margine detto a parole', () => {
  vero(/testo: m\.revisione \? 'Nuova revisione' : 'Revisione della mascotte'/.test(ED)); vero(/t: 'Chiedi alla mascotte'/.test(ED) && !/t: 'Aggiungi ramo'/.test(ED));
  vero(/classList\.toggle\('mp-nota', !rc && nt\.has\(n\.id\)\)/.test(ED) && /con una nota della revisione/.test(ED));
});
t('E2 Crea › Quiz: le mappe dicono se sono revisionate; chunk registrato', () => {
  vero(/' · revisionata ' \+ m\.voto \+ '\/30' : ' · non revisionata'/.test(CR) && /voto: m\.revisione \? m\.revisione\.voto : undefined/.test(CR));
  vero(JSON.parse(fs.readFileSync(path.join(SRC, '..', 'chunks.json'), 'utf8')).chunk['mappe-revisione.js'].moduli.join() === '07-mapperevisione.js');
});

console.log('\nRevisione ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
