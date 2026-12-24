// 07-rubrica.ts — punti chiave cercati in una risposta scritta a parole: risposta aperta del quiz e «Confronta» del richiamo, una funzione sola.
// 24/12: uscita da 07-locale.ts (app.js la portava a ogni avvio). Ospite di studio-verifica.js: la caricano il quiz che ha domande aperte e «Confronta». Test: test/rubrica.py.
const Rubrica = (() => {
  const { n2, STOP, radice } = Locale;
  /** Negazioni, in italiano e in inglese («né» con l'accento: «ne» è un pronome; «non solo» e «not only» non negano), e parole che aprono un'altra frase. */
  const NEGA = /(?<!\p{L})(?:(?:non|not)(?! (?:solo|soltanto|only)(?!\p{L}))|n[éè]|mai|nessun[oa]?|niente|nulla|senza|no|never|none|neither|nor|without|cannot|\p{L}+n't)(?!\p{L})/iu;
  const FRASI = /[;:!?\n]|\.(?!\d)|,(?!\d)|(?<!\p{L})(?:ed?|ma|però|mentre|perché|poiché|quindi|and|but|while|whereas|because|so)(?!\p{L}|\s*[-+]?\d)/iu;
  /** Forma da confrontare per sigle e numeri: H₂O = H2O, 7,4 = 7.4, 1.500 = 1500, p<0,05 = p < 0.05. */
  const segni = (t: string) => t.normalize('NFKC').toLowerCase().replace(/[−–]/g, '-').replace(/[’ʼ]/g, "'").replace(/(\d)[.,](?=\d{3}(?!\d))/g, '$1').replace(/(\d),(?=\d)/g, '$1.').replace(/\s*([<>=≤≥→])\s*/g, ' $1 ');
  const numeri = (t: string): string[] => t.match(/(?<![\p{L}\d.])[-+]?\d+(?:\.\d+)?/gu) || [];
  /** Valuta una risposta aperta su una rubrica di punti chiave (sovrapposizione delle radici, pesata IDF tipo BM25). 24/12: un punto di sole sigle o numeri si cerca per intero;
   *  se la frase che ne parla di più ha un altro numero, o una negazione in più o in meno, il punto non è trovato. */
  function valuta(testo: string, punti: string[]): { punteggio: number; coperti: string[]; mancanti: string[] } {
    const parole = (t: string) => n2(t).split(/\W+/).filter(w => w.length > 3 && !STOP.has(w)).map(radice);
    const r = new Set(parole(testo)), T = segni(testo), frasi = T.split(FRASI).map(f => ({ f, w: new Set(parole(f)) })), docs = punti.map(p => new Set(parole(p)));
    const df = new Map<string, number>(); docs.forEach(d => d.forEach(w => df.set(w, (df.get(w) || 0) + 1)));
    const idf = (w: string) => Math.log(1 + (punti.length - (df.get(w) || 0) + 0.5) / ((df.get(w) || 0) + 0.5));
    const coperti: string[] = [], mancanti: string[] = [];
    punti.forEach((p, i) => {
      const ws = Array.from(docs[i]), P = segni(p);
      if (!ws.length) {   // con < > = → conta l'ordine
        const pezzi = (t: string) => t.split(/[\s,;:!?()«»"]+/).map(w => w.replace(/\.$/, '')).filter(Boolean), q = pezzi(P).filter(w => !STOP.has(w)), t = pezzi(T);
        (q.length && (/[<>=≤≥→]/.test(P) ? (' ' + t.join(' ') + ' ').includes(' ' + q.join(' ') + ' ') : q.every(w => t.includes(w))) ? coperti : mancanti).push(p); return;
      }
      const tot = ws.reduce((s, w) => s + idf(w), 0), ok = ws.filter(w => r.has(w)).reduce((s, w) => s + idf(w), 0);
      const peso = frasi.map(x => ws.reduce((s, w) => s + (x.w.has(w) ? idf(w) : 0), 0)), max = Math.max(...peso), np = numeri(P);
      const diversa = max > 0 && frasi.some((x, k) => { if (peso[k] < max) return false; const n = numeri(x.f); return NEGA.test(x.f) !== NEGA.test(P) || n.length > 0 && np.some(y => !n.includes(y)); });
      (tot && ok / tot >= 0.5 && !diversa ? coperti : mancanti).push(p);
    });
    return { punteggio: punti.length ? coperti.length / punti.length : 0, coperti, mancanti };
  }
  return { valuta };
})();
