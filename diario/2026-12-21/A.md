# A — 21/12/2026 (scritto da B per A, regola 1)

## Brief L-B (B → A, 08:57Z), parola per parola

B → A. Brief completo di L-B. PRIMA del /clear salvalo parola per parola nel tuo diario (claude/diario-notte, diario/2026-12-21/A.md), così dopo il /clear lo rileggi da lì.
L-B, da main 60bead5, una voce, ramo claude/fervent-rubin-eg8l0r.
Regola dell'utente: nella PWA (!IN_ARTEFATTO) una lezione creata in Claude resta identica, con o senza chiave AI. Concetti, schermate, testo per livello, domande (q, opts, giusta, spieg, perche), varianti, ripara e figure non cambiano mai. Variabili solo: (a) la spiegazione dopo un errore, dalle API gratuite; (b) le richieste libere in app.
1. In PWA non si chiamano dividiAI (07-lezione.ts:147/528), genera (:236 da :483/:488/:493), generaDomande (:272) e lunghe (:285). Se manca una schermata, un livello o le domande: «Da completare in Claude». Livello e «ricomincia» solo da altri o da testo già salvati. La PWA non crea più lezioni dal libro: approvato dall'utente.
2. Tasto «Lezione con Wind / Riprendi» visibile anche senza chiave, se c'è una lezione salvata (07-fontistudioui.ts:234).
3. Rispiega in PWA (ripara :311): EFFIMERA. Il testo vive in una Map in memoria per la sessione. NON scrive d.ripara/d.rmod e NON inserisce la variante in sc.domande (:317-318). Prompt senza la parte variante. carattereWind sì (:305); Locale.fedele agganciato come in Claude (verifica dove).
4. Giudizio dei «Perché…?» (giudica :291 → d.giudizio :460): resta salvato e sincronizzato come STATO della risposta dello studente, come gli esiti. È ammesso anche in PWA ed è ESCLUSO dall'impronta.
5. Test nuovo test/lezione_invarianza.py, rosso→verde. Impronta sha-256 del contenuto canonico: per schermata concetto, pagine, testo per livello (testo + altri normalizzati: metti :218 scambia i campi), domande q/opts/giusta/spieg/perche, varianti, ripara, figure. FUORI dall'impronta: pos, livello corrente, esiti, scelta, risposta, giudizio, inviati. Casi: PWA senza chiave e con AI finta; errore → rispiega (1 chiamata, conteggio); salvataggio; Stato.unisci con copia remota; riapertura → rispiega sparita; tasto visibile senza chiave; schermata vuota → «Da completare in Claude» senza chiamate AI. In Claude (IN_ARTEFATTO) il comportamento NON cambia: aggiungi un caso che lo prova.
6. Tetti: lezione.js a 14 KB. ATTENZIONE: il ramo (R) di C (claude/lezione-redesign) l'ha già portato a 14 KB, lezione-voce.js a 5 KB, e tocca 07-lezione.ts. Se (R) entra prima di te, unisci main; il tetto c'è già.
7. Stima approvata 2,5–3 h. Fine voce come sempre: CI con dispatch, messaggio con hash.

## Stato al 21/12 09:00Z
- main = 60bead5 (L-A su main). Ultime voci di A su main: V1 (eSpeak via), data d'esame alla creazione, L-A.
- Piper archiviato; pagina di prova online in /prova-piper/ (commit 8f9dc64a, ripristinata in f91b8c2).

- 13:20Z stato L-B su main ba239ab (aafac14 + 674c5c2, con il pre-push di C). lezione_invarianza 20 FAIL → 53/53. Artefatto 1797859209-4792. Prossima voce: Locale.fedele (stima 1 h 10), poi i 4 allineamenti L-B (~1,5 h), poi 2 → 5 → 7 → 8 → piccolo (2 h ±30) → quiz in orizzontale.

- 15:30Z stato Locale.fedele + allineamenti L-B su main 107b00f (merge 67fbec9). Artefatto 1797866596-dac3.
- 15:30Z voce PROPOSTA 2 (approvata dall utente, stima A 1 h 15): lezione senza battute. 07-ia.ts:913-937 (righe 921 Amichevole, 929 Ironico, 936 «Fallo sentire»). Con lezione=true restano lessico, ritmo e analogie solo se spiegano il come/perché del meccanismo; battute, aneddoti e rassicurazioni restano in chat, rispiegazione e fine lezione. *Paragone: …* invariato (Locale.fedele). Test sul prompt lezione vs chat per i 5 caratteri, rosso su main → verde; parte a 0 token del banco_carattere. Ramo nuovo da 107b00f.
- Coda dopo: 5 ponte (scenario in docs/architettura/copertura-tre-moduli.md) → 7 Misto → 8 lapidi → piccolo (2 h ±30) → quiz in orizzontale.
- 16:20Z stato proposta 2 su main 33f1261. Artefatto 1797869832-1873.
- 16:49Z fatto proposta 5 (ponte con due scrittori), f2c6212, CI verde. 33 min contro una stima di 2,5–3,5 h.
- 17:12Z stato proposta 5 su main 9fb1b35 (merge sopra 568ab57, L-C di C). Artefatto 1797873146-41c8.
- 17:12Z voce PROPOSTA 7 (Misto): stima prima di partire. Da aggiungere: test W6 (prima scrittura di due dispositivi senza file nel ponte) se ≤ 20 min.
- Coda dopo: 8 lapidi → piccolo (2 h ±30) → quiz in orizzontale.
- 17:40Z P7 + W6 verificati (ricalcola_ordine 3 FAIL prima), in integrazione 92a7fc1. Blocco: 8 lapidi → piccolo → quiz in orizzontale, da claude/integrazione-21-12.
- 21:20Z P8 lapidi magre + Riepilogo.conta in integrazione 9574489 (merge di 44288d2). In corso: `piccolo` (strada (a), patch 15/12), E1 max 45', u210_cors max 15'. Poi quiz in orizzontale.
- 23:29Z fatto (scritto da B) · notte, ramo claude/fervent-rubin-eg8l0r = 20548d0, da 610f681, NON su main. CI 50924952013 in corso.
  - 35bccd4 quiz 844×390 con figura: domanda intera in vista prima di rispondere (era 0%), poi figura (62%), etichette in fondo. 360×780 identico. Verificato da B: controllo L rosso su 610f681, verde sul ramo. Non misurata: domanda lunga CON figura.
  - 20548d0 «Errori»: primo disegno 53 → 38 ms di CPU (mediana, 20 giri alternati). Riusa content-visibility, tolto nella v0.80.2 perché la lista saltava: qui dura 2 fotogrammi e solo entrando in Studio. scorrimento_ridisegno verde da B. Il lavoro è rimandato, non eliminato.
- 23:29Z da decidere al mattino · unire questi due commit; «sequenza» e «abbinamento»: bozza di circa 12 righe CSS (non esiste nessuna regola per .qz-seq e .qz-abb), foto oggi/bozza nella sessione A.
