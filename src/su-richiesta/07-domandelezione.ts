// =====================================================================
// 07-domandelezione.ts — 23/12 (spazio in lezione.js): le domande di Wind nella lezione. Lettura della risposta, giudizio del «Perché…?», quali contano
// per la padronanza. Sta in testo-wind.js, che la lezione carica già all'apertura (conTesto, 07-lezione.ts): serve anche a chi la lezione la legge soltanto.
// 31/12 (N79, voce dell'utente: «domande che non sono nel concetto spiegato, ma in quello seguente»): qui il confronto a parole fra domanda e spiegazione,
// a 0 token, per le lezioni già fatte. Come si scrivono e si smistano le domande nuove: 07-scrividomande.ts.
// =====================================================================
const DomandeLezione = (() => {
  const str0 = (x: unknown) => (typeof x === 'string' ? x : '');
  const ogg = (x: unknown): { [k: string]: unknown } | null => (x && typeof x === 'object' && !Array.isArray(x) ? x as { [k: string]: unknown } : null);
  const lista = (x: unknown): unknown[] => (Array.isArray(x) ? x : []);
  /** Domande dalla risposta di Claude, a 0 token: 2-5 a scelta valide (giusta tra le opzioni; data come lettera o con altre maiuscole si
   *  ripara), opzioni senza doppioni in ordine stabile dall'impronta (la giusta non sempre in testa), poi il «perché…?» libero. */
  const ordina = (q: string, op: string[]) => op.sort((a, b) => impronta(q + a) < impronta(q + b) ? -1 : 1);
  const prova = (x: { [k: string]: unknown } | null) => (typeof x?.prova === 'string' ? { prova: x.prova.trim() } : {});
  function da(j: unknown): DomandaLezione[] {
    const o = ogg(j), out: DomandaLezione[] = [], str = (x: unknown) => Numeri.lettere(typeof x === 'string' ? x : '');   // 22/12 notte: «v_o» → «v₀», lettere cirilliche
    for (const x of lista(o?.domande).map(ogg)) {
      if (!x || out.length >= 5) continue;
      const q = str(x.q).trim(), op = Array.from(new Set(lista(x.opts).map(y => str(y).trim()).filter(y => y && !monca(y)))), g = str(x.giusta).trim();
      const giusta = /^[a-e]$/i.test(g) && !op.includes(g) ? op[g.toUpperCase().charCodeAt(0) - 65] : op.find(y => y.toLowerCase() === g.toLowerCase());
      if (q && giusta && op.length >= 3 && op.length <= 5) out.push({ q, opts: ordina(q, op), giusta, spieg: intera(str(x.spieg)), ...prova(x) });
    }
    const p = ogg(o?.perche), pq = str(p?.q).trim();
    const attesa = intera(str(p?.attesa)); if (pq && attesa) out.push({ q: pq, giusta: attesa, perche: true, ...prova(p) });
    return out;
  }
  // ---------- N79: la domanda riguarda ciò che è stato spiegato? (0 token) ----------
  const CIT = /\[pp?\.\s*[0-9ivxlcdm][^\]]*\]/gi, SOGLIA = .5;
  /** Tutto ciò che la schermata ha spiegato: ogni livello scritto e le rispiegazioni dopo un errore. */
  const spiegato = (sc: SchermataLezione) => [sc.testo, ...Object.values(sc.altri || {}).map(x => x?.testo), ...sc.domande.map(d => d.ripara)].filter(Boolean).join('\n').replace(CIT, ' ');
  const radici = (t: string) => IndicePagine.radici(Locale, t);
  /** Le radici di ogni schermata si leggono una volta sola: «Ripresi» giudica le domande di tutte le lezioni insieme (50 lezioni: da 5,7 s di blocco a CPU 4×). */
  const lette = new Map<string, Set<string>>();
  const radiciDi = (s: SchermataLezione) => { const t = spiegato(s); let r = lette.get(t); if (!r) { if (lette.size > 400) lette.clear(); lette.set(t, r = radici(t)); } return r; };
  /** Quanta parte delle parole piene della risposta giusta e della domanda sta nel testo: la risposta vale doppio, è lei che dev'essere stata spiegata. */
  function regge(d: DomandaLezione, R: { has(x: string): boolean }): number {
    const g = radici(d.giusta.replace(CIT, ' ')), q = [...radici(d.q)].filter(x => !g.has(x)), n = g.size * 2 + q.length;
    return n ? ([...g].filter(x => R.has(x)).length * 2 + q.filter(x => R.has(x)).length) / n : 1;
  }
  /** Lezioni già fatte (domande senza `prova`): quella che è di un altro concetto, o di nessuno, non conta più per la padronanza. Si decide a ogni
   *  apertura e non si scrive nel record: domande, risposte e storico restano identici. Soglia prudente: nel dubbio conta. */
  const visto = new WeakMap<DomandaLezione, '' | 'dopo' | 'no'>();
  function fuori(lz: LezioneRec, d: DomandaLezione): '' | 'dopo' | 'no' {
    if (d.prova !== undefined || d.variante) return '';
    let x = visto.get(d);
    if (x === undefined) {
      const i = lz.schermate.findIndex(s => s.domande.includes(d)); if (i < 0 || lz.schermate.slice(0, i + 1).some(s => !s.testo)) return '';   // manca una spiegazione fin qui (sync parziale): non si giudica
      const R = lz.schermate.slice(0, i + 1).map(radiciDi), v = regge(d, { has: w => R.some(r => r.has(w)) });
      const dopo = v < SOGLIA ? Math.max(0, ...lz.schermate.slice(i + 1).filter(s => s.testo).map(s => regge(d, radiciDi(s)))) : 0;
      visto.set(d, x = v >= SOGLIA ? '' : dopo - v >= .25 ? 'dopo' : v < .25 ? 'no' : '');
    }
    return x;
  }
  const conta = (lz: LezioneRec, d: DomandaLezione) => !d.nonConta && !fuori(lz, d);
  const nota = (lz: LezioneRec, d: DomandaLezione) => { const x = d.nonConta ? 'la risposta giusta si riconosce dalla lunghezza.' : { '': '', dopo: 'qui non te l\'ho ancora spiegato.', no: 'la spiegazione non ne parla.' }[fuori(lz, d)]; return x && 'Non conta per la padronanza: ' + x; };
  /** «Perché…?»: Claude confronta la risposta con quella attesa dal libro (una chiamata JSON). */
  async function giudica(d: DomandaLezione, risposta: string, livello: LivelloAI): Promise<{ ok: boolean; commento: string }> {
    const r = await IA.chiedi([{ role: 'user', content: 'Valuta la risposta di uno studente alla domanda «' + d.q + '».\nRisposta attesa (dal libro): «' + d.giusta
      + '»\nRisposta dello studente: «' + risposta + '»\nÈ giusta se contiene l\'idea centrale, anche con parole diverse; le piccole imprecisioni non contano. '
      + '«commento», solo con la risposta attesa. Se è sbagliata: ' + carattereWind('errore') + '. Se è giusta, stesso tono: che cosa l\'ha resa giusta. Forme neutre. Solo JSON: {"ok":true|false,"commento":"2-3 frasi in italiano: cosa va e cosa manca"}' }], 'genera', { livello, tronca: false });
    const o = ogg(r.j); if (!o || typeof o.ok !== 'boolean') throw Error('giudizio illeggibile');
    return { ok: o.ok, commento: str0(o.commento).trim() };
  }
  return { da, giudica, conta, nota, ordina, spiegato, radici, regge, fuori, CIT, SOGLIA };
})();
