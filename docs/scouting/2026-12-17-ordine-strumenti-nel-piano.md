# Scouting — ordine degli strumenti nel piano di studio (17/12/2026)

## Domanda
L'utente comincia a usare l'app per studiare. Vuole sapere in che ordine il piano deve mettere gli strumenti: lettura, lezione con Wind, appunti, mappe, flashcard, quiz dal libro, esercizi, prova a freddo, simulazioni e ripassi.
- **Per chi:** uno studente con un libro (IT o EN, qualsiasi materia) e una data d'esame.
- **Criterio di riuscita, misurabile con il registro d'uso già attivo (R6a):**
  - % di risposte giuste al **primo** quiz L3 di ogni unità;
  - % di giuste alla simulazione D−6;
  - confronto tra unità fatte con la sequenza completa e unità con passi saltati.
  - Soglia proposta: +10 punti percentuali, con almeno 8 unità per gruppo; sotto, il confronto non dice nulla.

**Premessa da correggere:** un «ordine ottimale» dimostrato non esiste. Nessuno studio confronta permutazioni complete di strumenti. Le prove riguardano i **principi** (recupero, spaziatura, generazione, prova a freddo, interleaving). La sequenza che ne deriva è un'inferenza da quei principi, non un risultato misurato [?]. Per questo il piano qui sotto si accompagna a una misura.

## Già nel progetto
- **Piano intelligente (`src/07-pianificatore.ts`).**
  - Ogni unità ha 4 voci (riga 133). Quote del tempo: L1 Comprensione 40%, L2 Elaborazione 25%, L3 Applicazione 20%, L4 Transfer 15%.
  - Ripassi FSRS: 15% del tempo di L1.
  - Coda (riga 443): L1 e L2 subito; L3 almeno 2 giorni dopo L1; L4 almeno 4 giorni dopo, mescolata con le unità successive.
  - Nella giornata si alternano «nuovo» (L1–L2) e «profondo» (L3–L4) (riga 529). Nella fascia migliore del cronotipo vanno L1 e L3 (riga 543).
  - Durante il calo dopo pranzo: flashcard e Cornell.
  - Settimana finale: simulazioni a D−6 e D−3, con la revisione degli errori il giorno dopo. Il giorno prima dell'obiettivo è leggero (righe 556–576).
- **Menu di una voce del piano AI (`src/08-lungo.ts:97-115`).** Le azioni sono le stesse per L1, L2, L3 e L4: Quiz, Sposta, Avvia timer, Appunto. In più «Lezione con Wind» solo in L1.
  - **Lacuna principale:** «Elaborazione» e «Transfer» sono nomi senza uno strumento collegato. Mappe, flashcard dell'unità ed esercizi non si aprono dalla voce.
- **Quiz per livello:** `QuizPiano` usa il livello della voce (`07-quizpiano.ts:114`), quindi L3 e L4 hanno già domande di livello diverso.
- **Prova a freddo (`src/07-freddo.ts`, v0.14).** Esiste, ma solo per le schede classiche (`07-studiaoraui.ts:69`, `07-sessionestudioui.ts:28`), non per le unità del piano AI.
- **Altri strumenti pronti:**
  - mappe con «Ricostruisci» e «Mappa dai concetti dei quiz»;
  - flashcard FSRS e registro errori;
  - esercizi generati (31 modelli);
  - «Prepara la giornata»: quiz e flashcard per giornate;
  - registro d'uso `Uso`, che contiene già i record `pretest`.
- **Decisioni già prese, da non rimettere in discussione:**
  - la lezione sta dentro L1, dopo la lettura (R4, 16/12);
  - i quiz vengono solo dal libro;
  - Wind consiglia e non blocca.
- **Peso libero:** `app.js` 305.968/307.200 B (1.232 B); `aiuti.js` 13 B; `lezione.js` 555 B.

## Come lo fanno le app
| App | Ordine proposto | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| **AMBOSS** (medicina) | Giorno per giorno: articoli collegati a sessioni Qbank sullo stesso argomento. Alcuni piani sono solo Qbank. | Lettura e domande sullo stesso tema | L'ordine dentro il blocco non è documentato; un piano personalizzato non si modifica | support.amboss.com «Study Plan Overview», «Custom Study Plans» [C] |
| **UWorld Dynamic Study Planner** | Alterna lezioni o video e domande; ridistribuisce dopo un buco | Ripianificazione automatica | Non usa i tempi reali [?] | PR Newswire 11/2024 [C] (scheda R4) |
| **Osmosis** | Checklist giornaliera: video → domande → flashcard | Lezione misurata (80% visto) | Si ribilancia sul completamento, non sui minuti | blog Osmosis 2019–20 [C] (scheda R4) |
| **Khan Academy** | Lezioni → esercizi → quiz di unità → test di corso, con avanzamento per padronanza | Ritmo dato dalla padronanza | Nessuna spaziatura esplicita | support.khanacademy.org [C] |
| **RemNote** (con AI) | Appunti → flashcard dentro gli appunti (anche generate dall'AI da PDF) → FSRS con «exam scheduler» che comprime i ripassi verso la data | Appunti e carte nello stesso posto | Nessuna lettura guidata né quiz di applicazione; l'exam scheduler non è verificato da terzi | remnote.com, help.remnote.com [C] |
| **NotebookLM** (AI) | Guida sulle fonti → quiz e flashcard generati dalle fonti | Quiz solo dalla fonte | Nessun piano nel tempo | Google 09/2025 [C] (scheda R4) |

**Schema comune (5 app su 6):** si spiega o si legge, poi si fanno domande sullo stesso tema, poi flashcard o ripassi. **Nessuna** app mette la prova a freddo prima della lettura né un passo di elaborazione esplicito (mappa) tra lettura e quiz. Su questi due punti l'app andrebbe oltre gli altri, con prove [A] a sostegno ma da misurare.

## Cosa dice la ricerca
- **Prova a freddo (prequestions) prima della lettura:** g = 0,54 sull'informazione chiesta prima (k = 97). Effetto più forte quando si genera una risposta (g = 0,65) che quando si legge soltanto la domanda (g = 0,22). Sull'informazione **non** chiesta l'effetto è piccolo o nullo. Gli studenti la giudicano meno utile di quanto sia. — Pan & Carpenter, *Psychon Bull Rev* 2024; St. Hilaire et al. 2024 [A]
- **Recupero (quiz) invece di rileggere:**
  - quiz in classe g = 0,50 su 222 studi e 48.000 studenti (un'altra analisi dello stesso lavoro riporta 0,33: conflitto da verificare sull'originale) — Yang et al., *Psychol Bull* 2021 [A];
  - rileggere, evidenziare e riassumere hanno utilità bassa — Dunlosky et al. 2013 [A].
- **Il recupero si trasferisce a domande nuove (applicazione, inferenza):** effetto medio, minore di quello diretto, su 192 effetti. — Pan & Rickard, *Psychol Bull* 2018 [A]
- **Spaziatura:** l'intervallo ottimo cresce con la distanza dall'esame, ma ne diventa una frazione più piccola. Va dal 20–40% del ritardo per un esame a 1 settimana al 5–10% per un esame a 1 anno. — Cepeda et al., *Psychol Sci* 2008 [B, N > 1.350]
- **Riapprendimento successivo:** recuperare con correzione fino a una risposta giusta per sessione, poi ripetere a intervalli. È la combinazione con le prove migliori sul lungo periodo. Limite: spesso manca il controllo «rilettura». — Rawson & Dunlosky 2022 [A/B]; Carpenter & Pan 2022 [A]
- **Mappe concettuali:** g = 0,58 su 142 effetti. **Costruirle** (g = 0,72) rende più che **studiarle** già fatte (g = 0,43). Vale in materie STEM e non STEM. — Schroeder et al., *Educ Psychol Rev* 2018 [A]
- **Interleaving:** g = 0,42 su 59 studi, con eterogeneità alta (I² ≈ 77%). Rende di più con categorie simili fra loro, ad esempio diagnosi che si somigliano. Gli autori **sconsigliano** di mescolare testi espositivi e parole. — Brunmair & Richter, *Psychol Bull* 2019 [A]
  - Conseguenza: si mescola nella pratica (L4, quiz cumulativi), non nella prima lettura.

**Condizioni al contorno:**
- quasi tutti questi effetti vengono da lab o da classi, con test a giorni o settimane;
- nessuno misura una sequenza completa di 7 strumenti;
- l'app per telefono aggiunge attrito: ogni passo in più costa tocchi e motivazione [D].

## Valutazione
| Opzione | Efficacia [livello] | Costo (stima sui dati del progetto) | Peso / token | Rischi |
|---|---|---|---|---|
| **0. Lasciare com'è** (L1–L4 con soli Quiz/Timer/Appunto) | Spaziatura e recupero ci sono già [A]; elaborazione affidata alla buona volontà | 0 h | 0 | L2 diventa «rileggere» (utilità bassa [A]) |
| **1. Ricetta per livello:** ogni voce apre per prima lo strumento giusto | Allinea ogni passo a un effetto [A]; la sequenza resta [?] | ~3 h: menu della voce + tutorial + test (R4 ha richiesto ~2,5 h per una voce sola) | ~300–500 B in app.js (ce ne sono 1.232) e una riga in aiuti.js (13 B liberi: va compensata) | Menu a 6 voci, il tetto della regola ⭐ |
| **2. Prova a freddo nelle unità del piano AI** | g = 0,54 sulle domande chieste [A]; poco sul resto | ~2 h: `Freddo` esiste già, va legato alla voce L1 | 0 token se i quiz dell'unità ci sono già (Prepara la giornata); altrimenti 1 generazione | Il quiz va generato **prima** della lettura, e oggi lo si genera dopo |
| **3. Sequenza obbligatoria (blocchi)** | Nessuna prova che obbligare migliori [?] | ~4 h | — | Va contro «Wind consiglia e non blocca» |
| **4. Interleaving anche in L1–L2** | Sconsigliato per i testi espositivi [A] | — | — | Peggiora la comprensione iniziale |

## Proposta di fusione
**Opzioni 1 + 2, senza blocchi.** Il piano esistente resta (quote, spaziatura, settimana finale). Cambia solo cosa apre ogni voce, in quest'ordine:

| Passo | Quando | Strumento dell'app | Perché [livello] | Da chi |
|---|---|---|---|---|
| 0. Prova a freddo | inizio di L1, 3–5 min | 3–5 domande dal libro sulle pagine dell'unità; non contano nella padronanza (`Freddo`) | g = 0,54 [A] | nostro (nessuna app lo fa) |
| 1. Lettura | L1 | lettore PDF sulle pagine della voce | la fonte resta il libro | AMBOSS, Khan |
| 2. Lezione con Wind | L1, dopo la lettura | Lezione (già fatta, R4) | spiegazione + domande a ritardo ~0 | Osmosis, Khan |
| 3. Elaborazione generativa | L2, stesso giorno | **Mappa dell'unità da costruire** («Ricostruisci» o dai concetti) e appunto Cornell; flashcard dell'unità dalle risposte sbagliate | costruire una mappa: g = 0,72 [A] | RemNote (carte dagli appunti) |
| 4. Applicazione | L3, ≥ 2 giorni dopo | Quiz dal libro, livello applicazione; errori → registro → carte | recupero ritardato [A]; trasferimento [A] | AMBOSS, UWorld |
| 5. Transfer misto | L4, ≥ 4 giorni dopo | Quiz misto con le unità vicine + esercizi generati | interleaving con temi simili [A] | nostro |
| 6. Ripassi | intervalli FSRS | flashcard + micro-quiz, fino a una risposta giusta per sessione | riapprendimento successivo [A/B] | Anki, RemNote |
| 7. Esame | D−6 e D−3, poi revisione | simulazione + revisione degli errori (già fatte) | pratica nelle condizioni del test [A] | UWorld |

**Scartato:**
- blocchi obbligatori (3): nessuna prova a favore e contrario a una decisione presa;
- interleaving in L1–L2 (4): sconsigliato [A];
- mappe date già fatte al posto di quelle da costruire: g = 0,43 contro 0,72.

**Nostro:** la prova a freddo e la mappa come passi espliciti del piano. Nessuna delle 6 app li ha. Per questo vanno misurati (criterio in testa alla scheda).

## Piano e tattiche
1. **Blocco A, ricetta nel menu della voce (~3 h).**
   - `MenuLungo.voce` mette per primo lo strumento del livello:
     - L1: «Prova a freddo» (se non fatta) e «Lezione»;
     - L2: «Mappa dell'unità» e «Flashcard dell'unità»;
     - L3: «Quiz · applicazione»;
     - L4: «Quiz misto» ed «Esercizi».
   - Al massimo 6 voci; «Sposta» e «Timer» restano.
   - La riga della voce mostra sotto il titolo il passo consigliato («Costruisci la mappa, poi le carte»).
   - Tutorial in `ELENCO` e una riga in `NOVITA`.
   - Test: il menu per livello in Chromium a 360 px; nessuna voce oltre 6.
2. **Blocco B, prova a freddo nel piano AI (~2 h).** `Freddo` legato alla chiave della voce L1. Usa le domande già generate dell'unità; senza domande, propone «Prepara la giornata».
   - Test: il record `pretest` con chiave del piano, il confronto «a freddo 40% → dopo 85%», niente effetto sulla padronanza.
3. **Blocco C, «Prepara la giornata» in ordine (~1 h).** Prepara prima le unità che domani hanno L1, così la prova a freddo ha le sue domande.
4. **Blocco D, misura (0 h di codice, 4–6 settimane d'uso).**
   - Dal registro d'uso: % al primo quiz L3 e alla simulazione, per unità con o senza prova a freddo e con o senza mappa.
   - Decisione a 8+ unità per gruppo.

**Allineamento (regola ⭐):** questi blocchi toccano piano, menu, prova a freddo, mappe, flashcard e giornata. La tabella ✅/🟡/❌ con `file:riga` va fatta prima del commit di ciascun blocco.

## Decisioni per l'utente
1. **Ricetta per livello nel menu della voce (blocco A)?** Consigliato **sì**: è il pezzo che manca, costa ~3 h e 0 token.
2. **Prova a freddo nelle unità del piano AI (blocco B)?** Consigliato **sì, facoltativa** (si può saltare, Wind la propone). È l'effetto [A] più grande fra quelli non ancora nel piano.
3. **Sequenza consigliata o obbligatoria?** Consigliato **consigliata**: coerente con «Wind consiglia e non blocca», e nessuna prova dice che obbligare migliori.
4. **Misura (blocco D):** accetti il criterio «+10 punti al primo quiz L3, con almeno 8 unità per gruppo»?

## Fonti
- Pan, S. C. & Carpenter, S. K. (2024). Prequestioning and pretesting effects: a review. *Psychonomic Bulletin & Review*. https://doi.org/10.3758/s13423-023-02353-8 · https://par.nsf.gov/servlets/purl/10511812 [A]
- St. Hilaire et al. (2024), meta-analisi sulla generazione della risposta nella prova a freddo, citata in https://sc-pan.github.io/pdf/RBPT_2026.pdf [A, letto da fonte secondaria]
- Yang, C. et al. (2021). Testing (quizzing) boosts classroom learning. *Psychological Bulletin*. https://gwern.net/docs/spacedrepetition/2021-yang.pdf [A]
- Pan, S. C. & Rickard, T. C. (2018). Transfer of test-enhanced learning. *Psychological Bulletin*. https://sc-pan.github.io/pdf/PR_2018.pdf [A]
- Dunlosky, J. et al. (2013). Improving students' learning with effective learning techniques. *PSPI*. https://www.aft.org/ae/fall2013/dunlosky · https://www.pubmed.gov/26173288/ [A]
- Cepeda, N. J. et al. (2008). Spacing effects in learning: a temporal ridgeline of optimal retention. *Psychological Science*. https://pubmed.ncbi.nlm.nih.gov/19076480/ [B]
- Rawson, K. A. & Dunlosky, J. (2022). Successive relearning. *Current Directions in Psychological Science*. https://journals.sagepub.com/doi/full/10.1177/09637214221100484 [A/B]
- Carpenter, S. K., Pan, S. C. & Butler, A. C. (2022). The science of effective learning with spacing and retrieval practice. *Nature Reviews Psychology*. https://www.nature.com/articles/s44159-022-00089-1 [A]
- Schroeder, N. L. et al. (2018). Studying and constructing concept maps: a meta-analysis. *Educational Psychology Review*. https://link.springer.com/doi/10.1007/s10648-017-9403-9 [A]
- Brunmair, M. & Richter, T. (2019). Similarity matters: a meta-analysis of interleaved learning. *Psychological Bulletin*. https://pubmed.ncbi.nlm.nih.gov/31556629/ [A]
- AMBOSS Study Plan Overview: https://support.amboss.com/hc/en-us/articles/360039112851-Study-Plan-Overview · Custom Study Plans: https://support.amboss.com/hc/en-us/articles/4416258516884 [C]
- RemNote: https://www.remnote.com/feature/spaced-repetition · https://help.remnote.com/en/articles/6022755-basics-of-spaced-repetition · https://www.remnote.com/blog/how-to-turn-notes-into-flashcards [C]
- UWorld, Osmosis, Khan Academy, NotebookLM: fonti nella scheda `2026-12-16-lezione-nel-piano.md` [C]

## Esito (17/12/2026)
L'utente ha confermato tutte e 4 le decisioni («confermo tutto»).

**Fatto:** blocchi A e B. Test `piano_ricetta` verde. Pesi: app.js 306.902/307.200 B, aiuti.js 7.154/7.168 B, mappe-editor.js 7.678/8.192 B.

**Blocco C:** non serve codice. Senza domande pronte, la prova a freddo propone «Prepara» e apre «Prepara la giornata» di oggi.

**Blocco D (misura):** parte dall'uso reale. Criterio: almeno +10 punti al primo quiz L3, con almeno 8 unità per gruppo (con o senza prova a freddo, con o senza mappa).

**Allineamento con gli strumenti vecchi:**

| Strumento | Dati | Flusso | Interfaccia | Proposta |
|---|---|---|---|---|
| «Adesso» / Studia ora (`07-studiaoraui.ts:69`) | 🟡 propone la prova a freddo solo per le schede classiche | 🟡 | ✅ | Proporla anche per le voci L1 del piano AI di oggi |
| Confronto «a freddo X% → dopo Y%» (`07-freddo.ts:20`, `07-cattura.ts:115`) | 🟡 vale solo per le schede | ❌ nel piano AI non compare | ✅ | Mostrarlo al primo quiz dell'unità |
| Registro d'uso (`07-uso.ts:105`) | ✅ legge i record `pretest`, chiave della voce compresa | ✅ | ✅ | Niente |
| Prepara la giornata (`07-giornata.ts`) | ✅ | ✅ ci si arriva dalla prova a freddo | ✅ | Niente |
| Lista mappe in Appunti | ✅ la mappa dell'unità compare come le altre | ✅ | ✅ | Niente |
| Wind (guida e novità) | ✅ «pianoazioni» e la riga del 17/12 | ✅ | ✅ | Niente |

**Allineamento 1 e 2 fatti (17/12, «si agli allineamenti»):**
1. «Adesso» propone «🧊 Prova a freddo · <unità>» per la voce L1 di oggi di un piano AI, se ha domande pronte e la prova non è fatta. Dalla sessione apre `freddoPiano`; finita la prova, la voce si spunta (`07-studiaoraui.ts`, `quizUnita` in `07-freddo.ts`).
2. Alla fine del quiz di un'unità, «✅ Salvato …» aggiunge «a freddo era X% (+Y)», con il confronto sulla chiave `…~uid~L1` (`Freddo.confronto`).

Test `piano_ricetta` C1–C2. Mutazioni: «Adesso» senza prova → 1 rosso; confronto rotto → 2 rossi.
