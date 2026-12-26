# N59.4 Studio: funzioni che la vista chiama (26/12/2026)

Elenco fatto leggendo il codice, prima di scrivere la vista. Il codice di Studio comincia dopo il parere dell'utente sulla Home.
Le parole dell'utente: «in studio vorrei vedere il piano, a che punto sto del piano, magari l'orario in cui devo farlo, il giorno»; poi oggi, l'argomento coi suoi materiali, le azioni.

## Livelli e funzioni

| Livello | Che cosa mostra | Funzioni che ci sono già |
|---|---|---|
| Studio | piano (a che punto, prossima attività con giorno e ora), Da rifare, Materiali, Come vai, Crea | `pianoScelto` 07-studio.ts:872 · `Studio.dataVoce`, `conOra`, `stepFatto` · `QuizRifare.conta` · `CodaRipasso.conta` · `apriCrea` 07-studio.ts:861 |
| Il piano | oggi, prossimi giorni, giorni passati, argomenti, cambia il piano | giorni: vedi «Da separare» n. 1 · `vociPiano` 07-generatore.ts:68 · `apriRipianifica` 07-ripianifica.ts:113 · `apriPreparazione` 07-studiaora.ts:17 |
| Un giorno | le attività in ordine d'orario | le righe di «Oggi» della Home (07-ramihome.ts, `bVoce`), con un altro giorno |
| Un argomento | prossimo passo, materiali che ha, materiali che mancano | `Materiali.dellUnita`, `stato` (07-materiali.ts) · `prossimo`, `manca`, `apri`, `menu` in 07-studionuovo.ts: vedi n. 2 · `MenuLungo.voce` 08-lungo.ts |
| Materiali | quiz, carte, lezioni, appunti, mappe, con ricerca | `Materiali.tutto` · `trovati`, `rigaMat`, `altroMat` in 07-studionuovo.ts · `AIGen.coda` |
| Come vai | punto debole, memoria, esami | `StudioNuovo.progressi` 07-studionuovo.ts · `vistaEsami` 07-extra.ts:352 |
| Crea | quiz, carte, appunto, mappa, piano | `apriCrea` · `apriMappa` · `scegliPiano` 07-generatore.ts:55 · `editorCorso` |

## Da separare dalla vista (da concordare con A)

1. **I giorni di un piano.** `vistaPiano` (07-studio.ts:1035) raggruppa le voci per data effettiva e conta gli arretrati mentre disegna. Serve la sola parte di scelta: piano → giorni con le loro voci. A l'aveva già indicata nella sua scheda.
2. **L'argomento.** `prossimo` e l'elenco `manca` sono chiusi dentro `StudioNuovo`, e `manca` nasce dentro `contenuto`, che disegna. Basta esporli: la regola del «prossimo passo» resta una sola. È anche il pezzo che manca alla Home, dove oggi un argomento mostra le azioni del menu e non i materiali.

## Punti da decidere prima di scrivere

- **«Nuova sezione Studio» accesa o spenta.** `Materiali` e `StudioNuovo` stanno in `studio-nuovo.js`, che si può caricare anche a interruttore spento (07-adattapiano.ts:90 lo fa già). Il layout nuovo li userebbe sempre. `vai('appunti')` e `vaiStudio('errori')` portano però in sezioni diverse nei due casi.
- **Piani non creati dall'AI.** `Materiali` lega i materiali alle unità dei piani AI. Per gli altri piani l'argomento resta con le azioni di `MenuLungo.voce`, come nella Home di adesso.
- **Più piani insieme.** Oggi Studio ne mostra uno per volta (`pianoScelto`). La vista a rami può mostrarli tutti al primo livello solo se sono pochi: con più di 3 serve un blocco «Altri piani».
- **Corsi a schede.** Restano dove sono (`vistaSottostep`), dietro un blocco solo: rifarli non è compreso nella stima.

## Peso

`app.js` ha 86 B liberi: le due separazioni non devono aggiungerne. La n. 2 sta tutta in `studio-nuovo.js`. La n. 1 tocca 07-studio.ts, che è in `app.js`: va misurata prima, oppure la funzione esce da lì.
