# Layout nuovo: che cosa manca per finirlo (27/12/2026, notte)

**A che punto siamo.** Le sei aree ci sono tutte: Home, Calendario, Studio, Biblioteca, Wind, Impostazioni. Stanno solo sul ramo di prova, dietro l'interruttore «Nuovo layout». La testa `a2b68527` ha superato tutti i controlli automatici, anche nel motore di Safari per Home e Biblioteca. Nessuna di queste righe è online.

**Quanto manca:** circa 6 ore di lavoro di Claude (somma delle voci qui sotto), più due prove che può fare solo una persona. La messa online resta dopo l'11/01, con un sì nuovo.

## Da costruire

| Che cosa | Perché | Tempo di Claude |
|---|---|---|
| Fine del quiz | oggi si vedono fino a 11 pulsanti insieme; la proposta ne lascia 5 (`09-dentro-lettore-lezione-quiz.md`). Prima lo schizzo, da approvare | 1 h 45 min |
| Testi che dicono ancora «Altro» | nel layout nuovo quella voce non c'è più: 38 scritte in 21 file (contate senza i commenti, `25-testi-e-suggerimenti.md`) | 45 min |
| Il «?» in alto, la guida della schermata | nel layout nuovo è quasi vuoto | 30 min |
| «L2» in Studio, accanto a «Prepara la giornata» | è l'intensità del piano, ma non lo spiega nessuno | 10 min |

## Da unire e da provare al computer

| Che cosa | Perché | Tempo di Claude |
|---|---|---|
| Unione con la prossima uscita (copie, account, memoria piena) | con il ramo della memoria piena i file in conflitto sono 5, uno solo dell'app; con l'uscita di C non è misurato, perché non è ancora su GitHub. Dopo l'unione le chat di Wind usano la stessa protezione degli altri dati | 45 min, poi 50 min di controlli |
| Calendario, Studio e Wind nel motore di Safari | oggi lì girano Home e Biblioteca, e Impostazioni dalla prossima volta | 30 min, se non esce niente |
| Il layout nuovo dentro Claude | le prove fatte finora sono sull'app nel browser | 40 min |

## Da provare a mano

| Che cosa | Chi | Quanto |
|---|---|---|
| iPad e telefono veri, anche con VoiceOver | l'utente | circa 15 minuti, a stima |
| Otto compiti con cinque studenti (`05-prova-compiti.md`) | l'utente coi compagni | non misurato; al massimo 8 minuti di compiti a testa, più le spiegazioni |

Cinque studenti trovano i guasti grossi. Non dimostrano che il disegno va bene per tutti.

## Che cosa resta com'è, per scelta

- Lettore, lezione e quiz mentre si usano: lì i comandi devono restare sotto il dito, una mappa darebbe fastidio.
- Le pagine Appunti e Progressi, e i fogli per creare un piano, un quiz o un impegno: si aprono dal layout nuovo, dentro sono quelli di oggi.
- Comandi senza un posto nel layout nuovo: nessuno noto. Le tabelle «dov'era, dove va» sono nei file da 10 a 23; nelle Impostazioni un controllo indipendente ha ritrovato tutti i 99 comandi di oggi.

## Rischi

- `app.js` ha 4 byte liberi: ogni aggiunta lì chiede prima di togliere qualcosa. L'unione con la prossima uscita è il punto più stretto.
- Con il disco del dispositivo molto lento, due operazioni di fila sulle cartelle mostrano una conferma sola (R57). Succede anche nell'app di oggi.

## Da dove vengono i tempi

Dagli orari dei commit del 26/12, che comprendono anche le attese:

| Pezzo già fatto | Dallo schizzo al codice provato |
|---|---|
| Studio (`868d1c52` → `60ca45a8`) | 1 h 26 min |
| Calendario (`7c112fdf` → `a91d638c`) | 1 h 33 min |
| Biblioteca, senza i ritocchi (`11de51ec` → `524109fa`) | 2 h 08 min |
| Wind, senza i ritocchi (`965a7ea8` → `81d9da9c`) | 1 h 57 min |
| Impostazioni (`17e81e0a` → `84ed1fbf`) | 1 h 32 min |

Una spinta coi suoi controlli dura 10-17 minuti, la CI completa 34. I tempi delle voci ancora da fare sono stime per confronto con questi, non misure. I ritocchi dopo la prima versione hanno preso altre ore in ogni area: se succede anche qui, il totale sale.
