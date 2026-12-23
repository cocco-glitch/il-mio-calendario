"use strict";
const Pronuncia = (() => {
    const GRECHE = 'αβγδεζηθικλμνξοπρστυφχψω';
    const NOMI_GR = { it: 'alfa beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi_greco rho sigma tau ipsilon fi chi psi omega', en: 'alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega' };
    const SEGNI = ('≤|minore o uguale a|less than or equal to;≥|maggiore o uguale a|greater than or equal to;≠|diverso da|not equal to;[≈≃≅]|circa uguale a|approximately equal to;±|più o meno|plus or minus;×|per|times;'
        + '≪|molto minore di|much less than;≫|molto maggiore di|much greater than;<|minore di|less than;>|maggiore di|greater than;=+|uguale a|equals;÷|diviso|divided by;\\+|più|plus;−|meno|minus;∝|proporzionale a|proportional to;'
        + '∞|infinito|infinity;∫|integrale di|the integral of;[∑Σ](?=\\s*\\p{L})|somma di|the sum of;∂|d|d;∈|appartiene a|in;∩|intersezione|intersection;∪|unione|union;√|radice di|the square root of;→|porta a|leads to;[⇒⟹]|quindi|therefore;[⇌⇄]|in equilibrio con|in equilibrium with;'
        + '↑|freccia in su|up arrow;↓|freccia in giù|down arrow;~(?=\\s?\\d)|circa|about;♀|femmina|female;♂|maschio|male;‰|per mille|per thousand;(?<=\\d)\\s*%|per cento|percent;§+|paragrafo|section;½|un mezzo|one half;⅓|un terzo|one third;⅔|due terzi|two thirds;¼|un quarto|one quarter;¾|tre quarti|three quarters;Å|angstrom|angstroms')
        .split(';').map(x => { const [k, it, en] = x.split('|'); return { re: RegExp('\\s*' + k + '\\s*', 'gu'), it: ' ' + it + ' ', en: ' ' + en + ' ' }; });
    const SU = '⁰¹²³⁴⁵⁶⁷⁸⁹ⁿⁱᵃ-ᵡˣ', GIU = '₀-₎ₐ-ₜᵢ-ᵪ', nudo = (x) => x.replace(/ᵧ/g, 'y').normalize('NFKC').replace(/−/g, '-'), RAPP = '[=+−×·√<>≤≥≈∝±²³½]';
    const OP = '(√?(?:\\d+(?:[.,]\\d+)?|[\\p{L}\\p{N}]{1,2})(?:(?:[' + SU + '⁻]|␟[^␟]*␟|′)+[\\p{L}]?(?:[' + SU + '⁻]|␟[^␟]*␟)*)?)', FRAZ = RegExp('(?<![\\p{L}\\p{N}/␟]-?)' + OP + '\\s*\\/\\s*' + OP + '(?!-?[\\p{L}\\p{N}/])', 'gu');
    const FN = '(?:cos|sen|sin|tg|tan|ln|log|exp|lim)', TERM = '(?:[^\\s=+−<>≤≥≈∝→/.;:!?,]|[.,](?=\\d))+', FATT = '(?: (?![aeioèy] )(?:' + FN + ' ?)?(?:[(√½∫α-ωΑ-Ω]|\\p{L}(?!\\p{L}))[^\\s=+−<>≤≥≈∝→/.;:!?,]*)*';
    const LUNGA_F = RegExp('(?<=^|\\s)[−-]?(?!\\p{L}{2,}\\s|[aeioèé] [^=+−<>≤≥≈∝→/])' + TERM + FATT + '(?:\\s*[=+−<>≤≥≈∝→/]\\s*' + TERM + FATT + '){3,}', 'gu');
    const PREF = { p: 'pico', n: 'nano', µ: 'micro', μ: 'micro', m: 'milli', c: 'centi', d: 'deci', h: 'etto|hecto', k: 'chilo|kilo', M: 'mega', G: 'giga' };
    const BASI = { m: 'metro metri meter meters', g: 'grammo grammi gram grams', s: 'secondo secondi second seconds', L: 'litro litri liter liters', l: 'litro litri liter liters', mol: 'mole moli mole moles', J: 'joule joule joule joules',
        W: 'watt watt watt watts', V: 'volt volt volt volts', Hz: 'hertz hertz hertz hertz', Pa: 'pascal pascal pascal pascals', eV: 'elettronvolt elettronvolt electronvolt electronvolts', K: 'kelvin kelvin kelvin kelvins', cal: 'caloria calorie calorie calories',
        N: 'newton newton newton newtons', A: 'ampere ampere ampere amperes', C: 'coulomb coulomb coulomb coulombs', F: 'farad farad farad farads', T: 'tesla tesla tesla teslas', rad: 'radiante radianti radian radians', min: 'minuto minuti minute minutes', h: 'ora ore hour hours' };
    const UN = '(?:[pnµμmcdhkMG]?(?:mol|cal|Hz|Pa|eV|[mgsLlJWVKNACFT])|min|rad|h)(?![\\p{L}\\d\'’])', ES = '(?:[²³]|⁻[¹²³])?', UNITA = '(' + UN + ES + ')((?:\\s*[/·]\\s*' + UN + ES + '|[ ·]' + UN + '⁻[¹²³])*)(?![\\p{L}\\d(\\/])';
    const MISURA = RegExp('(\\d(?:[\\d.,]*\\d)?[' + SU + '⁻]*)(\\s*)' + UNITA, 'gu'), COMPOSTA = RegExp('(?<![\\p{L}\\p{N}/␟])(?<![=<>] ?|(?<!\\p{L})\\p{Lu} )' + UNITA, 'gu');
    const DOPO = RegExp('^ ?' + UN, 'u');
    const FUNZ = { cos: 'coseno|cosine', sen: 'seno|sine', sin: 'seno|sine', tg: 'tangente|tangent', tan: 'tangente|tangent', ln: 'logaritmo naturale|natural log', log: 'logaritmo|log', exp: 'esponenziale|exponential', lim: 'limite|limit' };
    const NUM = new Map('zero uno due tre quattro cinque sei sette otto nove dieci|zero one two three four five six seven eight nine ten'.split('|').flatMap(x => x.split(' ').map((w, i) => [w, String(i)])));
    const suono = (x) => x.toLowerCase().normalize('NFKD').replace(/[^\p{L}\p{N} ]/gu, ' ').trim().split(/\s+/).filter(w => w && !/^(greco|con)$/.test(w)).map(w => NUM.get(w) || w.replace(/ph/g, 'f').replace(/h/g, '').replace(/y/g, 'i'));
    function detto(testo, l = 'it') {
        const it = l !== 'en', d = (a, b) => it ? a : b, scegli = (x) => { const [a, b] = x.split('|'); return d(a, b || a); };
        const pot = (e) => { const m = e[0] === '-', v = e.replace(/^[-+]/, ''); return ' ' + (e === '2' ? d('al quadrato', 'squared') : e === '3' ? d('al cubo', 'cubed') : d('alla ', 'to the ') + (m ? d('meno ', 'minus ') : '') + v) + ' '; };
        const nome = (u, uno) => { const g = BASI[u] ? ['', u] : [scegli(PREF[u[0]]), u.slice(1)]; return g[0] + BASI[g[1]].split(' ')[(it ? 0 : 2) + (uno ? 0 : 1)]; };
        const unita = (u, uno, sotto = false) => {
            const m = u.match(/^(.*?)(⁻?)([¹²³]?)$/), n = nome(m[1], uno || sotto), q = m[3] === '²' ? d(uno || sotto ? 'quadrato' : 'quadrati', 'squared') : m[3] === '³' ? d(uno || sotto ? 'cubo' : 'cubi', 'cubed') : '';
            return (sotto || m[2] ? d(m[1] === 'h' ? 'all\'' : /mol$|cal$/.test(m[1]) ? 'per ' : 'al ', 'per ') : '') + (m[2] && !sotto ? nome(m[1], true) + (q ? ' ' + d(q.replace(/i$/, 'o'), q) : '') : n + (q ? ' ' + q : ''));
        };
        const misura = (a, resto, uno) => unita(a, uno) + [...resto.matchAll(RegExp('([/· ])\\s*(' + UN + ES + ')', 'gu'))].map(x => ' ' + (x[2].includes('⁻') || x[1] === '/' ? '' : d('per ', '')) + unita(x[2], uno && x[1] !== '/', x[1] === '/' && !x[2].includes('⁻'))).join('');
        let s = String(testo || '').replace(/(?<=\d) ?\* ?(?=\d)/g, '×').replace(/\*+/g, '').replace(/\u2206/g, 'Δ').replace(/[ \t\u00a0]+/g, ' ').replace(/([a-z]*)ℓ(?=(\d?))/g, (_, a, n) => [...a, 'l'].join(' ') + (n ? ' ' : '')).replace(/ʹ/g, '′').replace(/⟶/g, '→').replace(/\[([^\[\]]*)\](?=[⁰¹²³⁴-⁹⁻ⁿ])/g, ' $1␟␟').replace(/\[([^\[\]]*)\]/g, ' $1 ')
            .replace(/(?<=(?<!['\d.,])\d)'(?![\p{L}\d])/gu, '′')
            .replace(/(\S+) → (\S+)/g, (x, a, b) => /\p{Ll}{3}/u.test(a + ' ' + b) ? a + ', ' + b : x).replace(/ ?\([♀♂]\)/g, '').replace(/^\s*[-–•]\s+/gm, '');
        const cresce = (x, a, b) => parseFloat(a.replace(',', '.')) < parseFloat(b.replace(',', '.')) ? a + '-' + b : x;
        s = s.replace(RegExp('(?<=[=<>≤≥≈] ?)(\\d+(?:[.,]\\d+)?) ?%? [–-] (\\d+(?:[.,]\\d+)?)(?= ?(?:%|°|(?!' + FN + ')(?:' + UN + '|\\p{L}{4,}))(?![^.;,]*[=+×·−]))', 'gu'), cresce);
        s = s.replace(/(?<=[=<>≤≥≈×·+] ?)[–-] ?(?=[\p{L}\d(√½])/gu, '−').replace(/(\S+) [–-] ?(?=(\S+)( \p{L}{3})?)/gu, (x, a, b, w, i, t) => {
            const parola = (y) => /^[(«]?\p{L}+[,.;:)»]*$/u.test(y) && (/\p{L}{4}/u.test(y) || /\p{L}{3}/u.test(y) && /[aeiouàèéìòù]/i.test(y)), vicino = (t.slice(0, i + a.length).split(/\p{L}{4,}|[;:!?]|\. /u).pop() || '') + (t.slice(i + x.length).split(/\p{L}{4,}|[;:!?]|\. /u)[0]);
            return /^\d+$/.test(a) && /\p{L}{3} $/u.test(t.slice(0, i)) || parola(a) || parola(b) || /^[a-zèé]{1,2}$/.test(b) && w || !/[=<>≤≥≈∝+×·√²³]/.test(vicino) ? x : a + ' − ';
        });
        s = s.replace(/(?<![=+×·*/^<>≤≥≈−–-] ?|[\p{L}\p{N}.,/])(\d+(?:[.,]\d+)?) ?%? [–-] (\d+(?:[.,]\d+)?)(?![\d/^]|[.,]\d| ?[=+×·*<>≤≥≈−–-]|\p{L}(?!\p{L}))/gu, cresce)
            .replace(/(?<=\d{2})\/(?=\d{2,3} ?mmHg)/g, d(' su ', ' over '));
        s = s.replace(/(?<=[⁰¹²³⁴-⁹]\p{Lu}\p{Ll}?)\/(?=[⁰¹²³⁴-⁹])/gu, ', ').replace(/(?<![\p{L}\p{N})\]])([⁰¹²³⁴-⁹]+)(\p{Lu}\p{Ll}?)(?!\p{L})/gu, (_, n, e) => e + ' ' + nudo(n)).replace(/(?<=\d) · (?=10[⁰¹²³⁴-⁹⁻]|\(\d)|(?<=\d (?:[a-zµ]{1,3}|[a-zµ]{1,3} \p{Ll}+)) · (?=\d+(?:[.,]\d+)? ?\p{L}+\/)/gu, '·')
            .replace(/[^.;!?\n]*=[^.;!?\n]*/g, x => x.replace(/ · (?=([^·]*))/g, (y, z) => x.split(' · ').length > 2 && z.includes('=') || /^\p{L}{4}/u.test(z) ? y : '·'))
            .replace(/(?<=\p{L}{3})(?<!(?<!\p{L})(?:rad|mol|cal))\/(s|min|h)(?![\p{L}\d'’])/gu, (_, u) => ' ' + unita(u, true, true));
        s = s.replace(LUNGA_F, (x, i, t) => /[=<>≤≥≈∝→]/.test(x) ? (/\p{L}{3}\)?\s*$|\d\)?\s*$/u.test(t.slice(0, i)) && /\p{L}/u.test(t.slice(i + x.length)[1] || '') ? ', ' : ' ') + x.trim() + (/^ ?\p{Ll}/u.test(t.slice(i + x.length)) && !/[=≈<>≤≥] ?[\d.,]+$/.test(x) && !DOPO.test(t.slice(i + x.length)) ? ', ' : '') : x).replace(/ ,/g, ',');
        s = s.replace(/_\{?([\p{L}\d])→([\p{L}\d])\}?/gu, d('␟da $1 a $2␟', '␟from $1 to $2␟'));
        s = s.replace(/(?<=[\p{L}\p{N})\]′⁰-⁹²³¹])_(?:\{([^{}]{1,20})\}|([\p{L}\p{N}]{1,12}))/gu, (_, a, b) => { const x = a || b; return '␟' + (/^[A-Z]{2,3}$/.test(x) ? [...x].join(' ') : x.replace(/(?<=[A-Z])(?=\d)/, ' ')) + '␟'; })
            .replace(RegExp('[' + GIU + ']+', 'g'), x => '␟' + nudo(x).replace(/(?<=\d)(?=\p{L})/u, ' ') + '␟')
            .replace(/(?<=␟|[α-ωΑ-Ω])'(?!\p{L})|(?<=(?<![\p{L}'‘’])\p{L})'(?=\s*(?:[=+−≈·)/,;]|$)|\s\p{L}␟)/gu, '′').replace(/(?<!_)_(?!_)/g, ' ').replace(/(?<=∫[^.;]{1,40} )d(?=[a-z]\b)/g, 'd ');
        s = s.replace(/(?:^|, ?| ?\()(?:equazione|formula|equation|eq\.) ?\(?\d{1,2}\.\d{1,3}[a-z]?\)(?=\s*(?:[.;,)]|$))/giu, '')
            .replace(/(?<=\b(?:equazione|formula|relazione|equation|eq\.)|[=<>≤≥≈](?:(?!\p{L}{4})[^;:!?\n]){1,60})\s*\(\d{1,2}\.\d{1,3}[a-z]?\)(?!\s*(?:ed?|and)\s*\()/giu, '');
        s = s.replace(RegExp('(?<=[=+−½]\\s*)([b-df-hj-np-tv-z]{2,3}|[a-z]{2})(?=\\s*(?:$|[=+−,;:)·/]|\\.(?!\\d)|[' + SU + '⁻]| e | and |' + FN + '\\b))|(?<![\\p{L}\\d])(?!' + FN + ')[a-z]{2}(?=␟)', 'gu'), x => [...x].join(' '))
            .replace(/(?<![\p{L}\d] ?)(?![pnmcdk]?[mgsl] )[b-df-hj-np-tv-z]{2,3}(?= [=≈])/gu, x => [...x].join(' '));
        s = s.replace(MISURA, (x, n, sp, u, r, i, t) => !sp && u.length === 1 && !/^\/s/.test(r) || !r && (u.length === 1 && (!sp || /[ACFTNH]/.test(u)) || /^\s+(?![aeio] )[a-z](?!\p{L})/u.test(t.slice(i + x.length))) ? x : n + ' ' + misura(u, r, n === '1'))
            .replace(COMPOSTA, (x, u, r) => !/T/.test(x) && /(?:\/\s*(?:s|h|min|[mµμcd]?[Ll]|k?g|mol|[cdmk]?m[²³])[²³]?|⁻[¹²³])$/.test(r) ? misura(u, r, false) : x)
            .replace(/(\d)\s*°\s*([CF])(?!\p{L})/gu, (_, n, c) => n + ' ' + d('gradi ', 'degrees ') + (c === 'C' ? 'Celsius' : 'Fahrenheit'))
            .replace(/(?<!(?:^|(?:\b(?:il|lo|la|al|del|nel|dal|sul|alla|della|nella|dalla)|l')\s*))((?<![\d.,])\d+(?:[.,]\d+)?)\s*°(?![\p{L}\d])/giu, (x, n, i, t) => it && /^ \p{L}/u.test(t.slice(i + x.length)) && !(parseFloat(n) > 12 && /(?:\b(?:di|a|da|circa)|=|,) ?$/.test(t.slice(0, i))) ? x : n + d(' gradi', ' degrees'));
        s = s.replace(RegExp('·(?=' + FN + ')', 'g'), d(' per ', ' times ')).replace(RegExp(' ?\\/ ?(?=' + FN + '(?: ?[(α-ωΑ-Ω]| \\p{L}(?!\\p{L})))', 'gu'), d(' fratto ', ' over ')).replace(/\blim(?:␟|\s*\(?)\s*(\p{L})\s*→\s*([^\s␟),]+)[␟)]?/gu, (_, x, a) => d('limite per ' + x + ' che tende a ' + a + ' di ', 'the limit as ' + x + ' approaches ' + a + ' of '))
            .replace(RegExp('(?<![\\p{L}\\p{N}])(' + FN.slice(3, -1) + ')(?:␟([^␟]*)␟)?(⁻?[²³¹])?(?:\\s*(?=[(\\[√\\dα-ωΑ-Ω])|(?:(?<=[␟²³¹])| )(?=(?![aeioAI] )\\p{L}(?!\\p{L})))', 'gu'), (_, f, b, e) => ' ' + scegli(FUNZ[f]) + (b ? d(' in base ', ' base ') + b : '') + (e === '⁻¹' ? d(' inverso', ' inverse') : e ? pot(nudo(e)) : '') + d(' di ', ' of '));
        s = s.replace(/\(([^()|]{1,30})\|([^()|]{1,30})\)/g, (_, a, b) => '(' + a + d(' dato ', ' given ') + b + ')').replace(/(?: \|)+(?: |$)/g, ', ').replace(/\|([^|\n]{1,40})\|/g, (_, a) => d(' modulo di ', ' the absolute value of ') + a + ' ');
        s = s.replace(/(?<![\p{L}\p{N}])(\p{L}(?:␟[^␟]*␟)?)(?:['′]()(?=\())?\((\p{L}(?:␟[^␟]*␟)?|0|\p{L}{2}|(?:\p{L}␟[^␟]*␟){2,3}|[a-z](?:\s*,\s*[a-z]){1,2})\)/gu, (y, f, p, x) => /^\p{Lu}/u.test(f) && /^(?:[gsl]|\p{L}{2})$/u.test(x) ? y : ' ' + f + (p === '' ? d(' primo', ' prime') : '') + d(' di ', ' of ') + x + ' ');
        s = s.replace(/(?<![\p{L}\p{N}])([\p{Ll}Δ](?:␟[^␟]*␟)?)(?=\(([^()]*[+−]))/gu, (_, a, x) => a + (/^[fghΔ]/.test(a) || /^[tx]/.test(x) ? d(' di ', ' of ') : d(' per ', ' times ')));
        s = s.replace(/\(([^()]*)\)\s*\/\s*(?=[(\p{L}\p{N}])/gu, (x, a, i, t) => !RegExp(RAPP).test(x + t.slice(0, i)) ? x : /[+−]/.test(a) ? ' ' + a + d(', tutto fratto ', ', all over ') : '(' + a + ')' + d(' fratto ', ' over ')).replace(/(?<=[\p{L}\p{N}␟⁰-⁹²³])\s*\/\s*(?=\([^()]*[+−*×·^␟²³-])/gu, d(' fratto ', ' over '));
        s = s.replace(/([\p{L}\p{N})\]␟])([⁰¹²³⁴⁵⁶⁷⁸⁹]*)([⁺⁻])(?![⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ])/gu, (_, a, n, m) => a + ' ' + (n ? nudo(n) + ' ' : '') + (m === '⁺' ? d('più', 'plus') : d('meno', 'minus')) + ' ')
            .replace(FRAZ, (x, a, b, i, t) => /^(?:e\/o|w\/o|n\/a|c\/o)$/i.test(x.replace(/\s/g, '')) || !/\d|␟|^[dΔ√].*\/ ?[dΔ√]/.test(x) && !RegExp(RAPP).test(t.slice(Math.max(0, i - 12), i + x.length + 12)) ? x : a.replace(/^d(?=\p{L}$)/u, 'd ') + d(' fratto ', ' over ') + b.replace(/^d(?=\p{L})/u, 'd '))
            .replace(RegExp('(?<![\\p{L}\\d])([a-z]{2,3})(?=[' + SU + '⁻])', 'gu'), (x) => /^(?:[mcdkn]?m|min)$/.test(x) ? x : [...x].join(' '))
            .replace(RegExp('(?<=[\\p{L}\\p{N})\\]␟′])([⁻⁺]?[' + SU + ']+)', 'gu'), (_, e) => pot(nudo(e)))
            .replace(/(?<=[\p{L}\p{N})\]␟])\^(?:[({]([^(){}]{1,12})[)}]|([-−]?(?:\d+|[a-zA-Z])))/gu, (_, a, b) => pot((a || b).replace('−', '-')));
        s = s.replace(/(?<![\p{L}\p{N}.,/␟–-]|[–-]\s)(?:(d[ae]l(?:le|l')?|da|tra|fra|from|between)\s+)?(\d+(?:[.,]\d+)?)[–-](\d+(?:[.,]\d+)?)(?![\d/]|[.,]\d|\s?[–-]|\p{L})/giu, (x, p, a, b) => parseFloat(a.replace(',', '.')) < parseFloat(b.replace(',', '.')) ? (p ? p + ' ' : '') + a + (/^(tra|fra)$/i.test(p || '') ? ' e ' : /^between$/i.test(p || '') ? ' and ' : p || !it ? /^d[ae]l(le)?$/i.test(p) && it ? ' a' + p.slice(2) + ' ' : d(' a ', ' to ') : '-') + b : x)
            .replace(/(?<!\p{L}{3} \d+)(?<=\d|␟|\)|(?:^|[^\p{L}])(?:[B-Z]|[α-ωΑ-Ω]|[b-df-hj-np-z]))\s+[–-]\s+(?=\d|\(|√|[Δα-ω]|\p{L}(?:␟|(?!\p{L})))/gu, ' − ')
            .replace(/(?<=^|[\s(=<>≤≥×·])[–-](?=\d|[α-ωΑ-Ω]|\p{L}␟)/gu, ' − ').replace(/\s+[–—-]\s+/g, ', ').replace(/(?<=\p{L})[–—](?=\p{L}{2})/gu, ', ');
        s = s.replace(/(?<=[\p{L}\p{N}␟])′/gu, d(' primo ', ' prime ')).replace(/(?<=\d)→(?=\d)|(?<=\d (?:primo|prime))\s*→\s*(?=\d)/g, d(' a ', ' to ')).replace(/␟/g, ' ')
            .replace(/(?<=[\p{L}\p{N})]) ?·(?=[\p{L}\p{N}(√−])|(?<=(?:^|[^\p{L}\p{N}])[\p{L}\p{N}]{1,2}) · (?=[\p{L}\p{N}]{1,2}(?:[^\p{L}\p{N}]|$))/gu, d(' per ', ' times '))
            .replace(/(?<=\d)(?=½|¼|¾|⅓|⅔)/g, d(' e ', ' and ')).replace(/(?<=\p{L}{2}) ?[/|] ?(?=\p{L}{2})/gu, x => x === '/' ? x : ', ');
        for (const g of SEGNI)
            s = s.replace(g.re, g[l] || g.it);
        const nomi = NOMI_GR[l === 'en' ? 'en' : 'it'].split(' ');
        s = s.replace(/[\u0391-\u03A9\u03B1-\u03C9\u00b5ϕϵϑς]/g, (c, i, t) => {
            const k = GRECHE.indexOf({ ϕ: 'φ', ϵ: 'ε', ϑ: 'θ', ς: 'σ', µ: 'μ' }[c] || c.toLowerCase());
            if (k < 0)
                return c;
            return (/[\p{L}\p{N}]/u.test(t[i - 1] || '') ? ' ' : '') + nomi[k].replace('_', ' ') + (/[\p{L}\p{N}]/u.test(t[i + 1] || '') ? ' ' : '');
        });
        s = s.replace(/[[\]{}]/g, ' ').replace(/\(\s*\)/g, '').replace(/\s+/g, ' ').replace(/ (?=[,.;:!?)])|(?<=\() |(?<=(?:primo|prime)) (?=-)/g, '').replace(/,(?:\s*,)+/g, ',').replace(/,(?=[.;:!?)]|$)/g, '');
        s = s.replace(/ (più|meno|plus|minus) (?=(?:più|meno|plus|minus) (?!o ))/g, ' $1, ').replace(/ \/ (?=\d)/g, d(' fratto ', ' over '));
        const doppia = (g, prima) => { const a = suono(g); return !!a.length && a.join(' ') === suono(prima).slice(-a.length).join(' '); };
        for (let k = 0; k < 2; k++)
            s = s.replace(/\((?:«([^«»]{1,40})»|([^\s,:«»()]{1,20}))[,:] /g, (x, g, h, i, t) => doppia(g || h, t.slice(0, i)) ? '(' : x);
        return s.replace(/,? «([^«»]{1,40})»(,?)(?!\))/g, (x, g, v, i, t) => doppia(g, t.slice(0, i)) ? (x[0] === ',' ? '' : v) : x)
            .replace(/\s*\(([^()]{1,60})\)/g, (x, g, i, t) => doppia(g, t.slice(0, i)) ? '' : x).trim();
    }
    const ABBR = /(?:^|[^\p{L}\p{N}])(?:\p{Lu}\p{Ll}{0,3}|\p{Ll}{1,2}|[bcdfghj-np-tv-z]{3})\.$|(^|\s)\d\d?\.$/u;
    const frasi = (t) => t.split(/(?<=[.!?…][»”"')*]*)\s+(?=[«“"'(*]*(?![IVXLC]{2,}\b)\p{Lu})/u).reduce((a, x) => {
        const u = a[a.length - 1];
        if (u && (u.length < 30 || x.length < 30 || ABBR.test(u)))
            a[a.length - 1] = u + ' ' + x;
        else
            a.push(x);
        return a;
    }, []);
    return { detto, frasi };
})();
