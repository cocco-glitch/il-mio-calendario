// M3 (23/12): Problemi (07-problemi.ts), problemi con calcolo. Solo il codice, senza AI né pagina. ⭐ Universalità: fisica, chimica, statistica, economia,
// farmacologia, geometria; testi in italiano e in inglese. Ogni regola ha il caso che la fa scattare e quello che NON la deve far scattare.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
const SRC = join(dirname(fileURLToPath(import.meta.url)), '..', 'src');
const js = ['07-calcolo.ts', 'su-richiesta/07-unita.ts', 'su-richiesta/07-problemi.ts'].map(f => ts.transpile(readFileSync(join(SRC, f), 'utf8'), { target: ts.ScriptTarget.ES2022 })).join('\n');
const P = new Function('h', js + '\nreturn Problemi;')(() => ({}));
let ok = 0, ko = 0;
const t = (c, m) => { c ? ok++ : ko++; if (!c) console.log('  ✗ ' + m); };
const D = (...l) => l.map(([n, v, u]) => ({ n, v, u })), S = (...l) => l.map(([n, f, u, x = 'Applica la regola.']) => ({ n, f, u, t: x }));
const pr = (dati, passi, toll) => ({ dati, passi, ...(toll === undefined ? {} : { toll }) });

// ---------- buoni: [nome, problema, risultato scritto, risposte giuste, risposte sbagliate] ----------
const BUONI = [
  ['cinematica', pr(D(['s', 100, 'm'], ['v', 72, 'km/h']), S(['t', 's/v', 's'])), '5 s', ['5 s', '5s', 't = 5 s', '5,05 s', '5 secondi', '0,005 ks', '5000 ms', '4.95 s', '10/2 s'], ['5 m', '6 s', '-5 s', '50 s']],
  ['dynamics (EN)', pr(D(['F', 10, 'N'], ['m', 2, 'kg'], ['t', 3, 's']), S(['a', 'F/m', 'm/s^2'], ['v', 'a*t', 'm/s'])), '15 m/s', ['15 m/s', '15 m s^-1', '15 m·s⁻¹', '54 km/h', '15 metri/secondo', '54 kilometers/hour'], ['15 m/s²', '5 m/s', '15 km/h']],
  ['caduta con g dato', pr(D(['h', 20, 'm'], ['g', 9.81, 'm/s^2']), S(['v', 'sqrt(2*g*h)', 'm/s'])), '19,81 m/s', ['19,8 m/s', '19.8 m/s', '71,3 km/h'], ['198 m/s']],
  ['piano inclinato', pr(D(['m', 5, 'kg'], ['g', 9.81, 'm/s^2'], ['θ', 30, '°']), S(['F', 'm g sin(θ)', 'N'])), '24,52 N', ['24,5 N', '24,5 kg*m/s^2', '0,0245 kN', '24,5 newton'], ['24,5 J', '24,5 W']],
  ['gas ideale', pr(D(['n', 2, 'mol'], ['R', 8.314, 'J/(mol*K)'], ['T', 300, 'K'], ['V', 50, 'L']), S(['p', 'n*R*T/V', 'kPa'])), '99,77 kPa', ['99,8 kPa', '99800 Pa', '0,998 bar', '0,985 atm', '748 mmHg', '9,98·10^4 Pa', '9,98e4 Pa', '9,98 x 10⁴ Pa'], ['99,8 Pa', '99,8 N']],
  ['molarity (EN)', pr(D(['m', 5.85, 'g'], ['M_m', 58.5, 'g/mol'], ['V', 500, 'mL']), S(['n', 'm/M_m', 'mol'], ['c', 'n/V', 'mol/L'])), '0,2 mol/L', ['0,2 mol/L', '0.2 M', '200 mM', ',2 mol/L'], ['0,1 mol', '2 mol/L']],
  ['dose', pr(D(['d', 5, 'mg/kg/die'], ['m', 70, 'kg']), S(['D', 'd*m', 'mg/die'])), '350 mg/die', ['350 mg/die', '350 mg/giorno', '0,35 g/die'], ['350 g/die', '35 mg/die']],
  ['punteggio z', pr(D(['x', 130, ''], ['μ', 100, ''], ['σ', 15, '']), S(['z', '(x-μ)/σ', ''])), '2', ['2', '2,0', 'z = 2'], ['-2', '3', '2 m']],
  ['standard error (EN)', pr(D(['s', 12, ''], ['n', 36, '']), S(['SE', 's/sqrt(n)', ''])), '2', ['2', '2.02'], ['0,33', '2,2']],
  ['percentuale', pr(D(['a', 30, 'pazienti'], ['b', 120, 'pazienti']), S(['p', 'a/b', '%'])), '25%', ['25%', '25 %', '25', '0,25', '25 per cento'], ['30%', '4', '2,5']],
  ['interesse composto', pr(D(['C', 1000, '€'], ['i', 5, '%'], ['n', 2, '']), S(['M', 'C*(1+i)^n', '€'])), '1102,5 €'.replace('1102,5', '1103'), ['1102,50 €', '1.102,50 €', '1102,5', '1103 euro', '1 102,5 €'], ['1100,5 €'.replace('1100,5', '1000'), '11025 €']],
  ['conteggio esatto', pr(D(['a', 12, 'file'], ['b', 8, 'posti/file']), S(['n', 'a*b', 'posti'])), '96 posti', ['96', '96 posti', '96,0'], ['95', '97 posti']],
  ['temperature in °C come differenza', pr(D(['m', 2, 'kg'], ['c', 4186, 'J/kg/K'], ['T_1', 20, '°C'], ['T_2', 70, '°C']), S(['Q', 'm*c*(T_2-T_1)', 'kJ'])), '418,6 kJ', ['419 kJ', '4,19·10^5 J', '100 kcal'], ['419 J']],
  ['risultato in °C', pr(D(['T_1', 20, '°C'], ['ΔT', 15, 'K']), S(['T_2', 'T_1+ΔT', '°C'])), '35 °C', ['35 °C', '308 K', '35 C', '95 °F'], ['35 K', '40 °C']],
  ['angolo dal seno', pr(D(['a', 3, 'cm'], ['c', 6, 'cm']), S(['α', 'asin(a/c)', '°'])), '30°', ['30°', '30', '30 gradi', '0,5236 rad'], ['0,5°', '60°']],
  ['numeri grandi', pr(D(['m', 1, 'g'], ['c', 3e8, 'm/s']), S(['E', 'm*c^2', 'J'])), '9·10¹³ J', ['9·10^13 J', '9e13 J', '9*10^13 J', '90 TJ'.replace('TJ', 'GJ').replace('90', '90000'), '9 × 10¹³ J'], ['9·10^12 J', '10^13 J']],
  ['decibel, logaritmo di un rapporto', pr(D(['I', 1e-6, 'W/m^2'], ['I_0', 1e-12, 'W/m^2']), S(['L', '10*log(I/I_0)', 'dB'])), '60 dB', ['60 dB', '60'], ['6 dB', '55 dB']],
  ['capacitor (EN)', pr(D(['C', 2, 'µF'], ['V', 12, 'V']), S(['Q', 'C*V', 'µC'])), '24 µC', ['24 µC', '2,4·10^-5 C', '24 uC'], ['24 C', '24 µF']],
  ['campo magnetico', pr(D(['F', 0.3, 'N'], ['I', 2, 'A'], ['l', 50, 'cm']), S(['B', 'F/(I*l)', 'T'])), '0,3 T', ['0,3 T', '300 mT'], ['0,3 mT', '0,3 Wb']],
];
for (const [n, p, r, si, no] of BUONI) {
  t(!P.esamina(p).length, n + ': deve passare, invece «' + P.esamina(p) + '»');
  t(P.risposta(p) === r, n + ': risultato «' + P.risposta(p) + '», atteso «' + r + '»');
  for (const x of si) { t(P.valuta(x, p).ok, n + ': «' + x + '» è giusta'); t(!P.manca(x, p), n + ': «' + x + '» non manca di niente, invece «' + P.manca(x, p) + '»'); }
  for (const x of no) t(!P.valuta(x, p).ok, n + ': «' + x + '» è sbagliata');
}
// ---------- cattivi: l'AI sbaglia formula, unità, simboli ----------
const g = ['g', 9.81, 'm/s^2'];
const CATTIVI = [
  ['formula capovolta', pr(D(['s', 100, 'm'], ['v', 20, 'm/s']), S(['t', 'v/s', 's'])), /unità/],
  ['manca il quadrato', pr(D(['m', 2, 'kg'], ['v', 3, 'm/s']), S(['E', '0.5*m*v', 'J'])), /unità/],
  ['somma di grandezze diverse', pr(D(['a', 2, 'm'], ['b', 3, 's']), S(['c', 'a+b', 'm'])), /unità/],
  ['unità dichiarata sbagliata', pr(D(['F', 10, 'N'], ['A', 2, 'm^2']), S(['p', 'F/A', 'J'])), /unità/],
  ['costante scritta come numero nudo', pr(D(['m', 2, 'kg']), S(['P', 'm*9.81', 'N'])), /unità/],
  ['g non dichiarata', pr(D(['m', 2, 'kg']), S(['P', 'm*g', 'N'])), /manca il dato «g»/],
  ['simbolo mai visto', pr(D(['m', 2, 'kg']), S(['P', 'm*k', 'N'])), /manca il dato «k»/],
  ['passaggio usato prima', pr(D(['m', 2, 'kg'], g), S(['x', 'P*2', 'N'], ['P', 'm*g', 'N'])), /manca il dato «P»/],
  ['°C come temperatura assoluta', pr(D(['n', 1, 'mol'], ['R', 8.314, 'J/(mol*K)'], ['T', 27, '°C'], ['V', 1, 'm^3']), S(['p', 'n*R*T/V', 'Pa'])), /usa K/],
  ['differenza scritta in °C', pr(D(['m', 1, 'kg'], ['c', 4186, 'J/kg/K'], ['ΔT', 10, '°C']), S(['Q', 'm*c*ΔT', 'J'])), /usa K/],
  ['gradi fuori dal seno', pr(D(['r', 2, 'm'], ['θ', 90, '°']), S(['l', 'r*θ', 'm'])), /usa rad/],
  ['simbolo ripetuto', pr(D(['a', 1, 'm'], ['a', 2, 'm']), S(['b', 'a*2', 'm'])), /ripetuto/],
  ['risultato zero', pr(D(['a', 1, 'm']), S(['b', 'a-a', 'm'])), /zero/],
  ['divisione per zero', pr(D(['a', 1, 'm'], ['b', 0, 's']), S(['c', 'a/b', 'm/s'])), /finito/],
  ['formula che non si legge', pr(D(['a', 1, 'm']), S(['b', 'a*(2', 'm'])), /parentesi|incompleta/],
  ['codice al posto della formula', pr(D(['a', 1, 'm']), S(['b', 'alert(1)', 'm'])), /manca il dato «alert»/],
  ['niente dati', pr([], S(['b', '2', 'm'])), /servono/], ['numero non valido', pr(D(['a', NaN, 'm']), S(['b', 'a', 'm'])), /male/],
];
for (const [n, p, re] of CATTIVI) t(re.test(P.esamina(p).join()), n + ': rifiutato col motivo, invece «' + P.esamina(p) + '»');
// ---------- che cosa manca, senza dire se il numero è giusto ----------
const cin = BUONI[0][1], din = BUONI[1][1], zeta = BUONI[7][1];
t(P.manca('5', cin) === P.manca('77', cin) && /unità/.test(P.manca('5', cin)), 'unità mancante: stesso messaggio col numero giusto e con quello sbagliato');
t(/numero/.test(P.manca('non so', cin)) && /numero/.test(P.manca('', cin)) && P.manca('abc', zeta) === 'Scrivi un numero.', 'niente numero');
t(/«pippo»/.test(P.manca('5 pippo', cin)) && !P.manca('2', zeta), 'unità che non esiste; numero puro senza unità va bene');
// ---------- il motivo dell'errore ----------
const mot = (x, p) => P.valuta(x, p).motivo;
t(/altra grandezza.*«s»/.test(mot('5 m', cin)), 'motivo: unità di un’altra grandezza');
t(/segno/.test(mot('-15 m/s', din)), 'motivo: segno'); t(/passaggio 1 di 2/.test(mot('5 m/s', din)), 'motivo: fermo al primo passaggio (' + mot('5 m/s', din) + ')');
t(/senza convertire/.test(mot('1,39 s', cin)), 'motivo: unità non convertite'); t(/potenza di dieci/.test(mot('0,5 s', cin)), 'motivo: potenza di dieci');
t(/quasi/.test(mot('5,2 s', cin)), 'motivo: arrotondato troppo presto'); t(mot('8,3 s', cin) === '', 'nessun motivo inventato quando non si sa');
// ---------- due letture del punto, scarto, passaggi ----------
t(P.leggi('1.230 m').v.join() === '1.23,1230' && P.leggi('0.230 m').v.join() === '0.23' && P.leggi('1.230,5 m').v.join() === '1230.5' && P.leggi('1,234,567').v.join() === '1234567', 'punto e virgola, all’italiana e all’inglese');
t(!P.valuta('5,3 s', cin).ok && P.valuta('5,3 s', { ...cin, toll: .08 }).ok && P.valuta('5,05 s', { ...cin, toll: 9 }).ok && !P.valuta('5,3 s', { ...cin, toll: 9 }).ok, 'scarto dichiarato; uno assurdo non vale');
t(/scarto del 2%/.test(P.nota(cin)) && /esatto/.test(P.nota(BUONI[11][1])) && !/unità/.test(P.nota(zeta)), 'nota: scarto dichiarato, numero esatto per i conteggi, niente unità per un numero puro');
t(P.riga(cin, 0) === 't = s / v = (100 m) / (72 km/h) = 5 s', 'passaggio scritto: ' + P.riga(cin, 0));
t(P.riga(BUONI[2][1], 0) === 'v = √(2 · g · h) = √(2 · (9,81 m/s²) · (20 m)) = 19,81 m/s', 'passaggio con radice: ' + P.riga(BUONI[2][1], 0));
t(P.riga(pr(D(['m', 2, 'kg'], ['v', 3, 'm/s']), S(['E', '0.5*m*v^2', 'J'])), 0) === 'E = 0,5 · m · v² = 0,5 · (2 kg) · (3 m/s)² = 9 J', 'passaggio col numero nella formula: virgola');
t(P.riga(zeta, 0) === 'z = (x − μ) / σ = (130 − 100) / 15 = 2', 'passaggio senza unità: ' + P.riga(zeta, 0));
const f = s => s, h0 = P.passiHtml(din, 0, f), h1 = P.passiHtml(din, 1, f), h2 = P.passiHtml(din, 2, f);
t(!/<li/.test(h0) && /Passaggio 1 di 2/.test(h0) && (h1.match(/<li/g) || []).length === 1 && !h1.includes('15 m/s') && /Passaggio 2 di 2/.test(h1) && h2.includes('15 m/s') && !/<button/.test(h2), 'passaggi uno alla volta; la risposta solo con l’ultimo');
// ---------- prepara: ripara prima di scartare ----------
const dom = (q, p) => ({ q, num: JSON.parse(JSON.stringify(p)), t: 'fill' });
{ const d = dom('Un sasso cade da 20 m. Con che velocità arriva a terra, in m/s?', BUONI[2][1]); t(!P.prepara(d).length && / Dati: g = 9,81 m\/s²\.$/.test(d.q) && d.a[0] === '19,81 m/s' && d.e.length === 3 && d.show === '19,81 m/s', 'costante non scritta nel testo: aggiunta (' + d.q + ')');
  const q = d.q; P.prepara(d); t(d.q === q, 'la seconda volta non la ripete'); }
{ const d = dom('A car covers 100 m at 72 km/h. How long does it take, in s?', { ...cin, passi: S(['t', 's/v', 's', 'Dividi 100 m per 20 m/s: fa 7 s.']) }); t(!P.prepara(d).length && !/7 s/.test(d.e.join()) && /Calcola t\. t = s \/ v/.test(d.e[1]), 'numero sbagliato nella frase del passaggio: via la frase, resta il conto (' + d.e[1] + ')'); }
t(/contiene già/.test(P.prepara(dom('Percorre 100 m a 72 km/h in 5 s. Quanto ci mette?', cin)).join()), 'il testo dice già il risultato: rifiutato');
t(!P.prepara(dom('Un’auto percorre 100 m a 72 km/h. Quanti secondi impiega?', cin)).length, 'testo buono');
// ---------- risposta del revisore cieco e forma da un file ----------
t(!P.cieco('5 s', cin) && !P.cieco('t = s/v = 100/20 = 5 s', cin) && !P.cieco('Impiega 5 s, perché v = 20 m/s', cin) && P.cieco('Impiega 7 s', cin) && P.cieco('non si può calcolare', cin), 'revisore cieco: il valore giusto dentro una frase');
{ const x = P.forma({ dati: [{ n: 's', v: '1,5·10^3', u: 'm' }, null, { n: 'v', v: 3, u: 'm/s' }], passi: [{ t: 'x', n: 't', f: 't = s/v', u: 's' }] }); t(x.dati.length === 2 && x.dati[0].v === 1500 && x.passi[0].f === 's/v' && !P.esamina(x).length, 'forma: numeri come testo, «t = …» nella formula, voci vuote'); }
t(P.esamina(P.forma({})).length && P.esamina(P.forma({ dati: 'x', passi: [{ f: {} }] })).length, 'forma: un oggetto qualsiasi non fa danni');
console.log('Problemi ' + ok + '/' + (ok + ko) + (ko ? '' : ' TUTTO OK')); process.exit(ko ? 1 : 0);
