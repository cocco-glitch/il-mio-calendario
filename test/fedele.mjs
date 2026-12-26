// test/fedele.mjs — Numeri.fedele (07-numeri.ts), 21/12/2026 (SCOUT 17 di D, «+ Mio»): i numeri si confrontano per VALORE, non per cifre.
// Prima un numero perdeva separatori e segno: 1,5 = 15, 2,5% = 25, 0.5 = 05, −70 = 70 passavano. Regole sulla scrittura dei numeri
// (IT ed EN, qualsiasi materia): «1,5»/«0.5» sono decimali; con esattamente 3 cifre dopo il separatore («1.000», «1,500») valgono le due
// letture (migliaia o decimale); il segno conta se non segue una lettera o un numero («10-20» resta un intervallo); numeri in lettere come prima.
// Transpila al volo (mai dist/). Uso: node test/fedele.mjs (uscita 1 se qualcosa fallisce; ultima riga «Fedele N/N»).
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const QUI = path.dirname(fileURLToPath(import.meta.url));
const ts = createRequire(import.meta.url)('typescript');
const sb = { console };
vm.createContext(sb);
vm.runInContext(ts.transpileModule(['07-rimandi.ts', '07-locale.ts', 'su-richiesta/07-numeri.ts'].map(f => fs.readFileSync(path.join(QUI, '..', 'src', f), 'utf8')).join('\n'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.Locale = Locale; this.Numeri = Numeri;', sb);
const fedele = sb.Numeri.fedele;

let ok = 0, ko = 0;
const t = (nome, testo, pagine, atteso) => {
  const r = Array.isArray(pagine) ? fedele(testo, pagine.map(p => p.testo).join(' '), pagine) : fedele(testo, pagine), va = atteso === '' ? r === '' : r.startsWith('numeri non nelle pagine') && (!atteso || r.includes(atteso));
  if (va) { ok++; console.log('  ✓ ' + nome); } else { ko++; console.log('  ✗ ' + nome + ' — ottenuto «' + r + '», atteso ' + (atteso === '' ? 'accettato' : 'rifiutato (' + atteso + ')')); }
};

console.log('RIFIUTATI: il valore non è quello delle pagine');
t('IT fisiologia: 1,5 mV contro 15 mV', 'Lo stimolo sposta il potenziale di 1,5 mV [p. 41].', 'Lo stimolo sposta il potenziale di 15 mV.', '1,5');
t('EN physics: 1.5 m/s contro 15 m/s', 'The cart moves at 1.5 m/s [p. 12].', 'The cart moves at 15 m/s.', '1.5');
t('IT economia: 2,5% contro 25%', 'Il PIL è cresciuto del 2,5% [p. 7].', 'Il PIL è cresciuto del 25% in un anno.', '2,5');
t('EN economics: 2.5% contro 25%', 'GDP grew by 2.5% [p. 7].', 'GDP grew by 25% that year.', '2.5');
t('EN statistics: 0.5 contro 05', 'The probability is 0.5 [p. 3].', 'Table 05: the probability of heads.', '0.5');
t('IT farmacologia: 0,5 mg contro 05', 'La dose è 0,5 mg [p. 9].', 'Scheda 05: la dose del farmaco.', '0,5');
t('IT fisiologia: −70 mV contro 70 mV', 'A riposo il neurone sta a −70 mV [p. 41].', 'A riposo la differenza è di 70 mV.', '−70');
t('EN psychology: -70 mV contro 70 mV', 'At rest the neuron sits at -70 mV [p. 77].', 'At rest the difference is 70 mV.', '-70');
t('IT chimica: pH 7,4 contro 74', 'Il pH del sangue è 7,4 [p. 5].', 'Il campione numero 74 del laboratorio.', '7,4');
t('come prima: numero inventato', 'A riposo vale −90 mV [p. 41].', 'Il potenziale di riposo vale circa -70 mV.', '−90');

console.log('ACCETTATI: stesso valore, scritto in un altro modo');
t('IT 1.000 = 1000', 'Servono 1.000 cellule [p. 2].', 'Servono 1000 cellule per il campione.', '');
t('EN 1,000 = 1000', 'You need 1,000 cells [p. 2].', 'You need 1000 cells for the sample.', '');
t('IT 1.500 in lezione = 1,500 nel libro inglese', 'La spesa è di 1.500 dollari [p. 441].', 'Spending was 1,500 dollars per person.', '');
t('EN 1,500 in lesson = 1.500 nel libro italiano', 'Spending was 1,500 dollars [p. 12].', 'La spesa era di 1.500 dollari a testa.', '');
t('IT 70 = settanta', 'Il potenziale cala di 70 mV [p. 41].', 'Il potenziale cala di settanta millivolt.', '');
t('EN 70 = seventy', 'It drops by 70 mV [p. 77].', 'It drops by seventy millivolts.', '');
t('IT intervallo 10-20 con 10 e 20 nelle pagine', 'Dura 10-20 minuti [p. 3].', 'Dura da 10 a 20 minuti.', '');
t('EN range 10 - 20 con 10 e 20 nelle pagine', 'It lasts 10 - 20 minutes [p. 3].', 'It lasts from 10 to 20 minutes.', '');
t('IT 2,5% = 2.5% del libro inglese', 'Il PIL cresce del 2,5% [p. 7].', 'GDP grew by 2.5% in 2019.', '');
t('EN 10,000.5 = 10.000,5', 'The total is 10,000.5 units [p. 8].', 'Il totale è 10.000,5 unità.', '');
t('IT −70 = -70 (segno meno o trattino)', 'A riposo sta a −70 mV [p. 41].', 'Il potenziale di riposo vale circa -70 mV.', '');
t('IT 70 dal −70 del libro (il segno detto a parole)', 'Il potenziale è negativo: 70 mV sotto lo zero [p. 41].', 'Il potenziale di riposo vale −70 mV.', '');
t('EN p < 0.05 = p < .05', 'The result is significant at p < 0.05 [p. 210].', 'Significant results have p < .05 in this table.', '');
t('IT sezione 2.3.1 = 2.3.1', 'Lo dice il paragrafo 2.3.1 [p. 30].', 'Vedi il paragrafo 2.3.1 del capitolo.', '');
t('EN COVID-19: il trattino dopo una lettera non è un segno', 'During COVID-19 the rate rose [p. 5].', 'COVID-19 changed the rate.', '');
t('IT ordinali e pagine fuori conto', 'Il 1° passo [p. 99] e il 2° [pp. 100-101].', 'Il primo passo è questo.', '');

// 22/12 notte (B: in fisica il carattere spariva in 12 concetti su 20): testi giusti bocciati, e i loro contrari
console.log('SCRITTURA: giusti che prima erano bocciati');
t('IT fisica: 10⁷ con la pagina che ha perso l\'apice (107)', 'La velocità arriva a 10⁷ m/s [p. 12].', 'La velocità arriva a 107 m/s.', '');
t('EN chemistry: 10^23 contro 10 23', 'One mole holds 6.02 × 10^23 particles [p. 60].', 'One mole holds 6.02 x 10 23 particles.', '');
t('IT biologia: 10^{-3} contro 10⁻³', 'La cellula misura 10^{-3} cm [p. 4].', 'La cellula misura 10⁻³ cm.', '');
t('EN chemistry: 10⁻⁷ contro 10-7', 'The concentration is 10⁻⁷ M [p. 9].', 'The concentration is 10-7 M.', '');
t('IT fisica: v^2 non è un numero delle pagine', 'L\'energia cresce con v^2 [p. 30].', 'L\'energia cresce con il quadrato della velocità.', '');
t('IT chimica: H2O con H₂O nella pagina', 'Si formano molecole di H2O [p. 8].', 'Si formano molecole di H₂O.', '');
t('IT fisica: numero di formula (3.21)', 'La velocità è v = v₀ + a·t (3.21) [p. 58].', 'La velocità è v = v0 + a t.', '');
t('EN statistics: equation (4.7)', 'Use the equation for the mean (4.7) [p. 80].', 'The mean is the sum divided by the count.', '');
t('IT: numero dentro «Ti serve sapere (non dal libro)»', 'Ti serve sapere (non dal libro): g vale 9,81 m/s².\n\nIl corpo cade [p. 31].', 'Il corpo cade verso il basso.', '');
t('IT: conteggio del discorso («i passaggi sono 3»)', 'I passaggi sono 3: prima la glicolisi [p. 90].', 'La glicolisi precede il ciclo di Krebs.', '');
t('EN: conteggio del discorso («2 key reasons»)', 'There are 2 key reasons for the fall in prices [p. 14].', 'Prices fall when supply grows.', '');
console.log('SCRITTURA: restano rifiutati');
t('IT fisica: 10⁹ con 10⁷ nella pagina', 'La velocità arriva a 10⁹ m/s [p. 12].', 'La velocità arriva a 10⁷ m/s.', '10⁹');
t('IT fisica: 10⁹ con 107 nella pagina', 'La velocità arriva a 10⁹ m/s [p. 12].', 'La velocità arriva a 107 m/s.', '10⁹');
t('EN chemistry: 10^7 contro 10-7 (segno perso)', 'The concentration is 10^7 M [p. 9].', 'The concentration is 10-7 M.', '10^7');
t('IT biologia: 4 ioni non è un conteggio del discorso', 'La pompa sposta 4 ioni sodio [p. 41].', 'La pompa sposta 3 ioni sodio.', '4');
t('IT epidemiologia: 5 casi non è un conteggio del discorso', 'Ci sono stati 5 casi [p. 3].', 'Ci sono stati pochi casi.', '5');
t('EN: 30 steps è troppo grande per un conteggio', 'It takes 30 steps [p. 3].', 'It takes a few steps.', '30');
t('IT farmacologia: valore tra parentesi senza formula', 'Il rapporto era basso (2.5) nei pazienti [p. 7].', 'Il rapporto era basso nei pazienti.', '2.5');
t('IT: «Ti serve sapere» che cita la pagina è del libro', 'Ti serve sapere: g vale 9,81 [p. 31].', 'Il corpo cade verso il basso.', '9,81');
t('IT: tutti i numeri nel motivo, non solo i primi 3', 'Valgono 11, 12, 13 e 14 [p. 3].', 'Nessun valore.', '14');

console.log('FORMULE PERSE nel PDF (prova di B: 15 spiegazioni giuste su 35 buttate)');
const PERSA = 'La velocità finale è data da\n(3.12)\ndove  è la velocità iniziale. Un treno parte da fermo.', PERSA_EN = 'The mean is  . It is given by  , where the sum of  , runs over all values.';
t('IT fisica: conto dentro una formula persa', 'Con a = 2,5 m/s² e t = 4 s, v = 10 m/s [p. 5].\n\nQuindi arriva a 10 m/s [p. 5].', PERSA, '');
t('IT medicina: «parola = numero» non è un conto (W-2)', 'La litiemia tossica = 5 mEq/L [p. 5].\n\nOltre 5 mEq/L si interviene [p. 5].', PERSA, '5');
t('EN statistics: conto con formula persa', 'The mean is (4 + 6 + 8) / 3 = 6 [p. 9].', PERSA_EN, '');
t('IT: fuori da un conto il numero inventato resta rifiutato', 'Il treno pesa 900 tonnellate [p. 5].', PERSA, '900');
t('IT: pagina con le formule intere → il conto inventato è rifiutato', 'Con a = 2,5 m/s², v = 10 m/s [p. 5].', 'La velocità è v = v0 + a t (3.12)\nUn treno parte da fermo.', '2,5');
t('IT: conta la pagina citata, non un\'altra', 'Con a = 2,5 m/s², v = 10 m/s [p. 6].', [{ s: '5', testo: PERSA }, { s: '6', testo: 'Il moto è uniforme e v = s / t.' }], '2,5');
t('IT: la pagina citata ha perso le formule', 'Con a = 2,5 m/s², v = 10 m/s [pp. 5-6].', [{ s: '5', testo: PERSA }, { s: '6', testo: 'Il moto è uniforme.' }], '');
t('IT diritto: prosa normale non è una formula persa', 'La pena è x = 7 anni [p. 5].', 'La legge è chiara, e la pena è prevista dal codice. Chi è? Lo dice il giudice, per ora.', '7');

console.log('NUMERI COMPOSTI A PAROLE (24/12): nelle pagine e nel testo, IT ed EN');
for (const [pag, testo] of [['Within two hundred and fifty days the claim expires.', 'Entro 250 giorni il diritto scade [p. 4].'], ['Meno di duecentocinquanta dipendenti.', 'Ha meno di 250 dipendenti [p. 4].'], ['The disk has twenty-one spokes.', 'Il disco ha 21 raggi, cioè ventuno [p. 4].'],
  ['Dura 21 giorni.', 'Dura ventuno giorni, o ventun giorni [p. 4].'], ['The city has 20 000 inhabitants.', 'La città ha 20.000 abitanti, 20 mila, ventimila [p. 4].'], ['La città ha 20 mila abitanti.', 'La città ha 20.000 abitanti [p. 4].'], ['Il commercio cresce nel XVIII secolo.', 'Cresce nel settecento, e nel Settecento cambia forma [p. 4].'],
  ['La forza cresce.', 'Una sola idea, due passi e tre motivi; una su mille [p. 4].'], ['Trentatré casi su cento.', 'Sono 33 casi su 100 [p. 4].']]) t('giusto: ' + testo, testo, pag, '');
for (const [pag, testo, via] of [['Dura 21 giorni.', 'Dura ventiquattro giorni [p. 4].', 'ventiquattro'], ['Fewer than 250 workers.', 'Ha meno di trecentocinquanta dipendenti [p. 4].', 'trecentocinquanta'], ['The wheel has forty-five teeth.', 'La ruota ha quarantasei denti [p. 4].', 'quarantasei'],
  ['La pena è di sei mesi.', 'La pena è di settecento giorni [p. 4].', 'settecento'], ['La città ha 20.000 abitanti.', 'La città ha 30 mila abitanti [p. 4].', '30'], ['Il viaggio dura 21 giorni.', 'It lasts twenty-four days [p. 4].', 'twenty-four']]) t('inventato: ' + testo, testo, pag, via);

console.log('STESSO NUMERO, ALTRA UNITÀ (24/12, voce 5.3.c di B e D): in cifre, a parole, con sigle, «al», «/» e «⁻¹», IT ed EN');
// 24/12 mattina (B): quantità che si scambiano con lo stesso numero (UI e ml, °C e °F, mmHg e kPa, ms e s, µm e nm, % l'anno e al mese), IT ed EN, più materie.
// Su 580 articoli e 8 libri: scambi visti da 12 a 4.191 su 5.674; falsi allarmi 2 su 19.330 riscritture giuste. Restano senza giudizio: grammi e millilitri d'acqua
for (const [pag, testo] of [['Si somministrano 10 UI di insulina.', '10 ml di insulina'], ['Give 10 units of insulin.', '10 ml di insulina'], ['Give 10 IU/kg.', '10 ml/kg'], ['Give 10 mg.', '10 ml'], ['Versa 10 ml di soluzione.', '10 mg di soluzione'],
  ['Il corpo è a 37 °C.', '37 °F'], ['Water boils at 212 degrees Fahrenheit.', '212 °C'], ['Blood pressure was 120 mm Hg.', '120 kPa'], ['Lo stimolo dura 5 ms.', '5 s'], ['It lasts 5 msec.', '5 secondi'], ['Il globulo è largo 7 µm.', '7 nm'], ['Dose 500 ng.', '500 µg'],
  ['I prezzi calano del 5% l\'anno.', '5% al mese'], ['Prices fall 5% per year.', '5% al mese'], ['It has 9 g of sodium chloride per litre.', '9 mg per litro'], ['A 5 mM solution.', '5 µM'], ['La portata è 5 litri al minuto.', '5 ml al minuto']]) t('scambio visto: ' + pag + ' → ' + testo, 'Qui vale ' + testo + ' [p. 4].', pag, testo.split(/[ %]/)[0]);
for (const [pag, testo] of [['Give 10 U of insulin.', '10 UI di insulina'], ['Si danno 10 unità di insulina.', '10 UI'], ['Il potassio è 4 mEq/l.', '4 mmol/l'], ['The temperature is 37 °C.', '37 gradi Celsius'], ['It is 20 °C, up to 68 °C.', '68 °F'], ['A 37 gradi con vento.', '37 °F'],
  ['Blood pressure was 120 mm Hg.', '120 mmHg'], ['It lasts 5 msec.', '5 millisecondi'], ['Dura 0,005 s.', '5 ms'], ['It is 700 nm wide.', '0,7 µm'], ['It is 7 µm wide.', '7 micron'], ['Prices fall 5% per year.', '5%'], ['It falls 5 per cent a year.', '5% l\'anno'],
  ['Contiene 9 g di cloruro di sodio per litro.', '9 mg di sale per ml'], ['It has 9 g of sodium chloride per litre.', '9 g/l'], ['Give 25 mg/kg in 25 ml.', '25 mg'], ['A 5 nM solution, 5 nm wide.', '5 nm'], ['Versa 10 ml di acqua.', '10 g di acqua'], ['Pesa 1 kg.', '1 litro d\'acqua'],
  ['We saw 5 MS patients.', '5 pazienti'], ['There are 3 units in the course.', '3 unità']]) { const u = sb.Numeri.altraUnita(testo, pag); if (u.length) { ko++; console.log('  ✗ falso allarme: ' + pag + ' → ' + testo + ' «' + u + '»'); } else { ok++; console.log('  ✓ nessun giudizio: ' + pag + ' → ' + testo); } }
// 24/12 mattina (D e B): «25 µg al giorno» → «25 mg al dì» passava, mille volte la dose: l'unità si confrontava solo insieme al periodo. Ora da sola, comunque sia detto il periodo; M = mol/l;
// mEq e mmol solo vicino a uno ione con due cariche. [pagina, testo, 1 = da vedere]
for (const [pag, testo, via] of [
  ['25 µg al giorno.','25 mg al dì',1],['50 mg per day.','50 g daily',1],['25 µg al giorno.','25 mg die',1],['25 µg al giorno.','25 µg/die',0],['5% in un anno.','5% al mese',1],['Cresce del 5% annuo.','5% al mese',1],['Cresce del 5% annuo.','5% all\'anno',0],
  ['A 10 mM solution.','10 mmol/l',0],['A 10 mM solution.','10 µmol/l',1],['A 10 mM and 10 µmol/l solution.','10 mmol/l',0],['Give 10 mM, then 10 mol/l.','10 mmol/l',0],['5 nM','5 nmol/l',0],['5 µM','5 mmol/l',1],['5 mM','5 mmol al litro',0],['5 mM','5 millimolare',0],
  ['La dopamina va a 5 µg/kg/min.','5 µg/kg al minuto',0],['La dopamina va a 5 µg/kg/min.','5 mg/kg/min',1],['La dopamina va a 5 µg/kg/min.','5 µg/kg/h',1],['La dopamina va a 5 µg/kg/min.','5 µg per chilo di peso al minuto',0],['Dose 5 mg/kg/die.','5 mg/die/kg',0],
  ['Il calcio è 5 mEq/l.','Il calcio è 5 mmol/l',1],['Magnesium 2 mEq/L.','Il magnesio è 2 mmol/l',1],['Il potassio è 4 mEq/l.','Il potassio è 4 mmol/l',0],['Sodio 140 mEq/l e calcio 5 mEq/l.','Il sodio è 140 mmol/l',0],['Sodio 140 mEq/l, calcio 5 mEq/l.','calcio 5 mmol/l',1],['Ca²⁺ 5 mEq/l','5 mmol/l',1],['Ca2+: 5 mmol/L','5 mEq/l di calcio',1],['Na 140 mEq/l','140 mmol/l',0],['Potassium chloride 40 mEq, calcium gluconate 1 g.','Potassium chloride 40 mmol with calcium gluconate 1 g',0],['Potassio 40 mEq con calcio 1 g.','Potassio 40 mmol con calcio 1 g',0],['Il gap è 12 mEq/l nel ca. 5% dei casi.','12 mmol/l',0],
  // 24/12 sera: la misura attaccata a uno ione con una carica sola non è del calcio lì accanto; «Calcio» a inizio frase, fra parentesi e dopo i due punti si vede; nel dubbio si segnala
  ['Cloruro di potassio 40 mEq prima di calcio gluconato 1 g.','Cloruro di potassio 40 mmol prima di calcio gluconato 1 g',0],['Give 40 mEq of potassium chloride after calcium gluconate.','Give 40 mmol of potassium chloride after calcium gluconate',0],['Magnesium sulfate then K+ 20 mEq.','Magnesium sulfate then K+ 20 mmol',0],
  ['Calcio 5 mEq 3 volte al giorno.','Calcio 5 mmol 3 volte al giorno',1],['Magnesium: 2 mEq.','Magnesium: 2 mmol',1],['Calcium (5 mEq).','Calcium (5 mmol)',1],['Il calcio (Ca²⁺) è 5 mEq/l.','Il calcio (Ca²⁺) è 5 mmol/l',1],['Potassium chloride before calcium 5 mEq.','Potassium chloride before calcium 5 mmol',1],
  ['Calcium 5 mEq before potassium chloride 1 g.','Calcium 5 mmol before potassium chloride 1 g',1],['Give 5 mEq of calcium after potassium.','Give 5 mmol of calcium after potassium',1],['Rain has Cl 0.03 mmol of Ca.','Rain has Cl 0.03 mEq of Ca',1],
  ['37 °C','37 K',1],['310 K','37 °C',0],['310 K','310 °C',1],['20 mmHg','20 cmH2O',1],['20 cm H2O','20 cmH₂O',0],['98,6 °F','37 °C',0],['Il corpo è a 37 °C','98,6 °F',0],['Pesa 5 kg','5 K',0],
  ['Dose: 25 mg ogni 8 ore.','25 mg tre volte al giorno',0],['Dose: 25 mg twice daily.','25 mg due volte al giorno',0],['Dose: 25 mg twice daily.','25 g al dì',1],['Dose: 25 mg every 24 hours.','25 mg/die',0],['Sono 5 km di strada al mare.','5 km',0],['1 g per litre','1 mg in ogni ml',0],['1 g/l','1 mg/ml',0],['90 mg/dl','90 g/l',1],['Take 5 mL in 5 minutes','5 ml in 5 minuti',0],
  ['Viaggia a 90 km/h.','90 km orari',0],['Viaggia a 90 km/h.','90 km al giorno',1],['Viaggia a 90 km/h.','90 m/s',1],['72 beats per minute','72 battiti al minuto',0],['72 beats per minute','72 battiti all\'ora',1],['3 tablets a day','3 compresse al dì',0],['3 tablets a day','3 compresse a settimana',1],['The 5 die in a day.','5 morti al giorno',0],['There are 5 days in the week.','5 giorni alla settimana',0]]) {
  const n = sb.Numeri.altraUnita(testo, pag).length; if (n === via) { ok++; console.log('  ✓ ' + (via ? 'visto: ' : 'nessun giudizio: ') + pag + ' → ' + testo); } else { ko++; console.log('  ✗ ' + (via ? 'NON visto: ' : 'FALSO allarme: ') + pag + ' → ' + testo); } }
{ // griglia: ogni coppia di unità × ogni coppia di modi di dire lo stesso periodo, IT ed EN; non grammi e millilitri, uguali per l'acqua
  const UU = [['g', 'grammi'], ['mg', 'milligrams'], ['µg', 'mcg', 'microgrammi'], ['ng'], ['ml', 'millilitri'], ['UI', 'units'], ['mmol']], TT = { giorno: ['', ' al giorno', ' al dì', ' die', '/die', ' pro die', ' ogni giorno', ' per day', ' a day', ' daily', ' once daily', '/d', ' q.d.', ' giornalieri', ' una volta al giorno', ' in un giorno', ' d⁻¹', ' di farmaco al giorno'],
    ora: ['', ' all\'ora', '/h', ' ogni ora', ' an hour', ' hourly', ' h⁻¹'], settimana: ['', ' alla settimana', ' settimanali', ' a week', ' weekly'], mese: ['', ' al mese', ' mensili', ' per month', ' monthly'], anno: ['', ' l\'anno', ' annui', ' in un anno', ' per year', ' yearly'],
    'kg al giorno': ['', ' per kg al giorno', '/kg/die', '/kg al dì', '/kg daily', ' kg⁻¹ day⁻¹', ' pro kg', '/kg di peso al giorno'] };
  for (const [k, ff] of Object.entries(TT)) { let muti = 0, falsi = 0, n = 0; for (const a of UU) for (const b of UU) for (const f of ff) for (const g of ff) for (const x of a) for (const y of b) { n++; const v = sb.Numeri.altraUnita('Si danno 25 ' + y + g + '.', 'Si danno 25 ' + x + f + '.').length; if (a === b) falsi += v; else if (a[0] + b[0] !== 'gml' && a[0] + b[0] !== 'mlg') muti += !v; }
    if (muti + falsi) { ko++; console.log('  ✗ griglia ' + k + ': ' + muti + ' scambi non visti, ' + falsi + ' falsi allarmi su ' + n); } else { ok++; console.log('  ✓ griglia ' + k + ': ' + n + ' coppie'); } }
  const P = Object.values(TT).slice(0, 5); let muti = 0, n = 0; P.forEach((ff, i) => P.forEach((gg, j) => { if (i !== j) for (const f of ff.slice(1)) for (const g of gg.slice(1)) { n++; muti += !sb.Numeri.altraUnita('Si danno 25 mg' + g + '.', 'Si danno 25 mg' + f + '.').length; } }));
  if (muti) { ko++; console.log('  ✗ periodo scambiato non visto: ' + muti + ' su ' + n); } else { ok++; console.log('  ✓ periodo scambiato: ' + n + ' coppie'); }
}
for (const [pag, testo, via] of [['La dose è di 300 mg al giorno.', 'La dose è di 300 µg al giorno [p. 4].', '300 µg'], ['The dose is 300 mg.', 'La dose è di 300 mcg [p. 4].', '300 mcg'], ['La dose è di 300 mg.', 'La dose è di trecento microgrammi [p. 4].', 'trecento microgrammi'],
  ['Il viaggio dura tre ore.', 'Il viaggio dura tre minuti [p. 4].', 'tre minuti'], ['Il cuore batte 72 volte al minuto.', 'Il cuore batte 72 volte al secondo [p. 4].', '72 volte'], ['The clearance is 90 mL min⁻¹.', 'La clearance è di 90 ml/h [p. 4].', '90 ml'],
  ['La tregua durò cinque anni.', 'La tregua durò cinque mesi [p. 4].', 'cinque mesi'], ['The current is 20 mA.', 'La corrente è di 20 A [p. 4].', '20 A'], ['Bastano 5-10 mg.', 'Bastano 5 g [p. 4].', '5 g'],
  ['La sbarra è lunga 4 m. Ci sono 4 motivi.', 'La sbarra è lunga 4 cm [p. 4].', '4 cm'], ['Take it for two weeks.', 'Take it for two days [p. 4].', 'two days']]) t('altra unità: ' + testo, testo, pag, via);
for (const [pag, testo] of [['La dose è di 300 mg.', 'La dose è di 300 milligrammi, cioè trecento mg [p. 4].'], ['Dura 2 ore, cioè 120 minuti.', 'Dura 120 minuti, 2 ore [p. 4].'], ['Two hours later, or 120 seconds of rest.', 'Dopo 120 minuti si riparte [p. 4].'],
  ['La pausa è di 5 minuti ogni 5 ore.', 'Ogni 5 ore, 5 minuti di pausa [p. 4].'], ['Dose (mg): 5. Durata: 5 g.', 'La dose è di 5 mg [p. 4].'], ['Durò 4 lunghe ore e 4 minuti.', 'Durò 4 ore [p. 4].'], ['Bastano 5-10 mg, mai 5 g.', 'Bastano 5 mg [p. 4].'],
  ['Il cuore batte 72 volte al minuto.', 'Il cuore batte 72 volte per minuto, 72 battiti/min [p. 4].'], ['Speed: 20 m s⁻¹.', 'La velocità è di 20 m/s, 20 metri al secondo [p. 4].'], ['Il contratto dura 12 mesi.', 'Il contratto dura 12 mesi, 1 anno; 12 parti lo firmano [p. 4].'.replace('1 anno', 'un anno')],
  ['Ne servono 300 g.', 'Ne servono 300 g per l’impasto, 300 grammi [p. 4].'], ['The 1990s were hard: 1990 days.', 'In the 1990s it was hard [p. 4].']]) t('unità giusta: ' + testo, testo, pag, '');

console.log('CONVERSIONI CON I NUMERI A PAROLE E LE UNITÀ COMPOSTE (24/12, voce 5.3.d)');
for (const x of ['trecento milligrammi sono 3 g', '300 milligrammi sono tre grammi', 'Mezzo grammo sono 50 mg.', 'mezz\'ora sono 45 minuti', 'half an hour is 45 minutes', 'half a gram is 50 mg', '1 mg/ml è 10 g/l', '60 km/h sono 60 m/s', '2 litri al minuto sono 60 litri all\'ora', 'two hundred and fifty grams is 2.5 kg']) { const c = sb.Numeri.conversione(x); c ? ok++ : ko++; if (!c) console.log('  ✗ conversione storta non vista: ' + x); }
for (const x of ['trecento milligrammi sono 0,3 g', 'Mezzo grammo sono 500 mg.', 'mezz\'ora sono 30 minuti', 'un grammo e mezzo sono 1500 mg', 'two and a half grams are 2500 mg', '1 mg/ml è 1 g/l', '36 km/h sono 10 m/s', 'tre compresse da 500 mg sono 1,5 g', 'due fiale da 5 ml sono 10 ml', 'a day and a half is 36 hours', 'tre quarti d\'ora sono 45 minuti']) { const c = sb.Numeri.conversione(x); c ? ko++ : ok++; if (c) console.log('  ✗ conversione giusta segnalata: ' + x + ' → ' + c); }

console.log('Fedele ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
