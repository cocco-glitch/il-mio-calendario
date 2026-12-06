#!/usr/bin/env bash
# PreCompact (manuale e automatica): lo stdout diventa istruzione per il riassunto della compattazione (max 10 000 caratteri).
cat <<'TESTO'
ISTRUZIONI PER IL RIASSUNTO (progetto «Il mio calendario», regola utente 06/12/2026). Il riassunto DEVE conservare, con valori esatti:
1. STATO GIT: ramo, ultimo commit (hash + titolo), commit non ancora su main, file modificati non committati, versione (VERSIONE in src/09-main.ts).
2. COMPITI IN CORSO: cosa stavo facendo nell'ultimo messaggio, comandi lanciati in background (id, comando, file di log) e cosa aspettavo da loro.
3. TEST: esito dell'ultima suite (N ok / falliti / saltati), test falliti con causa nota o ignota, test flaky e loro tasso misurato.
4. DECISIONI E APPROVAZIONI: cosa l'utente ha approvato o negato, con le sue parole testuali; domande a cui l'utente non ha ancora risposto.
   Nessuna approvazione si inventa: se non è scritta dall'utente, non c'è.
5. VINCOLI DELL'UTENTE: niente segreti nei commit; niente scritture su Drive senza conferma esplicita; mai cestinare; studio/pacchetti/*.json
   mai nei commit (dopo ogni build: git checkout -q studio/pacchetti); vietato saltare/allentare/cancellare test; niente merge su main senza ok;
   un fornitore AI entra solo dopo prova con chiave vera; regole ⭐ menu e ⭐ allineamento (tabella ✅/🟡/❌ con file:riga); verifica Chromium
   a fine fix (regola 4 AGENTS.md); risposte in italiano con dati specifici (tempi, token, costi), contestare le imprecisioni, metodo scientifico,
   lezioncine di Python/sicurezza/prestazioni.
6. COMANDI OPERATIVI che hanno funzionato (build, test, ambiente: PATH, PYTHONPATH, PDFJS_DIR) e gli errori operativi già fatti, per non ripeterli.
7. NUMERI MISURATI che servono dopo (pesi, conteggi, tempi), con unità e provenienza.
8. PROSSIMO PASSO concreto e ordine dei passi successivi (piano a ondate in docs/architettura/piano-spedizione.md).
Scrivi i fatti, non impressioni. Dove non sei sicuro, dillo.
TESTO
