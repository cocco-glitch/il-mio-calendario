# Titolo di sezione → unità del programma ufficiale (N93, 31/12/2026)

Fattibilità a 0 token per «Scegli tu gli argomenti». **Decisione: non entra in N93.** Si riprende dopo l'11/01, con l'ok dell'utente.

## File
- `titoli.json`: 240 titoli di sezione estratti a caso (seme 20261231) dagli indici OpenStax: Biology 2e 80, Chemistry 2e 60, College Physics 2e 80, Psychology 2e 20. `attese` = unità ammesse (materia + numero UD), vuoto = fuori programma, `dubbia` = «non trovato» non è un errore. 100 certe, 84 fuori, 56 dubbie.
- `nomi.json`: altri nomi IT ed EN dei 124 punti di `studio/pacchetti/piano.json` (`copertura`, stesso ordine), scritti alla cieca da un subagente che vedeva solo i punti.
- `../banco_unita.mjs`: la misura.

## Soglie fissate prima e risultato (metà «prova», 120 titoli, una sola corsa)
| | Soglia | Oggi, IT | Nuovo, IT | Nuovo, EN |
|---|---|---|---|---|
| Unità giusta fra gli abbinati | ≥ 95% | 23/80 | 32/33 (IC95 da 85%) | 31/32 (IC95 da 84%) |
| Falsi «è nel programma» | ≤ 3% | 17/42 | 1/42 | 0/42 |
| Trovati fra i certi | ≥ 70% | 17/53 | **29/53, non raggiunta** | **29/53, non raggiunta** |

Biologia 5/11 trovati, Fisica 12/21 in italiano e 11/21 in inglese.

## Da sapere prima di riprenderlo
- La metà «prova» è **consumata**: un altro giro vuole titoli nuovi. Negli stessi indici ne restano 414 mai usati.
- «Non trovato» non vuol dire «fuori programma»: non può ordinare, nascondere o far saltare un argomento.
- Limiti: titoli italiani tradotti e risposte attese scritte dalla stessa persona del banco, senza un secondo annotatore; solo titoli.
- Da provare: concetti chiave dell'unità e testo delle pagine.
- `nomi.json` (15,3 KB gzip) vale per un solo esame: per la regola dell'universalità serve l'ok dell'utente prima di portarlo nell'app.

Titoli: OpenStax, https://openstax.org. Psychology 2e è CC BY-NC-SA 4.0; per gli altri libri vale la licenza indicata sul sito. Traduzione italiana dei titoli nostra.
