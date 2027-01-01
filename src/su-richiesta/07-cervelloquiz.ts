// =====================================================================
// 07-cervelloquiz.ts — 04/12 motore unico: il «cervello» dei quiz (chunk quiz-cervello.js, caricato al primo uso).
// Scrittura in lotti da LOTTO_DOMANDE (5 opzioni, correzione passo-passo, ew, citazioni), controlli locali (FiltroQuiz.controlla, 07-filtroquiz.ts),
// revisore cieco con un modello diverso, crea/rigeneraTutte/lotto e la generazione dalla coda persistente.
// =====================================================================
/** Collegamenti e problemi non escono da ogni testo (4 coppie chiare, qualcosa da calcolare): dopo 2 lotti senza, il loro posto va a multiple e quelli in coda escono. */
function ripiegoTipi(rip: RichiestaQuiz, domande: DomB[], q: QCreato, o: RichiestaQuiz, passo: (t: string) => void): RichiestaQuiz {
  for (const [t, v, nome] of [['abbinamento', 'vuotiA', 'collegamenti'], ['num', 'vuotiP', 'problemi con calcolo']] as const) {
    if (!chiesteTipo(o, t) || contaTipo(domande, t)) continue;
    const k = contaTipo(q.domande, t); rip = { ...rip, [v]: (rip[v] || 0) + 1 };
    if (rip[v]! >= 2) {
      passo('Da queste pagine non escono ' + nome + ': scrivo multiple al loro posto…');
      rip = { ...rip, nMcq: rip.nMcq + chiesteTipo(rip, t) - k, [CAMPO_TIPO[t]]: k }; q.daRivedere = (q.daRivedere || []).filter(x => tipoQuiz(x.domanda) !== t);
    }
    q.ripresa = rip;
  }
  return rip;
}
const CervelloQuiz = (() => {
  const { n2, parole, limiteTesto, leggi, fontiDi } = (() => { try { return CreaQuiz.interni; } catch { return {} as typeof CreaQuiz.interni; } })(), { controlla, correttaLunga, daTogliere, convergenti, LUNGA, senzaPerche } = (() => { try { return FiltroQuiz; } catch { return {} as typeof FiltroQuiz; } })();   // VM dei test: moduli in ordine alfabetico   // test in VM senza app.js
  type Fonte = { nome: string; id: string; testo: string; pagine: string };
  // 06/12: risposta del revisore e link alla fonte stanno qui (servono solo al cervello; prima in app.js)

  function linkFonte(fonti: Fonte[], f: string): string | undefined {
    const x = fonti.find(y => f && n2(f).includes(n2(y.nome))); if (!x || x.id === 'testo-incollato') return undefined;
    const p = Rimandi.num(f); return 'https://drive.google.com/file/d/' + x.id + '/view' + (p ? '#page=' + p : '');
  }
  /** Lezioni che la memoria ricava dai problemi trovati (così il generatore non li ripete). */
  const LEZIONE: [RegExp, string][] = [
    [/corretta è la più lunga/, 'Scrivi l\'opzione corretta breve quanto i distrattori: mai la più lunga né la più dettagliata.'],
    [/contenuta in un distrattore/, 'Il testo della corretta non deve comparire dentro un distrattore.'],
    [/citazione non trovata/, 'Copia le citazioni carattere per carattere dalle FONTI (stessa punteggiatura), nella lingua della fonte, senza tradurre, riassumere né unire frasi diverse.'],
    [/non digitabile/, 'Nei completamenti solo risposte digitabili da tastiera: niente apici, pedici, ², ·, Δ, π, frecce.'],
    [/4 «perché/, 'Per ogni multipla scrivi esattamente 4 testi in "ew", uno per distrattore, nello stesso ordine.'],
    [/alla cieca|più risposte difendibili/, 'Ogni multipla deve avere UNA sola risposta difendibile secondo la fonte: distrattori chiaramente sbagliati, niente opzioni parzialmente vere.'],
    [/ha completato con/, 'Nei completamenti la frase deve ammettere una sola risposta: aggiungi contesto e metti tra le risposte accettate le varianti corrette.'],
    [/quasi uguale/, 'Varia concetto e formulazione di ogni domanda: niente domande che chiedono la stessa cosa.'],
    [/manca lo spazio/, 'Nei completamenti scrivi «……» nel punto dove va la risposta.'],
    [/troppo corta/, 'La correzione deve avere almeno 4 passaggi: Cosa chiede, Il concetto, i Passaggi, In sintesi.'],
    [/^contenuto:/, 'Controlla ogni affermazione sulla fonte prima di scriverla; niente dati che la fonte non contiene.'],
    [/^italiano:/, 'Rileggi l\'italiano: accordi, accenti (è/e, perché, più), apostrofi e punteggiatura.'],
    [/^parole inglesi/, 'Traduci in italiano i termini inglesi della fonte in domanda e opzioni; in inglese solo citazioni e nomi propri.'],
    [/non corrisponde alla sua opzione/, 'Ogni «ew» spiega proprio il distrattore nella stessa posizione e inizia con l\'opzione tra «».'],
    [/opzioni equivalenti/, 'Ogni opzione dice una cosa diversa: niente stesso valore scritto in due modi né la stessa formula con i termini scambiati.'],
    [/^riferimento al testo/, 'Fatti veri in sé: mai rimandi a testo, capitolo, sezione, tabella o laboratorio.'],
    [/distrattori estremi/, 'Distrattori plausibili, mai estremi o assurdi: la risposta non si deve indovinare senza studiare.'],
    [/formato diverso/, 'La corretta ha lo stesso formato dei distrattori (stessi segni, stessa struttura).'],
    [/spazi da compilare/, 'Cita una frase che contiene la risposta, mai una riga d\'esercizio con «____».'],
  ];
  function impara(problemi: string[], materia: string): void {
    for (const p of problemi) for (const [re, l] of LEZIONE) if (re.test(p)) { MemoriaIA.nota('quiz', 'lezione', l.slice(0, 60), l); if (/^italiano:/.test(p)) MemoriaIA.nota('quiz', 'lezione', 'ita-' + p.slice(9, 60), 'Errore già fatto (' + materia + '): ' + p.slice(9, 160)); }
  }

  const REGOLE = [
    'Adatta il linguaggio, gli esempi e le applicazioni alla materia e alle fonti indicate. Italiano corretto e frasi chiare: traduci i termini tecnici della fonte (es. «Bivariate data» → «dati bivariati», «task» → «compito»); in lingua originale restano solo citazioni e nomi propri.',
    // 11/12 C (variante L): «secondo il testo» e «la fonte» sono già in REGOLA_ARGOMENTO
    'Fatti veri in sé: mai «secondo l\'introduzione», «nel capitolo», «quale esempio viene fornito», «nel lab», «la tabella», «la sezione».',
    // 09/12 notte (giudici v5, economia: «6%», «900 miliardi», «D0/D1» di un grafico presentati come fatti generali): universale, struttura del libro
    'Un valore di un esempio o grafico del libro (D0, «6%») non è un fatto generale: chiedi il concetto o dai i dati nella domanda.',
    'Usa SOLO le informazioni delle FONTI: niente dati, numeri o fatti che non ci sono. Se un calcolo serve, i dati devono essere nel testo della domanda.',
    REGOLA_ARGOMENTO,
    'Multiple (t:"mcq"): 5 opzioni in "o", la CORRETTA È SEMPRE LA PRIMA (verranno mescolate). ' + Locale.REGOLA_LUNGA + ' '
      + 'Ogni distrattore nasce da un errore tipico preciso (formula invertita, unità non convertita, fattore 2, concetti simili confusi, lettura affrettata), plausibile per chi ha studiato poco: '
      + 'mai estremo o assurdo («eliminazione totale», «uso esclusivo», «Solo…»), stesso formato della corretta.',
    'Completamenti (t:"fill", lv:"Completamento"): testo con «……» al posto della risposta; "a" = risposte accettate DIGITABILI da tastiera iPhone (numeri semplici, parole; niente apici, pedici, ², ⁻, ·, Δ, π, →); varianti utili (sinonimi, singolare/plurale, con/senza unità); "show" = risposta da mostrare.',
    'Tipi "lv": Sbarramento (teoria), Applicativo, Trabocchetto, Problema (calcoli), Completamento. Mix adeguato a quanto richiesto.',
    'Correzione "e" = array di passaggi DISCORSIVI (come un tutor che spiega a voce): "Cosa chiede: …", "Il concetto: … (p. 12)", poi "Passaggio 1: …", "Passaggio 2: …" (nei calcoli: formula, formula inversa esplicita, da dove viene OGNI numero, conversioni di unità esplicite, unità fino in fondo), infine "In sintesi: …" (la regola da ricordare). Minimo 4 elementi.',
    '"ew" (solo mcq) = 4 testi, uno per ogni distrattore nello stesso ordine di o[1..4], ognuno inizia con l\'opzione tra «»: perché è sbagliata secondo le FONTI e quale errore di ragionamento c\'è dietro. Per i completamenti "ew" = 1 testo con gli errori più probabili.',
    '"cit" = 1-2 frasi delle FONTI che sostengono la risposta, indicate col loro numero: {"s":12} per la frase ⟨12⟩ (l\'app copia la frase). Almeno una per domanda. "r" = fonte breve (file, pagina).',
    'Niente domande duplicate o quasi uguali tra loro né con quelle elencate come già presenti.',
    // 09/12 (giri v4: 72% delle citazioni nel primo quinto del testo dell\'unità, primacy dei modelli): universale, solo la posizione nel testo
    'Distribuisci le domande su TUTTO il testo delle FONTI, dall\'inizio alla fine: ogni domanda su un fatto diverso, citazioni da parti diverse (non solo dalle prime frasi).',
  ];
  /** 09/12 (collaudo con AI vera: «servono 5 opzioni», «4 perché», «passi» = ~23% delle candidate): forma imposta al fornitore (json_schema;
   *  senza supporto il router ripiega sulla modalità JSON). Citazioni in testa: prima la prova, poi la domanda. */
  function schema(mcq: boolean): object {
    const T = { type: 'string' }, L = (n: number, m?: number) => ({ type: 'array', items: T, minItems: n, ...(m ? { maxItems: m } : {}) });
    const d = mcq ? { o: L(5, 5), e: L(4), ...(senzaPerche() ? {} : { ew: L(4, 4) }) } : { a: L(1), show: T, e: L(4), ew: L(1) };
    return { type: 'object', required: ['domande'], properties: { applicazioni: L(0), domande: { type: 'array', items: { type: 'object', required: ['cit', 'q', ...Object.keys(d)],
      properties: { cit: { type: 'array', minItems: 1, maxItems: 2, items: { type: 'object', required: ['s'], properties: { s: { type: 'integer' } } } }, lv: T, q: T, ...d, r: T, applicazione: T, cat: { type: 'string', enum: ['P', 'R'] } } } } } };
  }
  /** 05/12 (simulazione studente): l'elenco «già presenti» cresceva a ogni lotto (fino a 40 × ~150 caratteri) e sforava il budget
   *  dei modelli gratuiti («testo troppo lungo»). Nel prompt vanno le ultime, accorciate, entro GIA_MAX; i doppioni li ferma comunque
   *  il controllo locale su tutta la banca. */
  const GIA_MAX = 1500;
  function ultimeGia(gia: string[], max = GIA_MAX): string[] {
    const out: string[] = []; let tot = 50;   // 50 = intestazione «DOMANDE GIÀ PRESENTI»
    for (let i = gia.length - 1; i >= 0 && out.length < 40; i--) { const q = gia[i].length > 90 ? gia[i].slice(0, 89) + '…' : gia[i]; if (tot + q.length + 3 > max) break; out.unshift(q); tot += q.length + 3; }
    return out;
  }
  function msgGenera(o: { argomento: string; materia: string; cosa: string; extra: string; categoria?: CategoriaQ }, fonti: Fonte[], nMcq: number, nFill: number, gia: string[], applicazioni: string[], feedback = '', fatti = ''): { role: string; content: string }[] {
    // 10/12 variante B «fatti ancorati»: al posto delle FONTI il blocco dei FATTI già verificati; la citazione la mette l'app dal fatto
    // 11/12 C (variante L, misura su int1: la coda scrive solo multiple): senza completamenti nel lotto le loro regole e lezioni non vanno nel prompt
    // 11/12 notte F (variante L): senza il «perché» dei distrattori (FiltroQuiz.senzaPerche) la regola dell'«ew» resta solo ai completamenti
    const sp = senzaPerche(), regole = (fatti ? FattiQuiz.regole(REGOLE) : REGOLE).map(r => sp && r.startsWith('"ew"') ? 'Completamenti: "ew" = 1 testo con gli errori più probabili; nelle multiple niente "ew".' : r);
    const elenco = regole.join('\n- ') + '\n- ' + CategoriaQuiz.regola(o.categoria);   // fusione F4: categoria P/R scelta
    return [{ role: 'system', content: ('Sei un docente esperto che scrive schede di quiz di ' + o.materia + '. Regole obbligatorie:\n- ' + elenco + MemoriaIA.linee('quiz', 8) + '\nRispondi SOLO con JSON valido: {"applicazioni":["sottoargomento — azione concreta"],"domande":[{"applicazione","t","lv","cat","q","o","e","ew","a","show","r",' + (fatti ? '"fi"' : '"cit":[{"s"}]') + '}]}.')
      .replace(/ Per i completamenti[^\n]*|\n- (?:Nei c|C)ompletamenti[^\n]*|"a","show",|"ew",/g, x => nFill || x === '"ew",' && !sp ? x : '') },
      { role: 'user', content: 'ARGOMENTO: ' + o.argomento + '\nCOSA VOGLIO: ' + o.cosa + (o.extra ? '\nINDICAZIONI: ' + o.extra : '') + '\n\nScrivi ' + (nMcq ? nMcq + ' domande a risposta multipla' : '') + (nMcq && nFill ? ' e ' : '') + (nFill ? nFill + ' completamenti' : '') + ' (prima le multiple).'
        + (applicazioni.length ? '\nUsa queste applicazioni, copiando il nome esatto in ogni domanda: ' + JSON.stringify(applicazioni)
          : '\nRicava dalle fonti le applicazioni richieste per questo argomento, incluse quelle che non entrano nel quiz. Elencale in applicazioni. Per ogni domanda copia in applicazione la voce che mette alla prova.')
        + (gia.length ? '\n\nDOMANDE GIÀ PRESENTI (non ripeterle):\n- ' + gia.join('\n- ') : '') + (feedback ? '\n\nCORREGGI QUESTI PROBLEMI:\n' + feedback : '')
        + (fatti ? '\n\nFATTI:\n' + fatti : '\n\nFONTI:\n' + numera(fonti).testo) }];
  }
  /** 10/12 variante B «fatti ancorati» (esperimento A/B): logica in su-richiesta/07-cervellofatti.ts, chunk quiz-fatti.js caricato solo se accesa
   *  (localStorage imc-quiz-variante = 'fatti'; collaudo: coda_vera.py --variante fatti). Spenta = percorso di sempre, nessun peso in più. */
  const variante = (): string => { try { return localStorage.getItem('imc-quiz-variante') || ''; } catch { return ''; } };
  /** 09/12 (caso peggiore del collaudo: 25 scarti su 53 per «citazione non trovata», Cohere senza citazioni o tradotte): le frasi delle fonti
   *  hanno un numero ⟨n⟩; il modello indica il numero e l'app incolla la frase esatta. Universale (qualsiasi lingua e materia), meno token in uscita. */
  const NUMERATE = new WeakMap<Fonte[], { testo: string; frasi: string[]; pag: string[] }>();
  function numera(fonti: Fonte[]): { testo: string; frasi: string[]; pag: string[] } {
    let x = NUMERATE.get(fonti); if (x) return x;
    const frasi: string[] = [''], pag: string[] = [''];
    let f0 = '';   // file e pagina dell'ultima intestazione [[…]]: la citazione copiata dall'app li conserva
    // l'intestazione [[file, p. 3]] contiene «p. 3»: si stacca dalla riga prima di dividere in frasi, altrimenti il punto di «p.» la spezza
    const testo = fonti.map(f => (f0 = '', f.testo).split(/\n+/).map(riga => { const h = /^\s*\[\[([^\]]+)\]\]\s*/.exec(riga), out: string[] = [];
      if (h) { f0 = h[1]; out.push(h[0].trim()); }
      for (const t of riga.slice(h ? h[0].length : 0).split(/(?<=[.!?…])\s+/)) { const s = t.trim(); if (s) out.push(s.length > 20 ? (pag.push(f0), '⟨' + (frasi.push(s) - 1) + '⟩ ' + s) : s); }
      return out.join('\n'); }).join('\n')).join('\n\n');
    NUMERATE.set(fonti, x = { testo, frasi, pag }); return x;
  }
  /** Dal numero alla frase vera; un testo scritto dal modello resta (senza i numeri ⟨n⟩), lo controlla il filtro. */
  function citDaNumeri(cit: unknown, fonti: Fonte[]): unknown {
    const { frasi, pag } = numera(fonti);
    return (Array.isArray(cit) ? cit : cit ? [cit] : []).flatMap((c: { s?: unknown; n?: unknown; t?: unknown } | number | string | null): unknown[] => {
      const o = c && typeof c === 'object' ? c : null, k = (Array.isArray(o?.s) ? o!.s as unknown[] : [o ? o.s ?? o.n : c]).map(x => typeof x === 'number' ? x : typeof x === 'string' && /^\s*⟨?\d+⟩?\s*$/.test(x) ? +x.replace(/\D/g, '') : NaN).filter(n => frasi[n]);
      if (k.length) return k.map((n: number) => pag[n] ? { t: frasi[n], f: pag[n] } : { t: frasi[n] });
      return o && typeof o.t === 'string' ? [{ ...o, t: o.t.replace(/⟨\d+⟩\s*/g, '') }] : [c];
    });
  }
  /** 11/12 B (variante L, docs/architettura/quiz-variante-L.md): a un revisore le sole frasi citate ± k (numera) con l'intestazione [[file, p.]] della loro
   *  pagina e «…» dove salta, se più corte di `prima`; se una citazione non si ritrova, `prima`. Universale: solo frasi e pagine, qualsiasi lingua e materia.
   *  k da localStorage imc-quiz-finestra (0-9, predefinito 2; 'no' = sempre `prima`, braccio A del collaudo).
   *  13/12: `riv`, le frasi che definiscono le altre opzioni (cantiere, ItemCantiere._riv), entrano da sole (± 0); quelle fuori dalle fonti in coda, con la pagina. */
  function perRevisori(fonti: Fonte[], cit: unknown[], prima: string, riv: { t: string; f?: string }[] = []): string {
    let k = 2; try { const v = localStorage.getItem('imc-quiz-finestra'); if (v === 'no') return prima; if (v && /^\d$/.test(v)) k = +v; } catch { /* test in VM */ }
    const { frasi, pag } = numera(fonti), sel = new Set<number>(), f2 = frasi.map(n2);
    const cerca = (c: unknown, k: number) => { const t = n2(String((c as { t?: unknown })?.t || c)); if (t.length < 21) return 1; let si = 0;
      f2.forEach((f, n) => { if (n && (t.includes(f) || f.includes(t))) { si = 1; for (let j = n - k; j <= n + k; j++) if (j > 0 && frasi[j]) sel.add(j); } }); return si; };
    const fuori = riv.filter(c => !cerca(c, 0)).map(c => (c.f ? '[[' + c.f + ']]\n' : '') + c.t).join('\n'), coda = (x: string) => fuori ? x + '\n\n' + fuori : x;
    for (const c of cit) if (!cerca(c, k)) return coda(prima);
    let out = '', u = -9, p = '';
    for (const j of [...sel].sort((a, b) => a - b)) { out += (pag[j] !== p ? '[[' + (p = pag[j]) + ']]\n' : j > u + 1 ? '…\n' : '') + frasi[j] + '\n'; u = j; }
    return coda(out && out.length <= prima.length ? out.trim() : prima);
  }

  // ---------- 5) revisione indipendente ----------
  /** B3: chiamata sostituibile (iniettori dei test della coda); il percorso reale usa IA.chiedi. `uscita`: maxOut deciso dal pianificatore della coda.
   *  14/12 fusione F2: una per lotto, legata alle misure del suo Cervello (`c.misure`). Prima erano due variabili del modulo rimesse a posto
   *  alla fine di daPagine: con due lotti in parallelo (CodaQuizRunner.avanzaN) il primo che finiva toglieva al secondo chiamata e maxOut. */
  type ContestoChiamata = { chiamata: (...p: Parameters<typeof IA.chiedi>) => Promise<any>; uscita: number };
  const contesti = new WeakMap<MisuraQuiz[], ContestoChiamata>();
  async function chiediMisurato(misure: MisuraQuiz[], ...parametri: Parameters<typeof IA.chiedi>): Promise<any> {
    const [messaggi, fase] = parametri, m: MisuraQuiz = { fase, caratteri: messaggi.reduce((n, x) => n + x.content.length, 0) }, t0 = Date.now();
    const ctx = contesti.get(misure), uscita = ctx ? ctx.uscita : 0, chiamata = ctx ? ctx.chiamata : null;
    misure.push(m);
    if (uscita) parametri[2] = { ...(parametri[2] || {}), maxOut: uscita, tronca: false, prudente: true } as any;
    // 10/12 notte (giro v6 farmacologia, 0 pronte su 36): il motore lavora in sottofondo, una finestra di token al minuto piena si aspetta (max 70 s)
    parametri[2] = { attendi: 70e3, ...(parametri[2] || {}) };
    const r = await (chiamata ? chiamata(...parametri) : IA.chiedi(...parametri));
    // 07/12: risposta e token veri (se il fornitore li dichiara) per «token per domanda pronta»
    m.uscita = JSON.stringify(r?.j ?? '').length; m.ms = Date.now() - t0; if (r?.uso) { m.tokIn = r.uso.in; m.tokOut = r.uso.out; }
    return r;
  }
  /** F2b (D3 = a, profilo Pro): con 3 o più lavori in parallelo (solo nell'artefatto) le domande sospese per un DUBBIO DI RISPOSTA (scelta alla cieca diversa,
   *  completamento diverso, più risposte difendibili, rilievo di contenuto) passano a 3 giudici indipendenti, livello complex e senza cache; con almeno 2 voti
   *  pieni (nessun rilievo, domanda non ritoccata) tornano pronte. ⭐ scarto minimo: chi resta sospesa dice il voto tentato. Forma e italiano non si votano. */
  const DUBBIO = /ha scelto un'altra opzione|il revisore ha completato con|più risposte difendibili|^contenuto: /;
  async function votoGiudici(sane: any[], esiti: Map<number, string[]>, c: { fonti: Fonte[]; specifica: string; misure: MisuraQuiz[] }, evita: string,
    sospese: Map<any, string>, problemi: Map<any, string[]>, passo: (t: string) => void): Promise<void> {
    if (IA.paralleli < 3) return;
    const dubbie = sane.filter((d, i) => { const p = esiti.get(i); return sospese.has(d) && !!p && p.length > 0 && p.every(m => DUBBIO.test(m)); });
    if (!dubbie.length) return;
    passo('Voto di 3 giudici su ' + dubbie.length + (dubbie.length === 1 ? ' domanda in dubbio…' : ' domande in dubbio…'));
    const voti = await Promise.all([0, 1, 2].map(async () => {
      const copie = dubbie.map(d => JSON.parse(JSON.stringify(d)));
      const r = await revisiona(copie, c.fonti, evita, c.specifica, c.misure, { rifatta: true, livello: 'complex' }).catch(() => null);
      return dubbie.map((d, k) => !!r && r.esiti.get(k)?.length === 0 && JSON.stringify(copie[k]) === JSON.stringify(d));
    }));
    let tornate = 0;
    dubbie.forEach((d, k) => {
      const si = voti.filter(v => v[k]).length;
      if (si >= 2) { sospese.delete(d); problemi.delete(d); tornate++; }
      else sospese.set(d, sospese.get(d) + ' · voto di 3 giudici: ' + si + ' su 3 a favore');
    });
    passo('Voto dei giudici: ' + tornate + ' su ' + dubbie.length + ' tornano pronte.');
  }
  /** 07/12: classe di un motivo di bocciatura (per la misura). La patch di forma prima del revisore (fase A) è stata tolta: nell'A/B del 07/12
   *  costava 1,38× token per pronta (docs/scouting/2026-12-07-riparazione-quiz.md). */
  const CLASSI: [RegExp, string][] = [[/^la corretta è la più lunga/, 'lunga'], [/^la corretta è contenuta/, 'contenuta'], [/opzioni uguali/, 'uguali'], [/ferma a metà/, 'metà'], [/4 «perché/, 'ew'],
    [/troppo corta/, 'passi'], [/servono 5 opzioni/, 'opzioni'], [/quasi uguale/, 'doppione'], [/citazione non trovata/, 'citazione'], [/testo mancante/, 'testo'],
    [/tipo sconosciuto/, 'tipo'], [/risposte accettate|non digitabile|manca lo spazio/, 'fill'], [/altra opzione|ha completato con/, 'rev-altra'],
    [/più risposte difendibili/, 'rev-ambigua'], [/^contenuto:/, 'rev-contenuto'], [/^italiano:/, 'rev-italiano'], [/^Correzione:/, 'rev-correzione'],
    [/Applicazione didattica/, 'rev-applicazione'], [/Copertura/, 'copertura'], [/Esito|incompleto/, 'rev-incompleto'], [/Revisione/, 'rev-pausa'], [/^parole inglesi/, 'inglese'], [/non corrisponde alla sua opzione/, 'ew-altra'],
    [/opzioni equivalenti/, 'equivalenti'], [/^riferimento al testo/, 'riferimento'], [/distrattori estremi/, 'estremi'], [/formato diverso/, 'formato'], [/spazi da compilare/, 'esercizio'], [/coppie/, 'coppie'], [/ha collegato/, 'rev-altra']];
  /** 10/12: rilievo breve che chiede solo di togliere un rimando alla pagina (it/en), senza parole di errore di sostanza. */
  const SOLO_PAGINA = /^(?=[^;]{0,100}$)(?=.*\b(pagin\w*|pages?|p\.\s?\d+))(?=.*\b(riferiment\w*|rimand\w*|referenc\w*|rimuov\w*|togli\w*|remov\w*|elimin\w*|delet\w*))(?!.*\b(errat\w*|sbagliat\w*|scorrett\w*|wrong|incorrect|calcol\w*|formul\w*|unit[àa]|units?\b|segn[oi]\b|valor\w*|value))/i;
  const classe = (m: string) => (CLASSI.find(([re]) => re.test(m)) || [0, 'altro'])[1];
  /** 07/12 (fase C): solo le pagine [[…]] che contengono le citazioni date; '' se nessuna. */
  const citate = (cit: any[], testo: string) => { const ci = cit.map(x => n2(String(typeof x === 'string' ? x : x?.t || ''))).filter(x => x.length > 20);   // 09/12: anche citazioni come solo testo
    return testo.split(/(?=\[\[)/).filter(p => { const t = n2(p); return ci.some(x => t.includes(x)); }).join('\n\n'); };
  const dorme = (ms: number) => new Promise(ok => setTimeout(ok, ms));
  /** Errore che passa aspettando (quota del router; dal 07/12 anche sovraccarico e rete, marcati `transitorio`), non un giudizio sulla domanda. */
  const inPausa = (e: unknown) => !!(e as { transitorio?: boolean })?.transitorio || /in pausa per i limiti|Limite gratuito raggiunto/i.test(String((e as Error)?.message || e));
  /** 07/12 (allineamento 3): modelli sovraccarichi o non raggiungibili, che non è un limite di quota. */
  const SOVRACCARICO = /sovraccaric|non raggiungibil/i;
  /** Fine della pausa più vicina fra i fornitori con chiave, secondo il router: da 1 a 90 s (65 s se non si sa). */
  function attesaRevisore(): number {
    const ora = Date.now(), fine = (Object.values(IA.snapshotQuote().provider) as Array<{ haChiave?: boolean; ripristinoIl?: number | null }>)
      .filter(x => x.haChiave && x.ripristinoIl && x.ripristinoIl > ora).map(x => x.ripristinoIl as number);
    return Math.min(90e3, Math.max(1e3, fine.length ? Math.min(...fine) - ora + 500 : 65e3));
  }
  /** 09/12 notte (giro v5: 16 riparazioni su 33 ignorate, quasi tutte Cohere): il revisore copia nei «campi_nuovi» le chiavi dell'ingresso
   *  ({corretta, distrattori:[{n, opzione, perche}]}, solo i distrattori cambiati; {corretta, opzioni: i 4 distrattori, perche: 4};
   *  {opzioni: 5, perche: 5 con la corretta}). Diventano {domanda, opzioni: 5, perche: 4, passaggi}; il filtro li ricontrolla comunque. */
  type Campi = { [k: string]: unknown; opzioni?: unknown; perche?: unknown; distrattori?: unknown; corretta?: unknown };
  function campiNuovi(c: unknown, d: { o?: string[]; ew?: unknown }): Campi {
    if (!c || typeof c !== 'object' || Array.isArray(c)) return {};
    // completamento (12/12, passo 2c): i revisori veri traducono la domanda ma spesso non mandano «risposte»: la risposta si prende da «opzioni»
    // o dalla riga «In sintesi: la risposta è «…»» dei passaggi; se la domanda tradotta ha la risposta al posto di «……», la si toglie (0 token)
    if (!d.o) { const v = c as Campi, a = [v.risposte, v.opzioni, [(String(v.passaggi || '').match(/risposta è «([^»]+)»/) || [])[1]]].find(x => Array.isArray(x) && typeof x[0] == 'string' && x[0].trim()) as string[] | undefined, q = String(v.domanda || '');
      return { ...v, risposte: a, domanda: a && q && !q.includes('……') ? q.replace(RegExp(a[0].replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'i'), '……') : v.domanda }; }
    const v = c as Campi, s = (x: unknown) => typeof x === 'string' && x.trim() ? x : '', out: Campi = { ...v };
    const corr = s(v.corretta) || d.o[0], o: string[] = d.o.slice(), ew: string[] = Array.isArray(d.ew) ? d.ew.slice() : [];
    if (Array.isArray(v.distrattori) && !Array.isArray(v.opzioni)) {
      v.distrattori.forEach((x: { n?: unknown; opzione?: unknown; perche?: unknown } | string | null, k: number) => { const y = x && typeof x === 'object' ? x : null;
        const n = Number(y?.n) || k + 1, t = typeof x === 'string' ? x : s(y?.opzione);
        if (n >= 1 && n <= 4 && t) { o[n] = t; if (s(y?.perche)) ew[n - 1] = String(y!.perche); } });
      o[0] = corr; out.opzioni = o; if (!Array.isArray(v.perche)) out.perche = ew;
    } else if (Array.isArray(v.opzioni) && v.opzioni.length === 4) out.opzioni = [corr, ...v.opzioni];
    else if (s(v.corretta) && !Array.isArray(v.opzioni)) { o[0] = corr; out.opzioni = o; }
    if (Array.isArray(out.perche) && out.perche.length === 5 && !s(out.perche[0])) out.perche = out.perche.slice(1);
    return out;
  }
  async function revisiona(ds: any[], fonti: Fonte[], evita: string, specifica = '', misure: MisuraQuiz[] = [], extra: { rifatta?: boolean; livello?: 'complex' } = {}): Promise<{ esiti: Map<number, string[]>; modello: string; prov?: string }> {
    const L = 'ABCDE', ordini = ds.map(d => d.t === 'mcq' ? mescolaU([0, 1, 2, 3, 4]) : d._cp ? mescolaU<number>(d._cp.map((_: unknown, k: number) => k)) : []), abb = ds.some(d => d._cp), tutte = fonti.map(f => f.testo).join('\n\n');
    // 09/12 (giudici: «la citazione indica p. 607 mentre la fonte è p. 619»): al secondo revisore va solo il testo citato, la pagina no
    const cit = (d: { cit?: unknown }) => Array.isArray(d.cit) ? d.cit.map((c: { t?: string } | string) => typeof c === 'object' && c && c.t || c) : d.cit;
    // 09/12 (giudici v4: «quale affermazione è falsa…» sospesa perché i distrattori sono veri, com'è giusto): domanda in forma negativa, solo dalla forma
    const NEGATIVA = /\b(?:tranne|eccetto|ad\s+eccezione|except)\b|(?:quale|quali|cosa|which|what)(?:(?!\b(?:when|if|because|since|while|quando|se|perch|poich|mentre)\b)[^?]){0,80}?(?:\bnon\s+(?:è|e'|sono|rappresenta(?:no)?|appartiene|corrisponde|descrive|vale|valgono|si\s+applica|fa\s+parte|caratterizza)|\s(?:è|e'|sono)\s+(?:fals|errat|sbagliat|scorrett)|\b(?:is|are|does|do)\s+not\b|\b(?:isn|aren|doesn|don)['’]t\b|\bfalse\b|\bincorrect\b|\bleast\b)/i;
    // 17/12: rilievi sulla sola forma (indizi) e rilievi gravi (contenuto sbagliato o ambiguo), in italiano e in inglese; LIEVE toglie le frasi che negano la gravità
    const INDIZI = /indizi|\bcl?ues?\b|ripet|riprend|alla\s+lettera|verbatim|più\s+(?:lung|dettagl)|longest|most\s+detail|concordan|agreement|specular|mirror|gloss|parentes|test-?wis/i;
    // GRAVE non conta «errate» da solo: i distrattori sono sbagliati apposta; conta la corretta detta sbagliata, un'altra opzione giusta, l'ambiguità, il fatto assente.
    // Il secondo revisore ricontrolla comunque corretta e distrattori sulle fonti anche nella riparazione
    const GRAVE = /no[nt]\s+(?:è\s+)?(?:sostenut|support|present)|contra(?:ddi|dict)|anch[e'’]\s*(?:[^\s.;]+\s+){0,4}?(?:corrett|ver[aoie]\b|giust)|also\s+(?:\S+\s+)?(?:correct|true|right)|più\s+rispost|than\s+one|ambigu|difendibil|defensible|inventat|not\s+(?:found\s+)?in\s+the\s+(?:source|text)/i
    const SBAGLIATA = /(?:corrett[ao]|risposta|answer|key)\s+(?:\S+\s+)?(?:è|e'|risulta|is)\s+(?:\S+\s+)?(?:errat|sbagliat|fals|incorre[ct]t|wrong)/i;
    const LIEVE = /\b(?:nessun\w*|senza|no[nt]?|without)\s+(?:[^\s,.;]+\s+){0,2}?(?:error|ambigu)\w*/gi;
    const nn = (x: string) => x.toLowerCase().replace(/[^a-z0-9à-ù]+/g, ' ').trim(), NEGA = /(?:^|[^a-zà-ù])(?:non|né|ma|invece|tuttavia|not|no|but|however|instead)(?![a-zà-ù])|errat|sbagliat|fals[aoei]|incorrett|wrong|incorrect/i;
    const elenco = ds.map((d, i) => (d.num ? i + ') [problema: numero e unità] ' + d.q : d.t === 'mcq' ? i + ') ' + d.q + '\n' + ordini[i].map((k: number, j: number) => '   ' + L[j] + ') ' + d.o[k]).join('\n') : i + ') ' + (d._cp ? CO.elenco(d, ordini[i]) : '[completamento] ' + d.q)) + (d.applicazione ? '\nApplicazione da verificare: ' + d.applicazione : ''));
    // 24/12: la risposta scritta la giudica lo stesso giudice del quiz (07-giudizioquiz.ts). Quello di qui bocciava «5 g», «H₂O» e «1 500» e lasciava passare Co per CO
    const scritte = ds.filter(d => d.t !== 'mcq' && !d._cp && !d.num); let PS: typeof Problemi | undefined;   // unità e numeri solo se una chiave è un numero, come nel quiz
    if (scritte.length) { await caricaChunk('quiz-sessione.js', () => typeof GiudizioQuiz !== 'undefined'); if (scritte.some(d => (d.a || []).some(GiudizioQuiz.numerica))) PS = await caricaProblemi(); }
    const r = await chiediMisurato(misure, [{ role: 'system', content: 'Sei un revisore severo di quiz universitari italiani. Hai SOLO le fonti. Rispondi in JSON.' },
      { role: 'user', content: 'Risolvi ogni domanda basandoti SOLO sulle fonti, poi controllala. JSON: {"esiti":[{"i":numero,"risposta":"lettera A-E oppure testo del completamento","ambigua":bool,"errori_contenuto":"…o vuoto","errori_italiano":"…o vuoto","applicazione_verificata":bool}]}, un esito per OGNI domanda. applicazione_verificata (se è indicata una applicazione): vera solo se la fonte sostiene questa applicazione e rispondere richiede davvero quella capacità. Segnala in errori_contenuto gli indizi da dettaglio, concordanza grammaticale o ripetizione della consegna, i distrattori implausibili e gli scostamenti dalla specifica confermata; non segnalare che i distrattori sono sbagliati (è il loro scopo). ' + specifica + (abb ? CO.CIECO : '') + ' Segnala come ambigua una multipla con più opzioni difendibili, anche quando le fonti descrivono un\'altra opzione con le stesse proprietà che la domanda chiede. Segnala errori di italiano (ortografia, grammatica, concordanze, punteggiatura) anche piccoli.\n\nDOMANDE:\n' + elenco.join('\n\n') + '\n\nFONTI:\n' + perRevisori(fonti, ds.flatMap(d => cit(d) || []), tutte, ds.flatMap(d => d._riv || [])) }], 'revisiona', { evita, temp: 0, ...extra });
    const esiti = new Map<number, string[]>(), cieca = new Map<number, number>(), verifica = new Set<number>(), lievi = new Set<number>();
    for (const x of (r.j && r.j.esiti) || []) {
      if (!x || !Number.isInteger(x.i) || !ds[x.i]) continue;
      const i = x.i, d = ds[i], p: string[] = [];
      // 09/12 (giudici: 3 buone su 10 sospese per «Esito incompleto»): «false» come testo, errori nulli o assenti, «Opzione B) …» sono lo stesso esito
      if (typeof x.ambigua === 'string' && /^(?:true|false|s[iì]|no)$/i.test(x.ambigua.trim())) x.ambigua = /^(?:true|s)/i.test(x.ambigua.trim());
      for (const k of ['errori_contenuto', 'errori_italiano']) if (x[k] == null || x[k] === false) x[k] = '';
      if (typeof x.risposta === 'string' && d.t === 'mcq') x.risposta = x.risposta.replace(/^\W*(?:[Oo]pzione|[Rr]isposta|[Oo]ption|[Aa]nswer)?\W*([A-E])\b.*$/s, '$1');
      if (d._cp && x.risposta && typeof x.risposta === 'object') x.risposta = JSON.stringify(x.risposta);
      if (esiti.has(i) || typeof x.risposta !== 'string' || !x.risposta.trim() ||
          typeof x.ambigua !== 'boolean' || typeof x.errori_contenuto !== 'string' || typeof x.errori_italiano !== 'string') {
        esiti.set(i, ['Esito incompleto o duplicato.']);
        continue;
      }
      if (d.t === 'mcq') { const lettera = x.risposta.trim().toUpperCase(); const k = /^[A-E]$/.test(lettera) ? L.indexOf(lettera) : -1; if (k >= 0 && ordini[i][k] !== 0) cieca.set(i, ordini[i][k]); if (k < 0 || ordini[i][k] !== 0) p.push('il revisore, risolvendola alla cieca, ha scelto un\'altra opzione: la domanda è ambigua o la risposta indicata è sbagliata'); }
      else if (d._cp) p.push(...CO.verdetto(d, x.risposta, ordini[i]));
      // M3: il risultato l'ha calcolato il codice; se il revisore ne trova un altro può aver sbagliato lui il conto: decide un secondo conto cieco (PR.riconta)
      else if (d.num) { const no = PR.cieco(x.risposta, d.num); if (no) p.push(no); }
      else if (typeof GiudizioQuiz === 'undefined' || !GiudizioQuiz.giusta(x.risposta, d, PS)) p.push('il revisore ha completato con «' + String(x.risposta || '').slice(0, 40) + '»: rendi la frase univoca o aggiungi la variante se corretta');
      // 09/12 (giudici sul collaudo v2: 2 buone su 4 sospese così): un'applicazione non confermata non è un difetto della domanda; fuori dai lotti per applicazione
      // la domanda resta e perde solo l'etichetta (non conta come coperta)
      if (d.applicazione && x.applicazione_verificata !== true) d.appNo = 1;
      if (x.ambigua) p.push('più risposte difendibili');
      // 09/12 (giudici: 2 buone sospese per «le opzioni A, C, D sono errate»): se l'errore nomina solo lettere di distrattori descrive i distrattori, che sono sbagliati apposta
      { const t0 = String(x.errori_contenuto || '').trim(), g = d.t === 'mcq' ? L[ordini[i].indexOf(0)] : '', lettere = (y: string) => d.t === 'mcq' ? [...y.matchAll(/\b([A-E])\b(?![a-zà-ù'’])/g)].map(m => m[1]) : [];
        // 09/12 notte (giudici v5, «…L'opzione B è corretta perché…» con B giusta): la frase che nomina SOLO la lettera giusta e la dice corretta, senza
        // negazioni, è una conferma: si toglie prima di leggere il resto del rilievo
        const t = t0.split(/(?<=[.;!?])\s+/).filter(f => { const l = lettere(f); return !(g && l.length && l.every(y => y === g) && /(?:^|\s)(?:è|e'|risulta|is)\s+(?:quella\s+|la\s+risposta\s+|the\s+)?(?:corrett|giust|esatt|correct|right)/i.test(f) && !NEGA.test(f)); }).join(' ');
        const lt = lettere(t);
        // 09/12 (giudici v3: 6-10 buone su 23 sospese così): lettere dei soli distrattori → descrive i distrattori (anche «implausibili», «non riflettono»),
        // salvo che ne dica uno anch'esso corretto; nessuna lettera → spesso conferma la risposta a parole: decide il secondo revisore (sì/no per punto)
        // 09/12 notte: «non descrivono correttamente» nega, non dice che un distrattore è giusto
        const solo = lt.length && !lt.includes(g), vero = /difendibil|anch[e'’]\s*(?:ess[oa]\s*)?ver|ambigu|equivalent/i.test(t) || /(?<!\b(?:non|not|né|nor)\s+(?:\S+\s+){0,2})\b(?:corrett[oaie]|correct)\b/i.test(t);
        // 09/12 (giudici v4, «velocità nel diamante: 41% di c, corrispondente all'opzione D», D giusta): ripete la corretta senza negarla → è una conferma
        const co = d.t === 'mcq' ? nn(String(d.o[0])) : '', conferma = co.length >= 3 && nn(t).includes(co) && lt.every(x => x === g) && !NEGA.test(t);
        // 17/12 (⭐ scarto minimo; Fasano bio in Claude, 0 pronte su 17: «la corretta riprende alla lettera la fonte», «è la più lunga», «distrattore speculare»):
        // un rilievo che parla SOLO di indizi su una multipla risolta senza dubbi non sospende: va al secondo revisore come «correggi», che toglie l'indizio
        const indizio = d.t === 'mcq' && !p.length && INDIZI.test(t) && ![GRAVE, SBAGLIATA].some(r => r.test(t.replace(LIEVE, ' '))) && !t.split(/(?<=[.;!?])\s+/).some(f => lettere(f).includes(g) && /errat|sbagliat|fals[aoei]\b|incorre[ct]t|wrong|non\s+(?:è\s+)?corrett/i.test(f));
        if (t && !conferma && !(solo && !vero)) { if (indizio) { d._correggi = (d._correggi || []).concat('indizi: ' + t + ' (togli l\'indizio cambiando il meno possibile: corretta con parole tue, opzioni di lunghezza e dettaglio simili; contenuto e risposta giusta restano)'); lievi.add(i); }
          else { p.push('contenuto: ' + t); if (!lt.length) verifica.add(i); } } }
      // 09/12 notte (⭐ scarto minimo; giudici v5: «manca l'apostrofo in 'del professionista'» su domande buone): un rilievo SOLO d'italiano su una
      // multipla non sospende: va al secondo revisore come «correggi» nella stessa chiamata, che lo corregge o lo scioglie se l'errore non c'è
      if (x.errori_italiano && String(x.errori_italiano).trim().length > 0) {
        if (!p.length && (d.t !== 'fill' || d.num)) { d._correggi = (d._correggi || []).concat('italiano: ' + String(x.errori_italiano).trim() + ' (correggi solo se l\'errore c\'è davvero, cambiando solo quelle parole)'); lievi.add(i); }
        else p.push('italiano: ' + x.errori_italiano);
      }
      esiti.set(i, p);
    }
    if (ds.some(d => d.num)) await PR.riconta(ds, esiti, m => chiediMisurato(misure, m, 'revisiona', { evita, temp: 0, ...extra }));
    // Il primo giudizio resta cieco. Solo dopo la soluzione controlliamo il materiale che leggerà lo studente.
    // 09/12 (banco del secondo revisore con AI vera sulle 41 pronte giudicate da Opus e Sonnet): ogni distrattore va col SUO «perché» (prima opzioni e motivi
    // in due elenchi da allineare a mente) e il revisore risponde sì/no per punto; il verdetto lo decide il codice. Fermate 4-8 difettose su 13 in più.
    // 09/12 (giudici: 3 buone su 4 sospese per «altra opzione» alla cieca): se il revisore cieco sceglie un distrattore e non ha altri rilievi, arbitra il
    // secondo revisore (che ha la soluzione) nella STESSA chiamata: resta solo se conferma che quel distrattore è sbagliato e la corretta è sostenuta
    // 09/12 notte (giudici v5: 2 buone su 3 sospese così): anche con un rilievo di contenuto accanto alla scelta; il rilievo va al secondo revisore
    const arbitra = (i: number) => cieca.has(i) && !!esiti.get(i)?.length && esiti.get(i)!.slice(1).every(m => m.startsWith('contenuto: '));
    const rilievo = (i: number) => (esiti.get(i) || []).slice(1).map(m => m.slice(11)).join(' ');
    const daVerificare = (i: number) => verifica.has(i) && !cieca.has(i) && esiti.get(i)?.length === 1;
    const sp = senzaPerche(), correzioni = ds.flatMap((d, i) => esiti.get(i)?.length === 0 || arbitra(i) || daVerificare(i) ? [d.t === 'mcq'
      ? { i, ...(d._correggi ? { correggi: d._correggi } : {}), domanda: d.q, ...(NEGATIVA.test(d.q) ? { forma: 'negativa' } : {}), corretta: d.o[0],
        distrattori: d.o.slice(1).map((o: string, k: number) => sp ? { n: k + 1, opzione: o } : { n: k + 1, opzione: o, perche: Array.isArray(d.ew) ? d.ew[k] : '' }), passaggi: d.e, citazioni: cit(d),
        ...(arbitra(i) ? { scelto_alla_cieca: cieca.get(i), ...(rilievo(i) ? { rilievo_cieco: rilievo(i) } : {}) } : {}) }
      : d._cp ? { i, ...(d._correggi ? { correggi: d._correggi } : {}), domanda: d.q, coppie: d.coppieOk, passaggi: d.e, citazioni: cit(d) }
      : { i, ...(d._correggi ? { correggi: d._correggi } : {}), domanda: d.q, risposte: d.a, mostrata: d.show, passaggi: d.e, errori_tipici: d.ew, citazioni: cit(d) }] : []);
    let riparate = 0, giudizi: any[] = [];
    if (correzioni.length) {   // 07/12 (fase C): solo le pagine citate, se ci sono; 11/12 (B): le frasi citate ± k, se più corte
      const cc = correzioni.flatMap(x => x.citazioni || []);
      const controllo = await chiediMisurato(misure, [
        { role: 'system', content: 'Sei un revisore delle correzioni didattiche. Le FONTI sono l\'unica verità. Rispondi in JSON.' },
        { role: 'user', content: (abb ? CO.CORREZIONI : '') + 'Per ogni domanda controlla sulle FONTI: (1) la corretta (o le risposte accettate) è sostenuta e completa; (2) ognuno dei 4 distrattori è davvero sbagliato; (3) il «perche» di ogni distrattore è vero e spiega PROPRIO quell\'opzione; (4) passaggi, formule e unità sono corretti e le citazioni sostengono la risposta (il rimando alla pagina «(p. 12)» nei passaggi e nei «perche» è voluto, non è un errore); (5) ogni distrattore è plausibile per chi ha studiato poco: stesso argomento e stessa forma della corretta, non assurdo, non casuale, non palesemente fuori tema. Restituisci {"correzioni":[{"i":numero,"corretta_ok":bool,"distrattori_errati":[4 bool: true se il distrattore n.1..4 è davvero sbagliato],"distrattori_deboli":[4 bool: true se il distrattore n.1..4 è assurdo o non plausibile],"perche_ok":[4 bool: true se il «perche» del distrattore n.1..4 è vero e riguarda proprio lui],"passaggi_ok":bool,"problema":"breve, vuoto se tutto va","perche_nuovi":{"n":"solo per un «perche» falso: il perché vero di quel distrattore, dalle fonti"},"distrattori_nuovi":{"n":{"opzione":"solo per un distrattore anch\'esso corretto o debole: un errore plausibile dello stesso argomento, sbagliato secondo le FONTI, lungo come gli altri","perche":"…"}},"passaggi_nuovi":["solo se passaggi_ok è false: i passaggi corretti"],"campi_nuovi":{"domanda":"…","opzioni":["la corretta per prima","…5"],"perche":["…4"],"passaggi":["…"]}}]}, uno per OGNI domanda (completamenti: elenchi vuoti). «scelto_alla_cieca» = distrattore scelto da chi non aveva la soluzione: controlla bene se è davvero sbagliato; «rilievo_cieco» = la sua obiezione: se è fondata scrivila in «problema». «correggi»: difetti di forma da togliere: rispondi anche con «campi_nuovi» (completamenti: «domanda» con «……» al posto della risposta e sempre «risposte», tradotte), solo i campi che cambi, cambiando il meno possibile e fedele alle FONTI. «forma»: «negativa» (quale è falsa, NON, tranne): la corretta è l\'affermazione falsa o esclusa e i distrattori sono affermazioni VERE; «davvero sbagliato» vuol dire che non risponde alla domanda e il «perche» spiega perché è vera.\n'.replace(sp ? /\(3\)[^;]*; | e nei «perche»|"perche_ok":[^\]]*\],|"perche_nuovi":\{[^}]*\},|,"perche":"…"|"perche":\["…4"\],| e il «perche»[^.]*/g : /^$/, '') + JSON.stringify(correzioni) + '\nFONTI:\n' + perRevisori(fonti, cc, citate(cc, tutte) || tutte, correzioni.flatMap(x => ds[x.i]._riv || [])) },
      ], 'revisiona', { evita, temp: 0, ...extra });
      // 07/12: Cohere traduce le chiavi («corrections», «issue»); 09/12: «i» come testo, «problema» nullo o in array (prima «Esito incompleto», 21 sospese su 92)
      const cj = controllo.j || {}; giudizi = Array.isArray(cj.correzioni) ? cj.correzioni : Array.isArray(cj.corrections) ? cj.corrections : Array.isArray(cj) ? cj : [];
      for (const { i } of correzioni) {
        const voci = giudizi.filter(v => v && typeof v === 'object' && Number(v.i) === i), v = voci[0] || {}, pr = [v.problema, v.issue, v.problem].find(x => x !== undefined);
        const testo0 = pr === null || pr === false ? '' : Array.isArray(pr) ? pr.filter(Boolean).join('; ') : typeof pr === 'string' ? pr.trim() : undefined;
        // 10/12 (giro v6e fisica, 2 sospese su 46 «passaggi errati (Riferimento alla pagina da rimuovere.)»): il rimando alla pagina nei passaggi lo chiede
        // il prompt di scrittura («Il concetto»); un rilievo che chiede SOLO di toglierlo non è un errore dei passaggi (⭐ scarto minimo; regola di lingua)
        const soloPagina = v.passaggi_ok === false && typeof testo0 === 'string' && SOLO_PAGINA.test(testo0), testo = soloPagina ? '' : testo0;
        const no = (x: unknown) => Array.isArray(x) ? x.map((y, k) => y === false ? k + 1 : 0).filter(Boolean) : [], pk = sp ? [] : no(v.perche_ok);
        // 12/12 (passo 3, giudici: 5 buone su 13 sospese di BCF per «distrattore anch'esso corretto»): il revisore scrive anche {"n":4,"opzione":…} o un elenco
        // invece di {"4":{"opzione":…}}; e un distrattore segnato «non sbagliato» senza motivo né sostituto, su una domanda che il cieco ha risolto con la
        // corretta, non è una prova: non sospende (⭐ scarto minimo; regola sulla forma della risposta, non sul contenuto)
        const dn = v.distrattori_nuovi, nd = Array.isArray(dn) ? Object.fromEntries(dn.map((y: any, k: number) => [y && y.n || k + 1, y])) : dn && typeof dn === 'object' && 'n' in dn && 'opzione' in dn ? { [dn.n]: dn } : dn;
        v.distrattori_nuovi = nd;
        let de = no(v.distrattori_errati).filter(() => !(NEGATIVA.test(String(ds[i].q)) && !cieca.has(i)));   // forma negativa risolta dal cieco: i distrattori veri sono giusti
        if (de.length && !testo && v.corretta_ok === true && !cieca.has(i) && !daVerificare(i) && !de.some(k => nd && typeof nd === 'object' && (nd[k] || nd[String(k)]))) de = [];
        // 09/12 (giudici v3, «la risposta corretta deve essere: '<la stessa>'»): se il motivo ripete per intero la corretta, la sta confermando
        const d = ds[i], co = d.t === 'mcq' ? nn(String(d.o[0])) : '';
        const conferma = co.length >= 8 && typeof testo === 'string' && nn(testo).includes(co);
        const m = [v.corretta_ok === false && !conferma && 'la risposta corretta non è sostenuta dalle fonti', de.length && 'distrattore ' + de.join(', ') + ' anch\'esso corretto',
          pk.length && '«perché» del distrattore ' + pk.join(', ') + ' falso o di un\'altra opzione', v.passaggi_ok === false && !soloPagina && 'passaggi errati'].filter(Boolean);
        const bool = typeof v.corretta_ok === 'boolean' || typeof v.passaggi_ok === 'boolean';
        // 09/12 (⭐ scarto minimo: prima riparare, poi scartare): «perché» falsi, un distrattore anch'esso corretto, passaggi errati si correggono con i testi
        // che lo stesso revisore ha scritto nella stessa chiamata (0 chiamate in più); se la corretta non è sostenuta o manca un testo, resta sospesa
        if (m.length && v.corretta_ok === true && voci.length === 1 && !cieca.has(i) && !daVerificare(i) && d.t === 'mcq') {
          const nuovo = (o: any, n: number) => o && typeof o === 'object' ? o[n] ?? o[String(n)] : undefined, tx = (x: unknown) => typeof x === 'string' && x.trim().length >= 3;
          const n = { ...d, o: d.o.slice(), ew: d.ew.slice(), e: d.e }; let pieno = true;
          for (const k of pk) { const t = nuovo(v.perche_nuovi, k); if (tx(t)) n.ew[k - 1] = t; else pieno = false; }
          for (const k of de) { const t = nuovo(v.distrattori_nuovi, k); if (t && tx(t.opzione) && (sp || tx(t.perche))) { n.o[k] = t.opzione; n.ew[k - 1] = t.perche; } else pieno = false; }
          if (v.passaggi_ok === false && !soloPagina) { if (Array.isArray(v.passaggi_nuovi) && v.passaggi_nuovi.length >= 3 && v.passaggi_nuovi.every(tx)) n.e = v.passaggi_nuovi; else pieno = false; }
          if (pieno && !controlla(n, tutte, []).length) { Object.assign(d, n); esiti.set(i, []); riparate++; continue; }
        }
        // 10/12 (giudici Opus: distrattori deboli o assurdi = primo difetto delle pronte bocciate, 25/52 nel v5, 6/7 nel v6c; ⭐ scarto minimo):
        // un distrattore debole si sostituisce col testo che lo stesso revisore scrive nella stessa chiamata; senza testo valido la domanda resta com'era (ripara, non scarta)
        const deb = Array.isArray(v.distrattori_deboli) ? v.distrattori_deboli.map((y: unknown, k: number) => y === true ? k + 1 : 0).filter(Boolean) : [];
        if (deb.length && !m.length && voci.length === 1 && v.corretta_ok !== false && !cieca.has(i) && !daVerificare(i) && d.t === 'mcq' && esiti.get(i)?.length === 0) {
          type Nuovo = { opzione?: unknown; perche?: unknown } | undefined;
          const nuovo = (o: unknown, n: number): Nuovo => o && typeof o === 'object' ? (o as Record<string, Nuovo>)[String(n)] : undefined, tx = (x: unknown): x is string => typeof x === 'string' && x.trim().length >= 3;
          const n = { ...d, o: d.o.slice(), ew: Array.isArray(d.ew) ? d.ew.slice() : d.ew }; let cambiate = 0;
          for (const k of deb) { const t = nuovo(v.distrattori_nuovi, k); if (t && tx(t.opzione) && (sp || tx(t.perche)) && Array.isArray(n.ew)) { n.o[k] = t.opzione; n.ew[k - 1] = t.perche; cambiate++; } }
          if (cambiate && !controlla(n, tutte, []).length) { Object.assign(d, n); riparate++; }
        }
        if (cieca.has(i)) { const k = cieca.get(i)!; if (!m.length && (!rilievo(i) || !testo) && v.corretta_ok === true && Array.isArray(v.distrattori_errati) && v.distrattori_errati[k - 1] === true) esiti.set(i, []); continue; }
        // rilievo a parole del cieco: il secondo revisore senza rilievi lo scioglie; con rilievi vale il suo esito; senza esito resta il rilievo del cieco
        if (daVerificare(i)) { if (voci.length === 1 && !m.length && !testo) esiti.set(i, []); else if (voci.length === 1 && (m.length || testo)) esiti.set(i, ['Correzione: ' + (m.length ? m.join('; ') + (testo ? ' (' + testo + ')' : '') : testo)]); continue; }
        if (voci.length !== 1 || (!bool && testo === undefined)) esiti.set(i, ['Esito incompleto o duplicato.']);
        else if (m.length || (!bool && testo)) esiti.set(i, ['Correzione: ' + (m.length ? m.join('; ') + (testo ? ' (' + testo + ')' : '') : testo)]);
      }
    }
    // domande con «correggi»: valgono solo riparate (campi nuovi ricontrollati dal filtro) e senza altri rilievi; altrimenti tornano scartate (FORMA)
    for (const [i, d] of ds.entries()) { if (!d._correggi) continue;
      const gz = giudizi.find(x => x && typeof x === 'object' && Number(x.i) === i) || {}, v = campiNuovi(gz.campi_nuovi, d), tx = (x: unknown, n?: number): x is string[] => Array.isArray(x) && x.every(y => typeof y === 'string' && y.trim()) && (!n || x.length === n);
      const n = { ...d, q: typeof v.domanda === 'string' && v.domanda.trim().length >= 15 ? v.domanda : d.q, o: tx(v.opzioni, 5) ? v.opzioni : d.o, ew: tx(v.perche, 4) ? v.perche : d.ew, e: tx(v.passaggi) && v.passaggi.length >= 3 ? v.passaggi : d.e,
        ...(d.t === 'fill' && tx(v.risposte) ? { a: v.risposte, show: v.risposte[0] } : {}), ...(d._cp ? CO.correggi({ ...d, q: v.domanda || d.q }, v) : {}) };
      delete n._correggi;
      // riparata = un campo cambiato, il filtro non trova più difetti e, se era la quota delle corrette più lunghe, ora la corretta non lo è
      const cambiato = JSON.stringify([n.q, n.o, n.ew, n.e, n.a, n.show]) !== JSON.stringify([d.q, d.o, d.ew, d.e, d.a, d.show]), quota = d._correggi.some((m: string) => /in troppe domande/.test(m));
      // 09/12 notte: un rilievo solo d'italiano del cieco che il secondo revisore non corregge né conferma (nessun problema) era infondato: la domanda resta com'è
      const pr = [gz.problema, gz.issue, gz.problem].find(x => x !== undefined);
      const sciolto = !cambiato && lievi.has(i) && d._correggi.every((m: string) => /^(?:italiano|indizi):/.test(m)) && !(Array.isArray(pr) ? pr.filter(Boolean).join('') : typeof pr === 'string' ? pr.trim() : '');
      if (esiti.get(i)?.length === 0 && sciolto) continue;
      if (esiti.get(i)?.length === 0 && cambiato && !controlla(n, tutte, []).length && (!quota || correttaLunga(n.o) === 0)) { Object.assign(d, n); riparate++; } else esiti.set(i, [FORMA]);
    }
    if (riparate) misure[misure.length - 1].riparate = riparate;
    return { esiti, modello: r.modello, prov: r.prov };
  }

  // ---------- il «cervello» (04/12, motore unico B1): un gruppo = scrittura + controlli locali + revisore cieco ----------
  /** 22/12: le domande di collegamento (chunk quiz-collega.js). Lo riempie crea() prima di scriverle; una domanda con `_cp` la fa solo lui, quindi dov'è `_cp` c'è. */
  let CO: typeof CollegaQuiz, PR: typeof Problemi;
  interface Cervello { /** N78: domande degli altri quiz della materia, con la risposta giusta */ altre?: { q: string; g: string }[]; /** la coda: già fatta in un altro argomento, o tolta dall'utente */ giaFatta?: (d: DomB) => boolean; nAbb?: number; nNum?: number;
    cantiere?: Set<string>; provate?: string[]; quotaT3?: number; unita?: Fonte[]; rilanciaRevisione?: boolean; riprendi?: { candidate: any[]; modelli: string[] }; budgetPrompt?: number; o: RichiestaQuiz; fonti: Fonte[]; testoFonti: string; banca: string[]; gia: string[]; buone: any[]; modelli: Set<string>; misure: MisuraQuiz[];
    specifica: string; scheda?: SchedaQuiz; applicazioni: string[]; soloApplicazione?: string; imparaApplicazioni: boolean; revisoreInPausa?: boolean; }
  interface EsitoGruppo { pronte: any[]; sospese: [any, string][]; difetti: [any, string][]; scartate: number; }
  async function scrivi(c: Cervello, nM: number, nF: number, feedback: string, passo: (t: string) => void): Promise<any[]> {
    const out: any[] = [], { o, applicazioni } = c;
    let nA = c.nAbb || 0, nP = c.nNum || 0;
    const blocco = async (multiple: number, completamenti: number, abb = 0, num = 0) => {
      const col = (m: { role: string; content: string }[]) => { if (abb) m = CO.messaggi(m, abb); return num ? PR.messaggi(m, num) : m; };
      const tutte = c.gia.concat(c.buone.concat(out).map(d => d.q)), oo = { ...o, extra: [o.extra, c.specifica].filter(Boolean).join('\n') };
      // 05/12: l'elenco «già presenti» usa solo lo spazio che resta nel budget del prompt (coda), al massimo GIA_MAX caratteri
      const senza = c.budgetPrompt ? col(msgGenera(oo, c.fonti, multiple, completamenti, [], applicazioni, feedback)).reduce((t, m) => t + m.content.length, 0) : 0;
      const gia = ultimeGia(tutte, c.budgetPrompt ? Math.min(GIA_MAX, c.budgetPrompt - senza) : GIA_MAX);
      // 10/12 variante B: prima i fatti (frasi vere, sparsi), poi una multipla per fatto; senza fatti validi il lotto segue il percorso di sempre
      let fq: { fatti: { s: number }[]; testo: string } | null = null;
      if (multiple && !completamenti && !abb && !num && variante() === 'fatti') {
        await caricaChunk('quiz-fatti.js', () => typeof FattiQuiz !== 'undefined');
        fq = await FattiQuiz.prepara((m, op) => chiediMisurato(c.misure, m, 'genera', op), oo, numera(c.fonti), multiple, gia, x => c.modelli.add(x));
      }
      const r = await chiediMisurato(c.misure, col(msgGenera(oo, c.fonti, fq ? fq.fatti.length : multiple, fq ? 0 : completamenti, gia, applicazioni, feedback, fq?.testo)), 'genera',
        { temp: .5, attese: (multiple + completamenti + abb + num) * IA.TOK_DOMANDA, schema: fq ? FattiQuiz.schema(schema(true)) : [abb && CO, num && PR].reduce((s, x) => x ? x.schema(s, !multiple) : s, schema(!!multiple || !!abb || !!num)) });
      c.modelli.add(r.modello);
      if (c.imparaApplicazioni && !applicazioni.length && Array.isArray(r.j?.applicazioni)) {
        for (const nome of r.j.applicazioni) {
          if (typeof nome === 'string' && nome.trim() && !applicazioni.includes(nome.trim())) applicazioni.push(nome.trim());
        }
      }
      for (const [i, d] of (r.j?.domande || []).slice(0, multiple + completamenti).concat(abb ? CO.leggi(r.j, abb, s => (citDaNumeri([{ s }], c.fonti) as { t?: unknown }[])[0]) : [], num ? PR.daAI(r.j, num, s => citDaNumeri([{ s }], c.fonti)) : []).entries()) {
        const applicazione = typeof d.applicazione === 'string' ? d.applicazione.trim() : '';
        if (c.soloApplicazione && applicazione !== c.soloApplicazione) continue;
        // 06/12 (quiz da 14 fermo a 8): i modelli scrivono lo spazio come «…», «[...]» o «____» e «a» come testo singolo;
        // il controllo locale voleva «……» e un array e scartava tutti i completamenti. Si riportano alla forma attesa.
        const fill = !multiple && d && !d.num && typeof d.q === 'string' ? { a: typeof d.a === 'string' ? [d.a] : d.a,
          q: /……|\.\.\.|___/.test(d.q) ? d.q : d.q.replace(/\[\s*…+\s*\]|\(\s*…+\s*\)|_{2,}|…+/, '……') } : {};
        // variante B: la citazione è la frase del fatto (numero «fi», altrimenti lo stesso posto), mai il testo scritto dal modello
        out.push({ ...d, ...fill, cit: d._cp || d.num ? d.cit : citDaNumeri(fq ? [{ s: FattiQuiz.s(fq.fatti, d, i) }] : d.cit, c.fonti), _prov: r.prov, _da: r.prov + (r.modello ? ':' + r.modello : ''), applicazione: applicazioni.includes(applicazione) ? applicazione : undefined,
          t: d._cp || d.num ? d.t : multiple ? 'mcq' : 'fill', lv: multiple || d._cp || d.num ? d.lv : 'Completamento', ...CategoriaQuiz.decidi(d, o.categoria) });
      }
    };
    // variante L (blocco 5, docs/architettura/quiz-variante-L.md): prima le domande del cantiere (L1–L5, 0 token), poi filtro, cieco (L6) e correzioni
    // (L7, che traduce le domande di una fonte inglese) come le altre; l'AI scrive solo quelle che mancano (ripiego). Quale domanda e in che ordine: CantiereQuiz.scegli.
    // 12/12 (utente): con una quota di sole multiple (la coda: quotaT3) i completamenti entrano fino al 30% della quota; Crea quiz «solo multiple» non li prende.
    // 12/12 (passo 2 del collaudo): nella coda il cantiere legge l'unità intera (c.unita); le pagine citate fuori dal blocco vanno ai revisori dopo la scrittura
    let extra: Fonte[] = [];
    if (variante() === 'L' && !c.soloApplicazione && c.o.categoria !== 'raffinamento' && await caricaChunk('quiz-cantiere.js', () => typeof CantiereQuiz !== 'undefined').then(() => typeof CantiereQuiz !== 'undefined', () => 0)) {
      const { frasi, pag } = numera(c.unita || c.fonti), gia = c.cantiere ||= new Set(c.gia.concat(c.buone.map(d => d.q)).map(n2));   // anche le già provate: un nuovo giro non le ripropone
      const s = CantiereQuiz.scegli(CantiereQuiz.genera(frasi, pag), c.testoFonti, c.unita, q => !gia.has(n2(q)) && !!gia.add(n2(q)), nM, nF, nF ? 0 : Math.floor((c.quotaT3 || 0) * nM));
      ({ nM, nF, extra } = s);
      for (const { tipo, n, ...d } of s.out) { out.push({ ...d, _prov: 'cantiere', _da: 'cantiere' }); c.modelli.add('cantiere'); (c.provate ||= []).push(d.q); }
    }
    for (let k = 0; k < nM; k += LOTTO_DOMANDE) {   // E (06/12): stessa grandezza della coda (prima 6)
      passo('Scrivo le multiple ' + (k + 1) + '–' + Math.min(nM, k + LOTTO_DOMANDE) + '…');
      await blocco(Math.min(LOTTO_DOMANDE, nM - k), 0, nA, nP); nA = nP = 0;
    }
    if (nA || nP) { passo('Scrivo i collegamenti…'); await blocco(0, 0, nA, nP); }
    if (nF) { passo('Scrivo i completamenti…'); await blocco(0, nF); }
    if (extra.length) { c.fonti = c.fonti.concat(extra); c.testoFonti += '\n\n' + extra.map(f => f.testo).join('\n\n'); }
    return out;
  }
  /** 09/12 (⭐ scarto minimo: 34% delle candidate scartate nei giri v4, 20-25 su 33 per difetti riparabili): una multipla con soli difetti di forma
   *  (inglese, corretta più lunga o contenuta, distrattori estremi, uguali o equivalenti, «perché» mancanti o fuori posto, rimandi al testo, passaggi corti)
   *  non si butta: va ai revisori con l'elenco «correggi» e il revisore delle correzioni restituisce i campi corretti nella stessa chiamata. Il filtro li
   *  ricontrolla. Un difetto di sostanza (citazione assente, doppione, testo mancante) resta scarto. */
  const FORMA = 'Difetti di forma non riparati dal revisore.';
  const RIPARABILE = /^(?:la corretta è la più lunga|la corretta è contenuta|opzioni uguali|opzioni equivalenti|la corretta ha un formato|distrattori estremi|parole inglesi|servono 4 «perché|«perché è sbagliata» non corrisponde|riferimento al testo|correzione passo-passo troppo corta|opzione ferma a metà)/;
  async function gruppo(c: Cervello, nM: number, nF: number, feedback: string, passo: (t: string) => void, giro = 1): Promise<EsitoGruppo> {
    // 10/12 (collaudo notturno: 22 scritture per 24 pronte): nella coda, dopo un revisore caduto, le candidate già scritte tornano qui e si rifà solo la revisione
    const rip = c.riprendi; if (rip) { rip.modelli.forEach(m => c.modelli.add(m)); delete c.riprendi; }
    const candidate = rip ? rip.candidate : await scrivi(c, nM, nF, feedback, passo);
    passo('Controlli automatici (giro ' + giro + ')…');
    const problemi = new Map<any, string[]>(), sospese = new Map<any, string>();
    candidate.forEach((d, i) => { const p = controlla(d, c.testoFonti, c.banca.concat((c.altre || []).filter(y => y.g === laGiusta(d)).map(y => y.q), c.buone.map(x => x.q), candidate.filter((_, j) => j !== i).map(x => x.q)));
      if (!p.length && c.giaFatta?.(d)) p.push('quasi uguale a un\'altra domanda');   // qui e non dopo: i revisori non si pagano per un doppione (misura di D, 31/12: 27 chiamate a vuoto invece di 9)
      if (p.length) problemi.set(d, p); });
    // 05/12 (intervento 5): quota della corretta «di poco» più lunga sull'insieme delle domande pronte (≤ 25%, una su quattro)
    { const mcq = (x: any) => x && x.t === 'mcq' && Array.isArray(x.o) && x.o.length >= 4;   // 13/12: anche le pronte da 4 (distrattore assurdo tolto)
      let tot = c.buone.filter(mcq).length, lunghe = c.buone.filter(x => mcq(x) && correttaLunga(x.o) > 0).length;
      for (const d of candidate) {
        if (problemi.has(d) || !mcq(d)) continue;
        if (correttaLunga(d.o) === 1) { if (lunghe && (lunghe + 1) > LUNGA.quota * (tot + 1)) { problemi.set(d, ['la corretta è la più lunga in troppe domande (oltre il ' + Math.round(100 * LUNGA.quota) + '%): accorciala o allunga i distrattori']); continue; } lunghe++; }
        tot++;
      } }
    { const t: Record<string, number[]> = {}; for (const d of candidate) { const k = String(d._prov || ''); if (!k) continue; (t[k] = t[k] || [0, 0])[1]++; if (!problemi.has(d)) t[k][0]++; } for (const k in t) IA.segnalaQualita('genera', k as any, t[k][0], t[k][1]); }   // FIX E3
    // 09/12 (⭐ scarto minimo: prima riparare, poi scartare). Una multipla con soli difetti di forma (corretta più lunga, parole inglesi, «perché» non allineati,
    // rimando al testo…) va avanti con l'elenco dei difetti: il revisore delle correzioni la corregge nella STESSA chiamata in cui la controlla. Niente chiamata
    // in più: la patch di forma separata (07/12) costava 1,38× token per pronta senza ridurre gli scarti. Non riparata: scartata come prima
    // 10/12 notte (giro v6, ⭐ scarto minimo: 6 scarti su 36 per «servono 5 opzioni», gpt-oss-120b ne scrive 4 con 3 «perché»): con 4 opzioni valide
    // manca solo un distrattore, che il revisore delle correzioni aggiunge nella stessa chiamata (n: 4, con il suo «perché»); il filtro lo ricontrolla
    for (const d of candidate) { const p = problemi.get(d), quattro = Array.isArray(d.o) && d.o.length === 4 && d.o.every((x: unknown) => typeof x === 'string' && x.trim());
      // 12/12 (passo 2 del collaudo, fisica EN: 22 completamenti del cantiere su 26 scartati per «inglese»): un completamento con sole parole inglesi
      // si traduce nella stessa chiamata del revisore delle correzioni («domanda» e «risposte»), come le multiple
      if (p && (d.t === 'mcq' && Array.isArray(d.o) && (d.o.length === 5 || quattro) && p.every(m => RIPARABILE.test(m) || (quattro && /^servono 5 opzioni/.test(m)))
        || (d.t === 'fill' || d._cp) && p.every(m => /^parole inglesi/.test(m) || d._cp && /^(?:coppie troppo|riferimento al)/.test(m)))) {
        d._correggi = p.map(m => quattro && /^servono 5 opzioni/.test(m) ? 'servono 5 opzioni: manca un distrattore, aggiungilo come n 4 (sbagliato secondo le FONTI, plausibile, della stessa forma degli altri) con il suo «perché»' : m); problemi.delete(d); } }

    const sane = candidate.filter(d => !problemi.has(d));
    if (sane.length) {
      passo('Revisione indipendente: un altro modello risolve le domande alla cieca e controlla l\'italiano…');
      const gen = Array.from(c.modelli).pop() || '';
      try {
        // 06/12 («pronta» = tutte fatte bene): un revisore in PAUSA di quota non boccia le domande. Si aspetta la fine della pausa
        // (il router la conosce, al massimo 90 s) e si riprova una volta; prima 3 giri in pochi secondi davano 0/N con domande buone.
        const rv = await revisiona(sane, c.fonti, gen, c.specifica, c.misure).catch(async e => {
          if (c.rilanciaRevisione || !inPausa(e)) throw e;
          const ms = attesaRevisore();
          passo('Il revisore è ' + (SOVRACCARICO.test(String((e as Error)?.message || e)) ? 'sovraccarico' : 'in pausa per il limite gratuito') + ': riprendo alle ' + new Date(Date.now() + ms).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) + '…');
          await dorme(ms);
          return revisiona(sane, c.fonti, gen, c.specifica, c.misure);
        });
        c.modelli.add(rv.modello);
        // 10/12 (giro v6e chimica-it, giudice Opus: 5 sospese su 5 buone, tutte «Esito del revisore mancante»; ⭐ scarto minimo): le sole domande
        // senza esito tornano al revisore UNA volta (1 chiamata in più, solo quando serve); se manca ancora restano sospese come prima
        { const manca = sane.map((_, i) => i).filter(i => { const e = rv.esiti.get(i); return !e || e[0] === 'Esito incompleto o duplicato.'; });
          if (manca.length) {
            const r2 = await revisiona(manca.map(i => sane[i]), c.fonti, gen, c.specifica, c.misure).catch(() => null);
            if (r2) { c.modelli.add(r2.modello); manca.forEach((i, k) => { const e = r2.esiti.get(k); if (e && e[0] !== 'Esito incompleto o duplicato.') rv.esiti.set(i, e); }); } } }
        { const mal = sane.filter((_, i) => { const e = rv.esiti.get(i); return !e || e[0] === 'Esito incompleto o duplicato.' || e.some(m => /ha scelto un'altra opzione/.test(m)); }).length; if (rv.prov) IA.segnalaQualita('revisiona', rv.prov as any, sane.length - mal, sane.length); }   // FIX E3
        sane.forEach((d, i) => {
          const p = rv.esiti.get(i);
          if (c.scheda && d.applicazione !== c.scheda.copertura) sospese.set(d, 'Copertura della scheda non confermata.');
          else if (!p || p[0] === 'Esito incompleto o duplicato.') sospese.set(d, p ? p[0] : 'Esito del revisore mancante.');
          else if (d.appNo && c.soloApplicazione) sospese.set(d, 'Applicazione didattica da verificare.');
          else if (d._correggi && p.length && p[0] === FORMA) problemi.set(d, d._correggi);
          else if (p.length) { sospese.set(d, p.join(' · ')); problemi.set(d, p); }
          if (d.appNo) { if (!c.soloApplicazione) delete d.applicazione; delete d.appNo; }
          delete d._correggi;
        });
        await votoGiudici(sane, rv.esiti, c, gen, sospese, problemi, passo);
      } catch (e) {
        if (c.rilanciaRevisione) {   // 05/12: nella coda un revisore senza quota rimanda il lotto (niente «0 pronte» che chiude il lavoro)
          // 10/12: con le candidate già scritte (senza i segni del giro), così il tentativo dopo non le riscrive
          if (e && typeof e === 'object') (e as { daRivedere?: unknown }).daRivedere = { candidate: candidate.map(d => { const x = { ...d }; delete x._correggi; return x; }), modelli: Array.from(c.modelli) };
          throw e;
        }
        // ancora in pausa: niente altri giri (genererebbero altre domande non revisionate); restano da rivedere col motivo vero
        if (inPausa(e)) c.revisoreInPausa = true;
        passo(c.revisoreInPausa ? 'Revisore ancora in pausa: salvo le domande da rivedere, le rigeneri o le rivedi quando l’AI torna disponibile.' : 'Revisione interrotta. Salvo le domande da rivedere.');
        sane.forEach(d => { if (d._correggi) { problemi.set(d, d._correggi); delete d._correggi; } else sospese.set(d, c.revisoreInPausa ? 'Revisione non fatta: l’AI gratuita era in pausa.' : 'Revisione interrotta.'); });
      }
    }
    problemi.forEach(p => impara(p, c.o.materia));
    // 13/12 (giro g57, giudici Opus: distrattori doppioni o assurdi = primo difetto delle pronte; ⭐ scarto minimo, riparazione locale a 0 token):
    // nelle pronte si toglie il distrattore che afferma un estremo nullo o infinito o che ripete un'altra opzione in altro ordine (FiltroQuiz.daTogliere)
    // 13/12 (laboratorio a 0 token, leve 1c e D1): anche i doppioni di scala o di formula e le relazioni fuori scala (fino a 2 tolti, mai sotto 3 opzioni),
    // poi la convergenza a quota sul lotto: la corretta non deve essere l'opzione «centrale» più spesso di quanto darebbe il caso
    const ridotteD = new Set<(typeof sane)[number]>(), pronte = sane.filter(d => !sospese.has(d) && !problemi.has(d));
    const togli = (d: (typeof sane)[number], k: number) => { const m = d.o.length; d.o.splice(k, 1); if (Array.isArray(d.ew) && d.ew.length === m - 1) d.ew.splice(k - 1, 1); ridotteD.add(d); };
    for (const d of pronte) for (let n = 0, k = 0; n < 2 && Array.isArray(d.o) && d.o.length > 3 && (k = daTogliere(d)); n++) togli(d, k);
    const scelte = pronte.filter(d => d.t === 'mcq' && Array.isArray(d.o) && d.o.every((x: unknown) => typeof x === 'string'));
    if (convergenti) convergenti(scelte.map(d => d.o as string[])).forEach((k, i) => togli(scelte[i], k));
    const ridotte = ridotteD.size;
    { const motivi: Record<string, number> = {};   // 07/12: ogni classe conta una volta per domanda
      for (const d of candidate) if (problemi.has(d) || sospese.has(d)) for (const k of new Set((problemi.get(d) || [sospese.get(d)!]).map(classe))) motivi[k] = (motivi[k] || 0) + 1;
      // 10/12 (giro v6e fisica: 6 scarti su 16 «altro», senza testo): i primi motivi non classificati, per il collaudo
      const altri = Array.from(new Set(candidate.flatMap(d => problemi.get(d) || (sospese.has(d) ? [sospese.get(d)!] : [])).filter(m => classe(m) === 'altro'))).slice(0, 4).map(m => m.slice(0, 160));
      c.misure.push({ fase: 'esito', caratteri: 0, candidate: candidate.length, revisionate: sane.length, pronte: sane.filter(d => !sospese.has(d) && !problemi.has(d)).length, motivi, ...(ridotte ? { ridotte } : {}), ...(altri.length ? { altri } : {}) }); }
    return { pronte: sane.filter(d => !sospese.has(d) && !problemi.has(d)), sospese: Array.from(sospese), scartate: candidate.filter(d => problemi.has(d) && !sospese.has(d)).length,
      difetti: candidate.filter(d => problemi.has(d) || sospese.has(d)).map(d => [d, (problemi.get(d) || [sospese.get(d)!]).join('; ')]) };
  }

  /** 07/12 (fonte per lotto, D2). Prima ogni lotto mandava tutta la fonte (fino a 120k con la chiave Gemini): se Gemini non rispondeva il router
   *  accorciava la coda del testo per Groq/Cohere, e ogni lotto leggeva la stessa testa (E2E test/fonte_per_lotto.py: 4/4 accorciate, 1 finestra su 4).
   *  Ora la finestra sta nel budget comune della catena di «genera» (IA.budgetComune: il modello più piccolo che regge un lotto), così nessun
   *  ripiego la taglia, ed entro FONTE_LOTTO (lo stesso tetto della coda dei piani). Blocchi di pagineTesto (≤ 5.000) e CodaQuizRunner.finestra,
   *  lo stesso meccanismo della coda: parte da `da`, il cursore restituito è il blocco seguente. Fonte che sta tutta: null, come prima.
   *  07/12 (allineamento 4): vale anche per «Rigenera tutte», «Rigenera domanda pronta» e «Aggiungi una domanda»; con `vicino` (la citazione
   *  della domanda da rigenerare) parte dal blocco che la contiene, così la variante legge lo stesso brano e non la testa della fonte. */
  async function finestraLotto(o: RichiestaQuiz, fonti: Fonte[], da: number, vicino?: string): Promise<{ fonti: Fonte[]; cursore: number; budget: number } | null> {
    const base = msgGenera(o, [], o.nMcq, o.nFill, [], [], '').reduce((t, m) => t + m.content.length, 0) + RISERVA_LOTTO + (o.nAbb ? CO.regola(o.nAbb).length : 0) + (o.nNum ? PR.regola(o.nNum).length : 0);
    const budget = await IA.budgetComune('genera', IA.USCITA.genera, base + 2000); if (budget === null) return null;   // nessun modello regge un lotto: decide il router
    // 09/12: le FONTI arrivano numerate («⟨123⟩ » davanti a ogni frase, ~6-8% in più): il budget del modello lo deve reggere
    const max = Math.min(FONTE_LOTTO, Math.floor((budget - base) / 1.08));
    if (fonti.reduce((t, f) => t + f.testo.length, 0) <= max) return null;
    const pagine = fonti.flatMap(f => f.testo.split(/(?=\[\[)/).filter(p => p.trim()).flatMap(p => { const testa = (p.match(/^\[\[[^\]]*\]\]/) || [''])[0];
      return CodaQuizRunner.pagineTesto(p.slice(testa.length), Math.min(5000, max - testa.length - 2)).map(x => ({ f, testa, testo: x.testo })); }));
    if (!pagine.length) return null;
    const v = n2(vicino || '').slice(0, 60), i = v ? pagine.findIndex(p => n2(p.testo).includes(v)) : -1;
    const { scelti: scelte, cursore } = CodaQuizRunner.finestra(pagine, i < 0 ? da : i, max, p => p.testa.length + 2);
    const per = new Map<Fonte, string[]>();
    for (const p of scelte) { const a = per.get(p.f) || []; a.push((p.testa ? p.testa + '\n' : '') + p.testo); per.set(p.f, a); }
    return { fonti: Array.from(per, ([f, t]) => ({ ...f, testo: t.join('\n\n') })), cursore, budget };
  }
  /** Spazio del prompt oltre fonti e regole: specifica della scheda ed elenco minimo delle «già presenti» (il resto lo adatta `budgetPrompt`). */
  const RISERVA_LOTTO = 800;

  // ---------- l'intero processo ----------
  async function crea(o: RichiestaQuiz, passo: (t: string) => void, destinazione?: DestinazioneQuiz): Promise<QCreato> {
    const { nAbb, nNum } = o;
    if (nNum) PR = await caricaProblemi();
    if (nAbb) await caricaChunk('quiz-collega.js', () => typeof CollegaQuiz !== 'undefined').then(() => { CO = CollegaQuiz; });
    const chiavi = Array.from(new Set((o.argomento + ' ' + o.extra).split(/[\s,;:/()«»"]+/).map(n2).filter(w => w.length > 3))).slice(0, 12);
    const fonti: Fonte[] = [];
    const testoIncollato = o.testoIncollato?.trim();
    const quota = limiteTesto(o.fonti.length + (testoIncollato ? 1 : 0));
    if (testoIncollato) {
      if (testoIncollato.length > quota && !destinazione) throw new Error('Il testo supera il limite per queste fonti (' + quota + ' caratteri). Riduci il testo o togli una fonte.');
      fonti.push({ id: 'testo-incollato', nome: 'Testo incollato', pagine: '', testo: '[[Testo incollato]]\n' + testoIncollato });
    }
    for (const f of o.fonti) { const x = await leggi(f, chiavi, quota, passo, o.argomento); if (x) fonti.push(x); }
    if (!fonti.length) throw new Error('Nelle fonti scelte non ho trovato pagine su «' + o.argomento + '». Prova parole chiave diverse (sinonimi, nome del capitolo) o altre fonti.');
    const scheda = o.scheda === undefined ? undefined : o.pianoSchede?.[o.scheda];
    const misure: MisuraQuiz[] = [];
    if (scheda) {
      const termini = Array.from(parole(scheda.micro + ' ' + scheda.copertura));
      for (const fonte of fonti) {
        const pagine = fonte.testo.split(/(?=\[\[)/).filter(p => p.trim() && !/^\[\[Testo incollato\]\]\s*$/.test(p));
        if (pagine.length < 2) continue;
        const pertinenti = pagine.filter(p => termini.some(w => parole(p).has(w)));
        if (pertinenti.length) fonte.testo = pertinenti.join('\n');
      }
    }
    // 07/12 (fonte per lotto, D2): in un lotto della coda solo una finestra della fonte; il lotto seguente riparte dal cursore.
    // Allineamento 4: anche rigenera/sostituisci/applicazione, dal brano citato dalla domanda (il cursore lo sposta solo un lotto)
    const q = destinazione?.quiz, d0 = q && [...q.domande, ...(q.daRivedere || []).map(x => x.domanda)].find(d => d.id === (destinazione?.sostituisci || destinazione?.rigenera?.[0]));
    const tutteFonti = fonti.slice(), finestra = q ? await finestraLotto(o, fonti, q.cursoreFonte || 0, d0?.cit?.[0]?.t) : null;
    if (finestra) fonti.splice(0, fonti.length, ...finestra.fonti);
    const testoFonti = fonti.map(f => f.testo).join('\n');
    // N78: tutte quelle della materia, non le ultime 200 di qualunque materia; quelle degli altri quiz contano solo se hanno anche la stessa risposta
    const banca: string[] = [], altre = ArchivioQuiz.quizTutti().filter(r => r.materia === o.materia && r.id !== destinazione?.quiz.id).flatMap(r => r.domande.map(d => ({ q: d.q, g: laGiusta(d) })));
    if (destinazione) banca.push(...destinazione.quiz.domande.map(d => d.q), ...(destinazione.quiz.daRivedere || []).map(x => x.domanda.q));
    const specifica = scheda ? 'Scheda confermata: ' + JSON.stringify(scheda) : '';
    const c: Cervello = { o, fonti, testoFonti, banca, altre, gia: (destinazione?.quiz.domande || []).map(d => d.q), buone: [], modelli: new Set<string>(), misure, specifica, scheda,
      applicazioni: destinazione?.applicazione ? [destinazione.applicazione] : scheda ? [scheda.copertura] : [...(destinazione?.quiz.applicazioni || [])],
      soloApplicazione: destinazione?.applicazione, imparaApplicazioni: !destinazione || !!destinazione.lotto, budgetPrompt: finestra?.budget };
    const { modelli, applicazioni } = c;
    let scartate = 0, fb = '';
    const sospese = new Map<any, string>();
    // a lotti (avvia) un solo giro: le mancanti entrano nel lotto successivo, senza rimandare le fonti per 1–2 domande
    const giri = destinazione?.lotto ? 1 : 3;
    for (let giro = 1; giro <= giri; giro++) {
      // 04/12: le domande sospese non occupano posti; si rigenera finché le pronte arrivano al numero richiesto (max 3 giri)
      const [mancaM, mancaF, mancaA, mancaP] = TIPI_QUIZ.map(t => Math.max(0, chiesteTipo(o, t) - contaTipo(c.buone, t)));
      if (!(mancaM + mancaF + mancaA + mancaP) || c.revisoreInPausa) break;
      c.nAbb = mancaA; c.nNum = mancaP;
      if (giro > 1) passo('Rigenero ' + (mancaM + mancaF + mancaA + mancaP) + ' domande con i problemi trovati…');
      // allineamento 4 (solo fuori dai lotti, che fanno un giro): dal giro 2 il router può aver imparato un tetto più basso (es. i token al
      // minuto di Groq dalla prima risposta). La finestra si ricalcola dallo stesso blocco: resta dentro quella del giro 1 (le citazioni si
      // ritrovano) invece di farla accorciare alla cieca. Il feedback dei giri 2–3 sta in RISERVA_LOTTO (l'elenco «già presenti» si adatta):
      // un posto in più per il feedback non ha cambiato nulla nemmeno con la finestra piena (test/rigenera_finestra.py, mutazione verde)
      const f2 = giro > 1 && finestra && await finestraLotto(o, tutteFonti, q!.cursoreFonte || 0, d0?.cit?.[0]?.t);
      if (f2) Object.assign(c, { fonti: f2.fonti, testoFonti: f2.fonti.map(f => f.testo).join('\n'), budgetPrompt: f2.budget });
      const g = await gruppo(c, mancaM, mancaF, fb, passo, giro);
      c.buone.push(...g.pronte);
      g.sospese.forEach(([d, m]) => sospese.set(d, m));
      scartate += g.scartate;
      fb = g.difetti.slice(0, 8).map(([d, m]) => '- «' + String(d.q).slice(0, 90) + '»: ' + m).join('\n');
    }
    let buone = c.buone;
    buone = TIPI_QUIZ.flatMap(t => buone.filter(d => tipoQuiz(d) === t).slice(0, chiesteTipo(o, t)));
    // 06/12: in un lotto della coda, domande scritte ma tutte scartate dai controlli non fermano tutto (prima: pausa a 8/14): il lotto conta
    // e la coda prosegue fino a maxLotti. Se il modello non ne scrive nessuna resta la pausa con «Riprendi generazione» (test/assistente.py).
    if (!buone.length && !sospese.size && (!destinazione?.lotto || !scartate && !nAbb && !nNum)) throw new Error('Nessuna domanda ha superato i controlli. Prova con fonti più pertinenti o un argomento più preciso.');
    const id = destinazione?.quiz.id || 'qc-' + uid();
    const converti = (d: typeof buone[number], i: number): DomB => ({ ...(d.cat ? { cat: d.cat, catStimata: d.catStimata } : CategoriaQuiz.decidi(d, o.categoria)), schedaQuiz: o.scheda, id: id + '-' + (destinazione ? uid() : i + 1), sk: id, applicazione: d.applicazione, t: d.t, lv: d.lv, q: String(d.q).trim(), o: d.t === 'mcq' ? d.o.map((x: string) => String(x).trim()) : undefined,
      a: d.t === 'fill' ? d.a.map(String) : undefined, show: d.t === 'fill' ? String(d.show || d.a[0]) : d._cp ? d.show : undefined, ...(d._cp ? { coppieOk: d.coppieOk } : {}), ...(d.num ? { num: d.num } : {}), e: d.e.map(String), ew: (d.ew || []).map(String), r: String(d.r || fonti[0].nome),
      cit: d.cit.map((c: {t: string}) => {
        const fonte = fonti.find(f => n2(f.testo).includes(n2(c.t)));
        const porzione = fonte?.testo.split(/(?=\[\[)/).find(t => n2(t).includes(n2(c.t)));
        const nome = porzione?.match(/^\[\[([^\]]+)\]\]/)?.[1] || fonte?.nome || '';
        return { t:c.t.trim(), f:nome, l:linkFonte(fonti, nome) };
      }), gen: true });
    const domande = buone.map(converti);
    const daRivedere = TIPI_QUIZ.flatMap(tipo => Array.from(sospese).filter(([d]) => tipoQuiz(d) === tipo)
      .slice(0, chiesteTipo(o, tipo) - contaTipo(domande, tipo))
      .map(([d, motivo], i) => ({ domanda: converti(d, domande.length + (tipo === 'mcq' ? 0 : o.nMcq + (tipo === 'fill' ? 0 : o.nFill)) + i), motivo })));
    if (destinazione) {
      const precedente = destinazione.quiz;
      const attuale = ArchivioQuiz.quiz(id);
      if (!attuale || attuale.deleted || attuale.acc !== precedente.acc || attuale.updatedAt !== precedente.updatedAt) {
        throw new Error('Il quiz è cambiato. Riapri la mappa per aggiornarlo.');
      }
      let pendenti = attuale.daRivedere || [];
      if (destinazione.sostituisci) {
        if (!domande.length) throw new Error('Sostituzione non approvata. La domanda originale resta da rivedere. ' + (daRivedere[0]?.motivo || ''));
        pendenti = pendenti.filter(x => x.domanda.id !== destinazione.sostituisci);
      } else if (destinazione.rigenera) {
        // 04/12: ogni pronta nuova prende il posto di una domanda in coda dello stesso tipo; le altre contano un tentativo
        const via = new Set<string>();
        for (const tipo of TIPI_QUIZ) {
          const n = contaTipo(domande, tipo);
          pendenti.filter(x => tipoQuiz(x.domanda) === tipo && destinazione.rigenera!.includes(x.domanda.id)).slice(0, n).forEach(x => via.add(x.domanda.id));
        }
        pendenti = pendenti.filter(x => !via.has(x.domanda.id)).map(x => destinazione.rigenera!.includes(x.domanda.id) ? { ...x, tentativi: (x.tentativi || 0) + 1 } : x);
      } else {
        pendenti = pendenti.concat(daRivedere);
      }
      const posizione = attuale.domande.findIndex(d => d.id === destinazione.sostituisci);
      const aggiornate = attuale.domande.slice();
      aggiornate.splice(posizione < 0 ? aggiornate.length : posizione, posizione < 0 ? 0 : 1, ...domande);
      const aggiornato = { ...attuale, misure: (attuale.misure || []).concat(misure), domande: aggiornate, daRivedere: pendenti,
        modelli: Array.from(new Set((attuale.modelli || []).concat(Array.from(modelli)))), scartate: attuale.scartate + scartate };
      if (destinazione.lotto && attuale.ripresa) {
        aggiornato.fonti = tutteFonti.map(f => ({ nome:f.nome, id:f.id, pagine:f.pagine, mimeType:o.fonti.find(x => x.id === f.id)?.mimeType }));
        if (finestra) aggiornato.cursoreFonte = finestra.cursore;
        aggiornato.applicazioni = Array.from(new Set([...(attuale.applicazioni || []), ...applicazioni]));
        const tutte = aggiornato.domande, presF = contaTipo(tutte, 'fill');
        let rip = attuale.ripresa;
        // 06/12: due lotti di completamenti senza nessuna pronta → i completamenti mancanti diventano multiple (si arriva al numero chiesto)
        if (o.nFill && !contaTipo(domande, 'fill') && !rip.pianoSchede) {
          rip = { ...rip, vuotiF: (rip.vuotiF || 0) + 1 };
          if (rip.vuotiF! >= 2 && rip.nFill > presF) { passo('I completamenti non superano i controlli: li sostituisco con ' + (rip.nFill - presF) + ' multiple…'); rip = { ...rip, nMcq: rip.nMcq + rip.nFill - presF, nFill: presF }; }
          aggiornato.ripresa = rip;
        }
        rip = ripiegoTipi(rip, domande, aggiornato, o, passo);
        if (TIPI_QUIZ.every(t => contaTipo(tutte, t) >= chiesteTipo(rip, t))) delete aggiornato.ripresa;
      }
      await ArchivioQuiz.salvaQuiz(aggiornato);
      return aggiornato;
    }
    const rec: QCreato = { id, misure, type: 'qcreato', updatedAt: 0, titolo: o.argomento.charAt(0).toUpperCase() + o.argomento.slice(1), materia: o.materia, argomento: o.argomento, cosa: o.cosa,
      fonti: fonti.map(f => ({ nome: f.nome, id: f.id, pagine: f.pagine, mimeType: o.fonti.find(x => x.id === f.id)?.mimeType })), testoIncollato, applicazioni, domande, daRivedere, creato: new Date().toISOString(), modelli: Array.from(modelli), scartate };
    void ArchivioQuiz.salvaQuiz(rec);
    // v0.43 memoria: quali pagine hanno dato citazioni buone (18/12: «dove stava cosa» tolto con il modulo «Crea un quiz», unico lettore)
    for (const f of fonti) { const pp = new Set<string>(); for (const d of domande) for (const c of d.cit || []) { const m = Rimandi.num(c.f); if (m && n2(c.f).includes(n2(f.nome).slice(0, 15))) pp.add(m); } if (pp.size) MemoriaIA.nota('ricerca', 'pagine', f.id + '|' + o.argomento, Array.from(pp).join(',')); }
    return rec;
  }

  /** 04/12: rigenera in un colpo tutte le domande in coda (una richiesta per gruppo di scheda), ciascuna con il suo motivo. */
  async function rigeneraTutte(r: QCreato, passo: (t: string) => void): Promise<QCreato> {
    const fonti = await fontiDi(r);
    const gruppi = new Map<number | undefined, { domanda: DomB; motivo: string; tentativi?: number }[]>();
    // 06/12 (scelta dell'utente): si rigenerano tutte, anche dopo 3 tentativi (prima sparivano dal «Rigenera» e il quiz restava 0/N)
    for (const x of r.daRivedere || []) gruppi.set(x.domanda.schedaQuiz, [...(gruppi.get(x.domanda.schedaQuiz) || []), x]);
    for (const [scheda, coda] of gruppi) {
      const [nMcq, nFill, nAbb, nNum] = TIPI_QUIZ.map(t => contaTipo(coda.map(x => x.domanda), t));
      const extra = 'Riscrivi queste domande correggendo il problema indicato:\n' + coda.slice(0, 12).map(x => '- «' + x.domanda.q.slice(0, 120) + '»' + (x.domanda.applicazione ? ' (applicazione: ' + x.domanda.applicazione + ')' : '') + ': ' + x.motivo).join('\n');
      r = await crea({ ...r, scheda, fonti, extra, nMcq, nFill, nAbb, nNum }, passo, { quiz: ArchivioQuiz.quiz(r.id) || r, rigenera: coda.map(x => x.domanda.id) });
    }
    return r;
  }


  /** Un lotto (≤ LOTTO_DOMANDE domande) del quiz in generazione: lo esegue la coda persistente (CodaQuizRunner, lavoro «qcreato»). */
  async function lotto(r: QCreato, passo: (t: string) => void): Promise<QCreato> {
    const o = r.ripresa!, tutte = r.domande;
    // 04/12: contano solo le pronte; le sospese restano in coda e il lotto successivo le rimpiazza
    const scheda = o.pianoSchede?.findIndex((s, i) => tutte.filter(d => d.schedaQuiz === i).length < s.multiple + s.completamenti);
    const target = scheda === undefined ? undefined : o.pianoSchede?.[scheda];
    const presenti = target ? tutte.filter(d => d.schedaQuiz === scheda) : tutte;
    const [mM, mF, mA, mP] = TIPI_QUIZ.map(t => Math.max(0, (target ? t === 'mcq' ? target.multiple : t === 'fill' ? target.completamenti : 0 : chiesteTipo(o, t)) - contaTipo(presenti, t)));
    // 22/12: i collegamenti si dividono fra i lotti che restano (ognuno legge un tratto diverso della fonte) e stanno nella stessa chiamata delle multiple
    const lotti = Math.ceil((mM + mF + mA + mP) / LOTTO_DOMANDE), nAbb = mA && Math.ceil(mA / lotti), nNum = mP && Math.ceil(mP / lotti), nMcq = Math.min(LOTTO_DOMANDE - nAbb - nNum, mM), nFill = Math.min(LOTTO_DOMANDE - nAbb - nNum - nMcq, mF);
    return crea({ ...o, scheda, nMcq, nFill, nAbb, nNum }, passo, { quiz: r, lotto: true });
  }

  const TRANSITORIO = /429|limite|quota|pausa|rete|network|fetch|timeout|tempo|5\d\d/i;
  /** 04/12 motore unico B2: la generazione passa dalla coda persistente: lease tra schede, ripresa dopo un limite e alla riapertura. */
  async function generaInCoda(o: RichiestaQuiz, r: QCreato, stato: HTMLElement): Promise<QCreato> {
    await caricaStrumentiQuiz();
    const acc = CodaQuiz.accountAttuale(), src = { tipo: 'qcreato' as const, id: r.id, versione: 'v1' }, tot = o.nMcq + o.nFill + (o.nAbb || 0) + (o.nNum || 0), spec = { quantita: tot };
    let l = await CodaQuiz.aggiungi(acc, src, spec);
    if (l.stato === 'completato' || l.stato === 'annullato') { await CodaQuiz.elimina(acc, l.id); l = await CodaQuiz.aggiungi(acc, src, spec); }
    if (l.stato === 'in_pausa') l = await CodaQuiz.riprendi(acc, l.id, Date.now(), true);
    const maxLotti = Math.ceil(tot / LOTTO_DOMANDE * 2) + 3;   // 07/12: resa minima 50% (prima +3 fissi: con 200 domande si fermava prima)
    Schermo.tieni('creaquiz');   // 11/12 (allineamento): schermo acceso anche nelle attese tra un lotto e l'altro, non solo durante i lotti
    try { for (let lotti = 1; ; lotti++) {
      const x = ArchivioQuiz.quiz(r.id) || r;
      if (lotti > maxLotti && x.ripresa) { const y = { ...x }; delete y.ripresa; await ArchivioQuiz.salvaQuiz(y); }
      const fatti = x.domande.length;
      const e = await CodaQuizRunner.avanza(acc, undefined, { soloLavori: [l.id], passo: t => { stato.textContent = fatti + '/' + tot + ' · ' + t; } });
      if (e.esito === 'completato') break;
      if (e.esito === 'checkpoint') continue;
      if (e.esito === 'occupato') { stato.textContent = 'Un’altra scheda sta generando questo quiz…'; await dorme(5000); await CodaQuiz.recuperaInterrotti(acc); lotti--; continue; }   // 05/12: l'attesa non è un lotto
      const ll = e.lavoro || (await CodaQuiz.lista(acc)).find(y => y.id === l.id);
      if (!ll || ll.stato === 'completato') break;
      if (ll.stato === 'in_pausa' || ll.stato === 'annullato') throw new Error(ll.ultimoErrore || 'Generazione in pausa.');
      if (ll.stato === 'in_esecuzione') { stato.textContent = 'Riprendo la generazione interrotta…'; await dorme(5000); await CodaQuiz.recuperaInterrotti(acc); lotti--; continue; }   // app chiusa a metà: si aspetta il lease
      // 07/12 (D5): il router marca gli errori che passano aspettando (`transitorio`); la regex resta per i messaggi senza marca
      if (e.esito === 'rimandato' && !e.transitorio && !TRANSITORIO.test(e.errore || '')) { await CodaQuiz.pausa(acc, l.id); throw new Error(e.errore || 'Generazione interrotta.'); }
      const attesa = Math.max(1000, (ll.prossimoTentativoIl || 0) - Date.now());
      stato.textContent = (e.esito !== 'rimandato' ? 'In attesa' : SOVRACCARICO.test(e.errore || '') ? 'Modelli AI sovraccarichi' : 'Limite del provider') + ': riprendo da solo alle ' + new Date(Date.now() + attesa).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' });
      lotti--; await dorme(attesa);
    } } finally { Schermo.tieni('creaquiz', false); }
    return ArchivioQuiz.quiz(r.id) || r;
  }
  /** La risposta giusta come si legge, senza maiuscole, spazi e punto finale: unità, segni e numeri contano. */
  function laGiusta(d: { o?: unknown[]; a?: unknown[] }): string { return String((d.o || d.a || [])[0] ?? '').toLowerCase().replace(/\s+/g, ' ').trim().replace(/[.;:,!?]+$/, ''); }
  /** N78: le domande dei quiz salvati della materia, nella forma che confronta CodaQuizQualita (0 token). `qui` = dello stesso argomento. */
  function dellaMateria(l: LavoroQuiz): DomAI[] {
    if (typeof ArchivioQuiz === 'undefined') return [];
    const mie = new Set((l.risultati || []).map(q => 'q-drv-' + q.id)), sp = l.specifica, m = String(sp.materia || 'Studio');
    return ArchivioQuiz.quizTutti().filter(r => !r.deleted && r.materia === m).flatMap(r => { const qui = !!sp.microstep && r.pianoId === sp.pianoId && ArchivioQuiz.uidDi(r) === sp.microstep;
      return r.domande.filter(d => !mie.has(d.id)).map(d => ({ qui, domanda: d.q, opzioni: d.o, esatta: 0, risposte: d.a, citazioni: d.cit }) as unknown as DomAI); });
  }
  /** 31/12 (misura di D su 450 domande vere): fra argomenti diversi la somiglianza da sola bocciava il 6,7% di domande buone («l'equazione della fotosintesi» / «…della
   *  respirazione»), sempre di più con l'archivio grande. È la stessa domanda solo se è la stessa anche la risposta (31/12, 3.906 domande vere, campione 450: scarti da 36 a 8); dentro l'argomento valgono le regole di prima. */
  function confrontabili(q: DomAI, altre: DomAI[]): DomAI[] {
    const g = (x: DomAI) => laGiusta({ o: x.opzioni as unknown[] | undefined, a: x.risposte as unknown[] | undefined }), sua = g(q);
    // risposta con un numero («5», «4 s»): due problemi diversi danno spesso lo stesso risultato, quindi anche i dati della domanda devono essere gli stessi
    const dati = (x: DomAI) => (String(x.domanda || '').match(/\d+(?:[.,]\d+)?/g) || []).sort().join(' '), n = /\d/.test(sua) ? dati(q) : null;
    return altre.filter(y => (y as { qui?: boolean }).qui || g(y) === sua && (n === null || dati(y) === n));
  }
  /** N84: l'utente l'ha tolta o nascosta. Con l'id dal contenuto, rigenerata identica avrebbe lo stesso id: resta tolta e non conta fra le pronte. */
  function tolta(id: string): boolean {
    const q = 'q-drv-' + id; if (Stato.prendi<ModQ>('mq-' + q)?.nascosta) return true;
    let via = false; for (const r of Stato.rec.values()) if (r.type === 'qdom' && r.id.endsWith('~' + q)) { if (!r.deleted) return false; via = via || !Stato.rec.get((r as QDom).quiz)?.deleted; }   // tolta lei, non tutto il quiz
    return via;
  }
  function piuVicine(altre: DomAI[], argomento: string, max = 10): string[] {
    const pp = (s: unknown) => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]{4,}/g) || [], t = new Set(pp(argomento)); if (!t.size) return [];
    return altre.map(q => ({ q: String(q.domanda || ''), n: new Set(pp(q.domanda).filter(w => t.has(w))).size })).filter(x => x.n).sort((a, b) => a.n - b.n).slice(-max).map(x => x.q);
  }
  /** 04/12 motore unico B3: un lotto della coda dei piani (pagine dell'unità) con lo stesso cervello di Crea quiz:
   *  5 opzioni, correzione passo-passo, ew, citazioni verbatim, controlli locali e revisore cieco. */
  async function daPagine(x: { materia: string; argomento: string; extra: string; categoria?: CategoriaQ; nome: string; id: string; n: number; gia: string[]; /** solo per il prompt */ vicine?: string[]; giaFatta?: (d: DomB) => boolean; feedback?: string;
    pagine: { n: number; testo: string; fileNome?: string; paginaFile?: number }[]; unita?: { n: number; testo: string; fileNome?: string; paginaFile?: number }[]; chiama?: (...p: Parameters<typeof IA.chiedi>) => Promise<any>; maxOut?: number; budgetPrompt?: number; riprendi?: { candidate: any[]; modelli: string[] } },
    passo: (t: string) => void): Promise<EsitoGruppo & { modelli: string[]; provider: string[]; misure: MisuraQuiz[]; cantiere?: string[] }> {
    const intesta = (p: typeof x.pagine[0]) => '[[' + (p.fileNome || x.nome) + ', p. ' + (p.paginaFile || p.n) + ']]\n' + p.testo, testo = x.pagine.map(intesta).join('\n\n');
    const o: RichiestaQuiz = { argomento: x.argomento, materia: x.materia, cosa: 'mix di teoria, applicazioni, trabocchetti e problemi come nelle schede', extra: x.extra, categoria: x.categoria, fonti: [], nMcq: x.n, nFill: 0 };
    const c: Cervello = { o, fonti: [{ id: x.id, nome: x.nome, pagine: x.pagine.map(p => p.paginaFile || p.n).join(','), testo }], testoFonti: testo, banca: x.gia, giaFatta: x.giaFatta, gia: (x.vicine || []).concat(x.gia).slice(-40),
      buone: [], modelli: new Set<string>(), misure: [], specifica: '', applicazioni: [], imparaApplicazioni: true, rilanciaRevisione: true, budgetPrompt: x.budgetPrompt, riprendi: x.riprendi, quotaT3: 0.3,
      unita: x.unita?.map(p => ({ nome: x.nome, id: x.id, pagine: String(p.paginaFile || p.n), testo: intesta(p) })) };
    const base = x.chiama || IA.chiedi, provider = new Set<string>();
    contesti.set(c.misure, { chiamata: async (...p) => { const r = await base(...p); if (r && r.prov) provider.add(String(r.prov)); return r; }, uscita: x.maxOut || 0 });
    const g = await gruppo(c, x.n, 0, x.feedback || '', passo); return { ...g, modelli: Array.from(c.modelli), provider: Array.from(provider), misure: c.misure, cantiere: c.provate };
  }
  // 11/12 (allineamento di B): la stessa finestra serve alla correzione su richiesta di una sospesa (CodaQuizQualita.promptCorrezione)
  return { crea, rigeneraTutte, lotto, generaInCoda, daPagine, finestra: perRevisori, dellaMateria, piuVicine, confrontabili, tolta };
})();
