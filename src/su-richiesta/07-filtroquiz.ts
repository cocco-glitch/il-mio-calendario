// =====================================================================
// 07-filtroquiz.ts — 09/12 (motore quiz · precisione): i controlli locali delle domande dell'AI (0 token), prima in app.js (CreaQuiz.controlla).
// Stanno nel chunk quiz-cervello.js, caricato solo quando si generano quiz: così le riparazioni locali crescono senza pesare sull'avvio.
// =====================================================================
const FiltroQuiz = (() => {
  const { n2, parole, LV } = (() => { try { return CreaQuiz.interni; } catch { return {} as typeof CreaQuiz.interni; } })();   // test in VM senza app.js
  function simile(a: string, b: string): number { const A = parole(a), B = parole(b); if (!A.size || !B.size) return 0; let c = 0; A.forEach(w => { if (B.has(w)) c++; }); return c / (A.size + B.size - c); }
  // ---------- 09/12 (giudici ciechi sulle pronte: 6 su 41 con «perché è sbagliata» errati o scambiati, 5 con termini inglesi, 1 con distrattori equivalenti) ----------
  /** Valore di un'opzione numerica («7», «3,84», «12 m/s», «-0,5»), NaN se non è un numero. */
  const num = (s: string) => { const m = /^\s*([-−–]?\d+(?:[.,]\d+)?)\s*(?:[^\d\s=+*/×÷]\S*\s*)?$/.exec(s); return m ? Number(m[1].replace(',', '.').replace(/[−–]/, '-')) : NaN; };
  /** Valori delle espressioni aritmetiche di un testo («4 × 2», «(4 – 1) + (2 – 1)», «8 - 1»), senza eval (CSP): + − × * / ÷ e parentesi. */
  function valori(t: string): number[] {
    const out: number[] = [];
    for (const m of t.matchAll(/\(?\s*\d+(?:[.,]\d+)?(?:\s*\)?\s*[-–−+×*/÷]\s*\(?\s*\d+(?:[.,]\d+)?\s*\)?)+/g)) {
      const s = m[0].replace(/(\d),(\d)/g, '$1.$2').replace(/[–−]/g, '-').replace(/×/g, '*').replace(/÷/g, '/').replace(/\s+/g, '');
      let i = 0;
      const somma = (): number => { let v = prod(); while (s[i] === '+' || s[i] === '-') v = s[i++] === '+' ? v + prod() : v - prod(); return v; };
      const prod = (): number => { let v = atomo(); while (s[i] === '*' || s[i] === '/') v = s[i++] === '*' ? v * atomo() : v / atomo(); return v; };
      const atomo = (): number => { if (s[i] === '(') { i++; const v = somma(); if (s[i] === ')') i++; return v; } const n = /^\d+(?:\.\d+)?/.exec(s.slice(i)); if (!n) return NaN; i += n[0].length; return Number(n[0]); };
      const v = somma();
      if (Number.isFinite(v) && (s.match(/\(/g) || []).length === (s.match(/\)/g) || []).length) out.push(v);
    }
    return out;
  }
  const uguale = (a: number, b: number) => Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
  /** A quale opzione rimanda la spiegazione di un distrattore: indice 0..4, -1 se non si capisce. La sua (k) vince se è citata. */
  function rimando(o: string[], t: string, k: number): number {
    const nums = o.map(num), j = new Set<number>(), T = n2(t);
    if (nums.every(Number.isFinite)) {
      if ((t.match(/\d+(?:[.,]\d+)?/g) || []).some(x => uguale(Number(x.replace(',', '.')), nums[k]))) return k;
      for (const v of valori(t)) nums.forEach((x, i) => { if (uguale(v, x)) j.add(i); });
    } else {
      const testo = o.map(x => n2(x));
      if (testo[k].length >= 6 && T.includes(testo[k])) return k;
      testo.forEach((x, i) => { if (x.length >= 6 && T.includes(x) && !testo.some((y, h) => h !== i && y.includes(x))) j.add(i); });
    }
    return j.size === 1 ? [...j][0] : -1;
  }
  /** Le 4 spiegazioni nell'ordine dei distrattori; scambiate = riordinate (0 token); una che spiega un'altra opzione o la corretta = null. */
  function allinea(o: string[], ew: string[]): string[] | null {
    const r = ew.map((t, k) => rimando(o, t, k + 1));
    if (r.every((x, k) => x < 0 || x === k + 1)) return ew;
    // riordinabili se le spiegazioni riconosciute si scambiano fra loro (le altre restano al loro posto); una che spiega la corretta o due sulla stessa opzione: no
    const note = r.map((x, k) => [k, x]).filter(([, x]) => x >= 0), da = note.map(([k]) => k + 1).sort().join(), a = note.map(([, x]) => x).sort().join();
    if (r.includes(0) || da !== a) return null;
    const z = ew.slice(); for (const [k, x] of note) z[x - 1] = ew[k]; return z;
  }
  /** Due opzioni con lo stesso valore («0,5» e «0.50») o la stessa formula con i termini in altro ordine («y = 20 + 50x», «y = 50x + 20»). */
  function equivalenti(o: string[]): boolean {
    const forma = (s: string) => { const t = n2(s).replace(/\s+/g, '').replace(/[−–]/g, '-'), q = t.indexOf('='), r = t.slice(q + 1);
      if (!/[a-z]/.test(r) || !/[+-]/.test(r.slice(1))) return ''; return t.slice(0, q + 1) + r.replace(/(.)-/g, '$1+-').split('+').filter(Boolean).sort().join('+'); };
    const f = o.map(forma), v = o.map(num);
    return o.some((_, i) => o.some((__, j) => j > i && ((f[i] && f[i] === f[j]) || (Number.isFinite(v[i]) && Number.isFinite(v[j]) && uguale(v[i], v[j])))));
  }
  /** Parole inglesi in domanda e opzioni (la citazione resta nella lingua della fonte). ⭐ 09/12 (regola dell'universalità): solo la lingua, mai
   *  il lessico di una materia: parole funzione («the», «of», «and»…), grafie e finali che l'italiano non ha (th, sh, ck, ph, wh, k, w;
   *  -ing, -ed, -ly, -ment, -ous, -ful, -less, -ness, -ship, -ity, -tion, -sion, finale in «y»), esclusi i prestiti d'uso generale.
   *  Un termine di disciplina passa tradotto con l'originale tra parentesi («consapevolezza (mindfulness)»). */
  const EN_F = new Set('the of and with for to is are by from on at an or not that this which was were has have its their these those'.split(' '));
  const PRESTITI = new Set(('test feedback software hardware online offline network marketing training setting screening ranking timing budget leadership partnership '
    + 'privacy hobby lobby party weekend workshop meeting shopping parking jogging camping stalking mobbing burnout lockdown link kit check okay standard performance team staff stress '
    + 'spray killer bias range trend sport computer smartphone password file web wifi email show flash kiwi whisky rugby hockey poker jockey jersey yoga yogurt baby sexy body display').split(' '));
  // con la maiuscola contano solo i finali che i nomi propri non hanno (Beijing, Reading, Kipling, Washington restano)
  const morf = (w: string, l: string) => l.length > 5 && /(?:ment|ous|ful|less|ness|ship|ity|tion|sion)s?$/.test(l)
    || w === l && (l.length > 3 && /th|sh|ck|ph|wh|[kw]/.test(l) && !/(?:[aio]|(?:an|ist|ism)[ei])$/.test(l) || l.length > 4 && /(?:ing|ed|ly)$/.test(l) || /^[a-z]{3,}y$/.test(l));
  // 09/12 (libri dell'utente in italiano): una fonte in italiano usa già le sue parole come italiane («newton», «kelvin», «watt», «pixel»)
  const IT_F = /\b(?:il|lo|la|gli|le|di|del|della|che|per|una|sono|nel|dei|delle)\b/g, EN_FR = /\b(?:the|of|and|is|are|to|which|that|with)\b/g;
  /** Fonti divise per lingua, blocco per blocco ([[file, p. n]]): appunti italiani e libro inglese insieme non si confondono. Cache sull'ultima fonte. */
  let LINGUE: { fonte: string; it: Set<string>; altro: string } | null = null;
  function lingue(fonte: string): { it: Set<string>; altro: string } {
    if (LINGUE && LINGUE.fonte === fonte) return LINGUE;
    const it = new Set<string>(); let altro = '';
    for (const b of fonte.toLowerCase().split(/(?=\[\[)/)) {
      if ((b.match(IT_F) || []).length > (b.match(EN_FR) || []).length) for (const w of b.match(/[a-zà-ÿ]+/g) || []) it.add(w); else altro += ' ' + b; }
    LINGUE = { fonte, it, altro }; return LINGUE;
  }
  function inglesi(s: string, fonte = ''): string[] {
    const L = lingue(fonte);
    // nomi propri di enti e leggi («Department of Homeland Security», «Human Trafficking Prosecution Unit») restano com'erano
    // e il termine originale tra parentesi dopo la traduzione («fatica da compassione (compassion fatigue)»)
    // 09/12 (giudici sul collaudo v2): una riga per testo, così le opzioni «Force», «Exploitation»… non sembrano UN nome proprio;
    // i nomi con il trattino e una maiuscola interna («Goodness-of-Fit», «Chi-Square») sono nomi di test e restano
    // un'unità di misura dopo un numero («300 kelvin», «5 watt») non è una parola inglese; le derivate in -iano/-ismo restano italiane (vedi morf)
    s = s.replace(/\d[\d.,]*\s*[A-Za-z]+/g, ' ').replace(/\([^)]*\)/g, ' ').replace(/\b[A-Za-z]+(?:-[A-Za-z]+)*-[A-Z][a-z]*\b/g, ' ').replace(/\b[A-Z][\w'’.-]*(?:[ \t]+(?:(?:of|and|the|for|on)[ \t]+)*[A-Z][\w'’.-]*)+/g, ' ');
    return Array.from(new Set((s.match(/[A-Za-zÀ-ÿ]+/g) || []).filter(w => { const l = w.toLowerCase(); if (PRESTITI.has(l)) return false;
      if (L.it.has(l)) return false;
      return EN_F.has(l) && (l.length > 2 || w === l) || morf(w, l); })));
  }
  /** Opzioni copiate tali e quali da una fonte NON italiana (≥ 2 parole, nessuna parola funzione italiana): «Bivariate data», «Cell membrane».
   *  I nomi propri di enti in maiuscole restano (come in inglesi()). */
  const IT_P = /^(?:il|lo|la|i|gli|le|un|una|uno|di|del|della|dei|delle|e|è|che|per|con|in|a|da|su|non|si|al|alla|nel|nella|più)$/i;
  function nonTradotte(o: unknown[], fonte: string): string[] {
    const { altro } = lingue(fonte), orig = fonte.replace(/\s+/g, ' ');
    if (!altro.trim()) return [];
    return o.filter((x): x is string => typeof x === 'string').map(x => x.replace(/\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim()).filter(x => { const w = x.match(/[A-Za-zÀ-ÿ]+/g) || [];
      if (w.length < 2 || w.filter(y => y.length >= 3).length < 2 || w.some(y => IT_P.test(y)) || !altro.replace(/\s+/g, ' ').includes(x.toLowerCase())) return false;
      // un nome scritto con le stesse maiuscole a metà frase nella fonte («Homo sapiens», «Wage and Hour Division») è un nome: resta;
      // «Standard Deviation» (nella fonte in minuscolo) e «The Department of Justice» (articolo inglese) no
      const k = x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      // un nome di ente in maiuscole («U.S. Department of Labor») basta che ci sia con le stesse maiuscole; un nome in minuscolo dopo la prima
      // («Homo sapiens») deve stare a metà frase, perché a inizio frase anche «Cell membrane» avrebbe la maiuscola
      const titolo = w.filter(y => y.length >= 4).every(y => /^[A-Z]/.test(y));
      return /^the\b/i.test(x) || !/[A-Z]/.test(x) || !RegExp((titolo ? '' : '[a-z,;:(]\\s') + k).test(orig); });
  }
  /** Rimandi alla struttura di un libro qualsiasi (⭐ universalità); «sezione trasversale», «cella della tabella», «grafico di …» sono contenuto. */
  const RIMANDO = RegExp('\\b(capitol[oi]|paragraf[oi]|nel testo|la fonte|il brano|(?:nella|dalla|questa|seguente) (?:tabella|sezione|figura|appendice|pagina)'
    + "|(?:nel|dal|questo|seguente) (?:esercizio|riquadro)|nell[’'](?:esercizio|appendice)|(?:capitolo|sezione|tabella|figura|esercizio|esempio|pagina|appendice|lab|unità|lezione|modulo) \\d+"
    + '|(?:nel|del|al|il|dal|questo) lab(?:oratorio)?|section|table|chapter'
    // 09/12 (giudici v3; ⭐ universalità: struttura di un libro qualsiasi): «il testo cita…», «indicato nell'introduzione», «obiettivi della sezione»
    + "|(?:il|lo|questo) (?:testo|brano|libro|manuale|autore) (?:cita|menziona|descrive|indica|riporta|afferma|dice|elenca|presenta)|(?:cita|menziona|riporta|elenca) (?:il|lo|questo) (?:testo|brano|libro|manuale|autore)\\b|(?:indicat|descritt|riportat|menzionat|citat)[oaie] nell[’']introduzione"
    + '|obiettiv[oi] (?:di apprendimento|della sezione|del capitolo|didattic[oi])|learning objectives'
    // 09/12 notte (giudici v5): «Quale esempio viene fornito…», «…sono citate come esempio…», «…secondo le convenzioni descritte?» rimandano al testo;
    // «la terapia indicata», «l'energia fornita dal glucosio» sono contenuto e restano
    + "|esempi[oi]\\b[^?]{0,30}\\b(?:viene|vengono|è|sono) (?:fornit|citat|propost|riportat|fatt)[oaie]|(?:viene|vengono|è|sono) (?:citat|menzionat)[oaie] (?:come|quale|quali|tra|fra)"
    + "|secondo (?:le|il|la|i|gli|lo|l['’]) ?[a-zà-ù]+ (?:descritt|illustrat|elencat|riportat|presentat)[oaie])\\b", 'i');
  /** 09/12 (giudici v3): una citazione che è una domanda (esercizio, «Grasp Check») o il riquadro degli obiettivi della sezione non afferma un fatto. */
  const NON_FATTO = /\?\s*$|_{3,}|\b(?:learning objectives|by the end of this (?:section|chapter|module)|you will be able to|obiettivi (?:di apprendimento|della sezione|del capitolo)|al termine (?:di questa|di questo|della|del) (?:sezione|capitolo|unità|lezione)|sarai in grado di)\b/i;
  const ESTREMO = /\b(?:sempre|mai|nessun[oa]?|esclusiv\w*|unicamente|soltanto|definitiv\w*|assolut\w*|scompars\w*|eliminazion\w*|total(?:e|mente)|completa(?:mente)?|divieto|obbligo)\b/i;
  /** 09/12 notte (giudici v5: «tutti i distrattori con Solo/Esclusivamente/Solamente»): un distrattore che COMINCIA con una restrizione. «solo» in mezzo
   *  alla frase è spesso un errore plausibile («possono sciogliersi solo se riscaldati»: i giudici la danno buona) e non conta. */
  const RESTRIZIONE = /^\s*(?:sol(?:o|amente|tanto)|esclusivamente|unicamente|only|solely|exclusively)\b/i;
  const NON_DIGITABILE = /[²³¹⁰⁴-⁹⁻⁺·×÷Δδπ→←↔≈≠≤≥√∞°µ±_^]/;
  /** 05/12 (simulazione studente, intervento 5): «corretta più lunga» come nel validatore (`07-validatore.ts`, biasRapporto/biasDifferenza/lungaMax).
   *  Con 5 opzioni la corretta è la più lunga nel 20% dei casi per puro caso: da sola non è un indizio. Lo è se è MARCATA (≥ 1,65 volte e
   *  ≥ 22 caratteri oltre la mediana dei distrattori) o se capita in troppe domande (> 25%: la quota la applica chi raccoglie le domande,
   *  es. il cervello). Prima si scartava anche con 1 carattere in più: 77 dei 123 scarti locali nella simulazione Psichiatria. */
  const LUNGA = { rapporto: 1.65, differenza: 22, quota: 0.25 } as const;
  /** 0 = la corretta (o[0]) non è la più lunga; 1 = è la più lunga ma di poco (conta per la quota); 2 = marcatamente più lunga. */
  function correttaLunga(o: string[]): 0 | 1 | 2 {
    const c = o[0].length, alt = o.slice(1).map(x => x.length), med = alt.slice().sort((a, b) => a - b)[1] || 1;
    if (c <= Math.max(...alt)) return 0;
    return c / Math.max(1, med) >= LUNGA.rapporto && c - med >= LUNGA.differenza ? 2 : 1;
  }
  /** 13/12 (giro g57, giudici Opus: distrattori doppioni o assurdi = primo difetto delle pronte, 16%; ⭐ scarto minimo: «togliere il distrattore doppio
   *  o assurdo» a 0 token). Solo regole di lingua e di forma, nessun lessico di materia:
   *  - estremo nullo o infinito detto a parole («si azzera», «pari a zero», «annulla completamente», «istantaneamente», «drops to zero»…), parente dei
   *    determinanti assoluti («sempre», «mai») che le linee guida sugli item sconsigliano; non se domanda o corretta ne parlano, né nelle domande negative;
   *  - doppione: le stesse frasi coordinate in altro ordine («A cambia, ma B resta» e «B resta, ma A cambia»), anche rispetto alla corretta.
   *  13/12 (laboratorio a 0 token, leva 1c + scale, test/corpus/lab/leva1c.py: 0 buone toccate su 445 giudicate): anche con 4 opzioni, purché ne restino 3,
   *  - doppione di scala: stessa posizione su direzione, multipli o proporzionalità, tolti gli avverbi di grado («Si dimezza linearmente» = «Diventa la metà»);
   *  - formula equivalente: «R = f / 2» = «f = 2R» (stesso rapporto fra i due simboli);
   *  - relazione fuori scala: la corretta e ≥ 2 distrattori confrontano gli stessi due simboli («n1 > n2»), uno confronta altro («n2 = 0»).
   *  Numero del distrattore da togliere, 0 se nessuno; si richiama finché dà 0 (al massimo 2 volte: mai sotto 3 opzioni); mai se la corretta diventerebbe la più lunga. */
  const NULLO = /\b(?:azzer\w*|(?:pari|ugual[ei]|scend\w*) a(?:llo)? zero|esattamente zero|annull\w* (?:complet|total|del tutto|istantan|qualsiasi|ogni)\w*|(?:complet|total)\w* annullamento|istantaneamente|(?<!tende )allinfinito|(?:becomes?|(?:drop|fall)s? to|exactly) zero|instant(?:ly|aneously)|infinitely|vanish\w* completely|completely cancel\w*)\b/;
  /** Scale (⭐ universalità: verbi e quantificatori di italiano e inglese, nessun termine di materia); i multipli prima della direzione. */
  const SCALA: [string, RegExp][] = ([
    ['«/2»', '(?:si )?dimezz\\w*|(?:diventa|si riduce a|scende a|cala a|ridott\\w* a|pari a|e) (?:la |alla )?meta|(?:diminuisce|cala|si riduce) di (?:meta|due volte)|(?:is |gets )?halved|halves|(?:becomes |drops to |falls to )?(?:one )?half'],
    ['«x2»', 'raddopp\\w*|(?:diventa |e )?(?:il )?doppio|(?:aumenta|cresce) di due volte|doubles?d?|twice'],
    ['«/3»', '(?:diventa |si riduce a |e )?un terzo|(?:becomes |drops to )?(?:one|a) third'], ['«x3»', 'triplic\\w*|tripl\\w*'],
    ['«/4»', '(?:diventa |si riduce a |e )?un quarto|(?:becomes |drops to )?(?:one|a) (?:quarter|fourth)'], ['«x4»', 'quadrupl\\w*'],
    ['«dir»', 'direttamente proporzional\\w*|directly proportional'], ['«inv»', 'inversamente proporzional\\w*|inversely proportional'],
    ['«=»', '(?:rimane|resta|si mantiene) (?:invariat\\w*|costante|uguale|lo stesso|la stessa)|invariat\\w*|non (?:cambia|varia)|(?:remains?|stays?) (?:the same|constant|unchanged)|unchanged|does not change|is constant'],
    ['«+»', 'aument\\w*|cresc\\w*|(?:si )?innalz\\w*|sal(?:e|gono)|increas\\w*|rises?|grows?|goes up'],
    ['«-»', 'diminu\\w*|(?:si )?riduc\\w*|cal(?:a|ano)|scend\\w*|decreas\\w*|declines?|drops?|falls?|goes down|reduc\\w*'],
  ] as [string, string][]).map(([t, p]) => [t, RegExp('\\b(?:' + p + ')\\b', 'g')]);
  const GRADO = /\b(?:lievemente|leggermente|di poco|notevolmente|sensibilmente|nettamente|fortemente|molto|poco|linearmente|proporzionalmente|in modo (?:lineare|proporzionale)|costantemente|slightly|significantly|greatly|sharply|considerably|linearly|proportionally|steadily|a little|much|(?:si|it|the|il|lo|la|l)\b)/g;
  function ridotta(x: string): string {
    let s = n2(x).replace(/^[ .;:]+|[ .;:]+$/g, ''), t = 0;
    for (const [k, re] of SCALA) s = s.replace(re, () => { t++; return ' ' + k + ' '; });
    return t ? s.replace(GRADO, ' ').split(/\s+/).filter(Boolean).join(' ') : '';
  }
  const FORMULA = /^\s*([a-z][a-z0-9]?)\s*=\s*(?:(\d+(?:[.,]\d+)?)\s*[*·]?\s*([a-z][a-z0-9]?)|([a-z][a-z0-9]?)\s*\/\s*(\d+(?:[.,]\d+)?))\s*$/i;
  function formula(x: string): string {   // «R = 2f» → «f|r|0.5»: rapporto fra i due simboli in ordine alfabetico
    const m = FORMULA.exec(x); if (!m) return '';
    const a = m[1].toLowerCase(), b = (m[3] || m[4]).toLowerCase(), k = m[3] ? Number(m[2].replace(',', '.')) : 1 / Number(m[5].replace(',', '.'));
    if (a === b || !k) return '';
    const r = (y: number) => String(Math.round(y * 1e6) / 1e6);
    return a < b ? a + '|' + b + '|' + r(k) : b + '|' + a + '|' + r(1 / k);
  }
  const REL = /^\s*([a-z]\w{0,3})\s*(>=|<=|>|<|=|≥|≤|≠)\s*([a-z0-9]\w{0,3})\s*$/i;
  const coppia = (m: RegExpExecArray) => [m[1].toLowerCase(), m[3].toLowerCase()].sort().join('|');
  function daTogliere(d: { t?: string; q?: unknown; o?: unknown }): number {
    const v = d.o as string[], o = d.t === 'mcq' && Array.isArray(v) && v.length >= 4 && v.length <= 5 && v.every(x => typeof x === 'string') ? v.map(n2) : 0;
    if (!o) return 0;
    const ok = (k: number) => k > 0 && (!correttaLunga(v.filter((_, j) => j !== k)) || correttaLunga(v) > 0) ? k : 0, q = n2(String(d.q || '')), z = o.map((x, k) => k && NULLO.test(x) ? k : 0).filter(Boolean);
    if (v.length === 5) {
      if (z.length && z.length < 3 && !/\b(?:non|tranne|eccetto|falsa|errata|sbagliata|not|except|false|incorrect)\b/.test(q) && !NULLO.test(q + ' ' + o[0])) { const k = ok(z[0]); if (k) return k; }
      else { const c = o.map(x => { const y = x.replace(/[.!?]+$/, '').split(/\s*(?:[,;:]|\b(?:e|ed|ma|mentre|pero|and|but|while|whereas)\b)\s*/).filter(Boolean); return y[1] ? y.sort().join('|') : ''; });
        const k = ok(c.findIndex((x, i) => x && c.indexOf(x) < i)); if (k) return k; }
    }
    // 1c: doppioni di scala e di formula (il primo che ripete un'opzione prima di lui), poi relazioni fuori scala
    const r = v.map(ridotta), f = v.map(formula);
    for (let i = 1; i < v.length; i++) for (let j = 0; j < i; j++) if ((r[i] && r[i] === r[j]) || (f[i] && f[i] === f[j])) { const k = ok(i); if (k) return k; break; }
    const rk = REL.exec(v[0]);
    if (rk && !/^\d/.test(rk[1]) && !/^\d/.test(rk[3])) {
      const rel = v.map(x => REL.exec(x)), cp = coppia(rk), stessi = rel.filter((m, i) => i && m && coppia(m) === cp).length;
      if (stessi >= 2) for (let i = 1; i < v.length; i++) { const m = rel[i]; if (m && coppia(m) !== cp) { const k = ok(i); if (k) return k; } }
    }
    return 0;
  }
  /** 13/12 (laboratorio a 0 token, leva D1, test/corpus/lab/levaD.py): convergenza. La corretta è l'opzione «centrale», quella che condivide più parole
   *  piene con le altre: gli studenti la scelgono per forma (giudicate: 43 domande su 117 con un centro unico, contro 23,4 attese a caso). Parole piene
   *  = ≥ 3 lettere, tolte le parole funzione IT/EN, ridotte alle prime 6 lettere (⭐ universalità). Restituisce se c'è un centro unico, se è la corretta,
   *  il margine sulla seconda e il distrattore da togliere perché non lo sia più (0 se nessuno: ne restano ≥ 3 e la corretta non diventa la più lunga).
   *  Si applica a quota sul lotto (`convergenti`), come LUNGA.quota: togliere sempre capovolgerebbe l'indizio («evita il centro»). */
  const FUNZ_C = new Set(('il lo la i gli le un uno una di a da in con su per tra fra e ed o od ma che non si sono del dello della dei degli delle al allo alla ai agli alle '
    + 'nel nello nella nei negli nelle dal dalla dai dalle sul sulla sui sulle come anche piu meno suo sua suoi sue loro questo questa quello quella '
    + 'the a an of to in on at by for with from and or is are be been as that this these those it its their into than').split(' '));
  const piene = (s: string) => new Set((n2(s).match(/[a-z0-9]+/g) || []).filter(w => w.length > 2 && !FUNZ_C.has(w)).map(w => w.slice(0, 6)));
  function centralita(v: string[]): number[] {
    const S = v.map(piene);
    return S.map((A, i) => S.reduce((t, B, j) => { if (j === i) return t; let c = 0; A.forEach(w => { if (B.has(w)) c++; }); return t + c / Math.max(1, A.size + B.size - c); }, 0));
  }
  function centro(v: string[]): number {   // pari entro 1e-9: le somme in virgola mobile dipendono dall'ordine (Python le compensa, JavaScript no)
    const c = centralita(v), m = Math.max(...c); return m > 1e-9 && c.filter(x => m - x < 1e-9).length === 1 ? c.indexOf(m) : -1; }
  function convergenza(o: string[]): { unico: boolean; margine: number; via: number } {
    const k = centro(o); if (k !== 0) return { unico: k > 0, margine: -1, via: 0 };
    const c = centralita(o), margine = c[0] - Math.max(...c.slice(1));
    let via = 0, meglio = Infinity;
    if (o.length >= 4) for (let i = 1; i < o.length; i++) {
      const w = o.filter((_, j) => j !== i);
      if (centro(w) === 0 || (correttaLunga(w) && !correttaLunga(o))) continue;
      const cw = centralita(w), dist = cw[0] - Math.max(...cw.slice(1)); if (dist < meglio) { meglio = dist; via = i; }
    }
    return { unico: true, margine, via };
  }
  /** Le domande del lotto (o[0] = corretta) da riparare per la convergenza, con il distrattore da togliere: le più marcate, solo finché la corretta resta
   *  al centro più spesso di quanto darebbe il caso (Σ 1/opzioni sulle domande con un centro unico). */
  function convergenti(lotto: string[][]): Map<number, number> {
    let attese = 0; const cand: [number, number, number][] = [];
    lotto.forEach((o, i) => { const r = convergenza(o); if (r.unico) attese += 1 / o.length; if (r.margine >= 0) cand.push([r.margine, i, r.via]); });
    cand.sort((a, b) => Math.round(b[0] * 1e9) - Math.round(a[0] * 1e9) || a[1] - b[1]);   // a pari margine (entro 1e-9) conta l'ordine nel lotto
    return new Map(cand.slice(0, Math.max(0, cand.length - Math.round(attese))).filter(x => x[2]).map(x => [x[1], x[2]]));
  }
  /** 09/12 notte: rimandi alla fonte in un testo di spiegazione («Dalla fonte si evince che…», «come indicato nel testo», «secondo la fonte»). */
  const FT = '(?:testo|fonte|brano|libro|manuale|capitolo|paragrafo)(?: \\d[\\d.]*)?', VB = '(?:indicat|riportat|descritt|spiegat|affermat|citat|specificat|dett|precisat|illustrat)[oaie]';
  const INIZIO = '(^|:\\s+|[.!?;]\\s+)', SEGNO = (m: string, a: string) => a + '\u0001';
  const MEZZO = '(?:come (?:si legge|' + VB + ')(?: anche)? (?:nel|nella|dal|dalla|in) |(?:secondo|stando a|in base a) (?:il |la |al |alla |quanto ' + VB + ' (?:nel|nella|dal|dalla) ))' + FT;
  function senzaFonte(t: unknown): unknown {
    if (typeof t !== 'string') return t;
    const x = t
      .replace(RegExp(INIZIO + '(?:come (?:si legge|' + VB + ') (?:nel|nella|dal|dalla|in) ' + FT + '|(?:secondo|stando a|in base a) (?:il|la|al|alla|quanto ' + VB + ' (?:nel|nella|dal|dalla)) ' + FT + '),?\\s*', 'gi'), SEGNO)
      .replace(RegExp(INIZIO + '(?:dal|dalla|nel|nella|il|la) ' + FT + ' (?:si evince|si legge|si capisce|si deduce|emerge|risulta|afferma|dice|spiega|indica|riporta|precisa|sottolinea|chiarisce|specifica)(?: [a-zà-ù]+mente)?(?: che)?,?\\s*', 'gi'), SEGNO)   // 10/12 (giudice Opus v6e): anche «afferma chiaramente che»
      .replace(RegExp(',\\s*' + MEZZO + '\\s*,\\s*', 'gi'), ' ')
      .replace(RegExp(',?\\s*' + MEZZO + '(?=\\s*[,.;:)!?]|$)', 'gi'), '')
      // «non è indicato dalla fonte» è il motivo stesso: con un participio davanti il complemento resta
      .replace(RegExp('(?<!(?:' + VB.slice(3, -7) + '|previst|trattat|menzionat)[oaie])\\s+(?:nel|nella|dal|dalla) ' + FT + '(?=\\s*[.;!?]|$)', 'gi'), '');
    return x === t ? t : x.replace(/\u0001\s*([a-zà-ù])/g, (m, c) => c.toUpperCase()).replace(/\u0001/g, '').replace(/ {2,}/g, ' ');
  }
  /** 09/12 notte (giudici v5: «la citazione non contiene il valore 3.00 × 10^8 m/s»): se la corretta ha un numero (con decimali o di 2+ cifre) che
   *  nessuna citazione riporta, si aggiunge la frase dell'unità che lo contiene (a pari merito quella con più parole della domanda), con file e
   *  pagina dell'intestazione [[…]]. Universale: numeri e struttura della frase; la virgola decimale vale il punto. 0 token. */
  function conNumero(d: { q: string; o: string[]; cit: { t: string; f?: string }[] }, fonte: string): void {
    const num = (t: string) => (t.match(/\d+(?:[.,]\d+)?/g) || []).map(x => x.replace(',', '.')).filter(x => x.includes('.') || x.length >= 2);
    const ns = num(d.o[0]); if (!ns.length || d.cit.some(c => num(c.t).some(x => ns.includes(x)))) return;
    const pq = new Set(n2(d.q + ' ' + d.o[0]).split(/[^a-z0-9à-ù]+/).filter(w => w.length > 3).map(w => w.slice(0, 5)));
    let best: { t: string; f: string; s: number } | null = null, f = '';
    for (const riga of fonte.split(/\n+/)) { const h = /^\s*\[\[([^\]]+)\]\]\s*/.exec(riga); if (h) f = h[1];
      for (const t of riga.slice(h ? h[0].length : 0).split(/(?<=[.!?…])\s+/)) { const x = t.trim(); if (x.length <= 20 || !num(x).includes(ns[0])) continue;
        const sc = n2(x).split(/[^a-z0-9à-ù]+/).filter(w => w.length > 3 && pq.has(w.slice(0, 5))).length; if (!best || sc > best.s) best = { t: x, f, s: sc }; } }
    if (best && !d.cit.some(c => n2(c.t) === n2(best!.t))) d.cit.push(best.f ? { t: best.t, f: best.f } : { t: best.t });
  }
  function controlla(d: any, fontiTesto: string, altre: string[]): string[] {
    const p: string[] = [];
    // 09/12 (collaudo della coda con AI vera): i modelli scrivono numeri come numeri (opzioni «3.84», passi, risposte): diventano testo.
    // Prima un'opzione numerica faceva crollare il lotto (x.replace in accorciaCorretta) o finiva in «servono 5 opzioni»
    // Stesso collaudo (seme 2, 54% scartate per «passi»): Gemini scrive passaggi e «perché» in UNA stringa con gli a capo, gpt-oss come
    // oggetti ({"Cosa chiede": …}, {"o": …}, {"o2": …}). Diventano liste di testi; una forma davvero incompleta resta scartata
    if (d) for (const k of ['o', 'e', 'ew', 'a']) {
      if (typeof d[k] === 'string' && k[0] === 'e') d[k] = [d[k]];
      if (!Array.isArray(d[k])) continue;
      d[k] = d[k].map((x: unknown) => typeof x === 'number' ? String(x) : x && typeof x === 'object' && !Array.isArray(x)
        ? Object.entries(x).map(([c, v]) => /^o\d?$/.test(c) ? String(v) : c + ': ' + v).join('\n') : x);
      if (k[0] === 'e' && d[k].length < 3) d[k] = d[k].flatMap((x: unknown) => typeof x === 'string' ? x.split(/\n+|\s+(?=(?:Il concetto|Passaggio \d+|In sintesi):)/).map(y => y.trim()).filter(Boolean) : [x]);   // 09/12: Gemini 3.5 scrive «Cosa chiede: … Il concetto: … Passaggio 1: …» in una frase
    }
    if (!d || typeof d.q !== 'string' || d.q.trim().length < 15) return ['testo mancante'];
    // 09/12 (giudici v5): un «perché» scritto senza la sua opzione («: la costante è…», gpt-oss) riprende l'opzione al suo posto;
    // un «perché» che è un frammento di chiavi («applicazione0», «t0», Gemini) non è una spiegazione: manca, e va riscritto
    if (Array.isArray(d.ew) && Array.isArray(d.o)) d.ew = d.ew.map((x: unknown, k: number) => typeof x !== 'string' || /^[a-z_]+\d+$/i.test(x.trim()) ? ''
      : /^\s*[:–-]\s/.test(x) && typeof d.o[k + 1] === 'string' ? '«' + d.o[k + 1] + '»' + x.trim() : x);
    // 09/12 (giudici sul collaudo v2): refusi di battitura. «ilinfermiere» → «l'infermiere» se «infermiere» c'è altrove nella domanda;
    // «fuori casa?hanno» (parola rimasta attaccata in fondo) → «fuori casa?»
    if (typeof d.q === 'string' && Array.isArray(d.o)) { const tutto = [d.q, ...d.o, ...(Array.isArray(d.e) ? d.e : []), ...(Array.isArray(d.ew) ? d.ew : [])].join(' ');
      const rip = (t: string) => typeof t !== 'string' ? t : t.replace(/([^\s?!]+[?!])[a-zà-ù]+$/, '$1').replace(/\b(il|lo|la|un)([aeiouàèéìòù][a-zà-ù]{3,})\b/gi, (m, a, r) =>
        RegExp("(?:^|[\\s'’])" + r + '\\b', 'i').test(tutto) ? (a.toLowerCase() === 'un' ? a + ' ' : (a[0] === 'I' || a[0] === 'L' ? 'L' : 'l') + "'") + r : m);
      d.q = rip(d.q); d.o = d.o.map(rip);
      // intestazioni interne copiate nel testo («[[file, p. 3]]», numeri di frase «⟨12⟩», identificativi «cx-6aef489a» anche tra parentesi): per lo studente
      // sono rumore. In domanda e opzioni anche «(file, p. 12)»; nelle spiegazioni il rimando alla pagina resta (lo chiede la regola del «Il concetto»)
      const interne = (t: string) => typeof t !== 'string' ? t : t.replace(/\s*\[\[[^\]]*\]\]/g, '').replace(/\s*⟨\d+⟩/g, '')
        .replace(/\s*\([^()]*\b[a-z]{2}-[0-9a-f]{8}\b[^()]*\)/g, '').replace(/\s*\b[a-z]{2}-[0-9a-f]{8}\b/g, '')
        // 09/12 (giudici v3): il numero di frase ⟨n⟩ ripreso a parole, «(fonte 10)», «(frasi 36, 37)», «citata nella fonte 28»: è il nostro formato, non del libro
        .replace(/\s*\((?:font[ei]|fras[ei])\s*\d+(?:\s*(?:,|e|-|–)\s*\d+)*\)/gi, '')
        // 09/12 (giudici v5): «(frase)», «(frase e)», «(cit. 11)», «(fonte)» e «()» rimasti dal numero di frase tolto: per lo studente non rimandano a nulla
        .replace(/\s*\((?:(?:cit(?:azione|\.)?|fras[ei]|font[ei])\s*(?:e|n\.)?\s*\d*(?:\s*(?:,|e|-|–)\s*\d+)*)?\s*\)/gi, '').replace(/\s+(?:nella|dalla|alla|della|in)\s+(?:fonte|frase)\s+\d+(?:\s*(?:,|e|-|–)\s*\d+)*\b/gi, '');
      const intest = (t: string) => typeof t !== 'string' ? t : interne(t).replace(/\s*\((?:[^()]*,\s*)?pp?\.\s*\d+(?:\s*[-–]\s*\d+)?\)/g, '');
      d.q = intest(d.q); d.o = d.o.map(intest);
      for (const k of ['e', 'ew']) if (Array.isArray(d[k])) d[k] = d[k].map(interne); }
    // 09/12 (richiesta dell'utente): domande come dati di fatto, senza «nel testo», «secondo la fonte», «nel capitolo 3» (tolti qui, 0 token)
    const T = '(?:testo|fonte|brano|capitolo|paragrafo)(?: \\d[\\d.]*)?';
    // 09/12 notte (giudici v5): anche «secondo l'introduzione,»
    d.q = d.q.replace(/^(?:secondo|stando a|in base a)(?: al?l['’]\s?| a?l['’]\s?| la | alla | il | al )(?:introduzione|premessa|conclusion[ei]|sommario|riassunto),?\s*/i, '')
      .replace(RegExp('^(?:secondo|stando a|in base a)(?: il| la| al| alla) ' + T + ',?\\s*', 'i'), '').replace(RegExp(',? (?:secondo|stando a|in base a)(?: il| la| al| alla) ' + T, 'gi'), '')
      .replace(RegExp('(?<!\\b(?:viene|vengono|è|sono|sia|siano|era|erano|stat[oaie])) (?:citat|riportat|descritt|menzionat|indicat)[oaie] (?:nel|nella|dal|dalla) ' + T + '\\b', 'gi'), '').replace(RegExp(' (?:nel|nella|dal|dalla) ' + T + '\\b', 'gi'), '').replace(/^./, (c: string) => c.toUpperCase());
    // 09/12 notte (giudici v5: 9 pronte con «come indicato nella fonte», «Dalla fonte si evince», «il testo» nella correzione): nei passaggi e nei
    // «perché» il rimando alla fonte si toglie (0 token) e la frase resta corretta; il rimando alla pagina «(p. 12)» resta. Solo parole della lingua
    for (const k of ['e', 'ew']) if (Array.isArray(d[k])) d[k] = d[k].map(senzaFonte);
    // 09/12 (giudici sul collaudo v2; ⭐ universalità): rimandi alla struttura di un libro qualsiasi (sezione, tabella, figura, esercizio, appendice,
    // pagina, laboratorio, «capitolo 3», «esempio 2»…); «esame di laboratorio», «cella della tabella» sono contenuto e restano
    if (RIMANDO.test(d.q)) p.push('riferimento al testo: scrivi i fatti, senza citare testo, fonte, capitolo, sezione, tabella o laboratorio');
    { const en = inglesi([d.q].concat(Array.isArray(d.o) ? d.o : [], d.t === 'fill' && Array.isArray(d.a) ? d.a : []).join('\n'), fontiTesto).concat(nonTradotte(Array.isArray(d.o) ? d.o : [], fontiTesto)); if (en.length) p.push('parole inglesi («' + en.slice(0, 3).join('», «') + '»): traduci i termini in italiano, solo la citazione resta in lingua originale'); }
    // v0.44 correzioni locali (zero token) prima di giudicare: corretta accorciata, risposte rese digitabili,
    // citazioni sostituite con la frase vera della fonte più simile
    Locale.accorciaCorretta(d);
    if (d.t === 'fill' && Array.isArray(d.a)) d.a = Locale.digitabili(d.a.map(String));
    if (Array.isArray(d.cit)) d.cit = d.cit.map((c: any) => { if (!c || typeof c.t !== 'string') return c; if (n2(fontiTesto).includes(n2(c.t))) return c; const v = Locale.citazioneVera(c.t, fontiTesto); return v ? { ...c, t: v } : c; });
    // 09/12 (giudici sul collaudo v2, «Lab 1»): una riga d'esercizio da compilare («X ~ Exp(_____)», «3rd quartile = ____») non sostiene nessuna risposta
    // una citazione che non afferma un fatto accanto a una che lo afferma si toglie; se restano solo quelle, la domanda torna indietro
    if (Array.isArray(d.cit) && d.cit.some((c: { t?: unknown } | null) => typeof c?.t === 'string' && !NON_FATTO.test(c.t)))
      d.cit = d.cit.filter((c: { t?: unknown } | null) => typeof c?.t !== 'string' || !NON_FATTO.test(c.t));
    else if (Array.isArray(d.cit) && d.cit.length && d.cit.every((c: { t?: unknown } | null) => typeof c?.t === 'string' && NON_FATTO.test(c.t)))
      p.push(d.cit.some((c: { t: string }) => /_{3,}/.test(c.t)) ? 'citazione con spazi da compilare (esercizio): cita una frase della fonte che contiene la risposta'
        : 'citazione che non afferma un fatto (domanda d\'esercizio od obiettivi della sezione): cita la frase della fonte che spiega la risposta');
    if (!LV.includes(d.lv)) d.lv = d.t === 'fill' ? 'Completamento' : 'Applicativo';
    if (!Array.isArray(d.e) || d.e.filter((x: any) => typeof x === 'string' && x.trim()).length < 3) p.push('correzione passo-passo troppo corta');
    if (d.t === 'mcq') {
      if (!Array.isArray(d.o) || d.o.length !== 5 || d.o.some((x: any) => typeof x !== 'string' || !x.trim())) p.push('servono 5 opzioni');
      else {
        if (new Set(d.o.map((x: string) => n2(x))).size < 5) p.push('opzioni uguali');
        if (correttaLunga(d.o) === 2) p.push('la corretta è la più lunga (marcatamente): accorciala o allunga i distrattori');
        if (d.o.slice(1).some((x: string) => n2(x).includes(n2(d.o[0])) && n2(d.o[0]).length > 3)) p.push('la corretta è contenuta in un distrattore');
        else if (equivalenti(d.o)) p.push('opzioni equivalenti: due opzioni dicono la stessa cosa (stesso valore o stessa formula con i termini in altro ordine)');
        // 09/12 (giudici, 11.4): la corretta con un formato diverso da TUTTI i distrattori («H0: …» contro «H0: …; Ha: …») si riconosce senza studiare
        { const f = (y: string) => [':', ';', '='].map(c => y.split(c).length - 1).join(), v = f(d.o[1]); if (d.o.slice(2).every((y: string) => f(y) === v) && f(d.o[0]) !== v) p.push('la corretta ha un formato diverso da tutti i distrattori (segni «:», «;», «=»): si riconosce senza studiare'); }
        // 09/12 (giudici sul collaudo v2, 27.1): «eliminazione totale», «uso esclusivo», «chiusura definitiva» accanto a una corretta sfumata:
        // la risposta si indovina senza studiare. Da 3 parole estreme nei distrattori in su, se la corretta non ne ha
        // (2 «esclusivamente» in una domanda sulle interviste strutturate sono errori plausibili: i giudici la danno buona)
        { const x = d.o.slice(1).filter((y: string) => ESTREMO.test(y) || RESTRIZIONE.test(y)); if (((d.o.slice(1).join(' ').match(RegExp(ESTREMO.source, 'gi')) || []).length > 2 && !ESTREMO.test(d.o[0])
            || d.o.slice(1).filter((y: string) => RESTRIZIONE.test(y)).length >= 3 && !RESTRIZIONE.test(d.o[0]))) p.push('distrattori estremi («' + x.slice(0, 2).join('», «') + '»): la risposta si indovina senza studiare, usa errori plausibili dello stesso argomento'); }
      }
      // 11/12 notte F (variante L): senza «perché» scritti prima nessuno li controlla, si tolgono (anche se il fornitore li scrive): nascono quando lo studente sbaglia
      if (senzaPerche()) d.ew = [];
      else if (!Array.isArray(d.ew) || d.ew.length !== 4 || d.ew.some((x: any) => typeof x !== 'string' || !x.trim())) p.push('servono 4 «perché è sbagliata»');
      else if (!p.length) { const a = allinea(d.o, d.ew); if (a === null) p.push('«perché è sbagliata» non corrisponde alla sua opzione: ogni spiegazione va accanto al suo distrattore'); else d.ew = a; }
    } else if (d.t === 'fill') {
      if (!Array.isArray(d.a) || !d.a.length) p.push('mancano le risposte accettate');
      else if (d.a.some((x: any) => typeof x !== 'string' || NON_DIGITABILE.test(x))) p.push('risposta non digitabile da tastiera');
      if (!/……|\.\.\.|___/.test(d.q)) p.push('manca lo spazio «……» da completare');
      if (!d.show) d.show = d.a && d.a[0];
      if (!Array.isArray(d.ew) || !d.ew.length) d.ew = ['Controlla unità, segno e ortografia della risposta.'];
    } else p.push('tipo sconosciuto');
    // citazioni: devono esserci davvero nella fonte (confronto senza spazi/maiuscole/virgolette)
    const ft = n2(fontiTesto);
    d.cit = (Array.isArray(d.cit) ? d.cit : []).filter((c: any) => c && typeof c.t === 'string' && c.t.length > 20 && ft.includes(n2(c.t)));
    if (!d.cit.length) p.push('citazione non trovata parola per parola nelle fonti');
    else if (d.t === 'mcq' && Array.isArray(d.o) && typeof d.o[0] === 'string') conNumero(d, fontiTesto);
    if (altre.some(q => n2(q) === n2(d.q) || simile(q, d.q) >= .6)) p.push('quasi uguale a un\'altra domanda');
    return p;
  }
  /** 11/12 notte F (variante L, docs/architettura/quiz-variante-L.md): il «perché» dei distrattori delle multiple non si scrive né si revisiona in anticipo:
   *  lo chiede lo studente quando sbaglia («Perché ho sbagliato», blocco 3). 12/12 (passo 3, giudici ciechi: BCF 73% contro A 58%, token −38%): acceso per
   *  difetto; imc-quiz-perche = 'sempre' rimette il percorso di prima (braccio A del collaudo). La variante 'L' lo accende comunque. */
  function senzaPerche(): boolean { try { return localStorage.getItem('imc-quiz-perche') !== 'sempre' || localStorage.getItem('imc-quiz-variante') === 'L'; } catch { return true; } }
  return { controlla, correttaLunga, daTogliere, convergenza, convergenti, LUNGA, NON_DIGITABILE, senzaPerche };
})();
