# Figura che si apre da sé mentre Wind ne parla — schizzo (23/12/2026)

**Codice definitivo pronto (23/12, sera), in attesa del ramo di A e della prova sull'iPad.** Si applica con `git am`: ramo di A `de44e891` + `842111ec` + `165d1d34`, poi `parentesi.patch`, poi `schizzo.patch`.
Foto: `schizzo-360.jpg`, `schizzo-ipad.jpg` (libro, testo e figura inventati; voce finta).

- **Come funziona.** Il paragrafo che nomina una figura va alla voce diviso in due righe con 900 ms di silenzio. Nel silenzio il rettangolo delle parole «Figura X» cresce (300 ms) fino al riquadro sotto la frase; a fine paragrafo, nel silenzio dopo, rientra (240 ms).
- **Quando si chiude.** A fine paragrafo o quando il testo nomina un'altra figura.
- **Regole provate per la fine**, su 13 paragrafi veri di OpenStax (fisica, psicologia, biologia, anatomia; solo inglese; fine della descrizione segnata da una sola persona, l'autore dello schizzo): 
  | Regola | Giusta | Chiude presto | Chiude tardi |
  |---|---|---|---|
  | solo la frase che la nomina | 3 | 10 | 0 |
  | due frasi | 5 | 5 | 3 |
  | parole in comune | 4 | 3 | 6 |
  | **fine paragrafo (scelta)** | 2 | 0 | 11 |

  Scelta perché non toglie mai la figura mentre se ne parla. Costo: resta aperta più del necessario; nelle 48 spiegazioni della prova un paragrafo ha 3 frasi in mediana e 6 al massimo.
- **Casi provati in Chromium**: pausa e ripresa, paragrafo prima e dopo, tocco (visore grande, resta aperto), cambio di livello, chiusura della lezione, «riduci movimento».
- **Prova su iPad vero**: `prova-ipad.html` (va pubblicata come artefatto con la capacità `tts`, con l'ok dell'utente).

## Variante (osservazioni del Coordinamento, 23/12)
`variante-bordo.jpg`; `schizzo.patch` la contiene già.
- **Il posto resta.** Mentre la figura è aperta, la miniatura resta al suo posto, sbiadita: il testo sotto non si muove e non c'è un vuoto.
- **Già tutta visibile** (figura e didascalia): si accende solo il bordo, senza crescita né scorrimento. Se è tagliata o fuori dallo schermo, cresce.

## Segnale della voce e stima
- **Voce di Claude.** La figura si muove nel silenzio tra due righe: la posizione (`onPosition`) tace da 180 ms. Non all'inizio della riga: `onLine` arriva con il primo suono, e il movimento cadrebbe sulla prima sillaba. La stima di 62 ms a carattere fa solo da guardia: prima del 60% della riga un silenzio non conta.
- **Segnale mancante.** La figura si apre a inizio riga, senza animazione.
- **Voce del sistema.** Non ha posizione: si legge una riga alla volta, quindi il cambio di riga è un segnale certo. Fatto: dopo la fine di una frase l'app muove la figura e aspetta 900 ms prima di parlare. Misurato sull'iPhone dell'utente con la pagina di prova: silenzi 910–915 ms (B). La stima serve solo all'evidenziatore.
- **Stima con le pause.** Forma: `ms = a·caratteri + b·virgole + c·punti` (due punti e punto e virgola contano come punti). Non ci sono dati veri per a, b e c. `prova-ipad.html` li raccoglie su 7 frasi inventate e li mostra a schermo; non invia nulla. Sette frasi danno un ordine di grandezza, non una taratura.

## Parentesi a voce
`parentesi.patch`: le parentesi di prosa diventano una pausa, «newton (N)» si dice una volta sola. Regola su segni, unità e greche già presenti nel modulo, IT e EN. 309 casi su 309. Sulle 48 spiegazioni della prova le parentesi dette passano da 163 a 4, tutte in formule. Base: ramo di A.

## Che cosa c'è in più rispetto allo schizzo

- **Miniature in ritardo.** Il testo arriva prima delle figure del PDF: senza attesa la figura non si apriva mai se la voce era già accesa. Ora la lettura le aspetta, al massimo 2 s, solo se il testo nomina una figura.
- **Computer.** L'evidenziatore parola per parola e la barra partono dal pezzo che si sente, non dall'inizio del paragrafo.
- **Browser senza evidenziatore.** La figura si apre lo stesso; prima la pagina dava errore.
- **Voce spenta, fine della lezione.** La figura si toglie.
- **Costanti.** `PAUSA` 900, `SU` 300, `GIU` 240 in `07-figuravoce.ts`; `TACE` 180 in `07-lezionevoce.ts`.
- **Pesi gzip.** figura-voce.js 1,6 KB su 2; lezione-voce.js 5,7 su 6; figure-libro.js 5,9 su 6; aiuti.js 10,8 su 11.
- **Prove.** `test/figura_voce.py`, 29 controlli, anatomia in italiano ed economia in inglese. Voci simulate: se la voce vera si taglia lo dice solo il dispositivo.
