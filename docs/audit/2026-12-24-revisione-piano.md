# Revisione del sistema «piano» (1.4), ruolo C, notte 23–24/12/2026

Provato in Chromium a 360 px, dati inventati (IT e EN), servizi spenti. **Verificata** = provata e senza difetti nei casi indicati, non «senza difetti in assoluto».
**Test** = resta un test nel repo; **a mano** = prova fatta stanotte con uno script, senza test nel repo.
**24/12, dopo N26:** una prova a mano non basta (N26 stava in una riga «verificata a mano»). Le righe segnate **NON provata nel repo** vanno considerate aperte. **Sera:** 20 righe hanno ora un test (`piano_foglio`, `piano_vita`, `piano_crea_casi`).

## Difetti trovati

| N. | Gravità | Difetto | Stato |
|---|---|---|---|
| 1.4.a | media | salvataggio rifiutato: diceva «Piano ricalcolato» | corretto, test `ricalcola_ore` A10, anche per «Annulla» |
| 1.4.f | media | «Ripianifica», «Chiudi la giornata» e lo spostamento a mano cambiavano il giorno ma non l'ora: 12 voci sopra ad altre con due piani | corretto: prende il primo spazio libero negli orari del piano; `piano_vita`. Le voci già sovrapposte restano finché non si fa «Ricalcola», che le rimette a posto |
| 1.4.g | media | «Ripianifica» con più piani: le ore scritte valgono per la giornata, ma contava solo il suo piano e non le simulazioni: 569′ su 300 | corretto, `piano_vita` |
| 1.4.c | media | taglio 7, esame fra 3–5 giorni, fascia stretta: argomenti fuori senza motivo (19 → 14) | corretto, `piano_blindato` N11 |
| N1 | media | due piani, uno con l'esame domani: dava la colpa all'intensità | corretto, `piano_blindato` |
| N2 | media | «Crea piano»: −2 ore salvate, 0 e vuoto diventavano 3, 25 diventava 14 | corretto, `piano_campi` |
| N3 | media | «Crea piano»: orari al contrario, «0 h ci sono» senza dire perché | corretto, `piano_campi` |
| N4 | media | «Ricalcola» senza giorni: usava quelli di prima, «Ci sta tutto» | corretto, `piano_campi` |
| N5, N6 | bassa | «Ricalcola»: ore e orari sbagliati corretti in silenzio o senza motivo | corretto, `piano_campi` |
| N7 | bassa | esame entro 2 giorni: piano senza lezioni | corretto, `studio_minuzie` |
| N8 | bassa | esame fra 10 anni senza domande; il piano pesa 630 KB | si chiede oltre 2 anni, `piano_campi` |
| N9 | media | piano ripreso dalla pausa: 622′ con 6 ore scritte | si avvisa, con «Ricalcola…» a un tocco, `piano_campi` |
| N10 | media | due alleggerimenti insieme: 24 sovrapposizioni, 696′ con 9 ore | corretto, `piano_blindato` |
| N11 | media | 200 argomenti, processore rallentato 4 volte: anteprima finita in 41 s | 12,5 s, primo numero a 2,3 s; nessun test sui tempi |
| N12 | media | ripassi radi: vedi sotto | solo misurato, serve una scelta |
| N13 | media | «Ricalcola» con l'esame passato: «in questi ultimi giorni», e confermando il piano si svuotava | corretto, `piano_campi` |
| N14 | alta | con il browser in inglese il campo ore buttava la virgola: «0,5» diventava 5 ore, «3,5» diventava 35 | corretto, `piano_campi` in italiano e in inglese (trovato da D) |
| N15 | bassa | il giorno dell'esame «Ricalcola» diceva «è passato» | corretto, `piano_campi` (trovato da D) |
| N16 | media | «Preparazione» conta le voci del calendario come argomenti: con 16 argomenti dice «0 di 144 argomenti del programma» e stima su 144 (`07-preparazione.ts:101`, `:225`) | corretto, `piano_numeri`: 2 già studiati su 16, stima su 14, come «Ricalcola» |
| N17 | media | due dispositivi senza rete ricalcolano insiemi diversi di piani (3 e 1): dopo l'unione 42 voci sovrapposte, giorno da 401′ con 6 ore, nessun avviso. Un «Ricalcola» le toglie tutte | dopo la sincronizzazione si avvisa, con «Ricalcola…» a un tocco, `piano_unione` |
| N18 | media | «Schede dei corsi» con 0,5–1,5 ore e 120 minuti per argomento: «Piano creato» con 0 argomenti (trovato da D, già online) | corretto, `numeri_lingua`; anche «Crea piano» e «Ricalcola» rifiutano un piano senza lezioni, `piano_campi`; «Ricalcola» solo se non c'è niente di fatto né da fare, vedi N22 |
| N19 | bassa | schede con «12,» o «abc»: i conti restavano quelli delle ore di prima (D) | corretto, `numeri_lingua` |
| N20 | bassa | «Ricalcola»: la data messa a oggi tornava indietro senza dirlo (D) | corretto, `piano_campi` |
| N21 | bassa | calendario col telefono girato e testo grande: fra mezzanotte e le 2 nessuna ora visibile (F) | corretto, `calendario_orizzontale` con orologio fissato |
| N22 | alta | la correzione di N18 fermava «Ricalcola» anche a chi aveva già studiato una parte (7 fatti su 12, 5 fuori) e, con più piani, fermava tutti (D, mai online) | corretto, `ricalcola_studiati`: ci si ferma solo se niente è fatto o iniziato e nessuna voce ha un argomento; gli altri piani si salvano |
| N23 | media | dopo l'esame le voci non fatte restavano «in ritardo» per sempre in Oggi, Progressi e Piano (83 su 188 nella prova), e «Studia ora» le riproponeva (già online) | corretto dal giorno dopo l'esame, `piano_esami`; con una data nuova tornano da recuperare |
| N24 | bassa | Progressi: «Nessun esame in arrivo» con l'esame di un piano fra 22 giorni, che Oggi e Preparazione mostravano (già online) | corretto, `piano_esami` |
| N25 | media | rete lenta: un secondo tocco mentre il file arriva apriva due fogli uguali; 12 casi su 116 pulsanti (Preparazione, Studia ora, Crea, Prepara la giornata, Nuova mappa, Nuova simulazione, rituale, Problemi tecnici); «Inizia» toccato due volte apriva anche «Preparazione» (già online) | corretto in un punto solo (`unico()`), `doppio_tocco`; solo i pulsanti delle schermate principali, non i menu |
| N26 | media | un ripasso spostato a mano (anche da «Chiudi la giornata») tiene la chiave dopo «Ricalcola»: lo spostamento vecchio lo portava nel giorno sbagliato, sopra ad altro; 52 sequenze casuali su 200 (già online) | corretto: lo spostamento vale per il calendario in cui è nato, `piano_integro`; quelli di prima dell'aggiornamento valgono fino al primo «Ricalcola» |
| N27 | bassa | argomento breve (sessione L1–L4) finito con «Senza mappe e carte»; tolto il taglio, il secondo «Ricalcola» dava per fatta l'Elaborazione mai fatta (già online) | corretto per i piani calcolati da adesso, `piano_integro` |
| N28 | alta | un dispositivo ricalcola mentre l'altro, senza rete, spunta degli argomenti: dopo la sincronizzazione le spunte sparivano da tutti e due, e un altro «Ricalcola» non le recuperava (già online) | corretto: chi ha ancora il piano di prima porta le spunte nelle voci nuove, `piano_due_dispositivi` e, sulla sincronizzazione vera con un Drive finto, `piano_sync_vera`; le spunte già perse non tornano. Serve che sia aggiornato il dispositivo che spunta: se ha ancora la versione di prima si perdono come oggi (provato con la versione 6 vera) |
| N29 | alta | argomento finito con flashcard che scadono oltre l'esame: dopo «Ricalcola» il piano perdeva tutti i suoi ripassi (0 invece di 4), perché il primo prendeva la data della carta (già nel codice online, 91bee8f2) | corretto: se la carta scade oltre l'ultimo giorno utile, il ripasso va nella settimana finale (2–3 per argomento); `piano_carte_lontane`, 20 righe rosse su 91bee8f2; anche con la Personalizzata e col de-load, che ricalcola da solo |
| N30 | bassa | le carte messe in un sotto-mazzo dell'argomento non si leggevano: il piano vedeva solo la scadenza del mazzo principale e metteva il primo ripasso troppo tardi | corretto: vale la scadenza più vicina, sotto-mazzi compresi; `piano_carte_lontane` (2 righe rosse prima). Anche con le carte solo nei sotto-mazzi |
| N31 | media | carta che scade in un giorno senza ore subito prima dell'esame (fine settimana libero, esame di lunedì): dopo «Ricalcola» 0 ripassi, perché la vigilia è in elenco anche con 0 minuti (già online) | corretto: il ripasso va all'ultimo giorno con ore; `piano_carte_lontane` |
| N32 | alta | «Flashcard» di una voce di ripasso apriva la coda di oggi: carte di altri argomenti, o niente; c'era anche senza carte (già online) | corretto (scelta dell'utente): le carte dell'argomento e dei sotto-mazzi, prima le scadute poi le meno ricordate, per i minuti della voce, poi «Continua»; i voti contano, uno al giorno se la carta non è in scadenza («Di nuovo» sempre; rilievo di D: riaprendo, ogni «Bene» la allontanava ancora); senza carte il tasto non c'è; `ripasso_flashcard`, 9 righe rosse prima |
| N37 | bassa | il riempimento mette le sessioni L2–L4 di un argomento in un blocco solo (circa 96 min): spostando un ripasso da 5 minuti a volte il blocco non entra più, anche con spazio libero in quel giorno (semi 76, 130, 144, 171 di D) | aperto: non dipende dai ripassi unici, che non occupano quel tempo. 25/12: un rimedio scritto (ffd0749c, 7bf8a05f) e tolto prima di uscire. Con un piano solo nessuna perdita; con più piani D ne trova con meno studio (6 su 584 alla creazione, 3 con un argomento senza lezione; 11 su 963 dopo «Ricalcola»). Si riprende solo se non toglie lezioni agli altri piani: semi 63, 1341, 1370, 1023, 1088, 1177, 1323 |
| N36 | alta | «Prepara per Claude» diceva «pronto» col solo testo se le figure di un PDF oltre 9 MB non si caricavano (già online col tasto singolo); dopo «Aggiungi» più PDF grandi del dispositivo si preparavano insieme, tutti in memoria (già online) | corretto: pronto = testo e figure; una fila sola, un PDF alla volta; `prepara_tutti` sezioni G–L, rosse prima. Nota: se l'app si chiude durante le figure può restare su Drive un blocco non usato |
| caso 3 (D) | alta | un piano nato dall'indice di un libro non diceva quale: con un'altra edizione restava senza libro, con una dispensa dall'indice fitto passava a quella in silenzio | **corretto il 25/12**: il libro si scrive nel piano (`vincoliAI.libro`); per i piani di prima in un record `libropiano`, solo se certo (titolo e pagina di almeno 8 unità su 10, ogni altro libro sotto 2 su 10). 108 piani di prova, 2 materie in italiano e 2 in inglese: 45 giusti, 0 sbagliati, 63 incerti, che tengono la scelta di prima. Resta: con i titoli riscritti dall'AI la scelta non è certa |
| caso 7 (D) | media | caricata una versione nuova di un PDF con pagine inserite, gli argomenti del piano aprivano le pagine sbagliate in silenzio, e la lezione nasceva da quelle | **scritto il 25/12, testi e schermate approvati dall’utente**: avviso nel piano, «da controllare» sulle voci, foglio «Libro e pagine» (anche per scegliere il libro a mano, caso 3). Resta: un PDF cambiato con lo stesso numero di pagine non si segnala; le pagine giuste non sono proposte |
| scelta dell'utente | — | argomenti con le carte tutte oltre l'esame: un solo ripasso invece di 2–4; due sotto il 60% di risposte giuste, con ogni taglio. «Ricordato bene» = viste almeno l'80% delle carte, sotto-mazzi compresi: sotto, 2–3 ripassi | `piano_carte_lontane`; 43 storie a caso di D (73 piani): 1 migliora, 0 peggiorano |

**Altri campi con decimali:** tetto di spesa giornaliero di Claude e voto d'esame, corretti con lo stesso lettore (`leggiNumero`), test `numeri_lingua` in italiano e in inglese, schede
comprese. Un tetto illeggibile non cambia quello scritto, e lo si dice; uno rovinato in memoria vale 2 $. Mai «nessun limite». Gli altri campi numerici chiedono numeri interi.

## Voci dell'elenco di C

| Voce | Esito |
|---|---|
| 5 «Togli materia»; 7 «Ricomincia» | verificate, a mano, ora test `piano_crea_casi` |
| 8, 9, 10, 11 date, ore, giorni e orari al limite | errori corretti, test |
| 13 obiettivo 1–4 | verificata a mano: ogni livello aggiunge ore e tipo di lavoro. Partenza verificata a mano: 43 h da zero, 23 ripasso, 15 raffinamento, ora test `piano_foglio` |
| 17 impegno aggiunto dopo | verificata a mano: Ricalcola lo evita, ora test `piano_foglio` |
| 21 esame lontano | errore N12 |
| 22 Ricalcola alle 20:40; 23 cambio dell'ora | verificate, a mano, ora test `piano_foglio` |
| 25 «Annulla» di «Da fare»; 26 «Mostra gli altri» | verificate, a mano, ora test `piano_foglio` |
| 27 taglio 5, poi 4, poi più ore | verificata a mano. Taglio 6 salvato, poi più ore: verificato a mano |
| 29 data cambiata nel foglio | verificata, a mano, ora test `piano_foglio` |
| 30 giorni, orari, sera, intensità | verificate una per una, a mano, ora test `piano_foglio` |
| 31 ordine con più piani | a mano, solo «corso»: cambia il piano aperto, non l'altro. Con l'AI allora non provata; ora test `piano_foglio` («corso» e «Per argomento» con un'AI finta) |
| 34 app chiusa durante la conferma | verificata, test (pagina sostituita, non processo ucciso) |
| 36 200 argomenti | N11 |
| 37 ripresa dalla pausa | N9 |
| 39 Ripianifica con due piani AI | **la prova a mano era sbagliata:** diceva 0 sovrapposizioni perché guardava il giorno vecchio delle voci; erano 12. Errori 1.4.f e 1.4.g, test `piano_vita` |
| 40 alleggerimento con ore condivise | N10 |
| 43 esame passato | errori N13, N23, N24; provate Oggi, Piano, Agenda, Progressi, Preparazione, «Studia ora». Agenda e Preparazione senza difetti, a mano. «Prepara la giornata» resta anche a esame passato: non provato, ora test `piano_vita` |
| Personalizzata con più piani: due o tre esami lo stesso giorno, o uno passato | verificata, `piano_esami`: al massimo 710′ su 720, 0 sovrapposte |
| 44 avvisi di copertura | verificata a mano: la voce del menu li mostra, restano dopo Ricalcola, ora test `piano_vita` |
| 47 rete spenta | verificata a mano con il service worker attivo: l'app si riapre, Ricalcola salva, «Crea piano» si apre, ora test `piano_vita` |
| 48 anteprima nell'artefatto | verificata: `ricalcola_anteprima` verde anche sulla build dell'artefatto (non dentro claude.ai) |
| 50 due finestre; versione vecchia dell'app | verificate a mano: stessi piani nelle due finestre; la versione prima di «Ricalcola» apre e ricalcola senza errori, ora test `piano_vita` (due finestre). Versione vecchia: la 0.90.0 online (ffb960bb) apre e ricalcola i piani della nuova e viceversa, ma mostra le voci spostate all'ora vecchia; a mano, **NON provata nel repo** |
| 52 tastiera | a mano: tutti i comandi si raggiungono e hanno un nome. Lettore di schermo vero: non provato, ora test `piano_vita` (lettore di schermo vero: non provato) |
| 42 gruppo con un piano eliminato | verificata a mano: al Ricalcola dopo, quota e gruppo spariscono e il piano rimasto usa le sue ore |
| 49 insiemi diversi di piani | errore N17 |
| 12 Google Calendar vero, 51 Safari vero | non provate: servono un account e un dispositivo veri |

## Voci solo di D

| Voce | Esito |
|---|---|
| ritardo di 1, 7 e 15 giorni | `piano_integro`: giorni che passano fra un'azione e l'altra |
| voce spostata a mano e poi ricalcolo | errore N26: la prova a mano aveva guardato solo le lezioni |
| ricalcolare due volte non cambia niente | errore N27; ora `piano_integro`, 200 sequenze |
| proprietà su 260 piani a caso (62 con argomenti fuori) | 0 oltre le ore, 0 sovrapposizioni, 0 dopo l'esame o prima di oggi, 0 argomenti spariti, 0 casi con più ore e più argomenti fuori |
| memoria piena | 1.4.a |
| programma che non corrisponde o con una voce sola | verificate a mano: piano completo, e lo dice; 1 unità su 6, e lo dice, ora test `piano_crea_casi` |
| AI che fallisce o risponde male; doppio tocco su «Crea» | verificate a mano: piano dall'indice, col motivo; un piano solo, ora test `piano_crea_casi` |
| backup esportato, poi Ricalcola, poi «Unisci» | `piano_due_dispositivi`: «Unisci», «Solo mancanti» e «Ripristina»; trovato N28 |
| prerequisiti in cerchio; foglio aperto a mezzanotte; dati vecchi riuniti dopo il ricalcolo | verificate, a mano, ora test `piano_vita` |
| libro aggiunto alla Biblioteca dopo | verificata a mano: il piano non cambia, ora test `piano_vita` |
| argomento aggiunto a un piano iniziato | verificata a mano solo sui dati: Ricalcola lo mette in calendario. Nell'app non ho trovato un comando per aggiungerlo, ora test `piano_vita` |
| stessi numeri in tutte le schermate | «Ricalcola», Oggi, Piano e ora «Preparazione» concordano. «Rapporto» conta le unità del programma (`programma_verifica`). Wind: letto il codice, non riceve i numeri del piano, quindi non può dirli |
| stessa voce da più punti | a mano: dal calendario (giorno e settimana) e dalla tessera «step di oggi» il tocco porta al piano giusto; da «Piano» si apre il menu della voce. Dopo la spunta Oggi e Piano danno 1/7 tutti e due. «Studia ora» non provato, ora test `piano_vita` (la proposta di «Studia ora»: `piano_esami`) |
| lettore di schermo | a mano, albero di accessibilità di Chromium sul foglio «Ricalcola»: tutti i comandi hanno nome e l'ordine è quello che si vede. Un lettore vero (VoiceOver) non provato — **NON provata nel repo** |
| scansione | non provata |

## Domande di D su 84a4273f

- **Più piani, argomenti persi:** nell'app vera nessuna perdita. 48 combinazioni (2 e 3 piani, 4 fasce, 6 orari, Personalizzata) contro il pianificatore di
  4cd52926, prima delle ore nette: 0 peggiori, 21 migliori, argomenti fuori in tutto da 922 a 856. Le 59 perdite vengono dal banco, che divide le ore in quote fisse.
- **5 minuti fra piani diversi anche nei livelli 1–3:** provato e tolto. In 24 combinazioni non restano più blocchi attaccati, ma 4 combinazioni con fascia
  stretta perdono 1–2 argomenti (689 → 694 fuori in tutto). Resta un limite scritto; se la pausa conta più di quegli argomenti, è una riga.
- **Tre piani alleggeriti insieme:** 6, 9 e 12 ore, 0 sovrapposizioni, mai oltre le ore, «Annulla» rimette tutto. Test in `piano_blindato`.
- **Taglio 2, esame a 3 giorni, 9 ore, 60 argomenti (15 → 14 contro 91bee8f2):** misura di D, 1 caso su 6.000, con durate miste e prerequisiti: le pause si contano sulla durata media dei blocchi. Contro 40753cfb resta un guadagno (8 → 14). Non corretto, d'accordo con D.
- **Memoria piena, app chiusa e riaperta:** il ricalcolo torna dalla copia d'emergenza, anche se la memoria è ancora piena; l'avviso con «Riprova» resta.

## N12: i ripassi si fermano troppo presto

Ogni argomento ha 4 ripassi, a distanze fisse dalla lezione (circa 1, 3, 8 e 17 giorni con lo Standard; 1, 2, 5 e 10 con l'Intensivo).

**Una definizione sola:** per ogni argomento, il numero più grande di giorni di fila senza ritrovarlo nel piano (lezione, mappa, quiz o ripasso), contato fino all'esame; poi la
mediana fra gli argomenti. Non contano i quiz cumulativi e le simulazioni degli ultimi 6 giorni, né le carte, che hanno la loro scadenza vera nei Ripassi.
Il numero dipende da quanto è pieno il piano: con pochi argomenti le lezioni finiscono nei primi giorni e poi c'è il vuoto. Stessi piani, prima e dopo il prototipo:

| Esame fra | Piano | Oggi | Con i ripassi in più |
|---|---|---|---|
| 60 giorni | Standard, 30 argomenti / pieno (61) | 33 / 17 | 20 / 14 |
| 60 | Intensivo, 30 / pieno (97) | 44 / 23 | 20 / 17 |
| 90 | Standard, 30 / pieno (97) | 63 / 24 | 34 / 20 |
| 90 | Intensivo, 30 / pieno (144) | 74 / 35 | 41 / 22 |
| 120 | Standard, 30 / pieno (117) | 93 / 36 | 42 / 25 |
| 120 | Intensivo, 30 / pieno (192) | 104 / 42 | 40 / 32 |

**Proposta (non applicata):** dopo il quarto ripasso la serie continua raddoppiando la distanza fino alla settimana finale. Misurata con un prototipo, 120 coppie
di piani per tabella, esami a 60, 90 e 120 giorni, da 1 a 9 ore al giorno:

| | Argomenti fuori | Intervallo mediano senza rivedere | Quiz in calendario |
|---|---|---|---|
| ore che bastano per le lezioni | 0 in più, sempre | a 120 giorni da 34–59 a 26–32 giorni | fino al 14 % in meno |
| ore insufficienti | quasi sempre di più: in media da 0 a 7,6 a 60 giorni, da 2 a 53 a 120; il peggiore +63 su circa 660 | a 120 giorni da 36–55 a 23–32 | da pochi in meno a nessuno |

**Consiglio:** sì, ma solo nello spazio che avanza. Si calcola il piano con i ripassi in più e senza: se quelli in più lasciano fuori anche una sola attività, si tiene il
piano di oggi. Così nessun argomento e nessun quiz si perde. Da misurare dopo averlo scritto.

## D3: i gradini 3–7 di «Crea piano» e le ore scritte

Oggi dal gradino 3 il piano usa la giornata intera del profilo. 200 piani a caso che senza tagli lasciano fuori argomenti (2, 3, 4 o 6 ore scritte, una materia):

| Gradino | Oggi: argomenti fuori in media, giorno più pieno (mediana; ore scritte 3) | Restando nelle ore scritte |
|---|---|---|
| 3 Giornata intera | 17,8 fuori, 8,9 h | 20,0 fuori |
| 4 Un ripasso | 17,8, 8,5 h | 19,2 |
| 5 Senza ripassi | 17,8, 8,5 h | 18,9 |
| 6 Più importanti | 18,1, 8,8 h | 22,8 |
| 7 Tutto, compresso | 0, 8,7 h | 1,1 (tutti gli argomenti in 192 piani su 200) |

Tutti i 200 piani di oggi superano le ore scritte, fino a 8,5 ore in più, e in cambio salvano da 1 a 5 argomenti in media. **Consiglio:** i gradini 4–7 restano nelle ore
scritte, come in «Ricalcola»; «Giornata intera» resta una scelta a parte, che dice quante ore al giorno diventano.

**Schizzo, solo descrizione.** La scala in «Crea piano» resterebbe così:

1. *Restando nelle 3 ore al giorno che hai scritto:* Solo lezione e quiz · Un ripasso per unità · Senza ripassi · Solo le più importanti · Tutto, compresso.
2. Sotto, staccata, una scheda sola: **«Giornata intera»** · «Studi fra le 8 e le 23, invece di 3 ore al giorno. Il giorno più pieno arriva a 8 h 55.» · pulsante «Usa la giornata intera».
   Il numero è quello del calendario calcolato, mai scritto a mano. Toccandola le ore restano scritte e modificabili.
