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

## ⭐ Lista unica dei lavori (utente, 23/12/2026)
`diario/DA-FARE.md` è la lista di tutto ciò che è da fare, da verificare o in attesa. La scrive solo B; tutte le sessioni la leggono all'avvio e dopo un compattamento, prima del diario del giorno.
- Un problema nato da una cosa appena messa online si mette **subito sotto quella cosa**, prima del lavoro seguente. Poi il sistema si blinda (regola qui sotto).
- Chi trova un problema lo manda a B con: a quale numero si lega, gravità, caso minimo. B lo innesta nello stesso momento.
- B aggiorna la lista a ogni messa online, a ogni verdetto di D e a ogni richiesta dell'utente. La copia breve nell'handoff (§2) si riallinea di giorno.

## ⭐ Notte 2→3/1/2027 (utente, 2/1 circa 15:25Z)
- **Circa 19:00Z, utente: «se serve fare una pubblicazione avvertimi che la pubblichiamo».** Quindi la versione urgente si può proporre anche stasera: appena CI verde e sì di D, B avvisa e chiede il sì per QUELLA testa. Non è un permesso in bianco.
- **17:15Z circa, utente: quattro proposte prioritarie (N193-N196 in DA-FARE), poi «adesso overnight».** Regole invariate: nessuna uscita stanotte; G su N196 e schizzi, C sulla regola di N194.
Parole dell'utente: «overnight mode». Valgono le otto regole della notte 25→26/12 e questi confini:
1. **Una sola uscita, già autorizzata:** 777ff10b su main, sito e app dentro Claude. L'utente ha detto sì a QUESTA versione il 2/1 alle 14:39Z («sì, se i test sono verdi metti online»), prima di attivare la notte e a condizioni scritte: CI tutta verde e sì di D. Se una manca, non esce e NON si sostituisce con un'altra testa. Nessun altro merge su main e nessun'altra messa online (AGENTS.md).
2. **Lavori, tutti in locale:** D verdetto, controllo online, poi prova generale dei giorni 3-11 gennaio; A N141 (ore allargate perse al ricalcolo), rosso prima e patch, decide l'utente al mattino; E N151.c e quiz a tempo in WebKit. F simulazione «studente sotto esame» (N155) e C simulazione «studente revisore» (N156), chieste dall'utente alle 15:30Z circa; C si interrompe se 777ff10b è rossa. G ferma.
3. **Drive:** nessuna scrittura. **AI vera:** nessuna chiamata. Nessun ramo nuovo su GitHub, mai --no-verify, mai force.
4. Testi nuovi: brevi, li propone chi lavora, in TESTI-DELLA-NOTTE.md; l'utente li vede prima di ogni uscita.
5. Niente domande all'utente; i dubbi a B. Messaggi corti: numeri e decisioni. Chi finisce si ferma.

## ⭐ Notte 1→2/1/2027 (utente, 1/1 21:59Z)
Parole dell'utente: «ok continua in overnight solito assetto». Valgono le otto regole della notte 25→26/12 e questi confini:
1. **Nessun merge su main e nessuna messa online stanotte** (AGENTS.md). L'uscita dei quiz ha già il sì dell'utente, con test tutti verdi e sì di D: si prepara tutto stanotte, esce il 2/1 staccata dalla scala.
2. **Lavori:** C unione dei quiz su 2bcf17f7, pre-push e spinta sul SUO ramo quando la CI di 2a4d14a9 è verde; D online della scala, poi testa unita; E pronta per un rosso; G resti dei dati rovinati (N136, N138) in locale; A N128 in locale e progetto N129 senza codice; F mappa N94 nel tetto di token.
3. **Drive:** nessuna scrittura. **AI vera:** nessuna chiamata. Nessun ramo nuovo su GitHub, mai --no-verify, mai force.
4. Testi nuovi: brevi, li decide B, in TESTI-DELLA-NOTTE.md. Ciò che l'utente ha già visto non si cambia.
5. Niente domande all'utente; i dubbi a B. Messaggi corti: numeri e decisioni. Chi finisce si ferma.

## ⭐ Notte 1/1/2027 (utente, 1/1 00:52Z)
Parole dell'utente: «bene attiviamo overnight solito assetto». Valgono le otto regole della notte 25→26/12 e i confini qui sotto:
1. **CORRETTO alle 00:55Z, su obiezione giusta di D: stanotte NESSUNA messa online e nessun merge su main.** AGENTS.md, «Limiti che restano anche di notte», lo vieta, e le parole dell'utente di stanotte non lo sbloccano: il nulla osta scritto è del 24/12 (23:22Z) e valeva per i lavori in corso quel giorno; i sì a N93 e N91 valgono per i testi. La prima versione di questo punto l'aveva scritta B interpretando «solito assetto». Di notte si prepara tutto: N93 (4ab01806) e, sopra, N91 + N95 uniti, ognuna con CI e verdetto di D. Al mattino un solo sì dell'utente e si parte.
2. **Restano fuori, serve l'utente:** N92 scala L1-L4 (prova sull'iPad e testi), N85 figure grandi e N90 unita a lei (prova sull'iPad), N79 (giro vero dalle 11:40Z), N94 (schizzo), tutto ciò che è dopo l'11/01. Nessuna chiamata vera a Claude.
3. **Drive:** nessuna scrittura stanotte (stesso limite di AGENTS.md).
4. Testi nuovi: brevi, li decide B, elencati in TESTI-DELLA-NOTTE.md.
5. Ogni sessione manda a B una riga «DIARIO <ruolo> <tipo>: testo» a ogni passo e legge il diario prima di cominciare.

## ⭐ Notte 26→27/12/2026 (utente, 26/12 22:50Z)
Parole dell'utente: «si da adesso overnight mode con il solito assetto nessuna conferma da parte mia e libero arbitrio su alzare tetti e modifiche drive con il backup per quelle rischiose».
Valgono le otto regole della notte 25→26/12 qui sotto, con questi confini:
1. **Messa online:** B pubblica l'uscita 2 (R44, R46, R47, R49, R50, frasi già approvate, test di R48) SOLO con test completi verdi su quel commit, sì di D sulla testa unita, libro_altrove spiegato e pacchetto identico. Un NO di D o un rosso non spiegato la ferma, e si dice al mattino. R50 esce solo con WebKit verde.
2. **Restano fuori:** N59 (solo ramo di G), R51 e tutto ciò che è fissato a dopo l'11/01.
3. **Drive dell'utente:** lo tocca solo B, mai cancellare, copia prima di ogni modifica. Le prove usano un Drive finto.
4. Testi nuovi: li decide B, brevi e veri, e si elencano al mattino in TESTI-DELLA-NOTTE.md.

## ⭐ Notte 25→26/12/2026 (utente, 25/12 sera): regole in più
Parole dell'utente: «da adesso overnight mode… non farmi approvare niente, non chiedermi se una cosa mi va bene. Ogni cosa che fai e che comunichi agli altri, mettila sul diario e dì agli altri di leggere il diario, così ogni passo che viene fatto viene rapportato nel diario per ogni sessione. Hai il permesso di alzare i tetti, di armeggiare su Drive, a meno che la cosa non possa potenzialmente nuocere all'integrità dei miei file, o in caso fai un backup… Durante la notte fai il più possibile. Entro il 28 cerchiamo di finire quello che ci siamo stabiliti.»
1. **Nessuna domanda all'utente.** Un dubbio va a B; B decide, lo scrive qui e lo dice al mattino.
2. **Diario passo per passo, per ogni sessione:** cartella `diario/2026-12-25/<ruolo>.md` fino alle 00:01Z del 26/12, poi `diario/2026-12-26/<ruolo>.md`. Ogni sessione manda a B righe `DIARIO <ruolo> <tipo>: testo` a ogni passo (inizio, commit, prova, esito, blocco); B le trascrive. B scrive nel suo file anche quello che comunica agli altri.
3. **Tutti leggono il diario** prima di cominciare un compito e dopo un compattamento: `git fetch origin +refs/heads/claude/diario-notte:refs/remotes/origin/claude/diario-notte`, poi `git show origin/claude/diario-notte:diario/2026-12-25/B.md` e `diario/DA-FARE.md`.
4. **Messa online:** B pubblica le voci già in lista (foto; 26; 27) con test completi verdi, sì di D e pacchetto identico. Un NO di D o un rosso non spiegato ferma l'uscita. Restano fuori N59 e tutto ciò che è fissato a dopo l'11/01.
5. **Testi nuovi:** li decide B, brevi e veri, e si elencano al mattino.
6. **Tetti:** si alzano se serve, il minimo, col motivo in CONSTRAINTS.md; prima si prova ad accorciare. Decide B.
7. **Drive dell'utente:** solo B; mai cancellare; prima di modificare un file si fa una copia e si controlla. Le prove usano sempre un Drive finto.
8. Non cambiano: niente `--no-verify`, niente force-push, niente test allentati o ripetuti finché sono verdi, niente rami nuovi.

## ⭐ Dall'errore al sistema (regola dell'utente, 23/12/2026; vale di giorno e di notte)
Un errore in una funzione obbliga a rivedere **tutto il sistema a cui appartiene**, non solo il punto segnalato. Nasce da «Ricalcola»: la segnalazione era una, le opzioni sbagliate di più.
1. **Prima l'urgenza.** Se all'utente quella funzione serve subito, si corregge quell'errore e si porta online da solo, con D, CI verde e il suo ok. La revisione non lo trattiene.
2. **Subito dopo, la revisione completa.** B la mette in coda nello stesso momento in cui assegna la correzione: non resta un «poi». Si scrive l'elenco di **ogni** funzione, opzione, pulsante e stato del sistema, e delle combinazioni che si influenzano (più piani, più dispositivi, senza rete, valori limite, app riaperta, PWA e artefatto).
3. **Una prova per ogni voce.** Ogni voce ha un esito: `verificata` (con la prova), `errore` (con il caso minimo) o `limite` (scritto in MANUTENZIONE). «Mai provata» è un esito valido, ma non chiude la revisione. D cerca gli errori senza partire dalle conclusioni di chi ha scritto il codice.
4. **Ogni errore trovato** si corregge con un test rosso prima e verde dopo. Se la stessa causa può stare altrove, si cerca in tutto il codice.
5. **Chiusura.** Il sistema è blindato solo quando nessuna voce è `errore` o «mai provata». La tabella (voce, prova, esito) va nel diario e il riassunto all'utente.
6. **Di notte** revisione, correzioni e test sul ramo si fanno; la messa online aspetta il sì dell'utente.

## La mattina
1. B fa `bash diario/diario.sh leggi` e prepara `diario/AAAA-MM-GG/RIEPILOGO.md` con: fatto, commit, verifiche, decisioni da confermare, domande, bloccati, merge in attesa di ok.
2. L'utente lo rivede (su GitHub: ramo `claude/diario-notte`, cartella `diario/`) e approva, corregge o boccia una voce alla volta.
3. Solo le voci approvate vanno da B nell'handoff e nella bacheca su Drive. Il diario resta come storico.

**27/12, 09:44Z: l'utente è tornato («eccomi dammi il resoconto»). La modalità notte è finita: per pubblicare serve di nuovo il suo sì esplicito.** Chiesti: uscita 2, uscita 3 (registrazioni), fine del quiz con cinque pulsanti.

**27/12, dopo le 09:52Z: UTENTE «continua», dopo «sì a tutte e tre, pubblica solo se è tutto verde».** Vale per: 1) uscita 2 su sito e app dentro Claude; 2) uscita 3 (registrazioni), dopo la 2; ognuna SOLO con CI tutta verde sull'hash esatto, sì di D e pacchetto identico; 3) fine del quiz con cinque pulsanti, sul ramo di G. Il layout nuovo resta fuori da main.

**27/12, circa 10:24Z, UTENTE: «si domani metti layout nuovo se tutto è verde».** Vale per il 28/12: layout nuovo (N59) su sito e app dentro Claude, SPENTO di partenza, solo con: CI tutta verde sull'hash esatto, sì di D sulle soglie A1-E, pacchetto identico, prova dell'utente sull'iPad andata bene. Oggi resta fuori da main.
