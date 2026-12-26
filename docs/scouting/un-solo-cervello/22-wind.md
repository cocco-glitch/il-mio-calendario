# Wind a mappa: schizzo e tabella «dov'era → dove va» (26/12/2026)

Stato: **solo schizzo**, dati e risposte inventati, nessun codice dell'app. Aspetta il sì dell'utente. `prototipo/wind/`: `python3 fai.py` crea la pagina, `node foto.js` le foto, `node prova.js` il giro.

## Direzione, in cinque righe

- **Prodotto:** un posto solo dove chiedere, aggiungere un impegno a parole e far preparare un quiz.
- **Carattere:** pronto, gentile, di poche parole.
- **Mondo:** la stessa carta chiara e lo stesso verde acqua delle altre aree.
- **Momento:** Wind a colori, grande in cima e piccolo accanto alle risposte. È l'unica cosa vivace della schermata.
- **Segno:** il filo che dalla risposta scende a quello che ne nasce (l'impegno creato, il quiz da avviare).

## L'idea

1. **Wind:** il campo è la cosa principale. Mentre scrivi dice che cosa farà: «Creo un evento…» o «Lo chiedi a Wind». Sotto, quattro rami: Studia ora, Aggiungi, Guida, Riprendi. In fondo quattro radici: Chat, Carattere, Aspetto, Novità.
2. **Chat:** a tutta pagina, col campo fermo sopra la barra. Ciò che crea dati o spende token parte solo con un tocco, come oggi.
3. **Dentro libro, quiz e lezione non cambia niente:** lì Wind resta il foglio di oggi, perché vede la pagina aperta.

## Dov'era → dove va

| Oggi | Dove | Nel layout nuovo | Esito |
|---|---|---|---|
| Chat in un foglio, scrivi e «Invia» | `07-mascotte.ts:247` | pagina intera dalla barra; il foglio resta in libro, quiz e lezione | 🟡 cambia |
| Detta | `07-mascotte.ts:254` | uguale, nel campo | ✅ resta |
| Anteprima «che cosa creo» | `07-mascotte.ts:92` | uguale, sotto il campo | ✅ resta |
| Impegno creato: Annulla, Modifica | `07-mascotte.ts:178` | uguale, in un riquadro attaccato alla risposta | 🟡 aspetto |
| Azione da confermare: Avvia, Annulla | `07-mascotte.ts:104` | uguale | 🟡 aspetto |
| Tieni premuto: Scrivi, Detta, Studia ora, Come si usa l'app? | `07-mascotte.ts:267` | restano; Studia ora e la guida sono anche rami | ✅ resta |
| Quiz su più pagine, Lezione da qui, Flashcard da questa pagina | `07-mascotte.ts:260` | solo nel lettore, come oggi | ✅ resta |
| Carattere di Wind | `08-viste.ts:896`, Studio e AI | radice «Carattere», con un esempio per ognuno | 🟡 si sposta |
| Il tuo Wind | `08-viste.ts:797`, Aspetto | radice «Aspetto», stesso foglio | 🟡 si sposta |
| «Cosa c'è di nuovo?» | domanda in chat | radice «Novità» (le 12 righe di `NOVITA`) | 🟡 si vede |
| Accendere e spegnere Wind | Aspetto | resta nelle Impostazioni: da spento l'area non c'è | ✅ resta |
| Senza chiave AI | `07-mascotte.ts:171` | lo dice la testata; ramo tratteggiato «Aggiungi una chiave AI» | 🟡 si vede |
| Animare Wind toccandolo | `07-mascotte.ts:256` | uguale, in cima | ✅ resta |
| Conversazione | `storia`, si perde chiudendo l'app | «Riprendi» e «Chat» | ⭐ dato nuovo, serve un sì |

**Sottrazione.** Carattere e Aspetto escono dalle Impostazioni: un posto solo, non due. L'unica aggiunta vera sono le chat salvate.

## Da decidere

Le chat salvate **oggi non esistono**: la conversazione sparisce quando l'app si chiude. Proposta: le ultime 30, solo su quel dispositivo, fuori da Drive e dalle copie, cancellabili tutte insieme. Chi ha in mano il telefono le può leggere, quindi con il blocco dell'app attivo restano dietro il blocco. Senza chat salvate «Riprendi» e «Chat» spariscono e il resto dello schizzo non cambia.
