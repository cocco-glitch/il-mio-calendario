# Scouting: appunti a penna e a testo, reattività e layout (09/12/2026)

## Domanda
L'utente segnala due cose: il foglio a penna risponde poco alle dita e agli spostamenti, e il tratto non dà la sensazione di Freenotes (iPad, Android, Chromebook).

Il criterio di fatto è misurabile, in Chromium con la CPU rallentata 4× (telefono medio):
- scorrimento e zoom a 60 fps (fotogramma ≤ 16,7 ms) su una pagina fitta;
- tratto vivo senza ritardo visibile;
- su un telefono da 360 px, almeno il 65% dello schermo per scrivere.

## Già nel progetto
Il motore è `src/07-mano.ts` (775 righe, tutto dentro app.js). Ha già:
- due livelli (tela e vivo);
- `getCoalescedEvents`;
- pizzico a due dita con zoom e spostamento insieme, elastico e inerzia;
- due dita = annulla, tre = ripeti;
- ruoli automatici: alla prima penna il dito scorre;
- righello, lazo, forme, scarabocchio-gomma, calcoli dopo «=», pagine A4 con miniature, allegati PDF e foto;
- stabilizzazione EMA (predefinita 4).

L'editor è `apriAppunto` in `src/07-appunti.ts:235`. Il pilota `07-appuntipilota.ts` raggruppa la barra (D5.4).

## Misure (Chromium headless, 400 tratti a pressione su 2 pagine)
| Misura | CPU 1× | CPU 4× |
|---|---|---|
| Scorrimento: fotogramma mediano | 16,7 ms | **34,2 ms** (≈29 fps) |
| Scorrimento: 95° percentile | 18,3 ms | **79 ms** |
| Fotogrammi oltre 16,7 ms su 60 | 29 | **45** |
| Tratto vivo: JS per evento (mediana / p95) | — | 0 / 0,6–0,8 ms |
| Ritardo della punta (EMA, stab 4) | 1,5 unità foglio ≈ 0,6 px | — |

**Lettura:** il collo di bottiglia è lo **scorrimento e lo zoom**, non il tratto. A ogni fotogramma di scorrimento `ridisegna()` rifà tutti i tratti visibili, e quelli a pressione costano uno `stroke()` per ogni cambio di spessore. Lo stesso accade nel pizzico (`disegnaVirtuale`).

Layout su telefono a 360 px (`apriAppunto` con il pilota):
- il foglio parte a 344 px su 780: il 44% dello schermo se ne va in titolo, step, contatore, «Testo / A mano» e barra su 2 righe;
- a tutto schermo la barra va su **3 righe** (circa 140 px).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte |
|---|---|---|---|---|
| Freenotes | Penna scrive e dito naviga; 2 dita annulla, 3 ripeti; modelli Cornell | Gratis; rigetto del palmo lodato su iPad | Palmo incerto su Android nella versione gratuita | [D] Medium 2024; [D] beingpaperless 2024 |
| Goodnotes | Doppio tocco a 2 dita annulla, a 3 ripeti | Gesti ufficiali | Annullamenti accidentali; chiedono di poterli spegnere | [C] support Goodnotes 2024; [D] forum |
| Notability | Con la Pencil un dito scorre; gesti personalizzabili | Scorrimento a un dito mentre la penna scrive | Palmo a volte | [C] Ginger Labs |
| Samsung Notes | Interruttore «Disegno col dito»: spento, il dito naviga | Ruoli chiari e reversibili | Nome poco chiaro | [C] Samsung |

## Cosa dice la ricerca
- **Latenza.** Con l'inchiostro la latenza si nota intorno ai 50 ms. Ciò che pesa è il riferimento visivo, cioè la punta che «tira» il tratto (Annett et al., GI 2014 [B], dato da un estratto).
- **Trascinamento.** La prestazione cala al crescere della latenza (Jota et al., CHI 2013 [B]).
- **Apple Pencil.** Arriva a 9 ms nativi a 120 Hz grazie alla predizione [C/D] (MacRumors 2019).
- **Filtro 1€.** Riduce il tremolio con meno ritardo di una media mobile fissa a parità di levigatura (Casiez et al., CHI 2012 [B]).
- **Apprendimento** (scrivere a mano per ricordare): nessuna prova nuova. Il progetto la tratta già in `docs/DECISIONI.md`.

## Tecniche web e supporto
| Tecnica | Supporto | Guadagno atteso | Nel codice |
|---|---|---|---|
| `getCoalescedEvents` | Chrome 58+, Safari 18.2+ | Tutti i campioni della penna | ✅ c'è |
| `getPredictedEvents` | Chrome 77+, Safari 18.2+ | ~1 fotogramma di latenza percepita in meno [?] | ❌ |
| Tratto vivo in `requestAnimationFrame` | ovunque | Un disegno per fotogramma invece che per evento | ❌ disegna in `pointermove` |
| `desynchronized` sul livello vivo | Chrome, Safari 15+ | Salta il compositor | ❌ tolto in v0.41.3 (foglio nero su Android) |
| Cache a mattonelle dei tratti fermi | ovunque | Lo scorrimento disegna immagini, non tratti | ❌ causa misurata |
| Pizzico con `transform` CSS e nitido al rilascio | ovunque | 60 fps nel gesto | 🟡 disegno vero a ogni fotogramma |
| Levigatura a curve sui punti medi | ovunque, ~0,3 KB | Curve morbide invece di spezzate | ❌ polilinea |
| perfect-freehand (MIT, ~2 KB gzip) | ovunque | Contorno a spessore variabile «da stilografica» | ❌ |
| `touch-action: none` sul foglio, scorrimento gestito dall'app | ovunque | La penna non avvia mai uno scorrimento | 🟡 `pan-y` sulla tela: su Chrome Android una penna con partenza verticale può scorrere e annullare il tratto [?] |

## Valutazione
| Intervento | Efficacia | Costo | Peso | Rischi |
|---|---|---|---|---|
| A. Cache a mattonelle (pagina per pagina, alla scala corrente) | Scorrimento ~29 → 60 fps a CPU 4× (stima dalle misure) [misura propria] | 4–6 h con test | +1 KB | Memoria: mattonelle solo per le pagine visibili ±1, con limite a 2× dpr |
| B. Pizzico sulla bitmap in cache, nitido al rilascio | 60 fps nel gesto | 1–2 h (dopo A) | +0,3 KB | Sfocatura per un istante (Goodnotes fa così) |
| C. Tratto vivo in rAF + punti predetti (solo vivo) + curve sui punti medi | Tratto più morbido, punta più vicina alla penna | 2–3 h | +0,5 KB | Nessuno: i punti predetti non si salvano |
| D. `touch-action: none` sul foglio con scorrimento a un dito gestito dall'app (inerzia già c'è) | La penna non scorre mai; il dito scorre anche col foglio dentro la pagina | 3–4 h | +0,5 KB | Va riprovato su iPad (Scribble) e Android |
| E. Stilografica con perfect-freehand | Aspetto vicino alle app native | 2–3 h | +2 KB | Formato tratti invariato: si cambia solo il disegno |
| F. Layout telefono: testata compatta in modalità «A mano» (titolo in riga, step e contatore nella tendina ⋯), barra su una riga con tendina (⭐ regola menu), foglio ≥ 65% | Più spazio per scrivere | 3–4 h | ±0 | Allineamento con il pilota D5.4 |
| G. Editor a penna in un chunk su richiesta (`mano-editor.js`) | app.js −10/12 KB gzip (oggi 1,1 KB dal tetto), avvio più leggero | 2–3 h | −10 KB app.js | Miniature e `disegnaMano` restano in app.js |

## Proposta di fusione
- **Da Freenotes, Notability e Samsung:** ruoli penna/dito chiari, che ci sono già, più un dito che scorre anche dentro il foglio (D).
- **Dalle tecniche web:** cache a mattonelle (A) e pizzico su bitmap (B). Sono le cause misurate.
- **Per la qualità del tratto:** curve e predizione (C). Facoltativo: perfect-freehand per la stilografica (E).
- **Nostro:** spazio per scrivere su telefono (F) e spostamento in un chunk (G), che libera il peso per tutto il resto.
- **Ordine:** G → A → B → C → D → F → E.

## Decisioni per l'utente
1. Ordine e perimetro (consigliato: G, A, B, C, D, F; E dopo, se il tratto a curve non basta).
2. Formato «tutto schermo» predefinito sul telefono quando si sceglie «A mano»: sì/no.
3. perfect-freehand (+2 KB, MIT) per la stilografica: sì/no.

## Fonti
- Annett, Ng, Dietz, Bischof, Gupta, «How low should we go? Understanding the perception of latency while inking», Graphics Interface 2014.
- Jota, Ng, Dietz, Wigdor, «How fast is fast enough?», CHI 2013.
- Casiez, Roussel, Vogel, «1€ Filter», CHI 2012.
- MDN: PointerEvent.getCoalescedEvents, getPredictedEvents, Ink API; Chrome Developers, «Low-latency rendering with the desynchronized hint».
- Support Goodnotes (gesti), Ginger Labs / Notability (scorrimento a un dito), Samsung (disegno col dito).
- perfect-freehand 1.2.3 (MIT), pacchetto npm.
- Misure proprie: `/tmp/claude-0/s/189855900109/scratchpad/penna/misura.py` (09/12/2026).
