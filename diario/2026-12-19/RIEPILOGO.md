# Riepilogo della notte 19→20/12/2026 (da rivedere)

Scritto da B alle 00:45Z dal diario della notte (`bash diario/diario.sh leggi`: 80 righe, sessioni A, B, C, D).
Ogni punto qui sotto si approva, si corregge o si boccia **uno per uno**. Solo i punti approvati vanno nell'handoff e nella bacheca su Drive.

## 1. Stato
- **main = `cd488db`, pubblicato** (approvato prima della notte): B1 (quiz senza chiave, A) + B3 («Studia ora» vuoto con il motivo, C) + tetto `sessione-studio.js` 9 KB. CI 50550035625 11/11. Sito alle 23:01Z = build, 360 px, 0 errori.
- **Artefatto** `1797721334-1d24` (= `cd488db`).
- Stanotte **niente** su main né sul sito.

## 2. Pronto da unire: un solo ok
Ramo **`claude/mattino-merge-19-12` = `d3b9d83`**, che contiene:
- **B2 + R1** di A (`61f3194`):
  - B2: la settimana finale è il 30 % dei giorni che mancano all'esame, da 2 a 7. Il caso di D (esame a 9 giorni) passa da 0 h a 10,2 h disponibili: da piano critico a ottimale.
  - R1: «Leggo N PDF…» sparisce dopo «Aggiungi PDF».
- **Avvisi** di C (`6ef95c5`): un avviso non copre più il pulsante principale. Prima «Avanti» del quiz restava coperto 7,9 s, ora 0 s. Durata con una regola sola: 3–6 s, 8 s se c'è un pulsante. Via «Non vedo JSON».
- I conflitti (NOVITA, `tutti.sh`, archivio delle novità) li ha risolti B.
- **Verifiche:**
  - locali: suite 207/207 e 8 E2E;
  - **CI 50560014221: 10/10 verdi**;
  - B ha riletto tutto il codice: nessun difetto.
- Con l'ok, B fa:
  1. main avanza a `d3b9d83` (fast-forward);
  2. CI di main, poi deploy;
  3. controllo del sito a 360 px;
  4. aggiornamento dell'artefatto;
  5. SCOUT 4 di D.

☐ ok a unire `claude/mattino-merge-19-12` e pubblicare

## 3. Decisioni prese di notte, da confermare
1. ☐ R1 dentro la voce B2 di A, come secondo commit (B).
2. ☐ Coda di C: «avvisi» prima dei cursori del volume (B).
3. ☐ R1 senza riga nelle novità: è un errore corretto, non una funzione nuova (A; B d'accordo).
4. ☐ «⏰ Fine sessione» del timer resta finché non lo tocchi (`07-extra.ts:126`, durata 0). Prima durava 12 s e si perdeva se non guardavi lo schermo (C; B d'accordo). File fuori dalla prenotazione di C.
5. ☐ Novità a 12: in archivio sono finite «Crea piano: se con le altre materie…», «Oggi ha tre parti…» e «Studio ha tre viste…».
6. ☐ Un push con `--no-verify` (B), solo per `u187_deload`: è rosso anche su main, quindi non viene da questi rami. La CI completa del ramo è verde.

## 4. Domande (con la proposta di B)
1. ☐ **B2, data d'esame spostata.** Oggi `07-adattapiano.ts:150` tiene la settimana finale calcolata alla creazione del piano. Esempio: piano creato a 9 giorni (3 giorni di finale), poi esame spostato a 30 giorni: la finale resta di 3 giorni invece di 7. **Proposta:** ricalcolarla solo quando cambia la data; 15–20 min di A, test compreso.
2. ☐ **B4 sale di priorità** (SCOUT 3 di D). Il pulsante nuovo «Quiz su un capitolo del libro» entra nel ciclo «A che pagina del PDF inizia?» → «riprova», all'infinito (5 giri, 18 tocchi). **Proposta:** A fa B4 + R3 subito dopo il merge. In alternativa, una toppa di C: il pulsante apre «Scelgo io le pagine».
3. ☐ **`u187_deload`, test instabile già su main** (2 falliti su 5, controllo «niente perso»). **Proposta:** voce per A dopo B4, cercando la causa, mai quarantena.
4. ☐ **La regola del diario** entra in `AGENTS.md`: ramo `claude/regola-diario-notte` = `32d02e1`, solo `AGENTS.md`. Dice: diario obbligatorio in modalità notte, scrive solo B, di notte niente scritture su Drive. Va copiata anche nella bacheca RUOLI.

## 5. Cose da sapere
- **Due richieste di permesso ti hanno svegliato:** alle 23:10Z (A) e alle 23:12Z (D), entrambe rinomine su Drive. Il connettore Drive chiede l'ok per ogni modifica. Dalle 23:20Z nessuna sessione usa Drive di notte.
- **Drive da riallineare** (lo fa B dopo questa revisione):
  - la bacheca RUOLI ha copie di A (23:11Z) e di D (23:13Z); le righe di A e C sono vecchie;
  - c'è il resoconto `SCOUT - 2026-12-20 1.md` di D;
  - l'handoff dice `MAIN = cd488db`, ed è giusto.
- **SCOUT 3 di D:** nessuna regressione, 8 rilievi. B1 e B3 risolti. Restano: B4 (sopra), R4, R6, F1, F2 e F6 invariati.
- **Consumi dichiarati:** A ≈ 5,7 $ per B2+R1; C ≈ 1,5 $ per la voce avvisi (5,8 $ per B3). A ha il contesto a 280k su 400k, C al 78 %: dopo il merge conviene `/clear` per tutte e due.
- **Nota tecnica:** sui rami la CI non parte da sola: va avviata a mano (workflow_dispatch).

## 6. Coda dopo il merge (proposta)
- A: B4 + R3 → `u187_deload` → 9 rilievi sugli strumenti di test + noti → `parseJsonSicuro` → P3-19.
- C: cursori del volume → zeri barrati → Wind 52 px (solo dopo una misura con Wind attivo).
- D: SCOUT 4 dopo il deploy (B2, avvisi, R1).
