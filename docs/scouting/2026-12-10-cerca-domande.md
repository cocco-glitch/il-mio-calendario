# Scouting — Cerca nelle domande di tutti gli archivi (2026-12-10)

## Domanda
Lo studente ricorda una domanda («quella sul potenziale d'azione…») e vuole ritrovarla e riprovarla, ovunque sia nata: quiz creati in app, banca pubblicata (3.906 domande, step 2 e 3), pacchetti importati, domande in coda di generazione. Oggi «Cerca» trova solo i quiz creati in app e il risultato non si tocca.
Criterio di fatto: per ogni archivio, una domanda nota si trova scrivendo 2 parole del testo e si apre in ≤ 1 tocco; prima ricerca sulla banca in ≤ 300 ms dopo il primo caricamento, a 360 px senza scorrimento orizzontale.

## Già nel progetto
- `src/08-viste.ts` → `vistaCerca()`: cerca in eventi, promemoria e impostazioni, poi chiede a `Preparazione.cerca(q)` (chunk `preparazione.js`) step, appunti, libri, flashcard, concetti e domande.
- `src/su-richiesta/07-preparazione.ts:267-287`: le domande vengono solo da `Stato.tutti('qcreato')`, al massimo 30, e la `voce()` senza funzione è `disabled` (riga 268). Questo spiega i due difetti segnalati.
- Banca pubblicata: `studio/banca/banca-step-2.json` e `banca-step-3.json`, insieme 4,6 MB (con le immagini SVG). Si scaricano per step con `Banca.carica(step)` (`src/07-quizapp.ts:30-45`) e restano in cache.
- **Misura fatta qui:** un indice di solo testo (id + domanda, al massimo 300 caratteri) delle 3.906 domande pesa 315 KB, cioè **104 KB gzip**: il 2% della banca intera.
- Già decisi: la facciata `ArchivioQuiz` (domanda, tutte, cerca) sopra gli archivi invariati; il tocco prolungato con `lungo()` e `MenuLungo` (al massimo 6 voci); `MenuLungo.evento(ev)` senza occorrenza per i risultati di Cerca (DECISIONI v0.80.4); tutto a 0 token.
- Schede collegate: `2026-12-08-azioni-riga-studio.md`, `2026-12-06-registro-errori.md`, `2026-11-27-quiz-riprendibile.md`.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| **Anki (desktop) / AnkiDroid** | Finestra «Sfoglia»: barra laterale (mazzi, etichette), tabella carte o note, editor sotto. La ricerca copre tutti i campi, con sintassi per campo e regex. Selezionando una riga si apre l'**editor** con fronte e retro visibili. «Anteprima» mostra la carta come nel ripasso. In AnkiDroid il tocco apre l'editor. | Un solo posto per tutto, filtri potenti (mazzo, etichetta, stato), anteprima separata dalla modifica. | Il risultato mostra subito la risposta: Sfoglia serve a gestire le carte, non a studiare. La sintassi è da esperti. Ripassare una sola carta richiede un mazzo filtrato. | [docs.ankiweb.net/browsing](https://docs.ankiweb.net/browsing.html), [searching](https://docs.ankiweb.net/searching.html) (2025) [C]; [AnkiDroid browser](https://krmanik.github.io/ankidroiddocs/browser.html) [C] |
| **Quizlet** | La ricerca per parola chiave nei propri set restituisce **set**, non carte. La ricerca pubblica restituisce set di altri. Il tocco apre il set con termine e definizione visibili. | Semplice. Una ricerca sola per i propri set e per quelli pubblici. | Non si arriva alla singola carta. La ricerca nei propri set c'è solo sul sito, non nell'app. | [help.quizlet.com 360058606332](https://help.quizlet.com/hc/en-us/articles/360058606332-Searching-your-study-sets-by-keyword) [C] |
| **RemNote** (con AI) | Ctrl+P cerca in tutta la base, mentre Ctrl+K è l'omnibar dei comandi. Il tocco apre il **Rem nel suo documento**, nel contesto. La «Cards Table» e i «search portal» con query raccolgono le flashcard. | Separa «trova» (Ctrl+P) da «fai» (Ctrl+K). Apre nel contesto. Le query sono filtri salvabili. | I portali sono a pagamento (2 gratis). Per ripassare le carte trovate servono passi in più. | [help.remnote.com 6030721](https://help.remnote.com/en/articles/6030721-searching-your-knowledge-base), [7852647](https://help.remnote.com/en/articles/7852647-using-the-omnibar), [7231624](https://help.remnote.com/en/articles/7231624-search-portals), [11553351](https://help.remnote.com/en/articles/11553351-using-quick-navigation-routes) [C] |
| **Knowt** (con AI) | Importa set da Quizlet e li studia in «learn mode». Le fonti trovate non dicono come si cerca tra le carte. | AI integrata. | Ricerca tra le carte non documentata. | [Knowt help](https://intercom.help/knowt/en/articles/10298079-how-to-import-flashcards-from-quizlet-to-knowt) [C]; ricerca [?] |
| **Obsidian** | Quick switcher (nomi dei file) separato dalla ricerca globale (contenuto, con la riga di contesto). Plugin diffusi aggiungono **la riga corrispondente** e l'anteprima prima di aprire. | Mostra il contesto della corrispondenza e permette di vedere prima di aprire. | Il contesto c'è solo con plugin di terzi. | [Quick switcher](https://obsidian.md/help/Plugins/Quick+switcher) [C]; [Another Quick Switcher](https://community.obsidian.md/plugins/obsidian-another-quick-switcher), [Quick Preview](https://community.obsidian.md/plugins/quick-preview) [D] |
| **Notion** | Ricerca globale con filtri (solo titoli, autore, area, «in», data) e risultati con percorso e frammento. | I filtri per origine sono un pattern noto. | Non è un'app di quiz. | Conoscenza di Claude, non riverificata in questa sessione [?] |

**Cosa emerge.** Le app di flashcard nate per **gestire** le carte (Anki, Quizlet) aprono il risultato con la risposta visibile. Nessuna delle fonti trovate offre «apri la singola carta come domanda da risolvere» dalla ricerca: è uno spazio libero, non un'usanza consolidata [C/?]. I filtri per origine e il contesto della corrispondenza (percorso, riga) sono un pattern comune (Anki, RemNote, Notion, Obsidian) [C].

## Cosa dice la ricerca
- **Testing effect:** fare un test batte rileggere per la ritenzione. Effetto medio g ≈ 0,50; il dato viene da una fonte secondaria e non è stato controllato sul testo originale. L'effetto c'è anche senza feedback, e i moderatori (feedback, intervallo) cambiano solo la sua grandezza. — [Rowland, *Psychol Bull* 140(6), 2014](https://pubmed.ncbi.nlm.nih.gov/25150680/) [A]
- **Pratica di test in classe:** 118 articoli, 272 effetti, 15.472 partecipanti. I test di pratica battono la rilettura e tutte le altre condizioni di confronto, con un effetto più alto (g ≈ 0,70, da fonte secondaria). I test a scelta multipla funzionano bene. Sul ruolo del feedback le sintesi non concordano. — [Adesope, Trevisan, Sundararajan, *Rev Educ Res* 87(3), 2017](https://education.wsu.edu/documents/2018/01/rethinking-use-tests.pdf/) [A]; sintesi su [Learning Scientists, 2017](https://www.learningscientists.org/blog/2017/2/9-1) [D]
- **Anche un tentativo sbagliato aiuta:** provare a rispondere e sbagliare, se segue subito la risposta giusta, migliora l'apprendimento rispetto a leggere soltanto. — [Kornell, Hays, Bjork, *JEP:LMC*, 2009](https://pubmed.ncbi.nlm.nih.gov/19586265/) [B]; pretest su un testo: [Richland, Kornell, Kao, *JEP:Applied*, 2009](https://pubmed.ncbi.nlm.nih.gov/19751074/) [B]
- **Condizione al contorno, il tempo:** il vantaggio del tentativo fallito sparisce se tra tentativo e risposta passa un intervallo breve. Il feedback va dato subito. — [Grimaldi & Karpicke, 2012](https://learninglab.psych.purdue.edu/downloads/2012/2012_Grimaldi_Karpicke_MC.pdf) [B]
- **Sbirciare la risposta («answer peeking»):** non è stato trovato nessuno studio che misuri direttamente lo sbirciare dalla ricerca. Il quadro generale è questo: se la risposta si vede prima di provare, il recupero diventa rilettura e il beneficio del test si perde. Se si guarda dopo un tentativo vero, è feedback utile. È un'inferenza dagli studi sopra, non una prova diretta [?].
- **Metacognizione:** da soli gli studenti scelgono più spesso di rileggere che di mettersi alla prova, e sottovalutano il test. Per questo l'impostazione predefinita conta. — Karpicke, Butler, Roediger, *Memory*, 2009 [B] (conoscenza di Claude, link non riverificato qui)
- **Condizione al contorno, l'intenzione:** chi usa Cerca spesso vuole **consultare** («qual era la risposta?»), non esercitarsi. Obbligare a rispondere in quel caso frustra e spinge a eludere il passaggio. Ipotesi di design, non misurata [?].

> **Lezioncina.** Una meta-analisi [A] mette insieme molti esperimenti e stima l'effetto medio, cioè quanto spesso e quanto il test batte la rilettura. Non dice però che l'effetto valga uguale in ogni contesto. I moderatori (feedback, intervallo, tipo di materiale) sono le condizioni in cui l'effetto cresce o cala. Qui il contesto è nuovo: una ricerca, quindi un'intenzione mista. Per questo la raccomandazione usa il test come impostazione predefinita, con una via d'uscita a 1 tocco.

## Valutazione
| Opzione al tocco | Efficacia [livello] | Costo (ore/righe) | Peso/token | Rischi |
|---|---|---|---|---|
| A. Apre l'editor o la scheda con la risposta visibile (come Anki Sfoglia) | Bassa: è rilettura [A, per inferenza] | ~1 h, ~40 righe | 0 token | Spreca l'occasione di recupero, vanno create a parte le schede di sola lettura per banca e coda |
| **B. Apre la sola domanda nel motore quiz, risposta nascosta, con «Mostra risposta» a 1 tocco** | Alta se si prova a rispondere [A]+[B]; neutra se si sbircia | ~3–4 h, ~120–180 righe (facciata `ArchivioQuiz.domanda(id)` + quiz a 1 domanda + menu) | 0 token. Indice banca 104 KB gzip una volta, oppure 0 KB se si usa la cache degli step | Domande in coda non ancora verificate; i conteggi statistici di un quiz da 1 domanda |
| C. Apre il quiz intero alla domanda trovata | Media: c'è il recupero, ma con il contesto delle domande vicine [?] | ~2 h | 0 token | Perde il punto, il pacchetto importato potrebbe non avere un «quiz intero» |
| D. Mostra domanda e risposta nel risultato (anteprima) | Bassa [A, per inferenza] | ~1 h | 0 token | Toglie il recupero già nell'elenco |

**Peso della ricerca nella banca (decisivo):**
- (1) Scaricare la banca intera al primo «Cerca» costa 4,6 MB: no.
- (2) Cercare solo negli step già in cache costa 0 KB, ma i risultati diventano incompleti senza avviso.
- (3) Generare in build un indice testuale costa 104 KB gzip, scaricato su richiesta alla prima ricerca e poi in cache, con risultati completi. Si consiglia (3), con il messaggio «banca: N domande indicizzate» se l'indice manca (offline la prima volta).

## Proposta di fusione
- **Da RemNote:** apri nel contesto giusto, cioè il motore quiz, non l'editor. Separare «trova» da «fai»: Cerca trova, il tocco fa l'azione principale.
- **Da Anki:** filtri per origine e anteprima separata dalla modifica (qui: «Mostra risposta» è diverso da «Modifica»).
- **Da Obsidian:** il risultato mostra **solo il testo della domanda** (≤ 120 caratteri, parola cercata in grassetto) e una riga sotto con origine › materia/libro › quiz. Mai la risposta.
- **Scartato:** la risposta visibile nel risultato (Quizlet/Anki) e la ricerca solo per set (Quizlet).
- **Aggiunta nostra:**
  - Tocco: apre la sola domanda nel motore quiz, risposta nascosta, con «Mostra risposta» a 1 tocco. Dopo la risposta compaiono spiegazione, citazione dal libro e un errore registrato come negli altri quiz.
  - Tocco prolungato: menu `MenuLungo.domanda(rif)` con al massimo 5 voci: Rispondi · Mostra risposta · Apri il quiz intero · Apri la fonte (pagina del libro, se c'è la citazione) · Modifica (solo per i quiz creati in app).
- **Origine:** badge di testo breve (`Miei`, `Banca`, `Importato`, `In coda`) e un filtro a chip solo se i risultati sono più di 10. 4 chip stanno sotto le 5 azioni, quindi niente tendina (regola ⭐).
- **Quanti risultati:**
  - 8 domande visibili, con «Mostra altre (N)» a blocchi di 20, tetto 100.
  - Ordine: corrispondenza all'inizio della domanda o della parola, poi `Miei` > `Importato` > `Banca` > `In coda`.
  - Oggi il tetto è 30 e l'ordine non c'è (`07-preparazione.ts:12` del blocco).
- **Domande in coda:** si aprono in sola lettura con l'avviso «in coda, non ancora verificata». Non si fa il quiz e non entrano in statistiche o errori, perché possono ancora essere riparate o scartate.

## Piano e tattiche
1. **Facciata** `ArchivioQuiz.cerca(q, {limite})`. Restituisce `{rif, testo, origine, dove}` dai 4 archivi, senza toccarli. Test unitario: una domanda nota per archivio si trova con 2 parole. I test usano esempi di almeno 2 materie e 2 lingue (regola ⭐ dell'universalità: normalizzazione solo linguistica, niente elenchi di parole).
2. **Indice della banca in build** (`studio/banca/indice-banca-testo.json`, id + testo normalizzato). Test: il conteggio è uguale alle domande della banca e il peso resta ≤ 120 KB gzip (cricchetto).
3. **`vistaCerca`**: gruppo «Domande» cliccabile, badge di origine, 8 + «Mostra altre», campo con debounce di 150 ms. Test: la ricerca nella banca dopo il primo caricamento sta sotto i 300 ms (misura in Chromium).
4. **`ArchivioQuiz.domanda(rif)`** e quiz a 1 domanda nel motore esistente, risposta nascosta e «Mostra risposta». Test: un errore entra nel registro, e il progresso del quiz d'origine non cambia.
5. **`MenuLungo.domanda`** (≤ 5 voci) con la voce tutorial in `ELENCO` di `src/su-richiesta/07-aiuti.ts` («Tieni premuto una domanda trovata per…»).
6. **Allineamento ⭐:** tabella ✅/🟡/❌ con Biblioteca, registro errori e Studio, per stabilire se «Cerca domande» deve diventare l'unico selettore di domande.
7. **Chromium:** prova a 360 px dei 4 archivi, del tocco, del tocco prolungato e del caso offline senza indice.

## Decisioni per l'utente
1. **Al tocco: domanda con risposta nascosta + «Mostra risposta» a 1 tocco (consigliata)**, oppure risposta subito visibile? Perché: il test batte la rilettura [A], e chi vuole solo consultare paga 1 tocco.
2. **Banca: indice di testo da 104 KB gzip (consigliata)**, oppure ricerca solo negli step già scaricati (0 KB, risultati incompleti)?
3. **La risposta da Cerca conta nel registro errori e nelle statistiche per domanda (`statq`)? Sì per errori e `statq`, no per il progresso del quiz (consigliata).** Oppure non conta mai?
4. **Domande in coda: sola lettura con avviso (consigliata)**, oppure nascoste da Cerca finché non sono pronte?
5. **Cercare anche nelle opzioni e nelle spiegazioni?** Consigliata: sì, ma il risultato mostra solo la domanda con la nota «trovata nelle risposte», per non svelare la soluzione.
6. **Quanti risultati: 8 + «Mostra altre» (consigliata)**, oppure tutti fino a 30 come oggi?

## Fonti
- Anki Manual, Browsing / Searching, https://docs.ankiweb.net/browsing.html , https://docs.ankiweb.net/searching.html (2025) [C]
- AnkiDroid docs, Browser, https://krmanik.github.io/ankidroiddocs/browser.html [C]
- Quizlet Help, Searching your study sets by keyword, https://help.quizlet.com/hc/en-us/articles/360058606332-Searching-your-study-sets-by-keyword [C]
- RemNote Help, Searching your knowledge base / Omnibar / Search portals / Quick navigation, https://help.remnote.com/en/articles/6030721-searching-your-knowledge-base , https://help.remnote.com/en/articles/7852647-using-the-omnibar , https://help.remnote.com/en/articles/7231624-search-portals , https://help.remnote.com/en/articles/11553351-using-quick-navigation-routes [C]
- Knowt Help, import da Quizlet, https://intercom.help/knowt/en/articles/10298079-how-to-import-flashcards-from-quizlet-to-knowt [C]
- Obsidian Help, Quick switcher, https://obsidian.md/help/Plugins/Quick+switcher [C]; plugin Another Quick Switcher, Quick Preview (community.obsidian.md) [D]
- Rowland C.A. (2014), *Psychological Bulletin* 140(6):1432–1463, doi:10.1037/a0037559, https://pubmed.ncbi.nlm.nih.gov/25150680/ [A]
- Adesope O.O., Trevisan D.A., Sundararajan N. (2017), *Review of Educational Research* 87(3):659–701, https://education.wsu.edu/documents/2018/01/rethinking-use-tests.pdf/ [A]
- Kornell N., Hays M.J., Bjork R.A. (2009), *JEP: Learning, Memory, and Cognition*, https://pubmed.ncbi.nlm.nih.gov/19586265/ [B]
- Richland L.E., Kornell N., Kao L.S. (2009), *JEP: Applied*, https://pubmed.ncbi.nlm.nih.gov/19751074/ [B]
- Grimaldi P.J., Karpicke J.D. (2012), *Memory & Cognition*, https://learninglab.psych.purdue.edu/downloads/2012/2012_Grimaldi_Karpicke_MC.pdf [B]
- Karpicke J.D., Butler A.C., Roediger H.L. (2009), *Memory* 17(4) — link non riverificato in questa sessione [B/?]
- Learning Scientists (2017), sintesi di Adesope et al., https://www.learningscientists.org/blog/2017/2/9-1 [D]
