# Scouting — voci naturali offline per «Ascolta» (17/12/2026)

## Domanda
Lo studente ascolta lezioni, quiz e flashcard, in italiano e in inglese, di qualsiasi materia. Oggi le voci offline (eSpeak) suonano robotiche. Vuole voci naturali che funzionino senza rete sull'iPad, nella PWA installata su Safari.
**Criterio di fatto (misurabile):**
- l'utente giudica la voce «naturale» in una prova d'ascolto alla cieca: 3 frasi IT e 3 EN di 2 materie, voce nuova contro la voce di sistema e contro eSpeak;
- prima frase udibile entro ~1 s dal tocco sull'iPad vero, a modello già scaricato (soglia di riserva: 1,5 s);
- funziona in modalità aereo;
- codice e modelli con licenza libera (niente NC) e compatibile con il progetto; 0 €.

**Premessa da correggere.** Sull'apprendimento il guadagno di una voce neurale rispetto a una buona voce di sistema è probabilmente ~0 [B] (vedi Ricerca). Rispetto a eSpeak, invece, il guadagno è probabile. Il valore principale è il comfort: si ascolta più a lungo e ci si fida di più. Per questo la soluzione deve costare poco, in peso e in rischi.

## Già nel progetto
- **Motore unico `VoceStudio.dici`** (`src/su-richiesta/07-voce.ts`, chunk `voce-studio.js`, **2.035/2.048 B gzip: 13 B liberi**).
  - Sceglie la lingua frase per frase con le parole funzione IT/EN: regola universale, già a norma.
  - Voce di sistema in `voce()` (riga 29): prende la **prima** voce `localService` della lingua (`v.find(x => x.localService) || v[0]`), senza criterio di qualità. Su iOS la prima può essere una voce Eloquence («Eddy», «Flo»…), le più robotiche del sistema [D, Readium]. È un difetto a costo quasi zero.
- **Voci offline eSpeak NG** (`src/su-richiesta/07-vocilocali.ts`, chunk `voci-locali.js` ~1,96/3 KB; `public/voci/espeak-worker.js` 2,1 MB, GPL-3.0, Echogarden 0.3.5).
  - 5 profili a formanti (Alba, Iris, Luce, Bruno, Elio), riproduzione con `AudioBufferSourceNode` e testo spezzato a 320 caratteri.
  - **Scoperta utile:** il worker contiene già `synthesize_ipa()` di Echogarden (testo → fonemi IPA eSpeak). Piper e Kokoro usano proprio i fonemi eSpeak NG: lo stesso file può fare da **fonemizzatore** senza scaricare altro. Compatibilità con la tabella fonemi di Piper da verificare [?].
- **Tendina «Voce» con «Prova la voce»** (`07-vocilocali.ts:67-97`), aperta da Altro › Aspetto e dal 🔊 tenuto premuto. Voce `ascolta` in `ELENCO`.
- **Precedente per motori pesanti serviti dall'app:** Tesseract 5.1.1 in `public/lib/` (13 MB), cache «imc-lib» nel service worker (`public/sw.js:34-37`), file con la versione nel nome.
- **Strumento «Spazio»** (`07-spazio.ts`): `navigator.storage.estimate()` e `persist()`. Le voci scaricate vanno mostrate lì (regola dell'allineamento).
- **CSP** (`public/index.html:15`): `script-src 'self' 'wasm-unsafe-eval'`, `worker-src 'self' blob:`. `connect-src` non contiene `huggingface.co`: un host nuovo va aggiunto e approvato.
- **Già raccolto:**
  - `2026-12-13-laboratorio-0token.md:35`: Safari chiude la scheda in silenzio sotto pressione di memoria; bug WebKit con ONNX/WASM su iOS 26 [D]. Sotto se ne trova la conferma.
  - `2026-12-16-lezione-ascoltata.md`: ascoltare ≈ leggere (g = 0,07, Clinton-Lisell 2022 [A]); limiti di `speechSynthesis` a schermo bloccato [?].
- **Artefatto:** le 4 voci di Claude (`tts`) richiedono la rete. Fuori perimetro.

## Motori neurali nel browser
| Motore | Voci IT (licenza dei dati) | Voci EN (licenza) | Peso per voce | Runtime | Velocità | Licenza codice / fonemizzatore | Fonte [livello] |
|---|---|---|---|---|---|---|---|
| **Piper** (VITS) | **paola** medium: dati CC0, modello MIT, ottimizzato da hifi_tts · **serena** medium/high: 27 h sintetiche generate con Qwen3-TTS, CC-BY-4.0 · **riccardo** x_low: M-AILABS, 16 kHz, qualità bassa · miro/dii high: **CC BY-NC-SA** (escluse) | **en_GB-cori** medium/high: LibriVox, pubblico dominio · lessac: licenza Blizzard da verificare [?] · hfc_female/male, ryan: **NC** (escluse) | medium **63,2 MB**, high 114 MB, x_low 28 MB (fp32); int8 non pubblicato dai voice repo [?] | onnxruntime-web 1.31.1, MIT: `ort-wasm-simd-threaded.wasm` **14,8 MB** (asyncify 28,7 MB) | desktop WASM RTF ≈ 0,11 per la medium [D]; altra fonte «3–5× tempo reale» [D] (30× di scarto). **iPad: nessun dato** [?] | rhasspy/piper MIT, archiviato; il seguito è `piper1-gpl` (GPL-3.0). Fonemi eSpeak NG = **GPL-3.0**, già nel progetto | HF rhasspy/piper-voices (MODEL_CARD, API, 17/12) [C]; voicechanger.live, offlinetts [D] |
| **Kokoro-82M** (StyleTTS2) | if_sara, im_nicola: voto **C**, allenate con 10–100 minuti di dati | af_heart A, af_bella A-, bf_emma B- | 1 modello per tutte le voci: q8f16 **86 MB**, q8 92 MB, fp32 326 MB; stile 0,5 MB per voce | Transformers.js + ORT; WebGPU solo con fp32 (326 MB) | Chrome desktop M1, q4 WASM: **6,1 s per 6,6 s di audio**, primo WAV 151 s [D] | Apache-2.0; `kokoro-js` ha **solo voci inglesi**; l'italiano richiede un fonemizzatore eSpeak (offlinetts lo fa **su server**) | HF hexgrad VOICES.md, onnx-community [C]; offlinetts 03/12/2026 [D] |
| **Pocket TTS** (Kyutai, 100M, modello linguistico) | `italian`: modello **CC-BY-4.0**, 27 voci, tra cui *giovanni* (Common Voice, CC0). Alcune voci vengono da Expresso (**NC**): vanno filtrate | inglese, stessa famiglia | safetensors fp32 **219 MB**; voce 4–7 MB; q8 non pubblicato per l'italiano [?] | Rust→WASM (`phonon-tts` 0.9.0, MIT/Apache, **5,4 MB**) o sherpa-onnx WASM | nativo: 6× tempo reale su 2 core M4 [C]; WASM: nessun dato. Streaming a fotogrammi di 80 ms: il primo suono non aspetta la frase intera [C] | **niente fonemizzatore** (SentencePiece): nessun GPL | github kyutai-labs/pocket-tts, HF kyutai (API, 03/12/2026) [C] |
| **Phonon** (Gradium, erede di Pocket) | `phonon-40m-it`: q8 GGUF **74,5 MB**, ma **CC BY-NC 4.0** e accesso con registrazione | phonon-31m-en Apache-2.0, 64,5 MB q8 | vedi colonna precedente | `phonon-tts` WASM 5,4 MB; WebGPU opzionale | nativo M5, 1 core: 20× tempo reale, primo byte 7 ms; iPhone 16 Pro con Core ML: 20× [C]; browser: [?] | codice MIT/Apache; **pesi IT non liberi** | github gradium-ai/xn-ptts (10/12/2026) [C] |
| Supertonic 3 | italiano tra 31 lingue | sì | ~99M parametri, MB [?] | ORT web, WebGPU/WASM | e-reader: RTF 0,3 [C] | codice MIT, pesi OpenRAIL-M; **progetto archiviato**, «sviluppo terminato» | github supertone-inc [C] |
| Kitten TTS | no | sì | 24–78 MB | proprio, WebGPU | Mini ~1,2 s su iPhone 17 Pro Max in Safari [C] | Apache-2.0; afferma che «**eSpeak WASM si blocca su iOS Safari**» [D] | README kitten-tts-webgpu [C/D] |

**Condizioni comuni su iPad, PWA su GitHub Pages:**
- **Thread:** WASM multi-thread richiede `crossOriginIsolated` (intestazioni COOP/COEP). GitHub Pages non le imposta. ORT passa da solo a `numThreads = 1` [C, docs ORT]; `phonon-tts` usa la build a un thread [C].
  - Il trucco «coi-serviceworker» imporrebbe `require-corp` anche agli iframe di Google e alle immagini `https:`: non adatto.
  - Si conta su **un solo thread**.
- **SIMD:** WASM SIMD c'è da Safari 14.5 [D]. Il Relaxed SIMD no: `phonon-tts` carica la build senza [C].
- **WebGPU:** attivo da Safari 26 su iPadOS 26 [C, WebKit/web.dev]. Per Kokoro serve fp32 (326 MB). Phonon avverte che sui telefoni la CPU può battere la GPU [C].
- **Memoria e WASM su iOS 26:** WebKit 304810 (31/12/2025), **ancora aperto**.
  - Perdita di memoria nel thread che compila il WASM, fino al crash. Un commento del 20/02/2026 lo lega a un bug ORT: «molti modelli ONNX falliscono su iOS 26, andavano su 18».
  - Il 15/09/2026 si riproduce ancora su 26.6.x. Rimedio riferito: build passata in `wasm-opt --asyncify` [D].
  - Il 309251 (jetsam dei Worker) risulta corretto nella 26.5 beta [D].
  - Phonon carica i pesi in memoria WASM che non si restringe mai: picco ≈ 2× il modello [C].
- **Spazio su disco:**
  - Quota Safari 17+ per origine fino al 60% del disco; la PWA in Home ha la stessa quota del browser [C, WebKit 10/08/2023].
  - La regola dei «7 giorni» vale per Safari. La PWA in Home ha un suo contatore di **giorni d'uso** [C, risposta di un manutentore WebKit].
  - `persist()` viene concesso con euristiche, «per esempio se è una PWA in Home» [C].
  - Esistono segnalazioni vecchie (2020–22) di dati persi in PWA [D]. La voce scaricata resta comunque **riscaricabile**, quindi la perdita non è grave.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| **Voci Apple «Migliorate/Premium»** (Impostazioni › Accessibilità › Contenuto letto) | Voci scaricabili; per l'italiano Alice, Federica, Emma, Luca, Paola. Federica ed Emma esistono anche in qualità alta | Gratis, offline, ottime nelle app native | **Safari non le espone a `getVoices()`**: elenco fisso delle preinstallate. WebKit 290497 (26/03/2025) è **ancora NEW**, con un commento del 02/11/2026. Le voci Siri non sono mai esposte. Nel 2024–25 installare la variante migliore **faceva sparire** la voce, e intere lingue. Ripristino segnalato con aggiornamenti del 2025; su iOS 26 nessuna prova [?] | bugs.webkit.org 290497; readium.org/speech; GitHub web-speech-recommended-voices #19 (2024–25) [C/D] |
| **Speechify** (AI) | Voci AI **sul dispositivo** su iOS con Core ML, dal 18/12/2025; scelta tra nuvola e locale | Offline vero, voci naturali | App nativa a pagamento; l'elenco delle voci locali non è pubblico [?] | speechify.com/news (12/2025) [C] |
| **ElevenReader** (AI) | Offline = audio **pregenerato nel cloud** e scaricato (2–5 min), valido 60 giorni, limite 20 h/giorno | Voci al top | Solo abbonamento Ultra; non è sintesi locale | help.elevenlabs.io; App Store id6479373050 [C] |
| **Voice Dream Reader** | Voci Acapela, NeoSpeech, Ivona comprate una per una (~5 $) + voci iOS; tutte offline, anche a schermo bloccato | Il modello «scarichi la voce una volta» | Voci vecchia generazione; abbonamento | App Store id496177674 [C/D] |
| **OfflineTTS** (web) | Kokoro, Piper, Kitten, Supertonic nel browser | Mostra che il web può farlo | Kokoro non inglese **manda il testo a un server** per i fonemi; nessuna misura su iOS | offlinetts.com (12/2026) [C/D] |
| **Edge/Chrome desktop, Android** | Voci «Natural» esposte a Web Speech | Zero codice | Non su iPad: ogni browser iOS usa WebKit | readium.org/speech [C] |

**Schema comune:** chi offre voci naturali offline su iPad lo fa da **app nativa** (Core ML, AVSpeechSynthesizer con le voci Premium). Una PWA non ha questa strada. Resta un modello proprio nel browser, o la migliore voce che Safari espone.

## Cosa dice la ricerca
- **«Voice effect» classico:** si impara meglio con voce umana che con voce sintetica.
  - Rassegna di Mayer (5 esperimenti in 3 studi): **d = 0,74**, ma con sintetizzatori dei primi anni 2000 [A, citata di seconda mano in Davis et al. 2019].
  - eSpeak a formanti appartiene a quella generazione. È ragionevole aspettarsi lo stesso svantaggio [inferenza].
- **Con TTS moderno la differenza sparisce nell'apprendimento:**
  - Craig & Schroeder 2017, *Computers & Education* 114: voce umana e TTS moderno battono il TTS vecchio su credibilità e apprendimento facilitato [B].
  - Craig & Schroeder 2019, *J. Educ. Computing Research*: TTS moderno ≈ voce umana su percezioni, apprendimento ed efficienza cognitiva; il vecchio è peggiore [B].
  - Dinçer 2022, *J. Pedagogical Research*: nessuna differenza tra voce moderna e umana; il carico cognitivo segue gli esiti [B].
  - Chiou, Schroeder & Craig 2020, *C&E* 146: la qualità della voce **non** cambia l'apprendimento ma cambia la **fiducia** [B].
- **Carico cognitivo, meta-analisi:** Li et al. 2025, *Frontiers in Psychology*, 24 studi sugli agenti pedagogici.
  - Voce sintetica g = −0,001 (k = 16); voce umana g = −0,07 (k = 20); differenza n.s. (Q = 0,74, p = 0,39) [A].
  - Vale per gli agenti animati, non per la lettura pura.
- **Sforzo d'ascolto (il conflitto):**
  - Govender & King 2018, Interspeech, pupillometria su sistemi del Blizzard Challenge: la sintesi impone **sempre** più carico della voce naturale, e il carico scende con la qualità [B].
  - Studi più recenti (Tacotron 2, FastSpeech 2) vedono il divario ridursi [B, Edinburgh, letti dal riassunto].
  - Nessuno studio misura la fatica in sessioni lunghe con TTS neurale [?]. Il «−23% dopo 20 minuti» di un blog non ha fonte: **scartato**.
- **Come pesano:** gli esperimenti di apprendimento (molti, con test) dicono «TTS moderno ≈ umano». La pupillometria (sensibile, ma su frasi brevi e spesso nel rumore) dice «resta un piccolo costo». Le due cose stanno insieme: un costo d'ascolto residuo che non arriva a toccare il punteggio. Conseguenza:
  - **eSpeak → neurale:** guadagno probabile su apprendimento [A/B] e fiducia [B];
  - **buona voce di sistema → neurale:** guadagno su comfort e fiducia, non sull'apprendimento [B].

**Lezioncina di metodo.** d = 0,74 sembra grande, ma viene da 5 esperimenti con voci del 2003. Un effetto misurato su una tecnologia scade con quella tecnologia: la «causa» era la voce cattiva, non il fatto che fosse sintetica. È un **moderatore**: si chiede sempre «con quali materiali?» prima di generalizzare una meta-analisi.

## Valutazione
| Opzione | Efficacia [livello] | Costo stimato | Peso scaricato | Prestazioni iPad | Licenze | Rischi |
|---|---|---|---|---|---|---|
| **0. Voci di sistema fatte bene**: scarta Eloquence e voci «effetti», ordina per qualità nota, permette di scegliere la voce di sistema nella tendina, diagnostica «voci trovate» | Buona voce moderna ≈ umana per l'apprendimento [B]. Le Premium **non arrivano** a Safari [C/D] | **~1,5–2 h**, ~40 righe; ~150 B in `voce-studio.js` (13 B liberi: spostare codice o tetto 2→3 KB) | 0 MB | immediata | — | La migliore voce raggiungibile su iPad è la compatta (Alice, Federica) [D]: naturale «quanto basta», non quanto Siri. Guida a scaricare voci **inutile** finché vale il bug 290497 |
| **1. Piper nel browser** (paola o serena IT + cori EN; ORT 1 thread; fonemi dal worker eSpeak esistente) | Neurale ≈ umana [B] | **~9–11 h ±30%**: worker ~150 righe, chunk ~2,5 KB, gestore scaricamenti con SHA-256, Cache, `persist()` e progresso, test | ORT 14,8 MB (o 28,7 asyncify) + 63 MB per voce → **~141 MB** per IT+EN | primo suono = fonemi + una frase. Desktop RTF ~0,1 [D]; **iPad [?]**; apertura della sessione ONNX una volta [?] | MIT/CC0, CC-BY-4.0 (serena: attribuzione), PD (cori); GPL-3.0 dei fonemi **già presente** | WebKit 304810 con ORT su iOS 26 [D]; ~150–250 MB di RAM [?]; voci da 63 MB sul repo (sotto il limite di 100 MB) o da huggingface.co (CSP) |
| **2. Kokoro nel browser** | EN ottima (voto A); **IT voto C** [C] | ~12 h + fonemizzatore IT da costruire | 86–92 MB + ORT 14,8 MB | 0,93× tempo reale su M1 desktop [D]: **non regge 1 s su iPad** | Apache-2.0; fonemi GPL | Lento; italiano debole |
| **3. Pocket TTS** (`phonon-tts` WASM, modello `italian`) | Probabilmente la più naturale (modello linguistico, clonazione) [C, del produttore; nessuna prova indipendente] | ~10–12 h + conversione q8 del modello IT (non pubblicata) [?] | 5,4 MB WASM + ~60–220 MB modello + 4–7 MB per voce | streaming a 80 ms; nativo 6× [C]; WASM a 1 thread [?] | CC-BY-4.0, senza fonemizzatore; voci Expresso NC da escludere | memoria 2× modello (fp32 → 440 MB di picco) [C]; poco collaudato su iOS [?] |
| **3b. Phonon 40m-it** | come 3 | come 3 | 74,5 MB q8 | come 3 | **CC BY-NC 4.0**: fuori criterio | licenza |
| **4. Ibrido** = 0 subito + prova su iPad di 1 (e di 3 se c'è tempo) + integrazione solo se passa la soglia | il meglio di 0 e 1 | 0: 2 h · prova: 3 h · integrazione: 7–8 h | 0 MB; poi ~141 MB su richiesta | soglia misurata prima di costruire | come 0 + 1 | un solo motore in più, dietro la stessa tendina |

## Proposta di fusione
**Opzione 4: ibrido a cancelli.**
- **Dalle app native (Voice Dream, Speechify):** «scarichi la voce una volta e poi è tua offline», con il peso detto prima e una barra di progresso.
- **Da Readium (raccomandazioni per Web Speech):** la voce di sistema si sceglie per **qualità nota** e non per ordine d'elenco. Eloquence e «effetti» vanno esclusi. È una regola sulla piattaforma, non sui contenuti: universale.
- **Da Piper:** il motore più maturo con voci IT ed EN a licenza libera. Il fonemizzatore eSpeak NG l'abbiamo **già** (`synthesize_ipa` nel worker): zero MB in più e niente GPL nuovo.
- **Dalla ricerca:**
  - si promette comfort, non «impari di più»;
  - eSpeak resta solo come riserva d'emergenza, perché è la voce di tipo «2003» [A/B].
- **Scartati:**
  - Kokoro: italiano voto C e troppo lento su CPU;
  - Phonon 40m-it, Piper miro/dii/hfc/ryan: licenze NC;
  - Supertonic: archiviato;
  - guida «scarica le voci Premium»: Safari non le vede (WebKit 290497 aperto al 02/11/2026). Si riapre se la diagnostica sull'iPad dell'utente le mostra.
- **Nostro:**
  - catena **naturale → sistema → eSpeak**, frase per frase, con la lingua già scelta da `VoceStudio`;
  - la frase N+1 si sintetizza mentre suona la N;
  - le voci scaricate compaiono in «Spazio» con «Elimina».

**Nomi:** nella tendina «Voce», gruppo «Voci naturali (scaricabili)» con i nomi del modello (Paola, Serena, Cori) e il peso, per esempio «Paola · italiano · 63 MB».

## Piano e tattiche
1. **V0 — Voce di sistema migliore (1,5–2 h).**
   - Rosso: `test/voce_sistema.py` con `getVoices()` finto. Le Eloquence sono scartate; vince la voce nota per IT ed EN; la voce scelta nella tendina viene rispettata; se la voce manca si torna ad «Automatica».
   - Spazio in `voce-studio.js`: spostare `voce()` in `voci-locali.js`, o tetto 2→3 KB (decisione 3).
   - In fondo alla tendina, riga diagnostica «Voci del sistema: N (IT k, EN j)». L'utente la legge sull'iPad e decide se una guida alle Premium ha senso.
   - Suite mirata (`voce_unica`, `nb3_ascolta`, `prestazioni`, `mascotte_novita`), Chromium 360 px, voce in `ELENCO` + riga in `NOVITA`.
2. **V1 — Prova su iPad, cancello (3 h; nessun codice dell'app).**
   - Pagina di prova sul ramo (`public/voci/prova.html`) con ORT 1.31.1 a un thread, paola-medium e cori-medium, fonemi dal worker eSpeak.
   - Misura e mostra: tempo d'apertura del modello, primo suono di una frase da 12 parole IT/EN, RTF, `performance.memory` se c'è, 10 minuti di lettura continua senza crash. Variante: ORT asyncify (rimedio a WebKit 304810).
   - Fumo in Playwright Chromium e WebKit (non è Safari iOS). **Prova vera: l'utente sull'iPad.**
   - **Soglia per proseguire:** primo suono ≤ 1,5 s, RTF ≤ 0,5, nessun crash in 10 minuti, prova alla cieca vinta contro la voce di sistema. Se Piper non passa, stessa prova con Pocket TTS IT (+3 h), altrimenti ci si ferma a V0.
3. **V2 — Gestore delle voci scaricabili (2,5 h).**
   - Chunk `voci-naturali.js` (tetto 3 KB in `TETTI` e `chunks.json`).
   - Scaricamento a pezzi con progresso, SHA-256 fissato, Cache Storage `imc-voci-<versione>`, `persist()`, ripresa dopo un'interruzione.
   - ORT in `public/lib/onnxruntime-web-1.31.1/` (cache «imc-lib», come Tesseract).
   - Modelli: da huggingface.co con commit fisso (decisione 4).
   - Test: rete finta, interruzione e ripresa, hash sbagliato rifiutato, quota piena con avviso.
4. **V3 — Worker di sintesi e aggancio a `VoceStudio` (3 h).**
   - `public/voci/piper-worker.js`: IPA → id → ORT → PCM, poi la stessa riproduzione di `VociLocali`.
   - Catena naturale → sistema → eSpeak; la frase successiva si prepara in anticipo.
   - Test con worker finto: ordine delle frasi, lingua per frase, ricaduta se il modello manca o il worker muore, stop a metà.
   - Test reale facoltativo in CI (`workflow_dispatch`): scarica ORT + paola e sintetizza una frase IT di biologia e una EN di economia in Chromium.
5. **V4 — Allineamento e chiusura (1,5 h).**
   - Tabella ✅/🟡/❌ per tendina «Voce», Spazio, Aiuti, Wind e lezione ascoltata.
   - `ELENCO` («Voci naturali: scaricale una volta…») + `NOVITA`, attribuzioni CC-BY in `public/voci/README.md`, foto a 360 px chiaro/scuro, CI sul ramo, handoff.

**Totale:** ~11–13 h ±30% se Piper passa il cancello; ~5 h se ci si ferma a V0 + V1. Runtime: 0 token, 0 €.

## Decisioni per l'utente
1. **Strada:**
   - (a) ibrido a cancelli: V0 subito, prova su iPad, poi integrazione solo se passa la soglia. **Consigliata:** il dato che manca (velocità e memoria su iPad con iOS 26) decide tutto, e oggi non esiste in rete [?].
   - (b) solo V0: 0 MB, 2 h.
   - (c) Piper subito senza prova: rischio WebKit 304810.
2. **Voci da offrire:**
   - (a) Paola IT (CC0/MIT) + Cori EN (pubblico dominio), ~141 MB con il motore. **Consigliata:** licenze più pulite.
   - (b) anche Serena IT (CC-BY-4.0, voce sintetica di Qwen3-TTS), +63 MB, da scegliere dopo la prova d'ascolto.
3. **Spazio in `voce-studio.js` (13 B liberi):**
   - (a) spostare `voce()` e la scelta della voce in `voci-locali.js`. **Consigliata:** nessun tetto alzato.
   - (b) tetto 2→3 KB.
4. **Da dove si scaricano i modelli:**
   - (a) huggingface.co con commit fisso e SHA-256: +1 host in `connect-src`, da approvare. **Consigliata:** il repo non cresce di 126 MB.
   - (b) file nel repo e su Pages: niente host nuovo, ma clone e deploy più pesanti.
5. **Licenze NC (Phonon 40m-it, Piper miro/dii):**
   - (a) escluse. **Consigliata:** rispetta il criterio «licenza libera».
   - (b) ammesse per uso personale non commerciale.

## Fonti
*Ultima informazione certa: 10/12/2026 (modello `gradium/phonon-40m-it`); WebKit 290497, commento del 02/11/2026; offlinetts, 03/12/2026.*
- WebKit 290497 (voci scaricate assenti da `getVoices`) — https://bugs.webkit.org/show_bug.cgi?id=290497 · Apple forum, voci sparite su iOS 18 — https://developer.apple.com/forums/thread/764438 · Readium, Web Speech per OS — https://readium.org/speech/docs/WebSpeech.html · voci IT consigliate — https://github.com/readium/speech/blob/main/json/it.json · issue #19 — https://github.com/HadrienGardeur/web-speech-recommended-voices/issues/19 · iOS 26, voci scelte ignorate (API nativa) — https://developer.apple.com/forums/thread/804648
- Piper voci IT ed EN (MODEL_CARD, pesi) — https://huggingface.co/rhasspy/piper-voices/tree/main/it/it_IT · dataset serena — https://huggingface.co/datasets/committa/serena-synthetic-it-27h · miro/dii NC — https://huggingface.co/csukuangfj/vits-piper-it_IT-miro-high · piper-tts-web — https://github.com/Mintplex-Labs/piper-tts-web · vits-web — https://github.com/diffusionstudio/vits-web · consigli iOS (sblocco audio, frasi brevi) — https://discourse.threejs.org/t/browser-local-piper-tts-smaller-faster-built-for-mobile-with-a-romanian-accent-demo/91628 · RTF desktop — https://voicechanger.live/text-to-speech/benchmarks
- Kokoro: voti delle voci — https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md · ONNX e pesi — https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX · kokoro-js (solo EN) — https://www.npmjs.com/package/kokoro-js · misure nel browser — https://offlinetts.com/blog/small-tts-browser-benchmarks/ · https://offlinetts.com/blog/browser-tts-showdown-kokoro-piper-kitten/
- Pocket TTS — https://github.com/kyutai-labs/pocket-tts · https://huggingface.co/kyutai/pocket-tts-without-voice-cloning · licenze delle voci — https://huggingface.co/kyutai/tts-voices · Phonon / phonon-tts — https://github.com/gradium-ai/xn-ptts · https://huggingface.co/gradium/phonon-40m-it
- Supertonic (archiviato) — https://github.com/supertone-inc/supertonic · Kitten TTS WebGPU — https://unpkg.com/kitten-tts-webgpu@0.1.1/README.md
- ORT web, thread e isolamento — https://onnxruntime.ai/docs/tutorials/web/env-flags-and-session-options.html · WebKit 304810 (WASM/ONNX su iOS 26) — https://bugs.webkit.org/show_bug.cgi?id=304810 · WebGPU in Safari 26 — https://web.dev/blog/webgpu-supported-major-browsers
- Politica di archiviazione WebKit — https://webkit.org/blog/14403/updates-to-storage-policy/ · MDN quote — https://developer.mozilla.org/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria · PWA e 7 giorni — https://developer.apple.com/forums/thread/710157
- App: Speechify sul dispositivo — https://speechify.com/news/speechify-launches-on-device-ios-ai-voices-for-offline-reading/ · ElevenReader offline — https://elevenlabs.io/docs/it/help-center/product/mobile-apps/elevenreader/how-to-guides-for-elevenreader/how-do-offline-downloads-work · https://apps.apple.com/us/app/elevenreader-text-to-audio/id6479373050 · Voice Dream — https://apps.apple.com/us/app/voice-dream-natural-reader/id496177674 · OfflineTTS — https://offlinetts.com/about/
- Ricerca:
  - Craig & Schroeder 2017 — https://doi.org/10.1016/j.compedu.2017.07.003
  - Craig & Schroeder 2019 — https://doi.org/10.1177/0735633118802877
  - Davis, Vincent & Park 2019 (cita la rassegna di Mayer, d = 0,74) — https://doi.org/10.1016/j.compedu.2019.103605
  - Chiou, Schroeder & Craig 2020 — https://doi.org/10.1016/j.compedu.2019.103756
  - Dinçer 2022 — https://doi.org/10.33902/jpr.202214591
  - Li et al. 2025, meta-analisi — https://doi.org/10.3389/fpsyg.2025.1635465
  - Govender & King 2018 — https://doi.org/10.21437/interspeech.2018-1174 · https://era.ed.ac.uk/items/8d24fada-9933-41fd-bc77-94dd69556f1d
  - Già citata il 16/12: Clinton-Lisell 2022 [A].

## Decisioni dell'utente (17/12/2026, ~21:10 UTC)
1. **Percorso: ibrido a cancelli.** V0 (voce di sistema scelta per qualità + tendina) → V1 pagina di prova Piper sull'iPad vero con soglia (primo suono ≤ 1,5 s, RTF ≤ 0,5, 10 min senza crash, prova alla cieca vinta) → V2–V4 solo se la soglia passa; altrimenti stessa prova con Pocket TTS.
2. **Voci: Paola IT + Cori EN** (~141 MB con il motore). Serena esclusa per ora.
3. **Origine: Hugging Face a commit fisso**, impronta SHA-256 controllata per ogni file; `huggingface.co` (e l'host dei file LFS che serve davvero, da misurare) in `connect-src` della CSP.
- Non chiesti, scelti con la regola più prudente: licenze NC escluse; `voce-studio.js` (13 B liberi) non si alza: `voce()` si sposta dove c'è spazio (un cambio di tetto richiede l'ok dell'utente).
