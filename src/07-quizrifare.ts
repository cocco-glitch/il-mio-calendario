// 07-quizrifare.ts — v0.58 (Q2): «🎯 Quiz da rifare».
//
// Lo SRS per domanda (statq.neuro.due, BP3) prima era letto solo dentro un quiz già aperto: la promessa
// «tornano già oggi in cima al ripasso» non si avverava. Qui le domande scadute (illusioni di competenza in testa)
// diventano un quiz unico, proposto in Studia ora e nella card «Adesso» di Oggi. ~1 minuto a domanda, massimo 10.
// Sorgenti delle domande: archivi del dispositivo dalla facciata ArchivioQuiz (U-030), schede del proprietario (Banca).
// In v0.59 diventa l'adapter di CodaRipasso per questa sorgente.

const QuizRifare = (() => {
  const MAX = 10;
  const qcreato = (sk: string) => { const r = /^qc-/.test(sk) ? Stato.prendi<QCreato>(sk) : null; return r && !r.deleted ? r : null; };
  /** La domanda si può ricostruire? (le serie generate 🎲 no: cambiano i numeri a ogni giro)
   *  U-077: per i quiz creati in app e i pacchetti la domanda deve esserci ancora: dopo «Modifica» (va in «da rivedere»)
   *  o «Elimina» la sua statq resta, con lo storico, ma non conta più tra le dovute. Le schede del proprietario si leggono
   *  solo in modo asincrono: per loro basta la scheda. */
  const risolvibile = (s: StatQ) => {
    const m = Stato.prendi<ModQ>('mq-' + s.id.slice(3)); if (!s.sk || m?.nascosta) return false;
    const l = ArchivioQuiz.scheda(s.sk);   // U-030 A1: quiz creati in app e pacchetti dalla facciata (domande nascoste escluse)
    return l ? !!m?.nuova || l.some(d => 'sq-' + d.id === s.id) : !!trovaScheda(s.sk);
  };
  const urgenza = (s: StatQ) => s.neuro && s.neuro.tag && s.neuro.tag.includes('illusione_competenza') ? 0 : 1;

  /** Record statq con ripasso scaduto entro `giorno` (incluso), illusioni prima, poi i più vecchi. */
  function dovute(giorno = ymd(new Date())): StatQ[] {
    return Stato.tutti<StatQ>('statq').filter(s => !s.deleted && s.neuro && Ripassi.dovuta(s, s.neuro.due, giorno) && risolvibile(s))
      .sort((a, b) => urgenza(a) - urgenza(b) || (a.neuro!.due < b.neuro!.due ? -1 : a.neuro!.due > b.neuro!.due ? 1 : 0));
  }
  const conta = (giorno?: string) => dovute(giorno).length;
  /** Minuti stimati: ~1 a domanda, al massimo MAX domande. */
  const minuti = (n = conta()) => Math.min(MAX, n);

  /** Ricostruisce le domande (al massimo MAX) con le immagini delle schede del proprietario. */
  async function domande(max = MAX, ids?: ReadonlySet<string>): Promise<{ domande: DomB[]; immagini: Record<string, string>; materia: string }> {
    const out: DomB[] = [], imm: Record<string, string> = {}, cache = new Map<string, DomB[]>();
    let materia = '';
    for (const s of dovute()) {
      if (out.length >= max) break;
      if (ids && !ids.has(s.id)) continue;
      let lista = cache.get(s.sk);
      if (!lista) {
        const loc = ArchivioQuiz.scheda(s.sk), t = !loc ? trovaScheda(s.sk) : null;
        if (loc) lista = loc;
        else if (t) { try { const b = await Banca.scheda(t.pk, t.m, t.micro, t.s); lista = b.domande; Object.assign(imm, b.immagini); } catch (e) { console.warn('QuizRifare: scheda non caricata', s.sk, e); lista = []; } }
        else lista = [];
        cache.set(s.sk, lista);
      }
      const d = [...lista, ...Banca.aggiunte(s.sk, lista)].find(x => 'sq-' + x.id === s.id);
      if (d) { out.push(d); if (!materia) { const qc = qcreato(s.sk), t = trovaScheda(s.sk); materia = qc ? qc.materia : t ? t.m : s.sk.split('-')[0]; } }
    }
    return { domande: out, immagini: imm, materia };
  }

  async function avvia(chiudi?: () => void, ids?: readonly string[]): Promise<void> {
    const r = await domande(MAX, ids && new Set(ids));
    if (!r.domande.length) { avviso('Nessun quiz da rifare oggi. 🎉'); return; }
    apriLista(r, 'Quiz da rifare', '🎯 Ripasso delle domande scadute · ' + plurale(r.domande.length, 'domanda', 'domande'), chiudi);
  }
  /** Un quiz fatto di domande prese da più archivi (anche «Allenati su queste» di Progressi). */
  function apriLista(r: { domande: DomB[]; immagini: Record<string, string>; materia: string }, titolo: string, occh: string, chiudi?: () => void): void {
    const pk = { tipo: 'step', id: 'qr', step: 0, titolo: '', aggiornato: '', risorse: { libri: {}, quiz: {} }, materie: [] } as unknown as PkStep;
    const s = { id: 'qr-' + ymd(new Date()) + (chiudi || titolo === 'Quiz da rifare' ? '' : '-' + impronta(titolo + r.materia)), k: 1, n: 1, titolo, tipo: 'P', problemi: false, pagine: '', quizFile: '' } as SchedaS;
    QuizApp.apri(pk, r.materia, titolo, s, () => r.domande, { occh, titolo, chiudi, immagini: r.immagini });
  }

  return { risolvibile, dovute, conta, minuti, domande, avvia, apriLista, MAX };
})();
