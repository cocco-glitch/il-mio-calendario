# Esito del banco 16 (D3) — domande dalle figure, 16/12/2026

Strumenti: `prepara.py` (scelta delle figure), `GENERA.md` (generatore), `lotti.py` (lotti ciechi), `GIUDICE_FIGURA.md` (giudice A),
`GIUDICE_CIECO.md` (giudici B e C), `calcola.py` (numeri), `DECISIONE.md` (regola fissata prima dei dati). Dati fuori dal repo.

## Campione
20 figure, seme 20261216, 5 per fonte. Fisica e Biologia × EN/IT:
- EN: OpenStax *Physics* (didascalie «FIGURE c.n», 455 candidate) e *Introduction to Behavioral Neuroscience* (482 candidate);
- IT: slide del corso di Fisica (Medicina, 2 PDF, 12 pagine con immagine propria) e di Biologia (divisione cellulare, 25 pagine).
Nel corpus nessun PDF italiano ha didascalie «Figura N» con un'immagine vera (i tre da 200 pagine sono testo reimpaginato, 0 immagini),
quindi le fonti IT sono slide. Le slide di Biologia hanno una filigrana di copyright sopra le figure.
Generatore: Sonnet (2 domande per figura, 40 candidate). Giudici ciechi: A = Opus con foto della pagina e testo; B = Sonnet con la
sola domanda; C = Sonnet con la domanda e il testo della pagina, senza immagine. Opzioni rimescolate, id anonimi, fonti mescolate.

## Numeri
| Gruppo | Candidate | Scritte | Precisione (A, verdetto 1) | Bloccanti | Serve la figura (A) | Leggibile (A) | Senza figura giuste (B) | Con solo testo pagina giuste (C) | Pronte (buone + lievi) | Scarto |
|---|---|---|---|---|---|---|---|---|---|---|
| TOTALE | 40 | 37 | 30/37 = 81% [66–91] | 0/37 = 0% [0–9] | 29/37 = 78% [63–89] | 37/37 = 100% [91–100] | 36/37 = 97% [86–100] | 37/37 = 100% [91–100] | 37 | 3/40 = 8% [3–20] |
| EN | 20 | 19 | 17/19 = 89% [69–97] | 0/19 = 0% [0–17] | 13/19 = 68% [46–85] | 19/19 = 100% [83–100] | 18/19 = 95% [75–99] | 19/19 = 100% [83–100] | 19 | 1/20 = 5% [1–24] |
| IT | 20 | 18 | 13/18 = 72% [49–88] | 0/18 = 0% [0–18] | 16/18 = 89% [67–97] | 18/18 = 100% [82–100] | 18/18 = 100% [82–100] | 18/18 = 100% [82–100] | 18 | 2/20 = 10% [3–30] |
| biologia-en | 10 | 10 | 9/10 = 90% [60–98] | 0/10 = 0% [-0–28] | 8/10 = 80% [49–94] | 10/10 = 100% [72–100] | 10/10 = 100% [72–100] | 10/10 = 100% [72–100] | 10 | 0/10 = 0% [-0–28] |
| biologia-it | 10 | 10 | 7/10 = 70% [40–89] | 0/10 = 0% [-0–28] | 10/10 = 100% [72–100] | 10/10 = 100% [72–100] | 10/10 = 100% [72–100] | 10/10 = 100% [72–100] | 10 | 0/10 = 0% [-0–28] |
| fisica-en | 10 | 9 | 8/9 = 89% [56–98] | 0/9 = 0% [0–30] | 5/9 = 56% [27–81] | 9/9 = 100% [70–100] | 8/9 = 89% [56–98] | 9/9 = 100% [70–100] | 9 | 1/10 = 10% [2–40] |
| fisica-it | 10 | 8 | 6/8 = 75% [41–93] | 0/8 = 0% [0–32] | 6/8 = 75% [41–93] | 8/8 = 100% [68–100] | 8/8 = 100% [68–100] | 8/8 = 100% [68–100] | 8 | 2/10 = 20% [6–51] |


- Domande davvero utili (buone, la figura serve secondo A e il giudice senza figura sbaglia): **0/40 = 0% [0–9]**.
- Bocciate da A: 7, tutte lievi (indizi nella domanda 4, cultura generale 2, distrattore assurdo 1); bloccanti 0; risposte false 0.
- Livello (A): richiamo 27, comprensione 9, applicazione 1. B ha risposto «per conoscenza» 30 volte, «per indizio» 5, «a caso» 2.
- Controlli: chiavi coerenti con i generatori 37/37. L'esatta era in prima posizione 17 volte su 37 (seme del rimescolamento). Scegliere
  sempre la prima opzione darebbe il 46%, quindi questo non spiega il 97% di B. Il giudice A sovrastima il bisogno della figura (78%)
  rispetto alla prova oggettiva di B.

## Decisione (regola di DECISIONE.md)
1. Precisione 81% [66–91] ≥ 69% con limite inferiore ≥ 50%: ✅.
2. Risolvibili senza figura 97% [86–100], soglia ≤ 35%: ❌ (di gran lunga).
3. Scarto 3/40 = 8% [3–20] ≤ 25%: ✅.
**Esito: NO al codice 16-a nella forma «domanda libera con la figura».** Le domande sono buone ma la figura non serve: chi conosce la
materia risponde senza guardarla. Il risultato concorda con MMMU-Pro 2024 e HallusionBench 2024 [B] della scheda.
Limiti: n = 37, IC ±14 punti. Generatore e giudici sono Claude, non il generatore gratuito dell'app. Le fonti IT sono slide, non un
libro. Il giudice B è uno studente «molto preparato», quindi per uno studente medio la quota risolvibile senza figura sarebbe più bassa.
