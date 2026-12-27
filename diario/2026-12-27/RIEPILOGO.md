# Riepilogo della notte 26→27/12/2026 (BOZZA, B la aggiorna fino al mattino)

## 1. Stato alle 03:37Z
- Online: main `ae34fe4f`, sito deployment 8869013546, artefatto `1798316382-288d`. **Niente di nuovo online stanotte, finora.**
- Uscita 2: testa unita `60da1b87` + correzione di test/gcal_interrotto.py (hash da C). Non ancora su GitHub.
- Perché ha tardato: (1) 4218e210 e 60da1b87 rossi alla sola velocità, macchina di C lenta (media 211 ms contro 210 dell'online; tornata a 148 alle 02:46Z); (2) due buchi di Ricalcola trovati da C rileggendo (e2, a1), curati; (3) contenitore di C riavviato alle 02:58Z; (4) gcal_interrotto rosso: causa trovata da F, è la prova (corsa fra due finestre), cade anche senza R44.
- Mancano: spinta, CI verde su quel commit, sì di D, pacchetto identico.

## 2. Che cosa contiene l'uscita 2
| Voce | Che cosa corregge | Misure |
|---|---|---|
| R44 | due finestre con account diversi: dati di uno nell'altro | 0 fughe in tutti i modi su e769cf1b; WebKit verde (una corsa) |
| R46 | Ricalcola: doppio tocco, conto fallito, elenco dei fuori | online salta l'elenco 12/12; cura provata da C, D da fare |
| R47 | memoria piena | 120/120 su disco vero; app uccisa 40/40 con Google |
| R49 | PDF, registrazioni e foto spariti da Drive | online perde 50/50 per ognuno dei sei casi; cura provata da C, A e D da fare |

## 3. Da chiedere all'utente
1. Solo se la velocità ferma ancora la spinta: la proposta di C (in locale solo confronto con l'online entro 1,25 volte, i millisecondi li giudica la CI). B stanotte NON l'ha applicata.
2. R54 (lezione in registrazione mentre un'altra finestra esce): pronta in locale, prossima uscita, serve il sì.
3. R50 (chat lunga): cura con sì di D (W3), serve il sì; uno sfioramento verso l'alto ferma l'inseguimento. Safari non provato.
4. Foto della riga di Home «Tocca per accedere di nuovo a Google.»: ok o no.
5. Schizzo della fine del quiz, pronto: https://claude.ai/artifact/GL8CFGjpraFPYH473PeDYY «Ti va bene la fine del quiz così, con cinque pulsanti?»
6. Testi della notte: `TESTI-DELLA-NOTTE.md`, sezione «Notte 26→27/12/2026».

## 4. Da dire all'utente
- Dopo l'uscita 2: chiudere e riaprire TUTTE le finestre su tutti i dispositivi (una vecchia accanto alla nuova perde 16/16 nel cambio di account).
- PDF delle lezioni su Drive: non cestinarli mai, l'app ne tiene qui al massimo 10 (R55).
- Una sola finestra mentre si registra (R54). Evento appena cambiato altrove: prima «Sincronizza ora» (R56).
- «Non riesco a calcolare» in Ricalcola: «Annulla», non «Conferma» (fino all'uscita 2).
- «Esci e cancella» e poi «Annulla»: prima di riprovare toccare «Sincronizza ora» (R60, caso raro).
- Se compare «N modifiche non salvate su questo dispositivo», anche senza che si parli di memoria: non chiudere l'app, liberare spazio, aspettare che sparisca (R62: su Safari la causa potrebbe non essere detta).
- Non provati: iPhone e iPad veri, Drive vero, memoria piena su Safari.

## 5. Layout nuovo (N59, solo ramo di G)
- a2b68527: CI tutta verde. cfc0d0f6: CI tutta verde (52038952336). dedc2431: verde tranne Studio in WebKit (414 px, testo 1,3); misura nuova legittima per D a quattro condizioni.
- Avvisi: 6 persi e 5 più lontani su due elenchi indipendenti (26 di G, 103 di D), curati; D li deve vedere sullo schermo.
- Impostazioni a mappa: sì di D (I1-I8). Mancano circa 6 ore stimate (N59.17).

## Aggiornamento delle 05:12Z
- CI di 749e51c2: 800 su 801; ricalcola_ordine rossa perché la prova toccava «Conferma» mentre l'app calcolava (spiegato da D). Serve una testa nuova, app identica, e una CI nuova: online circa 07:00-07:30Z.
- «Esci e cancella» diventa più lento, da 1,2 a 2,4 s (soglia di D superata, non bloccante).
- Uscita dopo, da chiedere: R54 + R60 (registrazioni) + avviso «Non chiudere l'app» (R62).
- Memoria piena (05:34Z): con un Chrome precedente alla 159 i dati locali spariscono alla riapertura, anche nella versione online. Con Drive sincronizzato prima di chiudere torna tutto (21 su 21). Da dire: Chrome aggiornato, Drive collegato, 1 GB libero, «Sincronizza ora» prima di chiudere. iPhone/iPad: non si sa.
- Mentre si registra: non toccare «Aggiorna»; alla fine aspettare una decina di secondi prima di lasciare la pagina (R64, R65: letti nel codice, non ancora provati).
- Uscita 2 (06:17Z): ferma per R44 in WebKit; cura in corso, online non prima delle 08:45Z.
- R64 e R65 confermati da E e curati in locale (06:28Z). Finché non escono: niente «Aggiorna» mentre si registra; dopo lo stop aspettare una decina di secondi prima di toccare «Aggiungi».
- CI di 98b75a8e: 801 su 801 nei sei gruppi, rossa solo due_finestre in WebKit.
