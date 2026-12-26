# Calendario a mappa: schizzo e tabella «dov'era → dove va» (26/12/2026)

Stato: schizzo, nessun codice dell'app. Si costruisce dopo il sì dell'utente. Schizzo: `prototipo/calendario/` (`python3 fai.py` crea la pagina, `node foto.js` le foto).

## L'idea

La giornata a mappa c'è già in Home («Oggi») e in Studio. Il Calendario non la rifà: mostra i livelli sopra e ci arriva scomponendosi.

1. **Mese**: ogni giorno è un cerchio con la stessa regola dell'anello di Studio (`RamiGiorno.anello`), i puntini sotto dicono quanti impegni ci sono, l'esame è il quadrato scuro.
2. **Giorno toccato**: sotto il mese si dirama in Studio (un blocco solo, col conto) e un ramo per ogni impegno.
3. **Studio** porta alla giornata a mappa che c'è già; **un impegno** apre la sua scheda che c'è già.

**Settimana** mostra gli stessi giorni come sette rami: si tocca e si apre sotto. **Da fare** sono i promemoria, in quattro gruppi.

## Dov'era → dove va

| Oggi | Dove (`src/08-viste.ts`) | Nel layout nuovo | Esito |
|---|---|---|---|
| Vista Mese, con fino a 4 etichette per giorno | `:350` | Mese a cerchi e puntini; i nomi si leggono nel giorno toccato | 🟡 cambia |
| Vista Settimana (griglia a ore) | `:404` | Settimana a rami; la griglia da «Vedi a ore» | 🟡 cambia |
| Vista Giorno (griglia a ore) | `:404` | «Vedi a ore» dal giorno | ✅ resta, un tocco |
| Trascinare impegni e sessioni nella griglia | `:404` | uguale, dentro «Vedi a ore» | ✅ resta |
| Vista Agenda (elenco fino a 2 anni) | `:492` | tolta: Mese più giorno toccato, Settimana e Cerca fanno lo stesso lavoro | 🗑 da confermare |
| «Agenda da qui» nel menu del giorno | `08-lungo.ts:234` | diventa «Settimana da qui» | 🟡 cambia |
| Avanti, indietro | `:308` | frecce ai lati del mese e della settimana | ✅ resta |
| Scorrere col dito per cambiare periodo | `:326` | uguale | ✅ resta |
| Vai a una data | `:311` | si tocca il nome del mese | ✅ resta |
| «Oggi» | `:313` | nel foglio della data | 🟡 un tocco in più |
| Campo «Chiedi o aggiungi» | `07-rapido.ts:167` | dentro «＋»; le domande a Wind | 🟡 un tocco in più |
| Pulsante «＋» in basso | `09-main.ts:262` | «＋» in alto e accanto al giorno | 🟡 si sposta |
| Tenere premuto un giorno o un impegno | `08-lungo.ts:219`, `:234` | uguale | ✅ resta |
| Promemoria: Da fare, Inbox, Fatti | `:560` | «Da fare»: Scaduti, Oggi, Prossimi, Senza data; sotto, Fatti | ✅ arriva da «Altro» |

## Cosa toglie (regola della sottrazione)

- Da 4 viste a 3, e una delle tre (Da fare) prende il posto della sezione Promemoria di «Altro».
- Via la vista Agenda, il campo sempre aperto e il pulsante tondo in basso.
- Nessun terzo disegno della giornata.

## Da decidere

1. **Agenda**: si toglie o resta come voce in «Vedi a ore»? Proposta: toglierla. Cosa si perde: scorrere mesi interi in un elenco solo.
2. **Nomi nel mese**: i cerchi non li mostrano. Oggi a 360 px sono tagliati («Bio ·», «Palestr»); chi guarda il mese per leggere i nomi li trova un tocco più in là.

## Note per il codice

- Riusare `RamiGiorno.tasto()` e `anello()`; `impegni(d)` sta in `07-rami4home.ts:44` e serve anche qui: va spostata nel pezzo comune, non copiata.
- Il pezzo nuovo si carica solo aprendo Calendario a interruttore acceso. Pesi e tetto: da misurare e da concordare prima.
- Prove da scrivere: anello del mese uguale a quello di Studio su ogni giorno; ogni riga della tabella raggiunta dai tasti; ritorno allo stesso giorno; mese che comincia di domenica, febbraio, cambio d'anno e d'ora; impegni su più giorni; 360 px con testo al 130%.
