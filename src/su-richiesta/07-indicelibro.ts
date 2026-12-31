// 07-indicelibro.ts — 04/12: indice del libro ad ARGOMENTI (chunk indice-libro.js, al primo uso: Biblioteca, Strumenti quiz).
// Ogni riga «2.2 Titolo ..... 35» → numero, titolo, pagina. Si salvano solo gli argomenti: una voce che ne contiene altre
// («Capitolo 1» con 1.1, 1.2; «Parte I») non è un argomento. Ordine per numero; ogni argomento va dalla sua pagina alla
// pagina prima del successivo, così le pagine sono in fila senza buchi. Un capitolo si ricava dai suoi argomenti
// (MappaPagine.dallIndice). Pagine che tornano indietro e numeri saltati si segnalano (⚠) e si correggono a mano.

const IndiceArgomenti = (() => {
  type Riga = { num: string; titolo: string; pagina: number; numerata: boolean };
  const esc = (t: string) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const arabo = (n: string) => /^\d+(\.\d+)*$/.test(n);
  const numero = (v: VoceIndice) => (/^\s*(\d+(?:\.\d+)*)\s/.exec(v.capitolo) || ['', ''])[1];
  /** Quota di coppie di pagine che salgono: ~1 nel sommario, ~0,5 nell'indice analitico (ordine alfabetico). */
  const sale = (v: { pagina: number }[]) => v.length < 2 ? 1 : v.slice(1).filter((x, i) => x.pagina >= v[i].pagina).length / (v.length - 1);
  function confronta(a: string, b: string): number {
    const x = a.split('.').map(Number), y = b.split('.').map(Number);
    for (let i = 0; i < Math.max(x.length, y.length); i++) { if (x[i] == null) return -1; if (y[i] == null) return 1; if (x[i] !== y[i]) return x[i] - y[i]; }
    return 0;
  }
  const CAP = /^(?:capitolo|cap\.|chapter|unit[àa]|modulo|lezione|lesson)\s+(\d{1,2}|[IVXL]{1,5})\b[.:–—-]?\s*/i, PUNTO = /^[❱›»•▪■►▶]\s*/;
  const ROM: Record<string, number> = { I: 1, V: 5, X: 10, L: 50 };
  const daRomano = (s: string) => /^\d+$/.test(s) ? +s : [...s.toUpperCase()].reduce((t, c, i, a) => t + (ROM[c] < (ROM[a[i + 1]] || 0) ? -ROM[c] : ROM[c]), 0);
  /**
   * 04/12 piano A: righe ricomposte prima di Pianificatore.righeIndice, con lo stato che passa da una pagina all'altra.
   * Titolo e pagina a capo si uniscono (fino a 3 righe); intestazioni, piè di pagina e «.indd» si tolgono. Dopo
   * «Capitolo N» (anche da solo sulla riga) le voci senza numero del libro prendono capitolo.sezione: «❱ Acqua 2» è una
   * sezione, le righe sotto sono capitolo.sezione.voce; «1. Struttura» che riparte da 1 diventa capitolo.1.
   */
  function prepara(pagine: string[]): string[] {
    const tutto = pagine.join('\n'), numerato = (tutto.match(/^\s*\d{1,2}\.\d{1,2}\s/gm) || []).length >= 3, punti = /^\s*[❱›»•▪■►▶]/m.test(tutto);
    let cap = 0, sez = 0, sub = 0;
    const voce = (r: string, punto: boolean): string => {
      const c = CAP.exec(r);
      if (c) { cap = daRomano(c[1]); sez = sub = 0; return cap + ' ' + r.slice(c[0].length); }
      if (!cap || numerato || /^\d+\.\d/.test(r) || !/\s\d{1,4}$/.test(r)) return r;
      const n = /^(\d{1,2})[.)]?\s+(?=\D)/.exec(r);
      if (n) { sez = +n[1]; sub = 0; return cap + '.' + sez + ' ' + r.slice(n[0].length); }
      if (punto || !punti || !sez) { sez++; sub = 0; return cap + '.' + sez + ' ' + r; }
      return cap + '.' + sez + '.' + ++sub + ' ' + r;
    };
    return pagine.map(t => {
      const out: string[] = []; let attesa: string[] = [], punto = false, qr = false;
      const svuota = () => { attesa.forEach(r => out.push(voce(r, false))); attesa = []; };
      for (const r0 of t.split(/\r?\n/)) {
        let r = r0.replace(/\s+/g, ' ').trim();
        if (!r || /\d:\d\d$|\.indd\b/i.test(r) || /^(?:[IVXLC\d]+ )?(?:indice(?: generale| dei contenuti)?|sommario|contents)(?: [IVXLC\d]+)?$/i.test(r)) continue;
        // testatina del corpo («Titolo 2 CAPITOLO 1»); «QR 3.2 Approfondimento 3.2» + titolo senza pagina: contenuto online, non argomento
        if (/\s\d{1,4} CAPITOLO \d{1,2}$|^CAPITOLO \d{1,2} \d{1,4}\s/.test(r) || /^QR ?\d/.test(r) && (qr = true)) { svuota(); continue; }
        const p = PUNTO.test(r); r = r.replace(PUNTO, '');
        if (qr && !p && !CAP.test(r) && !/\s\d{1,4}$/.test(r)) continue;
        qr = false;
        if (p || CAP.test(r) || /^\d{1,2}(?:\.\d{1,2})*[.)]?\s/.test(r) || /^[A-Z]\.\s/.test(r) || attesa.length > 2) { svuota(); punto = p; }
        if (/^\d{1,4}$/.test(r) && !attesa.length) continue;
        attesa.push(r);
        const j = attesa.reduce((a, b) => /-$/.test(a) ? a + b : a + ' ' + b);   // «Capitolo 1» da solo aspetta il titolo
        if (/\s\d{1,4}$/.test(j) && j.replace(CAP, '')) { out.push(voce(j, punto)); attesa = []; punto = false; }
      }
      svuota();
      return out.join('\n');
    });
  }
  /**
   * Voci di un gruppo di pagine; «numerata» = la riga comincia davvero col numero (non è un progressivo). L'indice è una
   * fila di pagine (al massimo una pagina vuota in mezzo): si tiene la fila con più voci, così le prime pagine del corpo
   * (tabelle con numeri, testatine) e le pagine degli autori («Cap. 12») non diventano argomenti.
   */
  function righeDi(pagine: string[]): Riga[] {
    const file: Riga[][] = []; let ultima = -9;
    prepara(pagine).forEach((t, n) => {
      const v = Pianificatore.righeIndice(t, false, true).filter(x => x.pagina != null);
      if (v.length < 3) return;
      const righe = t.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim());
      const pag = v.map(x => ({ ...x, pagina: x.pagina!, numerata: righe.some(r => { const i = r.indexOf(x.titolo.slice(0, 8)); return i > 0 && new RegExp('(^|\\s|§)' + esc(x.num) + '[.)]?\\s*[-–—:]?\\s*$', 'i').test(r.slice(0, i)); }) }));
      if (!pag.some(x => x.numerata) && sale(pag) < 0.75) return;   // pagina d'indice analitico: parole in ordine alfabetico
      if (n - ultima > 2) file.push([]);
      file[file.length - 1].push(...pag); ultima = n;
    });
    return file.sort((a, b) => b.length - a.length)[0] || [];
  }
  /**
   * Indice ad argomenti: tra i gruppi di pagine (inizio e fine del PDF) sceglie quello con più voci numerate; se sono
   * numerate scarta le righe senza numero (indice analitico, didascalie), i doppioni, le voci che contengono altre voci
   * (capitoli, parti in numeri romani) e riordina per numero (OCR su due colonne).
   */
  function scegli(gruppi: string[][]): VoceIndice[] {
    const punti = (r: Riga[]) => r.filter(x => x.numerata).length * 10 + sale(r);
    let v = gruppi.map(righeDi).filter(r => r.length >= 3).sort((a, b) => punti(b) - punti(a))[0] || [];
    const num = v.filter(x => x.numerata), conNum = num.length >= 3;
    // U-207 (09/12): con sezioni numerate a più livelli (1.1, 1.2) le righe senza numero non sono argomenti, anche se sono la
    // maggioranza (OpenStax: «Introduction», «Key Terms», «Review Questions» in ogni capitolo): il loro numero è un progressivo
    // e, riordinato insieme ai veri, le metteva dopo l'ultimo capitolo con pagine all'indietro («35 Critical Thinking Questions → 81»).
    if (conNum && (num.length * 2 >= v.length || num.filter(x => /^\d+\.\d/.test(x.num)).length >= 3)) v = num;
    const visti = new Set<string>();
    v = v.filter(x => { const k = conNum ? x.num : x.num + '|' + x.titolo + '|' + x.pagina; if (visti.has(k)) return false; visti.add(k); return true; });
    if (conNum) {
      const ar = v.filter(x => arabo(x.num));
      if (ar.length >= 3) v = ar.filter(x => !ar.some(y => y.num.startsWith(x.num + '.')))
        .map((x, i) => ({ x, i })).sort((a, b) => confronta(a.x.num, b.x.num) || a.i - b.i).map(o => o.x);
    }
    return v.map(x => ({ capitolo: (conNum ? x.num + ' ' + x.titolo : x.titolo).trim(), pagina: x.pagina }));   // senza numeri nel libro: nessun progressivo inventato
  }
  /** Indice incollato (Strumenti quiz): stessa pulizia; righe senza abbastanza voci → tutte quelle con la pagina. */
  function daTesto(testo: string): VoceIndice[] {
    const v = scegli([[testo]]);
    return v.length ? v : Pianificatore.righeIndice(testo).filter(x => x.pagina != null).map(x => ({ capitolo: x.num + ' ' + x.titolo, pagina: x.pagina! }));
  }
  /** Pagina di fine di ogni argomento: la pagina prima del successivo (stesso sistema, numeri che salgono), se no la sua. */
  function fine(indice: VoceIndice[], i: number): PaginaStampata {
    const a = parseInt(String(indice[i].pagina), 10), b = indice[i + 1] ? parseInt(String(indice[i + 1].pagina), 10) : NaN;
    return a > 0 && b > a && /^\d+$/.test(String(indice[i].pagina)) ? b - 1 : indice[i].pagina;
  }
  /** Indice salvato prima degli argomenti: ha ancora voci che contengono altre voci («1» con «1.1»). */
  const vecchio = (indice: VoceIndice[]) => { const n = indice.map(numero).filter(Boolean); return n.some(x => n.some(y => y.startsWith(x + '.'))); };
  /**
   * Controllo per la scheda Indice: voci con la pagina fuori ordine (fuori dalla sequenza crescente più lunga) e numeri
   * saltati tra fratelli (2.1, 2.3 → manca 2.2). Gli intervalli vanno da un argomento al successivo: lì sbagliano.
   */
  function controlla(indice: VoceIndice[]): { dubbie: Set<number>; mancanti: string[]; doppie: Set<number>; lunghe: Set<number>; quante: number[] } {
    const pag = indice.map(v => parseInt(String(v.pagina), 10)), n = pag.length, lun = Array(n).fill(1), da = Array(n).fill(-1);
    let ult = -1;
    for (let i = 0; i < n; i++) {
      if (isNaN(pag[i])) continue;
      for (let j = 0; j < i; j++) if (!isNaN(pag[j]) && pag[j] <= pag[i] && lun[j] + 1 > lun[i]) { lun[i] = lun[j] + 1; da[i] = j; }
      if (ult < 0 || lun[i] > lun[ult] || lun[i] === lun[ult] && pag[i] < pag[ult]) ult = i;   // a pari lunghezza vince la coda più bassa: 140 per 14 è fuori
    }
    const buone = new Set<number>(); for (let i = ult; i >= 0; i = da[i]) buone.add(i);
    const dubbie = new Set<number>(); pag.forEach((p, i) => { if (!isNaN(p) && !buone.has(i)) dubbie.add(i); });
    const ultimo: Record<string, number> = {}, mancanti: string[] = [];
    for (const v of indice) {
      const parti = numero(v).split('.').filter(Boolean);   // anche i livelli sopra: 2.3 poi 4.1 → manca il capitolo 3
      parti.forEach((_, d) => {
        const padre = parti.slice(0, d).join('.'), k = +parti[d], prima = ultimo[padre] ?? (d ? 0 : undefined);
        if (prima != null) for (let x = prima + 1; x < k && mancanti.length < 12; x++) mancanti.push((padre ? padre + '.' : '') + x);
        ultimo[padre] = Math.max(prima ?? 0, k);
      });
    }
    // voce ripetuta: stesso numero, o stesso titolo e pagina; si toglie quella fuori ordine, se no la seconda
    const doppie = new Set<number>(), primo: Record<string, number> = {};
    indice.forEach((v, i) => {
      const k = numero(v) || v.capitolo.trim().toLowerCase() + '|' + v.pagina, j = primo[k];
      if (j == null) { primo[k] = i; return; }
      if (dubbie.has(j) && !dubbie.has(i)) { doppie.add(j); primo[k] = i; } else doppie.add(i);
    });
    doppie.forEach(i => dubbie.delete(i));
    // argomento lungo (> 25 pagine e > 3 volte la mediana): di solito manca la voce dopo (piano A, il «titolo di 150 pagine»);
    // se la voce dopo è già ⚠ basta quell'avviso
    const quante = indice.map((v, i) => { const a = parseInt(String(v.pagina), 10), b = parseInt(String(fine(indice, i)), 10); return a > 0 && b >= a ? b - a + 1 : 0; });
    const med = quante.filter(Boolean).sort((a, b) => a - b), m = med[med.length >> 1] || 1, lunghe = new Set<number>();
    quante.forEach((x, i) => { if (x > 25 && x > 3 * m && ![i, i + 1].some(j => dubbie.has(j) || doppie.has(j))) lunghe.add(i); });
    return { dubbie, mancanti, doppie, lunghe, quante };
  }
  /**
   * U-166: pagina scritta a mano per la voce i; '' se va bene, se no il motivo. Un romano tra due vicini in cifre (o il
   * contrario) è quasi sempre un refuso; ai bordi di una sequenza (prefazione in romani, poi cifre) si accetta tutto.
   */
  function controllaPagina(indice: VoceIndice[], i: number, t: string): string {
    if (!/^(\d{1,4}|[ivxlcdm]{1,8})$/i.test(t)) return 'Scrivi la pagina in cifre (es. 35) o in romani (es. xii).';
    const cifre = (p: PaginaStampata) => /^\d+$/.test(String(p)), a = indice[i - 1], b = indice[i + 1];
    return a && b && cifre(a.pagina) === cifre(b.pagina) && cifre(a.pagina) !== cifre(t) ? 'Gli argomenti vicini hanno pagine in ' + (cifre(t) ? 'romani' : 'cifre') + ': scrivila così.' : '';
  }
  // N74.a (31/12): argomento del piano → capitoli, in tutti i libri. Non contano le parole vuote (italiano e inglese) né quelle di sola forma di un
  // libro o di un piano: «Ripasso: DNA» proponeva solo «Ripasso di algebra». Contano le sigle, anche di 2 lettere, e la lettera che distingue («Epatite B»).
  const VUOTE = 'the of and to in on for with from by an or is are how what why when who which as its at into about ripasso ripassare riepilogo capitolo parte lezione unita modulo sezione introduzione quiz review summary chapter part lesson unit module section introduction overview'.split(' ');
  /** Servizio o argomento secondo il titolo («Domande sul DNA», «La domanda»; «è stato», «Lo Stato»): pesano poco, ma non zero. */
  const MEZZE = 'esercizio domanda studio generale argomento esame exercise question study topic exam stato era essere sé'.split(' '), mezza = (w: string) => MEZZE.some(v => stessa(v, w));
  /** Stessa parola a meno della desinenza («enzima/enzimi», «proteica/proteiche», «memory/memories»); «neurone» e «neurosi» no. */
  const stessa = (a: string, b: string) => { const i = comune(a, b), f = /^([aeioy]|h[ei]|e?s|ies)?$/; return a === b || i > 2 && f.test(a.slice(i)) && f.test(b.slice(i)); };
  const comune = (a: string, b: string) => { let i = 0; while (i < a.length && a[i] === b[i]) i++; return i; };
  /** Grafia comune a italiano e inglese: «sintesi/synthesis», «ipotesi/hypothesis», «psicologia/psychology». */
  const grafia = (w: string) => w.replace(/y/g, 'i').replace(/ph/g, 'f').replace(/([tcr])h/g, '$1').replace(/^h/, '').replace(/k/g, 'c');
  /** Parole piene. Sigla uguale a una parola vuota («AI») o lettera sola («B»): solo se maiuscola in un titolo che non lo è tutto, con un # davanti. */
  const piene = (t: string) => { const alto = / /.test(t.trim()) && t === t.toUpperCase();
    return [...new Set((t.replace(/ · L\d.*$|\p{L}{1,5}['’](?=\p{L}\p{L})/gu, ' ').match(/\p{L}[\p{L}\d]*|\d{3,}/gu) || []).flatMap((w, i) => { const n = norm(w), una = n.length < 2, vuota = Locale.STOP.has(n) || VUOTE.some(v => stessa(v, n));
      return !una && !vuota || mezza(w.toLowerCase()) ? [n] : !alto && w === w.toUpperCase() && !(una && vuota && !i) ? ['#' + n] : []; }))]; };
  /** I capitoli dal più vicino: prima il titolo identico, poi chi ha tutte le parole dell'argomento (o è fatto solo di parole sue, almeno due), poi gli altri.
   *  `sicuro` = titolo identico (tolti numero, maiuscole, accenti e punteggiatura) e unico in tutti i libri. Vale metà una parola simile o una sigla
   *  dalle iniziali («CNS» → «Central Nervous System»). */
  function vicini(argomento: string, ls: LibroRec[]): { sicuro: boolean; v: { l: LibroRec; i: number }[] } {
    const nudo = (t: string) => norm(t).replace(/^[\s\d.]+|[^\p{L}\d]+/gu, ' ').trim(), a = piene(argomento), t = nudo(argomento), sigle: string[] = (argomento.match(/\p{Lu}{3,}/gu) || []).map(norm);
    const c = ls.flatMap(l => (l.indice || []).map((x, i) => ({ l, i, p: piene(x.capitolo), u: nudo(x.capitolo) === t, s: 0, g: 0 })));
    const piena = a.map(w => !mezza(w) && w !== 'se'), servono = piena.filter(Boolean).length || a.length;   // «Domande sul DNA»: basta «DNA»; «La domanda»: serve lei
    const peso = a.map((w, k) => (piena[k] ? 1 : .3) * Math.log(1 + c.length / (c.filter(x => x.p.some(y => stessa(y, w))).length || 1)));
    const simili = (x: string, w: string) => { const y = grafia(x), z = grafia(w), k = comune(y, z), m = Math.min(y.length, z.length); return k > 3 && (k === m || k > 4 && k / m >= .7); };
    for (const x of c) { let n = 0, m = 0; const iniz = x.p.map(w => w[0]).join('');
      a.forEach((w, k) => { if (x.p.some(y => stessa(y, w))) { m++; if (piena[k] || servono === a.length) n++; x.s += peso[k] * (x.p.includes(w) ? 1 : .98); } else if (x.p.some(y => simili(y, w)) || sigle.includes(w) && iniz.includes(w)) x.s += peso[k] / 2; });
      x.g = x.u ? 2 : +(n > 0 && (n === servono || m > 1 && m === x.p.length)); }
    const v = c.filter(x => x.s || x.u).sort((x, y) => y.g - x.g || y.s - x.s || x.p.length - y.p.length);
    return { sicuro: !!v[0] && v[0].u && !(v[1] && v[1].u), v };
  }
  return { scegli, vicini, daTesto, fine, vecchio, controlla, controllaPagina };
})();
