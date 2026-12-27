
## 00:29Z
- 00:29Z E: R54 anche su «Scollega», abe8d668 in locale; 22 rossi prima, 24/24 dopo. Aspetta la testa unita per la rilettura e il porto.

## 04:41Z
- 04:40Z E: 07-audiodrive.ts riletto, nessuna perdita nel file; una stretta in 07-copievere.ts, 3 su 3, meno grave dell'online. Cura provata.
- B: non ferma l'uscita (online è peggio), va con R54; le soglie le decide D.

## 05:00Z
- 05:00Z E: 41/41 prove dell'uscita coi pezzi a 150 ms su 749e51c2; R54 e R60 insieme in locale; ora i casi di D senza mis e il costo con 1.100 file.

## 05:13Z
- 05:12Z E: numeri su tre cure, scelta quella alla radice. B d'accordo con quattro prove in più.
- CI 52057702328: 800 su 801, una prova da correggere. Prossimo controllo circa 06:33Z.

## 05:38Z
- 05:38Z E: regola nuova, copia identica accanto al file più lungo. B: sì; niente riga in NOVITÀ; prove cambiate da far rileggere a D. Si pubblica solo col sì dell'utente.

## 05:39Z
- 05:39Z E: c88dbdea; l'app va per id. B: E spinge sul suo ramo dopo 98b75a8e, senza forzare, così A e D possono provarla.

## 06:04Z
- 06:04Z E: 58 su 58; caso raro chiuso fino a 20 MB. Resta: file da 20 MB in su senza impronta da Drive.

## 06:28Z
- 06:28Z E: ultimo pezzo in ritardo e «Aggiorna» mentre si registra; prova audio_ultimo_pezzo, 4 rossi prima, verde dopo. 56 su 58, i due rossi erano prove.
- B: sì ai due testi; pezzi_rete_cade da curare; si pubblica col sì dell'utente.

## 06:36Z
- 06:36Z E: 12 su 12, l'audio già registrato resta; pezzi_rete_cade curata (6 rossi su 6, poi 6 verdi su 6). R66 in lista. Schermo bloccato vero dell'iPad non provato.

## 06:45Z
- 06:45Z E: 59 prove collegate su 59 verdi su 64a8299d (Chromium, un giro); Node 215/215. Sei commit in locale sopra 98b75a8e (R54, R60, R64, R65, prove). Aspetta l'hash nuovo per il porto; pubblicazione solo col sì dell'utente.

## 08:04Z
- 08:04Z E: sei commit su 463fae0f senza conflitti, 61 prove su 61, app.js 308.318 B (+34); R54 e la cura di R44 non si pestano. Non spinto: aspetta la testa finale.
- 08:04Z G: app.js sul suo ramo richiederà 301,5 KB (stima); manda il numero vero prima di alzare. Comincia pillole e timer.

## 09:56Z
- 09:55Z E: prima spinta fermata dal peso di backup.js (1 B oltre); accorciato, tetto non alzato, 3.373-3.377 B su 200 build. 0770ee7c in spinta. Dopo l'hash di C si riunisce e la CI valida è quella finale. proteggi.js a 1 B dal tetto: tenerlo presente.

## 10:14Z
- 10:14Z E: 1bf89efa + R54, R60, R64/R65, 15 file suoi; 341 prove di pre-push, su GitHub circa 11:30Z, CI fino alle 12:05Z circa. Niente scorciatoie.

## 10:33Z
- 10:33Z E: cura di R60 corretta su segnalazione di A; spinta rifatta, arrivo stimato 11:50Z, CI fino alle 12:25Z.

## 11:00Z
- 11:00Z E: 60 giri per versione, solo Chromium, Drive e registratore finti. Uscita 3: 0 perse. Online (ae34fe4f): 30 su 30 perse se la lezione è appena iniziata, 0 su 30 se un pezzo è già salvato. Non provato su iPad vero e Safari. Spinta di d8fac5dd: 31 prove su 341, arrivo circa 11:50Z.

## 11:34Z
- 11:34Z E: d8fac5dd fermata da cricchetto_attese, curata; b0cce210 in spinta, circa 12:45Z. B: uscita 3 online circa 14:00Z invece di 13:00-13:30Z; G unisce su b0cce210 senza aspettare main.

## 12:06Z
- 12:05Z E: 65 prove mai partite, tutte verdi; rosso chunk_guardie curato, nessun effetto sull'app. Testa 54acdb32 al posto di b0cce210, su GitHub ~13:20Z. Avvisati A, C, D, F, G.
- B: a C l'ordine dei controlli in prepush.py, prima quelli brevi.

## 12:16Z
- 12:16Z E: rispetto a b0cce210 un file solo, +5 −4; rispetto a main 15 file, +216 −33. app 308.384, nessun tetto alzato (backup a 5 B dal tetto).
- Rimisurato: Scollega con lezione tenuta 0 perse su 60; Drive senza impronta 40 su 40. Solo Chromium, Drive finto. Spinta senza rossi, stima 13:20Z.

## 13:18Z
- 13:17Z 54acdb32 su GitHub, pre-push verde (348 prove, 47 Node, 0 falliti). CI 52114345469 lanciata da B. Mancano CI, sì di D, esito di A.

## 13:27Z
- 13:27Z WebKitGTK 2.52.6, senza l'app, 2 giri per caso: sessione normale salva testo, ArrayBuffer e Blob; sessione temporanea rifiuta i Blob (UnknownError: Error preparing Blob/File data).
- Spiega lo 0 della CI, non chiude: ora l'app vera (54acdb32 e 1bf89efa) nelle due sessioni, circa 13:45Z. Non è un iPhone.

## 13:34Z
- 13:34Z app vera su WebKitGTK, un giro per caso, 54acdb32 = 1bf89efa: sessione normale salva tutto e resta dopo la ricarica; temporanea 0 salvati ma avvisa subito e offre «Scarica».
- Cura solo in esci_mentre_registra (profilo su disco, caso F). Nuova testa con dentro anche R70. Non provata qui su WebKit con Playwright: lo dirà la CI. Nuovo difetto stretto: R71.

## 13:38Z
- 13:38Z e51bfca0 = 54acdb32 + due sole prove (esci_mentre_registra, rituali_due_finestre); diff vuoto su src, public, chunks.json, build.mjs. In spinta, circa 13:55Z. La sha del file di C non torna (62e8fecd invece di 02ccdefa): si chiarisce con C.

## 13:53Z
- 13:53Z R71 e R71.a: perso 3/3 → fermo 3/3 in tre casi (Chromium, registratore e Drive finti). 15 B sopra il tetto di proteggi.js. Preparazione approvata da B, uscita con R55 dopo il layout.

## 14:18Z
- 14:18Z R71 = c9b0b172, prove rosse prima e verdi dopo; aspetta il testo.
- R72: annullare la revisione di un audio solo in memoria lo perde senza domanda, 3 su 3, già online.

## 14:41Z
- 14:40Z 18b75056: «Annulla» tiene audio e trascrizione. La ✕ della pillola con l'audio solo in memoria non chiede: entra nella stessa cura. Tetti approvati da B.

## 15:08Z
- 15:08Z riprodotto su WebKitGTK, 8 su 104 in parallelo. Riservatezza, non perdita. 38f2a91d non esce: testa nuova con la cura.

## 15:17Z
- 15:17Z WebKitGTK, 7 giri forzati su e51bfca0. Niente di già spedito si perde. Punto alle 16:00Z.
- B a E: obiezione sul disegno senza ricarica (record di UNO in memoria verso il Drive di DUE).

## 15:25Z
- 15:25Z caso A corretto col banco pulito: 4 su 4. Ritirata la frase «nessuna perdita» per chi usa due account. Disegno senza ricarica scartato.

## 16:02Z
- 16:01Z punto di E. Obiettivo hash 19:00Z. Al terzo rosso nuovo si riscrive il disegno, niente altre toppe.

## 16:11Z
- 16:11Z una frase invece di due. Spinta sul ramo di E autorizzata da B: solo la cura sopra 38f2a91d, R71 e R72 fuori.

## 16:20Z
- 16:20Z i tre errori stavano nei bordi: serve la tabella completa dei casi, non un'altra correzione. L'hash può slittare alle 21:00Z.

## 16:43Z
- 16:43Z 1c334982, gruppo fisso verde tranne un tetto, poi alzato. Foto a 360 px mandate all'utente da E.

## 17:18Z
- 17:18Z code foto e audio, chat e firma ora provate e non solo lette. Gruppo fisso 52 su 54, i 2 rossi erano attese fisse sulla prova nuova, corrette.

## 18:38Z
- 18:37Z nessuna riga NOVITÀ. Limiti: WebKitGTK e non Safari vero; Google e Drive finti; account_altrove non è nel giro WebKit della CI.

## 18:46Z
- 18:46Z E fermo fino a ordine di B. Il suo ramo su GitHub è 2019d9ec.

## 19:35Z
- 19:35Z 184 giri senza perdite. seconda_all_ultimo ha anche una fragilità sua, di prima, a CPU molto lenta: E la guarda.

## 20:21Z
- 20:21Z patch a G verso le 21:05Z; poi pre-push (circa 45 min), CI, D.

## 20:55Z
- 20:55Z 10/10 a CPU normale e 10/10 rallentata 6 volte, rossa senza la protezione dell'app; 255b777c locale. L'app non cambia. E fermo. Ora: G unisce, un solo pre-push, CI automatica.
