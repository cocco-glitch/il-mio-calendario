// =====================================================================
// 07-domandelezione.ts — 23/12 (spazio in lezione.js): le domande di Wind nella lezione. Prompt, lettura della risposta, riparazione della giusta
// che si riconosce dalla lunghezza, giudizio del «Perché…?». Sta in testo-wind.js, che la lezione carica
// già all'apertura (conTesto, 07-lezione.ts): nessuna attesa in più, solo spazio sotto il tetto di lezione.js.
// =====================================================================
const DomandeLezione = (() => {
  const str0 = (x: unknown) => (typeof x === 'string' ? x : '');
  const ogg = (x: unknown): { [k: string]: unknown } | null => (x && typeof x === 'object' && !Array.isArray(x) ? x as { [k: string]: unknown } : null);
  const lista = (x: unknown): unknown[] => (Array.isArray(x) ? x : []);
  /** Domande dalla risposta di Claude, a 0 token: 2-5 a scelta valide (giusta tra le opzioni; data come lettera o con altre maiuscole si
   *  ripara), opzioni senza doppioni in ordine stabile dall'impronta (la giusta non sempre in testa), poi il «perché…?» libero. */
  const ordina = (q: string, op: string[]) => op.sort((a, b) => impronta(q + a) < impronta(q + b) ? -1 : 1);
  function da(j: unknown): DomandaLezione[] {
    const o = ogg(j), out: DomandaLezione[] = [], str = (x: unknown) => Locale.lettere(typeof x === 'string' ? x : '');   // 22/12 notte: «v_o» → «v₀», lettere cirilliche
    for (const x of lista(o?.domande).map(ogg)) {
      if (!x || out.length >= 5) continue;
      const q = str(x.q).trim(), op = Array.from(new Set(lista(x.opts).map(y => str(y).trim()).filter(y => y && !monca(y)))), g = str(x.giusta).trim();
      const giusta = /^[a-e]$/i.test(g) && !op.includes(g) ? op[g.toUpperCase().charCodeAt(0) - 65] : op.find(y => y.toLowerCase() === g.toLowerCase());
      if (q && giusta && op.length >= 3 && op.length <= 5) out.push({ q, opts: ordina(q, op), giusta, spieg: intera(str(x.spieg)) });
    }
    const p = ogg(o?.perche), pq = str(p?.q).trim();
    const attesa = intera(str(p?.attesa)); if (pq && attesa) out.push({ q: pq, giusta: attesa, perche: true });
    return out;
  }
  /** `pagine` = testo delle pagine del concetto, con le etichette [p. N]; `fig` = nota sulle figure. */
  const prompt = (sc: SchermataLezione, pagine: string, fig = '') => 'Sei Wind, il tutor dell\'app. Scrivi le domande di verifica sul concetto «' + sc.concetto + '», in italiano, dalle pagine qui sotto.\n'
    + 'Da 2 a 5 domande a scelta multipla, una per ogni punto chiave del concetto, con 4 opzioni plausibili e una sola giusta; poi una domanda «Perché…?» '
    + 'a risposta libera su una causa o un meccanismo. ' + Locale.REGOLA_LUNGA + ' Usa SOLO le pagine: ogni spiegazione e la risposta attesa finiscono con [p. N]. «spieg» si legge dopo il verdetto: non dire se è giusto o sbagliato. ' + carattereWind('nota') + '. Domande, opzioni e «attesa» neutre.\n'
    + 'Solo JSON: {"domande":[{"q":"…","opts":["…","…","…","…"],"giusta":"testo identico dell\'opzione giusta","spieg":"perché è giusta [p. N]"}],'
    + '"perche":{"q":"Perché …?","attesa":"risposta attesa in 1-2 frasi [p. N]"}}' + fig + '\n\n' + pagine;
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
  /** «Perché…?»: Claude confronta la risposta con quella attesa dal libro (una chiamata JSON). */
  async function giudica(d: DomandaLezione, risposta: string, livello: LivelloAI): Promise<{ ok: boolean; commento: string }> {
    const r = await IA.chiedi([{ role: 'user', content: 'Valuta la risposta di uno studente alla domanda «' + d.q + '».\nRisposta attesa (dal libro): «' + d.giusta
      + '»\nRisposta dello studente: «' + risposta + '»\nÈ giusta se contiene l\'idea centrale, anche con parole diverse; le piccole imprecisioni non contano. '
      + '«commento», solo con la risposta attesa. Se è sbagliata: ' + carattereWind('errore') + '. Se è giusta, stesso tono: che cosa l\'ha resa giusta. Forme neutre. Solo JSON: {"ok":true|false,"commento":"2-3 frasi in italiano: cosa va e cosa manca"}' }], 'genera', { livello, tronca: false });
    const o = ogg(r.j); if (!o || typeof o.ok !== 'boolean') throw Error('giudizio illeggibile');
    return { ok: o.ok, commento: str0(o.commento).trim() };
  }
  return { da, prompt, lunghe, giudica };
})();
