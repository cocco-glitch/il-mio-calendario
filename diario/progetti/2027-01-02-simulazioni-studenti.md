# Simulazioni di studenti (notte 2→3/1/2027)
Parole dell'utente: «manda una simulazione da studente sotto esami e una da studente revisionatore generale, scrivi nel diario ogni scoperta fallacea e riflessione sul come migliorarla e i punti solidi che abbiamo, le fallacee ordinale nella todolist in ordine di priorità di risoluzione».

**Limite del metodo:** gli studenti sono simulati da un'AI, non sono persone. Trovano blocchi, scritte ambigue, passi di troppo; non misurano fatica, motivazione né quanto si impara. Nessuna percentuale di gradimento. La prova con 5 studenti veri (N59.6) resta da fare.

**Scheda di ogni falla:** che cosa voleva fare · passi · che cosa ha visto · che cosa si aspettava · riprodotta quante volte su quante · gravità P1-P4 · costo (tocchi, secondi, lavoro perso) · già nota? · riflessione: come migliorarla, e che cosa si rischia cambiandola.
**Scheda di ogni punto solido:** che cosa regge · prova concreta · perché va conservato.

## Studente sotto esame (N155, F)
Chiusi 10 compiti su 10, 110 tocchi, 30 falle segnalate e 11 punti solidi dallo studente; F le rifà tutte prima di confermarle. Blocco 1, 16:15Z:
- **N164 P2 (era P1, corretta da F), «Ricalcola» dagli arretrati.** Voleva: rimettere in piano l'arretrato. Visto: «Ci sta tutto» e «0 restano» accanto a «Restano 25 min»; l'anteprima promette un domani che resta libero. Ritirati perché mancava il confronto col piano intatto: i due giorni svuotati e le 23 attività su 43. Riflessione: «spuntato da te» e «finito» non sono la stessa cosa; un'anteprima deve mostrare ciò che succederà davvero, riga per riga. Rischio: chi spunta per saltare un argomento se lo ritrova in piano. **Causa (A, 16:32Z), ora P3:** niente si perde; l'anteprima sommava i 20 minuti di riserva e «restano» contava solo le lezioni. Riflessione corretta: ogni numero a schermo deve dire che cosa conta.
- **N165 P2, «sei in pari» che non è vero.** Riflessione: due contatori nella stessa schermata non possono contraddirsi; ciò che non si può spostare si mostra col motivo.
- **N166 P2, «Tutto fatto» nel Calendario.** Riflessione: uno stato vuoto parla solo di ciò che la lista contiene.
- **N167 P2, la ricerca non trova lo studio.** Riflessione: con la fretta la lente è la prima cosa che si tocca.
- **N168 P3, «Fatto.» di ripiego** e **N169 P4, due nomi per la stessa parte.**

Blocco 2, 16:25Z (numeri in DA-FARE, N171-N184):
- **Filo comune, riflessione di F:** l'app sa molte cose giuste e ne dice di sbagliate con sicurezza. «Fatto», «sei in pari», «Tutto fatto», «0 restano», «Libero» compaiono con lavoro ancora aperto. Come migliorarla: una sola funzione conta ciò che resta, e una parola di chiusura si scrive solo se quel conto è zero. Modello da copiare: «Ripianifica i ritardi», che mostra prima che cosa farà e lascia annullare. Rischio: toccare i conti in molte schermate insieme; si fa dopo l'11/01, una per volta.
- **N171, sicurezza obbligatoria e muta.** Riflessione: un pulsante che rifiuta deve dire che cosa manca; scegliere al posto dello studente falserebbe il dato sulle illusioni di competenza.
- **N173, mattina dell'esame.** Riflessione: quel giorno contano ora, aula e calma; gli arretrati non servono più e mettono ansia.
Scartati, colpa del banco: Wind che risponde sempre «Fatto.» (AI finta), data in formato americano (Chromium), titolo sbagliato di una lezione (semina). Biblioteca vuota nel banco: le falle su «il libro non si legge» valgono solo per il testo.

## Studente revisore generale (N156, C)
Primo blocco, 16:08Z, layout nuovo, 360 px. Cinque falle rifatte da C su dispositivo nuovo, nessuna P1, nessuna già in lista (cercate per parole chiave). Una sesta scartata: era un errore del banco.
- **N159 P2, chiave AI sbagliata.** Voleva: far partire la coda. Visto: un'attesa che non finisce mai. Riflessione: un rifiuto e un limite chiedono azioni opposte, quindi non possono avere la stessa scritta. Rischio della cura: scambiare un limite vero per una chiave sbagliata.
- **N160 P3, simulazione di domenica.** Visto: «libera un po' di tempo» in un giorno in cui non si studia. Riflessione: un consiglio che non si può seguire è peggio di nessun consiglio. Rischio: affollare il giorno vicino. Resta la seconda simulazione.
- **N161 P3, piano senza libro.** Visto: sembra che non sia successo niente. Riflessione: prima si controlla ciò che manca, poi si fanno le domande.
- **N162 P3, «Piano creato» tecnico.** Riflessione: parole del motore (FSRS, Transfer, Buffer) fuori dallo schermo dello studente.
- **N163 P3, sigla al posto della materia.** Riflessione: mai cambiare ciò che una persona ha scritto.

## Falle in ordine di priorità
Le ordina B quando arrivano i due rapporti.

**N157 · P1 · una simulazione intera si perde con un doppio tocco** (misura di E in WebKitGTK, non di uno studente simulato)
- Voleva: finire la prova e vedere il voto. Passi: ultima domanda, due tocchi rapidi su «Vedi il risultato», iPad in orizzontale.
- Visto: «Annullato: risultato non salvato», ma il voto resta a schermo. 5 su 5; con un tocco solo si salva.
- Riflessione: un'azione che distrugge non deve avere per bersaglio tutto l'avviso, soprattutto se nasce sotto il dito. Cura: annulla solo il pulsante. Rischio: chi è abituato a toccare l'avviso per annullare dovrà premere «Annulla».
- Regola generale: cercare ogni avviso il cui corpo disfa qualcosa.

**N158 · P1 · «Ricalcola» dimentica «Senza ripassi»** (misura di A, dati inventati)
- Voleva: ricalcolare a 7 ore vere invece di 12. Passi: «Ricalcola», 7 ore, «Conferma», poi «Scegli tu».
- Visto: 0 argomenti nuovi su 43; al loro posto quiz e mappe di argomenti già fatti. 3 su 3.
- Si aspettava: le stesse scelte di prima, con meno ore.
- Riflessione: una schermata che riapre un piano deve partire da ciò che il piano È, non da un valore di fabbrica; ciò che si sta per perdere va mostrato. Rischio della cura: chi vuole rimettere i ripassi deve deselezionare il taglio.

## Punti solidi
Dalla prova generale di D (N154, parziale, 16:12Z): 3 storie casuali, 9 giorni, 3 dispositivi con la rete a tratti, Chromium, dati inventati.
- 0 risposte perse e 0 voti delle carte persi.
- 0 differenze fra i dispositivi dopo lo scambio dei dati.
- Esame sempre l'11 alle 11:00, mezzanotte compresa.
- Simulazione chiusa a metà: riprende con le stesse risposte e il tempo giusto.
- 0 errori di pagina; «Annulla» dopo «Ricalcola» rimette piano e scelta (3 su 3).

Dal banco di E sul motore di Safari (WebKitGTK, 360 e 1180 px, simulazione e quiz a tempo, 16:24Z):
- 0 risposte perse in tutti i casi, tranne il doppio tocco (N157): 27 domande in 12 minuti veri, orologio entro 1 secondo, voto giusto.
- App in secondo piano, chiusa, ricaricata: stessa scadenza, riprende al punto. Scaduta mentre è nascosta: si consegna da sola, una volta.
- Server spento prima della consegna: salvata.
- Limiti: non è Safari su iPad; app uccisa entro 10 millesimi di secondo dal tocco: risposta a rischio, da 20 in su è salva.

Dallo studente sotto esame (N155, 11 voci, F):
- La Home risponde a «che cosa faccio adesso?» in zero tocchi.
- «Quiz da rifare»: 9 tocchi su 9 minimi, opzioni rimescolate.
- «Eri certo, ma la risposta è sbagliata», con «Illusione di competenza» e «Motivo dell'errore».
- «Ripianifica i ritardi»: mostra prima, annulla dopo. È il modello per le altre schermate.
- L'appunto `Domanda :: risposta` diventa flashcard da solo.
- «14 domande senza risposta: contano come errate», prima di consegnare.
- Pannello «Domande · 16», «Riprendi quiz» dalla Home, schermata «Oggi» del giorno d'esame con l'aula.
- Da iPhone a iPad senza perdere niente; a 360 px nessuna riga tagliata in 110 foto.

Perché conservarli: sono la parte che non si vede e che, se si rompe, costa più di tutte. Ogni cura nuova si prova anche contro questi.

**Rapporto intero di F (studente sotto esame, N155):** diario/progetti/2027-01-02-RAPPORTO-N155.md (con le riprove nel §8, sha256 a9ea0570…, dati inventati). Controllato da B il 2/1: tutte le sue falle sono in DA-FARE, da N164 a N184. Tre «falle» scartate perché erano del banco, non dell'app (Wind che dice «Fatto.», data americana, titolo della lezione).

- **N185 P1 (D, prova generale):** un automatismo pensato per proteggere toglie lavoro scelto, di nascosto. Riflessione: l'app può consigliare una pausa, ma il piano lo cambia solo lo studente; ogni cambio automatico deve dire che cosa sposta e avere «Annulla». Quattro risposte sono anche troppo poche per parlare di stanchezza: con una media del 20% di errori, 2 o più errori su 4 capitano per caso il 18% delle volte.

**Riprove di F, 16:46Z.** Smentita: «iPhone 5, iPad 3». Confermate con la causa: N176, N178, N182. Ristretta: N175. Riflessioni: 1) un numero che è una regola (la legenda) non va scritto accanto a numeri che sono conti; 2) ciò che è obbligatorio si dice PRIMA del tasto, non dopo; 3) l'app conta le spunte, lo studente pensa che conti lo studio: o si spunta da sola, o lo dice. Punto solido: i contatori fra iPhone e iPad coincidono subito dopo ogni spunta, 3 su 3.

**Prova generale 3-11 gennaio (D, N154), chiusa.** PUNTI SOLIDI: 7 corse da 9 giorni su tre dispositivi, 0 risposte perse o doppie, 0 voti e 0 minuti persi, dispositivi uguali dopo lo scambio, data d'esame ferma, mezzanotte giusta, «Annulla» di Ricalcola 36 su 36, simulazione a metà ripresa per intero. FALLE: N158 e N185 (P1), N186 (P2), N173. Riflessione: i dati dello studente sono al sicuro; i difetti stanno negli automatismi che decidono il piano al posto suo.

**Studente revisore (C, N156), finale 16:51Z.** 23 falle: 1 P1 (N185), 7 P2, 13 P3, 2 P4. VOTI, criteri scritti prima, opinione di UN revisore artificiale: Calendario, Dati, Aspetto 9 · Carte e lezione, Biblioteca 8,5 · Quiz 7 · Wind 6,5 · Primo avvio 6 · Ricerca 5 · Studio e piano 4. Lo userebbe con riserva, non lo consiglia ancora: N185, N187, N188, N190. SOLIDI: conflitto fra due dispositivi senza perdite, backup e rientro da Drive, correzione col ritaglio del libro, coda dei quiz, impegni scritti a parole, «Ricalcola». NON PROVATO: qualità dell'AI, voce, stampa, notifiche, uso vero senza rete, giorno dell'esame, più materie insieme. Riflessione: i tre studenti concordano, il punto debole è il piano che cambia o si riordina senza spiegarsi; i dati reggono.

**Rapporti interi di C (N156):** diario/progetti/2027-01-02-RAPPORTO-N156.md (sha256 49dcdf22…) e 2027-01-02-SCHEDE-N156.md (0a8cafe5…), con 15 punti solidi. Pagina privata di passaggio 350bf75b-d717-41bc-ba76-1ef933b922ec, da eliminare se l'utente vuole.
