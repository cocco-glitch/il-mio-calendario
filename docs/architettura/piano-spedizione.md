# Piano dei fix dopo la spedizione su v0.74.0 (05/12/2026)

Fonte: spedizione di 21 squadre, con verifica avversaria. L'elenco completo dei 223 problemi validi (24 alti, 107 medi, 92 bassi), con file:riga, verdetto ed effort, è FINALE.md della spedizione; la copia è sull'handoff.
Voto attuale 5,2/10; stima dopo le ondate 0–4: 8,3/10; con l'Ondata 5: circa 9.
Le ore sono stime per classe di effort (S 1,5 h, M 5 h, L 12 h). Si ricalibrano dopo l'Ondata 0 confrontandole con le ore reali.

Regole che valgono per ogni intervento:
- tabella di allineamento ✅/🟡/❌ e conferma dell'utente;
- test prima, per nessun motivo saltati;
- verifica in Chromium;
- niente merge su main senza l'ok dell'utente.

Decisioni confermate (05/12/2026):
- D16: «Ripristina» separato da «Importa», con conferma e riepilogo.
- D6: Strict Privacy spenta di base, con avviso (attivarla toglie Gemini e la scrittura a mano).
- D8: anti-clickjacking in JS (il cambio di host resta un'opzione, vedi la voce 3 dell'Ondata 5).
- D2: service worker che serve prima dalla cache, con banner «Aggiorna» ben visibile.

## Ondata 0 — subito (circa 31 h)
1. U-001 XSS in `htmlCarta`, insieme a U-002 (validazione dei messaggi del quiz in sandbox).
2. U-045/U-046: confine d'errore all'avvio e per ogni vista; validazione dell'import (niente più «Errore di avvio» senza uscita).
3. U-003: tampone della cache PDF (le chiavi `locale-*` sono escluse dalla LRU).
4. U-006: appunti salvati su `visibilitychange`/`pagehide`.
5. U-010: fogli con modifiche → chiedere prima di chiudere.
6. U-011 (+K-05, G2B-01): conferma o Annulla sulle azioni distruttive.
7. U-016: chiave ntfy per evento.
8. U-028: i quiz di «Prepara» alimentano la padronanza (`gen:true`).
9. U-033: la coda lavora in ordine; U-034: la coda riprende da sola.
10. U-037: «Appunto da questa pagina».
11. K-01: chiave degli argomenti del corso.
12. G: l'ultimo lotto chiede 2–3 domande quando ne manca 1.
13. D (= F6-03): «Prepara i quiz dell'esame» e «Crea piano» dalla scheda del libro.

## Ondata 1 — fondamenta (circa 118 h + accorgimenti)
- R1 Strato dati che non mente, con **Accorgimento 6: registro locale degli errori**, esportabile da Altro. Raccoglie gli errori dei confini di R1; nessuna telemetria verso l'esterno.
- R2 Modale unico su `<dialog>`; R16 feedback onesto e azioni distruttive.
- R6 Difesa sui contenuti (CSP, SRI, sandbox, Strict Privacy).
- R15 Test bloccanti (`tutti.sh` con codice di uscita, E2E in CI in 4 gruppi), con **Accorgimento 1: progetto WebKit/iPad** nei test, da eseguire sul PC: qui WebKit non c'è. A seguire, una sessione vera con VoiceOver sull'iPad.
- **Accorgimento 4, prima parte: registro di calibrazione FSRS.** A ogni ripasso si salvano la ritenzione prevista e l'esito osservato. Costa poco, ma va iniziato presto perché i dati devono accumularsi.

## Ondata 2 — flussi e velocità (circa 51 h)
- R3 Ridisegno che conserva lo stato e Agenda corta.
- R21 Service worker cache-first (D2) e avvio leggero.
- R22 Dati grandi (Oggi −50 %, Mese −40 % misurati in A/B).
- R19 Coda dei quiz, con **A**: schermata di avanzamento anche da Crea › piano (`src/su-richiesta/07-crea.ts:36`).

## Ondata 3 — un solo archivio (circa 190 h + accorgimenti)
- R8 Archivio quiz unico; R9 Piano AI letto da tutti (U-187 circuit breaker compreso); R10 Biblioteca e materie; R11, R7, R5, R4.
- **Accorgimento 2: sincronizzazione per record** (delta e unione dei conflitti al posto di `dati.json` monolitico, che oggi vince all'ultima scrittura). Va dopo R1, R5 e R8, perché usa il loro modello a record. Effort L.
- **Accorgimento 4, seconda parte: grafico «ritenzione prevista contro osservata»** (calibrazione per fasce) e correzione delle metriche di padronanza.

## Ondata 3b — Quaderno di studio (confermata 08/12: dopo R8 e R10; chat solo con ricerca locale; NB-9 fonti per materia accantonata alla fine)
- NB-1 Chiedi ai tuoi libri → NB-2 mappa concettuale → NB-3 ripasso audio → NB-4 tutor socratico → NB-5 guida attiva → NB-6 fonti nuove → NB-7 ricerca → NB-8 contatore d'uso. Circa 50 h di piano. Scheda: `docs/scouting/2026-12-08-notebooklm-confronto.md`; voci in tabella di marcia.

## Ondata 4 — interfaccia (circa 195 h + 50 h di singoli)
- R14 Calendario, R17 un solo campo testo, R12 regola ⭐ di sistema, R13 grafica AA, R18 testi, R20 chunk.
- **Accorgimento 5: rassegna delle funzioni.** Inventario d'uso, poi rimozione del codice morto (26 file mai citati) e delle funzioni che non usi. Si fa dopo le unificazioni dell'Ondata 3.

## Ondata 5 — dopo le ondate 0–4
- **Accorgimento 3: hosting con header veri** (es. Cloudflare Pages, gratis), per una CSP completa e `frame-ancestors`. È una scelta dell'utente.
- **Accorgimento 7: mascotte come centro operativo.** È un progetto a parte, con il suo brief tecnico. Si appoggia a R13 e ai punti d'aggancio di X4: `.mascotte-posto`, `avviso()`, «?», carta-ricompensa, «In ritardo».

Ordine di priorità degli accorgimenti, dal più urgente: 6 (registro errori) → 1 (WebKit/iPad) → 4a (dati di calibrazione) → 2 (sync per record) → 4b (grafico di calibrazione) → 5 (rassegna delle funzioni) → 3 (hosting) → 7 (mascotte).
