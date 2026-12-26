# Prova dei guasti: scadenze e voti (5.10, prima parte) — 25/12/2026

**Domanda:** se il codice dei ripassi si rompe in un punto, un test diventa rosso? Conta ciò che può far perdere un ripasso o programmarlo nel giorno sbagliato.

**Metodo:** 112 guasti decisi e sigillati prima di provarli (sha256 `7b678dbe…f6b34`, 25/12 13:34Z). Per ognuno: una modifica al sorgente, app ricompilata, 35 test vicini ai ripassi; un rosso vale se torna rosso una seconda volta. Senza guasto, 8 giri degli stessi 35 test: 0 rossi. E3 com'era scritto non compilava: riscritto (stesso punto, stesso danno) dopo il sigillo.

**Risultato**

| | Guasti |
|---|---|
| Già visti da un test che esegue il codice | 78 |
| Non visti, ora coperti da `test/guasti_ripassi.py` | 33 |
| Equivalenti: il comportamento non cambia | 1 (Q4) |
| Scoperti | 0 |

Le righe nuove sono state provate rosse col loro guasto due volte su due. Q1 era visto solo da un test che legge il testo del codice: ora anche da uno che guarda la coda. Nessun difetto dell'app trovato.

**Limiti**
- «Nessuno» vuol dire nessuno dei 35 test più vicini. Gli altri ~65 sono stati provati solo su C18, l'unico senza un test nuovo: lo vede `ripassi_spostati`. Qualche riga nuova può quindi ripetere un test che c'è già.
- R28 non si raggiunge con dati normali (dopo un ripasso la data è sempre da domani in poi): la riga lo fissa per dati insoliti.
- È un guasto per punto, scelto a mano: 112 su 112 non vuol dire «nessun errore possibile».
- Fuori da qui: ripassi delle domande dei quiz (5.12). La seconda parte (tetti del giorno, unione fra dispositivi, carte modificate o nate da errori, mazzi dei piani, ripasso finale) è in fondo.

| Guasto | Operazione | Che cosa succederebbe | Chi lo vede |
|---|---|---|---|
| F1 | intervallo | curva del ricordo diversa | `f2` |
| F2 | intervallo | intervallo di 0 giorni | `voti_tolti` |
| F3 | intervallo | ripassi oltre un anno | **nessuno** → `guasti_ripassi` riga F3 |
| F4 | intervallo | un giorno prima | `f2` |
| F5 | voto lo stesso giorno | secondo voto del giorno contato come ripasso a distanza | `f2` |
| F6 | voto «Di nuovo» | dimenticata: la stabilità non scende | `f2` |
| F7 | voto «Di nuovo» | dimenticata: stabilità può salire | **nessuno** → `guasti_ripassi` riga F7 |
| F8 | voto «Difficile» | Difficile vale come Bene | `f2` |
| F9 | voto «Facile» | Facile vale come Bene | `f2` |
| F10 | difficoltà | difficoltà al contrario | `f2` |
| F11 | primo voto | il primo voto non conta | `f2` |
| F12 | difficoltà | difficoltà ferma | `f2` |
| C1 | voto «Di nuovo» | dimenticata: torna fra 7 giorni | `carte_operazioni` |
| C2 | taratura | data senza i tempi dell'utente | `taratura_ricordo` |
| C3 | ritenzione | esame vicino ignorato nel voto | `calibrazione` |
| C4 | data | un giorno dopo | `taratura_ricordo` |
| C5 | ritardo | giorni passati ignorati | `taratura_ricordo` |
| C6 | ritardo | giorni previsti invece di quelli passati | `taratura_ricordo` |
| C7 | taratura | taratura salvata: si applica due volte | `taratura_ricordo` |
| C8 | conteggio | numero di ripassi fermo | `carte_operazioni` |
| C9 | conteggio | dimenticanze non contate | `memoria_unione` |
| C10 | registro | voto non scritto nel registro | `carte` |
| C11 | registro | registro tagliato a 5 | `calibrazione` |
| C12 | carta inversa | i due versi con una sola memoria | `carte` |
| C13 | voto ripetuto | due voti con la stessa chiave | `voti_tolti` |
| C14 | annulla | un voto nuovo dimentica i voti annullati | `carta_annulla` |
| C15 | annulla | «Annulla» toglie anche il voto dell'altro dispositivo | **nessuno** → `guasti_ripassi` riga C15 |
| C16 | annulla | voto annullato non segnato: può rientrare | `carta_annulla` |
| C17 | annulla | annullato il primo voto: resta una memoria vuota | **nessuno** → `guasti_ripassi` riga C17 |
| C18 | carta riscritta | voto sulla carta di prima | `ripassi_spostati` |
| C19 | anteprima | tasto «Di nuovo» dice un altro giorno | `carte` |
| C20 | anteprima | i tasti dicono giorni senza taratura | `taratura_ricordo` |
| C21 | anteprima | i tasti dicono giorni sbagliati | `taratura_ricordo` |
| Q1 | scadenza | la carta di oggi non esce oggi | solo `concetti.mjs`, che legge il testo del codice → `guasti_ripassi` riga Q1 |
| Q2 | scadenza | già votata oggi, torna in coda | **nessuno** → `guasti_ripassi` riga Q2 |
| Q3 | ordine | le meno urgenti per prime | **nessuno** → `guasti_ripassi` riga Q3 |
| Q4 | ordine | ordine senza taratura | equivalente: la taratura moltiplica tutte le stabilità, l’ordine non cambia |
| Q5 | conteggio | il conto promette carte già fatte | **nessuno** → `guasti_ripassi` riga Q5 |
| Q6 | carta inversa | il verso inverso non esce mai | `carte` |
| Q7 | carte nuove | carte già viste fra le nuove | `carte` |
| Q8 | mezzanotte | la coda di ieri resta dopo mezzanotte | `orologio_avanti` |
| Q9 | coda in memoria | la coda non segue i voti | `carte` |
| Q10 | ordine | ripasso dell'argomento: le scadute non sono prime | `ripasso_flashcard` |
| V1 | tasti del voto | ogni tasto dà il voto opposto | `carte` |
| V2 | un voto al giorno | fuori scadenza: l'errore non conta | `carta_annulla` |
| V3 | un voto al giorno | «Di nuovo» e poi «Bene»: il secondo non conta | `carta_annulla` |
| V4 | un voto al giorno | riaprendo, ogni «Bene» allontana la carta | `carta_annulla` |
| V5 | ripasso libero | il ripasso libero sposta le date | **nessuno** → `guasti_ripassi` riga V5 |
| V6 | scorrimento | scorrendo, voto al contrario | **nessuno** → `guasti_ripassi` riga V6 |
| V7 | modo Scelta | scelta sbagliata = Bene | **nessuno** → `guasti_ripassi` riga V7 |
| V8 | modo Scrivi | scritta sbagliata = Bene | **nessuno** → `guasti_ripassi` riga V8 |
| V9 | «Era giusta» | «Era giusta» conta come errore | `carte_scrivi` |
| V10 | ripetuta nella sessione | la sbagliata non torna nella sessione | `carte` |
| V11 | annulla | «Annulla» torna indietro ma il voto resta | `carta_annulla` |
| V12 | annulla | annullato «Di nuovo», la carta resta doppia in coda | `carta_annulla` |
| V13 | modo nel registro | il registro non dice il modo: taratura falsata | `calibrazione` |
| E1 | errore ripreso | «La sapevo» allontana le sbagliate | **nessuno** → `guasti_ripassi` riga E1 |
| E2 | errore ripreso | due voti lo stesso giorno | **nessuno** → `guasti_ripassi` riga E2 |
| E3 | errore ripreso | «Annulla» lascia il voto alla flashcard | **nessuno** → `guasti_ripassi` riga E3 |
| S1 | ripasso su misura | scaduta oltre il tetto: il voto non conta | **nessuno** → `guasti_ripassi` riga S1 |
| S2 | ripasso su misura | fuori scadenza: le date si spostano | **nessuno** → `guasti_ripassi` riga S2 |
| R1 | voto dal punteggio | 45% non è «Di nuovo» | `orologio_ripassi` |
| R2 | voto dal punteggio | 65% vale Bene | `f2` |
| R3 | voto dal punteggio | 90% non è Facile | **nessuno** → `guasti_ripassi` riga R3 |
| R4 | voto dal punteggio | senza punteggio = Facile | `f2` |
| R5 | ritenzione | esame fra 14 giorni ignorato | `f2` |
| R6 | ritenzione | un esame passato stringe i ripassi per sempre | **nessuno** → `guasti_ripassi` riga R6 |
| R7 | ritenzione | esame vicino: nessun effetto | `f2` |
| R8 | ritenzione | livello del piano ignorato | **nessuno** → `guasti_ripassi` riga R8 |
| R9 | ritenzione | scelta manuale ignorata | `u054_esame_piano_ai` |
| R10 | giorno di studio | giorno del piano ignorato | `u055_ripassi_conta` |
| R11 | giorno di studio | conta la prima scheda, non l'ultima | **nessuno** → `guasti_ripassi` riga R11 |
| R12 | voto medio | la scheda migliore copre le altre | **nessuno** → `guasti_ripassi` riga R12 |
| R13 | primo voto vero | la sola lettura vale come ripasso | `f2` |
| R14 | data | un giorno dopo | `orologio_ripassi` |
| R15 | correzione del voto | correggere il voto riparte da zero | `f2` |
| R16 | conteggio | dimenticanze non contate | `memoria_unione` |
| R17 | voto uguale | riscrive la memoria: cancella il ripasso dell'altro dispositivo | **nessuno** → `guasti_ripassi` riga R17 |
| R18 | solo letto | primo controllo dopo una settimana | `f2` |
| R19 | registra | tolta la spunta, il voto conta | **nessuno** → `guasti_ripassi` riga R19 |
| R20 | correzione del primo voto | il primo voto corretto conta come ripasso | **nessuno** → `guasti_ripassi` riga R20 |
| R21 | data passata | un voto con data vecchia riporta indietro il ripasso | **nessuno** → `guasti_ripassi` riga R21 |
| R22 | correzione del voto | la correzione si somma al voto sbagliato | `f2` |
| R23 | correzione del voto | registro con il voto sbagliato e quello giusto | `f2` |
| R24 | punteggio ritoccato | riscrive la memoria senza un voto nuovo | `memoria_unione` |
| R25 | ingresso nei ripassi | argomento finito, mai ripassato | `f3` |
| R26 | ingresso nei ripassi | entra nei ripassi a metà studio | `u055_ripassi_conta` |
| R27 | ingresso nei ripassi | all'avvio azzera la storia degli argomenti | `orologio_ripassi` |
| R28 | coda argomenti | già fatto oggi, torna in coda | **nessuno** → `guasti_ripassi` riga R28 |
| R29 | coda argomenti | i meno urgenti per primi | `f2` |
| R30 | scheda proposta | sempre la stessa scheda | `f2` |
| R31 | scheda proposta | propone la più forte | `f2` |
| O1 | orologio avanti | voti datati fra un anno creduti | `orologio_ripassi` |
| O2 | orologio avanti | quiz: errore con data falsa, non torna oggi | `orologio_ripassi` |
| O3 | orologio avanti | data rifatta senza taratura | **nessuno** → `guasti_ripassi` riga O3 |
| O4 | orologio avanti | l'ultimo voto buono era «Di nuovo»: non torna oggi | **nessuno** → `guasti_ripassi` riga O4 |
| O5 | orologio avanti | errore con data falsa, non torna oggi | `orologio_ripassi` |
| O6 | orologio indietro | voti in ordine sbagliato creduti | **nessuno** → `guasti_ripassi` riga O6 |
| A1 | appunti | dimenticata: torna fra 7 giorni | **nessuno** → `guasti_ripassi` riga A1 |
| A2 | appunti | giorni passati ignorati | `orologio_ripassi` |
| A3 | appunti | sezione nuova da ripassare lo stesso giorno | `appunti` |
| A4 | appunti | sezione mai ripassata, mai proposta | `u055_ripassi_conta` |
| A5 | appunti | voto non scritto nel registro | `orologio_ripassi` |
| P1 | pagine a memoria | «Poco»: torna fra 7 giorni | **nessuno** → `guasti_ripassi` riga P1 |
| P2 | pagine a memoria | giorni passati ignorati | `orologio_ripassi`, `guasti_ripassi` riga P2 |
| P3 | pagine a memoria | voti al contrario | **nessuno** → `guasti_ripassi` riga P3 |
| P4 | pagine a memoria | voto non scritto nel registro | `orologio_ripassi`, `guasti_ripassi` riga P4 |
| K1 | concetti | sbagliato da sicuro: non riparte | `concetti.mjs` (Suite Node: esegue il calcolo), `guasti_ripassi` riga K1 |
| K2 | concetti | un giorno dopo | `orologio_ripassi`, `guasti_ripassi` riga K2 |
| K3 | concetti | due quiz lo stesso giorno: due ripassi | `concetti.mjs` (Suite Node: esegue il calcolo), `guasti_ripassi` riga K3 |
| K4 | concetti | giorni passati ignorati | `orologio_ripassi`, `guasti_ripassi` riga K4 |
| K5 | concetti | due voti lo stesso giorno nel registro | `concetti.mjs` (Suite Node: esegue il calcolo), `guasti_ripassi` riga K5 |

# Seconda parte: tetti, unione fra dispositivi, carte modificate, mazzi dei piani, ripasso finale

**Metodo:** come sopra. 89 guasti sigillati prima di provarli (sha256 `6c84771c…a12a0`, 25/12 15:23Z). Ognuno provato con i test più vicini alla sua operazione.
N1 come scritto non compilava: `if (!nuovi.length || v) return v;` è diventato `if (nuovi.length < 1e9) return v;`, stesso danno (vince l'ultimo dispositivo).
I 16 non visti dai più vicini sono poi passati per tutta la suite, messi insieme in una sola build: 699 test Python (`prestazioni` esclusa), 47 Node e la Suite Node. Ogni test Python rosso è stato riprovato con un guasto alla volta.

| | Guasti |
|---|---|
| Già visti dai test più vicini | 73 |
| Visti solo da un altro test della suite, ora anche da `test/guasti_ripassi2.py` | 6 (T3, B2, Z6, Z7, Z8, Z9) |
| Non visti da nessun test Python, ora coperti da `test/guasti_ripassi2.py` | 10 (T2, T14, N17, N19, E3, X7, X8, B3, Z1, Z11) |
| Scoperti | 0 |

Le righe nuove sono rosse col loro guasto due volte su due e verdi senza. Nessun difetto dell'app trovato. B2 e B3 fanno diventare rosso anche `finequiz.mjs`, ma quello legge il testo del codice: non vale come «visto».

**Limiti**
- Con 16 guasti nella stessa build due potrebbero compensarsi: improbabile, non escluso.
- «A schermo o nascosto» è un giudizio letto dal codice, non una prova con persone.
- È un guasto per punto, scelto a mano: 89 su 89 non vuol dire «nessun errore possibile».

| Guasto | Operazione | Che cosa succederebbe | Chi lo vede | Si noterebbe? (solo i 16) |
|---|---|---|---|---|
| T1 | carte nuove | le nuove già viste oggi non si contano: altre 20 a ogni giro | `carte_operazioni` |  |
| T2 | carte nuove | i ripassi di oggi tolgono posto alle nuove | **nessuno dei più vicini** → `guasti_ripassi2` riga T2 | nascosto: oggi le carte nuove sono meno, senza dirlo |
| T3 | carte nuove | carte nuove a 3 giorni dall'esame | **nessuno dei più vicini** (nella suite: `finequiz`) → `guasti_ripassi2` riga T3 | a schermo: carte nuove a ridosso dell’esame |
| T4 | carte nuove | ripasso chiesto a mano: nessuna carta prima dell'esame | `carte_richiesta` |  |
| T5 | carte nuove | limite scelto dall'utente ignorato | `carte_operazioni` |  |
| T6 | ripassi | limite scelto dall'utente ignorato | `guasti_ripassi` |  |
| T7 | ripassi | nessun tetto ai ripassi | `guasti_ripassi` |  |
| T8 | ripassi | prima dell'esame il tetto lascia fuori carte di turno | `ripasso_conto` |  |
| T9 | conto | il conto promette nuove oltre il limite | `carte_operazioni` |  |
| T10 | conto | il conto promette ripassi oltre il tetto | `ripasso_conto` |  |
| T11 | conto | il conto dimentica le carte di turno prima dell'esame | `ripasso_conto` |  |
| T12 | coda pronta | dopo un voto la coda resta quella di prima | `carte_operazioni` |  |
| T13 | coda pronta | a mezzanotte la coda resta quella di ieri | `cambio_giorno` |  |
| T14 | argomenti | il tetto riparte dopo ogni ripasso fatto | **nessuno dei più vicini** → `guasti_ripassi2` riga T14 | a schermo: fatto un ripasso ne compare un altro |
| T15 | argomenti | un argomento appena studiato conta come ripasso fatto | `f2` |  |
| N1 | voti mancanti | vince l'ultimo: il voto dell'altro dispositivo sparisce | `memoria_unione` |  |
| N2 | annullati | un voto annullato torna | `memoria_unione` |  |
| N3 | un voto al giorno | argomenti: due voti lo stesso giorno contati due volte | `memoria_unione` |  |
| N4 | voti uguali | i voti in comune si contano due volte | `memoria_unione` |  |
| N5 | log tagliato | voti vecchi contati due volte | `memoria_unione` |  |
| N6 | due account | ripassi di due account mescolati | `memoria_unione` |  |
| N7 | base | si riparte dalla copia sbagliata | `voti_tolti` |  |
| N8 | conteggio | numero di ripassi fermo dopo l'unione | `memoria_unione` |  |
| N9 | data | un giorno dopo, dopo l'unione | `memoria_unione` |  |
| N10 | data | la data non segue i voti uniti | `memoria_unione` |  |
| N11 | data | dimenticata altrove: non torna subito | `memoria_unione` |  |
| N12 | invio | l'unione non riparte verso l'altro dispositivo | `memoria_unione` |  |
| N13 | voti tolti | il voto annullato rientra dall'altra copia | `voti_tolti` |  |
| N14 | voti tolti | annullato l'unico voto: il voto dell'altro si perde | `voti_tolti` |  |
| N15 | voti tolti | voto tolto ancora nel conteggio | `voti_tolti` |  |
| N16 | voti tolti | tolto un voto, la data è quella dell'ultimo ripasso | `voti_tolti` |  |
| N17 | voti credibili | voti con l'orologio sbagliato tornano con l'unione | **nessuno dei più vicini** → `guasti_ripassi2` riga N17 | nascosto: la data del prossimo ripasso è sbagliata |
| N18 | ordine | voti uniti non in ordine di data | `memoria_unione` |  |
| N19 | argomenti | schede usate altrove dimenticate: si ripropone la stessa | **nessuno dei più vicini** → `guasti_ripassi2` riga N19 | nascosto: torna la stessa scheda invece di una nuova |
| N20 | concetti | verifiche dell'altro dispositivo perse | `memoria_unione` |  |
| N21 | argomenti | corretto il voto di oggi, si riparte dallo stato sbagliato | `memoria_unione` |  |
| N22 | log unito | storia dei voti tagliata a 5 | `memoria_unione` |  |
| X1 | domanda corretta | corretta la domanda, i ripassi si perdono | `ripassi_spostati` |  |
| X2 | carta inversa | corretta la domanda, si perdono i ripassi del verso inverso | `carte` |  |
| X3 | carta inversa | corretta la domanda, il verso inverso sparisce | `carte` |  |
| X4 | legame | l'altro dispositivo vota la carta di prima: voto perso | `ripassi_spostati` |  |
| X5 | arrivo tardivo | ripassi arrivati sull'id di prima persi | `ripassi_spostati` |  |
| X6 | arrivo tardivo | chi ha più ripassi li perde nell'unione | `ripassi_spostati` |  |
| X7 | inversa in arrivo | ripassi del verso inverso finiscono sul dritto | **nessuno dei più vicini** → `guasti_ripassi2` riga X7 | nascosto: la carta riparte da un’altra storia |
| X8 | riscrittura | una carta diversa eredita i ripassi | **nessuno dei più vicini** → `guasti_ripassi2` riga X8 | nascosto: una carta mai studiata risulta già nota |
| X9 | riscrittura | refuso corretto: si riparte da zero | `ripassi_spostati` |  |
| X10 | risposta | domanda simile con un'altra risposta: eredita i ripassi | `ripassi_spostati` |  |
| X11 | riscrivere da capo | domanda salvata a metà: si riparte da zero | `ripassi_spostati` |  |
| X12 | risposta riscritta | risposta riscritta da capo: si riparte da zero | `condividi_mazzo` |  |
| X13 | aggiunta a mano | una carta aggiunta cancella la simile | `carta_aggiunta` |  |
| X14 | carta rimessa | una carta nuova prende i ripassi di un'altra eliminata | `carta_aggiunta` |  |
| X15 | seconda risposta | seconda risposta alla stessa domanda: carta non creata | `carta_aggiunta` |  |
| X16 | verso legame | la carta corretta non si ritrova dall'id di prima | `ripassi_spostati` |  |
| B1 | carta da un errore | lo stesso errore riscrive la carta | `domande` |  |
| B2 | carta da un errore | due errori sullo stesso concetto: due carte | **nessuno dei più vicini** (nella suite: `fogli_altrove`) → `guasti_ripassi2` riga B2 | a schermo: due carte sullo stesso concetto |
| B3 | impostazione | «mai» ignorato: carte create lo stesso | **nessuno dei più vicini** → `guasti_ripassi2` riga B3 | a schermo: carte che avevi detto di non volere |
| B4 | mazzo | errori di argomenti diversi in un mazzo solo | `finequiz` |  |
| B5 | ripasso degli errori | mazzo degli errori senza argomento: fuori dal ripasso prima dell'esame | `domande` |  |
| Z1 | id del mazzo | due argomenti con lo stesso mazzo | **nessuno dei più vicini** → `guasti_ripassi2` riga Z1 | a schermo: carte di un altro argomento nel mazzo |
| Z2 | elimina il piano | «Elimina il piano» elimina anche i mazzi | `mazzi_piani` |  |
| Z3 | elimina il piano | carte lasciate senza mazzo | `mazzi_piani` |  |
| Z4 | mazzi rimasti | «Tieni» non vale: si richiede sempre | `mazzi_piani` |  |
| Z5 | mazzi rimasti | propone di eliminare i mazzi di un piano vivo | `mazzi_piani` |  |
| Z6 | argomento eliminato | mazzo eliminato: si ripassano tutte le carte | **nessuno dei più vicini** (nella suite: `ripasso_flashcard`) → `guasti_ripassi2` riga Z6 | a schermo: tornano carte di un mazzo eliminato |
| Z7 | argomento | ripasso dell'argomento: le scadute non vengono prima | **nessuno dei più vicini** (nella suite: `ripasso_flashcard`) → `guasti_ripassi2` riga Z7 | nascosto: l’ordine sembra normale |
| Z8 | piano rifatto | due argomenti con lo stesso titolo: mazzo al piano sbagliato | **nessuno dei più vicini** (nella suite: `studio_materie`) → `guasti_ripassi2` riga Z8 | a schermo: carte sotto l’argomento sbagliato |
| Z9 | piano rifatto | mazzo passato a un piano di un'altra materia | **nessuno dei più vicini** (nella suite: `studio_materie`) → `guasti_ripassi2` riga Z9 | a schermo: carte di un’altra materia |
| Z10 | piano rifatto | piano rifatto: le carte di prima fuori dai ripassi dell'argomento | `ripasso_conto` |  |
| Z11 | mazzo del piano | il mazzo si rifà a ogni apertura: nome e scelte persi | **nessuno dei più vicini** → `guasti_ripassi2` riga Z11 | a schermo: il nome dato da te sparisce |
| E1 | finestra | il ripasso finale parte 2 giorni prima | `ripasso_finale` |  |
| E2 | giorno dell'esame | carte in più il giorno dell'esame | `ripasso_finale` |  |
| E3 | già in programma | torna anche chi ha già una data prima dell'esame | **nessuno dei più vicini** → `guasti_ripassi2` riga E3 | nascosto: più carte nel ripasso finale, senza un perché |
| E4 | già ripassate | ripassata nei 7 giorni prima: torna di nuovo | `ripasso_finale` |  |
| E5 | parte del giorno | ogni ripasso fatto ne fa comparire un altro | `ripasso_finale` |  |
| E6 | parte del giorno | tutte il primo giorno invece che divise | `ripasso_finale` |  |
| E7 | parte del giorno | poche carte: non tornano prima dell'esame | `ripasso_finale` |  |
| E8 | ordine | prima le più forti | `ripasso_finale` |  |
| E9 | materia | carte di un'altra materia prima dell'esame | `ripasso_finale` |  |
| E10 | esame senza materia | esame senza materia: nessun ripasso finale | `ripasso_finale` |  |
| E11 | piano | carte già ripassate dal piano: doppie | `ripasso_finale` |  |
| E12 | ripasso unico | ripasso unico: non torna negli ultimi 3 giorni | `ripasso_finale` |  |
| E13 | memoria pronta | dopo un voto l'elenco del giorno resta quello di prima | `ripasso_finale` |  |
| E14 | tipi | flashcard e appunti fuori dal ripasso finale | `ripasso_finale` |  |
| E15 | domande dei quiz | domande dei quiz fuori dal ripasso finale | `ripasso_finale` |  |
| H1 | un voto al giorno | riaprendo il ripasso ogni «Bene» allontana la carta | `carta_annulla` |  |
| H2 | un voto al giorno | un errore nello stesso giorno non conta | `carta_annulla` |  |
| H3 | «Di nuovo» | dimenticata: non torna nella sessione | `carta_annulla` |  |
| H4 | annulla | annullato «Di nuovo»: la carta resta doppia in coda | `carta_annulla` |  |
| H5 | annulla | «Annulla» torna indietro ma il voto resta | `carta_annulla` |  |
