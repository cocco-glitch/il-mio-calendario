# Impostazioni a mappa: schizzo e tabella «dov'era → dove va» (26/12/2026)

Stato: **costruita** il 26/12, dopo il sì dell'utente allo schizzo, solo a layout nuovo acceso e solo sul ramo di lavoro (`src/su-richiesta/07-rami9zimpostazioni.ts`, prova `test/impostazioni_rami.py`). Le pagine di oggi non cambiano: quelle nuove ne spostano le righe vive. Si tocca aprendo `prototipo/impostazioni/imp.html`; le foto sono nella stessa cartella. Dati inventati.

## Direzione, in cinque righe

- **Prodotto:** il posto dove si regola l'app e si controlla che i dati siano al sicuro.
- **Carattere:** ordinato, prudente, senza parole tecniche in prima fila.
- **Mondo:** la stessa carta chiara e lo stesso verde acqua delle altre aree.
- **Momento:** la scelta tra chiaro e scuro, in cima, con un tocco. La mappa parte da lì.
- **Segno:** ogni ramo dice già il valore di adesso (quanto hai speso, se Drive è salvato), non solo il nome.

## L'idea

1. **In cima:** Chiaro, Scuro, Automatico. Automatico resta perché oggi c'è ed è il predefinito.
2. **Cinque rami:** Aspetto, Studio, AI, Calendario e avvisi, Dati e copie. L'ultimo è largo quanto la pagina: se Drive perde l'accesso diventa «Accedi a Google Drive», a parole e tratteggiato.
3. **Quattro radici:** Guida, Problemi, Versione, Layout (per tornare a quello di prima).
4. **Dentro un ramo:** al più 7 righe. Ciò che si cambia spesso si cambia lì (interruttore, meno e più); il resto apre un livello o il foglio che c'è già.
5. **iPad:** mappa a sinistra, ramo aperto a destra.

## Dov'era → dove va

`08-viste.ts` dove non è scritto altro.

| Oggi | Dove | Nel layout nuovo | Esito |
|---|---|---|---|
| Tema | `:791`, Aspetto | in cima, tre tasti | 🟡 si sposta |
| Colore accento | `:770`, foglio | Aspetto, gli 8 colori sul posto | 🟡 un tocco in meno |
| Dimensione testo, Animazioni | `:793`, `:796` | Aspetto | 🟡 aspetto |
| Suoni e voce | `:795`, foglio | Aspetto, una riga che apre il foglio di oggi | 🟡 aspetto |
| Barra e vista iniziale | `:776`, foglio | Aspetto, un livello coi nomi della barra nuova: Home, Mese o Settimana all'apertura | 🟡 aspetto |
| Il tuo Wind | `:797` | solo nell'area Wind, «Aspetto» | 🗑 doppione |
| Mascotte assistente, accesa o spenta | `07-aiclaude.ts:186` | Aspetto, «Wind nella barra» | 🟡 si sposta |
| Carattere di Wind | `:896` | solo nell'area Wind, «Carattere» | 🗑 doppione |
| Ripassi al giorno, Soglia «da rifare», Modalità esame | `:890`, `:889`, `:894` | Studio, sul posto | 🟡 aspetto |
| Metodi di studio | `:891` | Studio, stesso foglio | ✅ resta |
| Profilo di studio e Livello | `:897`, `07-dominio.ts:413` | Studio, «Profilo»: una voce invece di due | 🟡 si uniscono |
| Tipo di materia | `07-dominio.ts:415` | Studio, un livello | ✅ resta |
| Regole dei quiz, JSON | `07-regole.ts:83` | Studio, «Avanzate» | ✅ resta |
| Vecchie schede | `:899` | Studio, «Avanzate», solo per chi le ha | 🟡 si sposta |
| Nuova sezione Studio | `:898` | Studio, «Avanzate», finché esistono le due versioni (nello schizzo non si vede) | 🟡 si sposta |
| Crea piano | `07-dominio.ts:417` | solo in Studio, area della barra | 🗑 doppione |
| Importa .imcpack, scarica un pacchetto proprio | `07-dominio.ts:418` | Studio, «Avanzate» | 🟡 si sposta |
| Riapri configurazione iniziale (solo ospiti) | `07-dominio.ts:419` | Studio, «Profilo» | 🟡 si sposta |
| Chiave Claude: incolla, prova, elimina; modello; tetto; spesa | `07-aiclaude.ts:185` | AI; la spesa in testa, con la barra | 🟡 aspetto |
| Chiavi gratuite, altri fornitori | `07-spiegazioni.ts:214` | AI, un livello | ✅ resta |
| Memoria degli assistenti | `07-memoriaia.ts:83` | AI, «Che cosa ha imparato» | 🟡 cambia nome |
| Notifiche sul telefono: tipi, orari, titoli, codice, prova | `:848` | Calendario e avvisi, «Avvisi sul telefono», due livelli | 🟡 si divide |
| Categorie | `:704` | Calendario e avvisi | ✅ resta |
| Google Calendar: copia, piano, categorie | `:826` | Calendario e avvisi, un livello | ✅ resta |
| File .ics | `:837` | Calendario e avvisi | ✅ resta |
| Google Drive: stato, sincronizza, lettura, esci | `:674`, `07-drivepwa.ts:18` | Dati e copie | ✅ resta |
| Spazio, protezione, libri da preparare | `07-spazio.ts:16` | Dati e copie, un livello | 🟡 si sposta |
| Audio su Drive | `07-spazio.ts:36` | Dati e copie, sul posto | 🟡 si sposta |
| Modifiche messe da parte, «Rimetti» | `08-sicuro.ts:45` | in cima a Dati e copie, solo se ce ne sono (nello schizzo non si vede) | ✅ resta |
| Esporta, importa, copie automatiche | `:689`, `:695` | Dati e copie, «Copie di sicurezza» | 🟡 aspetto |
| Cancella i dati da qui (senza Drive) | `:697` | Dati e copie, in fondo, in rosso, con conferma | ✅ resta |
| Problemi tecnici, versione, aggiornamenti | `:698` | radici «Problemi» e «Versione» | 🟡 si sposta |
| Promemoria | `:713` | solo in Calendario, «Da fare» | 🗑 doppione |
| Numero dei promemoria sull'ingranaggio | `07-rami.ts:58` | su Calendario, nella barra (sì dell'utente, 26/12) | 🟡 si sposta |
| Suggerimenti, Layout di prima | `07-rami.ts:89` | radici «Guida» e «Layout» | 🟡 aspetto |

**Sottrazione.** Escono quattro doppioni: Il tuo Wind, Carattere di Wind, Crea piano, Promemoria. Livello e Profilo diventano una voce sola. L'unica cosa nuova è la scelta del tema in cima, che lascia Aspetto.

**La logica resta una sola:** ogni riga richiama il salvataggio e i fogli di oggi. A interruttore spento le Impostazioni restano quelle di oggi.

## Prova dello schizzo

`node prototipo/impostazioni/prova.js`: TUTTO OK. 17 livelli raggiunti toccando, al più 7 righe per livello; a 320, 360, 414, 820 e 1180 px con testo a 1, 1,3 e 1,5 niente scorre di lato, niente testo tagliato, tutti i tasti almeno 44 px. Solo Chromium: WebKit, VoiceOver, telefono e iPad veri non provati.

## Da decidere con l'utente

- Se la forma va bene così.
- Il numero dei promemoria da fare: resta sull'ingranaggio o passa su Calendario.

## Diverso dallo schizzo

- «Suoni e voce» apre il foglio di oggi, non un livello: gli stessi comandi non sono scritti due volte.
- «Barra e vista iniziale» ha anche «Appunti», che stanno dentro Studio. Chi aveva scelto Agenda o Giorno si apre sul Mese; la scelta salvata resta per il layout di prima.
- Solo per chi nasconde Calendario: il numero dei promemoria torna sull'ingranaggio e in «Calendario e avvisi» c'è la riga «Promemoria». Spento Wind, l'app dice dove riaccenderlo.
- Accesso a Drive perso: oggi si rientra toccando il pallino della testata, che qui sta sull'ingranaggio. In cima a Home c'è quindi una riga con le stesse parole: un tocco e si accede. Resta finché Drive non è a posto; un guasto di Google o la rete assente non la fanno comparire.
- Un'impostazione che la pagina nuova non conosce si vede in fondo al suo ramo: chi ne aggiunge una non deve ricordarsi della mappa.
- A testo molto grande etichetta e comando vanno su due righe, e i colori su due file.
