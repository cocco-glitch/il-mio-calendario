// =====================================================================
// 07-pronuncia.ts — come si dice a voce un testo scritto (22/12/2026, richiesta dell'utente: «una formula che crei toppe riguardo potenziali
// mispronunciation, cose ridondanti»). Fuori da app.js: serve solo a voce accesa (VoceStudio, lezione, quiz, flashcard).
// Simboli e notazione → parole nella lingua della lettura. ⭐ universalità: solo notazione (greche, pedici, potenze, frazioni, relazioni,
// unità SI, funzioni, ioni), nessun lessico di materia; IT e EN. Nel dubbio si lascia com'è: prosa, «e/o», date, sigle con barra o trattino,
// « · » tra parole. Il testo a schermo non cambia mai. Casi: test/pronuncia.mjs. Come suona si giudica solo ascoltando.
// Formula lunga (una relazione e almeno 3 segni): una virgola prima e dopo, cioè una pausa breve senza spezzare la frase.
// =====================================================================
const Pronuncia = (() => {
  const GRECHE = 'αβγδεζηθικλμνξοπρστυφχψω';
  const NOMI_GR = { it: 'alfa beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi_greco rho sigma tau ipsilon fi chi psi omega', en: 'alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega' };
  /** Segno|italiano|inglese: si dice con uno spazio prima e dopo. */
  const SEGNI = ('≤|minore o uguale a|less than or equal to;≥|maggiore o uguale a|greater than or equal to;≠|diverso da|not equal to;[≈≃≅]|circa uguale a|approximately equal to;±|più o meno|plus or minus;×|per|times;'
    + '≪|molto minore di|much less than;≫|molto maggiore di|much greater than;<|minore di|less than;>|maggiore di|greater than;=+|uguale a|equals;÷|diviso|divided by;\\+|più|plus;−|meno|minus;∝|proporzionale a|proportional to;'
    + '∞|infinito|infinity;∫|integrale di|the integral of;[∑Σ](?=\\s*\\p{L})|somma di|the sum of;∂|d|d;∈|appartiene a|in;∩|intersezione|intersection;∪|unione|union;√|radice di|the square root of;→|porta a|leads to;[⇒⟹]|quindi|therefore;[⇌⇄]|in equilibrio con|in equilibrium with;'
    + '↑|freccia in su|up arrow;↓|freccia in giù|down arrow;~(?=\\s?\\d)|circa|about;♀|femmina|female;♂|maschio|male;‰|per mille|per thousand;(?<=\\d)\\s*%|per cento|percent;§+|paragrafo|section;½|un mezzo|one half;⅓|un terzo|one third;⅔|due terzi|two thirds;¼|un quarto|one quarter;¾|tre quarti|three quarters;Å|angstrom|angstroms')
    .split(';').map(x => { const [k, it, en] = x.split('|'); return { re: RegExp('\\s*' + k + '\\s*', 'gu'), it: ' ' + it + ' ', en: ' ' + en + ' ' }; });
  const SU = '⁰¹²³⁴⁵⁶⁷⁸⁹ⁿⁱᵃ-ᵡˣ', GIU = '₀-₎ₐ-ₜᵢ-ᵪ', nudo = (x: string) => x.replace(/ᵧ/g, 'y').normalize('NFKC').replace(/−/g, '-'), RAPP = '[=+−×·√<>≤≥≈∝±²³½]';   // ᵧ sta per la y, che in pedice non esiste
  // operando di una frazione: breve, con eventuali apici e pedici; i pedici sono già nella forma «␟…␟»
  const OP = '(√?(?:\\d+(?:[.,]\\d+)?|[\\p{L}\\p{N}]{1,2})(?:(?:[' + SU + '⁻]|␟[^␟]*␟|′)+[\\p{L}]?(?:[' + SU + '⁻]|␟[^␟]*␟)*)?)', FRAZ = RegExp('(?<![\\p{L}\\p{N}/␟]-?)' + OP + '\\s*\\/\\s*' + OP + '(?!-?[\\p{L}\\p{N}/])', 'gu');
  // formula lunga: almeno 4 termini legati da 3 segni; un termine può avere più fattori («½ m v²»)
  const FN = '(?:cos|sen|sin|tg|tan|ln|log|exp|lim)', TERM = '(?:[^\\s=+−<>≤≥≈∝→/.;:!?,]|[.,](?=\\d))+', FATT = '(?: (?![aeioèy] )(?:' + FN + ' ?)?(?:[(√½∫α-ωΑ-Ω]|\\p{L}(?!\\p{L}))[^\\s=+−<>≤≥≈∝→/.;:!?,]*)*';
  const LUNGA_F = RegExp('(?<=^|\\s)[−-]?(?!\\p{L}{2,}\\s|[aeioèé] [^=+−<>≤≥≈∝→/])' + TERM + FATT + '(?:\\s*[=+−<>≤≥≈∝→/]\\s*' + TERM + FATT + '){3,}', 'gu');
  // unità SI: prefisso + base, solo dopo un numero o in un'unità composta; una lettera sola che può essere altro (A, C, F, T, N, H) vuole il prefisso
  const PREF: Record<string, string> = { p: 'pico', n: 'nano', µ: 'micro', μ: 'micro', m: 'milli', c: 'centi', d: 'deci', h: 'etto|hecto', k: 'chilo|kilo', M: 'mega', G: 'giga' };
  const BASI: Record<string, string> = { m: 'metro metri meter meters', g: 'grammo grammi gram grams', s: 'secondo secondi second seconds', L: 'litro litri liter liters', l: 'litro litri liter liters', mol: 'mole moli mole moles', J: 'joule joule joule joules',
    W: 'watt watt watt watts', V: 'volt volt volt volts', Hz: 'hertz hertz hertz hertz', Pa: 'pascal pascal pascal pascals', eV: 'elettronvolt elettronvolt electronvolt electronvolts', K: 'kelvin kelvin kelvin kelvins', cal: 'caloria calorie calorie calories',
    N: 'newton newton newton newtons', A: 'ampere ampere ampere amperes', C: 'coulomb coulomb coulomb coulombs', F: 'farad farad farad farads', T: 'tesla tesla tesla teslas', rad: 'radiante radianti radian radians', min: 'minuto minuti minute minutes', h: 'ora ore hour hours' };
  const UN = '(?:[pnµμmcdhkMG]?(?:mol|cal|Hz|Pa|eV|[mgsLlJWVKNACFT])|min|rad|h)(?![\\p{L}\\d\'’])', ES = '(?:[²³]|⁻[¹²³])?', UNITA = '(' + UN + ES + ')((?:\\s*[/·]\\s*' + UN + ES + '|[ ·]' + UN + '⁻[¹²³])*)(?![\\p{L}\\d(\\/])';
  const MISURA = RegExp('(\\d(?:[\\d.,]*\\d)?[' + SU + '⁻]*)(\\s*)' + UNITA, 'gu'), COMPOSTA = RegExp('(?<![\\p{L}\\p{N}/␟])(?<![=<>] ?|(?<!\\p{L})\\p{Lu} )' + UNITA, 'gu');
  const DOPO = RegExp('^ ?' + UN, 'u');
  const FUNZ: Record<string, string> = { cos: 'coseno|cosine', sen: 'seno|sine', sin: 'seno|sine', tg: 'tangente|tangent', tan: 'tangente|tangent', ln: 'logaritmo naturale|natural log', log: 'logaritmo|log', exp: 'esponenziale|exponential', lim: 'limite|limit' };
  const NUM = new Map('zero uno due tre quattro cinque sei sette otto nove dieci|zero one two three four five six seven eight nine ten'.split('|').flatMap(x => x.split(' ').map((w, i): [string, string] => [w, String(i)])));
  /** Uguali a voce? Lettere e cifre senza virgolette, accenti e varianti di grafia (theta/teta, alpha/alfa); i numeri in lettere tornano cifre. */
  const suono = (x: string) => x.toLowerCase().normalize('NFKD').replace(/[^\p{L}\p{N} ]/gu, ' ').trim().split(/\s+/).filter(w => w && !/^(greco|con)$/.test(w)).map(w => NUM.get(w) || w.replace(/ph/g, 'f').replace(/h/g, '').replace(/y/g, 'i'));
  // 23/12 (utente: la voce dice «aperta parentesi»): le parentesi di prosa diventano una pausa. Di prosa: dentro c'è una parola che non è un segno detto a
  // parole, una greca, una funzione o un'unità; oppure un dato breve dopo una parola («La media (7.4)»). Attorno a una formula restano.
  const FORMULA = new Set((SEGNI.map(g => g.it + g.en).join(' ') + ' ' + NOMI_GR.it + ' ' + NOMI_GR.en + ' ' + Object.values(FUNZ).join(' ') + ' ' + Object.values(BASI).join(' ') + ' fratto over tutto all quadrato quadrati squared cubo cubi cubed alla power primo prime modulo absolute value dato given').split(/[^\p{L}]+/u));
  const prosa = (x: string, n: number) => (x.match(/\p{L}+/gu) || []).some(w => w.length >= n && !FORMULA.has(w.toLowerCase()));
  function detto(testo: string, l: 'it' | 'en' = 'it'): string {
    const it = l !== 'en', d = (a: string, b: string) => it ? a : b, scegli = (x: string) => { const [a, b] = x.split('|'); return d(a, b || a); };
    const pot = (e: string) => { const m = e[0] === '-', v = e.replace(/^[-+]/, ''); return ' ' + (e === '2' ? d('al quadrato', 'squared') : e === '3' ? d('al cubo', 'cubed') : d('alla ', 'to the ') + (m ? d('meno ', 'minus ') : '') + v) + ' '; };
    const nome = (u: string, uno: boolean): string => { const g = BASI[u] ? ['', u] : [scegli(PREF[u[0]]), u.slice(1)]; return g[0] + BASI[g[1]].split(' ')[(it ? 0 : 2) + (uno ? 0 : 1)]; };
    const unita = (u: string, uno: boolean, sotto = false): string => { const m = u.match(/^(.*?)(⁻?)([¹²³]?)$/)!, n = nome(m[1], uno || sotto), q = m[3] === '²' ? d(uno || sotto ? 'quadrato' : 'quadrati', 'squared') : m[3] === '³' ? d(uno || sotto ? 'cubo' : 'cubi', 'cubed') : '';
      return (sotto || m[2] ? d(m[1] === 'h' ? 'all\'' : /mol$|cal$/.test(m[1]) ? 'per ' : 'al ', 'per ') : '') + (m[2] && !sotto ? nome(m[1], true) + (q ? ' ' + d(q.replace(/i$/, 'o'), q) : '') : n + (q ? ' ' + q : '')); };
    const misura = (a: string, resto: string, uno: boolean) => unita(a, uno) + [...resto.matchAll(RegExp('([/· ])\\s*(' + UN + ES + ')', 'gu'))].map(x => ' ' + (x[2].includes('⁻') || x[1] === '/' ? '' : d('per ', '')) + unita(x[2], uno && x[1] !== '/', x[1] === '/' && !x[2].includes('⁻'))).join('');
    let s = String(testo || '').replace(/(?<=\d) ?\* ?(?=\d)/g, '×').replace(/\*+/g, '').replace(/\u2206/g, 'Δ').replace(/[ \t\u00a0]+/g, ' ').replace(/([a-z]*)ℓ(?=(\d?))/g, (_, a: string, n: string) => [...a, 'l'].join(' ') + (n ? ' ' : '')).replace(/ʹ/g, '′').replace(/⟶/g, '→').replace(/\[([^\[\]]*)\](?=[⁰¹²³⁴-⁹⁻ⁿ])/g, ' $1␟␟').replace(/\[([^\[\]]*)\]/g, ' $1 ')
      .replace(/(?<=(?<!['\d.,])\d)'(?![\p{L}\d])/gu, '′')
      .replace(/(\S+) → (\S+)/g, (x, a: string, b: string) => /\p{Ll}{3}/u.test(a + ' ' + b) ? a + ', ' + b : x).replace(/ ?\([♀♂]\)/g, '').replace(/^\s*[-–•]\s+/gm, '');
    // 23/12: «dose = 10 – 20 mg», «n = 10 – 20 pazienti»: con un'unità o una parola subito dopo è un intervallo anche dopo «=» o «>»
    const cresce = (x: string, a: string, b: string) => parseFloat(a.replace(',', '.')) < parseFloat(b.replace(',', '.')) ? a + '-' + b : x;
    s = s.replace(RegExp('(?<=[=<>≤≥≈] ?)(\\d+(?:[.,]\\d+)?) ?%? [–-] (\\d+(?:[.,]\\d+)?)(?= ?(?:%|°|(?!' + FN + ')(?:' + UN + '|\\p{L}{4,}))(?![^.;,]*[=+×·−]))', 'gu'), cresce);
    // «–» e «-» in una formula sono un meno, mai un inciso: subito dopo una relazione, o tra due termini con una relazione o un'operazione vicina
    s = s.replace(/(?<=[=<>≤≥≈×·+] ?)[–-] ?(?=[\p{L}\d(√½])/gu, '−').replace(/(\S+) [–-] ?(?=(\S+)( \p{L}{3})?)/gu, (x, a: string, b: string, w: string | undefined, i: number, t: string) => {
      const parola = (y: string) => /^[(«]?\p{L}+[,.;:)»]*$/u.test(y) && (/\p{L}{4}/u.test(y) || /\p{L}{3}/u.test(y) && /[aeiouàèéìòù]/i.test(y)), vicino = (t.slice(0, i + a.length).split(/\p{L}{4,}|[;:!?]|\. /u).pop() || '') + (t.slice(i + x.length).split(/\p{L}{4,}|[;:!?]|\. /u)[0]);
      return /^\d+$/.test(a) && /\p{L}{3} $/u.test(t.slice(0, i)) || parola(a) || parola(b) || /^[a-zèé]{1,2}$/.test(b) && w || !/[=<>≤≥≈∝+×·√²³]/.test(vicino) ? x : a + ' − '; });
    // 23/12 (P-1): «10 – 20 mg», «70 – 85», «10% - 20%»: due numeri crescenti, senza un'operazione accanto, sono un intervallo e non una sottrazione
    s = s.replace(/(?<![=+×·*/^<>≤≥≈−–-] ?|[\p{L}\p{N}.,/])(\d+(?:[.,]\d+)?) ?%? [–-] (\d+(?:[.,]\d+)?)(?![\d/^]|[.,]\d| ?[=+×·*<>≤≥≈−–-]|\p{L}(?!\p{L}))/gu,
      cresce)
      .replace(/(?<=\d{2})\/(?=\d{2,3} ?mmHg)/g, d(' su ', ' over '));
    // isotopi: «³²P» → «P 32»; prodotti con « · » dentro una formula
    s = s.replace(/(?<=[⁰¹²³⁴-⁹]\p{Lu}\p{Ll}?)\/(?=[⁰¹²³⁴-⁹])/gu, ', ').replace(/(?<![\p{L}\p{N})\]])([⁰¹²³⁴-⁹]+)(\p{Lu}\p{Ll}?)(?!\p{L})/gu, (_, n: string, e: string) => e + ' ' + nudo(n)).replace(/(?<=\d) · (?=10[⁰¹²³⁴-⁹⁻]|\(\d)|(?<=\d (?:[a-zµ]{1,3}|[a-zµ]{1,3} \p{Ll}+)) · (?=\d+(?:[.,]\d+)? ?\p{L}+\/)/gu, '·')
      .replace(/[^.;!?\n]*=[^.;!?\n]*/g, x => x.replace(/ · (?=([^·]*))/g, (y, z: string) => x.split(' · ').length > 2 && z.includes('=') || /^\p{L}{4}/u.test(z) ? y : '·'))
      .replace(/(?<=\p{L}{3})(?<!(?<!\p{L})(?:rad|mol|cal))\/(s|min|h)(?![\p{L}\d'’])/gu, (_, u: string) => ' ' + unita(u, true, true));
    // formula lunga (almeno 3 segni e una relazione): una virgola prima e dopo, così si sente dove comincia e dove finisce
    s = s.replace(LUNGA_F, (x, i: number, t: string) => /[=<>≤≥≈∝→]/.test(x) ? (/\p{L}{3}\)?\s*$|\d\)?\s*$/u.test(t.slice(0, i)) && /\p{L}/u.test(t.slice(i + x.length)[1] || '') ? ', ' : ' ') + x.trim() + (/^ ?\p{Ll}/u.test(t.slice(i + x.length)) && !/[=≈<>≤≥] ?[\d.,]+$/.test(x) && !DOPO.test(t.slice(i + x.length)) ? ', ' : '') : x).replace(/ ,/g, ',');
    s = s.replace(/_\{?([\p{L}\d])→([\p{L}\d])\}?/gu, d('␟da $1 a $2␟', '␟from $1 to $2␟'));
    // pedici: E_K, v_{max}, t₂, xₘ → un separatore provvisorio
    s = s.replace(/(?<=[\p{L}\p{N})\]′⁰-⁹²³¹])_(?:\{([^{}]{1,20})\}|([\p{L}\p{N}]{1,12}))/gu, (_, a: string, b: string) => { const x = a || b; return '␟' + (/^[A-Z]{2,3}$/.test(x) ? [...x].join(' ') : x.replace(/(?<=[A-Z])(?=\d)/, ' ')) + '␟'; })
      .replace(RegExp('[' + GIU + ']+', 'g'), x => '␟' + nudo(x).replace(/(?<=\d)(?=\p{L})/u, ' ') + '␟')
      .replace(/(?<=␟|[α-ωΑ-Ω])'(?!\p{L})|(?<=(?<![\p{L}'‘’])\p{L})'(?=\s*(?:[=+−≈·)/,;]|$)|\s\p{L}␟)/gu, '′').replace(/(?<!_)_(?!_)/g, ' ').replace(/(?<=∫[^.;]{1,40} )d(?=[a-z]\b)/g, 'd ');
    // numero di una formula: dopo «equazione» o una formula non si dice; altrove «(7.4)» è un dato e resta
    s = s.replace(/(?:^|, ?| ?\()(?:equazione|formula|equation|eq\.) ?\(?\d{1,2}\.\d{1,3}[a-z]?\)(?=\s*(?:[.;,)]|$))/giu, '')
      .replace(/(?<=\b(?:equazione|formula|relazione|equation|eq\.)|[=<>≤≥≈](?:(?!\p{L}{4})[^;:!?\n]){1,60})\s*\(\d{1,2}\.\d{1,3}[a-z]?\)(?!\s*(?:ed?|and)\s*\()/giu, '');
    // lettere attaccate in una formula (mgh, at, mv²): una per una
    s = s.replace(RegExp('(?<=[=+−½]\\s*)([b-df-hj-np-tv-z]{2,3}|[a-z]{2})(?=\\s*(?:$|[=+−,;:)·/]|\\.(?!\\d)|[' + SU + '⁻]| e | and |' + FN + '\\b))|(?<![\\p{L}\\d])(?!' + FN + ')[a-z]{2}(?=␟)', 'gu'), x => [...x].join(' '))
      .replace(/(?<![\p{L}\d] ?)(?![pnmcdk]?[mgsl] )[b-df-hj-np-tv-z]{2,3}(?= [=≈])/gu, x => [...x].join(' '));
    s = s.replace(MISURA, (x, n: string, sp: string, u: string, r: string, i: number, t: string) => !sp && u.length === 1 && !/^\/s/.test(r) || !r && (u.length === 1 && (!sp || /[ACFTNH]/.test(u)) || /^\s+(?![aeio] )[a-z](?!\p{L})/u.test(t.slice(i + x.length))) ? x : n + ' ' + misura(u, r, n === '1'))
      .replace(COMPOSTA, (x, u: string, r: string) => !/T/.test(x) && /(?:\/\s*(?:s|h|min|[mµμcd]?[Ll]|k?g|mol|[cdmk]?m[²³])[²³]?|⁻[¹²³])$/.test(r) ? misura(u, r, false) : x)
      .replace(/(\d)\s*°\s*([CF])(?!\p{L})/gu, (_, n: string, c: string) => n + ' ' + d('gradi ', 'degrees ') + (c === 'C' ? 'Celsius' : 'Fahrenheit'))
      .replace(/(?<!(?:^|(?:\b(?:il|lo|la|al|del|nel|dal|sul|alla|della|nella|dalla)|l')\s*))((?<![\d.,])\d+(?:[.,]\d+)?)\s*°(?![\p{L}\d])/giu, (x, n: string, i: number, t: string) => it && /^ \p{L}/u.test(t.slice(i + x.length)) && !(parseFloat(n) > 12 && /(?:\b(?:di|a|da|circa)|=|,) ?$/.test(t.slice(0, i))) ? x : n + d(' gradi', ' degrees'));
    // funzioni e limiti davanti al loro argomento: «cos θ», «sin²x», «log₂ 8», «lim x→0»
    s = s.replace(RegExp('·(?=' + FN + ')', 'g'), d(' per ', ' times ')).replace(RegExp(' ?\\/ ?(?=' + FN + '(?: ?[(α-ωΑ-Ω]| \\p{L}(?!\\p{L})))', 'gu'), d(' fratto ', ' over ')).replace(/\blim(?:␟|\s*\(?)\s*(\p{L})\s*→\s*([^\s␟),]+)[␟)]?/gu, (_, x: string, a: string) => d('limite per ' + x + ' che tende a ' + a + ' di ', 'the limit as ' + x + ' approaches ' + a + ' of '))
      .replace(RegExp('(?<![\\p{L}\\p{N}])(' + FN.slice(3, -1) + ')(?:␟([^␟]*)␟)?(⁻?[²³¹])?(?:\\s*(?=[(\\[√\\dα-ωΑ-Ω])|(?:(?<=[␟²³¹])| )(?=(?![aeioAI] )\\p{L}(?!\\p{L})))', 'gu'), (_, f: string, b: string, e: string) => ' ' + scegli(FUNZ[f]) + (b ? d(' in base ', ' base ') + b : '') + (e === '⁻¹' ? d(' inverso', ' inverse') : e ? pot(nudo(e)) : '') + d(' di ', ' of '));
    s = s.replace(/\(([^()|]{1,30})\|([^()|]{1,30})\)/g, (_, a: string, b: string) => '(' + a + d(' dato ', ' given ') + b + ')').replace(/(?: \|)+(?: |$)/g, ', ').replace(/\|([^|\n]{1,40})\|/g, (_, a: string) => d(' modulo di ', ' the absolute value of ') + a + ' ');
    // «f(x)», «v(t₂)», «f′(x)»: funzione di; poi le parentesi che restano attorno a una formula si tolgono e la frazione si annuncia
    s = s.replace(/(?<![\p{L}\p{N}])(\p{L}(?:␟[^␟]*␟)?)(?:['′]()(?=\())?\((\p{L}(?:␟[^␟]*␟)?|0|\p{L}{2}|(?:\p{L}␟[^␟]*␟){2,3}|[a-z](?:\s*,\s*[a-z]){1,2})\)/gu, (y, f: string, p: string | undefined, x: string) => /^\p{Lu}/u.test(f) && /^(?:[gsl]|\p{L}{2})$/u.test(x) ? y : ' ' + f + (p === '' ? d(' primo', ' prime') : '') + d(' di ', ' of ') + x + ' ');
    s = s.replace(/(?<![\p{L}\p{N}])([\p{Ll}Δ](?:␟[^␟]*␟)?)(?=\(([^()]*[+−]))/gu, (_, a: string, x: string) => a + (/^[fghΔ]/.test(a) || /^[tx]/.test(x) ? d(' di ', ' of ') : d(' per ', ' times ')));
    s = s.replace(/\(([^()]*)\)\s*\/\s*(?=[(\p{L}\p{N}])/gu, (x, a: string, i: number, t: string) => !RegExp(RAPP).test(x + t.slice(0, i)) ? x : /[+−]/.test(a) ? ' ' + a + d(', tutto fratto ', ', all over ') : '(' + a + ')' + d(' fratto ', ' over ')).replace(/(?<=[\p{L}\p{N}␟⁰-⁹²³])\s*\/\s*(?=\([^()]*[+−*×·^␟²³-])/gu, d(' fratto ', ' over '));
    // ioni e potenze
    s = s.replace(/([\p{L}\p{N})\]␟])([⁰¹²³⁴⁵⁶⁷⁸⁹]*)([⁺⁻])(?![⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ])/gu, (_, a: string, n: string, m: string) => a + ' ' + (n ? nudo(n) + ' ' : '') + (m === '⁺' ? d('più', 'plus') : d('meno', 'minus')) + ' ')
      .replace(FRAZ, (x, a: string, b: string, i: number, t: string) => /^(?:e\/o|w\/o|n\/a|c\/o)$/i.test(x.replace(/\s/g, '')) || !/\d|␟|^[dΔ√].*\/ ?[dΔ√]/.test(x) && !RegExp(RAPP).test(t.slice(Math.max(0, i - 12), i + x.length + 12)) ? x : a.replace(/^d(?=\p{L}$)/u, 'd ') + d(' fratto ', ' over ') + b.replace(/^d(?=\p{L})/u, 'd '))
      .replace(RegExp('(?<![\\p{L}\\d])([a-z]{2,3})(?=[' + SU + '⁻])', 'gu'), (x: string) => /^(?:[mcdkn]?m|min)$/.test(x) ? x : [...x].join(' '))
      .replace(RegExp('(?<=[\\p{L}\\p{N})\\]␟′])([⁻⁺]?[' + SU + ']+)', 'gu'), (_, e: string) => pot(nudo(e)))
      .replace(/(?<=[\p{L}\p{N})\]␟])\^(?:[({]([^(){}]{1,12})[)}]|([-−]?(?:\d+|[a-zA-Z])))/gu, (_, a: string, b: string) => pot((a || b).replace('−', '-')));
    // trattini: tra due numeri crescenti un intervallo, tra due termini «meno», davanti a un numero il segno, tra parole una pausa
    s = s.replace(/(?<![\p{L}\p{N}.,/␟–-]|[–-]\s)(?:(d[ae]l(?:le|l')?|da|tra|fra|from|between)\s+)?(\d+(?:[.,]\d+)?)[–-](\d+(?:[.,]\d+)?)(?![\d/]|[.,]\d|\s?[–-]|\p{L})/giu,
      (x, p: string, a: string, b: string) => parseFloat(a.replace(',', '.')) < parseFloat(b.replace(',', '.')) ? (p ? p + ' ' : '') + a + (/^(tra|fra)$/i.test(p || '') ? ' e ' : /^between$/i.test(p || '') ? ' and ' : p || !it ? /^d[ae]l(le)?$/i.test(p) && it ? ' a' + p.slice(2) + ' ' : d(' a ', ' to ') : '-') + b : x)
      .replace(/(?<!\p{L}{3} \d+)(?<=\d|␟|\)|(?:^|[^\p{L}])(?:[B-Z]|[α-ωΑ-Ω]|[b-df-hj-np-z]))\s+[–-]\s+(?=\d|\(|√|[Δα-ω]|\p{L}(?:␟|(?!\p{L})))/gu, ' − ')
      .replace(/(?<=^|[\s(=<>≤≥×·])[–-](?=\d|[α-ωΑ-Ω]|\p{L}␟)/gu, ' − ').replace(/\s+[–—-]\s+/g, ', ').replace(/(?<=\p{L})[–—](?=\p{L}{2})/gu, ', ');
    s = s.replace(/(?<=[\p{L}\p{N}␟])′/gu, d(' primo ', ' prime ')).replace(/(?<=\d)→(?=\d)|(?<=\d (?:primo|prime))\s*→\s*(?=\d)/g, d(' a ', ' to ')).replace(/␟/g, ' ')
      .replace(/(?<=[\p{L}\p{N})]) ?·(?=[\p{L}\p{N}(√−])|(?<=(?:^|[^\p{L}\p{N}])[\p{L}\p{N}]{1,2}) · (?=[\p{L}\p{N}]{1,2}(?:[^\p{L}\p{N}]|$))/gu, d(' per ', ' times '))
      .replace(/(?<=\d)(?=½|¼|¾|⅓|⅔)/g, d(' e ', ' and ')).replace(/(?<=\p{L}{2}) ?[/|] ?(?=\p{L}{2})/gu, x => x === '/' ? x : ', ');
    for (const g of SEGNI) s = s.replace(g.re, g[l] || g.it);
    const nomi = NOMI_GR[l === 'en' ? 'en' : 'it'].split(' ');
    s = s.replace(/[\u0391-\u03A9\u03B1-\u03C9\u00b5ϕϵϑς]/g, (c, i: number, t: string) => {
      const k = GRECHE.indexOf(({ ϕ: 'φ', ϵ: 'ε', ϑ: 'θ', ς: 'σ', µ: 'μ' } as Record<string, string>)[c] || c.toLowerCase()); if (k < 0) return c;
      return (/[\p{L}\p{N}]/u.test(t[i - 1] || '') ? ' ' : '') + nomi[k].replace('_', ' ') + (/[\p{L}\p{N}]/u.test(t[i + 1] || '') ? ' ' : '');
    });
    s = s.replace(/[[\]{}]/g, ' ').replace(/\(\s*\)/g, '').replace(/\s+/g, ' ').replace(/ (?=[,.;:!?)])|(?<=\() |(?<=(?:primo|prime)) (?=-)/g, '').replace(/,(?:\s*,)+/g, ',').replace(/,(?=[.;:!?)]|$)/g, '');
    s = s.replace(/ (più|meno|plus|minus) (?=(?:più|meno|plus|minus) (?!o ))/g, ' $1, ').replace(/ \/ (?=\d)/g, d(' fratto ', ' over '));
    // glossa doppia: «delta (delta)», «t 1 e t 2 («t uno» e «t due»)», «alfa, «alfa», e…», «delta (delta, «delta»: la variazione)»: una volta sola
    const doppia = (g: string, prima: string) => { const a = suono(g); return !!a.length && a.join(' ') === suono(prima).slice(-a.length).join(' '); };
    for (let k = 0; k < 2; k++) s = s.replace(/\((?:«([^«»]{1,40})»|([^\s,:«»()]{1,20}))[,:] /g, (x, g: string, h: string, i: number, t: string) => doppia(g || h, t.slice(0, i)) ? '(' : x);
    return s.replace(/,? «([^«»]{1,40})»(,?)(?!\))/g, (x, g: string, v: string, i: number, t: string) => doppia(g, t.slice(0, i)) ? (x[0] === ',' ? '' : v) : x)
      .replace(/\s*\(([^()]{1,60})\)/g, (x, g: string, i: number, t: string) => doppia(g, t.slice(0, i)) ? '' : x)
      .replace(/(^|\s)\(([^()]+)\)(?=[\s.,;:!?»”)]|$)/g, (x, sp: string, g: string, i: number, t: string) => {
        const pr = t.slice(0, i), w = pr.match(/\p{L}+$/u)?.[0] || '', u = RegExp('^' + UN + '$', 'u').test(g);
        if (u && [nome(g, true), nome(g, false)].includes(w.toLowerCase())) return '';   // «newton (N)»: è la sua unità, detta una volta
        return prosa(g, 3) || prosa(w, 4) && !/\s/.test(g) ? (!pr || /[.!?]$/.test(pr) ? sp : ', ') + (/[.!?]$/.test(g) ? (/^[.,;:!?]/.test(t.slice(i + x.length)) ? g.slice(0, -1) : g) : g + ',') : x; })
      .replace(/,(?:\s*,)+/g, ',').replace(/([;:]),/g, '$1').replace(/,\s*(?=[.;:!?)]|$)/g, '').trim();
  }
  // 22/12 (ok utente, in prova): «Per frase» su iPhone e iPad. Dividere troppo si sente (una pausa in mezzo), unire no: nel dubbio si unisce.
  // Si divide dopo . ! ? … solo davanti a una maiuscola (non un numero romano) e mai dopo una sigla corta («Fig.», «E.», «cfr.», «es.»,
  // «1.»); i pezzi sotto i 30 caratteri vanno col vicino. Regole di lingua (IT e EN), nessun elenco di parole.
  const ABBR = /(?:^|[^\p{L}\p{N}])(?:\p{Lu}\p{Ll}{0,3}|\p{Ll}{1,2}|[bcdfghj-np-tv-z]{3})\.$|(^|\s)\d\d?\.$/u;
  /** Una spiegazione divisa in frasi da leggere una per una (lezione «Per frase», 07-lezionevoce.ts). */
  const frasi = (t: string) => t.split(/(?<=[.!?…][»”"')*]*)\s+(?=[«“"'(*]*(?![IVXLC]{2,}\b)\p{Lu})/u).reduce<string[]>((a, x) => {
    const u = a[a.length - 1]; if (u && (u.length < 30 || x.length < 30 || ABBR.test(u))) a[a.length - 1] = u + ' ' + x; else a.push(x); return a; }, []);
  /** «Per frase» (lezione): stringe `r` alla frase `qui`, che viene dopo `prima`. Si contano lettere e cifre: spazi, asterischi e linguette non spostano il punto. */
  function tratto(r: Range, nodi: Text[], prima: string, qui: string): void {
    const LETT = /[\p{L}\p{N}]/gu, quante = (s: string) => s.match(LETT)?.length || 0, a = quante(prima), b = a + quante(qui); let n = 0;
    for (const t of nodi) for (const m of t.data.matchAll(LETT)) {
      if (n === a) r.setStart(t, t.data.lastIndexOf(' ', m.index) + 1);
      if (++n === b) { const f = t.data.indexOf(' ', m.index); r.setEnd(t, f < 0 ? t.length : f); }
    }
  }
  return { detto, frasi, tratto };
})();
