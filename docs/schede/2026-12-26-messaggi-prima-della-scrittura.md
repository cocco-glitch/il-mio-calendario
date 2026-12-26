# «Salvato», «inserito», «importato» detti prima della scrittura (26/12/2026, E)

**Regola:** un messaggio di successo esce quando i dati sono sul disco, e solo allora ciò che si è ricevuto si segna come letto.

**Come si è cercato.** Letti tutti i messaggi di successo; provati quelli che scrivono molto o fuori dall'archivio principale. Scrittura rallentata a 5 s, pagina ricaricata appena esce il messaggio, confronto record per record, 3 giri per caso (stesso esito). Chromium, Drive e microfono finti. Non provati: Safari, localStorage già quasi pieno per altri motivi.

**Causa.** All'uscita `copiaEmergenza()` (`src/03-modello.ts`) mette in localStorage i record non ancora scritti. Con una chiusura o una ricarica normale, sotto i 5 MB circa: 0 perdite; sopra, la copia fallisce tutta, e con i record grandi cadono anche quelli piccoli in attesa insieme.

**Correzione (A, 26/12).** Se l'app viene uccisa di colpo (blocco, memoria tolta dal sistema) la copia non parte e si perdono anche gli invii piccoli: nel ponte, prima della cura, 13 elementi su 13 (circa 240 KB). Le prove della tabella ricaricano la pagina, quindi gli «0» valgono solo per la chiusura normale. Le cure del ponte e del PDF coprono tutti e due i casi; i punti rimandati no.

| Punto | Persi (caso grande) | Finestra* | Stato |
|---|---|---|---|
| Ponte, nei due versi: «Da Claude…», «Dalla PWA…» (`07-ponte.ts`, `unisci`) | 300 su 300, e mai più riletti | 60 ms | ✅ curato, `ponte_scrittura` |
| PDF oltre 20 pagine: «Inserite le prime 20…» (`07-manoeditor.ts`) | 20 su 20 | 1,2 s | ✅ ora «Inserisco le prime 20…»; «20 pagine inserite» esce a scrittura finita, `file_appunto_chiuso` |
| Backup: «Importato», «Ripristinato», «Da Claude» (`07-backup.ts`, `prendi` e `scegli`) | 300 su 300 (6 MB) | 52–72 ms | ✅ curato da C, online dal 28 |
| «Annulla» → «Ripristinato.» di un argomento importato (`07-importadrive.ts`) | tutto, con 5.000 domande; con 200, 0 | 145 ms | dopo l'11/01 |
| Carte da file (`07-importacarte.ts`) | 20.001 su 20.001; con 10.000, 0 | 2,5 s | dopo l'11/01 |
| Corso `.imcpack` (`07-dominio.ts`) | 177 record su 177 con 7.000 domande; con 4.000, 0 | 0,2 s | dopo l'11/01 |
| Appunti da Drive (`07-importaappunti.ts`; messaggio in `07-appunti.ts`) | 300 su 300 da 20 KB; con 10, 0 | 0,5 s | dopo l'11/01: `await Stato.scritto()` prima di `return n`, nessun peso in app.js |
| Microfono staccato: «L'audio di prima è salvato» (`07-audio.ts`) | ultimo blocco, fino a 10 s | non misurata | dopo l'11/01: l'avviso non può aspettare, cambia la frase |
| Calendario `.ics` 2.000 eventi, mazzo ricevuto 5.000 carte | 0 | | a posto |

\* quanto dopo il messaggio finisce la scrittura vera, CPU rallentata 4 volte, un giro. Su iPad non misurato.

**Cura alla radice (dopo l'11/01, C).** Se la copia d'emergenza non ci sta tutta, salvarla dal record più piccolo: i grandi restano a rischio, ma ciò che si scrive durante un'importazione non si perde più.
