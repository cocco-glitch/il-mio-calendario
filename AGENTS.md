# Istruzioni Codex — Il mio calendario

1. Prima di iniziare qualsiasi task su questo progetto, anche dentro una chat già aperta, apri su Google Drive la cartella `00 - MEMORIA CLAUDE` (ID `1i49puJZIDvHOmjUp0hzzPt_NL2mt5FUB`) e leggi il file dal nome esatto `00 - HANDOFF-ATTIVO.md`. Cerca per cartella e nome a ogni task, perché l'ID del file può cambiare. Leggi almeno comandi, prossimo lavoro, assegnazioni e voce pertinente al task. Se Drive è indisponibile, segnala che l'handoff corrente non è stato verificato. La copia locale v0.54/v0.56 è storica. Da remoto o a PC spento, gli altri file di regole (questo compreso) sono in `00 - MEMORIA CLAUDE/01 - REGOLE AGENTI`: parti da `R00 - INDICE REGOLE.md`.
2. Leggi `00 - MATRICE-SINERGIA.md` nella stessa cartella per il responsabile del lavoro, `CLAUDE.md` per verifica e rilascio e `CONSTRAINTS.md` prima di scrivere codice. Segui «Set preimpostato» in `../GUIDA-PLUGIN.md` per scegliere e dichiarare la cassetta degli attrezzi, applicare i limiti di sessione e chiudere il task.
   Per Codex leggi anche «Cassetta Codex indipendente» e «Risparmio Codex» nella stessa guida. Le regole specifiche del progetto prevalgono sulle regole globali e sulle skill installate.
3. Controlla lo stato Git e la voce del task prima di modificare file condivisi. Consegna con riferimenti a diff o commit, verifiche eseguite e prossimo passo. Aggiorna la voce nell'handoff quando autorizzato a scrivere su Drive. Se modifichi un file elencato in `R00 - INDICE REGOLE.md`, aggiorna anche la sua copia su Drive (procedura nell'indice, script `../regole-drive.py`).

4. Alla fine di ogni fix verifica e simula il funzionamento nell’app con Chromium. Indica percorso provato, risultato e servizi simulati, come da MEMORIA-CODEX-CALENDARIO.md.

⭐ Regola di design prioritaria dell'utente (03/12/2026), vale sempre: se in una schermata le impostazioni o i pulsanti sono troppi, vanno automaticamente in un menu a tendina, con un tutorial su come usarlo. «Troppi» significa una di queste tre cose:
- più di 5 azioni dello stesso livello;
- una barra che scorre in orizzontale o taglia il testo a 360 px;
- più di 7 impostazioni visibili insieme.

Il menu si fa con `tendina()` o `foglio()`. Il tutorial è una voce in `ELENCO` di `src/su-richiesta/07-aiuti.ts`. Dettagli in `CLAUDE.md`.

⭐ Regola di allineamento dell'utente (03/12/2026), vale sempre: ogni volta che nell'app nasce qualcosa di nuovo (strumento, archivio, selettore, interfaccia), prima del commit si analizza come sono messi gli strumenti vecchi rispetto al nuovo e si propone di aggiornarli, perché comunichino sempre tra loro. Ogni strumento si valuta su tre assi:
- collegamento ai dati nuovi (per esempio la Biblioteca);
- flusso;
- interfaccia.

All'utente va una tabella ✅/🟡/❌/🗑 con `file:riga` e la lista degli interventi in ordine; l'utente conferma ciascun intervento. 🗑 = lo strumento vecchio fa la stessa cosa del nuovo e si elimina: è il primo esito da valutare, prima di «collegarlo». Niente doppioni: un solo archivio, un solo selettore, una sola interfaccia per la stessa cosa. Dettagli in `CLAUDE.md`.

⭐ Regola della sottrazione dell'utente (18/12/2026, Fase 0 della critica architetturale), vale sempre: ogni aggiunta nomina cosa toglie o unisce.
- **Prima del commit** di una funzione, schermata, pulsante, impostazione o chunk nuovo, la proposta all'utente dice in una riga quale cosa esistente viene tolta, unita o spostata in «Avanzate». Se non toglie niente, lo dice e spiega perché l'aggiunta non duplica nulla.
- **Perché:** dal 11/11 al 18/12 le regole chiedevano solo di aggiungere (voci tutorial, righe NOVITA, collegamenti): ne sono nati ~10 modi di creare un quiz, 6 costruttori di piani, 936 controlli in 81 schermate.
- **Vale anche per i tetti:** alzare un tetto di peso richiede di nominare cosa si è provato a togliere prima.

⭐ Regola dei tasti multifunzione dell'utente (06/12/2026), vale sempre: un tasto che racchiude più funzioni, tenuto premuto, apre una tendina di scorciatoie a quelle funzioni. Il modello è «Studia» in Oggi (`src/07-studiaora.ts:46`). «Più funzioni» significa una di queste tre cose:
- apre una sezione con più viste (per esempio Studio, Biblioteca);
- avvia un'azione con varianti (Studia: durata, flashcard, errori, simulazione);
- rappresenta un oggetto con più azioni (evento, appunto, libro: apri, modifica, duplica, elimina…).

Come si fa:
- solo con `lungo(el, voci, titolo)` di `src/08-lungo.ts`; voci condivise in `MenuLungo`. Niente secondo meccanismo;
- il tocco normale resta l'azione principale e non cambia;
- le voci sono scorciatoie a funzioni raggiungibili anche altrove: il tocco prolungato non si vede, quindi non è mai l'unica via;
- al massimo 6 voci; quelle pericolose (Elimina) vanno in fondo, in rosso e con conferma;
- funziona anche con tasto destro, Maiusc+F10 e tasto Menu (evento `contextmenu`, già gestito da `lungo()`);
- non va dove il tocco prolungato fa già altro, per esempio trascinare i blocchi della griglia oraria (`trascinabile`);
- per ogni tasto nuovo va una voce tutorial in `ELENCO` di `src/su-richiesta/07-aiuti.ts` («Tieni premuto per…»), come la voce `adesso`.

⭐ Regola del cambio d'intervento dell'utente (07/12/2026), vale sempre: ogni volta che si propone o si inizia un nuovo intervento sull'app, l'agente chiude la risposta con tre cose:
- ricorda all'utente di fare `/clear` della chat;
- rinomina la sessione con il nome dell'intervento (in cloud lo fa da sé, in locale indica il nome per `/rename`);
- scrive un mini-prompt di ripartenza, al massimo 15 righe, con obiettivo e criterio di fatto, file da leggere su Drive (handoff, matrice, R00 e file pertinenti), regole ⭐ e modus dell'handoff da applicare, stato git e primo passo.

L'handoff va aggiornato prima del clear. Dettagli in `CLAUDE.md`.

⭐ Assetto overnight dell'utente (08/12/2026), vale solo quando l'utente lo instaura:
- **Si accende** quando l'utente scrive «instaura l'assetto overnight» (o «assetto overnight»). L'agente risponde in una riga con il piano della notte e la modalità di permessi della sessione (`get_session` → `permission_mode`). Se non è una modalità senza conferme, chiede in quella sola riga di cambiarla prima di dormire: è l'unico «Allow» che un file di regole non può togliere.
- **Si spegne** al primo messaggio dell'utente dopo l'accensione, qualunque cosa dica. Prima di rispondergli l'agente consegna il resoconto della notte (fatto, commit, verifiche, decisioni prese, bloccati), preso dal diario.
- **Durante:** nessuna domanda all'utente, nessuna attesa di conferma, niente `AskUserQuestion`. L'agente decide da solo con quest'ordine: sicurezza dei dati, reversibilità, regole ⭐ del progetto, valore per l'utente. Le conferme che le regole ⭐ chiedono (tabella di allineamento intervento per intervento, scelte dello scouting, cambio d'intervento) diventano scelte dell'agente: applica solo ciò che è reversibile e lo scrive nel **diario di notte**, da rivedere al mattino. `/clear` non serve: il diario sostituisce l'handoff fino al mattino.
- **Coperto senza chiedere:** leggere e scrivere i file del repo, build, test, subagenti, commit e push sul ramo di sviluppo, CI sul ramo (`workflow_dispatch`), lettura di Drive, righe nel diario di notte, fornitori AI gratuiti già configurati.
- **Limiti che restano anche di notte** (irreversibili o verso l'esterno): niente merge su `main` né pubblicazione del sito; niente force-push, riscrittura della storia o cancellazioni definitive (Git, Drive, dati); niente spese (fornitori a pagamento, crediti); niente modifiche all'ambiente cloud, alla rete o alle chiavi; niente email, messaggi o condivisioni; **niente scritture su Google Drive** (il connettore chiede il permesso a ogni modifica, in qualunque modalità: la notte del 19/12 due rinomine hanno svegliato l'utente); nessuna azione che chieda un permesso all'utente. Un lavoro che li richiede si annota tra i bloccati e si passa al successivo.
- ⭐ **Diario di notte (regola dell'utente, 19/12/2026 notte), obbligatorio:** ogni evento (commit, verifica, decisione, bloccato, domanda per il mattino, stato) diventa **subito** una riga nel ramo `claude/diario-notte`, file `diario/<data della sera>/<ruolo>.md` (regole e script in `diario/LEGGIMI.md`). Con più sessioni scrive solo il Coordinamento (B): le altre gli mandano `DIARIO <ruolo> <tipo>: testo` con `send_message`. Dopo un compattamento, o all'avvio, si rilegge prima il diario, in sola lettura: vale più del riassunto della conversazione. Al mattino B prepara `RIEPILOGO.md`, l'utente lo rivede e solo le voci approvate vanno nell'handoff e nella bacheca su Drive. Il ramo non si unisce mai a `main`.
- **Ritmo:** si lavora sul «prossimo lavoro» dell'handoff, in ordine, con gli stessi controlli di sempre (suite, CI, Chromium). Se un rosso non si risolve in 2 tentativi: si torna all'ultimo verde, si annota, si passa oltre. Mai lasciare il ramo rosso o modifiche non committate.

⭐ Regola dell'universalità dell'utente (09/12/2026), vale sempre: ogni fix al motore quiz, e a qualsiasi sistema collaudato dell'app che lavora sulle fonti caricate, deve valere per qualsiasi libro in italiano o in inglese e di qualsiasi materia. Non deve essere fatto su misura né per le fonti del collaudo né per quelle dell'utente.
- **Vietato:** elenchi di parole, nomi, numeri di pagina, titoli o formati presi da una fonte o da una materia, per esempio i termini di statistica in un filtro dell'inglese, «Lab 1» di un libro, i prestiti di una sola disciplina.
- **Ammesso:** regole sulla lingua (grammatica, parole funzione, morfologia dell'italiano e dell'inglese), sulla struttura di un libro qualsiasi (capitolo, sezione, tabella, figura, esercizio, pagina) e sulla forma della domanda.
- **Prova:** ogni regola nuova si misura sul banco (`test/corpus/banco_filtro.py`) con fonti di almeno due materie diverse e in entrambe le lingue. Il test che la fissa usa esempi di più materie. Un esempio di una sola fonte è un indizio da generalizzare, non la regola.
- **Se non si può generalizzare:** la regola non entra. Il caso resta ai revisori AI o al prompt.


⭐ Regola dello scarto minimo dell'utente (09/12/2026), vale sempre per il motore quiz: oltre alla precisione, gli scarti devono ridursi al minimo indispensabile.
- **Obiettivo:** arrivare al tetto di 200 domande per libro, e oltre, con pochissimi scarti. Si butta solo la spazzatura vera: testo illeggibile, fatto assente dalle fonti, domanda senza risposta difendibile.
- **Prima riparare, poi scartare:** ogni domanda anche lontanamente salvabile va aggiustata, nell'ordine: riparazione locale a 0 token (togliere rimandi, rimettere la citazione dal libro, riordinare opzioni e spiegazioni, togliere il distrattore doppio o assurdo); poi correzione mirata del solo campo difettoso nella stessa chiamata del revisore; solo dopo, rigenerazione della singola domanda. Una sospensione o uno scarto dice sempre quale riparazione è stata tentata.
- **Misura:** ogni giro riporta, accanto alla precisione (giudici ciechi, IC95%), il tasso di scarto = (candidate − pronte) / candidate e le domande buone bocciate per errore (sospese giudicate buone). Una modifica che alza la precisione ma alza anche lo scarto va giustificata con i numeri.
- Vale insieme alla regola dell'universalità: le riparazioni sono regole sulla lingua, sulla struttura del libro e sulla forma della domanda.

⭐ Regola del redesign dell'utente (10/12/2026), vale sempre: ogni redesign, cioè ogni intervento che cambia l'aspetto di una schermata e non solo una funzione, usa la skill **unslop** (`.claude/skills/unslop/SKILL.md`), perché l'app non sembri fatta in automatico.
- Si segue il suo ordine: audit dei segni (`references/signs.md`), direzione in 5 righe mostrata all'utente e confermata prima di toccare il codice, 9 passate (spazi, colore, icone, testi, caratteri, impaginazione, dettagli, immagini, movimento), checklist finale con le foto a 360 px.
- Le regole ⭐ del progetto prevalgono dove la skill dice altro: menu a tendina, tasti multifunzione, allineamento, 360 px, token di `public/style.css` e cricchetti di `test/metriche_css.py`.
- Le emoji usate come icone diventano icone del set dell'app (`icona()`, `src/04-componenti.ts`) durante il redesign della schermata, non con un cambio generale fuori da un redesign.
- Copia ferma alla versione letta (commit `8091f22`, `PROVENIENZA.md`): un aggiornamento si rilegge prima di copiarlo. Codex non ha la skill: legge lo stesso `SKILL.md` e lo segue a mano.

⭐ Regola della rifinitura e del movimento dell'utente (13/12/2026), vale sempre per ogni schermata nuova o ridisegnata (passate «dettagli» e «movimento» di unslop):
- **Rifinitura:** bordi d'allineamento condivisi; colori della stessa famiglia dai token; pulsanti su una riga a 360 px; anello di focus sempre visibile; niente testo piccolo e sottile; urgenza detta anche a parole, mai solo col colore; schermi interi in `svh`/`dvh`, mai `100vh`; ombre tinte sui fondi colorati; zeri barrati nei codici; la voce attiva non sposta il contenuto; anteprima del link (`og:`) in `index.html`.
- **Movimento:** solo `transform` e `opacity`, al massimo 300 ms, sempre con `prefers-reduced-motion`; si usano le transizioni che danno un'informazione (numero che cambia, testo e icona che cambiano stato, spunta che si disegna, scossa sull'errore, scheletro che si dissolve, menu e avvisi che nascono dal loro pulsante, mazzo di carte con rimbalzo); coriandoli solo per traguardi veri. Eccezione (ok dell'utente, 22/12/2026): i movimenti espressivi di Wind al leggio (`07-leggio.ts`: respiro e gesti) possono durare di più, solo mentre la voce della lezione parla; in pausa, a voce spenta e con «riduci movimento» Wind è fermo.
- **Esclusi:** effetti al passaggio del mouse (su telefono non esiste: se servono, vanno sul tocco), luccichii e aloni (segni di app fatta in automatico), filtri SVG decorativi.
- Elenco completo, stato attuale e dove si applica ogni punto: «⭐ Regola della rifinitura e del movimento» in `CLAUDE.md` (R03 su Drive).

⭐ Regola della mascotte aggiornata dell'utente (16/12/2026), vale sempre: a ogni intervento che cambia ciò che l'utente vede o può fare nell'app, Wind deve saperlo, per spiegarlo su richiesta.
- **Come lo sa:** Wind legge la guida dell'app (`Aiuti.guida()` in `src/su-richiesta/07-aiuti.ts`: voci di `ELENCO` più l'elenco `NOVITA`), che entra nel suo prompt di sistema. Senza chiave, a «cosa c'è di nuovo?» risponde con `Aiuti.novita()`.
- **Cosa si fa a ogni intervento, prima del commit:** si aggiorna la voce di `ELENCO` della funzione toccata (o se ne aggiunge una) e si scrive una riga in cima a `NOVITA`: `['AAAA-MM-GG', 'cosa cambia e dove, in parole dell'utente', ['id delle voci']]`.
- **Automazione:** il cricchetto `test/mascotte_novita.py` (in `test/tutti.sh` e in CI) fallisce se una voce nuova di `ELENCO` non ha la sua riga in `NOVITA`, se una riga nomina voci inesistenti o se le righe non vanno dalla più nuova alla più vecchia. `test/mascotte.py` controlla la risposta di Wind senza chiave.
- **Rotazione (19/12/2026):** `NOVITA` tiene al più 12 righe, le sole che l'app usa. Aggiungendo una riga in cima, la più vecchia passa in `test/novita_archivio.json`; il cricchetto `mascotte_novita` controlla NOVITA più l'archivio e fallisce oltre le 12 righe.
- Vale insieme alla regola dei menu e a quella dei tasti multifunzione, che chiedono già la voce in `ELENCO`.

⭐ Regola dei modelli Claude dell'utente (21/12/2026), vale sempre: quando esce una versione nuova dei modelli Claude che l'app usa (Opus, Sonnet, Haiku), l'app passa alla versione nuova appena possibile, senza altre conferme.
- **Artefatto:** chiede un livello (`modelTier`: Veloce, Standard, Avanzato in `src/su-richiesta/07-artefatto.ts`), mai un nome. Il modello dietro al livello lo aggiorna Claude. Vietato scriverci un id: legherebbe l'app a una versione che invecchia.
- **App con la chiave Claude:** gli id stanno solo in `MODELLI` di `src/su-richiesta/07-aiclaude.ts`, uno per famiglia. Si cambia quella riga (id, nome, prezzi); scelta salvata, revisore cieco e spesa lavorano per famiglia. `test/claude_chiave.py` fallisce se un id compare altrove.
- **Quando:** lo segnala l'utente (sua scelta, 21/12: niente controlli programmati). Alla segnalazione si aggiorna subito, anche se un blocco di voci è in corso.
- **Prima di cambiare:** id e prezzi dalla documentazione ufficiale, mai a memoria; guida di migrazione letta fino in fondo; un test rosso→verde per ogni differenza che tocca l'app.
- **Si chiede all'utente** solo se la versione nuova costa di più, toglie qualcosa che l'app usa o cambia le condizioni sui dati. Se no si aggiorna e glielo si dice. Restano i limiti dell'assetto overnight.
