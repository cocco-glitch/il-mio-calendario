// 07-generatore.ts — Generatore di piani di studio (v0.19, F5).
//
// Ispirazione (ricerca 12/11): i planner per esami (StudySmarter, Exam Study Planner, Notion/Shovel)
// chiedono data dell'esame, argomenti e ore disponibili e producono un calendario che si adatta; la
// letteratura sul ripasso suggerisce tre fasi — basi → applicazione → prestazione (simulazioni a tempo) —
// con argomenti alternati tra materie (interleaving) e un secondo passaggio distanziato sui deboli.
//
// Il piano generato è un pacchetto 'piano' con id 'gen-…': affianca gli altri (non li sostituisce),
// compare in Oggi, nel calendario e nel ritardo, e si ripianifica con lo stesso pulsante.
// Le opzioni restano nel piano (campo 'generato') così «Rigenera» lo ricostruisce con i dati di oggi.
// 25/12: il calcolo del piano sta in su-richiesta/07-generapiano.ts (chunk piano-schede.js); qui ciò che serve anche altrove.

interface OpzGen {
  titolo: string; esame: string; inizio: string; modo: 'teoria' | 'raffinamento';
  argomenti: string[];          // chiavi di sotto-step (o 'TXT-n' per argomenti incollati)
  testi?: Record<string, string>;
  deboliPrima: boolean;
  giorniSett: number[];         // 0 = domenica … 6 = sabato
  ore: number; minArg: number;
  riservaOgni: number; simulazioni: number; finale: number; riposo: boolean; secondoGiro: boolean;
}
interface PianoGen extends PkPiano { generato: OpzGen; capienza: number; }

const Generatore = (() => {
  /** Quanto è debole un sotto-step (0 = solido, 1 = da rifare): punteggi, schede da rifare, ricordo. */
  /** Ha dati veri (punteggi o ripassi)? Senza, la debolezza è una stima neutra (0.6). */
  function haDati(k: string): boolean {
    const t = Studio.trovaSotto(k); if (!t) return false;
    return Ripassi.ricordo(k) != null || Studio.schedeDi(t.sub).some(s => { const p = Studio.prog(s.id); return !!(p && p.fatta && p.punteggio != null); });
  }
  function debolezza(k: string): number {
    const t = Studio.trovaSotto(k); if (!t) return .5;
    const sch = Studio.schedeDi(t.sub).filter(s => s.tipo === 'P');
    const pt = sch.map(s => Studio.prog(s.id)).filter(p => p && p.fatta && p.punteggio != null).map(p => p!.punteggio!);
    let w = pt.length ? 1 - pt.reduce((a, b) => a + b, 0) / pt.length / 100 : .6;
    w += Math.min(.3, sch.filter(s => { const p = Studio.prog(s.id); return p && p.daRifare; }).length * .1);
    const r = Ripassi.ricordo(k); if (r != null && r < .8) w += (.8 - r) * .5;
    return Math.max(0, Math.min(1, w));
  }
  /** Tutti i sotto-step disponibili, con materia e debolezza. */
  function catalogo(): { k: string; t: string; m: string; w: number; dati: boolean }[] {
    const out: { k: string; t: string; m: string; w: number; dati: boolean }[] = [];
    for (const pk of Studio.pkStep()) for (const ma of pk.materie) for (const s of ma.sottostep) out.push({ k: s.k, t: s.titolo, m: ma.m, w: debolezza(s.k), dati: haDati(s.k) });
    return out;
  }
  function elimina(id: string): void { Stato.elimina('pk-' + id); }
  return { debolezza, catalogo, elimina };
})();

// ---------- Ingresso ----------
/** Avvio di «Crea piano» dalle schede: `base` e `sostituisci` per «Rigenera». */
type AvvioSchede = { base?: Partial<OpzGen>; sostituisci?: string };
/** I4 (23/12): un solo ingresso e un solo modulo, «Crea piano»; dentro, «Parti da» sceglie tra libro o indice e schede dei corsi
 *  (via la scelta a tre del BP6 e la procedura in 5 passaggi). */
function scegliPiano(): void { PianiAI.apri(); }

/** Senza piano: «＋ Crea piano». Con un piano: la nota di pausa e la riga dei piani AI («Prepara la giornata»);
 *  redesign Piano (14/12): le altre azioni stanno tutte nel menu unico di menuPiano(). */
function bottoniGeneratore(p?: PkPiano): HTMLElement | null {
  if (!p) return h('div.bottoni', null, h('button.btn', { onclick: () => scegliPiano() }, '＋ Crea piano'));
  const dove = studioNuovo() ? 'nel menu che si apre dal nome del piano.' : 'in «Gestisci».', nas = Studio.nascosto(p.id), ai = PianiAI.eAI(p), riga = PianiAI.bottoni(p);
  return nas || riga ? h('div', null, nas ? h('div.tenue.piccolo', null, ai ? '⏸ Piano in pausa: non compare in Oggi, nel calendario, nei ritardi e nei ripassi. «▶ Riprendi il piano» è ' + dove : '🙈 Piano nascosto: non compare in Oggi, nel calendario, nei ritardi e nei ripassi. «Mostra di nuovo» è ' + dove) : null, riga ? h('div.bottoni', null, riga) : null) : null;
}
/** Redesign Piano (14/12, scelta dell'utente «tutte nel ⋯ unico»): un solo menu «Gestisci» per ogni tipo di piano
 *  (prima: 2-5 pulsanti per i piani dalle schede e generati, un menu a parte per i piani AI). Ripianifica sta nel righello. */
const menuPiano = (p: PkPiano): HTMLElement => tendina('Gestisci ▾', () => vociPiano(p), 'Altre azioni del piano');
/** Le stesse voci, in «Studio unico», stanno nel menu sul nome del piano (22/12). */
function vociPiano(p: PkPiano): VoceTendina[] {
    const gen = /^gen-/.test(p.id) ? p as PianoGen : null, nas = Studio.nascosto(p.id), ai = PianiAI.eAI(p);
    return [{ testo: '＋ Crea piano', azione: () => scegliPiano() }, { testo: 'Preparazione del piano', azione: () => apriPreparazione(p) },
      ...(ai ? PianiAI.voci(p) : [
        nas || Studio.pkPiani().length > 1 ? { testo: nas ? '👁 Mostra di nuovo' : '🙈 Nascondi', azione: () => { Studio.nascondiPiano(p.id, !nas); disegna(); } } : null,
        gen ? { testo: '↻ Rigenera con i dati di oggi', azione: () => PianiAI.apri(false, { base: { ...gen.generato, inizio: gen.generato.inizio < ymd(new Date()) ? ymd(new Date()) : gen.generato.inizio, argomenti: gen.generato.argomenti.filter(k => /^TXT-/.test(k) || !Studio.stepFatto(k, gen)) }, sostituisci: gen.id }) } : null,
        Stato.prendi('pk-' + p.id) ? { testo: '🗑 Elimina il piano', pericolo: true, azione: async () => {
          if (await chiedi('Eliminare «' + p.titolo + '»?', [{ testo: 'Elimina il piano', valore: 'si', pericolo: true }],
            'Rimuovi solo il piano. Le schede fatte e i punteggi restano.') !== 'si') return;
          if (Studio.nascosto(p.id)) Studio.nascondiPiano(p.id, false);
          Generatore.elimina(p.id); UI.studioPiano = ''; UI.pianoScorso = false; disegna();
        } } : null])];
}
