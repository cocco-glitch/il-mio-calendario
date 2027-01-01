# N122 e scelta di N121: la coda dei quiz si gestisce dalla schermata con l'anello (schizzo, 01/01/2027)

Nessun codice dell'app. Dati inventati, nessuna rete. I caratteri non sono qui: la pagina li cerca in `font/` (sono quelli di `public/font/`).
Prova: `python misure.py <cartella con index.html>` (41 controlli, Chromium). Base letta: `94a8e569`.

## Che cosa toglie
- la riga delle quattro fasi: la fase è scritta nella riga dell'argomento in corso;
- «e altre N unità» e l'elenco nascosto (`07-codaquizui.ts:424`): resta un elenco solo, intero;
- un secondo selettore: «Aggiungi argomenti» è la scelta di «Prepara la giornata» con chi è già in coda segnato e bloccato.

## Che cosa il motore sa già fare
- «Fai prima»: `CodaQuiz.riprendi` su un lavoro in coda scrive solo `prioritaIl`, e `prossimo()` ordina per quello.
- «Riprendi» e «Riprova»: `riprendi`, che mette anche in testa. Lo schizzo lo dice: «prima degli altri».

## Che cosa manca nel motore (letto nel codice, non provato nell'app)
1. **«Togli» oggi perde le domande pronte.** `innestaUnita` mette le domande nel quiz solo se il lavoro è completato o in pausa (`07-codaquizqualita.ts:198`) e `coperti` salta gli annullati (`07-codaquiz.ts:239`). Con il solo `annulla` su un argomento a 6 di 12 le 6 restano nel lavoro ma non si studiano. Prima si innesta (`subito`), poi si annulla.
2. **Pausa e Togli su chi sta generando buttano il lotto in volo**, già pagato: `salvaCervello` e `salvaQualita` non scrivono se il lavoro non è più `in_esecuzione` (`07-codaquiz.ts:294` e `317`). «Ferma» lo evita perché mette in pausa solo chi è in coda. Serve una richiesta «a fine lotto».
3. **Due materie, una corsa:** l'anello, «Ferma» e «Genera le mancanti» guardano un solo `pianoId` (`07-codaquizui.ts:76` e `323`). Serve un insieme di piani.
4. L'anello conta i lavori della coda: a chi è tolto va lasciata la quota già pronta (6 di 6), se no il numero delle pronte scende e sembra una perdita.

## Tempi scritti
«Circa 22 minuti per prepararle» è il tempo della generazione. Sotto c'è il posto (`.farle`, vuoto) per il tempo per farle (N120): provato a 360 px anche con testo 1,3.
