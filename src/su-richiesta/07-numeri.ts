// ============================================================
// 07-numeri.ts — i numeri di un testo di Wind contro le pagine del libro, a 0 token. Uscito da 07-locale.ts (app.js) il 24/12: lo usano solo la
// spiegazione, le domande, «Chiedi a Wind» e «C'è un errore?», mai l'avvio. Ospite di studio-verifica.js: si carica con conTesto (07-lezione.ts).
// Contratto: fedele(testo, fonti, pagine) = '' o il motivo; numeri(x) = i numeri col loro valore; lettere e glosse = pulizia del testo di Wind.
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
    const qui = new Set(numeri(pulito((pag + '\n' + calcoli.join('\n')).toLowerCase().replace(/\p{L}+/gu, w => NUMERI_PAROLA.has(w) ? String(NUMERI_PAROLA.get(w)) : w)))
      .flatMap(x => x.parti ? [...x.l, x.n] : x.l.flatMap(y => [y, y.replace(/^-/, '')])));   // il −70 del libro vale anche «70» (segno detto a parole)
    const via = [...new Set(fuori), ...new Set(numeri(pulito(mio)).filter(x => x.parti ? !qui.has(x.n) && !x.l.every(y => qui.has(y)) : !x.l.some(y => qui.has(y))).map(x => x.n))];
    if (via.length) return 'numeri non nelle pagine: ' + via.slice(0, 8).join(', ');
    const senza = String(testo || '').split(/\n\s*\n/).map(x => x.trim()).filter(x => x && !Rimandi.cita(x) && !/^\W*(paragone|ti serve sapere|qui lascio fuori)/i.test(x));
    return senza.length ? senza.length + ' paragrafi senza pagina' : '';
  }
  /** Numeri in lettere anche composti, IT ed EN: «ventuno», «duecentocinquanta», «twenty-one», «two hundred and fifty» (non «sette otto»). */
  const V = NUMERI_PAROLA, ATOMO = [...V.keys(), 'mila'].sort((a, b) => b.length - a.length).map(k => k.replace(/(?<=nt)[iao]$/, '(?:$&|(?=uno|otto))')).join('|'), W = '(?:' + ATOMO + ')+',
    LETTERE = RegExp('(?<!\\p{L})' + W + '(?:(?<=ty)-' + W + '|\\s(?:hundred|thousand)|(?<=hundred|thousand)\\s(?:and\\s(?!\\S+\\s(?:hundred|thousand)))?' + W + ')*(?!\\p{L})', 'gu');
  const inCifre = (x: string) => { let c = 0, m = 0; for (const a of x.match(RegExp(ATOMO, 'g'))!) { const v = V.get(a) ?? V.get(a + 'i') ?? V.get(a + 'a') ?? V.get(a + 'o') ?? 1e3; if (v < 100) c += v; else { c = (c || 1) * v; if (v > 100) { m += c; c = 0; } } } return '' + (m + c); };
  return { fedele, numeri, NUMERI_PAROLA, LETTERE, inCifre, senzaNumFormula, lettere, glosse };
})();
