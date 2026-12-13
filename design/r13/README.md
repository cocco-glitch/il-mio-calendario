# R13 — Tre combinazioni attorno al petrolio (13/12/2026)

Prototipo statico per scegliere la direzione del redesign R13. **Non fa parte dell'app**: non entra in `dist/` e non aggiunge byte ad `app.js`.
Scheda di scouting: `docs/scouting/2026-12-13-redesign-radicale.md`. Direzione confermata: `docs/REDESIGN-AUDIT-UNSLOP.md`.

## Come si apre
- Apri `design/r13/index.html` nel browser (anche da file). In alto ci sono i comandi:
  - combinazione A, B o C;
  - schermata Oggi, Quiz o Premio;
  - tema chiaro o scuro;
  - fase dell'esame, che cambia lo sfondo di Oggi;
  - suoni: interruttore e «Prova i suoni».
- Il quiz e le flashcard rispondono al tocco:
  - nel quiz la risposta giusta è la D, le altre mostrano il verdetto «sbagliata»;
  - «Bene» mostra il premio.
- Foto e controlli: `python3 design/r13/foto.py [cartella]`. Il comando fa 33 foto a 360 × 780 e controlla 4 cose:
  - contrasto WCAG del testo;
  - sbordo oltre i 360 px;
  - risposte e certezza sopra la piega;
  - movimento ridotto.

  Le foto vanno in `test/artifacts/r13/`, che non è versionata.

## Le combinazioni
| | A · Carta ed evidenziatore | B · Petrolio e corallo | C · Notte petrolio |
|---|---|---|---|
| Neutri | caldi (carta) | grigi | inchiostro appena petrolio |
| Accento | petrolio #0f6e78 | petrolio #0f6e78 | petrolio luminoso #6dd3ce; pulsante bianco sporco |
| Colore del premio | giallo evidenziatore #ffe27a | corallo #ff7a5c | ambra lampada #f2b45a |
| Caratteri | Atkinson + Newsreader (titoli, domanda, numeri) | solo Atkinson | Atkinson + IBM Plex Mono (numeri, pagine, meta) |
| Barra esame + step | righello con i giorni, step evidenziati | binario spesso, bandierina corallo su «oggi» | orizzonte con 7 nodi e date |
| Risposte | righe di un foglio d'esame | tasti fisici che si abbassano | righe con tasti a lettera |
| Linguetta «p. 214» | linguetta di carta gialla sul bordo | pillola corallo chiaro | sottolineata, carattere fisso |
| Sfondo | quaderno a puntini | liscio | carta millimetrata leggerissima |
| Suoni | matita e carta | marimba | vetro |
| Tema di partenza | chiaro | chiaro | scuro (di giorno «alba») |

## Sfondo «vivo ma fermo»
Lo sfondo di Oggi cambia con la fase dell'esame: 28 giorni, ultime 2 settimane, vigilia.
- **Come cambia:** una dissolvenza in `opacity` di 280 ms, poi resta fermo. Lo strato di fondo non viene ricreato.
- **Ultime 2 settimane:** una tinta di 4-6 %.
- **Vigilia:** spariscono i puntini.
- **Quiz e premio:** lo sfondo non cambia mai (dettagli seducenti, [A]).

## Regole rispettate
- **Movimento:** solo `transform` e `opacity`, più la spunta che si disegna, già ammessa dalla regola. Al massimo 300 ms. Con `prefers-reduced-motion` restano solo i cambi di stato.
- **Esclusioni:** nessun loop, alone, luccichio o effetto al passaggio del mouse.
- **Icone:** quelle del set dell'app (`ICONE` di `src/04-componenti.ts`), nessuna emoji.
- **Contrasto e misure:**
  - testo ≥ 4,5:1 in tutte le 33 foto;
  - pesi del carattere 400-600;
  - cifre tabellari e zero barrato.
- **Font:** OFL, licenze in `font/`. Sono 124 KB, solo per il prototipo.
