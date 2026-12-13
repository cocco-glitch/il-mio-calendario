# Analisi dei giri del motore quiz e leve a 0 token (13/12/2026)

Fonti: 51 registri `test/artifacts/coda-*.json` (09/12 → 13/12, locali), giudizi Opus ciechi `test/corpus/giudici_p3` (292 domande)
e `giudici_g57` (163), `banco_cantiere.mjs` e `banco_dizionario.py` rigirati oggi a 0 token, cronologia degli interventi dall'handoff (voci 53–61).

## 1. Cronologia: interventi e numeri

| Giro | Intervento prima del giro | Pronte/richieste | Scarto | Token/pronta | Precisione Opus |
|---|---|---|---|---|---|
| g1–v1 (09/12) | coda U-214, router | 4–11 su 30–48 | — | 16–22 mila | — |
| v2 | `CreaQuiz.controlla`, `gemella` | 9–19/30 | — | 3,2–4,3 mila | 74% (v1+v2) |
| v3 | filtro universale, citazioni ⟨n⟩, `lingue(fonte)` | 18/18 ×6 libri | — | 1,4–3,5 mila | ~80% (stima) |
| v4 | filtro dai giudici v3, revisori | 108/108 | 34% | 1.449 | **83% [75–89]** |
| v5 | `confini`, `rimescolato`, `campiNuovi`, unità divisa | 210/216 | 27% | 1.397 | 75% [69–81] |
| v6–v6f (10/12) | 3 riparazioni a 0 token, N1–N11 | 0–36/36 (quote) | 17–50% | 2,8–8,4 mila | 64–77% |
| int1 (11/12) | coda che non si ferma | 24/24 | 20% | 1.724 | — |
| p2 (12/12) | B finestra, F senza «perché», cantiere L | 36/36 | A 40% · BCF 24% · L 39% | A 2,5–6,4 · BCF 2,1–3,4 · L 1,6–3,8 mila | A 58% · **BCF 73% [64–81]** · L 50% |
| g57 (12–13/12) | F per difetto, `_riv`, router | 70 e 146/200 (quote) | 31% e 17,5% | 3.167 e 2.435 | **69% [61–76]** |

Lettura (limite di metodo: giri non appaiati, libri e fornitori diversi, rumore fra giri fino a ×2,3 sui token, quindi solo le A/B appaiate attribuiscono un effetto a una funzione):
- La precisione è ferma nella fascia 69–75% da v5; il picco 83% (v4) era su unità piccole, 18 domande per libro.
- I token per pronta sono passati da ~1,4 mila (v4–v5) a 2,1–3,4 mila (p2–g57) senza guadagno di precisione.
- Ogni riparazione a 0 token misurata vale 2–4 punti: f6f75c2 75 → ~79% (stima), `daTogliere` 69 → 71%.

## 2. Dove vanno scarto, bocciature e token (motore BCF, 6 giri dal 12/12)

**Scarto 24,4%** (476 candidate, 360 pronte, 121 motivi):
- filtri locali 62%: doppione 23, «la corretta è la più lunga» 19, citazione che non afferma un fatto 17, distrattori estremi 8, contenuta 4, inglese 2;
- revisore AI 38%: contenuto 16, correzione 10, altra 9, italiano 7.

**Bocciature dei giudici** fra le pronte BCF (g57 + p3, 253 pronte, 74 bocciate; 80% lievi = riparabili senza riscrivere):

| Causa principale | Bocciate | Note |
|---|---|---|
| Distrattori assurdi o implausibili | 20 | — |
| Distrattori doppioni o sinonimi | 9 | — |
| Citazione non pertinente | 10 | — |
| Calcoli e numeri | 9 | anche numeri scritti all'inglese: «8.3», «1,440 cal» |
| Riferimento al testo | 5 | — |
| Parola inglese o falso amico | 2–4 | «inconsistente», «zirconio» |
| Refuso da PDF | 2 | — |

**Token per pronta** (BCF 2.500): scrittura 43%, correzioni 34%, revisore 22%. Variante L (2.350): correzioni 41%, scrittura 37%, revisore 23%.
La scrittura a 0 token non toglie più del 43%; il grosso resta in correzioni e revisione.

## 3. Il motore a 0 token che c'è già: cantiere (variante L)

- Precisione al giudice: 26% → 45% → 58–59% [46–71] dopo i filtri universali; difetti: ambiguità di classe, univoca, autonoma.
- Copertura: 68 domande su 101 pagine del banco (0,2–1,8 per pagina); **0 sui libri inglesi** senza traduzione.
- Livelli: 83% richiamo, 6% applicazione (L, p3).
- Risparmio massimo strutturale ≈ copertura × 37–47% dei token: sotto il 15% con la copertura di oggi.
- `banco_dizionario.py` (la fonte come dizionario): sui libri italiani separa poco i distrattori assurdi (50% contro 24%, LR+ 2,1); sui libri inglesi non separa (95% contro 85%), perché le domande sono in italiano e la fonte in inglese.

## 4. Leve a 0 token, ordinate per guadagno atteso (regola dell'universalità)

1. **Distrattori dalla fonte e dalla forma** (39% delle bocciate, più 27 scarti fra «lunga» ed «estremi»):
   - numeri con il modello d'errore (×10, inverso, unità sbagliata, passo saltato);
   - termini dello stesso tipo dalla stessa unità (enumerazioni, liste, intestazioni);
   - lunghezze bilanciate.
   Rischio noto: i «fratelli» che sono anch'essi veri (ambiguità di classe).
2. **Citazione riancorata**: si cerca nelle pagine la frase con la massima sovrapposizione con domanda e risposta (BM25) al posto di quella che non afferma un fatto (17 scarti, 10 bocciate).
3. **Numeri in italiano** nelle domande in italiano: virgola decimale e separatore delle migliaia (regola di lingua).
4. **Traduzione EN→IT offline** (dizionario bilingue più modello di traduzione locale): sblocca il cantiere sui libri inglesi (farmacologia: 85 domande su 19 pagine) e il controllo «la fonte come dizionario» sui distrattori.
5. **Parole illeggibili sostituite con quelle del PDF** (idea dell'utente): utile ma piccola, 2–5 bocciate su 74.
6. **Verifica locale** per saltare il revisore AI sulle domande sicure (revisore + correzioni = 56% dei token): il punteggio locale provato ha AUC 0,64, oggi non basta.

## 5. Proposta (da confermare): laboratorio Python a 0 token, non un secondo motore

- Il motore a 0 token esiste (cantiere): un secondo motore sarebbe un doppione (regola dell'allineamento) e Python non gira nella PWA. Il laboratorio in Python legge gli stessi registri e i giudizi (455 domande giudicate), prova le leve 1–4 con librerie NLP e misura ogni regola con la **validazione «lascia fuori un libro»**: regola costruita su due libri, misurata sul terzo. Quello che vince passa in TypeScript nel cantiere o in `FiltroQuiz`, con lo stesso banco.
- Fasi:
  1. scouting mirato (skill `scouting`);
  2. dataset unico;
  3. leve 1–3;
  4. traduzione offline;
  5. porting e giro dei giudici di conferma.
