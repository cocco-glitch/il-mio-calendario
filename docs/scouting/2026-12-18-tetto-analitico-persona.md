# Scouting — Tetto dello studio analitico per persona (18/12/2026)

## Domanda
Con più materie create insieme, ogni piano rispetta il suo tetto di studio analitico (L1 lezione + L3 quiz elaborativi), ma la persona
no: con 3 materie al livello 3 l'utente arriva a ~490 min/giorno di studio analitico contro i 230 (max 270) che il pianificatore stesso
considera sostenibili. Domanda: il tetto va applicato alla persona, e come, senza svuotare il piano?
Criterio di fatto: dopo l'intervento, per ogni giorno con più piani vivi l'app dice se la somma supera la soglia e cosa fare; nessun
minuto di studio sparisce senza una scelta dell'utente.

## Già nel progetto
- Tetto per piano: `capSforzoAnaliticoMin` (L1 90, L2 150, L3 230 min) con `HARD_CAP_ANALITICO = 270`, `src/07-pianificatore.ts:507, 662-679`.
  Il commento cita «Ericsson: mai più di 4,5 h al giorno di codifica/calcolo profondo».
- Oltre il tetto: «Offloading attivo multi-modale» (`~OFF~`, micro-quiz o flashcard sugli argomenti già studiati), stessa funzione, riga 634.
- I piani di un gruppo si vedono l'uno con l'altro solo per gli orari occupati (`altriAI`, `IntervalloOcc.pid`) e per la quota (piani-equità, 27a85fa); il tetto analitico no.
- Scouting del 17/12 (`2026-12-17-piano-sempre-generabile.md`): «pratica concentrata ~4 h/giorno (Ericsson 1993 [B]) ⇒ finestra intera, ma con avviso esplicito». Decisione dell'utente: **mostra la scala e sceglie l'utente**.
- Prova del 18/12 sera (non committata): tetto condiviso rigido `capAnal × quota` → studio pianificato 7.832 → 3.099 min (−60 %), divisione 18/49/33 %. Sconsigliata.
- Dati veri (18/12): bisogno 16.315 min (272 h) contro 7.832 pianificati (130 h) fino all'11/01: il limite vero è il tempo.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Sunsama | Limite di ore della giornata scelto dall'utente; al rito del mattino avvisa «sovraccarico» e chiede di togliere o rimandare | L'utente decide; consiglia 5–6 h pianificate su 8 | Nessuna distinzione tra lavoro pesante e leggero | asianefficiency.com 2026, sunsama.com [C/D] |
| Motion (AI) | Pianifica da sé; quello che non ci sta va in «Could not fit» / «Resolve issues», e può uscire dalle ore di lavoro per una scadenza | Dice cosa non ci sta e perché | Sfora l'orario in silenzio per le scadenze | help.usemotion.com [C] |
| Shovel | Ore disponibili contro stime: dice se ce la fai prima della scadenza o devi cambiare | Pensata per studenti | Nessun tetto di fatica, solo di tempo | App Store, Purdue [C] |
| Anki | Nessun tetto di tempo; limite di carte nuove e di ripassi al giorno, previsione del carico; l'avviso del rapporto 10:1 è «una base» | Leva unica e chiara (carte nuove) | Il limite di ripassi crea arretrati | forum Anki [D] |
| Planner AI generici (Pearson, iienstitu) | Ore al giorno come input; «avviso burnout» oltre una soglia non dichiarata | — | Soglie non documentate | siti dei prodotti [D] |

Nessuna app trovata usa un tetto di **fatica** per persona su più materie: tutte limitano il **tempo** e lasciano scegliere.

## Cosa dice la ricerca
- **Il «4 h/giorno» di Ericsson** — Ericsson, Krampe & Tesch-Römer 1993: 30 violinisti di Berlino, diari retrospettivi; i migliori facevano ~4 h di pratica deliberata al giorno, divisa in sessioni, con riposo. È un **dato osservato su musicisti esperti**, non un esperimento sul limite: [B] come studio, [C] come regola per uno studente. La frase «nessun beneficio oltre 4 h» viene da una revisione successiva, non verificata sul testo originale [?].
- **La pratica deliberata spiega poco nell'istruzione** — Macnamara, Hambrick & Oswald 2014 (meta-analisi): varianza spiegata 26 % nei giochi, 21 % musica, 18 % sport, **4 % istruzione** [A]. Il modello di Ericsson trasferito allo studio universitario è debole.
- **Replica** — Macnamara & Maitra 2019: i migliori e i buoni violinisti avevano le stesse ~11.000 h prima dei 20 anni [B]. Le ore da sole non fanno la differenza.
- **Fatica mentale** — gli effetti del «tempo sul compito» esistono ma sono piccoli e in parte motivazionali (noia, sottoattivazione), non solo fatica [B]; le meta-analisi quantificano soprattutto effetti sulla prestazione fisica (g ≈ −0,32) [A, fuori tema]. Nessuna curva dose-risposta per ore di studio cognitivo.
- **Ore di studio e voti negli studenti di medicina** — correlazione positiva (Pakistan 2024, trasversale) [B]; la soglia «oltre 8 h nessun guadagno» circola solo in blog [D].
- **Sonno** — Okano et al. 2019 (npj Science of Learning): durata, qualità e regolarità del sonno del mese e della settimana prima spiegano il 24 % della varianza dei voti; la notte prima no [B, correlazionale, 88 studenti di chimica].
- **Le tecniche migliori sono proprio quelle «analitiche»** — recupero attivo e pratica distribuita ad alta utilità (Dunlosky 2013 [A]; Adesope 2017 [A]). Un tetto che taglia L3 taglia la tecnica più efficace.

**Conflitto:** il progetto tratta 230–270 min come un limite biologico; le prove dicono che è una **media osservata** in un altro dominio. Pesa di più la meta-analisi [A] (4 % nell'istruzione) e l'assenza di una curva dose-risposta: il numero va usato come **soglia d'avviso**, non come taglio.

## Valutazione
| Opzione | Efficacia [livello] | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| A. Tetto condiviso rigido (capAnal × quota) | Non provata; toglie recupero attivo [A contro] | ~1 h (prova già scritta) | 0 token | −60 % di studio: con 272 h di bisogno e 130 pianificate, peggiora il problema vero |
| **B. Avviso per persona + scelta** | Coerente con le prove (soglia [C], decisione all'utente); come Sunsama/Motion [C] | 2–3 h (somma L1+L3 dei piani vivi per giorno in `PianiAI`, riga nella scheda del gruppo, test IT+EN) | +0,4–0,8 KB in app.js o nel chunk del piano; 0 token | Avviso ignorato; nessun danno |
| C. Tetto condiviso con trasformazione (oltre la soglia L3 → micro-quiz/flashcard `~OFF~`, minuti invariati) | Plausibile: resta recupero attivo, più leggero [A per il recupero, ? per la sostituzione] | 3–5 h + misura sui dati veri (ripro.py) | piano-crea/adatta sono pieni (5.118/5.120 B): serve spostare codice | Cambia i piani esistenti; da misurare |
| D. Lasciare | — | 0 | 0 | 490 min/giorno di L1+L3 restano senza segnale |

## Proposta di fusione
**B adesso, C come scelta dentro l'avviso (dopo misura).**
- Da Sunsama: la soglia si **mostra**, non si impone; la decide l'utente.
- Da Motion: dire **quali giorni** sforano e di quanto, non un avviso generico.
- Dalla ricerca: la soglia (230 min L3, regolabile) è etichettata come «riferimento», non come limite biologico; il testo nomina il sonno, che ha prove migliori [B] del tetto [C].
- Nostro: l'avviso compare nella scheda del gruppo di piani (Studio › Piano) e nel wizard dopo «Crea», con due azioni: «Tieni così» e, in un secondo blocco, «Alleggerisci» = C (le sessioni L3 oltre la soglia diventano micro-quiz/flashcard degli argomenti già fatti, stessi minuti).

## Piano e tattiche
1. **B1 (test rosso):** `test/tetto_persona.py`, 3 piani creati insieme (Biologia IT, Chimica IT, Physics EN) al livello 3: per ogni giorno somma L1+L3; atteso avviso con i giorni sopra 230 e il massimo; nessun avviso con 1 materia sotto soglia.
2. **B2:** `PianiAI.analiticoPersona(giorno)` (somma sui piani vivi del gruppo); testo «Studio impegnativo oltre 4 h in N giorni (max X h Y′ il gg/mm). È un riferimento, non un limite: conta di più dormire 7–9 ore.»; voce in ELENCO + NOVITA (regola mascotte).
3. **B3:** Chromium 360 px sui dati veri del ponte (pk-ai-mxt9kg3x0/1/2), CI, ok dell'utente per main e artefatto.
4. **C (solo se scelto dopo B):** misura con ripro.py dei minuti e della divisione prima/dopo; criterio: minuti totali ≥ 97 %, L3 per persona ≤ soglia.

## Decisioni per l'utente
1. Strada: **B (consigliata)**, C, A o D?
2. Soglia: **230 min (quella di oggi del livello 3, consigliata)** o un'altra (es. 270)?
3. Dopo B, misuro C sui tuoi 3 piani veri (~1 h, nessun cambio ai piani)? **Sì (consigliato)** / no.

## Fonti
- Ericsson, Krampe, Tesch-Römer 1993, Psychological Review 100(3) 363–406 (citato in https://pmc.ncbi.nlm.nih.gov/articles/PMC6731745)
- Macnamara & Maitra 2019, Royal Society Open Science: https://hhs.purdue.edu/skill-learning-and-performance-lab/wp-content/uploads/sites/43/2024/08/macnamara-maitra-2019-the-role-of-deliberate-practice-in-expert-performance-revisiting-ericsson-krampe-tesch-romer.pdf
- Miller et al. 2020 (definizioni di pratica deliberata): https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2020.01134/pdf ; Frontiers 2019: https://frontiersin.org/article/10.3389/fpsyg.2019.02396/full
- Tempo sul compito e fatica: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4460573/ ; https://link.springer.com/article/10.1007/s40279-025-02286-3
- Okano et al. 2019: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6773696/
- Studenti di medicina, ore e rendimento: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11613366/ ; https://www.lecturio.com/blog/medical/how-many-hours-should-i-study-study-with-good-time-management/ [D]
- Sunsama: https://www.asianefficiency.com/schedule-management/sunsama-review/ ; https://www.sunsama.com/blog/the-official-daily-planning-guide
- Motion: https://help.usemotion.com/product-and-feature-guides/calendar/tasks/understanding-the-resolve-issues-box
- Shovel: https://apps.apple.com/us/app/id1467742357
- Anki: https://forums.ankiweb.net/t/change-the-warning-message/50177
- Dunlosky et al. 2013; Adesope et al. 2017 (già nella scheda del 17/12)

## Misura di C («Alleggerisci») sui 3 piani veri (18/12 notte, nessun piano modificato)
Dati: record del ponte (pk-ai-mxt9kg3x0/1/2, Biologia, Chimica, Fisica, livello 3, gradino G6, esame 11/01), caricati in Chromium con la build `5f11101`; simulazione in memoria, niente salvato. Script fuori dal repo (contiene dati dell'utente).
- Soglia 230 min. Giorni con studio impegnativo da oggi: 17 (18/12–03/01); sopra soglia: 16; il più pesante 493 min il 20/12; media 461 min/giorno.
- Studio impegnativo totale 7.832 min = **tutto L1 (lezioni nuove)**; **L3 = 0 min**. Motivo: G6 toglie strumenti e ripassi e tiene le unità importanti (`taglioDi`, `07-pianificatore.ts:882`).
- Settimana finale (04/01–09/01): 320–410 min/giorno di simulazioni, quiz cumulativi, revisione errori e buffer; nessuna lezione.
- **C così com'è (trasforma le L3 oltre soglia):** trasforma 0 min; i giorni sopra soglia restano 16. Non ha niente su cui lavorare.
- **C esteso alle L1:** per stare sotto 230 bisogna togliere almeno 3.988 min (51 %); a blocchi interi 4.264 min (54 %) = 142 lezioni su 255. Criterio della scheda (minuti ≥ 97 %, L3 ≤ soglia) non raggiungibile senza perdere copertura.
- **Spalmare le lezioni anche sulla settimana finale:** 7.832 / 23 giorni = 340 min/giorno, ancora sopra 230, e si perdono le simulazioni (pratica di recupero, prova [A]).
- Conclusione: su questi dati il vincolo è il tempo totale, non la distribuzione. C non si costruisce; resta B (avviso) e la scelta resta all'utente.
