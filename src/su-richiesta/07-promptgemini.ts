// 07-promptgemini.ts — 24/12 (spazio in app.js): il prompt da copiare in un'altra AI, uscito identico da 07-neuro.ts. Lo usa solo «Scrivi o importa domande».
function promptGemini(o: { argomento: string; materia?: string; archetipo?: string; n: number; testo?: string; stepId?: string; libro?: string }): string {
  return [
    'Sei un autore di quiz didattici. Genera ' + o.n + ' domande su: ' + o.argomento + (o.materia ? ' (materia: ' + o.materia + ')' : '') + '.',
    o.archetipo && Neuro.LENTI[o.archetipo] ? 'Taglio disciplinare: ' + Neuro.LENTI[o.archetipo] + '.' : '',
    'Rispondi SOLO con un array JSON valido (niente markdown, niente commenti, niente virgole finali). Ogni elemento:',
    '{"t":"mcq","lv":"Sbarramento|Applicativo|Trabocchetto|Problema","q":"testo","o":["CORRETTA","distrattore1","distrattore2","distrattore3","distrattore4"],',
    ' "e":["Cosa chiede: …","Il concetto: …","Passaggi: …","In sintesi: …"],"ew":["perché distrattore1 è sbagliato", "…x4"],',
    ' "bloomLevel":1-4,"distractorTypes":{"1":"misconception|inversione_causa|confusione_termine|caso_limite|plausibile_generico", "2":"…","3":"…","4":"…"},',
    ' "spiegazione":"max 60 parole","subtopic":"micro-argomento","sourceRef":{"libro":"' + (o.libro || '') + '","capitolo":"","pagina":"","stepId":"' + (o.stepId || '') + '"}}',
    'Per i completamenti: {"t":"fill","q":"frase con …… al posto della risposta","a":["risposte accettate"],"show":"risposta","e":[…],"bloomLevel":1-2,"subtopic":"…"}.',
    'Regole: la corretta è SEMPRE o[0] e NON è la più lunga; 5 opzioni distinte; bloomLevel 1=richiamo, 2=comprensione, 3=applicazione/calcolo, 4=analisi; distribuisci i livelli (almeno un terzo a 3–4); non più di 2 domande di fila sullo stesso subtopic; italiano corretto.',
    o.testo ? 'Testo di partenza:\n"""\n' + o.testo.slice(0, 60000) + '\n"""' : '',
  ].filter(Boolean).join('\n');
}
// 26/12 (spazio in app.js): usciti da 07-neuro.ts, li usa solo «Scrivi o importa domande»: riconoscere un JSON incollato e lo stato delle schede di uno step.
const ScriviQuiz = (() => {
  /** Scout B1 19/12: c'è JSON da leggere? Un'apertura di struttura ([{  ["  {"  anche con virgolette tipografiche), ovunque nel testo
   *  (preambolo del chatbot, ```json). Prima bastava una «[»: le pagine del libro con «[p. N]» finivano nel lettore JSON e davano errore. */
  const sembraJson = (t: string): boolean => /\[\s*[{"“]|\{\s*["“]/.test(String(t || ''));
  const STATI_PIPE: StatoPipe[] = ['bozza', 'pronta', 'verificata'];
  const statoPipe = (x: any): StatoPipe => STATI_PIPE.includes(x) ? x : 'bozza';
  function copertura(domande: any[]): { quizBankCount: number; bloom: Record<BloomN, number>; mancanti: BloomN[]; pct: number } {
    const b: Record<BloomN, number> = { 1: 0, 2: 0, 3: 0, 4: 0 }; for (const d of domande) b[Neuro.bloom(d)]++;
    const mancanti = ([1, 2, 3, 4] as BloomN[]).filter(k => !b[k]);
    return { quizBankCount: domande.length, bloom: b, mancanti, pct: Math.round((4 - mancanti.length) * 25) };
  }
  const prossimoStato = (s: StatoPipe): StatoPipe => STATI_PIPE[(STATI_PIPE.indexOf(statoPipe(s)) + 1) % 3];
  return { sembraJson, copertura, prossimoStato };
})();
