# Scouting: «secondo cervello» e bussola a mondo (1/1/2027, B)

Richiesta dell'utente (1/1, ~10:17Z): bussola come spazio virtuale con zoom; testo al centro, capitoli e sotto-capitoli come diramazioni («neuroni»); da lontano un groviglio di filamenti e pallini; barra in alto per scegliere il testo (Biblioteca) e cercare; due colori: «che cos'è» e «dove partecipa» (con frecce, legame discorsivo o funzionale); voce «mappamondo» nella barra; collegamento a quiz, flashcard, ripassi, previsione di rendimento.

## Che cosa fanno gli altri (letti il 1/1, pagine GitHub; codice non eseguito)
- AbdulDevHub/Claude-Code-Second-Brain (MIT): CLAUDE.md al centro, 7 forme (sfera, neurale, forze, cerchio, esagoni, anelli, tempo), tocco = la camera vola sul nodo. Canvas 2D, nessuna libreria, nessun WebGL: l'effetto 3D si fa senza librerie.
- alvinekelund/personal-brain (MIT): gerarchia = frecce piene, collegamenti trasversali = tratteggiati; peso che decade col tempo; cursore che sfuma il poco importante.
- Emam0940/claude-second-brain-mod (MIT): vista «galassia», ammassi per libro, vicini evidenziati.
- claude-obsidian, claude-code-memory-setup: Obsidian disegna il grafo, CLAUDE.md è il regolamento.

## Prove
- Mappe concettuali: g = 0,58 (Schroeder 2018, 142 effetti, n = 11.814). Costruirle 0,72, studiarne di pronte 0,43.
- Groviglio: difficoltà a seguire i percorsi oltre 50 nodi se denso, oltre 100 anche se rado (arXiv 2008.07944).
- 3D contro 2D col mouse: nessuna differenza significativa di tempo e accuratezza in 3 compiti (arXiv 2301.11516); nei percorsi 2D più veloce (arXiv 2207.11586).
- Previsione del rendimento con grafo: GKT contro DKT in pyKT 0,7424/0,7541 e 0,8046/0,8015: il grafo da solo non migliora in modo affidabile.
(Letti negli estratti della ricerca, non negli articoli interi.)

## Pesi (min.js, gzip -9, misurati)
d3-force 2.970 B · d3-quadtree 2.133 · force-graph 75.154 · sigma 105.881 · cosmos.gl 220.819 · 3d-force-graph 451.233.
Scelta: canvas scritto da noi, posizioni calcolate UNA volta (albero radiale), nessuna fisica continua, nessuna libreria.

## Regole proposte
1. Zoom semantico: lontano = solo forma; medio = capitoli; vicino = sotto-capitoli e nomi. Mai più di ~50 nodi con nome.
2. Cercato un argomento, il resto si spegne: restano lui, «che cos'è» (colore 1) e «dove partecipa» (colore 2, frecce; filo pieno = funzionale, tratteggiato = solo citato). Mai solo il colore: anche forma del filo e parola.
3. Movimento leggero solo a riposo; fermo con «riduci movimento», a pagina nascosta e mentre la voce parla.
4. La lista accessibile resta (lettore di schermo, telefono piccolo).
5. Quiz e flashcard: avviso «Prima ripassa: mitocondri», col perché e il numero di errori veri. NIENTE percentuale di rendimento finché non è tarata su dati suoi (soglia da fissare prima).
6. Ripassi: la mappa PROPONE, non sposta da sola.
Codice dopo l'11/01. Ostacolo vero: 47% delle ricomparse sono parole solo nominate (misura F, 31/12).

## 1/1, 18:21Z: piano di F, decisioni di B
- Stime di F: estrattore 1 h 30, banco dei legami 2 h 30–3 h, 126 legami nel campione.
- Se la soglia di D non passa, il secondo colore non entra nell'app.
- Fonti: solo libri interi con licenza che permette l'uso; niente Biology 2e.
