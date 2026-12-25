
## 21:45Z
- commit: tre sopra ab27100e (coda, recupero, NOVITÀ approvata).
- prova: 5 foto dal 📎 da 2-3 su 5 a 5 su 5 in 6 prove su 6 (rete normale e lenta); 2 foto a 10 s con rete lenta 2 su 2 in 2 prove.
- prova: recupero con 500 foto, 200 mancanti, un invio rifiutato ogni sette: tutte su Drive, nessuna due volte; la seconda apertura non rifà il lavoro.
- decisione: nessun tetto alzato, fuse due funzioni doppie; app.js X 307.044, unione 307.144, tetto 307.200.
- causa del rosso sotto carico: due finestre caricavano la stessa foto; col lucchetto 10 giri su 10.
- limite: «Esci soltanto» prima dell'aggiornamento e poi un altro account = può essere fermato; basta rientrare col primo.
- inizio: ultimo giro dei test vicini, poi spinta prima delle 23:00Z.

## 21:46Z
- hash: 954fa258 coda, 2098976b recupero, 247d737f NOVITÀ = X (ab27100e + 3); unione 8de1ef6b col suo ramo.
- prova: 18 test vicini su 18 verdi su X. Non lanciate la suite intera e il banco di D.
- limite «Esci soltanto» + altro account: la frase di oggi dice già che cosa fare; limite nel documento, commit a parte.

## 21:54Z
- stima corretta: 22 minuti invece di 4, il pre-push ha scelto 52 test (55 file di codice nell'unione); 11 su 52 finiti, nessun rosso; fine 22:07-22:10Z.
- 6g.1.x3 preso per il 28: legge i chiamanti, prove a spinta finita.

## 22:08Z
- esito: pre-push verde in 1.323 s, 52 test E2E; X = 247d737f su GitHub alle 22:07Z, ramo a 8de1ef6b.
- commit 8f63e460 (limiti della coda in docs/MANUTENZIONE.md), solo sul suo ramo, non spinto.
- inizio: 6g.1.x3, cura e prova scritte, rosso e verde in corso.
- B: X verso claude/aggiunta-drive e i test completi; a D il via su X da sola; a C l'unione locale del 26.

## 22:11Z
- commit fc9c6405 (28/12) e 8f63e460 (documento); B: spingi sul tuo ramo.
- prova: parte_mancante 14 rossi prima, verdi dopo (Fisiologia, Microeconomics); 9 vicini su 9 e 3 .mjs. app.js 307.176 su 307.200.
- resta: file senza numerazione con uno nel cestino, tutti i numeri si spostano (6g.1.x5); quiz «Automatica» con libro mancante (6g.1.x6).
- inizio: scheda, poi N49.b.

## 22:31Z
- commit in spinta, testa a3350398: a3350398 lucchetto rifiutato (6 vicini su 6), 6c5cac60 quiz «Automatica» e capitolo nella parte tolta (6 su 6), 29a7e2cc fuoco dopo un filtro, 5a718f50 scheda dei file senza numerazione; fc9c6405 già su GitHub.
- scheda 6g.1.x5: la cura proposta da B è sbagliata (aprirebbe il libro vecchio dal cestino); dopo l'11/01.
- N49.b chiusa come limite: 125 ritagli su 3.983, soglia non allentata.
- B → E: percorso solo «Biblioteca» fuori dalle cartelle; poi R3, R4 e la prova R1 su note ed evidenziazioni. Codice del 28 chiuso alle 12:00Z del 27.

## 22:41Z
- spinta di a3350398 riuscita alle 22:33Z, pre-push verde; ora 1548bf16.
- commit 1d127c62 (R3, esame senza data) e 1548bf16 (R4, «Riprendi quiz» prende anche le domande aggiunte dopo): rosso prima, verde dopo; vicini verdi, cricchetti 6 su 6, app.js 307.173.
- fermato: percorso della Biblioteca, è una scelta voluta con un controllo suo; B chiude 5.4 lasciandolo com'è.
- inizio: R1, note ed evidenziazioni col metodo dei guasti.

## 22:49Z
- spinta di 1548bf16 riuscita, pre-push verde; ora 250b1451.
- prova R1, 12 casi × 3 giri, limiti prima (sha256 33257e5ee9bfbff6): reggono domanda corretta o nascosta, quiz eliminato col foglio aperto, due finestre, due dispositivi, memoria piena, pezzo che non arriva, penna, ripresa.
- commit 9a2387eb MEDIA: «Salva come appunto» riscriveva un altro appunto, 3 su 3; vicini 10 su 10. e475b7f6: testo di R3.
- bassi in lista: segno che copre altre parole, nota dopo «Ricomincia». Limite: chiudendo l'app nell'istante dell'ultima lettera mancano 2 lettere, 2 giri su 3; dopo 50 ms c'è tutto.
- non provati: Safari, iPad, due finestre senza navigator.locks.
- B → E: R2 e la giornata nell'app dentro Claude.

## 23:37Z
- R2, 3 giri: libro eliminato mentre la copia sale, non torna, 0 doppioni; nessun difetto grave.
- difetto 1 GRAVE, solo app in Claude: una foto non entra mai negli appunti (motore del testo assente, 122 s, foto persa). 5525f37a: entra in 1 s senza testo letto.
- difetto 2 GRAVE, ovunque: la risposta scritta in lezione si perde se Wind non la corregge, 9 su 9. f29ce320: si salva mentre si scrive, 0 su 9; da 6 a 10 ms per lettera.
- difetto 3 medio: pezzo di PDF mancante, pagina bianca. 1e8bfbbf: testo salvato al suo posto.
- 33 vicini su 33, cricchetti 6 su 6; app.js 307.174. In spinta. Reggono lezione, quiz e carta dopo una chiusura di colpo, 3 su 3.
- B: tutti e tre nel 28; prima le due cure trovate da A; secondo controllo ad A.

## 23:59Z
- commit 43e21a3e: libro in più parti, nessun capitolo prende pagine che il PDF non ha; 14 rossi → 0; un capitolo senza pagine lo dice.
- commit e1a8071f: due domande con lo stesso id fanno due appunti; due tocchi sulla stessa ne fanno uno.
- commit 34b5f5e2: seconda metà di 5525f37a, vanno insieme.
- verifica: 84 vicini su 84, Node 215 su 215, cricchetti 6 su 6. Due spinte fermate dal pre-push e corrette; i tre commit della giornata sono su GitHub solo da adesso.
- adesso: quattro verifiche sulla risposta della lezione, i testi della foto, tre giri della giornata.
