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

C-1, C-2, C-3 e C-6 riprovati da D: 50 storie casuali con 3 dispositivi e Drive che sbaglia, 0 record persi. C-4 in verifica.

## A · interfaccia e percorsi
In arrivo.
