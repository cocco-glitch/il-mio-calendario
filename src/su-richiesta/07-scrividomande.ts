// =====================================================================
// 07-scrividomande.ts — 31/12/2026 (N79, voce dell'utente: «domande che non sono nel concetto spiegato, ma in quello seguente»): Wind scrive le domande di
// una schermata della lezione. Il prompt riceveva le pagine intere e mai la spiegazione. Ora si chiede solo ciò che è stato spiegato fin qui, ogni domanda
// porta la «prova» (la frase della spiegazione che dà la risposta) e il codice la ritrova, a 0 token; senza prova si confrontano le parole.
// Chunk scrivi-domande.js, caricato alla prima schermata senza domande (generaDomande, 07-lezione.ts): chi rilegge una lezione non lo scarica.
// Banco: test/corpus/banco_domande.py · Test: test/domande_spiegate.mjs, test/lezione_domande.py
// =====================================================================
const ScriviDomande = (() => {
  const { da, ordina, spiegato, radici, regge, CIT, SOGLIA } = DomandeLezione;
  const str0 = (x: unknown) => (typeof x === 'string' ? x : '');
  const ogg = (x: unknown): { [k: string]: unknown } | null => (x && typeof x === 'object' && !Array.isArray(x) ? x as { [k: string]: unknown } : null);
  const lista = (x: unknown): unknown[] => (Array.isArray(x) ? x : []);
  /** `pagine` = testo delle pagine del concetto, con le etichette [p. N]; `fig` = nota sulle figure; `ctx` = titoli prima e dopo, e le domande già
   *  scritte di questa schermata quando se ne chiedono altre (`no` = quelle cadute). */
  type Intorno = { prima: string[]; dopo: string[]; si?: string[]; no?: string[] };
  const elenco = (l: string[]) => l.map(x => '«' + x + '»').join(', ');
  const prompt = (sc: SchermataLezione, pagine: string, fig = '', ctx: Intorno = { prima: [], dopo: [] }) => 'Sei Wind, il tutor dell\'app. Scrivi le domande di verifica sul concetto «' + sc.concetto + '», in italiano. Lo studente ha letto solo la SPIEGAZIONE qui sotto'
    + (ctx.prima.length ? '; prima ha già studiato: ' + ctx.prima.join('; ') : '') + '. Per rispondere deve bastare ciò che la spiegazione dice. '
    + 'Un fatto delle pagine che la spiegazione non dice non si chiede' + (ctx.dopo.length ? ', e nemmeno ciò che riguarda i concetti che vengono dopo: ' + ctx.dopo.join('; ') : '') + '. Le PAGINE servono a controllare e a citare.\n'
    + 'Da 2 a 5 domande a scelta multipla, una per ogni punto chiave della spiegazione, con 4 opzioni plausibili e una sola giusta. '
    + 'Contale: almeno la metà, arrotondata per eccesso, sono CASI NUOVI. Un caso nuovo racconta in una riga una situazione concreta che la spiegazione non contiene (un luogo, un gesto, un confronto, una misura che cambia) e si risolve '
    + 'applicando una regola o una relazione spiegata; se la spiegazione dà solo fatti, fai riconoscere un esempio. Cominci dalla situazione, mai da «in un caso nuovo» o «secondo la spiegazione»: lo studente non deve accorgersi dell\'esercizio. '
    + 'Della materia inventi solo la situazione: nessun dato, nome, numero o effetto che la spiegazione non dia. Le altre fanno confrontare o dedurre. Poi una domanda «Perché…?» a risposta libera su una causa o un meccanismo spiegato. '
    + 'Parole tue, non le frasi della spiegazione. ' + Locale.REGOLA_LUNGA
    + ' Ogni «spieg» e la risposta attesa finiscono con [p. N]. «prova»: 8-25 parole copiate alla lettera dalla SPIEGAZIONE, non dalle pagine e non con parole tue, da cui si ricava la risposta; in un caso nuovo, la regola che si applica. Senza una frase così, quella domanda non si fa. '
    + '«spieg» si legge dopo il verdetto: non dire se è giusto o sbagliato. ' + carattereWind('nota') + '. Domande, opzioni e «attesa» neutre.\n'
    + (ctx.no?.length ? 'Queste non andavano, la spiegazione non le regge: ' + elenco(ctx.no) + '. Scrivine altre' + (ctx.si?.length ? ', diverse anche da ' + elenco(ctx.si) : '') + '.\n' : '')
    + 'Solo JSON: {"domande":[{"q":"…","opts":["…","…","…","…"],"giusta":"testo identico dell\'opzione giusta","spieg":"perché è giusta [p. N]","prova":"frase della spiegazione"}],'
    + '"perche":{"q":"Perché …?","attesa":"risposta attesa in 1-2 frasi [p. N]","prova":"frase della spiegazione"}}' + fig + '\n\nSPIEGAZIONE\n' + sc.testo + '\n\nPAGINE\n' + pagine;

  /** La prova sta nel testo? Almeno 4 parole, una dopo l'altra (accenti, maiuscole e punteggiatura non contano), o la frase vera che le somiglia
   *  (Locale.citazioneVera): in un caso nuovo solo la regola citata lega la domanda alla spiegazione, e il modello la ritocca. */
  function provata(d: DomandaLezione, testo: string): boolean {
    const w = TestoWind.parole((d.prova || '').replace(CIT, ' ')); if (w.length < 4) return false;
    return (' ' + TestoWind.parole(testo).join(' ') + ' ').includes(' ' + w.join(' ') + ' ') || !!Locale.citazioneVera(d.prova!, testo);
  }
  /** Dove va la domanda `d` della schermata `i`: 'qui' (spiegata qui o prima), il numero di un concetto dopo che la regge meglio, o 'via'. Un concetto
   *  dopo non ancora scritto si giudica da titolo e pagine (`pag`): la domanda lì aspetta la spiegazione. Nel dubbio 'qui'. */
  function posto(lz: LezioneRec, i: number, d: DomandaLezione, pag?: (k: number) => string): 'qui' | 'via' | number {
    const fin = lz.schermate.slice(0, i + 1).map(spiegato).join('\n'); if (provata(d, fin)) return 'qui';
    const v = regge(d, radici(fin)); let k = -1, top = Math.max(v, SOGLIA);
    lz.schermate.forEach((s, n) => { if (n <= i) return; const t = spiegato(s), x = regge(d, radici(s.concetto + ' ' + (t || pag?.(n) || ''))); if (x > top) { top = x; k = n; } });
    return v >= SOGLIA && (k < 0 || top - v < .25) ? 'qui' : k < 0 ? 'via' : k;
  }
  /** L4-a (⭐ scarto minimo): la giusta che si riconosce dalla lunghezza gonfierebbe la padronanza. Prima la riparazione locale a 0 token
   *  (Locale.lungheDaRiparare, quota sulla lezione intera), poi, solo se resta qualcosa, UNA chiamata `quick` che riscrive le sole opzioni;
   *  quella che neanche così torna a posto si fa lo stesso, ma non conta per la padronanza (lo dice sotto le opzioni). */
  async function lunghe(lz: LezioneRec, i: number, ds: DomandaLezione[], livello: LivelloAI): Promise<void> {
    const rip = Locale.lungheDaRiparare(ds, Locale.contaLunghe(lz.schermate.filter((_, k) => k !== i).flatMap(s => s.domande))).da.map(k => ds[k]); if (!rip.length) return;
    let nuove: unknown[] = [];
    try { nuove = lista(ogg((await IA.chiedi([{ role: 'user', content: Locale.promptOpzioni(lz.schermate[i].concetto, rip) }], 'genera', { livello, tronca: false })).j)?.domande); }
    catch (e) { console.warn('Lezione: opzioni non riscritte', e); }
    Locale.opzioniNuove(rip, nuove.map(x => lista(ogg(x)?.opts).some(y => monca(str0(y))) ? null : x)).forEach((x, n) => { if (x) rip[n].opts = ordina(rip[n].q, rip[n].opts!); });
  }
  const simile = (a: DomandaLezione, b: DomandaLezione) => { const x = radici(a.q + ' ' + a.giusta), y = radici(b.q + ' ' + b.giusta), c = [...x].filter(w => y.has(w)).length; return c >= .6 * Math.min(x.size, y.size); };
  /** Aggiunge a `l` le domande nuove: niente doppioni, al più 5 a scelta e un «Perché…?». */
  function unisci(l: DomandaLezione[], nuove: DomandaLezione[]): DomandaLezione[] {
    for (const d of nuove) if (!l.some(x => simile(x, d)) && (d.perche ? !l.some(x => x.perche) : l.filter(x => !x.perche).length < 5)) l.push(d);
    return l;
  }
  /** Le domande della schermata `i`: una chiamata, poi lo smistamento a 0 token. Quelle di un concetto dopo passano a lui (in `attesa` finché non ha le
   *  sue: non si vedono e non contano); quelle che nessuno regge cadono. Con meno di 2 a scelta UNA richiesta in più, poi si tiene ciò che c'è. */
  async function scrivi(lz: LezioneRec, i: number, o: { pagine: (k: number) => string; manda: (fa: (fig: string) => string) => Promise<unknown>; livello: LivelloAI; opzioni: LivelloAI }): Promise<void> {
    const sc = lz.schermate[i], titoli = (l: SchermataLezione[]) => l.map(s => s.concetto), ctx = { prima: titoli(lz.schermate.slice(0, i)), dopo: titoli(lz.schermate.slice(i + 1)) }, si: DomandaLezione[] = [], no: string[] = [], altrove: [number, DomandaLezione][] = [];
    const chiedi = async (x: Partial<Intorno> = {}) => {
      const l = da((await IA.chiedi([{ role: 'user', content: await o.manda(f => prompt(sc, o.pagine(i), f, { ...ctx, ...x })) }], 'genera', { livello: o.livello, tronca: false })).j);
      unisci(si, l.filter(d => { const p = posto(lz, i, d, o.pagine); if (p === 'qui') return true; no.push(d.q); if (p !== 'via') altrove.push([p, d]); return false; })); return l.length;
    };
    const n = await chiedi(), scelte = () => si.filter(d => !d.perche).length;
    unisci(si, (sc.attesa || []).filter(d => posto(lz, i, d) === 'qui'));
    if (n && scelte() < 2) await chiedi({ si: si.map(d => d.q), no }).catch(e => console.warn('Lezione: domande in più non arrivate', e));
    if (!si.length) throw Error('nessuna domanda valida nella risposta');
    si.sort((a, b) => +!!a.perche - +!!b.perche); si.forEach(d => { d.prova ??= ''; });
    await lunghe(lz, i, si, o.opzioni);
    for (const [k, d] of altrove) { const s = lz.schermate[k]; d.prova ??= ''; if (s.domande.length) unisci(s.domande, [d]); else s.attesa = unisci(s.attesa || [], [d]); }
    delete sc.attesa; sc.domande = si;
  }
  return { scrivi, prompt, _: { posto, provata, unisci } };
})();
