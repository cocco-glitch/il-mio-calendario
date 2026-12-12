// test/cantiere.mjs — 12/12/2026, variante L blocco 4 (docs/architettura/quiz-variante-L.md §2): L1–L5 del cantiere, 0 token.
// CantiereQuiz vero (src/su-richiesta/07-cantierequiz.ts) con numera del cervello e FiltroQuiz veri, nella sandbox di test/corpus/banco_cantiere.mjs.
// ⭐ Universalità: frasi scritte per il test, di quattro materie (biologia, economia, fisica, farmacologia) in italiano e in inglese;
// nessun testo di un libro del banco. Ogni regola si prova con almeno due materie e con entrambe le lingue.
// Uso: node test/cantiere.mjs   (codice di uscita 1 se qualcosa fallisce; ultima riga «Cantiere N/N»)
import { sandbox } from './corpus/banco_cantiere.mjs';

let ok = 0, ko = 0;
function t(nome, fn) { try { fn(); ok++; console.log('  ✓ ' + nome); } catch (e) { ko++; console.log('  ✗ ' + nome + ' — ' + (e && e.message)); } }
function vero(c, m) { if (!c) throw new Error(m || 'condizione falsa'); }
const sb = sandbox(), C = sb.CantiereQuiz;
const testo = pagine => pagine.map(([n, s]) => '[[p. ' + n + ']]\n' + s).join('\n\n');

// fonti di prova: due materie per lingua, frasi di definizione, frasi con un termine e frasi con un valore
const BIO = testo([[12, 'La mitosi è il processo con cui una cellula si divide in due cellule figlie identiche. La meiosi è il processo che dimezza il numero dei cromosomi nelle cellule sessuali. '
  + 'Il ribosoma è la struttura cellulare che sintetizza le proteine a partire dall’RNA messaggero. Il mitocondrio è l’organulo che produce la maggior parte dell’energia della cellula. '
  + 'Il cloroplasto è l’organulo che svolge la fotosintesi nelle cellule vegetali. Il nucleo è la regione della cellula che contiene il materiale genetico. '
  + 'Durante la fase S il nucleo della cellula duplica il DNA prima della divisione. In una cellula umana la mitosi dura in genere circa 60 min a temperatura corporea.']]);
const ECO = testo([[47, 'L’inflazione è l’aumento generale e persistente del livello dei prezzi in un sistema economico. La deflazione è la diminuzione generale e persistente del livello dei prezzi. '
  + 'La disoccupazione è la condizione di chi cerca lavoro senza trovarlo nel periodo considerato. Il prodotto interno lordo è il valore dei beni e servizi finali prodotti in un paese. '
  + 'La banca centrale è l’istituzione che controlla la quantità di moneta in circolazione. Il tasso di interesse è il prezzo pagato per l’uso del denaro preso in prestito. '
  + 'Quando i prezzi crescono troppo in fretta, la banca centrale alza il tasso di interesse per frenare l’inflazione.']]);
const PHY = testo([[30, 'Refraction is the bending of light as it passes from one medium into another. Diffraction is the spreading of waves around the edges of an obstacle. '
  + 'Reflection is the return of light from a surface back into the medium it came from. Dispersion is the separation of white light into its component colors by a prism. '
  + 'Polarization is the restriction of the vibrations of a light wave to a single plane. Interference is the combination of two waves that overlap in the same region. '
  + 'In a vacuum light travels at about 300000 km/s, faster than in any other medium. A prism produces dispersion because each color bends by a different amount.']]);
const FAR = testo([[211, 'An antacid is a medication that neutralizes excess acid in the stomach. A laxative is a medication that promotes the emptying of the bowel. '
  + 'An analgesic is a medication that relieves pain without causing loss of consciousness. An antibiotic is a medication that kills bacteria or stops their growth. '
  + 'An antiemetic is a medication that prevents nausea and vomiting after surgery. An anticoagulant is a medication that slows the clotting of the blood. '
  + 'Most adults take one antacid tablet of 500 mg after meals to control heartburn.']]);
const IT = [['biologia', BIO], ['economia', ECO]], EN = [['fisica', PHY], ['farmacologia', FAR]];
// forme inverse al plurale («D si chiamano X», «D are called X»): fisica e biologia in italiano, economia in inglese
const INV_IT = testo([[8, 'I sistemi di riferimento nei quali vale il principio d’inerzia si chiamano inerziali. Gli organismi che producono da sé il proprio nutrimento si chiamano autotrofi. '
  + 'Gli organismi che si nutrono di altri esseri viventi si chiamano eterotrofi. Le cellule che non hanno un nucleo delimitato da una membrana si chiamano procarioti. '
  + 'Gli organismi che decompongono la materia organica morta si chiamano decompositori. Nella catena alimentare gli autotrofi sostengono tutti gli altri livelli trofici.']]);
const INV_EN = testo([[90, 'The goods that people buy more of when income rises are called normal. The goods that people buy less of when income rises are called inferior. '
  + 'The costs that do not change with the quantity produced are called fixed. The costs that change with the quantity produced are called variable. '
  + 'The firms that sell the same product in a market with many sellers are called rivals. During a recession many families switch from normal products to cheaper ones.']]);
const items = Object.fromEntries([...IT, ...EN, ['inv_it', INV_IT], ['inv_en', INV_EN]].map(([k, s]) => { const { frasi, pag } = sb.numera([{ testo: s }]); return [k, { frasi, pag, d: C.genera(frasi, pag) }]; }));

t('L1: una frase che afferma un fatto è candidata (IT e EN, 4 materie)', () => {
  for (const s of ['La mitosi è il processo con cui una cellula si divide in due cellule figlie identiche.', 'La banca centrale è l’istituzione che controlla la quantità di moneta in circolazione.',
    'Refraction is the bending of light as it passes from one medium into another.', 'An antacid is a medication that neutralizes excess acid in the stomach.']) vero(C.candidata(s), s);
});
t('L1: esercizi, formule, anafore, rimandi e pannelli di figura non sono candidati (IT e EN)', () => {
  for (const s of ['Si calcoli il volume del gas quando la pressione è portata a 2 atm a temperatura costante.', 'Calculate the price elasticity of demand when the price rises from 4 to 5 dollars.',
    'Determina la concentrazione della soluzione dopo aver aggiunto 200 mL di acqua distillata.', 'Find the angle of refraction when the light enters the glass at thirty degrees.',
    'Questa reazione libera energia sotto forma di calore e di luce nella cellula.', 'This drug is absorbed quickly and reaches the peak concentration within an hour.',
    'La velocità media è v = d/t e si misura in metri al secondo nel sistema internazionale.', 'Come mostra la figura 3.2, il mercato raggiunge l’equilibrio al prezzo più basso.',
    '(a) (b) A temperatura costante un aumento di pressione riduce il volume occupato dal gas.', 'Panels (a) and (b) show the demand curve before and after the change in income.', 'La cellula.'])
    vero(!C.candidata(s), s);
});
t('L2: definizioni «X è D» e «X is D» con termine e plurale (IT e EN)', () => {
  const a = C.definizione('L’inflazione è l’aumento generale e persistente del livello dei prezzi in un sistema economico.'), b = C.definizione('An antibiotic is a medication that kills bacteria or stops their growth.');
  vero(a && /inflazione/i.test(a.x) && /aumento generale/.test(a.d), JSON.stringify(a)); vero(b && /antibiotic/i.test(b.x) && /medication that kills/.test(b.d), JSON.stringify(b));
  vero(!C.definizione('Questo è un passaggio importante per capire il resto del capitolo sulla cellula.'), 'un pronome non è un termine');
});
t('L3: ogni materia dà domande dei tipi T1/T2/T3 e un T4 dal valore (IT e EN)', () => {
  for (const k of ['biologia', 'economia', 'fisica', 'farmacologia']) vero(items[k].d.length >= 4, k + ': ' + items[k].d.length + ' domande');
  for (const k of ['biologia', 'fisica', 'farmacologia']) vero(items[k].d.some(d => d.tipo === 'T4'), k + ': manca il T4');
  vero([...IT, ...EN].some(([k]) => items[k].d.some(d => d.tipo === 'T1')) && [...IT, ...EN].some(([k]) => items[k].d.some(d => d.tipo === 'T2')), 'mancano T1 o T2');
});
t('L3: «Come si chiama…?» con la definizione in minuscolo, anche dopo un articolo di una lettera («I sistemi…»)', () => {
  const T1 = [...IT, ['inv_it']].flatMap(([k]) => items[k].d).filter(d => d.tipo === 'T1' && /^Come si chiam/.test(d.q));
  vero(T1.length >= 5, 'T1: ' + T1.length); for (const d of T1) vero(/^Come si chiam(?:a|ano) [a-zà-ÿ]/.test(d.q), d.q);
  vero(T1.some(d => /^Come si chiamano i sistemi/.test(d.q)), 'manca la domanda sui sistemi');
});
t('L4: 4 distrattori diversi dalla corretta, dello stesso tipo, assenti dalla domanda (IT e EN)', () => {
  for (const [k] of [...IT, ...EN]) for (const d of items[k].d.filter(d => d.t === 'mcq')) {
    vero(d.o.length === 5 && new Set(d.o.map(x => x.toLowerCase())).size === 5, k + ': opzioni ' + JSON.stringify(d.o));
    for (const x of d.o.slice(1)) vero(!d.q.toLowerCase().includes(x.toLowerCase()), k + ': «' + x + '» è nella domanda');
  }
  vero(C.distrattori('mitosi', ['meiosi', 'ribosoma', 'another', 'stessa', 'nucleo', 'cloroplasto'], 'Completa: «……»').every(x => !/^(?:another|stessa)$/.test(x)), 'parola funzione tra i distrattori');
});
t('L4: nel completamento a scelta multipla le opzioni hanno la stessa maiuscola della chiave nella frase (IT e EN)', () => {
  const C1 = ['inv_it', 'inv_en'].map(k => items[k].d.filter(d => d.t === 'mcq' && /^Completa: «.+\S ……/.test(d.q)));
  vero(C1.every(x => x.length >= 1), 'completamenti a scelta multipla: ' + C1.map(x => x.length));
  for (const d of C1.flat()) vero(d.o.every(x => /^[a-zà-ÿ0-9]/.test(x)), JSON.stringify(d.o));
});
t('T4: il valore con l’unità e 4 errori tipici, nessuno contenuto in un altro; niente anni, figure, intervalli', () => {
  const a = C.numerici('In a vacuum light travels at about 300000 km/s, faster than in any other medium.'), b = C.numerici('In una cellula umana la mitosi dura in genere circa 60 min a temperatura corporea.');
  for (const r of [a, b]) { vero(r && r.o.length === 5 && new Set(r.o).size === 5, JSON.stringify(r)); for (const x of r.o) vero(r.o.every(y => y === x || !y.includes(x)), x); }
  vero(b.o[0] === '60 min', b.o[0]);
  for (const s of ['Nel 1929 la crisi colpì le borse di tutto il mondo per diversi anni.', 'As shown in Figure 4 the curve shifts to the right after the change.', 'The dose ranges from 10–20 mg in adults with normal kidney function.'])
    vero(!C.numerici(s), s);
});
t('L5: passaggi con la frase citata e la pagina; nessun «perché» dei distrattori (F); cit con la pagina', () => {
  for (const [k] of [...IT, ...EN]) for (const d of items[k].d) {
    vero(Array.isArray(d.ew) && d.ew.length === 0, k + ': ew non vuoto'); vero(d.cit[0] && d.cit[0].t && /p\. \d+/.test(d.cit[0].f || ''), k + ': cit senza pagina');
    vero(d.e.length >= 3 && /\(p\. \d+\)/.test(d.e[1]), k + ': passaggi ' + JSON.stringify(d.e));
  }
});
t('Filtro locale: le domande italiane passano tutte (scarto minimo); le inglesi hanno solo il problema della lingua', () => {
  for (const [k, s] of IT) { const altre = []; for (const d of items[k].d) { const p = sb.FiltroQuiz.controlla(JSON.parse(JSON.stringify(d)), s, altre); vero(!p.length, k + ': ' + d.q + ' → ' + p.join(' | ')); altre.push(d.q); } }
  for (const [k, s] of EN) { const altre = []; for (const d of items[k].d) { const p = sb.FiltroQuiz.controlla(JSON.parse(JSON.stringify(d)), s, altre).filter(x => !/^parole inglesi/.test(x)); vero(!p.length, k + ': ' + d.q + ' → ' + p.join(' | ')); altre.push(d.q); } }
});
t('Deterministico: stesso testo, stesse domande', () => { const { frasi, pag } = items.economia; vero(JSON.stringify(C.genera(frasi, pag)) === JSON.stringify(items.economia.d)); });

const FUNZIONE = /^(?:della|delle|perché|quando|because|although|however|therefore)$/i;
// allineamento del blocco 4 (1): i completamenti senza AI di Crea quiz (testo incollato, appunti) passano dal cantiere: Neuro.cloze non ha più un'euristica sua
t('daTesto: appunto senza pagine (IT, grassetto) → domanda sul termine, nessun rimando a pagine', () => {
  const d = C.daTesto('Il **mitocondrio** è la centrale energetica della cellula eucariotica.\nCorto.', 12);
  vero(d.length === 1 && (d[0].a || d[0].o)[0].toLowerCase() === 'mitocondrio', JSON.stringify(d.map(x => [x.q, x.a || x.o])));
  vero(d.every(x => !/\(pp?\. /.test(x.e.join(' '))), 'rimando a una pagina che non esiste');
});
t('daTesto: testo incollato senza definizioni né grassetto (EN e IT) → completamento sulla parola lunga più rara', () => {
  const en = C.daTesto('Inflation reduces the purchasing power of savings held in cash.\nCentral banks usually respond to persistent inflation by raising interest rates.', 12);
  const it = C.daTesto('La fotosintesi avviene nei cloroplasti delle cellule vegetali.\nDurante la notte la pianta consuma ossigeno con la respirazione cellulare.', 12);
  for (const [x, l] of [[en, 'EN'], [it, 'IT']]) { vero(x.length >= 2, l + ': ' + x.length); for (const d of x) vero(d.t === 'fill' && d.q.includes('……') && !FUNZIONE.test(d.a[0]), l + ': ' + d.q + ' → ' + d.a); }
});
t('daTesto: rispetta il massimo e salta titoli, elenchi corti e righe senza frase', () => {
  const t = Array.from({ length: 20 }, (_, i) => 'La proteina numero ' + (i + 1) + ' regola il metabolismo cellulare attraverso fosforilazioni successive.').join('\n');
  vero(C.daTesto(t, 5).length <= 5, 'massimo superato');
  vero(C.daTesto('# Capitolo 3\n- ATP\nFigura 2.1 Schema della cellula', 12).length === 0, 'titoli e didascalie diventati domande');
});
// allineamento del blocco 4 (2): le flashcard locali degli appunti (prima Locale.carteDaTesto, solo italiano) usano le definizioni del cantiere
t('carte: glossario, definizioni brevi e formule in italiano (fisica, biologia); niente carta da «si chiama così»', () => {
  const c = C.carte("**Fulcro**: punto fisso della leva\nL'entalpia è una funzione di stato che misura il calore a pressione costante.\nMomento: forza per braccio\nF = m * a\nIl ribosoma si chiama così per l'RNA ribosomiale.\nLa mitosi è la divisione cellulare");
  const q = c.map(x => x.q);
  vero(c.length === 5, JSON.stringify(c));
  vero(q.includes('Che cos’è Fulcro?') && q.includes('Che cos’è l\'entalpia?') && q.includes('Formula di F?') && q.includes('Che cos’è la mitosi?'), JSON.stringify(q));
  vero(!q.some(x => /così/.test(x)), 'carta senza senso da «si chiama così»');
});
t('carte: definizioni in inglese (economia, biologia), sigle e forma inversa', () => {
  const c = C.carte('- Opportunity cost is the value of the next best alternative given up.\n- GDP is the market value of final goods produced in a country.\n- The organisms that make their own food are called autotrophs.\n- Osmosis is the diffusion of water across a membrane');
  const m = Object.fromEntries(c.map(x => [x.q, x.r]));
  vero(c.length === 4, JSON.stringify(c));
  vero(m['Che cos’è opportunity cost?'] === 'the value of the next best alternative given up' && /^the market value/.test(m['Che cos’è GDP?'] || '') && m['Come si chiamano the organisms that make their own food?'] === 'autotrophs', JSON.stringify(m));
});
// blocco 5 (variante L): scrivi() del cervello vero prende le domande dal cantiere; in Crea quiz (fino a 3 giri sullo stesso Cervello) un giro nuovo
// non ripropone quelle già provate, che i revisori pagherebbero due volte; finite le domande del cantiere scrive l'AI (qui la rete è vietata: errore)
{
  const L = sandbox({ 'imc-quiz-variante': 'L' }), c = { o: { argomento: 'cellula', materia: 'Biologia', cosa: '', extra: '' }, fonti: [{ nome: 'Libro', id: 'b', testo: BIO }],
    testoFonti: BIO, banca: [], gia: [], buone: [], modelli: new Set(), misure: [], applicazioni: [], specifica: '', imparaApplicazioni: false };
  const giri = []; let ultimo = '';
  for (let k = 0; k < 12 && !ultimo; k++) try { giri.push((await L.scrivi(c, 2, 0, '', () => {})).map(d => d.q)); } catch (e) { ultimo = String(e.message || e); }
  t('scrivi con la variante L: giri da 2 domande del cantiere tutte diverse, poi l\'AI (Crea quiz rifà fino a 3 giri)', () => {
    vero(giri.length >= 3 && giri.every(g => g.length === 2) && new Set(giri.flat()).size === 2 * giri.length, JSON.stringify(giri));
    vero(/rete vietata/.test(ultimo), 'finito il cantiere doveva scrivere l\'AI: ' + ultimo);
  });
}
// 12/12 (utente): nella coda (quota di sole multiple, quotaT3 0.3) i completamenti del cantiere entrano fino al 30% della quota, dopo le multiple;
// Crea quiz con «solo multiple» (senza quotaT3) non li prende. Il cantiere finto dà prima 5 completamenti e poi 7 multiple, di quattro materie e due lingue
{
  const cervello = (L, testo, q) => ({ o: { argomento: 'x', materia: 'x', cosa: '', extra: '' }, fonti: [{ nome: 'Libro', id: 'b', testo }], testoFonti: testo,
    banca: [], gia: [], buone: [], modelli: new Set(), misure: [], applicazioni: [], specifica: '', imparaApplicazioni: false, ...(q ? { quotaT3: q } : {}) });
  const temi = ['la mitosi', 'l’inflazione', 'refraction', 'an antacid', 'la meiosi', 'deflation', 'diffraction'];
  const finto = () => temi.slice(0, 5).map((x, i) => ({ t: 'fill', q: 'Completa: «… ' + x + ' ' + i + '»', a: [x], e: [], ew: [], tipo: 'T3', n: i }))
    .concat(temi.map((x, i) => ({ t: 'mcq', q: 'Che cos’è ' + x + '?', o: ['a', 'b', 'c', 'd', 'e'], e: [], ew: [], tipo: 'T2', n: 10 + i })));
  const conta = r => [r.filter(d => d.t === 'mcq').length, r.filter(d => d.t === 'fill').length];
  const L = sandbox({ 'imc-quiz-variante': 'L' }); L.CantiereQuiz.genera = finto;
  const prova = async (q, n) => { try { return conta(await L.scrivi(cervello(L, BIO, q), n, 0, '', () => {})).join('+'); } catch (e) { return String(e.message || e); } };
  const coda = (await prova(0.3, 10)).split('+').map(Number), prima = await prova(0.3, 7);
  // tetto: 2 multiple e 5 completamenti, quota 10 → entrano 2 + 3 (30%) e l'AI riceve le 5 multiple mancanti («Scrivo le multiple 1–5…»)
  const L3 = sandbox({ 'imc-quiz-variante': 'L' }), passi = []; L3.CantiereQuiz.genera = () => finto().filter(d => d.t === 'fill' || d.n < 12);
  try { await L3.scrivi(cervello(L3, BIO, 0.3), 10, 0, '', x => passi.push(x)); } catch { /* l'AI: rete vietata */ }
  const tetto = passi.find(x => /^Scrivo le multiple/.test(x)) || passi.join(' | ');
  let crea = ''; try { await L.scrivi(cervello(L, BIO), 10, 0, '', () => {}); } catch (e) { crea = String(e.message || e); }
  const L2 = sandbox({ 'imc-quiz-variante': 'L' });
  let eco; try { eco = conta(await L2.scrivi(cervello(L2, ECO, 0.3), 7, 0, '', () => {})); } catch (e) { eco = [String(e.message || e)]; }
  t('coda: completamenti del cantiere fino al 30% della quota di sole multiple, dopo le multiple; Crea quiz «solo multiple» non li prende', () => {
    vero(coda.join('+') === '7+3', 'quota 10 → 7 multiple + 3 completamenti, ottenute ' + coda.join('+'));
    vero(/1–5…/.test(tetto), 'tetto del 30%: 2 multiple + 3 completamenti, all\'AI le 5 mancanti; avanzamento: ' + tetto);
    vero(prima === '7+0', 'quota 7 con 7 multiple: prima le multiple, nessun completamento; ottenute ' + prima);
    vero(/rete vietata/.test(crea), 'senza quotaT3 i completamenti non entrano e le 3 mancanti le scrive l\'AI: ' + crea);
    vero(eco.join('+') === '6+1', 'economia vera, quota 7 → 6 multiple + 1 completamento (tetto 2), ottenute ' + eco.join('+'));
  });
}
// 12/12 (passo 2 del collaudo): nella coda il blocco riceve solo una finestra di pagine dell'unità, e lì le definizioni sono troppo poche per i
// distrattori. Con c.unita il cantiere lavora sull'unità intera: prima le domande citate nella finestra, poi le altre, e le pagine citate fuori
// finestra si aggiungono alle fonti dei revisori. Biologia in italiano e fisica in inglese, unità di 3 pagine, finestra = quella di mezzo (p. 11).
{
  const frasi = s => s.replace(/^\[\[p\. \d+\]\]\n/, '').match(/[^.]+\./g).map(x => x.trim());
  const pagine = s => { const f = frasi(s); return [f.slice(0, 2), f.slice(2, 4), f.slice(4)].map((r, k) => ({ nome: 'Libro', id: 'b', pagine: String(10 + k), testo: '[[Libro, p. ' + (10 + k) + ']]\n' + r.join(' ') })); };
  const cervello = (u, unita, q) => ({ o: { argomento: 'x', materia: 'x', cosa: '', extra: '' }, fonti: [u[1]], testoFonti: u[1].testo, ...(unita ? { unita: u } : {}),
    banca: [], gia: [], buone: [], modelli: new Set(), misure: [], applicazioni: [], specifica: '', imparaApplicazioni: false, ...(q ? { quotaT3: q } : {}) });
  const esiti = {};
  for (const [k, s] of [['biologia', BIO], ['fisica', PHY]]) {
    const u = pagine(s), L = sandbox({ 'imc-quiz-variante': 'L' }), c = cervello(u, true);
    let r, err = ''; try { r = await L.scrivi(c, 4, 0, '', () => {}); } catch (e) { err = String(e.message || e); }
    const L2 = sandbox({ 'imc-quiz-variante': 'L' }), c2 = cervello(u, false, 0.3);
    let r2 = '', err2 = ''; try { r2 = (await L2.scrivi(c2, 4, 0, '', () => {})).length; } catch (e) { err2 = String(e.message || e); }
    // una domanda la cui citazione non sta né nella finestra né nell'unità si salta (non arriverebbe ai revisori con la sua fonte)
    const L3 = sandbox({ 'imc-quiz-variante': 'L' }), vere = L3.CantiereQuiz.genera;
    L3.CantiereQuiz.genera = (fr, pg) => [{ t: 'mcq', q: 'Domanda fuori fonte?', o: ['a', 'b', 'c', 'd', 'e'], a: 0, e: [], ew: [], cit: [{ p: 99, t: 'Una frase che non è in nessuna pagina.' }], tipo: 'T2', n: 0 }].concat(vere(fr, pg));
    let r3; try { r3 = (await L3.scrivi(cervello(u, true), 4, 0, '', () => {})).map(d => d.q); } catch (e) { r3 = [String(e.message || e)]; }
    esiti[k] = { r, err, c, u, r2, err2, r3 };
  }
  t('variante L con c.unita: il cantiere usa l\'unità intera, prima la finestra, e le pagine citate fuori finestra passano ai revisori (IT + EN)', () => {
    for (const [k, { r, err, c, u }] of Object.entries(esiti)) {
      vero(r && r.length === 4 && r.every(d => d.t === 'mcq' && d._prov === 'cantiere'), k + ': 4 multiple dal cantiere attese, ottenute ' + (err || JSON.stringify(r && r.map(d => d.t))));
      const dove = r.map(d => u.findIndex(p => p.testo.includes(d.cit[0].t)));
      vero(dove.join() === '1,1,0,0', k + ': prima le 2 della finestra (p. 11), poi 2 della p. 10; indici di pagina ottenuti ' + dove.join());
      vero(c.fonti.map(f => f.pagine).join() === '11,10', k + ': fonti dei revisori = finestra + p. 10 (non la 12), ottenute ' + c.fonti.map(f => f.pagine).join());
      vero(r.every(d => c.testoFonti.includes(d.cit[0].t)), k + ': ogni citazione deve stare nel testo dato ai revisori');
      vero(JSON.stringify(c.provate) === JSON.stringify(r.map(d => d.q)), k + ': le domande date dal cantiere restano in c.provate (la coda le salva nel checkpoint e non le ripropone)');
    }
  });
  t('senza c.unita il cantiere vede solo la finestra (come prima); una domanda con citazione introvabile si salta (IT + EN)', () => {
    for (const [k, { r2, err2, r3 }] of Object.entries(esiti)) {
      vero(/rete vietata/.test(err2), k + ': nella sola finestra (2 frasi) niente multiple, le 4 le scrive l\'AI; ottenuto ' + (err2 || r2));
      vero(r3.length === 4 && !r3.includes('Domanda fuori fonte?'), k + ': ' + JSON.stringify(r3));
    }
  });
}
// 12/12 (passo 2 del collaudo): le risposte dei completamenti contano per le parole inglesi. Una domanda tradotta con la risposta rimasta in inglese
// era pronta solo a metà; ora il filtro la segnala e L7 la ripara nella stessa chiamata (campi_nuovi con «risposte»). Fisica e farmacologia in inglese;
// biologia ed economia in italiano non si segnalano.
t('filtro: risposte inglesi dei completamenti segnalate (fisica, farmacologia), risposte italiane no (biologia, economia, e le stesse tradotte)', () => {
  const fill = (q, a, f) => ({ t: 'fill', lv: 'Completamento', q, a, show: a[0], e: ['x (p. 1)'], ew: [], cit: [{ p: 1, t: f.replace(/^\[\[[^\]]+\]\]\n/, '').split('. ')[0] + '.' }] });
  const inglese = d => sb.FiltroQuiz.controlla(d, d._f, []).some(x => /^parole inglesi/.test(x));
  const casi = [[PHY, 'Completa: «La …… è la deviazione della luce quando passa da un mezzo a un altro.»', 'refraction', 'rifrazione'],
    [PHY, 'Completa: «La rifrazione è …… quando passa da un mezzo a un altro.»', 'the bending of light', 'la deviazione della luce'],
    [FAR, 'Completa: «Un antiacido è un …… che neutralizza l’acido in eccesso nello stomaco.»', 'medication', 'farmaco'],
    [FAR, 'Completa: «Un lassativo è un farmaco che favorisce ……»', 'the emptying of the bowel', 'lo svuotamento dell’intestino'],
    [BIO, 'Completa: «Il …… è l’organulo che produce la maggior parte dell’energia della cellula.»', null, 'mitocondrio'],
    [ECO, 'Completa: «L’…… è l’aumento generale e persistente del livello dei prezzi.»', null, 'inflazione']];
  for (const [f, q, en, it] of casi) {
    if (en) vero(inglese({ ...fill(q, [en], f), _f: f }), 'risposta «' + en + '» non segnalata');
    vero(!inglese({ ...fill(q, [it], f), _f: f }), 'risposta «' + it + '» segnalata per errore');
  }
});
// 12/12 (passo 2b del collaudo): nel testo estratto dai PDF il «×10^n», gli apici e i pedici si perdono e «2,000» o «1.500» possono essere migliaia
// o decimali. Nel giro vero le 3 domande numeriche nate così («8 m/s», «2 term», «2 lm») erano sbagliate e passavano i revisori: niente domanda.
// Fisica e chimica in inglese e in italiano, economia e farmacologia; le frasi con un valore leggibile restano domande.
t('valori numerici: niente domanda da esponenti persi, apici dell\'unità e migliaia ambigue; restano i valori leggibili (IT + EN)', () => {
  const rotte = ['The speed of light in a vacuum is 3.00 10 8 m/s.', 'La costante di Planck vale circa 6,63 10 34 J s.', 'The luminous flux of a bulb might be 2,000 lm.',
    'Il silos della cooperativa contiene 1.500 kg di grano.', 'The illuminance drops because the r 2 term in the denominator is larger.',
    'La superficie dell’aula misura 60 m 2 circa.', 'The acceleration due to gravity is 9.80 m/s 2 near the surface.', 'The central bank holds 12,500 t of gold.'];
  const buone = [['La pressione atmosferica standard è pari a 1 atm.', '1 atm'], ['La solubilità del sale da cucina è 36,2 g ogni 100 g di acqua.', '36,2 g'],
    ['The usual adult dose is 500 mg twice daily.', '500 mg'], ['Taxes offset about 10% of any initial movement in output.', '10%'], ['Il corpo si trova a 2 m dal suolo.', '2 m'],
    ['A sample of 0.125 mol of gas is heated.', '0.125 mol'], ['Il campione di farmaco ha una massa di 0,520 kg.', '0,52 kg'], ['Docusate sodium: 1–3 100 mg softgels daily.', '100 mg'],
    ['Aluminum hydroxide: 10 mL 5–6 times daily.', '10 mL']];
  for (const s of rotte) { const r = C.numerici(s); vero(!r, s + ' → ' + JSON.stringify(r && r.o)); }
  for (const [s, v] of buone) { const r = C.numerici(s); vero(r && r.o[0] === v && r.o.length === 5, s + ' → ' + JSON.stringify(r && r.o)); }
});
// 12/12 (passo 2c del collaudo): il revisore delle correzioni vero traduce i completamenti ma spesso non manda «risposte» (la scrive nella riga
// «In sintesi» dei passaggi o sotto «opzioni») o toglie «……» lasciando la risposta nella domanda. Si ripara a 0 token; senza risposta tradotta da
// nessuna parte la domanda resta scartata. Fisica e farmacologia in inglese (le fonti in italiano non hanno «parole inglesi» da correggere).
{
  const sbL = sandbox({ 'imc-quiz-perche': 'richiesta', 'imc-quiz-variante': 'L' });
  const PHY4 = '[[Libro, p. 30]]\nRefraction is the bending of light as it passes from one medium into another. Diffraction is the spreading of waves around the edges of an obstacle. Reflection is the return of light from a surface back into the medium it came from. Dispersion is the separation of white light into its component colors by a prism.';
  const FAR2 = '[[Libro, p. 211]]\nAn antacid is a medication that neutralizes excess acid in the stomach. A laxative is a medication that promotes the emptying of the bowel. An analgesic is a medication that relieves pain without loss of consciousness.';
  const sintesi = x => ['Cosa chiede: la parola che completa la frase.', 'Il concetto: ' + x + ' (p. 30)', 'Passaggio 1: confronta la frase con la fonte.', 'In sintesi: la risposta è «' + x + '».'];
  const casi = { Refraction: { domanda: 'Completa: «La …… è la deviazione della luce quando passa da un mezzo a un altro.»', passaggi: sintesi('rifrazione') },
    Diffraction: { domanda: 'Completa: «La …… è l’allargarsi delle onde attorno ai bordi di un ostacolo.»', opzioni: ['diffrazione'] },
    Reflection: { domanda: 'Completa: «La riflessione è il ritorno della luce da una superficie nel mezzo da cui proviene.»', risposte: ['riflessione'] },
    Dispersion: { domanda: 'Completa: «La …… è la separazione della luce bianca nei suoi colori grazie a un prisma.»' },
    antacid: { domanda: 'Completa: «Un …… è un farmaco che neutralizza l’acido in eccesso nello stomaco.»', passaggi: sintesi('antiacido') },
    laxative: { domanda: 'Completa: «Un lassativo è un farmaco che favorisce lo svuotamento dell’intestino.»', risposte: ['lassativo'] } };
  const esito = {};
  for (const t of [PHY4, FAR2]) {
    const { frasi, pag } = sbL.numera([{ testo: t }]), ds = sbL.CantiereQuiz.genera(frasi, pag).filter(d => d.t === 'fill').map(({ tipo, n, ...d }) => ({ ...d, _correggi: sbL.FiltroQuiz.controlla(JSON.parse(JSON.stringify(d)), t, []) }));
    sbL.IA.chiedi = async (m) => {
      if (/revisore delle correzioni/.test(m[0].content)) return { prov: 'finto', modello: 'finto', j: { correzioni: ds.map((d, i) => ({ i, corretta_ok: true, distrattori_errati: [], passaggi_ok: true, problema: '', campi_nuovi: casi[d.a[0]] || {} })) } };
      const qs = [...m[1].content.slice(m[1].content.indexOf('DOMANDE:')).matchAll(/^(\d+)\) (?:\[completamento\] )?(.*)$/gm)];
      return { prov: 'finto', modello: 'finto', j: { esiti: qs.map(([, i]) => ({ i: +i, risposta: ds[+i].a[0], ambigua: false, errori_contenuto: '', errori_italiano: '', applicazione_verificata: true })) } };
    };
    const chiavi = ds.map(d => d.a[0]), r = await sbL.revisiona(ds, [{ nome: 'Libro', id: 'b', pagine: '', testo: t }], '', '', []);
    ds.forEach((d, i) => { esito[chiavi[i]] = { problemi: r.esiti.get(i), q: d.q, a: d.a }; });
  }
  t('L7 sui completamenti inglesi: risposta presa dai passaggi o da «opzioni», «……» rimesso; senza risposta tradotta resta scartata (fisica, farmacologia)', () => {
    const atteso = { Refraction: 'rifrazione', Diffraction: 'diffrazione', Reflection: 'riflessione', antacid: 'antiacido', laxative: 'lassativo' };
    for (const [k, a] of Object.entries(atteso)) {
      const e = esito[k]; vero(e && e.problemi && !e.problemi.length && e.a[0] === a && e.q.includes('……') && !e.q.toLowerCase().includes(a), k + ': ' + JSON.stringify(e));
    }
    vero(esito.Dispersion && esito.Dispersion.problemi.length && esito.Dispersion.a[0] === 'Dispersion', 'senza risposta tradotta: ' + JSON.stringify(esito.Dispersion));
  });
}
console.log('Cantiere ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
