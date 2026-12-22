// 22/12/2026 (utente: «una formula che crei toppe riguardo potenziali mispronunciation, cose ridondanti»): Pronuncia.detto, scritto → detto a voce.
// Casi scritti apposta, di più materie, IT e EN: stessa notazione delle lezioni vere, nessuna frase copiata dai libri. UGUALI = non devono cambiare.
import fs from 'node:fs'; import path from 'node:path'; import vm from 'node:vm'; import { createRequire } from 'node:module';
const RAD = path.join(path.dirname(new URL(import.meta.url).pathname), '..'), ts = createRequire(import.meta.url)('typescript'), sb = {}; vm.createContext(sb);
vm.runInContext(ts.transpileModule(fs.readFileSync(path.join(RAD, 'src', 'su-richiesta', '07-pronuncia.ts'), 'utf8'), { compilerOptions: { target: 7 } }).outputText + '\n;this.P = Pronuncia;', sb);
const IT = [
  // potenze e pedici seguiti da una lettera
  ['P = I²R', 'P uguale a I al quadrato R'],
  ['g = d²h/dt²', 'g uguale a d al quadrato h fratto d t al quadrato'],
  ['Il volume cresce come r³.', 'Il volume cresce come r al cubo.'],
  ['h = h₀ + u₀t', 'h uguale a h 0 più u 0 t'],
  ['h = ½gt²', 'h uguale a un mezzo g t al quadrato'],
  ['T_max e P_AB', 'T max e P A B'],
  ['u₀ₓ e u₀ᵧ', 'u 0 x e u 0 y'],
  ['a_{tot} = 3', 'a tot uguale a 3'],
  ['U = mgh', 'U uguale a m g h'],
  ['W = −mgh', 'W uguale a meno m g h'],
  ['10⁻⁹ e 2ⁿ', '10 alla meno 9 e 2 alla n'],
  // funzioni, frazioni, modulo, limiti
  ['La domanda è q(p) = 40 − 2p.', 'La domanda è q di p uguale a 40 meno 2p.'],
  ['(p₂ − p₁)/(q₂ − q₁)', 'p 2 meno p 1, tutto fratto (q 2 meno q 1)'],
  ['|x₂ − x₁|', 'modulo di x 2 meno x 1'],
  ['P(A|B) = 0,4', 'P(A dato B) uguale a 0,4'],
  ['tg α = sen α/cos α', 'tangente di alfa uguale a seno di alfa fratto coseno di alfa'],
  ['sen²x + cos²x = 1', 'seno al quadrato di x più coseno al quadrato di x uguale a 1'],
  ['log₁₀ 100 = 2', 'logaritmo in base 10 di 100 uguale a 2'],
  ['lim x→0', 'limite per x che tende a 0 di'],
  ['pH = −log[H⁺]', 'pH uguale a meno logaritmo di H più'],
  ['√25 = 5', 'radice di 25 uguale a 5'],
  ['∫ f(x) dx', 'integrale di f di x d x'],
  ['g′(x) = 2x', 'g primo di x uguale a 2x'],
  // glosse doppie
  ['La lettera ω (omega) indica la pulsazione.', 'La lettera omega indica la pulsazione.'],
  ['La variazione si scrive Δ («delta»).', 'La variazione si scrive delta.'],
  ['L\'angolo ϑ («teta») è retto.', 'L\'angolo theta è retto.'],
  ['Le masse m₁ e m₂ («m uno» e «m due») sono uguali.', 'Le masse m 1 e m 2 sono uguali.'],
  ['Il prezzo p₀ («p con zero») è quello iniziale.', 'Il prezzo p 0 è quello iniziale.'],
  ['Il marketing (marketing) studia il mercato.', 'Il marketing studia il mercato.'],
  // numeri delle formule
  ['F = ma (3.4)', 'F uguale a m a'],
  ['Si usa l\'equazione (4.12).', 'Si usa l\'equazione.'],
  ['L\'equazione (4.12) lega forza e massa.', 'L\'equazione lega forza e massa.'],
  ['Vedi §3.2 (paragrafo 3.2).', 'Vedi paragrafo 3.2.'],
  // unità
  ['Va a 90 km/h, cioè 25 m/s.', 'Va a 90 chilometri all\'ora, cioè 25 metri al secondo.'],
  ['g = 9,8 m/s²', 'g uguale a 9,8 metri al secondo quadrato'],
  ['3 m s⁻¹ e 7 kg/m³', '3 metri al secondo e 7 chilogrammi al metro cubo'],
  ['Un virus misura 100 nm, un batterio 2 µm.', 'Un virus misura 100 nanometri, un batterio 2 micrometri.'],
  ['1 kg in 20 mL a 4 °C', '1 chilogrammo in 20 millilitri a 4 gradi Celsius'],
  ['Un campo di 50 m² rende il 12%.', 'Un campo di 50 metri quadrati rende il 12 per cento.'],
  ['Il triangolo ha un angolo di 60°.', 'Il triangolo ha un angolo di 60 gradi.'],
  // ioni e formule chimiche: numero semplice
  ['CO₂ + H₂O', 'CO 2 più H 2 O'],
  ['Mg²⁺ e OH⁻ in acqua', 'Mg 2 più e OH meno in acqua'],
  ['Na+ entra, K+ esce', 'Na più entra, K più esce'],
  // trattini, frecce, barre, sessi
  ['A −70 °C, da –5 a +5', 'A meno 70 gradi Celsius, da meno 5 a più 5'],
  ['Il re – ormai vecchio – abdicò.', 'Il re, ormai vecchio, abdicò.'],
  ['dal 1861–1870', 'dal 1861 al 1870'],
  ['N − 1 e x - 2', 'N meno 1 e x meno 2'],
  ['maschio (♂) e femmina (♀)', 'maschio e femmina'],
  ['Segno meno → si torna indietro.', 'Segno meno, si torna indietro.'],
  ['N₂ + 3 H₂ → 2 NH₃', 'N 2 più 3 H 2 porta a 2 NH 3'],
  ['O₂(g) e CaO(s)', 'O 2 (g) e CaO(s)'],
  ['Le dimensioni sono M L⁻¹ T⁻².', 'Le dimensioni sono M L alla meno 1 T alla meno 2.'],
  ['Una massa di 6·10²⁴ kg', 'Una massa di 6 per 10 alla 24 chilogrammi'],
  ['Sono ~50 persone | 3 case', 'Sono circa 50 persone, 3 case'],
  ['Accetta elettroni con l\'O₂.', 'Accetta elettroni con l\'O 2.'],
  ['Passaggio 2 – 18/3 = 6', 'Passaggio 2, 18 fratto 3 uguale a 6'],
  ['La lettura va 3\'→5\'.', 'La lettura va 3 primo a 5 primo.'],
  ['CaF₂ → Ca²⁺ + 2 F⁻', 'CaF 2 porta a Ca 2 più, più 2 F meno'],
  ['K = [Ca²⁺][F⁻]²', 'K uguale a Ca 2 più F meno al quadrato'],
  ['30 km / 60 km/h = 0,5 h', '30 chilometri fratto 60 chilometri all\'ora uguale a 0,5 ore'],
  ['p = 50/2 = 5·5 = 25 Pa', 'p uguale a 50 fratto 2 uguale a 5 per 5 uguale a 25 pascal'],
  ['|x₁ − x₂| ≈ 3', 'modulo di x 1 meno x 2 circa uguale a 3'],
  ['t = √(2h/g)', 't uguale a radice di (2h fratto g)'],
  ['sen 90° = 1', 'seno di 90 gradi uguale a 1'],
  ['x = v₀·t', 'x uguale a v 0 per t'],
  // 22/12, giro di B su frasi mai viste: meno scritto «–», isotopi, ordinali, primi, « · » in una formula, glosse in coda
  ['E = 0 – mgℓ sen β = –mgh', 'E uguale a 0 meno m g l seno di beta uguale a meno m g h'],
  ['W = –F·d', 'W uguale a meno F per d'],
  ['a = b - c + 1', 'a uguale a b meno c più 1'],
  ['Il risultato, x = 3 – poi si vedrà – è giusto.', 'Il risultato, x uguale a 3, poi si vedrà, è giusto.'],
  ['Il ¹⁴C data i reperti, il ⁶⁰Co no.', 'Il C 14 data i reperti, il Co 60 no.'],
  ['La legge (3° principio) vale.', 'La legge (3° principio) vale.'],
  ['μ\'/σ\' = 2', 'mu primo fratto sigma primo uguale a 2'],
  ['Il valore μ\' cresce.', 'Il valore mu primo cresce.'],
  ['Q_m\' cresce', 'Q m primo cresce'],
  ['k·√300 = 5', 'k per radice di 300 uguale a 5'],
  ['F = 2 kg · 3 m/s²', 'F uguale a 2 chilogrammi per 3 metri al secondo quadrato'],
  ['Sono 70 battiti/min o 8 joule/s.', 'Sono 70 battiti al minuto o 8 joule al secondo.'],
  ['t = d/v = 48/12 = 4 giorni', 't uguale a d fratto v uguale a 48 fratto 12 uguale a 4 giorni'],
  ['La legge è y = a·x + b + c.', 'La legge è y uguale a a per x più b più c.'],
  ['f(Bb) = 2k(k + 1)', 'f di Bb uguale a 2k(k più 1)'],
  ['m(a + b)', 'm per (a più b)'],
  ['v(t + Δt) e Δ(a + b)', 'v di (t più delta t) e delta di (a più b)'],
  ['Gira a 3 rad/s.', 'Gira a 3 radianti al secondo.'],
  ['a = 2 m · b = 3 m · c = 5 m', 'a uguale a 2 metri · b uguale a 3 metri · c uguale a 5 metri'],
  ['Il rapporto ¹³C/¹²C cala.', 'Il rapporto C 13, C 12 cala.'],
  ['Un tetto inclinato di 35° regge la neve di 2° grado.', 'Un tetto inclinato di 35 gradi regge la neve di 2° grado.'],
  ['h_a = 5 → h_a = 3', 'h a uguale a 5 porta a h a uguale a 3'],
  ['Sono 6,02 · 10²³ particelle.', 'Sono 6,02 per 10 alla 23 particelle.'],
  ['Vale 3,5 · (2,1)²', 'Vale 3,5 per (2,1) al quadrato'],
  ['Serve 2 kg massa · 3 m/s²', 'Serve 2 chilogrammi massa per 3 metri al secondo quadrato'],
  ['ℓ1 e ℓ₂', 'l 1 e l 2'],
  ['W_{A→B}', 'W da A a B'],
  ['Il simbolo Σ (Σ, «sigma»: la somma)', 'Il simbolo sigma (la somma)'],
  ['(β, «beta», e θ, «teta», sono angoli)', '(beta e theta sono angoli)'],
  ['mgh = ½mv²', 'm g h uguale a un mezzo m v al quadrato'],
  ['F = mg·sen α', 'F uguale a m g per seno di alfa'],
  ['Il filamento va da 5′ a 3′.', 'Il filamento va da 5 primo a 3 primo.'],
  // formula lunga: una pausa breve prima e dopo
  ['Il costo totale C = F + v·q + s²/2 cresce con q.', 'Il costo totale, C uguale a F più v per q più s al quadrato fratto 2, cresce con q.'],
];
const EN = [
  ['F = ma²b', 'F equals m a squared b'],
  ['v₀t + ½at²', 'v 0 t plus one half a t squared'],
  ['ΔG = −RT ln K (5.3)', 'delta G equals minus RT natural log of K'],
  ['f(x) = (a + b)/(c − d)', 'f of x equals a plus b, all over (c minus d)'],
  ['The slope is dy/dx = 2.', 'The slope is d y over d x equals 2.'],
  ['It moves at 5 m/s², then 1 km/h.', 'It moves at 5 meters per second squared, then 1 kilometer per hour.'],
  ['Heat 3 mL to 37 °C.', 'Heat 3 milliliters to 37 degrees Celsius.'],
  ['The angle θ (theta) is small.', 'The angle theta is small.'],
  ['t₁ and t₂ (“t one” and “t two”)', 't 1 and t 2'],
  ['sin θ = 1/2', 'sine of theta equals 1 over 2'],
  ['About 30% of firms, see §2.1.', 'About 30 percent of firms, see section 2.1.'],
  ['between 10–20 years', 'between 10 and 20 years'],
  ['The king – by then old – resigned.', 'The king, by then old, resigned.'],
  ['The ³²S isotope, W = –mgh', 'The S 32 isotope, W equals minus m g h'],
  ['CO₂ + H₂O ⇌ H₂CO₃', 'CO 2 plus H 2 O in equilibrium with H 2 CO 3'],
  ['Ca²⁺ enters', 'Ca 2 plus enters'],
  ['|a − b| ≥ 0', 'the absolute value of a minus b greater than or equal to 0'],
  ['E_K rises', 'E K rises'],
];
const UGUALI = {
  it: ['Il mitocondrio produce energia; il nucleo, no.', 'La scuola italo-tedesca e/o il liceo, 12/03/2026.', 'Un dispositivo di input/output · Studio · Progressi', 'Il complesso APC/C e il genotipo Hb-A/Hb-S.', 'Il 1° gennaio e il 2° principio.',
    'Le pagine 70-80 e gli anni 1950-1973.', 'Gli orbitali 2px e 2py.', 'La media (7.4) supera il valore atteso (6.1).', 'La vitamina C (acido ascorbico) e il gruppo A (tipo 3).', 'Il cane (dog) abbaia.', 'Completa: il ___ è rosso.', 'Costa 5 € al kg.',
    'Vedi l\'art. 12, c. 3, e la Fig. 3(b).', 'Nel 1945 l\'Europa era divisa.', 'Il gruppo –OH è polare.', 'La lim sta in classe, il cos no.', 'Che cos\'è l\'arte?', 'Nel 2020 a Roma c\'erano 3 A e 2 C.', 'F/a è costante.', 'Il costo/beneficio, il logo e la tana.', 'Il sen. Rossi e l\'exp. 3 del laboratorio.'],
  en: ['A well-known state-of-the-art method.', 'A sin is a sin; log in and tan slowly.', 'Supply and/or demand.', 'The dog (cane) barks.', 'Section A (part 3) and vitamin C.', 'Marginal cost, input/cost, a tank, a sink and a logo.'],
};
let ko = 0, n = 0;
const vedi = (t, atteso, l) => { n++; const x = sb.P.detto(t, l); if (x !== atteso) { ko++; console.log('✗ [' + l + '] ' + t + '\n    detto:  ' + x + '\n    atteso: ' + atteso); } };
IT.forEach(([a, b]) => vedi(a, b, 'it')); EN.forEach(([a, b]) => vedi(a, b, 'en')); for (const l of ['it', 'en']) UGUALI[l].forEach(t => vedi(t, t, l));
// nessun simbolo crudo resta, e dirlo due volte non cambia nulla
for (const [t, l] of [...IT.map(x => [x[0], 'it']), ...EN.map(x => [x[0], 'en'])]) { n++; const x = sb.P.detto(t, l), c = x.replace(/ · |\d°/g, '').match(/[_=+−×·²³₀-₉⁰-⁹→′§%|\[\]♀♂␟]/u); if (c || sb.P.detto(x, l) !== x) { ko++; console.log('✗ resta «' + (c || 'cambia al secondo giro') + '»: ' + x + ' / ' + sb.P.detto(x, l)); } }
// tempi: anche i testi peggiori restano sotto 150 ms (la voce parte da un tocco)
for (const t of ['La cellula trasporta ioni attraverso la membrana. '.repeat(40), ' '.repeat(2000), '('.repeat(2000), 'a = b + '.repeat(250), 'x = x₀ + v₀t + ½at² (2.8). '.repeat(70), 'a₁'.repeat(1000), 'x y z '.repeat(330)]) {
  n++; const a = performance.now(); sb.P.detto(t); const ms = performance.now() - a; if (ms > 150) { ko++; console.log('✗ lento: ' + ms.toFixed(0) + ' ms su ' + t.slice(0, 20)); } }
console.log(ko ? 'FALLITI ' + ko + '/' + n : '✓ Superati ' + n + '/' + n + ' (IT ' + (IT.length + UGUALI.it.length) + ', EN ' + (EN.length + UGUALI.en.length) + ')'); process.exit(ko ? 1 : 0);
