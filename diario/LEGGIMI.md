# Diario di notte: regole

Richiesta dell'utente del 19/12/2026 alle 23:07: «trova un modo di tenere gli aggiornamenti scritti, locali e intercomunicanti tra le sessioni, nonostante i compattamenti, così da farmeli revisionare la mattina e metterli nell'handoff».

**È una regola ⭐ dell'utente (19/12/2026, 23:2xZ): «rendere il report nel diario durante la modalità overnight una regola».** In modalità overnight il diario è obbligatorio per tutte le sessioni. Testo per `AGENTS.md` pronto sul ramo `claude/regola-diario-notte` (32d02e1), da unire a main al mattino con l'ok dell'utente.

## Perché un ramo git e non Drive
- Su Drive non si può aggiungere in coda a un file: ogni modifica è rinomina più ricrea, e la notte del 19/12 due sessioni hanno prodotto copie con lo stesso nome («vecchio 19-12 s» e «u» doppie).
- Qui ogni sessione scrive **solo il proprio file**, quindi due sessioni non toccano mai lo stesso file. Lo script rifà fetch e reset prima di ogni riga e riprova il push fino a 6 volte.
- Il ramo è su GitHub: sopravvive ai compattamenti e ai container che si spengono. Tutte le sessioni A–D hanno il repo, e l'utente lo legge dal telefono.

## Regole (di notte; aggiornate alle 23:20Z dopo due permessi chiesti all'utente)
0. **Nessuna richiesta di permesso all'utente di notte.** Le due delle 23:10 e 23:12 erano rinomine su Google Drive (A e D). Il connettore Drive chiede l'ok per **ogni** modifica (regola del server, in qualunque modalità). Quindi di notte **nessuno strumento Drive**. Se un'azione chiederebbe un permesso, non si fa: si manda `bloccato` a B.
1. **Scrive solo B.** A, C, D, Codex e Gemini mandano a B con `send_message` righe nella forma `DIARIO <ruolo> <tipo>: testo` (più righe per messaggio vanno bene). B le trascrive subito nel file di quel ruolo (`diario/<notte>/<ruolo>.md`). Gli altri non spingono su questo ramo.
2. Tipi: `fatto`, `commit` (hash + ramo), `verifica` (comando + esito con numeri), `decisione` (cosa hai scelto al posto dell'utente e perché), `bloccato`, `domanda` (per l'utente al mattino), `stato`. Per lo scout: `bloccato` / `rallenta` / `fastidio`.
3. **Dopo un compattamento, o all'avvio, si rilegge per prima cosa il diario**, in sola lettura: `git fetch origin +refs/heads/claude/diario-notte:refs/remotes/origin/claude/diario-notte && git show origin/claude/diario-notte:diario/<notte>/<ruolo>.md`. B usa `bash diario/diario.sh leggi`. Il diario vale più del riassunto della conversazione.
4. Le assegnazioni di B passano da `send_message` e finiscono anche nel diario di B.
5. Il ramo **non si unisce mai a main**. Contiene solo `diario/`.

## La mattina
1. B fa `bash diario/diario.sh leggi` e prepara `diario/AAAA-MM-GG/RIEPILOGO.md` con: fatto, commit, verifiche, decisioni da confermare, domande, bloccati, merge in attesa di ok.
2. L'utente lo rivede (su GitHub: ramo `claude/diario-notte`, cartella `diario/`) e approva, corregge o boccia una voce alla volta.
3. Solo le voci approvate vanno da B nell'handoff e nella bacheca su Drive. Il diario resta come storico.
