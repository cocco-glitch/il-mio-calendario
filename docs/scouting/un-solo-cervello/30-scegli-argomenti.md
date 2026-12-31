# N93: «Scegli tu gli argomenti» (schizzo, 31/12/2026)

L'utente sceglie a mano, in fretta, che cosa tenere negli ultimi giorni. **Solo schizzo, nessun codice dell'app.** `prototipo/scegli/`: `fai.py` lo monta, `prova.js` lo controlla. Dati finti: 239 argomenti, 272 ore, titoli dagli indici OpenStax.

**Direzione.** Una lista da spuntare, col conto delle ore fermo in basso al posto della barra dell'app. Il verde è solo della spunta. Tutto il resto scorre con la pagina.

**Stato.** L'utente ha approvato la prima versione (detto da B il 31/12) con una modifica: niente barra, una pila di materie con le ore da scegliere. Questa è la seconda versione, da mostrargli.

## Scelte
1. **Una riga per materia:** −, ore scrivibili, +. Cambiarne una non tocca le altre. Accanto al titolo: «Restano 3 ore», «2 ore di troppo» o «Tutte divise». Con ore di troppo «Avanti» è spento e il conto in basso dice perché.
2. **Cambiando le ore al giorno** restano le proporzioni dell'ultima scelta a mano: −1 e poi +1 riportano agli stessi numeri, e la somma è sempre esatta (resti più grandi).
3. **Una materia sola:** niente pila né linguette. **Più di due:** le linguette vanno a capo e l'iPad mostra una materia per volta su due colonne.
4. **«Sposta qui N ore da…»** nomina la materia con più ore libere; se nessuna ne ha abbastanza non compare.
5. **Il capitolo tolto lascia dentro chi ha già la lezione**, e lo dice. «Togli tutti» invece toglie tutti, con «Annulla».
6. **Cambiare le ore non cambia le spunte.** «Torna alla proposta» e «Togli tutti» stanno nel menu «⋯».
7. **Con «Dentro» e «Fuori» la riga toccata resta al suo posto** fino al cambio di filtro.
8. **«Iniziato» è solo la lezione lasciata a metà.** Se la proposta ne lascia fuori qualcuno, un avviso li nomina e offre «Aggiungili».
9. **«L'ho già studiato» non c'è:** due stati, dentro o fuori.
10. **«Prima di confermare» resta in questo pezzo** (B e C). Il conto intero lo fa «Ricalcola»: intanto il tasto dice «Sto calcolando…». Un solo «Conferma».

## Misure
204 schermate (17 casi; 320, 360, 820, 1180 px; chiaro e scuro; testo 1 e 1,3): nessun tasto sotto 44 px, nessun taglio. Giro completo coi tocchi a 360 px, somma delle ore controllata a ogni passo. A 360×780 con due materie il primo capitolo si vede senza scorrere; con cinque materie, con l'avviso, a 320×640 o col testo 1,3 serve scorrere. Velocità sulla prima versione, 304 argomenti e CPU 4×: apertura 77 ms, tocco 39–86 ms, capitolo intero col filtro «Fuori» fino a 168 ms: nella vista vera si aggiornano solo le righe toccate. **Non provato:** Safari, VoiceOver, iPad vero.

## Tutte le scritte
- **Invito:** «Scegli tu gli argomenti» · «239 da fare, hai circa 40 ore» · dopo: «46 dentro, 193 fuori: cambia quando vuoi».
- **In alto:** «Una proposta, correggila: prima gli iniziati, poi i legati ai tuoi errori, poi i più brevi. Il piano cambia solo quando confermi.» · «Quante ore riesci a studiare davvero?» · «7 ore al giorno» · «Fino all'esame sono circa 40 ore per gli argomenti: contano solo gli spazi liberi del calendario, senza gli ultimi due giorni.» (provvisoria)
- **Ore per materia:** «Come le dividi» · «Tutte divise» · «Restano 3 ore», «Resta 1 ora» · «2 ore di troppo» · «Con 0 ore i suoi argomenti non entrano» · «Dividi in parti uguali» · «Ore divise in parti uguali.»
- **Avviso sugli iniziati:** «5 argomenti iniziati non stanno nella proposta: A, B, C e altri 2.» · «Aggiungili».
- **Menu ⋯:** «Torna alla proposta» · «Togli tutti».
- **Lista:** «Cerca un argomento» · «Tutti», «Dentro», «Fuori» col numero · «19 h 45 su 20 ore» · «3 argomenti, 3 h 40» · «3 su 7 dentro, 2 h 05» · «Iniziato» · «Legato ai tuoi errori» · «Lezione fatta, resta il quiz» · «Nessun argomento con questo filtro.» · «I 58 argomenti già fatti non cambiano.»
- **Conto:** «Hai circa 40 ore, ne hai scelte 38» · «46 argomenti su 239» · «Biologia: 2 h di troppo» · «Sposta qui 2 ore da Fisica» · «Fisica: 2 h 45 di troppo, 3 ore da dividere» · «Hai diviso 42 ore: togline 2 per andare avanti» · «Avanti» · «Sto calcolando…».
- **Avvisi:** «Aggiunti N argomenti.» · «Tolti N argomenti.» · «Capitolo tolto. «Glicolisi» resta: hai già fatto la lezione, manca solo il quiz.» · «Tolto «Glicolisi»: la lezione l'hai già fatta, restava solo il quiz.» · «Tolti tutti gli argomenti.» · «Rimessa la proposta.» · «2 ore passate da Fisica a Biologia.» · «Annulla».
- **Prima di confermare:** «Guarda i nomi: il piano cambia quando tocchi «Conferma».» · «Un argomento fuori ha già la lezione fatta, resta solo il quiz: Glicolisi.» · «63 argomenti fuori hanno già la lezione fatta, resta solo il quiz: A, B, C e altri 60.» · «Rimettilo dentro», «Rimettili dentro» · «resta il quiz», «iniziato» accanto ai nomi · «Scelti ma non entrano», «Servono 2 h in più» · «Dentro», «39 h 30 su circa 40 ore» · «Fuori», «Chi resta fuori lo ritrovi qui quando vuoi» · «Nessuno.» · «Correggi» · «Conferma».
- **Dopo:** «Piano aggiornato con le tue scelte.» · «Annulla» · «Piano di prima rimesso.»
- **In Ricalcola:** «Per finire tutto servono 272 ore, ne hai circa 40. Se decide il piano, restano 46 argomenti e ne escono 193.»

## La vista vera (31/12, sessione E)

`vista-n93/07-sceltaargomentiui.ts` e `scegli_vista.py` sono i due file interi per C, che ha già unito il resto. Servono solo a passare il codice: si tolgono dal ramo quando sono uniti. Foto col layout nuovo acceso e titoli OpenStax: `iphone.jpg`, `ipad.jpg`, `ingressi.jpg`, `prove.jpg`.

**Misure** (Chromium, 80 schermate: 320, 360, 820 e 1180 px, chiaro e scuro, testo 1 e 1,3, 1, 2, 3 e 6 materie; 300 argomenti con CPU 4×)

| Cosa | Misura | Soglia |
|---|---|---|
| Apertura | 48 ms | 1 s |
| Tocco su un argomento / un capitolo | 22 / 40 ms | 100 ms |
| Con «Fuori» (135 righe): argomento / capitolo | 38 / 73 ms | 100 ms |
| `scegli-argomenti.js` gzip | 10.203 B, senza il codice di C per il taglio dei ripassi | 10.240 B (sì di B) |
| Somma delle ore dopo ogni tocco: 200 sequenze da 20 tocchi, da 1 a 6 materie | 0 sbagliate su 4.000 | 0 |
| `aiuti.js` gzip | 12.769 B | 12.800 B |
| `app.js` / `studio-rami.js` | +75 B / 6.354 B | 303 KB / 6.400 B |

**Cosa si risparmia togliendo** (B gzip): «Sposta qui» 139, avviso sugli iniziati 90, avviso sulla lezione fatta 65, parti uguali 56, ricerca 47, media dei 7 giorni 42. Tutte insieme circa 440: si resterebbe sopra 8,2 KB.

**Tre stati (richiesta di C, 194 storie).** Fino alle ore disponibili: niente da dire. Fino al 15% oltre: «Sei al limite: con «Avanti» vedi se entra tutto.» Più su: «N h di troppo». «Avanti» resta acceso in tutti e tre. Le ore di «Dentro» escludono le parti che non entrano.

**A dito fermo (300 ms) arriva il numero vero.** `prova` di C fa il conto intero senza salvare: «Entrano tutti: 29 h 50», oppure «Entrano 33 h 45 su 63 h scelte / 18 solo in parte». Un tocco lo ferma e torna il «circa». È lo stesso numero di «Dentro» nella pagina dopo (provato col motore vero su tre scelte). Il piede non si sposta; il lettore di schermo sente il conto una volta, a dito fermo.

**Simulazioni e revisioni in cima** a «Prima di confermare», per materia, con la data: «Simulazione d'esame, dom 24 gen: 78 minuti invece di 120» o «senza posto». Fino a 6 il riquadro è aperto; da 7 in su si legge il numero e i nomi stanno a un tocco, a meno che una sia sotto la metà: allora è aperto. Sotto la metà è in arancione e scritto: «40 minuti invece di 90, meno della metà».

**Taglio dei ripassi.** Accanto alle ore, menu «Ripassi» con quattro scelte e sotto che cosa comporta. Cambiarlo rifà i minuti e tiene le spunte. «Prima di confermare» lo dice in cima; «Cambia» riporta sul menu. Foto: `ripassi.jpg`. Provato con un `conTaglio` finto che dimezza i minuti: col motore di C resta da provare.

**Ingresso in Studio.** Layout nuovo: riquadro «Scegli tu gli argomenti / Che cosa resta nel piano» in «Il piano»; layout di sempre: pulsante sotto l'andamento del piano. Va in evidenza (in cima a Studio, o pulsante pieno) con l'esame entro 14 giorni e attività rimaste indietro.

**Diverso dallo schizzo**
- Le ore vanno a mezz'ore; «−» e «+» muovono un'ora, o mezza se è ciò che manca o avanza. «Avanti» è spento finché la somma non torna, e la differenza è scritta.
- «Annulla» sparisce al tocco successivo: se restava, riportava indietro anche le scelte fatte dopo.
- Gli elenchi sono quattro (c'è «Entrano solo in parte») e hanno lo stesso formato, per materia e capitolo, coi minuti solo in «Scelti ma non entrano».
- Uscire dopo aver toccato qualcosa chiede: «Uscire senza confermare?» / «Le scelte fatte qui si perdono, il piano resta com’è.»
- Frase finale senza numero: «Gli argomenti già finiti non sono in elenco e non cambiano.»

**Scritte nuove, da far vedere all'utente**
- «Entrano solo in parte» / «Restano fuori circa 25 min», e «(restano fuori 25 min)» accanto al nome.
- 0 ore a una materia: «Con 0 ore i suoi argomenti non entrano»; prima di confermare «Biologia ha 0 ore: i suoi 6 argomenti non entrano. Le sue simulazioni e revisioni restano in calendario.»
- «Tolti tutti gli argomenti, anche 2 lezioni a metà.»; «Capitolo tolto, anche 1 lezione a metà. Resta chi ha già la lezione fatta: …»
- «Cambiano: Biologia da 13 a 15 ore, Fisica da 12,5 a 14 ore.» quando le ore per materia le cambia l'app.
- «Resta mezz’ora da dividere per andare avanti»; «Hai diviso 40 ore: togline 1,5 per andare avanti».
- «(prima servirebbe …)» accanto a chi ha un argomento di base rimasto fuori.
- «Negli ultimi 7 giorni l’app ha misurato in media N ore al giorno.», solo se c'è una misura.
- «È la tua scelta di prima: correggila.»; «Non trovano posto nel calendario»; «Li ritrovi in «Ricalcola» quando vuoi».

**Non provato:** Safari, VoiceOver, iPad vero, suite intera.
