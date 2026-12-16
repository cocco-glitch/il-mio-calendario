# Scouting — Ponte PWA ⇄ artefatto, calendario e spegnimento di ntfy (15/12/2026)

Perimetro deciso dall'utente (15/12): tutte e 5 le parti; fuori solo il motore AI gratuito della PWA (`docs/rimandati/MOTORE-GRATUITO.md`). L'AI si usa solo nell'artefatto, con Claude.

## Domanda
Lo studente usa due posti. La **PWA** (offline, sul telefono) prepara i libri, il calendario e gli avvisi. L'**artefatto** (dentro Claude) è dove si studia con l'AI: quiz, flashcard, materiale. Il problema: i dati devono passare nei due sensi **senza doppioni e con pochi tocchi**, i libri grandi devono essere leggibili nell'artefatto e gli avvisi devono arrivare dal calendario invece che da ntfy.

**Criteri di «funziona»** (misurabili):
1. Un dato creato nella PWA compare nell'artefatto con lo stesso id. Dopo 3 giri andata e ritorno: 0 doppioni.
2. Un libro da 223 MB apre nell'artefatto una pagina qualsiasi in ≤ 15 s al primo accesso al suo blocco, e ≤ 2 s dentro un blocco già scaricato.
3. Un pacchetto dall'artefatto importato 2 volte nella PWA: la seconda volta «0 nuovi · 0 aggiornati · N già presenti».
4. Su iPhone ogni blocco di studio del piano compare nel Calendario e suona all'ora giusta, in 5 prove su 5.
5. Dopo lo spegnimento di ntfy non si perde nessun tipo di avviso: i 6 tipi della tabella della parte 5 hanno tutti un sostituto.

## Già nel progetto
Fatti verificati sul codice di `6976ca5`.

- **Dati della PWA su Drive.** `Calendario personale/dati/dati.json` è lo snapshot completo, con le lapidi (`src/06-drive.ts:377`).
  - Si sincronizza 3 s dopo ogni salvataggio, all'avvio e al ritorno sull'app (`:402-409`, `09-main.ts:450,466`).
  - Pesava 7,7 MB il 14/12, cioè il 77% del tetto di 10 MB del connettore (`docs/scouting/2026-12-14-fusione-artefatti.md:124`). Nessun controllo sulla dimensione.
- **Unione dei dati.** Ogni record ha `{id (UUID), type, updatedAt, deleted?}` (`02-db.ts:9-15`).
  - `Stato.unisci` fa vincere il dato esterno solo se ha `updatedAt` strettamente maggiore (`03-modello.ts:350-368`). Le lapidi impediscono le rinascite.
  - «Importa backup › Unisci» dice solo «N elementi aggiornati, X immagini su Y» (`su-richiesta/07-backup.ts:54`): **non distingue nuovi, aggiornati, già presenti e saltati**.
- **Testo dei libri su Drive.** Cartella `Testi`, file `testo-<idPDF>-<8hex>[.pN].json`, parti ≤ 9e6 byte (`su-richiesta/07-fontistudiodrive.ts:27-36`).
  - Quando il PDF non arriva, l'artefatto lo legge già al posto del PDF (`alPosto`). **Il meccanismo delle parti ≤ 9 MB esiste e si può riusare.**
- **Artefatto.**
  - Legge Drive solo con il connettore: `search_files`, `download_file_content`, `get_file_metadata`. Il contenuto arriva in base64; tutto ciò che non è una GET è rifiutato (`su-richiesta/07-artefatto.ts:292-355`).
  - **Non legge `dati.json`**: la sua sincronizzazione va alla Nuvola (`06-drive.ts:308`).
  - Calendar è spento (`06-gcal.ts:24`).
  - Claude si chiama con `claude.use('sample')`: al massimo 8 immagini, 250.000 byte (`07-artefatto.ts:58,129-182`).
  - Salva i dati nella Nuvola (`db`, 64 pacchi da 250.000 caratteri, `:216-278`).
- **Connettore Drive, schema verificato in questa sessione.** `download_file_content` accetta solo `fileId`, `exportMimeType` e `revisionId`: **niente Range**, quindi niente download parziale di un PDF [C, schema dello strumento].
  - `create_file` crea, ma **nessuno strumento riscrive il contenuto** di un file esistente (`docs/overnight/2026-12-15-notte.md:176-187`).
- **PDF.**
  - Cache `imc-pdf` con al massimo 10 file in ordine LRU (`07-studio.ts:395-459`).
  - pdf.js 3.11.174 apre il file intero, senza range (`07-testopdf.ts:38-42`).
  - **pdf-lib non c'è.** «Libro diviso» (U-036) riconosce le parti dal nome del file, ma l'app non spezza i PDF (`07-bibliotecaui.ts:53-77`).
- **Calendario — la parte 4 esiste già in buona parte** (la voce 102 dell'handoff era sbagliata).
  - Lo specchio copia eventi, task con ora e, **se è acceso `gcalStudio`, i blocchi del piano**: id stabile `hashHex('piano:'+pianoId+':'+k)`, ora e durata dal pianificatore, altrimenti tutto il giorno, popup a 0 minuti (`06-gcal.ts:124-148`).
  - Invia solo le differenze; i blocchi tolti dal piano vengono cancellati (`:150-154`). Nessun `colorId`.
  - Il pianificatore assegna l'orario dentro le finestre scelte (`07-pianificatore.ts:480-494`).
- **ntfy** (`06-notifiche.ts:68-143`) manda 6 tipi di avviso:
  - promemoria degli eventi;
  - task «Scade adesso»;
  - «Studio di oggi» alle 08:00, con il numero di ripassi;
  - «Ripasso prima di dormire» alle 21:30;
  - conto alla rovescia di esami e simulazioni a 7, 3 e 1 giorno;
  - «Spostato/Annullato».

  Tutto si calcola nel client; il server ntfy consegna in ritardo, entro una finestra di 72 h. Nessun avviso locale del sistema (né Notification API né push).
- **Doppioni possibili oggi (stessa cosa, id diverso):**
  - qualunque cosa creata a mano sia nella PWA sia nell'artefatto (UUID casuali);
  - lo stesso PDF, che ha id `locale-<sha256>` dal dispositivo e l'id di Drive da Drive (`07-bibliotecaui.ts:91`);
  - un quiz rigenerato sulle stesse pagine.

  L'id dei libri invece è deterministico, `lib-<materia>-<nome>` (`07-fontistudio.ts:12`).
- **Decisioni già prese:** una sorgente e due uscite; libri dal connettore in sola lettura; backup nella Nuvola (`docs/scouting/2026-12-14-pwa-artefatto-claude.md`, D1–D4 = a). Il ponte E era bloccato dai limiti di scrittura del connettore (notte del 15/12).

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| Anki (.apkg) | GUID per nota; aggiorna solo se la nota del file è più recente, conservando la pianificazione | Niente doppioni; scegli «sempre/mai/se più nuovo» | Salta **in silenzio** le note modificate qui dopo | docs.ankiweb.net/importing/packaged-decks.html [C]; forums.ankiweb.net/t/3192 [D] |
| Obsidian Sync | Testo unito con diff; altri file «vince il più recente»; dalla 1.9.7 «file di conflitto» | Nessuna perdita, a scelta | Testo duplicato nelle unioni automatiche | obsidian.md/help/sync/troubleshoot, 2025 [C] |
| Joplin | Mai unione automatica: copia locale in «Conflicts» | Sicuro | Lavoro manuale | joplinapp.org/help/apps/conflict [C] |
| Zotero (WebDAV) | Allegato = zip + `.prop` | Funziona con qualunque archivio | Download interrotti = guasto più segnalato | forums.zotero.org/discussion/92914 [D] |
| Motion | Task → Google Calendar in una sola direzione, entro ~10 min | Semplice, niente conflitti | Le modifiche fatte in Google non tornano | usemotion.com/help (all-things-google) [C] |
| Reclaim.ai | Calendario Google; abitudini con popup di 10 min; copie sincronizzate senza notifiche, per evitare doppi avvisi | Un avviso per blocco | Servizio a pagamento con server | help.reclaim.ai/…/6179615 [C] |
| Todoist | Un calendario Google per progetto, nei due sensi | Separazione chiara | Doppioni da gestire | todoist.com/help (calendar integration) [C] |
| Structured | Niente export verso altri calendari; import di Google da un solo dispositivo | Evita doppioni | Nessun calendario di sistema | help.structured.app 329730, 333506 [C] |

Principi local-first (Kleppmann et al., Onward! 2019): dato primario sul dispositivo; id stabili; si unisce senza perdere niente. I CRDT servono con più scrittori sullo stesso oggetto; **da noi ce n'è uno alla volta**, quindi basta «vince l'ultimo che scrive» con le lapidi [C/D].

## Cosa dice la ricerca
- **Intenzioni d'attuazione** (un «quando/dove» preciso): d = 0,65 su 94 test e circa 8.000 persone (Gollwitzer & Sheeran 2006) [A]. Un blocco nel calendario con un orario è un'intenzione d'attuazione.
- **Nello studio reale l'effetto si riduce:**
  - +29% di completamento con i prompt di pianificazione in 3 corsi HarvardX (Yeomans & Reich 2017) [B], ma solo 1 corso su 4 nelle repliche [B];
  - su 250.000 studenti, più partecipazione nelle prime settimane ma nessun aumento del completamento (Kizilcec et al., PNAS 2020) [B];
  - in tre università, effetti nulli e precisi su crediti e voti (Oreopoulos et al., NBER w25036) [B].
- **Promemoria:**
  - RR 1,27 (IC95% 1,01–1,60) sull'uso; effetto «borderline» con molta eterogeneità (Alkhaldi et al., JMIR 2016) [A];
  - una notifica moltiplica per circa 3,5 l'apertura dell'app nell'ora successiva, senza assuefazione in 30 giorni (Drink Less, JMIR mHealth 2023) [B];
  - i promemoria personalizzati sono legati a una migliore aderenza (Jakob et al., JMIR 2022) [A].
- **Costo delle notifiche:** una settimana con gli avvisi attivi aumenta disattenzione e iperattività rispetto a una settimana senza (221 studenti, Kushlev et al., CHI 2016) [B]. Indicazione: **un solo canale, un avviso per blocco**.
- **ntfy.sh:** «topic names are public» e il nome del topic fa da password; i messaggi restano in cache 12 h; topic e IP finiscono nei log (docs.ntfy.sh/privacy) [C]. Nessuna cifratura end-to-end documentata [?].
- **Google Calendar su iPhone (CalDAV):**
  - si sincronizzano solo i calendari spuntati in google.com/calendar/syncselect; le email di notifica non arrivano (support.google.com/calendar/answer/99358) [C];
  - gli avvisi popup di Google su iOS sono **incerti**: doppi con quelli predefiniti di iOS, oppure assenti [D];
  - l'aggiornamento è automatico o ogni 15/30/60 min, spesso solo all'apertura dell'app [D].
  - **I feed .ics sottoscritti** su iOS tolgono gli avvisi di base e si aggiornano quando decide iOS [D]: non servono per i promemoria.
- **PDF a pezzi:**
  - il Range di Drive esiste nell'API (developers.google.com/workspace/drive/api/guides/manage-downloads) [C], ma il connettore non lo espone [C, schema];
  - `copyPages` di pdf-lib evita i doppioni dentro **un** documento, ma tra pezzi diversi i font e le immagini condivise si ricopiano in ogni pezzo [C/D]. Il sovraccarico con `copyPages` non è misurato [?]: si misura sui libri veri.

**Lezioncina (validità esterna).** Un effetto grande in laboratorio (d = 0,65) non si trasferisce intero sul campo. Le persone sono diverse, l'intervento è più debole e l'esito misurato è diverso (completamento, non intenzione). Per questo i trial sul campo (Kizilcec, Oreopoulos) pesano di più per noi, anche se sono [B] e la meta-analisi è [A]: rispondono alla nostra domanda. Conclusione onesta: i blocchi nel calendario aiutano a **cominciare** a studiare; sui voti non c'è prova.

## Valutazione
Le ore sono stimate con il ritmo reale di questo progetto (voce 101: circa ⅓ delle stime degli scouting precedenti). Costo in $ = sessione Claude Code, non token dell'app.

| Parte | Opzione | Efficacia [livello] | Costo | Peso | Rischi |
|---|---|---|---|---|---|
| 1 Dati PWA → artefatto | **a. La PWA scrive `ponte/dati.pN.json` (parti ≤ 9 MB, stesso divisore del testo salvato) solo quando cambia, al massimo ogni 10 min; l'artefatto le legge all'apertura e con «Aggiorna dalla PWA»; `Stato.unisci`** | Stessi id → 0 doppioni [C, codice] | 1,5–2 h, 5–7 $ | +1–2 KB nel chunk drive | Sopra i 9 MB servono più download (≈ 1–2 s ciascuno [?]) |
| | b. L'artefatto legge direttamente `dati.json` | Uguale | 0,5 h | 0 | Si rompe oltre i 10 MB (oggi siamo al 77%) |
| 2 PDF grandi | **a. Misura prima: la PWA divide con pdf-lib in pezzi ≤ 8 MB ai confini di pagina; lettore a blocchi nell'artefatto (pezzo della pagina, precarico del successivo, 2–3 pezzi in memoria)** | Pagine vere con figure; l'AI vede le figure (fino a 8 immagini) [C] | 4–6 h, 15–25 $ | pdf-lib ≈ 200 KB in un chunk a richiesta [?] | Sovraccarico dei font sconosciuto [?]; 223 MB in memoria su iPhone (dividere da PC) |
| | b. Testo salvato (c'è già) + immagini solo delle pagine con figure, renderizzate da pdf.js nella PWA | Figure sì, testo non impaginato | 3–4 h | 0 dipendenze nuove | Riconoscere le «pagine con figure» è euristico; molti file |
| | c. Solo testo (com'è oggi) | Niente figure | 0 | 0 | Grafici e tabelle illeggibili |
| 3 Pacchetto artefatto → PWA | **a. L'artefatto crea su Drive `ponte/da-claude-<data-ora>.json` con i soli record cambiati dall'ultimo invio; la PWA importa i file nuovi (`Stato.unisci`) e segna quelli già letti** | Stessi id + «vince il più recente» = Anki [C] | 2–3 h, 7–10 $ | +2 KB | `create_file` dall'artefatto non verificato [?]; i file si accumulano (la PWA non può cancellarli, sono piccoli) |
| | b. «Scarica pacchetto» nell'artefatto → «Importa» nella PWA | Uguale | 1–1,5 h | 0 | 4–6 tocchi a ogni giro |
| | c. Nuvola | — | — | — | La PWA non la può leggere: scartata |
| 4 Calendario | **Accendere `gcalStudio`; aggiungere eventi tutto il giorno «Ripassi: N (~min)» ed «Esame tra N giorni»; `colorId` per materia; guida iPhone (syncselect + avvisi)** | Intenzioni d'attuazione [A], sul campo piccolo [B] | 1,5–2 h, 5–7 $ | +1 KB | Avvisi Google su iOS incerti [D] → prova sull'iPhone vero prima di spegnere ntfy |
| 5 Spegnere ntfy | **Dopo la prova iPhone: sostituti nel calendario (tabella sotto), interruttore ntfy spento e tolto dall'interfaccia, codice rimosso alla fine** | Un canale solo [B]; privacy migliore [C] | 1 h, 3–4 $ | −3–5 KB | Avvisi persi se la prova iPhone non passa |

**Sostituti di ntfy nel calendario (parte 5):**
| Avviso di ntfy | Sostituto | Promemoria |
|---|---|---|
| Promemoria degli eventi | Gli eventi sono già nello specchio con i loro promemoria | invariato |
| Task «Scade adesso» | Task con ora già nello specchio | popup 0 (c'è) |
| «Studio di oggi» 08:00 con N ripassi | Blocchi del piano con orario + evento tutto il giorno «Ripassi: N (~min)» | popup sul primo blocco |
| «Ripasso prima di dormire» 21:30 | Evento di 10 min alle 21:30 (solo nei giorni con ripassi dovuti) | popup 0 |
| Conto alla rovescia di esami e simulazioni (7/3/1 giorni) | L'evento dell'esame con 3 promemoria: 10080, 4320 e 1440 min | ≤ 5 promemoria per evento [C] |
| «Spostato/Annullato» | L'evento stesso si sposta o sparisce nel calendario | — |

## Proposta di fusione
- **Dagli altri:**
  - da **Anki**: id stabile + «aggiorna se più nuovo», ma **dicendolo** (nuovi · aggiornati · già presenti · saltati perché modificati qui dopo), mai in silenzio;
  - da **Motion e Reclaim**: calendario dedicato, una sola direzione (app → Google), un avviso per blocco;
  - da **RFC 5545**: UID stabile (lo specchio lo fa già).
- **Scartato:**
  - feed `.ics` sottoscritto: iOS toglie gli avvisi;
  - CRDT: uno scrittore alla volta, basta «vince l'ultimo»;
  - Range: il connettore non lo espone;
  - Nuvola come ponte verso la PWA: la PWA non la legge.
- **Nostro:**
  - **un solo formato di pacchetto per i due sensi**, fatto di record dell'app come nel backup, quindi un solo import (`Stato.unisci`) con il riepilogo nuovo;
  - **un solo divisore in parti ≤ 9 MB**, quello del testo salvato, riusato per i dati e per i PDF;
  - per i PDF doppi (`locale-sha` contro id di Drive): l'abbinamento per impronta (`imcHash`) prima dell'unione.

## Piano e tattiche
0. **Prove a costo quasi zero, prima del codice.** Servono il tuo ok e il tuo iPhone.
   - **0a.** L'artefatto crea un file di prova su Drive con `create_file` (1 KB, poi 5 MB). Si misura se va e quanto pesa al massimo. Senza, la parte 3 va con l'opzione b.
   - **0b.** Sul tuo iPhone: account Google aggiunto, calendario «Il mio calendario – app» spuntato, un evento con popup a 10 min. Arriva la notifica? Una volta sola? In 5 prove su 5?
   - **0c.** pdf-lib su 2 libri veri (il più grande e uno con molte figure), da PC, in pezzi da 8 MB. Si misurano sovraccarico totale, numero di pezzi e tempo. Si decide tra 2a e 2b.
1. **Parte 1 (E):** scrittore `ponte/dati.pN.json` + lettore nell'artefatto + «Aggiorna dalla PWA».
   - Test con mock del connettore: 3 giri senza doppioni, lapidi rispettate, parti > 9 MB.
   - Chromium a 360 px nella PWA e in dist-artefatto.
2. **Parte 3:** pacchetto incrementale artefatto → PWA (opzione a o b secondo 0a) + **riepilogo a 4 numeri anche in «Importa backup»** (allineamento).
   - Test: reimport = 0 nuovi; record modificato qui dopo = «saltato» e mostrato.
3. **Parte 4:** eventi «Ripassi» ed «Esame tra N giorni», `colorId` per materia, guida iPhone nell'`ELENCO` degli aiuti.
   - Test sul corpo delle chiamate (mock dell'API Calendar): id stabili, niente reinvii.
4. **Parte 5:** sostituti di ntfy; ntfy spento solo se 0b è passata 5 su 5; interfaccia e codice di ntfy tolti in un secondo commit.
5. **Parte 2:** divisione dei PDF + lettore a blocchi (o 2b), dopo 0c.
   - Test: libro finto da 30 MB in 4 pezzi, salto di pagina, precarico, LRU.

Le parti 1→3 sono in sequenza (il pacchetto presuppone gli stessi id). Le parti 4, 5 e 2 sono indipendenti. Totale stimato: **11–15 h, 40–60 $** di sessione. Le prove 0a e 0b richiedono 15 minuti di tuo tempo.

## Decisioni per l'utente
1. **Prove 0a e 0b:** ok a creare 2 file di prova su Drive dall'artefatto, che restano da cancellare a mano, e a fare la prova di 5 minuti sull'iPhone? *Consigliato: sì, perché decidono le parti 3 e 5.*
2. **Parte 3:** file su Drive dall'artefatto (a, pochi tocchi, file che si accumulano) o download e import manuale (b)? *Consigliato: a, con b come ripiego automatico se 0a fallisce.*
3. **Parte 2:** PDF divisi (a, dopo la misura 0c), immagini delle pagine con figure (b) o solo testo (c)? *Consigliato: a, se il sovraccarico misurato è ≤ 30%; altrimenti b.*
4. **Parte 5:** ntfy spento e **tolto** dall'app dopo la prova iPhone, oppure lasciato come opzione? *Consigliato: tolto. Un canale solo [B], privacy migliore [C], niente doppioni (regola ⭐).*
5. **Ordine:** 0 → 1 → 3 → 4 → 5 → 2? *Consigliato così: il PDF a blocchi è il pezzo più grande e dipende da una misura.*

## Fonti
- Anki: https://docs.ankiweb.net/importing/packaged-decks.html · https://docs.ankiweb.net/importing/text-files.html · https://forums.ankiweb.net/t/notes-skipped-even-though-note-id-differs/3192
- Obsidian: https://obsidian.md/help/sync/troubleshoot · Joplin: https://joplinapp.org/help/apps/conflict · Zotero: https://forums.zotero.org/discussion/92914/sync-attachment-with-webdav
- Kleppmann et al. 2019, Local-first software: https://inkandswitch.com/local-first/ (doi:10.1145/3359591.3359737)
- Google Drive download e Range: https://developers.google.com/workspace/drive/api/guides/manage-downloads
- pdf.js API: https://mozilla.github.io/pdf.js/api/draft/api.js.html · pdf-lib: https://raw.githubusercontent.com/Hopding/pdf-lib/HEAD/docs/MIGRATION.md
- RFC 5545: https://www.rfc-editor.org/rfc/rfc5545.txt · iTIP: https://devguide.calconnect.org/itip/introduction/
- Google Calendar API: https://developers.google.com/workspace/calendar/api/v3/reference/events · quote: https://developers.google.com/workspace/calendar/api/guides/quotas
- Google Calendar su Apple: https://support.google.com/calendar/answer/99358 · https://support.google.com/calendar/thread/13679079 · https://discussions.apple.com/thread/254734881
- Feed .ics su iOS: https://www.techrepublic.com/article/how-to-subscribe-to-and-manage-public-calendars-in-ios-15/ · https://developer.apple.com/forums/thread/663160
- Reclaim: https://help.reclaim.ai/en/articles/6179615-manage-notifications-for-reclaim-events · Motion: https://www.usemotion.com/help/time-management/all-things-calendars/reference-all-things-calendars/all-things-google · Todoist: https://www.todoist.com/help/todoist/integrations/use-the-calendar-integration-rCqwLCt3G · Structured: https://help.structured.app/en/articles/329730
- Gollwitzer & Sheeran 2006: https://www.socmot.uni-konstanz.de/publications/implementation-intentions-and-goal-achievement-meta-analysis-effects-and-processes
- Yeomans & Reich 2017: https://dspace.mit.edu/handle/1721.1/137973 · Kizilcec et al. 2020: https://pmc.ncbi.nlm.nih.gov/articles/PMC7334459 · Oreopoulos et al.: https://www.nber.org/papers/w25036.pdf
- Alkhaldi et al. 2016: https://pmc.ncbi.nlm.nih.gov/articles/PMC4723726 · Drink Less 2023: https://mhealth.jmir.org/2023/1/e38342 · Jakob et al. 2022: https://jmir.org/2022/5/e35371
- Kushlev et al. 2016: https://www.interruptions.net/literature/Kushlev-CHI16.pdf
- ntfy: https://docs.ntfy.sh/privacy/ · https://docs.ntfy.sh/publish/

## Decisioni prese (15/12/2026)
Tutte le opzioni consigliate:
1. prove 0a e 0b autorizzate;
2. parte 3: file su Drive dall'artefatto, con ripiego su scarica/importa se 0a fallisce;
3. parte 2: PDF divisi con pdf-lib, se la misura 0c dà un sovraccarico ≤ 30% (altrimenti immagini delle pagine con figure);
4. parte 5: ntfy spento e tolto, dopo che la prova 0b passa 5 volte su 5;
5. ordine: 0 → 1 → 3 → 4 → 5 → 2.

Prova 0a: artefatto privato «Prova scrittura su Drive» (slug `94546d6a-7a6c-42a5-a0a9-9b4acfc3502a`, mcp Google Drive: `create_file`, `trash_file`). Due pulsanti: 1 KB e 5 MB, con il tempo; un terzo pulsante sposta i file nel cestino. Esito: da registrare.

## Esito parte 1 (15/12/2026, commit `7c60f34`)
- `src/su-richiesta/07-ponte.ts` (chunk `fonti-drive.js`, 3.920/6.144 B gzip): la PWA scrive `Calendario personale/ponte/dati.p1.json … dati.pN.json` dopo ogni sync riuscita, solo se l'impronta SHA-256 dei record è cambiata e al massimo ogni 10 minuti (poi riprova da sola finché l'app è aperta). Divisore unico: `FontiStudioDrive.dividi`, reso generico. Prima parte scritta per ultima; una `serie` per scrittura.
- L'artefatto legge il ponte dal connettore all'apertura (dopo la Nuvola, senza riscaricare una prima parte già letta) e con «Aggiorna dalla PWA» (scheda Google Drive, riga sua a 360 px); `Stato.unisci`, poi copia nella Nuvola. Parti di due scritture diverse: un nuovo tentativo, poi errore spiegato senza unire a metà.
- Prove: `node test/ponte.mjs` 13/13 (3 giri, lapidi, 20 MB in 3 parti, parti miste); `test/ponte_dati.py` in Chromium a 360 px nelle due build, con lo Stato vero (TUTTO OK).
- Limiti noti: le parti in più di una scrittura più grande restano su Drive (mai eliminare; non si leggono); su iPhone il riprova a 10 minuti non parte con l'app in sottofondo (si scrive alla riapertura); serve la PWA pubblicata con questo commit.


## Esito parte 3 + L7 (16/12/2026)
- Fatto: artefatto → PWA con file `claude.<serie>.pN.json` nella cartella `ponte/` (create_file del connettore, che crea ma non riscrive: per questo un file nuovo per invio), unione nella PWA alla sync e spostamento in `_cestino app`. L7: lezioni salvate leggibili nella PWA senza il PDF.
- Prova 0a: su Drive c'è `imc-prova-ponte-1KB-…json` (1.024 B, 15/12): create_file dall'artefatto funziona a 1 KB. La prova a 5 MB non risulta eseguita: il limite reale di create_file per parti fino a 9 MB resta da provare (artefatto della prova 94546d6a).
- Test: Ponte 24/24 (era 17/17; rosso 17/24 col codice vecchio; mutazioni: filtro della base → 7 rossi, niente spostamento → 2 rossi), `ponte_dati` H in Chromium a 360 px.
