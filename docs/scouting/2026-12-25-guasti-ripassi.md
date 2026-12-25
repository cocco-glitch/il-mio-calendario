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
- Fuori da qui: ripassi delle domande dei quiz (5.12) e seconda parte (tetti del giorno, unione fra dispositivi, carte modificate o nate da errori, mazzi di un piano eliminato, ripasso finale).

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
