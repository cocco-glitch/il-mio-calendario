# Calendario a mappa: schizzo e tabella «dov'era → dove va» (26/12/2026)

Stato: costruito sul ramo del layout nuovo, solo a interruttore acceso (`src/su-richiesta/07-rami6calendario.ts`, prova `test/calendario_rami.py`). Sì dell'utente ai puntini e a togliere l'Agenda: 26/12. Schizzo: `prototipo/calendario/` (`python3 fai.py` crea la pagina, `node foto.js` le foto).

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
| Trascinare e allungare gli impegni nella griglia | `:460`, `:908` | uguale, dentro «Vedi a ore». Le sessioni del piano non si trascinano neanche oggi: si spostano con «Sposta» | ✅ resta |
| Vista Agenda (elenco fino a 2 anni) | `:492` | tolta: vedi «Dove finisce l'Agenda» | 🗑 sì dell'utente, 26/12 |
| «Agenda da qui» nel menu del giorno | `08-lungo.ts:234` | diventa «Settimana da qui» | 🟡 cambia |
| Avanti, indietro | `:305` | frecce ai lati del mese e della settimana | ✅ resta |
| Scorrere col dito per cambiare periodo | `:321` | uguale | ✅ resta |
| Vai a una data | `:307` | si tocca il nome del mese | ✅ resta |
| «Oggi» | `:309` | nel foglio della data | 🟡 un tocco in più |
| Campo «Chiedi o aggiungi» | `07-rapido.ts:167` | dentro «＋»; le domande a Wind | 🟡 un tocco in più |
| Pulsante «＋» in basso | `09-main.ts:262` | «＋» in alto e accanto al giorno | 🟡 si sposta |
| Tenere premuto un giorno o un impegno | `08-lungo.ts:219`, `:234` | uguale | ✅ resta |
| Promemoria: Da fare, Inbox, Fatti | `:560` | «Da fare»: Scaduti, Oggi, Prossimi, Senza data; sotto, Fatti | ✅ arriva da «Altro» |

## Cosa toglie (regola della sottrazione)

- Da 4 viste a 3, e una delle tre (Da fare) prende il posto della sezione Promemoria di «Altro».
- Via la vista Agenda, il campo sempre aperto e il pulsante tondo in basso.
- Nessun terzo disegno della giornata.

## Dove finisce l'Agenda

Solo nel layout nuovo; a interruttore spento resta com'è.

| Cosa si faceva nell'Agenda | Dove si fa ora |
|---|---|
| Leggere gli impegni di un giorno | Mese, si tocca il giorno |
| Leggere gli impegni dei prossimi giorni | Settimana, con la freccia per la successiva |
| Trovare un impegno lontano (fino a 2 anni) | Cerca, oppure il nome del mese → «Vai a una data» |
| Aprire, modificare, spuntare | il blocco dell'impegno: stessa scheda, stesse conferme |
| Promemoria con la data | «Da fare», e nel giorno toccato |
| Scorrere più mesi in un elenco solo | **si perde**: è l'unica perdita |

**Chi aveva l'Agenda come vista.** «Vista iniziale» salvata non si riscrive mai. Con il layout nuovo «Agenda» e «Giorno» aprono Mese col giorno aperto; spegnendolo si ritrova la scelta di prima.

**Chi apriva l'Agenda da un collegamento o da un tasto.** `vai('cal', 'agenda', g)` apre Mese sul giorno `g`. «Agenda da qui» nel menu del giorno diventa «Settimana da qui». Tenendo premuto «Calendario» nella barra, le voci «Giorno» e «Agenda» non ci sono.

## Un conto solo dello studio

Cerchio, blocco «Studio» del giorno e giornata a mappa usano lo stesso numero, in Home, Studio e Calendario: la regola di `studioDiOggi` (`07-studio.ts:784`) per ogni giorno. Le voci fuori dal conto (riposi, riserva, voci di servizio) stanno in fondo alla giornata, chiuse in «Altro del piano». Un giorno che ha solo quelle non ha il cerchio, ma aprendolo si vedono. Dopo l'esame i giorni passati restano visibili e dicono «non fatte», mai «da recuperare».

## Puntini

Impegni e promemoria, non lo studio: uno ciascuno, al massimo tre. Il numero vero è nell'etichetta a voce e nel giorno aperto. Il giorno d'esame è un quadrato pieno, coi puntini sotto se ci sono altri impegni.

## Ancora da fare

I promemoria si trovano anche in «Impostazioni», come prima: si toglie quel doppione con N59.5.

## Note per il codice

- Riusare `RamiGiorno.tasto()` e `anello()`; `impegni(d)` sta in `07-rami4home.ts:44` e serve anche qui: va spostata nel pezzo comune, non copiata.
- Il pezzo nuovo si carica solo aprendo Calendario a interruttore acceso. Pesi e tetto: da misurare e da concordare prima.
- Prove da scrivere: anello del mese uguale a quello di Studio su ogni giorno; ogni riga della tabella raggiunta dai tasti; ritorno allo stesso giorno; mese che comincia di domenica, febbraio, cambio d'anno e d'ora; impegni su più giorni; 360 px con testo al 130%.
