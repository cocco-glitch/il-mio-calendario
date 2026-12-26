
## 00:08Z
- spinta: dc1f3dec partita alle 00:00:14Z, 48 test browser, 7 finiti alle 00:08Z, 0 rossi; fine 00:28-00:35Z.
- prova ricalcola_fatto F15: piano del 24 e 25/12 ricalcolato il 28/12 con 3 lezioni e un quiz fatti; le voci fatte restano al loro giorno; 6 e 7/01 cumulativo, 8/01 simulazione, 9/01 revisione.
- commit 28 in locale: 6 commit di E fino a 34b5f5e2 e 97b97570, senza conflitti; app.js 306.924, aiuti.js 12.186, lezione.js 12.783.
- 31 dei 237 vicini finiti prima della spinta, 0 rossi.

## 00:11Z
- commit b6f2a9af in locale: A, E e F fino a 1f682f2a. Conflitti: funzione doppia simDelPiano (tenuta quella di F), un commento, NOVITÀ.
- prova F15 completa: piano dell'11/01 ricalcolato il 28/12, Oggi nomina quiz cumulativo il 6, simulazione l'8, revisione il 9.
- pesi: app.js 307.523 (323 oltre il tetto di 300 KB); il tetto si alza a unione finita, coi tempi misurati; aiuti.js 95 liberi, motore-studio.js 21.
- pre-push del 27: 8 su 48, 0 rossi, fine 00:30-00:35Z.

## 00:27Z
- spinta: dc1f3dec su claude/un-lavoro-alla-volta alle 00:26:40Z; pre-push completo, 53 browser e 47 Node, 0 falliti, 0 saltati.
- commit 28 in locale: unito a688e5dd; app.js 425 B oltre il tetto, da decidere sulla testa finita. Ora le prove dei commit di E e F sull'unione.
- B: test completi avviati, D legge l'unione.

## 01:34Z
- commit af1bf501, sopra dc1f3dec: E fino a ef7b56e4, F fino a 5e290a2a, A 926056cd, c0bd4363, 97b97570, tutto il suo, 8 NOVITÀ.
- tagli di Ricalcola: simulazione mancante e app muta 0 su 44, prima 9 su 12; «Consigliato» ora raro, 2 fogli su 24.
- metti(), G13 e backup: rossi prima, verdi ora; backup 300 su 300 appunti, prima 0.
- pesi: app.js 301 KB; avvio 2.662 ms online, 2.667 il 27, 2.675 il 28 su 20 avvii.
- B: testi approvati; si aspettano 3eb56ca1 e gli ultimi commit di F e di E fino alle 02:30Z.

## 01:38Z
- commit 16081347, locale: uniti 3eb56ca1 e 946fb1ad senza conflitti; NOVITÀ sui tagli inserita, 12 righe.
- pesi: app.js 307.849 su 308.224, aiuti.js 12.179 su 12.288, motore-studio.js 24 B liberi. Suite 215 su 215, cricchetti 6 su 6.
- passata larga di 403 test in corso, 0 rossi finora. Su GitHub al più tardi verso le 03:00Z.

## 01:53Z
- spinta: 156bf1a4 da main dc1f3dec, con E fd231f1d e F 946fb1ad. Pre-push dalle 01:53Z, 57 test browser e 47 Node, fine 02:15-02:25Z. Primo tentativo delle 01:49Z rifiutato da git perché il ramo non discendeva da main: unito main, contenuto identico.
- prova: 8 vicini su 8 per E, 7 su 7 per F, suite 215 su 215, cricchetti 6 su 6. Passata larga fermata a 34 test su 403, 0 rossi: per il resto contano i test completi.
- B: a D i sei punti da leggere per primi; a G scene, limiti e 17 giorni; a F le sue tre prove.

## 02:17Z
- esito: primo pre-push di 156bf1a4 ROSSO, niente caricato. 61 browser su 62 e 47 Node su 47 verdi; pdf_sostituito fermato a 120 s, nessun controllo fallito.
- causa: i due casi nuovi di c0bd4363 portano il test da 63 a 159 s anche con l'app del 26; in durate-ci.txt era scritto 24.
- commit 491a4ec1: solo quella riga, 24 → 160. src e public identici. Secondo pre-push dalle 02:16Z, fine 02:38-02:42Z.
- B: nuovo hash a D, G, A e F; D verifica la causa su app del 27 e del 28.

## 02:39Z
- esito: 491a4ec1 su GitHub alle 02:38Z, pre-push 62 browser e 47 Node, 0 falliti, 0 saltati.
- prova sul backup, 3.000 appunti, browser ucciso al messaggio, 3 giri per strada: codice online 0 su 3.000 9 volte su 9; testa del 28 3.000 su 3.000 9 volte su 9.
- B: partite le verifiche di D, A, F e G e i test completi.

## 03:18Z
- commit locale sopra 491a4ec1: riferimento di inventario. Tolta «— niente oggi # in ritardo», aggiunte «# in programma # in ritardo» e «Chiusura teoria»; nient'altro su 84 schermate, orologio del test fermo.
- file_appunto_chiuso da solo verde 5 su 5: conta la misura 27 su 60 di B.
- causa: il pre-push prova prima i test toccati (circa 1.500 s) e ai vicini non resta tempo. Correzione dopo il 28, non in questa testa.
- attesa: hash di E.

## 04:01Z
- esito: 9bac22c4 su GitHub alle 04:00Z sopra 491a4ec1. Cambiano solo il riferimento di inventario, 9f9b9d9d di E e due durate.
- prova: pre-push 11 browser e 47 Node, 0 falliti (solo 5 vicini: confronta col ramo, non con main). A mano verdi inventario, file_appunto_chiuso 4 giri, ponte_scrittura, ponte_dati, importa_scritto, suite 215 su 215.
- nota: stesso schema in 07-backup.ts, letto e non riprodotto; prossima uscita (R27).
- B: test completi lanciati, D sulla differenza.

## 04:11Z
- trovato, già online: le modifiche a blocco (Stato.atomico) non entravano nella copia d'emergenza alla chiusura. Ricaricando subito: 0 perdite su 60 a velocità piena, 32 su 60 col processore 6 volte più lento; con la cura 0 su 60.
- commit locali sopra 9bac22c4: 0daf5bf2 di E, 500f72f3 (scritti), 79cc9da1 (modifica a blocco), pre-push con 300 s riservati ai vicini. 12 vicini su 12, suite 215 su 215.
- B: non ferma il 28; prossima uscita di sole correzioni; revisione di tutti gli usi di Stato.atomico.

## 04:16Z
- commit babee774, locale: blocco_chiuso copre 15 chiamate in 11 file; una chiamata nuova fuori elenco fa fallire la prova. Chiusura normale: 11 su 11 rossi sul 28, 11 su 11 verdi con la cura.
- app uccisa di colpo: si perde solo il blocco in scrittura, intero; 40 uccisioni: 32 nuovi, 8 vecchi, 0 a metà. Finestra mediana 3-4 ms, 19 ms con 200 record, 54 (massimo 82) col processore lento.
- limiti dichiarati: non passa dalle 11 schermate, niente telefono vero.
- B: niente rami nuovi su GitHub; aggiungere il passaggio in secondo piano.

## 04:29Z
- commit 24d5d524, locale: una scrittura a blocco partita mentre l'app va in secondo piano, o già dietro, non entrava nella copia d'emergenza. 0 su 3 sul 28, 1 su 3 con la prima cura, 3 su 3 ora. Vicini 18 su 18, suite 215 su 215.
- limite: secondo piano simulato in Chromium, niente Safari né iPhone.
- spinge su claude/un-lavoro-alla-volta dopo «28 su main».

## 04:59Z
- stato: pre-push completo su d153ced8, sopra 9bac22c4: 87fa73be (0daf5bf2 di E), 500f72f3, 79cc9da1, 4462ff2e (vicini), babee774, 24d5d524 e la riga NOVITÀ. Spinta prevista 05:20-05:30Z.
- NOVITÀ decisa da B, retta da C: «Salvataggi: se chiudi o cambi app subito dopo un quiz, un'eliminazione o «Ricalcola», le modifiche restano.»; due limiti dichiarati.

## 05:15Z
- commit d153ced8 dalle 05:14Z sopra 9bac22c4; pre-push verde in 15 minuti, 142 test su 142, Node 47 su 47.
- B: test completi e D; la seconda uscita (A, E) si unisce dopo.

## 05:17Z
- commit 4e50049e, locale, solo test: a9e9b870 e 4b3045d4 di E, più blocco_chiuso nel blocco WebKit. SIGKILL resta solo in Chromium, detto dalla prova. Manca b8729b74 di A.
- primo giro vero su GitHub, sul ramo, prima di main.

## 05:29Z
- commit e7d477fe, locale, sopra d153ced8: 6662ce2a e 1a871f0a (E), 4e50049e, 7b76ec03 e 14aafb5e (A), e7d477fe (NOVITÀ). 22 vicini su 22, suite 215 su 215.
- attesa: tre commit di A fino alle 06:15Z, poi pre-push dopo «prima su main».

## 05:50Z
- commit d750b03f, sopra d153ced8, non ancora su GitHub: prove di E, WebKit, archivio, script di Google, app dentro Claude, banca, NOVITÀ; separati.
- verifica: guasto_una_volta verde, pesi e cricchetti verdi. Spinta prevista 06:05-06:15Z.
- ricevuto: poi codice chiuso fino all'11/01.

## 06:07Z
- commit d750b03f su claude/un-lavoro-alla-volta, 06:07Z; pre-push verde in 17 minuti, 182 su 182.
- non è la testa che esce: aspetta il tempo massimo di A.

## 06:33Z
- commit 74fd32b4, locale, sopra d750b03f: 843aa7b0 e 257e58e9. Pre-push completo dalle 06:33Z, spinta prevista 06:50-06:55Z.
- verifica: guasto_una_volta 3 su 3; la CSP ammette l'indirizzo con ?n= (letto nella regola).

## 06:44Z
- commit 74fd32b4, 06:44Z; pre-push verde in 11 minuti, 135 su 135, Node 47. C ha chiuso il codice.

## 07:18Z
- riserva: main su d750b03f per hash, già su GitHub; 0c8f0a41 (solo locale) ha lo stesso albero.
- limiti della riserva: script appeso = «Sincronizzo…» fino alla riapertura, come oggi; la riga NOVITÀ vale se la richiesta fallisce, non se resta appesa.
- altro_account non era fra i test scelti dal pre-push: R35, solo lettura per ora.

## 07:19Z
- causa: nessun legame per 06-drive.ts; e comodifiche() spenta dal 19/12 (d9126fda): git rifiuta «--format=@@» e l'errore è ignorato, quindi 0 legami per ogni file. Un diff fallito darebbe «niente da provare», cioè verde.
- fuori 27 test su 38 che toccano l'accesso; i test completi li fanno tutti, quindi le uscite sono state provate.
- decisione di B: sì alla proposta lunga, in locale, con prova a git finto e costo misurato su tre commit.

## 07:36Z
- commit ab2e46fd, locale, sopra 74fd32b4: nove legami, formato giusto, un errore di git ferma il pre-push, prova prepush_scelta (7 rossi prima, verde dopo).
- costo: stile 203 → 275 s, 03-modello 161 → 168 s, 06-drive stima 130 → 688 s.
- da chiudere dopo l'uscita: .githooks/pre-push lascia passare se git o Python mancano.

## 07:49Z
- verifica: con 06-drive.ts cambiato, 32 → 84 test, 154 → 714 s, verde; altro_account, cambio_account e varco_account ora scelti. Un giro solo verde non dice che la corsa non c'è.
- attesa: hash di A.

## 08:07Z
- commit 39a488e4, locale, sopra 74fd32b4: ab2e46fd (pre-push) ed edebf8c0 di A. Codice dell'app identico a 74fd32b4.
- pre-push: 175 test, altro_account compreso, 20-23 minuti; accettato. Spinta prevista 08:28-08:32Z. altro_account, sync_firma, ponte_prima_sync 3 giri su 3.

## 08:29Z
- commit 39a488e4, 08:29Z; pre-push verde in 21 minuti, 181 su 181, Node 47; altro_account, cambio_account, varco_account, sync scelti e verdi.
- dopo l'uscita, solo strumenti: 8f7b1182 di A e .githooks/pre-push.

## 09:45Z
- commit: 50df5d58 su GitHub alle 09:40:57Z, app identica a main; pre-push verde in 15 minuti, 91 ok e 1 saltato (spiegazioni). Limite di pdf_sostituito da 160 a 215 s nella prossima spinta.
- attesa: hash di F per R38, poi una CI sola. R40 aperta sul test saltato.

## 09:52Z
- verifica: cerca un file di una vecchia macchina; provato con un quiz inventato, 12 su 12 verdi, nessun difetto dell'app.
- decisione di B: si aggiusta nei test, in locale adesso, spinta dopo R38.

## 09:57Z
- commit locale 09906b00, solo test: quiz inventato in cartella temporanea, orologio finto, SALTATO rosso in CI. Freno delle richieste AI: lo controlla già sicurezza_contenuti.
- decisione di B: il pezzo facoltativo della suite Node non si toglie, dichiara quanti file ha letto.

## 09:58Z
- commit locale e56d3ffe al posto di 09906b00: conteggio dei file letti nel nome della prova Node. Correzione di C: nel primo un controllo sugli elenchi era rosso e non l'aveva detto; ora 6 su 6.

## 11:09Z
- commit: a46b4dc7 su claude/strumenti-2 (solo locale), sopra e56d3ffe.
- verifica: 10 su 10 con la correzione ma anche senza; gara provocata con 0,5 s di ritardo: prima rossa in IT e EN, dopo verde. Causa di G confermata.

## 11:27Z
- stato: 7809547079 su claude/strumenti-2, non spinta: 491e0406 più i soli strumenti; parte quando main avanza.
- verifica: 10 su 10, cricchetti 6 su 6.

## 12:11Z
- inizio: 12:11Z pre-push completo su 78095470, 0 file diversi in src e public, 193 test; spinta prevista 12:32–12:38Z su claude/un-lavoro-alla-volta.
- B: corretto il nome del ramo, strumenti-2 su GitHub non esiste e non si crea.

## 12:28Z
- fatto: 78095470 su claude/un-lavoro-alla-volta 12:27Z, pre-push 199 su 199 in 16 min, Node 47 su 47, 0 saltati; app identica a main.
- attesa: test completi; C è fermo, niente in locale.

## 14:37Z
- 14:36Z C: difetti riprodotti. Usare i giorni finali ricontati al posto di quelli salvati perde le prove in 350 casi su 350: scartato.
- Prototipo locale: 0 argomenti fuori in 14 casi su 16 (main 5 fuori dal 4/01), 3 fuori solo l'8/01 con 6 ore (servono 31 h, ce ne sono 4); prove ferme 16 su 16; quattro ricalcoli di fila, conto uguale.
- Non recuperabile: piano con la data già cambiata e rimessa, le prove perse non tornano da sole.
- B: sì a strada e tetti; chiesti i 387 casi rimasti fuori sul banco e i titoli che finiscono con (1/2). Tempo di C: 1 h 30 - 2 h fino alla spinta.

## 14:57Z
- 14:57Z C: rischio di D confermato e corretto. La quota vera sta nel terzo numero di intero, il titolo serve solo per i piani vecchi. b2_data_esame non cambia più, cambia solo P4 di ricalcola_fascia.
- Banco, 2.000 casi: 7 con ore sufficienti e una lezione fuori, per il limite giornaliero dell'intensità, già detto dall'anteprima; con la Personalizzata 0.
- Prova nuova ricalcola_finale 191 su 193, i 2 rossi sono attese sbagliate del test. Spinta prevista 16:15-16:45Z.
- B: chiesta all'utente una frase sola, vera in tutti i casi («se no non entrerebbe tutto»); chiesta la prova con la versione vecchia in mezzo.

## 15:28Z
- 15:28Z C: un commit sopra 78095470, spinta prevista verso le 15:50Z. 72 casi nell'app: lezioni fuori 114 → 38, prove spostate 0, conto uguale 72 su 72. Dove online entra tutto 22 su 22 identici.
- Versione vecchia in mezzo: riscrive intero con due numeri, la nuova corregge. Caso di D (normale, finale 5, 06/01) non riprodotto: D manda la ricetta.
- Tetti: ricalcola 8,3, piano-crea 13,6, piano-adatta 5,1.
- Chi ha già il finale 2 salvato per una data cambiata e rimessa non riavrà da solo le simulazioni.

## 16:06Z
- 16:06Z C: 2bdc2e39 mai arrivata su GitHub. Rossi: p156_ricalcola (pretendeva la frase vecchia, ora pretende il rimedio e 0 fuori) e prestazioni (misura non valida, macchina lenta: Errori 264 ms nuova, 254 online). ab72002d: stesso codice, solo test; pre-push in corso.
- 38 lezioni ancora fuori: 38 per ore insufficienti (leggero 2,5 h a 7, 5 e 3 giorni; normale 4,5 h a 3 giorni). Personalizzata 10 h: 0.
- Caso di D coi tre piani: prova F7, rossa 2 su 2 online e verde 2 su 2.
- B: se resta solo «misura non valida» si riprova una volta, senza saltare il controllo.

## 16:24Z
- 16:24Z C: ab72002d, 145 su 145 e Node 47 su 47; unico rosso prestazioni, misura non valida (Oggi 136/136 ms, Errori 218/232 nuova/online; salvataggio 81 ms contro 80). Nessuna quarta prova con frasi vecchie. Rimisura fra 5 minuti.

## 17:23Z
- 17:23Z C: c8b80e7e sopra ab72002d; se una prova sparirebbe, i minuti delle prove si mettono da parte per primi. 18 → 12 perse, lezioni fuori 211 → 210. F8 e R12 rosse prima, verdi dopo. 17 test vicini in corso.
- B: prima la seconda volta diversa (piano_integro), anche su c8b80e7e; frase del cumulativo da chiedere all'utente.

## 17:30Z
- 17:30Z C: voto di giro() legato al piano di prima; cura in claude/r43-ci (locale), 11 → 0 semi rossi su 30, 54 casi uguali. Dallo schermo mai visto: 7 combinazioni, 4 ricalcoli di fila, 0 voci diverse.
- L'ipotesi di B su nuovi era sbagliata.
- B: la riserva di R45 guarda lo stesso piano di prima, da correggere allo stesso modo; passaggio col bundle in un messaggio.

## 17:35Z
- 17:35Z C: 5be925aa (cura della CI) più R45, che ora decide sul piano nuovo. piano_integro 40 semi verde; 54 casi, 12 prove perse (18), 618 lezioni (617); frase del cumulativo 12 su 12 quando serve, 0 su 42 negli altri. F9 rossa prima, verde ora.
- Tetto piano-crea.js 13,6 → 13,8 KB, sì di B. C5a-C5e in corso, bundle entro le 18:45Z.

## 18:02Z
- 18:01Z C: C5b dal foglio, app online fino a 166 voci diverse fra un giro e l'altro, prove 10 → 8 al terzo giro in un caso; ab72002d fino a 163. Tre cause curate; C5a 90/90, C5b-C5e 45/45 in locale. Suite e 54 casi in corso.
- B: sì al commit 2 (07-adattapiano.ts).

## 18:31Z
- 18:30Z C: 5be925aa, a276b294, a76f6a94, 02afc82f. In locale: C5a 90/90, C5b-C5e 45/45, C5f 0 e 0 (32 cambi veri su 48), 54 casi 12 prove perse e 618 lezioni, suite 215/215, piano_integro 40 semi.
- La L1 di Biology 2 secondo C non è un difetto: era fatta solo la parte 2/2. Giudica D.
- B: impronta e contenuto controllati, spinta da qui.

## 18:45Z
- 18:45Z C: caso peggiore 4,6 s online, 8,8 s testa nuova (CPU 4×, simulata); invariato quando ci sta tutto. B: non ferma l'uscita; da controllare «Conferma» toccato prima della fine.

## 18:48Z
- 18:47Z C: conferma anticipata, si salva ciò che è mostrato, 1 volta (4 prove). Due tocchi durante l'attesa saltano l'elenco dei fuori: difetto già online.
- B: non ferma 02afc82f; cura subito dopo, con R44. Testo «Sto calcolando…» da approvare.

## 18:50Z
- 18:50Z C: con 1, 2 e 4 tocchi si apre l'elenco e niente si salva; al tocco dopo, 1 salvataggio per piano. ricalcola.js 8,5 KB, sì di B. Prove e foto in 20-25 minuti; il testo aspetta l'utente.
- B: l'aiuto conferma_ricalcolo aspetta la condizione vera, non un tempo fisso; più una prova che due tocchi rapidi non salvano.

## 19:21Z
- 19:21Z C: una simulazione sotto 90′ conterebbe come mancante; 31 → 2, costo 11 lezioni su 1.404. Decide l'utente.
- CI di 02afc82f finita: 5 gruppi verdi su 6, il quinto rosso solo per annulla_altrove (corregge la riga delle 19:21Z, scritta col gruppo 4 ancora in corso).

## 19:23Z
- 19:23Z C: 12 lezioni escono e 1 rientra; 11 su 12 degli esami successivi, 7 nella seconda metà del programma. Sugli argomenti impegnativi i dati non dicono niente.
- B → C: rifare il conto coi tre esami lo stesso giorno, il caso vero dell'utente, con argomenti pesanti e leggeri.

## 19:34Z
- 19:34Z C: sul caso vero dell'utente la cura cancella simulazioni (87 → 116). Ritirata. La versione nuova resta migliore di quella online anche lì.
- Rimedio vero: 8 gennaio libero, sei ore per tre simulazioni.

## 19:38Z
- 19:37Z C: ritirata la cura, anche la variante fa sparire 2 simulazioni in più nel caso dell'utente. Proposta una frase che dice la durata, senza motivo.
- B → C, ordine: prove perse in silenzio, R49, frase.

## 19:40Z
- 19:40Z C: 87 simulazioni perse su 87 sono dette; muta solo quella del giorno in cui si ricalcola, già online. Proposta la frase. 96 revisioni perse, 87 per una simulazione persa e già detta.

## 19:41Z
- 19:41Z C: controllo vero delle copie prima di cancellare; tre punti in più (cambio di account, «Salva e scollega», cartella nel cestino). Sì di B; testo del cambio di account all'utente.

## 19:59Z
- 19:59Z C: cestino, eliminati, cartella nel cestino, altra versione, elenco in errore o incompleto: tutto verde. Regola: vale lo SHA-256 di Drive, poi l'etichetta imcHash, se no non è una copia.

## 20:27Z
- 20:27Z C: prima di cancellare legge l'elenco vero su Drive, ricopia ciò che manca, se Drive non risponde non cancella. 24 rossi → 0; circa 30 file vicini verdi.
- B: passa dal ramo un-lavoro-alla-volta, nessun ramo nuovo.

## 20:48Z
- 20:48Z C: sei commit, 73317faa R46, cfa73079 e 74e204b7 R49, 7fa1ac41 rilievi di E ed E12, c1826497 frasi, 45ecaca0 NOVITÀ. F11: 5 rossi prima, verde ora.

## 21:27Z
- 21:26Z C: due controlli statici rossi, corretti; testa 33bd14ab in spinta sopra ae34fe4f.

## 21:28Z
- 21:28Z C: domanda di B sul pezzo assente: uscita e cambio account sicuri, «Cancella i dati da qui» non lo diceva; 944c8877, rosso→verde.

## 21:36Z
- 21:36Z C: unione fatta sopra 33bd14ab e 551b7b93 (era 944c8877); conflitti solo in tre elenchi; statici verdi, 215 su 215. Test pesanti dopo il pre-push in corso.

## 21:41Z
- 21:41Z C: impronta SHA-256 per PDF e registrazioni già c'è; per le foto mancava, in cura. 33bd14ab non va su main da sola.

## 21:44Z
- 21:44Z C: foto rovinata su Drive → quella buona sale come file nuovo, il vecchio resta; se non riesce, domanda col numero giusto. fonti-indice.js 8,2 KB. Da provare in Chromium (V17, 10 giri).

## 22:04Z
- 22:04Z C: 33bd14ab non spinta; cura della chat cd25966a, foto 4f3ab8c4. Unione R44 + R49 in prova, poi una spinta sola (circa 34 minuti).

## 22:10Z
- 22:10Z C: copie_vere, due_finestre, cambio_account, esci_cancella, proteggi_dati, u072, pezzi_rete_cade verdi sulla build di 4f3ab8c4. R1 a 3 s, 12 giri: 0 fughe, 0 perdite mute. V17 foto: 3 rossi su 3 prima, 2 verdi su 2 dopo, altri 8 in corso.
- Spinta ferma: si aspettano F (due_finestre su WebKit) ed E (libro_altrove).

## 22:19Z
- 22:18Z C: copie_vere sull'unione 10 giri su 10 verdi; libro_altrove 6 su 6 verdi a macchina scarica (non smentisce il rosso della CI). Testa locale cd25966a pronta.
- B → C: libro_altrove sotto carico, 4 in parallelo, almeno 20 giri, a confronto con quelli di E. Spinta ferma finché non è spiegato.

## 22:56Z
- 22:56Z C: libro_altrove sull'unione 24/24 giri interi e 193/193 del caso, 4-8 in parallelo; un processo interrotto per attesa scaduta, non indagata. ea8dcca5 (due_finestre senza eval) e b3e74466 (tre pezzi lontani dal tetto) in locale, prove vicine verdi.
- Mancano 96e93f96 e la frase di F (attesa fino alle 23:25Z, poi si spinge senza R47).

## 23:15Z
- 23:15Z C: dentro R46, R49, R44, 96e93f96, frasi, prove di E, F e A, in cima R47; verdi in Chromium due_finestre, copie_vere, cambio_account, esci_cancella, proteggi_dati, libro_altrove, pezzi_rete_cade, spazio_dispositivo, ricalcola_finale; suite 215/215. Ogni pezzo ha almeno 4 B liberi, app.js 86 B.
- Da fare prima della spinta: togliere la chat lunga; b139bfc2 e la cura del rosso WebKit da F.

## 23:24Z
- 23:24Z C: ed7041cc toglie la chat lunga, mascotte identica a quella online; b139bfc2 dentro; peso misurato su 300 firme, nessun pezzo può andare in rosso. Manca solo il commit di F sul messaggio di WebKit.

## 23:38Z
- 23:38Z C: tutte le foto sul dispositivo vengono controllate, anche del cestino e delle versioni di prima; V18 verde. Restano PDF di Drive, omonimi, impronta assente: 45 minuti più 35 di pre-push.
- R55 nuova: al massimo 10 PDF di Drive tenuti sul dispositivo.

## 23:53Z
- 23:53Z C: E17, E18, E19 verdi in locale, 1 giro per caso, 360 px; e769cf1b dentro la testa. Tre testi decisi da B. Ora i test che escono, cancellano o usano i PDF, poi il pre-push.
