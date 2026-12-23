# Ricalcola: non togliere argomenti necessari (segnalazione dell'utente, 23/12 sera)
«Prima mi tirava fuori pochi argomenti, adesso 45.» Main b596b72c. Prove: `node prova.mjs`, `CAP=480 node cause_run.mjs` (piano FINTO: 90 unità, 12 h, esame 11/01). I dati veri dell'utente non sono stati letti.

## Cause trovate nel codice
1. **Il fatto non si vede.** `AdattaPiano.stato` (07-adattapiano.ts:19-48) conta solo la spunta (`Studio.stepFatto`) e i minuti di timer o lezione (al più 90 %). Lezione finita, quiz risposti e carte viste non contano, anche se `Materiali.stato` (07-materiali.ts) li conosce già.
2. **Tetto nascosto.** Con «Personalizzata» le ore arrivano a 14, ma `capAnal` = 230′ al giorno (L1 + L3) resta quello del livello 3 (07-pianificatore.ts, compilaTimelineNeuro). La stima (`calcolaFattibilita`) non lo sa e dice «ci sta». Simulazione a 12 h: 58 argomenti su 90 hanno la lezione, 32 no; 125′ al giorno di «Offloading». Col tetto a 480′: 90 su 90.
3. **Gradino salvato.** `modifica` copia `v0.gradino`: il gradino scelto una volta si riapplica in silenzio anche se le ore cambiano; dal 3 in su le ore scritte non contano più (`vincoliDi`: la giornata intera).
4. **Più piani.** Le quote del gruppo si fissano alla creazione. Piani creati separatamente: chi si ricalcola per ultimo prende gli avanzi (`altriAI`), e le ore al giorno sono per piano, non per persona.

## Passo 1 (calcolo)
- Lavoro fatto = spunta O materiali svolti dell'unità. Lezione: quota = parti viste. Quiz: quota = domande con risposta (le sbagliate vanno in «Rifai», non rimettono l'argomento). Carte: quota = viste almeno una volta. CREATO MA NON SVOLTO = 0.
- Mai doppio conteggio con timer e spunte: vale il massimo, non la somma. Il ritmo resta sui soli minuti misurati.
- Una voce riconosciuta resta nel piano come fatta; se l'utente la segna «da fare», vince l'utente.
- Personalizzata: niente tetto analitico né riempitivo finché c'è studio in coda; resta una riga di avviso. I livelli 1–3 non cambiano.
- Stima e calendario devono concordare: se la stima dice «ci sta», 0 lezioni fuori. Test che lo controlli.
- Ricalcola non riapplica da solo un gradino se le ore o la data cambiano: rifà la stima.
## Passo 2 (aspetto e più piani): l'utente ha scelto la via B (23/12, «si a tutte e 3»)
Anteprima prima di salvare con «Già fatti, Restano, Fuori», correggibile; ore della giornata condivise fra tutti i piani attivi in base al lavoro rimasto e ai giorni che mancano; gradini solo se le ore non bastano, mai riapplicati da soli; Annulla prima e dopo.

## Causa 5, trovata il 23/12 alle 18:10Z: valanga di ripassi
`chiudi(c, f0.data)` ancora i ripassi alla data del fatto; quelli scaduti cadono tutti sul primo giorno. Con 45 unità fatte l'1/12: 120 ripassi (600′) il primo giorno, 61 il secondo, la stessa unità più volte al giorno. Prova: `DF=2026-12-01 node ripassi.mjs`. Va chiusa insieme al riconoscimento dei materiali: mai due ripassi della stessa unità in un giorno, arretrati sparsi con un tetto, nessun ripasso cancellato.
