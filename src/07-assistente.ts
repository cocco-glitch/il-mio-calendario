// =====================================================================
// 07-assistente.ts — v0.42 ASSISTENTE DELLA HOME: punto d'ingresso.
// 06/12 (peso di app.js): riconoscimento AI, azioni e foglio di conferma stanno nel chunk assistente.js
// (src/su-richiesta/07-assistenteai.ts), caricato al primo invio dal campo di Oggi (07-rapido) o da chi
// chiama chiedi/capisci. Qui resta solo eRapida, sincrona: decide a ogni tasto l'anteprima del campo.
// =====================================================================

const sceltaTra = (...a: Parameters<typeof chiedi>) => chiedi(...a);   // la scelta con i pulsanti: dentro Assistente «chiedi» è un'altra cosa
const Assistente = (() => {
  const carica = (): Promise<void> => caricaChunk('assistente.js', () => typeof AssistenteAI !== 'undefined');
  /** Mostra le azioni capite e le esegue (nel chunk); se il chunk non arriva lo dice, senza perdere la frase in silenzio. */
  const chiedi = (frase: string): Promise<void> => carica().then(() => AssistenteAI.chiedi(frase),
    () => avviso('L\'assistente non si è caricato: serve la connessione la prima volta.', 10000, undefined, [{ testo: 'Riprova', fn: () => { void chiedi(frase); } }]));
  /** Traduce la frase in azioni con l'AI (nel chunk). */
  const capisci = (frase: string): Promise<AzioneA[]> => carica().then(() => AssistenteAI.capisci(frase));
  /** 15/12 (voce 113): eventi e promemoria li legge Claude (nel chunk); senza Claude o rete, o se il chunk non arriva, la lettura locale. */
  const leggi = async (f: string, r: Rapido): Promise<Rapido | 'foglio' | null> => {
    const o = giaCe(f, r);
    if (o) {
      const s = await sceltaTra('Intendi modificare «' + o.ev.titolo.slice(0, 60) + '», ' + fmt(o.inizio, { weekday: 'short', day: 'numeric', month: 'short' }) + (o.ev.tuttoIlGiorno ? '' : ' ' + hm(o.inizio)) + '?',
        [{ testo: 'Modifica', valore: 'mod', consigliata: true, sotto: 'Si apre l’evento: lo cambi o lo elimini tu.' }, { testo: 'Crea nuovo', valore: 'crea', sotto: descriviRapido(r) }], '«' + f.slice(0, 80) + '»');
      if (s === 'mod') apriEvento(o.ev, o);
      return s === 'crea' ? conAI(f, r) : null;
    }
    const c = daCambiare(f, r); if (!c) return conAI(f, r);
    const s = await sceltaTra('Vuoi cambiare una cosa che c’è già?', [{ testo: c.q ? 'Cerca «' + c.q + '»' : 'Apri quel giorno', valore: 'cerca', consigliata: true, sotto: 'La trovi e la cambi o la elimini tu.' },
      { testo: r.tipo === 'evento' ? 'Crea un evento' : 'Crea un promemoria', valore: 'crea', sotto: descriviRapido(r) }], '«' + f.slice(0, 80) + '»');
    if (s === 'cerca') { if (c.q) { UI.q = c.q; vai('cerca'); } else vai('cal', 'giorno', r.giorno); }
    return s === 'crea' ? r : null;
  };
  const conAI = (f: string, r: Rapido): Promise<Rapido | 'foglio' | null> => IA.claude && navigator.onLine ? carica().then(() => AssistenteAI.leggi(f, r), () => r) : Promise.resolve(r);
  /** Una frase è «da calendario veloce» se ha una data o un orario chiari (la gestisce 07-rapido, offline). */
  function eRapida(f: string): boolean {
    const n = norm(f), r = interpreta(f);
    if (!r) return false;
    // 15/12 (voce 116, utente): i verbi di comando contano ovunque; nomi e domande solo in testa («domani alle 9 lezione di anatomia» è un evento)
    if (/\b(crea|creami|fammi|apri|cerca|trova)\b|^\s*(quiz|flashcard|carte|appunt|lezione|studia|pacchett|come si|come faccio|dove|cos[ae])\b/.test(n)) return false;
    // U-063: due richieste nella stessa frase vanno all'assistente, che le mostra separate (prima diventavano un solo promemoria)
    if ((Locale.capisci(f) || []).length > 1) return false;
    return !!(r.ora || r.dataEsplicita || r.rrule || r.tipo === 'task');
  }
  return { chiedi, capisci, eRapida, leggi };
})();
