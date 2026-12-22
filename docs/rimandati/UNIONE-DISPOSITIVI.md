# Unione fra dispositivi: rimandati

- **«Ripristina» con un orologio avanti (difetto già presente in 4e566f88, 22/12/2026).** Il record ripristinato prende l'ora di questo dispositivo. Se un altro
  dispositivo ha l'orologio avanti (provato: un'ora), alla sincronizzazione la sua copia risulta più nuova e il ripristino si annulla. Vale per ogni tipo di record.
  Proposta: in `Stato.unisci`, con `forza` e un record già presente, `updatedAt = max(adesso, updatedAt di qui + 1)`. Non fatto nella voce di `UnioneCampi`:
  era chiesto lo stesso comportamento di prima per i backup.
- **Dispositivi con l'app di prima di `UnioneCampi`:** ciò che salvano vale per intero («vince l'ultimo»), anche per le impostazioni non toccate. Finisce quando sono tutti aggiornati.
