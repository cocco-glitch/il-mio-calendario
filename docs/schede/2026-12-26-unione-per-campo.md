# Unione per campo (br.13): lo stesso elemento cambiato su due dispositivi

Stato: scheda, nessun codice nell'app. Lavoro da iniziare dopo l'11/01, nell'ordine del punto 5.

Base 926056cd, due dispositivi finti sullo stesso Drive finto. Strumento: `test/drive_finto.py` (`dispositivo`, `sync`, `vede`). Attenzione: `cambia` modifica l'oggetto vivo, quindi non dice com'era prima (punto 4b).

## 1. Il caso
Evento: titolo cambiato su B e sincronizzato; A non l'ha ancora ricevuto e cambia il luogo; sincronizzano.
Resta solo il luogo. Il titolo nuovo è perso su tutti e due, senza avviso e senza copia nel cestino.

## 2. I tempi (timer veri, Drive finto senza ritardo di rete)
- Salvataggio qui → su Drive: 3,0–3,1 s (5 prove su 5). Sono i 3 s di attesa di 06-drive.ts:517, più la rete vera.
- Ritorno sull'app là → arrivato: 0,1 s (5 su 5), più la rete vera.
- Tutti e due aperti, l'altro non toccato: NON ARRIVA. Osservato per 90 s. Nel codice non c'è un controllo periodico: l'app legge Drive all'avvio, al ritorno in primo piano (09-main.ts:512), quando torna la rete, 3 s dopo una modifica fatta lì, con «Sincronizza ora».
- L'altro chiuso: arriva all'apertura.
Quindi non c'è un numero di secondi da aspettare: conta che l'altro dispositivo RILEGGA prima della modifica.

## 3. Quali tipi
Si uniscono già: impostazioni, progresso (solo se chi salva dice com'era prima), libro, mappa, appunto, lezione, memoria, statistiche, dispositivo.
Vince l'ultimo intero, provati uno per uno (17 su 17 perdono il campo di A): evento, promemoria, esame, giorno, creazione del Centro quiz, mazzo, carta, materia, categoria, nota, domanda, quiz creato, simulazione, sessione, cartella, memoria di Wind, spiegazione.
Più gravi: giorno (mattino sul telefono, chiusura sul computer: spariscono sonno, energia e mattino), evento, promemoria, creazione (spariscono le schede segnate fatte; le domande sono record a parte, non provate).

## 4. Cura più piccola, provata in un prototipo
UnioneCampi, che unisce già impostazioni e progresso, estesa ad altri 11 tipi: 4 righe in 2 file, +145 B compressi su app.js.
Esito: 10 tipi su 10 tengono i due cambiamenti con le modifiche fatte su una copia, e così il caso del punto 1.
NON pronta. Mancano:
a) giorno creato da zero su tutti e due: ancora perso (manca il «com'era»);
b) chi cambia l'oggetto vivo e lo salva non dice com'era: resta «vince l'ultimo». 108 chiamate Stato.salva(variabile) da guardare, è un tetto massimo e non il numero dei casi;
c) REGRESSIONE trovata: 2 controlli di orologio_sync rossi. La correzione coperta da una versione con data nel futuro non finisce più nel cestino. Va rimessa prima di tutto;
d) campi_unione C15 rosso perché fissa la regola di oggi («gli altri tipi: vince l'ultimo»): cambiarlo è una decisione, non un aggiustamento;
e) campi legati (inizio, fine, ricorrenza, scadenza) da spostare insieme: nel prototipo ci sono, senza prove dedicate.
Restano verdi: sync_firma, piano_due_dispositivi, serie_altrove (87), orologi (34).

## 5. Ordine proposto dopo l'11/01
1) c), poi evento e promemoria; 2) giorno con a); 3) creazione; 4) gli altri. Un commit per gruppo.
Da valutare a parte, più piccolo: rileggere Drive ogni tanto con l'app aperta e visibile. Riduce il caso, non lo chiude, e aggiunge traffico.

## 6. Prototipo (sopra 926056cd, NON pronto: vedi 4)
```diff
diff --git a/src/03-modello.ts b/src/03-modello.ts
index da48cbff..417647ef 100644
--- a/src/03-modello.ts
+++ b/src/03-modello.ts
@@ -661,7 +661,7 @@ const Stato = (() => {
       const intatto = ORIGINE.get(r) || ORIGINE.get(rec.get(r.id)!); ORIGINE.delete(r);
       if (!riparaRec(r, 0, true)) return rifiuta(r);
       const grezzo = ORIGINE.get(r);
-      const ora = rec.get(r.id), quando = r.updatedAt || 0, era = prima || (r.type === 'impostazioni' ? UnioneCampi.prima(r, ora) : r.type === 'mappa' && ora !== r ? ora : undefined);
+      const ora = rec.get(r.id), quando = r.updatedAt || 0, era = prima || (r.type === 'impostazioni' ? UnioneCampi.prima(r, ora) : (r.type === 'mappa' || UnioneCampi.tipi.includes(r.type)) && ora !== r ? ora : undefined);
       // C-1 (22/12): mai prima della versione che si sta cambiando. Con un dispositivo avanti di 2 minuti (o l'ora rimessa a posto) la correzione
       // nasceva «più vecchia» del record ricevuto e alla sync tornava il testo di prima, anche dopo un'eliminazione. Test: orologi.mjs
       r.updatedAt = Math.max(Date.now(), Math.max(r.updatedAt || 0, rec.get(r.id)?.updatedAt || 0, era?.updatedAt || 0) + 1);
@@ -989,7 +989,8 @@ const UnioneCampi = {
   foto: new WeakMap<Rec, string>(),
   fuori: new Set(['id', 'type', 'updatedAt', 'acc', 'mt', 'np', 'deleted', 'aiutiVisti']),
   /** I punti deboli vengono dallo stesso quiz del voto: si spostano insieme. */
-  nome: (k: string) => (k === 'deboli' ? 'punteggio' : k),
+  nome: (k: string) => (k === 'deboli' ? 'punteggio' : /^(fine|tuttoIlGiorno|rrule|exdate|scadenza)$/.test(k) ? 'inizio' : k === 'fattoIl' ? 'fatto' : k),
+  tipi: ['impostazioni', 'progresso', 'evento', 'task', 'giorno', 'esame', 'creazione', 'carta', 'mazzo', 'materia', 'categoria', 'nota', 'domanda'],
   campi: (...l: Rec[]) => Array.from(new Set(l.flatMap(r => Object.keys(r)))).filter(k => !UnioneCampi.fuori.has(k)),
   testo: (x: unknown) => JSON.stringify(StatQC.canon(x)) || '',
   scatta(r: Rec): void { UnioneCampi.foto.set(r, JSON.stringify(r)); },
diff --git a/src/07-unionelibro.ts b/src/07-unionelibro.ts
index 56c8e487..c160a575 100644
--- a/src/07-unionelibro.ts
+++ b/src/07-unionelibro.ts
@@ -136,7 +136,7 @@ function unisciRec(a: Rec | undefined, b: Rec): Rec | null {
     const v = (a.updatedAt === b.updatedAt ? StatQC.scelta(a, b) || a : (b.updatedAt || 0) > (a.updatedAt || 0) ? b : a) as Dispositivo, l = [a, b] as Dispositivo[], revocato = l.find(x => x.revocato === 'subito')?.revocato || l.find(x => x.revocato)?.revocato, vuoto = a.vuoto || b.vuoto, chiesto = l.map(x => x.chiesto || '').sort()[1] || undefined;
     return v.revocato === revocato && v.vuoto === vuoto && v.chiesto === chiesto ? StatQC.riparti(v, b) : { ...v, revocato, ...(vuoto ? { vuoto } : {}), ...(chiesto ? { chiesto } : {}), updatedAt: Math.max(a.updatedAt || 0, b.updatedAt || 0) + 1 };
   }
-  const parti = b.type === 'appunto' || b.type === 'mappa', campi = b.type === 'impostazioni' || b.type === 'progresso' || b.type === 'mappa';
+  const parti = b.type === 'appunto' || b.type === 'mappa', campi = b.type === 'mappa' || UnioneCampi.tipi.includes(b.type);
   if (!a || a.type !== b.type || !(campi || parti || b.type === 'memoria' || b.type === 'libro')) return null;
   if (a.updatedAt === b.updatedAt && JSON.stringify(a) === JSON.stringify(b)) return a;   // quasi tutti, a ogni lettura intera: niente confronto ordinato
   const u = a.type === 'memoria' ? UnioneMem.unisci(a as Memoria, b as Memoria) : a.type === 'libro' ? UnioneLibro.unisci(a as LibroRec, b as LibroRec)
```

## 7. Cosa fare intanto
Prima di modificare su un altro dispositivo: «Sincronizza ora» lì, e aspettare che finisca. Tenere l'app aperta non basta.

## Non provato
Drive vero, Safari, un dispositivo con la versione vecchia insieme a uno con la nuova.
