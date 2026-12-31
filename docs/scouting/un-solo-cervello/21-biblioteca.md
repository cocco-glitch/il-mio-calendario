# Biblioteca a mappa: schizzo e tabella «dov'era → dove va» (26/12/2026)

Stato: **solo schizzo**, dati inventati, nessun codice dell'app. L'utente ha detto sì alle due domande in fondo (26/12, tramite il Coordinamento). `prototipo/biblioteca/`: `python3 fai.py` crea la pagina, `node foto.js` le foto, `node prova.js` il giro.

## Direzione, in cinque righe

- **Prodotto:** i PDF da cui si studia, in ordine, con quello che ne nasce (quiz, carte, lezioni, piani).
- **Carattere:** ordinato, calmo, concreto.
- **Mondo:** uno scaffale; stessa carta chiara e stesso verde acqua di Home, Calendario e Studio.
- **Momento:** il libro toccato che si apre in sei rami, senza spostarsi sotto il dito.
- **Segno:** il tronco che scende dal nome della cartella ai suoi libri.

## L'idea

1. **Biblioteca:** cerca, riprendi l'ultima lettura, fino a cinque cartelle (oltre, quattro più «Altre»), e quattro radici: Tutti, Recenti, Preferiti, Cestino.
2. **Cartella:** «Prepara tutti per Claude», le cartelle dentro, poi i libri.
3. **Libro toccato:** si apre sotto la sua riga. «Leggi» è il primo tasto; Argomenti, Crea, Mappa, Usato da, File, Gestisci sono i rami.

**Lista o rami.** Fino a otto libri restano i riquadri della mappa. Oltre, e sempre mentre si sceglie, i libri diventano righe a tutta larghezza (cartella, risultati della ricerca, «Tutti»). Il ramo resta fra la cartella e la lista.

**Libro aperto in vista.** All'apertura si vedono sempre titolo e «Leggi»: la pagina scorre solo se «Leggi» sta sotto la barra, e senza animazione con «Riduci movimento».

«✓ Pronto» sta solo sui libri pronti per Claude. Gli altri non hanno scritte: quanti mancano lo dice «Prepara tutti (N)», e il singolo libro lo dice aprendosi.

## Dov'era → dove va

Righe di `src/su-richiesta/07-bibliotecapagina.ts`, se non c'è un altro nome.

| Oggi | Dove | Nel layout nuovo | Esito |
|---|---|---|---|
| Cerca | `:317` | uguale, in cima; trova anche gli argomenti e li apre alla pagina. La lente della testata qui non c'è: «Cerca in tutta l'app» è l'ultima riga dei risultati, anche a vuoto, e porta con sé le parole scritte | 🟡 cresce |
| «＋ Aggiungi»: dispositivo o Drive, con la materia | `:68`, `07-bibliotecaui.ts:142` | «＋» in alto, stesso foglio | 🟡 si sposta |
| Riepilogo dopo l'aggiunta, «Preparali per Claude» | `:68`, `07-bibliotecaviste.ts:73` | uguale | ✅ resta |
| Menu «Vista» sul titolo | `:28` | quattro radici in fondo alla prima schermata | 🟡 cambia |
| Cartelle a riquadri | `07-cartelleviste.ts:44` | rami, anche una dentro l'altra | 🟡 cambia |
| Percorso in alto | `07-cartelleviste.ts:22` | freccia indietro e nome della cartella madre | 🟡 cambia |
| «＋ Cartella», rinomina, sposta, elimina | `07-cartelleviste.ts:42` | «⋯» accanto al nome; riga «Nuova cartella» sotto le cartelle | 🟡 si sposta |
| Trascinare un libro in una cartella | `07-cartelleviste.ts` | uguale; «Sposta in…» resta l'altra strada | ✅ resta |
| Libri nella cima, senza cartella | `:36` | blocco «Senza cartella» | 🟡 un tocco in più |
| «Tutti i libri» e «Dove sono i file» | `:124`, `07-cartelleviste.ts:35` | «Tutti», con tre tasti: Tutti, Dispositivo, Drive | 🟡 cambia |
| «Prepara tutti per Claude (N)»: avanzamento, ferma, riprendi, errori | `:78`, `07-preparatutti.ts:138` | una riga di circa 62 px sotto il nome della cartella, toccabile tutta; si allarga solo mentre prepara. La spiegazione sta nei suggerimenti | 🟡 più bassa |
| Seleziona, seleziona tutti, sposta, prepara, cestino | `:83`, `:120` | uguale; le tre azioni prendono il posto della barra in basso | 🟡 si sposta |
| Tenere premuto un libro | `:85` | uguale | ✅ resta |
| Scheda del libro a quattro linguette | `:301` | il libro si apre sul posto in sei rami | 🗑 tolta (sì dell'utente) |
| Leggi | `:206` | primo tasto, con la pagina dov'eri | 🟡 un tocco in meno |
| Pronto per Claude, «Prepara per Claude» | `:172` | «✓ Pronto» sul blocco; stato e tasto nel libro aperto | 🟡 si vede prima |
| Disponibilità («Su questo dispositivo + Drive») | `:195` | stessa scritta, sotto lo stato | ✅ resta |
| Indice: cerca, apri, quiz, correggi, estrai, ripara | `:225`–`:265` | ramo «Argomenti»: elenco con «Quiz», il resto nel «⋯» | 🟡 cambia nome |
| Avvisi: indice vecchio, pagine sospese | `:165`, `:185` | in cima al libro aperto, solo se ci sono | ✅ resta |
| Studio del libro: prepara la giornata, crea un piano | `:137` | «Usato da» e «Crea» | 🟡 si divide |
| Argomenti del piano per un libro non usato | `07-legami.ts:90` | «Usato da» | 🟡 si sposta |
| Mappa del libro e sue tre varianti | `:137` | ramo «Mappa» | ✅ resta |
| File e parti: leggi una parte, togli una parte | `:206` | ramo «File» | ✅ resta |
| Versione e dettagli tecnici | `:197` | «Gestisci» › «Versioni e dettagli» | 🟡 un tocco in più |
| Usato da: passi, elementi, lezioni | `:200`, `07-bibliotecaui.ts:234`, `:243` | ramo «Usato da» | ✅ resta |
| Preferito | `:96` | «Gestisci»; stella al posto dell'icona | 🟡 un tocco in più |
| Cestino: ripristina, elimina per sempre | `07-bibliotecaviste.ts:46` | radice «Cestino», stesse conferme | 🟡 cambia |
| Lezioni di un libro | `07-bibliotecaviste.ts:22` | «Usato da» › «Lezioni di questo libro» | ✅ resta |
| Messaggi con «Annulla» e «Interrompi» | `:317` | uguali | ✅ resta |

Niente si perde. Nessun dato cambia forma, tranne il punto qui sotto.

## Cosa toglie (regola della sottrazione)

- La scheda del libro a quattro linguette, che era una seconda schermata.
- Il menu nascosto nel titolo e il percorso a briciole.
- I riquadri della Panoramica (fino a nove), raccolti in sei rami.

## Da sapere prima di scrivere codice

- **«Riprendi»** (fatto: `imc-lettore-libro`, scritto solo a layout nuovo acceso)**.** L'app ricorda la pagina di ogni PDF (`07-lettore.ts:13`), solo su quel dispositivo, ma non quale libro è stato aperto per ultimo. Serve una riga in più nella stessa memoria locale. Senza, il blocco non compare: non si indovina.
- **«✓ Pronto» arriva da Drive** (`FontiStudioDrive.leggibili`, `07-fontistudiodrive.ts:184`), con una ricerca sola. Senza rete o senza accesso non si mostra né «Pronto» né «Prepara tutti».
- La pagina di oggi pesa 9,3 KB compressa (`biblioteca-pagina.js`), più viste 2,9 e cartelle 2,8: riusare le sue funzioni, non copiarle. Tetto del pezzo nuovo da misurare e concordare.
- Prove da scrivere: ogni riga della tabella raggiunta toccando; stessi record di oggi per ogni azione; cartella con 300 libri, tempi prima e dopo; titolo lunghissimo; cartelle a quattro livelli; coda interrotta e ripresa; 360 px col testo grande; interruttore spento identico.

## Risposte dell'utente

- La scheda del libro sparisce e il libro si apre sul posto: **sì**.
- Oltre otto libri si usa la lista invece dei riquadri: **sì**.

## Come si è costruita (26/12)

- **Un pezzo nuovo che disegna soltanto**, `biblioteca-rami.js`. Stato, ricerca, selezione, cestino, preparazione, indice e «Annulla» restano in `07-bibliotecapagina.ts` (`S`, `filtra`, `cestinaLibri`, `prepara`, `aggiungi`, `indice`, `fileParti`), che passa le sue funzioni al pezzo nuovo quando l'interruttore è acceso. Nessuna azione riscritta.
- **Peso:** 7.343 B il pezzo nuovo (stima 6-7 KB, tetto 7,25), più 154 B in `biblioteca-pagina.js` (stima 0,4 KB). `app.js` non cambia.
- **Tempi con 300 libri, processore 4 volte più lento, oggi → nuovo:** aprire la cartella 120 → 125 ms, «Tutti» 122 → 117, una lettera nella ricerca 119 → 111, il tocco che apre un libro 46 → 63 (era 145 rifacendo tutta la lista).
- **Prova:** `test/biblioteca_rami.py`.
- **Note del Coordinamento sullo schizzo:** su iPad la riga del libro aperto va evidenziata e il pannello a destra resta in vista scorrendo; un titolo lungo va su due righe intere prima di tagliarsi.
- **Ordine:** 1) tempi di oggi con 300 libri; 2) prima schermata e cartelle; 3) lista, riquadri e libro aperto; 4) argomenti, file, usato da, cestino; 5) selezione e coda; 6) una prova per ogni riga della tabella, stessi record di oggi, interruttore spento identico.
