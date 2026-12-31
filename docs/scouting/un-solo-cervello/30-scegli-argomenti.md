# N93: «Scegli tu gli argomenti» (schizzo, 31/12/2026)

L'utente sceglie a mano, in fretta, che cosa tenere negli ultimi giorni. **Solo schizzo, nessun codice dell'app.** `prototipo/scegli/`: `fai.py` lo monta, `prova.js` lo controlla. Dati finti: 239 argomenti, 272 ore, titoli dagli indici OpenStax.

**Direzione.** Una lista da spuntare, col conto delle ore fermo in basso al posto della barra dell'app. Il verde è solo della spunta. Tutto il resto scorre con la pagina.

## Scelte da controllare
1. **Il capitolo tolto lascia dentro chi ha già la lezione**, e lo dice. Per toglierlo serve un tocco apposta, con «Annulla». Se resta fuori, «Prima di confermare» lo nomina e offre «Rimettilo dentro».
2. **Cambiare le ore non cambia le spunte.** Cambia solo il conto; «Torna alla proposta» sta nel menu «⋯», con «Togli tutti» per chi parte da zero.
3. **Una materia può sforare anche se il totale ci sta:** si vede nella materia, e se l'altra ha ore libere compare «Sposta qui N ore da…».
4. **Con «Dentro» e «Fuori» la riga toccata resta al suo posto** fino al cambio di filtro: niente sparisce sotto il dito.
5. **«L'ho già studiato» non c'è.** Sarebbe un terzo stato su 239 righe e direbbe al piano una cosa diversa da «fuori» (fatto, quindi coi ripassi). C'è già «Segna fatto» nell'argomento.

## Da confermare con C
- «Le altre servono a simulazioni e revisione finale»: è la spiegazione dello schizzo per 7 ore al giorno → circa 40 ore. Va scritta solo se il motore toglie davvero quelle ore per quei motivi (ci sono anche pause e giorni già pieni).
- «I minuti contano anche i ripassi»: vero se si usano le 272 ore, falso con le 127 senza ripassi.
- Chi non entra: lo schizzo usa lo stesso ordine della proposta, materia per materia. Nell'app lo decide il motore.

## Un'obiezione sul testo
«Fuori per tua scelta» comprende anche i ~190 che ha lasciato fuori la proposta e che l'utente può non aver guardato. **Proposta di E: «Fuori»**, con sotto «Chi resta fuori lo ritrovi qui quando vuoi».

## Misure
120 schermate (320, 360, 820, 1180 px; chiaro e scuro; testo 1 e 1,3): nessun tasto sotto 44 px, nessun taglio. Giro completo coi tocchi a 360 px. A 360×780 il primo capitolo si vede senza scorrere; a 320×640 e col testo 1,3 serve scorrere. **Non provato:** Safari, VoiceOver, iPad vero.

## Tutte le scritte
- **Invito:** «Scegli tu gli argomenti» · «239 da fare, hai circa 40 ore» · dopo: «46 dentro, 193 fuori: cambia quando vuoi».
- **In alto:** «Una proposta, correggila: prima gli iniziati, poi i legati ai tuoi errori, poi i più brevi. Il piano cambia solo quando confermi.» · «Quante ore riesci a studiare davvero?» · «7 ore al giorno» · «Fino all'esame sono circa 40 ore per gli argomenti. Le altre servono a simulazioni e revisione finale.» · «Come le dividi» · «Biologia 20 ore», «Fisica 20 ore».
- **Menu ⋯:** «Torna alla proposta» · «Togli tutti».
- **Lista:** «Cerca un argomento» · «Tutti», «Dentro», «Fuori» col numero · «19 h 45 su 20 ore» · «3 argomenti, 3 h 40» · «3 su 7 dentro, 2 h 05» · «Iniziato» · «Legato ai tuoi errori» · «Lezione fatta, resta il quiz» · «Nessun argomento con questo filtro.» · «I minuti contano anche i ripassi. I 58 argomenti già fatti non cambiano.»
- **Conto:** «Hai circa 40 ore, ne hai scelte 38» · «46 argomenti su 239» · «Biologia: 2 h di troppo» · «Sposta qui 2 ore da Fisica» · «Avanti».
- **Avvisi:** «Aggiunti N argomenti.» · «Tolti N argomenti.» · «Capitolo tolto. «Glicolisi» resta: hai già fatto la lezione, manca solo il quiz.» · «Tolto «Glicolisi»: la lezione l'hai già fatta, restava solo il quiz.» · «Tolti tutti, tranne 3 argomenti con la lezione già fatta: resta solo il quiz.» · «Rimessa la proposta.» · «2 ore passate a Biologia.» · «Annulla».
- **Prima di confermare:** «Guarda i nomi: il piano cambia quando tocchi «Conferma».» · «Hai già fatto la lezione, resta solo il quiz: Glicolisi. È fra gli argomenti fuori.» · «Rimettilo dentro» · «Scelti ma non entrano», «Servono 2 h in più» · «Dentro», «39 h 30 su circa 40 ore» · «Fuori per tua scelta», «Chi resta fuori lo ritrovi qui quando vuoi» · «Nessuno.» · «Correggi» · «Conferma».
- **Dopo:** «Piano aggiornato con le tue scelte.» · «Annulla» · «Piano di prima rimesso.»
- **In Ricalcola:** «Per finire tutto servono 272 ore, ne hai circa 40. Se decide il piano, restano 46 argomenti e ne escono 193.»
