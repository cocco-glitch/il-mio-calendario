# DA FARE · lista unica dei lavori (la aggiorna solo B)

Chiesta dall'utente il 23/12/2026. Copia breve nell'handoff su Drive, §2, con gli stessi numeri. **Se non coincidono vale questa.**
Aggiornata: 23/12/2026, 22:10Z · online: main `91bee8f2`, artefatto `1798063395-0ea7`.

## Come si ordina (regola dell'utente)
1. **Ogni cosa messa online si porta dietro i suoi figli** (1.1, 1.2…): problemi nati da lì, verifiche, revisione completa («blindare», vedi LEGGIMI). I figli vengono **subito dopo**, prima del numero seguente, anche se il numero seguente sembrava il prossimo.
2. **Un problema nuovo si innesta sotto la cosa che lo ha causato**, mai in fondo. Se riguarda una cosa già chiusa, quella si riapre e torna in alto.
3. Dentro un gruppo: errore che fa perdere dati o studio → errore che si vede → sospetto → verifica → limite → miglioria.
4. **Prima l'urgenza:** se all'utente una funzione serve subito, si corregge quella e va online; la revisione parte appena è online.
5. Ogni sessione finisce il proprio gruppo prima di aprirne un altro. Una cosa già pronta e verificata non aspetta la revisione di un'altra sessione, ma D controlla per primi i gruppi più in alto.
6. Un gruppo si chiude solo quando nessun figlio è aperto. Le voci chiuse si tolgono da qui: la storia sta nel diario del giorno.
7. Le cose nuove senza legami vanno in fondo, sopra l'ultima voce fissata dall'utente.

## Notte 23→24/12 (overnight: l'utente dorme, nessuna domanda, niente messa online, niente Drive)
**Treno delle versioni**, ognuna contiene la precedente, così al mattino si pubblicano in ordine, una o tutte:
1. C `piano-blindato` `84a4273f` (1.4.a, 1.4.c, N1, N10): **CI verde, D sì → pronta per l'ok**
2. C `piano-campi` `2408bef6` (1.4.b, 1.4.h): D sì; CI rossa solo per il calendario di notte (1.4.l), corretto nella 3
3. C `piano-numeri` `0a03fd34` (virgola ovunque, calendario): **D sì** a `fbedf98a`; dopo cambia solo il test `lezione_invarianza` (leggeva troppo presto). CI 51469571416 in corso
4. F `epic-mayer-d64pzp` `8e9849b9` (3.1, 3.3.a, aspetto da un altro dispositivo, frecce): CI 51467971313 **verde**; D sì a `0b440d38`, minuti di studio **D sì**; manca la correzione finale (3.3.b), frecce e aspetto da guardare lì
5. A `fervent-rubin-eg8l0r`, testa finale in arrivo (2.1–2.3, 5.1, salvataggi)
6. C `piano-dopo` `ea2856e4` (1.4.i) + testa di A + patch di E (4.1.d) · **D no a `670b33a5`**: Ricalcola si blocca se alcuni argomenti sono già fatti e gli altri non entrano (C corregge)
7. E `focused-dirac-bozn5q`, figure (4.1): aspetta la prova dell'utente sull'iPad
D controlla nello stesso ordine. Dopo la propria testa ogni sessione blinda il suo sistema (1.4, 2.3, 3.3, 4.3), poi 5.1 (A) e 5.3 (E). Il gruppo 8 resta ultimo: niente codice.

Stati: `in corso` · `da fare` · `da verificare` (chi) · `aspetta` (che cosa) · `ok` = serve il sì dell'utente per la messa online.

## 1. Piano · C · Ricalcola online dal 23/12 (`91bee8f2`), **provato dall'utente sui suoi dati: «funziona»**
- 1.4 `da fare` **Blindare il sistema «piano»**, subito dopo 1.2. Elenchi separati di C e di D (`progetti/2026-12-23-revisioni/piano-elenco-D.md`, 34 voci: C non lo legge prima di consegnare il suo), da confrontare. Punti già noti: **Elenchi consegnati e confrontati:** `progetti/2026-12-23-revisioni/piano-elenco-C.md` (52 voci e confronto in fondo). C li può leggere tutti e due.
  - 1.4.a `ok` Messaggio di successo a salvataggio rifiutato: corretto in `84a4273f`, D sì.
  - 1.4.b `da verificare` Seconda testa `e845df59`: **D sì** (calendari identici 3.200 su 3.200): controllo unico dei campi per Crea, schede e Ricalcola (N2–N8), avviso alla ripresa dalla pausa (N9), anteprima più veloce (200 argomenti su processore lento: da 41 a 12,5 s). Tabella delle voci: `docs/audit/2026-12-24-revisione-piano.md` sul ramo. Testi da far vedere all'utente. **N13, errore medio già online:** Ricalcola con l'esame già passato svuotava il piano; ora chiede la data nuova. Provate dopo e a posto: programma che taglia tutto, AI che fallisce, doppio tocco, avvisi di copertura, backup importato, service worker. Restano: scansione, Safari vero, libro aggiunto dopo, gruppo eliminato, insiemi diversi di piani, stessi numeri ovunque, backup con «Solo mancanti» e «Ripristina tutto». Stessa voce da calendario, tessera di oggi e Piano: a posto («Studia ora» non provato). Foglio Ricalcola: nomi e ordine giusti per il lettore di schermo (VoiceOver vero non provato).
  - 1.4.h `2408bef6`: **D sì**, CI da rifare per 1.4.l; `7ea6c9de` da verificare. Corretti in `2408bef6`: giorno dell'esame, numeri con esame passato, **virgola nelle ore**. In `7ea6c9de`: stesso lettore per tetto di spesa di Claude e voto d'esame (un valore illeggibile spegneva Claude in silenzio: ora lo dice).
  - 1.4.i Due difetti medi già online, corretti in `670b33a5` su `claude/piano-dopo` (`da verificare`, D): **N16** «Preparazione» contava le voci (Biologia: «0 di 144» → «2 di 16 già studiati»); **N17** due dispositivi con piani ricalcolati diversi: avviso unico dopo la sincronizzazione, con «Ricalcola…», mai durante quiz o voce. Lì anche **piano vuoto** in «Schede dei corsi» (0,5–1,5 ore, 120 minuti per argomento: «Piano creato» con 0 argomenti) e due difetti bassi: ora lo dice mentre scrivi e non crea. Caso vero senza nessuna lezione: esame fra 3–5 giorni e studio solo la domenica; ora lo dice.
  - 1.4.l `da verificare` Calendario col telefono girato e testo al massimo, fra mezzanotte e le 2: nessuna ora in vista. Corretto in `2b370282`: verde in CI proprio in quell'ora. Faceva cadere la CI di tutti a quell'ora.
  - 1.4.c `ok` (`84a4273f`, D sì, CI verde) **Errore già online, da correggere ENTRO il 6/01** (l'esame è l'11): con esame fra 3–5 giorni, fascia stretta e «Tutto, compresso» possono uscire argomenti che ci stavano (caso peggiore 19 → 14). Corretto in `84a4273f`, CI 51451684961: su 700 piani a caso con esame fra 3–5 giorni nessuno perde argomenti rispetto alla versione online, 3 ne guadagnano. Insieme: 1.4.a, N1 e N10 (due piani alleggeriti insieme, 696 minuti con 9 ore scritte). Limiti da scrivere: 5 minuti fra piani tolgono 1–2 argomenti in 5 combinazioni su 18; «ne hai N h» al massimo 10 h sopra il vero.
  - 1.4.d `da verificare` (D, un suo caso) Argomenti persi con più piani: C nell'app vera trova 0 casi peggiori su 48 e 21 migliori; era il banco di prova di D.
  - 1.4.e Tre piani alleggeriti insieme e memoria piena alla riapertura: a posto. LIMITE: 5 minuti fra piani diversi solo nella Personalizzata; negli altri livelli toglierebbe 1–2 argomenti in 4 combinazioni su 24.
  - 1.4.f `aspetta` (decisione dell'utente) «Crea piano», dal gradino 3 in su, supera SEMPRE le ore scritte (200 piani su 200; con 3 ore scritte il giorno più pieno mediano è 8,5–8,9 h). Restando nelle ore: 1–5 argomenti in più fuori ai gradini 3–6, 0–1,1 al 7. Consiglio di C: gradini 4–7 dentro le ore, «Giornata intera» come scelta a parte.
  - 1.4.g `aspetta` (decisione dell'utente) **Ripassi radi nei piani lunghi.** Misura: per ogni argomento il numero più grande di giorni di fila senza ritrovarlo, poi la mediana; esclusi quiz finali e carte. A 120 giorni, oggi → con ripassi in più: Standard 30 argomenti 93 → 42, piano pieno (117) 36 → 25; Intensivo 30 argomenti 104 → 40, pieno (192) 42 → 32. Solo se non lasciano fuori niente. Non riguarda l'11/01.
  - Provati e a posto: data avanti, indietro e passata nel foglio; impegno aggiunto dopo; cambio dell'ora; Ricalcola di sera. Da rifare: alleggerimento con ore condivise. Mancano: due finestre, versione vecchia, service worker.
  - piano tolto dalla pausa che si sovrappone; due dispositivi senza rete che ricalcolano insiemi diversi; «Annulla» che dura solo 10 secondi;
  - due piani, uno alle porte e l'altro che non ci sta: nessuna indicazione di quante ore servono;
  - «Tutti i piani attivi» spento: la frase conta solo il piano aperto; con 14 ore non propone di allargare la fascia;
  - due durate cambiate a mano su due dispositivi: ne resta una (M-2).

## 2. «Chiedi a Wind» · A · online dal 23/12
- 2.1 `da verificare` (D) Scorrimento rifatto in `02286e7d`; CI 51451428254 su `1429fc28` tutta verde, WebKit compreso. Testa ora: `7a25e5ba`, da unire con quella nuova di F.
  - 2.1.b `da verificare` Suggerimento «Chiedi a Wind…» tagliato con testo grande e voce spenta: corretto in `f7d029b2` a 360, 390 e 402 px. Fino a 420 px la barra resta a misura normale anche col testo grande. Testa per D: `137c5130`.
- 2.2 `da verificare` Voci 25 e 48: erano errori veri, corretti in `02286e7d`. La seconda domanda ora avvisa che la prima può aver usato la quota; senza il testo del libro lo dice chiaramente.
- 2.3 `da verificare` (D) **Blindare, revisione chiusa da A** (`9ab516f9`, test chiedi_voci): ogni voce ha un esito. Errori trovati e corretti: 43, 27, 7, 22 e le frasi. Limiti: 21 (domanda mista), 23 (istruzioni nascoste nel testo: si vede solo con risposte vere), 38 (dettatura della tastiera). 52 corretta. Aspettano l'utente: 10, 58, 59.
  - 2.3.a `da verificare` Tre messaggi d'errore dell'AI resi chiari (`60ab6086`): testi da far vedere all'utente.
  - 2.3.b `da verificare` (D) «Salvato» detto senza esito: corretto ovunque con `seSalvato` (`2d8a1d5c`, `e6ad714b`), 5–6 ms in più; disco muto: «Non ancora salvato» dopo 4 s. Senza prova propria: flashcard dall'appunto, «Leggi indice», «correggi pagina», «Ripara errori», «Estrai indice», «Importa come corso», cartelle.
  - 2.3.c `in corso` (A) `3752d482`, 03-modello.ts, commit a parte: nuovi tentativi a 2, 10, 20, 40, 60 s; mai due insieme. **PERDITA DI DATI già online:** a memoria piena, con due schede aperte, la seconda sostituiva la copia d'emergenza della prima; chiudendole tutte e due si perdevano le modifiche della prima. Esce solo se D è certo. **B l'ha riletto: 18 test su 18, ma resta una perdita** se le schede non possono parlarsi (BroadcastChannel assente): 2 casi su 3. Rimandato ad A con la prova. A l'ha chiuso in `a7e96e58` (trovato anche da sé); testa `759cf800` in arrivo, B rilancia le sue prove, poi D. Si toglie da solo: `git revert --no-commit a7e96e58 3752d482`, poi l'elenco in test/tutti.sh a mano. **Terzo commit (locale, 23:49Z):** tornando dal secondo piano una scheda riscriveva la versione vecchia sopra quella salvata da un'altra; ora rilegge disco e copia prima di ogni tentativo. E una scheda non riscrive più un dato dopo «Cancella i dati». 27 controlli. C, unendo: provare dopoUnione fatto partire da un nuovo tentativo.
- 2.4 `da verificare` (utente, iPad): domanda vera, domanda con un numero sbagliato, dettatura e tastiera (10, 58, 59). Più: app in Claude, Safari e icona in Home hanno memorie separate? (non verificato)
- 2.5 `da verificare` Limiti scritti in MANUTENZIONE (`9ab516f9`).
- 2.6 `da verificare` (utente, iPad) Banca nell'artefatto: aprire un quiz delle 217 schede.

## 3. Wind che legge e «Il tuo Wind» · F
- 3.1 `ok` se la CI è verde. **D sì** a `0b440d38` = main + C `84a4273f` + leggio, libro, occhi, «Il tuo Wind», cambio voce che riprende (`b42e6393`: D sì, CI verde) + 3.1.c, 3.1.d. CI 51459582104 e D sulle parti nuove.
  - 3.1.a `da verificare` «Torna allo standard» intero a 360 px con testo grande: corretto in `2c332f66`.
  - 3.1.b `da verificare` **Utente, 23/12:** via la frase a voce «Ora le domande sullo schermo» a fine concetto (it e en): suona come se continuasse, è rumore. Resta solo lo sguardo di Wind, in silenzio. Torna variabile col gruppo 8. Fatto in `b42e6393`.
  - 3.1.c `ok` (D sì) «Paragrafo dopo» sull'ultimo paragrafo chiude la lettura; corretta anche la freccia → sulla barra.
  - 3.1.d `ok` (D sì) A lettura finita: «Finito» e «Riascolta».
  - 3.1.e `ok` (D sì) ERRORE MEDIO trovato da F: dopo un paragrafo saltato e una domanda sbagliata, Wind rileggeva da solo il paragrafo saltato. Corretto.
  - 3.1.f `ok` (D sì) **Già online, confermato da D in 8 casi su 8:** saltando in avanti e poi interrompendo (cambio voce, audio, rispiegazione) Wind ripartiva dal paragrafo saltato. Ora c'è un segnalibro. Trovato con tocchi casuali: giri senza errori da 2 su 25 a 94 su 95.
- 3.2 `aspetta` Ricalcola online → unione, CI, sì di D, foto dell'app vera all'utente → `ok`. **Aspetto approvato dall'utente il 23/12 sulle foto di `6531ad49`** (non è l'ok alla messa online).
- 3.3 `in corso` **Blindare voce e mascotte in lezione**: elenco in preparazione da F. Punti noti: voce con lo schermo bloccato (utente, iPad); «Accendi l'audio» anche in quiz e flashcard; voce che rilegge il paragrafo dopo «C'è un errore?». F ha già il suo elenco (47 voci, 16 mai provate); D scrive il proprio alla cieca. Elenco di F: `progetti/2026-12-23-revisioni/voce-elenco-F.md` (D non lo apre prima del suo). **Esiti:** 11 × 38 e 13 × 14 errori corretti (dettatura non coperta); 6 × 9 a metà («per frase» da fare); cambio livello mentre legge verificato. «Per frase» verificato su iPad simulato, 30 giri su 30. Altre 11 voci verificate (rotazione, domanda più cambio voce, guasto a metà, ricarica…); test fissi da scrivere per 7. LIMITE: dopo una ricarica si riparte dal titolo del concetto. In corso: aspetto da un altro dispositivo, frecce nelle scelte uniche; poi A8, B8, E9, E11.
  - 3.3.a `ok` (D sì) **SERIO, quasi certamente già online dal 22/12:** la voce in pausa contava come studio (20 minuti di pausa = 20 minuti di studio e di ascolto), e l'ascolto vero dopo 3 minuti senza tocchi non contava. Corretto in `c42a41c9` e `dd186f3f` (schermo bloccato). Testa `aaa95dbb`, CI 51465595473. Ora: 20 minuti di ascolto senza tocchi = 1.200 s; pausa = 0; schermo bloccato con la voce che continua = tutto (prima un minuto su sei); dispositivo addormentato = al più 70 s. I minuti già registrati restano gonfiati e non si distinguono con certezza: **da dire all'utente**. D: 10 minuti di ascolto senza tocchi contavano già anche online; l'errore vero è la pausa (20 minuti = 20 di studio) e lo schermo bloccato (10 = 1,3). Taratura del piano: usa la stessa funzione, non misurata.
  - 3.3.b `in corso` (F) «C'è un errore?» mentre Wind legge: la voce tace, poi rilegge il paragrafo corretto dall'inizio; se era in pausa o finita resta così. Nasce da un errore di `8e9849b9` (a lettura finita ripartiva dal titolo), mai online. F cerca tutti i punti che dipendono dal testo del tasto.
  - 3.3.c `da fare` (F, dopo la testa finale) «Accendi l'audio» in quiz e flashcard.
  - Trovati da D: aspetto di Wind da un altro dispositivo e frecce nelle scelte uniche corretti in `8e9849b9`, `da verificare` (D). Resta: stile e colore cambiati su due dispositivi senza rete, vale solo l'ultimo.

## 4. Figure che si aprono con la voce · E
- 4.1 `in corso` `6bff4dc5`: apertura guidata, ordine di due figure, parentesi a voce, PDF sostituito o arrivato dopo (errori veri, corretti). CI 51439540914.
  - 4.1.a `da verificare` (D) **Errore già online, gravità media:** con due PDF che hanno la stessa «Figura 2.1» si apre sempre la prima. Corretto in `6a415592`: vale la pagina citata; se non basta a distinguere, l'app non sceglie e le due figure restano in fondo con la loro pagina. Esce con 4.1.
  - 4.1.b `da verificare` Solo nel codice nuovo: «Tabella 2.1» apriva la Figura 2.1 e «Figure 12.1» la 2.1. Corretto in `20519dab`. Confermato da D per conto suo.
  - 4.1.c `da verificare` Minori, trovati da D: «Figura 3b» si apre col tocco e non con la voce; con la mascotte spenta, riquadro vuoto in orizzontale basso e fuori schermo dopo la rotazione. Corretti da E in locale (sotto 100 px di immagine il riquadro non si apre; alla rotazione si toglie). Testa con 4.1.c e 4.1.d attesa verso le 22:15Z.
  - 4.1.d `in corso` **ERRORE GIÀ ONLINE, confermato su main, gravità media-alta:** nell'app in Claude, con PDF sopra 9 MB, la lezione resta ferma su «Wind scrive…» se Drive rifiuta o non manda un blocco, anche col testo del libro già salvato. E lo corregge in un commit indipendente, applicato da C come primo commit della sua testa: **può uscire prima delle figure**, col sì dell'utente.
  - `8b66101e`: CI verde ma D no (voce accesa: figure perse). Rifatta:
    - **Patch rifatta da E**, `e6d75dfe`, **D dice SÌ** (23:59Z). 36 controlli nuovi, 215 su 215. A 1 Mbit/s: errore a 60 s, poi «Prova di nuovo» finisce in 39 s. Causa comune: nell'app in Claude le letture di Drive non avevano un tempo massimo; ora 60 s per un file e 20 s per gli elenchi, in un punto solo (lezione, lettore, quiz, chat). Figure in ritardo: entrano alla prima pausa, mai mentre la voce parla.
    - `in corso` (E), prima che C la applichi: con rete sotto 1 Mbit/s ogni «Prova di nuovo» aggiunge uno scarico (395 s invece di 190; mai più di due insieme); spegnendo la voce il paragrafo ascoltato esce dallo schermo; l'avviso delle figure resta anche dopo che sono entrate.
    - Corretti anche: «Leggo le pagine…» senza fine; **domanda a Wind dal lettore PDF che non partiva mai**; figure assenti fino al riavvio dopo un blocco fallito.
    - Restano senza limite: scritture su Drive (voluto: doppioni), risposta di Claude (E propone un valore), scarico nella PWA (scelta del 16/12). Da fare in 4.3: una lezione già scritta si apre subito anche se Drive tace e il testo del libro non è salvato.
- 4.2 `aspetta` unione dopo chi esce prima, sì di D, **prova dell'utente su iPhone e iPad**: parole tagliate, figura aperta e chiusa al momento giusto → `ok`. **L'utente vuole un avviso quando sono pronte da provare sull'iPad** (E propone dove e come).
  - Proposta di E: secondo artefatto privato «Prova figure», app vera, vuoto e separato dai suoi dati, voce di Claude dichiarata, lezione sulla sinapsi con 4 figure disegnate da noi; 5 cose da guardare in 5 minuti. In preparazione; **crearlo chiede l'ok dell'utente**. Sull'iPhone la voce di Claude risulta negata: lì si prova quella del dispositivo.
- 4.3 `da fare` **Blindare le figure**: `docs/scouting/figura-si-apre/SISTEMA-FIGURE.md` sul ramo di E (53 voci, circa 22 mai provate). Prima: pausa nei 900 ms, Avanti con le miniature in arrivo, due fonti con la stessa figura, lezione nell'app installata, foto del quiz vecchia fino al riavvio (6.9). Confrontato con l'elenco cieco di D (27 voci): a E ne mancavano 13, aggiunte tutte (tabelle lunghe, figure senza numero, falsi, intervalli, figura in un altro concetto, tema scuro, velocità, PDF eliminato, 40 figure, flashcard e appunti…).

## 5. Resti di cose già online, senza sessione
- 5.1 `da verificare` (D) Il «?» spiegava solo i pulsanti già visibili (difetto generale: Statistiche, Calendario…). Corretto da A in `7a25e5ba`: lo schermo va a ognuno.
- 5.2 `da fare` Errori di contenuto nelle lezioni salvate, da correggere con «C'è un errore?» e il libro davanti (utente): Moto parabolico (la pendenza della tangente dà la velocità), Mutazioni genomiche (trisomia = un cromosoma in più), Raft (Src acilata), ECG/EEG/EMG (elettromiografia). Da controllare: anticodone della selenocisteina, «massimo 40 kb».
- 5.3 `da fare` Conversione sbagliata con un conto coerente (900/100); numeri composti a parole nelle spiegazioni; `[pag. N]` con lo stesso lettore degli altri rimandi.
- 5.4 `da fare` Biblioteca: percorso sopra «Tutti i libri» e «Recenti»; fuoco dopo il filtro.
- 5.5 `da verificare` Il test `rituali` rosso una volta sola (22/12), causa non trovata; dimensione testo massima e «Cerca aggiornamenti» sui dispositivi veri (utente).
- 5.6 `da fare` Evidenziatore a frasi: oggi in prova e spento; giudizio dell'utente, poi accenderlo o toglierlo.
- 5.7 `da fare` Minuti della lezione per id (due lezioni con gli stessi numeri si confondono); «Rimetti solo questo» nel cestino, da proporre; misura del richiamo a fine lezione, dal 26/12.
- 5.8 `da fare` Un appunto diviso in due copie: la flashcard che passa alla copia riparte senza storia dei ripassi (V-3).

## 6. Funzioni già decise, non cominciate
- 6.1 **Fonti insieme** (libro come base, poi diapositive, dispense, foto), un pezzo per volta: record della fonte e collegamento a mano → lezione arricchita → piano senza doppioni → abbinamento proposto → quiz → selettore unico → ordine del docente → foto a mano. Fino al terzo pezzo non mettere libro e diapositive insieme in «Crea piano» (ore +120%).
- 6.2 Rimandi a più fonti in tutta l'app (secondo tempo).
- 6.3 Decisioni dell'utente ancora aperte: appunto eliminato qui e modificato là (oggi vince l'ultimo gesto); prova della pagina «Misura di Google Drive»; 4 aggiornamenti di Dependabot; chiave Gemini rifiutata (401); cartella «Calendario personale» in un altro account; ora dell'esame.
- 6.4 Manutenzione di B: rami `claude/prova-ripresi` e `-2` da togliere, regole e bacheca su Drive, fogli di stile divisi (R4), ridisegno dei ripassi (R7).

## 7. Dopo l'esame dell'11/01/2027
- 7.1 Livello per argomento: da zero, da rinforzare, da ripassare (`progetti/2026-12-23-livello-per-argomento/`; studio di E sul suo ramo). Si anticipa solo se una sessione resta libera.
- 7.2 Spiegazione e domande in una sola chiamata: 6 coppie alla cieca da giudicare (risparmio misurato 18,5%).
- 7.3 Voto stimato contro voto vero; profilo di studio; quanti ripassi con un esame lontano.
- 7.4 Entro il 06/01: chiedere se rinnovare il nullaosta ai subagenti.

## 8. ULTIMA, fissata dall'utente · Personalità di Wind su misura
**Richiesta (23/12):** «poter organizzare un profilo di personalità personalizzato dalle impostazioni nel quale si possano mettere insieme più personalità per un'esperienza più intima o più piena o più verosimile».
- **Oggi:** 5 caratteri, uno per volta (Amichevole, Diretto, Coach, Professore, Ironico), in `CARATTERI_WIND`, 07-ia.ts. Ognuno ha una cosa che nota per prima. Ricerca e schede: `progetti/caratteri-wind.md`.
- **Problema da risolvere:** alcuni si contraddicono (Professore impersonale / Diretto col tu; Diretto senza imperativi / Coach a imperativi). Sommarli dà un tono qualunque: già da solo il Diretto in lezione si riconosce 2 volte su 6.
- **Prima proposta di B:** uno **principale** più una **sfumatura**, e la scelta di chi parla in ogni momento (lezione, errore, chat, pausa). Tre profili pronti e uno libero, con una frase d'esempio che cambia subito. Niente percentuali.
- **Scopo (utente, 23/12):** come il professore eccentrico ma bravo che fa amare la materia, perché trasmette quello che lui ci vede. Deve aiutare a reggere tante ore di fila su materie impegnative: far trovare «il bello», qualche battuta, la determinazione di Wind nel trasmettere.
- **Frase di passaggio alle domande (utente, 23/12):** torna qui, tolta in 3.1.b. A volte c'è e a volte no, in modo casuale; quando c'è è quasi sempre diversa; frasi proprie di ogni personalità. Deve suonare come una frase finita, con un motivo, mai sospesa. Proposta di B: mai due volte di fila la stessa, mai in due concetti di seguito; frasi già scritte, 0 token; provate con voce vera.
- **Conseguenza per il progetto:** l'ingrediente non è il carattere ma l'**entusiasmo legato al contenuto**: che cosa c'è di sorprendente o di bello in QUESTO concetto, preso dalle pagine. Vale in ogni carattere.
- **Prove (B, solo riassunti e fonti secondarie, 23/12):** a favore: Patrick 2000 (esperimenti, più motivazione intrinseca; J. Exp. Education 68(3), 217–236, articolo da leggere), Frenzel 2009 (il piacere del docente passa agli studenti attraverso l'entusiasmo; doi 10.1037/a0014695), agente entusiasta 2017 (72 studenti, meglio motivazione e risultati; doi 10.1186/s13673-017-0089-2). Contro: voce sintetica entusiasta 2023 (244 persone, nessun vantaggio nei test; doi 10.1007/s10639-022-11255-6), Carpenter 2013 (la lezione fluida fa credere di aver imparato di più, ma non è vero). Oltre 35 minuti l'effetto del tono colloquiale non è dimostrato (Ginns 2013).
- **Misura:** minuti studiati di seguito e lezioni finite, insieme alle risposte giuste nei giorni dopo. Se sale solo il gradimento, lo si dice.
- **Fermi:** cambia il tono, mai i fatti; se la risposta è sbagliata lo dice nella prima frase; Wind non si finge una persona.
- **Passi:** 8.1 schizzo e frasi d'esempio all'utente (**chiesto da lui il 23/12: «mostrami lo schizzo della personalità quando arriva il suo turno»**; niente codice prima del suo sì) → 8.2 prova alla cieca (mescolato si riconosce? i fatti restano uguali?) → 8.3 codice → 8.4 `ok` → 8.5 blindare.
