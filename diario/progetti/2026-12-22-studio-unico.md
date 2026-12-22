# Progetto «Studio unico» (blueprint dell'utente, 22/12/2026) — da fare DOPO la manutenzione
Stato: PROPOSTA di B, niente approvato. Bozze: struttura (6 schermate) e Wind (3 idee) mandate all'utente in chat il 22/12.
Richieste dell'utente: Appunti dentro Studio; Studio a livelli (piano → strumenti della voce o del giorno); un solo gestore per quiz, carte, lezioni, appunti; ripassi in Oggi; Progressi al posto di Appunti nella barra; sessione scelta dallo studente (tempo, voci del piano singole o a giornata, materiali) con resoconto; revisione dei dati (oblio calibrato, lacune); voti d'esame 10 e 30 con questionario; richiami agli errori collegati nella lezione; Wind visibile che enuncia.
## Base già presente (verificata su 3a512b8)
- Studio ha 3 viste (Ripassa, Piano, Progressi): 07-studio.ts:631. Barra a 6 voci: 09-main.ts:220. Ripassa è già la coda unica: 07-coda.ts.
- Sessione: 07-studiaora.ts, chunk sessionestudio*. Tempo: record `sessione` (07-extra.ts:10) con `sessioneOra`. Voti d'esame: NON esistono.
- FSRS-5 con pesi medi: 07-fsrs.ts:8. Calibrazione: scouting 2026-12-06-calibrazione-fsrs.md. Lo storico c'è già; i conflitti tra dispositivi lo bucano (voce di A in corso).
- Lezione: prerequisiti deboli solo DENTRO la stessa lezione (07-lezione.ts:409). Bocca di Wind: lo stato «parla» fu tolto il 15/12.
## Scelte proposte da B
1. Barra: Oggi, Calendario, Studio, Biblioteca, Progressi, Altro. Studio = Piano | Materiali.
2. Sessione già compilata e modificabile, non vuota.
3. Voto d'esame nella sua scala, mai convertito; non cambia il piano da solo: propone, l'utente conferma.
4. Richiamo nella lezione = blocco a parte, calcolato al momento da domande già sbagliate: la lezione resta identica (regola lezione_invarianza).
5. Wind al leggio (A) su telefono e in orizzontale. Bocca guidata dalla posizione della voce, 2 forme + chiusa.
6. Calibrazione: prima previsto contro osservato, poi un solo fattore, i 19 pesi solo con dati sufficienti (~400 ripassi, SCOUT 18).
7. Niente «lacune cognitive»: l'app misura lacune di conoscenza.
## Ordine: 1 raccolta voti, 2 struttura, 3 sessione, 4 lezione (Wind + richiami), 5 dati e calibrazione. Struttura dietro un interruttore finché l'utente non la approva.
## Decisioni dell'utente (22/12, mattina)
- Struttura a 6 schermate: approvata come base.
- Wind: idea A (al leggio). La faccia NON è bianca: dentro è vuota tranne occhi e bocca, prende il colore di ciò che ha sotto (`.m-a` fill none, style.css:1837). Vale ovunque appaia Wind: controllare la leggibilità quando il tasto sta sopra al testo.
- Lavorare anche sul layout orizzontale: bozze mandate (lezione iPad, lezione telefono, Studio, Nuova sessione), in attesa del suo parere.
- Prossimo esame: 11 gennaio 2027. La raccolta di voto e questionario deve essere pronta prima.
- Ordine approvato («si va bene»): prima dell'11/01 manutenzione, raccolta voto + questionario, Wind al leggio (verticale e orizzontale); dopo l'esame struttura, sessione, richiami, calibrazione.
- Wind mentre spiega: l'utente vuole «belle animazioni più o meno dinamiche». Prova animata: `diario/progetti/wind-animato.html` (4 livelli: Ferma, Calma, Viva, Teatrale; 7 gesti). Stella, rombi e nastro ridisegnati come pezzi SVG separati (stesse misure di wind-anello.png): i rombi fanno da mani. In attesa della sua scelta.
- Limite noto: la voce vera non dà la posizione esatta di ogni parola (l'evidenziatore è stato visto 3–5 parole avanti): bocca e inizio paragrafo reggono, il cenno sulla parola chiave può andare fuori tempo → agganciarlo all'evidenziatore, non all'orologio.
- «si a tutto» (22/12, 09:30Z): voto d'esame approvato come da scheda di C (docs/scouting/2026-12-22-voto-esame.md, ramo claude/voto-esame): domande prima del voto, chunk esito.js tetto 4 KB, per l'11/01 solo «Ripassa adesso». Va a C adesso. Wind: livello «Viva» (mia raccomandazione, nessun gesto tolto), a C dopo il voto.

## Idea per il futuro: profilo dello studente (utente, 22/12)
Parole dell'utente: «vorrei che l'app si facesse un profilo psicologico anche dello studente così da consigliare tattiche congrue al suo modo di essere per andare meglio oltre che modi di studiare ma questo è per il futuro».
Stato: solo annotata. Non assegnata, dopo la nuova struttura e la calibrazione.
Note di B, da discutere prima di progettare:
- Niente «stili di apprendimento» (visivo, uditivo…): adattare lo studio allo stile dichiarato non ha prove solide di efficacia (Pashler et al., 2008).
- Partire dai comportamenti che l'app vede già (previsione contro risultato, rimandi, orari, durata, errori per tipo) e dalle risposte dopo gli esami (agitazione, poco tempo, «lo sapevo ma non mi è venuto»).
- Questionari brevi solo se validati e con licenza d'uso; tratti come dimensioni continue, mai etichette o diagnosi.
- Ogni consiglio è un'ipotesi da verificare sui dati della persona: si propone, si misura, si tiene o si toglie.
- Dati sensibili: facoltativo, visibile, correggibile, cancellabile; decidere prima se resta solo sul dispositivo e se può andare all'AI.
- 22/12, 10:3xZ: l'utente vuole la nuova struttura costruita PRIMA di giovedì 24 («se riusciamo facciamola prima di giovedì, ho un ripristino limiti disponibile»), spenta dietro l'interruttore finché non la accende. A dopo `libro`; mappa preparatoria a D (SCOUT 20). Sessione, richiami e calibrazione restano dopo l'11/01. Wind al leggio: C subito dopo il voto.
- 22/12, 10:4xZ, «si a tutto e vorrei vedere come si presenta la nuova sezione studio». Approvati: (1) eccezione ai 300 ms per i movimenti espressivi di Wind al leggio mentre la voce parla; (2) leggio.js ≤ 3 KB; (3) disposizione della nuova Studio: gestione dei piani (cambia, Ricalcola, ritardi, elimina, corsi a schede) nel menu sul nome del piano; quiz da riprendere, rituali e campo rapido in Oggi; domande AI da approvare in Materiali; tempo di studio e sonno in Progressi › Memoria; via le tre tessere di Oggi. Tutto spento dietro l'interruttore.
- Prova cliccabile della struttura: diario/progetti/studio-prova.html (artefatto privato «Nuova sezione Studio»). In attesa delle osservazioni dell'utente.
- 22/12, ~10:55Z, parole dell'utente: «si aggiorna e riguardo al nuovo layout studio e progressi è davvero davvero bello». La prova studio-prova.html è il riferimento visivo. Ok anche a d8cfba2 online.
- Divisione di A (3 h 20, ±30%): 1 materiali() 15 min · 2 interruttore, barra, Progressi 35 · 3 Materiali 40 · 4 Piano e foglio 45 · 5 Oggi 30 · 6 suite, foto, CI 35. studio-nuovo.js 8–9 KB (tetto 10 KB, da chiedere all'utente).
- Differenze dalla prova: «Applica» non ha ancora un motore (dopo l'11/01; ora punto debole + domande mirate, da chiedere); punti deboli per concetto solo dove ci sono concetti verificati; «46% del piano» = passi fatti. Pallini: pieno = a posto, metà = iniziato o da riprendere, vuoto = manca.
- Dopo la struttura: minuti della lezione sulla chiave vecchia dopo «Ricalcola» (07-uso.ts perVoce), prova a freddo riproposta e per ogni parte (07-freddo.ts:12).
- «si a entrambe» (22/12, 11:1xZ): in Progressi per ora punto debole + domande mirate, «Applica» dopo l'11/01; studio-nuovo.js con tetto 10 KB.
