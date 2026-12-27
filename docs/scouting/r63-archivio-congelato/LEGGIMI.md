# R63 · L'archivio si congela dopo il disco pieno, con i Chrome vecchi

Ricerca del 27/12/2026. **Niente di questo è nell'app.** Decisione: niente codice prima dell'11/01; dopo, il rilevatore con l'avviso «aggiorna il browser», non la cura.

## Che cosa succede
Il disco si riempie mentre si salva, si libera spazio, si chiude il browser. Con Chromium 153, da quel momento IndexedDB e localStorage tornano a ogni apertura com'erano prima del disco pieno: le modifiche nuove sembrano salvate, poi spariscono, senza avvisi.

Provate **solo le versioni 153.0.8010.12 e 159.0.8154.112**: non si sa da quale versione in mezzo cambia. Ipotesi sulla causa, non dimostrata leggendo il codice di Chromium: la scrittura caduta lascia una riga a metà nel registro di LevelDB, e alla riapertura tutto ciò che viene dopo è ignorato.

## Numeri
Disco vero da 60 MB (tmpfs), Drive finto, build b183c3e0; `src/02-db.ts` è identico in 467aed54, 463fae0f, b183c3e0 e f75f18ae.

| Prova | Esito |
|---|---|
| 153, profilo già usato (browser chiuso e riaperto prima del guasto) | congelato 52 su 52 |
| 153, profilo appena creato | congelato 24, svuotato 28, su 52 |
| 159, profilo già usato | sano 52 su 52, tornano anche le modifiche in attesa |
| 159, profilo appena creato, senza Drive (build 467aed54) | archivio sano 72 su 72; perse le 2 modifiche in attesa 14 su 72 |
| Congelato con la 153, riaperto con la 159 | sbloccato 32 su 32 |

Con Drive collegato (153, profilo già usato, 52 giri):
- ciò che era sincronizzato (modifica, appunto nuovo, eliminazione) torna da solo entro 8 s, 52 su 52, in tutte e due le riaperture provate;
- si perdono le modifiche fatte a disco pieno, se si chiude prima di sincronizzare, e l'ultima fatta meno di 1 s prima di chiudere: la sincronia parte 3 s dopo.

## Due correzioni ai numeri dati prima
1. «Congelato 15 su 36» era misurato su profili appena creati, che nessuno ha. Con un profilo già usato è 52 su 52.
2. «La cura giornaliera funziona, 36 su 36» valeva solo sui profili nuovi. Sul profilo già usato: congelati 36 su 36.

## Perché la cura non è pronta (`cura-non-pronta.patch`, si applica su 467aed54)
Scrive 4,8 MB di riempitivo in un archivio a parte e lo toglie, per far cambiare registro al browser. Interruttore di prova `window.R63`: `0` spenta, `1` con segno, `g` segno tolto se l'archivio nasce da capo, `e` scritture in fila dietro la cura, `d` una volta al giorno, `s` a ogni apertura.
- **Una volta al giorno (`1gd`)**: il segno «già fatta oggi» sta in localStorage, che si congela con il resto. 36 congelati su 36.
- **A ogni apertura (`1gs`)**: non si congela, ma a disco pieno la modifica risulta salvata e poi sparisce, 36 su 36. Peggio di oggi, perché oggi l'app avvisa. Causa non cercata.

## Disegno del rilevatore (da fare dopo l'11/01)
Due contatori: uno nell'archivio, uno in un file OPFS. All'apertura si leggono e si confrontano; se quello dell'archivio è più indietro, l'archivio è congelato o svuotato.

| Dove | Si congela? | Browser ucciso | Giudizio |
|---|---|---|---|
| OPFS | no | aggiornato 80 su 80 | sì |
| Cache API | no | aggiornato 80 su 80 | sì, di riserva |
| localStorage | sì | resta indietro | no |
| cookie | no | resta indietro 59 su 80, e viaggia verso il server | no |

- Visti 172 casi su 172 (congelati o svuotati). Falsi allarmi 0 su 132: 52 giri sani con la 159 e 80 col browser ucciso, a disco sano.
- Costo, mediana di 31 su Chromium 159: OPFS 1,7 ms a scrivere e 0,9 a leggere.
- Ordine: prima si confronta, poi si scrive nell'archivio, e **solo a scrittura riuscita** nel file OPFS. Al contrario una scrittura caduta darebbe un falso allarme.
- «Cancella i dati» e l'uscita devono azzerare anche il file OPFS, o all'apertura dopo direbbe «svuotato».
- Se OPFS manca, l'app tace.
- Dopo l'avviso si riparte dal numero più alto: se il browser è stato aggiornato, all'apertura dopo i due contatori coincidono e l'avviso non torna.
- Il testo dell'avviso va approvato.

Da provare prima di farlo: due finestre insieme, WebKit, peso sui tetti, falsi allarmi dopo un ripristino da copia.

## Limiti
- Drive e l'accesso a Google sono finti e riescono sempre da soli. Con Google vero può servire un tocco: fino ad allora si vedono i dati vecchi.
- Chromium su Linux: nessun telefono, tablet, Windows o Mac veri; non provati Edge, Samsung Internet e la versione online dell'app.
- Lo stato letto dallo schermo può arrivare dopo la sincronia: 2 giri su 52 sembravano sani e il contatore diceva congelato. Ora in `congelato.py` decide il contatore; ripetuto così, congelati 16 su 16.

## Rifare le prove
Dalla radice del repo, su un ramo che ha `docs/audit/disco-pieno/motore.py`:
```
for i in 1 2 3 4; do mkdir -p $DISCHI/d$i; mount -t tmpfs -o size=60m tmpfs $DISCHI/d$i; done
DISCHI=… DIST=dist bash docs/scouting/r63-archivio-congelato/cong.sh prova <browser> 13
```
`EXE2=<browser>` cambia browser dalla riapertura in poi. `falsi.py <ms> <giri>` cerca i falsi allarmi; `cura_profilo_nuovo.py` è il banco dei profili nuovi (variabile `CASO`). Alla fine `umount` dei dischi.
