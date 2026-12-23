// A3 — programma d'esame o syllabus in qualsiasi forma → unità dell'indice da tenere (0 token).
// Chunk piano-programma.js, caricato da Crea piano (anche senza programma: allunga, M3). Modulo puro: nessun DOM o stato.
const ProgrammaPiano = (() => {
  const VUOTE = new Set(('alla alle allo agli dalla dalle dallo degli della delle dello negli nella nelle nello sugli sulla sulle sullo come con per tra fra una uno del dei nel nei sul sui gli che non più loro sono anche '
    + 'the and for with from into this that their what which about over under onto '
    + 'introduzione cenni generale generali elementi concetti principi nozioni fondamenti parte modulo unita lezione argomenti argomento capitolo capitoli paragrafo '
    + 'programma esame corso syllabus contenuti studio introduction basic basics overview chapter chapters part unit lesson topics topic course content').split(' '));
  const senzaAccenti = (s: string) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  /** Radice grossolana e indipendente dalla lingua: vocali finali (e la «s» del plurale inglese) tolte, al massimo 7 lettere. */
  const radice = (w: string) => { let x = w.replace(/[aeiouy]+$/, ''); if (x.length > 4) x = x.replace(/s$/, ''); return x.slice(0, 7); };
  const radici = (s: string) => new Set(senzaAccenti(s).split(/[^a-z0-9]+/).filter(w => w.length >= 3 && !/^\d+$/.test(w) && !VUOTE.has(w)).map(radice).filter(w => w.length >= 3));
  /** Sezioni del syllabus che non sono argomenti (testi, modalità d'esame, obiettivi…): saltate fino al prossimo titolo di contenuti. */
  const RE_SALTA = /^(testi|libri|bibliografi|materiale didattico|modalit|metodi di valutazione|valutazione|prerequisit|obiettivi|risultati di apprendimento|orario|ricevimento|docente|textbook|reading|reference|assessment|grading|prerequisite|learning outcome|office hour)/;
  const RE_CONTENUTI = /^(programma|contenuti|argomenti|syllabus|indice|content|topics|course outline|outline)/;
  /** 04/12: «Esclusi dal programma: …», «tranne …», «except …»: argomenti da togliere, non da tenere. */
  const RE_ESCLUSI = /^(esclus|non (e|sono|fa|fanno) (oggetto|parte|in programma|richiest)|tranne|eccett|ad eccezione|excluded|excluding|except|not (included|required|covered))/;
  const RE_ETICHETTA = /^(modulo|unit[aà]|lezione|settimana|parte|blocco|module|unit|lesson|week|part|block)\s*[\divx]+\b\s*[:.)\-–—]?\s*/i;
  /** Testo del programma → argomenti e capitoli citati («capitoli 1-3», «cap. 5 e 7», «chapters 2, 4»). */
  function argomentiProgramma(testo: string): { argomenti: string[]; capitoli: number[]; esclusi: string[] } {
    const argomenti: string[] = [], esclusi: string[] = [], capitoli = new Set<number>(); let salta = false;
    const capRe = /\b(?:cap(?:itol[oi])?|chapters?|ch)\.?\s*(\d{1,3}(?:\s*(?:[-–,]|e|and|to|a)\s*\d{1,3})*)/gi;
    for (const r0 of String(testo || '').slice(0, 20000).split(/\r?\n/)) {
      let r = r0.replace(/\s+/g, ' ').trim(); if (!r) continue;
      const t = senzaAccenti(r).replace(/^[#*\-•·\d.)\s]+/, '');
      if (RE_SALTA.test(t) && r.length < 60) { salta = true; continue; }
      if (RE_CONTENUTI.test(t) && r.length < 40) { salta = false; continue; }
      if (salta) continue;
      const via = RE_ESCLUSI.test(t), dove = via ? esclusi : argomenti;
      if (via) r = r.replace(/^[^:]*:\s*/, '');
      if (!via) for (const m of r.matchAll(capRe)) {
        const nums = m[1].split(/\s*(?:,|\be\b|\band\b)\s*/i);
        for (const n of nums) { const q = /(\d+)\s*(?:[-–]|to|a)\s*(\d+)/.exec(n); if (q) { for (let k = +q[1]; k <= Math.min(+q[2], +q[1] + 50); k++) capitoli.add(k); } else if (/^\d+$/.test(n.trim())) capitoli.add(+n.trim()); }
      }
      r = r.replace(capRe, ' ').replace(/\s+/g, ' ').trim().replace(/^[-•*·▪◦–—]\s*/, '').replace(/^\(?\d{1,2}(?:\.\d{1,2})*[.)]?\s+/, '').replace(RE_ETICHETTA, '');
      const pezzi = r.split(/\s*[;,•]\s*|\s+[-–—]\s+|:\s+/).map(x => x.replace(/[.\s]+$/, '').trim()).filter(x => radici(x).size);
      for (const p of pezzi) if (p.length <= 120 && !dove.includes(p)) dove.push(p);
    }
    return { argomenti: argomenti.slice(0, 300), capitoli: Array.from(capitoli).sort((a, b) => a - b), esclusi: esclusi.slice(0, 100) };
  }
  // ---------- 157 fase 2: voci del foglio cercate nel testo delle pagine (0 token) ----------
  const PUNTO = /^(?:[-•*·▪◦–—]|\d{1,2}\.\d{1,2}[.)]?|[a-z][.)])\s+/;
  /** Righe del foglio → voci. Con un elenco puntato sono voci solo le righe dell'elenco (le altre: titoli, istruzioni); senza, ogni riga.
   *  Una riga è voce se i suoi pezzi sono argomenti del programma (niente sezioni da saltare né esclusi). */
  function vociFoglio(testo: string, sez: number[] = []): string[] {
    const tutti = new Set(argomentiProgramma(testo).argomenti), out: string[] = []; let n = 0;
    const righe = String(testo || '').slice(0, 20000).split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim()).filter(Boolean), elenco = righe.some(r => PUNTO.test(r));
    for (const r of righe) {
      // 157 fase 4: con l'elenco una riga fuori elenco (titolo, «1. MEMORIA») apre una sezione del foglio; senza, ogni riga è una sezione
      if (!elenco || !PUNTO.test(r)) n++;
      if (elenco && !PUNTO.test(r)) continue;
      const v = r.replace(PUNTO, '').trim(), a = argomentiProgramma('- ' + v).argomenti;
      if (a.length && a.every(x => tutti.has(x)) && !out.includes(v)) { out.push(v); sez.push(n); }
    }
    return out.slice(0, 300);
  }
  /** Radici di un testo del PDF o del foglio, con la stessa chiave per tutti e due (legature perse, a capo con trattino). */
  /** Sigle (2–6 caratteri con almeno due maiuscole: HPA, IgM, CD8, ADHD) intere e marcate «#»: ridotte alla radice sparirebbero
   *  («hpa» → «hp»). Non nelle righe tutte maiuscole, dove ogni parola corta sembrerebbe una sigla. */
  const sigle = (s: string) => s === s.toUpperCase() ? [] : (s.match(/\b(?=[a-z0-9]*[A-Z][a-z0-9]*[A-Z])[A-Za-z0-9]{2,6}\b/g) || []).map(x => '#' + x.toLowerCase());
  /** M3 (18/12): parole unite da un trattino anche nella forma intera («intra-cellulari» = «intracellulari», «non-verbal» = «nonverbal»). */
  const tok = (s: string) => senzaAccenti(TestoPdf.chiave(s + ' ' + (s.match(/\p{L}{2,}-\p{L}{3,}/gu) || []).join(' ').replace(/-/g, ''))).split(/[^a-z0-9]+/).filter(w => w.length >= 3 && !/^\d+$/.test(w) && !VUOTE.has(w)).map(radice).filter(w => w.length >= 3).concat(sigle(s));
  /** Ogni voce → la pagina dove ne compaiono i termini più rari (almeno il 60% del loro peso idf, contando anche la pagina dopo);
   *  a parità vince la pagina con i termini in un titolo, poi il punteggio BM25 più alto (i titoli «## » contano tre volte).
   *  Prima si cerca nel testo normale; solo se la voce non c'è, anche nelle rubriche (testo sotto un titolo ripetuto 3+ volte nel
   *  libro, come Summary, Key Terms, Riepilogo, fino al titolo dopo). Le pagine fuori dalle unità del piano non sono prove.
   *  Unità = quella del titolo numerato che precede la riga citata (la sezione la dice il libro), se no la più stretta che contiene
   *  la pagina. Citazione = la riga con più termini, parola per parola (con le seguenti se è corta). Le righe d'indice con i
   *  puntini di guida non sono prove. */
  function cercaPagine(voci0: string[], unita: UnitaAI[], pagine: Record<string, string[]>) {
    type Riga = { t: string; w: Set<string>; h: boolean; s: string; a: boolean; p: number };
    type Pag = { f: string; p: number; r: Riga[]; tf: Map<string, number>[]; n: number; dopo?: Pag };
    const P: Pag[] = [], df = new Map<string, number>(), volte = new Map<string, number>(), resto = new Map<string, number>();
    const tit = (r: string) => senzaAccenti(r).replace(/[^a-z]+/g, ' ').trim(), F = Object.keys(pagine);
    for (const f of F) for (const t of pagine[f]) for (const r of t.split('\n')) if (r.startsWith('## ')) { const k = tit(r); if (k) volte.set(k, (volte.get(k) || 0) + 1); }
    for (const f of F) {
      const dentro = unita.filter(u => u.fileId === f && u.pagine); let s = '', a = false, prima: Pag | undefined;
      /** Unità con quel numero di sezione (o la sua sezione madre: 10.1.8 → 10.1). */
      const diNum = (n: string) => dentro.filter(u => u.num && (n === u.num || n.startsWith(u.num + '.'))).sort((x, y) => y.num!.length - x.num!.length)[0];
      // righe del PDF in fila (le righe d'indice con i puntini di guida e il numero di pagina rimandano, non spiegano: fuori)
      const L = pagine[f].flatMap((t, i) => t.split('\n').map(r0 => { const h = r0.startsWith('## '); return { h, x: (h ? r0.slice(3) : r0).trim(), p: i + 1 }; }))
        .filter(z => z.x && !/(?:\s?[.·…_]){4,}\s?\d{1,4}$/.test(z.x));
      const R: Riga[][] = pagine[f].map(() => []);
      L.forEach(z => {
        if (z.h) {
          const m = /^(\d{1,3}(?:\.\d{1,3})+)\.?(?:\s|$)/.exec(z.x), u = m && diNum(m[1]);
          // un titolo numerato apre la sua sezione solo nelle pagine che l'indice le dà (±1); altrove è un richiamo (sommario,
          // schema del capitolo, riassunto) e non cambia nulla
          if (m) { if (u ? u.pagine![0] - 1 <= z.p && z.p <= u.pagine![1] + 1 : !a) { s = m[1]; a = false; } }
          else a = (volte.get(tit(z.x)) || 0) >= 3;
        }
        R[z.p - 1].push({ t: z.x, w: new Set(tok(z.x)), h: z.h, s, a, p: z.p });
        const u = !z.h && s ? diNum(s) : undefined; if (u && u.pagine![1] === z.p - 1) resto.set(u.uid, (resto.get(u.uid) || 0) + z.x.length);   // M3: allunga
      });
      R.forEach((r, i) => {
        const p = i + 1, tf = [new Map<string, number>(), new Map<string, number>()]; let n = 0;
        for (const z of r) for (const k of z.w) { const c = z.h ? 3 : 1; for (const m of z.a ? [tf[1]] : tf) m.set(k, (m.get(k) || 0) + c); n += c; }
        if (dentro.length && !dentro.some(u => u.pagine![0] <= p && p <= u.pagine![1])) { prima = undefined; return; }
        tf[1].forEach((_, k) => df.set(k, (df.get(k) || 0) + 1));
        const x: Pag = { f, p, r, tf, n }; if (prima) prima.dopo = x; P.push(prima = x);
      });
    }
    const N = P.length || 1, lm = P.reduce((a, x) => a + x.n, 0) / N || 1;
    const idf = (k: string) => Math.log(1 + (N - (df.get(k) || 0) + 0.5) / ((df.get(k) || 0) + 0.5));
    /** M3 (18/12): oppure, in una voce coordinata («A e B», «A; B», «A and B»), una parte di una sola parola presente nella pagina
     *  («Anergia e superantigeni»: due argomenti in due righe lontane). «Immunità naturale ed acquisita» resta col controllo intero. */
    const vicini = (T: string[], x: Pag, l: number, G: string[][]) => {
      if (T.length < 2) return true;
      const r = x.r.concat(x.dopo ? x.dopo.r : []).filter(z => l || !z.a);
      return r.some((z, i) => T.filter(k => z.w.has(k) || !!r[i + 1] && r[i + 1].w.has(k)).length >= 2)
        || G.length > 1 && G.some(g => g.length === 1 && r.some(z => z.w.has(g[0])));
    };
    /** Pagine in ordine di copertura, poi titolo, poi BM25; solo quelle con i termini vicini, al massimo 3. */
    const cerca = (T: string[], tot: number, l: number, G: string[][]) => {
      const L: { q: number; h: number; s: number; x: Pag }[] = [];
      for (const x of P) {
        let q = 0, s = 0;
        for (const k of T) {
          const c = x.tf[l].get(k) || 0, d = x.dopo && x.dopo.tf[l].get(k) || 0;
          if (c || d) q += idf(k); if (c) s += idf(k) * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * x.n / lm));
        }
        if (s) L.push({ q: Math.round(q / tot * 100) / 100, h: T.filter(k => x.r.some(z => z.h && z.w.has(k) && (l || !z.a))).length, s, x });
      }
      // vicinanza: in una voce di più termini almeno due stanno nella stessa riga o in due righe di fila (parole sparse non spiegano)
      const out: typeof L = [];
      for (const b of L.sort((a, b) => b.q - a.q || b.h - a.h || b.s - a.s)) { if (b.q < 0.3 || out.length > 2) break; if (vicini(T, b.x, l, G)) out.push(b); }
      return out;
    };
    const righe = (x: Pag, l: number) => x.r.concat(x.dopo ? x.dopo.r : []).filter(z => l || !z.a);
    /** Unità della riga: quella del titolo numerato che la precede, se no la più stretta che contiene la pagina. */
    const unitaDi = (f: string, c: Riga) => {
      const mie = unita.filter(u => u.fileId === f), num = mie.filter(u => u.num && (c.s === u.num || c.s.startsWith(u.num + '.'))).sort((a, z) => z.num!.length - a.num!.length)[0];
      const u = num || mie.filter(z => z.pagine && z.pagine[0] <= c.p && c.p <= z.pagine[1]).sort((a, z) => (a.pagine![1] - a.pagine![0]) - (z.pagine![1] - z.pagine![0]))[0];
      return u ? [u.uid] : [];
    };
    const cand: Pag[][] = [];
    const voci = voci0.map((voce, i): VoceProgramma => {
      const T = Array.from(new Set(tok(voce))), tot = T.reduce((a, k) => a + idf(k), 0);
      const G = voce.split(/\s+(?:e|ed|and|&)\s+|[;,/]/i).map(tok);   // parti coordinate
      const c0 = T.length ? cerca(T, tot, 0, G) : [], c1 = T.length ? cerca(T, tot, 1, G) : [];
      const l = c0[0] && c0[0].q >= 0.6 ? 0 : 1, b = l ? c1[0] && c1[0].q >= 0.6 ? c1[0] : null : c0[0];
      cand[i] = Array.from(new Set(c0.concat(c1).map(z => z.x))).slice(0, 3);
      if (!b) return { voce, unita: [], stato: 'assente' };
      const r = righe(b.x, l), conta = (z: Riga) => T.filter(k => z.w.has(k)).length;
      const c = r.reduce((a, z) => conta(z) > conta(a) || conta(z) === conta(a) && z.p < a.p ? z : a, r[0]);
      let cit = c.t; for (let i = r.indexOf(c) + 1; cit.length < 40 && i < r.length && r[i].p === c.p; i++) cit += ' ' + r[i].t;   // riga corta: con le seguenti
      return { voce, unita: unitaDi(b.x.f, c), pagina: c.p, citazione: cit.slice(0, 240), stato: 'trovata' };
    });
    /** Testo della pagina com'è nel PDF (righe d'indice escluse) e luogo di una frase: la riga dove comincia. */
    const testo = (x: Pag) => x.r.map(z => (z.h ? '## ' : '') + z.t).join('\n');
    const luogo = (x: Pag, frase: string) => { const k = ck(frase).slice(0, 12); return unitaDi(x.f, x.r.find(z => ck(z.t).includes(k) || k.startsWith(ck(z.t).slice(0, 12))) || x.r[0]); };
    return { voci, cand, testo, luogo, resto };
  }
  const ck = (s: string) => TestoPdf.chiave(s).replace(/ /g, '');
  /** M3 (18/12): l'indice dà solo la pagina d'inizio, così un'unità finiva la pagina prima della sezione dopo. Se in quella pagina, prima
   *  del titolo della sezione dopo, c'è ancora testo suo (≥ 120 caratteri, oltre a testatine e numeri), la pagina è anche sua: la
   *  lezione la legge e una citazione lì cade dentro l'unità. Le sezioni si seguono coi titoli numerati di cercaPagine. */
  const allunga = (unita: UnitaAI[], pagine: Record<string, string[]>): UnitaAI[] => {
    const r = cercaPagine([], unita, pagine).resto;
    return unita.map(u => (r.get(u.uid) || 0) >= 120 ? { ...u, pagine: [u.pagine![0], u.pagine![1] + 1] } : u);   // il resto c'è solo se la pagina esiste
  };
  /** Voci → esito: tenute le unità con una pagina-prova e quelle dei capitoli citati. */
  function daVoci(testo: string, unita: UnitaAI[], voci: VoceProgramma[], vuoto: EsitoProgramma): EsitoProgramma {
    const t = new Set(voci.flatMap(v => v.unita)), cap = argomentiProgramma(testo).capitoli;
    unita.forEach(u => { const c = parseInt(String(u.num || '').split('.')[0], 10); if (cap.includes(c) && /^\d/.test(String(u.num || ''))) t.add(u.uid); });
    const nonTrovati = voci.filter(v => v.stato === 'assente').map(v => v.voce);
    if (!t.size) return { ...vuoto, voci, nonTrovati, motivo: 'nessuna voce del programma trovata nelle pagine del libro: piano completo' };
    return { applicato: true, argomenti: voci.length, tenute: unita.filter(u => t.has(u.uid)).map(u => u.uid), escluse: unita.filter(u => !t.has(u.uid)).map(u => u.titolo), nonTrovati, voci };
  }
  /** Programma → unità da tenere. Un argomento abbina un'unità se ne condivide almeno metà delle radici (o 2) con titolo,
   *  capitolo che la contiene e concetti chiave; un capitolo citato tiene tutte le sue voci. Il taglio si applica solo se
   *  l'abbinamento è credibile (≥ 1 unità tenuta e ≥ 30% degli argomenti trovati), altrimenti il piano resta completo. */
  function abbinaProgramma(testo: string, unita: UnitaAI[], pagine?: Record<string, string[]>): EsitoProgramma {
    const { argomenti, capitoli, esclusi } = argomentiProgramma(testo);
    const vuoto: EsitoProgramma = { applicato: false, argomenti: argomenti.length, tenute: unita.map(u => u.uid), escluse: [], nonTrovati: [] };
    if (!argomenti.length && !capitoli.length) return { ...vuoto, motivo: 'nessun argomento riconosciuto nel programma' };
    // 157: con il testo delle pagine si tiene solo un'unità con una pagina-prova, e ogni voce dice dov'è (o che non c'è)
    if (pagine && unita.some(u => u.fileId && pagine[u.fileId])) return daVoci(testo, unita, cercaVoci(testo, unita, pagine).voci, vuoto);
    const ru = unita.map(u => radici([u.titolo.replace(/\(introduzione\)/i, ''), u.sezione || '', ...(u.concettiChiave || [])].join(' ')));
    const tenute = new Set<string>(), trovati = new Set<string>(), via = new Set<string>();
    /** 05/12 (simulazione Psichiatria): radici «generiche» = presenti in più del 20% delle unità (es. «disturbo» in un manuale di psichiatria).
     *  Da sole non bastano: «disturbo delirante» non deve abbinare «Disturbo dell'adattamento». Un argomento fatto solo di radici generiche
     *  abbina se le trova tutte. Con meno di 8 unità nessuna radice è generica. */
    const df = new Map<string, number>(); ru.forEach(s => s.forEach(x => df.set(x, (df.get(x) || 0) + 1)));
    const generica = (x: string) => unita.length >= 8 && (df.get(x) || 0) > unita.length * 0.2;
    const rt = unita.map(u => radici([u.titolo.replace(/\(introduzione\)/i, ''), ...(u.concettiChiave || [])].join(' ')));
    const rs = unita.map(u => radici(u.sezione || ''));
    /** Radici distintive in comune con l'argomento a nelle radici r (×10, più le generiche come spareggio); 0 se l'abbinamento non regge
     *  (meno di metà e meno di 2 delle radici distintive). */
    const conta = (a: string, r: Set<string>) => {
      const ra = radici(a), dist = Array.from(ra).filter(x => !generica(x));
      if (!dist.length) { let c = 0; ra.forEach(x => { if (r.has(x)) c++; }); return c && c === ra.size ? c * 10 : 0; }
      let c = 0, g = 0; dist.forEach(x => { if (r.has(x)) c++; }); ra.forEach(x => { if (generica(x) && r.has(x)) g++; });
      return c && (c * 2 >= dist.length || c >= 2) ? c * 10 + g : 0;   // le generiche contano solo a parità (argomento in programma contro escluso)
    };
    /** 05/12 (simulazione Fisiologia): per TENERE un'unità il titolo del capitolo conta solo se il suo titolo condivide almeno una radice
     *  con l'argomento («legami ionico e covalente» → «Ionico» del capitolo Legami), o se l'argomento nomina il capitolo per intero
     *  («Dipendenze»). Così «sistema nervoso autonomo» non trascina tutto il capitolo «Sistema nervoso centrale» (es. «Funzioni cognitive
     *  superiori»). Per ESCLUDERE il capitolo conta sempre: «Esclusi: apparato digerente» toglie tutte le sue sezioni. */
    const punti = (a: string, i: number) => {
      const ra = radici(a);
      if (rs[i].size && ra.size && Array.from(ra).every(x => rs[i].has(x))) return ra.size * 10;
      return conta(a, Array.from(ra).some(x => rt[i].has(x)) ? ru[i] : rt[i]);
    };
    const puntiVia = (a: string, i: number) => conta(a, ru[i]);
    // un'unità esclusa esplicitamente esce, a meno che un argomento in programma la descriva meglio
    unita.forEach((u, i) => { const e = Math.max(0, ...esclusi.map(a => puntiVia(a, i))); if (e && e >= Math.max(0, ...argomenti.map(a => punti(a, i)))) via.add(u.uid); });
    unita.forEach(u => { const c = parseInt(String(u.num || '').split('.')[0], 10); if (capitoli.length && /^\d/.test(String(u.num || '')) && capitoli.includes(c)) tenute.add(u.uid); });
    for (const a of argomenti) unita.forEach((u, i) => { if (punti(a, i)) { trovati.add(a); if (!via.has(u.uid)) tenute.add(u.uid); } });
    via.forEach(x => tenute.delete(x));
    const nonTrovati = argomenti.filter(a => !trovati.has(a));
    const quota = argomenti.length ? trovati.size / argomenti.length : 1;
    if (!tenute.size || (argomenti.length && quota < 0.3 && !capitoli.length))
      return { ...vuoto, nonTrovati, motivo: 'programma non abbinato all’indice (' + trovati.size + '/' + argomenti.length + ' argomenti): piano completo' };
    return { applicato: true, argomenti: argomenti.length, tenute: unita.filter(u => tenute.has(u.uid)).map(u => u.uid),
      escluse: unita.filter(u => !tenute.has(u.uid)).map(u => u.titolo), nonTrovati };
  }
  /** 157 fase 3 (VerificaProgramma, chunk piano-crea.js): voci del foglio con le pagine candidate, chiave del PDF, esito. */
  function cercaVoci(testo: string, unita: UnitaAI[], pagine: Record<string, string[]>) {
    const s: number[] = [], r = cercaPagine(vociFoglio(testo, s), unita, pagine); r.voci.forEach((v, i) => v.sezione = s[i]); return r;
  }
  /** B3 (dati da MappaPiano.letture): «Libro.pdf: indice a pag. 5–7 del PDF, scarto +12, 24 voci; il contenuto finisce a pag. 301 (Bibliografia)». */
  function descriviLetture(letture: ReturnType<typeof MappaPiano.letture>): string {
    const rng = (p: number[]) => p.length > 1 ? p[0] + '–' + p[p.length - 1] : String(p[0]);
    return letture.map(l => l.nome + ': ' + (l.ocr ? '[OCR ita+eng] ' : '') + (l.esito === 'scansione' ? 'PDF senza testo (scansione' + (l.ocr ? ', nulla di leggibile con l’OCR' : ', OCR non riuscito: serve la connessione la prima volta') + '): incolla l’indice nel blocco della materia'
      : l.esito === 'bib' ? 'indice della Biblioteca, ' + l.voci + ' argomenti' + (l.scarto != null ? ', pagine del PDF = pagine del libro ' + (l.scarto >= 0 ? '+' : '') + l.scarto : '')
      : l.esito === 'assente' ? 'indice non trovato, piano sull’intero file: incolla l’indice nel blocco della materia'
      : 'indice ' + (l.esito === 'fine' ? 'in fondo, ' : '') + 'a pag. ' + rng(l.pagine!) + ' del PDF, ' + (l.scarto == null ? 'scarto non stimabile (pagine stampate)' : 'scarto ' + (l.scarto >= 0 ? '+' : '') + l.scarto)
        + ', ' + l.voci + ' voci' + (l.fine ? '; il contenuto finisce a pag. ' + l.fine + ' (' + (l.apparato === 'indice' ? 'poi l’indice' : l.apparato) + ')' : ''))).join(' · ');
  }
  return { descriviLetture, argomentiProgramma, abbinaProgramma, vociFoglio, cercaVoci, daVoci, ck, allunga };
})();
