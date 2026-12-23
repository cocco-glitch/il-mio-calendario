# Figura che si apre da sé mentre Wind ne parla — schizzo (23/12/2026)

Schizzo sull'app vera, non codice definitivo. Base: ramo di A `de44e891` + `842111ec` + `schizzo.patch`.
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
