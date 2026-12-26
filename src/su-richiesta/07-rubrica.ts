// 07-rubrica.ts — punti chiave cercati in una risposta scritta a parole: risposta aperta del quiz e «Confronta» del richiamo, una funzione sola.
// 24/12: uscita da 07-locale.ts (app.js la portava a ogni avvio). Ospite di studio-verifica.js: la caricano il quiz che ha domande aperte e «Confronta». Test: test/rubrica.py.
const Rubrica = (() => {
  const { n2, STOP, radice } = Locale;
  /** Negazioni, in italiano e in inglese («né» con l'accento: «ne» è un pronome; «non solo» e «not only» non negano), e parole che aprono un'altra frase. */
  const NEGA = /(?<!\p{L})(?:(?:non|not)(?! (?:solo|soltanto|only)(?!\p{L}))|n[éè]|mai|nessun[oa]?|niente|nulla|senza|no|never|none|neither|nor|without|cannot|fals[oa] che|false that|priv[oaie] d[ei]\p{L}*|devoid of|\p{L}+n't)(?!\p{L})/iu;
  /** Quante negazioni: in italiano «non … mai», «non … nessuno» ne fanno una sola; «non è vero che non» ne fa due. «senza ripasso» conta solo se l'altro testo parla di quella cosa. */
  const nega = (t: string, o: string) => { const x = t.toLowerCase().match(RegExp(NEGA.source, 'giu')) || [], forti = x.filter(y => /^(?:non|not|cannot|fals.*|pri.*|dev.*)$|n't$/.test(y)).length, senza = x.filter(y => /^(?:senza|without)$/.test(y)).length;
    const conta = /(?<!\p{L})(?:senza|without)(?!\p{L})/iu.test(o) || piene(t.toLowerCase().split(/(?<!\p{L})(?:senza|without)(?!\p{L})/u).slice(1).join(' ')).slice(0, 1).some(y => piene(o).some(q => uguale(q.w, y.w))); return (conta ? senza : 0) + (forti || +(x.length > senza)); };
  const FRASI = /[;:!?\n]|\.(?!\d)|,(?!\d)|(?<!\p{L})(?:ed?|ma|però|mentre|perché|poiché|quindi|and|but|while|whereas|because|so)(?!\p{L}|\s*[-+]?\d)/iu;
  /** Contrari della lingua, IT ed EN, mai di una materia: se il punto sta da una parte sola, la frase che ne parla non può stare solo dall'altra. Due parole dalla stessa parte valgono come sinonimi. */
  const CONTRARI = [['aument|cresc|cresciu|increment|sal(?:e|ir|gon|it)|alz|innalz|acceler|increas|rais|ris(?:e|es|ing)(?!\\p{L})|rose(?!\\p{L})|grow|grew|up(?!\\p{L})', 'diminu|ridu[cz]|ridott|cal(?:a|ano|are|o|at[oaei])(?!\\p{L})|abbass|scend|sces|rallent|decreas|reduc|falls?(?!\\p{L})|fell|lower|slow|down(?!\\p{L})'],
    ['attiv(?!it|ist)|stimol|activat|stimulat', 'inib|blocc|inattiv|disattiv|inhibit|block|inactivat'], ['(?:sopra|above)(?!\\p{L})', '(?:sotto|below|under)(?!\\p{L})'], ['dentro|intern(?:[oaei]|al)(?!\\p{L})|inside', 'fuori|estern[oaei](?!\\p{L})|external(?!\\p{L})|outside'],
    ['almeno|at least', 'al massimo|al più|at most'], ['prima (?:d|che)|before', 'dopo|after'], ['entr(?:a|an|ò|at|er)|enter', 'esc[eo]|usc|exit|leav'], ['vin(?:c|s|t)|won(?!\\p{L})|win', 'perd|pers[oaei](?!\\p{L})|los[et]'], ['sinistr|left', 'destr|right'],
    ['molt|maggior(?:anza| parte)|most(?!\\p{L})|many', 'poc|minoranza|few'], ['massim|maxim', 'minim'], ['positiv', 'negativ'], ['apr[eio]|apert|open', 'chiu|clos'], ['veloc|rapid|fast', 'lent|slow']].map(c => c.map(x => RegExp('(?<!\\p{L})(?:' + x + ')', 'giu')));
  const quante = (x: RegExp, t: string) => (t.match(x) || []).length;
  /** «reversibile» e «irreversibile», «utile» e «inutili»: la stessa parola col prefisso che la rovescia; può cambiare l'ultima lettera. */
  const rovescia = (a: string, b: string) => /^(?:i[nmrl]|dis|un|an?)/.test(b) && [1, 2, 3].some(k => /^(?:i[nmrl]|dis|un|an?)$/.test(b.slice(0, k)) && b.length - k > 3 && Math.abs(b.length - k - a.length) < 2 && b.slice(k, -1).startsWith(a.slice(0, -1)));
  type Parola = { w: string; f: string; d: string; r: boolean; c: number };
  /** Parole piene di una frase, nell'ordine: `f` come è scritta, `w` senza accenti, `d` la direzione che ha davanti («dal cuore», «al cuore»), `r` se ha davanti una preposizione, `c` il pezzo di frase (virgole e congiunzioni ne aprono un altro). Fuori articoli, preposizioni e ausiliari; numeri, unità e negazioni si guardano a parte. */
  const VUOTE = new Set('the and was were are been being with from for its this that these those which who has have had will would can could into onto than then there their his her also when where while did does una uno non not never none neither nor without cannot mai niente nulla senza nessun nessuno nessuna dopo prima after before very just quite affatto'.split(' '));
  const piene = (t: string): Parola[] => { let d = '', r = false, num = false, c = 0; const out: Parola[] = [];
    for (const f of t.match(/[\p{L}\d]+|[,;:.!?()\n]/gu) || []) { if (/^(?:[^\p{L}\d]|ed?|ma|mentre|and|but|while)$/iu.test(f)) { c++; continue; }
      const w = n2(f), v = /^(?:da|dal|dallo|dalla|dall|dai|dagli|dalle|from|by)$/.test(w) ? 'da' : /^(?:al|allo|alla|all|ai|agli|alle|to|into|verso|towards?)$/.test(w) ? 'a' : '';
      if (/^\d/.test(w) || !w.search(Numeri.LETTERE)) { num = true; continue; }
      if (v || /^(?:a|di|in|con|per|su|tra|fra|d|(?:de|ne|su|co)(?:l|llo|lla|ll|i|gli|lle)|of|with|on|at|for|through)$/.test(w)) { d = v; r = true; } else if (!/^(?:the|an|its|their|il|lo|la|i|gli|le|l|un|una|uno)$/.test(w)) {
        if (w.length > 2 && !STOP.has(w) && !VUOTE.has(w) && !(num && typeof Problemi !== 'undefined' && Problemi.nota_(f))) out.push({ w, f, d, r, c }); d = ''; r = false; }
      num = false; }
    return out; };
  /** Stessa parola in un'altra forma: cambia solo la desinenza («vinse» e «vinta», «attrae» e «attraggono»). «glucosio» e «glucagone», «proteine» e «protoni» no, e nemmeno una parola derivata («media» e «mediana», «norma» e «normale»). */
  const uguale = (a: string, b: string) => { let k = 0; while (k < a.length && a[k] === b[k]) k++; const [x, y] = [a.length - k, b.length - k].sort((p, q) => p - q); 
    return k > 6 || k > 2 && !(!x && /^(?:n[aei]|l[ei]|c[aoi]|che)$/.test((a.length < b.length ? b : a).slice(k))) && (y < (k > 3 ? 4 : 3) || x < 2 && y < 6 || k > 3 && x < 3 && y < 5); };
  const PARAGONE = ['maggior|superior|oltre|greater|higher|larger|above', 'minor|inferior|sotto|less|lower|smaller|below'].map(x => RegExp('^(?:' + x + ')')), lato = (w: string) => [...CONTRARI, PARAGONE].map(c => c.map(x => w.search(x) === 0)), sinonimi = (a: string, b: string) => { const y = lato(b); return lato(a).some((x, i) => x[0] && y[i][0] || x[1] && y[i][1]); };
  /** La risposta dice quasi tutto il punto, ma al posto di una sua parola ne ha un'altra: se sia un sinonimo o il contrario qui non si sa, lo decide lo studente. Torna la frase da mostrare. */
  const ORDINE = 'Le parole ci sono: controlla chi fa che cosa e verso dove.';
  /** «poco fertile» non è «fertile», e nemmeno il contrario netto: si chiede. */
  const POCO = /(?<!\p{L})(?:poc[oa]|scars\p{L}*|raramente|difficilmente|a malapena|poorly|barely|hardly|scarcely|rarely|seldom|little)(?!\p{L})/iu;
  function altra(p: string, t: string, no = ''): string | undefined {
    const P = piene(p), A = piene(t), [u, v] = [p, t].map(x => POCO.exec(x));
    if (v && !u && piene(t.slice(v.index + v[0].length)).slice(0, 1).some(y => P.some(x => uguale(x.w, y.w)))) return 'Tu scrivi «' + v[0] + '», il punto no: vuol dire lo stesso?';
    const vP = P.map(() => -1), vA = A.map(() => -1);
    // una parola per una: prima le identiche, poi le altre forme («lunghezza» non fa trovare «lunga»)
    for (const f of [(a: string, b: string) => a === b, uguale]) P.forEach((x, i) => { const k = vP[i] < 0 ? A.findIndex((y, k) => vA[k] < 0 && f(x.w, y.w)) : -1; if (k >= 0) { vP[i] = k; vA[k] = i; } });
    const vicino = (l: number[], k: number, passo: number) => { for (k += passo; k >= 0 && k < l.length; k += passo) if (l[k] >= 0) return k; return -1; };
    for (const [i, x] of P.entries()) {
      if (vP[i] >= 0 || A.some(y => rovescia(x.w, y.w) || rovescia(y.w, x.w))) continue;   // il prefisso che rovescia l'ha già contato `valuta` con le negazioni
      for (const [k, y] of A.entries()) if (vA[k] < 0 && !sinonimi(x.w, y.w) && !P.some((q, l) => l !== i && uguale(q.w, y.w) && q.w !== x.w && !uguale(q.w, x.w))) {
        const posto = [-1, 1].some(s => { const a = vicino(vP, i, s), b = vicino(vA, k, s); return a >= 0 && b >= 0 && A[b].c === y.c && uguale(P[a].w, A[b].w); });
        let z = 0; while (z < Math.min(x.w.length, y.w.length) && x.w[x.w.length - 1 - z] === y.w[y.w.length - 1 - z]) z++;
        if (posto || z > 5) return 'Il punto dice «' + x.f + '», tu «' + (no && no + ' … ') + y.f + '»: vuol dire lo stesso?';
      }
    }
    if (vP.some(x => x < 0)) return;
    // ci sono tutte: cambia la direzione («dal cuore», «al cuore») o due nomi si sono scambiati di posto intorno al verbo
    for (const x of P) { const l = A.filter(y => uguale(x.w, y.w)); if (x.d && l.every(y => y.d && y.d !== x.d)) return ORDINE; }
    const q = vA.filter(x => x >= 0), f = q.flatMap((x, k) => x === k ? [] : [k]);
    // passivo: «Roma fu sconfitta da Cartagine» non è «Roma sconfisse Cartagine»: chi agisce, nel punto, sta all'inizio
    const z = P.length - 1; if (z > 1 && !P[z].r && A.some((y, k) => vA[k] === z && y.d === 'da')) return ORDINE;
    const Q = A.filter((_, k) => vA[k] >= 0), [g, h] = f;   // le preposizioni restano al loro posto: «nella cellula entra il calcio» sposta tutto il pezzo, non scambia
    if (q.length === P.length && f.length === 2 && h - g > 1 && q[g] === h && q[h] === g && Q[g].r === P[g].r && Q[h].r === P[h].r && !A.some(y => y.d === 'da')) return ORDINE;
  }
  /** «Tre poteri»: il numero a parole che apre una frase si legge anche con la maiuscola. Altrove la maiuscola è un nome («Otto Hahn», «i Mille»). In apertura, se segue un altro nome,
   *  è un numero solo quando nell'altro testo quel nome ne ha davanti uno diverso: «Tre Stati» e «Due Stati» sì, «Otto Hahn» e «Hahn» no. */
  const minuscolo = (t: string, altro: string) => (/\p{Ll}/u.test(t) ? t : t.toLowerCase()).replace(/(?<=(?:^|[.!?:;\n])[^\p{L}]*)\p{Lu}\p{Ll}+(?=[-\p{L}]*(?:\s+(\p{Lu}\p{Ll}+|v[ao]n\s))?)/gu, (y, nome?: string) => {
    const z = y.toLowerCase(), x = nome && [...altro.toLowerCase().matchAll(RegExp('[\\p{L}\\d]+(?=\\s+' + nome.toLowerCase() + ')|(?<=' + nome.toLowerCase() + '[^.;]*\\s(?:sono|erano|are|were)\\s+)[\\p{L}\\d]+(?![\\p{L}\\d]|\\s+\\p{L})', 'gu'))].map(m => m[0]).find(m => /^\d/.test(m) || !m.search(Numeri.LETTERE));
    return z.search(Numeri.LETTERE) || nome && (!x || x === z || /^(?:1\d|20)\d\d$/.test(x) || !/^\d/.test(x) && x.search(Numeri.LETTERE)) ? y : z; });
  /** Forma da confrontare per sigle e numeri: H₂O = H2O, 7,4 = 7.4, 1.500 = 1500, p<0,05 = p < 0.05, «quattro» = 4 (non «una», che è un articolo). */
  const segni = (t: string, altro: string) => minuscolo(t, altro).replace(Numeri.LETTERE, y => { const n = Numeri.inCifre(y); return n === '1' || y === 'mila' ? y : n; }).normalize('NFKC').replace(/[−–]/g, '-').replace(/[’ʼ]/g, "'").replace(/(\d)[.,](?=\d{3}(?!\d))/g, '$1').replace(/(\d),(?=\d)/g, '$1.').replace(/\s*([<>=≤≥→])\s*/g, ' $1 ');
  const numeri = (t: string): string[] => t.match(/(?<![\p{L}\d.])[-+]?\d+(?:\.\d+)?/gu) || [];
  /** L'unità scritta dopo il numero `n`, se è nota (Problemi, quiz-problemi.js: senza, le unità non si guardano). */
  const unita = (t: string, n: string) => typeof Problemi === 'undefined' ? [] :
    Array.from(t.matchAll(/(?<![\p{L}\d.])([-+]?\d+(?:\.\d+)?)\s*(?:(?:milion[ei]|miliard[oi]|[mb]illions?)\s+(?:di\s+|of\s+)?)?([%°\p{L}µ][^\s,;:!?()]*)/gu)).filter(m => m[1] === n).map(m => { const u = m[2].replace(/\.$/, ''), q = Problemi.nota_(u); return q ? u.toLowerCase() + '|' + q.d + '|' + q.f + '|' + q.o : ''; }).filter(Boolean);
  const stessa = (a: string, b: string) => { const [x, y] = [a, b].map(u => u.split('|')); return x[0] === y[0] || x.slice(1).join() === y.slice(1).join(); };   // «ML» e «mL», «mg» e «milligrammi»
  /** Valuta una risposta aperta su una rubrica di punti chiave (sovrapposizione delle radici, pesata IDF tipo BM25). 24/12: un punto di sole sigle o numeri si cerca per intero;
   *  se la frase che ne parla di più ha un altro numero, un'altra unità, il contrario, o una negazione in più o in meno, il punto non è trovato. */
  function valuta(testo: string, punti: string[]): { punteggio: number; coperti: string[]; mancanti: string[]; /** [punto, frase da mostrare]: stanno anche fra i mancanti */ dubbi: [string, string][] } {
    const parole = (t: string) => n2(t).split(/\W+/).filter(w => w.length > 3 && !STOP.has(w)).map(radice);
    const T = segni(testo, punti.join('\n')), r = new Set(parole(T)), PS = punti.map(p => segni(p, testo)), frasi = T.split(FRASI).map(f => ({ f, w: new Set(parole(f)) })), docs = PS.map(p => new Set(parole(p)));
    const df = new Map<string, number>(); docs.forEach(d => d.forEach(w => df.set(w, (df.get(w) || 0) + 1)));
    const idf = (w: string) => Math.log(1 + (punti.length - (df.get(w) || 0) + 0.5) / ((df.get(w) || 0) + 0.5));
    const coperti: string[] = [], mancanti: string[] = [], dubbi: [string, string][] = [];
    punti.forEach((p, i) => {
      const ws = Array.from(docs[i]), P = PS[i];
      if (!ws.length) {   // con < > = → conta l'ordine
        const pezzi = (t: string) => t.toLowerCase().split(/[\s,;:!?()«»"]+/).map(w => w.replace(/\.$/, '')).filter(Boolean), q = pezzi(P).filter(w => !STOP.has(w)), t = pezzi(T);
        (q.length && (/[<>=≤≥→]/.test(P) ? (' ' + t.join(' ') + ' ').includes(' ' + q.join(' ') + ' ') : q.every(w => t.includes(w))) ? coperti : mancanti).push(p); return;
      }
      const tot = ws.reduce((s, w) => s + idf(w), 0), ok = ws.filter(w => r.has(w)).reduce((s, w) => s + idf(w), 0);
      const peso = frasi.map(x => ws.reduce((s, w) => s + (x.w.has(w) ? idf(w) : 0), 0)), max = Math.max(...peso), np = numeri(P);
      let no = '', sola = true; const pp = piene(P), diversa = max > 0 && frasi.some((x, k) => { if (peso[k] < max) return false; const n = numeri(x.f); 
        const xx = piene(x.f), manca = (a: Parola, l: Parola[]) => !l.some(y => y.w === a.w), gira = pp.some(a => manca(a, xx) && xx.some(b => manca(b, pp) && (rovescia(a.w, b.w) || rovescia(b.w, a.w))));
        const dispari = (nega(x.f, P) + nega(P, x.f) + +gira) % 2 > 0; if (dispari && !gira) no = x.f.match(NEGA)?.[0].toLowerCase() || '';
        const altro = n.length > 0 && np.some(y => !n.includes(y))
        || np.some(y => { const a = unita(P, y), b = unita(x.f, y); return !!a.length && !!b.length && !a.some(u => b.some(v => stessa(u, v))); })
        || CONTRARI.some(([a, b]) => { const [pa, pb, fa, fb] = [quante(a, P), quante(b, P), quante(a, x.f), quante(b, x.f)]; return pa && pb ? fa + fb > 1 && !(fa && fb) : pa ? !fa && !!fb : !!pb && !fb && !!fa; }); if (altro) sola = false; return altro || dispari; });
      // «non è raro» per «frequente»: la negazione in più può reggere un contrario, si chiede
      const c = tot && ok / tot >= 0.5 && !diversa, x = c || tot && ok / tot >= 0.5 && no && sola ? altra(P, T, no) : undefined; if (x) dubbi.push([p, x]); (c && !x ? coperti : mancanti).push(p);
    });
    return { punteggio: punti.length ? coperti.length / punti.length : 0, coperti, mancanti, dubbi };
  }
  return { valuta };
})();
