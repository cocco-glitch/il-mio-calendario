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
// 12/12: «nei quali vale il principio d’inerzia … inerziali» rivelava la risposta (radice nella domanda: i giudici ciechi la bocciano); 5 organismi definiti = una
// categoria, così i distrattori del completamento a scelta multipla sono tutti organismi
const INV_IT = testo([[8, 'I sistemi di riferimento nei quali un corpo senza forze resta fermo o si muove di moto uniforme si chiamano inerziali. Gli organismi che producono da sé il proprio nutrimento si chiamano autotrofi. '
  + 'Gli organismi che si nutrono di altri esseri viventi si chiamano eterotrofi. Le cellule che non hanno un nucleo delimitato da una membrana si chiamano procarioti. '
  + 'Gli organismi che decompongono la materia organica morta si chiamano decompositori. Gli organismi che mangiano soltanto vegetali si chiamano erbivori. '
  + 'Gli organismi che vivono a spese di un ospite senza ucciderlo si chiamano parassiti. Nella catena alimentare gli autotrofi sostengono tutti gli altri livelli trofici.']]);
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
// Scout B1 19/12: le pagine del libro arrivano a Crea quiz come «[p. N] testo» (quizpiano, appunti dalla Biblioteca). Il punto di «p.» spezzava
// la frase: le domande cominciavano con «1]» e la citazione perdeva la pagina. Regola sulla struttura di un libro qualsiasi (numero arabo o romano).
t('daTesto: marcatori «[p. N]» (biologia ed economia IT, fisica e farmacologia EN) → mai nella domanda; la pagina va in citazione e spiegazione', () => {
  const it = ['[p. 4] La mitosi è il processo con cui una cellula si divide in due cellule figlie identiche. Il ribosoma è la struttura cellulare che sintetizza le proteine a partire dall’RNA messaggero.',
    '[p. 5] Il mitocondrio è l’organulo che produce la maggior parte dell’energia della cellula.', 'Durante la fase S il nucleo della cellula duplica il DNA prima della divisione.',
    '[p. 47] La banca centrale è l’istituzione che controlla la quantità di moneta in circolazione.'].join('\n');
  const en = ['[p. 12] Refraction is the bending of light as it passes from one medium into another. Polarization is the restriction of the vibrations of a light wave to a single plane.',
    '[p. xii] An anticoagulant is a medication that slows the clotting of the blood in the veins.', 'An analgesic is a medication that relieves pain without causing loss of consciousness.'].join('\n');
  const pag = { mitosi: 'p. 4', ribosoma: 'p. 4', mitocondrio: 'p. 5', 'fase S': 'p. 5', banca: 'p. 47', Refraction: 'p. 12', Polarization: 'p. 12', anticoagulant: 'p. xii', analgesic: 'p. xii' };
  for (const [l, t] of [['IT', it], ['EN', en]]) {
    const d = C.daTesto(t, 12);
    vero(d.length >= 3, l + ': domande ' + d.length);
    for (const x of d) {
      vero(!/\[p\.|«\s*[\dxivlc]+\]|^[\dxivlc]+\]/i.test(x.q), l + ': marcatore nella domanda: ' + x.q);
      const f = (x.cit || [])[0] || {}, k = Object.keys(pag).find(w => (f.t || '').includes(w));
      vero(k && f.f === pag[k], l + ': pagina sbagliata: ' + JSON.stringify(f));
      vero(x.e.join(' ').includes('(' + pag[k] + ')'), l + ': la spiegazione non dice la pagina: ' + x.e[1]);
    }
  }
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
// 12/12 (passo 3, giudici ciechi: 37 domande del cantiere bocciate su 50). Frasi scritte per il test, di più materie, in italiano e in inglese.
// (1) frasi che non stanno in piedi da sole o righe di tabella: non sono candidate; (2) controllo: «quindi», «thus» e due nomi propri restano
const SENZA_CONTESTO = [
  'In questi casi la banca centrale riduce il tasso di interesse di riferimento per sostenere i consumi.',   // economia IT: «in questi casi»
  'Il tempo necessario perché ciò accada si chiama periodo di incubazione della malattia infettiva.',      // biologia IT: «ciò»
  'La cellula, infatti, aumenta il proprio volume prima di dividersi in due cellule figlie.',               // biologia IT: «infatti»
  'Vedremo che il mercato raggiunge l’equilibrio quando la domanda è uguale all’offerta.',                  // economia IT: voce dell'autore (futuro)
  'Abbiamo visto che la luce cambia direzione quando passa dall’aria all’acqua di una vasca.',              // fisica IT: voce dell'autore (-iamo)
  'We will show that the market reaches equilibrium when supply equals demand in the long run.',          // economics EN: «we»
  'The image formed by the thin lens in (b) is virtual and appears upright to the observer.',             // physics EN: parte di figura
  'The enzyme, however, loses its activity when the temperature rises above the optimum value.',          // biology EN: «however»
  'Patients taking this drug should avoid alcohol during the whole period of the treatment.',             // pharmacology EN: «this»
  'Per la tosse secca negli adulti: 15 mg per via orale tre volte al giorno dopo i pasti.',               // farmacologia IT: riga «Per X: dose»
  'For mild pain in adults: 500 mg orally every six hours as needed with a full glass of water.',         // pharmacology EN: riga «For X: dose»
  '1–2 (250 mg) tablets orally twice daily with food for the whole duration of the therapy.',             // pharmacology EN: dose senza farmaco
  'Ibuprofen (Advil, Motrin) 2 tablets orally every six hours with food for adults over twelve.',         // pharmacology EN: «(nomi) 2 compresse»
  'Dosage Forms Tablets Oral Route Adults should take the medicine with water every morning.'];          // intestazioni incollate (3 maiuscole)
const CON_CONTESTO = ['La denaturazione, quindi, modifica la forma della proteina senza cambiarne la sequenza.',
  'The spacecraft used for long trips are very heavy and thus very slow compared with light.', 'Light from the Sun takes about eight minutes to reach the Earth on a clear day.',
  'Il prezzo di equilibrio si forma quando la quantità domandata è uguale a quella offerta sul mercato.'];
t('L1 (12/12): niente frasi con rimandi («ciò», «in questi casi», «infatti», «however», «this»), voce dell’autore, parte di figura, righe di tabella (IT e EN, 5 materie)', () => {
  for (const f of SENZA_CONTESTO) vero(!C.candidata(f), 'candidata: ' + f);
  for (const f of CON_CONTESTO) vero(C.candidata(f), 'esclusa per errore: ' + f);
});
t('T4 (12/12): niente valore dopo un comparativo o in un intervallo, niente doppia unità; distrattori senza ×10 e ÷10 (IT e EN)', () => {
  for (const f of ['La pressione del gas nella bombola resta superiore a 2 atm durante tutta la prova.', 'La dose del farmaco non deve superare un massimo di 3 g secondo le indicazioni del medico.',
    'The patient should not take more than 4 g of the drug in a single day.', 'Each coated tablet contains 10 gr/648 mg of the active substance.', 'The water temperature rises between 20 °C and 40 °C during the test.'])
    vero(!C.numerici(f), 'valore ambiguo: ' + f + ' → ' + JSON.stringify(C.numerici(f)));
  for (const f of ['In una cellula umana la mitosi dura in genere circa 60 min a temperatura corporea.', 'Most adults take one antacid tablet of 500 mg after meals to control heartburn.']) {
    const r = C.numerici(f), x = parseFloat(r.o[0]); vero(r && r.o.slice(1).every(y => ![x * 10, x / 10].includes(parseFloat(y))), JSON.stringify(r)); }
});
// (3) definizioni: con una categoria nell'unità (5 organi, 5 analgesici) i distrattori sono della categoria; un sintomo e un plurale restano fuori
const ORGANI = testo([[3, 'Il cuore è un organo che pompa il sangue nelle arterie di tutto il corpo. Il fegato è un organo che produce la bile e immagazzina il glicogeno. '
  + 'Il rene è un organo che elimina le scorie formando l’urina. Il polmone è un organo che scambia ossigeno e anidride carbonica con l’aria. '
  + 'Lo stomaco è un organo che digerisce il cibo grazie all’acido e agli enzimi. La febbre è un sintomo che consiste nell’aumento della temperatura corporea. '
  + 'Gli ormoni sono sostanze che regolano a distanza l’attività degli organi.']]);
const ANALGESICI = testo([[5, 'Ibuprofen is an analgesic that reduces pain and swelling by blocking prostaglandins. Paracetamol is an analgesic that lowers fever and relieves mild headaches. '
  + 'Morphine is an analgesic that acts on opioid receptors to relieve severe pain. Codeine is an analgesic that the liver converts into a stronger opioid. '
  + 'Aspirin is an analgesic that also prevents blood clots by inhibiting platelets. Nausea is a symptom that makes a person feel the urge to vomit. '
  + 'Analgesics are drugs that relieve pain without causing loss of consciousness.']]);
t('L4 (12/12): con una categoria nell’unità i distrattori ne fanno parte; niente sintomo fra gli organi o i farmaci, niente plurale fra i singolari (IT e EN)', () => {
  for (const [T, cat, fuori] of [[ORGANI, ['Cuore', 'Fegato', 'Rene', 'Polmone', 'Stomaco'], ['Febbre', 'Ormoni']], [ANALGESICI, ['Ibuprofen', 'Paracetamol', 'Morphine', 'Codeine', 'Aspirin'], ['Nausea', 'Analgesics']]]) {
    const { frasi, pag } = sb.numera([{ testo: T }]), m = C.genera(frasi, pag).filter(d => d.t === 'mcq' && cat.includes(d.o[0]));
    vero(m.length >= 2, 'multiple sulla categoria: ' + m.length);
    for (const d of m) vero(d.o.every(x => !fuori.includes(x)), JSON.stringify(d.o));
  }
});
// (3b) categoria di soli 3 termini (3 organuli, 3 analgesici): la multipla resta, completata con termini senza categoria e mai con una categoria diversa (sintomi)
const MISTI = testo([[9, 'Il mitocondrio è un organulo che produce la maggior parte dell’energia della cellula. Il cloroplasto è un organulo che svolge la fotosintesi nelle cellule vegetali. '
  + 'Il lisosoma è un organulo che digerisce le molecole danneggiate della cellula. Il ribosoma è la struttura cellulare che sintetizza le proteine a partire dall’RNA. '
  + 'Il nucleo è la regione della cellula che contiene il materiale genetico ereditario. La febbre è un sintomo che consiste nell’aumento della temperatura corporea. '
  + 'La tosse è un sintomo che libera le vie respiratorie con una espirazione forzata. La nausea è un sintomo che consiste nel bisogno di vomitare dopo i pasti.'],
  [41, 'Ibuprofen is an analgesic that reduces pain and swelling by blocking prostaglandins. Paracetamol is an analgesic that lowers fever and relieves mild headaches. '
  + 'Morphine is an analgesic that acts on opioid receptors to relieve severe pain. An antacid is a medication that neutralizes excess acid in the stomach. '
  + 'A laxative is a medication that promotes the emptying of the bowel. Fever is a symptom that consists of a rise in body temperature. '
  + 'Cough is a symptom that clears the airways with a forced expiration. Nausea is a symptom that makes a person feel the urge to vomit.']]);
t('L4 (12/12): categoria di 3 termini → la multipla resta (completata senza un’altra categoria), anche «Che cos’è» (IT e EN)', () => {
  const { frasi, pag } = sb.numera([{ testo: MISTI }]), d = C.genera(frasi, pag);
  for (const [x, fuori] of [['Mitocondrio', /febbre|tosse|nausea|sintomo/i], ['Ibuprofen', /fever|cough|nausea|symptom/i]]) {
    const m = d.filter(q => q.t === 'mcq' && (q.o[0] === x || q.q.includes(x.toLowerCase())));
    vero(m.length >= 1 && m.every(q => q.o.length === 5), x + ': ' + JSON.stringify(d.map(q => [q.q, q.o])));
    for (const q of m) vero(q.o.every(y => !fuori.test(y)), 'altra categoria: ' + JSON.stringify(q.o));
  }
});
// (4) due definizioni che dicono quasi lo stesso: nessuna domanda su quei termini (vere entrambe, anche da completare); il controllo
// «more of» / «less of» (si escludono) dà ancora le multiple. (5) la radice della risposta nella domanda: niente «Come si chiama…?»
const DOPPI = testo([[7, 'Lansorin is a blocker used short-term to treat heartburn, gastric ulcers and erosive esophagitis. Pantorin is a blocker used short-term to treat erosive esophagitis, heartburn and gastric ulcers. '
  + 'Il metodo gravimetrico è una tecnica che misura la densità dei liquidi trasparenti pesando un campione noto. Il metodo picnometrico è una tecnica che misura la densità dei liquidi trasparenti pesando un campione noto. '
  + 'Ferritin is a protein that stores iron in the ferric form inside the cells. Il cloruro di sodio è il sale che si forma quando il sodio reagisce con il cloro.']]);
t('L2-L4 (12/12): definizioni quasi uguali → nessuna domanda su quei termini; radice della risposta nella domanda → niente «Come si chiama» (IT e EN)', () => {
  const { frasi, pag } = sb.numera([{ testo: DOPPI }]), d = C.genera(frasi, pag);
  for (const x of ['Lansorin', 'Pantorin', 'gravimetrico', 'picnometrico']) vero(!d.some(q => q.t === 'mcq' && (q.o[0] === x || q.o[0] === 'Metodo ' + x || q.o[0].endsWith(x))), 'multipla su ' + x + ': ' + JSON.stringify(d.map(q => q.o)));
  vero(!d.some(q => /Lansorin|Pantorin|gravimetric|picnometric/i.test(JSON.stringify(q.o || q.a))), 'nemmeno da completare: ' + JSON.stringify(d.map(q => [q.t, q.a || q.o])));
  vero(!d.some(q => /^Come si chiama .*(?:ferric|sodio)/i.test(q.q)), JSON.stringify(d.map(q => q.q)));
  vero(['normal', 'inferior'].every(x => items.inv_en.d.some(q => q.t === 'mcq' && n2l(q.o[0]) === x)), 'più/meno: ' + JSON.stringify(items.inv_en.d.map(q => q.o && q.o[0])));
});
function n2l(x) { return String(x).toLowerCase(); }
// (7) 12/12, voce 55: frasi di un esempio svolto, di un problema, di un caso clinico o di un esercizio numerato sono dati dell'enunciato; unità di tempo
// al singolare e al plurale secondo il numero nelle opzioni («2 hours», «1 ora»). Controllo: la stessa frase fuori dall'esempio dà la domanda
const ZONA = testo([[33, 'Nel vuoto la luce percorre circa 300000 km/s, più veloce che in ogni altro mezzo materiale. Most adults take one antacid tablet of 500 mg after meals to control heartburn. '
  + 'ESEMPIO 5.3 La legge dei gas. Un gas in un contenitore flessibile ha un volume di 0.50 L a 393 K. Quando il gas è riscaldato a 500 K, il suo volume è di 3.0 L. '
  + 'Durante l’espansione il gas si raffredda a 12 °C. CASE STUDY Read the following clinical scenario. Mae Belle has not had a bowel movement in 6 days despite a high fiber diet. '
  + 'Light travels through the wall of a soap bubble Hz 15 . A soap film is 600 nm thick and reflects blue light back into the air.']]);
t('Zona d’esercizio e unità di tempo (12/12): niente domande dagli enunciati di esempi, casi clinici ed esercizi; «1 hour» → «2 hours», «2 ore» → «1 ora» (IT e EN, 4 materie)', () => {
  const { frasi, pag } = sb.numera([{ testo: ZONA }]), Q = C.genera(frasi, pag).map(d => d.q);
  vero(!Q.some(q => /500 K|3\.0 L|12 °C|Mae Belle|6 days|600 nm|soap film/.test(q)), 'enunciato: ' + JSON.stringify(Q));
  vero(Q.some(q => /Nel vuoto la luce/.test(q)) && Q.some(q => /antacid tablet/.test(q)), 'fatti persi: ' + JSON.stringify(Q));
  const h = C.numerici('Calcium carbonate is usually taken 1 hour after meals and at bedtime.'), o = C.numerici('Il farmaco si assume di solito 2 ore dopo i pasti principali.');
  vero(h && h.o[0] === '1 hour' && h.o.slice(1).every(x => /hours$/.test(x)), JSON.stringify(h));
  vero(o && o.o[0] === '2 ore' && o.o.includes('1 ora') && o.o.filter(x => x !== '1 ora').every(x => / ore$/.test(x)), JSON.stringify(o));
});
t('carte (12/12): flashcard dall’appunto senza connettivo in testa (riparata), senza consegne né voce dell’autore; glossario con numero resta (IT e EN, 4 materie)', () => {
  const T = ['Infatti l’osmosi è il passaggio di acqua attraverso una membrana semipermeabile.', 'However, an enzyme is a protein that speeds up chemical reactions.',
    'Osserva la figura: il nucleo è la regione che contiene il DNA.', 'Our model is a simplified description of the market economy.',
    'In questi casi il naloxone è un antagonista che blocca i recettori oppioidi.', 'Numero di Avogadro: 6,022 × 10^23 particelle per mole.'].join('\n');
  const Q = C.carte(T).map(c => c.q);
  vero(Q.includes('Che cos’è l’osmosi?') && Q.some(q => /enzyme\?$/.test(q)), 'riparate: ' + JSON.stringify(Q));
  vero(!Q.some(q => /infatti|however|osserva|our model|naloxone/i.test(q)), 'senza contesto: ' + JSON.stringify(Q));
  vero(Q.includes('Che cos’è Numero di Avogadro?'), 'glossario perso: ' + JSON.stringify(Q));
});
t('daTesto (12/12): Crea quiz «dal testo» non completa frasi senza contesto né consegne, nemmeno senza definizioni (IT e EN, 3 materie)', () => {
  const T = 'Osserva la figura e descrivi la struttura della membrana della cellula vegetale.\nCiò spiega perché le cellule muscolari contengono moltissimi mitocondri attivi.\n'
    + 'Design an experiment to measure the specific heat of a metal block with a calorimeter.\nThis explains why central banks raise interest rates when inflation persists.\n'
    + 'Nelle cellule vegetali il cloroplasto trasforma l’energia della luce in energia chimica.\nCentral banks usually respond to persistent inflation by raising interest rates.';
  const Q = C.daTesto(T).map(d => d.q);
  vero(!Q.some(q => /Osserva|Ciò|Design|This explains/.test(q)), 'senza contesto: ' + JSON.stringify(Q));
  vero(Q.some(q => /cloroplasto|luce/.test(q)) && Q.some(q => /persistent inflation|Central banks/i.test(q)), 'completamenti buoni persi: ' + JSON.stringify(Q));
});
// (6) 12/12, secondo giro dopo i giudici: consegna di un esercizio in testa alla frase («Design an…», «Osserva la…»); la chiave due volte (due spazi
// per una risposta); un'altra frase dell'unità dice lo stesso di un altro termine (la frase si completa con tutti e due). Controlli: «Use of…», «Leggi e…»
const CONSEGNE = ['Design an experiment to measure the specific heat of a metal block with a calorimeter.', 'Osserva la figura e descrivi la struttura della membrana della cellula vegetale.',
  'Explore how the price elasticity of demand changes along a straight demand curve.', 'Confronta le due reazioni e indica quale delle due libera più calore nell’ambiente.'];
const NON_CONSEGNE = ['Use of antacids for long periods can cause constipation in older adults.', 'Leggi e principi della dinamica spiegano il moto dei corpi sottoposti a forze esterne.'];
const AMBIGUI = testo([[18, 'Il sodio è un metallo alcalino che si conserva sotto petrolio per evitare l’ossidazione. Il potassio è un metallo alcalino che colora di viola la fiamma del saggio. '
  + 'Il litio è un metallo alcalino che si usa nelle batterie ricaricabili dei telefoni. Il cesio è un metallo alcalino che serve negli orologi atomici più precisi. '
  + 'In laboratorio il sodio reagisce violentemente con l’acqua e libera idrogeno gassoso formando un idrossido. In laboratorio il potassio reagisce violentemente con l’acqua e libera idrogeno gassoso formando un idrossido. '
  + 'Nelle batterie moderne il litio si sposta fra i due elettrodi durante la carica e la scarica. Durante la combustione del cesio il metallo brucia e alla fine il cesio lascia un ossido giallo.'],
  [64, 'Lansoprazole is a proton pump inhibitor available as orally disintegrating tablets. Pantoprazole is a proton pump inhibitor that can also be given intravenously in hospital. '
  + 'Omeprazole is a proton pump inhibitor that was the first of its class to be marketed. Rabeprazole is a proton pump inhibitor that is activated faster at a higher gastric pH. '
  + 'In most patients lansoprazole blocks the proton pump in parietal cells and lowers gastric acid output. In most patients pantoprazole blocks the proton pump in parietal cells and lowers gastric acid output. '
  + 'Patients who take omeprazole every day for years may absorb less vitamin B12 from their food. During rabeprazole therapy the doctor checks rabeprazole levels only in patients with liver disease.']]);
t('L1-T3 (12/12): niente consegne d’esercizio; niente completamento con due spazi o che un’altra frase completa con un altro termine (IT e EN, 4 materie)', () => {
  for (const f of CONSEGNE) vero(!C.candidata(f), 'candidata: ' + f);
  for (const f of NON_CONSEGNE) vero(C.candidata(f), 'esclusa per errore: ' + f);
  const { frasi, pag } = sb.numera([{ testo: AMBIGUI }]), d = C.genera(frasi, pag), Q = d.map(q => q.q);
  vero(Q.every(q => (q.match(/……/g) || []).length <= 1), 'due spazi: ' + JSON.stringify(Q));
  vero(!Q.some(q => /reagisce violentemente|blocks the proton pump/.test(q)), 'completamento ambiguo: ' + JSON.stringify(Q));
  vero(Q.some(q => /fra i due elettrodi/.test(q)) && Q.some(q => /vitamin B12/.test(q)), 'completamenti buoni persi: ' + JSON.stringify(Q));
});
// (8) 12/12 sera, voce 56: fuori dalla categoria della risposta (per completare a 4) un nome astratto (-zione, -ità, -enza, -ismo; -tion, -ity, -ency, -ism)
// non fa da distrattore a un termine concreto (la «stitichezza» fra i lassativi); la multipla resta, completata con un termine concreto. Controllo: con
// una risposta astratta i distrattori astratti restano
const ASTRATTI = [testo([[15, 'Il mitocondrio è un organulo che produce la maggior parte dell’energia della cellula. Il cloroplasto è un organulo che svolge la fotosintesi nelle cellule vegetali. '
  + 'Il lisosoma è un organulo che digerisce le molecole danneggiate della cellula. Il ribosoma è la struttura cellulare che sintetizza le proteine a partire dall’RNA. '
  + 'Il nucleo è la regione della cellula che contiene il materiale genetico ereditario. La respirazione è un processo che libera energia dalle molecole di glucosio.']]),
  testo([[52, 'Ibuprofen is an analgesic that reduces pain and swelling by blocking prostaglandins. Paracetamol is an analgesic that lowers fever and relieves mild headaches. '
  + 'Morphine is an analgesic that acts on opioid receptors to relieve severe pain. Codeine is an opioid that the liver converts into morphine after an oral dose. '
  + 'Aspirin is a drug that thins the blood and lowers the risk of a heart attack. Inflammation is a reaction of the tissue that causes redness, heat and swelling. '
  + 'Dependency is a condition in which the patient cannot stop the drug without withdrawal.']]),
  testo([[77, 'Refraction is a phenomenon in which light changes direction at the boundary between two media. Diffraction is a phenomenon in which waves spread around the edges of an obstacle. '
  + 'Dispersion is a phenomenon in which white light separates into its colors inside a prism. Polarization is the restriction of the vibrations of a light wave to a single plane. '
  + 'Reflection is the return of light from a surface back into the medium it came from. A prism is a block of glass with flat faces that bends and separates the light.']])];
t('L4 (12/12 sera): fuori dalla categoria niente nome astratto fra i distrattori di un termine concreto, la multipla resta; con la risposta astratta restano (IT e EN, 3 materie)', () => {
  const d = ASTRATTI.map(T => { const { frasi, pag } = sb.numera([{ testo: T }]); return C.genera(frasi, pag); });
  for (const [i, x] of [[0, 'Mitocondrio'], [1, 'Ibuprofen']]) {
    const m = d[i].filter(q => q.t === 'mcq' && q.o[0] === x);
    vero(m.length >= 1 && m.every(q => q.o.length === 5), x + ': ' + JSON.stringify(d[i].map(q => [q.q, q.o])));
    for (const q of m) vero(q.o.every(y => !/(?:zione|tion|ency)$/i.test(y)), 'astratto fra i concreti: ' + JSON.stringify(q.o));
  }
  const r = d[2].filter(q => q.t === 'mcq' && q.o[0] === 'Refraction');
  vero(r.length >= 1 && r.every(q => q.o.length === 5 && q.o.every(y => /(?:tion|sion)$/.test(y))), 'Refraction: ' + JSON.stringify(r.map(q => q.o)));
});
// (9) consegne senza articolo con i verbi che non sono anche nomi («Explore changes…», «Confronta mitosi…»); controllo: «Design of…», «List prices…» sono nomi
t('L1 (12/12 sera): consegne senza articolo («Explore changes…», «Confronta mitosi…»); «Design of…» e «List prices…» restano frasi (IT e EN, 3 materie)', () => {
  for (const f of ['Explore changes in the demand curve when consumer income rises sharply.', 'Compare enzymes and hormones in terms of their speed of action in the body.',
    'Confronta mitosi e meiosi indicando il numero delle cellule figlie prodotte.', 'Identifica tre esempi di forze che agiscono a distanza nella vita quotidiana.']) vero(!C.candidata(f), 'candidata: ' + f);
  for (const f of ['Design of the study included two randomized groups of adult patients.', 'List prices of new cars rose faster than average wages during the last year.']) vero(C.candidata(f), 'esclusa per errore: ' + f);
});
// (10) flashcard dall'appunto: niente carte dagli enunciati d'esempio o di caso clinico incollati da un libro; prima e dopo la zona restano
t('carte (12/12 sera): niente flashcard dall’enunciato di un esempio o di un caso clinico; le definizioni fuori dalla zona restano (IT e EN, 3 materie)', () => {
  const T = ['L’osmosi è il passaggio di acqua attraverso una membrana semipermeabile.', 'ESEMPIO 3.2 Il moto del proiettile', 'Un proiettile è un corpo lanciato in aria che segue una traiettoria parabolica.',
    'CASE STUDY Mr. Rossi, 68 years old', 'The patient is a retired teacher who reports chest pain after meals.', '', '', '', '', '',
    'An enzyme is a protein that speeds up chemical reactions in the cell.'].join('\n');
  const Q = C.carte(T).map(c => c.q);
  vero(!Q.some(q => /proiettile|patient/i.test(q)), 'enunciato: ' + JSON.stringify(Q));
  vero(Q.includes('Che cos’è l’osmosi?') && Q.some(q => /enzyme\?$/.test(q)), 'definizioni perse: ' + JSON.stringify(Q));
});

// 13/12 (prevalenza 0 token, passo 2; voce 56: 11 bocciate su 22 per ambiguità di classe): le frasi che definiscono le altre opzioni vanno ai revisori
t('_riv (13/12): le multiple e i completamenti del cantiere portano le frasi che definiscono le altre opzioni, mai la propria (IT e EN, 4 materie)', () => {
  for (const [k] of [...IT, ...EN]) {
    const { frasi, d } = items[k], m = d.filter(x => x.t === 'mcq' && (x.tipo === 'T1' || x.tipo === 'T2'));
    vero(m.length && m.every(x => x._riv && x._riv.length), k + ': multiple senza frasi rivali ' + JSON.stringify(m.filter(x => !x._riv).map(x => x.q)));
    for (const x of m) for (const r of x._riv) {
      vero(frasi.includes(r.t) && r.t !== x.cit[0].t && r.f === x.cit[0].f, k + ': frase rivale fuori posto ' + JSON.stringify(r));
      const n = s => s.toLowerCase();
      vero(x.o.slice(1).some(o => n(r.t).includes(n(o))), k + ': la frase rivale non definisce un distrattore: ' + r.t + ' / ' + JSON.stringify(x.o));
    }
  }
});
{ // revisori finti: il cieco risponde A (mescolaU della sandbox = identità, la corretta resta prima) senza rilievi, il secondo conferma tutto
  const LONTANE_IT = ['Nel laboratorio si lavora sempre con guanti e occhiali di protezione adatti al reagente.', 'Le soluzioni si preparano versando lentamente il reagente nell’acqua fredda.',
    'Ogni contenitore riporta un’etichetta leggibile con la data di preparazione e il nome del reagente.', 'Il banco di lavoro va pulito con cura al termine di ciascuna esercitazione pratica.'];
  const LONTANE_EN = ['Students should read each chapter before the weekly seminar and bring their notes.', 'The final exam covers every topic discussed during the semester in the main lectures.',
    'Office hours are held every Tuesday afternoon in the department building next to the library.', 'Late assignments lose ten percent of their grade for each day after the deadline.'];
  const CASI = [['chimica IT', 5, 'L’acido solforico è un acido forte che si dissocia completamente in acqua liberando due protoni.', 'L’acido nitrico è un acido forte che si dissocia completamente in acqua e ossida molti metalli.', LONTANE_IT,
      'Come si chiama un acido forte che si dissocia completamente in acqua liberando due protoni?', ['Acido solforico', 'Acido nitrico', 'Acido acetico', 'Acido citrico', 'Acido fosforico'], 'L’acido perclorico è un acido forte che si dissocia completamente in acqua.'],
    ['economia EN', 40, 'A tariff is a tax that a government places on imported goods to raise their price.', 'A quota is a limit that a government places on the quantity of imported goods.', LONTANE_EN,
      'What is a tax that a government places on imported goods to raise their price called?', ['Tariff', 'Quota', 'Subsidy', 'Embargo', 'Dumping'], 'An embargo is a ban that a government places on trade with a country.']];
  for (const [nome, p, def, rivale, lontane, q, o, assente] of CASI) {
    const nomeT = 'Finestra B (13/12, ' + nome + '): il revisore cieco e quello delle correzioni leggono la frase che definisce l’altra opzione, anche lontana; quella fuori dalle fonti arriva con la sua pagina';
    try {
      // la frase rivale sta dopo 4 frasi lontane: fuori dalla finestra ± 2 della citazione, che resta più corta del testo intero
      const T = testo([[p, [def, ...lontane, rivale].join(' ')]]);
      const pr = [], vecchia = sb.IA.chiedi;
      sb.IA.chiedi = async (msg) => { const c = msg[msg.length - 1].content; pr.push(c);
        return pr.length === 1 ? { j: { esiti: [{ i: 0, risposta: 'A', ambigua: false, errori_contenuto: '', errori_italiano: '', applicazione_verificata: true }] }, modello: 'finto', prov: 'groq' }
          : { j: { correzioni: [{ i: 0, corretta_ok: true, distrattori_errati: [false, false, false, false], perche_ok: [true, true, true, true], passaggi_ok: true, problema: '' }] }, modello: 'finto', prov: 'groq' }; };
      const d = { t: 'mcq', lv: 'Sbarramento', q, o, e: ['Il concetto: ' + def, 'Il ragionamento: la definizione nomina proprio ' + o[0] + '.', 'La conclusione: ' + o[0] + '.'], ew: ['a', 'b', 'c', 'd'], cit: [{ t: def, f: 'p. ' + p }],
        _riv: [{ t: rivale, f: 'p. ' + p }, { t: assente, f: 'p. ' + (p + 50) }], _prov: 'cantiere' };
      await sb.revisiona([d], [{ nome: 'libro', testo: T }], '', '', []);
      sb.IA.chiedi = vecchia;
      const fonti = c => c.slice(c.lastIndexOf('FONTI'));
      vero(pr.length === 2, 'chiamate ai revisori: ' + pr.length);
      for (const [k, c] of pr.entries()) {
        const f = fonti(c);
        vero(f.includes(def), 'revisore ' + (k + 1) + ': citazione assente');
        vero(f.includes(rivale), 'revisore ' + (k + 1) + ': frase rivale assente dalla finestra');
        vero(f.includes('[[p. ' + (p + 50) + ']]') && f.includes(assente), 'revisore ' + (k + 1) + ': frase rivale fuori dalle fonti assente o senza pagina');
        vero(!f.includes(lontane[3]), 'revisore ' + (k + 1) + ': finestra B non usata (c’è il testo intero)');
      }
      ok++; console.log('  ✓ ' + nomeT);
    } catch (e) { ko++; console.log('  ✗ ' + nomeT + ' — ' + (e && e.message)); }
  }
}
console.log('Cantiere ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
