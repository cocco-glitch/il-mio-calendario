# Diario di B · 23 dicembre 2026
- 07:50Z · ok dell'utente («si metti online tutto e facciamo tutte le proposte, abbiamo tempo oggi»): main = c0b55f26 online, sito uguale alla build, artefatto aggiornato a 1798012787-a8c3. Le proposte sono approvate come lavoro; ogni unione su main e ogni aggiornamento dell'artefatto chiede ancora l'ok.
- Assegnazioni: A = M1, poi M3, I3, I1, I5, I4, R4 · C = R1, poi S1, P2 (sola misura), R2, R5, R6, R7, S2 · D = verifiche e M4 · B = M2, I2, I6, I7, R3. M5 dopo l'esame.
- B, ramo claude/colori-materia = 335f6d7 (sopra main): M2 lezioni nel tempo di studio, I2 colori delle materie, I6 calendario col telefono girato, I7 andamento delle simulazioni. CI in corso.
- D ha verificato M2 su dc647b3 e l'ha respinto: 4 difetti (timer su un altro dispositivo 80 invece di 40; giorno dell'aggiornamento 130 invece di 70; correzioni a mano sommate). Corretti in 335f6d7, da riverificare.
- D, M4 (solo dati inventati): sotto 400 ripassi utili «ancora pochi dati»; da 400 si può dire «sbaglia», da 1000 «prevede bene». Taratura: un solo moltiplicatore k della stabilità, solo in uscita, solo per le carte, acceso se valgono tutte e tre: giudizio storto, guadagno certo a origine mobile, k fuori da 0,8–1,25. Errore 0,8% a 400. Strumento: progetti/calibrazione.mjs. Accenderla o no lo decide l'utente.

## 08:50Z, a che punto sono le proposte
- Ramo d'unione claude/integrazione-23-12 = e4201681f5655edab3d5d49530675d4a0f865587 (sopra main c0b55f26, NON su main): M2 tempo di studio, I2 colori, I6 calendario girato, I7 andamento (f7dd6d6c, verificati da D, ultimo punto I6 da riconfermare), R3 app.js più leggera (-11 KB, tetto nuovo importa-quiz.js 13 KB: serve ok utente), R1 porta unica dei dati di C (c9d16860, in verifica da D).
- Trovato unendo: un record d'uso rovinato faceva cadere Progressi per colpa del calcolo nuovo di B. Corretto e coperto da forma_dati.
- M1 «C'è un errore?» (05dc3b82): D ha bocciato il controllo delle correzioni sbagliate; tornata ad A con 14 punti e un giudice cieco, che B misura con Claude vero prima di pubblicare.
- M3 problemi con calcolo: disegno approvato da B, dopo M1. S1: C, 45 min. M4: numeri pronti, manca la scelta dell'utente.

## 09:28Z
- Utente: «si a tutto» (messa online delle cinque voci + calcoli; taratura del ricordo con conferma prima di attivarla; blocco PWA dopo 14 giorni, facoltativo e spento; pagina di prova Drive). In più, con foto: nelle flashcard si legge solo la fine della risposta.
- main = 86bca0fd, CI 51295140013 verde. Artefatto aggiornato: 1798018066-3309.
- Pagina di prova Drive creata (artefatto privato 6c6a9386-22e0-464b-b2bc-f06dc840cd29): aspetta l'utente dall'iPad.
- Flashcard: ramo claude/carte-risposta a804fa08, CI 51297246461, verifica chiesta a D. NON su main: serve l'ok dell'utente.
- A C: blocco 14 giorni dopo R1 e S1.
- Prossimo mio: M4, taratura del ricordo.
