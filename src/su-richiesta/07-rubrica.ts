// 07-rubrica.ts — punti chiave cercati in una risposta scritta a parole: risposta aperta del quiz e «Confronta» del richiamo, una funzione sola.
// 24/12: uscita da 07-locale.ts (app.js la portava a ogni avvio). Ospite di studio-verifica.js: la caricano il quiz che ha domande aperte e «Confronta». Test: test/rubrica.py.
const Rubrica = (() => {
  const { n2, STOP, radice } = Locale;
  /** Negazioni, in italiano e in inglese («né» con l'accento: «ne» è un pronome; «non solo» e «not only» non negano), e parole che aprono un'altra frase. */
  const NEGA = /(?<!\p{L})(?:(?:non|not)(?! (?:solo|soltanto|only)(?!\p{L}))|n[éè]|mai|nessun[oa]?|niente|nulla|senza|no|never|none|neither|nor|without|cannot|\p{L}+n't)(?!\p{L})/iu;
  const FRASI = /[;:!?\n]|\.(?!\d)|,(?!\d)|(?<!\p{L})(?:ed?|ma|però|mentre|perché|poiché|quindi|and|but|while|whereas|because|so)(?!\p{L}|\s*[-+]?\d)/iu;
  /** Contrari della lingua, IT ed EN, mai di una materia: se il punto sta da una parte sola, la frase che ne parla non può stare solo dall'altra. */
  const CONTRARI = [['aument|cresc|increment|sal(?:e|ir|gon)|innalz|acceler|increas|ris(?:e|es|ing)(?!\\p{L})|grow', 'diminu|ridu[cz]|cal(?:a|ano|are|o)(?!\\p{L})|abbass|scend|rallent|decreas|reduc|falls?(?!\\p{L})|fell|lower|slow'],
    ['attiv(?!it|ist)|stimol|activat|stimulat', 'inib|blocc|inattiv|disattiv|inhibit|block|inactivat'], ['(?:sopra|above)(?!\\p{L})', '(?:sotto|below|under)(?!\\p{L})'], ['dentro|intern(?:[oaei]|al)(?!\\p{L})|inside', 'fuori|estern[oaei](?!\\p{L})|external(?!\\p{L})|outside'],
    ['almeno|at least', 'al massimo|al più|at most'], ['prima (?:d|che)|before', 'dopo|after']].map(c => c.map(x => RegExp('(?<!\\p{L})(?:' + x + ')', 'giu')));
  const quante = (x: RegExp, t: string) => (t.match(x) || []).length;
  /** «reversibile» e «irreversibile», «iper-» e «ipo-»: la stessa radice col prefisso che la rovescia («valid» e «invali»: la radice di una parola lunga perde una lettera in più). */
  const rovescia = (a: string, b: string) => [a, a.length > 4 ? a.slice(0, -1) : a].some(y => b.endsWith(y) && /^(?:i[nmrl]|dis|un)$/.test(b.slice(0, -y.length))) || /^(?:iper|hyper)/.test(a) && a.replace(/^(iper|hyper)/, x => x === 'iper' ? 'ipo' : 'hypo') === b;
  /** «Tre poteri»: il numero a parole che apre una frase si legge anche con la maiuscola. Altrove la maiuscola è un nome («Otto Hahn», «i Mille»). In apertura, se segue un altro nome,
   *  è un numero solo quando nell'altro testo quel nome ne ha davanti uno diverso: «Tre Stati» e «Due Stati» sì, «Otto Hahn» e «Hahn» no. */
  const minuscolo = (t: string, altro: string) => t.replace(/(?<=(?:^|[.!?:;\n])[^\p{L}]*)\p{Lu}\p{Ll}+(?=[-\p{L}]*(?:\s+(\p{Lu}\p{Ll}+|v[ao]n\s))?)/gu, (y, nome?: string) => {
    const z = y.toLowerCase(), x = nome && altro.toLowerCase().match(RegExp('([\\p{L}\\d]+)\\s+' + nome.toLowerCase(), 'u'))?.[1];
    return z.search(Numeri.LETTERE) || nome && (!x || x === z || !/^\d/.test(x) && x.search(Numeri.LETTERE)) ? y : z; });
  /** Forma da confrontare per sigle e numeri: H₂O = H2O, 7,4 = 7.4, 1.500 = 1500, p<0,05 = p < 0.05, «quattro» = 4 (non «una», che è un articolo). */
  const segni = (t: string, altro: string) => minuscolo(t, altro).replace(Numeri.LETTERE, y => { const n = Numeri.inCifre(y); return n === '1' || y === 'mila' ? y : n; }).normalize('NFKC').replace(/[−–]/g, '-').replace(/[’ʼ]/g, "'").replace(/(\d)[.,](?=\d{3}(?!\d))/g, '$1').replace(/(\d),(?=\d)/g, '$1.').replace(/\s*([<>=≤≥→])\s*/g, ' $1 ');
  const numeri = (t: string): string[] => t.match(/(?<![\p{L}\d.])[-+]?\d+(?:\.\d+)?/gu) || [];
  /** L'unità scritta dopo il numero `n`, se è nota (Problemi, quiz-problemi.js: senza, le unità non si guardano). */
  const unita = (t: string, n: string) => typeof Problemi === 'undefined' ? [] : Array.from(t.matchAll(/(?<![\p{L}\d.])([-+]?\d+(?:\.\d+)?)\s*([%°\p{L}µ][^\s,;:!?()]*)/gu)).filter(m => m[1] === n).map(m => { const u = m[2].replace(/\.$/, ''), q = Problemi.nota_(u); return q ? u.toLowerCase() + '|' + q.d + '|' + q.f + '|' + q.o : ''; }).filter(Boolean);
  const stessa = (a: string, b: string) => { const [x, y] = [a, b].map(u => u.split('|')); return x[0] === y[0] || x.slice(1).join() === y.slice(1).join(); };   // «ML» e «mL», «mg» e «milligrammi»
  /** Valuta una risposta aperta su una rubrica di punti chiave (sovrapposizione delle radici, pesata IDF tipo BM25). 24/12: un punto di sole sigle o numeri si cerca per intero;
   *  se la frase che ne parla di più ha un altro numero, un'altra unità, il contrario, o una negazione in più o in meno, il punto non è trovato. */
  function valuta(testo: string, punti: string[]): { punteggio: number; coperti: string[]; mancanti: string[] } {
    const parole = (t: string) => n2(t).split(/\W+/).filter(w => w.length > 3 && !STOP.has(w)).map(radice);
    const T = segni(testo, punti.join('\n')), r = new Set(parole(T)), PS = punti.map(p => segni(p, testo)), frasi = T.split(FRASI).map(f => ({ f, w: new Set(parole(f)) })), docs = PS.map(p => new Set(parole(p)));
    const df = new Map<string, number>(); docs.forEach(d => d.forEach(w => df.set(w, (df.get(w) || 0) + 1)));
    const idf = (w: string) => Math.log(1 + (punti.length - (df.get(w) || 0) + 0.5) / ((df.get(w) || 0) + 0.5));
    const coperti: string[] = [], mancanti: string[] = [];
    punti.forEach((p, i) => {
      const ws = Array.from(docs[i]), P = PS[i];
      if (!ws.length) {   // con < > = → conta l'ordine
        const pezzi = (t: string) => t.toLowerCase().split(/[\s,;:!?()«»"]+/).map(w => w.replace(/\.$/, '')).filter(Boolean), q = pezzi(P).filter(w => !STOP.has(w)), t = pezzi(T);
        (q.length && (/[<>=≤≥→]/.test(P) ? (' ' + t.join(' ') + ' ').includes(' ' + q.join(' ') + ' ') : q.every(w => t.includes(w))) ? coperti : mancanti).push(p); return;
      }
      const tot = ws.reduce((s, w) => s + idf(w), 0), ok = ws.filter(w => r.has(w)).reduce((s, w) => s + idf(w), 0);
      const peso = frasi.map(x => ws.reduce((s, w) => s + (x.w.has(w) ? idf(w) : 0), 0)), max = Math.max(...peso), np = numeri(P);
      const diversa = max > 0 && frasi.some((x, k) => { if (peso[k] < max) return false; const n = numeri(x.f); return NEGA.test(x.f) !== NEGA.test(P) || n.length > 0 && np.some(y => !n.includes(y))
        || np.some(y => { const a = unita(P, y), b = unita(x.f, y); return !!a.length && !!b.length && !a.some(u => b.some(v => stessa(u, v))); })
        || CONTRARI.some(([a, b]) => { const [pa, pb, fa, fb] = [quante(a, P), quante(b, P), quante(a, x.f), quante(b, x.f)]; return pa && pb ? fa + fb > 1 && !(fa && fb) : pa ? !fa && !!fb : !!pb && !fb && !!fa; })
        || ws.some(a => !x.w.has(a) && Array.from(x.w).some(b => !docs[i].has(b) && (rovescia(a, b) || rovescia(b, a)))); });
      (tot && ok / tot >= 0.5 && !diversa ? coperti : mancanti).push(p);
    });
    return { punteggio: punti.length ? coperti.length / punti.length : 0, coperti, mancanti };
  }
  return { valuta };
})();
