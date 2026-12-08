# Scouting — azioni della riga di studio a 360 px (U-056, 08/12/2026)

## Domanda
In Studio › Piano ogni riga mette in fila spunta, testo e tre pulsanti («Studia», «Quiz», «Sposta»): a 360 px il testo resta largo **3 px** (misurato: riga 242 px = spunta 26 + testo 3 + pulsanti 60/46/63 + spazi). In Oggi «Studio di oggi» e nell'Agenda i pulsanti di `rigaStudio` vanno a capo sotto la riga: testo intero, ma molto rumore (nell'Agenda, solo la parte visibile al 16/11: 25 «Quiz», 3 «Inizia a studiare»; l'audit contava 142 «Quiz» e 96 «Timer» sull'intera Agenda). Nel Piano il tocco su una voce AI senza schede non fa niente (tocco morto).
Criterio di fatto: a 360 px testo della riga ≥ 140 px; tutte le azioni raggiungibili con un tocco visibile; una sola lista di voci per ⋯ e tocco prolungato; nessun tocco morto.

## Già nel progetto
- **Regola ⭐ menu** (03/12): una barra che taglia il testo a 360 px va in `tendina()`/`foglio()`, con tutorial.
- **Regola ⭐ tasti multifunzione** (06/12): oggetto con più azioni → `lungo(el, voci, titolo)`, ≤ 6 voci, mai unica via.
- **Modello già approvato, v0.80.3 «I miei quiz»** (`docs/DECISIONI.md:381`): ⋯ visibile accanto alla riga + tocco prolungato con **le stesse voci da una sola lista**.
- **CalPilota** (`src/su-richiesta/07-calpilota.ts:21-31`): col «Nuovo aspetto» nasconde i pulsanti della riga del Piano e li mette in un ⋯ (`tendina`). Funziona, ma solo a interruttore acceso, a valle (sul DOM già disegnato) e con voci diverse dal tocco prolungato.
- **`MenuLungo.step(k)`** (`src/08-lungo.ts:95-106`): tocco prolungato delle righe di Oggi (Apri, Avvia timer, Flashcard, Appunto, Errori). Le righe del Piano non hanno tocco prolungato.
- Il percorso principale per iniziare a studiare è «Adesso › Inizia» in Oggi (un tocco): «Studia» nella riga del Piano è una scorciatoia, non l'unica via.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Todoist | Riga pulita; tocco prolungato apre il menu; ⋯ in testata; scorrimento laterale configurabile (Completa, Pianifica, Elimina, Seleziona) | testo intero, azioni a 1 gesto | scorrimento nascosto, va configurato | [help Todoist](https://todoist.com/help/articles/how-to-change-your-swipe-actions) [C] |
| Things 3 | Riga pulita, dettagli al tocco; pianificazione dal dettaglio | testo intero | gesti non verificati | [App Store](https://apps.apple.com/app/things-3/id904237743) [?] |
| Material 3 / Fiori (Android) | voce di lista con icona finale opzionale che apre un menu a tendina (overflow) | schema standard, scopribile | un tocco in più | [SAP Fiori menu](https://www.sap.com/design-system/fiori-design-android/v25-11/components/menu/usage), [Compose menu](https://developer.android.com/develop/ui/compose/components/menu) [C] |
| Motion (AI) | pianificazione automatica, ripianifica «in 1 clic»; su telefono app compagna, impostazioni solo da web | la riprogrammazione è automatica, meno pulsanti | timer per attività chiesto dagli utenti | [App Store](https://apps.apple.com/us/app/-/id1580440623), [usemotion](https://usemotion.com/task-manager) [C/D] |
| Google Calendar (Agenda) | riga = solo titolo e orario; le azioni nel dettaglio al tocco | lista leggibile | — | conoscenza di Claude (fino al 2026) [?] |

## Cosa dice la ricerca
- **Scorrimento laterale contestuale**: poco scopribile; NN/g consiglia di limitarlo ad azioni distruttive, con conferma, e di non usarlo come unica via — [NN/g, Contextual swipe](https://www.nngroup.com/articles/contextual-swipe/) [D, opinione esperta basata su test]. Scartato anche dalla regola ⭐ (un solo meccanismo: `lungo()`).
- **Bersagli tattili**: WCAG 2.2 2.5.8 chiede ≥ 24×24 px CSS (AA), 44×44 consigliati (AAA 2.5.5) — [W3C, Understanding 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum) [C, standard 2023]. Il ⋯ a 44 px rispetta entrambi.
- **Legge di Hick-Hyman**: il tempo di scelta cresce col logaritmo del numero di alternative visibili — Hick 1952, Hyman 1953 [B, esperimenti di laboratorio con stimoli semplici; su liste reali l'effetto è più debole perché si scorre, non si sceglie fra tutte]. 3 pulsanti × ogni riga = alternative moltiplicate.
- **Attrito all'avvio dello studio**: piccoli ostacoli riducono l'azione (effetto «default»/nudge, effetto mediano ~21% — Hummel & Maedche 2019, meta-analisi [A], ma su contesti diversi dallo studio). Conta qui: «Studia» nel ⋯ costa un tocco in più. Mitigazione: il percorso principale resta «Adesso › Inizia» (1 tocco), e il tocco sulla riga apre lo step con «▶ Avvia timer di studio».

## Valutazione
| Opzione | Testo a 360 px | Tocchi per Studia | Costo | Rischi |
|---|---|---|---|---|
| A · tutto nel ⋯ + tocco prolungato, stessa lista, in Piano e in `rigaStudio` | ~156 px nel Piano; Oggi/Agenda senza file di pulsanti | 2 (⋯ › Studia) | ~1,5 h; app.js ≈ ±0 (si toglie il ⋯ di CalPilota, si aggiunge una funzione) | Studia un tocco più lontano |
| B · «Studia» visibile + ⋯ | ~88 px (≈ 10 caratteri per riga) | 1 | ~1,5 h | testo ancora troppo stretto |
| C · scorrimento laterale | 242−26 px | 1 gesto nascosto | ~3 h, gesti nuovi | scopribilità [D], regola ⭐ (un solo meccanismo) |
| D · pulsanti sotto il testo (come oggi in Oggi) | ~216 px | 1 | ~0,5 h | +44 px per voce; nell'Agenda resta il rumore (142 «Quiz») |

## Proposta di fusione
**A**, il modello già approvato per «I miei quiz»: una funzione unica `MenuLungo.voce(v, piano, giorno)` (≤ 6 voci) che serve **sia il ⋯ visibile sia il tocco prolungato**, nel Piano e in `rigaStudio` (Oggi, Agenda). Tocco normale invariato (apre lo step); sulle voci AI senza schede, oggi morto, apre lo stesso menu. Il ⋯ a valle di CalPilota si toglie (un solo meccanismo, alla fonte). Da Todoist: riga pulita + tocco prolungato; da Material: icona finale ⋯ visibile; scartato lo scorrimento laterale (NN/g, regola ⭐).

## Piano e tattiche
1. E2E rosso: a 360 px testo della riga del Piano ≥ 140 px; ⋯ presente con le voci attese; tocco prolungato = stesse voci; voce AI: il tocco apre il menu; Agenda senza «Quiz» in fila.
2. `MenuLungo.voce` in `src/08-lungo.ts`; righe del Piano (`src/07-studio.ts:680-689`) e `rigaStudio` (`src/07-studio.ts:501-509`) con `tendina('⋯', …)` + `lungo()`; via il codice ⋯ di `07-calpilota.ts:21-31`.
3. Tutorial in `ELENCO` di `src/su-richiesta/07-aiuti.ts` («Tieni premuto una riga di studio…»).
4. Mutazioni, suite completa, Chromium 360 px, 2 CI.

## Decisioni per l'utente
1. Opzione A (consigliata), B o D.
2. Le 6 voci della lista unica.
3. Tocco sulla voce AI senza schede: apre il menu (consigliato) o «Studia» con le fonti.

## Fonti
- Todoist, How to change your swipe actions: https://todoist.com/help/articles/how-to-change-your-swipe-actions
- NN/g, Contextual swipe: https://www.nngroup.com/articles/contextual-swipe/
- W3C, Understanding SC 2.5.8 Target Size (Minimum): https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum
- W3C, What's new in WCAG 2.2: https://w3.org/WAI/standards-guidelines/wcag/new-in-22/
- SAP Fiori for Android, Menu: https://www.sap.com/design-system/fiori-design-android/v25-11/components/menu/usage
- Android Developers, Menus in Compose: https://developer.android.com/develop/ui/compose/components/menu
- Motion su App Store: https://apps.apple.com/us/app/-/id1580440623 · https://usemotion.com/task-manager
- Things 3 su App Store: https://apps.apple.com/app/things-3/id904237743
- Hick, W. E. (1952), On the rate of gain of information, QJEP 4(1); Hyman, R. (1953), J Exp Psychol 45(3).
- Hummel, D., Maedche, A. (2019), How effective is nudging? A quantitative review, J Behav Exp Econ 80.
