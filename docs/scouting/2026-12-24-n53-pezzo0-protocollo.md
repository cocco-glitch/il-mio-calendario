# N53, pezzo 0: protocollo scritto prima del risultato (24/12/2026, A)

Scopo: confermare su dispense italiane nuove la regola trovata nello studio (`2026-12-24-biblioteca-cervello-di-wind.md`, 2b), che era stata scelta sugli stessi 17 casi su cui era misurata.

**Al momento di questo commit il metodo non è mai stato eseguito su queste fonti.** È stato calcolato solo l'oro, cioè dove gli argomenti si trovano davvero.

- **Regola, ferma:** radici dell'impronta note all'altra fonte ≥ 0,30; copertura sulle sole radici note ≥ 0,35; concetti presenti ≥ 0,40; ritorno ≥ 0,60; al massimo 4 pagine.
- **Argomenti:** 83, in 10 gruppi: urologia, endocrinologia, cardiovascolare, gastroenterologia, farmacologia, medicina legale, pediatria, respiratorio (diapositive → sbobine scritte dagli studenti, Università di Verona, CC BY-NC-ND), diritto d'autore (Aliprandi → Aliprandi e Promutico, CC BY-SA), programmazione (Galgani e Fumich → appunti di Python).
- **Oro:** ogni argomento ha una parola chiave decisa prima. Pagina giusta = la contiene almeno 3 volte. Presente = almeno una pagina giusta: 69. Cenno = 1–2 volte in una pagina: 8, fuori dal conto. Assente = 0 volte: 6, più 200 coppie con un'altra fonte di medicina.
- **Collegato:** almeno una delle pagine proposte è giusta o confina con una giusta.
- **Falsi:** 249 coppie con una materia sbagliata.
- **Criterio di B:** collegati ≥ 60% con il limite basso dell'IC95% (Wilson) sopra 45%, falsi con materia sbagliata ≤ 2%. Se uno manca, non si parte.
- **Riportato a parte, senza criterio:** falsi con argomento assente, regola di prima, motore di oggi.
- **Una sola esecuzione.** Le correzioni di errori del programma si dichiarano.

Limiti noti prima: titoli, concetti e parole chiave li ho scritti io; l'oro è lessicale, quindi favorisce un po' ogni metodo a parole; diapositive e sbobine vengono dagli stessi corsi, un caso facile rispetto a due autori estranei; gli appunti di Python erano già stati usati, ma solo come libro di partenza.

Impronte SHA-256 dei file (nella cartella di lavoro: i testi dei libri non entrano nel repo):

```
ba639d9b4465ee7bc9629c9c710ac5488b77ee8ca0a9fdc506c3cfa60a8bee51  banco.mjs
11e88deb9e9eebf0ad192a3747f1f77f711523cad86e97620da3f0f0da6bd1cc  campione.mjs
d30d31a1208d1d2554de61e514816326f9bf6a16ada941ab8c19d8f6a974b9ee  prova0.mjs
ef9c1da3dec586339511465e53d516f388bd868b563c87c3c56dbcf6dbb95df2  oro0.mjs
b23fd7b1126dc7da1da42abaad26384438f0b9180956c54ffe2e436ac0c12d3a  p0-argomenti.json
6121f59c5ff39cafc155c38d7e834d5ccc50cc19398ccd68337afcde6b49110f  p0-oro.json
```
