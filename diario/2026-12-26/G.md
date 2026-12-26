
## 00:23Z
- verifica pagina aperta a lungo, VERDE: 60 parti di lezione, 300 carte, 10 quiz, 10 PDF, 200 cambi di scheda; memoria +25% (limite 50%), Oggi 19 ms, 0 errori; perdita messa apposta +438%, rosso.
- verifica mezzanotte, 3 giri per scena: minuti, carte e «Chiudi la giornata» giusti. Rosso basso-medio: «Fine sessione» dopo mezzanotte, correzione a mano, 50' diventano 70'.
- verifica voto annullato, VERDE su due dispositivi; quello tornato ieri era un artificio del banco.
- domanda: due «giorni di fila» diversi in Progressi e rituali. B: con «Tempo di studio», dopo l'11/01.
- B → G: scena dei tre piani AI dal 7 al 9 gennaio, con soli quiz creati; rossa adesso, da rifare sulla cura di F e sulla testa del 28.

## 00:36Z
- verifica: tre piani AI, soli quiz dai PDF, 0, 3, 12 e 60 domande, due dispositivi; su b8f24275 rossa in 4 combinazioni su 4 (limiti 1, 5, 6, 7): l'8/01 nessuna simulazione parte.
- banco provato con una cura finta (verde) e con sei guasti (tutti scattano); limite 7 mai visto verde.
- avvisi per F: filtrare per pianoId e non per materia; trovaScheda serve anche in apriMisto, revisione e Cattura.salva.
- B: domanda copiata una volta sola, nel commit di F; quiz cumulativo da Oggi in un commit a parte, solo se la simulazione è verde. G prova che cosa succede ai quiz dopo «Ricalcola».

## 00:41Z
- verifica: dopo «Ricalcola» i quiz restano legati, 4 su 4; con un piano rifatto e il vecchio eliminato seguono solo a titolo identico; con titoli diversi restano salvati ma senza argomento.
- avviso per F: usare materialiPiano e guardare anche unitaFuori.
- difetto medio-basso: senza 120 minuti liberi la simulazione sparisce senza avviso; «Ricalcola» la rimette quando c'è posto. B: nel 28 una riga nella nota del piano (C).

## 00:49Z
- verifica: materialiPiano senza unitaFuori perde i quiz degli argomenti fuori calendario (3/12/60 → 0/11/54); passato a F.
- difetto H, serio, già online: in «Ricalcola» un taglio, anche il «Consigliato», con poche ore toglie quiz cumulativo, simulazione e revisione senza avviso. Un piano: 12 su 12 fino a 2 ore al giorno, 0 su 24 da 2,5 in su; senza taglio mai.
- B: nel 28 avviso prima di confermare e «Consigliato» solo a chi tiene la simulazione, a C; posto riservato dopo l'11/01.

## 00:51Z
- misura, tre piani, 2-4 ore in tutto: 0 tagli su 13 tengono tutte le simulazioni; senza taglio 3 su 3 da 3 ore in su, 1 su 3 a 2 ore.
- quindi la regola decisa da B alle 00:49Z non curava il caso. Nuova: un taglio che toglie una simulazione che altrimenti ci sarebbe non è mai «Consigliato».
- scena H pronta, limiti H1-H7, H1 e H2 rossi sull'app di adesso.

## 00:52Z
- verifica: 17 calendari su 17 identici in due giri a 4, 3,5, 3 e 2 ore; H7 rosso a 4 e 3,5 ore sull'app di adesso, H4 passa a vuoto, H1 e H2 rossi.
- B: due impronte separate, orari e titoli, perché un altro commit di C cambia i titoli della settimana finale.
- stato: aspetta gli hash di F, di C e del 28.

## 00:55Z
- verifica: orari e titoli separati, base 17 su 17; guasti messi apposta tutti visti. H8 (ogni revisione ha la simulazione il giorno prima) rosso in 2 casi su 17 sull'app di adesso.
- avviso: nella scena del piano rifatto il limite 12 resta rosso finché manca la simulazione di Biologia, effetto previsto.
- stato: aspetta gli hash.

## 01:26Z
- verifica a353b9ce: 8 scene su 8 verdi (base, Ricalcola, fuori calendario), tutti i limiti; col piano rifatto rosso solo per il difetto G, a C.
- quattro errori del banco di G corretti senza toccare i limiti; sul codice di prima (b8f24275) il banco corretto dà ancora 12 rossi.
- ora: due giri completi su 3eb56ca1.

## 01:36Z
- verifica, scena 7-9 gennaio: 11 su 12; la rossa è il piano rifatto con i vecchi eliminati dopo, difetto G, a C. Coi vecchi eliminati prima tutto verde.
- «Annulla» non è nella scena di G. Ora: giro completo su 946fb1ad.

## 01:47Z
- verifica, scena 7-9 gennaio sulla testa finale di F: 11 su 12, stesso esito del giro prima; 28 simulazioni su 28 pescano da tutti gli argomenti che hanno domande.
- la rossa è il difetto G: nel 28 arriva solo l'avviso, il posto riservato dopo l'11/01. Rosso noto.
- non coperti: quiz senza piano, piano reale dell'utente, telefono vero, Safari.
- attesa: testa del 28.

## 02:02Z
- verifica: limite 14 fissato prima della testa (sha256 2ffe443201e4ae4c…): 7, 8 e 9 gennaio le prove del giorno coincidono in piani, Oggi, Calendario e Studio › Piano. Verde 6 su 6 su 946fb1ad, rosso 6 su 6 su 6bef65c1.
- stato: attesa automatica di 156bf1a4, poi 12 scene, H1-H8 a 4, 3,5, 3 e 2 ore, 17 giorni, prove fatte e Ricalcola; circa 20 minuti.

## 02:54Z
- verifica 491a4ec1, primo blocco, un giro: 11 scene su 12 con tutti i 14 limiti; nessun rosso nuovo. Nel rosso noto l'avviso compare nella nota del piano.
- in corso: H1-H8, 17 giorni, prove fatte prima di Ricalcola.

## 02:59Z
- verifica 491a4ec1: scena 7-9 gennaio 11 su 12; H1-H8 verdi a 4, 3,5, 3 e 2 ore, l'avviso compare sotto ogni taglio prima di confermare, nessun «Consigliato» toglie una simulazione; ore e giorni identici alla base in 17 combinazioni su 17.
- 17 giorni, tre ritmi: limiti 1-7 verdi; apertura +22-33% (limite +50%).
- difetto B curato: dopo «Ricalcola» le prove fatte restano, 3 momenti su 3.
- errore della sonda su H3 corretto e resa più severa, limiti invariati, scritto in LIMITI-H.md.
- B: aggiornamento dal 27 al 28 con dati presenti, due versioni insieme e ritorno al 27, prima di pubblicare. Limiti: 0 persi, 0 doppi, 0 spunte che tornano indietro, 0 errori.

## 03:00Z
- stato: dc1f3dec → 491a4ec1, tre casi con i limiti di B, fine prevista 03:35Z. Dal diff: 41 file cambiati in src/, nessuno in public/.

## 03:19Z
- verifica provvisoria dc1f3dec → 491a4ec1: caso 1 verde (con rete, senza rete, rete caduta dopo 30 file: resta il 27 intero e poi passa al 28); caso 3 verde (ritorno al 27 con dati del 28, uso, Ricalcola, ritorno al 28).
- caso 2, due versioni insieme: verde, salvo un rosso vecchio identico fra due 27: ripasso spuntato senza rete mentre l'altro ricalcola con un taglio, la voce esce dal piano. Dopo l'11/01.
- manca: simulazione lasciata a metà sul 28 e ripresa sul 27.

## 03:36Z
- verifica definitiva: casi 1 e 2 verdi (192 record su 192; senza rete; rete caduta a metà; due versioni insieme), 0 persi e 0 doppi.
- caso 3, ritorno al 27: dati interi, ma una simulazione lasciata a metà sul 28 si riapre solo sul 28. Regola: dal 7 al 10 gennaio si corregge in avanti.
- già nel 27: una simulazione a metà si riprende solo sul dispositivo dove è nata. DA DIRE ALL'UTENTE.
- limiti: servizi finti, Chromium, un giro per caso definitivo, build locali.

## 08:58Z
- stato: iniziata alle 08:55:18Z; unione di 39a488e4 in 7682be83, 0 conflitti, build verde, suite non ancora lanciata; spinta in corso.
- verifica: app.js 308.007 B gzip, margine 217 B sul tetto di 301 KB.
- decisione: vista e stili della Home in un pezzo a richiesta, niente in style.css: a interruttore spento non si scarica niente in più.

## 09:14Z
- commit ef79412d: chiaro, scuro, iPad, dall'app in Chromium con dati finti. Dalle 08:55:18Z: gira alle 09:02, foto alle 09:13. Non è la Home finita.
- provvisorio: barra di oggi, nessun interruttore, iPad pieno a metà, 22 attività apposta. test/home_rami.py scritto e mai lanciato; suite in corso nel pre-push dell'unione (il primo giro rosso perché mancava Playwright per Python).
- decisione: oltre 7 righe Oggi si divide in mattina, pomeriggio, sera, senza orario. B: cinque correzioni e 9 KB per home-nuova.js; chiesto come è passato ef79412d mentre il pre-push girava.

## 09:18Z
- ef79412d era passato dal pre-push normale: tre immagini, nessun codice da provare. Nessuna scorciatoia.
- causa: «Adesso» viene dal motore, «Prossima» era una riga di G in ordine d'orario. Decisione: decide il motore in tutti e due i posti.
- trovato leggendo: possibile «Niente in scadenza» con lezioni da fare, nell'app di oggi. B → F: riprodurre (R38).

## 09:28Z
- commit in attesa di spinta: c00128d3 Home dietro interruttore, 341e26b9 foto, a2e099f6 testi e flashcard, ae88c1c9 dati di E. Cinque punti di B fatti.
- tempo misurato 31 minuti; stima del resto 2 h - 2 h 45, da rifare dopo Studio.
- app.js: 86 byte liberi con l'aggancio, la correzione di F ne chiede 95: da risolvere fra G e F.

## 09:38Z
- stato: 393 test su 748, circa 113 minuti, perché il confronto parte da un ramo vecchio di 474 commit. 28 fatti, tutti verdi.
- decisione di B: aspettare; un ramo nuovo vorrebbe il permesso dell'utente. home_rami in «Fumo WebKit» solo sul ramo di G. Intanto elenco di Studio e foto aggiornate.

## 09:52Z
- inizio 09:47:26Z. Commit locali: 80f13419 elenco delle funzioni di Studio, 2f29bec1 home_rami nel fumo WebKit.
- stato: pre-push della Home 38 verdi, 0 rossi alle 09:50Z. Decisione di B: pagina di prova con Home e barra insieme.

## 10:00Z
- fatto: cinque voci, ingranaggio in alto, riga «Appunti e mappe» in Studio, «Layout di prima» in due tocchi. 13 minuti misurati.
- verifica: barra_rami verde a 360, 414, 820 e 1180 px, chiaro e scuro, testo x1,3. Mancano WebKit, iPhone, VoiceOver, suite a interruttore spento.
- decisione di B: rami.js 6,5 KB; app.js di main resta a 301 KB.

## 10:05Z
- fatto: «Impostazioni» una volta sola, con prova; fondo della Home sempre sopra la barra (88 px, 115 px col testo x1,3); trasparenza uguale al layout di oggi. Foto aggiornate nella stessa pagina.
- peso: app.js 308.176 B, rami.js 6.163 B. Attesa: fine del pre-push della Home (59 verdi alle 10:05Z), poi main con R38.

## 10:24Z
- commit locali: fa63b8ac barra, 79737ead alleggerimento (22 byte tolti). barra_rami e home_rami verdi.
- attesa: fine del pre-push verso le 11:13Z, poi unione con main.

## 10:32Z
- stato: prima spinta fermata dal limite di un'ora; ripartita alle 10:31Z da bddbedb4, stima 107 minuti su 120.
- correzione di G: due controlli sulle sue prove erano rossi e non se n'era accorto; ora 12 su 12.
- decisione di B: la pagina privata di prova la pubblica G per questa volta, B la controlla prima di darla all'utente.

## 10:48Z
- verifica: spinta fermata, rosso falso in ripristina_copia (gara di tempi, presente anche su main); corretta, 6 su 6 verdi.
- decisione: pallino di Drive spostato sull'ingranaggio nel layout nuovo; ad accesso scaduto Impostazioni mostra in cima «Accedi a Google Drive».

## 10:51Z
- verifica: pagina «Prova layout» creata (07f0191a, 145 file, nessuna capacità, TUTTO OK); non si dà all'utente prima di N59.10.
- stato: N59.10 iniziato alle 10:50Z; spinta di sicurezza su 2db5b9b4 dalle 10:49Z. B approva le scelte.

## 11:13Z
- verifica: N59.10 fatta in locale (4b99e166, f8176e55); home_rami, barra_rami e controlla.py verdi; foto affiancate consegnate alle 11:13Z. Non fatti: suite intera, WebKit, iPhone, VoiceOver.
- domanda: fondo liscio o tinta gialla prima dell'esame.

## 11:27Z
- commit: c3f6cb40, i quattro punti di B e il pezzo comune rami-voci.js (locale).
- stato: pagina «Prova layout» 1798284259-0874; inizio N59.4 Studio.

## 11:38Z
- fatto: schizzo di Studio «un giorno alla volta», 8 foto e pagina da toccare, commit locale 868d1c52; in attesa del sì.

## 11:42Z
- fatto: schizzo completato (dentro «Il piano», due piani con etichetta, riga «Prepara la giornata», tre correzioni), commit locale 36298839; 54 aperture su 54 col pannello sopra la barra. Non verificato: iPhone, WebKit, VoiceOver, testo grande.
- B: il sì dell'utente c'è, codice partito. Accettato: la riga «Prepara la giornata» può spingere le quattro radici sotto la barra.

## 11:43Z
- inizio: 11:43Z, codice di Studio a mappa. Stima: foto 12:20Z, prove e tabella 12:50Z, spinta esclusa.
- attesa: spinta di sicurezza 2db5b9b4, 81 prove su circa 393 alle 11:42Z, 0 rosse; a questo ritmo finisce verso le 15:00Z, non alle 12:40Z.

## 11:53Z
- fatto: abddcb1a (solo locale), Studio e Home › Oggi con la stessa vista; tsc e build puliti; home_rami e barra_rami ROSSE, da adattare ai pezzi nuovi.
- B: sì ai tetti sul ramo di G, rami-voci.js 12,5 KB e studio-rami.js 5,5 KB; ogni controllo vecchio deve avere il suo sostituto.

## 12:07Z
- fatto: 82f230f1 (solo locale), foto affiancate; home_rami e barra_rami verdi; prestazioni rossa fino al tetto nuovo.
- prova mancante: anello, Studio, niente tinta, 0 richieste a spento, Traceback; suite intera, WebKit, iPhone, VoiceOver mai fatti.
- attesa: spinta di 2db5b9b4, 120 ok, 0 rosse.

## 12:17Z
- fatto: studio_rami.py verde (12 gruppi, anello 20 casi, niente tinta, 0 pezzi chiesti a spento); controlla.py rosso su Traceback, provato; main 491e0406 unito in locale, f6e21b10, prove da rifare.
- correzione: a interruttore spento la pagina non chiede i pezzi nuovi, ma il service worker li mette in cache a tutti (circa 27 KB).
- inizio: «Adesso» nell'ordine del piano e foto con tre materie 12:45Z; prove complete 13:05Z.
- B: sì a un numero solo per i ripassi (CodaRipasso.conta) e a «Bio, comprensione».

## 12:36Z
- fatto: ebea22ac e 3384e339 (locali), una funzione sola per Home, Oggi e Studio; daPiano() senza parametro uguale a main in 280 stati su 280; prove mirate verdi.
- prova mancante: suite intera, WebKit, iPhone, VoiceOver, B9, B11.
- B: sì al tetto di rami-voci.js a 13,5 KB sul ramo di G; chieste tre correzioni prima della spinta.

## 12:56Z
- verifica: spinta di 2db5b9b4 CADUTA, 427 prove Python verdi ma 5 Node rosse; difetti di G; ramo su GitHub fermo a ef79412d.
- fatto: corretti i cinque; riga «Prepara / da ripassare» affiancata, da 112 a 52 px; da_piano.py fissa, 280 su 280; B9 20 su 20; «I piani» non riapre più lo step di un corso (S15).
- attesa: foto, copia di sicurezza, «Prova layout», poi una spinta sola, circa 13:15–15:10Z.
- B: regola nuova, prove Node e cricchetti prima di ogni spinta.

## 13:00Z
- fatto: foto nuove, pagina 0388e216 versione 1798289985-d9fb; B le ha riguardate e mandate all'utente.
- verifica: verdi 47 Node su 47, base 215 su 215, studio_rami, home_rami, barra_rami, rami_ritorno, da_piano.
- prova mancante: circa 390 Python (le fa la spinta), controlla.py su questo codice, WebKit, iPhone, VoiceOver; in corso prestazioni, cricchetti Python, mascotte_novita.
- attesa: copia di sicurezza, «Prova layout», spinta unica.

## 13:05Z
- fatto: «Prova layout» a 1a3bcc20; copia di sicurezza privata, provata da G (ricostruisce lo stesso albero).
- B: riconfrontati dal server i 147 file (impronta 04423cdb…) e la copia (74e6e08e…).
- stato: spinta su 60ca45a8 partita 13:02Z, fine prevista 14:55Z.
- prova mancante: circa 390 Python (nella spinta), WebKit, CI, iPhone, VoiceOver, B11.

## 13:10Z
- fatto: 5ffed05d, locale; S13 rossa prima e verde dopo; daPiano() senza parametro 280 su 280.
- prova mancante: Node intera, suite base, altre Python e WebKit sulla versione finale.
- B: sì alla riga di avviso nella pagina dell'attività, con foto per l'utente.

## 13:26Z
- 13:28Z G: 72bd7699 locale, riga «La comprensione è giovedì 19 / Di solito viene prima», il tocco apre quella voce con «Sposta». 47 Node su 47, base 215 su 215. Non girati: barra_rami, circa 390 Python, prestazioni completa, WebKit, suite a interruttore spento, VoiceOver vero.
- Calendario iniziato dal mese; stima 2 ore più circa 1 h 55 di spinta.
- B: tetti approvati sul ramo di G; una spinta sola dopo 60ca45a8.

## 14:01Z
- 14:01Z G: bd942fc5 (pezzi comuni, conto unico) e 05547a8a (Calendario). 12 prove verdi sul codice finale; pesi_chunk rosso su due tetti, ora approvati da B.
- Mese con 1.500 eventi, CPU 4 volte più lenta: 109 → 92 ms ad aprire (prima del conto unico, da ripetere).
- Difetto di prova trovato e corretto da G: C13 verde a vuoto; rifatta, ha trovato il testo al 200% una lettera per riga nella settimana, corretto.
- Non girati: 47 Node, base, interruttore spento, circa 390 Python, WebKit, VoiceOver, telefono vero, parte di B16 e B17.
- B: foto mandate all'utente; quattro ritocchi chiesti a G.

## 14:15Z
- 14:15Z G: 484a35db e d824ee4a, solo in locale. 15 azioni per 10 giri: record uguali 150 su 150; 0 scritture guardando; impegni lontani 60 su 60; B20 97 → 78 ms ad aprire il mese. Tabella 20 completa. Raccolta unica dei difetti in comune_rami.py contro i verdi vuoti. pesi_chunk verde.
- Correzione: le sessioni del piano non si trascinano nemmeno oggi (08-viste.ts:460, verificato da B). D aggiorna B16.
- 60ca45a8 in spinta, 108 prove verdi, limite 15:03Z; se scade non si ripete, si spinge la testa unica.
- Non girati: 47 Node, base, prestazioni completa, interruttore spento, circa 390 Python, WebKit, VoiceOver, telefono vero.

## 14:48Z
- 14:49Z G: 97cdde81 e a91d638c, solo in locale. Icona accanto all'ora, orologio su «Vedi a ore», conto degli scaduti in rosso, foto della settimana 9-15 novembre.
- Promemoria scaduti: riquadro in Home (home_rami R21). Con uno scaduto «Rimaste indietro» perde la scritta «Sposta», il tocco apre lo stesso elenco.
- «Sposta» 10 su 10 da tre strade; B12 con 976 occorrenze e 58 promemoria, 0 differenze.
- Spinta di 60ca45a8: 394 prove su 420, nessun rosso, limite 15:03Z.
- B → G: spinta a pezzi, gancio intatto, cartella ferma al commit provato.

## 15:05Z
- 15:01Z G: 60ca45a8 spinto, pre-push verde in 6.980 s, 424 ok, 0 falliti, 1 saltato, più 47 Node. eefd51ac unisce main 78095470, solo in locale; src e public identici ad a91d638c.
- B: CI su 60ca45a8 come primo segnale; sì alla spinta di eefd51ac dopo Node, base e prestazioni; suite intera a interruttore spento in CI. G comincia lo schizzo della Biblioteca, senza codice.

## 15:07Z
- 15:08Z G: su eefd51ac 47 Node su 47, base 215 su 215, prestazioni complete verdi (app.js 300 KB su 301). Spinta dalle 15:20Z, dopo la CI di 60ca45a8.

## 15:13Z
- 15:14Z G: schizzo e tabella vecchio → nuovo, nessuna funzione persa nella tabella; 70 combinazioni fra 320 e 1180 px senza scorrimento di lato. Testa locale 11de51ec, codice uguale a eefd51ac.
- B: 8 schermate guardate, 0 errori. Chiesti lista oltre 8 libri e libro aperto sempre in vista.

## 16:10Z
- Versione 1798300860-e3cd, provata da B: 0 errori a 360 px e iPad, «Leggi» sempre in vista al tocco.
- Correzione di B: la lista non accorcia lo scorrimento (57 px a libro come i riquadri), il vantaggio è il titolo intero.
- Per il codice: riga del libro aperto evidenziata e pannello fermo su iPad, titoli lunghi su due righe.

## 16:11Z
- 16:11Z G: 11de51ec non arrivata, calendario_azioni oltre i 120 s (lenta, non rotta: ora orologio finto, 61 e 27 s). aca9be62 in locale: interruttore in Aspetto, titoli lunghi (rami_testate, 208 schermate, 62 difetti → 0).
- quiz_foglio: 28 su 28 da ramo e main, instabile, a F con il legame di set_pilota.
- Spinta fra 30 e 35 minuti, se livelli.py è verde.

## 16:22Z
- 16:23Z G: livelli.py verde su aca9be62 (1.344 schermate), spinta partita alle 16:21Z, arrivo 16:42-16:50Z.
- Biblioteca: biblioteca-rami.js disegna soltanto, stato e azioni restano in 07-bibliotecapagina.ts; 6-7 KB, tetto 7 KB approvato da B sul ramo; stima 1 h 30 di codice e prove più 20-25 minuti di pre-push.

## 16:43Z
- 16:43Z G: pre-push verde, 206 ok, 0 falliti; testa unica per CI e per D (B1-B20). Biblioteca cominciata, solo in locale.

## 17:10Z
- 17:10Z G: funziona a interruttore acceso, non spinta. 300 libri, processore 4 volte più lento: apertura di un libro 145 → 63 ms (oggi 46), cartella 122 (120), selezione 91 (123). Tetto biblioteca-rami.js 7 → 7,25 KB, sì di B, solo sul ramo.
- Da fare: WebKit, casi sui file, foto per l'utente, spinta dopo D su aca9be62.

## 17:16Z
- 17:16Z CI 51977208255: 9 lavori su 10 verdi; studio_rami S3 rosso nel gruppo 4/6, -78 px a due altezze. A G: riprodurre prima di correggere, prova non allentata. D continua sulle altre soglie.

## 17:27Z
- 17:27Z G: studio_rami S3, «Altre» a 640,36 px qui e 639,95 in CI; stesso rosso spostando la mappa di 0,41 px. Prova corretta, soglie uguali, rossa se l'app salta di 40 px. ae7cd068 in pre-push.
- Biblioteca, 14 controlli sui file verdi con Drive simulato: 50 PDF insieme, copia ferma a 23 su 50 e ripresa, cestino e «Annulla».
- B: niente CI su ae7cd068; una testa sola con cure e Biblioteca.

## 17:48Z
- 17:47Z G: testa unica 5ee2ddb8 (S3, 2 px, revisione nel blocco, due difetti di E, Biblioteca), prove locali verdi, spinta in corso. Prova C14 cambiata: «Altro del piano» solo se non c'è nessuna voce di studio.
- Foto: artifact 8SG7jG79xTmU63nX5D9JYV. Schizzo di Wind: PUVoXyHCRUSVbSVVqsJLpm. Visti da B, 0 errori a 360 px.
- Domanda all'utente: chat di Wind salvate sul dispositivo, sì o no.

## 17:54Z
- 17:54Z G: codice scritto sopra 5ee2ddb8, prove da girare. «Inizia» apre la lezione, o l'attività nella mappa senza timer; «Prepara tutti» in una riga; lente tolta, «Cerca in tutta l'app» in fondo ai risultati.
- Tetti sul ramo, sì di B: rami-voci.js 14,5 KB, biblioteca-rami.js 7,5 KB. Testa su GitHub verso le 19:00Z.

## 18:33Z
- 18:33Z G: 809d385f, 1dc25678, 631f271c. Locale verde: base 215/215, cricchetti, prestazioni, 10 prove dei rami, prepara_tutti e prepara_guasti. Non girati: CI, suite a interruttore spento, WebKit, livelli.py, VoiceOver, telefono vero.
- S13 di studio_rami e R7 di home_rami ora seminano domande vere; asserzioni uguali. Da far guardare a D.

## 18:35Z
- 18:34Z G: stessa pagina, versione 1798310081-9063; contrasto del grigio 6,7:1 in chiaro e 8,0:1 in scuro. Visto da B: 0 errori a 360, 820 e 1180 px. Non provato su iPad e telefono veri.

## 18:36Z
- 18:35Z G: tetto 6 KB, circa 60 minuti. Riprendere una chat: circa 500 token in più a domanda, 2.000 al massimo, stima.
- B: tetto totale delle chat 200.000 caratteri, copia d'emergenza prima di tutto, prova con due finestre (R44). Schermate solo dopo il sì dell'utente allo schizzo.

## 18:52Z
- 18:52Z G: 236 prove verdi e una rossa (chunk_guardie), curata senza toccare l'elenco delle eccezioni; pre-push ripartito alle 18:50Z. Intanto salvataggio delle chat in locale.

## 18:54Z
- 18:54Z G: archivio imc-chat separato, una riga in 06-privacy.ts sul ramo. Aperto: due finestre, una ferma oltre 3 s, finché R44 non è unita.

## 19:09Z
- 19:08Z G: 9e91a01f su GitHub, pre-push verde. 63848780 archivio delle chat, locale, 4 mutazioni rosse. Finestra ferma oltre 3 s: aperto, aspetta R44.
- Trovato: disco davvero pieno non riconosciuto (DataError), difetto di oggi. A F, R47.

## 20:15Z
- 20:14Z G: Wind a mappa, chat, elenco, carattere; «Inizia» sui ripassi; quattro difetti di E in Biblioteca; WebKit 414 px (prova vera solo in CI). In spinta.
- Aperti: finestra ferma (aspetta R44), «?» fuori da Wind (N59.7), carattere doppio in Impostazioni, segnaposto a 320 px, .masc-chat da provare.

## 20:21Z
- 20:20Z G: difetto confermato, stessa regola su main; cura provata in Chromium, non applicata. «Cerca nelle chat» compare da 6 chat.

## 20:32Z
- 20:32Z G: 199 prove verdi, 2 Node rosse, curate in c98786a6; rispinge.

## 20:44Z
- 20:44Z G: db5d1da1, la sola regola CSS non bastava (fine risposta fino a 430 px sotto); ora fondo in vista. WebKit e telefono vero non provati.

## 20:49Z
- 20:48Z G: Wind a mappa, chat salvate, Biblioteca, «Inizia», cura WebKit. CI lanciata da B.

## 21:07Z
- 21:06Z G: 82b1c156, chat lunghe di Wind, applicabile da sola su main. Testa b68623e3 in spinta.
- G: Impostazioni a mappa iniziate, stima 22:45Z.

## 21:19Z
- 21:19Z G: b68623e3, pre-push verde (608 s). f06ba747 in spinta. Impostazioni costruite, 8.157 B, non ancora provate.

## 21:27Z
- 21:27Z G: impostazioni_rami verde in Chromium, 87 comandi e 132 misure; a testo 1,5 trovato in foto un difetto che la prova non vedeva, prova resa più stretta. Tetto 8,5 KB.

## 21:34Z
- 21:34Z G: f06ba747, pre-push verde (606 s); la CI parte da sola, coi numeri di WebKit per R8 e R21. barra_rami B3 ora pretende i Promemoria da Calendario.

## 21:52Z
- 21:51Z G: Impostazioni a mappa, 32d98ac3 + 84ed1fbf in spinta; un difetto sul Calendario visto nelle foto e curato, prova I11.
- B: foto guardate; il foglio «Barra e vista iniziale» nomina sezioni che col layout nuovo non ci sono.

## 21:54Z
- 21:54Z G: riga in «Le tue chat» con «Ho capito», la chat aperta si risalva intera; prova simulata. Frase all'utente.

## 22:00Z
- 21:59Z G: pagina della barra riscritta, provata coi tocchi; interruttori tenuti. B aveva proposto di toglierli: sbagliato, hanno effetto.

## 22:12Z
- 22:11Z G: 84ed1fbf su GitHub; e9529348 e c97b0059 in spinta. Chat lunga: stesso difetto anche a pagina intera, rosso e poi verde.

## 22:38Z
- 22:37Z G: la firma della build sposta il gzip di 2-4 B, chi sta a 1 B dal tetto è rosso il 5% delle volte. Regola per A, C, D, E, F, G: 4 B liberi in ogni pezzo.
- G: 24f94321, 8190a3a0, 7120c07f, 097ed466 in spinta; Accedi in un tocco da Home.

## 22:54Z
- 22:54Z G: 097ed466 non spinta, home_rami R12 leggeva prima del pezzo dei materiali; prova curata (rossa rallentando il pezzo, poi verde). Riga di Drive in Home: solo quando Drive chiede di rientrare, mai a rete assente. Segue una testa nuova.

## 23:05Z
- 23:05Z G: commit 4f3587a5, 7f6af1ca, 286689bf, 70b27328 in spinta, 7c7fc930 e eaf81dc1 dopo. Disco pieno vero 7/7: nessuna perdita, le chat di Wind non cedono il posto (corregge quanto detto alle 21:54Z). Foto della riga di Drive pronte.

## 23:19Z
- 23:18Z G: 70b27328 su GitHub, pre-push verde (1025 s), CI lanciata. Chat lunga: la cura conta la direzione, non la distanza; quizPagine spostata in lettore.js, nessun tetto alzato. A pagina intera si vede tutta la chat; il foglio tiene gli ultimi 12 messaggi, come oggi. «Respirazio/ne» a 125% curato (8caf395d).
