# N92 — La schermata di un argomento come scala da L1 a L4 (schizzo, 31/12/2026)

Richiesta dell'utente: toccando un argomento si apre la sua schermata, col titolo, e si vede subito la gerarchia da L1 a L4 coi quattro strumenti. L'utente ha confermato a B la distribuzione degli strumenti nei quattro livelli (31/12); disegno, testi, codice e messa online restano da approvare. **Solo schizzo, nessun codice dell'app.** `prototipo/argomento/`: `fai.py` lo monta, `prova.js` lo controlla e fa le foto.

**Direzione.** Una scala: il filo dell'app scende da L1 a L4, pieno fin dove sei arrivato. I livelli sono lettere grigie, gli strumenti si attaccano al filo, l'unica cosa accesa è il prossimo passo.

## Che cosa cambia rispetto a oggi
- In Studio il tocco apre un riquadro dentro il giorno (`pannello`, `07-rami3giorno.ts:232`), non una schermata. Diventa questa schermata. Da Home e Calendario è già una schermata (`livVoce`, `07-rami2voci.ts:107`).
- **Si toglie:** `pannello`, `livVoce` e la riga «La comprensione è domani» (`rimandata`): il giorno sta accanto al suo livello.
- **Si sposta nel «⋯»:** libro, timer, sposta, segna fatto, Chiedi a Wind, Vedi nel piano (6 voci).

## Dove mi stacco dalla proposta di B
1. «Casi e calcoli» → **«Casi concreti da risolvere»**: in Storia i calcoli non ci sono. L'utente ha confermato «casi e calcoli» come contenuto: il quiz li chiede ancora, cambia solo la scritta.
2. «Senza mappe e carte»: L2 è **facoltativo** e non serve per finire. Quel piano non gli dà minuti (`livelliDi`, `07-pianificatore.ts`).
3. La mappa mancante si propone solo quando sei a L2: così L4 si vede subito.
4. L4 non dice «Crea» se il quiz c'è: L3 e L4 pescano dallo stesso quiz dell'argomento.

## Che cosa conta oggi come «fatto»
| Strumento | A posto in Materiali | Per «Ricalcola» (`conSvolto`, `07-adattapiano.ts:29`) | Basta per la spunta? |
|---|---|---|---|
| Lezione | arrivati all'ultima parte | parti viste → L1 | Sì, ma dice «vista», non «capita» |
| Appunto | esiste, anche vuoto | non conta | No |
| Flashcard | nessuna nuova né in scadenza | carte viste almeno una volta → L2 | Sì, con la regola di «Ricalcola»: con l'altra la spunta sparirebbe a ogni scadenza |
| Quiz | tutte giuste e nessuna in scadenza | domande risposte, minimo 5 → L3 **e** L4; L4 solo in due giorni diversi o 4 giorni dopo la lezione | L3 sì. L4 debole: bastano risposte di qualsiasi livello |

**Proposta:** la spunta usa la regola di «Ricalcola», una sola in tutta l'app. Se il livello ha la sua attività nel piano vale anche «Segna fatto». La scala non segna niente da sola nel piano: a livelli finiti il pulsante diventa «Segna fatto».

## Dati che mancano
1. **Le flashcard nate dall'appunto non risultano dell'argomento.** Provato nell'app: un appunto con una riga «domanda :: risposta» crea una carta nel mazzo `mz-ap-…`, ma l'argomento cerca solo `mz-pg-…` e direbbe «Da creare». Il legame c'è già (`Mazzo.sub`): basta leggerlo. Va fatto prima della scala, se no L2 mente.
2. L3 e L4 distinti: il livello è di ogni domanda (`bloomLevel`), a volte stimato. Per contare L4 davvero va cambiata la regola di «Ricalcola», che tocca il piano: voce a parte.
3. Il generatore chiede «casi nuovi» da L3 in su, senza una richiesta propria per L4: «Situazioni nuove» oggi è un obiettivo, non una garanzia.
4. Che l'appunto sia scritto a libro chiuso non lo sa nessuno: è un consiglio.

## Decisioni di B (31/12)
- Spunta: una regola sola, quella di «Ricalcola». Aprire la scala non scrive niente.
- Peso: pezzo nuovo `argomento-rami.js`, tetto 3 KB; il tetto di `rami-voci.js` scende dopo la misura.
- **Numeri di L3 e L4:** nello schizzo sono d'esempio. Nell'app si contano solo le domande di quel livello (`bloomLevel`); se il livello non si sa, la riga L4 non mostra numeri.
- **Continua sotto la barra:** a metà si vedono il cerchio e l'inizio di L4 sopra la barra. Va tenuto così anche nell'app, con una prova.
- Il punto 1 di «Dati che mancano» è la voce N92.a, corretta a parte: le carte dell'appunto risultano dell'argomento. **Non contano per «Ricalcola»:** con una carta sola, vista, L2 uscirebbe dal piano. Resta da decidere quando quelle carte bastano per la spunta di L2.
- In attesa dell'utente: «Situazioni nuove» o «Domande di ragionamento» (proposta di B, più vicina a ciò che il generatore fa davvero).

## Misure
96 schermate (320, 360, 414, 820, 1180 px; chiaro e scuro; testo 1,3): 0 tasti sotto 44 px, 0 tagli, mai due tasti pieni. A 360×780 il pulsante è sempre sopra la barra. Il titolo di L4 si vede senza scorrere con niente creato e con tutto fatto; a metà è coperto per 23 px, nel ripasso e col titolo lunghissimo serve scorrere. Testo 1,3 e titolo lunghissimo insieme: pulsante coperto per 13 px. **Non provato:** Safari, VoiceOver.

**Peso.** `rami-voci.js` è a 15.138 B su 15.155. Togliendo le tre funzioni scende a 14.407 (misurato). La scala dello schizzo aggiunge circa 2,5 KB: stima 2–2,5 KB, in un pezzo suo (`argomento-rami.js`, tetto 3 KB) chiesto al tocco.

**Prove da cambiare:** `studio_rami` (S3, S11, S16), `inizia_rami`, `home_rami`, `calendario_azioni`, `avvisi_rami`, `prestazioni`. Nuova: `argomento_rami` (7 casi, spunte uguali a «Ricalcola», nessun record scritto aprendo). Più voce del tutorial e riga NOVITÀ.

## Testi nuovi, da approvare
«L1 Capire», «L2 Dirlo con parole tue», «L3 Usarlo», «L4 Usarlo dove non l'hai mai visto» (già mostrati all'utente da B) · «5 domande, non conta» · «Prova» · «Con Wind, pagine 118–131» · «A memoria, a libro chiuso» · «Scrivi», «Scrivi l'appunto» · «Dalle domande dell'appunto» · «Crea le flashcard» · «9 carte, tutte viste» · «Facoltativa», «Facoltativo» · «Casi concreti da risolvere» · «Situazioni nuove» · «8 domande, da fare», «Fai il quiz» · «Prima quelle che stai per dimenticare» · «Tutti i livelli fatti», «Segnalo nel piano e passa al prossimo».
