# D1 — Tre direzioni visive (03/12/2026)

Questa cartella è **solo un'anteprima**: non aggiunge un byte ad `app.js`. `foto.py` apre l'app reale a 360 px e inietta `base.css` e i file delle direzioni. Poi `struttura.js` ridispone il DOM vero del Quiz e di Oggi nella struttura bersaglio dell'audit §4. Le immagini finiscono in `test/artifacts/d1/`, che non è versionata.

```bash
python3 design/d1/foto.py    # 24 schermate, 3 video della risposta e 3 tavole di confronto
```

## Struttura comune (vale per tutte e 3)
- **Testata in una riga.** Contiene Chiudi, la barra di progresso, «1/12» e la pillola della serie. Seguono Calcolo e Note, che restano sempre visibili, e un solo «⋯» con gli altri 11 strumenti.
- **Tutorial del «⋯».** Al primo uso un fumetto ancorato al menu ne spiega il contenuto. Applica la regola prioritaria del 03/12.
- **Domanda.** Suggerimento e Spiegazione stanno in una riga sola. «Modifica» si sposta nel «⋯».
- **Certezza.** È una riga a 3 segmenti: Tiro, Abbastanza, Certo.
- **Le 5 risposte sono tutte nella prima schermata.**
- **Dopo la risposta giusta** sale dal basso una carta-ricompensa. Mostra «+6 giorni», cioè l'intervallo FSRS guadagnato, e la serie. Dentro ci sono anche «Avanti» e «Annulla la risposta», che sostituisce il toast che copriva il pulsante.
- **Oggi.** In alto ci sono la serie e l'obiettivo del giorno. La card «Adesso» ha una sola azione piena, Inizia. «Altra durata» e «Preparazione» diventano link secondari.

## Le direzioni
- **A · Studio calmo** (`a.css`)
  - È un'evoluzione dell'app di oggi: carta fredda #EDF1F2, inchiostro ardesia #16232A, accento petrolio #0F6E78, verde #1E7F55, serie in ocra #C2700F.
  - Elemento memorabile: la barra di progresso fatta a righello, con una tacca per domanda.
  - La festa è sobria: la carta ha un filo verde in alto.
- **B · Vivace** (`b.css`)
  - Riprende un indicatore di laboratorio: viola #5B3DF5 che vira al verde lime #3DDC84 quando la risposta è giusta. La serie è magenta #FF4D8D.
  - Elemento memorabile: le risposte sono tasti fisici, con lo spessore sotto, e si abbassano al tocco.
  - La curva di animazione ha un leggero rimbalzo.
- **C · Notte di studio** (`c.css`)
  - Blu inchiostro #0E1726, non nero. Accento ciano #4FD1E8, serie color lampada #FFC857.
  - Elemento memorabile: la luce. La barra e la ricompensa si accendono, e sullo sfondo ci sono poche stelle ferme.
  - Nel tema chiaro diventa «alba» (#E9EFF8).

## Revisione rispetto ai «default generici»
- **Fondi.** Nessun fondo crema e nessun accento terracotta. Lo scuro di C è blu #0E1726, non un quasi-nero.
- **Niente kit SaaS.** I raggi cambiano con la gerarchia: 14, 16 o 18 px per le card, pillola per i chip, 22–26 px per la carta-ricompensa. Le ombre sono solo dove c'è elevazione, cioè menu e carta-ricompensa.
- **Audacia in un punto solo per direzione:** il righello, i tasti fisici, la luce.
- **Testo.** Nessuna etichetta in maiuscolo e nessuna «→».
- **Font.** Il font resta Atkinson Hyperlegible Next, l'unico locale; la CSP vieta le CDN.
- **Movimento.** Si muove solo in risposta a un'azione: apertura del menu, carta che sale, salto del «+6». Con `prefers-reduced-motion` o con le animazioni spente tutto resta fermo.
- **Accento dell'utente.** Ogni direzione definisce l'accento predefinito, ma l'accento scelto dall'utente continuerà a valere in D2, perché `applicaTema` resta com'è.
