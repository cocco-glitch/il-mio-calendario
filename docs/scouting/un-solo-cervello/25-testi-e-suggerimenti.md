# Layout nuovo: scritte che dicono «Altro» e suggerimenti (27/12/2026)

Fatto il 27/12 con le scelte di B (strada A, un pezzo solo): `src/su-richiesta/07-rami9testi.ts`, prova `test/testi_rami.py`. A interruttore spento resta tutto com'è. I testi nuovi vanno riletti.

Differenze dalla proposta: l'intensità usa il nome che l'app ha già («Standard Strutturato», «Intensivo (pre-esame)»), non «Intensità 2»; in Impostazioni il «?» non ha un suggerimento suo, perché nella prima schermata non ci sono righe con la freccia; ogni suggerimento tolto è legato a quello che lo sostituisce, così le novità che lo citano non si aprono vuote.

## Il conto giusto

Le «77 righe in 40 file» comprendevano i commenti. Le scritte vere sono **66 in 35 file**, e di queste **38, in 21 file, mandano in un posto** che nel layout nuovo si chiama in un altro modo. Le altre 28 sono la voce della barra di prima (già sostituita) oppure pulsanti e scelte che si chiamano «Altro» per conto loro.

## 1. Le strade: vecchia → nuova

| Scritta di oggi | Nel layout nuovo | Dove compare |
|---|---|---|
| Altro › Studio e AI › Spiegazioni AI (anche con → e con «› Claude») | Impostazioni › AI | `07-ia.ts:348, 679, 767, 771, 794, 855`, `07-spiegazioni.ts:94, 121`, `07-locale.ts:266`, `07-assistenteai.ts:190`, `07-codaquizui.ts:57`, `07-mapperevisione.ts:185`, `07-mascotte.ts:166` |
| Altro › Studio e AI, quando parla della chiave o del tetto di Claude | Impostazioni › AI | `07-aiclaude.ts:57, 64, 111, 143` |
| Altro › Studio e AI, per la Modalità esame | Impostazioni › Studio | `08-viste.ts:197`, `07-conservati.ts:37`, `07-aiuti.ts:62` |
| Altro › Studio e AI, per sonno, orari e pause | Impostazioni › Studio › Profilo | `07-conservati.ts:14`, `07-profilostudio.ts:76` |
| Altro → Studio e AI, nella configurazione iniziale | Impostazioni › Studio | `07-dominio.ts:373` |
| Altro › Studio e AI, per il carattere di Wind | Wind › Carattere | `07-aiuti.ts:124` |
| Altro › Dati e backup › Google Drive | Impostazioni › Dati e copie | `05-editor.ts:100`, `07-appunti.ts:224`, `07-ia.ts:855`, `07-locale.ts:267`, `07-pianocrea.ts:218` |
| Altro › Dati e backup, «Cancella i dati da qui» | Impostazioni › Dati e copie | `06-privacy.ts:123`, `07-proteggi.ts:59` |
| Altro › Dati e backup, modifiche messe da parte, audio, ultimo scambio | Impostazioni › Dati e copie | `08-sicuro.ts:50`, `09-main.ts:120`, `07-altrui.ts:76`, `07-aiuti.ts:125` |
| In Altro trovi i tuoi quiz, il Centro… | esce, vedi sotto | `07-aiuti.ts:65` |
| Promemoria e Note sono in Altro e nei riquadri di Oggi | I promemoria sono in Calendario, «Da fare»; gli appunti in Studio, «Materiali» | `09-main.ts:369` |
| Risultati della ricerca, «Altro › …» | Impostazioni › … (il ramo giusto) | `08-viste.ts:618` |

**Restano «Altro», ed è giusto:**

- `07-backup.ts:67`: lo si legge in Claude ma parla dell'app installata, che può avere l'altro layout. Proposta: «Nell'app, in Dati e backup o Dati e copie: «Importa backup», «Prendi da Claude».»
- `07-rami9zimpostazioni.ts:159`: si legge appena tornati al layout di prima, dove «Altro» c'è.
- «Altro ▾», «Altro degli appunti», «Altro della mappa», «Altro da creare», «Altro colore», «Altro file o intervallo», «Altro del piano», e la scelta «Altro» negli elenchi.

## 2. Come farlo senza toccare `app.js`

`app.js` ha 4 byte liberi, e 20 di queste 38 scritte stanno lì. Due strade:

| Strada | Costo | Rischio |
|---|---|---|
| **A. Tradurre quando il testo arriva a schermo** (consigliata): una tabella sola in un pezzo che si scarica solo col layout nuovo; passano di lì gli avvisi e i fogli | 0 byte in `app.js`, circa 0,8 KB nel pezzo nuovo | se qualcuno cambia una frase la strada resta quella vecchia: lo dice una prova che legge tutte le scritte del codice e fallisce se una strada «Altro › …» non ha la sua traduzione |
| B. Cambiare ogni scritta | da misurare, qualche centinaio di byte in `app.js`: serve alzare il tetto | nessuna rete se domani ne nasce una nuova |

## 3. Il «?» e i suggerimenti

Oggi il «?» cerca i pulsanti della schermata di prima. Nel layout nuovo, sulle sei schermate principali, trova **una voce su 49**: quella della barra. Non compare più nemmeno il fumetto del primo uso, e la «Guida» di Wind descrive ancora le schermate di prima.

Proposta: un pezzo solo, scaricato solo col layout nuovo, con i suggerimenti nuovi e l'elenco di quelli da nascondere. Li usano insieme il «?», il fumetto del primo uso, la «Guida» di Wind e le risposte di Wind.

| Schermata | Dove punta | Testo proposto |
|---|---|---|
| Home | «Adesso» | La prima cosa da fare, nell'ordine del piano. Tocca «Inizia»: si apre e parte il tempo. |
| Home | «Oggi» | Tocca per vedere la giornata. Il cerchio diventa verde con la spunta quando hai finito tutto. |
| Home | ingranaggio | Qui ci sono le impostazioni. Tieni premuto per rivedere i suggerimenti di una schermata. |
| Home | barra | (resta quello di oggi) Tieni premuta una sezione della barra per aprire le sue scorciatoie. |
| Studio | striscia dei giorni | Un cerchio per giorno. Toccane uno per vedere le sue attività; scorri di lato per gli altri. |
| Studio | un'attività | Tocca per aprirla: trovi lezione, quiz e appunti di quell'argomento. Il cerchietto a destra la segna come fatta. |
| Studio | «Prepara» | Crea quiz e flashcard per gli argomenti di oggi che non li hanno ancora. |
| Studio | «Il piano» | Da qui scendi: piano, materie, argomenti. La freccia in alto torna indietro di un passo. |
| Calendario | un giorno | Il cerchio è lo studio, i puntini sono gli impegni. Tocca un giorno per aprirlo, tieni premuto per aggiungere qualcosa. |
| Calendario | «Vedi a ore» | La giornata con gli orari: lì un impegno si sposta trascinandolo. |
| Calendario | «Da fare» | I promemoria: scaduti, di oggi, prossimi e senza data. |
| Biblioteca | un libro | Tocca un libro: si apre sul posto, con «Leggi», argomenti e file. Tieni premuto per spostarlo o eliminarlo. |
| Biblioteca | una cartella | Tocca per entrare. Per spostare un libro, tienilo premuto e trascinalo su una cartella. |
| Wind | campo | Chiedi, o scrivi un impegno come lo diresti: «dentista martedì alle 16». |
| Impostazioni | prima riga con la freccia | (resta quello di oggi) Le righe con la freccia aprono le scelte. |

**Escono, solo nel layout nuovo** (parlano di cose che lì non ci sono): `adesso`, `oggipiega`, `agendaoggi`, `step`, `studiotre`, `studionuova`, `lungomese`, `bibviste`. Gli altri restano: valgono nelle schermate più in fondo, che sono quelle di oggi.

## 4. «L2» in Studio

Nel layout nuovo non è più in Studio: si vede solo in «Il piano › Gestisci › Vedi tutto il piano», che è la pagina di prima. È l’intensità del piano, da 1 a 4. Lì confonde davvero: subito sotto, «L2 Elaborazione» è il livello di una lezione, un’altra cosa con la stessa sigla. Proposta: «Intensità 2».

Accanto a «L2» la pagina di prima mostra anche due avvisi che nel layout nuovo si vedono solo lì:

| Avviso | Oggi | Layout nuovo | Proposta |
|---|---|---|---|
| Il PDF è cambiato: controlla le pagine | Studio › Piano, a vista | solo in «Vedi tutto il piano». La protezione c'è comunque: prima di una lezione o di un quiz su quelle pagine l'app apre «Libro e pagine» | sotto «Libro e pagine», in «Gestisci»: «Il PDF è cambiato: controlla le pagine» |
| Studio impegnativo oltre … in N giorni | Studio › Piano, a vista, con «Tieni così» | in Oggi, solo se tocca a oggi; per gli altri giorni solo in «Vedi tutto il piano» | sotto «Ricalcola», in «Gestisci»: «N giorni oltre … di studio impegnativo» |
