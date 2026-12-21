# Copertura di tre moduli: voce della lezione, Crea piano, ponte (21/12/2026)

SCOUT 18, proposta 12. Voce di C, approvata dall'utente via B nella versione ridotta: prima la mappa, poi solo i casi mancanti,
dentro i test che esistono già. Regola di B: ogni caso nuovo deve fallire su una mutazione voluta del codice.

## Perché la versione ridotta

Lo SCOUT 18 (appendice A5 §4) contava i test che *nominano* il file o l'oggetto globale. È un'euristica: misura le citazioni,
non i comportamenti provati. Esempio: `07-lezionevoce.ts` risultava «0 test sull'oggetto», ma `test/lezione_lettore.py` ne prova
quasi ogni funzione dal DOM, senza mai scrivere `LezioneVoce`. Una mappa vera parte dalle funzioni del modulo e cerca quale test le
esegue davvero; la prova che le esegue è una mutazione che fa fallire il test.

## Mappa (funzione del modulo → test che la prova)

### `src/su-richiesta/07-lezionevoce.ts` (esporta solo `aggancia`)

| Comportamento | Test |
|---|---|
| 🔊 acceso/spento, suono dell'host spento all'avvio (soundButton, onSound) | `lezione_lettore.py` A, `tasto_audio_host.py` |
| una lettura per concetto, righe t/p/q, niente «[p. N]», domande non lette | `lezione_lettore.py` B, `lezione_ascolta.py` B |
| barra a paragrafi, riga letta solo a riga finita (onLine, onPosition) | `lezione_lettore.py` C |
| evidenziatore fino all'ultima parola | `lezione_lettore.py` C bis |
| Pausa/Riprendi nella stessa frase (tts.pause/resume) | `lezione_lettore.py` D, `lezione_ascolta.py` G |
| velocità dal vivo (setRate) | `lezione_lettore.py` E, `lezione_ascolta.py` G |
| salto indietro/avanti, slider (tocco, frecce, trascinamento) | `lezione_lettore.py` F, I |
| fine lettura, «Avanti» → concetto dopo | `lezione_lettore.py` G, `lezione_ascolta.py` F |
| rispiegazione letta | `lezione_rispiega_voce.py` |
| 360 px, ≤ 5 azioni | `lezione_lettore.py` H |
| **nuovo** permesso negato (`not_granted`): si spegne da sé, la lezione resta usabile | `lezione_lettore.py` J1 |
| **nuovo** voce di Claude assente → voce del sistema | `lezione_lettore.py` J2 |

### `src/su-richiesta/07-pianocrea.ts` (modulo «Crea piano», `PianiAI.apri`)

| Comportamento | Test |
|---|---|
| più materie, programma da file, bozza, scala dei gradini | `p156_wizard.py` |
| creazione → Ricalcola senza cambi = stesso piano | `ricalcola_esame.py` (via `Pianificatore`, senza il modulo) |
| «Ordine» nel Ricalcola di un piano esistente | `ricalcola_ordine.py` |
| **nuovo** dal modulo vero: «Ordine» scelto → piano con quella logica → Ricalcola identico | `ricalcola_esame.py` E |
| **nuovo** errore a metà del calcolo → «Piano non creato: …», nessun piano, modulo aperto | `ricalcola_esame.py` E errore |

### `src/su-richiesta/07-ponte.ts`

| Comportamento | Test |
|---|---|
| PWA → artefatto (forse, versoPwa), giri andata e ritorno, lapidi | `ponte_dati.py` A–C |
| artefatto → PWA (daClaude, unisci), `uniti`, pulizia nel cestino | `ponte_dati.py` H |
| formato, parti, indice | `ponte.mjs` |
| **escluso** parti di una serie diversa dall'indice (due scrittori) | nessuno: scenario passato ad A (proposta 5, sotto) |

## Mutazioni usate (ogni caso nuovo, più il percorso del ponte già coperto)

Procedura: mutazione nel sorgente → `node build.mjs` (e `node build-artefatto.mjs` per i test sull'artefatto) → test → sorgente
ripristinato. Attenzione: `build-artefatto.mjs` copia `dist/`; senza `build.mjs` prima la mutazione non entra nella build.

| Id | Mutazione | Test | Esito |
|---|---|---|---|
| M-a1 | `07-lezionevoce.ts`: tolto il ramo `not_granted` (`tts = null; accendi(false)`) | `lezione_lettore.py` J1 | rosso (attesa scaduta: l'ascolto non si spegne) |
| M-a2 | `07-lezionevoce.ts`: voce del sistema muta (`VoceStudio.dici` tolto) | `lezione_lettore.py` J2 | rosso |
| M-b1 | `07-pianocrea.ts:192`: `logica` non passata ai vincoli | `ricalcola_esame.py` E | rosso (logica None) |
| M-b2 | `07-pianocrea.ts`: `catch` senza messaggio | `ricalcola_esame.py` E errore | rosso |
| M-c1 | `07-ponte.ts` daClaude: `unisci([])` invece dei record di Claude | `ponte_dati.py` H | rosso |

Due falsi verdi trovati e corretti con questo metodo: M-a1 «verde» perché la mutazione non arrivava nella build dell'artefatto
(procedura); M-b1 verde perché il test leggeva il piano con `updatedAt` più alto, non quello appena creato (ora: differenza di id),
e perché senza AI «Ordine» vale sempre «corso» (ora: AI finta e «Prima i prerequisiti»).

## Scenario per A (proposta 5): ponte con due scrittori

- **Dati:** due PWA (iPad, iPhone) sullo stesso account; ognuna legge `pos` dall'indice `ponte/dati.p1.json` e scrive nel buffer
  opposto `dati.a|b.pN.json`, poi l'indice (`07-ponte.ts:44-56`).
- **Passi:** A legge l'indice (pos = a) → B legge l'indice (pos = a) → A scrive le parti `b` della serie S1 → B scrive le parti `b`
  della serie S2 (sovrascrive) → B scrive l'indice (S2) → A scrive l'indice (S1, arrivato per ultimo).
- **Oggi:** indice S1, parti S2. L'artefatto (`07-ponte.ts:78-85`) riprova una volta e mostra «La PWA sta aggiornando»; resta così
  finché una delle due PWA non cambia dati (`firma === s.firma` → «uguale», `:49`). L'errore va solo in `console.warn` (`:182`).
- **Atteso dopo la correzione:** dopo le parti la PWA rilegge l'indice e riscrive se `pos` o `serie` sono cambiati (≤ 3 giri);
  l'artefatto legge una serie coerente entro un giro; lo stato si vede nella riga del ponte.
- **Test rosso → verde:** in `ponte_dati.py`, due contesti PWA con lo stesso Drive finto e l'ordine di scrittura forzato come sopra.
