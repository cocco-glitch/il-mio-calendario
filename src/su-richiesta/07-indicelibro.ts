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
  /** Voci di un gruppo di pagine; «numerata» = la riga comincia davvero col numero (non è un progressivo). */
  function righeDi(pagine: string[]): Riga[] {
    const out: Riga[] = [];
    for (const t of pagine) {
      const v = Pianificatore.righeIndice(t, false, true).filter(x => x.pagina != null);
      if (v.length < 3) continue;
      const righe = t.split(/\r?\n/).map(r => r.replace(/\s+/g, ' ').trim());
      const pag = v.map(x => ({ ...x, pagina: x.pagina!, numerata: righe.some(r => { const i = r.indexOf(x.titolo.slice(0, 8)); return i > 0 && new RegExp('(^|\\s|§)' + esc(x.num) + '[.)]?\\s*[-–—:]?\\s*$', 'i').test(r.slice(0, i)); }) }));
      if (!pag.some(x => x.numerata) && sale(pag) < 0.75) continue;   // pagina d'indice analitico: parole in ordine alfabetico
      out.push(...pag);
    }
    return out;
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
    if (conNum && num.length * 2 >= v.length) v = num;
    const visti = new Set<string>();
    v = v.filter(x => { const k = conNum ? x.num : x.num + '|' + x.titolo + '|' + x.pagina; if (visti.has(k)) return false; visti.add(k); return true; });
    if (conNum) {
      const ar = v.filter(x => arabo(x.num));
      if (ar.length >= 3) v = ar.filter(x => !ar.some(y => y.num.startsWith(x.num + '.')))
        .map((x, i) => ({ x, i })).sort((a, b) => confronta(a.x.num, b.x.num) || a.i - b.i).map(o => o.x);
    }
    return v.map(x => ({ capitolo: (x.num + ' ' + x.titolo).trim(), pagina: x.pagina }));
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
  function controlla(indice: VoceIndice[]): { dubbie: Set<number>; mancanti: string[]; doppie: Set<number> } {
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
    return { dubbie, mancanti, doppie };
  }
  return { scegli, daTesto, fine, vecchio, controlla };
})();
