# SCOUT 20, mappa per la nuova struttura di Studio (D, 22/12/2026, main 9665b7f)

D → B. SCOUT 20: mappa per la nuova struttura di Studio, su main 9665b7f. Si può costruire dietro interruttore; 8 cose non hanno posto nel progetto e 2 legami appunto/lezione con la voce del piano vanno sistemati prima.

Metodo: lettura del codice, conteggi con grep, pesi gzip -9 sul build, una sonda in Chromium a 360×780. Dove non ho provato lo scrivo. Nessun file del repo toccato. Schermate dalle bozze (bozze-gen.py): S1 Oggi, S2 Sessione, S3 Studio > Piano, S4 strumenti della voce, S5 Studio > Materiali, S6 Progressi (Ora, Memoria, Esami).

## 1. VISTE DI OGGI → DOVE VANNO
Salvo indicazione, il codice sta in app.js.

OGGI, vistaOggi 08-viste.ts:141
- Riepilogo a 3 tessere e righello, riepilogoOggi :153 → ❌ non c'è in S1. Il righello va in S3, l'esame in S6, i ripassi in S1.
- Avviso di carico del giorno (PianiAI.caricoGiorno) e «Modalità esame» con «Spegni», dentro riepilogoOggi → ❌
- «Adesso», widgetStudiaOra 07-studiaora.ts:25 (calcolo in motore-studio.js) → S1 «Sessione»
- Quiz da riprendere, quizDaRiprendere 07-quizsessione-tipi.ts:24 → ❌
- Rituali mattino/sera, rigaRituali 07-chiusura.ts:36 (rituali.js) → ❌
- Agenda, agendaOggi :183 → S1. Il campo «Chiedi o aggiungi» (campoRapido) nella bozza non c'è → ❌
- «Inizia in 3 passi», iniziaIn3Passi :211 → ❌ manca lo stato vuoto in tutte e 6 le bozze.

SESSIONE
- Scelta: SessioneStudioUI.scegli, 07-sessionestudioui.ts:223 (sessione-studio.js) → S2. Sessione in corso: apri :106 → resta com'è.

STUDIO, vistaStudio 07-studio.ts:632
- Ripassa: widgetRipassa 07-coda.ts:171 → S1 «Ripassi».
- Mazzi: vistaCarte e vistaMazzo, 07-carte.ts → S5 «Carte». Importa, Su misura (carte-ripasso.js), Nuovo mazzo e i mazzi di piani eliminati (MazziPiani.sezione) → ❌ non disegnati; proposta: menu ⋯ di S5.
- Da rifare: vistaErrori 07-extra.ts:30. Domande sbagliate → S1. Schede sotto soglia e domande AI da approvare → ❌
- Piano: vistaPiano :789, righelloPiano :757 → S3. Selettore fra più piani e «Gestisci» (menuPiano 07-generatore.ts:181), Ripianifica, giorni passati → ❌ non disegnati, ma indispensabili: proposta, menu sul nome del piano in S3.
- Dettaglio argomento: vistaSottostep :692 (schede, microstep, solo prioritarie, scarica PDF) → S4 solo in parte. Il cruscotto dei corsi a schede → ❌
- Menu della voce: MenuLungo.voce 08-lungo.ts:111 circa → S4. Prova a freddo, Richiamo, Sposta e Avvia timer non sono nella bozza → ❌
- Progressi: vistaEsami 07-extra.ts:270 → S6 Esami; vistaStatistiche :186 → S6. Padronanza :168 e ricordo per materia → S6 Memoria. Tempo di studio, sonno, argomenti per materia (:245, con «Modifica corso») → ❌
- «Altro ▾»: I miei quiz (crea.js) → S5. Sposta quiz importati, Centro avanzato, Nuovo corso → ❌; proposta: ⋯ di S5. «Crea» → + in testata di S3/S5.

APPUNTI, vistaAppunti 07-appunti.ts:510
- Appunti e mappe → S5 «Appunti». Griglia/elenco, Importa, Seleziona, i due «Ripassa» → ❌; i «Ripassa» stanno già in S1. Le mappe non hanno un filtro loro in S5.
Lezioni: oggi l'elenco è in Biblioteca (biblioteca-viste.js:22). S5 lo duplicherebbe: va tolto di là (regola ⭐ allineamento).

I ❌ in ordine di importanza, da decidere con l'utente: (1) gestione del piano, (2) stato vuoto, (3) quiz da riprendere, (4) campo «Chiedi o aggiungi», (5) rituali, (6) corsi a schede, (7) approvazione domande AI, (8) tempo di studio e sonno.

## 2. INGRESSI
- Barra: elenco in 09-main.ts:220, più SEZIONI_BARRA 08-viste.ts:687 (interruttori in Aspetto). Lo scorrimento laterale usa lo stesso elenco (:277).
- vaiStudio 08-viste.ts:60: usato da Oggi (:170-173), Studia ora (07-studiaora.ts:51-52), menu lunghi (08-lungo.ts:73, 125, 131, 156), Wind (07-assistenteai.ts:29-31, 77, 82), piani (07-generatoreui.ts:115, 07-pianocrea.ts:290, 07-coda.ts:168, 07-pianiai.ts:169), Biblioteca (07-bibliotecaui.ts:234, 237), 07-extra.ts:240.
- Scritture dirette che saltano vaiStudio: 07-extra.ts:257, 542, 564, 570; 07-studio.ts:812-813.
- vai('appunti'): 08-lungo.ts:92-94, 07-assistenteai.ts:32, 74, 75, 81, 07-crea.ts:46-47.
- Manifest: ?az=studia, aggiungi, ripassa, condividi (09-main.ts:375 in poi) aprono azioni, non viste: non si rompono.
- Notifiche ntfy: non ho trovato link a viste nelle ricerche fatte; non verificato a fondo.

Provato in Chromium: con Appunti nascosta dalla barra vai('appunti') apre ancora la pagina, 0 errori JS, ma nessun tasto della barra è attivo e non c'è «indietro». Quindi NON si rompe niente se il nome 'appunti' resta come destinazione; va però reindirizzato a Studio > Materiali.
Da sistemare:
a) tabNascoste: chi ha nascosto Studio perderebbe dalla barra anche gli Appunti. Con la struttura nuova Studio non deve essere nascondibile, o va ignorato il vecchio valore.
b) MenuLungo.sezione (08-lungo.ts:72): manca il caso 'progressi'; il caso 'appunti' va unito a 'studio', che ha già 6 voci su 6.
c) Aiuti (07-aiuti.ts): 'apcomandi', 'mappelista', 'lungoappunto', 'lungopiu' dicono dove: ['appunti']; 'progpiega', 'lungoesame' dicono 'studio' ma andranno in Progressi; 'studiotre' va riscritto.
d) Il pilota dei Progressi si accende solo se UI.scheda === 'studio' (07-oggipilota.ts:41): in una scheda 'progressi' non partirebbe.
e) «＋» e pulsante flottante dipendono da UI.scheda (09-main.ts:234, 247-250).
L'etichetta «Progressi» sta in barra a 360 px: 51 px su 54 (carattere predefinito; con testo ingrandito non verificato).

## 3. MATERIALI PER VOCE DEL PIANO
Chiave stabile = piano + uid dell'unità. La chiave v.k invece cambia: con «Ricalcola» prende il suffisso .rN (07-pianificatore.ts:673).
- QUIZ: buono. pianoId + voceId o uid; ricerca già pronta in quizUnita 07-freddo.ts:75, uidDi 07-archivioquiz.ts:50. Incerto per quiz nati da libro, da argomento o da Wind: senza pianoId.
- FLASHCARD: buono per quelle di «Prepara la giornata»: mazzoPiano(pid, uid) 07-carte.ts:300; per il giorno, carteDelGiorno 07-studio.ts:566. Corsi a schede: campo sub. Mazzi propri, importati e da appunti: nessun legame col piano. Oggi però «Flashcard» nel menu della voce apre tutta la vista carte, non il mazzo dell'unità (08-lungo.ts:125).
- LEZIONI: debole. Il record ha fileId, pagine e un solo campo `piano` = v.k (07-lezione.ts:23, 585 circa), senza pianoId né uid; aprirla da un'altra voce lo sovrascrive (`nuova`, :57 circa). Dopo «Ricalcola» il confronto esatto fallisce e si ripiega su libro + pagine: se il PDF non è sul dispositivo, la lezione non si trova. Dedotto dal codice, non provato. Rimedio: confrontare per uid come uidDi, e pagine come riserva.
- APPUNTI: ROTTO per i piani AI. «Nuovo appunto su…» dalla voce salva solo il titolo, senza `sub` (08-lungo.ts:133), e il menu cerca gli appunti solo per i corsi a schede (`ap`, circa :114). L'appunto finisce in «Senza step». Il richiamo invece salva sub = v.k (07-richiamo.ts:48), ma il menu della voce non lo ritrova. Dedotto dal codice. Appunti.vocePiano (07-appunti.ts:204) sa già risalire dalla chiave vecchia all'uid: è la base giusta.
- MAPPE: discreto. fonte.capitolo = 'u:' + uid (08-lungo.ts:63), ma senza pianoId: gli uid sono U1, U2… in ogni piano e il confronto non guarda nemmeno il libro, quindi due piani possono scambiarsi la mappa. Dedotto dal codice.
Per il giorno: unione degli uid delle voci di quel giorno, tenendo conto degli spostamenti (Studio.dataVoce).

## 4. TEST
510 file .py in test/. Conteggio per testo, non per esecuzione: è un limite superiore.
- 370 usano .tabbar solo come segnale di «app pronta»: non cambiano se la classe resta.
- 64 toccano o leggono un tasto della barra. Di questi 11 passano da «Appunti»: appunti, appunti_selezione, calcoli, e2e, fase4, gesti, penne, r15_buchi, u158_modelli_unici, u197_mano_riempimento, u198_mano_elimina_pagina.
- 2 elencano i tasti: p144_movimento, u115_barra_interruttori.
- 25 usano vai('appunti'): a11y, appunti, appunti_pilota, appunti_redesign, appunti_riordino, appunto_ricarica, cambio_giorno, liste_blocchi, mappe_appunti, mappe_editor, mappe_mano, mappe_partenza, ondata0_dati, r16_azioni, r2_modali, segnaposto_360, tasti_lunghi, u025_bottoni_stretti, u088_annulla_barra, u090_appunti_simboli, u101_stato_vuoto, u106_nomi_accessibili, u159_calcolo_in_riga, u177_plurali, wind_schede.
- 58 usano le viste che si spostano (carte, errori, statistiche, esami, schede); i più legati: studio_tre_viste, u058_studio, prog_pilota, progressi_redesign, carte, u055_ripassi_conta, u098_ripassa_ora, ricordo_materia, simulazioni, domande.
- 27 usano la vista Piano: i più legati piano_redesign, u056_riga, u153_ripianifica.
- 36 usano i riquadri di Oggi: il più legato oggi_pilota (27 usi).
Con interruttore spento devono restare tutti verdi senza modifiche. All'accensione si adattano: è un cambio di percorso, non un allentamento.

## 5. PESO (gzip, byte liberi sotto il tetto)
app.js 292.740 su 307.200: 14.460 liberi.
Quasi pieni: mascotte 27, preparazione 36, rituali 67, aiuti 126, piano-adatta 131.
Con margine: carte-ripasso 311, quiz-piano 367, archivio-quiz 437, crea 447, motore-studio 474, sessione-studio 616, lezione 685, giornata 778, prog-pilota 845, progressi 981, strumenti-quiz 1.040, appunti-pilota 1.794, oggi-pilota 2.213. style.css 46.944, tetto non verificato.
Proposta: un chunk nuovo studio-nuovo.js con S3, S4, S5 e il gestore dei materiali. Mia stima, non misurata: 6–8 KB. In app.js solo l'interruttore, gli ingressi e lo scheletro di caricamento (stima sotto 1 KB). Aiuti è il collo di bottiglia: 126 B non bastano per i tutorial nuovi e la riga NOVITA; si libera spazio riscrivendo 'studiotre' e 'progpiega' al posto di aggiungerne.

## 6. PROPOSTA
Interruttore: campo facoltativo in Impostazioni (03-modello.ts:60 in poi), per esempio strutturaNuova?: boolean, assente = spento. È sincronizzato, quindi vale su tutti i dispositivi. Punti da toccare: elenco barra (09-main.ts:220), scelta della vista (:214), vaiStudio, vai (alias 'appunti' → Studio > Materiali, come già fa 'note' → 'appunti' in 08-viste.ts:37), MenuLungo.sezione. Aggiungere 'progressi' a Scheda (08-viste.ts:8). Le viste vecchie non si toccano.

Ordine, ogni pezzo consegnabile da solo:
0. Legami (senza interruttore, è una correzione): appunto dalla voce con sub; appunti e lezioni ritrovati per uid; mappe anche per libro. Test: crea dalla voce, Ricalcola, ritrova. Serve a tutto il resto.
1. Funzione unica materiali(piano, uid) → quiz, carte, lezioni, appunti, mappe. Solo lettura, con test, nessuna schermata.
2. Interruttore + barra + scheda Progressi che riusa vistaEsami e vistaStatistiche. Togliere la vista Progressi da Studio.
3. S5 Materiali, riusando gli editor esistenti. Toglie, a interruttore acceso: scheda Appunti, «I miei quiz», vista Lezioni in Biblioteca.
4. S3 + S4: piano e foglio della voce. Toglie il menu ⋯ della voce, sostituito dal foglio.
5. S1 Oggi con i ripassi. Toglie la vista Ripassa di Studio e le tessere.
6. S2 Sessione con scelta delle voci: secondo il documento, dopo l'11/01.
Sottrazione finale: quando l'utente accende e conferma, si cancellano le viste vecchie e l'interruttore; altrimenti restano due strutture da mantenere.
Per giovedì 24/12: prudente puntare a 0–3; 4 e 5 dipendono dalle decisioni sui ❌. È un giudizio, non una misura.

Decisioni che servono all'utente prima del pezzo 4: dove va la gestione del piano, che cosa resta di Oggi (riprendi quiz, rituali, campo rapido), che fine fanno i corsi a schede.

Resoconto SCOUT 19 ancora solo locale: lo carico su Drive quando mi dai il via.
