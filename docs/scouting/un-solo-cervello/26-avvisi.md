# 26 · Gli avvisi: dov'erano, dove vanno (27/12/2026, notte)

Un **avviso** è un testo che l'app mostra da sola perché qualcosa chiede attenzione. Non lo sono i comandi, le conferme («Salvato») e i numeri normali.
Tabella fatta leggendo il codice, prima di toccarlo. Classi di D: **AV1** dati e accesso, **AV2** studio.
«Oggi» = layout di oggi; «Nuovo» = layout nuovo al commit `92d7655c`. ✅ c'è, 🟡 c'è ma più lontano, ❌ non si vede.

## Avvisi scritti dentro una schermata

| # | Avviso (testo di oggi) | Classe | file:riga | Oggi | Nuovo | Dove va |
|---|---|---|---|---|---|---|
| 1 | «⚠ Studio impegnativo oltre … in N giorni, sommando le materie…» + «Tieni così», «Ricalcola…» | AV2 | `07-pianiai.ts:202` | Studio › Piano, a vista | ❌ solo in fondo a «Gestisci › Vedi tutto il piano» | Il piano, sotto «Ricalcola»; in Studio una riga a parole che ci porta |
| 2 | «Il PDF è cambiato: controlla le pagine.» + «Controlla» | AV1 | `07-pianiai.ts:239` | Studio › Piano, a vista | ❌ come sopra | In Studio a vista, con «Controlla»; nel piano, sotto «Gestisci» (è lì «Libro e pagine») |
| 3 | «Piano parziale. Attività fuori calendario (N): …» e «senza simulazione…» | AV2 | `07-studio.ts:893`, testo da `07-motorepiano.ts:534` | Studio › Piano, sotto il righello | ❌ come sopra | Il piano, sotto «Ricalcola»; in Studio la stessa riga del n. 1 |
| 4 | «Senza accesso i dati restano solo su questo dispositivo…» + «Collega Google Drive» | AV1 | `07-studio.ts:929` | Studio senza piani, a vista | ❌ solo in Impostazioni › Dati e copie | Studio senza piani, in fondo ai blocchi |
| 5 | «Esame passato, N step non fatti» | AV2 | `07-studio.ts:1017`, `:848` | Studio › Piano, nel righello | ❌ il piano passato esce dai conti (`07-rami3giorno.ts:103`) | Il piano: riga con queste parole, che apre quel piano |
| 6 | «⏸ Piano in pausa: non compare in Oggi…» | AV2 | `07-generatore.ts:61` | Studio › Piano, sul piano scelto | 🟡 tutti in pausa: a vista in Studio; uno solo: «In pausa» in «Gestisci» | Il piano: riga «In pausa: nome», che apre quel piano |
| 7 | «In ritardo di N step» + «Quali», «Ripianifica» | AV2 | `07-studio.ts:850`, `:1017` | Oggi e Studio, a vista | ✅ Home «Rimaste indietro», Studio «N in ritardo», «Ricalcola» coi numeri | resta |
| 8 | «N avvisi di copertura» | AV2 | `07-pianiai.ts:248` | dentro il menu «Gestisci» | ✅ dentro «Gestisci» (stessa distanza) | resta |
| 9 | «⚠ Oggi N ore di studio impegnativo…» | AV2 | `07-pianiai.ts:221` | Oggi, a vista | ✅ Home «Giornata piena», il testo intero un tocco dopo | resta |
| 10 | «Modalità esame: niente carte nuove, solo ripasso.» + «Spegni» | AV2 | `08-viste.ts:196` | Oggi, a vista | ✅ Home, blocco Esame «Solo ripasso, niente carte nuove»; «Spegni» un tocco dopo | resta |
| 11 | «Com'è andato l'esame?» | AV2 | `07-esami.ts:56` | Oggi, a vista | ✅ Home, in fondo ai blocchi | resta |
| 12 | Esame tra N giorni | AV2 | `08-viste.ts:178`, `:203` | Oggi, a vista | ✅ Home, blocco Esame | resta |
| 13 | Promemoria «scaduto» | AV2 | `08-viste.ts:247` | Oggi, a vista; numero su Altro | ✅ Home «Promemoria, N scaduti»; numero su Calendario | resta |
| 14 | «Domani: N impegni» (dalle 19) | info | `08-viste.ts:256` | Oggi, a vista | 🟡 Home › Oggi, scorrendo al giorno dopo | resta: non è un avviso, e il giorno dopo è a un gesto |
| 15 | N ripassi in scadenza | AV2 | `08-viste.ts:219` | Oggi, a vista | ✅ numero su «Ripassa» in Studio e «Adesso» in Home | resta |
| 16 | «N carte sostituite per errore» + «Rimetti» (30 giorni) | AV1 | `07-importacarte.ts:209` | Studio › Ripassa, sopra i mazzi | 🟡 Studio › Ripassa › Mazzi | Ripassa: stessa riga, stesso elenco |
| 17 | «Mazzi di piani eliminati» + «Tieni», «Elimina» | AV2 | `07-carte.ts:381` | Studio › Ripassa, sotto i mazzi | 🟡 Studio › Ripassa › Mazzi | Ripassa: a parole sul blocco Mazzi («2 di piani eliminati») |
| 18 | «Messi da parte» + «Rimetti» | AV1 | `08-sicuro.ts:42` | Altro › Dati e backup | ✅ Impostazioni › Dati e copie, primo | resta |
| 19 | Accesso a Drive perso o in errore | AV1 | `09-main.ts:271` | pallino in testata | ✅ pallino sull'ingranaggio; in Home, a parole, «Tocca per accedere di nuovo a Google.» | resta |
| 20 | Versione nuova pronta | AV2 | `08-viste.ts:711` | Altro, prima riga | ✅ Impostazioni, prima riga; puntino sull'ingranaggio | resta |
| 21 | Libro «Su un altro dispositivo» | AV1 | `07-bibliotecapagina.ts:22` | scheda del libro nell'elenco | da provare con un PDF mancante | vedi prova |
| 22 | «⚠ non più in cache: aggiungilo di nuovo» | AV1 | `07-bibliotecapagina.ts:223` | libro › File | ✅ libro › File (stessa funzione) | resta |
| 23 | Indice di una versione precedente | AV1 | `07-bibliotecapagina.ts:300` | libro › Indice | ✅ più vicino: appena aperto il libro, «Da ricontrollare» | resta |
| 24 | «Pagine sospese» + «Riprendi», «Scarta» | AV1 | `07-bibliotecapagina.ts:170` | libro › Panoramica | ✅ appena aperto il libro | resta |
| 25 | «⚠ N errori nell'indice» + «Ripara errori» | AV2 | `07-bibliotecapagina.ts:305` | libro › Indice | ✅ libro › Argomenti (stessa funzione) | resta |
| 26 | Esiti della Biblioteca, con «Annulla» | — | `07-bibliotecapagina.ts:320` | in cima | ✅ in cima (stessa funzione) | resta |

## Avvisi a comparsa

Gli avvisi che compaiono in basso (`avviso()`: memoria piena, versione più nuova su Drive, copia del giorno non fatta, archivio ridotto, lezione audio da trascrivere, promemoria che scattano, schermata caduta) sono **gli stessi nei due layout**: la funzione è una e non dipende dall'interruttore.
Resta un difetto: alcuni dicono «Altro › …», una strada che nel layout nuovo non c'è. È il lavoro del documento 25.

## Riassunto

- **5 persi** (n. 1-5) e **3 più lontani** (6, 16, 17), su 26. Tutti e 5 i persi stanno in Studio: la vista intera del piano è scesa in fondo a «Gestisci» e si è portata dietro ciò che mostrava da sola.
- La prima tabella delle funzioni non li aveva visti perché contava i **comandi** (ogni pulsante di «Gestisci» c'è). Un testo che compare da solo non è un comando.
- Regola per la cura: non si spostano uno per uno. Una funzione sola raccoglie gli avvisi del piano; Studio e «Il piano» leggono la stessa, e la prova confronta le due liste (oggi e nuovo) con gli stessi dati.
- I testi e i pulsanti sono quelli di oggi (AV3). Con dati veri insieme ne escono al più 3 in Studio (n. 1, 2, 3), quindi il raggruppamento di AV5 non serve; n. 5 e 6 stanno solo in «Il piano».

---

## Confronto con la tabella di D (103 righe), fatto dopo

D ha chiuso la sua senza guardare questa. Le righe qui sotto sono di `ae34fe4f`. Conto le **voci**, non le righe.
**Come provocarlo** serve al campione che D prova sullo schermo.

### Voci sue che nella mia tabella ci sono già
`08-viste:185,187,196,220,243` · `07-pianiai:206,221,239,247` · `07-esami:58` · `07-studio:929,1017` · `07-generatore:62` · `importacarte:212` · `07-carte:383` · `08-sicuro:45,49` · `bibliotecapagina:165,188,213,215,292,297` · `09-main:252,267,623`.

### Voci sue che mi mancavano

| Voce di D | Che cos'è | Esito nel layout nuovo | Come provocarlo |
|---|---|---|---|
| `studionuovo:164`, `07-extra:61` | «N domande da approvare» (scritte dall'AI) | **PERSA** con «Studio unico» acceso → curata: blocco in Studio › Materiali | due record `propq` |
| `07-studio:833` | «da controllare» accanto alle pagine della singola voce | non si vede sulla voce, ma lo stesso motivo è in cima a Studio (n. 2) e «Controlla» elenca gli argomenti toccati. Non lo ripeto: sarebbe doppio (AV4). Avviare la voce passa comunque da «Libro e pagine» (`07-extra.ts:712`) | PDF sostituito con un altro numero di pagine |
| `07-studio:1062`, `:1075` | «In ritardo» sulla voce, «da recuperare» sui giorni passati | a posto: «In ritardo» in «Rimaste indietro» (Home e Studio), cerchio tratteggiato col numero a voce | una voce di ieri non fatta |
| `07-coda:190-192` | «+N oltre il tetto: tornano nei prossimi giorni» | a posto: Ripassa › ripassi di oggi, «N nei prossimi giorni» (`07-rami2voci.ts:47`) | più ripassi del tetto di 30 min |
| `07-pianiai:236` | De-load fino al… | più lontano (Vedi tutto il piano); alla partenza c'è l'avviso a comparsa. Va con «L2» nel pezzo dei testi | `deload.attivo` nel piano |
| `08-viste:140`, `:579` | scadenza in rosso, gruppo «Scaduti» in Promemoria | a posto: stessa riga e stessa pagina; Calendario › Da fare ha «N scaduti» | promemoria di ieri |
| `08-viste:92` | «Sezione non disponibile» + «Riprova» | a posto: funzione comune; i pezzi nuovi hanno il loro avviso (prova `moduli_mancanti`) | rete ferma, primo accesso |
| `08-viste:719`, `:675` | stato di Google Drive | a posto: Impostazioni, primo blocco, e Dati e copie | uscire da Drive |
| `08-viste:668`, `:686` | dove si salva, «anteprima di prova» | a posto: Impostazioni › Dati e copie › Spazio (le righe si spostano, quelle sconosciute vanno in fondo: `impostazioni_rami`) | finestra privata |
| `08-viste:698` | «Problemi tecnici (N)» | a posto: Impostazioni, in fondo, «Problemi», col numero a voce | un errore nel registro |
| `07-spazio:12,25,33-36,46` | spazio quasi pieno, PDF solo qui, immagini in attesa | a posto: Impostazioni › Dati e copie › Spazio, stesso disegno | un PDF solo locale |
| `07-carte:579` | taratura dei ripassi | a posto: Studio › Ripassa › Mazzi (stessa pagina) | — |
| `07-extra:48,60` | «Da rifare · N», «Domande sbagliate · N» | a posto: Studio › Ripassa, blocco «Da rifare» col numero | domanda sbagliata |
| `07-extra:294,298,319,364,246`, `padronanzaui:44` | ritardo, ricordo a rischio, esami senza voto, concetti da sistemare | a posto: stessa pagina, da «Il piano › Memoria» ed «Esami» | — |
| `bibliotecapagina:172` | «Pronto per Claude» o «Prepara» | a posto: libro aperto | libro senza testo su Drive |
| `bibliotecapagina:278,296` | voci dell'indice fuori ordine, indice con i capitoli | a posto: libro › Argomenti (stessa funzione) | indice con pagine che tornano indietro |
| `legami:79-86` | la fonte e gli argomenti del piano | un tocco più lontano: libro › «Usato da», che dice «Niente, per ora». Non è urgente: spiega perché manca un collegamento, non chiede un gesto | libro in inglese, piano in italiano |
| `bibliotecaviste:36` | «Da completare in Claude» | a posto: libro aperto, stesso riquadro | scheda incompleta |
| `bibliotecaviste:83`, `07-studio:868`, `07-studio:484` | comparse | comuni ai due layout | — |
| `preparatutti:116,133` | «Preparazione interrotta», pillola | a posto: Biblioteca, riga «Prepara tutti»; la pillola è comune | fermare a metà |
| globali sui dati (`09-main`, `03-modello`, `01-util`, `06-drive`, `06-blocco`, `audio`) e gli altri globali mandati da D | comparse, pillole, schermate intere | comuni: `avviso()` e la pillola non dipendono dal layout. **Da provare**: che la barra nuova e il campo di Wind non li coprano | `avviso('prova', 0)` |

### Esito
- La mia tabella era incompleta: una voce persa in più. In tutto **6 persi** e **5 più lontani** (6, 16, 17, De-load, legami).
- Le altre voci di D erano già a posto per il codice. «A posto per il codice» non vuol dire provato: lo prova D a campione.

## La cura (prova `test/avvisi_rami.py`)

| Avviso | Dove si vede adesso |
|---|---|
| 1 carico, 3 fuori calendario | Il piano, in cima, testo e pulsanti di oggi; in Studio «Da guardare nel piano · 3 giorni pesanti, 4 attività fuori calendario» |
| 2 PDF cambiato | Studio, in cima, con «Controlla»; anche in cima al piano |
| 4 dati solo qui | Studio senza piani, in cima |
| 5 esame passato | Il piano, un blocco col testo di oggi; se tutti i piani sono passati, anche nella riga di Studio |
| 6 in pausa | Il piano, sul blocco «Gestisci»: «In pausa: nome» |
| 16 carte sostituite | Studio › Ripassa, in cima |
| 17 mazzi di piani eliminati | Studio › Ripassa, sul blocco «Mazzi» |
| 21 PDF su un altro dispositivo | provato: nell'elenco non si vedeva, solo aprendo il libro. Adesso «312 pagine, su un altro dispositivo» |
| domande da approvare | Studio › Materiali, un blocco |

Differenza dalla prima idea: gli avvisi del piano stanno **in cima** e non sotto «Gestisci» e «Ricalcola». Sotto, a 360x780, li copriva la barra.

## La prima volta, col suggerimento aperto (chiesto da B, 27/12)

Prova V10 di `test/avvisi_rami.py`: Home, Studio coi guai del piano, Calendario, Biblioteca e Wind, a 360x780, testo 1 e 1,3.

- Il suggerimento non copre gli avvisi di Studio (PDF cambiato, «Da guardare nel piano»), né il comando principale, né i pulsanti in alto.
- Un avviso a comparsa gli sta sopra e il suo pulsante si tocca.
- Si chiude con un tocco.
- In Home, con «Tocca per accedere di nuovo a Google.», non esce finché l'avviso c'è (`test/testi_rami.py` T9).
- Copre contenuto ordinario: in Home i blocchi «Oggi» ed «Esame», in Studio «I piani», nel Calendario alcune settimane, a testo 1 anche il giorno di oggi. Un tocco e torna a vista, e non esce più.
- Non provati qui: le pillole e il timer.

### Dentro i livelli (V11, 27/12)

Quattro difetti veri, tutti rossi prima della cura, a testo 1 e 1,3:

| Dove | Che cosa copriva | Quale suggerimento |
|---|---|---|
| Ripassa | «N carte sostituite per errore» | la freccia per tornare |
| «Il piano» | «Il PDF è cambiato» e gli altri avvisi dei piani | la freccia per tornare |
| Libro aperto | «Pagine sospese»; senza avvisi, «Leggi» | «Tocca un libro» |
| Libro › Argomenti | «È arrivata una versione nuova di un PDF», «N errori nell’indice» | i suggerimenti dell’indice |

Quinto caso, su iPad (1180x820): il suggerimento dei giorni, centrato sulla striscia intera, copriva in parte il comando principale dell'attività aperta a lato. Ora punta al giorno scelto.

Regola unica (`scansa()` in `07-rami9testi.ts`): un suggerimento uscito da sé che coprirebbe un avviso o «Leggi» si toglie prima di vedersi, non conta come letto e ci riprova al disegno dopo. Vale anche se è l'avviso ad arrivare dopo. Quello chiesto con «?» resta.

Timer e pillole (V13, 27/12): a testo 1,3 su 360 px, in Studio e Calendario, il suggerimento copriva «Pausa» e «Ferma» del timer, e la registrazione copriva «Ho capito» e «Tutorial». Ora si scansa anche da loro. A testo 1 e su iPad non succedeva: lì il suggerimento esce come prima.

### Chi è protetto (V12: questa tabella e `LIBERI` devono dire la stessa cosa)

Una riga per ogni avviso AV1 della prima tabella: il selettore che sta in `LIBERI`, o il motivo per cui non serve.

| n. | Selettore in `LIBERI`, o motivo |
|---|---|
| 2 | `.rm-avv` |
| 4 | `.primi-passi` |
| 16 | `[data-sostituite]` |
| 18 | motivo: le Impostazioni non hanno suggerimenti |
| 19 | `.rm-drive` |
| 21 | motivo: è una parola nella riga del libro, non un avviso a sé |
| 22 | motivo: è una parola nella riga del file, non un avviso a sé |
| 23 | `[data-v="vecchio"]`, `.bib-lista > [role="status"]` |
| 24 | `.rm-pan > .bib-scheda` |
| 25 | `.bib-lista > .bib-dubbio` |
| comando | `.rm-pan > .btn`, `.rm-cp > .btn` |
| sopra | `#timer-barra`, `#pillole > *` |

Il n. 25 è AV2: sta qui perché è nella stessa pagina del 23.
Un testo nuovo con «⚠», l'icona «avvertenza» o `role: 'alert'` fa diventare rossa V12 finché non si decide: se è un avviso dentro una schermata entra in questa tabella e in `LIBERI`; in ogni caso il suo testo va in `test/avvisi_censiti.json`.
Limite: un avviso scritto senza nessuno dei tre segni il censimento non lo vede.
