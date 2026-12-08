# Scouting — «Pagine lette» in Studio › Schede (U-083, 08/12/2026)

## Domanda
In Studio › Schede l'etichetta «pagine lette» (totale, `src/07-studio.ts:622`; sottostep, `:657`) conta le pagine delle
schede **fatte** (`Studio.numeri` → `pagLette`, `:220`). Una scheda diventa fatta con un quiz (`src/07-cattura.ts:98,111`),
con la spunta ✓ (`src/07-studio.ts:679`) o dal foglio della scheda (`:485`): nessuna di queste è una lettura.
Criterio di «fatto»: l'etichetta descrive quello che conta; a 360 px non taglia e non allunga la casella.

## Misura prima (Chromium 360 px, owner, rete chiusa, orologio 08/12, 0 token)
- Step 1, scheda `C-1.1.1-1` (pp. 26–28), nessun libro e nessuna lettura registrata (`lettureStudio` vuoto).
- Un quiz salvato con `Cattura.salva` (80%): totale «0/97 pagine lette» → **«3/97 pagine lette»**; sottostep
  «Pagine lette: 0 di 23» → **«3 di 23»**. Nessuna pagina aperta.
- Casella dei numeri: 95 px, testo 12 px. Altezza dell'etichetta: «pagine lette» 17 px (1 riga);
  «pagine delle schede fatte» **35 px (2 righe**, casella più alta delle vicine); «pag. schede fatte» 17 px.

## Già nel progetto
- **Lettura vera esiste già:** casella «Pagina letta» nel visore delle fonti (`src/su-richiesta/07-fontistudioui.ts:180`),
  salvata in `LibroRec.lettureStudio[chiave].lette` come pagine del PDF («file#n»), con «Selezione: x/y lette, citate,
  verificate» (`:189`). Le schede usano pagine stampate («26-28»): per confrontarle serve lo scarto PDF↔stampa.
- CONSTRAINTS.md: «spunte e lettura non producono padronanza»; «lettura distinta dalla padronanza» (fonti).
- La legenda sotto i numeri usa già «pag.» (`src/07-studio.ts:634`).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Quizlet | Termini «Not studied / Still learning / Mastered» per risposte date | il nome dice l'azione misurata (rispondere) | «Mastered» promette più di quanto misura | help.quizlet.com [C] |
| Kindle / Libby | «% letto» = posizione nel libro | onesto: è posizione, non comprensione | sfogliare conta come leggere | Amazon/Libby help [C], forum [D] |
| Goodreads | pagine o % inserite a mano | esplicito | nessun legame con lo studio | forum [D] |
| Anki | «carte studiate/ripassate» | conta l'azione, non la lettura | — | conoscenza di Claude [C] |

## Cosa dice la ricerca
- Rileggere ha utilità bassa, il test di pratica alta (10 tecniche, molte età e materiali) — Dunlosky et al., PSPI 2013 [A].
- La facilità della lettura gonfia il giudizio di apprendimento (illusione di competenza) — Bjork, Dunlosky, Kornell,
  Annu Rev Psychol 2013 [A]. Un numero «pagine lette» che sale col quiz confonde due metriche; mostrare la lettura come
  progresso premierebbe la tecnica meno utile. Va mostrata, se la si mostra, separata dalla padronanza.

## Valutazione
| Opzione | Efficacia | Costo | Peso/token | Rischi |
|---|---|---|---|---|
| A «pag. schede fatte» nella casella, «Pagine delle schede fatte: x di y» nel sottostep | etichetta vera [misura] | 2 stringhe + E2E, ~1 h di orologio con suite e CI | ~+20 B gzip, 0 token | nessuno |
| B «pagine delle schede fatte» ovunque | vera | uguale | uguale | casella a 2 righe (35 px vs 17) a 360 px |
| C mostrare la lettura vera (`lettureStudio`) | metrica diversa; [A] dice di non usarla come progresso | M: mappa PDF↔stampa, per chiave | chunk fonti | doppione col visore; dati quasi sempre vuoti |

## Proposta di fusione
A. Il nome descrive l'azione misurata (come Quizlet/Anki), con l'abbreviazione «pag.» già usata nella legenda.
La lettura vera resta nel visore delle fonti, dove già c'è e dove sta accanto a «citate/verificate»; nessun secondo contatore.

## Piano e tattiche
1. E2E `test/u083_pagine.py` (360 px, owner, rete chiusa): quiz su una scheda → nessun testo «pagine lette»/«Pagine lette»
   in Studio › Schede; il conteggio delle pagine delle schede fatte sale di 3; etichetta su 1 riga (altezza uguale alle vicine).
2. Rosso sulla base, poi le 2 stringhe, verde; mutazioni (vecchia etichetta, etichetta lunga, conteggio).
3. Suite locale, 2 CI, Chromium 360 px, tabella di allineamento.

## Decisioni per l'utente
1. Etichetta: A (consigliata) o B.
2. Lettura vera: resta nel visore delle fonti (consigliato) o si apre una voce nuova in tabella di marcia (opzione C).

## Fonti
- Dunlosky et al. 2013, PSPI 14(1):4–58, https://www.psychologicalscience.org/journals/pspi/1529100612453266/ [A]
- Bjork, Dunlosky, Kornell 2013, Annu Rev Psychol 64:417–444, https://pubmed.ncbi.nlm.nih.gov/23020639/ [A]
- Quizlet Progress, https://help.quizlet.com/hc/articles/360048803491 [C]
- Kindle progress, https://www.makeuseof.com/show-reading-progress-kindle/ [D]; Libby, https://help.libbyapp.com/6045.htm [C]
