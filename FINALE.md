# FINALE — notte 10→11/12/2026 (assetto overnight, Claude Code, sessione cloud «R8 · U-030 Archivio quiz unico e Cerca su tutto»)

Ramo `claude/new-session-gh5h1z`, partito da `3135736` (U-073 A1). Niente merge su `main`, niente pubblicazione, `dist-ab` non toccata.

## Fatto

| Commit | Intervento | Cosa cambia per lo studente |
|---|---|---|
| `02804c4` | Scouting U-030 | `docs/scouting/2026-12-10-cerca-domande.md`: app, testing effect [A], proposta |
| `2a8880d` | **U-030 I1** | Cerca › Domande trova le domande di **tutti** gli archivi (quiz creati in app e da rivedere, pacchetti importati, domande aggiunte, banca pubblicata, coda di generazione) e le **apre**: tocco = la sola domanda nel quiz, risposta nascosta; tocco prolungato = Rispondi / Mostra la risposta / Apri il quiz intero (o la scheda, o la coda) |
| `72ed450` | **U-030 A1, A2, A4** | Quiz da rifare, dossier e padronanza del libro leggono le domande dalla stessa facciata. Una domanda nascosta di un pacchetto non conta più tra i «quiz da rifare» |
| `3de9c9c` | **U-030 I2** | Cerca trova anche gli errori dei quiz HTML (si aprono nella scheda di Studio › Errori) e le domande AI da approvare (si apre la loro coda) |
| `65fc743` | **U-074 passo S** | «Automatica» senza libri indicizzati non apre più il modulo da 16 campi; «＋ Crea un quiz» apre «Crea»; prompt per qualsiasi chatbot; appunti negati non cancellano il testo incollato; niente più quiz con materia «Studio» |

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
| Modulo leggero (22 controlli) | `src/07-creaquiz.ts:463-580` | ✅ | 🟡 | ❌ oltre 7 impostazioni visibili (redesign da decidere) |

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
7. **U-074**: «Automatica» senza indice porta alle pagine del libro o ad «Aggiungi PDF», invece della ricerca su Drive del vecchio modulo. Il vecchio modulo resta raggiungibile solo dal «breaker» del modulo leggero (> 15 domande con chiave AI). Senza materia, la generazione automatica usa il nome del libro (poi «Generale»), il modulo leggero la chiede.
8. La voce tutorial generica `lungocerca` («modificarlo, duplicarlo o eliminarlo») non si aggancia più alle righe delle domande, che hanno la loro voce `lungodomanda`.

## Bloccati / da decidere al mattino

- **Collaudo a corpus, stress con seme 332** (libro farmacologia, voce 143, 2 pagine, 5.755 caratteri): «pronte 0 su 10», apertura −1. **Preesistente**: rosso uguale sulla base `3135736`. Il seme della CI è il numero del run, quindi il run successivo pesca un altro libro. Riproduzione: `IMC_SEME=332 python3 test/corpus/stress.py --scala 10`. Da analizzare nel motore quiz (regola dell'universalità e dello scarto minimo).
- **U-074 redesign del modulo leggero** (22 controlli → menu, regola ⭐ del menu): serve la direzione in 5 righe confermata da te (skill unslop).
- **D5 passo (a)**, un record per domanda con `pianoId`, `uid`, `bloomLevel`: è l'obiettivo, non fatto di notte (migrazione di dati, non reversibile in modo semplice).
- **Handoff (voce 33) e R08 MANUTENZIONE.md su Drive**: vedi «Esito finale».

## Esito finale

(compilato alla fine della notte)
