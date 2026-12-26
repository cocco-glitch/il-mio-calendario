# Sistema figure: elenco per la revisione completa

Regola «dall'errore al sistema» (23/12/2026). Revisione in corso; «mai provata» non chiude una voce.
«Test di oggi» è il controllo che la prova adesso, non un esito: gli esiti li dà la revisione. Le voci simulate non provano la voce vera.
Le righe con `figura_voce` e il controllo J di `figure_testo` valgono per codice non ancora online.

| # | Voce | Test di oggi |
|---|---|---|
| | **1. Trovare la figura sulla pagina** | |
| 1.1 | Didascalia sotto o a lato, due colonne, più figure per pagina, IT e EN | `figure_ritagliate` A |
| 1.2 | Didascalia con la colonna accanto attaccata | `didascalie_colonne` |
| 1.3 | Rimandi e titoli non presi per didascalie, crediti tolti | `lezione_figure` |
| 1.4 | Didascalia sopra la figura (tipica delle tabelle). **Errore confermato, è online dal 17/12**: con due o tre tabelle in colonna, se la didascalia dopo sta vicina alla tabella prima quanto la sua, le figure erano SCAMBIATE (la 3.1 mostrava la 3.2) o la prima mancava. Corretto: si sceglie l'insieme di coppie più vicino, non la coppia più vicina. Limite: una tabella di solo testo, senza filetti, non si riconosce; se nella pagina c'è un'altra figura, di quella tabella non compare nemmeno la didascalia | `figure_impaginazione` A |
| 1.7 | Prova su PDF veri. Articoli scientifici ad accesso libero: 186 + 177 usati per scegliere la regola, poi **217 mai visti, provati una volta sola** (893 pagine con didascalie): cambiano 40 pagine rispetto a online, guardate una per una: 35 migliori, 2 pari, 3 peggiori (`PMC3390558` p. 8 e `PMC10116885` p. 7: voce 1.9; `PMC3522294` p. 4: entra un po' di testo accanto). Manuali: 110 documenti, 1.158 pagine, 82 cambiate: guardate le 10 più dubbie, nessuna peggiore; le altre 72 no. Pagina più lenta degli articoli da 11,5 s a 0,16 s; massimo 1,3 s; errori di stack 9 → 0. Regola: in una pagina le didascalie dello stesso tipo stanno dalla stessa parte (di solito sotto le figure, sopra le tabelle); una non ne scavalca un'altra; se il disegno più vicino è già di un'altra, nessuna figura | `figure_impaginazione` A, B, E, F, Z |
| 1.10 | Due figure vicine, ognuna con la sua didascalia, in un ritaglio solo. **Errore confermato**, online. Corretto: si separano; i pannelli in colonna di una figura sola restano insieme. Campione cieco di 45, soglia 90% fissata prima: 43 giusti (giudizio di E, 24/12/2026), prima delle due guardie aggiunte dopo (pannelli in colonna; gruppo che si ridurrebbe in briciole). Le guardie cambiano 6 riquadri: D alla cieca 3 meglio e 3 peggio, **miglioramento non dimostrato**; rispetto a online, 2 meglio e 4 senza errori nuovi. La seconda guardia si rimisura dopo l'11/01 con un campione nuovo. **Limite**: se dentro il gruppo c'è una didascalia sola non si separa | `figure_impaginazione` I |
| 1.11 | Didascalia senza ritaglio in una pagina con un'altra figura: spariva. **Errore confermato**, online: 270 casi su 4.034 pagine. Corretto: si apre la pagina intera | `figure_impaginazione` E, G |
| 1.12 | Rimando a capo riga («Figura 2.2 mostra…») preso per didascalia. **Errore confermato**, online: 17 righe su 116 con numero a punti, tutte frasi. Corretto. D alla cieca d'accordo su 34 righe su 34 (17 tolte, 17 tenute): righe già note a chi ha scritto la regola, non una misura su righe nuove. **Limiti**: una cella di tabella «Figure 11a» passa ancora per didascalia (PMC9099504 p. 14); «Tabella 4.2 I valori…», con la maiuscola, non si distingue | `figure_impaginazione` L |
| 1.13 | Numeri romani (22 su circa 7.700 didascalie, 10 PDF su 1.224, tutte tabelle) e didascalie senza numero (3): non riconosciuti. **Limite**, nessuna regola | nessuno |
| 1.14 | Tabella con filetti alta una pagina, e «(continua)»: ritaglio intero. La pagina di mezzo, senza didascalia, non si mostra: **limite**. 40 figure in un concetto: tutte ritagliate in circa 0,3 s sul computer di prova; memoria su iPad non misurata | provate a mano (E, 25/12) |
| 1.15 | Stessa didascalia due volte nella pagina (11 pagine su 4.034): il nome nel testo non si lega, le due figure vanno in «Altre figure». **Limite** | nessuno |
| 1.16 | Tabella con la testa rigata e le righe di solo testo: il ritaglio si fermava alla testa o a un filetto in mezzo. **Errore confermato**, online (trovato da D: `PMC8406600` p. 4). Corretto: se sotto il ritaglio continuano righe con almeno tre celle, si arriva al filetto dopo, senza passare un'altra didascalia. Soglia scritta prima dei numeri. Sui 1.224 PDF già usati cambiano 27 riquadri, nessuno peggiora, 3 restano incompleti. Su 271 articoli mai usati (1.168 figure), alla cieca (E, 25/12): 9 cambiati, 8 meglio, 1 pari, 0 peggio. **Limiti**: solo articoli scientifici, nessun libro di testo; saltata se la stessa didascalia è due volte nella pagina | `figure_impaginazione` M |
| 1.17 | Testa della tabella tagliata in alto quando la didascalia finisce sotto il primo filetto (`PMC5887742` p. 6: il fondo ora è intero, la testa no). Una cura c'è: 5 riquadri migliori su 1.224 PDF, ma 2 soli casi sui 271 nuovi, sotto il minimo di 3 fissato prima: **non dimostrata, non inserita** | nessuno |
| 1.18 | Due didascalie affiancate lette come una riga larga: una figura resta senza ritaglio (`SIstyle-2.3a` p. 13, `PMC10116885` p. 7). Una cura c'è, ma sui 271 nuovi cambia una sola pagina, in pari: **non dimostrata, non inserita** | nessuno |
| 1.8 | Figura fatta di pezzi affiancati con una sola didascalia. **Era un difetto online** (si vedeva un pezzo solo), corretto: i disegni liberi sulla stessa fila si uniscono. **Limiti**: le file sopra la prima restano fuori se staccate; un pezzo tutto a lato di una didascalia corta resta fuori (`symbols-a4` p. 81, come online); figura e tabella che si toccano sono un disegno solo; stesso tipo di didascalia sopra e sotto nella stessa pagina | `figure_impaginazione` H |
| 1.9 | Due didascalie affiancate lette come una riga sola. **Corretto** (25/12): una didascalia che comincia a pochi punti dalla precedente apre un pezzo nuovo. Su 4.034 pagine le 5 vere sono a posto | `figure_impaginazione` I |
| 1.5 | Pagina scansionata (una sola immagine), con e senza testo OCR: nessun ritaglio inventato; con l'OCR si mostra la fascia della pagina | `figure_impaginazione` B |
| 1.6 | Pagina ruotata nel PDF o rifilata (CropBox). **Errore confermato, è online**: le didascalie si leggevano con le coordinate del file e i disegni con quelle dello schermo; ruotata = figura mancante, rifilata = figura tagliata. Corretto (`PaginaLibro.righe`; vale anche per l'evidenziatore del quiz). Figura su due pagine: ogni pagina mostra la sua parte | `figure_impaginazione` C, D |
| | **2. Lezione solo a lettere** (N49, 24/12/2026: niente miniature, la figura si apre dal suo nome) | |
| 2.1 | Citata: dal nome nel suo paragrafo; non citata: nella riga «Altre figure» in fondo al testo, nell'ordine del libro, con la pagina se due PDF hanno lo stesso numero | `figure_ritagliate` B, E; `figure_testo` J, K; `lezione_lettere` L5 |
| 2.2 | Tocco sul nome: riquadro sotto le parole; secondo tocco, tocco fuori, Esc e scorrimento lo chiudono; tocco sulla figura = a tutto schermo; il fuoco torna al nome. 360, 414, 820 e 1180 px, IT ed EN | `lezione_lettere` L1 |
| 2.3 | Figura e tabella con lo stesso numero | `lezione_figure`, `figure_testo` I |
| 2.4 | Ritaglio nitido, 360 px, nome per lo screen reader | `lezione_figure`, `figure_ritagliate` B |
| 2.5 | Avanti mentre le figure stanno arrivando: niente resta del concetto prima. Indietro non provato | `figura_voce` G16 |
| 2.6 | Cambio di livello o rispiegazione con figure a schermo | `figure_stati` L |
| 2.7 | Figura nominata solo nella rispiegazione | `figure_stati` L; prima il nome restava testo |
| 2.8 | Lezione chiusa e riaperta | `figure_stati` L |
| 2.9 | Tocco mentre Wind legge: comparsa in un colpo, senza animazione; la lettura non si ferma e la pagina resta dov'è; la figura resta finché la chiude lo studente o Wind ne nomina un'altra. Voce vera su iPad e iPhone: la giudica l'utente sulla pagina di prova | `lezione_lettere` L2 (voci simulate) |
| 2.10 | Figura larga e bassa (meno di 100 px di suo): era presa per «senza posto», quindi mai aperta da Wind e a tutto schermo dal nome. **Errore confermato** (E, 24/12), mai online. Corretto | `figure_stati` V |
| 2.11 | Figura aperta e chiusa da Wind, poi riaperta: trasparente. **Errore confermato** (E, 24/12), mai online. Corretto | `lezione_lettere` L3 |
| 2.12 | Paragrafo più alto dello schermo: il riquadro nasceva fuori dalla vista. **Errore confermato** (E, 24/12), mai online. Corretto: sotto la riga del nome | `lezione_lettere` L5 |
| | **3. Nome toccabile nel testo** | |
| 3.1 | Forme: 2.1, 3a, 3(b), A.4, elenchi, plurali, IT e EN | `figure_testo` I |
| 3.2 | Figura che non c'è, o con la didascalia altrove nel libro: resta testo | `figure_testo` A, I |
| 3.3 | Area di tocco, contrasto nei due temi, sotto il giallo della voce | `figure_testo` G, H |
| 3.4 | Seconda passata, parole del paragrafo intatte | `figure_testo` A, F |
| 3.5 | Libro con due capitoli che ripetono «Figura 1»: stesso codice della 6.3 | `figure_testo` K |
| | **4. Ingrandimento** | |
| 4.1 | +/−, due dita, stessa posizione alla chiusura | `figure_ritagliate` C |
| 4.2 | Esc, Indietro, tocco fuori; trascinare non chiude | `chiudi_uguale`, `figure_ritagliate` C |
| 4.3 | Volo dalle parole e ritorno, «riduci movimento» | `figure_testo` B, C, D |
| 4.4 | Schermo ruotato | `figure_allineate` A bis, solo dal quiz |
| 4.5 | «Apri nel libro» | `figure_ritagliate` C, `figure_allineate` B |
| 4.6 | Tasto audio di Claude non coperto | `tasto_audio_host` |
| 4.7 | Doppio tocco; rotella con Ctrl; Tab fra i pulsanti | `figure_stati` V |
| 4.8 | Limiti dello zoom (1 e 6) e spostamento fino al bordo | `figure_stati` V |
| 4.9 | Immagine che non si carica | `figure_stati` I (simulata: canvas senza memoria); prima l'immagine rotta restava anche riaprendo la lezione |
| | **5. Apertura con la voce** | |
| 5.1 | Si muove solo nel silenzio, voce di Claude e del sistema | `figura_voce` G1–G4, G10 |
| 5.2 | Pausa, paragrafo dopo, tocco, scorrimento, tastiera | `figura_voce` G5, G7 |
| 5.3 | Già visibile: si apre lo stesso, sfondo scurito e frase in luce (24/12, video dell'utente: col solo bordo sembrava che non si aprisse). Se il disegno, schiacciato, avrebbe meno di 100 px la pagina torna com'era e si accende il nome; «riduci movimento» | `figura_voce` G6, G8 |
| 5.4 | Computer; browser senza evidenziatore; voce spenta | `figura_voce` G9, G11, G12 |
| 5.5 | Figure in ritardo | `figura_voce` G13 |
| 5.6 | iPad: aprirla a mano non interrompe la voce | `lezione_ferma` F5 |
| 5.7 | Voce vera sul dispositivo: parole tagliate | mai provata |
| 5.8 | Schermo ruotato con la figura aperta. **Errore confermato** (D), mai online: il riquadro teneva le misure vecchie. Corretto sul ramo: si toglie e alla frase dopo riprende le misure. Velocità cambiata con la figura aperta | `figura_voce` G17, `figure_voce_cambia` C |
| 5.12 | Telefono in orizzontale, con la mascotte spenta. **Errore confermato** (D), mai online: riquadro con l'immagine alta 0 px. Corretto sul ramo: sotto 100 px di immagine si accende solo il nome | `figura_voce` G17 |
| 5.13 | «Figura 3b» quando c'è solo la 3: tocco e voce aprono la stessa | `figura_voce` G18 |
| 5.14 | Figura nell'ultimo paragrafo, senza altre righe dopo: rientra | `figura_voce` G19 |
| 5.9 | Avanti con la figura aperta: niente resta. Lezione chiusa con la figura aperta o mentre cresce, e riaperta | `figura_voce` G16, `figure_voce_cambia` B |
| 5.10 | Voce di Claude che arriva mentre legge quella del sistema | `figure_voce_cambia` A |
| 5.11 | Pausa premuta nei 900 ms di silenzio, con le due voci simulate: la voce non riparte e niente si muove; alla ripresa la figura si riapre | `figura_voce` G15 |
| 5.15 | Due paragrafi di fila sulla stessa figura: nel secondo il bordo acceso si spegneva 240 ms dopo. **Errore confermato** (E, casi a caso), mai online. Corretto: a fine animazione si toglie solo il proprio segno | `figure_casuali`, semi 130, 182, 217 |
| 5.16 | Numeri simili (2.1, 12.1, 2.11, 1, 11), stesso numero per figura e tabella, elenchi, intervalli, nomi che non esistono, IT e EN, con pause, salti e scorrimenti: le 5 proprietà di D su lezioni inventate | `figure_casuali`: 8 semi fissi; giri larghi con `SEME` e `CASI` |
| 5.17 | Intervallo «Figure 7.1–7.3» o figura di un altro concetto: resta testo, non si apre. **Limite** | `figure_casuali` |
| 5.18 | Salto («Indietro», concetto dopo) mentre la figura rientra: il movimento continuava fino a 240 ms sulla voce già ripartita, e su iPhone e iPad può interromperla. **Errore confermato** (E, 17×18), mai online. Corretto: salto e chiusura finiscono subito il rientro | `figure_pause`, «rientra» |
| 5.19 | 11 gesti (pausa, doppio tocco, paragrafo prima e dopo, velocità, «Per frase», voce spenta e riaccesa, lettura fermata da fuori, tocco sulla figura, concetto dopo, chiusura) × 6 momenti del silenzio × 2 voci: 132 su 132. **Verificata** nel simulato; chiamata e schermo bloccato veri solo su iPad | `figure_pause`, `TUTTE=1` |
| 5.20 | Figura in ritardo che arriva con una domanda a Wind aperta (la domanda mette in pausa la voce, e la pausa la faceva entrare): su iPad in verticale la risposta usciva dallo schermo (258 → −102 px), e chiusa la risposta il paragrafo era 206–367 px più in basso. **Errore confermato** (prova chiesta da D), c'è anche nella testa 6. Corretto: le figure aspettano che la domanda sia chiusa | `figure_domanda` |
| 5.21 | Dito trascinato sopra la figura aperta: non succedeva niente, e la figura copre quasi tutto lo schermo. Il test provava solo lo scorrimento sul testo. **Errore confermato** (E, percorrendo la prova per l'iPad), mai online. Corretto: oltre 24 px, o con la rotella, si toglie come scorrendo il testo; sotto è un tremolio e resta. Due dita ingrandiscono e non la tolgono (rilievo di D) | `figure_voce_cambia` T |
| 5.22 | Figure arrivate a lettura iniziata (PDF lento, oltre i 2 s che la voce aspetta): per tutto il concetto la figura non si apriva più. **Errore confermato** (E, 24/12), mai online. Corretto: entrano nel silenzio prima del prossimo paragrafo che nomina una figura e la voce riparte da lì; se se ne sta già parlando, a fine lettura o in pausa come prima. Se il paragrafo comincia col nome della figura, si apre prima che la voce di Claude cominci, non sul primo suono | `figura_voce_tardi` R1–R4 |
| 5.23 | Il testo saltava alla posizione nuova quando si apriva la figura (visto dall'utente). Ora scivola in 300 ms, poi nasce il riquadro; un tocco lo finisce; «riduci movimento» = subito. **Da giudicare** dall'utente sulla pagina di prova | `figura_scivola`; `figura_voce_tocchi` T1 (mai sopra le parole, in tutto il movimento) |
| 5.24 | iPad in orizzontale, figura nominata in fondo alla colonna: la colonna non scorre oltre, sotto la frase non c'è posto e la figura non si apriva quando Wind la nomina (col tocco: a tutto schermo). **Errore confermato** (E, 24/12), c'era già. Corretto (ok di B): se sotto l'immagine sarebbe schiacciata sotto i 200 px e sopra c'è più posto, il riquadro si apre sopra la frase, senza coprire frase né barra. Se non c'è posto neanche sopra, si accende il nome. **Da giudicare** dall'utente | `figura_scivola` S8; `lezione_lettere` L4 |
| 5.25 | A 390×780 la prima riga del paragrafo restava tagliata a metà sotto la barra di Wind. **Errore confermato** (B sulla pagina di prova, 24/12), mai online. Corretto: se sotto restano 300 px si vede il paragrafo intero, se no dalla frase che nomina la figura; nessuna riga tagliata | `figura_scivola` S6, 7 misure |
| 5.26 | Paragrafo intero visibile, ma in luce solo la frase della figura: la riga che Wind stava leggendo restava in ombra. **Errore confermato** (B, 24/12), mai online. Corretto: in luce tutto il paragrafo che si vede, fino al riquadro | `figura_scivola` S7, 7 misure |
| 5.27 | Ultima riga di un paragrafo, corta, subito sopra il disegno: entra nel ritaglio. **Limite misurato** (25/12): 125 riquadri su 3.983, una riga di troppo sopra la figura. Provato a escludere le righe corte che finiscono col punto: ne restano 30, ma 4 figure si perdono e altre 135 cambiano: non inserito. Seconda cura (E, 25/12), che toglie solo le righe che continuano un paragrafo: 148 riquadri cambiati, nessuna figura persa; sui 271 articoli nuovi, alla cieca, 39 meglio, 2 pari, 1 peggio su 42. La soglia chiedeva 0 peggio: **non inserita**. Si riprova solo su articoli nuovi, con un altro giudice | nessuno |
| | **6. Senza PDF, più fonti, altri dispositivi** | |
| 6.1 | Senza PDF: il nome apre il libro alla pagina, nessuna richiesta a Drive | `lezione_figure`, `figure_testo` E |
| 6.2 | Libro con più PDF: pagina giusta | `quiz_foto`, solo per la foto del quiz |
| 6.3 | Due fonti con la stessa «Figura 2.1». **Errore confermato**, già online: il nome apriva sempre la prima, anche se il paragrafo citava la pagina dell'altra. Corretto sul ramo: vale la pagina citata; se non ne indica una sola il nome resta testo e le figure vanno in «Altre figure» con la pagina. Pagine simulate, non due PDF veri | `figure_testo` K |
| 6.10 | La voce apriva la figura cercando la fine del numero: «Tabella 2.1» apriva la Figura 2.1, «Figure 12.1» la 2.1. **Errore confermato**, mai online. Corretto sul ramo | `figura_voce` G14 |
| 6.11 | Nell'app in Claude, PDF a blocchi: se Drive non risponde o **rifiuta** un blocco la lezione restava su «Wind scrive…». **Errore confermato** su 40753cfb, già online. Corretto sul ramo: il rifiuto arriva a chi aspetta; senza risposta si scrive senza figure dopo 15 s (criterio già scritto, non una misura: del connettore vero non ce ne sono); figure in ritardo con «Mostra», senza spostare il testo. Connettore simulato | `lezione_figure_lente` |
| 6.13 | PDF a blocchi, testo del libro non salvato e Drive che non risponde: restava «Leggo le pagine…» senza fine. **Errore confermato** (D), già online. Corretto sul ramo: tempo massimo nel punto unico delle letture da Drive, causa detta giusta, «Prova di nuovo» richiede davvero e su rete lenta riusa la risposta in arrivo | `lezione_figure_lente` G |
| 6.14 | Figure arrivate oltre i 2 s con la voce accesa: sparivano senza avviso. **Errore confermato** (D), mai online. Corretto: entrano alla prima pausa, a fine lettura, spegnendo la voce o con «Avanti»; mai mentre la voce parla, nemmeno nel salto fra due paragrafi | `lezione_figure_voce` H, I |
| 6.15 | Wind nel lettore dentro Claude: con la figura della pagina che non arriva la domanda non partiva mai. **Errore confermato** (letto da D, provato da E), già online. Corretto: 15 s, poi parte senza figura | `lezione_figure_voce` L |
| 6.16 | Rete lenta: ogni «Prova di nuovo» aggiungeva uno scarico e li rallentava tutti (190 s → 395 s, 5 scarichi). **Errore confermato** (D), mai online. La prima correzione dimenticava gli scarichi vecchi: sopra i 195 s il PDF non si apriva mai (D). Ora uno sano può sempre finire: 190 s → 245 s, 280 s → 425 s, 600 s → 1.238 s, blocco perso → 165 s (Drive simulato). Limite: se la piattaforma chiude davvero a 130 s, come dice il contratto, un blocco più lento non arriva in nessuna versione; servono blocchi più piccoli | `scarichi_lenti` (288 casi), `lezione_rete_lenta` R, V |
| 6.17 | Figura in arrivo mentre si spegne la voce: usciva dallo schermo il paragrafo ascoltato (583 → 949 px). **Errore confermato** (D), mai online. Corretto: resta fermo quello ascoltato | `lezione_figure_voce` S |
| 6.18 | Avviso «Sono arrivate le figure» rimasto a figure già entrate. **Errore confermato** (D), mai online. Corretto; con N49 l'avviso non esiste più: il nome diventa toccabile da solo | `lezione_figure_voce` T |
| 6.19 | Lezione già scritta e Drive lento o muto: 60 s di attesa e poi errore, con il testo già sul dispositivo. **Errore confermato** (E), già online. Corretto: si apre entro 2 s circa, le citazioni si controllano quando arrivano le pagine; senza pagine Claude non scrive niente di nuovo | `lezione_senza_pagine` |
| 6.12 | Il «?» di Statistiche non spiega ciò che sta sotto il bordo dello schermo: riquadro 1,9 px oltre la barra in basso (`prog_pilota`, rosso solo in un container; in CI verde). Non è delle figure: lo assegna B | `prog_pilota` |
| 6.4 | PDF sostituito ad app aperta. **Errore confermato** su e7735b2d: riaperta la lezione restava la figura vecchia. Corretto sul ramo | `figure_memoria` A |
| 6.5 | PDF arrivato dopo l'apertura della lezione. **Errore confermato** su e7735b2d: la figura non compariva neanche riaprendo la lezione, e nel quiz mancava la foto. Corretto sul ramo | `figure_memoria` B, C, D |
| 6.8 | Senza rete, con il PDF già sul dispositivo | `figure_stati` L |
| 6.6 | Più di 24 ritagli in memoria | `figure_stati` M: 30 figure |
| 6.7 | Lezione nell'app installata (PWA): i test delle figure nella lezione girano sull'artefatto | `figure_voce_cambia` D: con e senza PDF |
| 6.9 | Foto del quiz già mostrata, poi PDF sostituito: la foto di quella domanda restava la vecchia fino al riavvio. **Errore confermato** (E) anche su main 91bee8f2, già online. Corretto: si tiene per domanda, PDF e numeri di pagina | `figure_memoria` F |
| 6.20 | PDF assente, su Drive senza rete, arrivato, sostituito, tolto, tornato × figura della lezione, visore a mano, foto del quiz, immagine per Claude, immagine per Wind: sempre la stessa figura e del PDF giusto (21×26), IT ed EN. **Verificata** | `figure_pdf_cambia` |
| | **7. Chi altro usa le figure** | |
| 7.1 | Immagini mandate a Claude: ritagli, non pagine | `figure_ritagliate` D |
| 7.2 | Più di 4 figure in un concetto: dalla quinta solo la didascalia | `figure_stati` C |
| 7.3 | Foto nel quiz: figura, striscia, nessuna foto, Esame | `quiz_foto`, `figure_allineate` B |
| 7.4 | Immagini del quiz nel visore unico | `figure_allineate` A |
| 7.5 | Wind nel lettore | `figure_allineate` C, `lezione_figure` |
