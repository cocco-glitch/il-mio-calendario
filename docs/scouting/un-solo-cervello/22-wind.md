# Wind a mappa: schizzo e tabella «dov'era → dove va» (26/12/2026)

Stato: **solo schizzo**, dati e risposte inventati, nessun codice dell'app. L'utente l'ha visto il 26/12 («mi piace molto»); via il rettangolo nero, solo in Wind; sì alle ultime 30 chat (riportato dal Coordinamento). `prototipo/wind/`: `python3 fai.py` crea la pagina, `node foto.js` le foto, `node prova.js` il giro.

## Direzione, in cinque righe

- **Prodotto:** un posto solo dove chiedere, aggiungere un impegno a parole e far preparare un quiz.
- **Carattere:** pronto, gentile, di poche parole.
- **Mondo:** la stessa carta chiara e lo stesso verde acqua delle altre aree.
- **Momento:** Wind a colori, grande in cima e piccolo accanto alle risposte. È l'unica cosa vivace della schermata.
- **Testata:** sole parole, nel grigio delle scritte secondarie (`--tenue`, 6,7:1 in chiaro, 8,0:1 in scuro). La mappa parte dal campo.
- **Segno:** il filo che dalla risposta scende a quello che ne nasce (l'impegno creato, il quiz da avviare).

## L'idea

1. **Wind:** il campo è la cosa principale. Mentre scrivi dice che cosa farà: «Creo un evento…» o «Lo chiedi a Wind». Sotto, quattro rami: Studia ora, Aggiungi, Guida, Riprendi. In fondo quattro radici: Chat, Carattere, Aspetto, Novità.
2. **Chat:** a tutta pagina, col campo fermo sopra la barra. Ciò che crea dati o spende token parte solo con un tocco, come oggi.
3. **iPad:** mappa a sinistra, conversazione a destra. Un campo solo, a sinistra, che scrive nella chat che si vede; «Riprendi» propone una chat diversa da quella aperta.
4. **Dentro libro, quiz e lezione non cambia niente:** lì Wind resta il foglio di oggi, perché vede la pagina aperta.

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
| Conversazione | `storia`, si perde chiudendo l'app | «Riprendi» e «Chat» | ⭐ dato nuovo, sì dell'utente |

**Sottrazione.** Carattere e Aspetto escono dalle Impostazioni: un posto solo, non due. L'unica aggiunta vera sono le chat salvate.

## Le chat salvate: regole e numeri

Oggi la conversazione sparisce quando l'app si chiude (`storia`, `07-mascotte.ts:92`). Sì dell'utente alle ultime 30, il 26/12.

- **Dove:** solo su questo dispositivo, in `localStorage` alla chiave `imc-chat`. Non è un record, quindi non entra in Drive, nella sincronizzazione né nel backup. Il prefisso `imc-` la fa già cancellare da `Privacy.pulisciLocalStorage` con «Esci e cancella» e al cambio di account (`06-privacy.ts:106`); in più porta l'impronta dell'account, e se non è quella giusta non si mostra.
- **Tetti proposti:** 30 chat; per chat 40 messaggi e 16.000 caratteri, poi cadono i primi; in tutto al più 480.000 caratteri. Solo testo.
- **Memoria piena:** si tolgono le più vecchie e si riprova; se non basta, la chat continua e lo dice una volta.
- **Cancellare:** una per una, e tutte con conferma. La 31ª toglie la più vecchia.
- **Riprendi:** a Wind vanno gli ultimi 12 messaggi, il limite che c'è già (`07-mascotte.ts:192`), e al più 6.000 caratteri.
- **Dentro Claude:** che `localStorage` resti da un'apertura all'altra non è dimostrato. Finché non lo è, lì «Chat» e «Riprendi» non compaiono.
