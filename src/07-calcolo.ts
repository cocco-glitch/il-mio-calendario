// 07-calcolo.ts — v0.41: calcoli dopo «=» come le Note di iOS (Math Notes).
// Scouting: Math Notes calcola quando scrivi «=», con variabili definite più sopra («m=2») che aggiornano
// i calcoli successivi; risultato suggerito e confermato con Invio. Qui: valutatore proprio, SENZA eval
// (sicuro), offline. Trigonometria in GRADI (come nei problemi di fisica); «rad» per i radianti.

const Calcolo = (() => {
  type Tok = { t: 'n' | 'o' | 'p' | 'id'; v: string };
  const FUN: Record<string, (x: number) => number> = {
    sqrt: Math.sqrt, rad: x => x * 180 / Math.PI, abs: Math.abs, ln: Math.log, log: Math.log10, log2: Math.log2, exp: Math.exp,   // rad(x): x radianti, da mettere dentro sin, cos, tan
    sin: x => Math.sin(x * Math.PI / 180), cos: x => Math.cos(x * Math.PI / 180), tan: x => Math.tan(x * Math.PI / 180),
    asin: x => Math.asin(x) * 180 / Math.PI, acos: x => Math.acos(x) * 180 / Math.PI, atan: x => Math.atan(x) * 180 / Math.PI,
    sen: x => Math.sin(x * Math.PI / 180), tg: x => Math.tan(x * Math.PI / 180),
  };
  for (const f of ['sin', 'cos', 'sen']) { const v = FUN[f]; FUN[f] = x => { const y = v(x); return Math.abs(y) < 1e-15 ? 0 : y; }; }   // sin(180) = 0, non 1,2·10^-16
  for (const f of ['tan', 'tg']) FUN[f] = x => FUN.sin(x) / FUN.cos(x);   // tan(90) non esiste
  const COST: Record<string, number> = { pi: Math.PI, 'π': Math.PI, e: Math.E, g: 9.81 };
  function tokens(s: string): Tok[] {
    s = s.replace(/[×·∙]/g, '*').replace(/[÷:]/g, '/').replace(/[−–]/g, '-').replace(/²/g, '^2').replace(/³/g, '^3').replace(/√/g, ' sqrt ');
    const o: Tok[] = []; let i = 0;
    while (i < s.length) {
      const c = s[i];
      if (/\s/.test(c)) { i++; continue; }
      // 23/12: migliaia all'italiana (1.234,5 · 1.000.000 · 10 000) o all'inglese (1,234.5). Un gruppo solo con il punto (1.250) è ambiguo: resta decimale e lo dice nota()
      const mg = /^\d{1,3}(?:(?:\.\d{3})+,\d+|(?:\.\d{3}){2,}|(?:,\d{3})+\.\d+|(?:,\d{3}){2,}|(?:[ \u00a0\u202f]\d{3})+(?:,\d+)?)(?![\d.,]*\d)/.exec(s.slice(i));
      if (mg) { const ingl = /,\d{3}[.,]/.test(mg[0]); o.push({ t: 'n', v: ingl ? mg[0].replace(/,/g, '') : mg[0].replace(/[.\s]/g, '').replace(',', '.') }); i += mg[0].length; continue; }
      const n = /^(\d+(?:[.,]\d+)?|[.,]\d+)(?:[eE][-+]?\d+)?/.exec(s.slice(i));
      if (n) { o.push({ t: 'n', v: n[0].replace(',', '.') }); i += n[0].length; continue; }
      const id = /^[A-Za-zÀ-ÿπ_][A-Za-zÀ-ÿ0-9_]*/.exec(s.slice(i));
      if (id) { o.push({ t: 'id', v: id[0] }); i += id[0].length; continue; }
      if ('+-*/^%'.includes(c)) { o.push({ t: 'o', v: c }); i++; continue; }
      if ('()[]'.includes(c)) { o.push({ t: 'p', v: c === '[' ? '(' : c === ']' ? ')' : c }); i++; continue; }
      throw new Error('simbolo non capito: ' + c);
    }
    return o;
  }
  let diPerc: string[] = [];   // «10% di 200»: come l'ultimo conto ha letto le percentuali dopo + e −
  /** Valuta un'espressione (numeri con virgola o punto, + - * / ^ %, parentesi, funzioni, variabili). */
  function valuta(espr: string, vars: Record<string, number> = {}, fun = FUN, tel = fun === FUN): number {   // `fun`: i problemi del quiz usano le stesse funzioni in radianti
    const tk = tokens(espr); let p = 0, pct = false; diPerc = [];   // pct: l'ultimo termine è una percentuale da sola
    const vede = (t: string, v?: string) => p < tk.length && tk[p].t === t && (v == null || tk[p].v === v);
    const somma = (): number => { let x = prodotto(), px = pct;
      // `tel` (23/12, scelta dell'utente): come sul telefono 200+10% = 220; 10%+5% resta 15%, 200+10%*50 = 205
      while (vede('o', '+') || vede('o', '-')) { const op = tk[p++].v; let y = prodotto(); if (tel && pct && !px) { diPerc.push(formatta(y * 100) + '% di ' + formatta(x)); y *= x; } px = px && pct; x = op === '+' ? x + y : x - y; }
      return x; };
    const inizioFattore = () => vede('n') || vede('id') || vede('p', '(');
    const prodotto = (): number => { let x = unario();
      for (;;) { if (vede('o', '*') || vede('o', '/')) { const op = tk[p++].v, y = unario(); pct = false; x = op === '*' ? x * y : x / y; }
        else if (vede('n') && tk[p - 1].t === 'n') throw new Error('due numeri di fila');   // «10 20» non è 200
        else if (inizioFattore()) { x *= unario(); pct = false; }   // moltiplicazione implicita: 2(3+1), 3m, 2pi
        else return x; } };
    const unario = (): number => { if (vede('o', '-')) { p++; return -unario(); } if (vede('o', '+')) { p++; return unario(); } return potenza(); };
    const potenza = (): number => { let x = primario(); const c = vede('o', '%'); if (c) { p++; x /= 100; } if (vede('o', '^')) { p++; x = Math.pow(x, unario()); pct = false; } else pct = c; return x; };
    const primario = (): number => {
      if (vede('n')) return parseFloat(tk[p++].v);
      if (vede('p', '(')) { p++; const x = somma(); if (!vede('p', ')')) throw new Error('manca una parentesi'); p++; return x; }
      if (vede('id')) {
        const nome = tk[p++].v, k = nome.toLowerCase();
        // 23/12: con la parentesi la funzione prende solo quella, la potenza viene dopo: sin(45)^2 = 0,5 (prima leggeva sin(45²)). Vale anche sin^2(45)
        if (fun[k] && !(nome in vars)) {
          let n = 1; if (vede('o', '^') && tk[p + 1]?.t === 'n' && tk[p + 2]?.t === 'p' && tk[p + 2].v === '(') { n = parseFloat(tk[p + 1].v); p += 2; }
          if (vede('p', '(')) return Math.pow(fun[k](primario()), n);
          if (vede('n') || vede('id')) return fun[k](potenza());
        }
        if (nome in vars) return vars[nome];
        if (nome in COST || k === 'pi') return COST[k];   // 23/12: G ed E maiuscole non sono g ed e
        throw new Error('«' + nome + '» non è definito');
      }
      throw new Error('espressione incompleta');
    };
    const x = somma(); if (p < tk.length) throw new Error('espressione non capita');
    if (!isFinite(x)) throw new Error('risultato non finito');
    return x;
  }
  /** Segni d'elenco a inizio riga, sempre con lo spazio dopo: «- », «• », «1) », «1. », «a) ». Senza spazio «-5» è un meno. */
  const ELENCO = /^\s*(?:(?:[-*•>→]|\d{1,2}[.)]|[a-z]\))\s+)*/;
  /** Variabili definite nelle righe precedenti: «nome = valore» (come Math Notes: valgono sotto la riga). */
  function variabili(righe: string[]): Record<string, number> {
    const v: Record<string, number> = {};
    for (const r of righe) { const m = /^([A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*)\s*=\s*([^=]+?)\s*$/.exec(r.replace(ELENCO, '')); if (!m) continue; try { v[m[1]] = valuta(m[2], v); } catch (_) { /* non è una definizione */ } }
    return v;
  }
  /** Numero all'italiana: virgola decimale, al massimo 6 cifre significative, notazione ·10^n se serve. */
  function formatta(x: number): string {
    if (x === 0) return '0';
    const a = Math.abs(x);
    if (a >= 1e6 && (a < 1e7 || a < 1e12 && Number.isInteger(x))) return String(+x.toFixed(2)).replace('.', ',');   // 123456789 + 1 non perde cifre
    if (a >= 1e7 || a < 1e-4) { const [m, e] = x.toExponential(3).split('e'); return m.replace(/\.?0+$/, '').replace('.', ',') + '·10^' + (+e); }
    return String(+x.toPrecision(6)).replace('.', ',');
  }
  const NOMI = '(?:a|arc)?(?:sin|cos|tan|sen|tg|cot|ctg|sec|csc)h?|log\\d*|ln|exp|sqrt|abs|rad|lim|max|min|mod|det';
  /** Il testo prima del calcolo è una frase? Se finisce con un numero, un segno, una funzione, un nome di una lettera o «per», il calcolo comincia prima e non è stato capito. */
  function frase(prima: string): boolean {
    const x = prima.replace(/\([A-Za-zÀ-ÿ\s'’]*\)/g, ' ').replace(/[\s:]+$/, '').split(/[.;:,](?=\s)/).pop()!.trim(), u = /(?:^|[\s'’«(])([A-Za-zÀ-ÿ]+)$/.exec(x)?.[1] || '';
    if (/\d|[+*/^=√×·÷%²³°(\[]|(?:^|\s)[-−–]/.test(x) || RegExp('^(?:' + NOMI + '|per|pi[uù]|meno|diviso|fratto|volte|times|plus|minus|over|by)$', 'i').test(u)) return false;
    return u.length > 1 || /^[èeao]$/i.test(u) && /[A-Za-zÀ-ÿ]{2,}\s+\S$/.test(x);
  }
  /** Se la riga finisce con «=», restituisce il risultato (con le variabili delle righe sopra). Nel dubbio niente: un risultato sbagliato finisce negli appunti. */
  function suggerisci(testo: string, cursore: number): string | null {
    const ini = testo.lastIndexOf('\n', cursore - 1) + 1, riga = testo.slice(ini, cursore);
    const m = /^(.*)=\s*$/.exec(riga.replace(ELENCO, '')); if (!m) return null;
    const espr = m[1].slice(m[1].lastIndexOf('=') + 1).replace(/^.*\S:\s+/, '');   // «F = m*a = 12*3,5 =»: l'ultimo pezzo. «Nel 2024: 3*4»: i due punti attaccati alla parola sono punteggiatura, non una divisione
    const v = variabili(testo.slice(0, ini).split('\n'));
    if (RegExp('(?:^|[^A-Za-zÀ-ÿ])(?:' + NOMI + ')\\s+[^\\s(+-]+\\s*(?:[*/×·÷:^²³]|[A-Za-z(])', 'i').test(espr) && !/\b(?:sin|cos|tan|sen|tg|ln|log)\s+[\d.,]+\s+(?:sin|cos|tan|sen|tg|ln|log)\b/i.test(espr)) return null;   // «sin 2*30»: di 2 o di 60?
    const prova = (e: string): string | null => {
      if (!/\d|[A-Za-z]/.test(e) || /^\s*[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*\s*$/.test(e) && !/^\s*(pi|π)\s*$/i.test(e)) return null;   // solo un nome: è una definizione
      if (!/[-+*/^×·÷%()√²³]|\b(sqrt|sin|cos|tan|log|ln)\b/.test(e) && !/[A-Za-z]/.test(e)) return null;   // un numero solo
      try { return formatta(valuta(e, v)); } catch (_) { return null; }
    };
    // U-159: «La forza è 12*3,5=» → prima la riga intera, poi ciò che segue una frase, dal pezzo più lungo
    const inizi = [0, ...[...espr.matchAll(/[\s:]+/g)].map(x => x.index! + x[0].length)];
    for (const i of inizi) { if (i && (/^(?:[+*/^×·÷%)]|[-−–]\s)/.test(espr.slice(i)) || !frase(espr.slice(0, i)))) continue; const r = prova(espr.slice(i)); if (r !== null) return r; }
    return null;
  }
  /** Come è stata letta la riga, quando si poteva leggere in due modi. */
  function nota(testo: string, sopra = ''): string {   // `sopra`: le righe prima, solo per rifare il conto
    const righe = testo.split('\n'), riga = righe.pop()!, nomi: string[] = riga.match(/[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*/g) || [];
    for (const [i, r] of righe.entries()) { const d = /^([A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ0-9_]*)\s*=/.exec(r.replace(ELENCO, '')); if (d && nomi.includes(d[1])) { const x = nota(r, righe.slice(0, i).join('\n') + '\n'); if (x) return x;
      const c = /=\s*([\d.,]+)\s*%\s*$/.exec(r); if (c && RegExp('[-+−–]\\s*' + d[1] + '\\s*(?:[-+−–=]|$)').test(riga)) return d[1] + ' vale ' + formatta(valuta(c[1] + '%'));
    } }   // «a = 1.000» sopra, «a*2» qui; «iva = 22%» sopra, «200+iva» qui
    const n = /(?:^|[^\d.,])([1-9]\d{0,2}\.\d{3})(?![\d.,]*\d)/.exec(riga); if (n) return n[1] + ' letto ' + String(parseFloat(n[1])).replace('.', ',');
    if (/%/.test(riga)) { const t = (sopra + testo).replace(/\s*=?\s*$/, '='); if (suggerisci(t, t.length) && diPerc.length) return diPerc.join(', '); }
    return /\b(?:sin|cos|tan|sen|tg)\s*\(?(?:(?!rad)[^)])*(?:\bpi\b|π)/i.test(riga) ? 'angolo in gradi; in radianti: rad(…)' : '';
  }
  return { FUN, valuta, variabili, formatta, suggerisci, nota };
})();

/** Aggancia i calcoli dopo «=» a una textarea: suggerimento sopra il campo, Invio o tocco per inserirlo. */
function calcoliInTesto(campo: HTMLTextAreaElement, dopo: () => void, sugg = Calcolo.suggerisci): HTMLElement {
  const bolla = h('button.calcolo-bolla', { hidden: true, type: 'button', 'aria-label': 'Inserisci il risultato' });
  let ris: string | null = null;
  const metti = () => { if (!ris) return; const c = campo.selectionStart; campo.setRangeText(' ' + ris, c, c, 'end'); ris = null; bolla.hidden = true; try { Tocco.clic(.6); } catch (_) { /* */ } dopo(); };
  const aggiorna = () => {
    ris = campo.selectionStart === campo.selectionEnd ? sugg(campo.value, campo.selectionStart) : null;
    bolla.hidden = !ris; if (ris) { const c = campo.selectionStart, n = Calcolo.nota(campo.value.slice(0, c)); bolla.textContent = '= ' + ris + '   ↵' + (n ? '   ' + n : ''); }
  };
  campo.addEventListener('input', aggiorna);
  campo.addEventListener('click', aggiorna);
  campo.addEventListener('keydown', e => { if (e.key === 'Enter' && ris && !bolla.hidden) { e.preventDefault(); metti(); } else if (e.key === 'Escape') bolla.hidden = true; });
  campo.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== bolla) bolla.hidden = true; }, 150));
  bolla.addEventListener('pointerdown', e => e.preventDefault());   // non toglie il fuoco al testo
  bolla.addEventListener('click', metti);
  return bolla;
}
