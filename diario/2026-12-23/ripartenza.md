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

## A (appunto di A, 17:24Z)
Prossima voce: app.js più leggero di almeno 2,5 KB gzip (B, 17:21Z: A+C uniti = 307.364/307.200). Poi F1. R1 e figure sono di E, aspetto di Wind di F.
1. Ramo claude/fervent-rubin-eg8l0r, testa 5bfcfe6d, contiene main ee3a9fdc. Mancano: CI 51393657027, banco 2, sì di D, spazio in app.js, ok dell'utente a pubblicare.
2. Byte liberi: lezione.js 19, fonti-drive.js 1, aiuti.js 9, lezione-voce.js 9. Prima togliere, poi aggiungere.
3. Regole e barra in 07-chiedilezione.ts; chiediWind (07-lezione.ts) passa le pagine. Prove: test/chiedi.mjs, test/chiedi_barra.py. Ogni modifica al prompt va riprovata con domande nuove.
4. `.lz-bar` diventa anche `.lz-voce` a voce accesa. Da 900 px in orizzontale `.lz` ha righe fisse: un figlio nuovo finisce nella riga sbagliata; per una riga in più `data-nota` su `.lz-pos`.
5. LezioneVoce.aggancia torna la pausa: paragrafo da 1, negativo se già in pausa, 0 se spenta; stringa vuota = riprendi. Niente ridisegni mentre la voce parla.
6. La voce legge il testo senza linguette (clone in 07-leggio.ts). `.lz-pos` dà il titolo ai gesti di Wind: non aggiungerci testo.
7. Più PDF: inFila(l, lz.fila || {}); numero = base del file + pagina nel file. Lezione = file per nome + pagina (numeriOra, lezioneSu in 07-appunti.ts). Senza `fila` il file è incerto (dubbioPdf).
8. R1: `righe()` in 07-lezione.ts fa le linguette da [p. N] e [pp. N-M]; apriLibroA parte dalla pagina STAMPATA. [p. N] finisce anche in appunti e flashcard, come testo e senza file.
9. R1: `raccolte` unisce le citazioni di fila uguali, `leggi` ritrova la prova e corregge la pagina. Con più fonti serve anche il nome del file.
10. Figure: FigureLibro.metti mette la figura dopo il paragrafo, zoom la apre. Non toccare 07-figurelibro.ts:152-157.
11. Test: IMC_TEST_DIST = dist del worktree, tolto per il pre-push; in serie, senza ricompilare mentre girano.
12. In coda: minuti con l'id della lezione, R4, rilettura del paragrafo dopo «C'è un errore?», «20 su 500» con unità vuota.

## D (appunto di D, 17:29Z)
1. Sola lettura del repo; prove su build locali e servizi finti; mai Drive o dati veri senza ok dell'utente. Mai provati: iPad e Safari, Drive e Claude veri.
2. S = /tmp/claude-0/s/064941669657/scratchpad: copie in S/s23, copioni in S/s25 (si perdono se il contenitore è riciclato).
3. Copia: git archive <hash> | tar -x -C S/s23/x; link a S/s23/b/node_modules; node build.mjs, poi node build-artefatto.mjs.
4. Test: IMC_RETE_CHIUSA=1 SENZA_BUILD=1 SOLO="a b.mjs" bash test/tutti.sh.
5. Biblioteca: test/zz_fuzz.mjs (3 dispositivi, 33.000 passi), zz_gesto.py, zz_schermo.py in S/s23/cv/test. Cestino: s25/cestino2.py (aggiornare la riga cercata).
6. Barra: F="v1 v2 v3 n1 r1 r2 m" IMC_TEST_DIST=$PWD/dist python3 ../../s25/barra_d.py. Rimandi: s25/rimandi_d.mjs <nuova> <vecchia>, s25/rim2.mjs <nuova>; vecchia = S/s23/e0.
7. Fatti (17:46Z): Biblioteca b596b72c SÌ, R1 di E bfa553d6 SÌ, tutti e due se la CI è verde; banco 3 consegnato a B. Restano: rimedio della voce di A sull'hash nuovo e giudizio cieco del banco 3. Copioni nuovi in S/s23/cfin/test: zz_filtri.py, zz_f2.py; appunto su due dispositivi: s25/ap3.py.
8. Banchi alla cieca: non leggere le istruzioni di «Chiedi a Wind», ad A non dire niente.
9. Aperti: filtro della Biblioteca con una cartella aperta (lo corregge C con «Tutti i libri»); rimandi a più fonti e 07-lezionevoce.ts:24 (tempo 2); «[p. 42, circa 9871 casi]»; minuti di due lezioni con gli stessi numeri (07-uso.ts:120-125); `crea` in 07-cartelle.ts copre una rinomina fatta altrove; 9 proposte di SCOUT 18.

## E, F (solo se l'utente le apre)
Mini-prompt completi in ruoli §7. E: modulo Rimandi, poi figure dal testo. F: aspetto di Wind.
- Per le figure: figurelibro ha già ritaglio e zoom; mancano il rimando come tasto e l'apertura guidata dalla voce. Lezioni nuove: Claude segna le frasi che parlano della figura. Lezioni già create: fine del paragrafo o figura successiva. Il testo salvato non cambia. Senza PDF sul dispositivo il rimando resta testo.
