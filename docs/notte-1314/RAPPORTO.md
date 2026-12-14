# Notte 13→14 dicembre 2026 · resoconto breve

Il resoconto completo, con foto, mockup navigabili e tabelle, è l'artefatto «Notte 13→14 dicembre · resoconto». Questo file ne tiene i punti nel repo.

## Fatto

1. **Redesign R13 A «Carta ed evidenziatore»**
   - Token chiari e scuri, pesi del carattere 400–600, componenti base.
   - Vivace ritirato.
   - Hex fuori dai token: da 53 a 43.
   - Allineamenti confermati dall'utente: 1, 2, 3, 4, 5, 7, 8, 9.
     - 2: righello del piano in Oggi.
     - 4: righello a tacche nel quiz.
     - 5: linguetta «p. N» ovunque.
2. **Chiave Claude (Anthropic)** in Altro › Studio e AI.
   - Modulo `src/su-richiesta/07-aiclaude.ts`.
   - Chiamata diretta all'API Messages, senza SDK perché CONSTRAINTS non ammette dipendenze.
   - Prova della chiave, scelta del modello, tetto di spesa giornaliero, contatore.
   - Cache dei prompt attiva.
   - Le chiavi gratuite (Groq, Gemini) restano in una riga chiusa e funzionano ancora come ripiego.
3. **Revisione dei sistemi AI**: `docs/notte-1314/mappa-sistemi-ai.md`.
4. **Mockup** in `design/notte-1314/`:
   - mascotte, con reazioni e animazioni;
   - effetti, sfondi e suoni (9 set WebAudio);
   - assistente: 17 schermate e 22 strumenti proposti.
5. **Prototipo della mascotte assistente**, dietro un interruttore spento di predefinito.
   - Modulo `src/su-richiesta/07-mascotte.ts`.
   - Compare in Oggi, Studio, Biblioteca, Altro e nel lettore PDF.
   - Chat scritta e microfono (Web Speech).
   - Guida dell'app nel prompt.
   - Azioni con conferma, tra cui quiz e flashcard sulla pagina aperta nel lettore.
   - Lezione passo passo.
   - Tenuta premuta: scorciatoie con `lungo()`.

## Decisioni prese di notte (da rivedere)

1. Opus 5.5 come modello predefinito, Sonnet 5.5 come revisore.
2. Tetto di spesa di 2 $ al giorno.
3. La chiave Claude non va mai su Drive.
4. Le chiavi gratuite sono nascoste ma funzionano ancora come ripiego.
5. Mascotte «Carta petrolio», disegno piatto.
6. Interruttore della mascotte nel riquadro Claude, spento di predefinito.
7. Tetto di `oggi-pilota.js` da 2 a 3 KB.
8. Tetto di `mascotte.js` a 7 KB.
9. Tetti di metriche_css e `any` non abbassati, perché stanno in CONSTRAINTS.

## Bloccati

- Prova con una chiave vera: nessuna spesa di notte.
- Evidenziatore nel lettore: il lettore disegna su canvas senza strato di testo, e `lettore.js` è a 64 byte dal tetto.
- Voci scaricabili (Piper, Kokoro): prima serve uno scouting.
- Abolizione del tutorial: la decisione spetta all'utente.
- Suoni: rinviati.
- Handoff, Drive e file di regole: non toccati.
- Merge e pubblicazione del sito: non fatti.

## Rossi che c'erano già prima

Verificati sul commit di partenza 3f53e74, oppure su 85f4c4f dove indicato:
- `e1_rotazione`, `rigenera_finestra`, `fonte_per_lotto`: motore quiz.
- `k14_stampa`: dipende dalla data.
- `prestazioni` è verde: `quiz-piano.js` misura 6,0 KB su 6 col metodo del test, mentre gzip -9 dà 6.156 B.
- `cricchetto_attese`: 21 attese vengono dalla `.venv` ignorata in `test/artifacts`, 1 c'era già.
