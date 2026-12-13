# FINALE — notte 10→11/12/2026 (assetto overnight, Claude Code, sessione cloud «R8 · U-030 Archivio quiz unico e Cerca su tutto»)

Ramo `claude/new-session-gh5h1z`, partito da `3135736` (U-073 A1). Niente merge su `main`, niente pubblicazione, `dist-ab` non toccata.

## Fatto

| Commit | Intervento | Cosa cambia per lo studente |
|---|---|---|
| `02804c4` | Scouting U-030 | `docs/scouting/2026-12-10-cerca-domande.md`: app, testing effect [A], proposta |
| `2a8880d` | **U-030 I1** | Cerca › Domande trova le domande di **tutti** gli archivi (quiz creati in app e da rivedere, pacchetti importati, domande aggiunte, banca pubblicata, coda di generazione) e le **apre**: tocco = la sola domanda nel quiz, risposta nascosta; tocco prolungato = Rispondi / Mostra la risposta / Apri il quiz intero (o la scheda, o la coda) |
| `72ed450` | **U-030 A1, A2, A4** | Quiz da rifare, dossier e padronanza del libro leggono le domande dalla stessa facciata. Una domanda nascosta di un pacchetto non conta più tra i «quiz da rifare» |
| `3de9c9c` | **U-030 I2** | Cerca trova anche gli errori dei quiz HTML (si aprono nella scheda di Studio › Errori) e le domande AI da approvare (si apre la loro coda) |
| `65fc743` | **U-074 passo S** | «Automatica» con un libro senza indice porta alle pagine; «＋ Crea un quiz» apre «Crea»; prompt per qualsiasi chatbot; appunti negati non cancellano il testo incollato; niente più quiz con materia «Studio» |
| `ffaae15` | Rossi della CI su `8e8ed28` | Cerca non rinormalizza le ~3.900 domande della banca a ogni tasto (memoria per testo; mutazione → rosso 3.913 chiamate); `quiz-piano.js` 5.144 → 5.111 B (tetto 5 KB); «Automatica» **senza libri** torna al modulo completo («Da un testo, un appunto o dal tuo Drive»): U-074 aveva reso irraggiungibile il quiz da appunto legato al piano (fino a 200 domande) |
| `b70af96` | `aspetto` indipendente dalla data | Il piano vero ha il primo appello il 10/12: dall'11/12 il test dei «2 esami in Oggi» era rosso. Esame di prova a +20 giorni, stesso controllo |

Architettura (D5 «(c) subito, (a) obiettivo»): `src/07-archivioquiz.ts` in app.js (`ArchivioQuiz.scheda / domanda / locali`, archivi invariati) + chunk `archivio-quiz.js` (`src/su-richiesta/07-archivioquizcerca.ts`, 2.408 B gzip, tetto 4 KB) + indice `studio/banca/testi.json` scritto da `build.mjs` (3.906 domande, 385 KB, 104 KB gzip, scaricato alla prima ricerca).

## Tabella di allineamento (regola ⭐) dopo la notte

| Strumento | file | Dati | Flusso | UI |
|---|---|---|---|---|
| Cerca › Domande | `src/su-richiesta/07-archivioquizcerca.ts` | ✅ 9 archivi | ✅ apre | ✅ origine, lungo(), tutorial |
| Quiz da rifare | `src/07-quizrifare.ts:15-17,41-43` | ✅ facciata | ✅ | ✅ |
| Dossier | `src/su-richiesta/07-strumentiquiz.ts:84` | ✅ facciata | ✅ | ✅ |
| Padronanza del libro | `src/su-richiesta/07-mappaconcetti.ts:46` | ✅ facciata | ✅ | ✅ |
| Doppioni del cervello | `src/su-richiesta/07-cervelloquiz.ts:487` | 🟡 solo quiz creati in app (scelta: vedi sotto) | ✅ | — |
| Studio › Errori | `src/07-domande.ts:64` (`vocErrore`) | ✅ | ✅ | ✅ una scheda sola, anche per Cerca |
| Banca per scheda | `src/07-quizapp.ts:125` | ✅ | ✅ | ✅ |
| Modulo leggero | `src/07-creaquiz.ts:467` | ✅ | ✅ | ✅ 13/12: redesign U-074 fatto l'11/12 (voce 34), 4 campi e 2 azioni in vista |

## Verifiche

- Test nuovi, tutti **rossi sulla base e verdi dopo**: `u030_cerca_domande` (4 FAIL + interrotto sulla base; mutazione «id della scheda d'origine» presa), `u030_allinea` (2 FAIL), sezione I2 (FAIL sulla build di I1), `u074_ingressi` (3 FAIL + interrotto).
- Test vicini verdi: u061_cerca, cerca_studio (aggiornato alla sezione nuova), aiuti, prestazioni, preparazione, u073_scheda_quiz, nb2_mappa, v062_dossier, u077_rifare_modifica, u027_deboli_qc, studiaora, domande, aigen, k10_liste_lunghe, quiz_piano, crea_pilota, u086, u151, u032, u078, qp_argomento_biblioteca, u156, quiz_libro, appunti, rapido_bozza, u035.
- Suite Node 181/181 (guardia statica del modulo leggero sull'etichetta nuova; sandbox di QuizRifare con la facciata). Cricchetti 4/4: righe > 400 caratteri 35 → **34** (tetto abbassato in CONSTRAINTS.md).
- Pesi gzip: app.js 302.802 B (295,7 KB su 300), preparazione.js 8.131 → 8.068 B, archivio-quiz.js 2.408 B.
- Suite completa `tutti.sh` e CI: vedi «Esito finale» in fondo.
- Chromium 360 px: Cerca con 6 origini (`test/u030-cerca-360.png`) e con la banca, «acqua» = 239 domande (`test/u030-cerca-banca-360.png`, fuori da git). Servizi simulati: rete esterna chiusa, ruolo proprietario con i pacchetti locali, banca servita da dist, coda in IndexedDB con un lavoro finto, appunti di sistema negati, nessuna chiave AI.

## Decisioni prese di notte (da rivedere)

1. **Tocco su una domanda trovata = la sola domanda nel quiz, risposta nascosta** (testing effect [A], Rowland 2014, Adesope 2017); «Mostra la risposta» resta a un tocco prolungato. Reversibile: una riga in `apri`.
2. **Indice della banca da 104 KB gzip** scaricato alla prima ricerca, invece di cercare solo negli step già scaricati (risultati completi).
3. **Statistiche per domanda sì, quiz d'origine no**: la domanda si apre con un id di scheda proprio «cerca-…», quindi niente tentativi o punteggio sul quiz o sulla scheda.
4. **Coda e domande «da rivedere» in prova** (senza statistiche): non sono ancora domande buone.
5. **8 risultati + «Mostra altre» fino a 30** (prima il tetto era 30 senza pulsante); l'intestazione dice il totale («Domande · 239»): oltre 30 si raffina la ricerca.
6. **A3 non fatto**: allargare i doppioni del cervello ai pacchetti di altre materie peggiorerebbe il prompt senza togliere doppioni veri.
7. **U-074** (rivista alle 07:00 dopo il rosso di `assistente`): con un libro senza indice «Automatica» porta alle pagine del libro; **senza libri apre il modulo completo** e lo dice nel sottotitolo («Da un testo, un appunto o dal tuo Drive»). La prima versione portava ad «Aggiungi PDF», doppione della voce subito sotto, e faceva sparire il quiz da appunto legato al piano: perdere una funzione è peggio di un modulo lungo, che resta da ridisegnare. Senza materia, la generazione automatica usa il nome del libro (poi «Generale»), il modulo leggero la chiede.
9. **Test resi indipendenti dal tempo**: `memo_derivati` paga prima il primo tasto (indice della banca asincrono) e misura il secondo; `aspetto` usa un esame a +20 giorni. In entrambi il controllo è lo stesso di prima.
8. La voce tutorial generica `lungocerca` («modificarlo, duplicarlo o eliminarlo») non si aggancia più alle righe delle domande, che hanno la loro voce `lungodomanda`.

## Bloccati / da decidere al mattino

- **Collaudo a corpus, stress con seme 332** (libro farmacologia, voce 143, 2 pagine, 5.755 caratteri): «pronte 0 su 10», apertura −1. **Preesistente**: rosso uguale sulla base `3135736`. Il seme della CI è il numero del run, quindi il run successivo pesca un altro libro. Riproduzione: `IMC_SEME=332 python3 test/corpus/stress.py --scala 10`. Da analizzare nel motore quiz (regola dell'universalità e dello scarto minimo).
- **U-074 redesign del modulo leggero** (22 controlli → menu, regola ⭐ del menu): serve la direzione in 5 righe confermata da te (skill unslop).
- **D5 passo (a)**, un record per domanda con `pianoId`, `uid`, `bloomLevel`: è l'obiettivo, non fatto di notte (migrazione di dati, non reversibile in modo semplice).
- **`blocco_app` nel fumo WebKit** (CI su `ffaae15`, verde su `8e8ed28`): la «scimmia» a clic casuali (seme 3, 360 px) segna un blocco al passo 79 su 80 con il foglio «Crea Piano Intelligente» aperto. WebKit non è installato in questo container: non riproducibile qui. In Chromium è verde. Su `b70af96` è **verde** (anche nel WebKit della CI): intermittente, da tenere d'occhio prima del merge.
- **`u073_scheda_quiz` intermittente in CI** (gruppo 1/4 su `ffaae15`: attesa di `__login` scaduta dopo il clic sulla scheda «solo Drive»): verde in CI su `8e8ed28` e su `b70af96`, e 3/3 in locale. Ipotesi «finestra anti-clic di lungo()» **smentita** (riprodotta di proposito, il test passa): modifica tolta, causa da trovare.

### Stato al 12/12/2026 sera

| Voce | Stato |
|---|---|
| Seme 332 del collaudo a corpus | ✅ `5d09a42`: il filtro scartava giustamente le citazioni del riquadro degli obiettivi; il cervello finto citava sempre la prima frase del blocco (ora `varia` nello stress, come un modello vero; 10/50/200/400 verdi). Difetto vero trovato e corretto: con 0 domande valide la pillola diceva «0/N pronte — Apri» su un quiz vuoto, ora «Nessuna domanda valida» con Riprova e Chiudi (`test/zero_pronte.py`, IT ed EN, rosso → verde). `tutti.sh` 363 ok / 0 falliti; CI 49021896278 verde 7/7 |
| U-074 redesign del modulo leggero | ✅ voce 34 dell'handoff (11/12) |
| `u073_scheda_quiz` intermittente | ✅ `4fed81a` (clic dopo la finestra anti-clic di 500 ms di `lungo()`) |
| `blocco_app` nel fumo WebKit | ✅ verde nelle CI dopo `b70af96`, anche su `5d09a42` |
| D5 passo (a), un record per domanda | ✅ 13/12 sul ramo per i quiz creati in app (strada A scelta dall'utente): un record `qdom` per domanda con `pianoId`, `uid`, `bloomLevel` (`d81041e`, `8a357fe`; `docs/architettura/d5-archivio-unico.md` §8–9). Migrazione reversibile: doppia scrittura, le liste dei contenitori restano. Sbloccato il quiz per livello di U-082 (`b6b343b`, allineamenti `c3a330a`, `e025518`) |
| D5, svuotare le liste dei contenitori `qcreato` | ⏸ solo con l'ok dell'utente, in una versione successiva al rilascio (`d5-archivio-unico.md` §5): finché restano, `dati.json` porta ~1,3 KB in più per domanda |
| D5, pacchetti, modifiche e proposte AI nell'archivio unico | ⏸ fuori dalla strada A per scelta dell'utente, restano dietro la facciata `ArchivioQuiz` (§9) |
| Allineamento del seme 332: coda dei piani a 0 pronte (`src/su-richiesta/07-codaquizui.ts:268`) | ✅ 13/12: «Nessuna domanda pronta da quest’unità» con le da rivedere in «Dettagli qualità» o «prova con più pagine», non più «Completato: 0 pronte» |
| Allineamento del seme 332: domande dall'appunto a 0 (`src/07-appunti.ts:539`) | ✅ 13/12: «Nessuna domanda da questo testo: aggiungi definizioni o concetti e riprova» |
| Doppioni del cervello solo sui quiz creati in app (A3) | ⏸ resta com'è: decisione 6 (allargarli peggiora il prompt senza togliere doppioni veri) |

## Esito finale

- **Ramo** `claude/new-session-gh5h1z`, codice a `b70af96`; main invariato (v0.88.0), niente pubblicazione, `dist-ab` non toccata.
- **CI** run 48734989409 (n. 335, `b70af96`): **tutto verde**. Tipi, suite Node e cricchetti; E2E 1/4, 2/4, 3/4, 4/4; Collaudo a corpus (seme 335); Fumo WebKit verde **dopo un rilancio** del solo job: il primo giro era rosso su `carte_pilota` «la barra avanza», lo stesso rosso intermittente della voce 32 (flashcard non toccate).
- **CI precedenti**: run 48655181701 (`8e8ed28`) rossa su `memo_derivati`, `prestazioni` e `assistente` (colpa mia: corretti in `ffaae15`); run 48726179326 (`ffaae15`) rossa su `aspetto` (bomba a orologeria della data: `b70af96`), `u073_scheda_quiz` e `blocco_app` (intermittenti, verdi nel run dopo).
- **`tutti.sh` in locale** su `ffaae15`: 344 ok, 1 fallito (`aspetto`, poi corretto e verde da solo), 1 saltato.
- **Drive**: R04, R08 e R00 nuove copie (vecchie in `_archivio`); handoff voce 33.
