# Ripartenza dopo un /clear · 23/12/2026

Leggi in quest'ordine: handoff §1–§3 e ruoli §2 e §4 su Drive, poi la tua parte qui, poi scrivi a B «ripartita».

## B
- main ee3a9fdc online (PWA 101/101, artefatto 1798045490-69f2). Base per il prossimo confronto dell'artefatto: scratchpad b82main.
- In arrivo: C cartelle-vista (nuovo hash con tre correzioni al cestino) → D → online, ok già dato. A: barra «Chiedi a Wind» → prova cieca con chiedi/banco2.json → chiedere il tetto di chiedi-lezione.js.
- A 98bca46d è verde e verificato, non ancora su main: serve l'ok dell'utente (conflitto solo in test/prestazioni.py).
- Unione: worktree scratchpad/rosso; tsc, build, build-artefatto, suite, cricchetti, tutti i test Node, prestazioni; CI con dispatch 422968912; push in primo piano; poi Pubblica + deployment, confronto dei file, sito360.
- Da togliere: rami claude/prova-ripresi e claude/prova-ripresi-2.

## C (appunto di C, 17:08Z)
- Ramo claude/cartelle-vista = 4d7eef75 (main ee3a9fdc dentro): P1, P2, P3, pari-data, tre basse. cartelle-dati e pari-data superati: non ripartire da lì. Ok utente: limiti 3+3 KB e «mettila online quando è verde».
- 07-cartelle.ts: dati (record cartella e posto). Una cartella nasce con nasce(), data più vecchia possibile: con Stato.salva coprirebbe una rinomina altrui. Eliminare = campo `via`, mai una lapide. 07-cartelleviste.ts: schermata. 07-trascina.ts: gesto.
- iOS: il touchmove non passivo deve esistere PRIMA del tocco (chunk caricato con la pagina); l'elemento toccato non esce mai dal documento (.bc-angolo). Scorre un contenitore interno: scorre().
- trascina.js prende il pointerdown in cattura: lungo() lì non parte, il menu si apre con contextmenu. Clic entro 500 ms da un tocco prolungato ignorati: nei test aspettare lungoAppena.
- Niente h() al caricamento di un modulo (centro.mjs, contratto.mjs). BibliotecaUI solo con caricaBibliotecaUI().
- Test: comune.ai_libri tocca i riquadri; LARGHEZZE=360x780x1.25 per una sola misura di cartelle_trascina; due test che ricostruiscono dist-artefatto insieme si rompono.
- Margini: biblioteca-pagina.js 9.186/9.216, biblioteca.js 4.089/4.096, lezione-voce.js 0, aiuti.js 20 B.
- Aperto: gesto sull'iPad con l'app vera; frasi (e7534e10, rilievi a, b, c di D); «Accendi l'audio» in quiz e flashcard; «Materiali collegati» nella scheda del libro.

## A, D
Appunti chiesti alle 17:05Z: arrivano con la prossima consegna. A: e4930172 (CI 51390270396, D da sentire), barra «Chiedi a Wind» in arrivo, tetto di chiedi-lezione.js 6 KB approvato.

## E, F (solo se l'utente le apre)
Mini-prompt completi in ruoli §7. E: modulo Rimandi, poi figure dal testo. F: aspetto di Wind.
- Per le figure: figurelibro ha già ritaglio e zoom; mancano il rimando come tasto e l'apertura guidata dalla voce. Lezioni nuove: Claude segna le frasi che parlano della figura. Lezioni già create: fine del paragrafo o figura successiva. Il testo salvato non cambia. Senza PDF sul dispositivo il rimando resta testo.
