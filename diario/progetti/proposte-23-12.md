# Proposte per migliorare l'app — notte 22–23/12/2026

Da B (metodo di studio, architettura), C (ponte e dati), D (sicurezza, AI, velocità). La parte di A (interfaccia, animazioni, caratteri) è in fondo.
Nessuna è iniziata: decide l'utente. Le ore sono stime di lavoro di una sessione, senza le attese per gli ok.
Prima di proporre ho cercato nel codice se la funzione c'è già; dove c'è, lo dico.

## Le cinque che farei per prime

| # | Proposta | Perché adesso | Ore |
|---|---|---|---|
| 1 | **Correggi questa spiegazione** (M1) | nelle lezioni salvate ho trovato errori di contenuto veri e oggi non c'è un tasto per correggerli | 3–4 |
| 2 | **Lezioni nel tempo di studio** (M2) | oggi 135 minuti di lezione valgono 0 nelle statistiche | 2 |
| 3 | **Problemi con risposta numerica** (M3) | fisica si impara risolvendo; oggi i quiz non hanno un tipo «numero con unità» | 5–7 |
| 4 | **Una sola porta per i dati** (R1) | è la radice comune di almeno 3 difetti di stanotte | 3–4 |
| 5 | **Misura del ponte, poi lettura diretta** (P2) | toglie metà del ponte invece di aggiustarlo ancora | 1 + 6–8 |

Prima dell'11/01 farei solo 1 e 2: sono piccole e servono a studiare. Il resto dopo l'esame.

## Metodo di studio (B)

- **M1 · Correggi questa spiegazione.** Un tasto sulla schermata della lezione: «C'è un errore». Lo studente scrive che cosa non torna, Wind ricontrolla con la pagina del libro davanti e propone la frase corretta; si salva solo dopo l'ok, e la correzione arriva anche alle flashcard nate da lì. Non esiste oggi (verificato in 07-lezione.ts). 3–4 h.
- **M2 · Lezioni nel tempo di studio** (difetto B-4). Tempo totale, 7 giorni e giorni di fila sommano anche le lezioni, senza contarle due volte. 2 h. Da sapere: i numeri vecchi cambieranno, perché oggi sono troppo bassi.
- **M3 · Problemi numerici.** Tipo nuovo di domanda: risposta = numero + unità, tolleranza dichiarata, unità equivalenti accettate, e in caso d'errore i passaggi uno alla volta. Vale per ogni materia con calcoli. Il risultato va ricalcolato dal codice, non dall'AI. 5–7 h.
- **M4 · Il ripasso prevede bene?** Prima si misura: per ogni ripasso passato, probabilità prevista contro esito vero (curva di calibrazione). Solo se lo scarto è grande si tarano i pesi sull'utente. Misura 3 h, taratura 4–6 h. Limite: con pochi ripassi la taratura peggiora le previsioni invece di migliorarle, quindi serve una soglia minima di dati.
- **M5 · Voto stimato contro voto vero.** Simulazioni e voto dell'esame esistono già, separati: collegarli dopo l'11/01 dice di quanto l'app sbaglia la stima. 2–3 h. Con un solo esame è un dato, non una statistica.
- **Scartate dopo il controllo**: usare la certezza dichiarata per anticipare i ripassi e una simulazione d'esame a tempo. Ci sono già tutte e due.

## Architettura del codice (B e D)

Misure (CPU rallentata 4 volte, archivio vuoto): barra visibile in 0,42 s, contenuto in 0,77 s. **L'avvio non è il problema**: chi propone di rifare tutto per la velocità non ha dati dalla sua.

- **R1 · Una sola porta per i dati.** Ogni scrittura, importazione e unione passa da un unico controllo di forma per tipo di record. Radice comune di D-1, C-8 e C-18. 3–4 h.
- **R2 · Avvio sicuro.** Se la prima schermata fallisce, l'app riparte senza il record colpevole e lo dice. 2–3 h.
- **R3 · app.js più leggero.** È a 299,6 KB su 307,2 di limite, e all'avvio se ne esegue l'11%. Portare fuori lettura della calligrafia, importazione da Drive e pianificatore. Guadagno vero: spazio per le funzioni nuove. 6–10 h, a pezzi da 2.
- **R4 · Stili divisi per zona.** 212 KB in un foglio solo, 10% usato dopo aver visitato tutte le schede. Guadagno: ordine, meno collisioni; NON velocità percepita. 4–6 h.
- **R5 · Un solo contatore delle chiamate AI per lavoro**, con il tetto prenotato prima di partire (D-7). 3–4 h.
- **R6 · Azioni di Wind a livelli**: libere, con conferma, mai. Una tabella sola al posto di regole sparse. 2 h.
- **R7 · Ripassi senza ridisegnare tutto** a ogni carta (121–163 ms misurati). 4–6 h.

## Il ponte fra artefatto e PWA (C)

Oggi: l'artefatto scrive file di dati su Drive, la PWA li legge e risponde con altri file.

| Strada | Come | Pro | Contro | Ore |
|---|---|---|---|---|
| P1 riparare | si tiene com'è, corretti i difetti di stanotte | già quasi fatto | resta complicato | in corso |
| **P2 lettura diretta** | l'artefatto legge e scrive il file unico della PWA | toglie i file intermedi e metà di 07-ponte.ts | dipende dalla dimensione massima che il connettore accetta: **non la conosciamo** | misura 1, poi 6–8 |
| P3 registro di modifiche | tanti file piccoli e numerati, uno per modifica | robusto a qualunque dimensione | è un sistema nuovo da provare | 20–28 |
| P4 solo trasferimento a mano | «Esporta» e «Prendi da Claude» | semplice e certo | da ricordare ogni volta | 2–3 |
| P5 un'app principale | l'altra in sola lettura | niente conflitti | si perde la libertà di usarle entrambe | 3–5 |

Consiglio: P1 adesso, poi la misura (1 ora con l'utente presente), poi P2 se il file ci sta, altrimenti P4 più P1. P3 solo se servisse davvero.

## Sicurezza e condivisione

- **S1 · Due tasti per scollegare un dispositivo**: «Salva e scollega» (è mio, lo sto cambiando) e «Scollega subito» (è perso o rubato: cancella senza spedire). Dopo il riparo di stanotte c'è solo il primo comportamento. 1 h.
- **S2 · Condividi un mazzo** con un compagno, senza dati personali dentro. 3–4 h.

## Interfaccia, animazioni, caratteri (misure di B; proposte di A in arrivo)

- Animazioni: già ordinate. 127 usi dei tempi comuni contro una quindicina di tempi scritti a mano, quasi tutti nel disegno di Wind; il movimento ridotto è rispettato in 27 punti.
- Angoli: ordinati, 14 forme in tutto e quasi sempre da gettoni.
- **Il punto debole sono le misure del testo**: circa 150 scritte a mano, e i gettoni appartengono a due scale diverse; 12 e 13 px compaiono 66 volte, piccoli per studiare a lungo.
- Colori scritti a mano: 121.
