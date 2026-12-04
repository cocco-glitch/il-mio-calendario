# Scouting — «Crea piano» e «Crea quiz» semplici, pagine del libro affidabili (04/12/2026)

## Domanda
Lo studente deve creare un piano o un quiz da un libro della Biblioteca in meno di un minuto, senza scelte che non capisce, e trovare le pagine giuste ogni volta.
Criteri misurabili:
- al massimo 6 campi visibili nel piano e al massimo 3 nel quiz;
- 0 funzioni tolte (solo spostate in «Avanzate»);
- 0 capitoli con «pagine non trovate» su un PDF che ha i numeri di pagina stampati;
- titoli delle unità del piano identici a quelli della scheda Indice della Biblioteca.

## Già nel progetto
- **Piano intelligente** (`src/07-pianiai.ts:63`). In vista: Libro, Materia, Data, Ore max/giorno, Intensità. In «Avanzate»: Partenza, Obiettivo, Giorni, Dalle, Alle, Google Calendar, questionario (8–9 domande), 3 domande di calibrazione, indice incollato, Unità dall'indice, Programma, PDF/Drive, «📚 Biblioteca», AI sì/no. Il programma (A3, 607ee71) è proprio dentro «Avanzate».
- **Crea quiz** (`src/07-creaquiz.ts:503`, la strada «Automatica» quando non trova pagine): circa 15 campi tutti in vista (argomento, materia, cosa, parole chiave, modello dello step, schede, multiple, completamenti, difficoltà, minuti, quiz di riferimento, materiale del corso, domande esistenti, appunto, testo).
- **Quiz del piano** (`src/su-richiesta/07-quizpiano.ts`): già semplice, con 5 modi e 1 campo («Domande»). È il modello da estendere.
- **Configura quiz** (`src/su-richiesta/07-configuraquiz.ts`): Cosa, Materie, Step, Micro-step, Domande, Modo; le opzioni d'esame compaiono solo in modo Esame.
- **Regola dell'utente (AGENTS.md, 03/12)**: con più di 7 impostazioni visibili si passa al menu, con un tutorial.
- **Due difetti trovati in questa sessione** (riprodotti in Chromium):
  1. La mappa delle pagine nasce solo dalle etichette del PDF (`07-biblioteca.ts:100`). Su un PDF senza etichette `mappa = null` e ogni capitolo dà 0 pagine nei quiz: è l'avviso «Pagine del capitolo non trovate». `MappaPagine.daStampati` (numeri stampati ai bordi) esiste già, ma la Biblioteca non lo usa.
  2. Senza mappa, il piano rilegge il PDF con il vecchio lettore `Pianificatore.righeIndice` invece dell'indice pulito della Biblioteca. Sullo stesso indice reale dà unità come «Capitolo | 1-1», «molecolare della “vita”», «dei monosaccaridi», «Châtelier» e «A. Ossidazione | 99-211». Sono i «titoli casuali».

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Quizlet Learn (study path) | Obiettivo → poche domande → data del test → percorso | 3–4 passi, data come unico vincolo | Solo flashcard; percorso a pagamento | help.quizlet.com 360048314692 [C]; EdSurge 2017 [D] |
| StudyFetch | Carichi il materiale, genera piano, quiz e flashcard | Una sola fonte per tutto | Dichiarazioni di marketing, non verificate | taskade.com/blog/ai-study-planners [D] |
| Planner AI generici (Taskade, Originality) | Syllabus o argomenti + data d'esame + ore/settimana → piano giorno per giorno | Il **programma è un campo principale**, non avanzato | Nessun legame con le pagine del libro | taskade.com, originality.ai [D] |
| Anki (opzioni del mazzo) | Preset; le opzioni FSRS e le avanzate in sezioni chiuse | Parte con buoni predefiniti, gli esperti trovano tutto | Opzioni numerose e criptiche per i principianti | manuale Anki, conoscenza di Claude (2025) [C/?] |
| Gizmo | Da PDF e slide a punti di studio e flashcard | Zero configurazione | Nessun piano con date | taskade.com [D] |

Schema comune (4 app su 5): **fonte + data + tempo disponibile**, tutto il resto si deduce o sta in secondo piano. Nessuna fonte [A–B] misura queste app: sono indicazioni di prodotto, non prove di efficacia.

## Cosa dice la ricerca
- **Divulgazione progressiva**: nascondere le opzioni rare riduce gli errori dei principianti senza togliere potere agli esperti. I wizard (divulgazione a tappe) funzionano male quando i passi dipendono l'uno dall'altro. Nielsen, NN/g [D, opinione esperta molto citata, non RCT].
- **Predefiniti**: d = 0,68 (IC 95% 0,53–0,83) su 58 studi, n = 73.675, con forte eterogeneità e possibile sovrastima per bias di pubblicazione. Jachimowicz et al., *Behavioural Public Policy* 2019 [A]. Conseguenza: buoni predefiniti (giorni lun–sab, ore 2–3, intensità dedotta) contano più del numero di campi.
- **Sovraccarico di scelta**: l'effetto medio è vicino a zero, ma cresce con la complessità delle opzioni e l'incertezza delle preferenze. Chernev, Böckenholt e Goodman, *J. Consumer Psychology* 2015 [A, dalla conoscenza di Claude: non ritrovato nella ricerca di oggi]. Conseguenza: vanno nascoste le opzioni che lo studente **non sa valutare** (Partenza, Obiettivo 1–4, Intensità L1–L3), non quelle che conosce (data, ore, giorni).
- **Intenzioni d'attuazione** («quando e dove studio»): d ≈ 0,65 sul raggiungimento degli obiettivi. Gollwitzer e Sheeran 2006, meta-analisi [A, dalla conoscenza di Claude]. Conseguenza: i **giorni di studio** in vista, non nascosti; le fasce orarie possono restare predefinite.
- **Carico cognitivo estraneo** (Sweller): le scelte che non riguardano il compito consumano memoria di lavoro [A/B, teoria con molte prove su materiali didattici; trasferirla alle interfacce è un'estensione, quindi [?]].

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso | Rischi |
|---|---|---|---|---|
| P1 Piano: 6 campi in vista (Libro o indice, Programma, Materia, Data, Ore/giorno, Giorni); Intensità dedotta dalle ore | predefiniti [A], divulgazione [D] | ~70 righe spostate in `07-pianiai.ts` | app.js ±0,3 KB (margine 1,45 KB) | test E2E che cercano i campi in «Avanzate» da aggiornare |
| P2 Piano: wizard a 3 passi | [D], peggio con passi dipendenti | ~150 righe | +0,8 KB | rischio sul tetto di app.js |
| Q1 Crea quiz: Argomento, Fonte (un solo selettore), Quante domande; il resto in «Avanzate» | predefiniti [A], sovraccarico [A] | ~50 righe in `07-creaquiz.ts` | ±0,2 KB | molti campi da rispostare con cura |
| Q2 Configura quiz: Penalità e Strumenti in «Avanzate» anche in modo Esame | [D] | ~10 righe | chunk | basso |
| M1 Mappa: etichette → numeri stampati (finestre di pagine) → ricerca dei titoli → una pagina di riferimento chiesta a te | elimina il vicolo cieco [C, verificabile] | ~60 righe in `biblioteca.js` (3,1/4 KB) + ~25 in `quiz-piano.js` (4,3/5 KB) | entro i tetti | lettura di qualche decina di pagine in più all'estrazione (~2–5 s) |
| M2 Piano: con l'indice della Biblioteca il piano usa SEMPRE quello (mai il vecchio lettore) | stessi titoli della scheda Indice [C] | ~15 righe in `07-biblioteca.ts` | ±0 | nessuno |

## Proposta di fusione
- Da Quizlet e dai planner AI: **fonte + data + tempo** come cuore, con il **programma accanto al libro** (come nei planner, non in «Avanzate»).
- Da Anki: preset e predefiniti forti; ciò che serve a pochi (Partenza, Obiettivo, Intensità, orari, Google Calendar, profondità dell'indice, AI sì/no, questionario) va in «Avanzate», senza togliere nulla.
- Dalla ricerca: i **giorni di studio** in vista (intenzioni d'attuazione [A]).
- Nostro: un solo lettore d'indice per scheda, quiz e piano; mappa delle pagine che non lascia mai un vicolo cieco (se tutto fallisce chiede **una** pagina di riferimento).

## Piano e tattiche
1. **Blocco A, pagine affidabili (M1 + M2)**: mappa dai numeri stampati e dai titoli all'estrazione e su richiesta; piano sempre dall'indice salvato; quiz dall'indice con «pagina di riferimento» al posto del messaggio fisso. Test: E2E con PDF senza etichette (scarto +2, testatine), Node sulla mappa.
2. **Blocco B, Crea piano semplice (P1)**: test E2E che conta i campi visibili (≤ 6) e verifica che le opzioni avanzate esistano ancora.
3. **Blocco C, Crea quiz semplice (Q1, Q2)**: stesso tipo di test (≤ 3 campi in vista).
4. **Blocco D, correzioni**: «p. 5», `statistiche_quiz`, `quiz_ambiente` stabile, versione 0.72.0.
5. Chiusura: suite Node, `tutti.sh`, commit e push, HANDOFF.

## Decisioni per l'utente
1. Piano: 6 campi in vista con Intensità dedotta dalle ore (consigliata), oppure wizard a passi?
2. Mappa delle pagine: catena automatica + una pagina di riferimento chiesta solo come ultima risorsa (consigliata)?
3. Crea quiz: Argomento, Fonte e Quante domande in vista (consigliata)?
4. Versione: 0.72.0 (consigliata, nuove funzioni visibili) o 0.71.1?

## Fonti
- Nielsen Norman Group, «Progressive Disclosure»: https://www.nngroup.com/articles/progressive-disclosure/
- Jachimowicz et al. 2019, «When and why defaults influence decisions»: https://ideas.repec.org/a/cup/bpubpo/v3y2019i02p159-186_00.html
- Quizlet, «Setting up a study path»: https://help.quizlet.com/hc/en-ca/articles/360048314692-Setting-up-a-study-path
- EdSurge 2017, Quizlet Study Plan: https://edsurge.com/news/2017-03-09-quizlet-adds-new-study-plan-feature-to-help-students-study-smarter
- Taskade, «AI study planners» (marketing): https://www.taskade.com/blog/ai-study-planners
- Chernev, Böckenholt e Goodman 2015 (J. Consumer Psychology); Gollwitzer e Sheeran 2006 (Adv. Exp. Soc. Psychol.): dalla conoscenza di Claude, non riverificati oggi [?] sui link.
