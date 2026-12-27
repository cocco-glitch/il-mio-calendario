# La fine del quiz a rami (N59, 27/12/2026)

Sì dell'utente allo schizzo (`prototipo/finequiz/`), testi compresi. Solo col layout nuovo acceso; spento, la schermata è quella di oggi.

**Come è fatta.** `src/su-richiesta/07-rami10fine.ts` (`finequiz-rami.js`) non rifà nessun comando: prende i pulsanti già disegnati e li sposta. Lo chiede `07-quizpilota.ts` alla prima domanda.

| Oggi | Dove | Nel layout nuovo |
|---|---|---|
| Punteggio, percentuale, illusioni | `07-risultatoquiz.ts:13` | carta in cima |
| Rifai solo gli errori | `07-risultatoquiz.ts:25` | pulsante della carta: «Rifai i 2 errori» |
| Da rivedere | `07-risultatoquiz.ts:19` | ramo «Da rivedere» |
| Consolida, e ciò che viene dopo la scelta | `07-finequizui.ts:147` | ramo «Consolida» |
| Rifai tutto o Numeri nuovi, Nuova combinazione | `07-risultatoquiz.ts:25`, `:50` | ramo «Rifai o cambia» |
| Esporta, Aggiungi una domanda, Ripristina | `07-risultatoquiz.ts:22`, `:26` | ramo «Domande» |
| Livelli, punto debole, traguardi, argomenti, concetti, riga del quiz misto | `07-quizpilota.ts:29`, `07-componiquiz.ts:129` | riquadro sotto la mappa |
| Calcolo, Note, Domande, Rivedi dubbi, Libro, Lettura | `07-quizsessione.ts:262` | dentro «⋯», accanto a «Chiudi» |

- **Si toglie:** da 11 pulsanti insieme a 5. Titolo del quiz e riga in testa lasciano il posto a «Risultato»; tornano rifacendo le domande.
- **Niente va perso:** ciò che arriva dopo, o che il pezzo non conosce, finisce nel riquadro sotto la mappa.
- **Senza errori:** due rami e «Fine», che chiude. Gli errori e le illusioni da esportare non ci sono, resta Bloom ≥ 3.
- **Da un ramo:** «Indietro», Esc e il gesto del telefono tornano alla mappa. Da 760 px mappa e ramo stanno affiancati.

**Prova:** `test/finequiz_rami.py`: stessi comandi e stessi dati salvati a interruttore spento e acceso, 90 schermate misurate.

**Non provato:** VoiceOver vero su iPhone.
