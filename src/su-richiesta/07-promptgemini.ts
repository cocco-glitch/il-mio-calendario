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
