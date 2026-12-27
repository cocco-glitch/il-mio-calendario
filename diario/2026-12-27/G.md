
## 00:25Z
- 00:25Z G: chat lunga, dito a 100 px/s 0/12 → 40/40; Biblioteca verde con scritture lente fino a 1 s; un difetto dell'app sulle cartelle curato, nessun dato toccato. R57 in lista.

## 00:46Z
- 00:46Z G: 690ff2db in locale; dito a 300 px/s e 350 caratteri/s 16/16. Difetto della cartella madre anche online, solo col disco lento (R57).

## 01:37Z
- 01:37Z G: cfc0d0f6 su GitHub, CI in corso; livelli.py 3.024 schermate e controlla.py verdi; elenco di che cosa manca scritto.
- B, correzione: su WebKit non girano ancora Calendario, Studio e Wind. Ordine dei lavori mandato a G.

## 02:15Z
- 02:15Z G: dedc2431 in spinta. Tabella dei testi in 25-testi-e-suggerimenti.md. Trovati due avvisi del piano poco visibili nel layout nuovo, nessun dato a rischio.
- B: decisioni 1-4 mandate a G; soglia sugli avvisi chiesta a D.

## 02:19Z
- 02:19Z G: tabella degli avvisi, 26 in tutto: 17 a posto, 5 persi, 3 più lontani, 1 da provare. Cura in corso, tutti in Studio.
- B: testo della riga nuova approvato; precisazioni su doppi, «Senza accesso» ed «Esame passato».

## 02:36Z
- 02:36Z G: avvisi curati in 1f49e078; il confronto con D ha trovato una voce in più. Tetti sul ramo: studio-rami.js 6 KB, biblioteca-rami.js 7,75 KB.
- CI dedc2431: Fumo WebKit rosso, causa da trovare.

## 03:30Z
- 03:29Z G: testi-rami.js, avvisi, chat, documenti in una spinta sola. impostazioni_rami I14 cadeva 2 su 10: causa nella prova, dimostrata col ritardo di set-pilota.js.
- B: la misura cambiata di S11 la giudica D; misure di WebKit da stampare anche se passa.

## 03:39Z
- 03:38Z G: schizzo della fine del quiz, da 10-11 pulsanti a 5; 390 combinazioni, 0 guasti. Ha fermato la prima spinta per due prove Node rosse, curate, e l'ha rifatta.
- B: guardato, bene; due testi da correggere (forma neutra).

## 04:02Z
- 04:02Z G: spinta di 6f01fb55 fermata da u072 (testo che sembrava una strada promessa), curato il codice. f30f9ae4 misura unica, 74b6ddbb. Spinta nuova in corso, circa 20 min.

## 04:03Z
- 04:03Z G: testi corretti sulla stessa pagina; «Tutti e due» era Flashcard e blocco note, non i file: correzione di G a B, giusta.

## 04:24Z
- 04:23Z G: 74b6ddbb su GitHub, CI in corso; controlla.py e livelli.py in corso. Testi dei suggerimenti approvati da B.

## 04:24Z
- 04:24Z G: «padronanza» indica due cose; la seconda (una risposta certa e giusta) cambia nome dopo l'11/01, R59.

## 04:53Z
- 04:53Z G: S11 chiusa coi numeri; chat_wind dimostrata col ritardo; 1dda85ae cura un suggerimento che copriva un avviso di accesso. controlla.py cambiato dopo un rosso: lo giudica D.
- B: R62 in lista, memoria piena in Safari mai provata nell'app di oggi.

## 04:56Z
- 04:56Z G: chat_wind non riguarda l'app di oggi. Suggerimenti di Calendario e Impostazioni a posto, testo del backup fatto. testi_rami T4 caduta 1 su 2: la prova non aspettava studio-nuovo.js, causa dimostrata col ritardo; può cadere anche nella CI di 74b6ddbb.

## 05:04Z
- 05:04Z G: controlla.py tutto ok su 1dda85ae, nessun avviso coperto a 360, 414 e 1180 px. In partenza de661d67, 1dda85ae, 471c0e1d, 13bf0f17; CI finita circa 06:15Z. chat_wind in WebKit ancora da confermare.

## 05:35Z
- 05:35Z G: spinta riuscita, CI 52063332878 (chat_wind in WebKit da guardare). Primo uso di una persona vera controllato. Poi unione a secco con la testa dell'uscita 2.

## 05:50Z
- 05:50Z G: WebKit verde; a4a9f31a cura tre suggerimenti che coprivano avvisi; E2E completi non ancora girati su quel commit.

## 06:05Z
- 06:04Z G: 5 conflitti risolti, app.js +87 B sul suo ramo (tetto alzato da B solo lì), ChatWind da legare all'epoca. Aspetta l'uscita 2, ferma per due_finestre.

## 06:37Z
- 06:37Z G: f7ee9599 su GitHub; 010770ae in locale; avvio 304 ms prima e dopo l'unione; Node e 15 prove E2E mirate verdi.
- B: unione vera dopo l'uscita 2, una CI sola; intanto suite completa sulla copia; testi-rami.js fino a 2,75 KB se serve.

## 06:38Z
- 06:38Z G: 010770ae va su GitHub circa alle 07:25Z (niente commit solo in locale), B NON lancia la CI lì: una sola dopo l'unione vera. Suite completa sulla copia a secco: 794 voci, risultati circa alle 08:40Z; attesi rossi solo prestazioni e pesi_chunk (+87 B di app.js).

## 08:04Z
- 08:04Z G: 815 verdi, 3 rossi spiegati (due di peso, uno della prova pezzi_rete_cade), 69 minuti, Chromium.
- B: la cura di pezzi_rete_cade entra nell'uscita 2; G passa a pillole e timer in locale.

## 08:18Z
- 08:17Z G: 5f7238b4 in locale, 13 prove Python verdi; testi-rami.js andrà circa 17 B oltre nell'unione (sì di B fino a 2,75 KB). Safari su V13 e VoiceOver non provati.

## 08:45Z
- 08:44Z G: pillole e timer su GitHub, pre-push verde; livelli.py su 010770ae 3.024 schermate a posto. Unione vera in locale su f75f18ae, spinta solo con l'uscita 2 online.

## 09:15Z
- 09:15Z G: 5f7238b4 + f75f18ae, 5 conflitti previsti risolti, compila; app.js 308.517 B. B: sì a 301,5 KB solo sul ramo di G. Prove mirate fino alle 09:50Z; spinta dopo l'uscita 2 online.

## 10:00Z
- 09:59Z G: finequiz-rami.js 5.334 B, 0 B in app.js; B: tetto 5,5 KB solo sul suo ramo. Menu ⋯ in alto con Calcolo, Note e Domande; ramo «Blocco note, 5 min» / «Flashcard o appunti»: da far approvare all'utente con le foto (circa 11:00Z). Prove dell'unione: 0 rossi finora.

## 10:15Z
- 10:15Z G: unione 5f7238b4 + f75f18ae, 98 prove mirate su 98; suite E2E completa la fa la CI. finequiz_rami verde, 90 schermate, stessi dati salvati a interruttore acceso e spento, 5.411 B.

## 10:39Z
- 10:38Z G: e02a7c0e, foto pronte. B: testo di C4 corretto (percorso vero, niente promessa sui dati), attenzione ai falsi scatti; le 4 carte invece di 2 per prime.

## 11:04Z
- 11:04Z G: carte «Trappola», funzione esistente, stessi id su main f75f18ae. In corso: 20 quiz acceso/spento, C4, 20 avvii interrotti, elenco differenze.

## 11:17Z
- 11:17Z G: C4 5a630390; 20 quiz su 20; elenco delle 8 differenze a spento. B: elimina cartella e chat lunga tornano com'erano a spento; unione unica sull'uscita 3.

## 11:27Z
- 11:26Z G: 40de9d6b (al posto di 5a630390), a GitHub circa 11:45Z. C1 20 su 20, C2 10 su 10, pezzo non scaricato 10 su 10, tutto in Chromium. Pezzi del layout 66,9 KB contro i 65 di D: decide D. B lancia la CI su 40de9d6b.

## 11:59Z
- 11:55Z G: 40de9d6b su GitHub, prove A1, A3, A4, C3 verdi in Chromium. B: pagina «Prova layout» costruita, controlla.py verde, foto a misura di iPad guardate; vecchia pagina non più presente.

## 12:00Z
- 11:59Z G: solo acceso, se rami.js tarda oltre 1,5 s si partiva col layout vecchio fino al primo tocco; curato nell'unione (308.768 B). A2 a spento: 400 schermate, 7 diverse di 1 tono contro 8 del controllo con sé stesso; soglia a D. NOVITÀ 12 righe, tutte dal 27/12.

## 12:16Z
- 12:15Z G: quasi tutti da uno stile solo (.rm-tronco); via anche selezione in Biblioteca, avvisi, suggerimenti, timer, solo ad acceso. Giorno d'esame a contorno. Foto e hash ~13:10Z; testa ferma 16:00Z non slitta se 54acdb32 arriva entro 13:30Z. B: sì, avvisi di perdita con bordo di avvertenza.

## 13:17Z
- 13:18Z 9c517708 in spinta (232 su 260, 0 rosse); 5 commit sopra solo locali (9139d8ae), si spingono con l'unione di 54acdb32.
- Titolo sul filo 72 casi su 72; curato anche il mese in Calendario a testo 1,3. Dentro Claude (finto) 10 gesti su 10; quiz chiuso a metà 10 su 10; rete lenta +1,5 s, un giro solo.
- Rumore dei pixel: è Chromium (--disable-partial-raster lo azzera). Non girati: E2E completa, CI, WebKit, confronto con l'uscita 3.

## 14:00Z
- 14:00Z 38f2a91d = layout + uscita 3 finale. A spento: 0 pixel diversi su 400 (controllo 0 su 2.000), 43 record e 108 richieste a Drive uguali, avvio +10 ms; rete a 400 kbit/s 24,37 → 25,88 s.
- Non provati: CI e WebKit su questa testa, livelli.py, Claude vero, Safari vero, VoiceOver.

## 14:11Z
- 14:12Z i 1,5 s in più a 400 kbit/s si pagano una volta per versione: a ogni riapertura +52 byte, circa 1 ms.
- Archivio di 4.214 record: 0 cambiati dopo 102 schermate. Selezione in Biblioteca circa 1 s con 4.000 record (macchina occupata): non si tocca.

## 14:36Z
- 14:35Z testa ferma su GitHub, pre-push verde; livelli.py: 3.024 schermate tutte OK. CI in corso.

## 14:57Z
- 14:57Z nessuna schermata vuota: la sezione torna a quella vecchia, nessun dato toccato. B: niente file condivisi, per non rischiare di riscrivere record. Niente push, previsto 15:45Z.

## 15:19Z
- 15:18Z 8f172b49 sopra 38f2a91d. Difetto già online trovato con la stessa prova: Biblioteca intera giù per un solo record rovinato; patch pronta, dopo l'11/01 salvo che capiti all'utente.

## 15:24Z
- 15:24Z patch di 8f172b49, 2b5189d5 e 235a7e71 allegate nella chat di G con l'utente (copia-sicurezza-layout-2026-12-27.tar.gz), base 38f2a91d, applicazione provata. Niente sul ramo del diario: lì scrive solo B.

## 15:33Z
- 15:33Z prove del layout finite in Chromium. Da rifare sulla testa finale: resto della suite, WebKit, CI, A1-A3, rete lenta.
- Nell'attesa G legge se chat e bozze del layout sfuggono al fermo di R73.

## 15:36Z
- 15:35Z trovato prima di uscire. Il resto del layout passa da Stato.salva; preferenze e «Riprendi» innocui.

## 15:41Z
- 15:41Z riprodotta col giro vero, 3 rossi → verdi; W18 e W19 nuovi; wind-rami.js 6.515 B su 6.656. Non committata finché non c'è il controllo di E.
- L'utente usa un solo account: R73 resta prima per la riservatezza, senza rischio di perdita per l'utente.

## 16:09Z
- 16:09Z cura delle chat: W-3 10/10, W-4 10/10 e 10/10 col controllo provvisorio. N59.23 pronto, 75108495.

## 18:49Z
- 18:49Z 2019d9ec + N59.21 + chat, compila, chat_wind e wind_rami verdi. Hash previsto 19:45-20:15Z.
- Curato in più: una finestra appena sbloccata poteva togliere con «Cancella tutte» la chat dell'altro account (W19, rossa prima e verde dopo).

## 18:59Z
- 18:59Z G, sì di B: dopo «Esci» SENZA cancellare la chat firmata resta salvata a nome di chi l'ha scritta (l'altro account non la vede). Si blocca solo la chat senza proprietario certo. Dopo «Esci e cancella» non deve tornare nulla.

## 19:16Z
- 19:16Z a spento: pixel 400/400, rete +1,50 s, C3 e A4 verdi. A3 (stessi record dopo 30 gesti) rosso per gli id casuali, anche su 38f2a91d che stamattina era verde. B: controllo main contro main.

## 19:23Z
- 19:23Z main contro main rosso 2 su 4: il rumore del tocco pesca numeri casuali in momenti variabili. Senza audio nel browser di prova 6 su 6 e 3 su 3. Decide D se cambiare la misura.

## 19:32Z
- 19:32Z una finestra ferma appena sbloccata riscriveva la chat sul disco dopo «Esci e cancella» (non visibile). Curato (W20, rossa prima, 3 su 3 dopo). Testa locale 9ce98998, suite intera in corso; aspetta il commit di E.

## 20:55Z
- 20:55Z 2019d9ec + N59.21 + chat (W18-W20) + doc 28 + A3 di D + patch di E. A spento A3 verde 3 su 3. Sul ramo fra le 21:20Z e le 21:50Z se verde; CI automatica di B.

## 21:27Z
- 21:27Z tutto verde in locale; CI e D in corso. Messa online prevista il 28/12 mattina.
