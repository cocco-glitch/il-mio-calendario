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
// ---------- verifica di D (23/12) ----------
const val = (p, x) => P.valuta(x, p).ok, ris = p => { const e = P.esamina(p); return e.length ? 'NO: ' + e : P.risposta(p); };
const prep = (q, p) => { const d = dom(q, p); d.no = P.prepara(d).join(); return d; };
// 1-2. angoli: le funzioni in radianti, i ° convertiti dall'app, anche fuori dal seno
for (const [n, p, r] of [
  ['oscillazione: A·sin(ω·t)', pr(D(['A', 10, 'cm'], ['ω', 2, 'rad/s'], ['t', 0.5, 's']), S(['x', 'A*sin(ω*t)', 'cm'])), '8,415 cm'],
  ['alternating voltage (EN)', pr(D(['V_0', 325, 'V'], ['f', 50, 'Hz'], ['t', 5, 'ms']), S(['V', 'V_0*sin(2*pi*f*t)', 'V'])), '325 V'],
  ['fase in °', pr(D(['V_0', 100, 'V'], ['φ', 30, '°']), S(['V', 'V_0*sin(φ)^2', 'V'])), '25 V'],
  ['fase e tempo insieme', pr(D(['A', 2, 'm'], ['ω', 3, '1/s'], ['t', 0, 's'], ['φ', 90, '°']), S(['x', 'A*sin(ω*t+φ)', 'm'])), '2 m'],
  ['asin in rad', pr(D(['a', 3, 'cm'], ['c', 6, 'cm']), S(['α', 'asin(a/c)', 'rad'])), '0,5236 rad'], ['arctan in °', pr(D(['a', 1, ''], ['b', 1, '']), S(['α', 'arctan(a/b)', '°'])), '45°'],
  ['angolo usato dopo', pr(D(['a', 3, 'm'], ['c', 6, 'm'], ['F', 10, 'N']), S(['α', 'asin(a/c)', '°'], ['P', 'F*sin(α)', 'N'])), '5 N'],
  ['arco', pr(D(['r', 2, 'm'], ['θ', 90, '°']), S(['l', 'r*θ', 'm'])), '3,142 m'], ['arco col giro in gradi', pr(D(['r', 2, 'm'], ['θ', 90, '°']), S(['l', 'θ/360*2*pi*r', 'm'])), '3,142 m'],
  ['sector area, già convertito (EN)', pr(D(['r', 2, 'm'], ['θ', 90, '°']), S(['A', '0.5*r^2*θ*pi/180', 'm^2'])), '3,142 m²'], ['triangolo', pr(D(['α', 50, '°'], ['β', 60, '°']), S(['γ', '180-α-β', '°'])), '70°'],
  ['angolo complementare', pr(D(['F', 10, 'N'], ['θ', 60, '°']), S(['P', 'F*sin(90-θ)', 'N'])), '5 N'], ['gradi sommati', pr(D(['F', 10, 'N'], ['θ', 60, '°']), S(['P', 'F*sin(θ+30)', 'N'])), '10 N'],
  ['velocità angolare in °/s', pr(D(['ω', 90, '°/s'], ['r', 2, 'm']), S(['v', 'ω*r', 'm/s'])), '3,142 m/s'],
  ['decadimento con exp (farmaci)', pr(D(['C_0', 8, 'mg/L'], ['k', 0.1, '1/h'], ['t', 120, 'min']), S(['C', 'C_0*exp(-k*t)', 'mg/L'])), '6,55 mg/L'],
  ['pH con log10', pr(D(['c', 0.001, 'mol/L'], ['c_0', 1, 'mol/L']), S(['pH', '-log10(c/c_0)', ''])), '3'], ['segno ×', pr(D(['a', 2, 'm'], ['b', 3, 'm']), S(['A', 'a × b', 'm^2'])), '6 m²'],
]) t(ris(p) === r, n + ': «' + ris(p) + '», atteso «' + r + '»');
t(/° o rad/.test(P.esamina(pr(D(['F', 10, 'N'], ['θ', 30, '']), S(['P', 'F*sin(θ)', 'N']))).join()) && /° o rad/.test(P.esamina(pr(D(['F', 10, 'N']), S(['P', 'F*sin(30)', 'N']))).join()), 'angolo senza unità dentro il seno: rifiutato');
t(/unità/.test(P.esamina(pr(D(['A', 1, 'm'], ['t', 2, 's']), S(['x', 'A*sin(t)', 'm']))).join()), 'secondi dentro il seno: rifiutato');
{ const d = prep('Una forza di 10 N agisce a 30° dal piano. Quanto vale la componente verticale, in N?', pr(D(['F', 10, 'N'], ['θ', 30, '']), S(['P', 'F*sin(θ)', 'N']))); t(!d.no && d.show === '5 N', 'il testo dice 30°, il dato no: riparato (' + d.no + d.show + ')'); }
// 4. costanti
for (const k of ['E', 'Pi', 'PI', 'G']) t(RegExp('manca il dato «' + k + '»').test(P.esamina(pr(D(['q', 2, 'C']), S(['F', k + '*q', 'C']))).join()), k + ' mai dichiarata non è una costante');
t(ris(pr(D(['E', 3, 'N/C'], ['q', 2, 'C']), S(['F', 'E*q', 'N']))) === '6 N' && ris(pr(D(['r', 1, 'm']), S(['A', 'π*r^2', 'm^2']))) === '3,142 m²' && ris(pr(D(['Π', 3, 'Pa'], ['A', 2, 'm^2']), S(['F', 'Π*A', 'N']))) === '6 N', 'E e Π dichiarate, π minuscola');
// 5. tempi
for (const [n, x] of [['spazi e a capo', '5' + ' '.repeat(160) + 'm\nx'], ['cifre e spazi', '1 '.repeat(3000) + 'x'], ['punti', '5' + '.'.repeat(5000) + 'x'], ['uguali', '='.repeat(5000)], ['unità lunghissima', '5 ' + 'm*'.repeat(3000)], ['parentesi', '5 ' + '/(m'.repeat(2000)]]) {
  const t0 = performance.now(); P.valuta(x, cin); P.manca(x, cin); P.cieco(x, cin); const ms = performance.now() - t0; t(ms < 60, 'tempo, ' + n + ': ' + ms.toFixed(0) + ' ms'); }
// 6. dato e testo dicono la stessa cosa; unità chiesta; percentuali
{ const F = pr(D(['m', 5, 'kg'], ['a', 2, 'm/s^2']), S(['F', 'm*a', 'N'])); t(/altra unità|«5 g»/.test(prep('Un corpo di 5 g accelera a 2 m/s². Che forza agisce, in N?', F).no), 'testo «5 g», dato 5 kg: rifiutato');
  t(prep('A 5-kg block accelerates at 2 m/s^2. What force acts on it, in N?', F).q.endsWith('in N?') && prep('Un blocco di 5000 g accelera a 200 cm/s². Quale forza, in N?', F).q.endsWith('in N?'), 'stesso dato in un’altra unità o col trattino: niente da aggiungere');
  t(/Dati: a = 2 m\/s²\.$/.test(prep('Un corpo di 5 kg accelera per 2 s. Che forza agisce, in N?', F).q), 'il 2 del testo è un tempo: il dato si aggiunge con la sua unità');
  t(/chiede/.test(prep('Un corpo di 5 kg accelera a 2 m/s². Quanta energia, in J?', F).no), 'unità chiesta di un’altra grandezza: rifiutato');
  t(prep('Un corpo di 5 kg accelera a 2 m/s². Che forza agisce, in kN?', F).show === '0,01 kN' && prep('A 5 kg body accelerates at 2 m/s². How many newtons act on it?', F).show === '10 N' && prep('Un corpo di 5 kg accelera a 2 m/s². Qual è, in mN, la forza?', F).show === '10000 mN', 'unità chiesta diversa ma equivalente: il risultato passa a quella'); }
for (const [q, p, r] of [['Una vasca è lunga 2 m, larga 3 m e alta 1 m. Quanti metri cubi d’acqua contiene?', pr(D(['a', 2, 'm'], ['b', 3, 'm'], ['c', 1, 'm']), S(['V', 'a*b*c', 'm^3'])), '6 m³'], ['A tank is 2 m by 3 m by 1 m. How many cubic metres does it hold?', pr(D(['a', 2, 'm'], ['b', 3, 'm'], ['c', 1, 'm']), S(['V', 'a*b*c', 'm^3'])), '6 m³'],
  ['Una carica di 2 C sente 6 J in A. Quanto vale il potenziale elettrico in A?', pr(D(['q', 2, 'C'], ['E', 6, 'J']), S(['V', 'E/q', 'V'])), '3 V'], ['An engine burns 6 kg over 3 km. How many kg does it burn per km?', pr(D(['m', 6, 'kg'], ['d', 3, 'km']), S(['c', 'm/d', 'kg/km'])), '2 kg/km'],
  ['Un corpo passa da 20 °C a 70 °C. Di quanti gradi sale?', pr(D(['T_1', 20, '°C'], ['T_2', 70, '°C']), S(['ΔT', 'T_2-T_1', 'K'])), '50 K'], ['Un angolo di 60° e uno di 50°. Quanti gradi misura il terzo?', pr(D(['a', 60, '°'], ['b', 50, '°']), S(['c', 'pi-a-b', 'rad'])), '70°']]) { const d = prep(q, p); t(!d.no && d.show === r, 'unità chiesta: «' + q.slice(-44) + '» ' + d.show + d.no); }
for (const f of ['a/b*100', '100*a/b', 'a/b', '(a/b)*100']) t(prep('Su 120 pazienti, 30 guariscono. Che percentuale è?', pr(D(['a', 30, 'pazienti'], ['b', 120, 'pazienti']), S(['p', f, '%']))).show === '25%', 'percentuale con ' + f + ': 25%');
for (const f of ['C*(1+i/100)', 'C*(100+i)/100', 'C+C*i/100']) { const d = prep('A sum of 200 € grows by 5%. What is it now, in €?', pr(D(['C', 200, '€'], ['i', 5, '%']), S(['M', f, '€']))); t(d.show === '210 €' || /togli il 100/.test(d.no), 'percentuale dentro la formula, ' + f + ': ' + d.show + d.no); }
t(/togli il 100/.test(P.esamina(pr(D(['a', 3, ''], ['b', 4, '']), S(['p', 'a*100^2/b', '%']))).join()), '100 che resta in una percentuale: rifiutato');
t(prep('Da 20 a 70 °C, 2 kg di acqua (4186 J/(kg·K)). Quanto calore serve, in kJ?', BUONI[12][1]).q.endsWith('in kJ?'), '«da 20 a 70 °C»: l’unità vale per tutti e due');
// 7. risposte giuste scritte come le scrive una persona
const DT = pr(D(['Q', 209300, 'J'], ['m', 1, 'kg'], ['c', 4186, 'J/kg/K']), S(['ΔT', 'Q/(m*c)', 'K'])), TA = pr(D(['p', 101325, 'Pa'], ['V', 24.6, 'L'], ['n', 1, 'mol'], ['R', 8.314, 'J/(mol*K)']), S(['T', 'p*V/(n*R)', 'K']));
{ const d = prep('Si danno 209300 J a 1 kg di acqua (4186 J/(kg·K)). Di quanto sale la temperatura, in °C?', DT); t(!d.no && val(d.num, '50 °C') && val(d.num, '50 K') && val(d.num, '90 °F') && !val(d.num, '323 K'), 'differenza di 50 K: vale anche 50 °C (' + d.no + ')');
  const a = prep('Una mole di gas occupa 24,6 L a 101325 Pa. Qual è la temperatura, in K?', TA); t(!a.no && val(a.num, '27 °C') && !val(a.num, '300 °C'), 'temperatura assoluta di 300 K: 300 °C resta sbagliato (' + a.no + a.show + ')'); }
const uno = (v, u) => pr(D(['a', v, u], ['b', 1, '']), S(['x', 'a*b', u]));
for (const [v, u, ...l] of [[1000, 'm', '1,000 m', '1.000 m', '1 000 m', '1 km'], [12500, 'Pa', '12,500 Pa', '12.500 Pa', '12.5 kPa'], [5, 'N*m', '5 Nm', '5 N·m', '5 N m', '500 Ncm', '5 J'], [120, 'mmHg', '120 mm Hg', '120 mmHg'], [0.05, 'm', '5·10-2 m', '5x10−2 m', '5·10^-2 m', '5 cm', '5e-2 m'],
  [250, 'µg', '250 mcg', '250 ug', '0,25 mg'], [15, 'm/s', '15 metri al secondo', '15 m al secondo', '15 metres per second', '54 chilometri orari', "54 km all'ora", '15 meters every second'], [1100, '€', '€ 1100', '€1.100', '1100 euro', '1100 €'], [5, 's', 'circa 5 s', '≈ 5 s', 't ≈ 5 s', '~5 s', 'about 5 s', '5 s circa', 'ca. 5 s'],
  [2, 'm/s^2', '2 metri al secondo quadrato', '2 metres per second squared', '2 metri al secondo al quadrato'], [3, 'm^3', '3 metri cubi', '3 cubic metres'], [4, 'cm^3', '4 cc', '4 mL'], [6, 'mg/kg/d', '6 mg per kg al giorno', '6 mg/kg per day'], [2, 'A*h', '2 Ah', '2000 mAh']])
  for (const x of l) t(val(uno(v, u), x) && !P.manca(x, uno(v, u)), v + ' ' + u + ': «' + x + '» è giusta' + (P.manca(x, uno(v, u)) ? ' (' + P.manca(x, uno(v, u)) + ')' : ''));
for (const [v, u, x] of [[5, 'N*m', '5 nm'], [15, 'm/s', '15 m per minuto'], [250, 'µg', '250 mg'], [1000, 'm', '1,5 m'], [0.05, 'm', '5·10 m']]) t(!val(uno(v, u), x), v + ' ' + u + ': «' + x + '» resta sbagliata');
// 8. scarto in °C
const TC = pr(D(['T_1', 20, '°C'], ['ΔT', -18.5, 'K']), S(['T_2', 'T_1+ΔT', '°C']));
t(ris(TC) === '1,5 °C' && val(TC, '1,5 °C') && val(TC, '275 K') && val(TC, '2 °C') && !val(TC, '3 °C') && !val(TC, '270 K') && /0,5/.test(P.nota(TC)), 'gradi Celsius: mezzo grado, e «275 K» vale (' + P.nota(TC) + ')');
// 9. (misura con Claude vero, 23/12: 9 scartati su 33) π ed e messi fra i dati: sono costanti note, non dati. Un altro «e» o un altro «pi» resta com'era
const PI = (q, dati, passi) => { const d = { q, num: pr(dati, passi) }, no = P.prepara(d); return { no: no[0] || '', q: d.q, n: d.num.dati.map(x => x.n).join(), r: d.show, e: (d.e || []).join(' ') }; };
for (const [nm, q, dati, passi, r] of [
  ['onda', 'Un’onda ha frequenza 50 Hz. Qual è la pulsazione, in rad/s?', D(['f', 50, 'Hz'], ['pi', 3.14159, '']), S(['ω', '2*pi*f', 'rad/s']), '314,2 rad/s'],
  ['pendulum (EN)', 'A pendulum is 2 m long and g is 9.81 m/s^2. What is its period, in s?', D(['π', 3.14, ''], ['L', 2, 'm'], ['g', 9.81, 'm/s^2']), S(['T', '2*π*sqrt(L/g)', 's']), '2,837 s'],
  ['cerchio, Pi maiuscolo e in rad', 'Un cerchio ha raggio 2 m. Qual è l’area, in m^2?', D(['r', 2, 'm'], ['Pi', 3.1416, 'rad']), S(['A', 'Pi*r^2', 'm^2']), '12,57 m²'],
  ['pi greco per esteso', 'Un cerchio ha raggio 2 m. Qual è la circonferenza, in m?', D(['r', 2, 'm'], ['pi greco', 3.14, '']), S(['C', '2*pi greco*r', 'm']), '12,57 m'],
  ['continuous compounding (EN)', 'You invest 1000 € at 5% for 2 years with continuous compounding. What is the final amount, in €?', D(['C', 1000, '€'], ['i', 5, '%'], ['n', 2, ''], ['e', 2.718, '']), S(['M', 'C*e^(i*n)', '€']), '1105 €']]) {
  const x = PI(q, dati, passi); t(!x.no && x.r === r && !/Dati:/.test(x.q) && !/(?:^|,)(?:pi|π|e|Pi|pi greco)(?:,|$)/.test(x.n) && !/(?:π|pi|\be) = /i.test(x.e), 'costante fra i dati, ' + nm + ': ' + (x.no || x.r + ' | ' + x.q.slice(-40) + ' | ' + x.n)); }
{ let x = PI('Un corpo con carica 1,6·10^-19 C sta in un campo di 100 N/C. Quale forza sente, in N?', D(['e', 1.6e-19, 'C'], ['E', 100, 'N/C']), S(['F', 'e*E', 'N'])); t(!x.no && /^1,6/.test(x.r) && /(^|,)e(,|$)/.test(x.n), '«e» carica elementare resta un dato: ' + (x.no || x.r));
  x = PI('Un’inflazione di 3 punti porta il prezzo da 100 € a quanto, in €?', D(['p', 100, '€'], ['pi', 3, '%']), S(['P', 'p*(1+pi)', '€'])); t(/simbolo/.test(x.no), '«pi» con un altro valore non diventa π: ' + x.no); }
t(/π/.test(P.regola(2)), 'l’istruzione dice che π non va fra i dati');
// 10. (verifica di D, 23/12) il 100 delle percentuali lontano dal suo dato; r = '' → resta scartato
for (const [nm, q, dati, passi, r] of [
  ['interesse semplice', 'Un capitale di 1000 € rende il 5% per 3 anni. Quanto vale l’interesse, in €?', D(['C', 1000, '€'], ['i', 5, '%'], ['t', 3, '']), S(['I', 'C*i*t/100', '€']), '150 €'],
  ['simple interest (EN), 100 davanti', 'You lend 1000 € at 5% for 3 years. What is the interest, in €?', D(['C', 1000, '€'], ['i', 5, '%'], ['t', 3, '']), S(['I', '1/100*C*i*t', '€']), '150 €'],
  ['fra parentesi', 'Un capitale di 1000 € rende il 5% per 3 anni. Quanto vale l’interesse, in €?', D(['C', 1000, '€'], ['i', 5, '%'], ['t', 3, '']), S(['I', '(C*i*t)/100', '€']), '150 €'],
  ['montante', 'Un capitale di 1000 € rende il 5% per 3 anni. Quanto vale il montante, in €?', D(['C', 1000, '€'], ['i', 5, '%'], ['t', 3, '']), S(['M', 'C*(1+i*t/100)', '€']), '1150 €'],
  ['massa della soluzione (EN)', 'A 5% solution holds 10 g of salt. What is its mass, in g?', D(['w', 5, '%'], ['m', 10, 'g']), S(['M', 'm*100/w', 'g']), '200 g'],
  ['percentuale di una percentuale', 'Il 40% è femmina e di queste il 30% fuma. Che percentuale sono le fumatrici?', D(['a', 40, '%'], ['b', 30, '%'], ['k', 1, '']), S(['p', 'a*b*k/100', '%']), '12%'],
  ['due percentuali, un solo 100', 'Di 1000 persone il 40% è femmina e il 30% di queste fuma. Quante fumatrici?', D(['n', 1000, 'persone'], ['a', 40, '%'], ['b', 30, '%']), S(['x', 'n*a*b*1/100', 'persone']), '']]) {
  const x = PI(q, dati, passi); t(r ? !x.no && x.r === r : !!x.no, 'percentuali, ' + nm + ': ' + (x.no || x.r)); }
// il 5% del 20%: 10000 = 100·100, 0,01 = 1/100; (100±x)/100 e 100/(100±x)
{ const C = ['C', 1000, '€'], I = ['i', 5, '%'], J = ['j', 20, '%'], N = ['t', 3, ''];
  for (const [f, dati, r] of [['C*i*j/10000', [C, I, J], '10 €'], ['i*j*C*0.0001', [C, I, J], '10 €'], ['C*i*0.01', [C, I], '50 €'], ['0,01*C*i*t', [C, I, N], '150 €'], ['C*i*j/100', [C, I, J], ''], ['C*i/10000', [C, I], ''],
    ['C*(100+i)/100', [C, I], '1050 €'], ['C*(100-j)/100', [C, J], '800 €'], ['C*(100+i*t)/100', [C, I, N], '1150 €'], ['C*100/(100+j)', [C, J], '833,3 €'], ['100/(100+i*t)*C', [C, I, N], '869,6 €']]) {
    const x = PI(r && f.includes('j') ? 'With 1000 €, 5% and 20%, how much is it, in €?' : 'Con 1000 €, il 5%, il 20% e 3 anni, quanto viene, in €?', D(...dati), S(['x', f, '€'])); t(r ? !x.no && x.r === r : !!x.no, 'percentuali, «' + f + '»: ' + (x.no || x.r)); } }
// (D, 23/12) 100, 10000, 0,01 scritti nel testo sono dati: mai tolti in silenzio. r = '' → scartato; [r] = giusto o scartato, mai altro
{ const F = ['F', 2000, 'N'], R = ['r', 30, '%'], N = ['N', 30000, 'cellule'], G = ['N', 3, ''], J = ['j', 20, '%'], C = ['C', 100, '€'], I = ['i', 5, '%'], K = ['C', 1000, '€'], T = ['t', 2, ''], A = ['a', 30, 'pazienti'], P2 = ['N', 200, 'pazienti'], B = ['b', 100, 'pazienti'];
  for (const [q, dati, f, u, r] of [
    ['Con coefficiente di 0,01, forza di 2000 N e 30 %, quanto vale, in N?', [F, R], '0.01*F*r', 'N', ''],
    ['With a coefficient of 0.01, a force of 2000 N and 30 %, how much is it, in N?', [F, R], 'F*r*0.01', 'N', ''],
    ['Con un coefficiente dell’1%, forza di 2000 N e il 30 %, quanto vale, in N?', [F, R], '0.01*F*r', 'N', ''],
    ...['10000', '10.000', '10 000', '10^4', '10⁴', 'diecimila'].map(z => ['Si contano 30000 cellule in gruppi da ' + z + ': il 30 % è vivo e di queste il 20 % si divide. Quanti gruppi?', [N, R, J], 'N/10000*r*j', '', '']),
    ['30000 cells in groups of 10,000: 30 % are alive and 20 % of them divide. How many groups?', [N, R, J], 'N/10000*r*j', '', ''],
    // il numero sta nel testo per un altro motivo: non si indovina, si scarta (decisione del 23/12: 5 sbagliate in meno per 3 buone)
    ['Si interrogano 200 pazienti e risponde il 30 % (p < 0,01). Quanti rispondono?', [P2, R], 'N*0.01*r', 'pazienti', ''], ['Si interrogano 200 pazienti, livello di significatività 1 %; risponde il 30 %. Quanti rispondono?', [P2, R], 'N*0.01*r', 'pazienti', ''],
    ['Of 200 patients 30 % respond (p = 0.01). How many respond?', [P2, R], '0.01*N*r', 'pazienti', ''], ['In una città di 10000 abitanti si studiano 200 persone: il 30 % fuma, di queste il 20 % ha la tosse. Quante?', [P2, R, J], 'N*r*j/10000', 'pazienti', ''],
    ['In a town of 10,000 people, 200 are studied: 30 % smoke, and 20 % of these cough. How many?', [P2, R, J], 'N*r*j*0.0001', 'pazienti', ''],
    // lo stesso numero messo fra i dati, come chiede la regola: si tiene
    ['Con coefficiente di 0,01, forza di 2000 N e 30 %, quanto vale, in N?', [F, R, ['k', .01, '']], 'k*F*r', 'N', '6 N'], ['Si contano 30000 cellule in gruppi da 10000: il 30 % è vivo e di queste il 20 % si divide. Quanti gruppi?', [N, R, J, ['g', 10000, 'cellule']], 'N/g*r*j', '', '0,18'],
    ['Ci sono 3 gruppi da 10000 cellule, il 30 % è vivo. Quante cellule vive?', [G, R], 'N*10000*r', 'cellule', '9000 cellule'],
    ['There are 3 groups of 10,000 cells, 30 % are alive. How many live cells?', [G, R], 'N*10^4*r', 'cells', '9000 cells'],
    ['Ci sono 3 gruppi da 10.000 cellule, il 30 % è vivo e di queste il 20 % si divide. Quante?', [G, R, J], 'N*10000*r*j', 'cellule', '1800 cellule'],
    ['Ci sono 3 gruppi da cento persone, il 30 % fuma. Quante fumano?', [G, R], 'N*100*r', 'persone', '90 persone'],
    ['Con 3 gruppi in scatole da cento, il 30 % rotto, quante scatole?', [G, R], 'N/100*r', '', ['0,009']],
    ['Un cappotto da 100 € aumenta del 5 %. Di quanto, in €?', [C, I], 'C*i/100', '€', ['5 €']],
    ['A 100 € coat is discounted by 5 % and by 20 %. What is the product, in €?', [C, I, J], 'C*i*j/100', '€', ['1 €']],
    ['Con 1000 € e il 5 %, qual è il valore attuale, in €?', [K, I], 'C*100/(100+i)^2', '€', ''], ['Con il 5 %, quanto vale il fattore?', [I], '100/(100+i)^2', '', ''],
    ['Con 1000 € e il 5 %, quanto viene, in €?', [K, I], 'C/(100+i)/100', '€', ''], ['Con 1000 € e il 5 %, quanto viene, in €?', [K, I], 'C/100/(100+i)', '€', ''], ['Con il 5 %, quanto viene?', [I], 'sqrt(100+i)/100', '', ''],
    ['Con 1000 € al 5 % per 2 anni, quanto viene, in €?', [K, I, T], 'C*i/100(1+t)', '€', ''], ['Con 1000 € e il 5 %, quanto viene, in €?', [K, I], 'C*i*10^-2', '€', ''], ['Con 1000 € e il 5 %, quanto viene, in €?', [K, I], 'C*i*10^(-2)', '€', ''], ['Con 1000 € e il 5 %, quanto viene, in €?', [K, I], 'C*100*i', '€', ''],
    ['Su 100 pazienti, 30 guariscono. Che percentuale è?', [A], 'a/100', '%', '30%'], ['Su 100 pazienti, 30 guariscono. Che percentuale è?', [A, B], 'a/b*100', '%', ['30%']], ['Su 120 pazienti, 30 guariscono. Che percentuale è?', [A, ['b', 120, 'pazienti']], 'a/(b*100)', '%', ''],
    ['Un prezzo passa da 40 € a 50 €. Qual è l’aumento in %?', [['p', 40, '€'], ['s', 50, '€']], '100*(s-p)/p', '%', '25%'], ['Un prezzo passa da 40 € a 50 €. Qual è l’aumento in %?', [['p', 40, '€'], ['s', 50, '€']], '100*(s-p)/p*100', '%', '']]) {
    const x = PI(q, D(...dati), S(['x', f, u])), v = x.no ? '' : x.r; t(Array.isArray(r) ? !v || v === r[0] : v === r, 'il 100 del testo, «' + f + '»' + (/^Con|^With/.test(q) ? '' : ' (' + q.slice(0, 40) + ')') + ': ' + (x.no || x.r)); } }
// i 24 casi di D: [q, dati, formula, unità, giusto, 'deve' = lo scarto non basta]
{ const C = ['C', 1000, '€'], I = ['i', 5, '%'], J = ['j', 20, '%'], R = ['r', 30, '%'], T = ['T', 3, ''], c = ['c', 5, ''], N = ['N', 30000, 'cellule'], G = ['N', 3, ''], solo = l => 'Dati ' + l.map(([n, v, u]) => n + ' = ' + v + ' ' + u).join(', ') + ', quanto viene?';
  for (const [q, dati, f, u, r, deve] of [
    ['Un campo di 50000 m^2 rende 4 t/ha e si perde: resta il 30 %. Quante t restano?', [['A', 50000, 'm^2'], ['q', 4, 't/ha'], R], 'A/10000*q*r', 't', 6], ['Un campo misura 50000 m^2. Quanti ettari sono?', [['A', 50000, 'm^2']], 'A/10000', '', NaN],
    ['Si applica un coefficiente di 0,01 a una forza di 2000 N, ridotta al 30 %. Quanti N?', [['F', 2000, 'N'], R], '0.01*F*r', 'N', 6],
    ['Ci sono 3 gruppi da 10000 cellule; il 30 % è vivo. Quante cellule vive?', [G, R], 'N*10000*r', '', 9000, 1], ['Ci sono 3 gruppi da 10000 cellule; il 30 % è vivo e di queste il 20 % si divide. Quante?', [G, R, J], 'N*10000*r*j', '', 1800, 1],
    ['30000 cellule: 30 % vive, di queste 20 % si divide. Quante?', [N, R, J], 'N*r*j/10000', 'cellule', 1800, 1], ['30000 cellule in gruppi da 10000: 30 % dei gruppi vivi, di cui il 20 % si divide. Quanti gruppi?', [N, R, J], 'N/10000*r*j', '', .18],
    ['', [N, R, J], 'N*0.01*r*0.01*j', 'cellule', 1800, 1], ['', [['N', 100, ''], R], 'N*0,01*r', '', 30, 1], ['', [N, R, J], 'N*0.0001*r*j', 'cellule', 1800, 1],
    ...[['C*100/(100+i+j)', [C, I, J], 800], ['C*(100+i)/100*(100-j)/100', [C, I, J], 840, 1], ['C*(100-i)*(100-j)/10000', [C, I, J], 760], ['C*i/(100+i)', [C, I], 47.62], ['C-C*100/(100+i)', [C, I], 47.62, 1], ['C/((100+i)/100)', [C, I], 952.38, 1], ['C/(100+i)*100', [C, I], 952.38],
      ['C*(100+T*i)/100', [C, T, I], 1150, 1], ['C*(100+2i)/100', [C, I], 1100, 1], ['C*(1.00+0.01*i)', [C, I], 1050, 1], ['C*(100+c)/100', [C, c], 1050, 1], ['C*(100+c*i)/100', [C, c, I], 1250, 1]].map(([f, d, r, k]) => ['', d, f, '€', r, k]),
    ['', [I], '(100+i)^2/100^2', '', 1.1025], ['', [I], '100/(100+i)^2', '', .00907]]) {
    const d = dom(q || solo(dati), pr(D(...dati), S(['x', f, u]))), no = P.prepara(d)[0], y = no ? NaN : P.conto(d.num).pop(); t(no ? !deve : Math.abs(y - r) < .001 * r, 'casi di D, «' + f + '»: ' + (no || y) + ' (giusto ' + r + ')'); } }
// a caso: dopo una riparazione il risultato è quello del conto a mano con le percentuali scritte come numeri (5, non 0,05)
{ let s = 20261223, fatte = 0, male = []; const caso = n => (s = (s * 48271) % 2147483647) % n, uno = l => l[caso(l.length)], val = { C: 1000, k: 3, i: 5, j: 20 };
  const fatt = () => uno(['C', 'k', 'i', 'j', 'i', 'j', '100', '100', '10000', '0.01', '0.0001', '(100+i)', '(100-j)', '(100+k*i)', '(100+i*j)', '(100+k)', '(1+i/100)', '(i+j)', '(i*j)', '(C*i)', '(100*k)', '(100+i)^2', 'i^2', 'sqrt(i)', '100^2']), prod = () => { let f = fatt(); for (let n = 1 + caso(5); n--;) f += uno(['*', '*', '/']) + fatt(); return f; };
  for (let n = 0; n < 9000; n++) { const f = prod() + (caso(5) ? '' : uno(['+', '-']) + prod()), u = caso(4) ? '' : '%', d = dom('Dati C = 1000, k = 3, i = 5 %, j = 20 %, quanto viene?', pr(D(['C', 1000, ''], ['k', 3, ''], ['i', 5, '%'], ['j', 20, '%']), S(['x', f, u])));
    if (P.prepara(d).length) continue; if (!P.valuta(d.show, d.num).ok) male.push('non si rilegge ' + d.show); if (d.num.passi[0].f === f) continue; fatte++;
    const giusto = Function('C,k,i,j,sqrt', 'return ' + f.replace(/\^/g, '**'))(val.C, val.k, val.i, val.j, Math.sqrt), y = P.conto(d.num)[0]; if (Math.abs(y - giusto) > 1e-6 * Math.abs(giusto)) male.push(f + ' [' + u + '] → ' + d.num.passi[0].f + ' = ' + y + ', giusto ' + giusto); }
  t(fatte > 60 && !male.length, 'formule a caso riparate: ' + fatte + ', sbagliate ' + male.length + ' ' + male.slice(0, 12).join(' | ')); }
{ const q = 'Ci sono 3 gruppi da 10000 cellule, il 30 % è vivo. Quante cellule vive?', d = dom(q, pr(D(['N', 3, ''], ['r', 30, '%']), S(['x', 'N*10000*r', 'cellule']))); P.prepara(d); t(!P.esamina(d.num, d.q).length, 'il problema salvato con 10000 nel testo si riapre'); }
// invariante (B, 23/12): la soluzione che l'app mostra, riscritta tale e quale dallo studente, è giusta; per ogni unità e ogni numero
{ const male = [], U = ['1/s', '1/mL', '1/(mol*s)', '1/m^2', '1/m/s', 's^-1', '1/anni', '1/(kg/m)', '/s', 'per mL', 'm/s', 'm/s^2', 'kg*m/s^2', 'J/(mol*K)', 'J/kg/K', 'W/(m^2*K)', 'mol/L', 'mol/L/s', 'L/(mol*s)', 'g/dL', 'mg/kg', 'mmHg', 'kPa', 'N*m', 'kWh', '°C', 'K', '%', '°', 'rad', 'rad/s', 'Hz', 'Bq', 'µg', 'mL/min', '€', '€/kg', 'pazienti', 'casi/anno', 'cells/mL', 'g', 'h', 'km/h', 'cm^3', 'm^3', 'V/m', 'C', 'F', 'Ω', 'T', 'min', 'd', ''];
  for (const u of U) for (const v of [25, 1, .5, 7.25, 100, 123.4, 1200, 1234.5, 25100, 17200000, 1.72e9, .00012, 6.02e23, -3.5]) { const p = pr(D(['a', v, u]), S(['x', 'a', u])); let r; try { if (P.esamina(p).length) continue; r = P.risposta(p); if (P.manca(r, p) || !P.valuta(r, p).ok) male.push(r + ' [' + u + ']'); } catch (e) { male.push(u + ' ' + e.message); } }
  t(!male.length, 'la soluzione mostrata si rilegge giusta: ' + male.length + ' no: ' + male.slice(0, 14).join(' | ')); }
{ const f = pr(D(['n', 100, ''], ['t', 4, 's']), S(['f', 'n/t', '1/s'])), k = pr(D(['n', 17200000, '1/mL']), S(['c', 'n', '1/mL']));
  for (const x of ['25 1/s', '25,0 1/s', '25 1 / s', '25/s', '25 /s', '25 per s', '25 al secondo', '25 per second', '25 s⁻¹', '25 s^-1', '25 Hz']) t(!P.manca(x, f) && P.valuta(x, f).ok, 'unità che comincia con 1/: «' + x + '»');
  for (const x of ['17200000 1/mL', '17.200.000 1/mL', '17 200 000 1/mL', '17200000 /mL', '17200000 per mL', '1,72·10⁷ 1/mL', '17200000 mL^-1', '17 200 /µL']) t(!P.manca(x, k) && P.valuta(x, k).ok, 'conta: «' + x + '»');
  { const m = pr(D(['n', 25100, '1/s']), S(['c', 'n', '1/s'])); t(P.valuta('25 100/s', m).ok && P.valuta('25 100 1/s', m).ok, 'tre cifre dopo lo spazio sono migliaia: 25 100/s = 25100 al secondo'); }
  for (const x of ['251 1/s', '25 s', '25 100/s', '2 5 1/s']) t(!P.valuta(x, f).ok, 'resta sbagliata: «' + x + '»');
  t(P.leggi('25 100 g')?.v[0] === 25100 && P.leggi('1 102,5 €')?.v[0] === 1102.5 && P.leggi('3 100')?.v[0] === 3100, 'lo spazio delle migliaia si legge ancora');
  t(P.risposta(f) === '25 s⁻¹', 'la soluzione si scrive con l’esponente: ' + P.risposta(f)); }
// «ogni 10000 persone-anno»: il risultato è già riferito a quel numero, «1/anni» sarebbe un'unità falsa
for (const [q, u, r] of [['In 5000 persone-anno ci sono 12 casi. Qual è l’incidenza ogni 10000 persone-anno?', '1/anni', '24'], ['There are 12 cases over 5000 person-years. What is the incidence per 10,000 person-years?', '1/years', '24'], ['In 5000 persone-anno ci sono 12 casi. Qual è l’incidenza ogni 10.000 persone-anno?', '1/d', '']]) {
  const x = PI(q, D(['C', 12, ''], ['T', 5000, r ? '' : 'd'], ['K', 10000, '']), S(['I', 'C*K/T', u])); t(r ? x.r === r : !!x.no, 'incidenza, «' + u + '»: ' + (x.no || x.r)); }
// 11. moltiplicazione sottintesa dopo «/»: decide l'unità; se vanno bene tutt'e due le letture si scarta
for (const [nm, q, dati, passi, r] of [
  ['a/2b senza unità', 'Con a = 8 e b = 2 quanto vale x?', D(['a', 8, ''], ['b', 2, '']), S(['x', 'a/2b', '']), ''],
  ['a/(2b)', 'Con a = 8 e b = 2 quanto vale x?', D(['a', 8, ''], ['b', 2, '']), S(['x', 'a/(2b)', '']), '2'],
  ['ratio, a / b c (EN)', 'With a = 8, b = 2 and c = 4, what is x?', D(['a', 8, ''], ['b', 2, ''], ['c', 4, '']), S(['x', 'a/b c', '']), ''],
  ['frazione con la parentesi', 'Con a = 8 e b = 2 quanto vale x?', D(['a', 8, ''], ['b', 2, '']), S(['x', 'a/2(b+1)', '']), ''],
  ['velocità dal tempo doppio', 'Un corpo percorre 20 m due volte in 5 s. Qual è la velocità, in m/s?', D(['s', 20, 'm'], ['t', 5, 's']), S(['v', 's/2t', 'm/s']), '2 m/s'],
  ['kinetic energy (EN)', 'A 2 kg ball moves at 3 m/s. What is its kinetic energy, in J?', D(['m', 2, 'kg'], ['v', 3, 'm/s']), S(['E', '1/2 m v^2', 'J']), '9 J'],
  ['energia cinetica attaccata', 'Una palla di 2 kg va a 3 m/s. Qual è la sua energia cinetica, in J?', D(['m', 2, 'kg'], ['v', 3, 'm/s']), S(['E', '1/2m*v^2', 'J']), '9 J'],
  ['media', 'Due voti, 6 e 8. Qual è la media?', D(['a', 6, ''], ['b', 8, '']), S(['x', '1/2 (a+b)', '']), '7'],
  ['radice al denominatore (EN)', 'With s = 12 and n = 36, what is the standard error?', D(['s', 12, ''], ['n', 36, '']), S(['SE', 's/sqrt(n)', '']), '2']]) {
  const x = PI(q, dati, passi); t(r ? !x.no && x.r === r : !!x.no, 'sottintesa, ' + nm + ': ' + (x.no || x.r)); }
// 12. angoli: gradi e radianti nel testo e nei dati, 45 che non è un angolo, risposta senza unità
{ const A = (u, q) => PI(q, D(['r', 2, 'm'], ['θ', 0.5, u]), S(['h', 'r*sin(θ)', 'm']));
  t(!!A('°', 'Un braccio di 2 m è inclinato di 0,5 rad. Quanto sale, in m?').no && !!A('°', 'A 2 m arm is tilted by 0.5 radians. How high is it, in m?').no, 'testo in rad e dato in °: si scarta');
  t(!A('rad', 'Un braccio di 2 m è inclinato di 0,5 rad. Quanto sale, in m?').no && !A('°', 'Un braccio di 2 m è inclinato di 0,5°. Quanto sale, in m?').no, 'testo e dato con la stessa unità: passa');
  let x = PI('Ognuno dei 4 cavi tira 45 unità, inclinato di 30°. Quanto vale il totale?', D(['n', 4, ''], ['θ', 30, '°']), S(['y', '45*n*sin(θ)', ''])); t(!x.no && x.r === '90', '45 fuori dal seno resta un numero: ' + (x.no || x.r));
  x = PI('Un angolo misura 30°. Quanto vale il seno del complementare?', D(['θ', 30, '°']), S(['y', '2*sin(90-θ)', ''])); t(!x.no && x.r === '1,732', '90 dentro il seno resta un angolo: ' + (x.no || x.r));
  const G = pr(D(['a', 0.2425, '']), S(['θ', 'asin(a)', '°'])); t(ris(G) === '14,03°' && val(G, '14') && val(G, '14°') && val(G, '0,245 rad') && !val(G, '0,245'), 'angolo in °: «0,245» senza unità non vale, «0,245 rad» sì (' + ris(G) + ')'); }
// 13. «gradi» per le temperature
{ const T = { ...pr(D(['T_1', 20, '°C'], ['T_2', 70, '°C']), S(['ΔT', 'T_2-T_1', 'K'])), diff: true }, C = pr(D(['T_1', 20, '°C'], ['ΔT', 15, 'K']), S(['T_2', 'T_1+ΔT', '°C'])), K = pr(D(['T', 300, 'K'], ['k', 2, '']), S(['T_2', 'T*k', 'K']));
  for (const x of ['50 gradi', '50 degrees', '50 gradi centigradi', '50 gradi Celsius', '50 °C', '50 K']) t(val(T, x) && !P.manca(x, T), 'differenza di temperatura: «' + x + '» vale');
  t(val(C, '35 gradi') && val(C, '35 degrees Celsius') && !val(C, '40 gradi'), 'temperatura in °C: «35 gradi» vale'); t(!val(K, '600 gradi'), 'temperatura assoluta in K: «gradi» non basta'); }
// 14. «ogni N» nella risposta: la stessa base si ignora, un'altra si converte, mai «sbagliato» muto. La base è il numero che la domanda nomina dopo «ogni/per/su…» e che moltiplica il risultato
{ const pq = (q, dati, passi) => { const d = { q, num: pr(dati, passi) }, no = P.prepara(d)[0]; t(!no, 'si prepara: ' + q.slice(0, 60) + (no ? ' → ' + no : '')); return d.num; };
  const M = pq('In 5000 persone-anno ci sono 12 casi. Qual è l’incidenza ogni 10000 persone-anno?', D(['n', 12, ''], ['T', 5000, ''], ['k', 10000, '']), S(['y', 'n/T*k', '']));
  const E = pq('There are 12 cases over 5000 person-years. What is the incidence per 10,000 person-years?', D(['n', 12, ''], ['T', 5000, ''], ['k', 10000, '']), S(['y', 'n/T*k', '']));
  const Q = pq('Su 800 pezzi controllati 3 sono difettosi. Quanti pezzi difettosi ci si aspetta ogni 1000 pezzi?', D(['g', 3, 'pezzi'], ['L', 800, 'pezzi'], ['k', 1000, 'pezzi']), S(['y', 'g/L*k', 'pezzi']));
  const G = pq('Un campione di 400 semi pesa 6 g. Quanto pesano, in g, i semi per 1000 unità?', D(['m', 6, 'g'], ['n', 400, ''], ['k', 1000, '']), S(['y', 'm/n*k', 'g']));
  for (const [p, si, no] of [
    [M, ['24 ogni 10000', '24 casi ogni 10.000 persone-anno', '24 casi/10000 abitanti', '24 casi su 10 000', '2,4 ogni 1000', '0,24 ogni 100 persone', '12 ogni 5000', '24/10000', '24 / 10.000', '24 per 10^4', '24 ogni 10⁴ persone', '48/2', '2400/100'], ['24 ogni 5000', '24 ogni 1000', '25 ogni 10000', '2,4 ogni 10000', '25/10000', '24/5000', '24 per 10^3']],
    [E, ['24 cases per 10,000 person-years', '240 per 100,000 people', '24 out of 10,000', '24 per 10^4 person-years'], ['24 per 1,000']],
    [Q, ['3,75 pezzi ogni 1000', '3.75 faulty items in 1000', '0,375 ogni 100', '3,75/1000'], ['3,75 ogni 800', '3,75 ogni 100']],
    [G, ['15 g ogni 1000 semi', '15000 mg per 1000 seeds', '1,5 g ogni 100 semi'], ['15 g ogni 400 semi', '15 mg ogni 1000 semi']]]) {
    for (const x of si) t(val(p, x) && !P.manca(x, p), '«' + x + '» vale'); for (const x of no) t(!val(p, x), '«' + x + '» non vale'); }
  const m = P.valuta('24 ogni 1000', M).motivo; t(/potenza di dieci/.test(m), '«ogni N» sbagliato: si dice perché (' + m + ')');
  for (const [n, x] of [['barre', '1' + '/1'.repeat(2e5)], ['ogni', '1' + ' ogni 1'.repeat(1e5)], ['spazi', '24 ogni' + ' '.repeat(3e5) + '10000']]) { const t0 = performance.now(); P.valuta(x, M); P.manca(x, M); P.cieco(x, M); const ms = performance.now() - t0; t(ms < 200, 'tempo con una base, ' + n + ': ' + ms.toFixed(0) + ' ms'); }
  t(val(M, '24  ogni \n 10000'), 'spazi e a capo in più non contano');
  // un numero tondo che moltiplica il risultato non è una base se la domanda non lo nomina così
  const B = pq('Una coltura parte da 1000 batteri e raddoppia 3 volte. Quanti batteri ci sono alla fine?', D(['N', 1000, 'batteri'], ['n', 3, '']), S(['y', 'N*2^n', 'batteri'])), C = pq('Versi 1000 € al 5% annuo. Quanto hai dopo 1 anno, in €?', D(['C', 1000, '€'], ['i', 5, '%'], ['t', 1, '']), S(['y', 'C*(1+i*t)', '€']));
  for (const [p, si, no] of [[B, ['8000', '8000 batteri'], ['800 per 100', '8000 batteri per 1000', '80 ogni 10']], [C, ['1050', '1050 €'], ['1050 € su 1000', '105 € ogni 100']]]) {
    for (const x of si) t(val(p, x), '«' + x + '» vale'); for (const x of no) { const r = P.valuta(x, p); t(!r.ok && r.motivo, '«' + x + '» non vale, con il perché: ' + r.motivo); } }
  // D (23/12): la domanda non nomina una base e «su 500» è il totale dei dati: si conta la parte, non è un'unità sconosciuta
  for (const [p, si, no] of [
    [pq('In un paese vivono 500 persone e il 4 % è malato. Quanti sono i malati?', D(['N', 500, 'persone'], ['q', 4, '%']), S(['y', 'N*q', 'persone'])), ['20', '20 su 500', '20 malati su 500 persone'], ['4 su 500', '20 su 100', '500 su 20', '20 ogni 500']],
    [pq('A court reviews 250 contracts and 12 % are void. How many contracts are void?', D(['N', 250, 'contracts'], ['q', 12, '%']), S(['y', 'N*q', 'contracts'])), ['30', '30 out of 250', '30 in 250'], ['12 out of 250', '30 out of 300']]]) {
    for (const x of si) t(val(p, x), '«' + x + '» vale: è la parte sul totale'); for (const x of no) t(!val(p, x), '«' + x + '» non vale'); }
  const R = pq('Su 1000 pezzi 3 sono difettosi. Quanti difettosi ci sono in 5000 pezzi?', D(['e', 3, ''], ['b', 1000, ''], ['r', 5000, '']), S(['y', 'e/b*r', ''])); t(val(R, '15') && val(R, '15 in 5000') && !val(R, '15 ogni 1000'), 'la base al denominatore non conta: 15 in 5000 non è 15 ogni 1000');
  const z = pr(D(['a', 650, ''], ['b', 200, '']), S(['y', 'a/b', ''])); t(val(z, '650/200') && val(z, '3,25'), 'una frazione resta una frazione'); const w = P.valuta('3,25 ogni 100 casi', z); t(!w.ok && w.motivo, 'senza una base, «ogni 100» non è mai uno sbagliato muto (' + w.motivo + ')'); }
console.log('Problemi ' + ok + '/' + (ok + ko) + (ko ? '' : ' TUTTO OK')); process.exit(ko ? 1 : 0);
