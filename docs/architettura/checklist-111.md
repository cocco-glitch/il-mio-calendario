# Checklist di ingegneria — 111 concetti applicati a «Il mio calendario» (05/12/2026)

Origine: elenco portato dall'utente (video sullo sviluppo di app). Scopo: sviluppo lineare, senza sorprese.
Da consultare **prima di ogni strumento nuovo o fix** insieme alla regola di allineamento di `AGENTS.md`.

## Premessa: che tipo di app siamo
- PWA **solo client**, su GitHub Pages: nessun server nostro, nessun database server.
- I «server» sono esterni: fornitori AI (Groq, Gemini, xkiro, Cohere, Requesty; Mistral ritirato il 05/12), Google Drive e Calendar.
- Dati sul dispositivo: `localStorage`, IndexedDB (coda quiz), Cache Storage (service worker, PDF).
- Quindi molti concetti da backend (Kubernetes, sharding…) **non si applicano** (⚪). Dove esiste un equivalente nel browser, è indicato.

Legenda: ✅ gestito · 🟡 parziale / da rafforzare · ❌ manca e serve · ⚪ non si applica a questa architettura.

## Tabella

| # | Concetto | Stato | Dove / equivalente nell'app |
|---|---|---|---|
| 1 | Rate Limiting | ✅ | `PROVIDER_FREE_QUOTAS` + guardia all'85% e lettura `x-ratelimit-*` (`src/07-ia.ts`) |
| 2 | Caching | ✅ | service worker `public/sw.js`; cache PDF `07-bibliotecaui.ts:98`, testo PDF `07-testopdf.ts:72`; elenco modelli 12 h `07-ia.ts:130` |
| 3 | Load Balancing | ✅ (dal 05/12) | turno pesato sulla quota residua × qualità² (E1, E3); anche un tentativo fallito paga il turno. **Prima mancava → causa di E1 ed E3** |
| 4 | Reverse Proxies | ⚪ | nessun server |
| 5 | API Gateways | ✅ | `src/07-ia.ts` è il gateway unico per tutte le chiamate AI |
| 6 | CI/CD | ✅ (dal 08/12) | dal 06/12 (R15, U-038) `.github/workflows/deploy-pages.yml` esegue suite Node, test `.mjs`, `test/cricchetti.mjs` e gli E2E Playwright in 4 gruppi paralleli (`GRUPPO=k/4 bash test/tutti.sh`): un rosso blocca il deploy; WebKit in un job a parte (accorgimento 1), bloccante dal 08/12 dopo 24 verdi di fila. Prima: solo la suite Node. 08/12: verde e «Pubblica» in tutte le run del 07–08/12 sul ramo e su main; installazione di Playwright, browser e .deb in cache (azione `.github/actions/playwright`, 16–28 s con «Need to get 0 B» invece di 3–12 min dal mirror apt) |
| 7 | Docker | ⚪ | — |
| 8 | Kubernetes | ⚪ | — |
| 9 | Service Discovery | ✅ | scoperta dei modelli via `/models` + `PATTERN`/`scegli` (`07-ia.ts:111`) |
| 10 | Circuit Breakers | ✅ (dal 05/12) | pause per modello/fornitore (`RM`, `RP`), chiave rifiutata (`NO`), 402 → pausa 6 h, fornitore sotto il budget di qualità → solo riserva; 07/12: un 503 che dichiara il sovraccarico («high demand») ferma 60 s solo quel modello, non il fornitore (`test/router_sovraccarico.py`) |
| 11 | Timeouts | ✅ | `TEMPI` primo byte / risposta / totale per fornitore (`07-ia.ts:141`) |
| 12 | Retries | ✅ | failover su altro fornitore con tetto di tentativi (E1); 07/12: il 503 di sovraccarico dichiarato non conta nel tetto (rifiuto prima dell'elaborazione, RFC 9110 §15.6.4), quindi si prova il modello seguente dello stesso fornitore; il 503 generico resta prudente |
| 13 | Exponential Backoff | 🟡 | runner: 30 s·2ⁿ fino a 15 min, 65 s dopo 429 (`07-codaquizrunner.ts:224`); **manca il jitter** |
| 14 | Idempotency | 🟡 | `prudente`/`consumoIncerto` + filtro doppioni del cervello; la vecchia «pausa incerta» era troppo prudente (E1) |
| 15 | Message Queues | ✅ | coda quiz persistente in IndexedDB con lease (`07-codaquiz.ts:164`) |
| 16 | Pub/Sub | 🟡 | ascoltatori interni (`notificaDiag`), eventi DOM |
| 17 | Event-Driven Architecture | 🟡 | ripresa della coda su eventi (avvio, visibilità: `07-codaquiz.ts:433`); manca un bus unico (`Eventi.emetti/ascolta`) e `BroadcastChannel` tra schede: due schede aperte si sovrascrivono (R4, U-048) |
| 18 | Distributed Transactions | ⚪ | equivalente: sincronizzazione dispositivo ↔ Drive |
| 19 | Saga Pattern | ⚪ | i lavori della coda hanno passi con stato, senza compensazioni |
| 20 | Dead Letter Queues | 🟡 | lavori `in_pausa`/`annullato` dopo il tetto: c'è lo stato, manca una vista «lavori falliti» con il motivo |
| 21 | Cron Jobs | 🟡 | niente server: i lavori ripartono all'apertura dell'app (`src/09-main.ts`) |
| 22 | WebSockets | ⚪ | — |
| 23 | Long Polling | ⚪ | — |
| 24 | Server-Sent Events | ⚪ | possibile in futuro per lo streaming delle risposte AI |
| 25 | Database Indexing | 🟡 | IndexedDB senza `createIndex`; va bene ai volumi attuali, da rivedere con l'archivio unico dei quiz |
| 26 | Query Optimization | 🟡 | non misurata |
| 27 | N+1 Queries | 🟡 | equivalente: letture una per una da `DB`; non misurate |
| 28 | Connection Pooling | ✅ | massimo 2 richieste in volo per fornitore (`slot`, `07-ia.ts`) |
| 29 | Read Replicas | ⚪ | — |
| 30 | Sharding | ⚪ | — |
| 31 | Partitioning | ⚪ | — |
| 32 | Replication | 🟡 | copia su Drive (`06-drive.ts`) |
| 33 | Leader Election | ✅ | una sola scheda lavora la coda: Web Lock + lease (`07-cattura.ts:128`, `07-codaquiz.ts`) |
| 34 | CAP Theorem | 🟡 | scelta implicita: disponibilità offline prima della coerenza con Drive |
| 35 | Eventual Consistency | ✅ | sincronizzazione Drive con `updatedAt` |
| 36 | Optimistic Locking | 🟡 | `updatedAt`, ultima scrittura vince: conflitti tra dispositivi non segnalati |
| 37 | Pessimistic Locking | ⚪ | — |
| 38 | Distributed Locks | ✅ | Web Locks tra schede + lease con scadenza |
| 39 | Race Conditions | 🟡 | protette coda e richieste in volo; **i test instabili in `tutti.sh` (fase4, quizsessione) indicano stato condiviso o tempi**. 08/12: `matrice` era una gara vera dell'app (pacchetti del sito in arrivo che ridisegnano mentre una scheda di Padronanza è aperta → richiusa), corretta con `data-chiave` e resa deterministica nel test con un cancello sui pacchetti; `profilo_studio` ancora senza causa (rilievo nel messaggio del test) |
| 40 | Deadlocks | ✅ | i lease scadono, nessun lock eterno |
| 41 | Memory Leaks | 🟡 | non monitorati (ascoltatori, `URL.createObjectURL`, PDF in memoria) |
| 42 | Garbage Collection | ⚪ | gestita dal browser |
| 43 | Thread Safety | ⚪ | JavaScript a thread singolo; worker di pdf.js isolato |
| 44 | Backpressure | ✅ | richieste in volo limitate + budget di caratteri per richiesta; lotto adattivo (05/12): dimezza dopo un lotto vuoto, risale di 1 ogni 2 utili, mai oltre 5 (`CodaQuizRunner.lottoAdattivo`) |
| 45 | Autoscaling | ⚪ | — |
| 46 | Horizontal Scaling | ⚪ | equivalente: più fornitori AI (pool) |
| 47 | Vertical Scaling | ⚪ | — |
| 48 | CDN | ✅ (dal 05/12) | GitHub Pages; pdf.js 3.11.174 servito dall'app (`public/lib`, sha512 verificato col registro npm), cache `imc-lib`; cdnjs fuori dalla CSP. Resta da CDN solo l'OCR (Tesseract da jsdelivr, caricato su richiesta per i PDF scansionati) |
| 49 | Edge Caching | ⚪ | — |
| 50 | Cache Invalidation | 🟡 (era ✅, smentito dall'audit, K-20) | chiave di cache per versione del service worker, controllata in CI (`__VERSIONE__`); ma versioni di app e chunk si mescolano prima di «Aggiorna» e un chunk mancante viene eseguito come HTML (K-09), `imc-testo-pdf` si svuota a ogni aggiornamento e l'elenco `FILE` è scritto a mano (U-049), i PDF di Drive non hanno versione (U-051), il controllo «stessa versione» non scatta mai (U-170). In R21 e R7 |
| 51 | Feature Flags | 🟡 | opzioni per dispositivo (`strictPrivacy`, modalità pilota) |
| 52 | Blue-Green Deployment | ⚪ | un solo sito statico |
| 53 | Canary Releases | ⚪ | — |
| 54 | Rolling Deployments | 🟡 | il service worker aggiorna al riavvio successivo |
| 55 | Rollbacks | 🟡 | `git revert` + nuovo deploy; nessuna procedura scritta |
| 56 | Health Checks | ✅ (dal 05/12) | pulsante «Prova» per fornitore + stato fornitori |
| 57 | Liveness & Readiness Probes | ⚪ | equivalente: stato «pronto / in pausa / chiave non valida» |
| 58 | Monitoring | 🟡 | riga di diagnostica solo per la sessione |
| 59 | Logging | ✅ (dal 06/12) | registro locale dei problemi tecnici e delle azioni (`src/01-registro.ts`, accorgimento 6): due anelli in localStorage, `console.error/warn` raccolti con le ripetizioni contate, «Problemi tecnici (N)» in Altro › I miei dati con Condividi/Copia/Scarica/Svuota; nessuna telemetria per scelta. Test `test/registro_errori.py`. Il testo precedente («niente registro persistente») era superato |
| 60 | Distributed Tracing | 🟡 | registro dei passaggi di failover (`passaggi`, `snapshotQuote`) |
| 61 | Metrics | ✅ (dal 05/12) | richieste per fornitore e domande valide per fornitore (`IA.qualita()`); 07/12: `MisuraQuiz` con token veri del fornitore, risposta, durata ed esito per motivo (token per domanda pronta) |
| 62 | Alerts | 🟡 | coda quiz: riga 🟡 «qualità sotto l'obiettivo» e unità in pausa con il motivo dopo 3 lotti a vuoto; nessuna notifica fuori dall'app |
| 63 | SLOs | ✅ (dal 05/12) | ≥ 90% delle domande scritte passano i controlli (`SLO_QUALITA`, `07-ia.ts`) |
| 64 | SLIs | ✅ (dal 05/12) | domande valide ÷ valutate, per fornitore e totale (`IA.sli()`), nella riga di diagnostica |
| 65 | Error Budgets | ✅ (dal 05/12) | con ≥ 8 domande e qualità < 30% il fornitore passa in riserva (soglia dalla riproduzione E3: deboli 20–35%, buoni 50–66% con revisore debole) |
| 66 | Observability | 🟡 | somma di 58–65 |
| 67 | Secrets Management | 🟡 | chiavi solo sul dispositivo e mai nei commit; copia su Drive (`chiave-ai.json`) |
| 68 | IAM | 🟡 | ambiti Google ridotti al minimo |
| 69 | OAuth | ✅ | Google Identity Services, token con scadenza (`06-drive.ts:106`) |
| 70 | JWT Rotation | ⚪ | equivalente: rinnovo del token Google a scadenza |
| 71 | TLS | ✅ | solo `https:` in CSP |
| 72 | Encryption at Rest | 🟡 | `localStorage` in chiaro (protetto dal sistema operativo del dispositivo) |
| 73 | Encryption in Transit | ✅ | HTTPS ovunque |
| 74 | WAF | ⚪ | — |
| 75 | DDoS Protection | ⚪ | GitHub Pages |
| 76 | CORS | ✅ | `connect-src` verificata da `test/csp.py`; CORS reale si misura con «Prova» |
| 77 | CSRF | ⚪ | niente sessioni server |
| 78 | SQL Injection | ⚪ | equivalente: **prompt injection** dai PDF nei prompt (🟡, da valutare) |
| 79 | XSS | 🟡 (era ✅, smentito dall'audit, K-20) | `esc` prima del markdown (`01-util.ts:97`), SVG ripuliti, 17 `innerHTML`; ma la CSP non ferma XSS né esfiltrazione (U-040), `svgSicuro` lascia passare `<style>` (U-126), URL `javascript:` e immagini traccianti nei contenuti importati (U-127); l'alt delle immagini che usciva dall'attributo è chiuso in v0.75 (U-001). In R6 |
| 80 | SSRF | ⚪ | — |
| 81 | Database Migrations | ✅ | es. SM-2 → FSRS alla prima risposta (`07-neuro.ts:92`) |
| 82 | Schema Versioning | 🟡 | `imc-ai-keys` v2, `imcpack-v1`; non uniforme |
| 83 | Disaster Recovery | 🟡 | backup Drive; manca una prova di ripristino documentata |
| 84 | Backups | ✅ | `backup/dati-AAAA-MM-GG.json`, ultimi 30 (`06-drive.ts:13`) |
| 85 | Failover | ✅ (dal 05/12) | E1 |
| 86 | Multi-Region Deployment | ⚪ | — |
| 87 | Chaos Engineering | ✅ | guasti iniettati nei test (`test/e1_rotazione.py`: timeout, 500, JSON rotto) |
| 88 | Cost Optimization | ✅ | solo piani gratuiti, controlli a zero token |
| 89 | Cold Starts | ✅ | moduli caricati su richiesta (`strumenti-quiz.js`, `quiz-cervello.js`) |
| 90 | Serverless Limits | ⚪ | equivalente: limiti dei piani gratuiti (#1) |
| 91 | Latency | ✅ | `test/prestazioni.py` |
| 92 | Throughput | 🟡 | domande al minuto non riportate; dal 07/12 la durata di ogni chiamata del quiz è in `MisuraQuiz.ms` |
| 93 | P99 Latency | 🟡 | `prestazioni` misura un giro solo: sotto carico «Oggi» 189 ms contro 76–85 |
| 94 | Tail Latency | 🟡 | come sopra: serve la mediana su più giri |
| 95 | Network Partitions | 🟡 (era ✅, smentito dall'audit, K-20) | offline-first e coda che riprende; ma dopo una separazione vince l'ultima scrittura sullo stesso record (U-048), reimportare un appunto da Drive sovrascrive le modifiche locali (U-094), il ripristino del backup sovrascrive le modifiche recenti (U-007, D16); sync per record da fare (accorgimento 2). In R4 e R1 |
| 96 | Clock Skew | 🟡 | quote e `updatedAt` usano l'orologio del dispositivo |
| 97 | DNS | ⚪ | — |
| 98 | TCP vs UDP | ⚪ | — |
| 99 | HTTP/2 & HTTP/3 | ⚪ | gestiti dal browser |
| 100 | gRPC | ⚪ | — |
| 101 | Webhooks | ⚪ | — |
| 102 | API Versioning | 🟡 | i modelli cambiano nome: pattern + gestione 404/«expired» (Requesty) |
| 103 | Semantic Versioning | ✅ | `VERSIONE` in `src/09-main.ts:5` |
| 104 | Infrastructure as Code | ⚪ | il workflow di deploy è già codice |
| 105 | Terraform | ⚪ | — |
| 106 | Helm Charts | ⚪ | — |
| 107 | Build Caching | ⚪ | build in pochi secondi |
| 108 | Dependency Hell | ✅ | una sola dipendenza (TypeScript 5.6.3, fissata anche in CI) |
| 109 | Production Incidents | 🟡 | elenco E1, E2, E3… nell'handoff |
| 110 | On-Call | ⚪ | — |
| 111 | Postmortems | ❌ | proposta: 5 righe per ogni E-bug (causa, perché non visto, rimedio, test) |

Conteggio (aggiornato il 08/12: #6 da 🟡 a ✅, CI verde e in cache; prima, 06/12, R15 K-20: #50, #79, #95 da ✅ a 🟡, smentiti dall'audit; #59 da 🟡 a ✅ col registro dell'accorgimento 6): ✅ 36 · 🟡 35 · ❌ 1 · ⚪ 39.

## Da aggiungere, in ordine di utilità
1. ~~**SLI + SLO + error budget (#61–65)**~~ fatto il 05/12 (E3). Misurare per lotto e per fornitore: domande pronte ÷ richieste. Un fornitore sotto soglia esce da `genera`. È il controllo che avrebbe segnalato E3 prima dell'utente.
2. **Alert in app (#62).** Avviso quando un lotto chiude sotto l'SLO o un fornitore resta in pausa.
3. **Test Playwright in CI (#6).** Fatto il 06/12 (R15): tutti gli E2E in 4 gruppi che bloccano il deploy; da confermare al primo giro verde. Almeno i test del motore quiz e del router; oggi un test rotto su main (`fase4`) passa inosservato.
4. **Vista «lavori falliti» = dead letter queue visibile (#20)** con motivo e pulsante «riprova».
5. **Jitter nel backoff (#13)** per non far ripartire più lavori nello stesso istante.
6. **Mediana su più giri in `prestazioni` (#93–94)** per togliere l'instabilità. Fatto il 06/12 (R15 U-120): mediane di 5 pagine e di 15 campioni, soglie invariate.
7. **Postmortem breve per ogni E-bug (#111)** nell'handoff.
8. **Prompt injection dai PDF (#78)**: valutare.
9. ~~**Registro errori esportabile (#59)**~~ fatto il 06/12 (accorgimento 6, `src/01-registro.ts`).

## Cosa ha contribuito ai malfunzionamenti (solo cause verificate)
| Bug | Concetto mancante | Fatto |
|---|---|---|
| E1 rotazione bloccata | #3 Load Balancing | ordine fisso gemini → groq: gli altri fornitori lavoravano solo se i primi erano fermi |
| E1 coda ferma | #14 Idempotency, #12 Retries | dopo un esito incerto la coda si fermava («pausa incerta») invece di passare ad altro fornitore |
| Mistral 402 | #10 Circuit Breakers | ogni richiesta riprovava Mistral (139 richieste su 295 nella riproduzione E3); Mistral poi ritirato |
| Mistral 402 | #56 Health Checks + verifica fonti | Mistral è entrato prima della prova con chiave vera; i dati sul piano gratuito erano di livello [D] e risultano dubbi |
| Gemini 503 «high demand» (07/12) | #12 Retries, #10 Circuit Breakers | con la sola chiave Gemini un 503 di sovraccarico chiudeva la richiesta (tetto = 1 fornitore) e fermava 30 s tutto Gemini; in più `scegli` riempiva i 3 posti di «genera» con 4 flash-lite e «flash» non entrava mai in catena. Crea quiz: 24 richieste su 24 fallite in 25 min nella misura della baseline |
| Test rotti inosservati | #6 CI/CD | `fase4` fallisce su main; la CI non esegue Playwright |
| E3 8/99 domande | #3, #10, #61–65 | un fornitore che falliva non pagava il turno e restava primo; nessun peso sulla qualità; «errori» erano tentativi superati, non domande perse; 3 lotti a vuoto chiudevano come «completato». L'ha scoperto l'utente, non l'app |
| Filtro del programma: 5 unità fuori programma (simulazione 05/12) | #87 (dati realistici) | i test usavano un indice di 7 voci, dove nessuna parola è «generica»; con 49 unità «disturbo» abbinava da solo e il titolo del capitolo trascinava tutte le sue sezioni. Ora: radici generiche (>20% delle unità), capitolo solo con il titolo, test con indice realistico. Testatine romane dell'indice («vi  Titolo del libro») lette come voci: corrette |
