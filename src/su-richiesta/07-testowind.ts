// =====================================================================
// 07-testowind.ts — il testo della spiegazione di Wind (22/12, notte; scheda di B «personalità e dettatura»). Chunk testo-wind.js, si carica con
// la lezione. Modulo PURO tranne `conCarattere` (registro e avviso): niente DOM, niente Stato, niente rete.
// - PRIMA della chiamata: `prompt` (uscito da 07-lezione.ts) con i passaggi veri del libro sui concetti già spiegati, i simboli già nominati,
//   cosa lo studente sa già e i punti delicati che c'entrano con queste pagine. Scelte tutte a 0 token.
// - DOPO: `ripulisci`, a 0 token: via le frasi su ciò che le pagine non dicono, numeri di formula, glosse uguali alla parola, lettere di un altro
//   alfabeto dentro una parola; ogni citazione tra «…» si controlla sulla sua pagina (⭐ prima si ripara, poi si toglie).
// ⭐ universalità: regole sulla lingua, sulla struttura di un libro e sulla forma della frase, mai parole di una materia.
// =====================================================================
type PagTW = { n: number; s: string; testo: string };   // n = pagina PDF assoluta, s = etichetta stampata

const TestoWind = (() => {
  const CIT = /\[pp?\.\s*[0-9ivxlcdm][^\]]*\]/gi;
  const paragrafi = (t: string) => String(t || '').split(/\n\s*\n/).map(x => x.trim()).filter(Boolean);
  const M = (x: string) => x.replace(/^([«"“*(]*)(\p{Ll})/u, (_, a: string, b: string) => a + b.toUpperCase());
  /** Frasi di un paragrafo: non si spezza dopo un'abbreviazione né dentro [p. N]; la pagina che segue il punto resta con la sua frase. */
  const frasi = (p: string) => p.split(/(?<=(?<!(?:^|[^\p{L}])(?:\p{L}{1,2}|[Ff]ig|[Cc]ap|[Pp]rof|[Dd]ott))[.!?…][»"”)*]*|[.!?…]\s*\[[^\]]*\])\s+(?=[\p{Lu}«"“*])/u);
  const lung = (x: string) => x.replace(CIT, '').split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;
  /** Ogni frase passa da `fa`: '' la toglie, un altro testo la sostituisce. Il paragrafo non resta monco: la pagina [p. N] passa all'ultima frase
   *  rimasta, chi apriva con «però» senza più il suo contrario perde il «però», meno di 4 parole = via. Mai un testo vuoto. */
  function perFrase(testo: string, fa: (f: string, cit: string[]) => string): string {
    const out = paragrafi(testo).map(p => {
      if (/^\W*paragone/i.test(p)) return p;
      const cit = p.match(CIT) || [], fs = frasi(p); let tolta = false;
      const nuove = fs.map(f => { let x = fa(f, f.match(CIT) || cit); if (x && tolta) x = M(x.replace(/^(?:ma|però|tuttavia|comunque|in ogni caso)(?!\p{L}),?\s*/iu, '')); tolta = !x; return x; }).filter(Boolean);
      const s = nuove.join(' '); if (s === fs.join(' ')) return p;
      if (nuove.length < fs.length && lung(s) < 4) return '';
      return cit.length && !s.match(CIT) ? s.replace(/\s*([.!?…]*)$/, ' ' + cit[cit.length - 1] + '$1') : s;
    }).filter(Boolean).join('\n\n');
    return out || testo;
  }

  // ---------- prima della chiamata ----------
  type Prima = { concetto: string; pagine: number[]; testo: string };
  const richiami = (c: string, mie: PagTW[], libro: PagTW[], gia: Prima[]) => IndicePagine.richiami(c, mie, libro, gia, Locale);
  /** Simboli e sigle già nominati nelle schermate prima (una lettera con o senza indice, una lettera greca, una sigla): non si rinominano. Fuori le
   *  parole di una lettera dell'italiano (a, e, è, i, o): nel dubbio si spiega. */
  const simboli = (testi: string[]) => [...new Set((testi.join(' ').replace(CIT, ' ').match(/(?<![\p{L}\p{N}])(?:[Α-Ωα-ω][A-Za-z₀-₉]{0,3}|[b-df-hj-np-zB-DF-HJ-NP-Z][0-9₀-₉]{0,2}|[A-Z][a-z]?[A-Z]+[0-9₀-₉]*)(?![\p{L}\p{N}'’])/gu) || []))].slice(0, 20);
  /** Cosa sa lo studente, dai dati dell'app: solo i concetti che c'entrano con queste pagine. */
  function studente(sa: string[], fragili: string[], testo: string): string {
    const R = IndicePagine.radici(Locale, testo), c = (x: string) => IndicePagine.centra(Locale, x, R);
    const f = fragili.filter(c).slice(0, 4), s = sa.filter(x => !fragili.includes(x) && c(x)).slice(0, 6);
    return (s.length ? ' Lo studente sa già: ' + s.join('; ') + '. Usali senza spiegarli.' : '')
      + (f.length ? ' Punti ancora fragili: ' + f.join('; ') + '. Spiegali con un passaggio in più, senza dire che li ha sbagliati.' : '');
  }
  const italiano = (t: string) => { const w = t.toLowerCase().match(/\p{L}+/gu) || []; return !w.length || w.filter(x => /^(?:il|lo|la|gli|di|che|è|del|della|per|non|sono|con|una?)$/.test(x)).length > .08 * w.length; };
  type Ctx = { concetto: string; istr: string; pagine: string; mie: PagTW[]; gia: Prima[]; altri?: string; sa: string[]; fragili: string[]; linee: string; ric: { p: PagTW; t: string }[]; corr?: CorrLezione[] };
  /** Il prompt della spiegazione; `istr` = livello, `pagine` = testo con le etichette, `coda` = nota sulle figure e carattere. */
  /** L'esempio raccontato da capo in ogni schermata (giudici, 22/12 notte): le frasi già scritte che hanno almeno 3 parole piene in comune con le
   *  pagine di adesso, titoli dei concetti esclusi. Le più vicine, in ordine, al massimo 900 battute. */
  function raccontato(gia: Prima[], mie: PagTW[], concetto: string): string {
    const R = IndicePagine.radici(Locale, mie.map(p => p.testo).join(' ')), T = IndicePagine.radici(Locale, [concetto, ...gia.map(g => g.concetto)].join(' '));
    const v = gia.flatMap(g => g.testo.replace(CIT, '').split(/(?<=[.!?])\s+|\n+/)).map((t, i) => ({ t: t.replace(/\s+([.,;:!?])/g, '$1').trim(), i, n: [...IndicePagine.radici(Locale, t)].filter(x => R.has(x) && !T.has(x)).length }));
    let tot = 0;
    return v.filter(x => x.n > 2).sort((a, b) => b.n - a.n).filter(x => (tot += x.t.length + 1) <= 900).sort((a, b) => a.i - b.i).map(x => x.t).join(' ');
  }
  function prompt(c: Ctx, coda: string): string {
    const testo = c.mie.map(p => p.testo).join(' '), testi = c.gia.map(g => g.testo), sim = simboli(testi), def = Locale.definiti(testi), det = raccontato(c.gia, c.mie, c.concetto);
    return 'Sei Wind, il tutor dell\'app. Spiega il concetto «' + c.concetto + '» ' + c.istr + '.\n'
      + 'Usa SOLO le pagine qui sotto: niente che non ci sia scritto. Ogni paragrafo finisce con la pagina da cui viene, nella forma [p. N] (più pagine: [pp. N-M]). '
      + 'Spiega quello che c\'è: mai frasi su ciò che le pagine non dicono, su figure che non hai o su testo interrotto. «Il libro» e «le pagine» solo quando serve distinguere la fonte. '
      + 'Ogni frase aggiunge un fatto, un passaggio o un esempio: mai frasi che annunciano o ripetono, nemmeno l\'ultima frase di un paragrafo; una domanda viene prima della sua risposta; il ponte tra paragrafi è mezza frase attaccata al contenuto. '
      + 'Prima l\'idea, poi la formula, al massimo 2 simboli nuovi per frase; l\'esempio con i numeri delle pagine prima del caso generale. Se manca la formula, di\' la relazione a parole come le pagine. '
      + 'Scrivi in italiano' + (italiano(testo) ? ', senza termini in altre lingue tra parentesi. ' : '; dei termini tecnici metti l\'originale tra parentesi la prima volta, se è diverso. ')
      + 'I numeri delle formule («(2.4)») non si scrivono. Paragrafi separati da una riga vuota, senza titoli né elenchi. ' + Locale.PREREQ
      + studente(c.sa, c.fragili, c.concetto + ' ' + testo) + (c.altri || '')
      + (c.gia.length ? ' Già spiegati nelle schermate prima: ' + c.gia.map(g => g.concetto).join('; ') + '. Non rispiegarli.' : '')
      + (sim.length ? ' Simboli e sigle già nominati: ' + sim.join(', ') + '. Usali senza rinominarli.' : '')
      + (def.length ? ' Già definiti: ' + def.slice(-20).join(', ') + '. Non ridefinirli.' : '')
      + (c.ric.length ? ' Solo se il ragionamento non regge senza, un richiamo a una cosa già vista: al massimo 20 parole tra «…» copiate dai PASSAGGI GIÀ VISTI, con la loro [p. N].' : ' Non rimandare a pagine che non sono qui sotto.')
      + (c.corr || []).slice(-3).map(x => ' Errore già corretto sul libro: non «' + x.da + '», ma «' + x.a + '».').join('') + c.linee + coda + '\n\n' + c.pagine
      + (det ? '\n\nGIÀ RACCONTATO allo studente (non ridirlo: se la scena o l\'esempio torna, solo la novità, in mezza frase)\n' + det : '')
      + (c.ric.length ? '\n\nPASSAGGI GIÀ VISTI (solo per i richiami, non da spiegare)\n' + c.ric.map(x => '[p. ' + x.p.s + '] ' + x.t).join('\n') : '');
  }

  // ---------- frasi su ciò che non c'è ----------
  const FONTE = '(?:(?:le|queste|tue) pagine|(?:il|questo) (?:libro|testo|brano|capitolo|estratto)|l[\'’]estratto|(?:la|questa) pagina)',
    DOVE = '(?:(?:nel|in quest)[\\p{L}\']* (?:pagin\\p{L}+|libro|testo|brano|estratto)|nell[\'’]estratto)', FIG = '(?:figura|immagine|tabella)',
    DETTO = '(?:spiegat|riportat|indicat|definit|scritt|trattat|precisat|specificat|fornit|present|descritt)\\p{L}*';
  /** Regole di forma (IT): la fonte che «non dice/spiega/riporta…», «nelle pagine non c'è…», chi scrive che «non può spiegare» o «non vede la
   *  figura», il testo che «si interrompe». Le «fonti» storiche e la figura che «non mostra» restano: sono contenuto. */
  const VUOTO = RegExp([
    FONTE + '(?:\\s+(?:qui|che ho|a disposizione|di questa lezione|del libro|(?:fornit|allegat|disponibil)\\p{L}+))*\\s+(?:però\\s+)?non\\s+(?:(?:lo|la|li|le|ne|ci|mi|si|è|sono|viene|vengono)\\s+)*(?:dic|spieg|riport|indic|conten|contien|specific|precis|mostr|forni|approfond|tratt|descriv|definisc|chiari|bast|parl|elenc|danno|dà|entra|svilupp|c[\'’]è)',
    DOVE + '[^,;.]{0,30}\\s+non\\s+(?:c[\'’]è|ci sono|si (?:trov|dic|spieg|parl)|compar|(?:è|sono|viene|vengono)\\s+' + DETTO + ')',
    'qui\\s+non\\s+(?:(?:si|viene|vengono|è)\\s+)?(?:dic|dett|spieg|riport|parl|tratt[aio]|approfond|specific|precis)',   // «qui non c'è attrito», «qui il farmaco non è indicato» sono contenuto
    'non\\s+(?:è|sono|viene|vengono)\\s+' + DETTO + '\\s+(?:' + DOVE + '|dal libro|dalle pagine)', 'non\\s+(?:è|sono|viene|vengono)\\s+(?:spiegat|riportat|trattat|precisat|specificat)\\p{L}*\\s+qui',
    'non\\s+(?:posso|riesco a|sono in grado di)\\s+(?:\\p{L}+\\s+)?(?:spiegar|veder|descriver|approfondir|mostrar|legger|completar|ricostruir)',
    'non\\s+(?:ho|vedo|ricevo)\\s+(?:(?:il|la|le|l[\'’]|quest\\p{L}+)\\s*)?(?:' + FIG + '|pagin|testo)', FIG + '[^,;.]{0,25}\\s(?:che\\s+)?non\\s+(?:vedo|mi\\s|è\\s+(?:stata\\s+)?(?:fornit|allegat|disponibil|visibil))',
    '(?:' + FONTE + '|la frase|il paragrafo)\\s+(?:qui\\s+)?(?:si interromp|si ferma|finisc\\p{L}* qui|è\\s+(?:tagliat|interrott|troncat|incomplet))',
  ].map(x => '(?<!\\p{L})(?:' + x + ')').join('|'), 'iu');
  /** Una frase vuota si toglie; se il vuoto è solo una parte («…cresce, ma le pagine non dicono di quanto»), resta la parte che spiega. */
  function piena(f: string, _cit?: unknown, pagine = ''): string {
    // 23/12 (W-1): dentro «…» parla qualcun altro («non riesco a leggere» del paziente); e una frase che sta quasi tutta nella pagina è del libro
    const m = VUOTO.exec(f.replace(/«[^«»]*»/g, x => '«' + '_'.repeat(x.length - 2) + '»')); if (!m) return f;
    if (pagine) { const p = new Set(parole(pagine)), w = parole(f.replace(CIT, '')).filter(x => x.length > 3); if (w.length > 3 && w.filter(x => p.has(x)).length >= w.length * .7) return f; }
    const cit = (f.match(CIT) || []).join(' '), chiudi = (x: string) => lung(x) >= 4 && !VUOTO.test(x) ? M(x.replace(CIT, '').trim().replace(/[\s,;:.]+$/, '')) + (cit ? ' ' + cit : '') + '.' : '';
    if (/^\W*(?:anche se|benché|sebbene)(?!\p{L})/iu.test(f)) { const k = f.indexOf(',', m.index + m[0].length); return k < 0 ? '' : chiudi(f.slice(k + 1)); }
    const t = /^(.*?)(?:\s*[;—–(]\s*|,?\s+(?:ma|però|anche se|benché|sebbene)\s+)(?:[^\s,;]+\s+){0,3}$/iu.exec(f.slice(0, m.index));
    return t ? chiudi(t[1]) : '';
  }

  // ---------- citazioni «…» ----------
  const parole = (x: string) => x.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/-\s*\n\s*/g, '').match(/[\p{L}\p{N}]+/gu) || [];
  const intere = (cit: string[]) => cit.flatMap(c => c.replace(/^\[pp?\.\s*|\]$/gi, '').split(/\s*[-–,]\s*/)).map(x => x.toLowerCase());
  const venti = (q: string) => { const w = q.split(/\s+/); return w.length > 20 ? w.slice(0, 20).join(' ') + '…' : q; };
  /** Una citazione di 5 parole o più vale se è nella pagina citata, parola per parola; altrimenti si mette il tratto vero (Locale.trattoFonte); senza,
   *  un richiamo (pagina fuori dalla schermata) cade con la sua frase e nelle altre vanno via le virgolette. Al massimo 20 parole. */
  function citata(f: string, cit: string[], pag: PagTW[], oltre: Set<string>): string {
    const e = intere(cit), da = pag.findIndex(p => p.s.toLowerCase() === e[0]), a = e[1] ? pag.findIndex(p => p.s.toLowerCase() === e[1]) : da;
    const testo = da < 0 ? '' : pag.slice(da, Math.max(da, a) + 1).map(p => p.testo).join('\n'), piano = ' ' + parole(testo).join(' ') + ' ';
    let falsa = false;
    const x = f.replace(/«([^«»]+)»/g, (tutto, q: string) => {
      const w = parole(q); if (w.length < 5 || !e.length) return tutto;
      if (testo && q.split('…').every(z => piano.includes(' ' + parole(z).join(' ') + ' ') || !parole(z).length)) return '«' + venti(q) + '»';
      const t = testo && Locale.trattoFonte(q, testo); if (t) return '«' + venti(t) + '»';
      falsa = true; return q;
    });
    return falsa && e.some(y => oltre.has(y)) ? '' : x;
  }

  /** Tutto il controllo dopo la risposta, 0 token. `pag` = pagine che Wind ha visto; `oltre` = etichette dei soli richiami. */
  const ripulisci = (testo: string, pag: PagTW[], oltre: string[] = [], prima: string[] = []): string => {
    const o = new Set(oltre.map(x => x.toLowerCase())), tutte = pag.map(p => p.testo).join('\n');
    return perFrase(Numeri.senzaNumFormula(Numeri.glosse(Numeri.lettere(Locale.nonDalLibro(testo, Locale.definiti(prima)) || testo))), (f, cit) => { const x = piena(f, cit, tutte); return x && !Numeri.conversione(x, tutte) && citata(x, cit, pag, o) || ''; });
  };
  /** Le frasi con i numeri che le pagine non hanno, via (Numeri.fedele dice quali). */
  function senzaNumeri(testo: string, fonti: string, pag: PagTW[]): string {
    for (let k = 0; k < 3; k++) {
      const m = /^numeri non nelle pagine: (.*)$/.exec(Numeri.fedele(testo, fonti, pag)); if (!m) break;
      const re = RegExp('(?<![\\p{L}\\p{N}]|\\d[.,])(?:' + m[1].split(', ').map(x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![\\p{N}]|[.,]\\d)', 'u');
      testo = perFrase(testo, f => re.test(f.replace(CIT, '')) ? '' : f);
    }
    return testo;
  }
  /** (P) 20/12, rifatta il 22/12 notte: se il testo non passa Numeri.fedele, UNA nuova chiamata CON il carattere che dice cosa correggere (prima senza
   *  carattere, e la seconda non si ricontrollava). Se neanche la seconda passa resta la migliore delle due, senza le frasi con i numeri inventati. */
  async function conCarattere<T extends { testo: string }>(pag: PagTW[], f: (car: string) => Promise<T>): Promise<T> {
    const fonti = pag.map(p => p.testo).join('\n'), car = carattereWind('lezione'), a = await f(car), m = Numeri.fedele(a.testo, fonti, pag);
    if (!m || !a.testo) return a;
    Registro.errore('lezione', Error('carattere: ' + m), 'avviso', ['spiegazione riscritta']);
    avviso('Wind riscrive la spiegazione più fedele al libro…');   // il testo a schermo ricomincia: si dice perché
    const b = await f(car + '\nLa versione di prima aveva ' + m + '. Riscrivila con lo stesso carattere: solo i numeri scritti nelle pagine, con la loro unità, ogni paragrafo con la sua [p. N].').catch(() => null);
    if (b && b.testo && !Numeri.fedele(b.testo, fonti, pag)) return b;
    const p = [b, a].filter(x => x && x.testo).map(x => { const t = senzaNumeri(x!.testo, fonti, pag); return { ...x!, testo: t, q: t.length / x!.testo.length }; });
    return p.length > 1 && p[1].q > p[0].q + .1 ? p[1] : p[0];
  }
  const ISTR: Record<LivelloLezione, string> = {
    breve: 'in modo semplice: parole di tutti i giorni, un esempio concreto, 3-4 paragrafi brevi (1.000-1.400 battute); chiudi con un paragrafo «Qui lascio fuori: …» che dice cosa semplifichi',
    media: 'in 4-6 paragrafi (1.800-2.300 battute), con il ragionamento passo passo',
    // 24 (banco R2: Dettagliato lungo come Medio, «troppo» sul materiale scarno): diverso nel contenuto, non nelle parole
    dettagliata: 'in modo approfondito, 6-9 paragrafi (al massimo 3.800 battute): per ogni passaggio il perché (il meccanismo), le eccezioni o i casi limite e i collegamenti con gli altri concetti delle pagine, cioè quello che una spiegazione di base salta; se le pagine dicono poco, resta più breve invece di ripetere',
  };
  /** 18 (banco L6: 2 dei 3 paragrafi infedeli dicevano «il testo si interrompe» col seguito nella pagina dopo): l'ultima pagina della
   *  schermata finisce senza punteggiatura finale → l'inizio della pagina dopo della lezione fino alla prima frase chiusa (al più 800
   *  battute); la prima comincia con la minuscola → la fine della pagina prima (600). Regola sulla struttura di un libro qualsiasi. */
  function bordi(p: PagTW[], t: PagTW[]): string {
    const riga = (x: PagTW) => x.testo.replace(/\s+/g, ' ').trim(), a = p[0], z = p[p.length - 1];
    const prima = t.find(x => x.n === a.n - 1), dopo = t.find(x => x.n === z.n + 1);
    let out = '';
    if (prima && /^\p{Ll}/u.test(riga(a))) out += '\n\n[p. ' + prima.s + ', solo la fine: il discorso comincia qui]\n' + riga(prima).slice(-600);
    if (dopo && !/[.!?…:;»"”)\]]$/.test(riga(z))) { const d = riga(dopo), k = d.search(/[.!?…](\s|$)/); out += '\n\n[p. ' + dopo.s + ', solo l\'inizio: il discorso continua qui]\n' + d.slice(0, k >= 0 && k < 800 ? k + 1 : 800); }
    return out;
  }
  return { ISTR, bordi, parole, frasi, richiami, raccontato, simboli, studente, prompt, perFrase, piena, citata, ripulisci, senzaNumeri, conCarattere };
})();
