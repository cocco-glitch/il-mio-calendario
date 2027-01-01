# N92 — La schermata di un argomento come scala da L1 a L4 (schizzo, 31/12/2026)

Richiesta dell'utente: toccando un argomento si apre la sua schermata, col titolo, e si vede subito la gerarchia da L1 a L4 coi quattro strumenti. **L'utente ha approvato lo schizzo il 31/12** (riferito da B, scritto nel diario). La messa online si chiede a parte, dopo la prova sull'iPad. `prototipo/argomento/`: `fai.py` lo monta, `prova.js` lo controlla e fa le foto.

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
3. Il generatore chiede «casi nuovi» da L3 in su, senza una richiesta propria per L4: per questo la riga dice «Domande di ragionamento» e non «Situazioni nuove».
4. Che l'appunto sia scritto a libro chiuso non lo sa nessuno: è un consiglio.

## Decisioni di B (31/12)
- Spunta: una regola sola, quella di «Ricalcola». Aprire la scala non scrive niente.
- Peso: pezzo nuovo `argomento-rami.js`, tetto 3 KB; il tetto di `rami-voci.js` scende dopo la misura.
- **Numeri di L3 e L4:** nello schizzo sono d'esempio. Nell'app si contano solo le domande di quel livello (`bloomLevel`); se il livello non si sa, la riga L4 non mostra numeri.
- **Continua sotto la barra:** a metà si vedono il cerchio e l'inizio di L4 sopra la barra. Va tenuto così anche nell'app, con una prova.
- Il punto 1 di «Dati che mancano» è la voce N92.a, corretta a parte: le carte dell'appunto risultano dell'argomento. **Non contano per «Ricalcola»:** con una carta sola, vista, L2 uscirebbe dal piano. Resta da decidere quando quelle carte bastano per la spunta di L2.

## Che cosa ha approvato e chiesto l'utente (31/12)
- I nomi del piano: **Comprensione, Elaborazione, Applicazione, Transfer**. L4: **«Domande di ragionamento»**. Schermata intera, non più il riquadro dentro il giorno.
- **In orizzontale** la scala prende il posto della colonna laterale di Studio: a sinistra la giornata, a destra l'argomento toccato. In verticale e sul telefono resta la schermata intera.
- **Il titolo non è fisso:** fa parte della pagina e scorre via con lei, con indietro, cerca e ingranaggio. Vale solo per questa schermata (B); le altre testate restano come sono.

## Misure
96 schermate (320, 360, 414, 820, 1180 px; chiaro e scuro; testo 1,3): 0 tasti sotto 44 px, 0 tagli, mai due tasti pieni. A 360×780 il pulsante è sempre sopra la barra. Il titolo di L4 si vede senza scorrere con niente creato e con tutto fatto; a metà è coperto per 23 px, nel ripasso e col titolo lunghissimo serve scorrere. Testo 1,3 e titolo lunghissimo insieme: pulsante coperto per 13 px. **Non provato:** Safari, VoiceOver.

## Nell'app (31/12)
Codice in `07-ramiargomento.ts` (pezzo `argomento-rami.js`), prova `test/argomento_rami.py` (41 controlli). La stima di 2–2,5 KB era sbagliata: pesava **5.295 B**; dall’1/1 **5.431 B** (tetto 5,35 KB, sì di B), con «Crea un quiz», «Nuovo appunto» e «Scrivi una carta» nel menu ⋯. `rami-voci.js` scende da 15.138 a 14.303 B (tetto da 14,8 a 14,1 KB). Si scarica al primo argomento aperto.

Pagina di prova: «Prova: argomento a livelli», `prova-app/` con «Comincia da Studio con 33 attività»; `controlla.py` TUTTO OK, impronta `80bee2f38840149f`. Foto in `foto-argomento/`.

**Differenze dallo schizzo:**
- senza un libro collegato la lezione non si può fare: si propone il primo strumento possibile e, se non ce n'è, «Collega il libro». Prima la scala diceva «Tutto a posto», ed era falso. Dentro Claude con l'AI spenta dice «Serve l’AI», non che manca il libro;
- «⋯» ha 6 voci fisse più ciò che la scala non mostra (richiamo, prova a freddo senza domande, mappa prima di L2): al massimo 9;
- «La comprensione è domani» non è più un pulsante che apre quell'attività: il giorno è scritto accanto a «L1». Per aprirla si passa da quel giorno.

**Allineamento** (✅ collegato, 🗑 tolto perché doppio)
| Strumento di prima | Esito | Dove |
|---|---|---|
| Riquadro degli strumenti nel giorno (`pannello`) | 🗑 | `07-rami3giorno.ts` |
| Schermata a rami dell'argomento (`livVoce`) | 🗑 | `07-rami2voci.ts` |
| Colonna laterale con gli strumenti | 🗑 la scala al suo posto | `07-rami3giorno.ts` |
| Menu dell'attività tenuta premuta | ✅ stesse azioni, nessuna persa (prova `home_rami` R19) | `08-lungo.ts:155` |
| «Ricalcola» | ✅ stessa regola per «fatto» | `07-adattapiano.ts:29` |
| Materiali | ✅ stessa lettura, anche le carte dell'appunto (N92.a) | `07-materiali.ts` |
| «Inizia» in Home | 🟡 a L1 con domande pronte e senza lezione apre il quiz, la scala propone la lezione: lo decide l'utente con la pagina di prova | `07-studionuovo.ts:182` |
| Foglio dell'attività nel layout di prima | 🟡 titolo ancora con tutti i livelli (`07-studionuovo.ts:174`); quel layout non cambia fino all'11/01 | |

## Testi nuovi, approvati con lo schizzo
«5 domande, non conta» · «Prova» · «Con Wind, pagine 118–131» · «A parole tue, a libro chiuso» · «Scrivi», «Scrivi l'appunto» · «Dalle domande dell'appunto» · «Crea le flashcard» · «9 carte, tutte viste» · «Facoltativa», «Facoltativo» · «Casi concreti da risolvere» · «Domande di ragionamento» · «8 domande, da fare», «Fai il quiz» · «Prima quelle che stai per dimenticare» · «Tutti i livelli fatti», «Segnalo nel piano e passa al prossimo».

**Da approvare con la pagina di prova:** «Collega il libro», «Attiva l’AI» (dentro Claude con l'AI spenta), «Tutto a posto», la riga NOVITÀ e la voce del tutorial «argomento».
