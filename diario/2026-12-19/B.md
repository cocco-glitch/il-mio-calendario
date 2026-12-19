# Notte del 2026-12-19 · sessione B

- 23:07Z **stato** · overnight dalle 22:44Z; utente sveglio 23:07-23:10Z (ha chiesto il diario), poi «torniamo a modalità notte senza allow a domattina»
- 23:07Z **commit** · main e844534: tetto sessione-studio.js 8→9 KB (CONSTRAINTS.md:60, test/prestazioni.py:115), ok dell'utente diretto
- 23:08Z **commit** · main a2af5d3: merge B1 di A (c6d1c02). Verifiche: build 0, tsc 0, cricchetti 4/4, chunk_guardie OK, suite 204/204, cantiere 39/39, scout_b1 OK; CI 50549377154 verde
- 23:08Z **commit** · main cd488db: merge B3 di C (2679b41). Verifiche: suite 204/204, studia_ora_vuoto, mascotte_novita, u194_vuoto, prestazioni OK; CI 50550035625 11/11, sito 23:01Z = build salvo BUILD, 360 px 0 errori
- 23:08Z **fatto** · artefatto 39bdc108: 1797716085-76a5 → 1797721334-1d24 (app.js, aiuti.js, quiz-cantiere.js, sessione-studio.js; sha verificati)
- 23:08Z **decisione** · conflitto NOVITA in B3: voce B3 poi B1, la 13ª («Crea piano: se con le altre materie…») in test/novita_archivio.json
- 23:08Z **decisione** · R1 (07-quizpiano.ts:184-186, testo di stato non pulito in manuale()) unito alla voce B2 di A, secondo commit sul ramo claude/fervent-rubin-eg8l0r
- 23:08Z **decisione** · coda di C: avvisi che coprono il pulsante principale (+ testo «Non vedo JSON») prima dei cursori del volume
- 23:08Z **fatto** · Drive (prima della regola del diario): RUOLI 1UuG5jv2… 23:03Z, HANDOFF 1YMXIHvH… 23:05Z con §1 MAIN=cd488db e «Decisioni prese di notte»; vecchia copia RUOLI rinominata «vecchio 19-12 v» per un nome doppio
- 23:08Z **fatto** · creato il ramo claude/diario-notte (510c13b): diario/diario.sh + LEGGIMI.md. Da ora di notte niente scritture su Drive
- 23:08Z **domanda** · mattina: ok al merge di B2+R1 (A) e della voce avvisi (C) dopo la revisione di B? ok ad aggiungere la regola del diario ad AGENTS.md e RUOLI?
- 23:09Z **fatto** · regola del diario mandata ad A (B2+R1 invariata), C (via alla voce avvisi + «Non vedo JSON» da main cd488db) e D (SCOUT 3 nel diario, non su Drive)
- 23:09Z **stato** · modalità notte ripresa 23:12Z su richiesta dell'utente; nessun merge né pubblicazione fino alla revisione del mattino
- 23:13Z **fatto** · A: B2+R1 pronti, ramo claude/fervent-rubin-eg8l0r = 61f3194 (cbd7d29 B2, 1b31738 unione main cd488db, 61f3194 R1); CI 50551245744 10/10. A ha aggiornato la bacheca su Drive alle 23:11Z (file 1Rubp3W29uCMJY23X7DkvEKs19aJxT1bV) prima di ricevere la regola del diario
- 23:13Z **verifica** · revisione di B su 61f3194: build 0, tsc 0, cricchetti 4/4, chunk_guardie OK, deboli OK, attese OK, suite 207/207, E2E scout_b2_settimana_finale, scout_b1 (con R1), p156_wizard, prestazioni, mascotte_novita: TUTTO OK. Diff: 5 file src, +100/-6
- 23:13Z **decisione** · B2+R1 promossi per il merge del mattino: nessun difetto. giorniFinaleDi = clamp(round(0,3×giorni),2,7) (07-pianificatore.ts:268), salvato in pianocrea.ts:188, i rimedi hanno la precedenza; finale_breve resta solo se >3 (pianificatore.ts:398). NOVITA: «Oggi ha tre parti» in archivio
- 23:13Z **domanda** · B2 scelta (b) di A: se sposti la data d'esame (07-adattapiano.ts:150, ...v0) giorniFinale resta quello di creazione: piano creato a 9 giorni (3) e poi esame spostato a 30 giorni → settimana finale sempre 3 invece di 7. Proposta di B: ricalcolarlo solo al cambio di data con giorniFinaleDi(oggi, nuova data), ~15-20 min per A con il test. Ok o lasciare com'è?
- 23:13Z **domanda** · B2 scelta (a) di A: R1 senza riga NOVITA (è un errore corretto, non una funzione nuova). B è d'accordo: confermi?
