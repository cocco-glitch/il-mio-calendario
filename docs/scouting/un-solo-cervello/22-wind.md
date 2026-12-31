# Wind a mappa: schizzo e tabella «dov'era → dove va» (26/12/2026)

Stato: **costruito il 26/12** sul ramo del layout nuovo, solo a interruttore acceso (`07-rami9wind.ts`, `07-rami8chat.ts`; prove `wind_rami`, `chat_wind`). Schizzo visto dall'utente il 26/12 («mi piace molto»); via il rettangolo nero, solo in Wind; sì alle ultime 30 chat (riportato dal Coordinamento). WebKit, VoiceOver, telefono e iPad veri non provati.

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
3. **iPad:** mappa a sinistra, conversazione a destra, un campo solo. All'apertura il campo sta a sinistra con la mappa e a destra ci sono le chat recenti; con una chat aperta il campo passa in fondo al pannello di destra; «Nuova chat» lo riporta a sinistra.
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

## Dove l'app è diversa dallo schizzo

- Ogni chat dell'elenco ha il suo cestino, con conferma; la ricerca compare da sei chat in su.
- «Novità» e «Guida» si aprono sul posto con le voci della guida dell'app: nessuna domanda all'AI, 0 token.
- L'impegno creato sta dentro la risposta, con Annulla e Modifica; il riquadro staccato è solo per ciò che aspetta il tuo sì.
- In testata resta la lente della ricerca in tutta l'app, come nelle altre aree.
- «Carattere» e «Il tuo Wind» restano anche in Impostazioni finché quell'area non si rifà.
- Nello scuro il viso di Wind è vuoto e prende il colore dello sfondo, come nell'app di oggi (`public/style.css:1927`); nello schizzo era bianco.

**Correzione a un messaggio di commit.** `f963b907` dichiara una cura per lo scorrimento di lato su WebKit che non aveva effetto (0 px misurati). Neanche `1ff47090` (`.rm { width: calc(100% - 1px) }`) curava un difetto vero: in WebKit, a 414 px e testo 1,3, la pagina dà scrollWidth 319 e clientWidth 318, ma non si sposta (scrollLeft 0, CI su `f06ba747`). È un arrotondamento. La riga è tolta e la prova R8 ora scorre davvero.

**Difetto dell'app di oggi, trovato confrontando.** Nel foglio di Wind (`public/style.css:1938`, uguale in `main`, dal 15/12) i messaggi che escono in alto non si raggiungono più. Con 40 messaggi a 360×780 il primo sta 1.851 px sopra l'area visibile e non c'è scorrimento (559 px su 559). Causa: `justify-content: flex-end` in una colonna che scorre fa uscire il contenuto dal lato che lo scorrimento non copre. Curato in `82b1c156`, commit a parte che si applica anche da solo su `main`: margine automatico sul primo messaggio, e il fondo si segue da sé solo se ci si è già (entro 40 px) o se si è appena scritto. Chi legge più in alto non viene spostato. Il solo CSS non bastava: la fine di una risposta che cresce finiva fino a 430 px sotto il bordo, la chat riaperta fino a 742 px. Prova `mascotte_redesign`, punto 7. Su `main` non è ancora entrato: serve il sì dell'utente.

La pagina nuova di Wind aveva il difetto opposto: il primo messaggio si raggiungeva, ma la risposta che cresceva non veniva seguita. La stessa cura vale anche lì (`wind_rami` W14).

Limite noto, non riprodotto: se nello stesso fotogramma la tastiera si chiude e la risposta cresce di oltre 40 px, la chat può smettere di seguire finché non si torna in fondo.

Token misurati sui messaggi che partono (risposte finte, 26/12): le istruzioni fisse sono 23.328 caratteri a domanda, come oggi. La conversazione aggiunge 294 caratteri alla seconda domanda, 882 alla quarta, 1.767 alla quattordicesima con domande brevi; il massimo è 6.000.

## Le chat salvate: regole e numeri

Oggi la conversazione sparisce quando l'app si chiude (`storia`, `07-mascotte.ts:92`). Sì dell'utente alle ultime 30, il 26/12.

- **Dove:** solo su questo dispositivo, in un archivio IndexedDB a parte, `imc-chat` (`src/su-richiesta/07-rami8chat.ts`). Non è un record, quindi non entra in Drive, nella sincronizzazione né nel backup; non è in `localStorage`, dove toglierebbe posto alla copia d'emergenza. Lo svuotano «Esci e cancella», «Cancella i dati» e il cambio di account, con gli altri archivi (`resto()` in `src/06-privacy.ts`).
- **Spazio finito, due casi diversi.** Il browser dice che la sua quota è finita: le chat vengono tolte, la modifica si salva, la lista lo dice (chat_wind W6 e W15, simulato). Il disco è pieno davvero: le chat restano, la modifica aspetta con «1 modifica non salvata» e si salva appena c'è spazio; riaperta l'app c'è tutto (26/12, disco da 60 MB, Chromium, 7 giri su 7 con 0, 98 e 397 KB liberi). In quel caso Chromium dà `UnknownError` o `DataError`, non `QuotaExceededError`, e a zero byte non riesce nemmeno a cancellare le chat. Safari non provato.
- **Di chi:** ogni chat porta l'impronta dell'account e l'ora dell'ultima cancellazione vista dalla finestra che l'ha scritta. Si controllano alla lettura: quelle che non tornano non si vedono e si tolgono. Con «Esci soltanto» restano, nascoste, finché non rientra lo stesso account.
- **Due finestre:** la stessa chat continuata di qua e di là diventa due chat; una chat cancellata altrove non torna.
- **Tetti:** 30 chat; per chat 40 messaggi e 16.000 caratteri, poi cadono i primi; in tutto al più 200.000 caratteri. Solo testo.
- **Memoria piena:** prima vengono le modifiche: se il browser dice che lo spazio è finito, le chat si tolgono e la modifica si ritenta da sola (`segnalaPiena`, `src/01-util.ts`). Se è una chat a non starci, se ne tengono meno; se non basta, la conversazione continua e lo dice una volta. **Limite misurato il 26/12:** con il disco del computer pieno davvero, Chromium risponde `DataError` e non `QuotaExceededError`: l'app lo segnala come modifica non salvata, ma le chat non cedono il posto.
- **Cancellare:** una per una, e tutte con conferma. La 31ª toglie la più vecchia.
- **Riprendi:** a Wind vanno gli ultimi 12 messaggi, il limite che c'è già (`07-mascotte.ts:192`), e al più 6.000 caratteri.
- **Dentro Claude:** che i dati restino da un'apertura all'altra non è dimostrato. Finché non lo è, lì «Chat» e «Riprendi» non compaiono.
- **Aperto:** una finestra ferma mentre un'altra cancella tutto può riscrivere una chat dopo la cancellazione. Alla riapertura non si vede e si toglie (`test/chat_wind.py`, W5, fermo di 4,5 s); fino ad allora il testo resta sul disco. Si chiude con la cura R44 delle due finestre.
