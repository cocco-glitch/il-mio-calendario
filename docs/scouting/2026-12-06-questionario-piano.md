# Scouting — questionario del profilo di studio e piano (06/12/2026, D19)

## Domanda
Il questionario «Profilo biopsicologico» (6 domande più «🎯 3 domande sulla materia») sta dentro il modulo di creazione del piano come 6 `<select>`. Le domande sono due:
1. Quali risposte hanno una base scientifica per cambiare il piano, e come devono cambiarlo?
2. Come lo si presenta in modo gradevole, fuori dal modulo, una volta sola o a scelta prima di un piano?

Criteri di riuscita misurabili:
- ogni risposta tenuta cambia almeno una voce del piano, ed esiste un E2E con due profili che producono piani diversi;
- nessuna risposta resta senza effetto;
- a 360 px il questionario si fa in ≤ 60 s, con 1 tocco per domanda.

## Già nel progetto (codice letto)
| Domanda | Dove va | Effetto oggi sul piano reale (`compilaTimelineNeuro`) |
|---|---|---|
| Età (`fasciaEta`) | `applicaGuardRailBiologici` 07-pianificatore.ts:541 | <16 → livello massimo 2 (tetto). **Nessuna prova** (vedi sotto). |
| Cronotipo | `PICCHI`, `INIZIO_GIORNATA` :551–559 | **Nessuno**: li usa solo `allocaGiornata`, che il piano non chiama (la usano solo i test Node :873–921). |
| «BRAC» 35/55/80/100 | `bloccoMin`, `pausaMin` :546 | Solo la pausa dopo ogni blocco (`pausaBio` :364) e la lunghezza dei blocchi nel calo post-pranzo (:441). La lunghezza dei blocchi normali la decide `bloccoMax(...)` (:368) e **ignora la risposta**. |
| Sonno | :545, :608 | <6 h → livello massimo 2, con il messaggio «il consolidamento ippocampale cala» (troppo sicuro). |
| Reazione agli errori | `allocaGiornata` :575, `pesiIniziali` :607 | **Nessuno** sul piano reale. |
| Canale preferito | `modalitaOffloading` :561, `pesiIniziali` :604 | Solo l'ordine delle modalità di «Offloading attivo» (:466). Il resto passa per i pesi. |
| 🎯 3 domande materia | `applicaRisposte`, 07-pianiai.ts:154 → `v.pesi` | **Nessuno**: `v.pesi` non viene mai letto dalla generazione. Costa token AI. |
| Livello di partenza | `MOLT[v.livelloPartenza]` :359 | Moltiplica solo i minuti. È già la «conoscenza pregressa» che la ricerca chiede. |

Su 6 + 3 domande, **2 hanno un effetto parziale e 7 non ne hanno nessuno**. Il messaggio del sonno promette più di quanto la ricerca sostenga.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Rise Science | Quiz al primo avvio sul cronotipo; il risultato è una curva di energia giornaliera, non un'etichetta | Mostra l'uso della risposta | Descrizioni dal marketing | risescience.com/blog/what-is-my-chronotype (2025) [C] |
| Sleep Cycle | Quiz allodola/gufo collegato a sveglia e obiettivo di sonno | Il risultato porta a un'azione | L'autovalutazione è poco affidabile e non va presentata come dato medico | sleepcycle.com [C]; screensdesign.com [D] |
| Duolingo | Primo avvio: «7 domande rapide», barra di progresso, card in colonna | Il tempo è dichiarato prima | La barra può sembrare un test | screensdesign.com, uxdesign.cc [D] |
| Reclaim / Motion | Setup: orari e abitudini → dove cadono i blocchi | Effetto visibile sul calendario | Motion: setup di 10–15 min; nessuno chiede il cronotipo | morgen.so (2026), G2 [D] |
| Fabulous | Quiz di circa 42 passi prima del paywall | Impegno percepito | Giudicato tedioso; la personalizzazione è solo instradamento | thebehavioralscientist.com [D] |
| Fitify (AI) | Preferenze → chat con un coach AI | Le risposte hanno un uso visibile | Fonte indiretta | screensdesign.com [D] |

Limite: nessuna app è stata aperta, i dati vengono da sintesi di ricerca. Il testo esatto delle domande di Rise, Motion, Reclaim, Structured e Todoist è [?].

## Cosa dice la ricerca
- **Cronotipo e sincronia** (rendimento migliore nell'ora preferita): la rassegna sistematica di Chauhan et al. 2025, *Chronobiol Int*, doi 10.1080/07420528.2025.2490495 [A], conta 64 studi su adulti di 18–45 anni. Solo il 45% circa trova l'effetto di sincronia, e oltre l'80% non trova un effetto principale del cronotipo. L'effetto è più forte su attenzione, inibizione e memoria di lavoro. Non ci sono studi sullo studio reale di universitari [?]. → **effetto piccolo**: spostare i blocchi più duri nel picco, senza togliere ore.
- **Strumento validato per il cronotipo**: rMEQ, 5 domande (Adan & Almirall 1991) [B, ?], con validazione italiana (Natale et al. 2006) [?]. Il punteggio va da 4 a 25: ≤ 11 serotino, 12–17 intermedio, ≥ 18 mattutino. Alternativa: MCTQ, metà del sonno nei giorni liberi (Roenneberg 2003) [?], che richiede 4 orari.
- **Ciclo «BRAC» di 90 min da svegli**: nessuna prova solida. Il ciclo è documentato nel sonno (Kleitman), non nella resa di studio [?]. → togliere il nome «BRAC».
- **Pause**: Albulescu et al. 2022, *PLoS ONE*, PMC9432722 [A]. Le micro-pause di ≤ 10 min aumentano il vigore (d ≈ 0,36) e riducono la fatica (d ≈ 0,35), mentre la prestazione non cambia (d = 0,16, non significativo). La durata ottimale del blocco non è stabilita. Pomodoro e pause autoregolate danno differenze piccole: Biwer et al. 2023 [B, ?].
- **Riposo da svegli** (10 min senza stimoli dopo lo studio): Dewar et al. 2012 [B, ?] e Brokaw et al. 2016 [B, ?] lavorano su campioni piccoli e materiale breve, e la replicazione è incerta. → tenerlo come pausa consigliata, senza promettere effetti.
- **Sonno**: la restrizione parziale peggiora la codifica di informazioni nuove (Cousins et al. 2018; Lo et al. 2016) [B, ?]. Le raccomandazioni sono ≥ 7 h per gli adulti (Watson et al. 2015, AASM/SRS) e 7–9 h a 18–25 anni (NSF 2015) [C]. Nessuna prova che ridurre il carico funzioni meglio che consigliare di dormire [?]. → il tetto al livello 2 resta una **scelta prudente** [D], dichiarata come tale.
- **Età**: nessuna prova di un tetto di ore di studio per età. Cooper et al. 2006 [A, ?] riguarda i compiti a casa, non le ore. → **togliere** il tetto per i <16 anni.
- **Stili di apprendimento** (il «canale preferito»): l'ipotesi di abbinare il metodo allo stile non regge. Pashler et al. 2008 [A]; Rogowsky et al. 2015 [B, ?]; Husmann & O'Loughlin 2019, su studenti di anatomia [B, ?]. → **togliere**. Il richiamo attivo funziona per tutti (Adesope et al. 2017 [A, ?]).
- **Reazione agli errori** e scelta tra esempi svolti e problemi: esempi svolti e fading dipendono dalla **conoscenza pregressa**, non dal carattere (effetto di inversione dell'esperienza, Kalyuga et al. 2003; Renkl & Atkinson 2003) [B, ?]. Sul fallimento produttivo: Sinha & Kapur 2021, *Rev Educ Res*, doi 10.3102/00346543211019105 [A]. → **togliere** la domanda e usare il livello di partenza già chiesto.
- **Interleaving e spacing**: Brunmair & Richter 2019 [A, ?]; Cepeda et al. 2006 [A, ?]. Valgono per tutti: le «3 domande sulla materia» non servono per decidere se usarli.
- **Lunghezza del questionario**: più è lungo, più la qualità delle risposte cala (Galesic & Bosnjak 2009) [B, ?]. Con 6–8 domande il rischio è trascurabile.
- **Interfaccia**: per i moduli brevi su mobile la linea di partenza è una domanda per pagina (GOV.UK, NHS, Parlamento UK) [C]. La barra di progresso deve riflettere i passi reali (Baymard) [C]. I radio vanno in `<fieldset>`/`<legend>` (WCAG H71) [C]. Bersagli di almeno 24×24 px (2.5.8, AA), meglio 44 (2.5.5) [C].

Le citazioni con [?] non sono state lette per intero: vanno verificate prima di citarle nei testi dell'app.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso | Rischi |
|---|---|---|---|---|
| A. Lasciare com'è | Nessuna per 7 risposte su 9 | 0 | 0 | Promesse non mantenute: l'app non è affidabile |
| B. Solo grafica nuova | Uguale ad A | ~250 righe | +3–4 KB chunk | Abbellisce domande senza effetto |
| **C. Domande ridotte a quelle fondate + effetto reale sul piano + popup a schede** | Cronotipo [A, piccolo]; pause [A, vigore]; sonno [C/D]; esempi svolti dal livello di partenza [B] | ~250 righe TS/CSS + ~40 nel pianificatore + test | Chunk nuovo ≤ 5 KB; app.js **cala** (togliamo domande, calibrazione AI e selettori) | Cambiano test Node che fissano il vecchio comportamento (età <16, 6 domande, pesi): va dichiarato |

## Proposta di fusione (opzione C)
**Domande: da 6 + 3 a 7 (rMEQ) o 3 (versione breve).**
1. **Cronotipo**, rMEQ con 5 card, oppure 1 domanda («Ti consideri mattutino o serotino?», item 5 dell'rMEQ). Risultato a 3 classi validate: mattutino, intermedio, serotino. La classe «pomeridiano» va tolta perché non è validata.
2. **Sonno**: «Quante ore dormi di solito a notte?» con le risposte <6 / 6–7 / 7–9 / >9.
3. **Durata del blocco**: «Dopo quanto studio di fila ti serve una pausa?» con 30 / 45 / 60 / 90 min, dichiarata come preferenza.
- Tolte: età, reazione agli errori, canale preferito, «🎯 3 domande» (e quindi una chiamata AI in meno).

**Cosa cambia nel piano (in `compilaTimelineNeuro`):**
- **Blocco**: `maxB = min(bloccoMax, bloccoMin)`; i blocchi più lunghi si spezzano in parti. Pausa di 10 min per blocchi fino a 45 min, di 15 min oltre [A per le pause, D per la soglia].
- **Picco**: se il cursore del giorno cade nella fascia di picco del cronotipo si preferisce un compito analitico (L1 o L3), fuori dal picco uno L2 o L4. Le ore totali restano le stesse [A, effetto piccolo].
- **Sonno <6 h**: livello massimo 2 e avviso riscritto: «Sotto le 6 ore la memoria di cose nuove peggiora. L'indicazione è dormire almeno 7 ore; intanto il piano è più leggero (scelta prudente).»
- **Esempi svolti**: con livello di partenza «da zero», i primi 2 giorni L3 diventano «esempi svolti guidati»; con livello «buono» si passa subito ai problemi [B].
- **Offloading**: ordine fisso basato sulle prove, con micro-quiz (richiamo) per primi [A].

**Presentazione:**
- Foglio «Il tuo profilo di studio», una domanda per schermata, card a tutta larghezza alte ≥ 48 px con emoji, puntini di avanzamento e «2 di 7».
- Una riga «Perché te lo chiedo» per ogni domanda, «Non so» con default sicuro, «Indietro».
- Alla fine un riepilogo a chip modificabili.
- Compare da solo **al primo piano**; dopo resta nel modulo una riga «Profilo: Mattutino · 7–9 h · blocchi 45′ [Modifica]». Si modifica anche da Altro.
- Un solo archivio del profilo (`profiloSalvato`), secondo la ⭐ regola di allineamento.

## Piano e tattiche
1. Pianificatore:
   - nuovo profilo (cronotipo a 3 classi, sonno, blocco) con migrazione dei profili vecchi (`pomeridiano` → intermedio, 35/55/80/100 → 30/45/60/90);
   - `maxB` e preferenza del picco;
   - via età, canale, reazione, pesi e `allocaGiornata` (resta solo nei test → si aggiorna o si sposta la logica dei picchi).
2. Chunk `profilo.js`: questionario a schede e riepilogo; tutorial in ELENCO di 07-aiuti.ts.
3. Modulo del piano: righe di riepilogo + «Modifica»; apertura automatica al primo piano.
4. Test:
   - suite Node aggiornata con i nuovi comportamenti (i vecchi controlli su età <16, 6 domande e pesi cambiano perché cambia la specifica, non per allentarli);
   - E2E «due profili → piani diversi» (blocchi e posizione degli L1/L3);
   - E2E del popup: tastiera, 360 px, «Non so», riepilogo.
5. Verifica in Chromium a 360 px e su iPad; tabella di allineamento ⭐; DECISIONI; versione 0.81.0.

## Decisioni per l'utente
1. Cronotipo con rMEQ a 5 domande (validato, ~+25 s) **(consigliato)** oppure 1 domanda (più rapido, meno preciso).
2. Togliere età, canale, reazione agli errori e «🎯 3 domande» **(consigliato)** oppure tenerne qualcuna senza effetto sul piano.
3. Popup in automatico al primo piano, poi solo da «Modifica» **(consigliato)** oppure a ogni piano.

## Fonti
- Chauhan et al. 2025, *Chronobiology International*. https://doi.org/10.1080/07420528.2025.2490495 [A]
- Albulescu et al. 2022, *PLoS ONE*. https://pmc.ncbi.nlm.nih.gov/articles/PMC9432722/ [A]
- Sinha & Kapur 2021, *Review of Educational Research*. doi 10.3102/00346543211019105 [A]
- Pashler, McDaniel, Rohrer & Bjork 2008, *Psychological Science in the Public Interest* [A]
- Adan & Almirall 1991, *Personality and Individual Differences* (rMEQ) [?]
- Watson et al. 2015, AASM/SRS. Hirshkowitz et al. 2015, NSF [C, ?]
- GOV.UK Design System, «Question pages». https://design-system.service.gov.uk/patterns/question-pages/ [C]
- Baymard, «Progress indicator». https://baymard.com/blog/progress-indicator-ui-ux [C]
- WCAG 2.2: H71, 2.5.8, 2.5.5. https://www.w3.org/WAI/WCAG22/ [C]
