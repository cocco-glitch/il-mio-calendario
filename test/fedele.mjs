// test/fedele.mjs — Locale.fedele (07-locale.ts), 21/12/2026 (SCOUT 17 di D, «+ Mio»): i numeri si confrontano per VALORE, non per cifre.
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
vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(QUI, '..', 'src', '07-locale.ts'), 'utf8'), { compilerOptions: { target: ts.ScriptTarget.ES2020 } }).outputText + '\n;this.Locale = Locale;', sb);
const fedele = sb.Locale.fedele;

let ok = 0, ko = 0;
const t = (nome, testo, pagine, atteso) => {
  const r = fedele(testo, pagine), va = atteso === '' ? r === '' : r.startsWith('numeri non nelle pagine') && (!atteso || r.includes(atteso));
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

console.log('Fedele ' + ok + '/' + (ok + ko));
process.exit(ko ? 1 : 0);
