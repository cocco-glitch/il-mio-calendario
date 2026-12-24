// =====================================================================
// 07-locale.ts — v0.44 ALGORITMI LOCALI (zero token): tutto ciò che si può fare senza AI si fa qui.
// Ogni assistente prova prima questi; chiama l'AI solo per ciò che resta (e le manda meno testo).
//  A. ASSISTENTE: riconoscitore di intenzioni in italiano (aprire, cercare, quiz, carte, appunti, studia ora,
//     lezione audio, pacchetti, quiz creati, guida d'uso), più frasi divise in pezzi («… e …», «poi»).
//  B. TESTI: pulizia delle fonti (intestazioni/piè di pagina ripetuti, numeri di pagina, righe spezzate),
//     radici delle parole e sinonimi di studio per cercare meglio le pagine, frasi chiave per densità.
//  C. QUIZ: correzioni automatiche senza rigenerare (corretta troppo lunga → si accorcia; citazione non
//     verbatim → si sostituisce con la frase vera più simile della fonte; risposte con simboli → digitabili).
//  D. AUDIO: pulizia del parlato (intercalari, parole ripetute, maiuscole), segmenti dubbi decisi in locale
//     (solo quelli vanno all'AI), parole quasi uguali a termini noti (distanza di modifica).
//  E. FLASHCARD: dal 12/12 in CantiereQuiz.carte (quiz-cantiere.js), con le definizioni del cantiere in italiano e in inglese.
//  F. SPIEGAZIONE BREVE: dalla correzione passo-passo già scritta (Il concetto + In sintesi), senza AI.
//  G. RIASSUNTO: concetti chiave dell'appunto che mancano nel riassunto (prima del controllo AI).
// =====================================================================

const Locale = (() => {
  const n2 = (s: string) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\s+/g, ' ').trim();
  const STOP = new Set('il lo la i gli le un una uno di da in con su per tra fra del dello della dei degli delle al allo alla ai agli alle dal dallo dalla dai dagli dalle nel nello nella nei negli nelle sul sullo sulla sui sugli sulle e ed o od ma che chi cui non si come piu anche se sono e era essere ha hanno ho questo questa questi queste quello quella quelli quelle mi ti ci vi ne me te lui lei noi voi loro mio mia tuo tua suo sua cosa quale quali quando dove perche molto poco tutto tutti ogni fare fa fanno puo possono deve devono viene vengono stato stata'.split(' '));
  /** Radice semplice italiana (per confrontare «leve», «leva», «leveraggio» → «lev»). */
  const radice = (w: string) => { w = n2(w).replace(/[^a-z0-9]/g, ''); return w.length > 6 ? w.slice(0, w.length - 2) : w.length > 4 ? w.slice(0, w.length - 1) : w; };
  const SINONIMI: Record<string, string[]> = {
    leva: ['fulcro', 'braccio', 'momento'], momento: ['torcente', 'coppia', 'braccio'], forza: ['newton', 'dinamica'], energia: ['lavoro', 'potenza', 'joule'],
    entalpia: ['calore', 'termochimica', 'hess'], entropia: ['disordine', 'spontaneita'], equilibrio: ['costante', 'chatelier'], acido: ['base', 'ph', 'protone'],
    ossidoriduzione: ['redox', 'ossidazione', 'riduzione', 'elettroni'], soluzione: ['concentrazione', 'molarita', 'soluto', 'solvente'], gas: ['pressione', 'volume', 'temperatura'],
    cellula: ['membrana', 'organelli', 'citoplasma'], mitosi: ['ciclo', 'cromosomi', 'divisione'], meiosi: ['gameti', 'crossing', 'aploide'], dna: ['replicazione', 'nucleotidi', 'elica'],
    trascrizione: ['rna', 'polimerasi', 'promotore'], traduzione: ['ribosoma', 'codone', 'trna'], enzima: ['substrato', 'catalisi', 'attivazione'], fluido: ['pressione', 'densita', 'bernoulli'],
    onda: ['frequenza', 'lunghezza', 'suono'], cinematica: ['velocita', 'accelerazione', 'moto'], termodinamica: ['calore', 'lavoro', 'entropia'], elettricita: ['carica', 'corrente', 'potenziale'],
  };
  function espandi(parole: string[]): string[] {
    const o = new Set(parole.map(n2));
    for (const w of parole) { const r = radice(w); for (const k in SINONIMI) if (radice(k) === r) SINONIMI[k].forEach(x => o.add(x)); }
    return Array.from(o);
  }
  // ---------- B. testi ----------
  /** Toglie da un testo diviso in pagine le righe che si ripetono (intestazioni, piè di pagina, diciture). */
  function pulisciPagine(pagine: string[]): string[] {
    const conta = new Map<string, number>();
    const righe = pagine.map(p => p.split('\n').map(r => r.trim()).filter(Boolean));
    for (const rr of righe) new Set(rr.map(r => n2(r).replace(/\d+/g, '#'))).forEach(k => conta.set(k, (conta.get(k) || 0) + 1));
    const soglia = Math.max(3, pagine.length * .3);
    return righe.map(rr => rr.filter(r => { const k = n2(r).replace(/\d+/g, '#'); return !(conta.get(k)! >= soglia && r.length < 120) && !/^(pag(ina)?\.?\s*)?\d{1,4}$/i.test(r) && !/volume concesso in uso/i.test(r); })
      .join('\n').replace(/(\w)-\n(\w)/g, '$1$2').replace(/([^.:;!?\n])\n(?=[a-zà-ù])/g, '$1 '));
  }
  /** Le frasi più dense di parole chiave (per mandare all'AI solo il necessario). */
  function frasiChiave(testo: string, chiavi: string[], maxCar: number): string {
    const rad = new Set(espandi(chiavi).map(radice));
    const frasi = testo.split(/(?<=[.!?])\s+|\n+/).map((t, i) => ({ t: t.trim(), i, s: t.split(/\s+/).reduce((a, w) => a + (rad.has(radice(w)) ? 1 : 0), 0) })).filter(x => x.t.length > 20);
    const scelte: typeof frasi = []; let tot = 0;
    for (const f of frasi.slice().sort((a, b) => b.s - a.s)) { if (!f.s || tot + f.t.length > maxCar) continue; scelte.push(f); tot += f.t.length; }
    return scelte.sort((a, b) => a.i - b.i).map(x => x.t).join(' ');
  }
  /** Passaggi da citare (22/12 notte): solo frasi intere, cioè maiuscola, punto e un verbo coniugato riconoscibile dalla forma (IT ed EN). Fuori gli
   *  obiettivi di apprendimento: chi comincia con l'infinito, e l'elenco dopo «alla fine saprai», «in grado di», «be able to». */
  function citabili(testo: string, chiavi: string[], maxCar: number): string {
    const VERBO = /(?<!\p{L})(?:è|sono|era|erano|ha|hanno|può|possono|deve|devono|fa|fanno|dà|si \p{L}+[aeo]|non \p{L}+[aeo]|che \p{L}+[ao]|\p{L}{2,}(?:ono|ano|isce|ava|avano)|is|are|was|were|has|have|can|may|must|will|does|do|means|\p{L}{3,}ed)(?!\p{L})/iu;
    let elenco = false; const out: string[] = [];
    for (const r of testo.replace(/(\p{Ll})-[ \t]*\n\s*(?=\p{Ll})/gu, '$1').split(/(?<=[.!?])\s+|\n+(?=\s*(?:[•▪*–-]|\p{Lu}))/u)) {
      const f = r.replace(/\s+/g, ' ').trim();
      if (/(?:saprai|sarai in grado|in grado di|obiettivi|you will learn|be able to|objectives)[^.]*$/i.test(f)) { elenco = true; continue; }
      const inf = /^\p{Lu}\p{L}*(?:are|ere|ire|rsi)\s/u.test(f); if (inf) continue;
      if (elenco && /^(?:\p{L}+) (?:how|why|what|when|the|a|an|between)\s/iu.test(f) && !/^(?:what|when|why|how|if|is|in|as|for|of|and|but|to|on|at|by|with)\s/i.test(f)) continue;
      elenco = false; if (/^[«"“(]?\p{Lu}/u.test(f) && /[.!?]$/.test(f) && VERBO.test(f)) out.push(f);
    }
    return frasiChiave(out.join('\n'), chiavi, maxCar);
  }
  // ---------- C. quiz ----------
  /** L4-a (20/12): «la giusta è la più lunga», UNA regola per motore, validatore, editor e lezione (prima 4 copie con 3 soglie).
   *  05/12 (simulazione studente, intervento 5): con k opzioni la giusta è la più lunga per caso in 1/k dei casi, quindi da sola non è un
   *  indizio. Lo è se è MARCATA (≥ 1,65 volte e ≥ 22 caratteri oltre il secondo distrattore più corto) o se capita in troppe domande: quota
   *  = caso + 5 punti (25% con 5 opzioni, 30% con 4), applicata da chi raccoglie le domande. Regola di forma, nessun lessico (⭐ universalità). */
  const LUNGA = { rapporto: 1.65, differenza: 22, quota: 0.25 } as const;
  const quotaLunga = (k: number) => 1 / Math.max(2, k) + (LUNGA.quota - 0.2);
  /** 0 = la giusta (o[g]) non è la più lunga (pari merito compreso); 1 = è la più lunga di poco (conta per la quota); 2 = marcatamente. */
  function correttaLunga(o: string[], g = 0): 0 | 1 | 2 {
    const c = String(o[g] ?? '').length, alt = o.filter((_, j) => j !== g).map(x => String(x ?? '').length), med = alt.slice().sort((a, b) => a - b)[1] || 1;
    if (!alt.length || c <= Math.max(...alt)) return 0;
    return c / Math.max(1, med) >= LUNGA.rapporto && c - med >= LUNGA.differenza ? 2 : 1;
  }
  /** La frase del prompt, la stessa per il motore (07-cervelloquiz.ts) e per le domande della lezione. */
  const REGOLA_LUNGA = 'La corretta NON deve essere la più lunga né la più dettagliata: scrivila breve e simile ai distrattori; allunga i distrattori se serve.';
  /** La corretta (o[0]) è più lunga dei distrattori: prova ad accorciarla togliendo parentesi e incisi finali (motore: 5 opzioni, com'era).
   *  `sicura` (L4-a, lezione, da 3 a 5 opzioni): misura del 20/12 sulla banca (2.604 domande, 10.416 varianti da 4 opzioni) → togliere l'ultima
   *  parte dopo la virgola tronca elenchi e coppie («Acetil-CoA, CO2 e NADH» → «Acetil-CoA») e la parentesi rompe le formule
   *  («n_A / (n_A + n_B)» → «n_A /»). Qui solo glosse tra parentesi con lettere e senza simboli, e incisi esplicativi (IT/EN); mai su una formula. */
  function accorciaCorretta(d: any, sicura = false): boolean {
    if (!d || d.t !== 'mcq' || !Array.isArray(d.o) || (sicura ? d.o.length < 3 || d.o.length > 5 : d.o.length !== 5) || d.o.some((x: unknown) => typeof x !== 'string')) return false;   // 09/12: opzioni non testuali → ci pensa `controlla`
    const max = Math.max(...d.o.slice(1).map((x: string) => x.length)); if (d.o[0].length <= max) return false;
    if (sicura && /[=^_+×·÷/→←↔≤≥≠≈√∑∫]/.test(d.o[0])) return false;
    const prove = sicura ? [(x: string) => x.replace(/\s+\((?=[^()]*\p{L})[^()\d=+\-−×·/^_]*\)/gu, ''), (x: string) => x.replace(/[,;:]\s*(cioè|ovvero|ossia|quindi|perché|poiché|in quanto|dato che|i\.e\.|that is|because|since|which means)(?=\s|$).*$/i, '')]
      : [(x: string) => x.replace(/\s*\([^)]*\)/g, ''), (x: string) => x.replace(/[,;:]\s*(cioè|ovvero|ossia|quindi|perché|poiché|in quanto|dato che)\b.*$/i, ''), (x: string) => x.replace(/[,;]\s[^,;]*$/, '')];
    let c = d.o[0];
    for (const p of prove) { c = p(c).trim(); if (c.length <= max && c.length > 2) { d.o[0] = c; return true; } }
    return false;
  }
  /** L4-a, domande della lezione ({opts, giusta} con la giusta in qualsiasi posizione), ⭐ scarto minimo: prima la riparazione locale a 0 token
   *  (accorciaCorretta, la giusta cambia anche tra le opzioni), poi il giudizio. `da` = indici ancora da riparare (marcate, o di poco oltre la
   *  quota della lezione intera, come nel motore: la prima di poco passa sempre); `prima` = lunghe di poco e domande a scelta già contate. */
  function lungheDaRiparare(ds: { opts?: string[]; giusta: string }[], prima = { lunghe: 0, tot: 0 }): { da: number[]; riparate: number; lunghe: number; tot: number } {
    let { lunghe, tot } = prima, riparate = 0; const da: number[] = [];
    ds.forEach((d, i) => {
      const o = d.opts, g = o ? o.indexOf(d.giusta) : -1; if (!o || g < 0) return;
      tot++;
      const segnala = (lv: number) => lv === 2 || lv === 1 && lunghe > 0 && lunghe + 1 > quotaLunga(o.length) * tot;
      if (segnala(correttaLunga(o, g))) { const x = { t: 'mcq', o: [d.giusta, ...o.filter((_, j) => j !== g)] }; if (accorciaCorretta(x, true)) { o[g] = d.giusta = x.o[0]; riparate++; } }
      const lv = correttaLunga(o, g);
      if (segnala(lv)) da.push(i); else if (lv === 1) lunghe++;
    });
    return { da, riparate, lunghe, tot };
  }
  type DomOpz = { q: string; opts?: string[]; giusta: string; nonConta?: boolean };
  /** Domande a scelta già fatte che contano per la quota: { lunghe di poco, totale }. */
  function contaLunghe(ds: DomOpz[]) {
    let lunghe = 0, tot = 0;
    for (const d of ds) if (d.opts && !d.nonConta && d.opts.includes(d.giusta)) { tot++; if (correttaLunga(d.opts, d.opts.indexOf(d.giusta)) === 1) lunghe++; }
    return { lunghe, tot };
  }
  /** Prompt dell'unica chiamata `quick` per le domande che restano da riparare: riscrive le sole opzioni. */
  const promptOpzioni = (concetto: string, ds: DomOpz[]) => 'Queste domande a scelta multipla sul concetto «' + concetto + '» hanno la risposta giusta più lunga delle altre: si indovina dalla lunghezza. '
    + 'Riscrivi SOLO le opzioni, in italiano: la giusta resta vera e con lo stesso significato, le sbagliate restano plausibili. ' + REGOLA_LUNGA
    + ' Stesso numero di opzioni, nessun doppione, stesso ordine delle domande.\nSolo JSON: {"domande":[{"opts":["…"],"giusta":"testo identico dell\'opzione giusta"}]}\n\n'
    + JSON.stringify(ds.map(d => ({ q: d.q, opts: d.opts, giusta: d.giusta })));
  /** Risposta della chiamata: le opzioni nuove sostituiscono le vecchie solo se stesse in numero, con la giusta tra loro e, dopo la riparazione
   *  locale, non più la più lunga; altrimenti la domanda resta com'era con `nonConta` (non va in Cattura.salva). true = sostituite. */
  function opzioniNuove(ds: DomOpz[], nuove: unknown[]): boolean[] {
    return ds.map((d, n) => {
      const x = nuove[n] as { opts?: unknown; giusta?: unknown } | null, op = Array.isArray(x?.opts) ? Array.from(new Set(x!.opts.map(y => String(y ?? '').trim()).filter(Boolean))) : [];
      const g = String(x?.giusta ?? '').trim().toLowerCase(), w = { q: d.q, opts: op, giusta: op.find(y => y.toLowerCase() === g) || '' };
      if (w.giusta) lungheDaRiparare([w]);
      const buona = !!w.giusta && op.length === (d.opts || []).length && !correttaLunga(w.opts, w.opts.indexOf(w.giusta));
      if (buona) { d.opts = w.opts; d.giusta = w.giusta; } else d.nonConta = true;
      return buona;
    });
  }
  /** Numeri in lettere (italiano e inglese) → valore, per Locale.fedele: 0–20, decine, cento, mille. Regola sulla lingua, non su una fonte. */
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
      let g = A?.[0] || '?', h = A?.[1] || 1, k = h, c = a ? r.slice(a[0].length) : '', z = 0;
      for (let p; z < 2 && (p = PER.exec(c)); z++) {
        const w = p[1] || p[2] || p[3], B = ogni(w); if (!B && (z || /^\s(?:di|of|d['’])/.test(p[0]))) break;
        g += '/' + (B?.[0] || '?'); k /= B?.[1] || 1; c = c.slice(p[0].length); if (!B) { z++; break; }
      }
      return { n, x: t.slice(m.index!, i + (a ? da + a[0].length : 0)), k, h,
        g: A || z && g !== '?/?' ? g.split('/').map((x, i) => i ? '/' + x : x).sort((x, y) => +(x[0] === '/') - +(y[0] === '/') || (x < y ? -1 : 1)).join('') : a && !z && !r.split(/[^\p{L}µ]+/u, 5).some(di) ? '-' : '',
        due: /^(?:mol|Eq)/.test(g) && DUE.test(t.slice(Math.max(0, m.index! - 60), i).split(CLAUSOLA).pop()! + r.slice(0, 60).split(CLAUSOLA)[0]) };
    });
  };
  const NOME_UNITA = /^[\s-]?([cm]m\s?H(?:g|[2₂]O)|(?:[°º˚◦]\s?|(?:gradi|degrees?)\s)(?:celsius|centigrad[io]|fahrenheit|[CF](?!\p{L}))|%|per\s?cento?(?!\p{L})|(?:unità inter|international u)\p{L}+|[\p{L}µ]+)/iu;
  /** Un «per» dopo l'unità, anche dopo la sostanza («9 g di cloruro di sodio per litro»): «/kg», «al dì», «una volta al giorno», «in un anno»; «min⁻¹»; «daily», «giornalieri», «die». */
  const PER_COSA = /(?:\s*\/\s*|\s(?:(?:una volta|once)\s)?(?:(?:per|al|alla|ogni|an?|pro|each|every|for each|in (?:una?|an?|one|each|ogni))\s|(?:al)?l['’]|in un['’]))([\p{L}µ]+)(?!['’])|[\s·.]?(\p{L}{1,3})\s?(?:⁻¹|\^?[−–-]1)(?!\d)/u.source,
    PERIODO = /\s(?:once\s)?(die|q\.?d(?!\p{L})|daily|giornalier[aeio]|quotidian[aeio]|hourly|orari[ao]?|weekly|settimanal[ei]|monthly|mensil[ei]|yearly|annu(?:al(?:ly)?|[aeio]))(?!\p{L})/u.source,
    PER = RegExp('^(?:\\s(?:di|of|d[\'’])\\s?\\p{L}+(?:\\s\\p{L}+){0,3}?)?(?:' + PER_COSA + '|' + PERIODO + ')', 'iu');
  const CLAUSOLA = /[.,;:](?!\d)|[\n\t|()]|\s(?:ed?|and|or?|con|with)\s/, DUE = /(?<!\p{L})(?:(?:calci|magnesi)(?:o|um)|Ca|Mg)(?!\p{L})|(?:²|\b2)[⁺+⁻]/u;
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
  // ---------- E. lezione: prerequisiti «non dal libro» (L3b, 20/12, decisione dell'utente) ----------
  /** Frase del prompt della spiegazione: simboli nominati a parole e prerequisito spiegato in 1-2 frasi con l'etichetta. */
  const PREREQ = 'Ogni simbolo o sigla, alla prima comparsa, nominalo a parole e di\' cosa indica (es. Δ, «delta»: la variazione). '
    + 'Un termine tecnico si spiega alla prima comparsa: se la definizione è nelle pagine, in mezza frase con la sua pagina; altrimenti (unica eccezione alla regola delle pagine) '
    + 'apri con un solo paragrafo «Ti serve sapere (non dal libro): …» senza pagina: una frase per termine, al massimo 3 termini, quelli senza cui il ragionamento non regge.';
  /** 22/12 notte (giudici: coseno e forza risultante ridefiniti 2-3 volte per lezione): il termine che una frase definisce («il coseno di un angolo è…» →
   *  «coseno»), dalla sua forma: articolo, termine fino alla prima preposizione, verbo che definisce. */
  const definito = (f: string) => (/^\W*(?:(?:il|lo|la|i|gli|le|un|uno|una)\s+|(?:l|un)['’])?((?!(?:si|non|ne|ci|che|ciò|chi|esso|essa|essi|esse|quest[oaie]|quell[oaie]|qui)\s)(?:\p{L}+\s+){0,2}?\p{L}+)(?:\s+(?:d[eai]\p{L}*|in|a|tra|fra|su|per)(?:\s|['’])[^,.;:]{1,40}?)?,?\s+(?:è|sono|indica|misura|significa|vuol dire|si chiama)(?!\p{L})/iu.exec(f) || [])[1] || '';
  const radici = (t: string) => t.split(/\s+/).map(radice).join(' ');
  /** Termini già definiti in altre schermate: le frasi dei «Ti serve sapere» e gli incisi «la componente, cioè…». */
  function definiti(testi: string[]): string[] {
    const out = new Map<string, string>(), metti = (x: string) => { if (x && !out.has(radici(x))) out.set(radici(x), x.toLowerCase()); };
    for (const t of testi) {
      for (const p of t.split(/\n\s*\n/)) if (/^\W*ti serve sapere/i.test(p)) p.replace(/^[^:]*:\s*/, '').split(/(?<=[.!?])\s+/).forEach(f => metti(definito(f)));
      for (const m of t.matchAll(/(?:(?:^|\s)(?:il|lo|la|i|gli|le|un|uno|una|d[eai]l\p{L}*)\s+|\p{L}['’])((?:\p{L}+\s+)?\p{L}+)\s*[,(]\s*(?:cioè|ossia)(?!\p{L})/giu)) metti(m[1]);
    }
    return [...out.values()];
  }
  /** Prima ripara, poi giudica (0 token): i paragrafi «Ti serve sapere» diventano UNO in apertura, con l'etichetta, al più 2 frasi; uno che cita
   *  le pagine viene dal libro e torna un paragrafo normale. Il giudice di fedeltà conta a parte i paragrafi con l'etichetta. */
  function nonDalLibro(testo: string, gia: string[] = []): string {
    testo = Rimandi.unifica(String(testo || ''));   // R1: «[pag. 42]» e «(p. 42)» diventano la linguetta di sempre
    const TSS = /^\s*\**\s*ti serve sapere\s*(?:\(non dal libro\))?\s*\**\s*:\s*\**\s*/i, M = (x: string) => x.charAt(0).toUpperCase() + x.slice(1);
    const par = testo.split(/\n\s*\n/).map(x => x.trim()).filter(Boolean), frasi: string[] = [], resto: string[] = [];
    for (const x of par) {
      if (!TSS.test(x)) { resto.push(x); continue; }
      const corpo = x.replace(TSS, '').trim();
      if (Rimandi.cita(corpo)) resto.push(M(corpo)); else frasi.push(...corpo.split(/(?<=[.!?])\s+(?=\S)/).filter(f => { const d = definito(f); return !d || !gia.some(g => radici(g) === radici(d)); }));
    }
    if (!frasi.length) return par.some(x => TSS.test(x)) ? resto.join('\n\n') : testo;
    return ['Ti serve sapere (non dal libro): ' + frasi.reduce((a: string[], f) => a.length < 2 || a.length < 3 && definito(f) ? [...a, f] : a, []).map((f, i) => i ? M(f) : f).join(' '), ...resto].join('\n\n');
  }
  /** U-212 (08/12): tratto della fonte che la citazione copia, letto parola per parola. Tollera solo i simboli che il PDF ha perso
   *  (formule, pedici: «is f = 1/T or» contro «is  or») e la punteggiatura; restituisce il testo vero della fonte, senza le aggiunte. */
  function trattoFonte(c: string, fonte: string): string | null {
    const P = (x: string) => n2(x).replace(/[^a-z0-9]/g, ''), W = (c.match(/[\p{L}\p{N}]+/gu) || []).map(P).filter(Boolean);
    if (W.length < 6) return null;
    const S: { w: string; a: number; b: number }[] = [];
    for (const m of fonte.matchAll(/[\p{L}\p{N}]+/gu)) { const w = P(m[0]); if (w) S.push({ w, a: m.index!, b: m.index! + m[0].length }); }
    const formula = (w: string) => w.length <= 3 || /\d/.test(w);   // simbolo o numero di una formula che la fonte non ha più
    let best: [number, number, number] | null = null;
    for (let i = 0; i < S.length; i++) {
      if (S[i].w !== W[0] && S[i].w !== W[1]) continue;
      let j = S[i].w === W[0] ? 0 : 1, k = i, n = 0, fine = i, saltiF = 0, buchi = j;
      while (j < W.length && k < S.length) {
        if (W[j] === S[k].w) { n++; fine = k; j++; k++; continue; }
        const avanti = S.slice(k + 1, k + 3).findIndex(x => x.w === W[j]);
        if (avanti >= 0 && saltiF < 3) { saltiF += avanti + 1; k += avanti + 1; continue; }   // parola della fonte saltata (resto di formula)
        if (!formula(W[j])) break; buchi++; j++;
      }
      if (n >= 6 && n >= .8 * W.length && buchi <= .25 * W.length && (!best || n > best[2])) best = [i, fine, n];
    }
    if (!best) return null;
    const t = fonte.slice(S[best[0]].a, S[best[1]].b).replace(/\s+/g, ' ').trim();
    return t.length > 20 ? t : null;
  }
  /** Citazione non verbatim: la sostituisce con il tratto vero della fonte (trattoFonte) o con la frase della fonte più simile (se lo è abbastanza). */
  function citazioneVera(c: string, fonte: string): string | null {
    const t = trattoFonte(c, fonte); if (t) return t;
    const P = new Set(n2(c).split(/\W+/).filter(w => w.length > 3)); if (P.size < 4) return null;
    let best = '', bs = 0;
    for (const f of fonte.split(/(?<=[.!?])\s+|\n+/)) { const F = n2(f).split(/\W+/).filter(w => w.length > 3); if (F.length < 4) continue; let x = 0; for (const w of F) if (P.has(w)) x++; const s = x / Math.max(P.size, F.length); if (s > bs) { bs = s; best = f.trim(); } }
    return bs >= .6 && best.length > 20 ? best : null;
  }
  // esponenti solo dopo un'unità (m² → m2); dopo un numero (10²) cambierebbe il valore: resta e il controllo la scarta
  const SIMBOLI: [RegExp, string][] = [[/([a-zA-Z])²/g, '$12'], [/([a-zA-Z])³/g, '$13'], [/[·×]/g, '*'], [/÷/g, '/'], [/Δ|δ/g, 'delta'], [/π/g, 'pi'], [/[→←↔]/g, ''], [/µ/g, 'micro'], [/°/g, ' gradi'], [/±/g, '+-'], [/√/g, 'radice di ']];
  /** Rende digitabili le risposte dei completamenti (aggiunge la variante senza simboli). */
  function digitabili(a: string[]): string[] { const o = new Set<string>(); for (const x of a) { let y = x; for (const [re, s] of SIMBOLI) y = y.replace(re, s); y = y.replace(/\s+/g, ' ').trim(); if (y) o.add(y); } return Array.from(o); }
  // ---------- D. audio ----------
  const INTERCALARI = /\b(ehm+|eh+|uhm+|mmh+|cioè cioè|diciamo|ok ok|allora allora)\b[,.]?\s*/gi;
  function pulisciParlato(t: string): string {
    return t.replace(INTERCALARI, '').replace(/\b(\w+)(\s+\1\b)+/gi, '$1').replace(/\s+([,.;:!?])/g, '$1').replace(/\s{2,}/g, ' ').trim().replace(/^[a-zà-ù]/, c => c.toUpperCase());
  }
  function distanza(a: string, b: string): number {
    if (Math.abs(a.length - b.length) > 2) return 9;
    const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    return d[a.length][b.length];
  }
  /** Parole quasi uguali a un termine noto (es. «entalpa» ~ «entalpia»): candidati a errore di ascolto. */
  function quasiTermini(t: string, termini: string[]): { parola: string; termine: string }[] {
    const T = termini.filter(x => x.length >= 6).map(x => ({ x, n: n2(x) })), o: { parola: string; termine: string }[] = [];
    for (const w of t.split(/[^\p{L}]+/u)) { const nw = n2(w); if (nw.length < 5 || STOP.has(nw)) continue; for (const k of T) { if (nw === k.n) break; if (distanza(nw, k.n) <= (k.n.length > 8 ? 2 : 1)) { o.push({ parola: w, termine: k.x }); break; } } }
    return o;
  }
  /** Segmento dubbio deciso in locale (confidenza del riconoscitore, compressione, termini quasi uguali). */
  function segmentoDubbio(s: { t: string; lp?: number; cr?: number }, termini: string[]): boolean {
    return (s.lp != null && s.lp < -.6) || (s.cr || 0) > 2.4 || s.t.length < 3 || quasiTermini(s.t, termini).length > 0 || /(\b\w+\b)(?:\s+\1\b){2,}/i.test(s.t);
  }
  // ---------- E. flashcard: dal 12/12 in CantiereQuiz.carte (chunk quiz-cantiere.js, italiano e inglese) ----------
  // ---------- didascalie (struttura del libro, IT/EN) ----------
  /** Didascalia di figura o tabella in testa a una riga (Figura 2.1 …, Fig. 3:, FIGURE 1-2, Tabella 1 –, Table 3.1.): struttura del libro,
   *  in italiano e in inglese. Numero subito dopo e poi punteggiatura, maiuscola o fine riga: i rimandi («Figure 3 shows…») restano fuori.
   *  L5 (16/12): l'unica regola delle pagine con figura, per la lezione e per Wind nel lettore (qui da lettore.js dal 20/12). */
  const DIDA = /^(?:[Ff]ig(?:ura|ure)?|FIG(?:URA|URE)?|[Tt]ab(?:ella|le)?|TAB(?:ELLA|LE)?)\.?\s*(?:[A-Z][.-]?)?\d+(?:[.\-–]\d+)*[a-z]?(?=\s*[.:–—|-]|\s+[A-ZÀ-Ý]|$)/;
  /** 20 (voce 128): i crediti dell'immagine («Image credit: …», «(Credit: …)», «Fonte: …», «Photo: …») non sono la didascalia. */
  const CRED = /\s*[([]?\s*(?:image\s+|photo\s+)?(?:credits?|crediti|fonte|source|foto|photo)\s*:.*$/i;
  /** R2 (didascalie a due colonne, 20/12): un'etichetta attaccata senza spazio a una parola minuscola («Figura 19.18cioè circa…»,
   *  «Figure 7.3whereas…») è la colonna accanto letta nel flusso del PDF: si tiene solo l'etichetta. «Figura 3b Le…» resta intera. */
  const ATT = /^((?:[Ff]ig(?:ura|ure)?|FIG(?:URA|URE)?|[Tt]ab(?:ella|le)?|TAB(?:ELLA|LE)?)\.?\s*(?:[A-Z][.-]?)?\d+(?:[.\-–]\d+)*)\p{Ll}{2}/u;
  const didascalia = (testo: string) => { const r = testo.split('\n').map(r => r.replace(/\s+/g, ' ').trim()).find(r => DIDA.test(r));
    return r && (ATT.exec(r)?.[1] || r.replace(CRED, '').trim() || r); };

  // ---------- F. spiegazione breve ----------
  function spiegazioneBreve(e: string | string[]): string | null {
    const passi = (Array.isArray(e) ? e : [e]).map(String);
    const conc = passi.find(x => /^il concetto:/i.test(x)), sint = passi.find(x => /^in sintesi:/i.test(x));
    if (!conc && !sint) return null;
    return [conc, sint].filter(Boolean).map(x => x!.replace(/^[^:]+:\s*/, '')).join('\n\n');
  }
  // ---------- G. riassunto ----------
  function concettiMancanti(appunto: string, riassunto: string, max = 8): string[] {
    const r = new Set(n2(riassunto).split(/\W+/).map(radice));
    const cand = new Map<string, number>();
    for (const m of appunto.matchAll(/^#+\s*(.+)$|\*\*([^*]{3,40})\*\*|^\s*[-*]?\s*([^:\n]{3,40})\s*::/gm)) { const t = (m[1] || m[2] || m[3] || '').trim(); if (t) cand.set(t, (cand.get(t) || 0) + 3); }
    const freq = new Map<string, number>(); for (const w of n2(appunto).split(/\W+/)) if (w.length > 6 && !STOP.has(w)) freq.set(w, (freq.get(w) || 0) + 1);
    freq.forEach((n, w) => { if (n >= 3) cand.set(w, (cand.get(w) || 0) + n); });
    return Array.from(cand.entries()).filter(([t]) => !n2(t).split(/\W+/).filter(w => w.length > 3).every(w => r.has(radice(w))) ? true : false).sort((a, b) => b[1] - a[1]).map(x => x[0]).slice(0, max);
  }
  // ---------- A. assistente ----------
  const VISTE: [RegExp, string][] = [[/statistic/, 'statistiche'], [/\bpiano\b|programma/, 'piano'], [/\b(carte|flashcard|card)\b/, 'carte'], [/errori/, 'errori'], [/esami|appell/, 'esami'], [/syllabus/, 'syllabus'],
    [/appunt/, 'appunti'], [/calendari|settimana|mese/, 'calendario'], [/\boggi\b|home/, 'oggi'], [/promemoria|cose da fare|to ?do/, 'promemoria'], [/\bnote\b/, 'appunti'], [/impostazion|preferenz/, 'impostazioni'], [/bibliotec|\blibr[io]\b|manual[ei]|\bpdf\b/, 'biblioteca'], [/studio|schede/, 'studio']];
  const MAT: [RegExp, string][] = [[/chimic|mol[ae]|acid|ph\b|redox|entalp|entrop|reazion|legam|atom|orbital|soluzion|gas\b/, 'Chimica'], [/biolog|cellul|dna|rna|protein|mitosi|meiosi|gene|enzim|membran|organell/, 'Biologia'], [/fisic|forz|lev[ae]\b|momento|cinemat|dinamic|energi|onda|fluid|pression|elettr|ottic|termodin/, 'Fisica']];
  const AIUTO: [RegExp, string][] = [
    [/^(come|dove)\b(?=.*\b(quiz|domande))(?=.*\b(cre|fa|genera))/, 'Studio → Crea → Quiz: scegli il libro e le pagine, oppure scrivi o importa le domande. Oppure scrivi qui «crea un quiz su …».'],
    [/^(come|dove)\b(?=.*\b(pacchett|piano))(?=.*\b(caric|aggiorn|import))/, 'Studio → «Aggiorna pacchetti da Drive»: l\'app cerca i pacchetti in tutto il tuo Drive, anche con nomi qualunque.'],
    [/^(come|dove)\b(?=.*\b(flashcard|carte|card))(?=.*\b(cre|fa))/, 'In un appunto scrivi «domanda :: risposta» oppure {{parola}}: diventa una flashcard. Con ✨ l\'app ne propone altre dal testo.'],
    [/^(come|dove)\b(?=.*\b(registr|lezion|audio))/, 'Apri un appunto e tocca 🎙: registra (anche in sottofondo mentre scrivi) o carica un file; la trascrizione si corregge da sola.'],
    [/^(come|dove)\b(?=.*\b(zoom|ingrand))/, 'Nel foglio a mano: pizzica con due dita (puoi anche trascinare mentre zoomi), doppio tocco per 2,5× e di nuovo per il 100%.'],
    [/^(come|dove)\b(?=.*\b(chiave|groq|gemini|claude|anthropic))/, 'Altro → Studio e AI → Spiegazioni AI: incolla la chiave Claude (Anthropic). Le chiavi gratuite Groq e Gemini sono nella riga «Chiavi gratuite».'],
    [/^(come|dove)\b(?=.*\b(dispositiv|esc|scolleg))/, 'Altro → Dati e backup → Google Drive: «Esci» (anche cancellando i dati da qui) e «Dispositivi riconosciuti» per scollegarne altri.'],
  ];
  type AzL = { tipo: string; [k: string]: any };
  /** Una frase (anche con più richieste) → azioni, oppure null se serve l'AI. */
  function capisci(frase: string): AzL[] | null {
    const pezzi = frase.split(/\s*(?:;|\.\s|\be poi\b|\bpoi\b|,\s*e\s+|\s+e\s+(?=(?:crea|fa|apri|vai|mostra|cerca|trova|ricord|aggiung|registr|studia|aggiorna|metti|segna)\w*\b))\s*/i).map(x => x.trim()).filter(Boolean);
    const out: AzL[] = [];
    for (const p of pezzi) { const a = uno(p); if (!a) return null; out.push(...a); }
    return out.length ? out : null;
  }
  function uno(p: string): AzL[] | null {
    const n = n2(p);
    for (const [re, t] of AIUTO) if (re.test(n)) return [{ tipo: 'risposta', testo: t }];
    if (/quiz creati|quiz dell.?app|miei quiz/.test(n)) return [{ tipo: 'quiz_creati' }];
    let m = /(?:crea(?:mi)?|fa(?:mmi)?|genera(?:mi)?|prepara(?:mi)?|voglio|vorrei|nuovo)?\s*(?:un |dei |delle |degli )?(?:quiz|domande|test|esercizi)\s+(?:su|sul|sulla|sullo|sui|sugli|sulle|di|del|della|dei|delle|riguardo|per)\s+(.+)$/.exec(n);
    if (m) {
      const arg = m[1].replace(/\b(per favore|grazie|subito)\b/g, '').trim(); if (arg.length < 3) return null;
      const mat = (MAT.find(([re]) => re.test(arg + ' ' + n)) || [, ''])[1];
      const cosa = /problem|calcol|esercizi/.test(n) ? 'problemi' : /trabocchett|tranell/.test(n) ? 'trabocchetti' : /teori|definizion/.test(n) ? 'teoria' : 'misto';
      return [{ tipo: 'quiz', argomento: arg, materia: mat, cosa }];
    }
    if (/^(?:crea|fammi|genera|ripassa|apri|mostra|fai)?\s*(?:le |delle |mie )?(?:flashcard|carte|card)\b/.test(n)) return [{ tipo: 'carte' }];
    m = /^(?:cerca|trova|ricerca|dov.?e|dove sono)\s+(.+)$/.exec(n); if (m) return [{ tipo: 'cerca', testo: m[1] }];
    // 14/12 mappe: «crea/fammi/disegna una mappa (concettuale) su …», «nuova mappa …», «mappa concettuale di …» (non «mappa del libro», che è la Biblioteca)
    m = /^(?:(?:crea|creami|fammi|fai|disegna|nuova|apri una nuova)\s+(?:una\s+)?(?:nuova\s+)?mappa(?:\s+concettuale)?|mappa\s+concettuale)(?:\s+(?:sulle|sulla|sullo|sugli|sui|sul|su|delle|della|dello|degli|dei|del|di|per)\b|\s*:)?\s*(.*)$/.exec(n);
    if (m && !/^(?:del |dei |della )?libr/.test(m[1])) {
      const o = p.trim(), coda = m[1] && n2(o.slice(-m[1].length)) === m[1] ? o.slice(-m[1].length) : m[1];   // il titolo con le maiuscole della frase («Krebs»)
      return [{ tipo: 'mappa', titolo: (coda || '').replace(/^\p{Ll}/u, c => c.toUpperCase()) }];
    }
    m = /^(?:crea|nuovo|nuova|scrivi|apri)?\s*(?:un |una )?(?:nuovo |nuova )?(?:appunto|nota|pagina di appunti)\s*(a mano)?\s*(?:su|sul|sulla|di|per|:)?\s*(.*)$/.exec(n);
    if (m && /appunto|nota|pagina di appunti/.test(n)) return [{ tipo: 'appunto', titolo: (m[2] || 'Nuovo appunto').replace(/^\w/, c => c.toUpperCase()), modo: m[1] ? 'mano' : undefined }];
    if (/(registra|registrare|dett|trascriv).*(lezion|audio)|lezione audio/.test(n)) return [{ tipo: 'lezione_audio' }];
    if (/studia(re)? ora|cosa (devo )?studi|sessione di studio|inizia(mo)? a studiare/.test(n)) return [{ tipo: 'studia_ora' }];
    if (/aggiorna.*(pacchett|piano|quiz).*drive|carica.*pacchett|pacchetti/.test(n)) return [{ tipo: 'pacchetti' }];
    if (/^(apri|aprimi|vai|portami|mostra(mi)?|fammi vedere|voglio vedere|visualizza)\b/.test(n)) { const v = VISTE.find(([re]) => re.test(n)); if (v) return [{ tipo: 'apri', vista: v[1] }]; }
    // eventi e promemoria: il riconoscitore del calendario (07-rapido), solo se la frase chiede UNA cosa
    if (/\b(e|ed|poi|anche)\s+(ricord|crea|fa|apri|cerca|aggiung|metti|segna|registr)\w*/.test(n)) return null;
    const r = interpreta(p);
    if (r && (r.ora || r.dataEsplicita || r.rrule || r.tipo === 'task')) return [r.tipo === 'task'
      ? { tipo: 'promemoria', titolo: r.titolo, data: r.dataEsplicita || r.ora ? ymd(r.giorno) : undefined, ora: r.ora ? pad2(r.ora[0]) + ':' + pad2(r.ora[1]) : undefined }
      : { tipo: 'evento', titolo: r.titolo, data: ymd(r.giorno), inizio: r.ora ? pad2(r.ora[0]) + ':' + pad2(r.ora[1]) : undefined, fine: r.fine ? pad2(r.fine[0]) + ':' + pad2(r.fine[1]) : undefined, tutto_il_giorno: r.tuttoIlGiorno, _rr: r.rrule }];
    return null;
  }

  // ---------- v0.52 (BP2 §3): diagnostica dell'errore per archetipo disciplinare, a zero token (< 3 ms) ----------
  interface ContestoDiag { scelta: string; corretta: string; domanda?: string; opzioni?: string[]; }
  const taglia = (x: any) => String(x == null ? '' : x).slice(0, 400);
  /** Primo numero di un testo (accetta 1,2·10^3, 1.2e-3, 3×10⁻⁵, 1 200). */
  function numero(t: string): number | null {
    const sup: Record<string, string> = { '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9', '⁻': '-' };
    const x = t.replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+/g, m => '^' + m.split('').map(c => sup[c]).join('')).replace(/(\d)\s(?=\d{3}\b)/g, '$1').replace(/−/g, '-');
    const m = /(-?\d+(?:[.,]\d+)?)\s*(?:(?:[x×·*]\s*10\s*\^?\s*\(?\s*(-?\d+)\)?)|[eE](-?\d+))?/.exec(x);
    if (!m) return null;
    const v = parseFloat(m[1].replace(',', '.')) * Math.pow(10, parseInt(m[2] || m[3] || '0', 10));
    return isFinite(v) ? v : null;
  }
  function diagnosticaStemDimensionale(c: ContestoDiag): string | null {
    const s = numero(c.scelta), g = numero(c.corretta);
    if (s == null || g == null || !s || !g || s === g) return null;
    if (Math.abs(s + g) < 1e-9 * Math.abs(g)) return '➖ Segno invertito: il valore è giusto ma con il segno opposto (controlla il verso o la convenzione).';
    if (Math.abs(g) !== 1 && Math.abs(s * g - 1) < 0.02) return '🔄 Reciproco: hai calcolato 1/x invece di x (controlla la formula inversa).';
    const l = Math.log10(Math.abs(s / g)), k = Math.round(l);
    if (k !== 0 && Math.abs(l - k) < 0.02) return '⚠️ Ordine di grandezza: fattore 10^' + k + ' (controlla conversione unità SI).' + (s * g < 0 ? ' Anche il segno è invertito.' : '');
    return null;
  }
  /** H2SO4 → H₂SO₄ (indici in pedice dopo un elemento o una parentesi). */
  const formula = (t: string) => t.replace(/([A-Z][a-z]?|\))(\d+)/g, (_, a: string, n: string) => a + n.split('').map(d => '₀₁₂₃₄₅₆₇₈₉'[+d]).join(''));
  const COPPIE_OPPOSTE: [string, string][] = [['ossidazion', 'riduzion'], ['ossida', 'riduc'], ['anabol', 'catabol'], ['esocitosi', 'endocitosi'], ['parasimpatic', 'simpatic'], ['antagonist', 'agonist'],
    ['esotermic', 'endotermic'], ['esoergonic', 'endoergonic'], ['meiosi', 'mitosi'], ['efferent', 'afferent'], ['espirazion', 'inspirazion'], ['diastole', 'sistole'], ['ipotonic', 'ipertonic'],
    ['catodo', 'anodo'], ['gluconeogenesi', 'glicolisi'], ['depolarizz', 'iperpolarizz'], ['basic', 'acid'], ['extracellular', 'intracellular'], ['eterozigot', 'omozigot'], ['recessiv', 'dominant'],
    ['matrice mitocondriale', 'citoplasma'], ['citosol', 'mitocondri'], ['nucleo', 'citoplasma'], ['lume', 'stroma'], ['tilacoid', 'stroma'], ['reticolo endoplasmatico liscio', 'reticolo endoplasmatico rugoso'],
    ['eucariot', 'procariot'], ['idrofil', 'idrofob'], ['purin', 'pirimidin'], ['inibizione', 'attivazione']];
  function diagnosticaScienzeCompartimenti(c: ContestoDiag): string | null {
    const s = n2(c.scelta), g = n2(c.corretta);
    for (const [a, b] of COPPIE_OPPOSTE) {
      const re = (w: string) => new RegExp('(^|[^a-z])' + w.replace(/ /g, '\\s+'));
      if ((re(a).test(s) && re(b).test(g) && !re(a).test(g)) || (re(b).test(s) && re(a).test(g) && !re(b).test(g)))
        return '🔀 Inversione rilevata: hai scelto il meccanismo del compartimento opposto.';
    }
    const fs = /\b(?:[A-Z][a-z]?\d*|\(\w+\)\d*){2,}\b/.exec(c.scelta), fg = /\b(?:[A-Z][a-z]?\d*|\(\w+\)\d*){2,}\b/.exec(c.corretta);
    if (fs && fg && fs[0] !== fg[0] && fs[0].replace(/\d/g, '') === fg[0].replace(/\d/g, ''))
      return '🧪 Formula: stessi elementi ma indici diversi (' + formula(fs[0]) + ' invece di ' + formula(fg[0]) + ').';
    return null;
  }
  /** Anno citato: 1848, 2001, «XV sec» (→ metà secolo). */
  function anno(t: string): number | null {
    const m = /\b(1\d{3}|20\d{2}|[IVX]+\s*sec)/i.exec(t); if (!m) return null;
    if (/^\d/.test(m[1])) return parseInt(m[1], 10);
    const r = m[1].replace(/\s*sec.*/i, '').toUpperCase(), v: Record<string, number> = { I: 1, V: 5, X: 10 };
    let n = 0; for (let i = 0; i < r.length; i++) { const a = v[r[i]], b = v[r[i + 1]] || 0; n += a < b ? -a : a; }
    return n ? (n - 1) * 100 + 50 : null;
  }
  function diagnosticaCronologiaCausalita(c: ContestoDiag): string | null {
    const s = anno(c.scelta), g = anno(c.corretta) ?? anno(c.domanda || '');
    if (s == null || g == null || Math.abs(s - g) < 3) return null;
    const d = Math.abs(s - g), circa = d >= 20 ? Math.round(d / 10) * 10 : d;
    return '⏳ Anacronismo: l\'evento scelto è ' + (s > g ? 'successivo' : 'precedente') + ' di circa ' + circa + ' anni al contesto richiesto.';
  }
  const ASSOLUTI = /\b(esclusivamente|sempre|mai|soltanto|unicamente|in ogni caso|in nessun caso|tutti|nessun[oa]?|obbligatoriamente)\b/i;
  const ECCEZIONI = /\b(salvo(?: che)?|tranne|eccetto|ad eccezione|a meno che|purch[ée]|entro \d+ giorni|di regola|in linea di massima|fatt[oa] salv[oa])\b/i;
  function diagnosticaNormativaEccezioni(c: ContestoDiag): string | null {
    const a = ASSOLUTI.exec(c.scelta);
    if (a && !new RegExp('\\b' + a[1] + '\\b', 'i').test(c.corretta)) return '⚖️ Trappola normativa: l\'opzione contiene "' + a[1].toLowerCase() + '", ma la norma prevede eccezioni.';
    const ts = /(\d+)\s*(giorni|mesi|anni)/i.exec(c.scelta), tg = /(\d+)\s*(giorni|mesi|anni)/i.exec(c.corretta);
    if (ts && tg && (ts[1] !== tg[1] || ts[2].toLowerCase() !== tg[2].toLowerCase())) return '📅 Termine sbagliato: ' + ts[0] + ' invece di ' + tg[0] + '.';
    if (ECCEZIONI.test(c.corretta) && !ECCEZIONI.test(c.scelta)) return '⚖️ Trappola normativa: la risposta giusta prevede un\'eccezione o un termine che la tua non considera.';
    return null;
  }
  /** Damerau-Levenshtein (trasposizioni adiacenti), sensibile ad accenti, insensibile alle maiuscole. */
  function damerau(a: string, b: string): number {
    a = a.toLowerCase().trim().slice(0, 120); b = b.toLowerCase().trim().slice(0, 120);
    const d: number[][] = Array.from({ length: a.length + 1 }, (_, i) => { const r = new Array(b.length + 1).fill(0); r[0] = i; return r; });
    for (let j = 0; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
      const c = a[i - 1] === b[j - 1] ? 0 : 1;
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
    }
    return d[a.length][b.length];
  }
  function diagnosticaMorfologiaLevenshtein(c: ContestoDiag): string | null {
    const s = c.scelta.trim(), g = c.corretta.trim(); if (!s || !g || s.length > 80 || g.length > 80) return null;
    const k = damerau(s, g); if (!k) return null;
    if (k <= 2 && Math.max(s.length, g.length) >= 3) return '✍️ Quasi esatto (distanza ' + k + (k === 1 ? ' carattere' : ' caratteri') + '): controlla la desinenza/accento.';
    return null;
  }
  /** Prima riga dove le parentesi/virgolette si sbilanciano (0 = bilanciato). */
  function rigaSbilanciata(t: string): number {
    const pila: [string, number][] = [], ap: Record<string, string> = { ')': '(', ']': '[', '}': '{' }; let riga = 1, str: string | null = null;
    for (let i = 0; i < t.length; i++) {
      const ch = t[i]; if (ch === '\n') { riga++; continue; }
      if (str) { if (ch === '\\') i++; else if (ch === str) str = null; continue; }
      if (ch === '"' || ch === '\'' || ch === '`') { str = ch; continue; }
      if ('([{'.includes(ch)) pila.push([ch, riga]);
      else if (ap[ch]) { const t2 = pila.pop(); if (!t2 || t2[0] !== ap[ch]) return riga; }
    }
    return str ? riga : pila.length ? pila[pila.length - 1][1] : 0;
  }
  function diagnosticaSintassiAST(c: ContestoDiag): string | null {
    const s = c.scelta, g = c.corretta;
    const msg = (r: number) => '🐛 Errore di sintassi o indice off-by-one alla riga ' + r + ' del blocco.';
    const rb = rigaSbilanciata(s); if (rb && !rigaSbilanciata(g)) return msg(rb);
    const ej = (t: string) => { try { JSON.parse(t); return true; } catch (_) { return false; } };
    if (/^\s*[{[]/.test(g) && ej(g) && !ej(s)) return msg(1);
    if (/^\s*(select|insert|update|delete)\b/i.test(g) && !/;\s*$/.test(s) && /;\s*$/.test(g)) return msg(Math.max(1, s.split('\n').length));
    const ls = s.split('\n'), lg = g.split('\n');
    for (let i = 0; i < Math.max(ls.length, lg.length); i++) {
      const a = (ls[i] || '').trim(), b = (lg[i] || '').trim();
      if (a === b) continue;
      const op = (t: string) => t.replace(/<=/g, '<').replace(/>=/g, '>').replace(/\s+/g, '');
      if (op(a) === op(b)) return msg(i + 1);   // < invece di <= (o viceversa): classico off-by-one
      const na = a.match(/-?\d+/g), nb = b.match(/-?\d+/g);
      if ((ls.length > 1 || lg.length > 1) || (na && nb && na.length === nb.length && na.some((x, k) => Math.abs(+x - +nb[k]) === 1))) return msg(i + 1);
      return null;
    }
    return null;
  }
  const PLUGIN: Record<string, (c: ContestoDiag) => string | null> = { diagnosticaStemDimensionale, diagnosticaScienzeCompartimenti, diagnosticaCronologiaCausalita, diagnosticaNormativaEccezioni, diagnosticaMorfologiaLevenshtein, diagnosticaSintassiAST };
  /** Diagnostica locale dell'errore secondo l'archetipo della materia (null = nessuna osservazione utile). */
  function diagnosticaPerArchetipo(archetipo: string, c: ContestoDiag): string | null {
    const def = (ARCHETIPI_DISCIPLINARI as Record<string, DefinizioneArchetipo>)[archetipo];
    const f = def && PLUGIN[def.pluginLocaleId]; if (!f) return null;
    try { return f({ scelta: taglia(c.scelta), corretta: taglia(c.corretta), domanda: taglia(c.domanda), opzioni: c.opzioni }); } catch (_) { return null; }
  }
  /** Valuta una risposta aperta su una rubrica di punti chiave (sovrapposizione delle radici, pesata IDF tipo BM25). */
  function rubrica(testo: string, punti: string[]): { punteggio: number; coperti: string[]; mancanti: string[] } {
    const parole = (t: string) => n2(t).split(/\W+/).filter(w => w.length > 3 && !STOP.has(w)).map(radice);
    const r = new Set(parole(testo)), docs = punti.map(p => new Set(parole(p)));
    const df = new Map<string, number>(); docs.forEach(d => d.forEach(w => df.set(w, (df.get(w) || 0) + 1)));
    const idf = (w: string) => Math.log(1 + (punti.length - (df.get(w) || 0) + 0.5) / ((df.get(w) || 0) + 0.5));
    const coperti: string[] = [], mancanti: string[] = [];
    punti.forEach((p, i) => {
      const ws = Array.from(docs[i]); if (!ws.length) { coperti.push(p); return; }
      const tot = ws.reduce((s, w) => s + idf(w), 0), ok = ws.filter(w => r.has(w)).reduce((s, w) => s + idf(w), 0);
      (tot && ok / tot >= 0.5 ? coperti : mancanti).push(p);
    });
    return { punteggio: punti.length ? coperti.length / punti.length : 0, coperti, mancanti };
  }

  return { fedele, altraUnita, misurati, numeri, NUMERI_PAROLA, inCifre, UNITA, misura, conversione, senzaNumFormula, lettere, glosse, trattoFonte,
    didascalia, radice, espandi, pulisciPagine, frasiChiave, citabili, definiti, LUNGA, quotaLunga, correttaLunga, REGOLA_LUNGA, accorciaCorretta, lungheDaRiparare, contaLunghe, promptOpzioni, opzioniNuove, PREREQ, nonDalLibro, citazioneVera, digitabili, pulisciParlato, quasiTermini, segmentoDubbio, spiegazioneBreve, concettiMancanti, capisci, distanza,
    formula, damerau, diagnosticaPerArchetipo, rubrica};
})();
