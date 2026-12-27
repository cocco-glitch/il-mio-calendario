# Riepilogo della notte 26→27/12/2026 (aggiornato alle 06:35Z, 07:35 in Italia)

## 1. Stato
- Online: main `ae34fe4f`, sito deployment 8869013546, artefatto `1798316382-288d`. **Niente di nuovo online stanotte.**
- Uscita 2 ferma: 98b75a8e ha 801 prove su 801 nei sei gruppi, ma `due_finestre` è rossa sul motore di Safari. Nel cambio di account con due finestre la copia delle modifiche non salvate ha solo 2 s e può perdersi. Trovato da D e da F separatamente. Online è peggio: i dati finiscono nell'altro account, senza avviso.
- Cura di F in locale, primi 15 su 15; dieci soglie di D fissate prima dei numeri (C1-C10). Previsione: online fra le 09:45 e le 10:30 italiane.
- Fermate della notte: velocità su macchina lenta; due buchi di Ricalcola (curati); gcal_interrotto e ricalcola_ordine (erano le prove); R47 da rileggere coi Chrome vecchi; R44 in WebKit (l'app).

## 2. Che cosa contiene l'uscita 2
| Voce | Che cosa corregge | Esito |
|---|---|---|
| R44 | dati nell'account sbagliato con due finestre | D sì su 749e51c2 (232 giri, 0 fughe), sospeso fino alla cura |
| R46 | Ricalcola: doppio tocco, conto fallito, elenco dei fuori | D sì |
| R47 | memoria piena | D sì, uguale all'online; aiuta solo col file grande |
| R49 | PDF, registrazioni e foto controllati su Drive prima di cancellare | D sì; A 32 su 32 (online 26 rossi) |
- Limite: «Esci e cancella» da 1,2 a 2,4 s, soglia di D superata, non bloccante.

## 3. Uscita 3, pronta in locale (E e F), da chiedere
- R54 (lezione mentre un'altra finestra esce), R60 (registrazione diversa su Drive), R64 (ultimo pezzo in ritardo), R65 («Aggiorna» mentre si registra), R62 (avviso «Non chiudere l'app»). R64 e R65 sono difetti veri anche online.

## 4. Da chiedere all'utente
1. Fine del quiz con cinque pulsanti: https://claude.ai/artifact/GL8CFGjpraFPYH473PeDYY
2. Sì alla pubblicazione dell'uscita 3.
3. R50, chat lunga (D sì; uno sfioramento verso l'alto ferma l'inseguimento; Safari non provato).
4. Riga di Home «Tocca per accedere di nuovo a Google.»: https://claude.ai/artifact/33KJuVTA6AUa7DRm5N3vDP
5. Uno o due account Google sullo stesso dispositivo?
6. Testi della notte: `TESTI-DELLA-NOTTE.md`.

## 5. Da dire all'utente
- Dopo l'uscita 2: chiudere e riaprire TUTTE le finestre su tutti i dispositivi (una vecchia accanto alla nuova: fuga 16 su 16).
- Niente «Esci e cancella», «Cancella i dati da qui» né cambio di account fino all'uscita 3.
- PDF delle lezioni su Drive: non cestinarli mai, l'app ne tiene qui al massimo 10 (R55).
- Registrazioni: una sola finestra; mai «Aggiorna» mentre si registra; registrare ancora 10 s dopo l'ultima frase; dopo lo stop aspettare 10 s prima di «Aggiungi». Su un altro dispositivo si riprendono solo a mano da «Lezioni audio».
- Memoria: 1 GB libero, Chrome aggiornato, Drive collegato. Se si è riempita: liberare spazio, «Sincronizza ora», poi chiudere (con Chrome prima della 159 altrimenti si perde l'archivio locale, R63).
- «N modifiche non salvate su questo dispositivo»: non chiudere l'app finché non sparisce.
- «Non riesco a calcolare» in Ricalcola: «Annulla», non «Conferma». Evento appena cambiato altrove: prima «Sincronizza ora» (R56).
- Non provati: iPhone e iPad veri, Drive vero, memoria piena su Safari.

## 6. Layout nuovo (N59, solo ramo di G)
- 13bf0f17: CI tutta verde, con le sei schermate anche in WebKit. livelli.py 3.024 schermate a posto.
- Quattro suggerimenti che coprivano avvisi, curati dopo; unione a secco con 98b75a8e: 5 conflitti risolti, app.js +87 B solo sul ramo di G.
- Mancano: fine del quiz (risposta 1), unione vera, prova dentro Claude; D guarda gli avvisi a schermo.

## Aggiornamento delle 08:14Z
- Uscita 2: 463fae0f intermedia; la causa vera del rosso non erano i 2 s (4-27 ms in WebKit) ma una scrittura in volo. Secondo commit di F in arrivo; online fra le 11:00 e le 12:00 italiane.
- Da dire: dopo «Cancella i dati» riaprire l'app una volta, così sparisce anche l'eventuale copia lasciata da una seconda finestra.
- Uscita 3 (registrazioni): portata su 463fae0f, 61 su 61; chiesto il sì all'utente dalle 06:45Z.

## Aggiornamento delle 09:27Z
- Uscita 2 = f75f18ae: sì complessivo di D, A 15 su 15, pre-push verde, WebKit verde; mancano i sei gruppi della CI (circa 09:50Z). Poi pubblicazione.
- Limiti da dire (D): «Esci e cancella» più lento; versione vecchia accanto alla nuova = dati nell'altro account; cestino guasto ovunque = copia persa ma non promessa; dopo «Cancella i dati» riaprire l'app una volta; niente prove su iPhone o iPad veri.
- **11:24Z USCITA 2 ONLINE**: main 1bf89efa, deployment 8880031222, sito 117 file identici, app dentro Claude 1798368638-7dd9 (375 file). CI 52093228252 verde, pre-push 202 + 47, D sì, utente sì.
