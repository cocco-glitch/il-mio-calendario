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
  /** Parole inglesi in domanda e opzioni (la citazione resta nella lingua della fonte): parole funzione («the», «of», «and»…) o forme
   *  che l'italiano non ha (-tion, -ness, -ship, -ity, finale in «y»), poche parole frequenti nei libri (task, skill, outcome), esclusi i prestiti d'uso comune. */
  const EN_F = new Set('the of and with for to is are by from on at an or not that this which was were has have its their these those'.split(' '));
  const EN_T = new Set('task tasks skill skills outcome outcomes'.split(' '));
  const PRESTITI = new Set(('test force feedback software hardware online offline network marketing training coaching coping priming setting mobbing bullying burnout '
    + 'screening ranking timing budget leadership partnership privacy hobby lobby party weekend workshop link kit check okay standard performance follow self team '
    + 'staff stress spray killer bias range trend sport computer file web wifi email kiwi whisky rugby hockey poker jockey jersey yoga yogurt baby sexy body').split(' '));
  function inglesi(s: string): string[] {
    // nomi propri di enti e leggi («Department of Homeland Security», «Human Trafficking Prosecution Unit») restano com'erano
    s = s.replace(/\b[A-Z][\w'’.-]*(?:\s+(?:(?:of|and|the|for|on)\s+)*[A-Z][\w'’.-]*)+/g, ' ');
    return Array.from(new Set((s.match(/[A-Za-zÀ-ÿ]+/g) || []).filter(w => { const l = w.toLowerCase(); if (PRESTITI.has(l)) return false;
      return EN_F.has(l) && (l.length > 2 || w === l) || /^[a-z]{3,}(?:tion|sion|ness|ship|ity)s?$/.test(l) || (/^[a-z]{3,}y$/.test(l) && !/^[A-Z]/.test(w)) || EN_T.has(l); })));
  }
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
    { const en = inglesi([d.q].concat(Array.isArray(d.o) ? d.o : []).join(' ')); if (en.length) p.push('parole inglesi («' + en.slice(0, 3).join('», «') + '»): traduci i termini in italiano, solo la citazione resta in lingua originale'); }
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
        else if (equivalenti(d.o)) p.push('opzioni equivalenti: due opzioni dicono la stessa cosa (stesso valore o stessa formula con i termini in altro ordine)');
      }
      if (!Array.isArray(d.ew) || d.ew.length !== 4 || d.ew.some((x: any) => typeof x !== 'string' || !x.trim())) p.push('servono 4 «perché è sbagliata»');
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
    if (altre.some(q => n2(q) === n2(d.q) || simile(q, d.q) >= .6)) p.push('quasi uguale a un\'altra domanda');
    return p;
  }
  return { controlla, correttaLunga, LUNGA, NON_DIGITABILE };
})();
