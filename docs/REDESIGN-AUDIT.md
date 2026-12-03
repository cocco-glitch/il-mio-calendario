# Fase D0 — Audit del redesign

03/12/2026 · versione dell'app 0.71.0 · base per le fasi D1–D6 di [REDESIGN-PIANO.md](REDESIGN-PIANO.md).

Ogni voce porta un'etichetta:
- **[V]** fatto verificato: misura, screenshot o codice;
- **[I]** ipotesi da confermare con te;
- **[P]** proposta.

## 0. Strumenti nuovi di questa fase
- **`test/inventario.py`** apre l'app con la data fissata al 03/12/2026. Percorre:
  - 8 schede e 4 viste del calendario, a 360 e 1280 px;
  - 4 sotto-pagine di Altro;
  - i menu «⋯»;
  - la sessione quiz (domanda e dopo la scelta).

  Salva ogni controllo visibile con il suo nome accessibile.
- **`docs/inventario-controlli.json`** è il riferimento: **33 schermate, 891 controlli**.

  Il test, aggiunto a `test/tutti.sh`, fallisce se un controllo del riferimento sparisce. Il riferimento si rigenera (`--aggiorna`) solo dopo un cambio approvato. Nei nomi le cifre sono normalizzate, così contatori e date non rendono il test instabile.
- Il dettaglio completo (tipo, classe, misure) è in `test/artifacts/inventario-completo.json`, non versionato. Gli screenshot a 360 px sono in `test/artifacts/d0/`.

## 1. Mappa delle aree

| Area | Viste / file principali | Controlli a 360 px [V] |
|---|---|---|
| Navigazione | barra delle 6 schede, testata, `09-main.ts` (`disegna`, `transizione`) | 6 schede + 2–3 icone in testata |
| Oggi | `vistaOggi` (`08-viste.ts`), `07-pianiai.ts` | 16 |
| Calendario | giorno / settimana / mese / agenda (`08-viste.ts`, `06-gcal.ts`) | 10 / 22 / 47 / 188 |
| Studio | `07-studio.ts` (Ripassa, Piano, Corsi, Progressi; Schede, Syllabus, Tabelle, Esami) | 23 + menu «⋯» da 4 voci |
| Quiz | `07-quizapp.ts`, `su-richiesta/07-quizsessione.ts`, `07-finequiz*`, `07-risultatoquiz` | 29 nella sessione |
| Flashcard | `07-carte*.ts` | — (aperte da Studio) |
| Biblioteca | chunk `biblioteca*.js` | 9 |
| Appunti | `07-appunti.ts`, `07-mano.ts` | 5 |
| Crea | chunk `crea.js` (Fase C) | foglio a 2 passi |
| Altro | Promemoria, Note e 4 gruppi di impostazioni | 7; Aspetto 72, Studio e AI 34, Calendario 23, Dati 5 |
| Cerca | `vistaCerca` | 2 |

## 2. Flussi principali e dove si inceppano
1. **Oggi → Inizia → sessione → quiz → correzione → ripasso.**
   - È il flusso centrale e funziona.
   - Nella card «Adesso» ci sono 3 azioni sullo stesso piano visivo: Inizia, Altra durata, Preparazione [V].
   - Il testo usa gergo e date grezze: «arretrato dal 2026-11-11», «verifiche di concetto/giorno: 0» [V].
2. **Studio → Corsi → step → schede → quiz.**
   - Ci sono 3 livelli di schede uno sopra l'altro: Ripassa/Piano/Corsi/Progressi, poi Schede/Syllabus/Tabelle/Esami, poi il selettore di step [V].
   - A 360 px il «⋯ Altre azioni» esce dallo schermo, a destra di «＋ Crea» [V].
3. **Quiz (pilota).** Analisi completa al §4.
4. **Crea → cosa → fonte → generazione.** È stato semplificato nella Fase C e va solo rivestito con il nuovo stile.
5. **Biblioteca → libro → pagina → quiz o appunti.** L'audit fine si fa in D5 [I].
6. **Calendario → evento → completamento.** Le viste settimana e giorno hanno bersagli bassi (§5) [V].

## 3. Componenti riusabili esistenti
`foglio()` e `tendina()` (`04-componenti.ts`), `voce-lista`, `chip`, `btn` / `btn-testo` / `btn-ico`, `fab`, `icona()` (SVG), `avviso()` (toast con «annulla»), `visore()` (schermo intero), `lungo()` (pressione lunga), View Transitions tra schede con il verso, onda al tocco, sfondo a puntini «vivo/fermo», `Tocco.clic` (clic sintetizzato), `Aiuti` (suggerimenti contestuali).

Sono una buona base: **[P]** il design system li riveste e unifica, non li sostituisce.

## 4. Il Quiz oggi (360 × 780) [V]
Screenshot: `test/artifacts/d0/360-quiz-domanda.png`, `360-quiz-risposta.png`.

**Cosa funziona già:**
- barra di progresso a segmenti;
- livello e tipo della domanda;
- risposte grandi con lettera;
- giusta in verde con «Risposta corretta»;
- riquadro «Padronanza» che spiega l'effetto sul ripasso;
- correzione passo-passo;
- toast «tocca per annullare»;
- certezza con i tasti 1–3.

**Problemi, in ordine di gravità:**
1. **Le risposte partono sotto la piega.** Prima ci sono la domanda, 3 chip (Suggerimento, Spiegazione, Modifica) e 3 chip di certezza impilati in verticale. A 780 px di altezza si vedono 2 risposte su 5.
2. **14 chip di strumenti** in una riga che scorre in orizzontale: Calcolo, Note, Tempo, Domande, Segna, Schermo pulito, Lettura, Rivedi dubbi, Contrassegnate, Evidenzia, Togli evidenziazioni, Segnala, Libro, Cambia modalità. Il testo è tagliato a metà («Domande · 2 da»).
3. **«Domanda 1 di 2 · Allenamento neuro · Punteggio 0»** va a capo male, con i numeri isolati su una riga.
4. **Dopo la risposta il toast copre il pulsante «Avanti».**
5. **La festa per la risposta giusta è muta**: niente movimento e niente suono. Il guadagno è espresso come «×1,25», astratto: **[P]** diventa «+N giorni» usando l'intervallo FSRS.
6. «Modifica» (uno strumento da autore) sta allo stesso livello di «Suggerimento» [V]. **[P]** va nel menu «⋯».
7. La certezza è richiesta prima della risposta, ma visivamente sembra opzionale [I].

**Bersaglio [P] per D3**, nella prima schermata a 360 × 780:
- **Testata compatta**: Chiudi, barra di progresso, «1/12», pillola della serie e un solo «⋯» che contiene tutti gli strumenti. Calcolo e Note restano come icone fisse (decisione del 03/12).
- **Corpo**: livello, domanda e risposte, tutte visibili.
- **Certezza** in una riga a segmenti (3 parti) subito sopra le risposte.
- Suggerimento e Spiegazione come 2 icone con etichetta in una riga sola.
- **Dopo la risposta**: carta-ricompensa che sale dal basso, con «+N giorni», serie e «Avanti» dentro la carta. Il toast «annulla» va sopra la carta, non sopra il pulsante.

## 5. Debito UX trasversale [V]
| # | Problema | Dove | Gravità |
|---|---|---|---|
| U1 | La barra delle schede fluttuante copre l'ultima card (il testo sotto si legge in trasparenza) | Oggi, Studio | alta |
| U2 | Bersagli sotto 24 px: eventi alti 15–17 px | Calendario settimana/giorno (8 casi per misura) | alta |
| U3 | Slider «Volume del tap» alto 16 px; summary «Altri fornitori AI» alto 23 px | Altro › Aspetto / Studio e AI | media |
| U4 | 17 `prompt()` / `confirm()` / `alert()` nativi: stile di sistema, rompono l'esperienza su iPad | vari, es. «Le scrivo io» in Crea | media |
| U5 | 3 livelli di schede in Studio; il «⋯» fuori dallo schermo a 360 px | Studio | media |
| U6 | Date ISO e gergo tecnico nei testi | Oggi, Studio («Prior. 0/14 · Raff. 0/5») | media |
| U7 | Aspetto ha 72 controlli in una pagina | Altro › Aspetto | bassa (resta in «Personalizza») |
| U8 | L'agenda ha 188 controlli in una lista sola | Calendario agenda | bassa [I]: va valutato se serve raggrupparli |

## 6. Debito visivo e CSS [V]
`public/style.css`: 101 392 B. `quiz-sessione.css`: 5 850 B, inline nell'`index.html`.

| Misura | Oggi | Obiettivo D2 [P] |
|---|---|---|
| Colori hex fuori dai token (CONSTRAINTS) | 99 | ≤ 40, e non risale |
| Colori hex nei file TS | 87 | solo dati utente (categorie, materie) |
| `style: {…}` inline nei TS | 142 | in calo: le misure dinamiche restano |
| Durate di animazione diverse | 29 | 4 token (istantaneo 100 ms, breve 180, medio 280, festa 600–900) |
| Curve `cubic-bezier` diverse | 5, più `--molla` / `--dolce` | 3 token |
| Raggi diversi | 27 (10, 11, 12, 14, 18 px…) | 4 token più pillola e cerchio |
| `font-size` diversi | 30 | scala di 7 passi |
| `box-shadow` diverse | 30 | 3 livelli di elevazione |
| `z-index` | 12 valori, da −1 a 9999 | 6 livelli con nome |
| `@keyframes` | 28, di cui doppi `su`, `spunta`, `appare` | nessun doppione |
| `!important` | 19 | non sale |
| Blocchi `:root` / tema | 42 | un blocco base più le varianti di tema |

**Peso** [V]: `app.js` è a 313 066 B gzip su un tetto di 313 344. Tutto il nuovo comportamento va in CSS o in chunk su richiesta (§7 del piano).

## 7. Suono, tatto e movimento oggi [V]
- **Suono**: c'è solo `Tocco.clic`, chiamato in 9 punti. Le impostazioni sono `suono` e `volumeTap`. Mancano suoni per giusto/sbagliato, traguardi, apertura e chiusura.
- **Tatto**: `navigator.vibrate` è sparso in 5 file, senza un punto unico. Su iPhone e iPad non esiste.
- **Movimento**:
  - l'interruttore `data-animazioni` e `prefers-reduced-motion` sono già rispettati;
  - le View Transitions sono usate solo tra le schede;
  - i fogli entrano con animazioni CSS proprie, ognuna con durata diversa.

## 8. Rischi per le fasi successive
- **Test E2E legati ai testi dei pulsanti.** Quando un'azione finisce nel «⋯» il test va ricollocato (com'è successo con `importadrive` nella Fase C). L'inventario segnala subito cosa si è spostato.
- **`style.css` a strati.** Toccare un token può cambiare 3 strati insieme. In D2 si consolida prima e si ridisegna poi, con screenshot prima/dopo.
- **Personalizzazioni.** I 9 accenti e i 4 font devono restare leggibili con ogni nuovo componente: `test/aspetto.py` controlla già il contrasto, e va esteso ai componenti nuovi.

## 9. Cosa propongo per D1 [P]
Le 3 direzioni (A «Studio calmo», B «Vivace», C «Notte di studio») si applicano alle due schermate più importanti: **Quiz (domanda + risposta giusta)** e **Oggi**. Ciascuna si mostra a 360 px in tema chiaro e scuro, con la struttura bersaglio del §4, così confronti lo stile e la nuova disposizione insieme.
