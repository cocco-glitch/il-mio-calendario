# R1 · Note ed evidenziazioni. Scritto PRIMA dei numeri, 25/12/2026.
Dove sono: solo nei quiz (nelle lezioni non esistono). Nota a tastiera, nota a penna, «Salva come appunto», evidenziazione nella domanda.
Record: quizsessione, legato al dispositivo. Ogni caso 3 volte. Limite: 0 testi persi in silenzio. Conta «perso» un testo che non c'è più senza che l'app lo dica.
Media = si perde testo dello studente; bassa = resta ma si vede male.
 1 Nota scritta e app chiusa di colpo (pagina chiusa) 0 / 50 / 500 ms dopo l'ultima lettera: a 500 ms c'è tutta; prima si misura.
 2 Foglio della nota aperto mentre la domanda viene corretta da un altro dispositivo: la nota resta, ciò che si scrive dopo anche.
 3 Foglio aperto mentre la domanda viene nascosta altrove, o il quiz eliminato: la nota resta nei dati.
 4 Due finestre: nota in A, si chiude il quiz in A, si riprende in B aperta da prima: B mostra la nota, e la sua non toglie quella di A.
 5 Due dispositivi: stesso quiz, una nota ciascuno, sincronizzazione nei due versi: restano tutte e due le sessioni.
 6 Memoria piena mentre si scrive: l'app lo dice; tornato lo spazio, «riprova» salva tutto.
 7 Pezzo delle note che non arriva: lo dice, la nota di prima resta.
 8 «Ricomincia» e «Rifai»: la nota di prima resta nei dati (e si dice se si può ancora raggiungere).
 9 «Salva come appunto» da due domande dopo che una domanda prima è stata nascosta: due appunti, il primo intatto.
10 Evidenziazione e poi domanda corretta (testo spostato): non deve segnare parole diverse da quelle scelte.
11 Nota a penna: tratto e chiusura di colpo dopo 500 ms: il tratto c'è.
12 Ripresa da Oggi e da «I miei quiz» (anche dopo R4): nota ed evidenziazione ci sono.

## Esiti (Chromium, 360 px, 3 giri per caso; elenco qui sopra fissato prima, sha256 33257e5ee9bfbff6)

- **Passano 3 su 3:** 2, 3, 4, 5, 6, 7, 11, 12.
- **1:** dopo 50 e 500 ms la nota c'è tutta; chiudendo nello stesso istante dell'ultima lettera, in 2 giri su 3 mancavano le ultime 2 lettere su 10. Limite.
- **8:** dopo «Ricomincia» la nota di prima resta nei dati, ma «Riprendi quiz» apre il quiz nuovo e da lì non si raggiunge. Bassa, in lista.
- **9, media, CURATO:** 3 su 3 il primo appunto era riscritto dal secondo. L'id veniva dal posto della domanda nel quiz; ora dalla domanda. Gli appunti già riscritti non si recuperano.
- **10, bassa, in lista:** 3 su 3, corretta la domanda, l'evidenziazione segna altre parole («quale o» invece di «insulina»). Cura possibile: salvare anche le parole scelte e ritrovarle.

Non provati: Safari e iPad veri, due finestre senza `navigator.locks`.
