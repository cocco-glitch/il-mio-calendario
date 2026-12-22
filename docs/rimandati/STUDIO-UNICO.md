# Studio unico: lavori rimandati (22/12/2026)

- **Frecce nelle schede (`role="tab"`)**: 6 gruppi nell'app usano i tab senza le frecce della tastiera. Serve un solo gestore comune, con il fuoco
  rimesso dopo il ridisegno (`07-quizsessione.ts`, `07-bibliotecapagina.ts`, `07-studionuovo.ts`, `07-studio.ts`, `08-viste.ts` due volte).
- **Ripasso R1 segnato in anticipo**: compare e scompare a ogni «Ricalcola». Difetto vecchio, bassa gravità, presente anche in `main` (trovato da D).
- **Piano in pausa**: in Progressi › Memoria non compare, in Ora sì (trovato da D, 22/12).
- **Stessa materia con due nomi** («Economia» ed «Economics»; un quiz che porta il nome di prima dopo una rinomina): restano due materie. Il confronto è
  su codice e nome (`materiaUnica`), senza elenchi di traduzioni (regola dell'universalità). Servirebbe un «Unisci materie» scelto dall'utente.
- **Quiz «su misura» filtrato per materia** (`07-componiquiz.ts:42`): confronta ancora il codice grezzo.
- **«Su misura» in Ripassa** sporge di circa 2 px dalla scheda a 360 px con «Dimensione testo» 1,25.
- **Prova a freddo dopo un piano rifatto**: minuti e prova del piano di prima non passano al piano nuovo. Nei corsi a schede la prova guarda solo le
  schede fatte, non i minuti di timer.
