// 07-finequiz.ts — motore unificato, blocco 5 (N4): proposta PURA del foglio «Fine quiz».
//
// Decisioni utente 26/11 (Sessione 6): `carteAuto` 'proponi' per tutti (niente più carte da ogni errore aperto);
// Sessione 7 (blocco 6): unità della carta = il CONCETTO quando la domanda ne ha uno (Concetti.assegna, `EsitoQ.con`): una carta
// per concetto, rappresentata dalla domanda peggiore (illusione > errore > fortunata), con tutte le domande in `qids`;
// le domande in ripiego (concetto non distinto) restano una carta per domanda, come nel blocco 5.
// foglio solo per i quiz nell'app (i quiz HTML non hanno certezza né distrattore: lì vale solo 'auto').
// Candidati, in quest'ordine (le risposte giuste e sicure non generano nulla):
//  1 illusione di competenza (certo ma sbagliato) → carta comparativa «“X” o “Y”? Perché?» (D12: senza dire quale) se c'è il distrattore scelto;
//  2 errore → domanda → risposta + spiegazione breve (≤ 300 caratteri);
//  3 risposta fortunata (giusta tirando a indovinare) → come l'errore, da fissare.
// «Lascia decidere all'app» è una regola dichiarata, non un peso: molti errori (≥ 6 o < 60%) = lacuna ampia → blocco note
// (riorganizzare con parole proprie), più le carte se ci sono illusioni; altrimenti carte mirate.
// Nessuna lettura di Stato, DOM o storage: i dati arrivano da 07-finequizui.ts.

type TipoCartaQ = 'illusione' | 'errore' | 'fortunata';
type SceltaFine = 'carte' | 'nota' | 'entrambi';
interface CandCartaQ { qid: string; tipo: TipoCartaQ; q: string; f: string; r: string; motivo: string;
  /** blocco 6: concetto (assente = carta per domanda) e tutte le domande del gruppo. */ chiave?: string; concetto?: string; qids: string[]; }
interface PrefFine { carte: boolean; appunti: boolean; suggerisci: boolean; carteAuto: 'mai' | 'proponi' | 'auto'; }
interface FineQuizP {
  solido: boolean; mostra: boolean; lacuna: boolean;
  candidati: CandCartaQ[]; nuove: CandCartaQ[]; gia: number;
  opzioni: SceltaFine[]; consiglio: SceltaFine | null; perche: string;
  min: Record<SceltaFine, number>; conta: Record<TipoCartaQ, number>;
}

const FineQuiz = (() => {
  const MAX_R = 300, MIN_CARTA = 0.5, MIN_NOTA = 5, AUTO_MAX = 5, LACUNA_N = 6, LACUNA_PCT = 60;
  const ORD: Record<TipoCartaQ, number> = { illusione: 0, errore: 1, fortunata: 2 };
  const una = (s: string) => String(s || '').replace(/\s+/g, ' ').trim();
  /** Taglia a n caratteri sul confine di parola, con «…». */
  function taglia(s: string, n: number): string {
    const x = una(s); if (x.length <= n) return x;
    const y = x.slice(0, n - 1), sp = y.lastIndexOf(' ');
    return (sp > n * 0.6 ? y.slice(0, sp) : y).replace(/[\s,;:.]+$/, '') + '…';
  }
  function tipo(e: EsitoQ): TipoCartaQ | null {
    if (e.ok) return e.caso === 'lucky_guess' ? 'fortunata' : null;
    return e.caso === 'illusione_competenza' ? 'illusione' : 'errore';
  }
  /** Testo della carta dal tipo di errore (0 token). */
  function carta(e: EsitoQ, t: TipoCartaQ): CandCartaQ {
    const giusta = una(e.giusta), s0 = una(e.spieg || ''), breve = /\bIn sintesi: (.{15,})$/.exec(s0), spieg = s0 ? taglia(breve ? breve[1] : s0, MAX_R) : '';   // 23/12: basta la regola finale, non i primi 300 caratteri dei passaggi
    if (t === 'illusione' && e.scelta) {
      // D12 (09/12, scelta dell'utente): il fronte non dice qual è la giusta (richiamo attivo); l'ordine cambia con la domanda
      const sc = una(e.scelta), ab = ['«' + taglia(giusta, 120) + '»', '«' + taglia(sc, 120) + '»'];
      if (e.q.length % 2) ab.reverse();
      return { qid: e.id, qids: [e.id], tipo: t, q: e.q, motivo: 'eri certo ma era sbagliata',
        f: e.q + '\n\n' + ab.join(' o ') + '? Perché?',
        r: giusta + '\n\n' + (e.perche ? 'Perché «' + taglia(sc, 120) + '» non va: ' + taglia(e.perche, MAX_R) : spieg) };
    }
    return { qid: e.id, qids: [e.id], tipo: t, q: e.q, motivo: t === 'illusione' ? 'eri certo ma era sbagliata' : t === 'fortunata' ? 'giusta tirando a indovinare: da fissare' : 'sbagliata',
      f: e.q, r: giusta + (spieg ? '\n\n' + spieg : '') };
  }
  /** Candidati per domanda in ordine: illusioni, errori, fortunate (dentro il tipo, l'ordine del quiz); la stessa domanda una volta. */
  function perDomanda(det: EsitoQ[]): CandCartaQ[] {
    const visti = new Set<string>(), out: CandCartaQ[] = [];
    for (const e of det) {
      const t = tipo(e), chiave = una(e.q).toLowerCase();
      if (!t || !chiave || !una(e.giusta) || visti.has(chiave)) continue;
      visti.add(chiave);
      const c = carta(e, t);
      if (e.con && !e.con.ripiego) { c.chiave = e.con.chiave; c.concetto = e.con.etichetta; }
      out.push(c);
    }
    return out.sort((a, b) => ORD[a.tipo] - ORD[b.tipo]);   // sort stabile (ES2019): dentro il tipo resta l'ordine del quiz
  }
  /** Candidati delle carte: uno per concetto (la domanda peggiore lo rappresenta, le altre entrano in qids); ripiego = per domanda. */
  function candidati(det: EsitoQ[]): CandCartaQ[] {
    const out: CandCartaQ[] = [], per = new Map<string, CandCartaQ>();
    for (const c of perDomanda(det)) {
      if (!c.chiave) { out.push(c); continue; }
      const g = per.get(c.chiave);
      if (g) { g.qids.push(c.qid); continue; }
      const nuovo = { ...c, qids: [c.qid] }; per.set(c.chiave, nuovo); out.push(nuovo);
    }
    return out;
  }
  /**
   * Proposta del foglio. `esiste(q)` dice se la carta di quella domanda c'è già (non si duplica).
   * mostra = c'è qualcosa da consolidare e almeno un'opzione permessa dalle preferenze.
   */
  function proposta(det: EsitoQ[], pct: number, pref: PrefFine, esiste: (q: string, c: CandCartaQ) => boolean = () => false): FineQuizP {
    const cand = candidati(det), nuove = cand.filter(c => !esiste(c.q, c));
    const conta: Record<TipoCartaQ, number> = { illusione: 0, errore: 0, fortunata: 0 };
    for (const c of perDomanda(det)) conta[c.tipo]++;   // gli errori si contano per domanda, le carte per concetto
    const sbagliate = conta.illusione + conta.errore;
    const lacuna = sbagliate >= LACUNA_N || (sbagliate > 0 && pct < LACUNA_PCT);
    const carteOk = pref.carte && pref.carteAuto === 'proponi' && nuove.length > 0;
    // in 'auto' le carte le crea l'app (≤ 5): il foglio resta solo per il blocco note, quando serve davvero
    const notaOk = pref.appunti && sbagliate > 0 && (pref.carteAuto !== 'auto' || (pref.suggerisci && lacuna));
    const opzioni: SceltaFine[] = [];
    if (carteOk) opzioni.push('carte');
    if (notaOk) opzioni.push('nota');
    if (carteOk && notaOk) opzioni.push('entrambi');
    let consiglio: SceltaFine | null = null, perche = '';
    const notaSugg = notaOk && pref.suggerisci;
    if (lacuna && notaSugg && carteOk && conta.illusione) { consiglio = 'entrambi'; perche = sbagliate + ' errori: riorganizzali in un appunto con parole tue; le illusioni vanno in carte comparative.'; }
    else if (lacuna && notaSugg) { consiglio = 'nota'; perche = sbagliate + ' errori: una lacuna ampia si ripara riorganizzando, non con carte singole.'; }
    else if (carteOk) { consiglio = 'carte'; perche = 'pochi errori puntuali: ' + nuove.length + (nuove.length === 1 ? ' carta mirata basta' : ' carte mirate bastano') + '.'; }
    else if (notaSugg) { consiglio = 'nota'; perche = 'le carte di queste domande ci sono già: fissa la correzione in un appunto.'; }
    const mc = Math.max(1, Math.ceil(nuove.length * MIN_CARTA));
    return { solido: cand.length === 0 && !det.some(e => e.consultataFonte), mostra: cand.length > 0 && opzioni.length > 0, lacuna, candidati: cand, nuove, gia: cand.length - nuove.length,
      opzioni, consiglio, perche, min: { carte: mc, nota: MIN_NOTA, entrambi: mc + MIN_NOTA }, conta };
  }
  /**
   * Aggiorna una carta di concetto che esiste già (blocco 6): le domande nuove entrano in `origine.domande`; dopo un'illusione
   * la carta diventa comparativa, ma solo se il testo è ancora quello generato (`gen` = impronta): mai sovrascrivere l'utente.
   * Restituisce la carta aggiornata, o null se non cambia nulla. `impronta` = la stessa funzione hash di Carte.
   */
  function unisci(c: Carta, cand: CandCartaQ, impronta: (s: string) => string, scheda?: string): Carta | null {
    const prima = (c.origine && c.origine.domande) || [], dom = prima.concat(cand.qids.filter(q => q && !prima.includes(q)));
    const intatta = !!c.gen && c.gen === impronta(c.f + '\n' + c.r);   // senza impronta (carta vecchia): mai toccare il testo
    const comparativa = cand.tipo === 'illusione' && c.tag !== 'illusione' && intatta && cand.f !== c.f;
    const origine = c.origine?.scheda || scheda;
    if (dom.length === prima.length && !comparativa && origine === c.origine?.scheda) return null;
    const out: Carta = { ...c, origine: { ...c.origine, domande: dom.slice(-30), ...(origine ? { scheda: origine } : {}) } };
    if (cand.concetto && !c.concetto) out.concetto = cand.concetto;
    if (comparativa) { out.f = cand.f; out.r = cand.r; out.tag = 'illusione'; out.gen = impronta(cand.f + '\n' + cand.r); }
    return out;
  }
  /** Carte da creare da sole con carteAuto = 'auto': al massimo 5, nell'ordine dei candidati. */
  const automatiche = (p: FineQuizP) => p.nuove.slice(0, AUTO_MAX);
  /**
   * Modello Cornell precompilato (0 token). Spunti = righe che finiscono con «?» (regola di Appunti.sezioni);
   * niente «::» né «{{}}», così l'appunto non genera carte doppie. La sezione «Con parole mie» resta vuota per lo studente.
   */
  function cornell(det: EsitoQ[]): string {
    const cand = perDomanda(det), err = cand.filter(c => c.tipo !== 'fortunata'), fort = cand.filter(c => c.tipo === 'fortunata');
    const pul = (x: string) => x.replace(/::/g, ':').replace(/\{\{|\}\}/g, '');   // niente carte implicite (Appunti.estraiCarte)
    const dom = (q: string) => { const x = taglia(q, 160); return /\?\s*$/.test(x) ? x : x + ' — perché?'; };
    const riga: string[] = [];
    if (err.length) {
      riga.push('## Errori e correzioni');
      for (const c of err) {
        const e = det.find(x => una(x.q) === una(c.q))!;
        riga.push('- ' + dom(c.q), '  Corretta: ' + taglia(e.giusta, 200) + (e.spieg ? '. ' + taglia(e.spieg, 240) : ''));
        if (c.tipo === 'illusione' && e.scelta) riga.push('  Mi aveva convinto «' + taglia(e.scelta, 120) + '»' + (e.perche ? ': ' + taglia(e.perche, 200) : ''));
      }
    }
    const richiamo = cand.filter(c => c.tipo !== 'errore');
    if (richiamo.length) {
      riga.push('', '## Da richiamare senza guardare');
      for (const c of richiamo) { const e = det.find(x => una(x.q) === una(c.q))!; riga.push('- Sai spiegare con parole tue perché la risposta è «' + taglia(e.giusta, 100) + '»?'); }
    }
    if (fort.length && !err.length) riga.unshift('_Tutte giuste, ma ' + fort.length + ' a intuito._', '');
    riga.push('', '## Con parole mie', '');
    return pul(riga.join('\n'));
  }
  /**
   * Fase 8: modelli del blocco note dopo il quiz, tutti proposte modificabili (0 token). 'cornell' resta il predefinito;
   * gli altri: appunti liberi, guidati con domande di richiamo, riepilogo dei concetti, errori e correzioni, formule e passaggi.
   */
  const MODELLI_NOTA = { cornell: 'Cornell', libero: 'Liberi', guidato: 'Guidati', concetti: 'Concetti', errori: 'Errori e correzioni', formule: 'Formule e passaggi' };
  type ModelloNota = keyof typeof MODELLI_NOTA;
  function nota(m: ModelloNota, det: EsitoQ[]): string {
    if (m === 'cornell') return cornell(det);
    const pul = (x: string) => x.replace(/::/g, ':').replace(/\{\{|\}\}/g, ''), cand = perDomanda(det);
    const err = cand.filter(c => c.tipo !== 'fortunata'), es = (c: CandCartaQ) => det.find(x => una(x.q) === una(c.q))!;
    const r: string[] = [];
    if (m === 'guidato') {
      r.push('## Domande di richiamo', '_Rispondi senza guardare, poi controlla._');
      for (const c of cand) r.push('- ' + taglia(c.q, 160).replace(/\?*\s*$/, '?'), '  La mia risposta: ');
    } else if (m === 'concetti') {
      const per = new Map<string, { ok: number; n: number }>();
      for (const e of det) { const k = e.con && !e.con.ripiego ? e.con.etichetta : 'Senza concetto distinto', v = per.get(k) || { ok: 0, n: 0 }; v.n++; if (e.ok && e.caso !== 'lucky_guess') v.ok++; per.set(k, v); }
      r.push('## Concetti affrontati');
      for (const [k, v] of per) r.push('- ' + k + ': ' + v.ok + ' di ' + v.n + ' sicure' + (v.ok < v.n ? ' — da rivedere' : ''));
    } else if (m === 'errori') {
      r.push('## Errori e correzioni');
      if (!err.length) r.push('_Nessun errore in questo quiz._');
      for (const c of err) { const e = es(c); r.push('- ' + taglia(c.q, 160), '  Corretta: ' + taglia(e.giusta, 200) + (e.spieg ? '. ' + taglia(e.spieg, 240) : '')); }
    } else if (m === 'formule') {
      const f = det.flatMap(e => [e.giusta, e.spieg || '']).flatMap(s => s.split(/(?<=[.;])\s+/)).filter(s => /[=×÷√∑^]|\d\s*[\/*·]\s*\d/.test(s));
      r.push('## Formule e passaggi');
      if (!f.length) r.push('_Nessuna formula riconosciuta nelle risposte: scrivi qui i passaggi importanti._');
      for (const s of [...new Set(f.map(s => taglia(s, 200)))]) r.push('- ' + s);
    }
    r.push('', '## Con parole mie', '');
    return pul(r.join('\n'));
  }
  /** 16/12 notte («Prepara la giornata», docs/scouting/2026-12-16-genera-giornata.md): le domande PRONTE (già controllate dal revisore
   *  sul libro) diventano flashcard, 0 token, con la stessa forma della carta d'errore (domanda → giusta + spiegazione ≤ 300).
   *  Universalità: regole sulla forma della domanda in italiano e in inglese, nessuna parola di una materia. Restano fuori
   *  le domande che senza le opzioni non stanno in piedi: «quale delle seguenti / which of the following», «quale affermazione
   *  … è corretta / which statement … is correct», «tranne / except», le negative e la giusta «tutte / nessuna delle precedenti». */
  const OPZIONI = /\b(?:seguent[ei]|following|precedenti|above|tranne|eccetto|except|affermazion[ei]|statements?|opzion[ei]|options?|alternativ[ae]|true or false|vero o falso)\b|\b(?:quale|quali|which|what)\b[^?]{0,80}\b(?:non|not)\b/i;
  function daPronte(d: DomB[]): { qid: string; f: string; r: string }[] {
    const sp = (x: DomB) => taglia(Array.isArray(x.e) ? x.e.join(' ') : String(x.e || x.spiegazione || ''), MAX_R);
    return d.flatMap(x => { const g = x.t === 'mcq' ? (x.o || [])[0] : x.t === 'fill' ? x.show || (x.a || [])[0] : '';
      return g && !(x.t === 'mcq' && (OPZIONI.test(x.q) || OPZIONI.test(g))) ? [{ qid: x.id, f: una(x.q), r: una(g) + (sp(x) ? '\n\n' + sp(x) : '') }] : []; });
  }
  return { candidati, perDomanda, proposta, unisci, automatiche, cornell, nota, MODELLI_NOTA, taglia, AUTO_MAX, daPronte };
})();
