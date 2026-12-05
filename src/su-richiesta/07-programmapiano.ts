// A3 — programma d'esame o syllabus in qualsiasi forma → unità dell'indice da tenere (0 token).
// Chunk piano-programma.js, caricato da PianiAI solo se il campo «Programma» è compilato. Modulo puro: nessun DOM o stato.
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
  /** Programma → unità da tenere. Un argomento abbina un'unità se ne condivide almeno metà delle radici (o 2) con titolo,
   *  capitolo che la contiene e concetti chiave; un capitolo citato tiene tutte le sue voci. Il taglio si applica solo se
   *  l'abbinamento è credibile (≥ 1 unità tenuta e ≥ 30% degli argomenti trovati), altrimenti il piano resta completo. */
  function abbinaProgramma(testo: string, unita: UnitaAI[]): EsitoProgramma {
    const { argomenti, capitoli, esclusi } = argomentiProgramma(testo);
    const vuoto: EsitoProgramma = { applicato: false, argomenti: argomenti.length, tenute: unita.map(u => u.uid), escluse: [], nonTrovati: [] };
    if (!argomenti.length && !capitoli.length) return { ...vuoto, motivo: 'nessun argomento riconosciuto nel programma' };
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
  return { argomentiProgramma, abbinaProgramma };
})();
