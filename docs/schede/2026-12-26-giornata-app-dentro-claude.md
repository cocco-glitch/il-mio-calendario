# La giornata nell'app dentro Claude (26/12/2026)

**Domanda (B):** Drive o Claude rifiutano, tardano o tacciono: si perde qualcosa, o una schermata resta ferma?
**Limiti scritti prima dei numeri** (casi: sha256 `2915eda13a5c28cd…`): (a) niente di scritto si perde; (b) entro 30 s un messaggio leggibile, o un tasto che chiude e funziona. Grave = perde dati, o la lezione non riparte.
**Metodo:** build dell'artefatto, versione di partenza `fbd176b7`, Chromium 360×780, Drive, Claude e memoria separata finti. Non provati: Safari, iPad, il visore vero di claude.ai, Drive vero.

## Esito

| Caso | Che cosa si vede | Giri | |
|---|---|---|---|
| 1 Primo avvio, memoria separata vuota, che rifiuta o muta | «Oggi» in 0,2–0,4 s, nessun errore | 3 | ✅ |
| 2 Libro, Drive rifiuta | messaggio in 0,3–0,4 s | 3 | ✅ |
| 2 Libro, Drive a 130 s o muto | «Apro il PDF…» per 100 s, poi l'errore; «Chiudi» funziona, riaperto va | 3 | 🟡 |
| 3 Lezione, Drive rifiuta, a 130 s o muto | messaggio a 0,3 s; oppure «Drive ci mette più del solito» a 10 s, errore a 40 s; «Prova di nuovo» funziona | 3 | ✅ |
| 4 PDF a pezzi, un pezzo manca | prima **pagina bianca**; ora il testo salvato | 3 | curato |
| 5 Lezione chiusa di colpo e riaperta | posto e testi restano, 0 chiamate nuove | 3 | ✅ |
| 5 Risposta scritta, non ancora corretta | prima **persa 9 su 9**; ora 0 su 9 | 3 per situazione | curato |
| 6 Quiz a metà, chiuso di colpo | «Riprendi quiz», la risposta c'è | 3 | ✅ |
| 7 Carta votata, chiusa di colpo | voto e prossima data uguali | 3 | ✅ |
| 8 Foto in un appunto | prima **non entrava mai** (errore a 122 s, foto persa); ora in 1 s | 3 | curato |
| 9 Claude al limite | messaggio in meno di 1 s; con «Prova di nuovo» la lezione parte dopo circa 20 s | messaggio 3, ripartenza 1 | ✅ |
| 9 Claude muto | «Wind divide le pagine in concetti…» per almeno 200 s; «Chiudi» funziona, riaperta parte | attesa di 200 s e riapertura 1 | 🟡 |

## Curati per il 28 (ognuno con la prova rossa prima)

- `5525f37a` + `34b5f5e2` foto: l'artefatto non ha i file delle lingue dell'OCR (il visore non serve i `.gz`) e Tesseract ingoia i suoi errori d'avvio. Ora l'errore arriva subito e la foto entra senza testo.
- `f29ce320` + `452fb709` risposta della lezione: si salva mentre si scrive. La prima versione aveva un difetto suo: in due finestre metteva il testo nuovo sotto il giudizio vecchio.
- `1e8bfbbf` lettore: un disegno annullato senza che nessuno abbia cambiato pagina vuol dire che un pezzo non è arrivato.
- `2873bd7f` le foto aggiunte qui restano su questo dispositivo (Drive è in sola lettura): ora lo dicono un avviso e il riquadro.
- `d31c4bbc` trovato da un rosso di `file_appunto_chiuso`, vale anche per il sito: «8 pagine inserite» usciva prima della scrittura. Con la scrittura rallentata a 2, 5 e 10 s e ricarica immediata: perse 6 volte su 6, poi 0 su 18. Una foto sola non si perdeva (0 su 18): sta nella copia d'emergenza, 6 MB no.

## In lista, dopo l'11/01

- Il lettore non dice che Drive è lento, come invece fa la lezione a 10 s.
- La lezione non dice niente se Claude tace mentre divide le pagine.
- Lezione eliminata altrove mentre si scrive: un avviso a ogni tasto (rilievo di D).
- Memoria che non risponde mai: «Preparo «…»» sparisce dopo 20 s e «inserite» non arriva (dal codice, non misurato).
- Penna appoggiata sul foglio mentre arriva un file: il salvataggio aspetta 400 ms e l'avviso può precederlo (dal codice, non misurato).
