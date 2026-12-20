# Didascalie nelle pagine a due colonne (A, 20/12) — scheda prima del codice

## Sintomo (da C, screenshot dell'utente)
- Nella lezione la didascalia di una figura si mescola con la riga della colonna accanto: «Figura 19.18cioè circa 15 volte maggiore…».
- Due segni utili: manca lo spazio tra il numero e la parola dopo, e la parola dopo comincia minuscola. Il testo è stato quindi unito senza separatore.

## Da dove può venire (2 percorsi nel codice)
1. **Dalle posizioni** (PDF disponibile): `PaginaLibro.righe(pg, colonne=true)` (`07-paginalibro.ts:39`) unisce gli elementi della stessa riga (y arrotondata a 3 pt). Apre una colonna nuova solo se il vuoto orizzontale supera **2,5 altezze di riga** (circa 20–25 pt con un corpo di 8–10 pt).
   - Un'intercolonna stretta (8–18 pt, comune nei libri) resta **sotto la soglia**: la riga della didascalia prende anche il pezzo della colonna destra.
   - Da qui passano `FigureLibro.trova` (didascalia della figura ritagliata) e `PaginaLibro.fascia`.
2. **Dal testo** (`'eol'`, anche il testo salvato su Drive quando in Claude il PDF supera 10 MB): `TestoPdf.formatta` concatena gli elementi **nell'ordine del flusso del PDF**.
   - Se l'impaginatore intercala le colonne, la didascalia e la riga accanto finiscono attaccate.
   - Da qui passano `Locale.didascalia(testo)` (lezione senza figura trovata, quiz-foto, Wind nel lettore) e il testo della lezione.
   - **Il formato `'eol'` non si può cambiare:** è un vincolo di `07-testopdf.ts:6`, perché gli hash della versione dipendono dal testo.

## Misura di partenza (0 token)
- Ho generato con reportlab una didascalia a sinistra e il corpo a destra, alla stessa y, con intercolonna di 8, 12, 18 e 30 pt.
- **In nessuno degli 8 casi il difetto si riproduce**: né `righe()` né `'eol'` mescolano le colonne.
  - reportlab scrive il flusso in ordine di disegno: un libro impaginato (InDesign) può intercalare le righe delle colonne.
  - Nel mio caso di prova la didascalia finiva prima dell'intercolonna di soglia.
- **Conclusione:** serve la pagina vera (libro e pagina dello screenshot) per sapere quale dei due percorsi sbaglia. Le fixture sintetiche attuali (`test/pdf_due_colonne.py`) e i `TESTI` puliti non bastano a fissare il caso.

## Proposta (regole sulla struttura della pagina e sulla forma della didascalia, nessuna parola di un libro)
- **R1, posizioni (percorso 1).** In `righe(colonne=true)` la soglia passa da «2,5 altezze di riga» a «**il margine sinistro di una colonna della pagina**».
  - Le colonne si ricavano dai margini sinistri delle righe: un margine diventa colonna se lo usa almeno il 25% delle righe di corpo.
  - Un elemento che comincia su un margine di colonna diverso da quello della riga apre un pezzo nuovo.
  - Senza due margini frequenti (pagina a una colonna) il comportamento resta quello di oggi.
- **R2, testo (percorso 2).** In `Locale.didascalia` l'etichetta «Figura/Figure/Tabella/Table N» seguita **senza spazio** da una lettera minuscola («19.18cioè») è un'unione di colonne.
  - La didascalia si tronca all'etichetta: «Figura 19.18», senza il pezzo estraneo. Meglio un titolo mancante che una frase di un'altra colonna.
  - Vale per IT ed EN: un numero di figura attaccato a una parola minuscola non esiste in nessuna delle due lingue.
- **Non tocco** `'eol'` (vincolo degli hash) e la regola `DIDA`, che riconosce l'inizio della didascalia.

## Prova richiesta (universalità)
- **Banco:** la pagina vera dello screenshot, più almeno una pagina a due colonne di un'altra materia in inglese (OpenStax è su raw.githubusercontent, host permesso; il PDF serve solo se l'artefatto lo legge dal dispositivo).
  - Numeri, mai testo, nel repo.
- **Test rosso→verde:**
  - fixture reportlab con il flusso **intercalato** (righe delle due colonne scritte alternate, intercolonna 10–14 pt), una pagina IT e una EN;
  - asserzioni su `righe()`, `FigureLibro.trova` e `Locale.didascalia`;
  - casi negativi: pagina a una colonna invariata; didascalia lunga su due righe della stessa colonna ancora intera.
- **Peso:** R1 in `pagina-libro.js` (tetto 2 KB, da misurare); R2 in app.js (Locale), circa 60 B.

## Cosa serve per partire
1. **Libro e pagina dello screenshot** (o lo screenshot stesso), da C o dall'utente.
2. **Ok su R1 + R2.** Sottrazione: R1 sostituisce la soglia fissa di 2,5 altezze, non aggiunge un secondo criterio accanto.

**Stima:** circa 2 h di codice e test, 0 token AI.

## Esito (A, 20/12, sera)
- **Pagina vera: non cercata.** Mandato di B: tetto di 20k token. Su Drive `read_file_content` dà solo il testo, senza le posizioni degli elementi; `download_file_content` restituisce il PDF in base64, troppo grande per il tetto. Per questo ho usato la fixture con flusso intercalato.
- **Fixture:** `test/pdf_colonne_intercalate.py` (reportlab), con righe giustificate fino al bordo della colonna e intercolonna di 19 pt (meno delle 2,5 altezze di riga della vecchia soglia, che era 23,75 pt).
  - p. 1, IT fisiologia: didascalia a sinistra e corpo a destra alla stessa y.
  - p. 2, EN economia: specchiata.
  - p. 3: una sola colonna (caso negativo).
- **Rosso prima:** 7 controlli falliti in `test/didascalie_colonne.py`.
  - IT: «…il potenzialecioè circa 15 volte…».
  - EN: la riga della didascalia comincia con il corpo della colonna sinistra, quindi la figura non viene trovata.
  - R2: 3 casi su 6.
  - Suite Node: 1 test su 212.
- **Verde dopo:** tutto verde.
  - Pagina a una colonna invariata.
  - Didascalie su 2 righe intere.
  - Test esistenti verdi: `figure_ritagliate`, `figure_allineate`, `figura_vera`, `quiz_foto`, `lezione_figure`.
- **R1 come fatto:**
  - Inizi di pezzo: il primo elemento di ogni y, oppure un elemento dopo un vuoto più largo di un'altezza di riga.
  - Un margine di colonna è usato da almeno il 20% degli inizi (minimo 4) e dista almeno il 20% della larghezza dalla colonna vicina.
  - Un elemento va nella colonna del margine più a destra che non supera.
  - Eccezione: se continua senza vuoto (meno di 0,8 altezze) il pezzo a sinistra, resta in quel pezzo (parola in corsivo in una riga larga).
  - Senza due margini resta la soglia di 2,5 altezze.
- **Sottrazione:**
  - una sola regola della didascalia, `Locale.didascalia`: tolto l'alias `Lettore.didascalia`;
  - il quiz con la foto non carica più `lettore.js` solo per la didascalia.
- **Limite noto:** una colonna che contiene solo figura e didascalia (meno di 4 inizi) non viene riconosciuta come colonna.
  - Lì resta la soglia di 2,5 altezze.
  - Il caso «Figura N» attaccato a una minuscola lo copre comunque R2; non lo copre se lo spazio c'è.
- **Pesi gzip:**
  - `pagina-libro.js`: 1.937 B su 2.048 (+384 B);
  - `lettore.js`: 4.927 B su 5.120.
