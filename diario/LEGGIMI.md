# Diario di notte: regole

Richiesta dell'utente del 19/12/2026 alle 23:07: «trova un modo di tenere gli aggiornamenti scritti, locali e intercomunicanti tra le sessioni, nonostante i compattamenti, così da farmeli revisionare la mattina e metterli nell'handoff».

## Perché un ramo git e non Drive
- Su Drive non si può aggiungere in coda a un file: ogni modifica è rinomina più ricrea, e la notte del 19/12 due sessioni hanno prodotto copie con lo stesso nome («vecchio 19-12 s» e «u» doppie).
- Qui ogni sessione scrive **solo il proprio file**, quindi due sessioni non toccano mai lo stesso file. Lo script rifà fetch e reset prima di ogni riga e riprova il push fino a 6 volte.
- Il ramo è su GitHub: sopravvive ai compattamenti e ai container che si spengono. Tutte le sessioni A–D hanno il repo, e l'utente lo legge dal telefono.

## Regole (di notte valgono per A, B, C, D, Codex, Gemini)
1. **Una riga per ogni evento, subito**, prima di rispondere o di passare oltre: `bash diario/diario.sh A commit "B2: abc1234 su claude/fervent-rubin-eg8l0r, test X 12/12"`.
2. I tipi sono: `fatto`, `commit` (hash + ramo), `verifica` (comando + esito con numeri), `decisione` (cosa hai scelto al posto dell'utente e perché), `bloccato`, `domanda` (per l'utente al mattino), `stato`.
3. **Dopo un compattamento, o all'avvio, si legge per prima cosa** `bash diario/diario.sh leggi`. Il diario vale più del riassunto della conversazione.
4. **Di notte non si scrive su Drive**: né handoff né bacheca RUOLI. Le assegnazioni di B passano da `send_message` e finiscono anche nel diario di B.
5. Il ramo **non si unisce mai a main**. Contiene solo `diario/`.

## La mattina
1. B fa `bash diario/diario.sh leggi` e prepara `diario/AAAA-MM-GG/RIEPILOGO.md` con: fatto, commit, verifiche, decisioni da confermare, domande, bloccati, merge in attesa di ok.
2. L'utente lo rivede (su GitHub: ramo `claude/diario-notte`, cartella `diario/`) e approva, corregge o boccia una voce alla volta.
3. Solo le voci approvate vanno da B nell'handoff e nella bacheca su Drive. Il diario resta come storico.

## Uso da un'altra sessione
```
cd /home/user/il-mio-calendario
git fetch origin +refs/heads/claude/diario-notte:refs/remotes/origin/claude/diario-notte
git show origin/claude/diario-notte:diario/diario.sh > /tmp/diario.sh
bash /tmp/diario.sh C stato "letto il diario, riprendo dalla voce avvisi"
bash /tmp/diario.sh leggi
```
Se il clone non sta in `/home/user/il-mio-calendario`: `REPO=/percorso bash /tmp/diario.sh …`.
