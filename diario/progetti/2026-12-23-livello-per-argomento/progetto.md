# Livello per argomento: da zero, da rinforzare, da ripassare (idea dell'utente, 23/12 sera)
IN CODA: parte dopo Ricalcola (via B) o quando si libera un posto. Nessun codice adesso.

## L'idea dell'utente
«Da zero, Ripasso, Raffinamento» oggi non distingue quasi niente. Partendo da programma e fonti scelte, l'app (possibilmente a 0 token) guarda che cosa c'è già, la riuscita dello studente per argomento e ciò che ha scelto di ripassare; poi la lezione è passo passo per le cose nuove e dà per scontato quello che lo studente ha già studiato e applicato. Meno token.

## Che cosa c'è oggi (letto su b596b72c)
- `livelloPartenza` è UNO per tutto il piano e lo dichiara lo studente. Cambia i minuti (`MOLT`: 1 / 0,55 / 0,35, 07-pianificatore.ts:173), il consiglio sugli esercizi L3 (:683) e una riga del prompt della mappa (07-mappapiano.ts:193).
- La lezione NON lo riceve: `Lezione.nuova` (07-lezione.ts:507) prende libro, pagine, titolo, materia, voce, piano e livello di spiegazione.
- La lezione sa già qualcosa: `conosce` (07-lezione.ts:218) passa al prompt i concetti solidi («Usali senza spiegarli») e i fragili. Agisce sulle parole, non sulla forma né sul numero delle schermate.
- Programma d'esame → unità dell'indice: esiste, 0 token (07-programmapiano.ts).
- Biblioteca nel piano: un libro per l'indice più altri PDF. Scegliere una cartella intera: da verificare, non trovato in 07-pianocrea.ts.

## Proposta
1. Stato per ARGOMENTO, a 0 token, dalla stessa funzione di Ricalcola: Nuovo, Da rinforzare, Da ripassare, Solido. Conta la riuscita (quiz, carte FSRS, domande delle lezioni) e quanto tempo è passato. Una fonte presente o una lezione solo aperta non provano che si sappia.
2. Pochi dati = Nuovo, oppure 3 domande di prova. Mai «lo sa» per silenzio. Soglie da tarare sui dati, non a gusto.
3. Crea piano: «Automatico» al posto di un livello unico, con l'elenco correggibile (stessa anteprima di Ricalcola). «Tutto da zero» resta.
4. Lezione: Nuovo = com'è adesso. Da rinforzare = piena sui punti sbagliati, breve sul resto. Da ripassare = prima le domande, poi spiega solo ciò che si sbaglia. Solido = niente lezione, solo ripassi. Sempre «Spiegamelo da zero».
5. Biblioteca: scegliere una cartella come insieme di fonti del piano.

## Da provare prima di scrivere codice
- Token veri di una lezione piena e di una breve sullo stesso argomento (schermate, chiamate, ingresso e uscita).
- Quanto spesso lo stato sbaglia: «lo sa» su cose che poi si sbagliano è l'errore grave.
- Giudizio alla cieca fra lezione piena e breve, almeno 3 materie, italiano e inglese.

> **23/12, 19:10Z: superato in parte dallo studio di E** (`docs/scouting/2026-12-23-livello-per-argomento.md`, 314f9246): niente 4 stati nuovi, si decide per concetto; il 60% non regge come stima.
