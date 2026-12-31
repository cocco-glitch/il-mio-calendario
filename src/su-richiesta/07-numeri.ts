// ============================================================
// 07-numeri.ts — i numeri e le unità di un testo di Wind contro le pagine del libro, a 0 token. Uscito da 07-locale.ts (app.js) il 24/12: lo usano
// solo la spiegazione, «Chiedi a Wind» e «C'è un errore?», mai l'avvio. Ospite di studio-verifica.js: si carica con conTesto (07-lezione.ts).
// Contratto: fedele(testo, fonti, pagine) = '' o il motivo; conversione(testo, libro) = la conversione sbagliata o ''; numeri, inCifre, altraUnita.
// ============================================================

const Numeri = (() => {
  /** Numeri in lettere (italiano e inglese) → valore, per Numeri.fedele: 0–20, decine, cento, mille. Regola sulla lingua, non su una fonte. */
  const NUMERI_PAROLA = (() => {
    const o = new Map<string, number>([['una', 1]]), d = [30, 40, 50, 60, 70, 80, 90, 100, 1000];
    'zero uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti'.split(' ').forEach((w, i) => o.set(w, i));
    'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(' ').forEach((w, i) => o.set(w, i));
    'trenta quaranta cinquanta sessanta settanta ottanta novanta cento mille'.split(' ').forEach((w, i) => o.set(w, d[i]));
    'thirty forty fifty sixty seventy eighty ninety hundred thousand'.split(' ').forEach((w, i) => o.set(w, d[i]));
    return o;
  })();
  /** Numeri in lettere anche composti, IT ed EN: «ventuno», «duecentocinquanta», «twenty-one», «two hundred and fifty» (non «sette otto»). In minuscolo. */
  const V = NUMERI_PAROLA, ATOMO = [...V.keys(), 'mila'].sort((a, b) => b.length - a.length).map(k => k.replace(/(?<=nt)[iao]$/, '(?:$&|(?=un(?:o|mila|(?!\\p{L}))|otto))')).join('|') + '|(?<=nt)un(?=mila|(?!\\p{L}))|tré', W = '(?:' + ATOMO + ')+',
    LETTERE = RegExp('(?<!\\p{L})' + W + '(?:(?<=ty)-' + W + '|\\s(?:hundred|thousand)|(?<=hundred|thousand)\\s(?:and\\s(?!\\S+\\s(?:hundred|thousand)))?' + W + ')*(?!\\p{L})', 'gu');
  const inCifre = (x: string) => x.replace(LETTERE, y => { let c = 0, m = 0; for (const a of y.match(RegExp(ATOMO, 'gu'))!) { const v = a === 'un' ? 1 : V.get(a.replace('é', 'e')) ?? V.get(a + 'i') ?? V.get(a + 'a') ?? V.get(a + 'o') ?? 1e3; if (v < 100) c += v; else { c = (c || 1) * v; if (v > 100) { m += c; c = 0; } } } return '' + (m + c); });
  /** (P) 20/12: il testo «con carattere» resta fedele alle pagine, a 0 token; '' = sì, altrimenti il motivo. Regole sulla struttura, per ogni
   *  libro e lingua: ogni numero (per valore, segno compreso; non gli ordinali «1°») sta nelle pagine; ogni paragrafo ha la sua [p. N],
   *  tranne «Paragone», «Ti serve sapere» e «Qui lascio fuori», che per natura non citano. */
  // 22/12 notte (B: in fisica il carattere spariva in 12 concetti su 20, per numeri giusti scritti in un altro modo). Regole sulla scrittura, IT ed EN:
  const CIR = 'асеорхукіАВЕКМНОРСТХІο', LAT = 'aceopxykiABEKMHOPCTXIo';
  /** «fagо» con la «о» cirillica → «fago»: solo dentro una parola che ha anche lettere latine; una parola tutta cirillica o greca resta.
   *  «v_o», «x_{0}» → «v₀», «x₀»: solo dopo una lettera sola («nome_o», «x_01» restano). */
  const lettere = (t: string) => t.replace(/[\p{L}]+/gu, w => /[a-zà-ù]/i.test(w) && /[\u0400-\u04FFο]/.test(w) ? [...w].map(c => { const k = CIR.indexOf(c); return k < 0 ? c : LAT[k]; }).join('') : w)
    .replace(/(?<![\p{L}\p{N}_])(\p{L})_(?:[o0]|\{[o0]\})(?![\p{L}\p{Nd}_])/gu, '$1₀');
  /** «motore (motore)», «il lavoro («lavoro»)»: la glossa uguale alla parola si toglie. */
  const glosse = (t: string) => t.replace(/(?<!\p{L})(\p{L}[\p{L}\p{N}'’ -]{1,40}?)([»”"*]*)\s*\(\s*[«“"*]*\1[»”"*]*\s*(?:\)|[,:;]\s*(?=[^)]))/giu, (x, a: string, b: string) => a + b + (x.endsWith(')') ? '' : ' ('));

  const CIFRE_AP = '⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉', cifreAp = (x: string) => x.replace(/⁻/g, '-').replace(/[⁰¹²³⁴-⁹₀-₉]/g, c => String(CIFRE_AP.indexOf(c) % 10));
  /** «(3.21)» in una frase con una formula o che la nomina = numero di formula, non un valore. */
  const NUM_FORMULA = /\s*\((?:eq\.\s*)?\d{1,2}\.\d{1,3}[a-z]?\)/g;
  const senzaNumFormula = (x: string) => x.split(/((?<=[.!?\]])\s+(?=\p{Lu}))/u).map(f => /=|\b(?:equazion|formul|relazion|espression|equation|expression|relation)/i.test(f) ? f.replace(NUM_FORMULA, '') : f).join('');
  /** «i passaggi sono 3», «2 motivi principali»: si contano le parti del discorso (parole di qualsiasi materia), mai le cose di cui parla il libro. */
  const CONTI = '(?:passaggi|motivi|ragioni|idee|cose|punti chiave|steps|reasons|ideas|things|key points)', CONTA = RegExp('(?<![\\p{N}.,])[2-9](?=\\s+(?:\\p{L}+\\s+)?' + CONTI + '(?!\\p{L}))|(?<=(?<!\\p{L})' + CONTI + '\\s+(?:sono|are)\\s+)[2-9](?![\\p{N}.,])', 'giu');
  /** La pagina ha perso le formule (nel PDF sono immagini): un numero di formula a fine riga senza «=» sulla riga, oppure almeno 2 articoli, preposizioni
   *  o verbi «essere» seguiti subito da un segno di punteggiatura («è  .», «where  is the», «data da ,»): in una frase intera non succede (IT ed EN). */
  const formulePerse = (p: string) => p.split('\n').some(r => /\(\d{1,2}\.\d{1,3}[a-z]?\)\s*$/.test(r) && !/=/.test(r) && !/\b(?:equazion|formul|equation|eq\.)[^.]*$/i.test(r))
    || (p.match(/(?<![\p{L}'’])(?:il|lo|la|di|del|della|da|dal|dalla|con|per|è|al|alla|the|of|by|with|is|are|from|an)\s+[.,;:](?=\s|$)/giu) || []).length >= 2;
  // 21/12 (SCOUT 17): per VALORE, non per cifre (prima 1,5 = 15, 2,5% = 25, 0.5 = 05, −70 = 70). Regole sulla scrittura dei numeri, IT ed EN:
  // segno (−, -, –) se non segue lettera o numero («10-20», «COVID-19» no); «.05» = 0,05; 3 cifre dopo un solo separatore = migliaia o decimale.
  const numeri = (x: string) => Array.from(x.matchAll(/(?:(?<![\p{L}\p{N}])(?<!\p{N}\s*)[−–-])?(?:\d+(?:[.,]\d+)*|(?<![\p{L}\p{N}])[.,]\d+)/gu), m => {
    const n = m[0];
    const neg = /^[−–-]/.test(n), t = n.replace(/^[−–-]/, ''), g = t.split(/[.,]/), s = t.replace(/\d/g, '');
    const v = (y: string) => { const k = Number(y); return String(neg && k ? -k : k); }, tre = (a: string[]) => /^[1-9]\d{0,2}$/.test(a[0]) && a.slice(1).every(y => y.length === 3);
    const l = !s ? [v(t)] : !g[0] ? (g.length === 2 ? [v('0.' + g[1])] : null) : s.length === 1 ? [...tre(g) ? [v(g.join(''))] : [], v(g[0] + '.' + g[1])]
      : new Set(s).size === 1 ? (tre(g) ? [v(g.join(''))] : null) : !s.slice(0, -1).includes(s.slice(-1)) && tre(g.slice(0, -1)) ? [v(g.slice(0, -1).join('') + '.' + g[g.length - 1])] : null;
    return { n, i: m.index!, l: l || g.filter(Boolean).map(y => String(+y)), parti: !l };   // «2.3.1», «1,2,3»: ogni parte deve stare nelle pagine
  });
  /** 31/12 (prova di D): i numeri scritti col meno, «-500» o «meno 500», IT ed EN; non «10 meno 5», «10 kg meno 5 kg», «più o meno 5», «10^-5», «+/-5». */
  const negativi = (x: string) => numeri(x.replace(/(?<![\p{L}\d]|(?:o|or|lo)\s|\d\s*(?!(?:è|fa|is|e|and)\s)[\p{L}%°/]+\s)(?:meno|minus)\s(?=\d)/giu, y => '-'.padStart(y.length)).replace(/[\^)/]-/g, '  ')).filter(n => n.n[0] === '-');
  // ---------- conversioni ----------
  /** L'unità subito dopo un numero: parola e coda. Con una coda («mg/kg», «mg al giorno», «m²», «metri quadri») è un'altra unità. */
  const UNITA = /^\s*(?!(?:è|e|ed|sono|er[ao]n?o?|st?a(?:nno)?|rest\p{L}*|non|o|ma|quindi|perciò|perché|che|cioè|in|di|da|a|per|con|se|circa|is|are|was|and|or|so|but)(?!\p{L}))([%°\p{L}µ]+)((?:\^-?\d|\s*\/\s*\p{L}+|\s(?:per|al|alla|ogni|an?)\s\p{L}+|\sall['’]\p{L}+|\sl['’](?:ora|una)|\s(?:quadr|cub|orar|giornalier)\p{L}+)*)(?:\s(?:di|of)\s\p{L}+)?/iu;
  /** Massa, volume, lunghezza e tempo, IT ed EN: grandezza e valore di un'unità. Mesi, anni e temperature restano parole qualsiasi. */
  const misura = (u: string): [string, number] | undefined => {
    const x = u.toLowerCase().replace(/gramm?[oie]?s?$/, 'g').replace(/lit(?:r[oie]|er)s?$/, 'l').replace(/met(?:r[oie]|er)s?$/, 'm').replace(/^[ck]h?il[oi]s?/, 'k').replace(/^(?:micro|mc(?=g)|μ)/, 'µ').replace(/^milli/, 'm').replace(/^centi/, 'c').replace(/^deci/, 'd').replace(/^nano/, 'n'),
      m = /^([nµmcdk]?)([glm])$/.exec(x === 'k' ? 'kg' : x), i = [/^s(?:ec.*)?$/, /^min(?:ut.+)?$/, /^(?:or[ae]|h|hours?)$/, /^(?:giorn[oi]|days?)$/, /^(?:settiman[ae]|weeks?)$/].findIndex(y => y.test(x));
    return i >= 0 ? ['t', [1, 60, 3600, 86400, 604800][i]] : m ? [m[2], m[1] ? [1e-3, 1, 1e3, 1e4, 1e5, 1e9]['nµmcdk'.indexOf(m[1])] : 1e6] : undefined;
  };
  /** «900 mg sono 9 g»: due misure della stessa grandezza legate da «sono», «=», «cioè», che non sono uguali. Nel dubbio nessun giudizio: più pezzi («3 compresse
   *  da 500 mg sono 1,5 g»), una sostanza che cambia («1 kg di carne sono 700 g»), la scala di una carta, una frase che la dice sbagliata, o la stessa nel libro. */
  function conversione(testo: string, libro = ''): string {
    const UGUALE = /^\s*(?:(?:è|sono|fa|fanno|val(?:e|gono)|is|are|equals?)\s|,?\s*(?:cioè|ossia|ovvero|pari a|that is)\s|(?:equival|corrispond)\p{L}*\s(?:a\s)?|[=≈])\s*(?:(?:circa|about)\s)?(\d+(?:[.,]\d+)*)/iu;
    /** Con una coda sola conta anche quella: «mg/ml», «litri al minuto». */
    const intera = (u: RegExpExecArray): [string, number] | undefined => { const a = misura(u[1]), c = /^(?:\s*\/\s*|\s(?:per|al|alla|ogni|an?)\s|\s(?:al)?l['’])(\p{L}+)$/u.exec(u[2])?.[1], b = c && misura(c); return !u[2] ? a : a && b ? [a[0] + '/' + b[0], a[1] / b[1]] : undefined; };
    const storte = (y: string, tutte = false) => { const t = Rimandi.togli(y).replace(/(?<!\p{L})(?:mezz(?:[oa]\s|['’]\s?)|(?:an?\s)?half\s(?:an?\s|of\s)?)(?=\p{L})/giu, '0,5 ')
        .replace(RegExp(LETTERE.source, 'giu'), z => /^(?:un[oa]?|one|mila)$/i.test(z) ? z : String(V.get(z.toLowerCase()) ?? inCifre(z.toLowerCase())))
        .replace(/(?<![\d.,])[1-9]\d{0,2}(?:[ \u00a0\u202f]\d{3})+(?!\d)/g, z => z.replace(/\D/g, '')), out: string[] = [];
      for (const m of t.matchAll(/(?<![\p{L}\d.,]|[*×·/+^−-]\s*)\d+(?:[.,]\d+)*/gu)) {
        const r = t.slice(m.index! + m[0].length), u = UNITA.exec(r), g = u && UGUALE.exec(r.slice(u[0].length)); if (!g) continue;
        const r2 = r.slice(u!.index + u![0].length + g[0].length), w = UNITA.exec(r2), A = intera(u!), B = w && intera(w); if (!A || !B || A[0] !== B[0] || A[1] === B[1] && (!u![2] || u![0].trim() === w![0].trim())) continue;
        const dopo = r2.slice(w![0].length), prima = t.slice(0, m.index!), inciso = inCifre(prima.split(/[.;:!?,]\s/).pop()!.toLowerCase()), f = (prima.split(/[.!?]\s/).pop()! + r.split(/[.!?]\s/)[0]);
        if (!tutte && (/\s(?:di|of)\s/i.test(w![0]) || /\d.*\s(?:e|and)\s*$/i.test(inciso) || !/^\s*(?:$|[.,;:!?)»\]]|(?:e|ed|o|ma|quindi|perciò|and|or|so|but)\s(?!mezz|un quarto|an? (?:half|quarter)|half|\d))/iu.test(dopo) || /sbagli|errat|fals|wrong|incorrect|(?:scritt|dett)[oi]/i.test(f)
          || A[0] === 'm' && /(?<!\p{L})(?:scal[ae]|mapp[ae]|maps?|cart(?:a|in[ae])|disegn|drawing|modell|model)/iu.test(f) || !/[=≈]\s*$/.test(prima) && /\d/.test(inciso.replace(/(?<![\d.,])1(?![\d.,])/g, '')) || /(?<!\p{L})(?:ogni|ciascun|each|every)/iu.test(inciso))) continue;
        const cifra = (z: string) => z.replace(/[.,]/g, '').replace(/^0+|0+$/g, ''), sciolto = /(?<!\p{L})(?:d[aei]\p{L}*|of|by)\s*$/iu.test(prima) || /\s(?:di|of)\s/i.test(u![0]); if (sciolto && cifra(m[0]) !== cifra(g[1])) continue;
        const mezza = .5001 * B[1] / 10 ** (/[.,](\d+)$/.exec(g[1])?.[1].length || 0), V = (z: string, k: number) => numeri(z)[0].l.map(q => +q * k);
        if (!V(m[0], A[1]).some(a => V(g[1], B[1]).some(b => { const d = Math.abs(a - b); return d <= .05 * a || d <= .15 * a && d <= mezza; }))) out.push((m[0] + u![0] + g[0] + w![0]).replace(/\s+/g, ' '));
      } return out; };
    const l = storte(testo); return l.length ? l.find(x => !storte(libro, true).includes(x)) || '' : '';
  }
  /** Ogni numero, in cifre o a parole, con la sua unità, staccata da «al giorno», «/kg»… : `g` = grandezza con i suoi «per» («g», «g/t», «g/g/t»; «?/t» per «72 battiti al minuto»; «g/?» = un «per» che
   *  non si conosce; '' = forse una misura: in una tabella, «4 lunghe ore»; '-' = «4 motivi»), `k` = valore di uno, `h` = valore della sola unità, `due` = vicino a uno ione con due cariche.
   *  Riconosce anche mesi, anni, i simboli SI con il prefisso (mA, kV), e in «5-10 mg» il 5. */
  const misurati = (t: string) => {
    const di = (u?: string): [string, number] | undefined => {
      // «msec», «millisecondi» → «ms»; maiuscole e minuscole contano: «ms» sono millisecondi, «mM» millimolare, «K» kelvin
      const x = (u || '').replace(/^(?:(m|n)(?:illi|ano)?|(?:µ|μ|micro))sec\p{L}*$/iu, (_, p?: string) => (p || 'µ').toLowerCase() + 's'), s = /^([pnµμmkMG]?)(V|A|W|Hz|J|Pa|mol|cal|eV|N|Eq|M|s)$/.exec(x);
      const l = /^(?:(mes[ei]|months?)|ann[oi]|years?)$/i.exec(x), gr = /^(?:[°º˚◦]|gradi|degrees?)\s?(c|f)/i.exec(x), aq = /^([cm])m\s?H(g|[2₂]O)$/.exec(x);
      return s ? [s[2] === 's' ? 't' : s[2] === 'M' ? 'mol/l' : s[2], (s[1] ? [1e-12, 1e-9, 1e-6, 1e-6, 1e-3, 1e3, 1e6, 1e9]['pnµμmkMG'.indexOf(s[1])] : 1) / (s[2] === 'M' ? 1e6 : 1)] : l ? ['t', l[1] ? 2629800 : 31557600]
        : gr ? ['°' + gr[1].toLowerCase(), 1] : /^(?:K|kelvin)$/.test(x) ? ['°k', 1] : aq ? ['Pa', (aq[1] === 'c' ? 10 : 1) * (aq[2] === 'g' ? 133.322 : 9.80665)]
        : /^(?:%|per\s?cent)/i.test(x) ? ['pc', 1] : /^(?:I?U|UI|[Uu]nit(?:à|s?)(?!\p{L}).*|[Ii]nternational.*)$/u.test(x) ? ['ui', 1] : misura(x);
    };
    // il periodo ha molti nomi: «al dì», «die», «daily», «annuo». Le lettere sole («/d», «/y») valgono solo dopo un «per»
    const ogni = (w: string): [string, number] | undefined => { const i = [/^(?:d[iì]e?|d|q\.?d|giornalier.|quotidian.|daily)$/i, /^(?:orari.?|hourly|hr)$/i, /^(?:settimanal.|weekly|wk)$/i, /^(?:mensil.|monthly|mo)$/i, /^(?:annu\p{L}+|yearly|yr|y)$/iu].findIndex(y => y.test(w));
      return i < 0 ? di(w) || di(w.toLowerCase()) : ['t', [86400, 3600, 604800, 2629800, 31557600][i]]; };
    return Array.from(t.toLowerCase().matchAll(MISURATI), m => {
      const n = /^\d/.test(m[0]) ? numeri(m[0].replace(/\s/g, ''))[0].l.map(Number) : [V.get(m[0]) ?? +inCifre(m[0])], i = m.index! + m[0].length;
      const da = /^\s?(?:[-–−]|(?:a|o|to|or)\s)\s?\d+(?:[.,]\d+)*/.exec(t.slice(i))?.[0].length || 0, r = t.slice(i + da), a = NOME_UNITA.exec(r), A = di(a?.[1]);
      const c0 = a ? r.slice(a[0].length) : ''; let g = A?.[0] || '?', h = A?.[1] || 1, k = h, c = c0, z = 0;
      for (let p; z < 2 && (p = PER.exec(c)); z++) {
        const w = p[1] || p[2] || p[3], B = ogni(w); if (!B && (z || /^\s(?:di|of|d['’])/.test(p[0]))) break;
        g += '/' + (B?.[0] || '?'); k /= B?.[1] || 1; c = c.slice(p[0].length); if (!B) { z++; break; }
      }
      return { n, x: t.slice(m.index!, i + (a ? da + a[0].length : 0)), k, h,
        g: A || z && g !== '?/?' ? g.split('/').map((x, i) => i ? '/' + x : x).sort((x, y) => +(x[0] === '/') - +(y[0] === '/') || (x < y ? -1 : 1)).join('') : a && !z && !r.split(/[^\p{L}µ]+/u, 5).some(di) ? '-' : '',
        due: /^(?:mol|Eq)/.test(g) && dueCariche(t.slice(Math.max(0, m.index! - 60), m.index!).replace(/\(([^()]*)\)/g, ' $1 ').replace(/\s*[:(]\s*$/, ' ').split(CLAUSOLA).pop()!, c0.slice(0, 60).split(CLAUSOLA)[0]) };
    });
  };
  const NOME_UNITA = /^[\s-]?([cm]m\s?H(?:g|[2₂]O)|(?:[°º˚◦]\s?|(?:gradi|degrees?)\s)(?:celsius|centigrad[io]|fahrenheit|[CF](?!\p{L}))|%|per\s?cento?(?!\p{L})|(?:unità inter|international u)\p{L}+|[\p{L}µ]+)/iu;
  /** Un «per» dopo l'unità, anche dopo la sostanza («9 g di cloruro di sodio per litro»): «/kg», «al dì», «una volta al giorno», «in un anno»; «min⁻¹»; «daily», «giornalieri», «die». */
  const PER_COSA = /(?:\s*\/\s*|\s(?:(?:una volta|once)\s)?(?:(?:per|al|alla|ogni|an?|pro|each|every|for each|in (?:una?|an?|one|each|ogni))\s|(?:al)?l['’]|in un['’]))([\p{L}µ]+)(?!['’])|[\s·.]?(\p{L}{1,3})\s?(?:⁻¹|\^?[−–-]1)(?!\d)/u.source,
    PERIODO = /\s(?:once\s)?(die|q\.?d(?!\p{L})|daily|giornalier[aeio]|quotidian[aeio]|hourly|orari[ao]?|weekly|settimanal[ei]|monthly|mensil[ei]|yearly|annu(?:al(?:ly)?|[aeio]))(?!\p{L})/u.source,
    PER = RegExp('^(?:\\s(?:di|of|d[\'’])\\s?\\p{L}+(?:\\s\\p{L}+){0,3}?)?(?:' + PER_COSA + '|' + PERIODO + ')', 'iu');
  const CLAUSOLA = /[.,;:](?!\d)|[\n\t|()]|\s(?:ed?|and|or?|con|with)\s/, DUE = /(?<!\p{L})(?:(?:[Cc]alci|[Mm]agnesi)(?:o|um)|Ca|Mg)(?!\p{L})|(?:²|\b2)[⁺+⁻]/u,
    UNA = '(?<!\\p{L})(?:(?:potassi|sodi|liti|lithi|ammoni)(?:o|um)|(?:K|Na|Li|Cl)[⁺+⁻−-])(?!\\p{L})';
  const UNA_PRIMA = RegExp(UNA + '(?:\\s\\p{L}+(?:ide|ate|uro|ato))?\\s*[:=]?\\s*$', 'iu'), UNA_DOPO = RegExp('^(?:/\\p{L}+)?\\s(?:di|of)\\s(?:\\p{L}+\\s(?:di\\s)?)?' + UNA, 'iu');
  /** La misura è di uno ione con due cariche? `prima` e `dopo` = le parole della stessa frase ai suoi lati. Vicino ce n'è uno: sì, salvo che la misura sia attaccata a uno ione con una carica
   *  sola («cloruro di potassio 40 mEq prima di calcio», «40 mEq di potassio»). Nel dubbio sì: meglio un falso allarme che una dose doppia lasciata passare. */
  const dueCariche = (prima: string, dopo: string) => DUE.test(prima + ' ' + dopo) && !(/^(?:\/\p{L}+)?\s(?:di|of)\s/iu.test(dopo) ? !DUE.test(UNA_DOPO.exec(dopo)?.[0] || 'Ca') : UNA_PRIMA.test(prima));
  const MISURATI = RegExp('(?<![\\p{L}\\d]|\\d[.,])(?:[1-9]\\d{0,2}(?:[ \\u00a0\\u202f]\\d{3})+(?!\\d)|\\d+(?:[.,]\\d+)*)|' + LETTERE.source, 'gu');
  type Misurato = ReturnType<typeof misurati>[number];
  const testa = (q: Misurato) => q.g.split('/')[0];
  /** Quantità che si scambiano davvero con lo stesso numero: «10 UI» → «10 ml», «10 mg» → «10 ml», «37 °C» → «37 °F». Non grammi e millilitri, chili e litri (uguali per l'acqua); mEq e mmol
   *  solo vicino a uno ione con due cariche, dove 1 mmol sono 2 mEq (per gli altri sono uguali, o non si sa). */
  const scambiata = (q: Misurato, m: Misurato) => {
    const x = testa(q), y = testa(m), Q = /^(?:ui|g|l|mol|Eq)$/;
    return x !== y && (Q.test(x) && Q.test(y) ? /^(?:mol|Eq){2}$/.test(x + y) ? q.due || m.due : !(x === 'g' && y === 'l' && q.h === 1e3 * m.h || x === 'l' && y === 'g' && m.h === 1e3 * q.h) : x[0] === '°' && y[0] === '°');
  };
  /** «300 µg» dove il libro ha solo «300 mg», «5 minuti» per «5 ore», «al secondo» per «al minuto»: stesso numero e stessa grandezza, valore diverso; o due quantità che si scambiano. L'unità si
   *  confronta anche da sola: «25 mg al dì» per «25 µg/die» si vede comunque sia detto il periodo. Nel dubbio nessun giudizio: nella pagina lo stesso numero è anche senza unità, una sua misura
   *  vale altrettanto («120 minuti» per «2 ore», «98,6 °F» per «37 °C»), o c'è con quell'unità e un altro «per» («25 mg» per «25 mg/kg»). */
  function altraUnita(testo: string, pagina: string): string[] {
    const P = misurati(pagina), GRADI: Record<string, (v: number) => number> = { '°c': v => v, '°f': v => (v - 32) / 1.8, '°k': v => v - 273.15 };
    const pari = (q: Misurato, m: Misurato) => q.n.some(y => m.n.some(z => q.g === m.g ? Math.abs(y * q.k - z * m.k) <= .05 * z * m.k : !!GRADI[q.g] && !!GRADI[m.g] && Math.abs(GRADI[q.g](y) - GRADI[m.g](z)) < .6));
    return misurati(testo).filter(m => {
      const p = m.g > '-' ? P.filter(q => q.n.some(y => m.n.includes(y))) : [], x = testa(m), stessa = p.filter(q => testa(q) === x);
      return (p.some(q => q.g === m.g) || (x !== '?' && stessa.length ? stessa.every(q => q.h !== m.h) : p.some(q => scambiata(q, m)))) && p.every(q => q.g) && !P.some(q => pari(q, m));
    }).map(m => m.x);
  }
  /** `pagine` (la lezione): quelle citate dal paragrafo decidono se le formule sono perse; senza, si guarda tutto il testo. */
  function fedele(testo: string, fonti: string, pagine?: { s: string; testo: string }[]): string {
    // 22/12 notte: se la pagina citata ha perso le formule, un numero dentro una formula o un calcolo non si può giudicare: resta (e vale nelle frasi dopo)
    const calcoli: string[] = [], persa = pagine ? null : formulePerse(String(fonti || ''));
    for (const x of String(testo || '').split(/\n\s*\n/)) {
      const e = Rimandi.etichette(x);
      if (persa ?? (pagine || []).some(p => e.includes(p.s) && formulePerse(p.testo))) for (const f of x.split(/(?<=[.!?])\s+(?=\p{Lu})/u)) if (/(?<!\p{L})\p{L}[₀-₉ₐ-ₜ⁰-⁹²³]*\s*[=≈∝]|√|\d[^=.,;:]{0,8}\s*[·×*\/+−]\s*\(?\d/u.test(f)) calcoli.push(Rimandi.togli(f));
    }
    const pulito = (x: string) => Rimandi.togli(x).replace(/\d+°/g, '');
    // gli apici del libro diventano cifre staccate («10⁷» → «10 7»), i pedici attaccate («H₂O» → «H2O»): il testo di un PDF li perde in tutti e due i modi
    const pag = cifreAp(String(fonti || '').replace(/[⁻⁰¹²³⁴-⁹]+/g, ' $&')).replace(/\^[{(]?/g, ' '), fuori: string[] = [];
    // potenze di 10: vale l'esponente, anche se la pagina ha perso l'apice («107», «10 7», «10-3»); le altre potenze e «v^2» sono formule, conta la base
    const mio = senzaNumFormula(String(testo || '').split(/\n\s*\n/).filter(x => Rimandi.cita(x) || !/^\W*ti serve sapere/i.test(x)).join('\n\n')).replace(CONTA, '')
      .replace(/(?<![\p{N}.,])10\s*(?:\^[{(]?\s*([−–-]?\d+)[)}]?|([⁻]?[⁰¹²³⁴-⁹]+))/gu, (x, a?: string, b?: string) => {
        const e = cifreAp(a || b!).replace(/[−–]/, '-');
        if (!RegExp('(?<![\\d.,])10\\s?' + (e[0] === '-' ? '[−–-]\\s?' : '') + e.replace('-', '') + '(?!\\d)').test(pag) && !calcoli.some(f => f.includes(x.trim()))) fuori.push(x.trim());
        return ' ';
      }).replace(/\^[{(]?\s*[−–-]?\d+[)}]?/g, '');
    // banco (P): le pagine scrivono spesso i numeri in lettere («three sodium ions», «tre ioni»): valgono come cifre (regola sulla lingua, IT ed EN)
    // … anche composti («two hundred and fifty» = 250) e con gli spazi delle migliaia («100 000»)
    const min = (pag + '\n' + calcoli.join('\n')).toLowerCase(), qui = new Set(numeri(pulito((min + '\n' + inCifre(min).replace(/(?<![\d.,])[1-9]\d{0,2}(?:[ \u00a0\u202f]\d{3})+(?!\d)/g, y => y.replace(/\D/g, '')).replace(/(\d+)\s?mila(?!\p{L})/gu, (_, n: string) => n + '000')).replace(/\p{L}+/gu, w => NUMERI_PAROLA.has(w) ? String(NUMERI_PAROLA.get(w)) : w)))
      .flatMap(x => x.parti ? [...x.l, x.n] : x.l.flatMap(y => [y, y.replace(/^-/, '')])));   // il −70 del libro vale anche «70» (segno detto a parole)
    // 24/12: un numero composto scritto a parole nel testo si controlla come le cifre («tre» no: è anche «tre idee»). «Il Novecento», «nel settecento» sono secoli
    for (const m of mio.toLowerCase().matchAll(LETTERE)) {
      const w = mio.slice(m.index!, m.index! + m[0].length); if (V.has(m[0]) || /^(?:mila|tré|un)$/.test(m[0]) || qui.has(inCifre(m[0]))) continue;
      if (!/cento$/.test(m[0]) || !/^\p{Lu}/u.test(w) && !/(?<!\p{L})(?:il|[nds]el|[ds]?al|sul|col)\s$/iu.test(mio.slice(0, m.index!))) fuori.push(w);
    }
    fuori.push(...altraUnita(mio, String(fonti || '')).filter(x => !calcoli.some(f => f.includes(x))));
    const via = [...new Set(fuori), ...new Set(numeri(pulito(mio).replace(/(\d+)\s?mila(?!\p{L})/gu, (x, n: string) => qui.has(n + '000') ? '' : x)).filter(x => x.parti ? !qui.has(x.n) && !x.l.every(y => qui.has(y)) : !x.l.some(y => qui.has(y))).map(x => x.n))];
    if (via.length) return 'numeri non nelle pagine: ' + via.slice(0, 8).join(', ');
    const senza = String(testo || '').split(/\n\s*\n/).map(x => x.trim()).filter(x => x && !Rimandi.cita(x) && !/^\W*(paragone|ti serve sapere|qui lascio fuori)/i.test(x));
    return senza.length ? senza.length + ' paragrafi senza pagina' : '';
  }
  return { fedele, altraUnita, misurati, numeri, negativi, LETTERE, inCifre, UNITA, misura, conversione, senzaNumFormula, lettere, glosse };
})();
