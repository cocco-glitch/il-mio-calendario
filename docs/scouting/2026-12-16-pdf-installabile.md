# Scouting — PDF vero in Claude oltre i 10 MB, installato da sé (16/12/2026)

## Domanda
In Claude (artefatto) un libro oltre i 10 MB si apre solo come testo: il connettore Drive scarica file interi fino a 10 MB.
Lo studente vuole il **PDF vero** (figure, formule, impaginazione), **subito**, con installazione e disinstallazione
**automatiche, a 0 click e senza interfaccia** (requisito esplicito dell'utente, 16/12).
Criterio di fatto: aprendo una pagina qualsiasi di «Fasano bio» (225 MB) in Claude, il testo compare subito e il PDF di quella
pagina lo sostituisce da sé senza tocchi; nessun pulsante «Installa»/«Disinstalla»; lo spazio occupato resta sotto un tetto fisso.

## Già nel progetto
- `PdfCache` (`src/07-studio.ts:395`): cache dei PDF nel Cache API con sfratto LRU a 10 file (`sfratta`), versioni per modifiedTime.
  È già una «disinstallazione automatica»: si riusa per i pezzi, niente secondo archivio.
- `FontiStudioDrive.dividi` (`07-fontistudiodrive.ts`): divisore unico «≤ 9 MB per parte» per tutto ciò che l'artefatto legge (testo, ponte).
- `FontiStudioDrive.dalLettore` (16/12): la PWA, aprendo un PDF di Drive nel lettore, salva il testo su Drive. Il taglio in pezzi
  parte dallo stesso punto (stesso PDF già scaricato, 0 click).
- `alPosto` + `vista`: il lettore dell'artefatto mostra il testo salvato quando il PDF non arriva → è il «subito» mentre il pezzo arriva.
- Il connettore (`Artefatto.drive`): `download_file_content` solo file interi, **nessun intervallo di byte** (schema dello strumento
  verificato il 16/12: parametri `fileId`, `revisionId`, `exportMimeType`). Quindi i pezzi li deve preparare la PWA.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Netflix «Download Next Episode» | finito un episodio lo cancella e scarica il successivo, da sé | 0 click, spazio costante | solo in Wi‑Fi; non sui piani con pubblicità | help.netflix.com/node/101262 [C] |
| Apple Books (Mac) | «Remove Downloads → Automatically When Finished» | disinstallazione automatica | scelta da attivare; su iPhone solo manuale | support.apple.com/guide/books/ibks67184a3a [C] |
| Kindle | «Remove Download»: il libro resta in libreria, esce dal dispositivo | separa libreria e copia locale | manuale | help.overdrive.com/0694 [D] |
| pdf.js / Google Drive anteprima | pagine a richiesta con richieste a intervalli (PDF linearizzato) | apre subito pagine di file enormi | serve l'HTTP Range: il connettore non lo offre | conoscenza di Claude [C] |
| Strumenti «split PDF» nel browser (pdf-lib) | `copyPages` in un documento nuovo, `save()` | nessun server | memoria ≈ 2–3× il file; i pezzi possono pesare più del previsto | dev.to (2024–25) [D] |

## Cosa dice la ricerca
- Principio multimediale: parole + immagini pertinenti > solo parole (Mayer, sintesi di 11 esperimenti, effetto mediano d ≈ 1,39) [B];
  vale per figure che spiegano, non decorative: per un libro di biologia le figure sono contenuto → il PDF vero ha valore didattico.
- Attrito d'accesso: ogni passaggio prima di iniziare riduce la probabilità di iniziare (letteratura sulle «implementation intentions»
  e sul costo d'avvio, Gollwitzer & Sheeran 2006, d = 0,65 per i piani se‑allora) [A] — indiretto: sostiene lo 0 click, non lo misura.
- Spazio nel browser: dal iOS 17 un'origine può usare fino a ~60 % del disco; un iframe di terze parti (il caso dell'artefatto) ha
  una quota ridotta e partizionata [C, MDN; test WebKit]. **Non verificato** il numero per l'artefatto su iPhone [?] → tetto basso e prova.
- Safari cancella lo storage scrivibile dagli script dopo 7 giorni senza uso [C, web.dev] → i pezzi sono una cache, mai l'unica copia.

## Valutazione
| Opzione | Efficacia | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| A. PWA taglia il PDF in pezzi ≤ 9 MB (pdf-lib) + artefatto li scarica da sé, LRU | PDF vero, 0 click [B per il valore delle figure] | ~4 h, ~350 righe + 2 test | pdf-lib ~180 KB gzip, solo PWA, su richiesta; 0 token | memoria del telefono sul PDF da 225 MB; +225 MB su Drive; quota iframe [?] |
| B. PWA salva immagini JPEG delle pagine | figure sì, testo non selezionabile | ~4 h; resa di ~1.000 pagine = minuti di CPU sul telefono | 0 KB di libreria | lento e caldo sul telefono; qualità |
| C. Restare al solo testo | nessuna figura | 0 | 0 | non risponde alla richiesta |

## Proposta di fusione
**A**, col modello Netflix (0 click, spazio costante) e il ripiego che abbiamo già (testo subito):
1. **PWA, 0 click:** quando `dalLettore` salva il testo di un PDF di Drive > 9,5 MB, in coda taglia anche i pezzi: pagine per pezzo
   = 9 MB ÷ (peso ÷ pagine) («peso diviso le pagine», idea dell'utente), con verifica dopo `save()` e nuovo taglio a metà se un pezzo
   supera 9 MB. Carica i pezzi uno alla volta (riprende da dove era) e per ultimo l'indice `pezzi-<id>-<versione>.json`.
2. **Artefatto, 0 click e senza interfaccia:** il lettore apre la pagina → mostra subito il testo salvato → scarica in sottofondo
   il pezzo che la contiene → appena c'è, la pagina diventa il PDF vero (stessa pagina, stesso zoom). Vicino alla fine di un pezzo
   scarica da sé il successivo (come «Download Next Episode»).
3. **Disinstallazione automatica:** i pezzi stanno in `PdfCache`; oltre il tetto esce il pezzo usato meno di recente (LRU). Nessun
   pulsante. Se lo spazio non c'è o il browser rifiuta, resta il testo, senza avvisi ripetuti.
Scartato: pulsanti Installa/Disinstalla (richiesta dell'utente); scaricare il libro intero (225 MB, minuti); il solo Wi‑Fi di Netflix
(su iPhone il browser non dice se si è in Wi‑Fi: la funzione non partirebbe mai) — vedi decisione 1.

## Piano e tattiche
0. Prova di fattibilità: nell'artefatto, scrivere e rileggere 2 pezzi da 9 MB nel Cache API (Chromium; su iPhone lo prova l'utente).
1. Test rossi: `pdf_pezzi.py` (PWA: indice e pezzi ≤ 9 MB, 2 materie/2 lingue; ripresa dopo interruzione) e caso artefatto
   (testo subito, poi tela; pezzo successivo da sé; LRU oltre il tetto; nessun pulsante nuovo).
2. Chunk `pdf-pezzi.js` (PWA) con pdf-lib (licenza MIT) in `public/lib/`, caricato solo quando serve; tetto di peso in `prestazioni.py`.
3. `FontiStudioDrive`: `pezzi()` nella PWA, `pezzo(p)` nell'artefatto; lettore: testo → tela senza cambiare pagina.
4. Allineamento (lettore, Biblioteca «Leggibili anche in Claude», fonti delle schede, lezione con figure), NOVITA, CI, Chromium 360.

## Decisioni per l'utente
1. Dati mobili: la PWA carica i pezzi (225 MB per «Fasano bio») anche in 4G, una volta per libro? **Consiglio sì**: su iPhone il
   browser non distingue Wi‑Fi e 4G, quindi «solo Wi‑Fi» vorrebbe dire mai. In alternativa: solo con la PWA collegata alla corrente? (non rilevabile su iPhone)
2. Tetto dello spazio in Claude: **consiglio 6 pezzi (~54 MB)**, LRU. Più pezzi = meno attese, più spazio.
3. Libreria per tagliare: **consiglio pdf-lib** (MIT, matura, solo nella PWA).

## Fonti
- Netflix, Download Next Episode: https://help.netflix.com/en/node/101262 [C]
- Apple Books, Remove Downloads: https://support.apple.com/guide/books/ibks67184a3a/mac [C]
- OverDrive/Kindle: https://help.overdrive.com/0694.html [D]
- MDN, quote e sfratto: https://developer.mozilla.org/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria [C]
- web.dev, storage: https://web.dev/articles/storage-for-the-web [C]
- WebKit, policy di storage: https://webkit.org/?p=14403 [C]
- pdf-lib split nel browser: https://dev.to/sunshey/how-to-split-pdf-files-in-the-browser-no-server-required-5h2p [D];
  memoria: https://dev.to/sunshey/how-to-merge-large-pdfs-in-the-browser-without-crashing-49il [D]
- Mayer, Multimedia Learning (2009, 2ª ed.), principio multimediale [B]; Gollwitzer & Sheeran 2006, meta-analisi [A]

## Revisione dopo la prova sull'iPhone (16/12, sera)
- **Esito della prova:** su «Fasano bio» (225 MB) pdf-lib 1.17.1 si ferma con «Expected instance of e, but got instance of undefined» e centinaia di «Invalid object ref» verso la fine del file. pdf.js invece lo apre. Nessun pezzo è arrivato su Drive.
- **Riprodotto in laboratorio:** un catalogo che punta a un albero delle pagine introvabile dà a pdf-lib lo stesso errore (`test/pdf_pezzi.py`, caso «PDF che pdf-lib rifiuta»).
- **Decisione:** niente più lettura del PDF nella PWA. Il file si divide in blocchi di byte grezzi ≤ 9 MB con `Blob.slice`: zero copie, vale per qualsiasi PDF (regola dell'universalità). L'artefatto lo apre con pdf.js a intervalli (`PDFDataRangeTransport`) e chiede solo i blocchi che servono.
- **Problema trovato misurando:** all'apertura pdf.js legge l'oggetto di ogni pagina fino all'ultima. Nei libri in cui questi oggetti sono sparsi nel file, con blocchi da 9 MB scaricherebbe tutto il libro (225 MB) già alla prima pagina.
- **Rimedio:** la PWA apre il PDF a intervalli dal Blob locale e registra i pezzi da 4 KB letti per l'apertura e per le pagine prima e ultima. Li salva in un file «scheletro» (tetto 9 MB). Nel test: 26 pezzi da 4 KB su 353; fino a p. 12 servono 2 blocchi su 6.
- **Rischio residuo [?]:** se la tabella degli oggetti di un PDF è rotta, pdf.js la ricostruisce leggendo tutto il file. Lo scheletro si ferma a 9 MB e il resto arriva dai blocchi. Si misura solo con la prova sull'iPhone.
