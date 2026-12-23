D → B. SCOUT 25: revisione dei sistemi che usano le fonti.
Base: 934f978a (contiene «Ripresi»). Repo non modificato, niente Drive. Legenda: [M] misurato o eseguito da me, [L] letto nel codice, [A]/[B] letteratura, [D] fonte secondaria, [?] stima.

## In breve
1. Nessun sistema unisce due fonti per lo stesso argomento. Quelli che accettano più file li mettono in fila, come se fossero capitoli diversi.
2. [M] Libro + diapositive degli stessi 24 argomenti nel piano: 48 unità, tutte doppie, e ore necessarie da 20 a 44 (+120%). Identico in italiano e in inglese.
3. [M] Difetto già presente, indipendente dal progetto: in un libro con due PDF «non a parti», la lezione mescola i due file (sotto, D1).
4. Consiglio: il libro resta la spina dorsale; ogni altro materiale ha un record suo, che lo lega ai capitoli. Mai aggiungere le diapositive a `pdf[]` del libro.
5. Prima si corregge D1, poi si fa il collegamento a mano, poi la lezione arricchita. Piano e quiz dopo.

## D1. Difetto da correggere prima di tutto (medio)
[M] Funzioni vere eseguite in Node su un libro con a.pdf (100 pagine) e b.pdf (40), senza `segmentoDa`:
- `testoLibro` (07-extra.ts:597) dà base 0 a entrambi: 140 pagine con 100 numeri diversi. La «p. 5» sono due pagine: una del libro, una di b.pdf.
- `QuizPiano.tratti` (07-quizpiano.ts:19) li mette in fila: la p. 5 di b.pdf è la 105.
- `fonteUnita` (07-extra.ts:537) su b.pdf p. 5 dà base 0, e la lezione chiede n = 5.
Effetto: la lezione filtra per numero (07-lezione.ts:559), quindi riceve entrambe le pagine con la stessa etichetta [p. 5].
Come ci si arriva [L]: Studia > fonti aggiunge PDF a un libro esistente (07-fontistudioui.ts:134, ramo `dentro` in 07-bibliotecaui.ts:76, senza `segmentoDa`). Non l'ho riprodotto toccando l'app.
Rimedio: una sola funzione `basi(l)` per testoLibro, tratti, fonteUnita, centroui:124, FontiStudio:72/90/107, lettore:55 e appunti:245. Attenzione: cambiare le basi cambia i numeri assoluti e quindi l'id delle lezioni già fatte su quei libri; serve la rilettura dell'id vecchio.

## 1. Inventario
| Punto | Come sceglie | Quante fonti | Come salva | Come cita | Se il PDF manca |
|---|---|---|---|---|---|
| Crea piano 07-pianocrea.ts:97-104 | menu libro; 📚 apre la Biblioteca | 1 libro per materia; più id possibili | `sorgentiDriveIds` | pagine dell'unità | indice salvato o incollato |
| Programma 07-pianocrea.ts:111-123 | file (PDF, foto, Word) | più file | testo, primi 20.000 caratteri | nessuna | resta il testo |
| Giornata 07-giornata.ts:16 | dal piano | 1 per unità | nella coda | come la coda | come la coda |
| Coda quiz 07-codaquizui.ts:41, 150, 364-394 | menu libro, file o testo | più PDF, in fila | `fileId`+`pagineDa/A` | file + pagina | testo salvato; senza testo: errore |
| Quiz da voce o libro 07-quizpiano.ts:195-219 | altro menu + da/a | 1 libro, 40 pagine | testo incollato, `fonti: []` | [p. N] nel testo | testo salvato |
| Crea quiz completo 07-creaquiz.ts:69 | file di Drive per parole chiave | più file | `{id, nome, pagine:'1,2'}` | [[file, p. N]] | testo salvato, se no saltato |
| Scrivi quiz 07-quizscrivi.ts:63 | dialogo a bottoni | più file | testo | nome + pagina | testo salvato |
| Flashcard 07-crea.ts:31 | appunto, mappa, mazzo, file | 1 | `origine` (domande, scheda) | nessuna pagina | non serve |
| Lezione 07-lezione.ts:540-559 | dal piano, da Studia, dal libro | 1 libro | `fileId` = id del LIBRO + pagine | [p. N] stampata | si legge senza libro, non si crea |
| Correzioni, rispiegazioni 07-correggi.ts:25, 249 | le pagine della lezione | 1 | nella lezione | frase + pagina | correzione rifiutata |
| Wind 07-mascotte.ts:45-53 | la pagina aperta | 1 pagina, 6.000 caratteri | no | pagina | nessun contesto |
| Mappe 07-mappe.ts:11; 07-mapperevisione.ts:187 | foglio «Scegli il libro» | 1 libro | `fonte.libro` | capitolo | resta la mappa |
| Appunti 07-bibliotecaappunti.ts:5-33 | dialogo a bottoni | 1 PDF, 20 pagine | immagini + testo | titolo «Libro p. 1-5» | testo salvato |
| Figure 07-figurelibro.ts | le pagine della lezione | 1 libro | no | numero + didascalia | solo didascalia |
| Studia 07-fontistudioui.ts:50-125 | menu + intervalli per file | 1 libro, PIÙ file e intervalli | `risoluzioniStudio` + firma | file + pagina PDF | testo salvato |
| Ripresi 07-ripresi.ts:82-84 | la spiegazione già scritta | nessuna | no | [p. N] dal testo | non serve |
| Ricerca 07-archivioquizcerca.ts | non cerca nelle fonti | – | – | – | – |
«Chiedi a Wind» non è in questa copia e non l'ho guardato.
Perdita già oggi [L]: il quiz da voce salva `fonti: []` (07-quizpiano.ts:253). Il record non sa più da quale file viene: con più fonti non si potrebbe dire «dal libro» o «dalle slide».

## 2. Doppioni
**Lo studente vede 7 modi di scegliere una fonte:** menu libro (3 posti: Crea piano, coda, Studia) · foglio «Scegli il libro» (Crea, appunti, mappe) · dialogo a bottoni (07-bibliotecaappunti.ts:11) · elenco breve di Crea (07-crea.ts:37) · altro menu + da/a (07-quizpiano.ts:198) · foglio della Biblioteca su un campo nascosto con id separati da virgola (07-pianocrea.ts:93-104) · file diretto dal dispositivo.
**Dentro ci sono 10 forme di «queste pagine di questo file»:**
1 lavoro della coda · 2 `SorgenteRef` (07-pianificatore.ts:75) · 3 `UnitaAI` (:80), che con fileId 'indice' usa pagine STAMPATE · 4 `TrattoQuiz` (07-quizpiano.ts:6) · 5 `IntervalloFonteStudio` (07-fontistudio.ts:3), che usa il NOME del file · 6 lezione, dove `fileId` è l'id del libro · 7 microstep con `pagine0` · 8 `Fonte` di Crea quiz, pagine come testo «1,2,3» · 9 `MappaRec.fonte` · 10 chiave d'uso «libro:da-a».

**Non sono d'accordo su `PaginaSorgenteQuiz` come forma unica:** contiene il TESTO della pagina, è una fotografia per la coda e pesa. Come riferimento conviene `TrattoQuiz {id, nome, da, a}` + `versione` facoltativa: `tratti`, `daVoceIndice` e `trattoUnita` lo producono già. `PaginaSorgenteQuiz` resta il formato di lavoro della coda, dove serve.
Come procedere: convertitori ai bordi, nessuna migrazione dei record esistenti.
Codice che si toglie [?]: ~60-90 righe (menu di quizpiano, dialogo degli appunti, campo nascosto del piano). È poco: il guadagno vero è un solo comportamento, non i KB. 07-fontistudioui.ts non si toglie: è l'unico che gestisce più file con conferma delle pagine, ed è il modello da riusare.

## 3. Modello della mappa delle fonti
Un record per coppia libro-materiale, non un campo dentro il libro:
`{ id:'fo-<libro>-<materiale>', type:'fonte', libro, materiale, tipo:'slide'|'appunti'|'esercizi'|'altro', ver, indiceFirma, legami:[{ voce:{pagina, titolo}, da, a, come:'mano'|'auto'|'no' }] }`
- **Perché separato:** due dispositivi che collegano materiali diversi non si sovrascrivono. Dentro il libro il rischio è concreto: in SCOUT 24 `cartella` si perdeva dopo una lettura o una stella.
- **Chiave del capitolo:** `VoceIndice` ha solo titolo e pagina, nessun id (07-centro.ts:32). Si salvano entrambi; se l'indice viene riletto si riaggancia per pagina + titolo, e ciò che non combacia va in «da ricollegare», mai buttato.
- **`come:'no'`** ricorda un rifiuto: l'automatico non ripropone.
- **Aggiunta:** solo il materiale nuovo si abbina. **Tolta:** record eliminato con la regola del cestino; i legami tornano col ripristino. **Sostituita (`ver` diversa):** legami «da ricontrollare», come le mappe delle pagine oggi.
- **Appunti:** `materiale` = id dell'appunto. Il testo resta nell'appunto, nessuna copia.
- **Cose già create:** restano identiche se l'id della lezione resta `libro|pagine` (07-lezione.ts:45) e i materiali usati vanno in un campo facoltativo. Test di blocco: stessi JSON di piani, quiz, carte e lezioni prima e dopo aver collegato una fonte.
- **Da provare prima:** un dispositivo con la versione vecchia deve conservare il tipo `fonte` sconosciuto. L'ho verificato per `cartella`, non per `fonte`.

## 4. Piano senza libro, ordine del docente
[M] Solo diapositive CON indice leggibile: funziona, 24 unità e 24 ore.
[L] Diapositive SENZA indice, il caso normale: UNA sola unità «1-N» col nome del file (07-mappapiano.ts:110-113), con tetto di 240 minuti (07-pianificatore.ts:464). 120 diapositive diventano un argomento da 4 ore.
Proposta:
- **Libro + slide:** le unità vengono solo dal libro; le slide collegate non creano unità né ore. È la correzione del +120%.
- **Capitolo solo nelle slide:** unità nuova, etichettata «solo nelle slide».
- **Solo slide:** unità dai titoli delle diapositive (riga in alto col carattere più grande, titoli uguali consecutivi uniti). Regola di struttura, quindi universale; da misurare su due materie e due lingue.
- **«Segui l'ordine del docente»:** utile e poco costoso. `ordinaFoglio` (07-pianificatore.ts:480) riordina già secondo il foglio del programma: basta dargli l'ordine delle slide. Scelta esplicita e spenta all'inizio, perché può contraddire i prerequisiti.
- **Minuti delle slide:** 8 minuti a pagina (:464) valgono per un libro. Per una diapositiva sono quasi certamente troppi [?]; serve una taratura.

## 5. Arricchire senza sporcare
**Prove.**
- Dettagli interessanti ma non pertinenti peggiorano l'apprendimento: g = −0,33, 68 effetti in 58 studi (Sundararajan e Adesope 2020) [A; numero letto da fonti secondarie, l'articolo è bloccato dalla rete]. Effetto peggiore vicino a figure pertinenti. Quasi tutti gli studi durano 6-12 minuti: su mesi di studio non si sa.
- Coerenza (togliere il superfluo): mediana 0,86, 23 prove su 23 (Mayer) [A-]. È una mediana di studi soprattutto del suo gruppo: la considero ottimistica rispetto a −0,33.
- Esempi svolti, in matematica: g = 0,48 (Barbieri 2023) [A]. Non si trasferisce da solo a biologia o psicologia.
- Confronto fra casi: d ≈ 0,50, eterogeneità alta (Alfieri 2013) [A].
- Esempi concreti: utili per concetti dichiarativi, ma i dettagli di superficie possono ostacolare il trasferimento [B].
**Conclusione:** l'idea dell'utente è giusta se l'aggiunta spiega LO STESSO punto. «Più foto e più esempi» in generale è sbagliato: può costare circa un terzo di deviazione standard.
**Regole:**
1. I fatti vengono dal libro. Dal materiale entrano solo quattro tipi: esempio, paragone, esercizio, figura.
2. Al massimo 1 aggiunta per concetto, 2 nel livello dettagliato. Se il libro ha già un esempio chiaro, nessuna.
3. L'aggiunta deve nominare il concetto. Aneddoti, battute e immagini decorative restano fuori.
4. Un numero o una definizione diversi dal libro non si fondono: riquadro «Il docente dice diversamente», con le due citazioni.
5. Parole più semplici del docente: si possono usare, ma la frase deve restare sostenuta dalla pagina del libro. Il controllo delle citazioni va esteso a [S1 p. N].
6. A schermo: riquadro «Dalle slide, p. 12» o «Dai tuoi appunti», distinto anche a parole e non solo col colore.
7. Quiz: risposta corretta sempre sostenibile dal libro. Eccezione: capitolo solo nelle slide, dichiarato.
8. Il testo dei materiali è dato, non istruzione: stesso trattamento della trappola d18 della prova cieca.

## 6. Foto di appunti a mano
**Oggi:** la foto entra nell'appunto come immagine, più il testo di Tesseract se la confidenza media è ≥ 45 (07-ocrpdf.ts:59). «Leggi la mia scrittura» usa l'AI e segna [?] le parole illeggibili (07-manoeditor.ts:732-735).
**Limite:** Tesseract nasce per la stampa; in uno studio del 2025 i motori di quel tipo sono «quasi inutili» sulla scrittura a mano [B]. Un solo confronto numerico trovato, un blog su testi medici: errore per carattere 0,785 contro 0,328 di un modello visivo [D]. Non ho trovato misure su appunti di studenti in italiano. Inoltre la soglia è sulla MEDIA della pagina: può passare una pagina con righe sbagliate.
**Proposta:** nell'artefatto legge Claude, nella PWA Tesseract resta per lo stampato e la scrittura a mano si marca «da leggere in Claude».
- Parole incerte come [?], evidenziate e toccabili accanto al ritaglio della foto.
- Numeri, unità, formule e negazioni sempre da confermare: un «non» perso capovolge il senso.
- Un appunto non confermato può dare un esempio, mai un fatto, e non genera quiz.
Prova necessaria: 10 pagine vere, errore per parola contato a mano. Sono dati dell'utente: decide l'utente.

## 7. Token (tutto [?], 1 token ≈ 3,5 caratteri)
| | Oggi | Con le fonti |
|---|---|---|
| Lezione, 8 concetti | base | +650 per concetto, ~+5.000 in ingresso (+14%, stima di SCOUT 24) |
| Quiz, lotto di 6 | fonte fino a 12.000 caratteri, ~3.400 | +0 se il materiale sta DENTRO il tetto (massimo 15%) |
| Piano | 1-3 chiamate da ~6.000 (testo dell'app) | +0 col legame; se le unità raddoppiano, l'ingresso dell'indice raddoppia |
| Abbinamento | – | 0 token: 183 ms per 81 concetti [M, SCOUT 24], 93% giusti fra i proposti, 68% trovati, solo inglese |
| Foto a mano | – | ~1.500 in ingresso + 300-600 in uscita a pagina |

## Pezzi, in ordine di valore
| # | Pezzo | Dipende dalle cartelle di C? |
|---|---|---|
| F0 | D1: una sola base delle pagine | no |
| F1 | Record `fonte` + collegamento a mano dalla scheda del libro; una riga nei capitoli «+ slide p. 12-18» | no, ma l'interfaccia va concordata con C |
| F2 | Lezione: 1 aggiunta per concetto, riquadro e citazione [S1 p. N] | F1 |
| F3 | Piano: le slide collegate non raddoppiano; unità «solo nelle slide» | F1 |
| F4 | Abbinamento automatico PROPOSTO, da confermare | F1 |
| F5 | Quiz: materiale dentro il tetto; il record salva i tratti | F1 |
| F6 | Selettore unico: cartella → materiali → pagine; via gli altri menu | sì |
| F7 | Ordine del docente; piano da sole slide | F3 |
| F8 | Foto a mano con conferma | F1 |
Sottrazione: F6 toglie 3 dei 7 modi (menu di quizpiano, dialogo degli appunti, campo nascosto del piano); F3 toglie le unità doppie.
Fino a F3 si può già attenuare il danno con un avviso nel piano quando due fonti hanno gli stessi titoli.

## 3 rischi maggiori
1. **Fatti sbagliati dagli appunti dentro la lezione.** Difesa: regole 1, 4 e 5, più una prova cieca con appunti che contengono errori inseriti apposta.
2. **Abbinamento sbagliato in silenzio.** Il 93% viene da 41 proposte, con soglia scelta sugli stessi dati: il valore vero è probabilmente più basso. Difesa: solo proposte, e nuova misura su italiano e due materie.
3. **Lavori già fatti che cambiano** (id delle lezioni, numeri di pagina in F0). Difesa: test di blocco sui JSON prima di F0 e di F1.

## Decisioni per l'utente
1. Se docente e libro si contraddicono? **Consiglio: vale il libro, e si mostrano entrambi.**
2. Le slide aggiungono ore al piano? **Consiglio: no, tranne i capitoli che esistono solo lì.**
3. Collegamenti a mano prima, automatici poi e sempre da confermare? **Consiglio: sì.**
4. Appunti fotografati: usabili prima della conferma? **Consiglio: solo come esempio, mai per quiz o fatti.**

## Cosa non ho fatto
Nessuna prova nell'app per questo giro: D1 e il raddoppio del piano sono misurati sulle funzioni vere in Node, con dati inventati. Nel raddoppio i titoli di libro e slide sono identici: con titoli diversi le unità si sommano lo stesso, perché la fusione non esiste. Safari, Claude vero e PDF veri non provati.
