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
