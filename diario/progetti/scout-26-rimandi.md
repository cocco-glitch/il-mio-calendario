D → B. SCOUT 26, mappa dei rimandi. Base 934f978a, sola lettura. [M] = eseguito da me sulle funzioni vere o nell'app in Chromium con dati inventati; [L] = letto; [?] = stima o proposta non provata.

Prima, sulla verifica (2) di prima: la CI 51366079211 di 8e5ff5fa ora è verde. La condizione è sciolta: S2 è SÌ. Restano i due rilievi non bloccanti.

## In breve
1. **Se domani Claude scrive [S1 p. 42], il paragrafo sparisce in silenzio [M].** Lezione con 3 paragrafi citati [p. 41], [S1 p. 42], [[S1, p. 12]]: a schermo ne resta 1, e sotto si legge «Citazioni trovate: 1 su 1». Il controllo con [p. 42] e [p. 43] li tiene tutti e 3. Succede lo stesso con [slide 12] e [A p. 42].
2. **Costa anche una seconda chiamata [M]:** 2 richieste invece di 1 per quel concetto, la seconda con tutto il testo più la correzione.
3. **Causa [M]:** `Locale.fedele` toglie solo `[p. …]` prima di cercare i numeri inventati (07-locale.ts:184). «S1», «42» e «12» passano per numeri del testo assenti dalle pagine, si richiede, poi `senzaNumeri` toglie la frase. Quindi il lettore dei rimandi va cambiato PRIMA del prompt di F2, mai insieme o dopo.
4. **Difetto di oggi, senza seconda fonte [M]:** «La Tabella 2.1 riassume» fa comparire lì sotto la FIGURA 2.1. 07-figurelibro.ts:155 confronta il numero e non il tipo. In un libro che numera figure e tabelle separatamente capita.

## 1. Tabella
| Punto | file:riga | Formato | Da dove prende il libro | Cosa apre |
|---|---|---|---|---|
| Lezione, linguetta | 07-lezione.ts:87, 372-384 | [p. N], [pp. N-M], romani | `lib` della lezione | `apriLibroA`; pagina non trovata: «p. N?» fermo |
| Lezione, controlli | :105 citazioni, :120 controllo, :160 Dividi | come sopra | pagine della lezione | – |
| Pulizia del testo di Wind | 07-testowind.ts:13, 104 | `[p. N…]` largo | pagine passate | – |
| Numeri e paragrafi senza pagina | 07-locale.ts:181-228 | `[p. …]` largo | pagine passate | – |
| Rispiegazioni, «C'è un errore?» | 07-correggi.ts:23, 25, 139, 262 | `[p. N]` | `lib` | `apriLibroA` |
| Ripresi | 07-ripresi.ts:84 | solo `[p. N]` | nessuno, solo testo | niente |
| Quiz, linguetta | 07-quizapp.ts:449, 495 | campo `sourceRef.pagina` | `sourceRef.libro` | niente: è uno `span` |
| Quiz, «Apri pagina citata» | 07-quizsessione.ts:255-266 | `sourceRef` | id o nome, deve essere uno solo | pannello Libro; rifiuta senza versione del PDF |
| Quiz, foto della pagina | 07-quizfoto.ts:52-75 | numero ricavato da `cit.f` | fonti del quiz, file, nome | pannello, o lettore |
| Quiz, creazione | 07-cervelloquiz.ts:15, 105, 186, 692; 07-codaquizqualita.ts:64, 80; 07-cantierequiz.ts:61, 228 | `[[file, p. N]]`, «Pagina N» | nome del file nel testo | :15 apre Drive con #page |
| Quiz, importazione e controlli | 07-importaquiz.ts:42; 07-centro.ts:459, 471; 07-validatore.ts:33; 07-filtroquiz.ts:276 | «Libro, cap. 5, p. 112» | testo prima della virgola | – |
| Padronanza | 07-concetti.ts:157; 07-padronanzaui.ts:38-56 | «p. N», «slide N» | testo prima della virgola | `apriPaginaCitata` |
| Mappe | 07-mappeeditor.ts:113; 07-mapperevisione.ts:209; 07-mappaconcetti.ts:57 | campo `p`, «p. N» | libro della mappa | `apriLibroA` |
| Figure | 07-figurelibro.ts:144, 152-157, 181 | «Figura 2.1» | `lib` | zoom, poi `apriLibroA` |
| Voce | 07-voce.ts:26 (quiz, carte); 07-lezionevoce.ts:24 (lezione) | «p. N»; `[p. …]` | – | vedi sotto |
| Lettura con Wind | 07-leggio.ts:76, 80 | salta `.linguetta`, indica `.lz-fig` | – | – |
| Oggi e Agenda | `.voce-pagine .linguetta` | intervalli di pagine | scheda | – |
| Lettore, chat di Wind | 07-mascotte.ts:123, 171-176 | `[[libro, p. N]]` nel materiale | libro aperto | la risposta è testo semplice: nessun rimando toccabile |
| Appunti | 07-appunti.ts:679 `conLink` | `[[…]]` = collegamento a un appunto | – | cerca un APPUNTO con quel titolo |
| Flashcard, esporta e condividi | nessun riconoscitore trovato | testo com'è | nessuno | niente |
| Ricerca | nessun riconoscitore trovato in 06-trova.ts | – | – | – |
| Stampa | solo regole generali, style.css:1523 | – | – | nessuna regola per la linguetta |

**Senza PDF [L]:** lezione e mappe mostrano «Il libro non ha un PDF da aprire». Le figure mostrano la sola didascalia. La foto nel quiz non compare. «Apri pagina citata» dà un messaggio d'errore.
**Tre strade per aprire una pagina:** `apriLibroA`, `paginaCitata` (severa: versione e mappa esatta), `candidate` della foto (prova fino a 5 pagine). Sullo stesso rimando possono dare esiti diversi.

## 2. Espressioni regolari
**Pagine:** almeno 30 punti in 20 file. **Figure e tabelle:** almeno 11 punti in 6 file. È un conteggio con ricerca testuale: può mancarne qualcuno.

Dove non concordano [M]:
| Testo | Lezione | Quiz (coda) | Foto | Padronanza | Voce |
|---|---|---|---|---|---|
| [pp. 42-43] | intervallo | solo 42 | 42 | 42 | «pagina 42-43» |
| [pp. 42, 43] | non riconosciuto | 42 | 42 | 42 | «pagina 42, 43» |
| [p. xii] | sì | niente | 0 | niente | «p. xii» |
| [pag. 42], [page 42] | no | no | 42 | no | «pag. 42» |
| [[Fonte, p. 42]] | no | 42 | 42 | 42 | tolto |
| «cap. 3, …, p. 133» | – | **3 e 133** | – | 133 | – |

- **Errore vero [M]:** `/(?:pagina|p\.?)[\s:]*(\d+)/` (07-codaquizqualita.ts:64) non ha un confine di parola. Legge «cap. 3» come pagina 3 e «step 4» come pagina 4. Gravità bassa finché la fonte è scritta «Pagina N», come chiede il prompt; 07-studioverificaui.ts:69 però prende la prima, cioè la più piccola.
- **Ripresi [M]:** con `[[Fonte, p. 45]]` non trova la pagina e ripiega su quelle della scheda.
- **«Tavola 4», «Box 2.1», «Grafico 3», «Schema 2» [M]:** non sono didascalie per `Locale.didascalia`.

**Da tenere come unica:** quella della lezione (07-lezione.ts:87), con la fonte facoltativa davanti:
`/\[(?:(?<f>[A-Z]\d{1,2}),?\s+)?(pp?)\.\s*([0-9ivxlcdm]+)(?:\s*[-–]\s*([0-9ivxlcdm]+))?\]/gi`
[M] Su 16 formati, quelli che oggi la lezione riconosce danno gli stessi valori; in più legge [S1 p. 12], [S1, p. 12], [S1 pp. 12-14]. Attenzione: i gruppi numerati si spostano di uno (x[2] diventa x[3]). Per le figure: `DIDA` di 07-locale.ts:296, col tipo tenuto separato dal numero.

## 3. Un solo rimando [?]
```ts
type Rimando = { f: string;                 // '' = libro della lezione; 'S1' = chiave dichiarata
  tipo: 'pag' | 'fig' | 'tab'; da: string; a?: string; testo: string; i: number };
type FonteR = { chiave: string; libro: string; file?: string; nome: string; genere: 'libro' | 'slide' | 'appunti' };
Rimandi.leggi(testo, fonti)   // pezzi: testo e rimandi
Rimandi.togli(testo)          // per numeri, conteggi, voce
Rimandi.bottone(r, fonti)     // la linguetta
Rimandi.apri(r, fonti)        // l'unica strada
Rimandi.detto(r, fonti)       // voce e stampa
```
- **Chiave dichiarata:** vale solo se è fra le fonti della lezione. Chiave sconosciuta: linguetta «?» ferma, mai letta come pagina del libro e mai motivo per tagliare la frase.
- **La chiave si salva nel record della lezione** insieme alle fonti. Se la lezione la ricalcola, S1 può cambiare significato.
- **Non usare `[[S1, p. 12]]`:** negli appunti `[[…]]` è già un collegamento a un appunto [L].

**Aspetto**
| Fonte | Scritta | Segno oltre al colore |
|---|---|---|
| Libro | «p. 42», gialla, identica a oggi | nessuno |
| Slide | «Slide p. 12» | fondo neutro, bordo pieno |
| Appunti | «Appunti p. 3» | fondo neutro, bordo pieno e icona della penna |
| Da controllare | «p. 42?» | tratteggio, come oggi |

La differenza sta nella parola, quindi regge anche in scala di grigi e con il daltonismo. Il tratteggio NON va usato per una fonte: oggi vuol dire «da controllare». Con due file di slide serve il nome breve, a 360 px al massimo ~14 caratteri. Il contrasto va misurato sui token scelti.
**Voce:** oggi la lezione salta i rimandi. Consiglio: saltarli ancora e dire solo «Dalle slide:» all'inizio del riquadro. **Stampa:** «(Slide, p. 12)» per esteso e elenco delle fonti in fondo.
**Lezioni di oggi identiche:** test di blocco su HTML e testo letto di lezioni già salvate, prima e dopo.

## 4. Figure
- **Oggi [M]:** la figura si aggancia al primo paragrafo che ne contiene il NUMERO. «Vedi la Figura 2.1 delle slide» fa comparire la Figura 2.1 del libro. «Figure 2.1 e 2.2» aggancia la 2.1.
- **Non c'è:** nessun segno. La parola resta testo semplice.
- **Regola proposta:** chiave della figura = fonte + tipo + numero. Si cerca prima nella fonte del rimando più vicino nella STESSA frase, altrimenti nel libro. Se il numero esiste in due fonti e la frase non dice quale: nessuna apertura automatica, si mostrano le due voci. Mai una scelta silenziosa.
- **Apertura dal testo:** il motore c'è già. `FigureLibro.zoom(da, immagine, {dida, s, apri})` fa nascere l'immagine dal rettangolo di `da` (07-figurelibro.ts:164-222) e, se `da` non contiene un'immagine, usa il rettangolo di `da` stesso [L]. Mancano tre cose: rendere «Figura 3.2» un pulsante, l'indice numero → ritaglio (oggi solo per le pagine del concetto), il ritorno al punto di partenza in chiusura, che oggi è una dissolvenza di 160 ms.
- **Chi la può chiamare:** oggi lezione, foto nei quiz e immagini dei quiz (07-quizapp.ts:696). Con `Rimandi.apri` anche rispiegazioni, Ripresi, chat di Wind e mappe. Movimento ridotto già rispettato. Non ho confrontato con l'artefatto «Wind e la lezione».

## 5. Che cosa si rompe con [S1 p. 12] [M]
| Funzione | Oggi |
|---|---|
| `Lezione.citazioni` | non la vede: «paragrafo senza pagina» |
| `Locale.fedele` | «numeri non nelle pagine: 1», cioè l'1 di S1 → seconda chiamata → **frase tolta** |
| `TestoWind.ripulisci` | la lascia, ma non la conta come citazione |
| `MappaPagine.verifica` | **✅ pagina 12 del LIBRO** se le parole ci sono |
| Quiz: coda, foto, padronanza | **pagina 12 del libro** |
| Voce del quiz | legge «S1 pagina 12» |
| Voce della lezione | [L] non la toglie: verrebbe letta |
| Ripresi | nessuna pagina |

Due guasti opposti: la lezione cancella, i quiz aprono la pagina sbagliata con aria sicura. Il secondo è peggiore, perché non si nota.

## 6. Pezzi
| # | Pezzo | Chi | Quando |
|---|---|---|---|
| R0 | Figura e tabella distinte in 07-figurelibro.ts:155; confine di parola in 07-codaquizqualita.ts:64 | chi è libero | subito, indipendente |
| R1 | Modulo `Rimandi` + test di blocco; lezione, testowind, locale, correggi, lezionevoce lo usano. Nessun cambio visibile | A (sta già lavorando su quei file) | dopo F0 e dopo «Chiedi a Wind» |
| R2 | `Rimandi.apri` unico, sopra le basi corrette | A | con F0 |
| R3 | Fonti e chiavi salvate nella lezione, linguetta per fonte | A | con F1, prima del prompt di F2 |
| R4 | Quiz: `sourceRef` come unica verità, via le letture dal testo libero | A o B | con F5 |
| R5 | «Figura 3.2» toccabile, apertura dal testo | A | dopo R3 |
| R6 | Chat di Wind, Ripresi, flashcard, mappe | dopo | dopo R3 |

C non è toccato: le cartelle cambiano come si trova un materiale, non come si cita. Serve solo che l'id del materiale resti lo stesso quando cambia cartella.
**Sottrazione:** R1 toglie almeno 12 espressioni (locale, lezione, testowind, lezionevoce, correggi, ripresi); R2 porta 3 strade di apertura a 1.
**Rischio di peso:** un commento in 07-lezione.ts:102-104 dice che lezione.js era a 1 byte dal tetto. `Rimandi` va in un chunk condiviso, e il peso va misurato prima.

## Decisioni per l'utente
1. Il quiz deve avere la linguetta toccabile come la lezione? Oggi non lo è. **Consiglio: sì, dopo la risposta;** prima, resta il pulsante che segna la consultazione.
2. La voce deve dire la fonte? **Consiglio: solo «Dalle slide», mai la pagina.**
3. Figura presente in due fonti: **consiglio: mostrarle entrambe e far scegliere.**

## Non fatto
Claude vero, iPad, PDF veri, schermate dei nuovi aspetti. Le figure sono provate senza PDF, sulla sola didascalia. La regex unica è provata in Node, non nell'app. Non ho misurato quanto è frequente il caso «Tabella 2.1 / Figura 2.1» nei libri veri.
