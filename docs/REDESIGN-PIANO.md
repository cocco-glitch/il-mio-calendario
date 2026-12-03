# Fase D — Piano di redesign (riorganizzato)

Stato: **proposta da approvare** · 03/12/2026 · base: brief ChatGPT (allegato dell'utente) + audit rapido del codice + prova di Gizmo (gizmo.ai, demo pubblica).
Nessuna riga di codice dell'app è stata toccata per scrivere questo piano.

---

## 1. Giudizio sul brief di partenza

### Cosa tengo così com'è
- **L'ordine «capire → sistema comune → aree una alla volta»** e il **Quiz come pilota**: è la scelta giusta e la metto al centro.
- **Nessuna funzione cancellata**: le funzioni tecniche si spostano in «Avanzate». La Fase C l'ha già fatto per i quiz.
- **Rivelazione progressiva**: id, provider, log e stati macchina restano fuori dalla vista normale.
- **Accessibilità, prestazioni e tocco come requisiti**, non come rifinitura.
- **Animazioni e suoni facoltativi** e rispettosi di `prefers-reduced-motion`.
- **Approvazione a ogni consegna.**

### Cosa correggo

| Nel brief | Problema | Come lo cambio |
|---|---|---|
| Fase 0 con 5 documenti, tra cui un inventario a mano di ogni controllo con 11 attributi | Sono centinaia di controlli. Documenti scritti a mano invecchiano alla prima modifica e costano giorni. Una parte esiste già: `MANUTENZIONE.md`, `CONSTRAINTS.md`, il censimento dei 134 controlli con nome accessibile. | **Inventario automatico**: uno script Playwright apre ogni schermata e ogni foglio e salva un elenco di pulsanti, menu, campi e nomi accessibili. Diventa anche un **test**: «nessuna azione è sparita». Accanto, un solo documento di audit scritto: problemi, flussi e rischi. |
| Moodboard e 2–3 direzioni come tavole statiche | Tavole separate dal codice tendono a creare proprio l'interfaccia «Frankenstein» che vuoi evitare. | **Le direzioni sono set di token** (colori, raggi, ombre, font, movimento) applicati alla **schermata Quiz vera**. Le vedi sul telefono a 360, 768 e 1280 px e scegli. |
| Quiz pilota al punto 6 di 12 dopo tutti i mockup | Il linguaggio si verifica tardi e i mockup delle altre aree andrebbero rifatti. | **Quiz subito dopo le fondamenta**, implementato davvero dietro un interruttore e provato da te. Solo dopo si «congela» il linguaggio e si passa alle altre aree. |
| Audio «originale o con licenza» | Rischio di file pesanti e di licenze. | L'app ha già un **clic sintetizzato con Web Audio** (`04-tocco.ts`): zero byte, nessuna licenza. Estendo quel sistema, senza file audio. |
| «Temi chiaro/scuro se compatibili» | Esistono già, insieme a colore d'accento, sfondo e font scelti dall'utente. | Il design system **deve rispettare le personalizzazioni esistenti**: l'accento scelto, i font e il contrasto calcolato da `applicaTema`. |
| Scheda per area di 14 voci | Troppo lunga: diventa burocrazia. | Una **scheda di 8 righe** per area (§6) più screenshot prima/dopo. |
| «Paginazione», «drawer» ecc. come elenco generico | Componenti che l'app non usa. | Il catalogo nasce dall'inventario reale, non da un elenco astratto. |

### Cosa manca nel brief e aggiungo
1. **Vincoli tecnici reali**, i più importanti di tutto il progetto:
   - PWA TypeScript **senza bundler, senza framework e senza dipendenze npm**;
   - CSP restrittiva, quindi niente CDN di font o librerie;
   - offline tramite service worker;
   - **`app.js` è a 313 066 B gzip su un tetto di 313 344: restano ~280 B.**

   Ne seguono quattro regole:
   - il redesign è **CSS e chunk su richiesta**;
   - niente Lottie: servirebbe una libreria;
   - animazioni in CSS e SVG;
   - suoni sintetizzati.
2. **Debito CSS esistente.** `style.css` pesa 101 KB e ha già 3 strati di redesign sovrapposti:
   - blocchi di token duplicati (righe ~11–31 e ~641–653);
   - `@keyframes su` e `spunta` definiti due volte;
   - 99 colori hex fuori dai token.

   Pulirlo **è** la prima metà del design system.
3. **Budget di movimento**: solo `transform` e `opacity`, 60 fps su iPad, ogni animazione ≤ 300 ms, tranne la ricompensa (≤ 900 ms e saltabile).
4. **Feedback tattile**: oggi `navigator.vibrate` è sparso nel codice. Va centralizzato, e su iPhone/iPad, dove non esiste, il fallback è solo visivo.
5. **Coerenza con la didattica.** La gamification deve premiare ciò che la scienza dell'app già misura: certezza × correttezza (`07-neuro.ts`) e intervalli FSRS (`07-fsrs.ts`). Non deve premiare la velocità né punire gli errori (§3).
6. **Ospite e onboarding**: chi apre l'app per la prima volta deve vedere lo stile al meglio. Oggi la schermata «Oggi» vuota è un punto debole (U10 nell'handoff).
7. **Test automatici del redesign**:
   - screenshot a 3 misure;
   - inventario dei controlli;
   - `riduci animazioni` e `silenzioso` rispettati;
   - contrasto ≥ 4,5:1;
   - bersagli ≥ 24 px.

---

## 2. Gizmo: cosa ho visto e cosa prendiamo

Ho provato la demo pubblica del quiz su gizmo.ai. L'app vera richiede un account, che non ho creato.

**Cosa fa Gizmo nel quiz:**
- una barra di progresso sottile in alto e un selettore dell'argomento a tendina;
- una «pillola» HUD con suggerimenti, vite, moltiplicatore di serie (1.5×, 2×) e XP che conta;
- l'etichetta di memoria sulla domanda («Mastered», «Forgotten»);
- risposte come pulsanti larghi e arrotondati: la risposta giusta si riempie di verde;
- pulsanti «Hint» e «Reveal»;
- **una carta-ricompensa che salta fuori** con «Speedy! 2×», **«+30 days»** (quanto si allunga il ricordo), +XP e +1 moneta;
- icone 3D «gommose» (fiamma della serie, pergamena, gamepad), un font display grosso e arrotondato, gradienti menta e viola;
- una mascotte (un axolotl viola).

| Elemento Gizmo | Nell'app | Perché |
|---|---|---|
| Barra di progresso + numero domanda | ✅ sì | Orienta senza distrarre. |
| Risposte come pulsanti grandi con stati animati | ✅ sì | È il cuore del pilota. |
| Carta-ricompensa che salta fuori | ✅ sì, **con contenuto onesto** | Mostra «+N giorni» dal vero intervallo FSRS: rende visibile la ripetizione dilazionata. È l'idea migliore di Gizmo. |
| Serie (combo) | ✅ sì, ma «**sicuro e giusto**» | Si basa sulla matrice di certezza, non sulla velocità: premiare la velocità spinge a tirare a indovinare. |
| Etichetta di memoria sulla domanda | ✅ sì | Il dato esiste già (FSRS e padronanza). Le etichette sono in italiano: «Nuova», «Da ripassare», «Consolidata». |
| Suggerimento / Mostra | ✅ sì, se il quiz lo prevede | Usarli abbassa la certezza registrata, non toglie punti. |
| XP che conta | 🟡 facoltativo | Lo decidi tu. Se lo vuoi, è derivato dalla padronanza e non è una valuta. |
| Vite / cuori | ❌ no | Punire l'errore peggiora l'apprendimento: l'errore qui genera ripasso. |
| Monete, negozio, classifiche | ❌ no | App personale: nessun valore didattico. |
| Icone 3D, font display, gradienti | 🟡 come **ispirazione di tono** | Stile nostro, non una copia: niente font «Booster», niente axolotl, niente palette identica. |
| Mascotte | 🟡 dopo (§5, D6) | Il sistema le prepara subito uno «spazio» negli stati vuoti, nell'onboarding, nei completamenti e negli errori. |

---

## 3. Principi di progetto (la «costituzione» del redesign)

0. ⭐ **Regola prioritaria dell'utente (03/12)**: se i tasti o le impostazioni in una schermata sono troppi (più di 5 azioni dello stesso livello, una barra che scorre o taglia il testo, più di 7 impostazioni visibili), vanno **automaticamente** in un menu a tendina, **con un tutorial** sul suo uso (fumetto `Aiuti` al primo uso). Prevale sugli altri principi dove serve.
1. **Una cosa alla volta sullo schermo**: un'azione primaria per vista, le altre in «⋯».
2. **Il feedback dice la verità**: ogni festa mostra un dato reale (intervallo, padronanza, serie di risposte sicure).
3. **Gli errori insegnano, non puniscono**: spiegazione, fonte e ripasso, mai «hai perso una vita».
4. **Ogni stato ha tre segnali**: colore + forma o icona + testo. Mai solo colore o solo suono.
5. **Movimento breve e interrompibile**: niente animazione che ritardi la lettura o anticipi la risposta.
6. **Silenzio e calma sempre a un tocco**: «Silenzioso» e «Riduci animazioni» sono persistenti e rispettano il sistema.
7. **Peso zero sul caricamento iniziale**: ciò che non serve all'avvio va in un chunk su richiesta.
8. **Le personalizzazioni dell'utente vincono sul design**: accento, font, sfondo e tema.

---

## 4. Le fasi riorganizzate

Ogni fase finisce con: consegna → tua revisione → approvazione → commit locale. Push solo su tua richiesta.

### D0 — Audit rapido e inventario automatico (1–2 sessioni)
- **Script `test/inventario.py`**: percorre tutte le schede, sotto-viste, fogli e menu e salva un elenco JSON di controlli con nome accessibile, tipo, schermata e azione. Diventa il test di non-regressione del redesign.
- **`docs/REDESIGN-AUDIT.md`**, un solo documento con:
  - mappa di aree e schermate, con i file;
  - i 6–8 flussi principali (piano → micro-step → sessione → quiz → correzione → ripasso; Biblioteca → libro → quiz; calendario → attività → completamento → piano; …), con i passaggi poco chiari;
  - debito UX in ordine di gravità, con riferimenti a file e funzioni;
  - debito CSS (duplicati, colori fuori token, animazioni sparse);
  - componenti riusabili esistenti (`foglio`, `tendina`, `voce-lista`, `icona`, `avviso`, `Tocco`, View Transitions…);
  - rischi e vincoli.
- Ogni voce distingue **fatto verificato / ipotesi / proposta**.

### D1 — Direzione visiva provata sul vero (1 sessione)
- **3 direzioni come set di token**, attivabili con un parametro di anteprima. Si applicano a **Quiz (domanda + ricompensa) e Oggi**.
  - **A · «Studio calmo»**: evoluzione dell'attuale, più ordine e più profondità.
  - **B · «Vivace»**: la più vicina al tono Gizmo. Colori saturi, superfici gommose, icone a volume, ricompense evidenti.
  - **C · «Notte di studio»**: scura e profonda, accenti luminosi, sfondo animato discreto.
- Screenshot di ciascuna a 360, 768 e 1280 px, in tema chiaro e scuro, mandati sul telefono.
- **Tu scegli** una direzione, anche mista: «B ma con la calma di A».

### D2 — Fondamenta del design system (2–3 sessioni)
1. **Token unificati**: un solo blocco per colori, spazi, raggi, ombre, tipografia, livelli e movimento. Via i duplicati. Il conteggio «hex fuori token» può solo scendere.
2. **Sistema di movimento**: 4 durate (istantaneo, breve, medio, festa) e 3 curve. Attributo `data-animazioni` già presente in `09-main.ts`. Le transizioni di scheda usano le View Transitions già esistenti.
3. **Sistema sonoro `Suoni`**: estende `Tocco`, sintetizzato in Web Audio. Categorie:
   - tocco;
   - navigazione (apre/chiude);
   - quiz (giusta/sbagliata);
   - traguardi (fine quiz, serie, micro-step).

   **Accesi di default** (§5), spegnibili con un tocco. Volume per categoria, anteprima, antiripetizione, partenza solo dopo il primo tocco (regole iOS). Feedback tattile centralizzato dove esiste.
4. **Componenti condivisi**, con stati riposo / hover / focus / premuto / caricamento / disattivo / fatto / errore:
   - pulsanti (primario, secondario, testo, pericolo, icona);
   - barra di progresso;
   - pillola HUD;
   - carta-ricompensa;
   - toast (`avviso`);
   - foglio e tendina;
   - scheletro di caricamento;
   - stato vuoto / errore con lo spazio per la mascotte.
5. **Impostazioni → Aspetto**: sezioni Animazioni, Suoni (con anteprima) e Riduci animazioni, solo con voci collegate a codice reale.
6. **Catalogo vivo**: una pagina di anteprima, solo in sviluppo, che mostra tutti i componenti in tutti gli stati. Sostituisce i mockup statici del design system.

**Stato D2 (03/12/2026)** — direzione scelta in D1: **B «Vivace» con la luce neon di C** (niente XP, solo serie e «+N giorni»; suoni accesi).
- Token e metriche CSS a cricchetto (`test/metriche_css.py`): hex 88, font-size 24, ombre 26, 1 durata e 1 raggio letterali.
- Neon di C nel Vivace: `--neon-tasto`, `--neon-barra`, `--neon-ok`, `--neon-serie`, `--neon-carta` (più intensi nel tema scuro).
- Suoni: chunk `suoni.js` (pannelli, quiz giusta/sbagliata, fine quiz), volume per tipo e «Prova» in Altro › Aspetto › Suoni e animazioni. In Esame nessun suono rivela l'esito. La vibrazione resta quella già presente nel quiz.
- Stati condivisi in `style.css` (disattivo, `aria-busy`, fatto, errore, `.scheletro`, `.stato-vuoto` con `.mascotte-posto` per D6). Vetrina: `design/catalogo.html`.

### D3 — Pilota: Quiz (2–3 sessioni) ⭐
- **Schermata**:
  - barra di progresso e numero domanda;
  - pillola HUD con la serie «sicuro e giusto» (niente punti, §5);
  - etichetta di memoria;
  - risposte grandi e animate;
  - selettore di certezza integrato.
- **Dopo la risposta**:
  - giusta: rimbalzo, suono e carta-ricompensa con «+N giorni» FSRS;
  - sbagliata: feedback sobrio con spiegazione e fonte aperte subito.
- **Transizioni**: passaggio alla domanda successiva e riepilogo finale con traguardi.
- Pausa, ripresa e uscita sicura sono già nella logica e qui vanno solo ridisegnate.
- Calcolo e Note restano sempre visibili (decisione del 03/12).
- **Nessuna modifica** alla logica di quiz, correzione, FSRS o salvataggio: solo UI.
- Dietro un interruttore finché non approvi. Lo provi tu sul telefono.
- **Criterio d'uscita**: tu confermi il linguaggio → lo «congeliamo» nel design system.

**Stato D3 (03/12/2026)** — pilota pronto, da provare sul telefono.
- Interruttore: quiz › «⋯» Strumenti › Lettura › «Nuovo aspetto (prova)» (da D4 vale anche per Oggi). Preferenza solo del dispositivo, spenta di base.
- Chunk `quiz-pilota.js` (tetto 2 KB), caricato solo con l'interruttore acceso: decora il quiz dopo ogni disegno, senza toccare logica, FSRS o salvataggi.
- In Esame, prima della consegna, nessun esito, premio o serie.
- Stile in `quiz-sessione.css` sotto `.qz-pilota`; animazioni spente con «Riduci le animazioni», animazioni di sistema ridotte o Aspetto › animazioni no.
- Test: `test/quiz_pilota.py`.
- Spazio: per stare nei 12 KB di `quiz-sessione.js` sono stati accorciati alcuni testi d'aiuto dei pannelli (Segnala, Calcolo, Note, Lettura, Svolgimento).

### D4 — Navigazione e Oggi (1–2 sessioni)
- Barra delle schede, intestazione, «posizione corrente» e ritorno.
- **Oggi** come panoramica essenziale: prossimo obiettivo, ripassi in scadenza, avanzamento, un solo pulsante «Inizia», nessun muro di widget.
- Stato vuoto per il nuovo utente.

**Stato D4 (03/12/2026)** — pilota di Oggi pronto, da provare sul telefono.
- Interruttore: Altro › Aspetto › Suoni e animazioni › «Nuovo aspetto (prova)», oppure dal quiz (Lettura). È la stessa preferenza del dispositivo, spenta di base.
- Chunk `oggi-pilota.js` (tetto 2 KB), caricato solo con l'interruttore acceso. Dopo il disegno di Oggi:
  - aggiunge un riepilogo in 3 tessere: giorni all'esame, ripassi in scadenza, step di oggi con la barra di avanzamento;
  - chiude sotto «Adesso» gli altri riquadri, che si aprono toccando il titolo. Così resta in vista un solo «Inizia».
- Ordine e visibilità dei riquadri, dati, coda e FSRS restano invariati. Lo stato vuoto conserva «Inizia in 3 passi».
- Tutorial: voce `oggipiega` in `ELENCO`, ancorata al primo riquadro chiuso.
- Posizione e ritorno (stesso chunk, su tutte le sezioni):
  - nelle sotto-pagine (Studio › sotto-step, Tabelle) il «‹ indietro» sale nella testata, sopra il titolo della sezione, come già in Altro;
  - il tasto Indietro del telefono torna alla pagina sopra invece di chiudere l'app. Tornando con i pulsanti dell'app non resta una voce in più nella cronologia;
  - barra delle schede invariata: 5 sezioni più Altro, con la pressione lunga già spiegata dall'aiuto `barra`;
  - tutorial: voce `ritorno` in `ELENCO`, ancorata al «‹» della testata in Studio.
- Test: `test/oggi_pilota.py`.
- Spazio: `app.js` aveva 1 byte libero. Per far posto a interruttore e caricamento ho accorciato 5 testi d'interfaccia: novità della grafica, Spiegazione AI, Schede da rifare, privacy dei dispositivi e quiz «a freddo».

### D5 — Le altre aree, una alla volta (1–2 sessioni ciascuna)
Ordine proposto:
1. Flashcard (riusa quasi tutto il pilota);
2. Piani e Calendario;
3. Biblioteca e Fonti;
4. Appunti;
5. Crea, Centro e Strumenti avanzati;
6. Statistiche e Progressi;
7. Impostazioni;
8. il resto emerso dall'audit.

Ogni area ha la scheda di §6, prima/dopo a 3 misure, inventario invariato e test.

#### D5.1 — Flashcard (scheda §6)
1. **Oggi non funziona perché** il ripasso (`avviaCarte` in `src/07-carte.ts`) è corretto ma muto: nessun avanzamento visibile oltre al «3/10», nessun segno di quanto si è allungato il ricordo dopo «Bene», nessuna serie e una fine senza traguardi. Le carte entrano senza movimento.
2. **Obiettivo dell'utente**: ripassare le carte di oggi in fretta e capire subito se sta ricordando bene.
3. **Azione primaria**: girare la carta e votare (o scegliere / scrivere). Secondarie: modo Gira · Scelta · Scrivi (3 segmenti, sotto la soglia della regola), Chiudi. Nessuna azione nuova, quindi niente menu né tutorial nuovi.
4. **Stati**: vuoto («Nessuna carta da ripassare oggi», invariato) · caricamento (nessuno: il pilota decora dopo) · errore (senza rete il pilota non arriva e il ripasso resta com'era) · completato (traguardi: serie migliore e ripasso più lontano).
5. **Movimento e suono**: barra che si accende (`--neon-barra`), carta che entra (`da-dx`, `--mv-medio`), premio «+N giorni» (`pillola`, `--curva-molla`, `--neon-ok`), suoni `giusta` / `sbagliata` / `traguardo` già nel catalogo D2. Tutto spento con le animazioni ridotte o Aspetto › animazioni no.
6. **Telefono / iPad / desktop**: stessa colonna centrata (max 560 px); la barra occupa tutta la larghezza del visore. Nessun cambio di disposizione.
7. **File toccati**: `src/su-richiesta/07-cartepilota.ts` (chunk `carte-pilota.js`, tetto 2 KB), aggancio in `07-oggipilota.ts`, stile in `style.css`, `build.mjs`, `sw.js`. Invariati: coda, voti, FSRS (`Carte.valuta`), ripetizioni dell'errore, ripasso libero, salvataggi. `app.js` non cresce. Rischio: il pilota legge l'esito dai pulsanti premuti, quindi un cambio di testo o classe in `07-carte.ts` lo rompe → coperto dal test.
8. **Accettazione**: `test/carte_pilota.py` (spento = com'era, barra, premio, serie, traguardi, voti salvati uguali) + prova dal vivo a 360 / 768 / 1280 px.

**Stato D5.1 (03/12/2026)** — pilota delle Flashcard pronto, da provare sul telefono.
- Stesso interruttore «Nuovo aspetto (prova)». `oggi-pilota.js` osserva l'apertura del ripasso e carica `carte-pilota.js` (1,5 KB su 2), quindi `app.js` resta a 305 KB.
- Sotto la testata del visore una barra che si accende con l'avanzamento. Accanto al «3/10» la serie di carte ricordate, visibile da 2 in su.
- Dopo «Bene» o «Facile» la carta successiva si apre con il premio «+N giorni», lo stesso intervallo scritto sul voto. In Scelta e Scrivi il premio «Giusta» compare accanto ad «Avanti».
- Alla fine 2 traguardi: serie migliore e ripasso più lontano. Suoni `giusta`, `sbagliata` e `traguardo` del catalogo D2.
- Il nome del mazzo diventa una pillola e la carta entra da destra.
- Misure prima e dopo a 360 / 768 / 1280 px: nessun controllo sparito (`test/inventario.py`).


#### D5.2 — Piani e Calendario (scheda §6)
1. **Oggi non funziona perché** nel Piano (`vistaPiano` in `src/07-studio.ts`) ogni step ha 3 pulsanti di testo a destra, Studia · Quiz · Sposta. A 360 px schiacciano il titolo a una lettera per riga, perché la barra taglia il testo (soglia della regola ⭐). In più ogni giorno non dice quanti step restano, e spuntarne uno non dà alcun segno. Il Calendario regge a tutte le misure (barra 94 px, 4 viste che non tagliano). Però cambiare periodo con le frecce o col dito non si vede: la griglia cambia di colpo.
2. **Obiettivo dell'utente**: vedere a colpo d'occhio cosa tocca oggi e quanto manca, e passare da un periodo all'altro senza perdersi.
3. **Azione primaria**: nel Piano, spuntare o aprire lo step. Studia, Quiz e Sposta passano in un menu `⋯` per step (`tendina()`), con un aiuto nuovo («pianoazioni») in `ELENCO`. Nel Calendario niente cambia: frecce, titolo, «Oggi» e 4 viste.
4. **Stati**: vuoto, cioè nessun piano o «Niente in programma», invariato · caricamento: nessuno, il pilota decora dopo · errore: senza rete il pilota non arriva e tutto resta com'era · completato: il giorno con tutti gli step fatti mostra «✓ fatto», e un passo spuntato suona `giusta`.
5. **Movimento e suono**: la griglia entra dal lato giusto quando cambia il periodo (`da-dx` / `da-sx`, `--mv-medio`). Il giorno di oggi ha la luce neon (`--neon-serie`). La pillola del giorno usa `--serie-bg`. Suono `giusta` quando aumentano gli step fatti. Tutto spento con le animazioni ridotte.
6. **Telefono / iPad / desktop**: a ogni misura gli step tengono tutta la larghezza meno la spunta e il `⋯`. La disposizione del Calendario non cambia.
7. **File toccati**: `src/su-richiesta/07-calpilota.ts` (chunk `cal-pilota.js`, tetto 2 KB), aggancio in `07-oggipilota.ts`, stile in `style.css`, `build.mjs`, `sw.js`, aiuto in `07-aiuti.ts`. Restano invariati spostamenti, `segnaStepAMano`, `Studio.segna`, eventi, trascinamento, scorrimento col dito e dati. Il menu chiama i pulsanti originali, nascosti ma presenti, quindi nessuna funzione viene riscritta. `app.js` non cresce. Rischio: un cambio di testo dei pulsanti in `vistaPiano` rompe il menu. Lo copre il test.
8. **Accettazione**: `test/cal_pilota.py` controlla che da spento sia com'era, che ci sia il menu con 3 voci che aprono le stesse azioni, il conto per giorno, la direzione dell'animazione e che l'inventario non cambi. Poi prova dal vivo a 360 / 768 / 1280 px.

**Stato D5.2 (03/12/2026): fatto come pilota, da provare sul telefono.**
- Stesso interruttore «Nuovo aspetto (prova)». `oggi-pilota.js` carica `cal-pilota.js` (0,8 KB su 2) alla prima visita a Calendario o Piano, quindi `app.js` resta a 305 KB.
- Nel Piano ogni step ha un solo `⋯`, con Studia (quando lo step ha fonti), Quiz e Sposta. A 360 px il titolo più stretto passa da poche lettere per riga a 152 px; a 768 e 1280 px gli step tengono tutta la riga.
- Sotto la data di ogni giorno il conto «fatti/totali», che diventa «✓ fatto» a giorno completo. Spuntare uno step suona `giusta`, toglierla no.
- Nel Calendario frecce, titolo, «Oggi» e 4 viste restano com'erano (barra 94 px, 7 pulsanti a ogni misura). Cambiando periodo la griglia entra da destra o da sinistra; cambiando vista no.
- `test/cal_pilota.py`: 15 controlli, TUTTO OK, registrato in `test/tutti.sh`. Aiuto «pianoazioni» in `ELENCO`.

#### D5.3 — Biblioteca e Fonti (scheda §6)
1. **Oggi non funziona perché** le viste della Biblioteca (`src/su-richiesta/07-bibliotecapagina.ts`) sono una fila di 6–9 pillole: Tutti, Recenti, Preferiti, dispositivo, Drive, una per cartella, Cestino. A 360 px la fila scorre di lato (largo 332 px, contenuto molto di più). A 1280 px diventa una colonna di 9 voci. Entrambi superano la soglia della regola ⭐ (`test/inventario.py`: «6 azioni sorelle»). Nel dettaglio del libro le 4 sezioni scorrono anche loro a 360 px.
2. **Obiettivo dell'utente**: trovare un libro e aprirlo; cambiare vista solo ogni tanto.
3. **Azione primaria**: cercare e aprire un libro; «＋ Aggiungi» resta in vista. Le viste passano in un menu sul titolo della lista (`tendina()`, «Tutti i materiali ▾»), con gli stessi conteggi; le cartelle hanno l'icona cartella. Aiuto nuovo «bibviste» in `ELENCO`. La selezione dei libri (Sposta · Cestino · Deseleziona) resta com'era: 3 azioni.
4. **Stati**: vuoto, «Biblioteca vuota» / «Nessun libro in questa vista», invariato · caricamento: nessuno nuovo · errore: messaggi e «Annulla» invariati · completato: il titolo dice sempre quale vista è aperta.
5. **Movimento e suono**: solo quelli già comuni (menu `tendina`, pressione del pulsante). Nessun suono nuovo: la Biblioteca è un archivio, non un traguardo.
6. **Telefono / iPad / desktop**: niente più colonna delle viste; la lista prende la larghezza (1042 px a 1280) e col libro aperto le colonne diventano 2 (lista e dettaglio) invece di 3. Sezioni del libro «Panoramica · File · Indice · Usato da» senza scorrere a ogni misura.
7. **File toccati**: `07-bibliotecapagina.ts` (dietro `pilotaOn()`, chunk `biblioteca-pagina.js` 6,1 KB su 8), stile in `style.css`, aiuto in `07-aiuti.ts`. Invariati filtri, conteggi, ricerca, selezione, cestino, dettaglio e dati. `app.js` non cresce. Rischio: un nome di vista nuovo in `voci()` entra da solo anche nel menu, quindi nessuno.
8. **Accettazione**: `test/bib_pilota.py` (spento = 9 voci com'era; acceso = menu con 9 viste e stessi conteggi, filtro uguale, Esc, selezione, sezioni senza scorrere) + prova dal vivo a 360 / 768 / 1280 px.

**Stato D5.3 (03/12/2026): fatto come pilota, da provare sul telefono.**
- Con «Nuovo aspetto (prova)» le viste stanno nel menu sul titolo. A 360 px la lista parte a 126 px dall'alto, senza fila che scorre; a 768 e 1280 px non c'è più la colonna di 9 voci.
- Sezioni del libro accorciate a «File» e «Usato da» (prima «File e parti» e «Collegamenti»): a 360 px stanno tutte e 4.
- `test/bib_pilota.py`: 14 controlli, TUTTO OK, registrato in `test/tutti.sh`.

#### D5.4 — Appunti (scheda §6)
1. **Oggi non funziona perché** nell'editor dell'appunto (`src/07-appunti.ts`) la barra del testo ha 7 pulsanti (H · • · :: · ✨ · 🎙 · 👁 · ▾) e la barra della penna (`src/07-mano.ts`) ne ha 20 in una fila sola: 6 strumenti, 5 colori, annulla, ripeti, ⋯, dito e 4 strumenti dell'appunto. A 360 px la fila scorre di lato. `test/inventario.py` segnala «appunto-barra: 7» e «mano-barra: 20 azioni sorelle». Lista e vista Cornell sono già sotto soglia.
2. **Obiettivo dell'utente**: scrivere (a tastiera o a mano) senza cercare gli strumenti.
3. **Azione primaria**: scrivere. Barra del testo: restano H, •, ::, 👁 e ▾; «✨ Domande con l'AI» e «🎙 Lezione audio» vanno in cima al menu ▾, e il menu tocca gli stessi pulsanti di prima, che restano nascosti nella barra (li usa anche l'assistente vocale). Barra della penna a gruppi: 5 strumenti · un cerchio col colore attuale che apre i 5 colori · annulla/ripeti · ⋯ · dito · ✨ 📎 ⤢. «Tipo e spessore» si apre toccando di nuovo la penna, come già lazo e forme. 🎙 esce dalla barra della penna perché era tre volte (anche in ▾ e in ⋯). Nuovo aiuto «apstrumenti» in `ELENCO`, al primo appunto aperto.
4. **Stati**: vuoto, modelli di pagina invariati · caricamento: il chunk si carica all'apertura, prima la barra è quella di sempre · errore: avvisi invariati · completato: «salvato» e conteggio carte invariati.
5. **Movimento e suono**: solo i già comuni (menu `tendina`, pressione dei pulsanti). Nessun suono: scrivere non è un traguardo.
6. **Telefono / iPad / desktop**: a 360 px la barra della penna va a capo su 3 righe invece di scorrere; a 768 e 1280 px sta su 2. Barra chiusa (▾): strumento attivo, cerchio del colore, annulla e ripeti, come prima.
7. **File toccati**: chunk nuovo `src/su-richiesta/07-appuntipilota.ts` → `appunti-pilota.js` (1,5 KB su 2), caricato da `oggi-pilota` quando si apre un appunto; stile in `style.css`, aiuto in `07-aiuti.ts`, registrazione in `build.mjs`, `sw.js`, `test/prestazioni.py`. `07-appunti.ts` e `07-mano.ts` non cambiano, `app.js` non cresce. Rischio: un pulsante nuovo nella barra della penna entra nel gruppo giusto solo se sta tra i separatori già esistenti.
8. **Accettazione**: `test/appunti_pilota.py` (spento = 7 e 20 com'erano; acceso = 5 pulsanti, menu con ✨ e 🎙 che toccano gli stessi pulsanti, gruppi ≤ 5, niente scorrimento, colori, penna di nuovo, barra chiusa, testo invariato) + prova dal vivo a 360 / 768 / 1280 px.

**Stato D5.4 (03/12/2026): fatto come pilota, da provare sul telefono.**
- Sonda dal vivo a 360 e 1280 px: nessun avviso su lista, editor, penna e Cornell (prima 7 e 20).
- `test/appunti_pilota.py`: 16 controlli, TUTTO OK, registrato in `test/tutti.sh`.

#### D5.5 — Crea, Centro e Strumenti avanzati (scheda §6)
1. **Oggi non funziona perché** in Studio la barra delle sezioni ha 6 azioni (Ripassa · Piano · Corsi · Progressi · Crea · ⋯) in una fila che scorre: a 360 px «Crea» è tagliato e «⋯» è fuori vista. Il Centro (passo 1) mostra 11 impostazioni insieme e «Genera quiz in app» 10.
2. **Obiettivo dell'utente**: creare quiz, flashcard o appunti da un piano, un libro o un argomento senza cercare il pulsante.
3. **Azione primaria**: «Crea». Sale nella testata al posto del «+» del PC; le 4 sezioni restano nella barra, che non scorre più; «⋯» (Quiz creati, Importa da Drive, Sposta quiz importati, Strumenti avanzati) sta accanto. Nel Centro restano in vista materia, step e fonti; data, titolo, quantità di schede, tipo di materia e AI vanno in «Altre opzioni». In «Genera quiz in app» le 3 scelte di quantità vanno in una riga piegata che ne riassume i valori («Quantità: automatica, normale (cambia)»). Aiuti nuovi in `ELENCO`: «crea», «studioaltro», «altreopzioni».
4. **Stati**: vuoto e caricamento invariati · errore: avvisi invariati · completato: le proposte e i quiz creati restano dove erano.
5. **Movimento e suono**: solo i già comuni (menu `tendina`, apertura dei `details`). Nessun suono nuovo.
6. **Telefono / iPad / desktop**: a 360, 768 e 1280 px le 4 sezioni stanno senza scorrere, «⋯» e «Crea» sempre in vista.
7. **File toccati**: `07-oggipilota.ts` (sposta «Crea» e «⋯» nel disegno del pilota), `07-centroui.ts` e `07-codaquizui.ts` (sezioni piegate solo con `pilotaOn()`), `07-aiuti.ts`, `style.css`; `app.js` non cresce. `test/aiuti.py` ora cerca «Crea» ovunque (`.crea-btn`).
8. **Accettazione**: `test/crea_pilota.py` (spento = com'era; acceso = 4 sezioni senza scorrere a 360 e 1280, «⋯» e «Crea» in vista, menu con le 4 voci, Centro e Genera quiz ≤ 7 impostazioni in vista con gli stessi campi in tutto, sezioni piegate che si aprono, «?» che spiega «Crea» e «⋯») + sonda dal vivo a 360 / 768 / 1280 px.

**Stato D5.5 (03/12/2026): fatto come pilota, da provare sul telefono.**
- Sonda dal vivo: nessun avviso su Studio, Crea, Centro, Genera quiz e Quiz creati a 360 e 1280 px; a 768 la barra non scorre.
- `test/crea_pilota.py`: 18 controlli, TUTTO OK, registrato in `test/tutti.sh`.

#### D5.6 — Statistiche e Progressi (scheda §6)
1. **Oggi non funziona perché** Studio › Progressi › Statistiche (`vistaStatistiche` in `src/07-extra.ts`) è una colonna lunga di riquadri tutti aperti (tempo, padronanza, punti deboli, sotto-step deboli, sonno, poi una card per materia): per vedere come va una materia si scorre oltre gli approfondimenti. In cima non c'è un colpo d'occhio, e senza sessioni il grafico mostra 14 colonne grigie. Nessuna soglia superata (sonda e inventario puliti); Errori è già corto e resta com'è.
2. **Obiettivo dell'utente**: capire in un colpo d'occhio se sta andando bene e dove è indietro.
3. **Azione primaria**: leggere. In alto 3 tessere (lo stesso stile di Oggi): giorni di studio di fila (se oggi non hai ancora studiato la serie conta fino a ieri), confronto in % con i 7 giorni prima, schede fatte con barra. Le tessere portano al tempo di studio o alle materie. La colonna di oggi è segnata nel grafico. Padronanza, punti deboli, sotto-step deboli e sonno si piegano come in Oggi; tempo, «Materia più indietro» e materie restano aperti. Aiuto nuovo `progpiega` in `ELENCO`. Niente XP né punti.
4. **Stati**: vuoto: le tessere dicono «—» e «studia oggi», il grafico grigio sparisce e resta l'invito al timer · caricamento: il chunk arriva dopo il disegno, prima la pagina è quella di sempre · errore: senza rete resta la pagina di prima · completato: invariato.
5. **Movimento e suono**: freccia dei riquadri piegati (già di Oggi), bagliore `--neon-barra` sulla colonna di oggi in Vivace. Nessun suono: le statistiche non sono un traguardo.
6. **Telefono / iPad / desktop**: tessere in 3 colonne a tutte le misure (360, 768, 1280 px); nessuno scorrimento laterale.
7. **File toccati**: chunk nuovo `src/su-richiesta/07-progpilota.ts` → `prog-pilota.js` (1,2 KB su 2), caricato da `oggi-pilota` (ora 1,9 KB su 2) quando si apre Statistiche; stile in `style.css` (riusa `.og-tessera` e `.og-piega`), aiuto in `07-aiuti.ts`, registrazione in `build.mjs`, `sw.js`, `test/prestazioni.py`. `07-extra.ts` e i calcoli non cambiano, `app.js` non cresce.
8. **Accettazione**: `test/prog_pilota.py` (spento = com'era; vuoto senza numeri inventati né grafico grigio; 5 giorni di fila e −12% con sessioni di prova; colonna di oggi; riquadri piegati che si aprono senza titolo doppio e restano aperti; materie aperte; tessera che porta alle materie; Errori invariato; «?» con `progpiega`) + sonda dal vivo a 360 / 768 / 1280 px.

**Stato D5.6 (03/12/2026): fatto come pilota, da provare sul telefono.**
- Sonda dal vivo: nessun avviso a 360, 768 e 1280 px, prima e dopo.
- `test/prog_pilota.py`: 16 controlli, TUTTO OK, registrato in `test/tutti.sh`.

#### D5.7 — Impostazioni (scheda §6)
1. **Oggi non funziona perché** in Altro due sotto-pagine superano la soglia della regola menu + tutorial: «Studio e AI» mostra 10 impostazioni insieme (profilo, 3 tipi di materia, 4 numeri di studio, chiave AI e altri campi), «Calendario e notifiche» 15 (ogni categoria ha colore, nome e interruttore in vista, più la ✕). Pagina principale, Aspetto e Dati sono già sotto soglia (sonda a 360 / 768 / 1280 px).
2. **Obiettivo dell'utente**: trovare e cambiare un'impostazione senza leggere una parete di campi.
3. **Azione primaria**: in Studio e AI il profilo di studio e i numeri della sessione restano in vista; «Tipo di materia» e «Spiegazioni AI» si piegano (il titolo dice cosa c'è dentro: «3 materie», «chiave salvata / nessuna chiave»). In Calendario ogni categoria è una riga (barra colore, nome, «nascosta» se spenta) che apre un foglio con nome, colore, «Nel calendario» ed Elimina: sono gli stessi campi di prima, spostati, con gli stessi gestori. «+ Nuova categoria» resta in vista. Aiuti nuovi `setpiega` e `setcat` in `ELENCO`, mostrati al primo uso.
4. **Stati**: vuoto: senza categorie resta solo «+ Nuova categoria» · caricamento: il chunk arriva dopo il disegno, prima la pagina è quella di sempre · errore: senza rete resta la pagina di prima · completato: alla chiusura del foglio la lista si ridisegna col nome e lo stato nuovi.
5. **Movimento e suono**: freccia dei riquadri piegati (già di Oggi), suono `nav` del foglio (già esistente). Nessun suono nuovo.
6. **Telefono / iPad / desktop**: stessa struttura a 360, 768 e 1280 px; nessuno scorrimento laterale.
7. **File toccati**: chunk nuovo `src/su-richiesta/07-setpilota.ts` → `set-pilota.js` (1,0 KB su 2), caricato da `oggi-pilota` (1,9 KB su 2) quando si apre Altro › Studio e AI o Calendario; stile in `style.css` (riusa `.og-piega` e `.voce-lista`), aiuti in `07-aiuti.ts`, registrazione in `build.mjs`, `sw.js`, `test/prestazioni.py`. `08-viste.ts` non cambia, `app.js` non cresce.
8. **Accettazione**: `test/set_pilota.py` (spento = com'era; Studio e AI con 2 riquadri piegati e ≤ 7 impostazioni in vista; i riquadri si aprono e restano aperti; Calendario con una riga per categoria e ≤ 7 impostazioni; il foglio salva nome e visibilità; Elimina con conferma; «+ Nuova categoria» invariato; nessuno scorrimento laterale; Aspetto, Dati e la pagina di Altro invariati; fumetti `setpiega` e `setcat` al primo uso) + sonda dal vivo a 360 / 768 / 1280 px.

**Stato D5.7 (03/12/2026): fatto come pilota, da provare sul telefono.**
- Sonda dal vivo: prima 2 sotto-pagine oltre soglia a tutte le misure (10 e 15 impostazioni), dopo nessun avviso (5 e 3).
- `test/set_pilota.py`: 20 controlli, TUTTO OK, registrato in `test/tutti.sh`.

#### D5.8 — Resto emerso dal controllo iniziale (debito UX §5 di `REDESIGN-AUDIT.md`)
| # | Esito (03/12/2026) |
|---|---|
| U1 | Oggi a 360 px: misura con `checkVisibility`, l'ultima card finisce a 636 px e la barra comincia a 734. Non coperta. |
| U2 | Calendario pilota, fascia «tutto il giorno» in settimana: al massimo 2 chip alti 24 px per colonna + «+N» che apre il giorno (`07-calpilota.ts`, `test/cal_pilota.py` 19/19). Gli eventi brevi della griglia oraria restano alti in proporzione alla durata. |
| U3 | Nessun bersaglio sotto 24 px nelle schermate sonda, con pilota acceso e spento. |
| U4 | 9 dialoghi nativi sostituiti da `chiedi()`, che ora accetta un campo di testo (Biblioteca, Flashcard, Crea). I `prompt(` rimasti sono funzioni locali che costruiscono messaggi per l'AI. `test/dialoghi_testo.py` 9/9. |
| U5 | Con il pilota i segmenti di Studio sono 4 e il «⋯» resta nello schermo a 360 px. Il terzo livello (Schede/Syllabus/Tabelle/Esami) compare solo in Corsi e non scorre: resta. |
| U6 | «Prior./Raff.» diventano «N prioritarie · N raffinamento»; date leggibili («arretrato dal gio 3 dic», «Aggiornato: …»). Nessuna data ISO nelle schermate sonda. |
| U7 | Aspetto resta in «Personalizza» (decisione dell'audit); la regola menu + tutorial è già applicata in D5.7. |
| U8 | L'agenda è una lista di eventi: ogni riga è un controllo. Non si raggruppa. |
| U10 | Ospite: con il pilota «Inizia in 3 passi» diventa una carta come le altre, titoli dei passi in colore accento (`style.css`, blocco D4). La mascotte arriva in D6. |

### D6 — Mascotte e rifinitura
- **Mascotte originale**, nostra: carattere e 5–6 pose in SVG leggero. Le progettiamo insieme: ti propongo 3 concept di personaggio.
- **Ruolo centrale (decisione utente 03/12)**: è il punto da cui si coordina l'app, come la barra di ricerca di Oggi.
  - **Presente, in piccolo**, in Oggi, Calendario, Studio, Note, Quiz e Flashcard. È ridotta in ogni schermata per non disturbare lo studio.
  - **Toccandola le fai una domanda**, come a un'assistenza clienti e non come a un chatbot: dov'è un'impostazione, i tutorial, come funziona l'app. Risponde dall'indice delle impostazioni, dagli Aiuti (`ELENCO`) e dal manuale.
  - **Nei quiz** legge la domanda ad alta voce. Toccandola genera una spiegazione dettagliata (riusa «Spiegazione»).
  - Compare anche in onboarding, stati vuoti, completamento, errore di rete e pausa.
  - Sono direttive generali: i dettagli li riadattiamo insieme in D6.
- Rifinitura finale, verifica su Windows, iPad e telefono, poi rilascio.

---

## 5. Decisioni prese (03/12/2026, dopo D1)
1. **Direzione visiva: B «Vivace» con le luci di C.** Viola, verde lime per il giusto, serie magenta e tasti fisici. Da C prende la barra che si accende, la carta-ricompensa luminosa, il «+N» che si accende e le stelle ferme sullo sfondo.
2. **Livello di gioco (a)**: solo serie e «+N giorni». Niente XP per ora, finché non hanno un uso. Vite e monete escluse.
3. **Mascotte in D6**, con il ruolo centrale descritto in D6.
4. **Suoni accesi di default**, con un interruttore facile e ben visibile per spegnerli (Aspetto e menu del quiz).

---

## 6. Scheda di ogni area (formato fisso, 8 righe)
1. **Oggi non funziona perché** … (con riferimento al file)
2. **Obiettivo dell'utente** in una frase
3. **Azione primaria** · azioni secondarie (dove vanno: ⋯, foglio, Avanzate)
4. **Stati**: vuoto · caricamento · errore · completato
5. **Movimento e suono** usati (solo dal catalogo)
6. **Su telefono / iPad / desktop** cosa cambia
7. **File toccati** · logica che resta invariata · rischi
8. **Accettazione**: test automatici + controllo dal vivo

---

## 7. Rischi e come li teniamo sotto controllo

| Rischio | Contromisura |
|---|---|
| Sforare il tetto di `app.js` (~280 B di margine) | Componenti nuovi in chunk su richiesta. CSS inline nell'`index.html`. Ogni sessione misura il peso. |
| `style.css` che cresce ancora per strati | D2 pulisce prima di aggiungere. Metrica «hex fuori token» e numero di `@keyframes` che possono solo scendere. |
| Regressioni funzionali | Inventario automatico + suite (169) + E2E (~90) a ogni sessione. Nessun cambio di logica insieme all'UI. |
| Animazioni lente su iPad / batteria | Solo `transform`/`opacity`. Sfondo animato spento con «Riduci animazioni» e in risparmio energetico. |
| Suoni fastidiosi | Categorie, volume, antiripetizione, «Silenzioso» a un tocco. Mai suono senza feedback visivo. |
| Stile «copiato» da Gizmo | Ispirazione di tono e di meccaniche, asset e identità nostri. |
| Test E2E legati ai vecchi selettori | Selettori per `aria-label` (regola già in uso). Ogni test spostato viene ricollocato, mai indebolito. |

---

## 8. Strumenti per la Fase D
- `frontend-design` per le direzioni visive (D1);
- `agent-skills:frontend-ui-engineering` per componenti, accessibilità e stati (D2–D5);
- `design:accessibility-review` a fine di ogni area;
- `playwright-cli` per la verifica dal vivo e gli screenshot a 3 misure (sempre);
- `design:ux-copy` per i testi dei feedback e degli stati.

Esclusi:
- `21st:21st-ui`: è React, l'app non usa framework;
- `scroll-craft`: serve alle landing;
- Lottie / `text-to-lottie`: richiede una libreria, incompatibile con peso e CSP.
