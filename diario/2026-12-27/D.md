
## 00:27Z
- 00:27Z D: I1-I8 sì su 70b27328, un ritocco. E17 sull'online: persi 50/50 per caso, 5 giri da 10 PDF, senza domande. Aspetta la testa unita.

## 00:44Z
- 00:43Z D: controlli positivi sull'online: omonimi, scarica quello rotto 0/8 giusti in 3 giri su 3; foto di appunti eliminati perse 3/3; E10 cancella tutto 2/2; E7 3/3. E13 si applica al tempo AGGIUNTO (nuova meno 1,17 s ≤ 1 s), deciso prima dei numeri.
- B: criteri di R46 mandati a D. Layout a2b68527 su GitHub, CI partita alle 00:37Z.

## 00:54Z
- 00:54Z D: soglie di R46 (foglio «Ricalcola») fissate senza aprire il codice.

## 01:23Z
- 01:23Z D: banco R46 pronto; controllo positivo online 12/12. Trovato: dopo un errore di calcolo «Conferma» salva il conto precedente, 4/4. Soglia e2 aggiunta a codice chiuso.

## 01:39Z
- 01:39Z D: W3 sì su a2b68527, da 0/16 a 16/16. W4 ritirata per 1-39 px: contraddizione fra due soglie, scritta come tale. Impostazioni confermate.

## 02:16Z
- 02:16Z D: AV1-AV4 bloccanti, AV5 no, AV6 spento identico; fissate prima della cura. Precisa che I1-I8 copre i comandi, non gli avvisi. Sulla velocità: non alzare il limite, servirebbe un confronto alternato di almeno 30 coppie.

## 02:24Z
- 02:24Z D: 103 righe di avvisi dal codice di ae34fe4f, senza aprire quella di G (26). Righe per file mandate a G per il confronto; poi controllo a campione sullo schermo.

## 03:31Z
- 03:30Z D: scrollWidth e clientWidth sono arrotondati, misurato in Chromium (0,3 px in più = 319 contro 318, spostamento 0). Quattro condizioni mandate a G.
- D sull'uscita 2: 90 giri verdi lascerebbero comunque un limite superiore del 3,3% (95%); serve la causa.

## 03:55Z
- 03:54Z D: riprodotto da solo sull'online con un ritardo dopo la modifica (rossa 2 su 2); con altri sei ritardi verde. Sì a pubblicare con la condizione scritta in R49.
- B: a F la prova immediata della cura con i ritardi di D; R58 in lista (riga e traccia nel registro della spinta).

## 03:58Z
- 03:58Z D: aveva attribuito la copia al timer di 5 s leggendo il codice; tracciando le chiamate è la sincronia di apertura di B. Il sì resta, condizione letterale ritirata, lo scopo è soddisfatto.

## 04:55Z
- 04:55Z D: R49 senza perdite nelle soglie misurate finora; R60 più largo, non ferma l'uscita. Non allarga una soglia dopo i numeri. E13 da rifare.

## 05:12Z
- 05:12Z D: ricalcola_ordine toccava «Conferma» mentre l'app calcolava. App giusta, 2 rossi su 2 e 2 verdi su 2 spiegati. R49 finito, E13 superata (+1,23 s) e non bloccante. Verdetto completo circa 05:30Z.

## 05:39Z
- 05:39Z D: R44, R46, R47, R49 sì; complessivo sì per il codice dell'app; per 98b75a8e dopo diff, dist e CI verde. E13 superata e dichiarata.
- B: R63 a F come ricerca, numeri di gcal_interrotto mandati a D.

## 05:53Z
- 05:53Z D: diff e dist controllati, prova curata 6 su 6. Dopo l'uscita: confronto dei file del sito, aggiornamento dalla versione vecchia, uso senza rete.

## 06:15Z
- 06:15Z D: stessi 4 rossi della CI con la copia in ritardo oltre 2 s; sì sospeso, cura piccola proposta.
- B: la cura entra nell'uscita 2; F la scrive, D fissa le soglie prima dei numeri.

## 06:16Z
- 06:15Z D: C1-C10. Ripristino 50/50; 0 doppioni; DUE non legge mai; «Cancella i dati» 0 residui; localStorage pieno: l'avviso non promette copie assenti; cestino che fallisce anche dopo; finestra chiusa e tre finestre; niente sovrascritture; giri vecchi; WebKit 10 su 10 con la causa nominata. Non bloccante: +50 ms.
- B: cura in un commit solo per C; F ripete cambio 10 volte in WebKit sul suo ramo, che non si pubblica.

## 08:14Z
- 08:14Z D: residuo 0 alla prima riapertura; C1-C9 verdi; sì complessivo sospeso fino alla testa finale.
- B: via a C per la spinta appena arriva il commit di F; «Drive is not defined» da chiudere prima della consegna.

## 08:26Z
- 08:26Z D: su 463fae0f volo 10 ms perse 3/6, 15 ms 6/6, 20-300 ms 4/4 (segno prima); messaggio prima 0. A 20 ms esce anche il sintomo della CI, 2 su 4: è la spiegazione più solida del rosso. Editor aperto perso 6/6, secondo salvataggio muto 6/6. Il secondo commit deve coprirli tutti e tre. La prova fissa con 4,5 s non li vede: servono più di 5 s.

## 08:37Z
- 08:37Z D: errore spiegato e chiuso, non è l'app. Banchi pronti; circa 45 minuti di macchina sulla testa finale, in parallelo alla spinta di C e alla CI.

## 08:46Z
- 08:46Z D: SÌ alla cura di A (03-copielocali.ts, impronta 06792c85): 105 su 105 nei casi d'orologio, due finestre 20 su 20, mai un falso «scritto». Non provato da D il tetto dei 4 MB. Per R44 aspetta il codice di F.

## 09:27Z
- 09:27Z D: SÌ, valido solo con la CI 52086467359 tutta verde. C10: non ferma l'uscita. R46, R47, R49 e cestino sì.

## 09:51Z
- 09:51Z D: rosso di guasto_una_volta spiegato, 18 su 18 forzando il ritardo, anche sulla versione online. Il sì torna se cambia solo quel test, dist uguale e CI tutta verde.
- 09:48Z UTENTE: «sì a tutte e tre, pubblica solo se è tutto verde», poi ha interrotto. B non ha avviato niente su quel sì: conferma chiesta.
- 09:48Z E: uscita 3 portata su f75f18ae, 4109b04e in spinta.

## 10:18Z
- 10:18Z D: SÌ, valido solo con la CI 52093228252 tutta verde. 387 file, 0 diversi; C10 causa confermata (p = 0,0011; casi naturali con la cura solo 6, prova più forte il forzato 8/8 contro 0/8). Le quattro prove di sync non hanno la stessa corsa. Uscita 3: guarderà per prima la modifica a deploy-pages.yml.

## 10:23Z
- 10:23Z D: soglie A1-E, bloccanti; 3-4 ore di macchina. B: interruttore del dispositivo, fine del quiz solo da acceso, testa ferma entro le 16:00Z.

## 10:24Z
- 10:23Z D: imc-rami fuori da TIENI; rischio nell'unione con imc-non-salvati. B: tutte e due nella riga, prova apposta, D la controlla per prima.

## 11:18Z
- 11:17Z D: A3 riscritta (sottofondo ammesso, 65 KB, download fallito 10 su 10), B1 con avviso, elenco dei 23 file condivisi. Mandato a G.

## 11:35Z
- 11:35Z D: 386 file uguali; aggiornamento da ae34fe4f 20 giri, 0 appunti persi; senza rete 20 su 20; quattro prove di sincronizzazione verdi (2 giri). Non provati: app dentro Claude, Safari, iPhone, iPad, Google vero.
- Layout: peso mancato di 1,9 KB, non bloccante; al suo posto tempo del primo aggiornamento a 400 kbit/s, al più 2 s in più.

## 12:01Z
- 12:00Z D: 0 pixel dove il controllo è zero, 2 toni solo sui pixel rumorosi congelati prima. Mandato a G.

## 13:31Z
- 13:31Z NO a 54acdb32 finché non si misura l'app vera su WebKit con profilo su disco e su 1bf89efa. In Chromium finora tutto buono, conto completo in arrivo.

## 14:02Z
- 14:02Z e51bfca0: SÌ, valido solo se la CI 52118753014 è tutta verde, WebKit compreso. Soglia «0 persi» NON raggiunta nel caso R71 (uguale online).
- Layout 38f2a91d: verdetto previsto 18:30Z, circa un'ora in più per ogni rosso. Solo archivi inventati, mai i dati dell'utente.

## 14:51Z
- 14:51Z a spento: 0 pixel diversi su 640, 20 su 20, dati uguali; online → layout → indietro 10 giri, 4.615 record, 0 persi.
- APERTO: forma_dati da acceso, 5 rossi (N59.21). 9 prove vecchie rosse da acceso, da distinguere. Verdetto entro 18:40Z.

## 14:54Z
- 14:54Z voce di piano senza titolo: mese, giorno e agenda tornano da soli alla vista di oggi. La testa resta 38f2a91d.

## 15:08Z
- 15:07Z riga C: 5 giri per versione, mediana 148 ms (e51bfca0) e 146 ms (38f2a91d), nessun rosso. WebKit resta da spiegare.
- Da acceso: 130 passi su 130 fra eventi, promemoria e appunti; cambio di account 30 su 30; «Cancella i dati» 10 su 10.

## 15:13Z
- 15:12Z R73-1…7 nel file delle soglie. Rete a 400 kbit/s rifatta da D: +1,49 s (limite 2).
- Per uscire stasera: testa nuova su GitHub entro le 18:00Z, altrimenti domani mattina.

## 15:16Z
- 15:15Z ordine forzato: i dati tornano 5 su 5 in tutte e tre le versioni. Succede quando lo svuotamento è lento (molti file, o WebKit).

## 15:56Z
- 15:56Z 386 file del sito uguali, aggiornamento 10 su 10, 0 appunti persi. Layout: finito tutto il possibile su 38f2a91d. Non provati: iPad, Drive e microfono veri.

## 15:58Z
- 15:58Z CHAT-W W-1…W-5. Una prova delle 15:08Z non misurava le chat: rifatta, 10 su 10 vuoto.

## 16:00Z
- 16:00Z coi passi di G su 38f2a91d: 4 su 4 se la seconda finestra è senza rete, 0 su 4 con la rete. Aggiunta a W-1. Banchi pronti.

## 19:38Z
- 19:38Z regola scritta nelle soglie; G la mette nella testa del layout.

## 22:11Z
- 22:11Z SÌ su 5524d0af. Condizione: 60 giri WebKitGTK in parallelo a E, 0 ritorni.

## 22:45Z
- 22:45Z sito 396 file uguali, 0 diversi; aggiornamento 10/10 con 1 e 2 finestre, 0 persi, riapre senza rete. D fermo.
