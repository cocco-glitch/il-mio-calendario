# Caccia agli errori, notte 22–23/12/2026

Base: 0ad7b536 (= online a531a793 + evidenziatore a frasi + pronuncia). Dati inventati, build locale, nessuna correzione prima di aver raccolto tutto.
Zone: **A** interfaccia e percorsi · **B** calcoli (ripassi, piano, date, statistiche, voti) · **C** dati e sincronizzazione · **D** sicurezza, chiamate AI, offline, velocità.
Gravità: alta = dati persi o funzione bloccata; media = risultato sbagliato; bassa = fastidio.

## B · calcoli (4 errori riprodotti, 1 minore)

| Sigla | Gravità | Che cosa succede | Dove | Rimedio | Ore |
|---|---|---|---|---|---|
| B-1 | alta | Un'attività finita **in anticipo** sparisce dal piano al primo «Ricalcola» e al secondo torna da rifare. Esempio: L3 previsto il 16, finito il 14 → dopo 2 ricalcoli L3 di nuovo aperto, 40 min | 07-adattapiano.ts, `ricalcola`: `if (g.data > oggiV) continue` butta le voci fatte dei giorni futuri | spostarle nel giorno in cui sono state finite (`dataFatta`) | 1 |
| B-2 | alta | Eliminato un corso, i suoi argomenti occupano **tutti** i posti del giorno (3) per sempre: sono i più dimenticati, quindi sempre primi, ma non si possono aprire. I ripassi degli argomenti veri non compaiono più. Pesano anche su «a rischio» in Progressi | 07-memoria.ts, `delGiorno`: non controlla che l'argomento esista; `elementiPerMateria` esclude solo gli importati | filtrare chi non ha più una scheda da proporre, in `delGiorno` e nei conti | 1 |
| B-3 | alta | Piano **vuoto** se la fascia di studio comincia nel calo dopo pranzo: dalle 13:00 con 1, 1,5 e 2 ore al giorno, dalle 14:00 con 1 ora. 0 unità su 4, fino a 2.295 min di sole flashcard. Dalle 9, 15, 16 o 17 lo stesso piano è «ottimale» | 07-pianificatore.ts, ramo `~DIP~` del ciclo dei giorni: il blocco leggero usa tutto `resto` | metterlo solo se dopo resta posto per un blocco intero; se no lo studio comincia alla fine del calo | 1,5 |
| B-4 | media | Le lezioni con Wind non contano in «Tempo di studio», negli ultimi 7 giorni e nei giorni di fila: 45 + 50 + 40 min di lezione in tre giorni → 0 min | 07-extra.ts:160 `minutiStudio` legge solo le sessioni del timer | sommare il registro d'uso, senza doppio conteggio (regola già in `minutiPerVoce`) | 2 |
| B-5 | bassa | Al cambio d'ora del 31/10/2027, fra mezzanotte e l'1, «domani» è ancora oggi nel rituale del mattino | 07-rituali.ts:87 `Date.now() + 864e5` | `piuGiorni(oggi(), 1)` | 0,2 |

Come sono stati provati: B-1, B-2, B-3 e B-4 nell'app vera in Chromium, orologio fermo; B-5 sulla funzione di data.
Controllati e **a posto**: formule e pesi FSRS-5; 48.000 passi di ripasso casuali senza violazioni (difficoltà 1–10, stabilità positiva, un errore non la alza, una risposta giusta non la abbassa); 300 piani casuali: nessuna voce il giorno dell'esame o dopo, nessuna sovrapposizione, mai oltre le ore scelte, mai un ripasso prima dello studio; soglie dei voti; giorni all'esame; ritenzione 0,95 negli ultimi 14 giorni.
Limite: 144 combinazioni casuali su 300 non danno un piano (tempo insufficiente): non ho ricontrollato una per una che il motivo sia sempre giusto.

Riparati nel ramo claude/riparo-calcoli (00d65c01): B-1, B-2, B-3, B-5. B-4 aspetta la scelta dell'utente.

## C · dati e sincronizzazione (18 difetti riprodotti; Chromium o banco Node con dati finti)

| Sigla | Gravità | Che cosa succede | Ore |
|---|---|---|---|
| C-1 | alta | Con orologi diversi una modifica si annulla da sola: persa 0,2% a ±30 s, 3,2% a ±2 min, 17,4% a ±10 min. Anche con un dispositivo solo, se l'ora era avanti ed è stata rimessa a posto | 1 |
| C-2 | alta | Entra un altro account: ciò che il primo non aveva ancora spedito si cancella senza avviso | 1,5 |
| C-3 | alta | Due file di dati su Drive (primo accesso contemporaneo, file nel cestino): i dispositivi restano divisi per sempre e tutti dicono «Sincronizzato» | 3 |
| C-4 | alta | Appunto lasciato aperto su un dispositivo: continuando a scrivere copre per intero ciò che è arrivato dall'altro | 3–4 |
| C-5 | alta, raro | Due schede dell'app aperte si sovrascrivono | 2 |
| C-6 | alta, raro | «Scollega dispositivo» cancella prima di spedire | 1 |
| C-7 | media | Un dispositivo scollegato non rientra più, nemmeno volendo | 0,5 |
| C-8 | media | Dati di un altro account importati: visibili solo lì, e ogni apertura ricarica tutto | 1,5 |
| C-9 | media | Copia del giorno su Drive fallita (spazio pieno): si ferma tutta la sincronizzazione, con un messaggio sbagliato | 0,5 |
| C-10 | media | Archivio svuotato: in 7 giorni le copie vuote sostituiscono quelle piene | 0,5 |
| C-11 | alta, raro | Cestino: copia data per scritta prima della fine della scrittura | 0,5 |
| C-12, C-13 | media | Dopo un backup importato o dati arrivati da Claude la sincronizzazione non parte | 0,5 |
| C-14 | alta, raro | Ponte senza ricevuta: un file rovinato si considera consegnato | 2 |
| C-15 | alta per la riservatezza, raro | L'artefatto cerca i file del ponte in tutto il Drive, senza controllare il proprietario | 1 |
| C-16 | media | Nuvola: due dispositivi insieme → una versione arriva in ritardo (19–20 storie su 150), nessuna perdita | 1,5 |
| C-17 | media | «Cancella i dati» con un'altra scheda aperta: li riscrive | con C-5 |
| C-18 | bassa oggi | Un dato più nuovo che l'app non sa leggere viene coperto | 1 |

Totale 20–24 h da sviluppatore. Assegnate a C: ramo claude/riparo-orologi (C-1, 1febe572), poi claude/riparo-dati. Non provati: Safari vero, limiti veri del connettore, spazio davvero pieno.

## D · sicurezza, AI, offline, velocità (SCOUT 23)

| Sigla | Gravità | Che cosa succede | Stato |
|---|---|---|---|
| D-1 | alta | Un esame senza data blocca l'app e, tramite Drive, tutti i dispositivi collegati | riparato |
| D-2 | media | Il file di backup contiene il codice delle notifiche; importando quello di un altro i promemoria vanno a lui | riparato |
| D-3 | media | Un lotto di quiz con risposta sempre troncata si ripaga senza limite | riparato |
| D-4 | media | Wind esegue azioni senza conferma; il testo della pagina non era distinto dalle istruzioni | riparato |
| D-5…D-11 | bassa | immagini esterne, limite di spiegazioni, tetto non prenotato, file che non arriva, tentativi inutili, ridisegno (121–163 ms), ricarica con due schede | da decidere |

Provati e a posto: 300.000 testi ostili, nessun passaggio; lettore PDF non esposto alla falla nota del 2024.
D riverifica in modo indipendente ogni ramo di riparo.

## Verifica indipendente di D sui ripari e sulla parte nuova di Wind

| Sigla | Gravità | Che cosa succedeva | Stato |
|---|---|---|---|
| R-1 | alta, introdotto da un riparo | importare il proprio backup su un dispositivo nuovo cancellava ovunque il codice delle notifiche | chiuso (e1cccaa8) |
| P-1 | alta, mai arrivato online | «10 – 20 mg» letto «10 meno 20» | chiuso (30bc6e6a, dbcaa224) |
| W-1 | alta, mai arrivato online | sparivano frasi vere del libro: «qui l'aspirina non è indicata» | chiuso (30bc6e6a) |
| W-2, W-3 | media | numeri inventati accettati se il libro aveva perso le formule; carattere che anticipava il giudizio | chiusi (30bc6e6a) |
| D-12 | alta | «Scollega» perde le foto se il loro caricamento fallisce | a C |
| D-13 | media | due cartelle dell'app: gli appunti si uniscono, le foto no | a C |
| D-14 | bassa | subito dopo l'aggiornamento il cambio di account dice «5 modifiche» anche se è tutto su Drive | a C, se costa poco |

C-1, C-2, C-3 e C-6 riprovati da D: 50 storie casuali con 3 dispositivi e Drive che sbaglia, 0 record persi. C-4: il caso per cui è nato regge, ma D ha trovato altro:

| Sigla | Gravità | Che cosa succede | Stato |
|---|---|---|---|
| C4-1 | alta | la copia «altra versione» viene riscritta e il testo di prima si perde | meccanismo unico in claude/unione-parti |
| C4-2 | media, nuovo | il cursore salta in mezzo a una parola quando arriva testo sopra | riparato (C) |
| C4-3 | alta, **già online** | stesso appunto salvato su due dispositivi: vince l'ultimo, l'altro testo sparisce senza dirlo | riparato, claude/unione-parti (B), verificato da D |
| C4-4 | media | penna: un tratto in corso si perde se arriva un foglio cambiato | riparato (C) |
| M-1 | alta, **già online** | mappe: un ramo aggiunto di qua e uno di là, ne resta uno | riparato, claude/unione-parti (B), verificato da D |
| M-2 | media, già online | piano: due durate cambiate a mano su due dispositivi, ne resta una. I passi finiti si sommano bene | da decidere |


### Verifica dell'unione per parti (D, 23/12 notte): sei difetti nel riparo stesso, chiusi prima di unire

| Sigla | Gravità | Che cosa succedeva | Stato |
|---|---|---|---|
| U-1 | alta | mappa aperta: il ramo dell'altro dispositivo spariva se la modifica più nuova era quella di qui | chiuso |
| U-2 | alta | due foto diverse nello stesso punto del foglio contavano come la stessa | chiuso |
| U-3 | media-alta | una copia ritoccata senza rete veniva tolta altrove | chiuso |
| U-4 | media | «litio 0,6» considerato già contenuto in «litio 0,65» | chiuso |
| U-5 | media | flashcard doppie dopo la divisione di un appunto | chiuso, D ricontrolla la storia dei ripassi |
| U-6 | bassa | una copia già tutta nell'originale restava | chiuso |
| U-7 | limite | un dispositivo rimasto alla versione vecchia può ancora sovrascrivere | da dire: aggiornare tutti i dispositivi |

Trovato strada facendo e chiuso: un invio dell'artefatto rifiutato a metà lasciava file orfani su Drive; un foglio a mano malformato bloccava il salvataggio dell'appunto.

### Seconda verifica di D (5857317e): parere favorevole, nessun bloccante

| Sigla | Gravità | Che cosa resta | Stato |
|---|---|---|---|
| V-1 | media-bassa | «dose 10» considerata contenuta in «dose 10–20 mg» | chiuso |
| V-2 | bassa | due dispositivi che scrivono sulla stessa riga ad appunto aperto: una copia per giro. Non si perde niente | aperto |
| V-3 | bassa | una flashcard che passa dall'originale alla copia riparte senza la storia dei ripassi | aperto |
| V-4 | bassa | subito dopo l'aggiornamento il cambio account dice «5 modifiche» non spedite; dopo una sync va a 0 | aperto |
| V-5 | decisione | appunto eliminato su un dispositivo e modificato sull'altro: vince l'ultimo gesto, senza avviso | all'utente |

## A · interfaccia e percorsi (0 alte, 6 medie, 9 basse; tutte riprodotte)

| Sigla | Gravità | Che cosa succede | Ore |
|---|---|---|---|
| A-1 | media | «Indietro» ignora un menu aperto: cambia pagina e il menu resta sopra | 0,5 |
| A-2 | media | «Dimensione testo» non arriva a fogli, quiz, lezione, conferme e avvisi | 2–3 |
| A-3 | media | Lezione: doppio tocco su «Avanti» la chiude saltando l'ultimo concetto (9 prove su 9) | 0,4 |
| A-4 | media | Testo molto grande: 8 px della barra del timer finiscono sotto le schede | 0,2 |
| A-5 | media | «Genera un piano» esce dallo schermo di 14 px a 360 px | 0,4 |
| A-6 | media | Titoli delle materie poco leggibili in Progressi (contrasto 2,1–2,7 contro 4,5 richiesto) | 0,5 |
| A-7 | bassa | «Eliminare?» parte col fuoco sul tasto rosso: Invio elimina | 0,5 |
| A-8 | bassa | Doppio tocco su «Salva»: il secondo apre «Nuovo» | 0,4 |
| A-9…A-13 | bassa | etichette sfasate, icone tagliate, pulsante fuori scheda, campo file non tradotto, opzioni sbiadite | 1,2 |
| A-14, A-15 | bassa | telefono girato nel Calendario; dettagli | 1,5, dopo |

**Riparati** (A, 53c80aea, provati da B: 28 controlli rossi oggi, 40/40 ora): A-1, A-3, A-5…A-13. In più «Annulla» dopo aver eliminato eventi, esami e promemoria. In corso: A-2 con A-4, e A-16 (bassa: due tocchi su «Successivo» nel Calendario, il secondo cade su «Oggi»).
Controllato e a posto: 14 misure di schermo × 21 viste, 1.691 tocchi automatici, 0 errori. Non coperto: lettore di schermo vero, iPad a mano.

### Verifica di D sul lotto 1 di A: favorevole, nessun bloccante

| Sigla | Gravità | Che cosa | Stato |
|---|---|---|---|
| I-1 | media-bassa | «Solo questo evento» senza «Annulla» | chiuso |
| I-2 | bassa | «Avanti» fermo troppo a lungo per chi va veloce | chiuso (400 ms, solo andando avanti) |
| I-3 | bassa | due pulsanti a sola icona trattati come lo stesso | chiuso |
| I-4 | bassa | «Annulla» copriva una modifica arrivata dopo | chiuso |
| I-5 | bassa | contrasto con colori estremi scelti a mano | nella proposta I2 |
| CI | — | il filtro anti doppio tocco scartava anche tocchi su finestre nuove (6 test rossi) | chiuso, regola più stretta |

## C · tutti i 18 punti

Riparati e uniti: C-1…C-18 (C-5 e C-17 due schede aperte, C-16 Nuvola: da 20 storie guaste su 150 a 0 su 1.000, C-7 rientro dopo «Scollega», C-18 versioni che l'app non sa leggere). D-14 non riparabile: la versione vecchia non lascia tracce; è un avviso prudente, una volta sola.
Non provato dal vero: più schede su un iPad, la Nuvola vera, il filtro «solo i miei file» del connettore. Chi ha in mano un telefono scollegato con la sessione Google aperta può rientrare: la protezione vera è chiudere la sessione Google.

### Trovati dalla CI sul ramo unito

| Che cosa | Gravità | Stato |
|---|---|---|
| Con due schede aperte, «Cancella i dati» in una dava un errore di pagina nell'altra fino al ricaricamento (da C-17) | bassa, nessun dato perso | chiuso da C (bdf122b1), test rosso 3 su 3 prima e verde dopo |
| `togli_importati`: il robot toccava due voci in 104 ms nello stesso punto e il filtro anti doppio tocco scartava il secondo | solo del test | chiuso: pausa di 550 ms dopo ogni conferma |
| `rituali`, «voto di concentrazione salvato nella sessione» | da capire | visto rosso UNA volta (CI 51211144839); poi verde in CI e in 19 giri locali (16 di C, 3 di B). Causa NON trovata |

### Ultimo attacco di D ai dati (su ca1877f4): parere favorevole

Reggono C-5/C-17 (12 storie con 3 schede), C-16/C-18 (80 storie, 180 guasti, 350 chiusure a metà), C-7 (3 rientri): 0 dati persi.

| Sigla | Gravità | Che cosa | Stato |
|---|---|---|---|
| S-1 | media, privacy | dopo «Cancella i dati» o un cambio di account restano record sul disco, se un'altra scheda ne stava creando di nuovi | chiuso da C (fa2e470): tutto l'archivio in una transazione sola. Prova in più di B: disco pieno durante il cambio di account → si ferma, dati intatti |
| Z-1 | media-bassa | due domande di fila: un doppio tocco confermava anche la seconda, pericolosa | chiuso da B (697cfed), 3 casi rossi prima |
| Z-2 | bassa | se il browser rifiuta i lucchetti lanciando un errore, l'app non parte | chiuso da C (febfc89) |
| Z-3 | bassa | scheda chiusa subito dopo un salvataggio: l'altra può non saperlo (1 su 12) | chiuso da C (febfc89): 3 perse su 3 prima, 0 dopo |
| Z-4 | limite | stesso evento cambiato in due schede quasi insieme: resta l'ultimo | regola degli eventi, da dire all'utente |
| Z-5 | scelta | un tocco voluto nello stesso punto entro mezzo secondo da una conferma viene ignorato | da dire all'utente |
| — | bassa | al primo avvio su un dispositivo nuovo l'avviso può dire «8 modifiche» invece di 1: conta anche i pacchetti del sito | noto, nessun dato in gioco |

Velocità, online contro ramo, 3 coppie alternate: Oggi 57/67/51 contro 66/53/55 ms (limite 130). Nessun rallentamento.

Limite dichiarato: una scheda congelata dal sistema che si sveglia e scrive più di 3 secondi dopo «Cancella i dati» può ancora lasciare un record.

Seconda verifica di D (e00505fb): S-1, Z-1, Z-3 chiusi, parere favorevole. Trovato da B leggendo: «Cancella i dati» ed «Esci e cancella» che falliscono non dicevano niente (l'utente credeva di aver cancellato). Chiuso in 74b0513, rosso prima e verde dopo.

### A-2, A-4, A-16: riparati (A, bb05a5f; due ritocchi di B, d439e94c)

- A-2: «Dimensione testo» arriva a fogli, conferme, lezione, quiz, menu e avvisi. A grandezza normale non cambia niente. Restano com'erano, apposta: tour, calcolatrice, fogli a mano, mappe, telefono di traverso.
- A-4: a 1,25 il timer copriva 14 px della barra delle schede; ora sta sopra.
- A-16: due tocchi rapidi su «Successivo» andavano su «Oggi». «Oggi» passa a sinistra della freccia (piccolo cambio d'aspetto, da dire).
- Trovati da B nelle foto: «Pausa» e «Riprendi» tagliati a 360 px; domanda nascosta sotto la figura su iPad orizzontale dopo la risposta. Chiusi, rosso prima e verde dopo.
- Non provato: Safari vero.

Verifica di D su A-2, A-4 e A-16 (d439e94c): parere favorevole. 95 schermate a testo normale confrontate con prima: nessuna differenza non voluta.

| Sigla | Gravità | Che cosa | Stato |
|---|---|---|---|
| T-1 | media-bassa | quiz, testo ingrandito, telefono: «Abbastanza» tagliato | chiuso da A (60dd492) |
| T-2 | bassa | mappa spostata col dito dentro un appunto: +75 px per 60 di dito | chiuso da B (c0b55f26) |
| T-3 | bassa | stessa cosa per la flashcard trascinata (+62 per 50) e per l'entrata di Wind | chiuso da B |

Vecchio, non di stanotte: a 360 px e testo al massimo «＋ Appunto», «＋ Mappa» e ⋯ non stanno su una riga (mappe_appunti).
Rischio che resta: Safari su iPad vero, dove l'ingrandimento può comportarsi in modo diverso.
Manutenzione: 113 test su 545 hanno la cartella dist fissa e ignorano IMC_TEST_DIST (un «rosso prima» fatto con quelli non vale); limiti di prestazioni.py troppo vicini al valore vero.
