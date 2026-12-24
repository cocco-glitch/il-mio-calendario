// ============================================================
// 01-json.ts — v0.57 (BP6 · A15): UNICO parser JSON dell'app (risposte AI, quiz incollati, pacchetti
// .imcpack / pacchetto-studio, mappe del pianificatore). Prima c'erano tre copie divergenti
// (IA.parseJsonSicuro, Neuro.parseTollerante, Pianificatore.leggiRisposta). Modulo PURO: niente DOM né rete.
// - parseSicuro: <think>, fence, testo intorno → primo JSON bilanciato, LaTeX riparato; lancia se non c'è JSON.
// - parseTollerante: parse diretto → riparazioni (fence, virgolette tipografiche, virgole finali) → riga per riga.
// - recuperaArrayParziale: oggetti completi di un array troncato (risposta interrotta a metà).
// - leggiFile: testo di un file JSON (BOM tollerato); null se illeggibile.
// ============================================================

const JsonAI = (() => {
  /** BOM e caratteri di controllo (tranne \t \n \r) via. */
  function pulisci(raw: unknown): string { return String(raw == null ? '' : raw).replace(/^\uFEFF/, '').replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ''); }
  const togliFence = (t: string) => t.replace(/```(?:json|javascript|js)?/gi, '');

  const LATEX = new Set(('frac dfrac tfrac sqrt text textrm mathrm mathbf mathit operatorname times cdot div pm mp neq ne leq le geq ge approx sim propto infty partial nabla int sum prod lim log ln exp sin cos tan to rightarrow leftarrow Rightarrow rightleftharpoons leftrightarrow left right bar vec hat dot overline underline ' +
    'alpha beta gamma Gamma delta Delta epsilon varepsilon zeta eta theta Theta iota kappa lambda Lambda mu nu xi Xi pi Pi rho sigma Sigma tau upsilon phi Phi varphi chi psi Psi omega Omega degree circ ce pu quad qquad newline not in notin cup cap subset forall exists rm bf it').split(' '));
  /** Raddoppia i backslash del LaTeX SOLO dentro le stringhe JSON: `\\` già doppi, `\uXXXX` e i veri escape (\n, \t, \" …) restano. */
  function riparaLatex(t: string): string {
    return t.replace(/"(?:[^"\\]|\\.)*"/gs, s => s.replace(/\\(\\|u[0-9a-fA-F]{4}|[a-zA-Z]+|[\s\S])/g, (m, x: string, i: number) => {
      if (x === '\\' || /^u[0-9a-fA-F]{4}$/.test(x)) return m;      // già escapato · unicode valido
      if (!/^[a-zA-Z]/.test(x)) return '"/'.includes(x) ? m : '\\\\' + x;   // \" \/ validi; \( \, \[ … sono LaTeX
      // 22/12: «…cresce\ne poi…» = a capo + «e» (o «e.g.»), non \ne: solo fra parole e in una stringa senza segni di formula; nel dubbio resta LaTeX
      if (x === 'ne' && !/[$=^_]|\\[([]/.test(s) && /(?:[.,;:!?»]|\p{L}{4})(?:\\n)*$/u.test(s.slice(0, i)) && /^(?: \p{L}[\p{L}'’ ]|\.g\.)/u.test(s.slice(i + 3))) return m;
      if (LATEX.has(x)) return '\\\\' + x;                           // comando LaTeX intero (limite noto: \nu \tau \theta …)
      if (/^[bfnrt]/.test(x)) return m;                              // vero escape JSON seguito da testo (es. \nnuovo)
      return '\\\\' + x;                                             // \l \s \c… invalidi in JSON → LaTeX
    }));
  }
  /** Toglie <think>, fence ``` e testo intorno; estrae il PRIMO JSON bilanciato (fuori dalle stringhe), ripara il LaTeX, poi JSON.parse. */
  function parseJsonSicuro(raw: string): any {
    let t = pulisci(raw).replace(/<think>[\s\S]*?<\/think>/gi, '').replace(/^[\s\S]*?<\/think>/i, '').replace(/```(?:json)?/gi, '');
    const i = t.search(/[{[]/); if (i < 0) throw new Error('risposta non in JSON');
    let d = 0, s = false, e = false, j = i;
    for (; j < t.length; j++) {
      const c = t[j];
      if (s) { if (e) e = false; else if (c === '\\') e = true; else if (c === '"') s = false; continue; }
      if (c === '"') s = true; else if (c === '{' || c === '[') d++; else if (c === '}' || c === ']') { d--; if (!d) break; }
    }
    t = riparaLatex(t.slice(i, j + 1));
    // sempre riparare prima: «\frac» è JSON valido (\f = form feed) ma va letto come LaTeX
    try { return JSON.parse(t); } catch (_) { /* si ripara */ }
    // 22/12: a capo e tab veri nelle stringhe e virgole finali si sistemano qui, senza una seconda richiesta all'AI; troncato (d > 0) = si chiede di nuovo
    if (!d) try { return JSON.parse(t.replace(/"(?:[^"\\]|\\.)*"|,(?=\s*[}\]])/gs, x => x === ',' ? '' : x.replace(/\r\n?|\n/g, '\\n').replace(/\t/g, '\\t'))); } catch (_) { /* resta illeggibile */ }
    throw new Error('risposta non in JSON valido');
  }

  function riparaJson(t: string): string {
    let s = togliFence(pulisci(t));
    s = s.replace(/[“”]/g, '"').replace(/[‘’]/g, "'");
    const a = s.search(/[\[{]/); if (a < 0) return s.trim();
    const chiusa = s[a] === '[' ? ']' : '}', b = s.lastIndexOf(chiusa); s = s.slice(a, b >= a ? b + 1 : undefined);
    s = s.replace(/,\s*([}\]])/g, '$1');
    return s;
  }
  function parseTollerante(t: string): { ok: boolean; dati: any; riparazioni: string[] } {
    const rip: string[] = [], raw = String(t || '');
    try { return { ok: true, dati: JSON.parse(raw), riparazioni: rip }; } catch (_) { /* si ripara */ }
    if (/```/.test(raw)) rip.push('blocco markdown rimosso');
    const s = riparaJson(raw);
    if (/,\s*[}\]]/.test(raw)) rip.push('virgole finali rimosse');
    try { return { ok: true, dati: JSON.parse(s), riparazioni: rip.concat(rip.length ? [] : ['caratteri spuri rimossi']) }; } catch (_) { /* ultima prova: un oggetto per riga */ }
    const righe = s.split('\n').map(x => x.trim().replace(/,$/, '')).filter(x => /^\{.*\}$/.test(x));
    const v: unknown[] = []; for (const r of righe) { try { v.push(JSON.parse(r)); } catch (_) { /* riga scartata */ } }
    if (v.length) return { ok: true, dati: v, riparazioni: rip.concat(['letto riga per riga']) };
    return { ok: false, dati: null, riparazioni: rip };
  }
  /** Recupera gli oggetti completi di un array JSON troncato; «chiave» = nome dell'array cercato (es. 'unita'). */
  function recuperaArrayParziale(raw: string, chiave = ''): any[] {
    const s = String(raw || ''), k0 = chiave && s.indexOf(chiave) >= 0 ? s.indexOf('[', s.indexOf(chiave)) : s.indexOf('[');
    if (k0 < 0) return [];
    const out: unknown[] = []; let prof = 0, ini = -1, str = false, esc = false;
    for (let k = k0 + 1; k < s.length; k++) {
      const c = s[k];
      if (str) { if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') str = false; continue; }
      if (c === '"') str = true;
      else if (c === '{') { if (prof === 0) ini = k; prof++; }
      else if (c === '}') { prof--; if (prof === 0 && ini >= 0) { try { out.push(JSON.parse(s.slice(ini, k + 1))); } catch (_) { /* oggetto rotto */ } ini = -1; } if (prof < 0) break; }
      else if (c === ']' && prof === 0) break;
    }
    return out;
  }
  /** Oggetto/array da testo AI o già oggetto: parseSicuro, poi tollerante; null se niente. */
  function leggi(r: unknown): any {
    if (r && typeof r === 'object') return r;
    try { return parseJsonSicuro(String(r || '')); } catch (_) { const p = parseTollerante(String(r || '')); return p.ok ? p.dati : null; }
  }
  /** File JSON (pacchetti, .imcpack): BOM tollerato; null se illeggibile. */
  function leggiFile(t: string): any { try { return JSON.parse(pulisci(t)); } catch (_) { const p = parseTollerante(t); return p.ok ? p.dati : null; } }

  return { pulisci, riparaLatex, parseSicuro: parseJsonSicuro, riparaJson, parseTollerante, recuperaArrayParziale, leggi, leggiFile };
})();

// v0.72: regole condivise dai quiz (prompt e controlli zero token) — domande sull'argomento, mai sul «testo».
/** Regola condivisa da tutti i prompt dei quiz: domande sull'argomento, mai sul «testo». */
const REGOLA_ARGOMENTO = 'Le domande riguardano l\'ARGOMENTO e devono stare in piedi da sole, come in un esame vero: MAI «secondo il testo», «nel testo», «il brano», «l\'autore», «la fonte», «il documento», «il passo citato». La fonte serve solo a garantire che la risposta sia corretta e si cita nella correzione.';

/** Riferimenti al «testo» nella domanda (vietati): RIF_TESTO_INIZIO si toglie senza perdita, RIF_TESTO segnala il resto. */
const RIF_TESTO_PRE = /(?:secondo|in base|stando|come (?:dice|afferma|indica|riporta|(?:è |viene )?(?:descritto|spiegato|detto|indicato|riportato)))\s+(?:(?:il|la|lo|al|alla|allo|nel|nella|dal|dalla)\s+|(?:l|all|nell|dall)['’]\s*)?(?:testo|brano|autore|fonte|documento|passo|paragrafo|capitolo|manuale|libro|materiale)(?:\s+(?:citat|fornit|propost|riportat|indicat)[oa]|\s+di riferimento)?/.source;
const RIF_TESTO_INIZIO = new RegExp('^\\s*' + RIF_TESTO_PRE + '\\s*[,:]\\s*', 'i');
const RIF_TESTO = new RegExp('(?:^|[^\\p{L}])(?:' + RIF_TESTO_PRE + '|(?:il|nel|dal|del) (?:testo|brano|passo) (?:citat|fornit|propost|riportat)o|(?:il|nel|dal|del) testo di riferimento)(?![\\p{L}])', 'iu');

// 24/12: una frase dell'AI ferma a metà dentro un formato valido («restano due o tre gemme per»). Un JSON tagliato lo rifiuta già il lettore; qui si guarda il testo.
/** Un testo in frasi (italiano e inglese): le abbreviazioni e «[p. 2]» non dividono. */
const frasiDi = (p: string): string[] => p.split(/(?<=(?<!(?:^|[^\p{L}])(?:\p{L}{1,2}|[Ff]ig|[Cc]ap|[Pp]rof|[Dd]ott))[.!?…][»"”)*]*|[.!?…]\s*\[[^\]]*\])\s+(?=[\p{Lu}«"“*])/u);
/** Finisce con una virgola, una parentesi aperta, un articolo o una preposizione che non chiude mai una frase. Fuori: «nei», «che» e «la» senza preposizione (possono chiuderla), «et al.», «plug-in»,
 *  il «;» del codice; «in», «of», «ed» e «attraverso» solo senza punto, e «ci passa attraverso» mai («the state it is in.»). Se si ferma su una parola piena la forma non lo dice. */
const FERMA = /(?:[,(\[]|(?<![\p{L}.-])(?<!et\s)(?:(?!nei)(?:de|ne|su|da|a)(?:l(?:l[oae])?|i|gli)|di|da|con|per|tra|fra|mediante|tramite|il|gli|un|the|and|an|or|than|(?:per|con|tra|fra|sotto|sopra|verso|entro|dentro|presso|dopo|senza|attraverso)\s+l[aoe])\s*[.…]*|(?<![\p{L}.-])(?:in|of|ed|(?<!(?:^|\s)(?:ci|vi|gli|le|mi|ti|si)\s\p{L}+\s)attraverso)\s*…?)$/u;
/** Il testo senza la coda ferma a metà: uguale se è intero, '' se di intero non c'è niente. Sotto le 5 parole è un termine («because of»), non una frase. */
function intera(t: string): string {
  const s = t.trim(), nudo = s.replace(/\s*\[{1,2}[^\]]*\bpp?\.[^\]]*\]{1,2}/g, '').trim();
  if (nudo.split(/\s+/).length < 5 || !FERMA.test(nudo)) return s;
  const coda = frasiDi(s).pop()!.split('\n').pop()!, su = s.slice(0, -coda.length).trim();
  return su && intera(su);
}
const monca = (t: string): boolean => intera(t) !== t.trim();
/** Le carte scritte dall'AI prima di salvarle: la risposta ferma a metà si accorcia alla parte intera, o la carta non entra. `nota` lo dice allo studente. */
function carteIntere<T extends { f: string; r: string }>(l: T[]): { carte: T[]; nota: string } {
  let corte = 0; const carte = l.map(c => { const r = intera(c.r); if (r && r !== c.r.trim()) corte++; return { ...c, r }; }).filter(c => c.r && (/[?…_]|\.{3}/.test(c.f) || !monca(c.f))), via = l.length - carte.length;
  return { carte, nota: via + corte ? ' Testo dell’AI fermo a metà: ' + [via && via + (via === 1 ? ' scartata' : ' scartate'), corte && corte + (corte === 1 ? ' accorciata' : ' accorciate')].filter(Boolean).join(' e ') + '.' : '' };
}
