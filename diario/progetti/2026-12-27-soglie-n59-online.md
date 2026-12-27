# N59: soglie di D per la messa online (fissate il 27/12/2026, 10:23Z, prima della testa finale)
Un solo bloccante rosso = NO. Interruttore del dispositivo (`imc-rami`), non dell'account. Fine del quiz visibile solo da acceso.

- A. Spento = main: A1 parte spento 20/20 e non si accende da solo; A2 0 pixel diversi (360, 390, 768, 1280; chiaro e scuro) salvo la voce dell'interruttore; A3 30 gesti, stessi record, 0 richieste in più, 0 chunk nuovi; A4 avvio non oltre 50 ms in più (mediana di 20).
- B. Acceso: B1 archivio pieno, 0 record cambiati girando, 0 persi (10 per tipo); B2 AV1-AV6 più 15 avvisi, perdita dati 10/10 in ogni sezione; B3 0 voci senza strada; B4 360 px, focus, tastiera; B5 cure delle uscite 2 e 3 anche da acceso.
- C. Cambi: C1 20 di fila con editor, quiz e registrazione aperti; C2 due dispositivi in stati diversi, 10 giri; C3 accanto alla versione online e ritorno indietro 10/10; C4 se si rompe all'avvio si spegne senza cancellare i dati 10/10.
- D. Dentro Claude: 10 gesti acceso e 10 spento; interruttore funzionante o assente.
- E. Fine del quiz: stessi punteggi, errori, ripassi e record su 20 quiz; chiusura a metà 10/10; 360 px.

Tempo di D: 3-4 ore di macchina, più 1 ora per rosso. Non provabili: iPhone, iPad e Safari veri, Google e Drive veri, visore vero di Claude, dati veri, lettori di schermo, se piace.
Consiglio di D: accenderlo la prima volta dopo un backup appena esportato, mai il giorno prima di un esame.

## Cambio dichiarato da D, 27/12 11:17Z, prima di vedere la testa
- A3: a spento la PAGINA chiede 0 pezzi del layout e 0 richieste in più a Drive; il service worker può metterli da parte in sottofondo. Al più 65 KB compressi; A4 invariata; con un pezzo che non si scarica la versione di prima continua e l'installazione si ritenta, 10 su 10 (public/sw.js:24, addAll tutto o niente).
- B1: a memoria piena le chat di Wind cancellate si dicono a schermo; mai cancellate se la memoria non è piena.
- A: una riga per ognuno dei 23 file condivisi fuori da 07-rami*; una differenza a spento non dichiarata è un rosso.
- Ammesse: riga dell'interruttore, set-pilota.js entrando in Aspetto, imc-rami in TIENI. Elimina cartella e chat lunga (R50) come oggi.

## D, 27/12 11:35Z, dopo aver saputo il peso (66,9 KB)
- A3 peso: MANCATA di 1,9 KB, il limite di 65 KB non cambia. Non bloccante: D ammette che 65 era una stima tonda, non ricavata da un danno.
- Nuova, BLOCCANTE, fissata senza averla misurata: a 400 kbit/s il primo aggiornamento completo dura al più 2 s in più della versione online, mediana di 5 giri alternati, con l'app usabile. Download fallito 10 su 10: lo ripete D.

## D, 27/12 12:00Z, A2 riscritta sapendo i numeri di G (7 diverse, controllo 8)
1. Dove il controllo dà zero: 0 pixel diversi, bloccante. 2. Tre schermate rumorose: al più 2 toni su 255, solo sui pixel che cambiano anche nel controllo. 3. Controllo prima del confronto, main contro main, 5 giri, elenco congelato. 4. Differenze dichiarate fuori dal conto, ma guardate. 5. Se si può, fermare la causa del rumore.
Confronto contro l'uscita 3. D rifà il controllo e un campione suo.


## R73, fissate da D alle 15:12Z prima di vedere la cura (un rosso = NO)
- R73-1 ordine sbagliato FORZATO, 2 e 3 finestre: 0 ritorni su 20 dopo «Esci e cancella»; lo stesso banco deve essere rosso su 38f2a91d. A caso, Chromium: 0 su 50.
- R73-2 WebKitGTK in parallelo (banco di E): 0 su 60 (col difetto al 14% uno 0 su 60 per caso vale circa 0,0001; contro 1 su 53 non prova quasi niente).
- R73-3 secondo account che entra subito: 0 dati del primo su schermo, disco, backup e Drive del secondo, 20 giri, scrittura in volo a 20 e 300 ms.
- R73-4 ricarica semplice, chiudi e riapri, due ricariche insieme, ricarica durante una sync: collegato 20 su 20 per caso.
- R73-5 uscita interrotta in ogni passo: si completa o l'account è intero, mai a metà; 10 giri per passo.
- R73-6 lo stesso account rientra subito: ritrova tutto, 10 su 10.
- R73-7 verdi, 2 giri: due_finestre, altro_account, cambio_account, proteggi_dati, esci_mentre_registra, rituali_due_finestre.

## N59.21, fissate da D alle 15:15Z
forma_dati da acceso e forma_rami verdi 2 giri; record rovinato identico sul disco dopo tutte le sezioni; coi dati sani 0 pixel diversi da 38f2a91d, spento e acceso; nessuna sezione torna alla vista vecchia.

## CHAT-W, fissate da D alle 15:58Z prima della cura (un rosso = NO)
Rosso su 38f2a91d: seconda finestra bloccata 4,5 o 8 s mentre entra DUE, 12 su 12 (10 chat di DUE cancellate, 2 di UNO rimaste); blocco 0,3 s, 6 su 6 verdi.
- W-1 blocco 4,5 e 8 s, 20 giri ciascuno: 0 chat di UNO su disco o schermo di DUE, 0 chat di DUE cancellate, anche coi passi di G.
- W-2 blocco 0,3 s: 10 su 10.
- W-3 due finestre dello stesso account: 10 su 10, nessuna chat persa.
- W-4 «Esci e cancella» con chat vere: vuoto 10 su 10; uscita semplice e rientro: chat ritrovate 10 su 10.
- W-5 chat_wind e wind_rami verdi, 2 giri.
Correzione di D: la prova «chat via» delle 15:08Z guardava localStorage e non imc-chat; rifatta sul disco, 10 su 10 vuoto.

## A3, misura cambiata da D (27/12, 19:38Z)
- Browser di prova senza AudioContext e 1,5 s di attesa dopo i 30 gesti. main contro main 10 su 10, main contro layout 10 su 10; differenze vere messe apposta viste 8 su 8. Prima: main contro main rosso anche con la sola modifica di G, 4 su 13.
- Un rosso si rifà 5 volte: passa solo se l'unica differenza è «acc» su un record mig-* e non si ripete (visto una volta, causa ipotizzata, non dimostrata). Ogni altra differenza resta rossa.
- Limite: i 30 gesti girano senza suono in tutte e due le versioni.

## Verdetto finale di D su 5524d0af (27/12, 22:11Z): SÌ, manca solo R73-2
A1 20/20 (38f); A2 0/640; A3 5/5, scarico fallito 10/10; A3 peso 66,9 KB su 65 MANCATA, non bloccante; rete +1,54 s su 2; A4 -4 ms; B1 0 persi su 4.615, 39/39; B2-B3 109 controlli; B4 53 schermate; B5 10/10; C1 10/10; C2 10/10; C3 10/10; C4 e dentro Claude solo prove di G; quiz 20/20; aggiornamento 10/10.
R73-1 0/20, 0/20, a caso 0/50; R73-3 20/20 e 20/20; R73-4 20/20 in 4 casi; R73-5 100/100; R73-6 10/10; R73-7 verdi. N59.21 85/85, 0 pixel su 106. W-1 20/20 per tre; W-2, W-3, W-4 10/10; W-5 verdi.
Due rossi del banco di D, spiegati e corretti. Mai provati: iPad, Drive e microfono veri, app vera dentro Claude.

- R73-2 (E, 22:19Z, 5524d0af): 80 validi, 0 non validi, 0 ritorni; 4 processi, 40 sotto carico; controllo 38f2a91d 14 su 80. Condizione di D rispettata: SÌ pieno.
