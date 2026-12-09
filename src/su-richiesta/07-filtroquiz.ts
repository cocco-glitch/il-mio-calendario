// =====================================================================
// 07-filtroquiz.ts — 09/12 (motore quiz · precisione): i controlli locali delle domande dell'AI (0 token), prima in app.js (CreaQuiz.controlla).
// Stanno nel chunk quiz-cervello.js, caricato solo quando si generano quiz: così le riparazioni locali crescono senza pesare sull'avvio.
// =====================================================================
const FiltroQuiz = (() => {
  const { n2, parole, LV } = (() => { try { return CreaQuiz.interni; } catch { return {} as typeof CreaQuiz.interni; } })();   // test in VM senza app.js
  function simile(a: string, b: string): number { const A = parole(a), B = parole(b); if (!A.size || !B.size) return 0; let c = 0; A.forEach(w => { if (B.has(w)) c++; }); return c / (A.size + B.size - c); }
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
      if (k[0] === 'e' && d[k].length < 3) d[k] = d[k].flatMap((x: unknown) => typeof x === 'string' ? x.split(/\n+/).map(y => y.trim()).filter(Boolean) : [x]);
    }
    if (!d || typeof d.q !== 'string' || d.q.trim().length < 15) return ['testo mancante'];
    // 09/12 (richiesta dell'utente): domande come dati di fatto, senza «nel testo», «secondo la fonte», «nel capitolo 3» (tolti qui, 0 token)
    const T = '(?:testo|fonte|brano|capitolo|paragrafo)(?: \\d[\\d.]*)?';
    d.q = d.q.replace(RegExp('^(?:secondo|stando a|in base a)(?: il| la| al| alla) ' + T + ',?\\s*', 'i'), '').replace(RegExp(',? (?:secondo|stando a|in base a)(?: il| la| al| alla) ' + T, 'gi'), '')
      .replace(RegExp('(?<!\\b(?:viene|vengono|è|sono|sia|siano|era|erano|stat[oaie])) (?:citat|riportat|descritt|menzionat|indicat)[oaie] (?:nel|nella|dal|dalla) ' + T + '\\b', 'gi'), '').replace(RegExp(' (?:nel|nella|dal|dalla) ' + T + '\\b', 'gi'), '').replace(/^./, (c: string) => c.toUpperCase());
    if (/\b(capitol[oi]|paragraf[oi]|nel testo|la fonte|il brano)\b/i.test(d.q)) p.push('riferimento al testo: scrivi i fatti, senza citare testo, fonte o capitolo');
    // v0.44 correzioni locali (zero token) prima di giudicare: corretta accorciata, risposte rese digitabili,
    // citazioni sostituite con la frase vera della fonte più simile
    Locale.accorciaCorretta(d);
    if (d.t === 'fill' && Array.isArray(d.a)) d.a = Locale.digitabili(d.a.map(String));
    if (Array.isArray(d.cit)) d.cit = d.cit.map((c: any) => { if (!c || typeof c.t !== 'string') return c; if (n2(fontiTesto).includes(n2(c.t))) return c; const v = Locale.citazioneVera(c.t, fontiTesto); return v ? { ...c, t: v } : c; });
    if (!LV.includes(d.lv)) d.lv = d.t === 'fill' ? 'Completamento' : 'Applicativo';
    if (!Array.isArray(d.e) || d.e.filter((x: any) => typeof x === 'string' && x.trim()).length < 3) p.push('correzione passo-passo troppo corta');
    if (d.t === 'mcq') {
      if (!Array.isArray(d.o) || d.o.length !== 5 || d.o.some((x: any) => typeof x !== 'string' || !x.trim())) p.push('servono 5 opzioni');
      else {
        if (new Set(d.o.map((x: string) => n2(x))).size < 5) p.push('opzioni uguali');
        if (correttaLunga(d.o) === 2) p.push('la corretta è la più lunga (marcatamente): accorciala o allunga i distrattori');
        if (d.o.slice(1).some((x: string) => n2(x).includes(n2(d.o[0])) && n2(d.o[0]).length > 3)) p.push('la corretta è contenuta in un distrattore');
      }
      if (!Array.isArray(d.ew) || d.ew.length !== 4 || d.ew.some((x: any) => typeof x !== 'string' || !x.trim())) p.push('servono 4 «perché è sbagliata»');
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
    if (altre.some(q => n2(q) === n2(d.q) || simile(q, d.q) >= .6)) p.push('quasi uguale a un\'altra domanda');
    return p;
  }
  return { controlla, correttaLunga, LUNGA, NON_DIGITABILE };
})();
