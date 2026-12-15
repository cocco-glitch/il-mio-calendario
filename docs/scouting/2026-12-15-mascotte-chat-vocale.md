# Scouting: mascotte come chatbot e chat vocale (15/12/2026)

## Domanda
L'utente vuole una figura (Wind) che, toccata, apre un chatbot oppure una chat vocale a cui chiedere qualsiasi cosa.
È per lo studente che usa l'app da telefono, anche a mani occupate (cammina, cucina, ripassa a voce).
Criteri per dire che funziona:
- una domanda a voce riceve risposta letta ad alta voce in ≤ 4 s (mediana);
- servono 0 tocchi tra un turno e l'altro;
- su iPhone funziona sia nella PWA installata sia nell'artefatto Claude, oppure ripiega da solo su una via che funziona.

## Già nel progetto
- `src/su-richiesta/07-mascotte.ts` (252 righe, chunk `mascotte.js` 7,0/7 KB gzip, pieno). Cosa fa oggi:
  - il tocco apre la chat scritta in un `foglio()`;
  - tenuto premuto, apre le scorciatoie (tra cui «Parla»);
  - ha 8 stati del viso;
  - ricorda la conversazione finché la pagina è aperta;
  - cervello: `Aiuti.ELENCO`, `AssistenteAI.esegui` e il contesto della schermata;
  - risponde su qualsiasi argomento.
- Voce oggi:
  - il microfono usa `webkitSpeechRecognition` e detta nel campo, ma **non invia** (`07-mascotte.ts:180-189`);
  - la lettura ad alta voce è facoltativa (`speechSynthesis`, `imc-mascotte-voce`, `:89-93`).
- Stato: è un prototipo dietro l'interruttore «Mascotte assistente (prova)» (`07-aiclaude.ts:113`). Il chunk si carica solo se acceso (`09-main.ts:399`).
- **Trascrizione già pronta e collaudata:** `IA.trascrivi()` (`src/07-ia.ts:755`) usa Whisper di Groq (`whisper-large-v3-turbo`).
  - Usa la stessa chiave Groq delle spiegazioni e ha le quote già modellate: 20 rpm e 2000 al giorno (`07-ia.ts:264`).
  - La usa già `07-audio.ts` (lezioni audio).
  - Per la regola «un fornitore entra solo dopo la prova con chiave vera» è già un fornitore provato.

## Come lo fanno le app
| App | Soluzione | Punti forti | Punti deboli | Fonte [livello] |
|---|---|---|---|---|
| ChatGPT (voce, ora «GPT-Live») | Conversazione full-duplex: ascolta e parla insieme, si può interrompere | Nessun tocco tra i turni; aspetta se fai una pausa per pensare | Il vecchio modo a turni tagliava la parola sulle pause; serve un modello audio dedicato (costo) | OpenAI 2026 [C], VentureBeat/TechCrunch 2026 [D] |
| Gemini Live | Stesso modello full-duplex | Interrompibile | API a pagamento o con quote basse; streaming audio complesso | [?] non verificato in questa ricerca |
| Siri / assistenti di sistema | A turni: tocco o parola chiave, fine turno sul silenzio, risposta parlata | Funziona ovunque | La chiusura sul silenzio sbaglia nei rumori | conoscenza Claude [C] |
| Duolingo (Lily, Video Call) | Personaggio animato più chiamata vocale a turni | Il personaggio motiva; turni brevi | Solo esercizio di lingua, non «qualsiasi cosa» | conoscenza Claude [D] |
| App con Web Speech nel browser | `SpeechRecognition` più `speechSynthesis` | 0 € e nessuna chiave | Su iOS nella PWA installata è inaffidabile (segnalazioni 2021–2026 discordanti) | Apple Forums 2026, WebKit bug 225298 [D] |

## Cosa dice la ricerca
**Agenti pedagogici animati: effetto piccolo ma positivo sull'apprendimento.**
- g = 0,20 (32 effetti, N = 2104) [A]; g ≈ 0,45 sul transfer [A]. Fonte: Springer, Educ Psychol Rev 2024–2025; Cambridge Handbook of Multimedia Learning.
- Il vantaggio dipende dal design: un agente che distrae aggiunge carico cognitivo. La meta-analisi su 24 studi dà effetti misti, con l'aspetto e il ruolo dell'agente come moderatori (Frontiers 2025) [A].
- Conseguenza: la mascotte deve restare **piccola e ferma** mentre si studia, e animarsi solo quando parla o ascolta (stati già presenti).

**Agenti con AI.** Nelle simulazioni l'effetto è medio: g = 0,43 (22 studi). Gli ambiti però non sono confrontabili con un'app di studio [A, Educ Psychol Rev 2024].

**Interazione vocale a turni.** Il punto critico è decidere quando l'utente ha finito di parlare:
- se si chiude troppo presto, gli si taglia la parola;
- se si chiude troppo tardi, la risposta sembra lenta (OpenAI 2026) [C].

Per un'app a 0 € la soluzione realistica è a turni, con:
- fine turno sul silenzio, con soglia regolabile;
- tocco sulla figura per interrompere;
- un segnale visivo continuo di «ti sto ascoltando».

**Recupero attivo a voce.** Rispondere a voce a una domanda (spiegare, «self-explanation») fa ricordare meglio che rileggere [A, Dunlosky 2013, effetti di testing e self-explanation]. La chat vocale può proporre «interrogami» come scorciatoia, ma deve chiederlo: non va imposto.

## Valutazione
| Opzione | Efficacia | Costo | Peso / token | Rischi |
|---|---|---|---|---|
| **A. Web Speech a turni** (riconoscimento del browser, invio automatico al silenzio, lettura con `speechSynthesis`, poi riascolto) | Copre il caso d'uso [C] | ~150 righe, 3 h | ~2 KB gzip; token = quelli della chat | iOS PWA installata e iframe dell'artefatto: forse non va [D] |
| **B. Whisper di Groq a turni** (`MediaRecorder` → `IA.trascrivi` → chat → `speechSynthesis`) | Uguale ad A, trascrizione migliore sui termini tecnici [C] | +80 righe, +1,5 h (riusa `trascrivi`) | ~1,5 KB; 1 chiamata Whisper per turno (2000 al giorno gratis) | Fine turno da calcolare da sé (soglia di volume); serve la chiave Groq |
| **C. Full-duplex** (Realtime / Live API) | Il migliore per naturalezza [C] | Alto: streaming audio, WebSocket | Fornitori a pagamento | Viola «nessuna spesa»: **scartata** |

## Proposta di fusione
**A + B in un solo motore, scelto da solo:**
- usa Web Speech se c'è e se il primo ascolto parte;
- altrimenti Whisper di Groq;
- senza chiave Groq e senza Web Speech, resta la dettatura della tastiera di iOS (sempre disponibile) nella chat scritta.

Come si usa:
- il **tocco** sulla mascotte apre la chat;
- in cima alla chat ci sono due modi in una barra segmentata: «Scrivi» e «A voce»;
- l'ultimo modo usato si ricorda;
- «A voce» è un giro continuo: ascolta → invia da sola dopo 1,2 s di silenzio → la mascotte risponde a voce e a testo → riascolta;
- il tocco sulla figura interrompe e mette in pausa;
- «Fine» chiude.

Tenuto premuto (`lungo()`, regola ⭐), le scorciatoie restano e «Parla» apre direttamente «A voce».

Da noi aggiungiamo:
- un sottotitolo vivo di ciò che sente: l'utente corregge l'errore prima dell'invio;
- frasi di risposta brevi in voce: il testo lungo va a schermo e la voce legge solo il riassunto. Riduce l'attesa e il carico.

**Promozione:**
- la mascotte diventa predefinita ed esce dalla «prova»;
- l'interruttore resta in Impostazioni per spegnerla;
- tutorial in `ELENCO` con «Tocca per parlare con Wind, tieni premuto per le scorciatoie».

## Piano e tattiche
1. **M1, test rosso:** E2E con riconoscimento e sintesi simulati. Il giro ascolta → invia → legge → riascolta parte senza tocchi, e il tocco sulla figura lo interrompe.
2. **M2, chunk `mascotte-voce.js`:** si carica solo al primo «A voce». `mascotte.js` resta sotto i 7 KB, e non serve alzare il tetto.
3. **M3, ripiego su Whisper:** `MediaRecorder` con soglia di silenzio calcolata da `AnalyserNode`. Test con `trascrivi` simulato e con mutazioni (soglia, invio doppio, giro che non riparte).
4. **M4, promozione a predefinita:**
   - tutorial;
   - tabella di allineamento con la chat dell'assistente (`07-assistenteai.ts`) e con «Chiedi o aggiungi…» di Oggi: un solo punto d'ingresso, niente doppioni;
   - redesign della figura e del foglio con unslop (direzione in 5 righe da confermare).
5. **M5, prove:**
   - Chromium a 360 px;
   - artefatto di prova: il microfono nell'iframe va verificato sull'iPhone vero, perché nell'emulatore non c'è;
   - suite, `prestazioni.py`, CI sul ramo.

Stima: 6–7 h di lavoro, circa 30–35 $ di token (stessa resa di F4–F5: ~5 $/h). 0 € di fornitori.

## Decisioni per l'utente
1. Motore: **A + B automatico** (consigliato), solo A (0 chiave, ma su iPhone PWA forse non va) o solo B.
2. Mascotte **predefinita, con interruttore per spegnerla** (consigliato) oppure ancora «prova».
3. «Chiedi o aggiungi…» di Oggi:
   - **assorbito dalla mascotte quando è accesa** (consigliato: un solo ingresso, regola di allineamento);
   - oppure restano tutti e due.
4. Voce che legge solo il riassunto e il testo intero a schermo (consigliato), oppure legge tutto.

## Fonti
- [Apple Developer Forums: webkitSpeechRecognition in PWA](https://developer.apple.com/forums/thread/748048) [D]
- [WebKit bug 225298](https://bugs.webkit.org/show_bug.cgi?id=225298) [D]
- [firt.dev, compatibilità PWA su iOS](https://firt.dev/notes/pwa-ios/) [C]
- [W3C Permissions Policy (microfono negli iframe di altra origine)](https://www.w3.org/TR/permissions-policy/) [C]
- [OpenAI: continuous voice interaction with GPT-Live](https://openai.com/index/continuous-voice-interaction-with-gpt-live) [C]
- [TechCrunch 08/07/2026](https://techcrunch.com/2026/07/08/openai-releases-new-voice-models-for-more-natural-live-conversations/) [D]
- [Meta-analisi agenti pedagogici, Educ Psychol Rev](https://link.springer.com/article/10.1007/s10648-025-10050-2) [A]
- [Meta-analisi agenti AI nelle simulazioni](https://link.springer.com/10.1007/s10648-024-09855-4) [A]
- [Frontiers in Psychology 2025, carico cognitivo e agenti](https://www.frontiersin.org/articles/10.3389/fpsyg.2025.1635465/full) [A]
- [Cambridge Handbook of Multimedia Learning, agenti animati](https://resolve.cambridge.org/core/books/cambridge-handbook-of-multimedia-learning/multimedia-learning-with-animated-pedagogical-agents/B629E8948494D949DB818B4AB31F3B4F) [A]

## Decisioni dell'utente (15/12/2026)
1. **Motore:** «direttamente quello della chat Claude». Si usano le capacità dell'artefatto, contratto 0.2.110:
   - `dictation`: voce → testo di Claude, con `onPartial`, `onFinal` e `onState`;
   - `tts`: voce di Claude con `speak`, `stop` e `onState`; si sceglie tra 4 voci, velocità da 0,7 a 1,5, al massimo 2000 caratteri;
   - `sample`: la risposta.
   - **Limite documentato [C]:** `dictation` restituisce `null` fuori da una scheda di Chromium e dall'app desktop aggiornata. **Nell'app Claude per iPhone il microfono di Claude non c'è.** Lì l'ingresso resta la dettatura della tastiera di iOS, mentre `tts` (la voce che risponde) c'è.
   - Nella PWA fuori da Claude le capacità non esistono: resta il motore del browser già nel prototipo (Web Speech e `speechSynthesis`).
   - Whisper di Groq non entra: si risparmiano circa 1,5 h. Si può riaprire se sull'iPhone la sola tastiera non basta.
2. **Mascotte:** diventa predefinita, con l'interruttore per spegnerla, e assorbe «Chiedi o aggiungi…» di Oggi.
3. **Voce:** legge solo il riassunto; il testo intero resta a schermo.

Piano rivisto:
- **M1:** test rosso con `dictation` e `tts` finti (un giro senza tocchi; il tocco interrompe; il ripiego senza `dictation`).
- **M2:** chunk `mascotte-voce.js` con l'adattatore Claude e browser.
- **M3:** dichiarazione `dictation` e `tts` sull'artefatto di prova (prima la dichiarazione, poi il codice).
- **M4:** promozione e allineamento con Oggi e con l'assistente.
- **M5:** prove.

Stima: 5–6 h, circa 25–30 $.

## Seconda decisione dell'utente (15/12/2026, dopo la domanda su Safari e la Home)
«Lasciamo stare, lascia solo la dettatura vocale, senza voci né conversazioni a voce.»
- Tolta la lettura ad alta voce (`speechSynthesis`, scelta «Leggi le risposte», chiave `imc-mascotte-voce`): niente `tts`, niente giro vocale.
- Dettatura: nell'artefatto la capacità `dictation` di Claude (Chromium e app desktop), altrimenti il riconoscimento del browser. Senza nessuno dei due il microfono non compare: resta la dettatura della tastiera. «Parla» diventa «Detta» e compare solo se c'è una dettatura.
- Mascotte predefinita (`imc-mascotte` = '0' solo se spenta dall'utente), interruttore «Mascotte assistente» senza «(prova)».
- Safari e Home (domanda dell'utente): `dictation` non c'è in Safari (non è Chromium) e l'icona sarebbe quella di claude.ai. Per l'icona propria la strada è la PWA. L'utente ha accantonato la voce.
- Test: `test/mascotte_dettatura.py` (20 controlli: A predefinita, B spenta che resta spenta, C niente voce, D niente microfono senza riconoscimento, E dettatura di Claude nell'artefatto); `test/mascotte.py` aggiornato («Detta», microfono assente invece dell'avviso).
