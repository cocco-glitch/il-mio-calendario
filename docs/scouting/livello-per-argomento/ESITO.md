# Esito della prova «una chiamata sola» — 23/12/2026

**Superata: S1–S8 passano per tutti e due i giudici. Con un avviso su S8, sotto.**

| | Che cosa misura | Richiesto | Oggi (due chiamate) | Una chiamata | Esito |
|---|---|---|---|---|---|
| S1 | Domande assenti, illeggibili o incomplete | al massimo 2 su 24 | 0 | 0 (IC95% 0–14%) | passa |
| S2 | Risparmio netto | almeno 10% | – | 24% (17% nel caso peggiore dell'IC) | passa |
| S3 | Comincia dalla spiegazione; separatore | 24 su 24; almeno 22 | – | 24; 24 | passa |
| S4 | Lunghezza della spiegazione, mediana | 0,85–1,15 | 1 | 0,92 | passa |
| S5 | Spiegazioni da riscrivere | al massimo 2 in più | 1 | 2 | passa |
| S6 gpt-oss | Paragrafi non sostenuti; contraddizioni | al massimo 3 punti in più; 1 in più | 2,3%; 0 | 1,5%; 0 | passa |
| S6 qwen | idem | idem | 1,6%; 0 | 0%; 0 | passa |
| S7 gpt-oss | Domande valide | al massimo 5 punti in meno | 99% | 99% | passa |
| S7 qwen | idem | idem | 99% | 100% | passa |
| S8 gpt-oss | Coppie in cui è preferita quella di oggi | meno di 17 su 24 | 3 | 4 (17 pari) | passa |
| S8 qwen | idem | idem | **15** | 4 (5 pari) | passa, a 2 dal limite |

- **Controllo dei giudici** (4 errori messi apposta): gpt-oss-120b 3 su 4, qwen3.8-27b 4 su 4. Coppie mancanti: nessuna.
- **Avviso.** qwen preferisce la versione di oggi 15 volte contro 4. La soglia fissata prima è rispettata, ma uno sbilancio così capita per caso circa 2 volte su 100 (test dei segni a due code, p = 0,019, calcolato dopo). gpt-oss non lo conferma, ma dice «pari» 17 volte su 24: distingue poco.
- **Posizione.** Le 7 volte in cui gpt-oss ha scelto, ha scelto sempre la risposta B: il suo S8 non dà informazione sulla qualità. qwen è 12 A e 7 B.
- **Domande.** Con una chiamata sono 115, contro 121–122 di oggi secondo il conteggio dei giudici.
- **Risparmio.** A parità di testo scritto è il 18,5%; il resto del 24% viene da testi più corti.
- **Limite.** 24 coppie vedono un danno grande, non uno piccolo. Il giudizio è di due modelli, non di chi studia.
- **Token.** 705.903 per le 72 risposte (preventivo 614–722 mila, tetto 750 mila). Giudici gratuiti a parte.
- Emendamenti fatti in corsa: `EMENDAMENTI.md`.
