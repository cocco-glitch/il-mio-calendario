
## 21:31Z
- inizio: letti LEGGIMI, B.md, DA-FARE. Il sì di D non sostituisce l'ok dell'utente: vale quello che l'utente ha scritto.
- prova: banchi foto su ab27100e. Rossi: foto mentre altre salgono 594/1212, recupero 39/39 ferme, due dispositivi 2/7, eliminata mentre sale 1/2, uscita mentre salgono (1 su 3 su Drive, nessuna domanda), coda piena 2/3, lettura fallita 1/2. Verdi: app chiusa in 11 istanti, 403/429/500/503, uscita con foto in coda.
- esito 3cd941e0: NO solo sulla data d'esame. Buoni: piani 500/500, avvisi 624/624, giorno nelle notifiche 0/2705 sbagliati, Mese e Agenda 0 coperte su 352, .ics 38/38, «Salva su Drive» 20/20, quiz 11/12 (il 12° è del banco), 26 test 0 falliti. Mancano: cambio di concetto, segno di lettura, ore di Ricalcola, giri con l'orologio.
- limiti 6g.1.bn: L1 letture fallite in tre modi e tre strade, 0 cancellazioni senza domanda; L2 messaggio chiaro; L3 errore singolo; L4 errore permanente con via d'uscita; L5 vuoto vero come oggi, +0,5 s al massimo; L6 test rossi su ab27100e. 6g.1.be: G1-G20 e 14 guasti.

## 21:36Z
- esito 6bef65c1: SÌ. 40 casi, 0 scelte a mano annullate, mai toccato → 11/01 ore 11:00; 11 test 0 falliti.
- limite: «Salva» senza modifiche su un dispositivo non aggiornato può riportare il 10 (6 combinazioni su 6 di quel tipo).
- esito 3cd941e0, punto 3 buono: cambio di concetto, segno di lettura, parole evidenziate (8 su 8).
- inizio: Ricalcola con banco proprio, schermate con l'orologio spostato.

## 21:39Z
- esito 3cd941e0, Ricalcola: 28 piani, 0 ore oltre la fascia (online 4 su 28), 4543 voci nuove, 0 fuori fascia, 0 sovrapposte, 0 dal giorno dell'esame in poi; ricalcola_fascia 9 FAIL su ab27100e, 68 ok sulla testa. La prima versione del banco non vedeva il difetto: valgono solo questi numeri.
- trovato (6g.1.bq): «Offloading attivo» spuntate spariscono dal piano dopo Ricalcola; già online, bassa.
- esito 6bef65c1, orologio: 16 schermate su 16 buone; «Com'è andato?» solo l'11 alle 16 (online già il 10 sera).
- manca: testa unita. Non provati: suite intera, Safari, iPad e Drive veri.
- inizio: 6c34420f + e0913806 (Centro quiz).

## 21:43Z
- esito e0913806: SÌ per il 27. 15 test 0 falliti; test nuovo 5 FAIL sulla base; 13 coppie di nomi irregolari. Bassi: maiuscole e accenti Unicode = doppione; nuovo, anni nel nome («2019-2020») uniti come pagine.
- B → C: be + bn su claude/libri-omonimi (ramo già in main) per far lavorare D. B → A: correggere gli anni nel nome. B → D: banco per l'unione del 26.

## 21:44Z
- prova: modifiche di 7b8746d6, d771c479, a55d2a61, 3901f9f9, 01bc2c67 contro 3cd941e0: 0 righe perse in src, public, genera.mjs; due differenze volute.
- prova: 7b8746d6..6bef65c1 si applica su 3cd941e0 senza conflitti (copia sua), build e cricchetti 6/6; test in corso, validi se la testa di C è uguale in src e public.

## 22:04Z
- esito: unione del 26 in anticipo (3cd941e0 + 6bef65c1, copia sua): 206 test su 206; «prestazioni» caduto una volta con 4 test in parallelo (260 e 288 ms su 200), da solo 129 ok. Vale se src e public della testa vera coincidono.
- limiti in più per X, scritti prima del codice: F13 500 foto, 0 perse, 0 doppioni, nessun blocco oltre 1 s; F14 elenco di Drive che fallisce o a pagine: mai una foto tolta dalla coda senza che Drive l'abbia; F15 senza navigator.locks 0 perse, doppioni non più di online; F16 recupero: niente foto di appunti eliminati, non gira a vuoto, non blocca «Esci e cancella» per sempre.
- attesa: X non ancora scaricabile.

## 22:25Z
- esito X = 247d737f su ab27100e: SÌ. Online → X: perse 594 → 0 su 1212; doppioni 83 → 0; recupero 39 → 0 ferme su 39; due dispositivi 2 → 0 su 7; eliminata mentre sale 1 → 0; coda piena 2 → 0; lettura fallita 1 → 0; uscita mentre salgono 1 su 3 → 3 su 3 su Drive; app chiusa in 11 istanti e 403/429/500/503: 0 perse, 0 doppioni; 500 foto, blocco massimo 17 ms; elenco che fallisce, troncato o a pagine: 0 e 0; 40 pagine da 0,5 MB identiche.
- F10: foto_in_coda 10 FAIL su online, 16 e 21 ok su X; vicini 0 FAIL. Quattro test caduti all'avvio per quiz_foto che ricompila dist: da soli verdi.
- limite non raggiunto F15: senza navigator.locks e due finestre 0 perse ma 82 doppioni contro 29.
- dopo, basso: lucchetto che rifiuta = foto in coda e stato «ok» (6g.1.bs). Già online: foto fuori coda e archivio illeggibile all'uscita (6g.1.bn).
- non provati: iPad, Safari e Drive veri; suite intera.
- inizio: testa unita fbd176b7.

## 22:45Z
- esito fbd176b7: SÌ a condizione che 51858514427 finisca verde; un gruppo rosso sospende il sì. 07-allegati e 07-proteggi uguali a X; in src e public cambiano solo i 3 file di X; cricchetti 6 su 6; foto 0 perse e 0 doppie su 549; recupero 0 ferme su 40; avvisi 0 mancati su 624; 16 test mirati verdi.
- spiegato il rosso di 3cd941e0: il pulsante «Secondo appello» ha cambiato nome, nessun controllo tolto.
- esito 43e0b30d: SÌ per il 27, da solo. Copia completa con 36, 2.500 e 6.000 elementi. Bassi: 3,1 s senza avviso a 30 MB; messaggio sempre «memoria piena».
- B → D: chiarire 35 test contro 34 su 34; poi 4d4e1a7b di F.
- non provati: iPad, Safari, Drive, Google e ntfy veri, memoria davvero piena, suite intera da D.

## 22:45Z
- correzione: su 43e0b30d i test sono 34, tutti verdi, nessuno escluso; contava la riga «FINITO» del registro.
- blocco: 4d4e1a7b di F non è ancora su GitHub.
- limiti scritti prima del codice: T1 0 tocchi persi e 0 doppi su 200 per caso; T2 ridisegno nei tre istanti; T3 ordine degli eventi di Safari simulato, click in ritardo o assente; T4 scorrere, tenere premuto, trascinare e tocco annullato non scattano; T5 due tocchi rapidi non saltano la conferma e il tocco non finisce sull'elemento comparso sotto il dito; T6 tastiera e lettore di schermo come oggi; T7 test rosso sulla base.

## 23:40Z
- blocco: u036_libro_diviso rosso su 43e0b30d e 926056cd, 3 su 3 da solo, verde su e0913806; nasce da dce44d45. D corregge il suo SÌ: il test non era nella sua lista.
- B: letto test e codice. L'intestazione del test dice già che «Storia 1914-1918» sono due anni; la riga 83 li voleva come pagine. Vale la regola nuova; si aggiorna l'attesa in modo esplicito, senza togliere controlli e con un caso in più («1801-2100» accanto a «1501-1800» resta pagine).
- B: fermata la partenza automatica di 24ec27d0; attesa dei test completi rilanciata su qualunque testa nuova.
- D: regressione del 26 iniziata sui file pubblicati, in copia locale.

## 23:43Z
- 26 online: 385 file scaricati uguali alla build di fbd176b7; aggiornamento da ab27100e 3 su 3, entra alla seconda apertura; foto 0 perse e 0 doppie su 356; date 26/12-12/1 e 360 px 16 su 16. Non provati: app in Claude, iPad, Safari, Drive veri.
- 4d4e1a7b (tocco perso): SÌ. Simulato 198 persi su 200 → 0; coi tocchi veri di Chromium online 0 persi su 275, quindi sull'iPad resta un'ipotesi.
- 926056cd (8 commit di A): SÌ; 51 test, u036 rosso noto, pdf_sostituito rosso 1 su 13 non spiegato.
- B: pdf_sostituito va spiegato prima del 28 (A); la frase sul tocco perso si scrive come protezione, non come guasto accertato.
